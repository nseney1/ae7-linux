"""Recording consent, named sources and private exact files at the CLI."""
import json
import os
import stat
import struct
import unittest

from cli import Fixture


class Recording(Fixture):
    def setUp(self):
        super().setUp()
        self.card(8)
        self.path = self.root / "take.raw"
        self.log_pcm = self.root / "pcm-log"

    def take(self, *options, source="mic", rate=48000, fmt="S16_LE", frames=173,
             apply=False, meter=False, **kwargs):
        args = ["pcm", "meter" if meter else "record", source]
        if not meter:
            args.append(str(self.path))
        args.extend([str(rate), fmt, str(frames), *options])
        if apply:
            args.append("--apply")
        self.log_pcm.write_bytes(b"")
        out = self.cli(*args, pcm=True, writable=apply, **kwargs)
        self.streams = self.log_pcm.read_text().splitlines()
        self.assertFalse(any(row.startswith("write ") for row in self.operations))
        self.assertFalse(any("playback" in row for row in self.streams))
        return out

    def test_named_sources_and_preview(self):
        for source in ("mic", "sb1521-built-in", "sb1521-3.5", "sb1521-6.3", "headset", "line", "monitor"):
            out = self.take(source=source, case="rec-line" if source == "line" else "", frames=24000)
            for text in ("Preview", f"source={source}", "physical source unverified", "48000 Hz S16_LE",
                         "duration=24000/48000 s", "frames=24000", "bytes=96000",
                         "private", json.dumps(str(self.path)), "no playback", "interleaved"):
                self.assertIn(text, out)
            self.assertIn("What U Hear" if source == "monitor" else "Input Source", out)
            self.assertNotIn("Blocked", out)
            self.assertFalse(self.path.exists())
            self.assertEqual(self.operations, ["ro 8"])
            self.assertEqual(self.streams, [])

    def test_no_implicit_authority(self):
        for opts, message in ((dict(terminal=False), "requires a terminal"),
                              (dict(answer="no\n"), "canceled"),
                              (dict(answer="\x04"), "end of input")):
            self.take(apply=True, error=message, **opts)
            self.assertEqual(self.operations, ["ro 8"])
            self.assertEqual(self.streams, [])
            self.assertFalse(self.path.exists())
        review = self.root / "record-plan"
        self.take("--save-review", str(review), error="terminal only")
        self.assertFalse(review.exists())
        self.assertFalse(self.path.exists())

    def test_wrong_source_and_parameters(self):
        for opts, message in ((dict(source="line"), "requires Line In"),
                              (dict(case="rec-line"), "requires Microphone"),
                              (dict(source="monitor", case="rec-muted-monitor"), "muted"),
                              (dict(case="rec-muted"), "muted"),
                              (dict(case="boosted-mic"), "boost"),
                              (dict(case="rec-voice"), "Wedge Angle"),
                              (dict(source="duplex"), "unknown capture source"),
                              (dict(source="mon"), "unknown capture source"),
                              (dict(fmt="S24_LE"), "unsupported transfer"),
                              (dict(rate=192000), "unsupported transfer"),
                              *((dict(frames=n), "recording frame count") for n in
                                (0, -1, "010", 480001, "9999999999999999999999"))):
            with self.subTest(opts=opts):
                self.take(apply=True, error=message, **opts)
                self.assertEqual(self.streams, [])
                self.assertFalse(self.path.exists())
        self.assertIn("bytes=7680000", self.take(frames=960000, rate=96000, fmt="S32_LE"))
        self.take("--apply", "--apply", error="usage")
        self.assertEqual(self.streams, [])

    def test_short_reads_keep_asymmetric_counts_and_only_accepted_bytes(self):
        for fmt, bits, word in (("S16_LE", 16, "<hh"), ("S32_LE", 32, "<ii")):
            top = 1 << (bits - 1)
            pattern = [(-top, 0), (top-1, top-1), (-top, 0), (0, 1), (-1, 0)]
            for size in (1, 32, 37, 38, 511, 1025):
                with self.subTest(fmt=fmt, size=size):
                    self.path = self.root / f"{fmt}-{size}.raw"
                    samples = [pattern[n % len(pattern)] for n in range(size)]
                    rails = [sum(v in (-top, top-1) for v in channel) for channel in zip(*samples)]
                    zeros = [channel.count(0) for channel in zip(*samples)]
                    expected = b"".join(struct.pack(word, *frame) for frame in samples)
                    for meter in (True, False):
                        out = self.take("--period", "128", "--buffer", "256", fmt=fmt, frames=size,
                                        meter=meter, apply=True, case="rec-pattern")
                        self.assertIn(f"full-scale samples={rails[0]},{rails[1]} "
                                      f"zero samples={zeros[0]},{zeros[1]}", out)
                        if meter:
                            self.assertFalse(self.path.exists())
                        else:
                            self.assertEqual(self.path.read_bytes(), expected)
                            self.path.unlink()

    def test_non_clipping_peaks_in_every_lane_and_tail(self):
        for fmt, scale in (("S16_LE", 1), ("S32_LE", 65536)):
            for frames in range(69, 79):
                with self.subTest(fmt=fmt, frames=frames):
                    out = self.take(fmt=fmt, frames=frames, meter=True, apply=True, case="rec-ramp")
                    self.assertIn(f"peak={frames*scale},{(frames+50)*scale}", out)
                    self.assertIn("full-scale samples=0,0 zero samples=0,0", out)
                    self.assertFalse(self.path.exists())

    def test_failed_partial_recording_has_no_file(self):
        self.take(case="rec-late-xrun", apply=True, error="capture XRUN")
        self.assertIn("drop capture frames=37", self.streams)
        self.assertFalse(self.path.exists())

    def test_exact_stereo_and_permissions(self):
        for rate in (44100, 48000, 88200, 96000):
            for fmt, bits, sample in (("S16_LE", 16, "<hh"), ("S32_LE", 32, "<ii")):
                with self.subTest(rate=rate, fmt=fmt):
                    frames = 641
                    out = self.take("--period", "64", "--buffer", "256", apply=True,
                                    case="rec-wire", fmt=fmt, frames=frames, rate=rate, umask=0)
                    limit = 1 << (bits - 1)
                    vector = b"".join(struct.pack(sample, limit - 1 - i, -limit + i)
                                      for i in range(frames))
                    self.assertEqual(self.path.read_bytes(), vector)
                    self.assertEqual(self.path.stat().st_uid, os.getuid())
                    self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
                    for text in (f"capture frames={frames}", f"actual {rate} Hz {fmt} 2 channels",
                                 f"peak={limit-1},{limit}", f"storage={bits}", "Saved private recording"):
                        self.assertIn(text, out)
                    self.assertEqual(self.streams, [
                        "open 8 0 capture", f"params {rate} {fmt} 2", "start capture", "read",
                        f"drop capture frames={frames}", "close capture"])
                    self.path.unlink()
        self.take(source="line", case="rec-line", frames=1, umask=0o777, apply=True)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0)
        self.assertEqual(self.path.stat().st_size, 4)

    def test_monitor_and_memory_only(self):
        out = self.take(source="monitor", apply=True)
        self.assertIn("What U Hear", out)
        self.assertEqual(self.streams[0], "open 8 2 capture")
        self.assertEqual(self.path.read_bytes(), struct.pack("<hh", 1234, 0) + bytes(172 * 4))
        self.path.unlink()
        entries = set(self.root.iterdir())
        for source in ("monitor", "sb1521-built-in", "headset"):
            out = self.take(source=source, meter=True, apply=True, frames=48000)
            self.assertIn("no recording saved", out)
            self.assertIn("peak=1234,32768", out)
            self.assertNotIn(str(self.path), out)
            self.assertEqual(entries, set(self.root.iterdir()))
            self.assertFalse(self.path.exists())

    def test_occupied_and_replaced_targets(self):
        original = self.root / "keep"
        original.write_bytes(b"untouched")
        for make in (lambda: self.path.symlink_to(original), lambda: self.path.symlink_to("dangling"),
                     lambda: self.path.hardlink_to(original), lambda: os.mkfifo(self.path)):
            make()
            self.take(apply=True, error="recording destination occupied")
            self.assertEqual(self.streams, [])
            self.assertEqual(original.read_bytes(), b"untouched")
            self.path.unlink()
        self.take(apply=True, error="recording destination occupied",
                  reviewed=lambda: self.path.write_bytes(b"other"))
        self.assertEqual(self.streams, [])
        self.assertEqual(self.path.read_bytes(), b"other")
        self.path.unlink()
        self.take(case="rec-race", apply=True, error="recording destination occupied")
        self.assertIn("read", self.streams)
        self.assertEqual(self.path.read_bytes(), b"racing writer")

    def test_reviewed_directory_identity_and_quoted_path(self):
        room = self.root / "chosen"
        self.path = room / 'private\n"take.raw'
        self.take(apply=True, error="recording directory")
        room.mkdir()
        self.assertIn(json.dumps(str(self.path)), self.take())

        def replace():
            room.rename(self.root / "moved")
            room.mkdir()

        self.take(apply=True, error="recording directory changed", reviewed=replace)
        self.assertEqual(self.streams, [])
        self.assertFalse(self.path.exists())
        self.assertEqual(list((self.root / "moved").iterdir()), [])

    def test_source_and_effect_drift(self):
        for case in ("review-source", "review-capture", "review-infx", "review-voice"):
            event = self.root / "reviewed"
            self.take(case=case, apply=True, error="stale", reviewed=event.touch)
            event.unlink()
            self.assertEqual(self.operations, ["ro 8"])
            self.assertEqual(self.streams, [])
        for case in ("after-source", "after-capture", "after-capture-voice"):
            self.take(case=case, apply=True, error="conflict on")
            self.assertIn("close capture", self.streams)
            self.assertNotIn("start capture", self.streams)
            self.assertFalse(self.path.exists())

    def test_transfer_failure_does_not_create(self):
        for case, message in (("xrun", "capture XRUN"), ("lost", "disconnected"),
                              ("clock-cancel", "canceled"), ("rec-cancel", "canceled"),
                              ("start-error", "start capture"), ("bad-close", "close PCM"),
                              ("clock-read", "capture timeout"), ("invalid-count", "invalid capture"),
                              ("multiple-errors", "XRUN")):
            with self.subTest(case=case):
                self.take(case=case, apply=True, error=message)
                self.assertIn("close capture", self.streams)
                self.assertFalse(self.path.exists())

    def test_meter_counts_silence_and_full_scale(self):
        for fmt in ("S16_LE", "S32_LE"):
            out = self.take(meter=True, apply=True, fmt=fmt, case="rec-wire")
            self.assertIn("full-scale samples=1,1 zero samples=0,0", out)
            out = self.take(meter=True, apply=True, fmt=fmt, frames=48000)
            self.assertIn("zero samples=47999,47999", out)
            self.assertNotIn(str(self.root), out)
        self.assertFalse(self.path.exists())

    def test_replaced_name_is_never_overwritten(self):
        self.take(apply=True, case="rec-exclusive", error="recording destination occupied")
        self.assertEqual(self.path.read_bytes(), b"other")
        self.path.unlink()
        self.take(apply=True, case="rec-replaced", error="recording destination changed")
        self.assertEqual(self.path.read_bytes(), b"other")
        self.assertEqual((self.root / "moved.raw").stat().st_size, 692)

    def test_interrupt_during_publication_is_reported(self):
        self.take(apply=True, case="rec-interrupt", error="recording already saved")
        self.assertEqual(self.path.stat().st_size, 692)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_incomplete_files_are_reported_and_private(self):
        for case, count, errors in (("rec-full", 7, ("write",)), ("rec-close", 692, ("close",)),
                                    ("rec-sync", 692, ("sync",)),
                                    ("rec-both", 7, ("write", "close"))):
            with self.subTest(case=case):
                self.take(case=case, apply=True, error="incomplete recording", umask=0)
                for error in errors:
                    self.assertIn(error, self.diagnostic)
                self.assertIn("close capture", self.streams)
                self.assertEqual(self.path.stat().st_size, count)
                self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
                self.take(apply=True, error="recording destination occupied")
                self.assertEqual(self.streams, [])
                self.path.unlink()


if __name__ == "__main__":
    unittest.main()
