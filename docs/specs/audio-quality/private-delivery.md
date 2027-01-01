# Private delivery of a generated dry pattern

**2027-01-01 UTC.** The [first delivery](peak-budget.md#first-failures) tested a fixed 16-byte result. Starting at `470825d1bda1827bdf31ca25f1d229cacdef69ec`, this increment connects the [integer renderer](../../../tests/render.blood.in) to the [test file boundary](../../../tests/export.blood.in). The new behavior exists only in a disposable test executable. The installed analyzer still cannot write an output file. Never provide personal material, a real destination or live permission to these tests.

## Binding and failure cases

The first preview for one S16 frame returned 2 and no result. Four additional file and consent cases failed because this entry point was missing. The [22-test suite](../../../tests/export.py) now verifies these constraints alongside its separate rounding and dither checks.

* A plan snapshot is a regular, nonempty UTF-8 file of at most 1024 bytes. Validate its path and open descriptor before and after reading. The same closed `ae7.render.fixture.v1` parser serves both dry tests. Memory comparison requires `memory`. The file test requires `private-fixture`, which names exactly one constant test destination. Unknown keys, duplicate fields, extra flags, cycles, other nodes, ambiguous channels, invalid shapes, FIFO, symlink, malformed UTF-8 and non-fixture content fail before creation.
* Accept only a generated pattern of minimum FL and maximum FR at frame zero, then +1 and −1 in source units. Test empty and one-node bypass. For S16, S24 in 32 and S32 the reviewed bytes matched the independent original at 1, 4096, 4097 and 960000 frames with respective rates 44100, 48000, 88200 and 96000 Hz. No quantization, silence substitution, gain, automation, dither or second rendering is involved.
* Preview prints a bounded description, creates nothing and conveys no permission. The separate saving fixture prepares the actual bytes first. It shows the fixed destination and a fresh random challenge only on the private controlling terminal. The two-second response window serves an automated pseudo-terminal test, never a proposed deadline for a person. Test EOF, refusal, wrong and replayed answers, missing terminal, cancellation and expiry. The test never obtains consent for another file or any live action.
* Recheck exact plan bytes and identity, every input word, a private owner-matched parent descriptor and the still-vacant name. One final-word change on the second read, an invalid 24-bit extension, a semantically equivalent same-length plan edit with restored mtime and an identical-content plan replacement all failed. A newly occupied name survived inspection and the exclusive-create race. No operation unlinks a replacement by name.
* Request mode 0600, exclusive, no-follow and close-on-exec, relative to the pinned parent. A stricter umask stays in effect. Check the invoking owner, mode, single link, byte count and final entry. A parent move, extra link, mode change, replacement, full disk, failed sync, failed close or failed report preserves the available information about the remaining file. Directory close is reported separately.
* The initial OS fixtures had no way to inject a recoverable short write or a late link or mode change. The first cancellation and late-link requests therefore reported all 32776 bytes complete. A subsequent mode test encountered the previous destination. Repeating the mode case in its own directory reproduced the incorrect complete result. The [filesystem fault fixture](../../../tests/sound.c) now forces the first seven bytes, checks the continued offset, and can inject cancellation, an extra link or a permission change. A successful short write resumes at byte seven. Cancellation stops before the next write and reports seven or 65536 bytes according to the case. If the only write finished, pending interruption and complete delivery are reported together. A write failure after seven bytes and a failed close preserve both errors.

At most 7680000 bytes each for the integer source and frozen payload, a 32768-byte input read, the small plan and metadata are needed before runtime and allocation overhead. Rechecking reads bounded chunks without a second input snapshot. The maximum result takes 118 full-or-final write requests at a 65536-byte cap if none return short. A regular file or sync operation can still stall. The fixture validates the contents and destination through the specified checks. It cannot prevent a later change, certify durability through a crash or guarantee prompt revocation during blocking kernel I/O.

## Process costs

One x86-64 Mint 22.3 system with an Intel Core i9-9900K, 16 available CPUs, `powersave` observed on CPU 0, Linux 7.0.0-56-generic, Blood 0.0.29 generic, Clang 19.1.1 and Python 3.12.3. Both runs produced executable SHA-256 `90f4bf44383821222cdef0438c02fbdc02531f8c6f033e29d6b5c197f706ff68`. The [test builder](../../../tests/quality_build.py) rejects ALSA imports. The measurements use real files in private temporary directories with no injected faults or sound shim. Only generated data enter the tests.

Each row is **control / delivery** for 30 pairs in alternating order after two warm-up pairs. Labels give Hz, bits and frames. Time in ms. CPU includes the child user and system time including launch. Δ is the median paired difference. MAD is median absolute deviation. Elapsed uses a monotonic clock and includes process creation, terminal interaction when present, file operations, sync and teardown. The p95 uses nearest rank. Building, producing the original file and checking saved bytes are outside the timing window. Parent CPU for generating and relaying the answer is excluded. No speed selection or deadline test.

**Preview control.** The first run from 05:02:00 to 05:02:22 UTC observed one-minute loads of 4.41 and 4.75 at its endpoints. The child resource accounting included 317853 minor faults, zero major faults, 953 voluntary and 47 involuntary context switches. The maximum RSS reported by `wait4` includes the forked Python launcher and is unsuitable for attributing the program's working set.

| Hz-bits-frames | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Fork peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 44100-16-1 | 1.416 / 1.647 | 0.181 | 0.126 / 0.145 | 2.326 / 17.345 | 2.335 / 21.754 | 15704 / 15704 |
| 48000-24-4097 | 1.599 / 1.826 | 0.213 | 0.134 / 0.166 | 2.549 / 18.956 | 2.990 / 21.969 | 15712 / 15712 |
| 88200-32-88200 | 3.558 / 4.264 | 0.722 | 0.121 / 0.146 | 5.091 / 51.458 | 5.377 / 54.799 | 17028 / 17028 |
| 96000-32-960000 | 24.432 / 31.840 | 6.954 | 0.340 / 0.961 | 30.226 / 855.334 | 30.959 / 1438.419 | 30676 / 30676 |

**Refusal control.** Repeat both sides through the review prompt. Refuse one and confirm the other. Read Linux `VmHWM` for each child at the prompt, before responding, to isolate post-exec peak memory through preparation. This gives no direct memory observation of the subsequent write or sync. From 05:02:47 to 05:03:04 UTC the one-minute loads were 4.58 and 5.07. The counters recorded 317359 minor faults, zero major faults, 1043 voluntary and 73 involuntary switches.

| Hz-bits-frames | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Prompt peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 44100-16-1 | 1.467 / 1.648 | 0.140 | 0.103 / 0.142 | 2.823 / 18.400 | 2.899 / 23.083 | 1976 / 1972 |
| 48000-24-4097 | 1.568 / 1.777 | 0.198 | 0.082 / 0.092 | 2.678 / 21.724 | 2.853 / 24.564 | 2036 / 2040 |
| 88200-32-88200 | 3.662 / 4.314 | 0.616 | 0.150 / 0.225 | 5.434 / 38.944 | 5.442 / 215.602 | 3356 / 3356 |
| 96000-32-960000 | 24.263 / 31.241 | 6.706 | 0.310 / 0.611 | 27.543 / 467.689 | 31.085 / 588.234 | 16976 / 16976 |

The long elapsed tails during delivery dwarf the corresponding CPU differences. The observations combine filesystem and scheduling behavior. These runs do not isolate a cause or predict another storage device. There are too few independent sessions for rare-tail or portability claims.

| Local untracked report | SHA-256 |
| --- | --- |
| `build/dry-pairs-6aaa27ec-9d7c-48f1-afe5-a0fba69fa872.json` | `1c30ac72f810719c8c7e2decb663d7828a303272729feb0f6adf68ac88dd0b0f` |
| `build/dry-review-6e2b1f6e-6235-4d9c-be69-8867e324c602.json` | `6e40e84783d1fc9a69e2c321531499f28e5750ed8980e8e2b4fc2785fb9f4d16` |

## Repeat the tests

Use an ordinary account in the existing checkout on Linux with no access to host sound. The timing script combines the two runs. Execute once with `review = False` and again with `review = True`. It prints aggregates and individual measurements without samples, paths or terminal challenges. Both settings were rechecked with two pairs per workload. Timing varies.

```sh
set -e
test "$(id -u)" -ne 0
test ! -e /dev/snd
export BLOOD_JOBS=2
make build/version.blood build/sound.so
python3 -B tests/render.py
python3 -B tests/export.py
PYTHONPATH=tests python3 -B - <<'PY'
import json, os, platform, pty, re, select, struct, subprocess, tempfile, time
from pathlib import Path
from export import terminal
from quality_build import build
from quality_cost import compare, sha
from render import plan

assert not Path("/dev/snd").exists() and os.getuid()
review = False  # Repeat with True to compare refusal and delivery at the prompt.
rows = []
report = dict(start=time.strftime("%FT%TZ", time.gmtime()), load=os.getloadavg(),
              kernel=platform.release(), cpu_count=len(os.sched_getaffinity(0)),
              clock=time.get_clock_info("perf_counter").implementation, runs=30, rows=rows)
with tempfile.TemporaryDirectory() as tmp:
    binary = build(Path(tmp), "export")
    report["binary"] = sha(binary)
    for rate, bits, n in ((44100,16,1), (48000,24,4097), (88200,32,88200), (96000,32,960000)):
        fmt = {16:"S16_LE",24:"S24_IN32_LE",32:"S32_LE"}[bits]
        pack = struct.Struct("<hh" if bits == 16 else "<ii").pack
        half = 1 << (bits-1)
        raw = pack(-half, half-1) + pack(1,-1)*(n-1)
        spec = plan(rate_hz=rate, format=fmt, frames=n, destination="private-fixture")
        summary = f"synthetic {fmt} {rate} FL FR {n} frames dry {len(raw)} bytes".encode()

        def sample(key):
            save = key == "trial"
            with tempfile.TemporaryDirectory(dir=tmp) as wd:
                root = Path(wd)
                folder = root / "private-marker"
                folder.mkdir(mode=0o700)
                dest = folder / "take.raw"
                (root / "source").write_bytes(raw)
                (root / "private-plan").write_text(spec)
                master, slave = pty.openpty()
                try:
                    start = time.perf_counter_ns()
                    with subprocess.Popen([binary, "save-plan" if save or review else "preview-plan"],
                                          cwd=root, env={}, stdin=slave, preexec_fn=terminal,
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
                        try:
                            pidfd = os.pidfd_open(child.pid)
                            try:
                                peak = None
                                if save or review:
                                    assert select.select([master,pidfd],[],[],5)[0] == [master]
                                    prompt = os.read(master,1024)
                                    match = re.fullmatch(re.escape(summary) +
                                        rb" private-marker/take\.raw (SAVE [a-f0-9]{16})\r?\n", prompt)
                                    assert match and not dest.exists()
                                    if review:
                                        status_lines = Path(f"/proc/{child.pid}/status").read_text().splitlines()
                                        peak = int(next(s for s in status_lines if s.startswith("VmHWM:")).split()[1])
                                    os.write(master, match[1]+b"\n" if save else b"no\n")
                                assert select.select([pidfd],[],[],5)[0] == [pidfd]
                                pid, status, usage = os.wait4(child.pid,0)
                                child.returncode = os.waitstatus_to_exitcode(status)
                                wall = (time.perf_counter_ns()-start)/1e6
                            finally:
                                os.close(pidfd)
                            refused = review and not save
                            assert pid == child.pid and child.returncode == int(refused)
                            assert child.stderr.read() == (b"not created: canceled\n" if refused else b"")
                            line = child.stdout.read()
                        finally:
                            if child.poll() is None:
                                child.kill()
                                child.wait(timeout=2)
                finally:
                    os.close(master)
                    os.close(slave)
                if save:
                    assert line == f"complete {len(raw)} closed\n".encode()
                    assert dest.read_bytes() == raw and dest.stat().st_mode & 0o7777 == 0o600
                else:
                    assert line == (b"" if review else summary+b"\n") and not list(folder.iterdir())
                assert (root / "source").read_bytes() == raw and (root / "private-plan").read_text() == spec
                return dict(cpu_ms=1000*(usage.ru_utime+usage.ru_stime), wall_ms=wall,
                            user_ms=1000*usage.ru_utime, system_ms=1000*usage.ru_stime,
                            peak_kib=peak if review else usage.ru_maxrss, fork_kib=usage.ru_maxrss, minor_faults=usage.ru_minflt,
                            major_faults=usage.ru_majflt, voluntary=usage.ru_nvcsw,
                            involuntary=usage.ru_nivcsw)
        rows.append(compare(30, f"{rate}-{bits}-{n}", sample))
report["end_load"] = os.getloadavg()
report["end"] = time.strftime("%FT%TZ", time.gmtime())
print(json.dumps(report, allow_nan=False))
PY
```
