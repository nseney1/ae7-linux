"""Q16 synthetic duplex only. No host devices or live qualification."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from build_receiver import build
from cli import Fixture


SETTINGS = ((44100, "S16_LE", 32, 128), (48000, "S32_LE", 43, 129),
            (88200, "S16_LE", 128, 512), (96000, "S32_LE", 512, 1024))


def candidate(code):
    """Apply only in the disposable linked fixture. Refuse ambiguous anchors."""
    guard = "check_stream(fds[0].fd, fds[1])?"
    for old, new in (
        ("let requested = next - output.frames",
         "let requested = std.num.min(plan.period, next - output.frames)"),
        ('if !input.done { check(Pcm.start(input.handle), "start capture")? }',
         f'if !input.done {{ {guard}; check(Pcm.start(input.handle), "start capture")?; {guard} }}'),
        ("let rc = write_block(", f"{guard}\n                let rc = write_block("),
        ("output.frames = output.frames + n", f"output.frames = output.frames + n\n                {guard}"),
        ("let n = read_block(", f"{guard}\n            let n = read_block("),
        ("input.frames = input.frames + n", f"input.frames = input.frames + n\n            {guard}"),
        ("playback_finished(handle: u64, draining: bool) -> bool needs { Pcm, Alsa }",
         "playback_finished(handle: u64, draining: bool, cancel: i32, event: PollFd) -> bool "
         "needs { Pcm, Alsa, Interrupt }"),
        ("let rc = Pcm.drain(handle)", "check_stream(cancel, event)?\n            let rc = Pcm.drain(handle)"),
        ("let finished = playback_finished(output.handle, output.draining)?",
         f"{guard}\n                let finished = playback_finished(output.handle, output.draining, "
         f"fds[0].fd, fds[1])?\n                {guard}"),
        ('fail Error { message: "$message (playback=${output.frames} capture=${input.frames})$stopping" }',
         'let pending = std.num.min(output.frames, plan.buffer)\n'
         '                let ring = if input.handle == 0 { 0u64 } else { plan.buffer }\n'
         '                let bounds = "possible ring frames before stop playback=0..$pending '
         'capture=0..$ring capacity=${plan.buffer}"\n'
         '                let race = "revocation can race one request of up to ${plan.period} frames, '
         'downstream delay unknown"\n'
         '                fail Error { message: "$message (playback=${output.frames} '
         'capture=${input.frames})\\n$bounds\\n$race$stopping" }'),
    ):
        if code.count(old) != 1:
            raise ValueError(f"review Q16 trial anchor {old}")
        code = code.replace(old, new)
    return code


class ReceiverBuild(unittest.TestCase):
    def test_worker_requires_private_mount(self):
        cmd = [sys.executable, "-B", Path(__file__).with_name("fixture_cost.py"), "2"]
        r = subprocess.run(cmd, timeout=10, capture_output=True)
        self.assertEqual((r.returncode, r.stdout, r.stderr),
                         (1, b"", b"requires isolated read-only receiver builds\n"))

    def test_isolated_comparison(self):
        runner = Path(__file__).with_name("fixture_builds.py")
        cmd = [sys.executable, "-B", runner]
        with tempfile.TemporaryDirectory(prefix="private-root-") as tmp:
            tool = Path(tmp)/"bwrap"
            env = dict(os.environ, PATH=tmp+os.pathsep+os.environ["PATH"])
            # Only the external namespace launcher is simulated. Leave a
            # marker if a malformed request reaches it. Never run these bytes.
            tool.write_text("""#!/usr/bin/python3
import sys
from pathlib import Path
Path("called").touch()
if "--worker" in sys.argv:
    work = Path(sys.argv[sys.argv.index("--bind")+1])
    name = sys.argv[-1]
    if Path("vary").exists():
        name += work.name
    data = b".debug_info .debug_line snd_ae7_receiver_channels snd_pcm_writei "
    (work/"linked").write_bytes(data + name.encode())
else:
    Path("measured").touch()
    print('{"binary_sha256":{"receiver":"private-marker"}}')
