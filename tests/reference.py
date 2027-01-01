"""Headphone reference and reversible transitions on the isolated ALSA fixtures."""
import unittest

from cli import Fixture

MASTER = "write Master Playback Switch="
AUTO = "write HP/Speaker Auto Detect Playback Switch="
OUTPUT = "write Output Select="
EFFECTS = "write Enable OutFX Playback Switch="


class Headphones(Fixture):
    def setUp(self):
        super().setUp()
        self.card(13)
        self.log_pcm = self.root / "pcm-log"

    def reference(self, *options, outlet="sb1521-3.5", mode="manual", case="reference",
                  apply=False, **kwargs):
        args = ["pcm", "reference", outlet, mode, *options]
        self.log_pcm.write_bytes(b"")
        if apply:
            args.append("--apply")
        report = self.cli(*args, pcm=True, writable=apply, case=case, **kwargs)
        self.streams = self.log_pcm.read_text().splitlines()
        self.writes = [row for row in self.operations if row.startswith("write ")]
        return report

    def test_distinct_path_previews(self):
        for outlet, label in (("direct", "card headphone jack"), ("sb1521-3.5", "inner 3.5 mm"),
                              ("sb1521-6.3", "6.3 mm")):
            for mode in ("manual", "auto"):
                with self.subTest(outlet=outlet, mode=mode):
                    out = self.reference(outlet=outlet, mode=mode)
                    for text in ("Preview", label, "connection unverified", f"selection={mode}",
                                 "Enable OutFX Playback Switch: on -> off", "Master Playback Switch: on,on -> off,off",
                                 "Master Playback Switch: off,off -> on,on", "AE-5: Headphone Gain: Low",
                                 "AE-5: Sound Filter", "Input Source", "FX: Equalizer Preset", "Front Playback Volume",
                                 "restore", "0.5 s per slot", "peak 32/32768"):
                        self.assertIn(text, out)
                    self.assertEqual(self.streams, [])
                    self.assertEqual(self.operations, ["ro 13"])
        self.reference(outlet="both", apply=True, error="usage")
        self.reference(mode="direct", apply=True, error="usage")
        self.reference("--rate", "192000", "--format", "S16_LE", error="unsupported transfer")
        self.assertEqual(self.streams, [])

    def test_guarded_switch_and_return(self):
        out = self.reference("--rate", "44100", "--format", "S32_LE", case="reference-check", apply=True)
        for text in ("playback frames=44100", "actual 44100 Hz S32_LE", "restored", "physical"):
            self.assertIn(text, out)
        locks = [line for line in self.operations if line.startswith("lock ")]
        self.assertEqual(locks, sorted(set(locks)))
        self.assertEqual(locks.count("lock Master Playback Switch"), 1)
        self.assertEqual(self.writes, [MASTER+"0", EFFECTS+"0", OUTPUT+"1", AUTO+"0", MASTER+"1",
                                       MASTER+"0", AUTO+"1", OUTPUT+"0", EFFECTS+"1", MASTER+"1"])
        self.assertEqual(self.streams[-1], "close playback")
        self.reference(mode="auto", apply=True)
        self.assertEqual(self.writes, [MASTER+"0", EFFECTS+"0", MASTER+"1",
                                       MASTER+"0", EFFECTS+"1", MASTER+"1"])

    def test_bind_path_settings_and_file(self):
        review = str(self.root / "trial")
        self.reference("--save-review", review)
        self.reference("--expect", review, apply=True, outlet="direct", error="review mismatch")
        self.assertEqual(self.streams, [])
        self.reference("--expect", review, apply=True, mode="auto", error="review mismatch")
        self.assertEqual(self.streams, [])
        source = self.root / "quiet.raw"
        source.write_bytes(bytes(8))
        material = ("--material", str(source), "48000", "S24_IN32_LE", "1")
        out = self.reference(*material, case="program")
        self.assertIn("S24_IN32_LE", out)
        self.assertIn("peak=0/2147483648", out)
        self.reference(*material, case="program", apply=True, error="stale PCM source",
                       reviewed=lambda: source.write_bytes(bytes([1]) + bytes(7)))
        self.assertEqual(self.streams, [])
        self.reference(*material, "--save-review", str(self.root / "unsafe"), error="terminal only")
        self.assertFalse((self.root / "unsafe").exists())
        self.reference(*material, case="program", apply=True)
        self.assertIn("program frames=1", self.streams)

    def test_blocked_reference(self):
        for case, message in (("no-scale", "unknown reference scale"), ("positive-front", "above 0 dB"),
                              ("reference-master", "attenuate Master"), ("reordered", "cached gain"),
                              ("reference-return", "Center Playback Volume above 0 dB"),
                              ("reference-surround", "Surround Playback Volume above 0 dB"),
                              ("reference-muted", "already muted"), ("reference-unequal", "already muted")):
            with self.subTest(case=case):
                self.assertIn("Blocked", self.reference(case=case))
                self.reference(case=case, apply=True, error=message)
                self.assertEqual(self.streams, [])
                self.assertEqual(self.operations, ["ro 13"])
        self.reference(case="reordered-low", apply=True)

    def test_stale_reference(self):
        for case in ("review-label", "review-source", "review-level", "review-preset", "review-scale",
                     "review-return", "review-output", "review-filter"):
            with self.subTest(case=case):
                changed = self.root / "reviewed"
                self.reference(case=case, apply=True, error="stale", reviewed=changed.touch)
                self.assertEqual(self.operations, ["ro 13"])
                self.assertEqual(self.streams, [])
                changed.unlink()

    def test_failures_under_lock(self):
        self.reference(case="reference-restore", apply=True, error="partial restoration")
        self.assertIn("Enable OutFX Playback Switch", self.diagnostic)
        self.assertIn("unresolved dependency", self.diagnostic)
        self.assertEqual(self.writes[-1], EFFECTS+"1")
        self.assertEqual(self.writes.count(MASTER+"1"), 1)
        self.reference(case="reference-drift", apply=True, error="conflict on Front Playback Volume")
        self.assertNotIn(MASTER+"1", self.writes)
        self.assertNotIn("write", self.streams)
        for case, reason in (("xrun", "XRUN"), ("clock-cancel", "canceled"),
                             ("reference-late", "Input/output error")):
            self.reference(case=case, apply=True, error=reason)
            self.assertEqual(self.writes[-1], MASTER+"1")
            self.assertEqual(self.streams[-1], "close playback")


if __name__ == "__main__":
    unittest.main()
