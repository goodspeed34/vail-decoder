#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare CW skimmers on identical, offline CQ recordings (docs/cq-bench.md).

  cq_bench.py generate DIR [--scp MASTER1.SCP MASTER2.SCP]
  cq_bench.py decode DIR --vail VAIL-CLI --uber UBERSDR-SKIMMER
  cq_bench.py collect DIR --save RESULTS.jsonl    # also needs R0BI traces in DIR/cq-traces
  cq_bench.py report [RESULTS.jsonl]              # no decoder or audio needed
"""
import argparse
import datetime
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import re
import string
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import iqgen

RESULTS = Path(__file__).resolve().parents[2] / 'docs' / 'cq-bench.jsonl'
RATE = 96000
CENTER = 14031000
SEED = 20261228
SNRS = (-14, -10, -6, -2, 4, 12)
SPEEDS = (18, 24, 30, 36)
MODES = ('keyer', 'keyer', 'hand', 'qsb')


def calls(a, b):
    """Pair each shared database call with an unlisted call of the same shape."""
    rng = random.Random(SEED)
    a, b = (set(p.read_text(encoding='latin1').splitlines()) for p in (a, b))
    common = [c for c in sorted(a & b) if re.fullmatch('[A-Z]{1,2}[0-9][A-Z]{2,3}', c)]
    known = rng.sample(common, len(MODES) * len(SNRS) * len(SPEEDS))
    unseen = []
    for call in known:
        suffix = re.search('[A-Z]+$', call)[0]
        while True:
            other = call[:-len(suffix)] + ''.join(rng.choices(string.ascii_uppercase, k=len(suffix)))
            if other not in a and other not in b and other not in unseen:
                unseen.append(other)
                break
    return known, unseen


def generate(out, lists):
    out.mkdir(parents=True, exist_ok=True)
    # Power density per Hz relative to full scale. Amplitude is measured while the key is down.
    n0 = 10 ** (-92 / 10)
    cases = list(itertools.product(SNRS, SPEEDS))
    for m, mode in enumerate(MODES):
        for k, pool in enumerate(lists):
            index = 2 * m + k
            name = f'cq{index}_{CENTER}Hz'
            rng = np.random.default_rng(SEED + index)
            stations, rows = [], []
            for j, slot in enumerate(rng.permutation(len(cases))):
                snr, wpm = cases[j]
                call = pool[m * len(cases) + j]
                hz = CENTER + (2 * int(slot) - 23) * 1100 + int(rng.integers(-160, 161))
                text = f'CQ CQ DE {call} {call} {call} K'
                st = iqgen.keying_style(rng, 'hand' if mode == 'hand' else 'keyer', wpm)
                rise = 0.004
                a, b, _, duration = iqgen.key_over(iqgen.words_of(text), st, rng, rise)
                start = rng.uniform(1.0, 2.5)
                fade = iqgen.Qsb(rng, 16, rng.uniform(3, 6)) if mode == 'qsb' else None
                amp = math.sqrt(10 ** (snr / 10) * n0 * iqgen.SNR_BW)
                s = iqgen.CwStation(j, None, hz - CENTER, amp, st, rise, False, None, 0, fade)
                s.add_over(start + np.array(a), start + np.array(b))
                stations.append(s)
                rows.append(dict(call=call, hz=hz, snr=snr, wpm=wpm, mode=mode, listed=not k,
                                 text=text, start=start, end=start + duration))
            seconds = math.ceil(max(r['end'] for r in rows)) + 5
            mixer = iqgen.Mixer(RATE, stations, math.sqrt(n0 * RATE), None, [], SEED + index)
            writer = iqgen.IQWriter(out / (name + '.wav'), RATE, CENTER, False,
                                    datetime.datetime(2026, 12, 28, 1, index), seconds)
            for block, first in enumerate(range(0, RATE * seconds, mixer.H)):
                writer.write(mixer.block(block)[:RATE * seconds - first])
            writer.close()
            if writer.clipped:
                raise ValueError('clipped samples')
            (out / (name + '.json')).write_text(json.dumps(rows, indent=1) + '\n')
            print(name, seconds, mode, 'unlisted' if k else 'listed', flush=True)


def read(path):
    return [json.loads(line) for line in path.read_text(encoding='utf8').splitlines() if line.strip()]


def files():
    for index in range(len(MODES) * 2):
        yield f'cq{index}_{CENTER}Hz'


def decode(root, vail, uber):
    for name in files():
        wav = root / 'iq' / (name + '.wav')
        with wave.open(str(wav)) as w:
            if w.getparams()[:3] != (2, 2, RATE):
                raise ValueError(f'{wav}: expected 16-bit stereo at {RATE} Hz')
            pcm = w.readframes(w.getnframes())
        for tool, cmd, data in [
            ('vail', [vail, '-t', '2', '--plain', '--json', wav], None),
            ('uber', [uber, '--input', '-', '--rate', str(RATE), '--format', 'cs16', '--freq', str(CENTER),
                      '--json', '--no-spot-stream'], pcm),
        ]:
            dest = root / ('cq-' + tool) / (name + '.jsonl')
            dest.parent.mkdir(exist_ok=True)
            result = subprocess.run(cmd, input=data, stdout=subprocess.PIPE, check=True)
            dest.write_bytes(result.stdout)


def confirmed(trace, frames):
    """Only final spots. A replay may return success even when it timed out."""
    if not trace or trace[-1]['event'] != 'traceEnd':
        raise ValueError('incomplete R0BI replay, missing traceEnd')
    end = trace[-1]
    source, = (x for x in trace if x['event'] == 'recordedCardBegin')
    work, = (x for x in trace if x['event'] == 'decoderWork')
    spots = [[x['call'], x['hz']] for x in trace if x['event'] == 'spot']
    if (source['centerHz'] != CENTER or source['rate'] != RATE
            or end['reason'] != 'processing-complete' or end['samples'] != frames or end['spots'] != len(spots)
            or work['droppedIqBlocks'] or work['gaps'] or work['skipped']):
        raise ValueError(f'incomplete or mismatched R0BI replay: {end}, {work}')
    return spots


def collect(root):
    for name in files():
        base = root / 'iq' / name
        wav = base.with_suffix('.wav')
        truth = json.loads(base.with_suffix('.json').read_text())
        vail, uber, trace = [read(root / ('cq-' + d) / (name + '.jsonl')) for d in ('vail', 'uber', 'traces')]
        with wave.open(str(wav)) as w:
            spots = confirmed(trace, w.getnframes())
        yield dict(name=name, sha256=hashlib.sha256(wav.read_bytes()).hexdigest(),
                   targets=[dict(call=r['call'], hz=int(r['hz']), snr=r['snr'], wpm=r['wpm'],
                                 mode=r['mode'], listed=r['listed']) for r in truth],
                   vail=[[r['frequency'], r['text'], r['callsigns']] for r in vail],
                   uber=[[r['call'], r['freq_hz']] for r in uber], r0bi=spots)


def reports(band):
    """Vail prints candidates. Also show a simple confirmation rule with no reference access."""
    raw, repeated = [], []
    for hz, text, callsigns in band['vail']:
        for call in callsigns:
            raw.append([call, hz])
            if text.split().count(call) >= 2:
                repeated.append([call, hz])
    return {'Vail (all)': raw, 'Vail (twice)': repeated, 'R0BI': band['r0bi'], 'UberSDR': band['uber']}


def match(targets, spots):
    # No other station within 1 kHz. Repeated reports of the same call within 25 Hz count once.
    hits, false = set(), []
    for call, hz in spots:
        if call in targets and abs(hz - targets[call]) <= 25:
            hits.add(call)
        elif not any(c == call and abs(hz - f) <= 25 for c, f in false):
            false.append((call, hz))
    return hits, false


def report(bands):
    if [b['name'] for b in bands] != list(files()):
        raise ValueError('expected all eight recordings in order')
    truth, hits, false = {}, {}, {}
    for band in bands:
        targets = {r['call']: r['hz'] for r in band['targets']}
        if len(targets) != len(SNRS) * len(SPEEDS) or truth.keys() & targets.keys():
            raise ValueError('missing or duplicate targets')
        truth.update({r['call']: r for r in band['targets']})
        for name, spots in reports(band).items():
            found, errors = match(targets, spots)
            hits.setdefault(name, set()).update(found)
            false[name] = false.get(name, 0) + len(errors)
    print('decoder         correct   false  recall  precision     F1')
    for name, found in hits.items():
        tp, fp = len(found), false[name]
        n = len(truth)
        print(f'{name:15} {tp:7} {fp:7} {tp/n:7.1%} {tp/max(1, tp+fp):10.1%} {2*tp/(n+tp+fp):6.1%}')
    print(f'{"group":15} {"calls":>6}' + ''.join(f'{name:>15}' for name in hits))
    for key in ('snr', 'wpm', 'listed', 'mode'):
        for value in sorted({r[key] for r in truth.values()}):
            group = {call for call, r in truth.items() if r[key] == value}
            print(f'{key + "=" + str(value):15} {len(group):6}' +
                  ''.join(f'{len(group & found):15}' for found in hits.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    tasks = parser.add_subparsers(dest='task', required=True)
    gen = tasks.add_parser('generate')
    gen.add_argument('root', type=Path)
    gen.add_argument('--scp', type=Path, nargs=2)
    run = tasks.add_parser('decode')
    run.add_argument('root', type=Path)
    run.add_argument('--vail', required=True)
    run.add_argument('--uber', required=True)
    save = tasks.add_parser('collect')
    save.add_argument('root', type=Path)
    save.add_argument('--save', required=True, type=Path)
    tasks.add_parser('report').add_argument('results', type=Path, nargs='?', default=RESULTS)
    args = parser.parse_args()
    if args.task == 'generate':
        if args.scp:
            pools = calls(*args.scp)
        else:
            # Freeze the call selection even when later releases update their databases.
            targets = [r for b in read(RESULTS) for r in b['targets']]
            pools = [[r['call'] for r in targets if r['listed'] == flag] for flag in (True, False)]
        generate(args.root / 'iq', pools)
    elif args.task == 'decode':
        decode(args.root, args.vail, args.uber)
    elif args.task == 'collect':
        bands = list(collect(args.root))
        report(bands)
        args.save.write_text(''.join(json.dumps(b, separators=(',', ':')) + '\n' for b in bands))
    else:
        report(read(args.results))


if __name__ == '__main__':
    main()
