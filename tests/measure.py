"""Known offset and invalid delay observations through the native CLI."""
from array import array
import hashlib
import unittest

from cli import Fixture


class Measurement(Fixture):
    def setUp(self):
        super().setUp()
        self.card(9)
        self.log_pcm = self.root / "pcm-log"
        self.log_pcm.write_bytes(b"")
        self.log.write_bytes(b"")

    def measure(self, case="marker", channel="left", calibration="12", workload="idle",
                options=(), apply=True, error="", **kwargs):
        self.log_pcm.write_bytes(b"")
        args = ["pcm", "measure", "line", channel, calibration, workload, *options]
        if apply:
            args.append("--apply")
        before = set(self.root.rglob("*"))
        output = self.cli(*args, pcm=True, case=case, writable=apply, error=error, **kwargs)
        self.assertEqual(set(self.root.rglob("*")), before)
        self.assertNotIn(str(self.root), output + self.diagnostic)
        self.assertFalse(any(row.startswith("write ") for row in self.operations))
        self.streams = self.log_pcm.read_text().splitlines()
        return output

    def test_calibrated_delay(self):
        for channel in ("left", "right"):
            out = self.measure(channel=channel, workload="loaded")
            for text in ("channel=" + channel, "48000 Hz", "duration=1 s", "markers=3",
                         "start=[7,7]", "raw frames=96,96,96 median=96 spread=0", "raw us=2000",
                         "calibration=12 frames", "adjusted frames=84", "adjusted us=1750",
                         "workload=loaded", "XRUNs=0", "uncertainty", "no recording"):
                self.assertIn(text, out)
            self.assertIn("drop capture frames=48000", self.streams)
            self.assertIn("marker frames=48000", self.streams)
            self.assertEqual(self.streams[-2:], ["close capture", "close playback"])

    def test_marker_bytes_and_window(self):
        for channel, lag, case in ((0, 0, "marker-zero"), (1, 4800, "marker-limit")):
            dest = self.root / f"synthetic-{channel}"
            # A separate test-only output observes playback bytes. No capture data leaves the CLI.
            self.log_pcm.write_bytes(b"")
            side = "left" if not channel else "right"
            out = self.cli("pcm", "measure", "line", side, "uncalibrated", "idle",
                           "--period", "32", "--buffer", "128", "--apply",
                           pcm=True, writable=True, case=case, samples=dest)
            self.assertIn(f"median={lag} spread=0", out)
            self.assertIn("adjusted=unavailable", out)
            signal = array("h", dest.read_bytes())
            self.assertEqual(len(signal), 96000)
            self.assertFalse(any(signal[1-channel::2]))
            slot = signal[channel::2]
            for frame in (4800, 16800, 28800):
                marker = slot[frame:frame+511]
                self.assertEqual(hashlib.sha256(marker.tobytes()).hexdigest(),
                                 "80a0405872a805639c4a088a3108dcc2715c30cc4d77ab8922a90e9e0bb62024")
                slot[frame:frame+511] = array("h", [0] * 511)
            self.assertFalse(any(slot))

    def test_power_and_polarity_near_both_rails(self):
        # A high-energy peak at the last possible lag forces the power
        # calculation above 32 bits. The unselected input still vetoes clipping.
        for channel, other in (("left", "right"), ("right", "left")):
            with self.subTest(channel=channel):
                result = self.measure("marker-scaled", channel)
                self.assertIn("raw frames=4800,4800,4800 median=4800 spread=0", result)
                self.assertIn("minimum correlation=999/1000 XRUNs=0", result)
                self.measure("marker-rail-" + other, channel, error="capture clipping")
                self.measure("marker-negative", channel, error="inverted marker response")

    def test_tail_echo_and_full_marker_thresholds(self):
        # A partial perfect match of n taps has score sqrt(n/511).
        # An echo in the final 183 or 184 positions has no prefix dot.
        # A sparse primary distributes its missing taps across all sections.
        for channel in ("left", "right"):
            with self.subTest(channel=channel):
                report = self.measure("marker-echo-183", channel)
                self.assertIn("minimum correlation=1000/1000", report)
                self.measure("marker-echo-184", channel, error="ambiguous marker response")
                self.measure("marker-sparse-327", channel, error="weak or missing marker")
                sparse = self.measure("marker-sparse-328", channel)
                self.assertIn("minimum correlation=801/1000", sparse)
                self.assertIn("raw frames=96,96,96", sparse)

    def test_uncertainty_and_stability(self):
        out = self.measure("marker-jitter")
        self.assertIn("start=[7,10]", out)
        self.assertIn("raw frames=96,97,96 median=96 spread=1", out)
        self.assertIn("start uncertainty=3 frames", out)
        self.assertIn("adjusted range=81..85 frames", out)
        self.measure("marker-jitter", calibration="94", error="calibration exceeds")
        self.measure("marker-xrun", error="XRUNs=1")
        self.measure("marker-level-mute", error="muted")
        self.assertEqual(self.streams, [])
        self.measure("marker-infx-count", error="invalid measurement switch")
        self.assertEqual(self.streams, [])

    def test_invalid_observations(self):
        for case, cause in (("noise", "weak or missing"), ("missing", "weak or missing"),
                            ("quiet", "weak or missing"), ("out-of-window", "weak or missing"),
                            ("two", "ambiguous"), ("drift", "clock drift"),
                            ("inverted", "inverted"), ("clip", "clipping"),
                            ("dropout", "discontinuity"), ("tail", "capture disconnected"),
                            ("xrun", "capture XRUN"), ("cancel", "canceled"),
                            ("origin", "capture start"), ("uncertain", "capture start")):
            with self.subTest(cause=case):
                output = self.measure("marker-" + case, error=cause)
                self.assertNotIn("median=", output + self.diagnostic)
                self.assertEqual(self.streams[-2:], ["close capture", "close playback"])
        self.measure(calibration="97", error="calibration exceeds")

    def test_guards_before_open(self):
        for case, cause in (("", "Line In"), ("marker-outfx", "OutFX"),
                            ("marker-infx", "InFX"), ("marker-auto", "manual"),
                            ("marker-positive", "above 0 dB"), ("marker-muted", "muted")):
            with self.subTest(case=case):
                self.measure(case, error=cause)
                self.assertEqual(self.streams, [])
                self.assertEqual(self.operations, ["ro 9"])
        self.measure("marker", answer="no\n", error="canceled")
        self.assertEqual(self.streams, [])
        self.measure("marker-changed", error="conflict on Enable InFX")
        self.assertNotIn("write", self.streams)
        self.assertNotIn("start capture", self.streams)

    def test_previews_and_invalid_requests(self):
        preview = self.measure(apply=False)
        for text in ("Preview", "48000 Hz", "peak=32/32768", "Line In", "0..4800",
                     "duration=1 s", "markers=3", "no recording"):
            self.assertIn(text, preview)
        self.assertEqual(self.streams, [])
        for key, value in (("calibration", "4801"), ("calibration", "-1"),
                           ("workload", "personal-name"), ("channel", "both")):
            self.measure(error="usage", **{key: value})
            self.assertEqual(self.streams, [])


if __name__ == "__main__":
    unittest.main()
