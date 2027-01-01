"""Paired costs for serial file analysis and validation on the same synthetic PCM."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import resource
import shutil
import signal
from statistics import median
import struct
import subprocess
import sys
import tempfile
import time
import unittest


BUILD = Path(__file__).resolve().parents[1] / "build"
# Hz, precision, frames, spacing of (-S, S-1) impulses (0 for silence).
CASES = {"startup": (0, 0, 0, 0), "one": (44100, 16, 1, 1),
         "tail": (88200, 32, 4097, 4096), "second": (48000, 24, 48000, 2),
         "silence": (96000, 32, 960000, 0), "full": (96000, 32, 960000, 1)}


def invoke_timed(root, binary, args, env, timeout):
    """Observe one whole child, with all validation outside the interval."""
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.perf_counter_ns()
    result = subprocess.run([binary, *args], cwd=root, env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=timeout)
    wall = (time.perf_counter_ns() - start) / 1e6
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    user = (after.ru_utime - before.ru_utime) * 1000
    system = (after.ru_stime - before.ru_stime) * 1000
    return result, dict(wall_ms=wall, cpu_ms=user + system, user_ms=user, system_ms=system,
                        minor_faults=after.ru_minflt - before.ru_minflt,
                        major_faults=after.ru_majflt - before.ru_majflt,
                        voluntary=after.ru_nvcsw - before.ru_nvcsw,
                        involuntary=after.ru_nivcsw - before.ru_nivcsw)


def measure(root, source, binary, args, expected, *, timeout=5, error=b"", fault=""):
    """Time only the process. Collect CPU for all child threads and Linux VmHWM."""
    profile = root / "profile"
    profile.write_bytes(b"")
    env = dict(LD_PRELOAD=str(BUILD / "pcm.so"), AE7_CASE="", AE7_PROFILE="profile",
               AE7_PCM_LOG="streams", ALSA_CONFIG_PATH="/no/system/config")
    if fault:
        env["LD_PRELOAD"] += ":" + str(BUILD / "analysis_io.so")
        env["ANALYSIS_FAULT"] = fault
    result, metrics = invoke_timed(root, binary, args, env, timeout)
    if (root / "source").read_bytes() != source:
        raise ValueError("source bytes changed")
    if (result.returncode != int(bool(error)) or result.stderr != error or
            (expected is not None and result.stdout != expected)):
        raise ValueError("unexpected command result")
    fields = list(map(int, profile.read_bytes().split()))
    if len(fields) != 7 or fields[0] <= 0 or any(fields[1:]) or (root / "streams").exists():
        raise ValueError("missing profile or unexpected I/O")
    return result.stdout, dict(metrics, peak_kib=fields[0])


def prepare(name):
    rate, bits, frames, spacing = CASES[name]
    if name == "startup":
        return b"", ["--version"], None
    scale = 1 << (bits - 1)
    impulse = struct.pack("<hh" if bits == 16 else "<ii", -scale, scale - 1)
    if spacing:
        period = impulse + bytes((spacing - 1) * len(impulse))
        source = (period * math.ceil(frames / spacing))[:frames * len(impulse)]
    else:
        source = bytes(frames * len(impulse))
    fmt = {16: "S16_LE", 24: "S24_IN32_LE", 32: "S32_LE"}[bits]
    peak = (scale * (256 if bits == 24 else 1)) if spacing else 0
    return source, ["analyze", "pcm", "source", str(rate), fmt, str(frames)], f"{frames} {peak}\n".encode()


def verify_summary(name, data, fmt):
    """Check the first line against the stimulus. All later lines must match it exactly."""
    rate, bits, frames, spacing = CASES[name]
    active = math.ceil(frames / spacing) if spacing else 0
    scale = 1 << (bits - 1)
    result = json.loads(data)
    expected = dict(schema="ae7.analysis.v1", frames=frames, rate_hz=rate, format=fmt, channels=[])
    for index, slot in enumerate(("FL", "FR")):
        peak = scale - index if active else 0
        channel = dict(slot=slot, state="signal" if active else "silence", zeros=frames - active,
                       positive_full_scale=active * index, negative_full_scale=active * (1 - index),
                       peak_abs=peak, peak_dbfs=None, rms_dbfs=None)
        if active:
            level = 20 * math.log10(peak / scale)
            for key, target in (("peak_dbfs", level), ("rms_dbfs", level + 10 * math.log10(active / frames))):
                value = result["channels"][index][key]
                if type(value) not in (int, float) or not abs(target - value) <= 1e-6:
                    raise ValueError("incorrect level")
                channel[key] = value
        expected["channels"].append(channel)
    if result != expected or len(data) > 4096 or data.count(b"\n") != 1 or not data.endswith(b"\n"):
        raise ValueError("incorrect analysis summary")


def compare(root, executables, name, runs):
    source, args, check = prepare(name)
    (root / "source").write_bytes(source)
    expected = {"validate": check, "analyze": None}
    if name != "startup":
        # Both paths must handle revocation. Inject it outside the timed pairs.
        for fault in ("interrupt", "emit"):
            env = dict(LD_PRELOAD=str(BUILD / "analysis_io.so"), ANALYSIS_FAULT=fault)
            for _, binary in executables:
                result = subprocess.run([binary, *args], cwd=root, env=env, stdin=subprocess.DEVNULL,
                                        capture_output=True, timeout=5)
                failure = (1, b"ae7: canceled by signal 2\n") if fault == "interrupt" else (-signal.SIGINT, b"")
                if (result.returncode, result.stderr) != failure:
                    raise ValueError("interruption was not handled")
                if result.stdout or (root / "source").read_bytes() != source:
                    raise ValueError("unexpected side effect at interruption")
    pairs = []
    for i in range(runs + 2):
        pair = {}
        for key, binary in executables[::1 if i % 2 == 0 else -1]:
            line, pair[key] = measure(root, source, binary, args, expected[key])
            if expected[key] is None:
                if name == "startup":
                    if not line.startswith(b"ae7-linux ") or not line.endswith(b"\n"):
                        raise ValueError("incorrect version")
                    expected["analyze"] = line
                else:
                    verify_summary(name, line, args[4])
                expected[key] = line
        pairs.append(pair)
    measured = pairs[2:]
    row = dict(case=name, frames=CASES[name][2], source_bytes=len(source), pairs=runs,
               warmup=pairs[:2], observations=measured)
    for key, _ in executables:
        summary = {k: median(p[key][k] for p in measured) for k in measured[0][key]}
        elapsed = sorted(p[key]["wall_ms"] for p in measured)
        summary["wall_p95_ms"] = elapsed[math.ceil(.95 * runs) - 1]
        summary["wall_max_ms"] = elapsed[-1]
        if runs >= 100:
            summary["wall_p99_ms"] = elapsed[math.ceil(.99 * runs) - 1]
        row[key] = summary
    row["paired_delta"] = {k: median(p["analyze"][k] - p["validate"][k] for p in measured)
                           for k in ("cpu_ms", "wall_ms", "peak_kib")}
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--case", choices=CASES, action="append")
    options = parser.parse_args()
    if options.runs % 2 or not 4 <= options.runs <= 100:
        parser.error("expected an even number of runs from 4 to 100")
    if os.path.lexists("/dev/snd") or os.geteuid() == 0:
        parser.error("requires an ordinary account without /dev/snd")
    from quality_build import build

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        programs = [("validate", build(root, "analysis_control")), ("analyze", BUILD / "ae7")]
        hashes = {key: hashlib.sha256(exe.read_bytes()).hexdigest() for key, exe in programs}
        info = dict(sha256=hashes, platform=platform.machine(), kernel=platform.release(),
                    cpus=len(os.sched_getaffinity(0)), load_before=os.getloadavg(),
                    clock=time.get_clock_info("perf_counter").implementation)
        info["workloads"] = [compare(root, programs, case, options.runs) for case in options.case or CASES]
        info["load_after"] = os.getloadavg()
        print(json.dumps(info, allow_nan=False))


class CostChecks(unittest.TestCase):
    def test_profiler_refusals(self):
        cmd = [sys.executable, "-B", Path(__file__).with_name("analysis_memory.py"), "--runs", "2", "--case", "1"]
        for extra, failure in ((["--case", "1"], b"expected distinct grid cases in range"),
                               (["--case", "27"], b"expected distinct grid cases in range"),
                               (["--runs", "3"], b"expected an even number of runs from 2 to 100")):
            p = subprocess.run([*cmd, *extra], timeout=10, capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
            self.assertTrue(p.stderr.endswith(failure+b"\n"), p.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            # Change only the separate profiler process's reply. Build the
            # actual control and run the original CLI on real temporary files.
            program = Path(tmp)/"blood"
            program.write_text("""#!/usr/bin/env python3
