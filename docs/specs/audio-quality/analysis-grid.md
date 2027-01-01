# Stereo analysis comparisons for a fixed build

**2027-01-01 UTC, Q01, Q02 and Q17.** The [runner](../../../tests/quality_matrix.py) measures generated inputs only. The shipping analyzer still emits just `ae7.analysis.v1`. A [separate executable](../../../tests/energy.blood.in) exposes each energy as three unsigned 32-bit limbs, low limb first. It is built with production reader and accumulator sources, with no ALSA import. It is never installed. Success here says nothing about converter accuracy, analog level, a processed signal, actual listening or distribution approval.

## Trial order

Use headerless, interleaved signed FL and FR samples with little-endian encoding. Write 16-bit samples in two bytes and 24- or 32-bit samples in four. Sign-extend the 24-bit sample in the low bits. Let S be two raised to one less than the signed bit depth. Use the exact same bytes for both programs.

1. Two silent S16 frames at 48000 Hz, exactly eight zero bytes.
2. 960000 S32 frames at 96000 Hz, each (−S, S−1).
3. For each rate 44100, 48000, 88200 and 96000 Hz, then each width 16, 24 and 32 in that order, run the following two cases in succession. The tail case repeats (−S, 0), (S−1, 1), (−1, 2), (0, −S/2) 1024 times and ends with (3, −7). The maximum-duration case repeats (−S, S−1) for ten seconds less one frame and ends with (1, −1).

Run each executable as a subprocess with an empty environment in the temporary input directory and a five-second timeout. The [reference](../../../tests/analysis.py) unpacks every word, forms the exact integer sum of squares for each channel and checks the schema, labels, signed counts, peak, silence and RMS. Compare nonzero readings against 60-digit Decimal calculations to within 0.000001 dB, before any rounding for storage. Check every returned energy bit separately. Require unchanged input and no new file in its directory. The device and socket checks use the [independent traces](evidence.md#offline-analysis).

## Observations

Both runs used Linux x86-64 7.0.0-56-generic, Python 3.12.3, Blood 0.0.29, generic Clang 19.1.1 and ALSA 1.2.11 on the device-free account. Both were working trees based on `a335263a24e2bcba4924aaa072b1a1ad988c5198`. The first command ran 06:59:53–07:00:14 UTC. The second ran 07:01:47–07:01:58 UTC after improving a build error message and its test. Each checked **26 files and 9298166 stereo frames** per executable. All 52 channel energies matched. Both silence readings were unavailable per channel. For the 100 numeric level fields, a separate 70-digit calculation from the counts gave a maximum difference below 0.000000000485 dB after the stored values were rounded to the nearest billionth of a dB. This is a digital comparison on specific inputs. The extra digits are for comparison only.

| Case | FL energy, squared counts | FR energy, squared counts |
| --- | ---: | ---: |
| S32 full endpoints, 96000 Hz | 4.4272185776902924e+24 | 4.427218573567124e+24 |
| S32 changed last frame, 96000 Hz | 4.427213966004274e+24 | 4.4272139618811097e+24 |

The stored [negative tests](../../../tests/quality_matrix_tests.py) change a single unit of energy without changing the level, corrupt counts and levels, remove or repeat a trial, reverse the channels, change either binary, inject private markers, break output and test a missing compiler. The first test returned 2 because the command was absent. Buffered output on a full device returned 120. A missing compiler initially gave the same error as a bad record. Explicit report delivery and a distinct build error fixed those cases. All five tests passed. The measure command fails at the first comparison error and names the case number. Keep any failure with the run instead of inferring unobserved readings.

| Item | SHA-256 |
| --- | --- |
| [Working inputs](../progress.md#inputs-and-offline-verification) before the diagnostic fix | `336d272c63be6e2360bb560fda96f894134fe286a25dca14500a1639ac558c79` |
| Working inputs after the fix | `73c0dbbd8b48df8348684b9b82556dcbc6569f55b9d954cd62903058384a9739` |
| CLI, both runs | `716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8` |
| Energy probe, both builds | `344811c0493c92b32ea1f3ce5af3cbc70aaa374eacbb99b37596685e9121cb51` |
| Both 12187-byte reports | `3fb622467c01f3ab30898087bf35f64645c1c328b2c528c8293309210c9b7424` |

The local reports `build/analysis-grid-6343963f-d6ca-43a0-a929-51dfaa525d05.json` and `build/analysis-repeat-67d93309-df51-45a1-840d-34e8eba433df.json` matched byte for byte. The CLI and the independent desktop command also matched their pre-test executables. The linked receiver fixture built with symbols differed in build ID, temporary paths and debug data. Its 753664-byte executable code section matched with SHA-256 `6d6ce1aa884937d993339701a4b277f53139d324828319a02d6a0f233f3a98e2`. The 25 CLI and 12 optical tests passed. Keep the receiver out of any binary reproducibility or hardware claim.

## Reproduce and check

Run from the checkout as an ordinary user on a host without accessible sound devices. Use a fresh private file. Verify the executable identifiers independently. The hashes below reproduce the measured comparison, including the non-shipping probe.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/ae7
python3 -B tests/quality_matrix_tests.py -f
grid=$(mktemp build/analysis-grid-XXXXXXXX)
python3 -B tests/quality_matrix.py --measure >"$grid"
sha256sum build/ae7 "$grid"
python3 -B tests/quality_matrix.py --check \
  716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8 \
  344811c0493c92b32ea1f3ce5af3cbc70aaa374eacbb99b37596685e9121cb51 <"$grid"
```

The checker reads one bounded report on stdin. It uses multiplicities of the short pattern to recompute all counts, energies and levels without executing the programs. Check the raw report hash independently to detect changes inside a numerical tolerance. Exit 0 means a complete match, 1 means a stale or mismatched comparison and 2 indicates invalid input, tool failure or an unwritable report. No comparison authorizes distribution. Establish source identity, history, exact packages and native coverage separately under the [distribution protocol](measurement.md#distribution).
