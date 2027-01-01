# Separate speaker feeds, position sums and ear signals

**2027-01-01 UTC, after `554b987a54ee9938e3fa9b5a6dec77689c155f08`.** These are generated controls for Q12. No room measurement, head-related response, personal asset, device control or playback took place. There is no installed crossover or spatial renderer from this experiment. The driver's [different cached crossovers](../../kernel.md#speaker-crossover-and-delay) remain unresolved. Both read 8 with redirection off. The value, transfer function and mapping of any physical speaker are independent questions.

## Independent split

The first six-channel LFE and position requests both failed with `invalid trial`. The [disposable Blood program](../../../tests/bass.blood.in) takes a fixed sequence name and a canonical count from 1 through 4097 at 48000 Hz. There is no file input. The five main slots in order are FL, FR, RL, RR, FC. The sixth slot is explicit LFE. Generate signed 16-bit integers and keep **signed 64-bit numerators** over 266² through the entire comparison.

Two unit-area length-266 box responses in cascade give a triangle with weights 1 through 266 and back to 1. The direct convolution takes 531 taps with delay 265 frames (5.520833 ms). Subtract the low signal from each delayed main to get the high part. Sum redirected lows separately, then add the equally delayed LFE once. With zero extension, keep N+530 output frames. Six simultaneous coherent inputs bound the absolute sub numerator by 13911195648. Any single high output is bounded by twice the full input scale times the denominator. No wrapping, saturation or gain correction conceals either signed endpoint violation.

The [Python oracle](../../../tests/spatial.py) uses two sliding sums per main and checks **every numerator**, including the last pulse tail. With bass processing bypassed the same program still aligns and outputs all channels and both ends. The five high feeds plus the combined sub must equal the sum of all six delayed inputs on every frame. With only LFE present the redirected feed must be zero. Opposing mains cancel under redirection while the LFE survives. Six identical half-scale inputs give a combined peak of 3.0 after the split. In the dense case the peak across the five mains and combined sub rises from 0.999939 to 1.015347. Both split cases flag overload and stay unqualified.

## Synthetic position sums

Use the emitted single-pulse FL high and redirected paths. Add the scaled, shifted sub in the time domain before transforming at 0, 20, 40, 60, 80, 100, 120, 160, 240 and 320 Hz. Remove only the common delay. With x = πf/48000, the independent low prediction L is (sin(266x)/(266 sin x))², or one at DC. Compare the **complex** outputs to L, 1−L and 1−L+gL exp(−2iDx), with g the relative signed sub gain and D the additional delay in frames. All tested differences were below 10⁻¹² in normalized units.

| Hz | Low | Aligned | Half sub | Reversed | 150 later | 300 later | ×1.25 | ×0.75 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 0.848449 | 1 | 0.575776 | 0.696897 | 0.961602 | 0.861878 | 1.212112 | 0.787888 |
| 80 | 0.499351 | 1 | 0.750324 | 0.001297 | 0.707107 | 0.001297 | 1.124838 | 0.875162 |
| 120 | 0.172877 | 1 | 0.913562 | 0.654246 | 0.715402 | 0.844996 | 1.043219 | 0.956781 |
| 160 | 0.015660 | 1 | 0.992170 | 0.968681 | 0.968681 | 1 | 1.003915 | 0.996085 |

At 80 Hz reversing polarity and delaying by 300 frames look identical. At 160 Hz the delay gives unity and polarity reversal does not. Multiplying the sub contribution by 0.8 at 80 Hz corrects the ×1.25 case exactly and makes the ×0.75 case worse at 0.800259. These seven relative responses represent idealized positions. They cannot predict a particular seat or resolve a hardware discrepancy.

## Combined ears

The single-source program first rejected simultaneous sources and the first broken layout as unknown trials. Specify local axes front, left and up in metres, listener at the origin, delays in frames and rate 48000 Hz. Reject changes to unit vectors, origin, axes, units or rate. Apply delay and gain once with one generated renderer. Coincident contributions from front, rear, up and the two sides sum to 2.0 at frame 3 in each ear. The late contribution of 0.25 at frame 5 survives. Scaling the inputs by a quarter gives 0.5 and 0.0625. Opposite side impulses instead leave both ears nonzero but cancel the mono sum exactly. Check each ear and the mono result separately.

The test compares the ordered slot impulses and all four signed stereo frames of a dry return. A changed last word, delayed return or swapped channels fails. This models a comparison of known words. A real return path, leakage, direction, listener preference, delay and any acoustic response remain untested. No SOFA asset or convention was imported.

## Costs

Each row shows control / trial. The Blood rows compare aligned direct output against the split with the same sequence and frame count. They include stimulus generation, checking for interruption, arithmetic, reporting and pipe transfer. Dense output grows from 332901 to 386343 bytes. The zero case prints 74196 bytes either way. At most 10877535 scalar weighted products are needed in the split. No parallel worker or spectral optimization was used. The Python rows compare a single front signal against combined signals in the same script including interpreter startup. The small negative median differences in those rows do not establish lower work.

