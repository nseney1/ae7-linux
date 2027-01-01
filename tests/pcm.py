"""Exercise explicit PCM probes and transfers using a libasound test double."""
from array import array
import hashlib
import json
import math
import struct
import unittest

from cli import Fixture


class Pcm(Fixture):
    def setUp(self):
        super().setUp()
        self.card(9)
        self.log_pcm = self.root / "pcm-log"

    def probe(self, *args, **kwargs):
        self.log_pcm.write_text("")
        output = self.cli("pcm", "probe", *args, pcm=True, **kwargs)
        self.streams = self.log_pcm.read_text().splitlines()
        return output

    def audio(self, *args, **kwargs):
        self.log_pcm.write_text("")
        if args[0] == "5.1":
            kwargs.setdefault("case", "six")
        guard_only = "--apply" in args and args[0] != "headphones"
        if guard_only:
            kwargs["writable"] = True
        output = self.cli("pcm", "test", *args, pcm=True, **kwargs)
        if guard_only:
            self.assertFalse(any(line.startswith("write ") for line in self.operations))
        self.streams = self.log_pcm.read_text().splitlines()
        return output

    def test_audio_preview(self):
        out = self.audio("duplex")
        self.assertIn("Preview", out)
        self.assertIn("playback hw:9,0", out)
        self.assertIn("capture hw:9,0", out)
        self.assertIn("peak", out)
        self.assertIn("No mixer changes", out)
        self.assertNotIn("Keep requested", out)
        self.assertIn("48000 Hz S16_LE", out)
        self.assertEqual(self.streams, [])
        self.audio("input", "--apply", "--apply", error="usage")
        self.assertEqual(self.streams, [])
        self.audio("default", "--apply", error="invalid PCM target")
        self.assertEqual(self.streams, [])

    def test_headphone_preview(self):
        out = self.audio("headphones")
        self.assertIn("Output Select: Speakers -> Headphone", out)
        self.assertIn("restore", out)
        self.assertIn("SB1521", out)
        self.assertEqual(self.streams, [])

    def test_review_binds_resolved_defaults_and_version(self):
        version = self.cli("--version").strip()
        for invoke, args in ((self.audio, ("headphones",)), (self.audio, ("duplex",)),
                             (self.probe, ("stereo", "48000", "S16_LE"))):
            with self.subTest(args=args):
                path = self.root / (args[0] + ".json")
                preview = invoke(*args, "--save-review", str(path))
                original = path.read_text()
                data = json.loads(original)
                self.assertEqual(data["version"], 2)
                self.assertEqual(data["release"], version)
                self.assertEqual(data["review"], preview.partition("\n")[2])
                self.assertIn("period=128 buffer=512", data["review"])
                self.assertNotIn("--period", data["request"])
                if args[0] == "headphones":
                    self.assertIn("peak 32/32768", data["review"])
                for stale in (original.replace("period=128", "period=256"),
                              original.replace(version, version + "-older")):
                    self.assertNotEqual(stale, original)
                    path.write_text(stale)
                    invoke(*args, "--expect", str(path), "--apply", error="review mismatch")
                    self.assertEqual(self.operations, ["ro 9"])
                    self.assertEqual(self.streams, [])

    def test_expectation_binds_peak_and_probe_parameters(self):
        for call, args, other in ((self.audio, ("headphones", "--peak", "32"),
                                    ("headphones", "--peak", "256")),
                                   (self.probe, ("stereo", "48000", "S16_LE"),
                                    ("stereo", "44100", "S16_LE"))):
            path = str(self.root / args[0])
            call(*args, "--save-review", path)
            self.assertEqual(self.streams, [])
            call(*other, "--expect", path, "--apply", error="review mismatch")
            self.assertEqual(self.streams, [])
            call(*args, "--expect", path, "--apply", terminal=False, answer="challenge",
                 writable=True)
            self.assertTrue(self.streams[0].startswith("open "))

    def test_audio_review_and_cancel(self):
        for call, args in ((self.probe, ("stereo", "48000", "S16_LE")),
                           (self.audio, ("input",)), (self.audio, ("headphones",)),
                           (self.audio, ("duplex",))):
            report = call(*args, "--apply", answer="no\n", error="canceled")
            self.assertIn("48000 Hz", report)
            self.assertIn("period=128", report)
            self.assertEqual(self.streams, [])
            self.assertEqual(self.operations, ["ro 9"])

    def test_stale_audio_review(self):
        for target, case in (("input", "review-source"), ("headphones", "review-label"),
                             ("stereo", "review-output"), ("duplex", "review-level")):
            with self.subTest(target=target):
                self.audio(target, "--apply", case=case, error="stale",
                           reviewed=lambda: (self.root / "reviewed").touch())
                self.assertEqual(self.streams, [])
                self.assertEqual(self.operations, ["ro 9"])
                (self.root / "reviewed").unlink()

    def test_stale_after_negotiation_never_transfers(self):
        for target, case, guard in (("input", "after-source", "Input Source"),
                                    ("duplex", "after-level", "Front Playback Volume"),
                                    ("stereo", "after-output", "Output Select"),
                                    ("monitor", "after-monitor", "What U Hear Capture Switch")):
            with self.subTest(target=target):
                self.audio(target, "--apply", case=case, error=f"conflict on {guard}", writable=True)
                self.assertTrue(any(s.startswith("params ") for s in self.streams))
                self.assertFalse({"read", "write", "start capture"}.intersection(self.streams))
                self.assertEqual(sum(s.startswith("open ") for s in self.streams),
                                 sum(s.startswith("close ") for s in self.streams))
                self.assertEqual(self.operations, ["ro 9", "rw 9"])

    def test_map_change_after_reservation_or_at_subscription(self):
        for case, target, direction in (("after-map-drop", "stereo", "playback"),
                                         ("after-map-swap", "stereo", "playback"),
                                         ("after-map-appears", "duplex", "playback"),
                                         ("after-capture-map", "duplex", "capture"),
                                         ("after-capture-map", "input", "capture"),
                                         ("opt-subscribe-map", "digital", "playback")):
            with self.subTest(case=case, target=target):
                receiver = ("--receiver", "pcm") if target == "digital" else ()
                self.audio(target, *receiver, "--apply", case=case,
                           answer="APPLY PCM\n" if receiver else "APPLY\n",
                           error=f"{direction} channel map changed after negotiation")
                self.assertTrue(any(line.startswith("params ") for line in self.streams))
                self.assertFalse({"read", "write", "start capture"}.intersection(self.streams))
                self.assertEqual(sum(s.startswith("open ") for s in self.streams),
                                 sum(s.startswith("close ") for s in self.streams))
                self.assertEqual(self.operations, ["ro 9", "rw 9"])

    def test_cancellation_after_activation(self):
        self.audio("headphones", "--apply", case="cancel-transfer", writable=True, error="canceled")
        self.assertIn("write", self.streams)
        self.assertTrue(any(s.startswith("drop playback") for s in self.streams))
        self.assertEqual(self.operations[-1], "write Output Select=0")
        self.assertEqual(self.streams[-1], "close playback")
        self.audio("duplex", "--apply", case="cancel-config", error="canceled")
        self.assertNotIn("start capture", self.streams)
        self.assertNotIn("write", self.streams)
        self.assertEqual(self.operations, ["ro 9"])

    def test_headphone_reference_requires_known_levels(self):
        for case, message in (("no-scale", "unknown reference scale"), ("reordered", "cached gain"),
                              ("positive-front", "above 0 dB")):
            self.audio("headphones", "--apply", case=case, error=message)
            self.assertEqual(self.streams, [])
        self.audio("headphones", "--apply", case="reordered-low", writable=True)

    def test_explicit_headphone_peak(self):
        for peak in ("256", "512"):
            out = self.audio("headphones", "--peak", peak)
            self.assertIn(f"peak {peak}/32768", out)
            self.assertEqual(self.streams, [])
            self.audio("headphones", "--peak", peak, "--apply", case=f"peak-{peak}", writable=True)
            self.assertIn(f"drain frames=48000 peak={peak} channels=2", self.streams)
            self.assertEqual(self.operations[-1], "write Output Select=0")
        for peak in ("32767", "-1", "0", "512x"):
            self.audio("headphones", "--peak", peak, "--apply", error="invalid test peak")
            self.assertEqual(self.streams, [])

    def test_headphone_restore(self):
        for case, error in [("", ""), ("xrun", "XRUN")]:
            out = self.audio("headphones", "--apply", writable=True, case=case, error=error)
            if not error:
                self.assertIn("restored", out)
                self.assertIn("playback frames=48000", out)
            self.assertEqual(self.operations, [
                "ro 9", "rw 9", "write Output Select=1",
                "write HP/Speaker Auto Detect Playback Switch=0",
                "write HP/Speaker Auto Detect Playback Switch=1", "write Output Select=0"])
            self.assertEqual(self.streams[-1], "close playback")

    def test_headphone_refusals(self):
        for case, message in [("high", "cached gain"), ("conflict", "conflict"),
                              ("fail-second", "Input/output error")]:
            self.audio("headphones", "--apply", case=case, writable=True, error=message)
            self.assertNotIn("write", self.streams)
        self.audio("headphones", "--apply", "--apply", error="usage")
        self.assertEqual(self.streams, [])

    def test_baseline_s16_bytes(self):
        # Hash the samples accepted at the ALSA boundary, including short writes.
        # The reviewed da62ed00 executable generated these exact byte streams.
        for target, expected in (
                ("stereo", "fb8f3bf64ac39f88de53254d6254fb8f62ad9d3fc13e8a32c1b8c67224c5ffba"),
                ("5.1", "4560fa7108f3214c0b1306f4e43ce7dc2658d0df265b94f30b22dc3aca774576")):
            dest = self.root / target
            self.audio(target, "--apply", samples=dest)
            self.assertEqual(hashlib.sha256(dest.read_bytes()).hexdigest(), expected)

    def test_rate_and_width(self):
        for rate in (44100, 48000, 88200, 96000):
            for fmt, stride in (("S16_LE", 2), ("S32_LE", 4)):
                with self.subTest(rate=rate, fmt=fmt):
                    dest = self.root / f"{rate}-{fmt}"
                    report = self.audio("5.1", "--rate", str(rate), "--format", fmt,
                                        "--apply", samples=dest)
                    self.assertIn(f"playback frames={rate * 3}", report)
                    # Storage for two envelopes and at most one repeating segment
                    # per frequency, plus a block. Keep this independent of wall time.
                    reference = {44100: 20256, 48000: 17136, 88200: 29958, 96000: 28128}
                    self.assertIn(f"signal buffer bytes={reference[rate] * stride // 2}\n", report)
                    samples = array("h" if stride == 2 else "i", dest.read_bytes())
                    self.assertEqual(len(samples), rate * 3 * 6)
                    scale = 32 * (1 if stride == 2 else 65536)
                    start, rising, falling, stop = [(rate * ms + 500) // 1000
                                                    for ms in (100, 125, 375, 400)]
                    for channel in range(6):
                        track = samples[channel::6]
                        origin = channel * (rate // 2)
                        self.assertFalse(any(track[:origin + start]))
                        self.assertFalse(any(track[origin + stop:]))
                        region = track[origin + start:origin + stop]
                        self.assertLessEqual(max(map(abs, region)), scale)
                        self.assertEqual(region[0], 0)
                        self.assertEqual(region[-1], 0)
                        frequency = 80 if channel == 5 else 500
                        for i in range(0, len(region), 7):
                            gain = min(1, i / (rising - start), (len(region) - i - 1) / (stop - falling))
                            expected = math.sin(2 * math.pi * frequency * i / rate) * scale * gain
                            self.assertLessEqual(abs(region[i] - expected), 0.500001)
                    duplex = self.audio("duplex", "--rate", str(rate), "--format", fmt, "--apply")
                    peaks = "1234,32768" if stride == 2 else "2147483647,2147483648"
                    self.assertIn(f"capture frames={rate} peak={peaks}", duplex)
        for args in (("--rate", "0", "--format", "S16_LE"),
                     ("--rate", "192000", "--format", "S16_LE"),
                     ("--rate", "48000", "--format", "S24_LE")):
            self.audio("stereo", *args, "--apply", error="unsupported transfer")
            self.assertEqual(self.streams, [])

    def test_raw_program_vectors(self):
        source = self.root / "input.raw"
        for fmt, word, scale, bits in (("S16_LE", "h", 1, 16), ("S24_IN32_LE", "i", 256, 24),
                                       ("S32_LE", "i", 1, 32)):
            low = -(1 << (bits - 1))
            values = [low, -1, 0, 1, -low - 1, 0] * 53
            raw = struct.pack(f"<{len(values)}{word}", *values)
            source.write_bytes(raw)
            dest = self.root / fmt
            args = ("pcm", "play", str(source), "44100", fmt, str(len(values) // 2))
            self.assertIn("Preview", self.cli(*args, pcm=True))
            self.log_pcm.write_text("")
            out = self.cli(*args, "--apply", pcm=True, writable=True, case="program", samples=dest)
            self.assertIn(f"peak={-low * scale}", out)
            self.assertIn("playback frames=159", out)
            self.assertEqual(dest.read_bytes(), struct.pack(f"<{len(values)}{word}",
                                                            *(v * scale for v in values)))
            self.assertFalse(any(s.startswith("write ") for s in self.operations))

    def test_file_review_arguments(self):
        source = self.root / "program\nAPPLY\x1b.raw"
        source.write_bytes(bytes(4097 * 8))
        args = ("pcm", "play", str(source), "96000", "S32_LE", "4097")
        self.log_pcm.write_text("")
        out = self.cli(*args, pcm=True)
        self.assertIn(r"program\napply\u001b.raw", out.lower())
        self.assertNotIn("\x1b", out)
        record = self.root / "review"
        self.cli(*args, "--save-review", str(record), error="usage", pcm=True)
        self.assertFalse(record.exists())
        link = self.root / "link"
        link.symlink_to(source)
        self.cli("pcm", "play", str(link), *args[3:], "--apply", pcm=True, error="regular PCM source")
        self.assertEqual(self.log_pcm.read_text(), "")
        dest = self.root / "played"
        self.cli(*args, "--apply", pcm=True, writable=True, case="program", samples=dest)
        self.assertEqual(source.read_bytes(), dest.read_bytes())

    def test_review_reads_the_final_sample_even_when_metadata_matches(self):
        # The OS double changes a single byte of the final right sample
        # only during the second read. Size, timestamps and peak stay fixed.
        path = self.root / "edited.raw"
        self.log_pcm.write_text("")
        for fmt, word in (("S16_LE", "h"), ("S24_IN32_LE", "i"), ("S32_LE", "i")):
            for frames in (4095, 4096, 4097):
                with self.subTest(fmt=fmt, frames=frames):
                    raw = struct.pack(f"<{word}{word}", -100, 0) * frames
                    path.write_bytes(raw)
                    self.cli("pcm", "play", str(path), "96000", fmt, str(frames), "--apply",
                             pcm=True, error="stale PCM source", case="program-edit16" if word == "h" else "program-edit32")
                    self.assertEqual(path.read_bytes(), raw)
            if fmt == "S24_IN32_LE":
                self.cli("pcm", "play", str(path), "96000", fmt, "4097", "--apply",
                         pcm=True, error="stale PCM source", case="program-s24-alias")
        self.assertEqual(self.log_pcm.read_text(), "")

    def test_raw_program_refusals(self):
        path = self.root / "program.raw"
        args = ("pcm", "play", str(path), "48000", "S24_IN32_LE")
        self.log_pcm.write_text("")
        self.cli(*args, "1", "--apply", error="cannot read PCM source", pcm=True)
        for data, frames, reason in ((bytes(7), "1", "source size"), (bytes(16), "1", "source size"),
                                     (bytes(8), "0", "frame count"), (bytes(8), "480001", "frame count"),
                                     (struct.pack("<ii", 8388608, -1), "1", "signed 24-bit"),
                                     (struct.pack("<ii", -8388609, 1), "1", "signed 24-bit")):
            path.write_bytes(data)
            self.cli(*args, frames, "--apply", pcm=True, error=reason)
        path.write_bytes(bytes(8))
        self.cli(*args, "1", "--apply", pcm=True, error="stale PCM source",
                 reviewed=lambda: path.write_bytes(struct.pack("<ii", 10, 11)))
        self.assertEqual(self.log_pcm.read_text(), "")

    def test_digital_needs_a_confirmed_receiver(self):
        self.audio("digital", "--apply", error="receiver confirmation required")
        self.assertEqual(self.operations, ["ro 9"])
        self.assertEqual(self.streams, [])
        preview = self.audio("digital")
        self.assertIn("receiver confirmation required", preview)
        self.assertIn("IEC958 Playback Default:", preview)
        self.assertIn("IEC958 Default PCM Playback Switch:", preview)
        self.assertIn("IEC958 Playback Con Mask:", preview)
        self.audio("digital", "--receiver", "ac3", "--apply", error="usage")
        self.audio("digital", "--receiver", "pcm", "--apply", error="canceled")
        self.assertEqual(self.streams, [])
        self.assertEqual(self.operations, ["ro 9"])
        self.cli("route", "set", "IEC958 Playback Switch", "on", "--apply",
                 error="explicit optical receiver", writable=True)
        self.assertEqual(self.operations, ["ro 9"])

    def test_digital_rejects_invalid_mode_or_mirroring(self):
        for case, reason in (("opt-non-audio", "non-audio mode"),
                             ("opt-pro", "consumer mode"),
                             ("opt-emphasis", "pre-emphasis"),
                             ("opt-share", "mirroring active"),
                             ("opt-count", "incompatible count"),
                             ("opt-mask", "missing IEC958 Playback Con Mask"),
                             ("opt-device", "missing IEC958 Playback Default")):
            with self.subTest(case=case):
                self.audio("digital", "--receiver", "pcm", "--apply",
                           case=case, answer="APPLY PCM\n", error=reason)
                self.assertEqual(self.streams, [])
                self.assertEqual(self.operations, ["ro 9"])
        self.probe("digital", "48000", "S16_LE", "--apply",
                   case="opt-share", error="mirroring active")
        self.assertEqual(self.streams, [])

    def test_active_mirror_blocks_each_playback_path_only(self):
        material = self.root / "one.raw"
        material.write_bytes(bytes(4))
        for args in (("test", "headphones"), ("test", "duplex"), ("test", "stereo"), ("test", "5.1"),
                     ("play", str(material), "48000", "S16_LE", "1"),
                     ("reference", "sb1521-3.5", "manual"),
                     ("compare", "direct", "music", "none", "dry"),
                     ("speaker", "5.1", "RL"), ("measure", "line", "left", "uncalibrated", "idle"),
                     ("probe", "digital", "48000", "S16_LE"), ("probe", "stereo", "48000", "S16_LE"),
                     ("probe", "duplex", "48000", "S16_LE")):
            with self.subTest(args=args):
                self.log_pcm.write_text("")
                self.cli("pcm", *args, "--apply", pcm=True, case="opt-share", error="IEC958 mirroring active")
                self.assertEqual(self.log_pcm.read_text(), "")
                self.assertEqual(self.operations, ["ro 9"])
        self.assertIn("peak meter", self.audio("input", case="opt-share"))
        self.assertIn("capture", self.probe("monitor", "48000", "S16_LE", case="opt-share"))
        self.assertIn("Master Playback Switch", self.cli("route", "mute", case="opt-share"))

    def test_mirror_bound_before_pcm_reservation_and_before_transfer(self):
        for command, args in (("test", ("headphones",)), ("test", ("duplex",)),
                              ("probe", ("stereo", "48000", "S16_LE")),
                              ("probe", ("digital", "48000", "S16_LE"))):
            with self.subTest(command=command, args=args):
                preview = self.cli("pcm", command, *args)
                self.assertEqual(preview.count("IEC958 Default PCM Playback Switch: off (unchanged)"), 1)
                self.log_pcm.write_text("")
                self.cli("pcm", command, *args, "--apply", pcm=True, case="review-mirror",
                         error="conflict on IEC958 Default PCM Playback Switch",
                         reviewed=lambda: (self.root / "reviewed").touch())
                (self.root / "reviewed").unlink()
                self.assertEqual(self.log_pcm.read_text(), "")
                self.assertFalse(any(line.startswith(("rw ", "write ")) for line in self.operations))
        self.audio("headphones", "--apply", case="opt-after-share", writable=True,
                   error="conflict on IEC958 Default PCM Playback Switch")
        self.assertEqual(self.streams, ["open 9 0 playback", "params 48000 S16_LE 2", "close playback"])
        self.assertEqual(self.operations, ["ro 9", "rw 9"])
        self.audio("stereo", "--apply", case="plan", writable=True)
        self.assertEqual(self.operations.count("lock IEC958 Default PCM Playback Switch"), 1)

    def test_digital_guards_state_and_layout(self):
        for case, reason in (("opt-unknown", "optical channel map unknown"),
                             ("opt-swap", "unexpected PCM channel map"),
                             ("opt-after-mode", "conflict on IEC958 Playback Default"),
                             ("opt-after-share", "conflict on IEC958 Default PCM Playback Switch")):
            with self.subTest(case=case):
                self.audio("digital", "--receiver", "pcm", "--apply",
                           case=case, answer="APPLY PCM\n", error=reason)
                self.assertEqual(self.streams, ["open 9 1 playback", "params 48000 S16_LE 2",
                                               "close playback"])
        self.audio("digital", "--receiver", "pcm", "--apply",
                   case="review-iec", answer="APPLY PCM\n", error="stale review",
                   reviewed=lambda: (self.root / "reviewed").touch())
        self.assertEqual(self.streams, [])

    def test_digital_temporary_switch(self):
        self.log_pcm.write_text("")
        report = self.cli("pcm", "test", "digital", "--receiver", "pcm", "--apply",
                          pcm=True, case="opt-off", answer="APPLY PCM\n", writable=True)
        self.assertIn("restored", report)
        self.assertIn("playback frames=48000", report)
        self.assertEqual(self.operations, ["ro 9", "rw 9", "write IEC958 Playback Switch=1",
                                           "write IEC958 Playback Switch=0"])
        self.assertEqual(self.log_pcm.read_text().splitlines()[-1], "close playback")

    def test_tones(self):
        for target, device, channels in [("stereo", 0, 2), ("5.1", 0, 6), ("digital", 1, 2)]:
            with self.subTest(target=target):
                if target == "digital":
                    out = self.audio(target, "--receiver", "pcm", "--apply",
                                     answer="APPLY PCM\n", case="opt-on")
                    self.assertIn("map=FL,FR", out)
                else:
                    out = self.audio(target, "--apply")
                frames = 24000 * channels
                self.assertIn(f"playback frames={frames}", out)
                self.assertEqual(self.streams, [
                    f"open 9 {device} playback", f"params 48000 S16_LE {channels}",
                    "write", f"drain frames={frames} peak=32 channels={channels}", "close playback"])

    def test_capture_meter(self):
        for target, device in [("input", 0), ("monitor", 2)]:
            with self.subTest(target=target):
                out = self.audio(target, "--apply")
                self.assertIn("capture frames=48000 peak=1234,32768", out)
                self.assertEqual(self.streams, [
                    f"open 9 {device} capture", "params 48000 S16_LE 2", "start capture",
                    "read", "drop capture frames=48000", "close capture"])

    def test_malformed_switch_blocks_stream_reservation(self):
        self.audio("stereo", "--apply", case="invalid-switch",
                   error="Master Playback Switch outside advertised range")
        self.assertEqual(self.operations, ["ro 9"])
        self.assertEqual(self.streams, [])

    def test_audio_duplex(self):
        out = self.audio("duplex", "--apply")
        self.assertIn("playback frames=48000", out)
        self.assertIn("capture frames=48000 peak=1234,32768", out)
        self.assertLess(self.streams.index("start capture"), self.streams.index("write"))
        self.assertLess(self.streams.index("read"), self.streams.index("drain frames=48000 peak=32 channels=2"))
        self.assertEqual(self.streams[-2:], ["close capture", "close playback"])

    def test_repeated_empty_wakes_at_the_smallest_buffer(self):
        # One simulated period is shorter than a millisecond. Two empty
        # wakes follow real progress, then the stream becomes ready again.
        for rate in (44100, 48000, 88200, 96000):
            for target in ("stereo", "input", "duplex"):
                with self.subTest(rate=rate, target=target):
                    out = self.audio(target, "--rate", str(rate), "--format", "S16_LE",
                                     "--period", "32", "--buffer", "64", "--apply", case="clock-edge")
                    for direction in ({"stereo": ["playback"], "input": ["capture"],
                                       "duplex": ["playback", "capture"]}[target]):
                        self.assertIn(f"{direction} frames={rate}", out)
                        self.assertIn(f"resumed {direction}", self.streams)
        opts = ("stereo", "--rate", "96000", "--format", "S16_LE",
                "--period", "32", "--buffer", "64", "--apply")
        self.audio(*opts, case="clock-final-fraction", error="playback timeout")
        self.assertIn("final wait expired", self.streams)
        self.assertNotIn("write", self.streams)
        self.audio(*opts, case="clock-edge-cancel", error="canceled by signal")
        self.assertIn("drop playback frames=32", self.streams)
        self.audio(*opts, case="clock-edge-stall", error="playback timeout")
        polls, = [int(s.split("=")[1]) for s in self.streams if s.startswith("polls=")]
        # Preserve the same permanent-stall bound as the default buffer.
        self.assertLess(polls, 100)
        self.assertNotIn("write", self.streams)

    def test_independent_deadlines(self):
        for case, silent, moving in (("clock-write", "playback", "capture"),
                                     ("clock-read", "capture", "playback"),
                                     ("clock-drain", "drain", "capture")):
            with self.subTest(case=case):
                self.audio("duplex", "--apply", case=case, error=f"{silent} timeout")
                self.assertIn("playback=", self.diagnostic)
                self.assertIn("capture=", self.diagnostic)
                line, = [s for s in self.streams if s.startswith(f"drop {moving} ")]
                self.assertGreater(int(line.split("=")[1]), 0)
                self.assertLess(int(line.split("=")[1]), 48000)
                if silent == "drain":
                    self.assertIn("playback=48000", self.diagnostic)
                else:
                    self.assertIn(f"{silent}=0", self.diagnostic)
                self.assertEqual(self.streams[-2:], ["close capture", "close playback"])

    def test_poll_and_progress(self):
        for case, message in (("clock-zero", "playback timeout"), ("clock-null", "playback timeout"),
                              ("clock-interrupted", "playback timeout"), ("clock-overall", "overall timeout"),
                              ("clock-wait", "playback timeout"), ("clock-late", "playback timeout"),
                              ("poll-hup", "playback disconnected"), ("poll-invalid", "playback disconnected"),
                              ("poll-err", "playback poll error"), ("poll-suspend", "playback suspended"),
                              ("poll-xrun", "playback XRUN"), ("suspend", "playback suspended"),
                              ("poll-bad", "poll PCM"), ("revents-error", "decode playback"),
                              ("clock-cancel", "canceled by signal"), ("event", "mixer event")):
            with self.subTest(case=case):
                self.audio("stereo", "--apply", case=case, error=message)
                self.assertEqual(self.streams[-1], "close playback")
                self.assertEqual(self.streams.count("open 9 0 playback"), 1)
                self.assertTrue(any(row.startswith("drop playback") for row in self.streams))
                if case in ("clock-zero", "clock-null", "clock-interrupted", "clock-wait",
                            "clock-cancel", "poll-hup", "poll-invalid", "event"):
                    self.assertNotIn("write", self.streams)
                if case in ("clock-zero", "clock-null"):
                    polls, = [line for line in self.streams if line.startswith("polls=")]
                    self.assertLess(int(polls.split("=")[1]), 100)
        for case in ("multi-descriptor", "interrupt-once", "drain-setup"):
            report = self.audio("duplex", "--apply", case=case)
            self.assertIn("playback frames=48000", report)
            self.assertIn("capture frames=48000", report)
            self.assertEqual(self.streams.count("drain frames=48000 peak=32 channels=2"), 1)
            self.assertIn("observed readiness playback", self.streams)
            self.assertIn("observed readiness capture", self.streams)

    def test_descriptor_preparation_before_routing(self):
        for case, message in (("no-fds", "descriptor count"), ("many-fds", "descriptor count"),
                              ("bad-fd", "invalid playback descriptor"),
                              ("fill-error", "fill playback"), ("short-fds", "descriptor count")):
            self.audio("headphones", "--apply", case=case, error=message)
            self.assertEqual(self.operations, ["ro 9"])
            self.assertNotIn("write", self.streams)
            self.assertEqual(self.streams[-1], "close playback")

    def test_pcm_cleanup_preserves_errors(self):
        self.audio("duplex", "--apply", case="multiple-errors", error="capture XRUN")
        for detail in ("drop playback", "drop capture", "close PCM playback", "close PCM capture"):
            self.assertIn(detail, self.diagnostic)
        self.assertEqual(self.streams[-2:], ["close capture", "close playback"])
        self.audio("headphones", "--apply", case="clock-cancel", writable=True, error="canceled")
        self.assertEqual(self.operations[-1], "write Output Select=0")
        self.assertEqual(self.streams[-1], "close playback")

    def test_audio_errors(self):
        for target, case, err in [
            ("stereo", "xrun", "playback XRUN"), ("input", "xrun", "capture XRUN"),
            ("stereo", "stall", "timeout"), ("input", "stall", "timeout"),
            ("stereo", "drain-stall", "timeout"), ("input", "invalid-count", "frame count"),
            ("stereo", "drain-xrun", "playback XRUN"),
            ("stereo", "drain-lost", "playback disconnected"),
            ("stereo", "lost", "disconnected"), ("input", "start-error", "start capture"),
            ("duplex", "busy", "EBUSY"), ("duplex", "replaced", "endpoint changed"),
        ]:
            with self.subTest(case=case, target=target):
                self.audio(target, "--apply", case=case, error=err)
                stream = "capture" if target == "input" else "playback"
                self.assertEqual(self.streams[-1], f"close {stream}")
                if target == "duplex":
                    self.assertNotIn("write", self.streams)
                    self.assertNotIn("read", self.streams)
                elif case not in ("start-error", "lost"):
                    self.assertTrue(any(x.startswith("drop " + stream) for x in self.streams))

    def test_preview(self):
        out = self.probe("monitor", "48000", "S16_LE")
        self.assertIn("Preview", out)
        self.assertIn("period=128 buffer=512", out)
        self.assertIn("capture hw:9,2", out)
        self.assertEqual(self.streams, [])
        self.probe("stereo", "0", "S16_LE", "--apply", error="invalid PCM rate")
        self.assertEqual(self.streams, [])

    def test_small_buffers(self):
        options = ("--period", "64", "--buffer", "192")
        for invoke, args in [(self.probe, ("duplex", "48000", "S16_LE")), (self.audio, ("duplex",))]:
            with self.subTest(command=invoke.__name__):
                self.assertIn("period=64 buffer=192", invoke(*args, *options))
                self.assertEqual(self.streams, [])
                out = invoke(*args, *options, "--apply", case="timing")
                self.assertIn("period=64 buffer=192", out)
                self.assertEqual(self.streams.count("period=64 buffer=192"), 2)
                if invoke == self.probe:
                    self.assertFalse({"start capture", "read", "write"}.intersection(self.streams))
                else:
                    self.assertIn("capture frames=48000", out)
                    self.assertIn("playback frames=48000", out)

    def test_buffer_validation_before_open(self):
        for period, buffer in [("0", "64"), ("-1", "64"), ("16", "48"), ("1025", "3075"),
                               ("64", "64"), ("64", "130"), ("64", "576"), ("64", "192x"),
                               ("32", "18446744073709551616")]:
            for invoke, args in [(self.probe, ("input", "48000", "S16_LE")), (self.audio, ("input",))]:
                with self.subTest(period=period, buffer=buffer, command=invoke.__name__):
                    invoke(*args, "--period", period, "--buffer", buffer, "--apply",
                           error="invalid PCM period or buffer")
                    self.assertEqual(self.streams, [])
        for opts in [("--period", "64"), ("--apply", "--period", "64", "--buffer", "192"),
                     ("--buffer", "192", "--period", "64"), ("--apply", "--apply")]:
            self.audio("input", *opts, error="usage")
            self.assertEqual(self.streams, [])

    def test_buffer_readback_before_transfer(self):
        self.audio("input", "--period", "64", "--buffer", "128", "--apply",
                   case="buffer-drift", error="period or buffer readback mismatch")
        self.assertEqual(self.streams, ["open 9 0 capture", "params 48000 S16_LE 2", "close capture"])

    def test_real_libasound_device_resolution(self):
        self.cli("pcm", "probe", "stereo", "48000", "S16_LE", "--apply",
                 expect_pcm=["pcm /dev/snd/pcmC9D0p"], error="EBUSY")

    def test_negotiated_metadata(self):
        for path in ("stereo", "input", "digital", "monitor", "5.1", "duplex"):
            for rate in ("44100", "48000", "88200", "96000"):
                for fmt, width, storage in (("S16_LE", 16, 16), ("S24_LE", 24, 32),
                                            ("S32_LE", 32, 32)):
                    with self.subTest(path=path, rate=rate, fmt=fmt):
                        out = self.probe(path, rate, fmt, "--apply")
                        self.assertIn("requested", out)
                        self.assertIn("actual", out)
                        self.assertIn("access=RW_INTERLEAVED", out)
                        self.assertIn(f"width={width} storage={storage}", out)
                        self.assertIn("subformat=STD", out)
                        self.assertIn("map=unknown", out)
                        self.assertIn("effective precision=unmeasured", out)
                        self.assertFalse(set(self.streams).intersection(("write", "read", "start capture")))
        preview = self.probe("stereo", "96000", "S32_LE")
        self.assertIn("requested", preview)
        for item in ("actual", "significant bits=", "subformat=", "map="):
            self.assertNotIn(item, preview)
        self.assertEqual(self.streams, [])

    def test_probe_uncertainty_and_mismatch(self):
        for case, text in (("sbits-32", "significant bits=32"),
                           ("sbits-unknown", "significant bits=unknown"),
                           ("sub-unknown", "subformat=unknown"),
                           ("sub-24", "subformat=MSBITS_24"),
                           ("contradiction", "conflicting precision metadata"),
                           ("stereo-map", "map=FL,FR"), ("swapped-map", "map=FR,FL")):
            out = self.probe("stereo", "44100", "S32_LE", "--apply", case=case)
            self.assertIn(text, out)
            self.assertIn("effective precision=unmeasured", out)
        for case, error in (("wrong-width", "format width mismatch"),
                            ("wrong-storage", "storage width mismatch"),
                            ("bad-sbits", "invalid significant bits"),
                            ("bad-access", "access readback mismatch"),
                            ("map-count", "channel map count"),
                            ("sub-error", "read PCM subformat: Input/output error")):
            self.probe("stereo", "96000", "S32_LE", "--apply", case=case, error=error)
            self.assertEqual(self.streams[-1], "close playback")
        self.probe("duplex", "48000", "S16_LE", "--apply", case="cancel-config",
                   error="canceled")
        self.assertEqual(self.streams[-1], "close playback")
        self.probe("duplex", "48000", "S16_LE", "--apply", case="reject-close",
                   error="set PCM rate")
        self.assertIn("close PCM", self.diagnostic)

    def test_ambiguous_subdevice_stops_at_preview(self):
        for case in ("ep-multiple", "ep-absent", "ep-overcount"):
            for call, args in ((self.audio, ()), (self.probe, ("48000", "S16_LE"))):
                with self.subTest(case=case, operation=call.__name__):
                    call("duplex", *args, case=case, error="invalid CA0132 Analog capture subdevices")
                    self.assertEqual(self.streams, [])
                    self.assertEqual(self.operations, ["ro 9"])
        # A different endpoint's number of subdevices is irrelevant.
        self.probe("stereo", "48000", "S16_LE", case="ep-multiple")
        self.assertEqual(self.streams, [])

    def test_opened_subdevice_identity(self):
        for case in ("subdevice-open", "subdevice-reserved", "subdevice-count-changed"):
            for call, args in ((self.audio, ()), (self.probe, ("48000", "S16_LE"))):
                with self.subTest(case=case, operation=call.__name__):
                    call("duplex", *args, "--apply", case=case, error="PCM subdevice changed")
                    self.assertFalse({"start capture", "write", "read"}.intersection(self.streams))
                    self.assertEqual(sum(row.startswith("open ") for row in self.streams),
                                     sum(row.startswith("close ") for row in self.streams))
                    if case == "subdevice-open":
                        self.assertEqual(self.streams, ["open 9 0 playback", "close playback"])
                    if case == "subdevice-reserved":
                        self.assertIn("params 48000 S16_LE 2", self.streams)
                        self.assertIn("close capture", self.streams)

    def test_layouts(self):
        for target, device, direction, channels in [
            ("stereo", 0, "playback", 2), ("5.1", 0, "playback", 6),
            ("digital", 1, "playback", 2), ("input", 0, "capture", 2),
            ("monitor", 2, "capture", 2),
        ]:
            with self.subTest(target=target):
                out = self.probe(target, "96000", "S32_LE", "--apply")
                self.assertIn(f"{direction} hw:9,{device}", out)
                for item in ("96000 Hz", "S32_LE", f"{channels} channels",
                             "period=128", "buffer=512", "significant bits=24"):
                    self.assertIn(item, out)
                self.assertEqual(self.streams, [
                    f"open 9 {device} {direction}", f"params 96000 S32_LE {channels}",
                    f"close {direction}"])

    def test_duplex(self):
        self.probe("duplex", "48000", "S24_LE", "--apply")
        self.assertEqual(self.streams, [
            "open 9 0 playback", "params 48000 S24_LE 2",
            "open 9 0 capture", "params 48000 S24_LE 2",
            "close capture", "close playback"])

    def test_busy_duplex(self):
        self.probe("duplex", "48000", "S16_LE", "--apply",
                   case="busy", error="EBUSY")
        self.assertEqual(self.streams, [
            "open 9 0 playback", "params 48000 S16_LE 2", "open 9 0 capture",
            "close playback"])

    def test_rejections(self):
        for case, reason in [("reject", "PCM rate"), ("drift", "readback mismatch"),
                             ("replaced", "endpoint changed"), ("plugin", "hardware"),
                             ("allocation", "Cannot allocate memory (-12)"),
                             ("buffer-drift", "buffer readback mismatch"),
                             ("bad-close", "close PCM")]:
            with self.subTest(case=case):
                self.probe("stereo", "48000", "S16_LE", "--apply", case=case, error=reason)
                self.assertEqual(self.streams[-1], "close playback")
                if case in ("reject", "replaced", "plugin"):
                    self.assertEqual(len(self.streams), 2)


if __name__ == "__main__":
    unittest.main()
