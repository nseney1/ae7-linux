# Echo on a known clock with a changing path

**2027-01-01 UTC, after `08d7f68d7a900a4ca07b6bafad576d0bea44c11e`.** Q14 used short generated integer sequences, an exact time relationship, explicit overlap labels and a known path-change boundary. There is no input for speech or a recording and no sample output. The trial has no ALSA imports. It cannot detect double-talk in a room or establish intelligibility, acceptable residuals, real delay, physical source, privacy permission or a production canceller.

The [Speex manual](https://www.speex.org/docs/manual/speex-manual/node7.html) describes the reference and clock problem. [Ma, Wang and Su](https://arxiv.org/abs/2611.33689) v1 of 2026-11-25 is research on estimating delay during overlap. Neither their implementation nor their data were used. The [P.835 register](https://www.itu.int/rec/T-REC-P.835/en) checked 2027-01-01 lists July 2026 in force and the 2003 version and its corrections superseded. The [current recommendation](https://www.itu.int/ITU-T/recommendations/rec.aspx?rec=p.835) is for subjective tests of speech systems with noise suppression. There was no listener or P.835 test. Only original mathematics and generated fixtures enter this comparison. Reading a description grants no permission to acquire or reuse assets.

## Failure sequence

1. The first adaptive and corruption requests both returned `invalid trial`. The earlier one-tap case continues to reject multiple paths.
2. The new trial agreed with Python, but the original and adaptive reports both timed out at two seconds with a full pipe and SIGINT at entry to write. The signal mask outlived computation. End the cancellation scope before writing so both now terminate by SIGINT. The first attempt to interrupt during calculation returned success because there was no matching fault. The [OS fixture](../../../tests/analysis_io.c) now raises SIGINT at the 41st cancellation read. That case returns 1 with `canceled by signal 2` and no output. The existing analyzer tests also passed. A failed output to `/dev/full` gives `output failed`.
3. A delay test first lacked `lag`. The program now reports the strongest signed correlation only on far-only training windows and rejects a tie or no excitation. The first run of 300 timed pairs then showed a worse result on clipped input. An additional diagnostic test failed on missing `low4`. The second run adds the error split, peak, bias and interval counters. All shared fields of all nine windows in every paired case matched the initial observations.

Withheld comparison, retention and last-frame revocation each fail without a summary or side file. The comparison also stops for a changed source, route, clock identity, missing tick, repeated frame, one-sixteenth frame jump, progressive drift or missing last reference frame. Those faults are injected into the known render position and checked before updating the estimator. Physical consent is outside this model. There is no export operation. See [separate destination interruption tests](private-delivery.md) for the dry file boundary.

## Method

The [serial Blood trial](../../../tests/adaptive.blood.in) uses 48000 frames/s, eight windows of W frames and a 257-frame tail. W is 2048 or 48000, giving 16641 or 384257 frames. Use seeds 103 and 271 independently. Advance x by (1664525x + 1013904223) modulo 2³² each frame. The first window has no far signal. Thereafter the high bit selects −1 or 1. Construct an echo by delayed signed addition. The path changes at the start of window 5, counting from zero.

| Path | Delay in frames and signed level in counts |
| --- | --- |
| A | (3, 2048), (8, −1024), (17, 512), (23, 256) |
| B | (5, −1536), (12, 768), (21, 384), (28, −192) |
| Late variant of B | Also (41, 1024), outside the estimator |

Window 0 is near-only. Windows 1 and 5 are far-only training. Windows 2, 4, 6 and the tail are held-out far-only checks. Windows 3 and 7 contain both signals. The near signal is ((313i + seed) modulo 4096) − 2048. During overlap add 1536 times the three-frame-delayed far signal to the **wanted** input. Adapting on that interval can absorb wanted content, even with exact clock alignment.

Use a 32-tap row r of the most recent far signs and coefficients c in units of 1/65536 count. Compute y = c·r. Subtract the prediction y/65536 rounded to nearest with ties away from zero. Only after prediction, on a training frame, add r times the integer truncation toward zero of (65536 × observed − y)/64 to c. The denominator is twice the row energy. Wait for a complete nonzero history before training A. B uses the full history. For delay, the absolute inner products between the observed training sequence and each delayed reference can be compared directly because all reference norms match. No time shifting or resampling follows from that observation.

Dry bypasses prediction. The candidate freezes the weights on held-out windows. Two negative controls keep the old path through the shift or continue adapting on overlap. Every mode runs the same generator, time and identity checks, cancellation, scoring and report. A signed 42-value history, 32 coefficients and 32 correlation sums use 848 bytes of numeric storage apart from dispatch, window statistics and report buffers. Coefficients beyond ±16384 counts fail. Even bounding error by 524288 + 3584 + 3904 + 1024 counts and the weighted sums by four times the squared energy gives 54504161280000000 per window, within signed 64-bit range.

The [Python reference](../../../tests/restoration.py) scatters the two full paths independently, uses unbounded integers, reverses coefficient order and compares every report field. No clean signal enters the estimator or the update. Compute the sum, squared error E and maximum absolute error against the unmodified near signal. For the two broad spectral weights, sum squared adjacent sums and differences of error, including a zero outside either end. These give four times the energies weighted by cos²(πf/48000) and sin²(πf/48000). Python uses twice E plus or minus twice the lag-one inner product. Their sum must be 4E even on the odd tail. The filters overlap and give no speech score.

## Results

Seed 103, W = 2048. First training found lag 3 with inner product 4080896. After the path change it found lag 5 with −3164928. Squared errors over the first 128 frames of training were 332643907 and 362831567. Both last 128-frame errors were zero. For both seeds the uncorrupted held-out windows, near-only input and tail agreed exactly in integer counts. This result requires the known clock, bounded path, training intervals and generated signs.

After the shift, seed 103 gave 6560022528 dry squared error on the first held-out far-only window, 17781424128 with the old learned path and zero with retraining. Seed 271 gave 6232965120, 18395725824 and zero respectively. Learning during overlap gave 5665284811 error on the first overlap and 7488535337 on the next far-only window for seed 103. A correct dry reference and a lower measured total are insufficient to establish near-end preservation.

| Window 7, seed 103 | Raw E | Output E | RMS error | Peak error | Mean error | Low × 4 | High × 4 | Tail E |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Known path | 6431735808 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Extra late tap | 8602812416 | 2857662891 | 1181.2465 | 2789 | 0.2017 | 5572809996 | 5857841568 | 364209207 |
| Noise step | 7664795648 | 1140850688 | 746.3618 | 1024 | 0 | 1703936 | 4561698816 | 0 |
| Clipped | 4290997281 | 4999051425 | 1562.3518 | 4893 | 13.8384 | 10952320718 | 9043884982 | 0 |
| Missing span | 6462981432 | 125897016 | 247.9378 | 5585 | 0.8633 | 294965748 | 208622316 | 0 |
| Stale path | 6431735808 | 17315102720 | 2907.6864 | 6720 | 10.6875 | 33684070400 | 35576340480 | 2205454336 |
| Adapt on overlap | 6431735808 | 5792655266 | 1681.7981 | 4257 | 16.2344 | 12593622090 | 10576998974 | 703112293 |

E is a sum in squared counts. RMS, peak and mean use counts. The late echo leaves error even in the tail. Alternating noise rose from 256 to 1024 counts at the midpoint, increasing the last 128-frame error energy sixteenfold over the first 128. Clipping the observation to ±1500 changed 1227 values and **increased error after subtraction**. Setting offsets 71 through 86 to zero left all error on those 16 frames. Noise, clipping and the gap were separate tests. None were repaired. The largest estimated output magnitude among these ten timed trial cases was 6720 counts. No trial output crossed an S16 endpoint. No acoustic, reconstructed-peak or loudness measurement is claimed.

## Cost and repetition

The following table shows dry / trial for the revised run. Each row uses 30 alternating pairs after two warm-up pairs. The labels include policy, case, seed and W. Time in ms includes the child process from startup through reporting. CPU is user plus system, Δ is median paired CPU difference, MAD is median absolute deviation and p95 is nearest rank elapsed time. Maximum peak is the largest Linux VmHWM. Compare only within a row. No per-period timing, rare scheduler bound or portable speed claim follows from a process sample. No automatic selection follows from a faster incorrect control.

| Policy, case, seed and W | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Maximum VmHWM KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| freeze bound 103 / 2048 | 1.188 / 2.210 | 1.032 | 0.034 / 0.030 | 1.416 / 2.433 | 1.464 / 2.609 | 2484 / 2484 |
| freeze late 103 / 2048 | 1.156 / 2.182 | 1.021 | 0.022 / 0.022 | 1.411 / 2.424 | 1.469 / 2.429 | 2484 / 2484 |
| freeze noise 103 / 2048 | 1.162 / 2.175 | 1.018 | 0.029 / 0.023 | 1.370 / 2.543 | 1.441 / 3.384 | 2484 / 2484 |
| freeze clip 103 / 2048 | 1.160 / 2.174 | 1.027 | 0.026 / 0.019 | 1.394 / 2.374 | 1.421 / 2.389 | 2484 / 2484 |
| freeze gap 103 / 2048 | 1.133 / 2.143 | 1.017 | 0.018 / 0.026 | 1.362 / 2.730 | 1.404 / 3.281 | 2484 / 2484 |
| stale bound 103 / 2048 | 1.111 / 2.007 | 0.893 | 0.005 / 0.012 | 1.275 / 2.177 | 1.497 / 2.199 | 2484 / 2484 |
| unfrozen bound 103 / 2048 | 1.120 / 2.313 | 1.191 | 0.012 / 0.018 | 1.251 / 2.530 | 1.287 / 2.553 | 2484 / 2484 |
| freeze bound 271 / 2048 | 1.137 / 2.192 | 1.049 | 0.017 / 0.025 | 1.413 / 2.436 | 1.473 / 2.642 | 2484 / 2484 |
| freeze bound 103 / 48000 | 11.667 / 35.492 | 23.874 | 0.050 / 0.096 | 12.872 / 37.159 | 12.946 / 58.193 | 2484 / 2484 |
| freeze late 271 / 48000 | 11.700 / 35.697 | 24.036 | 0.045 / 0.176 | 12.080 / 38.374 | 12.258 / 38.473 | 2484 / 2484 |

Both runs were on the same Mint 22.3, Linux 7.0.0-56-generic, i9-9900K, 16-CPU, powersave host. Blood 0.0.29 generic with Clang 19.1.1, Python 3.12.3, profiler SHA-256 `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f`. Each run checked 54098520 simulated frames over 300 measured pairs. Warm-ups are retained separately. The profiling fixture observed no stream calls.

* **Initial run, 05:59:24–05:59:32 UTC.** One-minute load 4.03 to 4.03. Minor faults 57968, major zero, voluntary switches 602, involuntary 132. Executable `49b3e3233041c21205f5dd6292595558ed3ec3ab89c5bf2a893b98632b693d4c`, reference `29095d02d17bf04c66e0f008f6899456f8d3447ee73f0fbc79203e890c8c5ddc`. The long known path added 27.237 ms median paired CPU and reached 38.940 ms elapsed, with maximum peak 2480 KiB. Local observations `build/echo-pairs-e33d930e-3a4d-481f-abbc-63b6b2be5e2d.json` SHA-256 `e4efadded872c066a53affc146541b55566c793afc4e0ed10abb6d6ade318c89`.
* **Revised run, 06:00:44–06:00:53 UTC.** One-minute load 4.31 to 4.21. Minor faults 58685, major zero, voluntary switches 601, involuntary 127. Executable `62e6b152983100c3c6af83d034bb594cfb753585f9a3487d5048aad4e688b4e3`, reference `fd1c66408053356440dda91d10964663699e2cdf17e96706c81730cd0fc9cc94`. The long known path added 23.874 ms median paired CPU, with a longer 58.193 ms outlier. The added diagnostics changed work in both modes. Local observations `build/echo-final-9c790e1a-a2f8-4237-939d-ac85626f851b.json` SHA-256 `fb284580cbc9df73f770d4ffad23eb3be182b5012a3d4062be5e4daad769e663`.

Use an isolated ordinary account with no sound devices. The final command prints the revised report with individual observations.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/analysis_io.so build/pcm.so
python3 -B tests/restoration.py
PYTHONPATH=tests python3 -B - <<'PY'
from pathlib import Path
import json, os, tempfile, time
from analysis_cost import BUILD, measure
from quality_build import ROOT, build
from quality_cost import compare, sha
from restoration import echo_reference

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    binary = build(root,"restoration")
    (root/"source").write_bytes(b"")
    data = dict(binary=sha(binary), probe=sha(BUILD/"pcm.so"),
                reference=sha(ROOT/"tests/restoration.py"),
                start=time.time(), load=os.getloadavg(), rows=[])
    cases = [("freeze",c,103,2048) for c in ("bound","late","noise","clip","gap")]
    cases += [(s,"bound",103,2048) for s in ("stale","unfrozen")]
    cases += [("freeze","bound",271,2048), ("freeze","bound",103,48000),
              ("freeze","late",271,48000)]
    for strategy,case,seed,size in cases:
        expected = {s:echo_reference(s,case,seed,size) for s in ("dry",strategy)}
        lines = {}
        def sample(name):
            method = "dry" if name=="control" else strategy
            args = ["adaptive",method,case,str(seed),str(size)]
            line,stats = measure(root,b"",binary,args,lines.get(name))
            if name not in lines:
                assert json.loads(line)==expected[method]
                assert not any(expected[method][k] for k in ("qualified","retained"))
                lines[name] = line
            return stats
        row = compare(30,f"{strategy} {case} {seed} / {size}",sample)
        row.update(bytes={k:len(v) for k,v in lines.items()},
                   detail=json.loads(lines["trial"])["windows"])
        data["rows"].append(row)
    data.update(end_load=os.getloadavg(),end=time.time())
    print(json.dumps(data))
PY
```
