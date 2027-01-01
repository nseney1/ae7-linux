"""Q16 synthetic duplex only. No host devices or live qualification."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest

from build_receiver import build
from cli import Fixture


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
    ):
        if code.count(old) != 1:
            raise ValueError(f"review Q16 trial anchor {old}")
        code = code.replace(old, new)
    return code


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

    def duplex(self, binary, case, period, buffer, error=""):
        self.binary = binary
        run = Path(tempfile.mkdtemp(dir=self.root))
        log = run / "streams"
        samples = run / "accepted"
        self.log.write_text("")
        env = dict(AE7_ROOT=str(self.root), AE7_LOG=str(self.log), AE7_EXPANDED="1",
                   AE7_CASE=case, AE7_PCM_LOG=str(log), AE7_BYTES=str(samples),
                   ALSA_CONFIG_PATH="/no/system/config")
        args = ["pcm", "test", "duplex", "--period", str(period), "--buffer", str(buffer), "--apply"]
        result = self.invoke(args, env, "APPLY\n", None, True, -1)
        self.assertEqual(result.returncode, int(bool(error)), result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.stderr, "")
            for direction in ("playback", "capture"):
                self.assertIn(f"{direction} frames=48000", result.stdout)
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
            self.assertEqual(len(payload), play * 4)
            if error:
                self.assertIn(f"(playback={play} capture={capture})", result.stderr)
                self.assertEqual(lines[-4:-2], [f"drop capture frames={capture}", f"drop playback frames={play}"])
            else:
                self.assertEqual((play, capture), (48000, 48000))
        return attempts, lines, payload, result.stderr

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
