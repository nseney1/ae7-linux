# Bypass, conversion and loudness fixture results

**Offline experiments, 2027-01-01 UTC.** These are disposable Blood entry points in the working tree based on `d7a00784384ef3aaf0ce1d065139ca5f225c407c`. The commit alone lacks these additions. The [installed commands](../../commands.md), [compatibility matrix](../../compatibility.md) and [native release checks](../progress.md#qualification) have separate scopes. No experiment here selects a route, plays sound, exports audio or establishes hearing safety, hardware response or release eligibility. The [task register](tasks.md) retains the remaining gates.

The [subsequent meter study](meter-comparison.md) extends these results to three file widths, verifies the ten-second output count for every unequal rate pair and compares both high-rate methods. The earlier measurements below retain their original executable identities.

## Reproduce the behavioral tests

Use the existing checkout from its root, an ordinary account and a Linux environment without access to host audio. Use original synthetic samples only. The tested environment was Linux Mint 22.3, x86-64, kernel `7.0.0-56-generic`, Blood 0.0.29, Clang 19.1.1, ALSA 1.2.11 and Python 3.12.3. The [builder](../../../tests/quality_build.py) selects generic CPU code, builds offline in temporary directories and checks the test executables for sound imports. The resource measurements additionally preload the [existing measurement fixture](../../../tests/pcm.c).

```sh
test "$(id -u)" -ne 0 && test ! -e /dev/snd &&
BLOOD_JOBS=2 make build/version.blood build/pcm.so build/analysis_io.so &&
BLOOD_JOBS=2 python3 -B tests/render.py &&
BLOOD_JOBS=2 python3 -B tests/resample.py &&
BLOOD_JOBS=2 python3 -B tests/loudness.py
```

| Disposable executable | SHA-256 at measurement |
| --- | --- |
| Validation control | `190421976e767417d8d8722bb5fc7531cf3b4e7df07475a6370bc49b35533d98` |
| Q06 render | `a06dced3fa90533b3beda684df4ac69963218b693b9043193ac0f100561ec918` |
| Q07 resample before sharing with Q04 | `879b4e40b0321d4bf7224414b28f65edd04127fe1388059dd20e2aed8f0527ba` |
| Q07 resample after sharing with Q04 | `5072078bfd65f1ab35f5decf351c98c565dc4b1579a78c101bee8a84016fd439` |
| Q04 loudness after sharing Q07 | `c1ef8e9af1c003d981831ad6c9e496606c284cf9ff7ab8e860f36113d9012d28` |

Match the printed hashes to identify the actual executables. Earlier temporary builds were discarded. A new digest requires its own evidence.

## Q06 identity and review

The [six tests](../../../tests/render.py) exercise the [identity fixture](../../../tests/render.blood.in). The initial comparison reported `equal 16` and exited 0 even when the last S32 sample changed from 2³⁰−1 to 2³⁰ after the snapshot. The test preserved the inode, size, modification time, peak and endpoint counts. Changing only the second plan also went undetected. The corrected comparison requires identical plan bytes and rechecks the material with the existing file verifier. These cases now exit 1 with `source changed` or `plan changed`. An independently supplied reference that differs at the last byte fails with `byte mismatch`.

In the original memory trial the closed `ae7.render.fixture.v1` schema accepts at most 1024 plan bytes, FL then FR, aligned duration and memory output. The only legal graphs are empty or a single bypass from the source. Duplicate, cyclic, incompatible or unknown nodes fail before reading the source. Changes to rate, format, channel order, seed, asset, order, tail, permission fields or destination invalidate the comparison. No seed, external asset, permission or nonidentity stage is accepted. The test barrier only synchronizes a source change. It cannot grant consent.

Python supplies an independent little-endian byte sequence on standard input. Blood builds a frozen integer payload, restoring signed 24-bit source units exactly before packing. The tests compare S16, S24 in 32 and S32 at 44100, 48000, 88200 and 96000 Hz with corresponding lengths 1, 4096, 4097 and 960000 frames. Separate extent tests check the [tail policy](design.md#render-plan) with no convolution or sink. For 960000 frames and 513 taps at 96 kHz, the reference can keep 960512 frames. The aligned interval starts at 256 and keeps 960000. A full output at that length fails the cap. The [subsequent private trial](private-delivery.md) shares the parser and bypass packer and requires a different destination for its separate test request.

At maximum width the original and frozen payloads each use 7,680,000 bytes. Blood's bounded `read_all_bytes` can briefly hold two more payloads during growth. A conservative sum including a 32,768-byte read chunk and 32-byte probe is 30,752,800 bytes before allocator rounding, descriptors, runtime and diagnostics. See `blood show std.sys.Stdio.read_all_bytes`. The measured process high-water mark appears below.

## Q07 conversion

The equal-rate path preserved signed S32 bytes. Before conversion existed the [boundary impulse](../../../tests/resample.py) at index 4096 failed with `conversion unavailable`. The [polyphase implementation](../../../tests/resample.blood.in) now emits 4460 aligned frames from 4097 at 44100 → 48000 Hz. Eight tests passed on the initial and shared implementations.

The reduced ratio is `P/Q = Fo/Fi`. At virtual rate `Fi × P` the symmetric sinc has radius `D = 160 × max(P,Q)`, length `2D+1`, cutoff 0.95 times the lower Nyquist frequency and taper `cos(πd/(2D))^12` at centered index d. Normalize each P-spaced phase to unit DC. The [alignment rule](algorithms.md#rate-conversion) evaluates `D + mQ` and emits exactly `ceil(NP/Q)` frames with zero extension outside the file. A bounded ring retains history. The pre-alignment delay is `D/(Fi P)` seconds, for example 8/2205 s at 44100 → 48000 and 1/300 s at 96000 → 48000. The largest lookahead bound `ceil(D/P)` among these pairs is 349 input frames. No filter runs at equal rates.

* A preliminary scalar design check at unit width found only 48.17 and 93.70 dB attenuation at the stop edge for radii 96 and 128. These exploratory designs missed the proposed 100 dB target. The experiment used radius 160 before the fixture comparisons.
* For all unequal pairs among the four rates, independent Python preparation and chronological scalar sums gave at most 2.11 × 10⁻¹⁵ absolute sample difference on lengths 1, 2, 17 and 521. The prime-length case exercises every phase. Selected positions also use 60-digit decimal sums of independently prepared binary64 taps. The 10-second final impulse checks cover 44100 ↔ 48000. Long traces retain only the final frame.
* The independently prepared normalized kernel gave 8.697 × 10⁻⁷ dB peak-to-peak passband ripple through 0.90 lower Nyquist, maximum stopband level −140.8213 dB from lower Nyquist, and worst phase DC error 1.93 × 10⁻¹⁵ dB at phase 107 for 48000 → 44100. These are sampled grid results. The finite grid cannot bound extrema between points.
* The generated two-tone runs retained the central 80 ms of 100 ms. Worst measured image or fold was −197.604 dB relative to the selected tone, at 96000 → 48000. Edge deviation was at most 7.926 × 10⁻⁷ dB. These isolated bins cannot characterize all residual energy. The half-scale step peaked at 0.52456604 versus 0.52457475 for the longer radius-192 reference at 44100 → 48000, and 0.53983285 versus 0.53984205 at 96000 → 48000. Edge overshoot remains relevant to any future headroom decision.

## Q04 segment loudness

The original 48 kHz fixture rejected real 44100 Hz synthetic inputs even though the time-grid arithmetic passed. The [extended meter](../../../tests/loudness.blood.in) passed [seven tests](../../../tests/loudness.py), including one original frame short, exact and one long at 400 ms, 500 ms and 3 s for all four rates.

[ITU-R BS.1770-6](https://www.itu.int/rec/R-REC-BS.1770-6-202612-I/en), December 2026, checked 2027-01-01 UTC, supplies the 48 kHz sections in Annex 1. The lower-rate experiment remaps each section by substituting `z48⁻¹ = (a + z44⁻¹)/(1 + a z44⁻¹)`, with `a = (48000−44100)/(48000+44100)`. Python prepares the coefficients with 48 decimal digits. At 10 Hz spacing from 10 through 20000 Hz the analytic response differed from the 48 kHz curve by at most 0.00308854 dB against the predeclared 0.01 dB grid limit. This is a project approximation.

The 88200 and 96000 Hz cases follow the first approach in Attachment 2 to Annex 1. The shared Q07 converter produces aligned 48 kHz binary64 stereo for measurement alone. It excludes any hop ending beyond the original signal, even if the rounded output has sufficient frames. No high-rate alternative filter method was qualified. At 48 kHz the maximum observed difference from the independent direct-form reference remained 2.93099 × 10⁻¹⁴ LU. On the half-second 1 kHz stimulus the integrated differences at 44100, 88200 and 96000 Hz were 3.55271 × 10⁻¹⁵, 7.10543 × 10⁻¹⁵ and 5.68434 × 10⁻¹⁴ LU. The tapered 30 kHz test at 88200 and 96000 Hz ended at −100.8485 and −101.7748 LKFS in the final 400 ms window. Both integrated results were below the gate.

Only stereo S16 fixtures were measured. The [metering references](research.md#metering) and [window rules](algorithms.md#loudness-and-range) define the interpretation. These short segments omit file padding and cannot establish stable programme range. No external conformance vectors, multichannel layout, SPL or safe setting were verified.

## Paired process costs

Two warm-up pairs preceded 30 alternating pairs per row. Each child ran serially. Times in milliseconds include startup, input, processing, report and cleanup. CPU is whole-child user plus system time. Elapsed uses the monotonic performance counter. Peak memory is Linux VmHWM in KiB at exit. Columns show control / experiment, using medians except nearest-rank elapsed p95. Shared host load and cache state were uncontrolled. The runs supply no p99, real-time deadline, portable speed or physical latency evidence. Individual trials were summarized in memory. The original raw observations were not retained.

| Workload in Hz | CPU ms | Elapsed ms | p95 elapsed ms | Peak KiB |
| --- | ---: | ---: | ---: | ---: |
| Q06 96000 | 9.6975 / 31.984 | 9.8965 / 32.1686 | 10.4733 / 37.2028 | 10024 / 29172 |
| Q07 44100 → 48000 | 2.0275 / 41.9025 | 2.5845 / 43.4305 | 5.0147 / 47.3444 | 2920 / 3328 |
| Q07 48000 → 44100 | 1.915 / 35.993 | 2.0997 / 36.2133 | 3.5420 / 48.4951 | 2952 / 3324 |
| Q07 88200 → 48000 | 2.146 / 52.3675 | 2.3743 / 52.5622 | 3.5240 / 80.1697 | 3276 / 3612 |
| Q07 96000 → 48000 | 2.331 / 52.7275 | 2.5153 / 53.1324 | 4.0532 / 74.7919 | 3324 / 3338 |
| Q04 44100 | 1.4235 / 1.7085 | 1.6268 / 2.135 | 3.7392 / 3.3836 | 2592 / 2704 |
| Q04 48000 | 1.162 / 1.4015 | 1.3175 / 1.5819 | 1.6716 / 2.2845 | 2600 / 2708 |
| Q04 88200 | 1.4245 / 37.648 | 1.6164 / 37.9128 | 3.4052 / 59.2763 | 2680 / 3528 |
| Q04 96000 | 1.5 / 34.4985 | 1.7629 / 34.765 | 2.9448 / 45.7833 | 2696 / 3176 |

Q06 and Q04 use the [same reader control](../../../tests/analysis_control.blood.in) as the [file analysis benchmark](../../performance.md#file-analysis-cost). Q06 also reads an independent reference from standard input and reopens the source. Its largest observed VmHWM was 29208 KiB. Q07 compares conversion with the same executable at its input rate. Each control processes the same file as its paired trial. The deltas include different output work and executable overhead. They do not isolate any single DSP loop.

The earlier Q07 build used the same order of rates. Its conversion CPU medians were 22.7135, 22.6135, 38.84 and 29.7655 ms. Elapsed p95 values were 27.0692, 28.0615, 42.6464 and 33.0974 ms. The later observations were slower. Both the executable and run conditions can affect the difference. Attribution needs a simultaneous paired comparison of both versions under the [performance protocol](measurement.md#performance-and-latency).

The initial timing harness accepted an unchanged report after a child modified one source sample. It now compares the entire input after every timed child. Initially the control exited on SIGINT during emission while the analyzer returned 1. Matching the masks through emission fixed that mismatch but blocked cancellation on a full pipe. Both now restore the original mask before writing. The revised validation executable is `9dc1c262f20e8ab191133d0b02b063502a53c5d9298d187fe3ec3d74a79f37fd`. The builder also captures its own stdout so temporary paths stay out of summary JSON. Run `BLOOD_JOBS=2 make test-analysis` to include both regressions.

A complete repeat of the driver below with the revised control and unchanged experimental hashes gave the following results on the shared host. The 96 kHz metering control alone reached 36.0850 ms elapsed p95. The wide spread calls for additional independent hosts before any claim about latency.

| Workload in Hz | Median CPU ms control / trial | Trial p95 elapsed ms | Trial peak KiB median / maximum |
| --- | ---: | ---: | ---: |
| Q06 96000 | 11.3935 / 37.6455 | 46.9331 | 29204 / 29208 |
| Q07 44100 → 48000 | 1.6225 / 28.2625 | 38.8354 | 3296 / 3332 |
| Q07 48000 → 44100 | 1.854 / 33.327 | 45.2682 | 3324 / 3360 |
| Q07 88200 → 48000 | 2.2975 / 57.1845 | 89.2312 | 3612 / 3648 |
| Q07 96000 → 48000 | 2.254 / 41.429 | 63.0135 | 3324 / 3360 |
| Q04 44100 | 1.194 / 1.3705 | 2.1781 | 2672 / 2708 |
| Q04 48000 | 1.6705 / 2 | 3.5838 | 2680 / 2716 |
| Q04 88200 | 1.582 / 43.7025 | 59.8514 | 3496 / 3532 |
| Q04 96000 | 1.3715 / 35.146 | 46.7423 | 3180 / 3184 |

## Repeat the timing comparisons

The following equivalent driver combines the three temporary runs. Use the behavioral prerequisites above. Compilation and reference checks are outside the clock. The [timing helper](../../../tests/analysis_cost.py) supplies the paired child measurements for Q04 and Q07. Q06 uses a separate standard input handle for the reference. All inputs are generated here. Avoid private data in test programs.

```sh
test "$(id -u)" -ne 0 && test ! -e /dev/snd && BLOOD_JOBS=2 python3 -B - <<'PY'
import hashlib, json, math, resource, statistics, struct, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, 'tests')
from analysis_cost import measure
from quality_build import build
from render import plan

def compare(root, raw, programs, expected, oracle=False):
    (root / 'source').write_bytes(raw)
    if oracle:
        (root / 'oracle').write_bytes(raw)
    rows = [[], []]
    for i in range(32):
        for j in ((0, 1) if i % 2 == 0 else (1, 0)):
            binary, args = programs[j]
            if oracle:
                env = dict(AE7_CASE='', LD_PRELOAD=str(Path('build/pcm.so').resolve()),
                           AE7_PROFILE='profile', AE7_PCM_LOG='streams')
                (root / 'profile').write_bytes(b'')
                with (root / 'oracle').open('rb') as ref:
                    a = resource.getrusage(resource.RUSAGE_CHILDREN)
                    start = time.perf_counter_ns()
                    r = subprocess.run([binary, *args], env=env, stdin=ref,
                                       capture_output=True, timeout=5, cwd=root)
                    wall = (time.perf_counter_ns() - start) / 1e6
                    b = resource.getrusage(resource.RUSAGE_CHILDREN)
                assert (r.returncode, r.stdout, r.stderr) == (0, expected[j], b'')
                assert (root / 'source').read_bytes() == (root / 'oracle').read_bytes() == raw
                peak, *rest = map(int, (root / 'profile').read_text().split())
                assert peak > 0 and rest == [0]*6 and not (root / 'streams').exists()
                cpu = (b.ru_utime - a.ru_utime + b.ru_stime - a.ru_stime)*1000
            else:
                line, s = measure(root, raw, binary, args, expected[j])
                expected[j] = line
                if binary.name == 'loudness':
                    assert json.loads(line)['blocks'] == 2
                if binary.name == 'resample':
                    assert json.loads(line)['frames'] == int(args[1])
                cpu, wall, peak = s['cpu_ms'], s['wall_ms'], s['peak_kib']
            if i >= 2:
                rows[j].append((cpu, wall, peak))
    for series in rows:
        cpu, wall, peak = zip(*series)
        print('CPU, elapsed, p95, peak, max peak', statistics.median(cpu),
              statistics.median(wall), sorted(wall)[28], statistics.median(peak), max(peak))

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    bins = {}
    for name in ('analysis_control', 'render', 'resample', 'loudness'):
        work = root / name
        work.mkdir()
        bins[name] = build(work, name)
        print(name, hashlib.sha256(bins[name].read_bytes()).hexdigest())
    control = bins['analysis_control']
    rails = struct.pack('<ii', -2**31, 2**31 - 1)
    spec = plan(rate_hz=96000, frames=960000)
    print('Q06')
    compare(root, rails * 960000,
            [(control, ['analyze', 'pcm', 'source', '96000', 'S32_LE', '960000']),
             (bins['render'], ['compare', spec, spec])],
            [b'960000 2147483648\n', b'frozen\nequal 7680000\n'], oracle=True)
    for fi, fo in ((44100, 48000), (48000, 44100), (88200, 48000), (96000, 48000)):
        print('Q07', fi, fo)
        compare(root, rails * fi, [(bins['resample'], [str(fi), str(rate), str(fi)])
                                  for rate in (fi, fo)], [None, None])
    for rate in (44100, 48000, 88200, 96000):
        print('Q04', rate)
        raw = b''.join(struct.pack('<hh', round(5000*math.sin(2*math.pi*i*1000/rate)), 0)
                       for i in range(rate//2))
        args = ['analyze', 'pcm', 'source', str(rate), 'S16_LE', str(rate//2)]
        compare(root, raw, [(control, args), (bins['loudness'], args)],
                [f'{rate//2} 5000\n'.encode(), None])
PY
```
