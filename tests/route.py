"""Public routing behavior using the Linux sound fixture."""
import json
import os
import stat
import unittest

from cli import Fixture


AUTO = "HP/Speaker Auto Detect Playback Switch"


class Routes(Fixture):
    def setUp(self):
        super().setUp()
        self.card(12)

    def test_preview(self):
        out = self.cli("route", "headphones")
        for text in ["Preview", f"{AUTO}: on -> off", "Output Select: Speakers -> Headphone",
                     "AE-5: Headphone Gain", "Low"]:
            self.assertIn(text, out)
        self.assertEqual(self.operations, ["ro 12"])

    def test_composite_plan(self):
        args = ("headphones", "--and", "set", "EQ Band0 Playback Volume", "22",
                "--and", "channel", "front", "1", "31")
        out = self.cli("route", *args, case="plan")
        for row in ("Front Playback Volume: 40,42 -> 40,31", "Output Select: Speakers -> Headphone",
                    "EQ Band0 Playback Volume: 24 -> 22", "FX: Equalizer Preset Switch"):
            self.assertIn(row, out)
        self.assertEqual(out.count("Front Playback Volume:"), 1)
        self.cli("route", *args, "--apply", case="plan", writable=True)
        locks = [s for s in self.operations if s.startswith("lock ")]
        self.assertEqual(locks, sorted(set(locks)))
        self.assertIn("lock Front Playback Volume", locks)
        self.assertIn("write Front Playback Volume=40,31", self.operations)
        self.assertLess(self.operations.index("write Front Playback Volume=40,31"),
                        self.operations.index("write Output Select=1"))
        self.assertLess(self.operations.index("write Output Select=1"),
                        self.operations.index(f"write {AUTO}=0"))

    def test_merge_by_key_and_channel(self):
        args = ("channel", "master", "0", "18", "--and", "channel", "master", "1", "19",
                "--and", "channel", "master", "0", "18")
        self.cli("route", *args, "--apply", case="plan", writable=True)
        self.assertEqual(self.operations.count("write Master Playback Volume=18,19"), 1)
        self.assertEqual(self.operations.count("lock Master Playback Volume"), 1)
        for conflict in (("headphones", "--and", "auto"), ("mic", "--and", "line"),
                         ("volume", "18", "--and", "channel", "master", "0", "19")):
            self.cli("route", *conflict, "--apply", case="plan", error="conflicting target")
            self.assertEqual(self.operations, ["ro 12"])
        for bus, index, value, error in (("front", "2", "0", "invalid channel"),
                                         ("unrelated", "0", "1", "unknown channel group"),
                                         ("center", "0", "100", "outside range")):
            self.cli("route", "channel", bus, index, value, "--apply", error=error)
        self.cli("route", "volume", "19", "--apply", case="step", error="violates step")
        self.cli("route", "volume", "12", "--apply", case="duplicate", error="ambiguous Master")
        self.cli("route", "headphones", "--apply", case="wrong-count", error="incompatible count")

    def test_capture_and_enable_guards(self):
        for args in (("capture-mute",), ("capture-volume", "8"), ("boost", "10 dB"),
                     ("line",), ("channel", "capture", "0", "off")):
            out = self.cli("route", *args)
            for control in ("Input Source", "Capture Volume", "Capture Switch", "Mic Boost"):
                self.assertIn(control, out)
        self.cli("route", "capture-unmute", "--apply", case="missing-capture",
                 error="missing Capture Volume")
        self.cli("route", "line", "--apply", case="capture-change", writable=True,
                 error="conflict on Capture Volume")
        self.assertEqual(self.operations, ["ro 12", "rw 12"])
        out = self.cli("route", "unmute")
        self.assertIn("AE-5: Headphone Gain", out)

    def test_invalid_voice_focus_cannot_authorize_infx(self):
        self.cli("route", "set", "Enable InFX Capture Switch", "on", "--apply", case="invalid-switch",
                 error="FX: Voice Focus Capture Switch outside advertised range")
        self.assertEqual(self.operations, ["ro 12"])

    def test_infx_depends_on_the_effective_focus_state(self):
        infx, focus = "Enable InFX Capture Switch", "FX: Voice Focus Capture Switch"
        for case, args in (
                ("", ("set", infx, "on")),
                ("focus-off", ("set", focus, "on", "--and", "set", infx, "on")),
                ("focus-off", ("set", infx, "on", "--and", "set", focus, "on")),
                ("rec-voice", ("line",)),
                ("rec-voice", ("set", focus, "off", "--restore"))):
            with self.subTest(case=case, args=args):
                self.cli("route", *args, "--apply", case=case, error="Wedge Angle Capture Volume")
                self.assertEqual(self.operations, ["ro 12"])
        self.cli("route", "set", infx, "on", "--and", "set", focus, "off",
                 "--restore", "--apply", writable=True)
        self.assertEqual(self.operations[2:], [f"write {focus}=0", f"write {infx}=1",
                                                f"write {infx}=0", f"write {focus}=1"])
        self.cli("route", "capture-mute", "--apply", writable=True, case="rec-voice")
        self.assertIn("write Capture Switch=0", self.operations)

    def test_valid_wedge_is_observed_and_checked_before_activation(self):
        enable = ("route", "set", "Enable InFX Capture Switch", "on")
        preview = self.cli(*enable, case="focus-good")
        self.assertIn("Wedge Angle Capture Volume: 30 (unchanged)", preview)
        self.cli(*enable, "--apply", case="review-wedge", error="conflict on Wedge Angle Capture Volume",
                 reviewed=lambda: (self.root / "reviewed").touch())
        self.assertEqual(self.operations, ["ro 12"])
        self.cli(*enable, "--restore", "--apply", writable=True, case="focus-good")
        self.assertEqual(self.operations[2:], ["write Enable InFX Capture Switch=1",
                                                "write Enable InFX Capture Switch=0"])

    def test_bass_reload_checks_both_sides_of_the_transition(self):
        xover = "FX: X-Bass Crossover Playback Volume"
        redirect = ("set", "Bass Redirection")
        for case, args in (("six", ("set", xover, "11", "--and", *redirect, "on")),
                           ("six", (*redirect, "on", "--and", "set", xover, "11")),
                           ("slot-active-cache", (*redirect, "off", "--restore")),
                           ("slot-good-active", ("set", xover, "11", "--and", "headphones"))):
            with self.subTest(case=case, args=args):
                self.cli("route", *args, "--apply", case=case, error="crossover caches disagree")
                self.assertEqual(self.operations, ["ro 12"])
        self.cli("route", *redirect, "on", "--apply", case="six", writable=True)
        self.assertEqual(self.operations[2:], ["write Bass Redirection=1"])

    def test_explicit_bus_switches_enclose_processing_and_recovery(self):
        enable = ("set", "Bass Redirection", "on")
        crossover = ("set", "Bass Redirection Crossover", "10")
        unmute = ("channel", "lfe", "0", "on")
        for first, middle, last in ((unmute, enable, crossover), (crossover, enable, unmute)):
            with self.subTest(first=first):
                self.cli("route", *first, "--and", *middle, "--and", *last, "--restore", "--apply",
                         case="six-mute", writable=True)
                self.assertEqual(self.operations[2:], [
                    "write Bass Redirection=1", "write Bass Redirection Crossover=10",
                    "write LFE Playback Switch=1", "write LFE Playback Switch=0",
                    "write Bass Redirection Crossover=8", "write Bass Redirection=0"])
        self.cli("route", "set", "Bass Redirection", "off", "--and", "mute",
                 "--restore", "--apply", case="slot-good-active", writable=True)
        self.assertEqual(self.operations[2:], [
            "write Master Playback Switch=0", "write Bass Redirection=0",
            "write Bass Redirection=1", "write Master Playback Switch=1"])

    def test_opposite_channel_switches_muted_through_a_level_change(self):
        step = ("channel", "master", "0", "off")
        other = ("channel", "master", "1", "on")
        for first, last in ((step, other), (other, step)):
            with self.subTest(first=first):
                args = ("route", *first, "--and", "volume", "15", "--and", *last, "--restore")
                preview = self.cli(*args, case="six-mixed")
                self.assertIn("Master Playback Switch: on,off -> off,off", preview)
                self.assertIn("Master Playback Switch: off,off -> off,on", preview)
                self.cli(*args, "--apply", writable=True, case="six-mixed")
                self.assertEqual(self.operations[2:], [
                    "write Master Playback Switch=0,0", "write Master Playback Volume=15,15",
                    "write Master Playback Switch=0,1", "write Master Playback Switch=0,0",
                    "write Master Playback Volume=20,21", "write Master Playback Switch=1,0"])

    def test_unsafe_old_activation_is_not_replayed_on_failure(self):
        for case, control, next_request, problem in (
                ("focus-disable-fail", "Enable InFX Capture Switch", ("line",), "Wedge Angle Capture Volume"),
                ("slot-disable-fail", "Bass Redirection", ("volume", "15"), "crossover caches disagree")):
            with self.subTest(case=case):
                preview = self.cli("route", "set", control, "off", case=case)
                self.assertIn("will not reactivate", preview)
                self.assertIn(problem, preview)
                self.cli("route", "set", control, "off", "--apply", case=case, writable=True)
                self.assertEqual(self.operations[2:], [f"write {control}=0"])
                self.cli("route", "set", control, "off", "--and", *next_request, "--apply",
                         case=case, error="Input/output error", writable=True)
                self.assertIn(f"partial restoration: {control}", self.diagnostic)
                self.assertIn(problem, self.diagnostic)
                self.assertIn(f"write {control}=0", self.operations)
                self.assertNotIn(f"write {control}=1", self.operations)

    def test_switch(self):
        out = self.cli("route", "headphones", "--apply", writable=True)
        self.assertIn("Verified", out)
        self.assertEqual(self.operations, [
            "ro 12", "rw 12", "write Output Select=1", f"write {AUTO}=0"])

    def test_confirmation(self):
        for answer in ("no\n", "\x04", "apply\n", "APPLY LEVELS\n"):
            output = self.cli("route", "headphones", "--apply", answer=answer,
                              error="canceled")
            self.assertIn("Output Select: Speakers -> Headphone", output)
            self.assertIn("return", output)
            self.assertIn("Front Playback Volume", output)
            self.assertIn("dB=", output)
            self.assertEqual(self.operations, ["ro 12"])
        self.cli("route", "headphones", "--apply", terminal=False, error="terminal")
        self.assertEqual(self.operations, ["ro 12"])

    def test_review_change_before_writable_open(self):
        for case in ("review-label", "review-output", "review-level", "review-scale",
                     "review-access", "review-endpoint"):
            with self.subTest(case=case):
                self.cli("route", "headphones", "--apply", case=case,
                         reviewed=lambda: (self.root / "reviewed").touch(), error="stale")
                self.assertEqual(self.operations, ["ro 12"])
                (self.root / "reviewed").unlink()

    def test_private_expectation_constrains_one_review(self):
        path = self.root / "review.json"
        args = ("route", "headphones", "--restore")
        self.assertIn("Preview", self.cli(*args, "--save-review", str(path), umask=0))
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        original = path.read_text()
        review = json.loads(original)
        self.assertEqual(review["version"], 2)
        self.assertIn("Verify and restore", review["review"])
        legacy = {k: v for k, v in review.items() if k not in ("review", "release")}
        legacy["version"] = 1
        path.write_text(json.dumps(legacy, separators=(",", ":")) + "\n")
        self.cli(*args, "--expect", str(path), "--apply", error="review mismatch")
        self.assertEqual(self.operations, ["ro 12"])
        path.write_text(original)
        self.assertNotIn("APPLY", path.read_text())
        self.cli(*args, "--save-review", str(path), error="cannot create review")
        flags = ("--expect", str(path), "--apply")
        for other in (("route", "headphones"), ("route", "mute", "--restore")):
            self.cli(*other, *flags, error="review mismatch")
        self.cli(*args, *flags, case="reordered-low", error="review mismatch")
        self.cli(*args, *flags, terminal=False, error="canceled")
        out = self.cli(*args, *flags, terminal=False, answer="challenge", writable=True)
        self.assertIn("restored snapshot", out)
        self.cli(*args, *flags, terminal=False, answer="challenge",
                 reviewed=lambda: path.write_text("{}"), error="review mismatch")
        self.assertEqual(self.operations, ["ro 12"])
        path.chmod(0o644)
        self.cli(*args, *flags, error="private review")

    def test_gain_review_by_label(self):
        for target, value in (("gain", "High"), ("boost", "10 dB")):
            self.cli("route", target, value, "--apply", error="--accept-levels")
            self.cli("route", target, value, "--accept-levels", "--apply", answer="APPLY\n",
                     error="canceled")
            self.assertEqual(self.operations, ["ro 12"])
        self.cli("route", "headphones", "--apply", case="reordered", error="cached gain")
        self.cli("route", "headphones", "--apply", case="reordered-low", writable=True)

    def test_unchanged(self):
        self.assertIn("unchanged", self.cli("route", "auto", "--apply"))
        self.assertEqual(self.operations, ["ro 12"])

    def test_inputs_and_levels(self):
        for command, write in [
            (["line"], "Input Source=1"),
            (["volume", "12"], "Master Playback Volume=12"),
            (["mute"], "Master Playback Switch=0"),
            (["5.1"], "Surround Channel Config=1"),
            (["boost", "10 dB"], "Mic Boost Capture Switch=1"),
            (["gain", "High"], "AE-5: Headphone Gain=2"),
            (["set", "FX: Surround Playback Switch", "on"], "FX: Surround Playback Switch=1"),
            (["set", "EQ Band0 Playback Volume", "19"], "EQ Band0 Playback Volume=19"),
        ]:
            with self.subTest(command=command):
                flags = ["--accept-levels"] if command[0] in ("gain", "boost") else []
                self.cli("route", *command, *flags, "--apply", writable=True)
                if command == ["5.1"]:
                    self.assertEqual(self.operations[2:], [f"write {write}", f"write {AUTO}=0"])
                else:
                    self.assertEqual(self.operations[-1], f"write {write}")

    def test_invalid(self):
        for case, args, error in [
            ("missing", ["headphones"], "missing Output Select"),
            ("type", ["headphones"], "wrong type for Output Select"),
            ("", ["volume", "101"], "outside range"),
            ("", ["volume", "1.5"], "invalid integer"),
            ("", ["gain", "Extreme"], "unknown choice"),
            ("", ["set", "Headphone Jack", "on"], "unsupported control"),
            ("", ["set", "Wedge Angle Capture Volume", "30"], "outside advertised range"),
            ("", ["auto", "--apply"], "usage"),
        ]:
            with self.subTest(args=args):
                self.cli("route", *args, "--apply", case=case, error=error)

    def test_conflict_before_write(self):
        for case, error in [("conflict", "conflict"), ("front-change", "conflict on Front Playback Volume"),
                            ("locked", "busy")]:
            self.cli("route", "headphones", "--apply", case=case, error=error, writable=True)
            self.assertEqual(self.operations, ["ro 12", "rw 12"])

    def test_playback_siblings(self):
        for target in [("mute", "--restore"), ("volume", "12"), ("gain", "High", "--accept-levels")]:
            for case, name in [("front-change", "Volume"), ("front-switch-change", "Switch")]:
                with self.subTest(target=target, case=case):
                    self.cli("route", *target, "--apply", case=case, writable=True,
                             error=f"conflict on Front Playback {name}")
                    self.assertEqual(self.operations, ["ro 12", "rw 12"])

    def test_channel_guards(self):
        preview = self.cli("route", "5.1")
        for channel in ("Surround", "Center", "LFE"):
            for setting in ("Switch", "Volume"):
                self.assertIn(f"{channel} Playback {setting}", preview)
        for target, case, guard in [
                ("5.1", "lfe-change", "LFE Playback Switch"),
                ("speakers", "multichannel-change", "Center Playback Volume"),
                ("headphones", "multichannel-change", "Center Playback Volume"),
                ("mute", "multichannel-change", "Center Playback Volume")]:
            with self.subTest(target=target):
                self.cli("route", target, "--restore", "--apply", case=case, writable=True,
                         error=f"conflict on {guard}")
                self.assertEqual(self.operations, ["ro 12", "rw 12"])

    def test_unrelated_levels_do_not_block(self):
        preview = self.cli("route", "headphones")
        self.assertNotIn("LFE Playback", preview)
        self.cli("route", "headphones", "--apply", case="lfe-change", writable=True)
        self.cli("route", "5.1", "--apply", case="high", writable=True)

    def test_guard_changed_during_temporary_mute(self):
        self.cli("route", "mute", "--restore", "--apply", case="front-drift",
                 writable=True, error="rollback skipped")
        self.assertEqual(self.operations, ["ro 12", "rw 12", "write Master Playback Switch=0"])

    def test_ignored(self):
        self.cli("route", "headphones", "--apply", case="ignored", error="readback", writable=True)
        self.assertEqual(self.operations[2:], ["write Output Select=1"])

    def test_rollback(self):
        self.cli("route", "headphones", "--apply", case="fail-second",
                 error="restored", writable=True)
        self.assertEqual(self.operations[2:], [
            "write Output Select=1", f"write {AUTO}=0", "write Output Select=0"])

    def test_failed_gain_restore_blocks_dependent_unmute(self):
        self.cli("route", "mute", "--and", "capture-volume", "10", "--and", "gain", "High",
                 "--and", "headphones", "--accept-levels", "--apply",
                 case="restore-gain", error="write Output Select: Input/output error", writable=True)
        self.assertIn("partial restoration: AE-5: Headphone Gain", self.diagnostic)
        self.assertIn("partial restoration: Master Playback Switch", self.diagnostic)
        self.assertIn("dependency", self.diagnostic)
        self.assertIn("write Capture Volume=15", self.operations)
        self.assertNotIn("write Master Playback Switch=1", self.operations)

    def test_full_key_and_ownership_during_enum_choices(self):
        output = "write Output Select=1"
        with self.subTest(case="enum-reused"):
            self.cli("route", "headphones", "--apply", case="enum-reused", writable=True)
            self.assertEqual(self.operations[2:], [output, f"write {AUTO}=0"])
        for case, writes in (("choice-lost-owner", []), ("choice-no-lock", []),
                             ("choice-after", [output]),
                             ("choice-rollback", [output, f"write {AUTO}=0", f"write {AUTO}=1"])):
            with self.subTest(case=case):
                self.cli("route", "headphones", "--restore", "--apply", case=case,
                         error="lost lock ownership for Output Select", writable=True)
                self.assertEqual(self.operations[2:], writes)
                if writes:
                    self.assertIn("partial restoration", self.diagnostic)

    def test_cancellation_and_loss_under_lock(self):
        for case, reason, writes in (
                ("cancel-lock", "canceled", []),
                ("lost-lock", "lock ownership", []),
                ("cancel-write", "canceled", ["write Output Select=1", "write Output Select=0"]),
                ("card-replaced", "identity changed", ["write Output Select=1"]),
                ("scale-under-lock", "level scale conflict", [])):
            with self.subTest(case=case):
                self.cli("route", "headphones", "--apply", case=case, error=reason, writable=True)
                self.assertEqual(self.operations[2:], writes)
                if case == "card-replaced":
                    self.assertIn("partial restoration", self.diagnostic)

    def test_close_failure_preserves_trigger(self):
        self.cli("route", "headphones", "--apply", case="close-after-failure",
                 error="write Output Select", writable=True)
        self.assertIn("close writable", self.diagnostic)

    def test_failed_write_after_driver_updated_cache(self):
        self.cli("route", "headphones", "--apply", case="late-error",
                 error="Input/output error", writable=True)
        self.assertEqual(self.operations[2:], [
            "write Output Select=1", f"write {AUTO}=0",
            f"write {AUTO}=1", "write Output Select=0"])

    def test_restore_after_success(self):
        self.assertIn("restore", self.cli("route", "mute", "--restore"))
        out = self.cli("route", "mute", "--restore", "--apply", writable=True)
        self.assertIn("restored", out)
        self.assertEqual(self.operations, ["ro 12", "rw 12",
                         "write Master Playback Switch=0", "write Master Playback Switch=1"])
        self.cli("route", "mute", "--restore", "--apply", case="fail-second",
                 writable=True, error="partial restoration")
        self.assertEqual(len(self.operations), 4)

    def test_cached_levels(self):
        self.assertIn("Headphone Gain", self.cli("route", "auto"))
        speakers = self.cli("route", "speakers")
        self.assertIn("Master Playback Volume", speakers)
        self.assertIn("Front Playback Volume", speakers)
        self.assertIn("Front Playback Switch", speakers)
        self.assertIn("Mic Boost Capture Switch", self.cli("route", "line"))
        self.cli("route", "source", "Front Microphone", "--apply",
                 error="no front microphone")
        for target in [("mic",), ("source", "Microphone")]:
            self.cli("route", *target, "--apply", case="boosted", error="cached boost")
        self.cli("route", "headphones", "--apply", case="high", error="cached gain")
        self.cli("route", "auto", "--apply", case="high", error="cached gain")

    def test_cached_levels_on_return_path(self):
        for target, case, level in [
                (("speakers",), "high-headphones", "gain"),
                (("5.1",), "high-auto", "gain"),
                (("line",), "boosted-mic", "boost"),
                (("source", "Line In"), "boosted-mic", "boost")]:
            with self.subTest(target=target, case=case):
                for flags in [(), ("--restore",)]:
                    self.cli("route", *target, *flags, "--apply", case=case, error=f"cached {level}")
                    self.assertEqual(self.operations, ["ro 12"])
                result = self.cli("route", *target, "--accept-levels", "--restore", "--apply",
                                  case=case, writable=True)
                self.assertIn("restored snapshot", result)

    def test_external_change_blocks_rollback(self):
        self.cli("route", "headphones", "--apply", case="intervened",
                 error="rollback skipped", writable=True)
        self.assertEqual(self.operations[2:], ["write Output Select=1", f"write {AUTO}=0"])


