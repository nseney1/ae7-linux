# Remeasure the final integers

**2027-01-01 UTC.** These Q09 checks use the non-shipping [stereo meter](../../../tests/loudness.blood.in), [target experiment](../../../tests/target.blood.in) and [linked dynamics fixture](../../../tests/dynamics.blood.in) after `06eb5275624c8a771d9a2af86397fe328842de8d`. The only input is locally generated diagnostic stereo. No reference recording, file output, automatic gain, listening result or new CLI operation is involved.

## First failures

* A 19200-frame request for the lower target initially returned 1 and no report. The same test failed with an independent rounded oracle in place. It now returns the achieved reading, the error and an explicit refusal to qualify a ceiling.
* The earlier [peak fixture](../../../tests/peaks.py) returned success for 4097 frames with a cancellation injector armed for the second signal poll after the source closed. It had no such poll inside reconstruction, so the injector never delivered the signal. The expanded test method now checks at least every 1024 frames and again before reporting. The process exits 1 with no summary in this case. The [combined reference](chain.md) uses the same cancellable loop. Earlier costs for that fixture still refer to the earlier executable.
* An instantaneous compressor failed a 0.00001 full-scale amplitude screen at an empty bin. The base-rate result was 0.0452516323. The experiment keeps that failure and tests the original tolerance at denser grids. No anti-aliasing optimization is enabled.

## Two passes

The first pass uses [complete 48 kHz hops](meter-comparison.md) and the same experimental integrated gate as Q04. In this fixture the explicit target is between −120 and 0 LKFS, the comparison limit is greater than zero and at most one in peak fraction, and the only action is observation. Report target minus input as a request in dB. A positive request, unavailable level, unresolved gate, silence or insufficient duration permits no candidate. Do not read an oracle in those cases.

For an explicit attenuation, apply the one common scale to S16 exactly once and round ties to even. The [independent calculation](../../../tests/loudness.py) uses direct-form I, compensated power sums and a 50-digit decimal gain from the independently calculated first reading. Compare every integer before measuring the resulting programme and both sample and finite reconstructed maxima. The independent peak test scatters the complete convolution. Level tolerance is 10⁻⁸ LU and peak fraction tolerance is 10⁻¹¹. A different last word, short or long reference, repeated action, invalid shape, unknown method or interruption fails the comparison. **All outcomes remain unqualified.**

* With one 400 ms block, a target of −30 LKFS yielded −30.001092. A −90 target on a quieter input left no qualifying output block. The latter has no numeric error to report.
* Two plateaus with 5 and 12 hops at peak counts 16384 and 8192 started at −12.614366 LKFS. A −68 target retained 5 of the original 14 blocks and yielded −65.476379 LKFS. The difference was +2.523621 LU. Neither another correction nor a gain increase follows.
* Two extra FR counts of 16384 after a complete FL block were outside the integration grid. They still contributed to the final peak. With a target of −25 LKFS, sample peak was 0.158936 and the finite reconstructed peak was 0.201561. A proposed limit of 0.18 failed the second check. A still lower comparison limit failed on the integers. A result below both limits would leave the [unknown allowance](peak-budget.md) unresolved.

## Nonlinear products

The [diagnostic test](../../../tests/dynamics.py) uses the specified −20 dBFS threshold, 4 to 1 ratio, 6 dB knee and no makeup. For a memoryless test set attack and release to zero. Sample a periodic analytic cosine over exactly 5 ms at four densities with a common phase origin and input amplitude 0.8. Evaluate the gain law at each point. Compute the complex Fourier coefficient by direct summation and double its magnitude for these interior bins. Compare with an independent piecewise amplitude law evaluated on 64× and 128× grids. This isolates selected baseband coefficients under an ideal periodic low pass. It includes no finite upsampler or downsampler and adds no filter delay. It does not establish a practical resampling ratio or cover the entire spectrum.

The input is 15800 Hz. Its third harmonic is 47400 Hz, folding onto 600 Hz at 48000 Hz. The dry input had less than 10⁻¹² amplitude in that bin. Across the four cases the fundamental stayed within 10⁻⁶ of the finer-grid result.

| Grid relative to 48 kHz | 600 Hz amplitude | 15800 Hz amplitude |
| --- | ---: | ---: |
| 1× | 0.0452516323 | 0.1990790271 |
| 2× | 0.0000006091 | 0.1990792353 |
| 4× | 0.0000010045 | 0.1990792225 |
| 8× | 0.0000009829 | 0.1990792204 |

