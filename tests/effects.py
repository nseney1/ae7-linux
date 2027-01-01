"""Exercise the reviewed DSP trials through the CLI with a simulated card."""
import json
import unittest

from cli import Fixture


class Effects(Fixture):
    def setUp(self):
        super().setUp()
        self.card(13)
        self.log_pcm = self.root / "pcm-log"

    def compare(self, *options, purpose="music", renderer="none", case="", apply=False, **kwargs):
        args = ["pcm", "compare", "sb1521-3.5", purpose, renderer, *options]
        self.log_pcm.write_bytes(b"")
        if apply:
            args.append("--apply")
        out = self.cli(*args, pcm=True, writable=apply, case=case, **kwargs)
        self.streams = self.log_pcm.read_text().splitlines()
        self.writes = [row for row in self.operations if row.startswith("write ")]
        return out

    def test_independent_caches(self):
        # The simulated DSP initialized to Fast. The stock getter reports Slow.
        self.compare("filter", "Fast Roll Off", "Minimum Phase", case="filter-cache",
                     apply=True, error="filter cache differs from observed baseline")
        self.assertEqual(self.operations, ["ro 13"])
        self.assertEqual(self.streams, [])
        for case in ("eq-jazz", "eq-custom"):
            self.compare("band", "4", "22", case=case, apply=True,
                         error="need cached Flat and ten neutral bands")
            self.assertEqual(self.operations, ["ro 13"])
            self.assertEqual(self.streams, [])
        out = self.compare("dry", case="filter-cache")
        self.assertIn("AE-5: Sound Filter: Slow Roll Off", out)
        self.assertIn("Filter and EQ readback may be stale", out)
        self.assertIn("bypass unverified", out)
        self.assertEqual(self.operations, ["ro 13"])
        self.assertEqual(self.streams, [])

    def test_one_renderer(self):
        for renderer in ("none", "external", "card+external"):
            self.compare("surround", "42", renderer=renderer, apply=True, error="spatial renderer")
            self.assertEqual(self.operations, ["ro 13"])
            self.assertEqual(self.streams, [])
        self.compare("dry", renderer="card", apply=True, error="spatial renderer")
        out = self.compare("dialog", "31", renderer="external", purpose="film")
        self.assertIn("purpose=film renderer=external", out)
        self.assertIn("FX: Surround Playback Switch: off (unchanged)", out)
        self.compare("dry", purpose="other", error="unsupported listening profile purpose")

    def test_effects_in_isolation(self):
        for options, effect, change in (
                (["surround", "42"], "Surround", "FX: Surround Playback Volume=42"),
                (["crystalizer", "20"], "Crystalizer", "FX: Crystalizer Playback Volume=20"),
                (["bass", "32", "9"], "X-Bass", "FX: X-Bass Crossover Playback Volume=9"),
                (["dialog", "18"], "Dialog Plus", "FX: Dialog Plus Playback Volume=18"),
                (["smart", "27", "Night"], "Smart Volume", "FX: Smart Volume Setting=2"),
                (["band", "1", "20"], "Equalizer", "EQ Band1 Playback Volume=20"),
                (["preset", "Jazz"], "Equalizer", "FX: Equalizer Preset Switch=1")):
            with self.subTest(effect=effect, options=options):
                out = self.compare(*options, renderer="card" if effect == "Surround" else "none",
                                   purpose="gaming", apply=True, case="trial")
                self.assertIn("playback frames=48000", out)
                self.assertIn("restored", out)
                self.assertIn("write " + change, self.writes)
                self.assertEqual(self.streams[-1], "close playback")
                self.assertEqual(self.writes[0], "write Master Playback Switch=0")
                self.assertEqual(self.writes[-1], "write Master Playback Switch=1")
                self.assertNotIn("write AE-5: Headphone Gain", "\n".join(self.writes))

    def test_unexpected_shape_and_limits(self):
        for case, reason in (("trial-paired", "incompatible count"),
                             ("trial-scale", "incompatible effect scale"),
                             ("trial-other-band", "incompatible EQ metadata")):
            with self.subTest(case=case):
                self.compare("crystalizer", "32", case=case, apply=True, error=reason)
                self.assertEqual(self.operations, ["ro 13"])
                self.assertEqual(self.streams, [])

    def test_filter_returns_to_observed_label(self):
        out = self.compare("filter", "Slow Roll Off", "Minimum Phase",
                           "--rate", "44100", "--format", "S32_LE", apply=True)
        self.assertIn("playback frames=44100", out)
        self.assertIn("Filter and EQ readback may be stale", out)
        self.assertEqual([r for r in self.writes if "Filter" in r],
                         ["write AE-5: Sound Filter=1", "write AE-5: Sound Filter=0"])
        self.assertFalse(any("OutFX" in r for r in self.writes))

    def test_all_bands_and_invalid_parameters(self):
        for index in range(10):
            preview = self.compare("band", str(index), "23")
            self.assertIn(f"EQ Band{index} Playback Volume: 24 -> 23", preview)
            self.assertEqual(self.operations, ["ro 13"])
            self.assertEqual(self.streams, [])
        for options, reason in (
                (["band", "10", "19"], "band index"), (["band", "-1", "19"], "band index"),
                (["band", "0", "49"], "outside range"), (["bass", "1", "0"], "outside range"),
                (["smart", "45", "maybe"], "unknown choice"),
                (["filter", "Slow Roll Off", "Unknown"], "unknown choice"),
                (["crystalizer", "101"], "outside range"), (["preset", "missing"], "unknown choice"),
                (["surround"], "usage"), (["direct"], "usage"), (["dry", "dry"], "usage")):
            with self.subTest(options=options):
                self.compare(*options, apply=True, error=reason)
                self.assertEqual(self.operations, ["ro 13"])
                self.assertEqual(self.streams, [])

    def test_stale_dsp_review_and_error_recovery(self):
        for case in ("review-preset", "review-filter", "review-amount", "review-band"):
            marker = self.root / "reviewed"
            self.compare("crystalizer", "32", case=case, apply=True,
                         error="stale", reviewed=marker.touch)
            marker.unlink()
            self.assertEqual(self.operations, ["ro 13"])
            self.assertEqual(self.streams, [])
        self.compare("band", "4", "21", apply=True, case="xrun", error="XRUN")
        self.assertIn("write EQ Band4 Playback Volume=24", self.writes)
        self.assertEqual(self.writes[-1], "write Master Playback Switch=1")
        self.compare("band", "4", "21", apply=True, case="trial-restore", error="partial restoration")
        self.assertIn("EQ Band4 Playback Volume", self.diagnostic)
        self.assertIn("unresolved dependency", self.diagnostic)
        self.assertEqual(self.writes.count("write Master Playback Switch=1"), 1)

    def test_reversible_listening_profile(self):
        path = self.root / "preferences"
        settings = dict(version=2, model="SB1800", purpose="monitoring", bands=[22]*10,
                        out_fx=True, equalizer=True, surround=True)
        path.write_text(json.dumps(settings))
        args = ("profile", "load-listening", str(path))
        self.cli(*args, "--apply", error="spatial renderer")
        self.cli(*args, "--renderer", "external", "--apply", error="spatial renderer")
        self.assertIn("renderer=card", self.cli(*args, "--renderer", "card"))
        self.compare("profile", str(path), renderer="card", apply=True, error="profile purpose differs")
        self.compare("profile", str(path), purpose="monitoring", renderer="external",
                     apply=True, error="spatial renderer")
        trial = dict(renderer="card", purpose="monitoring", apply=True)
        out = self.compare("profile", str(path), **trial)
        self.assertIn("purpose=monitoring renderer=card", out)
        self.assertIn("write EQ Band9 Playback Volume=22", self.writes)
        self.assertIn("write EQ Band9 Playback Volume=24", self.writes)
        self.assertIn("write FX: Surround Playback Switch=0", self.writes)
        self.compare("profile", str(path), **trial, error="stale profile",
                     reviewed=lambda: path.write_text(json.dumps(dict(settings, bands=[20]*10))))
        self.assertEqual(self.streams, [])
        self.assertEqual(self.operations, ["ro 13"])

    def test_bound_comparison(self):
        saved = str(self.root / "review")
        self.compare("dry", "--save-review", saved)
        self.compare("dry", "--expect", saved, purpose="film", apply=True, error="review mismatch")
        self.assertEqual(self.streams, [])
        material = self.root / "source"
        material.write_bytes(bytes(128))
        self.compare("dry", "--material", str(material), "48000", "S16_LE", "32", case="program",
                     apply=True, error="stale PCM source", reviewed=lambda: material.write_bytes(bytes(124)))
        self.assertEqual(self.streams, [])
        self.assertEqual(self.operations, ["ro 13"])


if __name__ == "__main__":
    unittest.main()