| Case and frames | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Maximum VmHWM KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FL 1 | 0.724 / 0.749 | 0.024 | 0.016 / 0.014 | 0.907 / 0.939 | 0.936 / 0.960 | 2592 / 2604 |
| LFE 1 | 0.714 / 0.721 | 0.002 | 0.013 / 0.013 | 0.878 / 0.879 | 0.879 / 0.884 | 2592 / 2592 |
| coherent 601 | 0.835 / 2.270 | 1.436 | 0.023 / 0.027 | 1.050 / 2.659 | 1.064 / 2.679 | 2700 / 2728 |
| opposed 601 | 0.799 / 2.212 | 1.407 | 0.016 / 0.022 | 0.967 / 2.396 | 1.019 / 2.417 | 2684 / 2692 |
| dense 4097 | 1.728 / 11.276 | 9.550 | 0.058 / 0.124 | 2.416 / 12.021 | 2.444 / 12.827 | 3360 / 3412 |
| zero 4097 | 1.185 / 10.674 | 9.503 | 0.026 / 0.058 | 1.519 / 11.041 | 1.677 / 11.065 | 2968 / 2968 |
| ears simultaneous | 49.591 / 49.216 | -0.061 | 0.887 / 0.774 | 52.976 / 53.297 | 54.133 / 54.525 | 18480 / 18480 |
| ears attenuated | 50.146 / 49.827 | -0.654 | 0.847 / 0.692 | 54.383 / 56.202 | 61.321 / 91.505 | 18452 / 18480 |
| ears opposed | 49.188 / 48.874 | -0.292 | 0.542 / 0.410 | 50.925 / 51.044 | 52.921 / 54.186 | 18480 / 18480 |

Times are milliseconds over 30 alternating pairs per row after two retained warm-up pairs. CPU includes child user and system time, Δ is the median of paired differences, MAD is the median absolute deviation and elapsed p95 uses nearest rank. Peak is the largest Linux VmHWM. The harness verifies the initial answers against independent calculations then requires byte-identical replies. There were 270 measured pairs, 574712 minor faults, zero major faults and 1050 voluntary and 199 involuntary switches. No stream was logged. These whole-process timings including a maximum 91.505 ms on the attenuated Python trial provide no bound for live service.

The run used the same Mint 22.3 host, i9-9900K, Linux 7.0.0-56-generic, Blood 0.0.29 generic, Clang 19.1.1 and Python 3.12.3 as the [placement experiment](seating.md). From 05:51:53 to 05:52:05 UTC the one-minute load changed from 3.69 to 3.84. The test build rejects ALSA imports. SHA-256 for the executable was `62c2f18acacef959edef0c8d4d9653a81787f8dfeebea8f1409fe5bdea2d5d4d`, the script `6cbf0bd211e263ac194ccfe177ca7ea6ab5e8fdf33bb9ab9563588481bde14d1` and the profiling fixture `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f`. Local report `build/bass-pairs-3262fec4-8b36-4e5f-bf1f-fd7950889b23.json`, SHA-256 `b7ae659f3b4c102486d7c92e47ac589c4612f9a6ae3782c35b4c72e15834e760`.

## Reproduce

Use the isolated ordinary account. Run in the checkout. The last command prints the aggregate and individual observations.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/analysis_io.so build/pcm.so
python3 -B tests/spatial.py
PYTHONPATH=tests python3 -B - <<'PY'
from pathlib import Path
import json, os, sys, tempfile, time
from analysis_cost import BUILD, measure
from spatial import DEN, expected_feeds
from quality_build import ROOT, build
from quality_cost import compare, sha

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    binary = build(root, "filter")
    (root/"source").write_bytes(b"")
    data = dict(binary=sha(binary), probe=sha(BUILD/"pcm.so"),
                script=sha(ROOT/"tests/spatial.py"), start=time.time(),
                load=os.getloadavg(), rows=[])
    for case, n in (("FL",1), ("LFE",1), ("coherent",601), ("opposed",601),
                    ("dense",4097), ("zero",4097)):
        refs = {k:expected_feeds(k,case,n) for k in ("aligned","split")}
        lines = {}
        def sample(name):
            mode = "aligned" if name=="control" else "split"
            args = ["crossover",mode,case,str(n),"48000"]
            line,stats = measure(root,b"",binary,args,lines.get(name))
            if name not in lines:
                assert json.loads(line)==refs[mode]
                lines[name] = line
            return stats
        row = compare(30,f"{case} {n}",sample)
        row.update(bytes={k:len(v) for k,v in lines.items()},
                   overload={k:v["overload"] for k,v in refs.items()},
                   peak={k:max(map(abs,v["main"]+v["sub"]))/(32768*DEN) for k,v in refs.items()})
        data["rows"].append(row)
    for case in ("simultaneous","attenuated","opposed"):
        lines = {}
        def mix(name):
            trial = "reference" if name=="control" else case
            args = ["-B",ROOT/"tests/spatial.py","--trial",trial]
            line,stats = measure(root,b"",sys.executable,args,lines.get(name))
            if name not in lines:
                row = json.loads(line)["render"]
                left = {"reference":[0,.5], "simultaneous":[0,0,0,2,0,.25],
                        "attenuated":[0,0,0,.5,0,.0625], "opposed":[0,.5,0,-.25]}[trial]
                right = [-x for x in left] if trial=="opposed" else left
                assert row["ears"]==[left,right] and row["qualified"] is False
                assert row["overload"]==(trial=="simultaneous")
                assert row["mono_loss"]==(trial=="opposed")
                lines[name] = line
            return stats
        row = compare(30,"ears "+case,mix)
        row.update(bytes={k:len(v) for k,v in lines.items()},
                   trial_signal=json.loads(lines["trial"])["render"])
        data["rows"].append(row)
    data.update(end_load=os.getloadavg(),end=time.time())
    print(json.dumps(data))
PY
```