The 64× and 128× reference magnitudes at 600 Hz were 1.32 × 10⁻¹⁰ and 1.09 × 10⁻¹¹. Higher density did not consistently lower the residual. The two references are numerical checks on these bins only.

A separate 3800 and 5800 Hz two-tone test, each at 0.4, produced 0.0261469 at 1800 and 7800 Hz, 0.00487533 at 11400 and 17400 Hz, and 0.0307082 at 13400 and 15400 Hz. Each was below 10⁻¹² in the dry signal. The low-frequency test used a 50 Hz sine at 0.8 on FL and a 1000 Hz cosine at 0.01 on FR with 1 ms attack and 10 ms release. In the second 20 ms period FR had 900 and 1100 Hz components of about 0.000208665 each, below 10⁻¹² with FL silent. The cross-product check showed the same instantaneous multiplier on both channels. The shared multiplier also modulated the quieter signal. No preference or audibility can be inferred.

## Matched costs

The measured builds on 2027-01-01 UTC were the segment and target meter `d388d60de7cb3eb6ac24deb8e48951ed7efe6d741face03380d6775eebadb30a`, dynamics fixture `9ac7ef799407acedf4caeea2466a54fcf1818d61f11bf3c3ae6b5d17d73205d4` and resource probe `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f` by SHA-256. Mint 22.3 on Linux 7.0.0-56-generic, i9-9900K, 16 available CPUs, CPU 0 reporting powersave, generic Blood 0.0.29, Clang 19.1.1, Python 3.12.3. One-minute load was 5.17 and 4.98 at 05:32:56 and 05:33:18 UTC. The build excludes ALSA imports. No transfer or stream counters changed.

Each row is **control / trial**, 30 alternating pairs after two separate warm-ups. Time in ms includes startup and teardown, file or argument input, comparison, signal calculations and reporting. CPU is child user and system time. Δ is the median paired difference. MAD is median absolute deviation. Elapsed uses a monotonic clock and nearest-rank p95. Linux VmHWM gives the highest process peak RSS. Parent-side oracle generation, Fourier analysis and post-run verification are outside timing.

* The first six rows give the input frame count. Compare the first meter pass with the observation trial. Rejected requests need no second pass. An eligible request includes the extra oracle read and full final checks. Source, independent answer and rounded result each use up to 1920000 payload bytes. The ten-second stimulus measured −25.000253 LKFS after rounding with all 97 blocks retained.
* The last four rows compare the same number of analytic points through unity and instantaneous compression. The two traces have different serialized lengths, for example 90029 and 119265 bytes at 8×. The timing includes parsing and returning traces. A real resampler and its phase, delay and filter work are outside this comparison.

| Input or grid | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Maximum peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| one 1 | 0.707 / 0.709 | 0.007 | 0.016 / 0.018 | 0.919 / 0.901 | 0.947 / 0.922 | 2660 / 2656 |
| increase 19200 | 0.973 / 0.972 | 0.003 | 0.019 / 0.016 | 1.144 / 1.190 | 1.150 / 1.202 | 2752 / 2748 |
| tone 19200 | 1.030 / 3.975 | 2.950 | 0.038 / 0.039 | 1.286 / 4.878 | 1.351 / 5.113 | 2740 / 2884 |
| tail 19202 | 1.008 / 3.919 | 2.919 | 0.041 / 0.035 | 17.156 / 16.437 | 52.807 / 20.896 | 2752 / 2888 |
| gate 81600 | 1.907 / 14.386 | 12.465 | 0.050 / 0.105 | 2.299 / 14.894 | 2.414 / 15.659 | 3000 / 3620 |
| full 480000 | 7.630 / 80.961 | 73.314 | 0.091 / 0.324 | 8.128 / 84.943 | 8.196 / 112.243 | 4556 / 8296 |
| grid 1× | 0.776 / 0.792 | 0.017 | 0.019 / 0.014 | 1.026 / 1.045 | 1.037 / 1.055 | 2592 / 2608 |
| grid 2× | 0.878 / 0.898 | 0.022 | 0.021 / 0.010 | 1.164 / 1.146 | 1.218 / 1.178 | 2624 / 2624 |
| grid 4× | 1.097 / 1.162 | 0.067 | 0.020 / 0.020 | 1.384 / 1.580 | 1.398 / 1.581 | 2692 / 2692 |
| grid 8× | 1.545 / 1.655 | 0.120 | 0.040 / 0.051 | 2.115 / 2.365 | 2.166 / 2.460 | 2820 / 2820 |