""")
            tool.chmod(0o700)

            def run(*args):
                r = subprocess.run([*cmd, *args], env=env, cwd=tmp, timeout=15, capture_output=True)
                self.assertEqual(r.stdout, b"")
                self.assertNotIn(b"private-", r.stderr)
                return r

            for arg in ("0", "3", "102"):
                r = run("--runs", arg)
                self.assertEqual(r.returncode, 2)
                self.assertTrue(r.stderr.endswith(b"expected an even number of runs from 2 to 100\n"), r.stderr)
            r = run("--case", "receiver", "--runs", "2")
            self.assertEqual(r.returncode, 2)
            self.assertIn(b"not allowed with argument --case", r.stderr)
            self.assertFalse((Path(tmp)/"called").exists())
            r = subprocess.run([*cmd, "--case", "retries"], env=env, cwd=tmp, timeout=15,
                               capture_output=True)
            self.assertEqual((r.returncode, r.stderr), (0, b""))
            expected = b".debug_info .debug_line snd_ae7_receiver_channels snd_pcm_writei retries"
            self.assertEqual(json.loads(r.stdout), {"retries": hashlib.sha256(expected).hexdigest()})
            self.assertFalse((Path(tmp)/"measured").exists())
            r = run("--runs", "2")
            self.assertEqual((r.returncode, r.stderr), (1, b"isolated receiver verification failed\n"))
            self.assertTrue((Path(tmp)/"measured").is_file())
            (Path(tmp)/"measured").unlink()
            (Path(tmp)/"vary").touch()
            r = run("--runs", "2")
            self.assertEqual((r.returncode, r.stderr), (1, b"isolated receiver verification failed\n"))
            self.assertFalse((Path(tmp)/"measured").exists())

    def test_denied_namespace(self):
        # A failed external tool or a missing executable cannot produce
        # a partial comparison or disclose the staging paths.
        with tempfile.TemporaryDirectory(prefix="private-root-") as tmp:
            tool = Path(tmp)/"bwrap"
            env = dict(os.environ, PATH=tmp+os.pathsep+os.environ["PATH"])
            cmd = [sys.executable, "-B", Path(__file__).with_name("fixture_builds.py"), "--case", "receiver"]
            for code in (1, 0):
                tool.write_text(f"#!/bin/sh\necho private-marker >&2\nexit {code}\n")
                tool.chmod(0o700)
                r = subprocess.run(cmd, env=env, cwd=tmp, timeout=10, capture_output=True)
                self.assertEqual((r.returncode, r.stdout), (1, b""))
                self.assertEqual(r.stderr, b"isolated receiver build failed\n")


class PeriodCost(unittest.TestCase):
    def test_command(self):
        result = subprocess.run([sys.executable, "-B", Path(__file__).with_name("period_cost.py"),
                                 "--runs", "2"], capture_output=True, timeout=360)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(b"/tmp/", result.stdout)
        self.assertNotIn(str(Path.home()).encode(), result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual([tuple(row["settings"]) for row in report["workloads"]], list(SETTINGS))
        for row in report["workloads"]:
            rate, fmt, period, buffer = row["settings"]
            count = (rate + period-1)//period
            self.assertEqual(len(row["warmup"]), 2)
            self.assertEqual(len(row["observations"]), 2)
            self.assertEqual(len(row["accepted_sha256"]), 64)
            for pair in row["warmup"] + row["observations"]:
                for name in ("control", "trial"):
                    for mode in ("paced", "timed"):
                        metrics = pair[mode][name]
                        self.assertEqual(metrics["calls"], 2*count)
                        self.assertGreater(metrics["peak_kib"], 0)
                        self.assertGreaterEqual(metrics["wakes"], count)
                        if mode == "paced":
                            self.assertNotIn("turns", metrics)
                            continue
                        turns = metrics["turns"]
                        self.assertEqual(len(turns), count)
                        self.assertGreaterEqual(len(metrics["drain"]), 1)
                        for i, key in enumerate(("wall_ns", "thread_ns")):
                            ordered = sorted(t[i] for t in turns)
                            summary = metrics[key]
                            self.assertGreaterEqual(ordered[0], 0)
                            for q in (50, 95, 99):
                                self.assertEqual(summary[f"p{q}"], ordered[(count*q+99)//100-1])
                            self.assertEqual(summary["max"], ordered[-1])
                            self.assertEqual(summary["over_nominal"],
                                             sum(x*rate > 10**9*period for x in ordered))
            self.assertEqual(list(row["observations"][0]["timed"]), ["control", "trial"])
            self.assertEqual(list(row["observations"][1]["timed"]), ["trial", "control"])
            self.assertEqual(set(row["paired_delta"]), {"timed", "paced", "control_clock", "trial_clock"})
            for fields in row["paired_delta"].values():
                self.assertIn("cpu_ms", fields)
                self.assertIn("wall_ms", fields)
                self.assertIn("peak_kib", fields)


class Period(Fixture):
    @classmethod
    def setUpClass(cls):
        if not os.geteuid() or os.path.lexists("/dev/snd"):
            raise RuntimeError("requires an ordinary account without /dev/snd")
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.control = Path(temp.name) / "control"
        build(cls.control)
        cls.trial = Path(temp.name) / "trial"
        build(cls.trial, overlay=candidate)

    def setUp(self):
        super().setUp()
        self.card(9)

    def duplex(self, binary, case, period, buffer, error="", *, rate=48000, fmt="S16_LE"):
        self.binary = binary
        run = Path(tempfile.mkdtemp(dir=self.root))
        log = run / "streams"
        samples = run / "accepted"
        self.log.write_text("")
        env = dict(AE7_ROOT=str(self.root), AE7_LOG=str(self.log), AE7_EXPANDED="1",
                   AE7_CASE=case, AE7_PCM_LOG=str(log), AE7_BYTES=str(samples),
                   ALSA_CONFIG_PATH="/no/system/config")
        args = ["pcm", "test", "duplex", "--rate", str(rate), "--format", fmt,
                "--period", str(period), "--buffer", str(buffer), "--apply"]
        result = self.invoke(args, env, "APPLY\n", None, True, -1)
        self.assertEqual(result.returncode, int(bool(error)), result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.stderr, "")
            for direction in ("playback", "capture"):
                self.assertIn(f"{direction} frames={rate}", result.stdout)
            peak = "1234,32768" if fmt == "S16_LE" else "2147483647,2147483648"
            self.assertIn(f"capture frames={rate} peak={peak}", result.stdout)
        self.assertEqual(self.log.read_text().splitlines(), ["ro 9", "rw 9"])
        lines = log.read_text().splitlines()
        self.assertEqual(lines[-2:], ["close capture", "close playback"])
        attempts = []
        totals = {"playback": 0, "capture": 0}
        for line in lines:
            if line.startswith("io "):
                _, direction, request, rc = line.split()
                n, result_code = int(request), int(rc)
                self.assertTrue(0 < n <= buffer and (result_code == -11 or 0 <= result_code <= n))
                if binary == self.trial:
                    self.assertLessEqual(n, period, line)
                attempts.append((direction, n, result_code))
                totals[direction] += max(0, result_code)
        payload = samples.read_bytes() if samples.exists() else b""
        if case.startswith("period-"):
            play, capture = totals.values()
            self.assertEqual(len(payload), play * (4 if fmt == "S16_LE" else 8))
            if error:
                self.assertIn(f"(playback={play} capture={capture})", result.stderr)
                self.assertEqual(lines[-4:-2], [f"drop capture frames={capture}", f"drop playback frames={play}"])
            else:
                self.assertEqual((play, capture), (rate, rate))
        return attempts, lines, payload, result.stderr

    def test_queued_stop(self):
        for index, (rate, fmt, period, buffer) in enumerate(SETTINGS):
            with self.subTest(rate=rate, fmt=fmt, period=period):
                case, error = (("period-queued", "canceled by signal 2") if index % 2 else
                               ("period-queued-guard", "mixer event invalidated transfer"))
                attempts, lines, payload, msg = self.duplex(
                    self.trial, case, period, buffer, error, rate=rate, fmt=fmt)
                self.assertEqual(attempts[-1], ("playback", period, period))
                self.assertEqual(len(attempts), 2*(buffer//period)+1)
                self.assertNotIn("state", lines)
                self.assertIn(f"(playback={buffer+period} capture={buffer})", msg)
                self.assertIn(f"possible ring frames before stop playback=0..{buffer} "
                              f"capture=0..{buffer} capacity={buffer}", msg)
                self.assertIn(f"one request of up to {period} frames, downstream delay unknown", msg)
                self.assertTrue(payload)

    def test_asymmetric_readiness(self):
        for rate, fmt, period, buffer in SETTINGS:
            reference = self.duplex(self.control, "period-full", period, buffer, rate=rate, fmt=fmt)[2]
            for withheld, case in enumerate(("period-wait-output", "period-wait-input")):
                with self.subTest(rate=rate, fmt=fmt, period=period, case=case):
                    _, lines, payload, _ = self.duplex(self.trial, case, period, buffer, rate=rate, fmt=fmt)
                    self.assertEqual(payload, reference)
                    totals = [0, 0]
                    offered = []
                    simultaneous = single = 0
                    for line in lines:
                        if line.startswith("turn "):
                            self.assertFalse(offered, "a ready direction did not get its turn")
                            _, turn, play, capture = line.split()
                            ready = [int(play), int(capture)]
                            if max(totals) < rate:
                                expected = [1, 1]
                                if int(turn) % 4:
                                    expected[withheld] = 0
                                    single += 1
                                else:
                                    simultaneous += 1
                                self.assertEqual(ready, expected)
                            offered = [i for i in (0, 1) if ready[i] and totals[i] < rate]
                        elif line.startswith("io "):
                            _, side, request, accepted = line.split()
                            index = ("playback", "capture").index(side)
                            self.assertTrue(offered)
                            self.assertEqual(offered.pop(0), index)
                            self.assertEqual(int(request), min(period, rate-totals[index]))
                            self.assertEqual(request, accepted)
                            totals[index] += int(accepted)
                    self.assertFalse(offered)
                    self.assertEqual(totals, [rate, rate])
                    self.assertGreater(simultaneous, 0)
                    self.assertGreater(single, simultaneous)

    def test_starved_direction(self):
        for case, stalled in (("clock-write", "playback"), ("clock-read", "capture")):
            with self.subTest(case=case):
                _, _, _, msg = self.duplex(self.trial, case, 128, 512, f"PCM {stalled} timeout")
                self.assertIn(f"{stalled}=0", msg)
                self.assertNotIn("(playback=0 capture=0)", msg)
                self.assertIn("downstream delay unknown", msg)

    def test_queue_disclosure(self):
        # Accepted is cumulative. With no hardware position there is no
        # measured occupancy, and the capture queue may already contain data.
        for case, playback, capture in (("period-ready", 0, 0), ("period-empty", 0, 0),
                                        ("period-partial", 37, 0), ("period-read", 128, 128),
                                        ("period-write", 128, 0), ("period-final", 48000, 47872),
                                        ("period-drain", 48000, 47872)):
            with self.subTest(case=case):
                _, _, _, msg = self.duplex(self.trial, case, 128, 512, "canceled by signal 2")
                self.assertIn(f"(playback={playback} capture={capture})\n"
                              f"possible ring frames before stop playback=0..{min(512, playback)} "
                              "capture=0..512 capacity=512\n"
                              "revocation can race one request of up to 128 frames, downstream delay unknown",
                              msg)
        _, _, _, msg = self.duplex(self.trial, "period-guard", 43, 129, "mixer event")
        self.assertIn("possible ring frames before stop playback=0..43 capture=0..129 capacity=129", msg)
        self.assertIn("revocation can race one request of up to 43 frames, downstream delay unknown", msg)

    def test_duplex_stop(self):
        _, lines, samples, error = self.duplex(self.trial, "cancel-transfer", 32, 128,
                                               "canceled by signal 2")
        self.assertIn("(playback=32 capture=0)", error)
        self.assertEqual(samples, bytes(32 * 4))
        self.assertNotIn("read", lines)

    def test_willing_peer(self):
        for p, b in ((32, 64), (32, 128), (128, 512)):
            for case, error in (("period-write", "canceled by signal 2"),
                                ("period-guard", "mixer event invalidated transfer")):
                with self.subTest(period=p, buffer=b, case=case):
                    original = self.duplex(self.control, case, p, b, error)
                    self.assertEqual(original[0], [("playback", b, b), ("capture", p, p)])
                    attempts, lines, payload, _ = self.duplex(self.trial, case, p, b, error)
                    self.assertEqual(attempts, [("playback", p, p)])
                    self.assertEqual(payload, original[2][:4 * p])
                    self.assertNotIn("state", lines)

    def test_ready_partial_and_peer(self):
        write = ("playback", 128, 128)
        empty = ("playback", 128, -11)
        for case, expected in (("period-ready", []), ("period-empty", [empty]),
                               ("period-partial", [empty, ("capture", 128, -11), ("playback", 128, 37)]),
                               ("period-read", [write, ("capture", 128, 128)])):
            with self.subTest(case=case):
                attempts, lines, _, _ = self.duplex(self.trial, case, 128, 512, "canceled by signal 2")
                self.assertEqual(attempts, expected)
                self.assertNotIn("state", lines)

    def test_drain(self):
        for case in ("period-final", "period-state", "period-drain"):
            with self.subTest(case=case):
                attempts, lines, payload, _ = self.duplex(self.trial, case, 128, 512, "canceled by signal 2")
                pairs = [("playback", 128, 128), ("capture", 128, 128)] * (48000 // 128)
                self.assertEqual(attempts, pairs[:-1])
                self.assertEqual(lines.count("state"), int(case != "period-final"))
                self.assertEqual(sum(row.startswith("drain ") for row in lines), int(case == "period-drain"))
                self.check_bytes(payload)

    def test_waiting_for_drain(self):
        # Capture remains ready when we inspect the nonblocking drain a second time.
        attempts, lines, payload, _ = self.duplex(self.trial, "period-pending", 128, 512,
                                                  "canceled by signal 2")
        self.assertEqual(attempts, [("playback", 128, 128), ("capture", 128, 37)] * (48000 // 128))
        self.assertEqual(lines.count("state"), 2)
        self.assertEqual(lines.count("drain frames=48000 peak=32 channels=2"), 1)
        self.check_bytes(payload)

    def test_existing_failures(self):
        _, _, payload, error = self.duplex(self.trial, "clock-late", 128, 512, "playback timeout")
        self.assertIn("(playback=128 capture=0)", error)
        self.assertEqual(payload, bytes(128 * 4))
        _, _, payload, error = self.duplex(self.trial, "multiple-errors", 128, 512, "capture XRUN")
        self.assertEqual(payload, b"")
        for detail in ("drop capture", "drop playback", "close PCM capture", "close PCM playback"):
            self.assertIn(detail, error)

    def check_bytes(self, payload):
        # Independent, reviewed S16 stream from pcm.py:test_baseline_s16_bytes.
        self.assertEqual(hashlib.sha256(payload).hexdigest(),
                         "fb8f3bf64ac39f88de53254d6254fb8f62ad9d3fc13e8a32c1b8c67224c5ffba")

    def test_exact_stream(self):
        for case in ("period-full", "period-short"):
            with self.subTest(case=case):
                original = self.duplex(self.control, case, 43, 129)
                attempts, lines, payload, _ = self.duplex(self.trial, case, 43, 129)
                self.assertEqual(payload, original[2])
                self.check_bytes(payload)
                self.assertIn("drain frames=48000 peak=32 channels=2", lines)
                self.assertEqual(any(rc == -11 for _, _, rc in attempts), case == "period-short")
                self.assertTrue(any(n < 43 for _, n, _ in attempts))


if __name__ == "__main__":
    unittest.main()
