# Vail, R0BI and UberSDR on the same CW signals

28 December 2026. This test measures two jobs separately. A skimmer reports a callsign and frequency. A receiver transcribes the whole message. R0BI's offline trace gives confirmed spots, so the transcription test covers Vail and UberSDR's receiver extension.

## Callsigns on a 96 kHz band

**Vail recovered the most calls. R0BI and UberSDR made fewer false reports.** For reviewing potential contacts, Vail gives the widest coverage. For unattended spotting, the two skimmers each reported zero wrong calls in this sample. Their three-call difference is small.

| Output | Correct out of 192 | Wrong | Recall | Precision | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Vail CLI candidates | 152 | 43 | 79.2% | 77.9% | 78.6% |
| Vail candidates repeated in the same line | 146 | 5 | 76.0% | 96.7% | **85.1%** |
| R0BI CW Skimmer | 85 | 0 | 44.3% | 100% | 61.4% |
| UberSDR Skimmer | 88 | 0 | 45.8% | 100% | 62.9% |

The repeat filter removed 38 wrong reports at the cost of six real calls, all six under fading. Four remaining errors came from −14 dB signals and one from −10 dB. Repeated text can still contain a consistent mistake. For example, Vail read SP2FRX as SP2FRO three times.

| Conditions | Sent | Vail candidates | Vail repeated | R0BI | UberSDR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Electronic keyer | 96 | 85 | 85 | 66 | 63 |
| Simulated hand key | 48 | 40 | 40 | 10 | 17 |
| Fading | 48 | 27 | 21 | 9 | 8 |

At −10 dB, Vail recovered 23 of 32 calls with either rule, R0BI recovered four and UberSDR one. The [scorer](../tools/rivals/cq_bench.py) also breaks down hits by speed and callbook membership.

The eight recordings contain 24 simultaneous stations each. Every station sends one `CQ CQ DE CALL CALL CALL K` transmission. Starts vary from 1 to 2.5 seconds. Each recording covers six signal levels (−14, −10, −6, −2, +4 and +12 dB relative to noise in 2,500 Hz) at 18, 24, 30 and 36 WPM. Four recordings use keyers, two simulate hand sending and two add fading to keyer signals. Half the calls appear in both R0BI's and UberSDR's MASTER.SCP files. The rest have matching prefixes and suffix lengths and appear in neither file.

A hit requires the exact callsign within 25 Hz of its transmitted frequency. Each call can score once per file. Duplicate reports of the same incorrect call within 25 Hz count as one error. Recall measures the fraction of transmitted calls found. Precision measures the fraction of reports that were correct. F1 is their harmonic mean.

* Vail supplies a list of possible callsigns with each decoded line. The second Vail row applies a benchmark filter that keeps a candidate only if it appears as a whole word at least twice in that line. It uses no reference text. The decoder is unchanged.
* R0BI supplies final `spot` events. The scorer checks that playback reached the end, processed every sample and reported no dropped blocks, gaps or skipped work. An initial 120-second setup trial timed out and was excluded. The scored files last 29–33 seconds.
* UberSDR Skimmer supplies its normal JSON spots. It received the same sample bytes on stdin with the WAV header removed. All three ran offline.

These results include each program's decision to publish a call. The signals are at least 1.88 kHz apart and every call is repeated three times. The test leaves open how the programs compare on crowded bands, on single mentions and in live operation. Wine used CPU inference for R0BI. Playback times are unsuitable for a speed comparison.

## Audio transcription