Total counters were 141357 minor faults, zero major faults, 682 voluntary and 148 involuntary switches. The large elapsed observations on the two-frame tail affect both the control and trial. The cause is unknown. One host and one set of 30 pairs per case do not establish rare tails or portable performance. Local report `build/target-pairs-e036ce51-d364-436c-938e-852f80ad1c82.json`, SHA-256 `0139293391bf0ea97e0496a6c418a6ad55301a70643ccee792bd2656b84e6a42`.

## Reproduce

Run from the source root in the isolated account. Preserve each run separately. Use only generated inputs.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/analysis_io.so build/pcm.so
python3 -B tests/peaks.py
python3 -B tests/loudness.py
python3 -B tests/dynamics.py
python3 -B tests/render.py
PYTHONPATH=tests python3 -B - <<'PY'
from pathlib import Path
import hashlib, json, os, struct, tempfile, time
from analysis_cost import BUILD, measure
from dynamics import probe, instantaneous
from loudness import signal, candidate, final_peaks, reference
from quality_cost import build, compare, sha

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    meter = build(root, "loudness")
    (root/"dyn").mkdir()
    dyn = build(root/"dyn", "dynamics")
    data = dict(meter=sha(meter), dynamics=sha(dyn), probe=sha(BUILD/"pcm.so"),
                start=time.time(), load=os.getloadavg(), rows=[])
    for case, raw, target, limit, reason in (
        ("one", bytes(4), -30, 1, "too short"),
        ("increase", signal((4,0,512)), -12, 1, "gain increase"),
        ("tone", signal((4,16384,0)), -30, .9, "unqualified allowance"),
        ("tail", signal((4,8192,0))+struct.pack("<hhhh",0,16384,0,16384), -25, .18,
         "reconstructed overshoot"),
        ("gate", signal((5,16384,0),(12,8192,0)), -68, 1, "unqualified allowance"),
        ("full", signal((100,8192,2048)), -25, 1, "unqualified allowance")):
        (root/"source").write_bytes(raw)
        before, words = candidate(raw,target)
        (root/"oracle").write_bytes(words or b"")
        n = str(len(raw)//4)
        if words is not None:
            after = reference(words)["integrated"]
            sample_peak, peak = final_peaks(words)
        def reading(row, expected):
            assert [row["absolute"],row["used"]]==list(expected[:2])
            if expected[2] is None:
                assert row["value"] is None
            else:
                assert abs(row["value"]-expected[2])<1e-8
        lines = {}
        def sample(name):
            args = (["analyze","pcm","source","48000","S16_LE",n] if name=="control" else
                    ["target",n,str(target),str(limit),"observe"])
            line, metrics = measure(root,raw,meter,args,lines.get(name))
            assert (root/"oracle").read_bytes()==(words or b"")
            if name not in lines:
                row = json.loads(line)
                reading(row["integrated" if name=="control" else "before"],before)
                if name=="trial":
                    assert row["qualified"] is False and row["reason"]==reason
                    if words is None:
                        assert row["verified"]==0 and row["after"] is None
                    else:
                        reading(row["after"],after)
                        assert row["verified"]==int(n) and row["sample_peak"]==sample_peak
                        assert abs(row["estimated_peak"]-peak)<1e-11
                lines[name] = line
            return metrics
        row = compare(30,case+" "+n,sample)
        row.update(result=json.loads(lines["trial"]),source=hashlib.sha256(raw).hexdigest())
        data["rows"].append(row)
    (root/"source").write_bytes(b"")
    for factor in (1,2,4,8):
        points = probe(factor)
        values = [str(x) for pair in points for x in pair]
        lines = {}
        def sample(name):
            dry = name=="control"
            settings = ["fixed",0,1,0,0,0,0] if dry else ["compress",-20,4,6,0,0,0]
            args = [*map(str,settings),*values]
            line,metrics = measure(root,b"",dyn,args,lines.get(name))
            if name not in lines:
                density = json.loads(line)
                assert len(density)==4*len(points)
                for i,(x,_) in enumerate(points):
                    g,y,r,p = density[4*i:4*i+4]
                    assert abs(y-(x if dry else instantaneous(x)))<1e-12
                    assert r==0 and p==abs(x) and g<=0
                lines[name] = line
            return metrics
        row = compare(30,f"grid {factor}×",sample)
        row.update(report_bytes={k:len(v) for k,v in lines.items()})
        data["rows"].append(row)
    data.update(end_load=os.getloadavg(), end=time.time())
    print(json.dumps(data))
PY
```
