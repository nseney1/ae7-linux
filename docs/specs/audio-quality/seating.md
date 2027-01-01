# Testing correction on unseen placements

**2027-01-01 UTC.** This experiment after `a3e6c003151e7fdfbae2f104501963b4022d3e5f` uses invented response curves. It has no input for a personal measurement or a preset. It does not change any mixer value. The [owner's setup](../../headphone-quality.md) is the original DT 1990 PRO 250 Ω with Dekoni Audio Elite Velour pads and the inner SB1521 3.5 mm socket. The only test equipment reported is the headphones. Pad wear, fit, seal, electrical output and acoustic response still require separate evidence. No listening level, correction or physical support follows.

## Experiment

The earlier [seven-band test](../../../tests/headphone.py) examined a moving null and an overfit. The first new uncertainty request returned `unknown trial`, the final impulse and fitted processing requests returned `invalid trial`, and requesting one method for benchmarking fell through to the test runner's usage error. The new [fit study](../../../tests/seating.py) and [word comparator](../../../tests/seating.blood.in) have separate public subprocess tests.

The synthetic target is flat at zero deviation. The nominal test curve is a sum of two broad positive Gaussians at 33 equally spaced frequencies from DC to Nyquist. Keep paired ears together. Five training placements carry offsets of −0.16, −0.08, 0, 0.12 and 0.16 dB, plus −0.05 dB left and +0.05 dB right. Three unseen placements have offsets of −0.12, 0.03 and 0.17 dB. Reject overlap, duplicates, missing placements, invalid ear labels, incomplete or nonfinite curves and invalid uncertainty. A label check cannot establish that the apparatus was connected correctly.

Use symmetric nine-tap FIRs with a center coefficient and three mirrored pairs at offsets 1, 2 and 4. Pair weights are nonnegative integers in units of 1/160, summing to at most 8 before mirroring. The center makes the total one. The simple fit allows only the pair at offset 2. The flexible fit examines all admissible triples. Removing the four-frame delay gives amplitude

```text
1 − sum over d of weight[d] × sin²(ω d/2) / 40
```

The continuous amplitude lies between 0.8 and 1. A narrow high-Q inverse and boost are both outside the family. Limit adjacent grid changes to 0.6 dB. Mask bands at or below −12 dB or with more than 1 dB total spread, including the ±0.05 dB training uncertainty. Require zero change there within 10⁻¹² dB. Minimize the squared error of the mean in dB divided by one plus the squared spread, plus 0.05 times the squared correction. Average over frequencies. Use the lowest weight tuple to break ties.

For each validation ear and placement let x be the measured deviation, c the correction and u the uncertainty radius, all in dB. The nominal benefit per frequency is x² − (x + c)². Its exact minimum on [x − u, x + u] subtracts 2u|c|. Require at least 0.25 dB² mean improvement **for every ear of every held placement**, even at that bound. Reject increased imbalance over the allowed interaural interval, extra delay beyond four frames or lost peak margin. These thresholds are synthetic falsification controls. They have no perceptual calibration.

## What failed

| Synthetic validation | Dry MSE | Simple MSE | Flexible MSE | Outcome |
| --- | ---: | ---: | ---: | --- |
| Stable, ±0.1 dB | 1.123178 | 0.086755 | 0.055535 | Both fit the invented responses |
| Same data, ±0.5 dB | 1.123178 | 0.086755 | 0.055535 | Worst lower improvements −0.065244 and −0.032214 dB². Reject both |
| One held ear becomes flat | 0.871322 | 0.222389 | 0.171099 | Worst nominal changes −0.982791 and −0.831645 dB². Reject both despite the average |

Errors are in dB². The [independent check](../../../tests/headphone.py) rebuilt the complex response from the coefficients, verified endpoint errors, and required identical training losses and selections across those three scenarios. Moving deep nulls and inconsistent positions forced a dry fit. Unilateral correction, extra delay and a forced headroom loss failed distinct checks.

## Realized signal

The [Blood experiment](../../../tests/seating.blood.in) takes generated S16 stereo, widens to a signed integer sum, divides once, rounds ties to even and retains N aligned frames with zero extension. Peak numerator magnitude is bounded by 5242880. Dry skips filtering and rounding. The [independent test](../../../tests/filter.py) scatters the full integer convolution before cropping. It uses integer quotient and remainder for rounding. Compare every final word and independently check reconstructed peaks before and after on both channels. Four rates, both signed endpoints, one frame, a pulse at the final frame, incomplete blocks, changed oracles, malformed weights, oversize sums and interruption are exercised.

A nonnegative unity-sum filter cannot increase the maximum stored integer magnitude under this rounding rule. That proof does not cover reconstruction of the aligned, rounded words. A deterministic search with Python seed 178 found two seven-frame right-channel counterexamples, now retained explicitly. A separate large left-channel impulse makes the largest overall peak fall. Both right-channel peaks rise, so the comparator flags headroom loss even though the nominal fit looked favorable. The estimate compares like with like within 10⁻¹² full scale. The earlier [reconstruction uncertainty](band-model.md) remains. Every report stays unqualified.

At 48 kHz with the louder side falling from 32768 to 29901 in S16 count units, FR rose from 10.148058 to 10.278065 in the simple case and from 9.493270 to 9.615791 in the flexible case. The ten-second 96 kHz file with long silence also exposed a right-channel rise in both cases. The 4097-frame 88.2 kHz runs reduced the estimated peaks but still exceeded one in both channels. The first report had only a relative loss flag. A new test failed because the absolute flags were missing. The revised executable reports both per-channel comparisons to one and any relative loss. This cannot certify an analog peak or safe listening level.

## Process cost

The controls and trials share synthetic inputs and checking work. Compare each fit against dry validation in a separate Python process, then the selected filter against dry in the same disposable Blood executable. The first comparison includes Python startup, data generation, validation and scoring. The latter includes reading source and answer, comparison, reconstruction of the original and resulting words, and reporting. Each S16 stereo snapshot uses at most 3840000 bytes for 960000 frames. The word checker holds three such payloads and bounded reader and reconstruction scratch. The harness prepares answers, computes reference peaks and checks both files outside the timed interval. In the ten-second case the two nonzero sections are separated by zeros far beyond the finite impulse supports. The harness verifies the zero interior and analyzes each end independently.

Each row is **dry / test**, for 30 pairs in alternating order after two retained warm-ups. Filter labels give rate in Hz, frames and model. The seven-frame signals differ between methods so compare within each pair. Times are in ms. CPU includes child user and system time. Δ is median paired CPU difference, MAD is median absolute deviation, elapsed uses the monotonic clock, p95 is nearest rank, peak RSS is the maximum Linux VmHWM. The CPU, scheduler and interpreter costs are host-specific. Observations do not qualify a latency target or an algorithm change.

Mint 22.3, Linux 7.0.0-56-generic, i9-9900K, 16 available CPUs, CPU 0 reporting powersave, Blood 0.0.29 generic with Clang 19.1.1, Python 3.12.3. Both runs used fitter SHA-256 `cf802a94f6c13d956919730660200718e355ca170f9c861752ebec1205edfd7d` and profiling fixture `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f`. The disposable Blood executable has no ALSA imports. No device transfers were logged. Each run used 300 measured pairs and checked 115692600 stereo frames in its eight signal rows.

* **Initial run, 05:41:47–05:42:25 UTC.** Executable `e17b9f63dd1be3fef7db13ec3c39ff626e77845b0771aed298733bb3c6aa526b` reported relative changes only. One-minute load 3.58 to 3.87. There were 727139 minor faults, zero major faults and 618 voluntary and 370 involuntary switches. The simple and flexible ten-second cases cost an extra 12.075 and 12.472 ms median paired CPU. The simple trial's longest elapsed time was 341.710 ms. The longest flexible dry control took 443.070 ms. Flexible fitting reached 146.780 ms elapsed p95. Preserve these outliers even though the following run had shorter tails. Local report `build/seating-pairs-d765c07f-2a8f-419d-bc65-f950949dcc23.json`, SHA-256 `babe551915573f0186bd058111e966f6d00396d9e4cfd71dff3b727acb0f397e`.
* **Revised run, 05:43:24–05:44:00 UTC.** Executable `04f1a4e722cc6b6e61d88e55073388b49b52e45486e410aec989b902710c10a1`. The new per-channel flags identified both 88.2 kHz excesses. All previous fields, source and answer digests matched. One-minute load 3.49 to 3.21. There were 727799 minor faults, zero major faults, 612 voluntary and 395 involuntary switches. Local report `build/seating-revised-789fd2e4-6ea7-42ce-af41-8fe701d42332.json`, SHA-256 `a9668489f912ffae0f7bb2f49b79bc47128740550e4c67744622fdac00213213`. All rows below use this run.

| Fit or Hz / frames | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Maximum peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| fit simple | 49.140 / 49.725 | 0.796 | 0.740 / 0.764 | 52.148 / 54.217 | 53.111 / 54.578 | 18380 / 18348 |
| fit flexible | 48.700 / 57.541 | 8.778 | 1.145 / 1.427 | 54.472 / 77.208 | 55.377 / 88.218 | 18380 / 18340 |
| 44100 / 1 simple | 0.760 / 0.759 | 0.005 | 0.027 / 0.027 | 1.049 / 0.978 | 1.055 / 0.989 | 2628 / 2628 |
| 44100 / 1 flexible | 0.728 / 0.726 | -0.007 | 0.016 / 0.009 | 0.916 / 0.874 | 0.920 / 0.875 | 2628 / 2628 |
| 48000 / 7 simple | 0.709 / 0.717 | 0.014 | 0.013 / 0.020 | 0.869 / 0.888 | 0.877 / 0.901 | 2612 / 2612 |
| 48000 / 7 flexible | 0.695 / 0.704 | 0.001 | 0.009 / 0.010 | 0.870 / 0.858 | 0.891 / 0.874 | 2612 / 2612 |
| 88200 / 4097 simple | 2.163 / 2.203 | 0.046 | 0.041 / 0.055 | 2.395 / 2.489 | 2.443 / 2.632 | 2644 / 2644 |
| 88200 / 4097 flexible | 2.110 / 2.169 | 0.052 | 0.017 / 0.027 | 2.388 / 2.419 | 2.404 / 2.435 | 2644 / 2644 |
| 96000 / 960000 simple | 175.966 / 188.133 | 12.590 | 1.269 / 0.950 | 190.058 / 194.396 | 197.610 / 195.204 | 13844 / 13844 |
| 96000 / 960000 flexible | 176.471 / 188.436 | 11.981 | 0.987 / 0.712 | 219.245 / 206.825 | 235.004 / 214.214 | 13844 / 13844 |

## Repeat the revised run

Use the isolated ordinary account and generated test signals. The final command prints the complete paired observations.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/analysis_io.so build/pcm.so
python3 -B tests/headphone.py
python3 -B tests/filter.py
PYTHONPATH=tests python3 -B - <<'PY'
from pathlib import Path
import hashlib, json, os, struct, sys, tempfile, time
from analysis_cost import BUILD, measure
from filter import fit_reference, fit_peaks
from quality_build import ROOT, build
from quality_cost import compare, sha
from seating import study

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    binary = build(root, "filter")
    dry = b""
    (root/"source").write_bytes(dry)
    base = study("stable")
    data = dict(binary=sha(binary), probe=sha(BUILD/"pcm.so"),
                fitter=sha(ROOT/"tests/seating.py"), baseline=base,
                start=time.time(), load=os.getloadavg(), rows=[])
    for variant in ("simple","flexible"):
        lines = {}
        def solve(name):
            method = "dry" if name=="control" else variant
            args = ["-B",ROOT/"tests/headphone.py","--trial","fit-stable",method]
            line,stats = measure(root,dry,sys.executable,args,lines.get(name))
            if name not in lines:
                row = json.loads(line)
                assert row==json.loads(json.dumps(study("stable",method)))
                assert not row["qualified"] and row["dry_mse"]==base["dry_mse"]
                if method!="dry":
                    assert row[method]["weights"]==list(base[method]["weights"])
                lines[name] = line
            return stats
        data["rows"].append(compare(30,"fit "+variant,solve))
    for n,rate in ((1,44100),(7,48000),(4097,88200),(960000,96000)):
        for variant in ("simple","flexible"):
            weights = base[variant]["weights"]
            seq = ([8,5,9,8,7,2,-9] if variant=="simple" else [-9,-7,-9,-1,3,-2,6])
            pulse = b"".join(struct.pack("<hh",-32768 if i==3 else 0,x) for i,x in enumerate(seq))
            if n==1:
                raw = struct.pack("<hh",-32768,32767)
            elif n==7:
                raw = pulse
            elif n==4097:
                raw = b"".join(struct.pack("<hh",i*6397%65536-32768,32767-i*2953%65536) for i in range(n))
            else:
                raw = pulse+bytes((n-14)*4)+pulse
            (root/"source").write_bytes(raw)
            wet = fit_reference(raw,weights)
            def peaks(raw):
                if n<960000:
                    return fit_peaks(raw,rate)
                # Both signals have disjoint finite responses with zero interior.
                assert not any(raw[512:-512])
                return [max(a,b) for a,b in zip(fit_peaks(raw[:512],rate),fit_peaks(raw[-512:],rate))]
            expected = dict(control=peaks(raw),trial=peaks(wet))
            lines = {}
            def sample(name):
                target = wet if name=="trial" else raw
                (root/"oracle").write_bytes(target)
                steps = weights if name=="trial" else [0,0,0]
                args = ["fit",str(rate),str(n),*map(str,steps)]
                line,stats = measure(root,raw,binary,args,lines.get(name))
                assert (root/"oracle").read_bytes()==target
                if name not in lines:
                    row = json.loads(line)
                    assert row["verified"]==n and row["qualified"] is False
                    for key,ref in (("before",expected["control"]),("after",expected[name])):
                        assert all(abs(a-b)<1e-11 for a,b in zip(row[key],ref,strict=True))
                    assert row["above_unit"]==[x>1 for x in expected[name]]
                    assert row["headroom_loss"]==any(a>b+1e-12 for a,b in
                        zip(expected[name],expected["control"],strict=True))
                    lines[name] = line
                return stats
            row = compare(30,f"{rate} / {n} {variant}",sample)
            row.update(result=json.loads(lines["trial"]),source=hashlib.sha256(raw).hexdigest(),
                       oracle=hashlib.sha256(wet).hexdigest())
            data["rows"].append(row)
    data.update(end_load=os.getloadavg(),end=time.time())
    print(json.dumps(data))
PY
```
