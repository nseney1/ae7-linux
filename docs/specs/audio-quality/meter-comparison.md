# Stereo meter and conversion checks

**2027-01-01 UTC.** These tests extend the [earlier experiments](rendering.md) on the development branch through `c05e7db` plus the changes in this increment. They use temporary Blood executables and synthetic stereo. The [installed analyzer](../../commands.md#offline-analysis) retains `ae7 analyze pcm FILE RATE FORMAT FRAMES` and the same `ae7.analysis.v1` result. It has no resampler, spectrum or loudness output. No physical output, device, listening response or standards conformance was tested.

## First failures and checks

* **Q07.** The first explicit S16 request to the S32-only converter failed with `invalid fixture`. The [converter](../../../tests/resample.blood.in) now uses the validated integer snapshot and exact power-of-two scaling, including the 24-bit left alignment. The equal-rate traces recovered the original bytes for all three widths at four rates. Across the twelve unequal rate pairs the [independent sparse reference](../../../tests/resample.py) differed by at most 1.27676 × 10⁻¹⁵ of full scale, below the preselected 10⁻¹³ tolerance. Short records check every output. For long inputs the trace retains only the last frame and the counts. All twelve ten-second runs reached the expected length and last impulse value. No long-record interior equality is implied. Injected interruption during processing prevented output for both identity and conversion.
* **Q04.** The old S16-only meter returned 1 on the first valid signed 24-bit case. Lossless promotions now reproduce the S16 result at each rate. Swapping a unit-amplitude integer square wave across channels and adjusting for the known change of scale left at most 1.42109 × 10⁻¹⁴ LU difference. The integrated gate excluded the wide one-bit inputs. The new metadata identifies the measurement clock, final exclusive frame, original extent, weights and units. Tests retain the original duration check at 400 ms, 500 ms and 3 s. Only FL and FR have a validated interpretation here.
* **Q05.** A request spanning multiple windows originally failed with `invalid experiment`. The [direct DFT](../../../tests/spectrum.blood.in) now accepts at most 512 synthetic frames and 64 complete periodic Hann windows, lengths 3–64 and transform sizes up to 128. Each valid hop is between one frame and the window length. Ignore and count any incomplete tail. Average squared magnitudes before converting to density. Keep the earlier whole-bin example. In a separate request, divide each bin's power uniformly over its cell clipped at DC and half the rate. Edges use integer eighths of a bin. This convention preserves total power and supplies no additional resolution. The [oracle](../../../tests/spectrum.py) explicitly combines both frequency halves, enumerates the subcells and checks weighted time-domain power. Over 181 comparisons and 1270 windows, worst absolute power and density errors were 1.332 × 10⁻¹⁵ FS² and 9.216 × 10⁻¹⁹ FS²/Hz against limits of 10⁻¹¹ and 10⁻¹². The incoherent and overlapping cases still withhold tone amplitude. No detailed spectrum is retained by default.

For Q07, one tick is `1 / (Fi × P)` seconds and the delay is D ticks. Maximum lookahead is `ceil(D/P)` input frames relative to the integer part of the source time, evaluated over a complete phase cycle. No live deadline follows from the amount of future input. The [earlier response limits](rendering.md#q07-conversion) still apply. In this run the worst measured grid stopband was −140.8213 dB and the coherent residual was −197.6037 dB. The sparse grids and finite coherent tones leave other frequencies untested.

## High-rate comparison

The first request for the second method exited 1 without a result. The [meter](../../../tests/loudness.blood.in) now supports a separate high-rate experiment. [ITU-R BS.1770-6](https://www.itu.int/rec/R-REC-BS.1770-6-202612-I/en), verified in force on 2027-01-01 UTC, Annex 1 Attachment 2, distinguishes conversion before K-weighting from low-pass filtering followed by high-rate weighting. Here the first uses Q07 to 48 kHz. The second works on the original clock. It applies a symmetric 301-tap Blackman-Harris windowed sinc with a 24 kHz cutoff, extends with zeros, compensates 150 frames of group delay and retains the input interval. No DC normalization follows the window.

The 96 kHz experiment uses the biquad parameters in Tables 4 and 5. An independent evaluation of the symmetric sinc formula against all 301 numerical entries of Attachment 3 Table 6 gave maximum absolute difference 3.89 × 10⁻¹⁶ in binary64. No external filter file or test sequence is used. The 88.2 kHz experiment uses the same cutoff and length with locally remapped 48 kHz biquads. Keep that adaptation distinct from the 96 kHz example. The [independent calculation](../../../tests/loudness.py) scatters sparse impulses into both zero extensions, then uses direct form I. Across the six high-rate boundary cases its final-window result differed by at most 2.27374 × 10⁻¹³ LU from the transposed sections, against a limit of 10⁻⁸ LU.

Use a half-second cosine on FL with peak scale 0.5 and a squared-sine taper, silent FR, S32. These are **last complete 400 ms** readings in LKFS. The preselected checks require at most 0.1 LU disagreement at 1 and 20 kHz, at least 1 LU difference at 23 kHz and both integrated readings below gate at 30 kHz. The narrowband transition probes deliberately expose method differences.

| Tone Hz | 88200 → 48000 | 88200 original clock | 96000 → 48000 | 96000 original clock |
| ---: | ---: | ---: | ---: | ---: |
| 1000 | −12.375165 | −12.377429 | −12.375165 | −12.375220 |
| 20000 | −9.029535 | −9.029644 | −9.029535 | −9.029631 |
| 23000 | −22.001928 | −9.031166 | −22.001928 | −9.036496 |
| 24000 | −146.839493 | −15.050162 | −146.839508 | −15.050217 |
| 30000 | −197.082344 | −147.577967 | −198.040610 | −157.716082 |

The Q07 passband ends at 0.90 of the lower Nyquist frequency. The other filter is half amplitude at its cutoff. In particular, a 23 kHz input gave about 13 LU disagreement. Keep the method with each reading. This comparison gives no bound for ordinary programme material, no stable range estimate within ten seconds, no reference-vector qualification and no evidence of audibility.

## Paired costs

2027-01-01T04:50:16Z to 2027-01-01T04:52:08Z on the Intel Core i9-9900K, 16 available CPUs, Linux 7.0.0-56-generic x86-64, CPU 0 governor `powersave`, ordinary user, 8192 KiB stack limit and 4096 descriptors. Load averages went from 9.51, 10.74, 11.30 to 11.56, 11.26, 11.43. The CPU quota file at the cgroup root was unavailable. No tuning. Blood 0.0.29 generic, Clang 19.1.1, Python 3.12.3. One synthetic process at a time. This test compares costs of different work. It selects no optimization.

* **convert** compares an identity trace with conversion of the same one-second sparse signal. Labels give source Hz, destination Hz and precision.
* **meter** compares source validation against validation plus the default meter. **methods** compares conversion-based measurement with original-clock measurement of the same S32 signal. Labels give source Hz and frame count. The stimulus is a bipolar half-scale square wave with an odd last FR word.
* **dft** uses one binary, a continuous seeded sequence and the same 512-frame span. Control hop 64 gives eight windows. Hop 8 gives 57. Both use 64 samples and a 128-point transform.

Each row has 30 alternating pairs after two separate warm-up pairs. Entries are **control / trial**. Time in ms, CPU is user plus system, MAD is median absolute deviation, elapsed p95 uses nearest rank. Δ is the median of within-pair changes. Startup, validation, reader, applicable processing, serialization, instrumentation and child teardown are included. Build, Python fixture generation and reference checks are outside the clock. Across the 390 measured pairs the counters totaled 505102 minor faults, one major fault, 808 voluntary and 2404 involuntary context switches. These short local runs cannot estimate rare scheduler stalls. The largest elapsed observations include the observed delays without censoring.

| Workload | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Maximum VmHWM KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| convert-44100-48000-16 | 1.482 / 31.760 | 30.229 | 0.288 / 8.413 | 3.137 / 47.154 | 3.381 / 47.239 | 2780 / 3172 |
| convert-48000-44100-24 | 1.597 / 29.846 | 28.318 | 0.152 / 3.358 | 2.334 / 43.214 | 2.362 / 43.258 | 3000 / 3372 |
| convert-88200-48000-24 | 1.980 / 48.606 | 46.268 | 0.116 / 2.810 | 2.855 / 70.009 | 3.081 / 78.151 | 3312 / 3660 |
| convert-96000-48000-32 | 2.073 / 38.336 | 36.178 | 0.102 / 0.902 | 3.013 / 40.609 | 3.041 / 70.056 | 3372 / 3372 |
| meter-44100-22050 | 0.965 / 1.201 | 0.220 | 0.033 / 0.061 | 1.284 / 1.586 | 1.414 / 2.668 | 2748 / 2816 |
| meter-48000-24000 | 0.994 / 1.244 | 0.246 | 0.040 / 0.034 | 1.587 / 1.577 | 1.645 / 1.694 | 2764 / 2832 |
| meter-88200-44100 | 1.417 / 40.371 | 38.996 | 0.070 / 2.819 | 1.916 / 61.429 | 181.462 / 248.214 | 2920 / 3708 |
| methods-88200-44100 | 48.300 / 42.895 | -1.456 | 7.794 / 7.017 | 85.135 / 73.200 | 116.907 / 74.361 | 3708 / 2988 |
| meter-96000-48000 | 1.713 / 39.774 | 37.985 | 0.137 / 3.854 | 4.178 / 58.958 | 37.953 / 143.874 | 2952 / 3376 |
| methods-96000-48000 | 39.819 / 44.295 | 7.095 | 5.681 / 6.227 | 50.742 / 74.491 | 51.371 / 76.701 | 3376 / 3020 |
| meter-96000-960000 | 10.896 / 762.801 | 751.875 | 0.563 / 73.559 | 15.590 / 949.353 | 15.668 / 974.317 | 10076 / 17628 |
| methods-96000-960000 | 727.232 / 907.290 | 169.835 | 57.038 / 102.540 | 918.645 / 1299.977 | 924.821 / 1388.005 | 17628 / 10144 |
| dft-512 | 1.716 / 6.656 | 4.913 | 0.080 / 0.149 | 2.626 / 10.351 | 2.902 / 10.445 | 2520 / 2520 |

The ten-second method pair spent more CPU on the original clock while reducing peak memory. The S32 input accounts for 7680000 bytes. The converted path retains another 7680000 bytes as aligned binary64 stereo. The other method needs a 2408-byte tap table and reads the immutable source directly. These payload counts exclude the reader, vectors, allocator, filter state, hop summaries, output and runtime. The two filters have different responses. The shorter 88.2 kHz case even reverses the sign of the paired median cost. No platform-independent ranking follows.

The local untracked observations in `build/meter-pairs-823486dc-88c0-4157-9569-c0b1a1957c90.json` have SHA-256 `f21ed421b81b097537229da0e48675274215bf3af7caad07417ed1e17d7e8f4c`. The script below retains per-run CPU, elapsed, peak, faults, switches, order and warm-ups. It generates fresh values on repetition. Use the [behavioral tests](#first-failures-and-checks) before collecting costs. The first result of each job is checked for the expected extent and signal, then every subsequent result must match its exact bytes.

| Binary | SHA-256 |
| --- | --- |
| analysis_control | `9dc1c262f20e8ab191133d0b02b063502a53c5d9298d187fe3ec3d74a79f37fd` |
| loudness | `7bffda971113e76f0ec7f282fd18f8226a1f1150f347e6456ee8ab07691bb34c` |
| resample | `8ced0585f826d9da80f10a728d3a109bcffef264a803ae1ed27559329038655c` |
| spectrum | `6d6b2528f1954facd70c84b3970c395cc8fd9bb1acf928accdae7f7043b6f408` |
| pcm.so | `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f` |

## Reproduce

From the checkout, without access to host sound devices, use the same [offline prerequisites](rendering.md#reproduce-the-behavioral-tests). The final command prints a JSON report to stdout. If retaining the report, use a fresh private file.

```sh
set -e
test "$(id -u)" -ne 0
test ! -e /dev/snd
export BLOOD_JOBS=2
make build/version.blood build/analysis_io.so build/pcm.so
python3 -B tests/resample.py
python3 -B tests/loudness.py
python3 -B tests/spectrum.py
PYTHONPATH=tests python3 -B - <<'PY'
import hashlib, json, math, os, platform, struct, tempfile, time
from pathlib import Path
from analysis_cost import BUILD, measure
from quality_build import build
from quality_cost import compare, sha
from resample import ratio, kernel

assert not Path("/dev/snd").exists() and os.getuid()
rows = []
report = dict(start=time.strftime("%FT%TZ", time.gmtime()), load=os.getloadavg(),
              kernel=platform.release(), cpu_count=len(os.sched_getaffinity(0)),
              clock=time.get_clock_info("perf_counter").implementation,
              fixture=sha(BUILD / "pcm.so"), runs=30, rows=rows)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    bins = {}
    for name in ("analysis_control", "loudness", "resample", "spectrum"):
        work = root / name
        work.mkdir()
        bins[name] = build(work, name)
    report["binaries"] = {k: sha(v) for k, v in bins.items()}

    def run(case, data, control, trial, validate):
        (root / "source").write_bytes(data)
        expected = {}
        def sample(key):
            program, args = control if key == "control" else trial
            line, cost = measure(root, data, bins[program], args, expected.get(key), timeout=30)
            if key not in expected:
                if program == "analysis_control":
                    assert line == f"{n} 1073741824\n".encode()
                else:
                    validate(key, json.loads(line))
                expected[key] = line
            return cost
        row = compare(30, case, sample)
        row["input"] = hashlib.sha256(data).hexdigest()
        row["output"] = {k: hashlib.sha256(v).hexdigest() for k, v in expected.items()}
        rows.append(row)

    for fi, fo, bits in ((44100,48000,16),(48000,44100,24),(88200,48000,24),(96000,48000,32)):
        fmt = {16:"S16_LE", 24:"S24_IN32_LE", 32:"S32_LE"}[bits]
        n = fi
        data = bytes((n-1)*(4 if bits == 16 else 8)) + struct.pack(
            "<hh" if bits == 16 else "<ii", -(1 << (bits-2)), 0)
        def check(key, out):
            rate = fi if key == "control" else fo
            p, q = ratio(fi, rate)
            assert out["frames"] == rate and out["right"] == [0] and out["format"] == fmt
            target = -.5
            if p != q:
                taps = kernel(p, q)
                target *= taps[len(taps)//2 + (rate-1)*q - (fi-1)*p]
            assert abs(out["left"][0]-target) <= 1e-11
        def job(rate):
            return "resample", [str(fi), str(rate), str(n), fmt]
        run(f"convert-{fi}-{fo}-{bits}", data, job(fi), job(fo), check)

    for fi, n in ((44100,22050),(48000,24000),(88200,44100),(96000,48000),(96000,960000)):
        # Exactly representable half-scale segments with a final odd word.
        data = struct.pack("<ii", 2**30, 0)*8 + struct.pack("<ii", -2**30, 0)*8
        data = (data*((n+15)//16))[:8*n-4] + struct.pack("<i", 1)
        args = ["analyze", "pcm", "source", str(fi), "S32_LE", str(n)]
        def check(key, out):
            assert out["source_frames"] == n and out["format"] == "S32_LE"
            assert out["measurement_hz"] == (fi if out["fir_delay"] else min(fi, 48000))
            assert out["integrated"]["used"] == out["blocks"] == n*10//fi-3
            assert -10 < out["integrated"]["value"] < 1
        base = "loudness", args
        run(f"meter-{fi}-{n}", data, ("analysis_control", args), base, check)
        if fi > 48000:
            run(f"methods-{fi}-{n}", data, base, ("loudness", args+["high-rate"]), check)

    def check(key, out):
        assert out["windows"] == (8 if key == "control" else 57)
        assert out["power"] > 0 and abs(out["power"]-out["band_power"]) < 1e-11
        assert len(out["density"]) == 65
    def job(hop):
        return "spectrum", "noise silence FL 48000 64 128 3 hann 512".split()+[hop,"0","512"]
    run("dft-512", b"", job("64"), job("8"), check)
report["end_load"] = os.getloadavg()
report["end"] = time.strftime("%FT%TZ", time.gmtime())
print(json.dumps(report, allow_nan=False))
PY
```
