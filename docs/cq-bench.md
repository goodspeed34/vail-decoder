# Vail, R0BI, UberSDR and CW X-Ray on the same CW signals

28 December 2026. **Vail found the most calls. CW X-Ray 1.6 waited for a second transmission and then reported 77 correct calls with no errors.** UberSDR and R0BI reported about 20 more correct calls each, with one error apiece. These are offline results on synthetic signals. A [separate audio test](#audio-transcription) compares Vail and UberSDR's receiver extension on synthetic and on-air recordings.

## Callsigns on a 96 kHz band

Each test has the same 192 stations. R0BI, UberSDR and CW X-Ray supply their own spot decisions. Vail's CLI supplies candidate calls from decoded text. The **Vail repeated** row applies a benchmark filter that requires the exact call at least twice as a whole word in the same decoded line. It uses no reference text. The [candidate comparison](#candidate-comparison) applies that filter to CW X-Ray too.

### One transmission per station

Each station sends `CQ CQ DE CALL CALL CALL K` once. The original eight recordings and all previous results are unchanged.

| Output | Correct out of 192 | Wrong | Recall | Precision | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Vail CLI candidates | 152 | 43 | 79.2% | 77.9% | 78.6% |
| Vail repeated | 146 | 5 | 76.0% | 96.7% | **85.1%** |
| R0BI CW Skimmer | 85 | 0 | 44.3% | 100% | 61.4% |
| UberSDR Skimmer | 88 | 0 | 45.8% | 100% | 62.9% |
| CW X-Ray 1.6 Windows | 0 | 0 | 0% | — | 0% |
| CW X-Ray 1.5 Linux | 70 | 0 | 36.5% | 100% | 53.4% |

CW X-Ray 1.6 decoded 99 correct candidate calls. Its decision log recorded 73 distinct calls held for more evidence under rule `W16`. The final spot files were empty, so spot precision is undefined. Replaying the first file in real time also produced no spots. In a control with the first file's samples looped six times, 16 spots appeared, all during the second pass.

Vail's filter removed 38 wrong reports at the cost of six real calls, all six under fading. Four remaining errors came from −14 dB signals and one from −10 dB. Repeated text can still contain a consistent mistake. For example, Vail read SP2FRX as SP2FRO three times.

### Two transmissions per station

All four programs also received a longer version of each file. The first half had byte-identical I/Q samples to the original. Every station sent the same keying again 29–33 seconds after its first start, with fresh noise and continuing fading. A station still scores only once. All 77 CW X-Ray 1.6 spots appeared in the second half.

| Output | Correct out of 192 | Wrong | Recall | Precision | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Vail CLI candidates | 157 | 90 | 81.8% | 63.6% | 71.5% |
| Vail repeated | 153 | 15 | 79.7% | 91.1% | **85.0%** |
| R0BI CW Skimmer | 97 | 1 | 50.5% | 99.0% | 66.9% |
| UberSDR Skimmer | 98 | 1 | 51.0% | 99.0% | 67.4% |
| CW X-Ray 1.6 Windows | 77 | 0 | 40.1% | 100% | 57.2% |
| CW X-Ray 1.5 Linux | 81 | 3 | 42.2% | 96.4% | 58.7% |

### Candidate comparison

Each cell shows **correct / wrong**. These are the calls identified by the decoders in their text before spot validation. The repeat filter checks each line independently, even when the file contains two transmissions. Each program determines its own line boundaries.

| Output | One CQ, all | One CQ, repeated | Two CQs, all | Two CQs, repeated |
| --- | ---: | ---: | ---: | ---: |
| Vail | 152 / 43 | 146 / 5 | 157 / 90 | 153 / 15 |
| CW X-Ray 1.6 Windows | 99 / 33 | 85 / 0 | 103 / 59 | 92 / 0 |
| CW X-Ray 1.5 Linux | 96 / 31 | 83 / 0 | 99 / 57 | 91 / 0 |

At −10 dB, Vail's repeat filter recovered 23 of 32 calls after one transmission and 24 after two. R0BI spotted four and six respectively, UberSDR one and four. Neither CW X-Ray build identified a correct candidate at −10 or −14 dB in either test. The [scorer](../tools/rivals/cq_bench.py) breaks down hits by level, speed, callbook membership and keying.

| Conditions | Sent | Vail candidates | Vail repeated | R0BI | UberSDR | CW X-Ray 1.6 spots | CW X-Ray 1.5 spots |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| One CQ, electronic keyer | 96 | 85 | 85 | 66 | 63 | 0 | 49 |
| One CQ, simulated hand key | 48 | 40 | 40 | 10 | 17 | 0 | 16 |
| One CQ, fading | 48 | 27 | 21 | 9 | 8 | 0 | 5 |
| Two CQs, electronic keyer | 96 | 90 | 89 | 70 | 68 | 57 | 56 |
| Two CQs, simulated hand key | 48 | 40 | 40 | 16 | 21 | 16 | 20 |
| Two CQs, fading | 48 | 27 | 24 | 11 | 9 | 4 | 5 |

### How the comparison works

The eight recordings contain 24 simultaneous stations each. Starts vary from 1 to 2.5 seconds. Each recording covers six signal levels (−14, −10, −6, −2, +4 and +12 dB relative to noise in 2,500 Hz) at 18, 24, 30 and 36 WPM. Four recordings use keyers, two simulate hand sending and two add fading to keyer signals. Half the calls appear in both R0BI's and UberSDR's MASTER.SCP files. The rest have matching prefixes and suffix lengths and appear in neither file. CW X-Ray's three bundled SCP lists contain 81 of the first 96 calls and one of the other 96.

A hit requires the exact callsign within 25 Hz of its transmitted frequency. Each call can score once per file. Duplicate reports of the same incorrect call within 25 Hz count as one error. Recall measures the fraction of transmitted calls found. Precision measures the fraction of reports that were correct. F1 is their harmonic mean.

* Vail supplies a list of possible callsigns with each decoded line. The benchmark uses the locally modified build described [below](#builds).
* R0BI supplies final `spot` events. The scorer checks that playback reached the end, processed every sample and reported no dropped blocks, gaps or skipped work. An initial 120-second setup trial timed out and was excluded.
* UberSDR Skimmer supplies its normal JSON spots. It received the same sample bytes on stdin with the WAV header removed.
* CW X-Ray supplies spots in `spots_sent.csv` and decoded lines in `tx.csv`. The spot log rounds frequencies to 100 Hz. For each published spot, the scorer looks up the unique 10 Hz frequency in `explain.csv` with the same call and rule, at or before publication, within 50 Hz of the rounded frequency. This uses only decoder output. A missing or ambiguous match fails the run. The scorer also checks stream duration, completion, drops and reported counts.

All programs ran offline. Signals are at least 1.88 kHz apart. The results leave open how these programs compare on crowded bands, single mentions and live signals. The Windows and Linux CW X-Ray packages differ in both version and platform. Wine used CPU inference for R0BI. Playback times are unsuitable for a speed comparison.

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

The saved observations for [one transmission](cq-bench.jsonl) and [two transmissions](cq-bench-two.jsonl) contain the reference calls, WAV checksums, Vail lines, CW X-Ray lines and spot records, and R0BI and UberSDR spots. Each CW X-Ray spot records the call, decision frequency in Hz, rounded spot frequency in Hz, elapsed seconds and rule. Rescore without the decoders or audio files.

```sh
python3 tools/rivals/cq_bench.py report
python3 tools/rivals/cq_bench.py report docs/cq-bench-two.jsonl
```

For fresh recordings use Python with NumPy. The run here used Python 3.14.4 and NumPy 2.3.5. Use a new directory for each test. For the second test, change `build/cq` to `build/cq-two` throughout and add `--two-cqs` to the generate command.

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

For CW X-Ray, keep each recording’s output in a separate directory. Use the Windows executable from its installation folder with its bundled data. PowerShell must wait for this GUI executable to exit.

```powershell
$exe = 'C:\RA3CO\CW X-Ray\versions\1.6.0-beta.3\CW-X-Ray.exe'
foreach ($wav in Get-ChildItem build/cq/iq/cq*.wav) {
    $out = New-Item -ItemType Directory -Path "build/cq/cq-xray/$($wav.BaseName)" -Force
    $opts = '--source wav --wav "{0}" --centre-khz 14031 --rate 96000 --out "{1}" --threads 3 --uplink off' -f $wav.FullName, $out.FullName
    $proc = Start-Process $exe -WorkingDirectory (Split-Path $exe) -ArgumentList $opts -Wait -PassThru
    if ($proc.ExitCode) { throw "CW X-Ray failed on $wav" }
}
```

For the Linux build, point `XR` at the unpacked directory. The WAV command runs directly without installing the service.

```sh
XR=/path/to/cw-xray
for wav in "$D"/iq/cq*.wav; do
    out="$D/cq-xray-linux/$(basename "$wav" .wav)"
    mkdir -p "$out"
    "$XR/bin/cwxray" --source wav --wav "$wav" --centre-khz 14031 --rate 96000 \
        --out "$out" --data "$XR/data" --threads 3 --uplink off
done
python3 tools/rivals/cq_bench.py collect "$D" --save "$D/results.jsonl"
```

The collector includes each CW X-Ray directory that exists and requires all eight completed replays for that build. For audio, use the [existing comparison setup](versus.md#reproducing) with the receiver binary at `RIVALS/ubersdr/cw-decoder`. The measurements here used local processes with networking blocked. The commands below use the repository’s Docker worker.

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
* [CW X-Ray for Windows](https://ra3co.com/cwxray/) 1.6.0-beta.3 under Wine 10. SHA-256 of `CW-X-Ray.exe` was `8623a2ee2a47c46f2723a6609c1dc428768a46a71e5c7cdede7a66bf9a362075`. Band cleaning and the weak-station search were active.
* [CW X-Ray for Linux](https://ra3co.com/cwxray/#linux) 1.5.0-beta.1 x86-64. SHA-256 of `bin/cwxray` was `cdc0a2a5bd725d740c6ad78f4f29907f166740bc9f05e40338760ff7965f6067`. Both builds used their bundled data, CQ-only output and three decoder threads with uploads off.
* [UberSDR receiver release](https://github.com/madpsy/ka9q_ubersdr/releases/tag/latest), `cw-decoder_amd64`. This asset can change. SHA-256 was `dbabc9f932c3635b4bf7bd3f0c4ce00e0fab744abe7eb9cc9d687f7382b5aee7`.