Both decoders started fresh on each mono 8 kHz recording, with automatic tone and speed detection. Vail used the channel selected by `vail_decode`. UberSDR used the [receiver extension's executable](https://github.com/madpsy/ka9q_ubersdr/blob/591dbf83b82d108f91de495a2bd3cd141e67531d/audio_extensions/morse/extension.go). Its settled text fragments were joined as supplied. All files ended with no pending text.

| Test set | Clips | Keyed symbols | Vail errors | UberSDR errors | Error-free clips, Vail / UberSDR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Synthetic | 576 | 14,022 | 884 (6.30%) | 3,293 (23.48%) | 397 / 286 |
| [On-air recordings](https://github.com/parsimo2010/MorseDecode/tree/c5f695193215275fe34e8ebea6b604b69c665cab/benchmarks/cw) | 4,212 | 27,032 | 502 (1.86%) | 676 (2.50%) | 3,948 / 3,832 |

The [standard scorer](../tools/versus.py) divides character edits by total reference symbols, ignoring spaces. With spaces the rates were 5.61% and 22.41% on synthetic audio, 4.01% and 4.53% on air. The synthetic gap was largest at −12 dB (10.96% vs 57.72%) and −14 dB (27.14% vs 79.95%). Across all synthetic clips Vail's advantage was 17.18 percentage points, with a 95% paired bootstrap interval of 14.98 to 19.46.

**The on-air result is too close to call.** Two recording groups account for 4,081 of 4,212 clips. Resampling the 19 groups together with their clips gives a 95% interval of −0.89 to +1.80 points for UberSDR's error rate minus Vail's. Both intervals use 4,000 draws.

Prosign notation explains most of the measured on-air difference. For example, Vail prints `=` for a joined BT and UberSDR can print `BT`. As a sensitivity check, expanding the five prosign symbols present after normalization to BT, AR, SK, KN and AS in both references and outputs gives **498 vs 514 edits in 27,128 characters (1.84% vs 1.89%)**. This check treats a prosign and the same letters sent separately as equivalent.

## Reproduction

The [saved observations](cq-bench.jsonl) contain the reference calls, WAV checksums, Vail lines and candidates, and both skimmers' reported calls and frequencies. To rescore them, run `python3 tools/rivals/cq_bench.py report`. For fresh recordings use Python with NumPy. The run here used Python 3.14.4 and NumPy 2.3.5.

```sh
./build.sh
make -C cli
D=build/cq
python3 tools/rivals/cq_bench.py generate "$D"
python3 tools/rivals/cq_bench.py decode "$D" --vail cli/build/vail-cli --uber /path/to/ubersdr-skimmer
mkdir -p "$D/cq-traces"
```

The generator reuses the saved calls. To draw from two other callbooks, append `--scp FIRST.SCP SECOND.SCP` to the generate command. For each WAV in `build/cq/iq`, run R0BI with a fresh output path in `build/cq/cq-traces`, using the same basename. For example, on Windows from the project root with the executable on PATH, use PowerShell.

```powershell
foreach ($wav in Get-ChildItem build/cq/iq/cq*.wav) {
    $out = Join-Path (Resolve-Path build/cq/cq-traces) ($wav.BaseName + ".jsonl")
    & TciCwSkimmer.exe --wav $wav.FullName --trace-playback $out --trace-through-drain | Out-Null
}
```

Then run `python3 tools/rivals/cq_bench.py collect build/cq --save build/cq/results.jsonl`. For audio, use the [existing comparison setup](versus.md#reproducing) with the receiver binary at `RIVALS/ubersdr/cw-decoder`. The measurements here used local processes with networking blocked. The commands below use the repository’s Docker worker.

```sh
docker build -t cw-rivals-exe -f tools/rivals/docker/exe.Dockerfile tools/rivals/docker
python3 tools/versus_sets.py syn build/cq
python3 tools/versus_sets.py field RIVALS/MorseDecode/benchmarks/cw build/cq
python3 tools/versus.py build/cq/syn-test.jsonl --dec build,ubersdr --rivals RIVALS --by snr --test
python3 tools/versus.py build/cq/field-test.jsonl --dec build,ubersdr --rivals RIVALS --test
```

For the prosign sensitivity check, run this after scoring the field set.

```sh
PYTHONPATH=tools python3 - <<'PY'
import versus as v
from pathlib import Path
p = Path("build/cq/field-test.jsonl")
def expand(text):
    return v.norm(text).translate(str.maketrans({"=": "BT", "+": "AR", "\x01": "SK", "\x02": "KN", "\x03": "AS"}))
items = [dict(i, text=expand(i["text"])) for i in v.load(p)]
scores = []
for name in [v.key_of("build"), "ubersdr"]:
    transcripts = v.records(str(p) + ".d/" + name + ".jsonl")
    scores.append(v.score(items, {i["id"]: expand(transcripts[i["id"]]["text"]) for i in items}))
    print(name, v.cer(scores[-1]))
print(v.against(items, *scores))
PY
```

### Builds

* Vail at `25cadbae0fcfae5ecbde5172b5342c24a9fceaf2` with local changes to `src/jch.c`, `src/jsd.c` and `src/jsd.h`. SHA-256 of `git diff -- src/jch.c src/jsd.c src/jsd.h` was `7cd25d5993e65a946fe4aa831781a78e7929570b05a9cf39232d81cf63a2ef72`. A clean checkout can score differently. GCC 15.2.0, default build flags.
* [R0BI CW Skimmer](https://cwskimmer.ru/) 0.9.13 x64 under Wine 10, default neural policy 10, CPU fallback. SHA-256 of `TciCwSkimmer.exe` was `d6fb037b195e9fd829b0dbff695b27053ad881159ddd7248fcdf4c4951c67d36`.
* [UberSDR Skimmer v2026.12.27-4](https://github.com/madpsy/ubersdr_skimmer_public/releases/tag/v2026.12.27-4) Linux x86-64. SHA-256 was `3b3eecb2ff9c1868d3c74cf57db9803d03671e29c16cc53c1b42768503315503`.
* [UberSDR receiver release](https://github.com/madpsy/ka9q_ubersdr/releases/tag/latest), `cw-decoder_amd64`. This asset can change. SHA-256 was `dbabc9f932c3635b4bf7bd3f0c4ce00e0fab744abe7eb9cc9d687f7382b5aee7`.
