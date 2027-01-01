"""Matched Q03 and Q16 process costs. Synthetic inputs and linked devices only."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import resource
import signal
from statistics import median
import struct
import subprocess
import sys
import tempfile
import time
import unittest

import period
from analysis_cost import BUILD, measure
from peaks import FACTORS, convolution
from quality_build import build


def verify_stream(payload, calls, reference, expected):
    """Require the same accepted samples and call count in the profile pass."""
    if payload != reference:
        raise ValueError("accepted bytes changed")
    if calls != expected:
        raise ValueError("transfer count changed")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(runs, case, sample):
    names = ("control", "trial")
    pairs = []
    for i in range(runs + 2):
        pairs.append({name: sample(name) for name in (names if i % 2 == 0 else reversed(names))})
    measured = pairs[2:]
    row = dict(case=case, warmup=pairs[:2], observations=measured)
    for name in names:
        values = [p[name] for p in measured]
        fields = {key: median(v[key] for v in values) for key in values[0]}
        elapsed = sorted(v["wall_ms"] for v in values)
        fields["wall_p95_ms"] = elapsed[math.ceil(.95 * runs) - 1]
        fields["wall_max_ms"] = elapsed[-1]
        fields["cpu_mad_ms"] = median(abs(v["cpu_ms"] - fields["cpu_ms"]) for v in values)
        if "peak_kib" in fields:
            fields["peak_max_kib"] = max(v["peak_kib"] for v in values)
        row[name] = fields
    row["paired_delta"] = {k: median(p["trial"][k] - p["control"][k] for p in measured)
                           for k in ("cpu_ms", "wall_ms", "peak_kib") if k in row["trial"]}
    return row


def peak_reference(factor):
    # Each side has a single adjacent equal pair. Translate the independently
    # scattered response by its original offset, removing the declared delay.
    ref = dict(factor=factor, delay=16*factor, qualified=False, left=[], right=[])
    for key, start, level in (("", 8191, 3*2**29), ("right_", 4095, -2**30)):
        values = list(map(abs, convolution([level, level], factor)))
        peak = max(values)
        ref[key+"sample_peak"] = abs(level)/2**31
        ref[key+"peak"] = peak
        ref[key+"index"] = values.index(peak) + (start-16)*factor
        ref[key+"dbtp"] = 20*math.log10(peak)
    return ref


def peaks(root, runs):
    bins = {}
    for key, name in (("control", "analysis_control"), ("trial", "peaks")):
        work = root / name
        work.mkdir()
        bins[key] = build(work, name)
    raw = b"".join(struct.pack("<ii", 3*2**29 if n >= 8191 else 0, -2**30 if n in (4095, 4096) else 0)
                   for n in range(8193))
    (root / "source").write_bytes(raw)
    rows = []
    for rate, factor in FACTORS.items():
        args = ["analyze", "pcm", "source", str(rate), "S32_LE", "8193"]
        expected = {"control": b"8193 1610612736\n", "trial": None}
        ref = peak_reference(factor)
        for binary in bins.values():
            for fault, code in (("interrupt", 1), ("emit", -signal.SIGINT)):
                env = dict(LD_PRELOAD=str(BUILD / "analysis_io.so"), ANALYSIS_FAULT=fault)
                r = subprocess.run([binary, *args], cwd=root, env=env, stdin=subprocess.DEVNULL,
                                   capture_output=True, timeout=5)
                if r.returncode != code or r.stdout or (root / "source").read_bytes() != raw:
                    raise ValueError("unexpected interrupt behavior")

        def sample(name):
            line, metrics = measure(root, raw, bins[name], args, expected[name])
            if expected[name] is None:
                result = json.loads(line)
                if result.keys() != ref.keys() or result["qualified"] is not False:
                    raise ValueError("incorrect peak report")
                for k, value in ref.items():
                    tol = 1e-10 if "dbtp" in k else 1e-11 if k in ("peak", "right_peak") else 0
                    if not (abs(value-result[k]) <= tol if tol else value == result[k]):
                        raise ValueError(f"incorrect peak field {k}")
                expected[name] = line
            return metrics

        row = compare(runs, f"peaks-{rate}", sample)
        row.update(actual=json.loads(expected["trial"]), reference=ref)
        rows.append(row)
    return dict(binary_sha256={k: sha(v) for k, v in bins.items()},
                source_sha256=hashlib.sha256(raw).hexdigest(), frames=8193, format="S32_LE", workloads=rows)


class TimedInvoke:
    """Time a single linked-fixture invocation including the pseudo-terminal."""

    def invoke(self, *args):
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.perf_counter_ns()
        result = super().invoke(*args)
        wall = (time.perf_counter_ns() - start) / 1e6
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        user = (after.ru_utime - before.ru_utime) * 1000
        system = (after.ru_stime - before.ru_stime) * 1000
        self.metrics = dict(cpu_ms=user + system, wall_ms=wall, user_ms=user, system_ms=system,
                            minor_faults=after.ru_minflt - before.ru_minflt,
                            major_faults=after.ru_majflt - before.ru_majflt,
                            voluntary=after.ru_nvcsw - before.ru_nvcsw,
                            involuntary=after.ru_nivcsw - before.ru_nivcsw)
        return result


class Timed(TimedInvoke, period.Period):
    def profile(self, binary, case, reference, calls, settings=(48000, "S16_LE", 43, 129)):
        # AE7_PROFILE bypasses observed(), so this separate pass has no
        # attempt log and cannot stand in for the cancellation tests.
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            return self._profile(Path(tmp), binary, case, reference, calls, settings)

    def _profile(self, run, binary, case, reference, calls, settings):
        self.binary = binary
        self.log.write_text("")
        env = dict(AE7_ROOT=str(self.root), AE7_LOG=str(self.log), AE7_EXPANDED="1", AE7_CASE=case,
                   AE7_PCM_LOG=str(run / "streams"), AE7_BYTES=str(run / "accepted"),
                   ALSA_CONFIG_PATH="/no/system/config", AE7_PROFILE=str(run / "memory"))
        rate, fmt, frames, buffer = settings
        args = ["pcm", "test", "duplex", "--rate", str(rate), "--format", fmt,
                "--period", str(frames), "--buffer", str(buffer), "--apply"]
        result = self.invoke(args, env, "APPLY\n", None, True, -1)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        for side in ("playback", "capture"):
            self.assertIn(f"{side} frames={rate}", result.stdout)
        self.assertEqual(self.log.read_text().splitlines(), ["ro 9", "rw 9"])
        lines = (run / "streams").read_text().splitlines()
        words = struct.iter_unpack("<hh" if fmt == "S16_LE" else "<ii", reference)
        peak = max(abs(x[0]) for x in words)
        self.assertIn(f"drain frames={rate} peak={peak} channels=2", lines)
        captured = "1234,32768" if fmt == "S16_LE" else "2147483647,2147483648"
        self.assertIn(f"capture frames={rate} peak={captured}", result.stdout)
        self.assertIn(f"drop capture frames={rate}", lines)
        self.assertEqual(lines[-2:], ["close capture", "close playback"])
        self.assertFalse(any(line.startswith("io ") for line in lines))
        summary, *trace = (run / "memory").read_text().splitlines()
        high, prep, loop, fixture, count, polls, wakes = map(int, summary.split())
        self.assertEqual(bool(trace), case == "period-timed")
        self.turns = [tuple(map(int, t.split())) for t in trace]
        self.assertTrue(high > 0 and prep > 0 and loop >= fixture > 0)
        verify_stream((run / "accepted").read_bytes(), count, reference, calls)
        return dict(self.metrics, peak_kib=high, calls=count, polls=polls, wakes=wakes,
                    prep_ns=prep, loop_ns=loop, sample_ns=fixture)

    def paired(self, runs):
        for case, error in (("period-write", "canceled by signal 2"),
                            ("period-guard", "mixer event invalidated transfer")):
            a = self.duplex(self.control, case, 43, 129, error)
            b = self.duplex(self.trial, case, 43, 129, error)
            self.assertEqual(a[0], [("playback", 129, 129), ("capture", 43, 43)])
            self.assertEqual(b[0], [("playback", 43, 43)])
            self.assertEqual(b[2], a[2][:172])
            self.assertNotIn("state", b[1])

        traces = {}
        reference = None
        bins = dict(control=self.control, trial=self.trial)

        def sample(name):
            nonlocal reference
            key = (name, case)
            if profile:
                return self.profile(bins[name], case, reference, len(traces[key]))
            attempts, lines, payload, _ = self.duplex(bins[name], case, 43, 129)
            self.check_bytes(payload)
            if reference is None:
                reference = payload
            verify_stream(payload, len(attempts), reference, len(traces.setdefault(key, attempts)))
            self.assertEqual(traces[key], attempts)
            self.assertIn("drain frames=48000 peak=32 channels=2", lines)
            self.assertEqual(sum(rc == -11 for _, _, rc in attempts), 2 if case == "period-short" else 0)
            self.assertTrue(any(n < 43 for _, n, _ in attempts))
            return dict(self.metrics, calls=len(attempts))

        rows = []
        for profile in (False, True):
            for case in ("period-full", "period-short"):
                row = compare(runs, case + ("-profile" if profile else "-logged"), sample)
                rows.append(row)
        return dict(binary_sha256={k: sha(v) for k, v in bins.items()}, period=43, buffer=129,
                    accepted_sha256=hashlib.sha256(reference).hexdigest(), workloads=rows)


@contextmanager
def build_messages():
    # The linked builder inherits stdout. Keep its progress out of JSON.
    output = os.dup(1)
    try:
        os.dup2(2, 1)
        yield
    finally:
        os.dup2(output, 1)
        os.close(output)


@contextmanager
def duplex_fixture():
    p = Timed()
    try:
        with build_messages():
            period.Period.setUpClass()
        p.setUp()
        yield p
    finally:
        p.doCleanups()
        period.Period.doClassCleanups()
    if period.Period.tearDown_exceptions:
        raise RuntimeError("fixture cleanup failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    runs = parser.parse_args().runs
    if not 2 <= runs <= 100 or runs % 2:
        parser.error("expected an even number of runs from 2 to 100")
    report = dict(started_utc=time.strftime("%FT%TZ", time.gmtime()), runs=runs, warmups=2,
                  kernel=platform.release(), machine=platform.machine(), cpus=len(os.sched_getaffinity(0)),
                  load_before=os.getloadavg(), clock=time.get_clock_info("perf_counter").implementation,
                  flags="generic clang-19 offline", fixture_sha256=sha(BUILD / "pcm.so"),
                  limits=["Serial synthetic child processes, compilation excluded, uncontrolled load.",
                          "Q03 validation versus finite estimate only. No protective peak qualification.",
                          "Q16 includes PTY and fixture I/O. Profile replaces attempt logs with clocks.",
                          "Nearest-rank elapsed p95. No deadlines, hardware or portable speed claims."])
    with tempfile.TemporaryDirectory() as tmp:
        report["q03"] = peaks(Path(tmp), runs)
    with duplex_fixture() as p:
        report["q16"] = p.paired(runs)
    report["load_after"] = os.getloadavg()
    print(json.dumps(report, allow_nan=False))


class Costs(unittest.TestCase):
    def test_last_byte(self):
        with self.assertRaisesRegex(ValueError, "^accepted bytes changed$"):
            verify_stream(b"\0\0\0\1", 1, bytes(4), 1)

    def test_missing_attempt(self):
        with self.assertRaisesRegex(ValueError, "^transfer count changed$"):
            verify_stream(bytes(4), 1, bytes(4), 2)

    def test_command(self):
        r = subprocess.run([sys.executable, "-B", __file__, "--runs", "2"],
                           capture_output=True, timeout=650)
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertNotIn(b"/tmp/", r.stdout)
        self.assertNotIn(str(Path.home()).encode(), r.stdout)
        for group in ("q03", "q16"):
            self.assertEqual(len(data[group]["workloads"]), 4)
            for row in data[group]["workloads"]:
                self.assertEqual(len(row["warmup"]), 2)
                self.assertEqual(len(row["observations"]), 2)
                self.assertEqual(list(row["observations"][0]), ["control", "trial"])
                self.assertEqual(list(row["observations"][1]), ["trial", "control"])
                self.assertIn("cpu_ms", row["paired_delta"])


if __name__ == "__main__":
    if os.path.lexists("/dev/snd") or not os.geteuid():
        sys.exit("requires an ordinary account without /dev/snd")
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[__file__], defaultTest="Costs")
    else:
        main()
