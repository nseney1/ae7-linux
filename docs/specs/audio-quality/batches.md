# Bounded worker comparisons

**2027-01-01 UTC, based on `d1e6494044e32c27b1e5058b50d4f9b7d1de5e4c`.** This extends the [original marker trial](../../performance.md#when-workers-help) for Q15. It runs the production estimator in a disposable process without ALSA imports. The CLI, desktop adapter and all device handling remain serial. No process works on a real recording or device. No new scheduler capability enters the product.

## Decision before the 30-pair run

Keep the serial reference. To consider an alternative further, require all ordered results and unchanged input, complete guards, CPU records, bounded failure and cancellation. Require a negative upper endpoint of the paired CPU interval, no increase in elapsed p95, no larger measured maximum peak RSS and no loss of recovery. An inconclusive result leaves the serial choice in place. Use the 10th and 21st ordered paired CPU differences over 30 alternating pairs after two warm-up pairs. Their nominal median coverage under independent continuous sampling is 95.72%. These descriptive intervals do not correct for repeated tests or correlated host load. Timing is never a CI assertion.

Cap each comparison at 32 sets of three results with at most four jobs in a group. Compare one, five and 32 sets, including a partial final group. Compare a dense first marker with sparse peers to test unequal work. Use the same guard cadence and reporting on both sides. Select capacity before dispatch. At declared capacity zero or one use the serial implementation without submitting any worker jobs. A failed marker, changed last frame outside the marker search, pending interruption, invalid plan or failed output disqualifies the run. Do not retry it serially after starting.

## Test surface and failures

Both initial batch requests returned 2 because the [existing harness](../../../tests/analysis_workers.blood.in) only accepted two arguments. That mode remains. The first builds of the [new batch trial](../../../tests/batches.blood.in) failed the Blood service rules for interrupt and clocks, then the scheduler. Bind those services in the disposable entry point and keep the operations on the owner. Workers can only call the estimator on immutable slices. The [builder](../../../tests/analysis_workers.py) enables the scheduler and Linux clocks in a temporary manifest with the ALSA library removed. It checks dynamic imports. Neither the manifest nor binary is installed.

The first result check failed on unknown `--check` and then missing pattern identity. The [checker](../../../tests/batches.py) now binds the declared workload, capacity, order, two guard positions per group and process and owner CPU to the report. It rejects a one-frame difference, a skipped guard, a missing clock, a missing group time and malformed input even on a purported zero-cost run. This is an internal consistency check. It cannot authenticate a producer or turn a timing record into a qualification. The first repetition test rejected `--runs`. The revised runner keeps observations and warm-ups with each group time. Six worker tests, ten restoration tests and the analyzer suite passed.

Each set uses the existing 511-frame pattern from `stimulus`. The generated captures contain known lags of 0, 96 and 4800 frames, with an additional known seven-frame origin offset. In dense search windows only, replace the silent background by alternating +1 and −1 before setting the exact markers. A skewed set has one dense window and two sparse ones. Rotate each successive triple and encode both job index and exact lag in the result. Require score exactly one. Do not interpret these lags as device delay. One 96000-value signed 16-bit reference and two 48000-value mono captures, including the immutable copy, use 384000 sample bytes. Compare all capture words after the joins. A change in the last frame is invisible to the estimator but invalidates the batch.

Each serial or pooled group processes at most four results. `std.tasks.for_n_bounded` preserves order and joins the group even under cancellation in Blood 0.0.29. The [signal fixture](../../../tests/analysis_io.c) raises SIGINT on the owner immediately after the second pre-dispatch read. The post-join check sees the pending event. No partial result or next group is allowed. A slow group can delay this observation. This does not bound delivery inside a job. A missing marker, interruption on output and storage exhaustion also have distinct failures. Capacity zero or one models a decision made before starting. OS thread creation failure and actual worker loss after dispatch remain unqualified.

## Process costs

From 06:11:09 to 06:11:14 UTC, 360 measured pairs covered 42660 marker results and 10740 groups in both arms together. The host and generic build match the [native cost audit](native-cost.md). One-minute load changed from 3.79 to 3.80. Totals were 153791 minor faults, zero major faults, 17952 voluntary and 141 involuntary switches. No simulated stream calls were logged. The visible scheduler capacity is distinct from the active-job limit.

Each row is **serial / trial**, with the trial capacity followed by the set count and background. Time in ms covers startup, building both inputs, scheduling, work, comparisons, reporting and exit. CPU is the sum of all child user and system work. Δ is the median paired CPU difference, MAD is median absolute deviation, and elapsed p95 uses nearest rank. Maximum peak is the largest Linux VmHWM.

| Capacity / sets and pattern | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Maximum VmHWM KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 / 1 sparse | 0.989 / 0.977 | 0.003 | 0.035 / 0.045 | 1.284 / 1.290 | 1.295 / 1.295 | 3156 / 3156 |
| 1 / 32 dense | 15.245 / 15.234 | 0.007 | 0.117 / 0.130 | 15.681 / 15.602 | 16.531 / 16.233 | 3156 / 3156 |
| 2 / 1 sparse | 0.944 / 1.733 | 0.779 | 0.031 / 0.088 | 1.218 / 1.708 | 1.260 / 1.789 | 3156 / 3424 |
| 2 / 5 skew | 1.875 / 2.689 | 0.809 | 0.011 / 0.019 | 2.058 / 2.206 | 2.102 / 2.228 | 3156 / 3432 |
| 2 / 32 sparse | 3.928 / 5.236 | 1.303 | 0.112 / 0.153 | 4.498 / 3.690 | 4.560 / 3.844 | 3156 / 3436 |
| 2 / 32 skew | 7.651 / 9.049 | 1.384 | 0.073 / 0.087 | 7.949 / 6.235 | 8.706 / 6.282 | 3156 / 3436 |
| 2 / 32 dense | 15.189 / 16.702 | 1.498 | 0.049 / 0.094 | 16.003 / 9.628 | 29.268 / 9.968 | 3156 / 3436 |
| 4 / 1 sparse | 0.941 / 1.841 | 0.897 | 0.012 / 0.026 | 1.133 / 1.660 | 1.201 / 1.733 | 3156 / 3444 |
| 4 / 5 skew | 1.911 / 2.998 | 1.083 | 0.013 / 0.043 | 3.116 / 2.220 | 3.126 / 2.270 | 3156 / 3472 |
| 4 / 32 sparse | 3.869 / 5.729 | 1.869 | 0.044 / 0.113 | 4.438 / 3.246 | 4.508 / 3.262 | 3156 / 3484 |
| 4 / 32 skew | 7.798 / 11.581 | 3.692 | 0.057 / 0.370 | 8.165 / 6.691 | 8.286 / 6.875 | 3156 / 3484 |
| 4 / 32 dense | 15.249 / 17.349 | 2.052 | 0.055 / 0.456 | 30.738 / 14.643 | 36.457 / 22.547 | 3156 / 3484 |

**Reject a default pool.** Both serial fallback controls have intervals crossing zero. All ten actual pool cases have positive CPU intervals and greater maximum peak RSS. Some batches finish sooner. Even the 32-set dense case at limit four has a 22.547 ms trial outlier. No vendor, processor-independent or real-time claim follows.

## Dispatch details

The first interval in each row is the paired whole-process CPU difference in ms. The next columns cover only dispatch through the last joined group, using Linux process and owner thread CPU clocks. Other CPU is their signed difference, including helper work. The owner clock surrounds the process reads. The approximately −0.002 ms serial difference shows the sampling offset. Keep the observed sign. Medians need not add. Switch counts V and I are whole-process voluntary and involuntary medians for the trial. N is measured groups **per arm**. The final columns are elapsed group p50 / p95 / p99 / maximum in **µs**. These use nearest ranks pooled within a workload, omit p99 for fewer than 100 groups, and include guard and dispatch overhead. Groups in a process are correlated. They are not ALSA periods.

| Capacity / sets | Δ CPU interval | Other CPU, both | Owner | Process | V | I | N | Serial group | Trial group |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 / 1 sparse | -0.016 to 0.029 | -0.002 / -0.002 | 0.120 | 0.118 | 1.000 | 0.000 | 30 | 114.6/118.7/–/120.5 | 114.2/128.9/–/129.3 |
| 1 / 32 dense | -0.058 to 0.077 | -0.002 / -0.002 | 14.136 | 14.134 | 1.000 | 0.000 | 720 | 590.2/613.7/641.7/904.0 | 591.1/609.1/631.3/1004.1 |
| 2 / 1 sparse | 0.746 to 0.821 | -0.002 / 0.225 | 0.390 | 0.607 | 5.000 | 0.000 | 30 | 115.8/143.9/–/159.3 | 394.1/474.5/–/577.3 |
| 2 / 5 skew | 0.792 to 0.817 | -0.002 / 0.851 | 0.943 | 1.799 | 11.000 | 0.000 | 120 | 251.7/365.0/371.7/376.6 | 224.5/446.0/468.3/468.9 |
| 2 / 32 sparse | 1.251 to 1.339 | -0.002 / 2.130 | 2.169 | 4.258 | 58.000 | 0.000 | 720 | 130.0/149.4/156.2/167.0 | 78.5/149.8/449.0/549.4 |
| 2 / 32 skew | 1.319 to 1.424 | -0.002 / 3.706 | 4.352 | 8.048 | 64.500 | 0.000 | 720 | 251.1/364.4/384.1/610.5 | 184.3/265.3/490.9/517.6 |
| 2 / 32 dense | 1.455 to 1.563 | -0.002 / 7.913 | 7.712 | 15.612 | 73.000 | 0.000 | 720 | 593.6/620.9/1194.9/1209.4 | 310.6/411.7/677.9/712.1 |
| 4 / 1 sparse | 0.884 to 0.909 | -0.002 / 0.322 | 0.387 | 0.706 | 7.000 | 0.000 | 30 | 114.8/121.0/–/121.2 | 428.7/568.1/–/581.5 |
| 4 / 5 skew | 1.067 to 1.133 | -0.002 / 1.358 | 0.787 | 2.137 | 24.000 | 0.000 | 120 | 252.9/372.5/375.1/376.7 | 209.4/553.7/595.1/623.6 |
| 4 / 32 sparse | 1.815 to 1.928 | -0.002 / 3.262 | 1.556 | 4.830 | 105.000 | 0.000 | 720 | 126.9/140.6/162.3/546.0 | 48.2/126.6/506.7/575.5 |
| 4 / 32 skew | 3.382 to 3.906 | -0.002 / 7.230 | 3.183 | 10.493 | 120.000 | 0.000 | 720 | 254.2/367.4/386.8/575.3 | 188.6/312.1/567.4/591.4 |
| 4 / 32 dense | 1.890 to 4.044 | -0.002 / 11.851 | 4.413 | 16.253 | 115.000 | 0.000 | 720 | 594.7/671.0/1195.7/1217.0 | 215.5/339.6/610.3/784.3 |

At four active jobs, 32 sparse sets reduced the pooled group median from 126.9 to 48.2 µs, while the first-group median rose from 140.7 to 469.5 µs. Group p99 rose from 162.3 to 506.7 µs. Full-process CPU includes startup, synchronization and shutdown. The clock samples cannot isolate queue wait, allocator traffic, every worker lifetime or idle cost individually. No independent machine or scheduler miss bound was measured.

## Thread and memory observations

The outer sandbox denied `PTRACE_TRACEME`. The same executable ran under strace inside a private bubblewrap namespace without host devices, sysfs or sockets. For a 32-set dense batch, serial and both fallback cases each made **zero** successful clones and requested zero stack mappings. Limits two and four gave three and five successful clones and requested 25362432 and 42270720 bytes of stack mappings respectively. Active job limits do not cap all runtime threads. Those are requested virtual bytes, distinct from resident memory. No socket or connect call was traced. These observations are for the tested runtime alone. No concurrency or stack-size assumption belongs in the native program.

## Reproduction

Run with an ordinary account in the device-free checkout. The measurement writes JSON to stdout. Keep that report private. The executable, profile shim and local report `build/worker-pairs-ab973a64-6b9b-4c59-a2f0-7e986b6701a5.json` had SHA-256 `52055b4bd5d85b2bc4831ade16756ba57428b325d6e7dd30c3a25185cf2278cc`, `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f` and `efbafe4b3b32e5de3c1845613e8e0b220f371229b14e9373094e0037dc6b92b6` respectively.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/analysis_io.so build/pcm.so
python3 -B tests/batches.py
python3 -B tests/batches.py --runs 30
```

For the separate trace, use a fresh output path and a host supporting private namespaces. The test helper refuses to replace an existing file. The trace below used the same executable SHA-256. The private binary is retained locally outside Git.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
test ! -e build/worker-trace-8527533e-23c8-4ceb-8896-7e3f7219925b
umask 077
PYTHONPATH=tests python3 -B - <<'PY'
from pathlib import Path
import os,tempfile
from analysis_workers import build
with tempfile.TemporaryDirectory() as tmp:
    exe = build(Path(tmp))
    with open("build/worker-trace-8527533e-23c8-4ceb-8896-7e3f7219925b","xb") as handle:
        handle.write(exe.read_bytes())
    os.chmod("build/worker-trace-8527533e-23c8-4ceb-8896-7e3f7219925b",0o700)
PY
sha256sum build/worker-trace-8527533e-23c8-4ceb-8896-7e3f7219925b
bwrap --unshare-all --die-with-parent --clearenv --setenv PATH /usr/bin:/bin \
  --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib \
  --symlink usr/lib64 /lib64 --ro-bind /etc/ld.so.cache /etc/ld.so.cache \
  --dev /dev --proc /proc --tmpfs /tmp --ro-bind "$(pwd)/build/worker-trace-8527533e-23c8-4ceb-8896-7e3f7219925b" /trial \
  --chdir /tmp -- /usr/bin/python3 -B - <<'PY'
import json,os,re,subprocess,hashlib
assert os.geteuid()!=0 and not os.path.lexists("/dev/snd")
binary="/trial"
rows = []
for capacity in ("serial","0","1","2","4"):
    args = [binary,"batch",capacity,"32","dense"]
    trace = subprocess.run(["/usr/bin/strace","-f","-qq","-e",
         "trace=clone,clone3,connect,socket,mmap",*args],env={},cwd="/tmp",timeout=15,
         stdin=subprocess.DEVNULL,capture_output=True,check=True)
    row = json.loads(trace.stdout)
    assert row["marks"]==[8192*j+(0,96,4800)[(j+j//3)%3] for j in range(96)]
    assert len(row["guards"])==48 and not row["qualified"]
    calls = trace.stderr.decode().splitlines()
    assert not any("connect(" in s or "socket(" in s for s in calls)
    threads = [s for s in calls if re.search(r"(?:clone3?|<\.\.\. clone3? resumed>)",s)
               and re.search(r" = [1-9][0-9]*$",s)]
    stacks = [int(n) for s in calls if "MAP_STACK" in s
              for n in re.findall(r"mmap\(NULL, (\d+),",s)]
    rows.append(dict(capacity=capacity,limit=row["limit"],clones=len(threads),
                     stack_count=len(stacks),stack_request=sum(stacks)))
print(json.dumps(dict(binary=hashlib.sha256(open(binary,'rb').read()).hexdigest(),rows=rows)))
PY
```
