"""Analog layout, isolation, safe return and crossover control behavior."""
from array import array
import hashlib
import unittest

from cli import Fixture


SLOTS = ("FL", "FR", "RL", "RR", "FC", "LFE")
MASTER = "write Master Playback Switch="
REDIRECT = "write Bass Redirection="
CROSS = "write Bass Redirection Crossover="


class Speakers(Fixture):
    def setUp(self):
        super().setUp()
        self.card(11)
        self.pcm_log = self.root / "pcm-log"

    def trial(self, *options, label="RL", layout="5.1", apply=False, case="slot", **kwargs):
        args = ["pcm", "speaker", layout, label, *options]
        self.pcm_log.write_bytes(b"")
        if apply:
            args.append("--apply")
        out = self.cli(*args, pcm=True, writable=apply, case=case, **kwargs)
        self.streams = self.pcm_log.read_text().splitlines()
        self.writes = [line for line in self.operations if line.startswith("write ")]
        return out

    def test_manual_layout_for_general_six_channel_tones(self):
        self.pcm_log.write_bytes(b"")
        for case in ("", "six-auto", "six-phones"):
            with self.subTest(case=case):
                out = self.cli("pcm", "test", "5.1", pcm=True, case=case)
                self.assertIn("Blocked", out)
                for guard in ("Center Playback Switch", "LFE Playback Volume", "Surround Playback Switch",
                              "Bass Redirection Crossover", "Full-Range Rear Speakers"):
                    self.assertIn(guard, out)
                self.cli("pcm", "test", "5.1", "--apply", pcm=True, case=case,
                         error="manual Speakers with 5.1")
                self.assertEqual(self.pcm_log.read_bytes(), b"")
        self.cli("pcm", "test", "5.1", "--apply", pcm=True, case="six-mute",
                 error="LFE Playback Switch muted")
        self.assertEqual(self.pcm_log.read_bytes(), b"")

    def test_preview_and_review_binding(self):
        saved = str(self.root / "review")
        out = self.trial("--bass", "rear", "10", "--hz", "60", "--save-review", saved)
        for item in ("Preview", "5.1", "slot=RL", "60 Hz", "0.5 s", "peak 32/32768",
                     "Master Playback Switch: on,on -> off,off", "Full-Range Rear Speakers: on -> off",
                     "Bass Redirection: off -> on", "Bass Redirection Crossover: 8 -> 10",
                     "FX: X-Bass Crossover Playback Volume", "physical placement unverified",
                     "Center", "LFE", "Surround Playback Volume", "restore"):
            self.assertIn(item, out)
        self.assertEqual(self.streams, [])
        self.assertEqual(self.operations, ["ro 11"])
        self.trial("--bass", "rear", "10", "--hz", "60", "--expect", saved, label="RR",
                   apply=True, error="review mismatch")
        self.assertEqual(self.streams, [])

    def test_all_slots_only_selected_channel(self):
        for layout, labels in (("stereo", SLOTS[:2]), ("5.1", SLOTS)):
            for index, label in enumerate(labels):
                with self.subTest(layout=layout, label=label):
                    dest = self.root / (layout + label)
                    stereo = layout == "stereo"
                    rate = 44100 if stereo else 48000
                    fmt = "S32_LE" if stereo else "S16_LE"
                    out = self.trial("--rate", str(rate), "--format", fmt, layout=layout,
                                     label=label, case="slot-stereo" if stereo else "slot",
                                     samples=dest, apply=True)
                    self.assertIn(f"playback frames={rate//2}", out)
                    self.assertIn("map=" + ",".join(labels), out)
                    self.assertIn("restored", out)
                    self.assertIn("80 Hz" if label == "LFE" else "500 Hz", out)
                    data = array("i" if stereo else "h", dest.read_bytes())
                    self.assertEqual(len(data), len(labels) * (rate//2))
                    for j in range(len(labels)):
                        samples = data[j::len(labels)]
                        if j != index:
                            self.assertFalse(any(samples))
                        else:
                            self.assertTrue(any(samples))
                            self.assertLessEqual(max(map(abs, samples)), 32 * (65536 if stereo else 1))
                            cycles = sum(a <= 0 < b for a, b in zip(samples, samples[1:]))
                            self.assertAlmostEqual(cycles, 24 if label == "LFE" else 150, delta=2)
                    self.assertEqual(self.writes[0], MASTER + "0")
                    self.assertEqual(self.writes[-1], MASTER + "1")
                    self.assertEqual(self.streams[-1], "close playback")

    def test_speaker_bounded_waveforms(self):
        # Hash the complete accepted stream from the full-template CLI 52c34769.
        # Include both frequency limits and periods longer than the steady tone.
        for fmt, rate, hz, size, digest in (
                ("S32_LE", 44100, 997, 65208,
                 "747d4165ebdbbf45023997950a1391ef7c902ec436745dac41cea5cec1a8ebf8"),
                ("S16_LE", 48000, 20, 15744,
                 "3c9e378e893c951b4765b571cdff493a7485ce4166924b12801b1b894e690120"),
                ("S32_LE", 88200, 1000, 31692,
                 "a061b65569598694b92a8ff9f15a3d9debb8b77225e8df41818f09b32103da88"),
                ("S16_LE", 96000, 257, 63744,
                 "dc09e41f98151171b82e3b4067d99298a7f1b9acef8b395faf30a973969e2fcb")):
            with self.subTest(rate=rate, hz=hz):
                dest = self.root / str(rate)
                args = ("--hz", str(hz), "--rate", str(rate), "--format", fmt)
                preview = self.trial(*args, label="LFE")
                self.assertEqual(self.streams, [])
                report = self.trial(*args, label="LFE", apply=True, samples=dest)
                self.assertEqual(hashlib.sha256(dest.read_bytes()).hexdigest(), digest)
                for out in (preview, report):
                    self.assertIn(f"signal buffer bytes={size}\n", out)

    def test_speaker_bass_order_and_isolation(self):
        for group in ("front", "rear", "both"):
            dest = self.root / group
            out = self.trial("--bass", group, "10", "--hz", "40",
                             apply=True, case="slot-bass", samples=dest)
            self.assertIn("40 Hz", out)
            self.assertLess(self.writes.index(REDIRECT + "1"), self.writes.index(CROSS + "10"))
            self.assertLess(self.writes.index(CROSS + "10"), self.writes.index(MASTER + "1"))
            self.assertLess(self.writes.index(CROSS + "8"), self.writes.index(REDIRECT + "0"))
            self.assertEqual(self.writes[-1], MASTER + "1")
            self.assertFalse(any("X-Bass" in s for s in self.writes))
            for region in ("Front", "Rear"):
                change = f"write Full-Range {region} Speakers="
                for value in ("1", "0"):
                    self.assertEqual(change + value in self.writes, group in ("both", region.lower()))
            wave = array("h", dest.read_bytes())[2::6]
            self.assertAlmostEqual(sum(a <= 0 < b for a, b in zip(wave, wave[1:])), 12, delta=2)

    def test_guards_and_mismatched_caches(self):
        for case, message in (("slot-cache", "crossover caches disagree"),
                              ("slot-active-cache", "crossover caches disagree"),
                              ("slot-hot", "above 0 dB"), ("slot-muted", "LFE Playback Switch muted"),
                              ("slot-scale", "incompatible crossover"), ("slot-count", "incompatible count")):
            with self.subTest(case=case):
                self.trial("--bass", "front", "8", apply=True, case=case, error=message)
                self.assertEqual(self.operations, ["ro 11"])
                self.assertEqual(self.streams, [])
        self.trial("--bass", "front", "9", case="slot-active-cache", apply=True,
                   error="crossover caches disagree")
        self.assertEqual(self.streams, [])

    def test_do_not_reprogram_conflicting_speaker_return(self):
        for args in (("route", "headphones", "--restore"),
                     ("pcm", "reference", "direct", "manual"),
                     ("pcm", "test", "headphones")):
            with self.subTest(args=args):
                self.pcm_log.write_bytes(b"")
                self.cli(*args, "--apply", pcm=True, case="slot-active-cache",
                         error="crossover caches disagree")
                self.assertEqual(self.operations, ["ro 11"])
                self.assertEqual(self.pcm_log.read_bytes(), b"")
        self.cli("route", "mute", "--apply", case="slot-active-cache", writable=True)
        self.assertEqual(self.operations[-1], MASTER + "0")

    def test_map_drift_after_reservation_restores_route_without_audio(self):
        self.trial(case="slot-subscribe-map", apply=True,
                   error="playback channel map changed after negotiation")
        self.assertEqual(self.streams, ["open 11 0 playback", "params 48000 S16_LE 6", "close playback"])
        self.assertEqual(self.writes[0], MASTER + "0")
        self.assertEqual(self.writes[-1], MASTER + "1")
        self.assertIn("write Surround Channel Config=0", self.writes)

    def test_map_permutations_rejected_before_mute(self):
        for case, reason in (("slot-swapped", "unexpected PCM channel map"),
                             ("slot-center", "unexpected PCM channel map"),
                             ("slot-missing", "speaker channel map unknown"),
                             ("slot-side", "unexpected PCM channel map"),
                             ("slot-extra", "channel map count mismatch")):
            with self.subTest(case=case):
                self.trial(case=case, apply=True, error=reason)
                self.assertEqual(self.writes, [])
                self.assertNotIn("write", self.streams)
                self.assertEqual(self.streams[-1], "close playback")

    def test_preflight_and_recovery(self):
        for case in ("review-xover", "review-fullrange", "review-lfe"):
            marker = self.root / "reviewed"
            self.trial(case=case, apply=True, reviewed=marker.touch, error="stale")
            marker.unlink()
            self.assertEqual(self.operations, ["ro 11"])
            self.assertEqual(self.streams, [])
        for case in ("after-slot-xover", "after-slot-mute"):
            self.trial(case=case, apply=True, error="conflict on")
            self.assertEqual(self.writes, [])
            self.assertNotIn("write", self.streams)
            self.assertEqual(self.streams[-1], "close playback")
        self.trial("--bass", "both", "9", case="slot-restore", apply=True, error="partial restoration")
        self.assertIn("Bass Redirection Crossover", self.diagnostic)
        self.assertIn("unresolved dependency", self.diagnostic)
        self.assertEqual(self.writes.count(MASTER + "1"), 1)
        self.trial(case="slot-xrun", apply=True, error="XRUN")
        self.assertEqual(self.writes[-1], MASTER + "1")

    def test_invalid_trials(self):
        for args, layout, slot, error in (
                ([], "2.1", "FL", "usage"), ([], "stereo", "LFE", "slot"), ([], "5.1", "SL", "slot"),
                (["--bass", "front", "8"], "stereo", "FL", "bass requires 5.1"),
                (["--bass", "other", "8"], "5.1", "RL", "bass group"),
                (["--bass", "front", "0"], "5.1", "FL", "outside range"),
                (["--hz", "19"], "5.1", "RL", "frequency"),
                (["--hz", "1001"], "5.1", "RL", "frequency"),
                (["--hz", "50", "--hz", "80"], "5.1", "RL", "usage")):
            with self.subTest(args=args, layout=layout, slot=slot):
                self.trial(*args, apply=True, layout=layout, label=slot, error=error)
                self.assertEqual(self.operations, ["ro 11"])
                self.assertEqual(self.streams, [])


if __name__ == "__main__":
    unittest.main()