import json, os, subprocess, sys
cmd = [os.environ["REAL_BLOOD"], *sys.argv[1:]]
if sys.argv[1] != "profile" or "--alloc" not in sys.argv:
    os.execv(cmd[0], cmd)
data = json.loads(subprocess.check_output(cmd, timeout=30))
data["note"] = "PRIVATE-CANARY"
if os.environ["CHANGE"] == "target":
    data["target"]["entry"] = "PRIVATE-CANARY"
elif os.environ["CHANGE"] == "lost":
    data["heap_live"]["dropped"] = 1
elif os.environ["CHANGE"] == "copies":
    data["alloc"]["buffer_copies"] += 1
else:
    data["alloc"]["runtime_sites"][0]["bytes"] += 1
print(json.dumps(data))
""")
            program.chmod(0o700)
            for change in ("target", "lost", "copies", "site"):
                with self.subTest(change=change):
                    env = dict(os.environ, REAL_BLOOD=shutil.which("blood"), PATH=tmp+os.pathsep+os.environ["PATH"],
                               CHANGE=change)
                    result = subprocess.run(cmd, env=env, capture_output=True, timeout=180)
                    self.assertEqual((result.returncode, result.stderr),
                                     (1, b"allocation comparison failed for case 1\n"))
                    self.assertEqual(result.stdout, b"")

    def test_heap_and_observer(self):
        cmd = [sys.executable, "-B", Path(__file__).with_name("analysis_memory.py")]
        result = subprocess.run([*cmd, "--runs", "2", "--case", "1", "--case", "5"],
                                capture_output=True, timeout=180)
        self.assertEqual(result.returncode, 0, result.stderr)
        for forbidden in (b"/tmp/", str(Path.home()).encode(), b"fn_name", b"runtime_sites", b"checksum"):
            self.assertNotIn(forbidden, result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual(report["runs"], 2)
        self.assertEqual(report["warmups"], 2)
        self.assertNotEqual(report["sha256"]["analyze"], report["sha256"]["validate"])
        self.assertEqual([(r["case"], r["frames"]) for r in report["workloads"]], [(1, 2), (5, 4097)])
        for row in report["workloads"]:
            self.assertEqual(row["fault_checks"], 4)
            for key in ("validate", "analyze"):
                counters = row["heap"][key]
                sites = counters["sites"]
                self.assertEqual(sum(x["count"] for x in sites.values()), counters["heap_allocs"])
                self.assertEqual(sum(x["bytes"] for x in sites.values()), counters["heap_bytes"])
                self.assertGreaterEqual(counters["heap_bytes"], counters["peak_bytes"])
                self.assertGreaterEqual(counters["peak_bytes"], row["source_bytes"])
                self.assertEqual((counters["live_count"], counters["live_bytes"]), (0, 0))
                self.assertEqual(counters["buffer_copies"], 0)
                self.assertEqual(sites["snapshot"]["count"], 1)
                self.assertEqual(sites["buffers"]["count"], (row["frames"]+4095)//4096)
                self.assertEqual(sites["energy"]["count"], 0)
            self.assertGreater(row["heap"]["analyze"]["sites"]["output"]["count"], 0)
            for kind in ("timing", "observer"):
                pair = row[kind]
                for field in ("observations", "warmup"):
                    self.assertEqual([list(x) for x in pair[field]], [["control", "trial"], ["trial", "control"]])
                for arm in ("control", "trial"):
                    self.assertIsInstance(pair[arm]["cpu_ms"], (int, float))
                    self.assertIsInstance(pair[arm]["wall_p95_ms"], (int, float))
            self.assertGreater(row["timing"]["control"]["peak_kib"], 0)
            self.assertGreater(row["timing"]["trial"]["peak_kib"], 0)
            self.assertNotIn("peak_kib", row["observer"]["control"])
            self.assertGreater(row["observer"]["trial"]["observed_kib"], 0)

    def test_identical_report_cannot_hide_changed_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = bytes.fromhex("0000004000000040")
            (root / "source").write_bytes(source)
            # A real child changes FL by one source unit and prints the same line.
            child = ("from pathlib import Path\n"
                     "Path('source').write_bytes(bytes.fromhex('ffffff3f00000040'))\n"
                     "print('ok')")
            with self.assertRaisesRegex(ValueError, "^source bytes changed$"):
                measure(root, source, sys.executable, ["-B", "-c", child], b"ok\n")

    def test_paired_tail(self):
        result = subprocess.run([sys.executable, "-B", __file__, "--runs", "4", "--case", "tail"],
                                capture_output=True, timeout=180)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b'"pairs"', result.stdout)
        self.assertNotIn(b"/tmp/", result.stdout)
        row, = json.loads(result.stdout)["workloads"]
        self.assertEqual(row["frames"], 4097)
        self.assertEqual(row["pairs"], 4)
        self.assertEqual(len(row["observations"]), 4)
        self.assertIn("cpu_ms", row["paired_delta"])
        for key in ("validate", "analyze"):
            for field in ("cpu_ms", "user_ms", "system_ms", "peak_kib", "wall_p95_ms"):
                self.assertIsInstance(row[key][field], (int, float))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[__file__])
    else:
        main()