class Equalizer(Fixture):
    def setUp(self):
        super().setUp()
        self.card(12)
        self.path = self.root / "my settings.json"
        self.profile = {"version": 1, "model": "SB1800", "bands": [24] * 10}

    def load(self, *args, **opts):
        return self.cli("profile", "load-eq", str(self.path), *args, **opts)

    def test_invalid_switch_does_not_become_a_profile_setting(self):
        self.cli("profile", "save-listening", "music", str(self.path), case="invalid-switch",
                 error="Enable OutFX Playback Switch outside advertised range")
        self.assertFalse(self.path.exists())
        self.assertEqual(self.operations, ["ro 12"])

    def test_profile_name_is_quoted(self):
        self.path = self.root / "eq\nAPPLY\x1b.json"
        self.path.write_text(json.dumps(self.profile))
        out = self.load()
        self.assertNotIn("\x1b", out)
        self.assertIn(r"eq\napply\u001b.json", out.lower())

    def test_changed_profile_after_review(self):
        self.path.write_text(json.dumps(dict(self.profile, bands=[20] * 10)))
        self.load("--apply", reviewed=lambda: self.path.write_text(json.dumps(self.profile)),
                  error="stale")
        self.assertEqual(self.operations, ["ro 12"])

    def test_private_create(self):
        for mask in (0, 0o022, 0o077, 0o277):
            path = self.root / str(mask)
            self.cli("profile", "save-eq", str(path), umask=mask)
            self.assertEqual(path.stat().st_uid, os.getuid())
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600 & ~mask)
        original = self.root / "original"
        original.write_text(json.dumps(self.profile))
        self.path.symlink_to(original)
        self.cli("profile", "save-eq", str(self.path), error="cannot create EQ profile")
        self.load(error="regular EQ profile")
        self.assertTrue(self.path.is_symlink())
        self.assertEqual(json.loads(original.read_text()), self.profile)
        self.path.unlink()
        os.mkfifo(self.path)
        self.load(error="regular EQ profile")

    def test_listening_profile(self):
        for purpose in ("music", "gaming", "film", "monitoring"):
            dest = self.root / purpose
            self.cli("profile", "save-listening", purpose, str(dest), umask=0)
            self.assertEqual(stat.S_IMODE(dest.stat().st_mode), 0o600)
            data = json.loads(dest.read_text())
            self.assertEqual(data, dict(self.profile, version=2, purpose=purpose,
                                        equalizer=True, out_fx=False, surround=False))
            self.assertIn("Preview", self.cli("profile", "load-listening", str(dest)))
            for invalid in (dict(gain="High"), dict(notes="origin"), dict(model="SB1740"),
                            dict(purpose="other"), dict(version=1), dict(volume=60)):
                dest.write_text(json.dumps(dict(data, **invalid)))
                self.cli("profile", "load-listening", str(dest), "--apply", error="listening profile")
                self.assertEqual(self.operations, ["ro 12"])
            dest.write_text(json.dumps(dict(data, out_fx=True)))
            self.cli("profile", "load-listening", str(dest), "--restore", "--apply", writable=True)
            self.assertEqual(self.operations[2:], ["write Enable OutFX Playback Switch=1",
                                                   "write Enable OutFX Playback Switch=0"])

    def test_explicit_migration(self):
        source = json.dumps(dict(self.profile, bands=[18] * 10))
        self.path.write_text(source)
        dest = self.root / "new"
        args = ("profile", "migrate-eq", str(self.path), "music", str(dest))
        self.assertIn("Saved", self.cli(*args))
        self.assertEqual(self.operations, ["ro 12"])
        self.assertEqual(json.loads(dest.read_text())["bands"], [18] * 10)
        self.cli(*args, error="cannot create listening profile")
        self.assertEqual(self.path.read_text(), source)
        self.cli("profile", "load-eq", str(dest), error="invalid EQ profile JSON")

    def test_save_only_creates_new_file(self):
        self.cli("profile", "save-eq", str(self.path))
        self.assertEqual(self.operations, ["ro 12"])
        self.assertEqual(json.loads(self.path.read_text()), self.profile)
        self.assertIn("unchanged", self.load("--apply"))
        self.assertEqual(self.operations, ["ro 12"])
        self.path.write_text("preserve")
        self.cli("profile", "save-eq", str(self.path), error="cannot create EQ profile")
        self.assertEqual(self.path.read_text(), "preserve")

    def test_malformed_and_unrelated_settings(self):
        self.load("--apply", error="cannot read EQ profile")
        for data, message in [
            ("{}", "invalid EQ profile"), ("!bad", "invalid EQ profile"),
            (" " * 4097, "profile size"),
            (json.dumps(dict(self.profile, version=2)), "unsupported EQ profile"),
            (json.dumps(dict(self.profile, model="other")), "unsupported EQ profile"),
            (json.dumps(dict(self.profile, volume=100)), "invalid EQ profile"),
            (json.dumps(self.profile).replace('{"version":', '{"version":1,"version":'), "invalid EQ profile"),
            (json.dumps(dict(self.profile, bands=[20])), "expected 10 EQ bands"),
            (json.dumps(dict(self.profile, bands=[24] * 9 + [49])), "outside range"),
        ]:
            with self.subTest(reason=message):
                self.path.write_text(data)
                self.load("--apply", error=message)
                self.assertEqual(self.operations, ["ro 12"])
        self.load("--apply", "--restore", error="usage")
        self.cli("profile", "save-eq", str(self.path), "--apply", error="usage")

    def test_preview_and_restore(self):
        self.profile["bands"][0] = 18
        self.profile["bands"][9] = 22
        self.path.write_text(json.dumps(self.profile))
        preview = self.load()
        self.assertIn("Preview", preview)
        self.assertIn("EQ Band9 Playback Volume: 24 -> 22", preview)
        self.assertEqual(self.operations, ["ro 12"])
        self.assertIn("restored snapshot", self.load("--restore", "--apply", writable=True))
        self.assertEqual(self.operations[2:], [
            "write EQ Band0 Playback Volume=18", "write EQ Band9 Playback Volume=22",
            "write EQ Band9 Playback Volume=24", "write EQ Band0 Playback Volume=24"])

    def test_failure_and_conflicts(self):
        self.path.write_text(json.dumps(dict(self.profile, bands=[22] * 10)))
        self.load("--apply", error="Input/output error", case="late-error", writable=True)
        self.assertEqual(self.operations[2:], [
            "write EQ Band0 Playback Volume=22", "write EQ Band1 Playback Volume=22",
            "write EQ Band1 Playback Volume=24", "write EQ Band0 Playback Volume=24"])
        self.load("--apply", case="front-change", error="conflict on Front Playback Volume", writable=True)
        self.assertEqual(self.operations, ["ro 12", "rw 12"])
        self.load("--apply", case="preset-change", error="conflict on FX: Equalizer Preset Switch", writable=True)
        self.assertEqual(self.operations, ["ro 12", "rw 12"])


if __name__ == "__main__":
    unittest.main()
