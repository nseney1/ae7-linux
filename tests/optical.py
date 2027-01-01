"""Only digital stereo and an independently framed, finite AC-3 carrier."""
import os
import unittest

from cli import Fixture
from optical_vectors import HIGH_RATE, STEREO, SURROUND


class Optical(Fixture):
    def setUp(self):
        super().setUp()
        self.card(9)
        self.source = self.root / "silence.spdif"
        self.log_pcm = self.root / "pcm-log"

    def inspect(self, data, *args, layout="stereo", case="burst", **options):
        self.log_pcm.write_text("")
        if data is not None:
            self.source.write_bytes(data)
        report = self.cli("pcm", "optical", "ac3", layout, str(self.source), *args,
                          case=case, pcm=True, **options)
        self.assertEqual(self.log_pcm.read_text(), "")
        self.assertEqual(self.operations, ["ro 9"])
        return report

    def test_public_preview(self):
        for layout, vector, rate in (("stereo", STEREO, 192), ("5.1", SURROUND, 448),
                                     ("stereo", HIGH_RATE, 384)):
            with self.subTest(layout=layout, bitrate=rate):
                out = self.inspect(vector * 3, layout=layout)
                for expected in ("Preview (no PCM open)", "IEC 61937", "hw:9,1 CA0132 Digital",
                                 "48000 Hz S16_LE", f"AC-3 {layout} {rate} kbit/s",
                                 "bursts=3 carrier frames=4608", "decoder unconfirmed",
                                 "IEC958 Playback Default: 00:12:", " -> 02:12:",
                                 "IEC958 Playback Switch: off -> on", "restore"):
                    self.assertIn(expected, out)
                self.assertNotIn("peak", out)
                self.assertNotIn("tone", out)

    def test_no_decoder_can_be_enabled_by_arguments(self):
        self.inspect(STEREO, "--apply", error="receiver confirmation required")
        self.inspect(STEREO, "--receiver", "ac3", "--apply", answer="APPLY AC3\n",
                     error="decoder unconfirmed")
        for args in (("--receiver", "pcm"), ("--receiver", "ac3", "--receiver", "ac3"),
                     ("--rate", "48000"), ("--format", "S16_LE"), ("--period", "17")):
            self.inspect(STEREO, *args, "--apply", error="usage")
        review = self.root / "review"
        self.inspect(STEREO, "--save-review", str(review), error="terminal confirmation")
        self.assertFalse(review.exists())
        for layout in ("7.1", "auto", "surround"):
            self.inspect(STEREO, "--apply", layout=layout, error="usage")
        for codec in ("dts", "encode", "mirror", "eac3"):
            self.cli("pcm", "optical", codec, "stereo", str(self.source), "--apply", error="usage")

    def test_incomplete_unsupported_and_changing_stream(self):
        for data, reason in (
                (b"", "whole 6144-byte bursts"), (STEREO[:-1], "whole 6144-byte bursts"),
                (STEREO + b"\\0", "whole 6144-byte bursts"),
                (STEREO * 313, "exceeds 312 bursts"),
                (STEREO + SURROUND, "AC-3 channel layout mismatch"),
                (STEREO + HIGH_RATE, "AC-3 bitrate changed"),
                (SURROUND, "AC-3 channel layout mismatch"),
                (STEREO + bytes(6144) + STEREO, "IEC 61937 preamble"),
                (STEREO + bytes.fromhex("72f81f4e0300200000000000") * 512 + STEREO,
                 "pause bursts unsupported")):
            with self.subTest(reason=reason, size=len(data)):
                self.inspect(data, "--receiver", "ac3", "--apply", error=reason)
        self.assertIn("bursts=312", self.inspect(STEREO * 312))

    def test_burst_integrity(self):
        # Offsets in the 16-bit little-endian IEC carrier, not raw AC-3.
        for offset, delta, reason in (
                (0, 1, "IEC 61937 preamble"), (3, 1, "IEC 61937 preamble"),
                (4, 4, "unsupported IEC 61937 type"), (4, 128, "unsupported IEC 61937 type"),
                (5, 1, "unsupported IEC 61937 type"), (6, 1, "AC-3 payload length"),
                (7, 1, "AC-3 payload length"), (8, 1, "AC-3 sync"),
                (12, 8, "unsupported AC-3 service"), (12, 1, "unsupported AC-3 service"),
                (13, 64, "AC-3 requires 48000 Hz"), (13, 32, "AC-3 frame size"),
                (15, 4, "AC-3 channel layout mismatch"), (11, 16, "AC-3 CRC1"),
                (8 + 479, 1, "AC-3 CRC1"), (8 + 480, 1, "AC-3 CRC2"),
                (8 + 767, 1, "AC-3 CRC2"), (8 + 768, 1, "nonzero burst padding"),
                (6143, 1, "nonzero burst padding")):
            with self.subTest(offset=offset, reason=reason):
                bad = bytearray(STEREO)
                bad[offset] ^= delta
                self.inspect(STEREO + bad, "--receiver", "ac3", "--apply", error=reason)
        bad = bytearray(SURROUND)
        bad[15] ^= 1
        self.inspect(bad, layout="5.1", error="AC-3 channel layout mismatch")

    def test_missing_and_aliased_input(self):
        self.inspect(None, error="cannot read optical source")
        other = self.root / "other"
        other.write_bytes(STEREO)
        self.source.symlink_to(other)
        self.inspect(None, error="expected regular optical source")
        self.source.unlink()
        os.mkfifo(self.source)
        self.inspect(None, error="expected regular optical source")

    def test_wrong_output_switch_or_status_mask(self):
        for case, reason in (("burst-on", "start with IEC958 playback off"),
                             ("burst-mask", "non-audio bit unavailable"),
                             ("burst-non-audio", "non-audio mode"),
                             ("burst-mirror", "mirroring active"),
                             ("burst-locked", "unavailable control"),
                             ("burst-frequency", "IEC958 frequency conflict")):
            with self.subTest(case=case):
                self.inspect(STEREO, "--receiver", "ac3", "--apply", case=case, error=reason)

    def test_encoded_data_cannot_enter_pcm_material(self):
        self.source.write_bytes(STEREO)
        self.log_pcm.write_text("")
        for args in (("play",), ("reference", "direct", "manual", "--material"),
                     ("compare", "direct", "music", "none", "dry", "--material")):
            self.cli("pcm", *args, str(self.source), "48000", "S16_LE", "1536",
                     "--apply", pcm=True, error="IEC 61937 data is not PCM material")
            self.assertEqual(self.log_pcm.read_text(), "")


class CarrierTransfer(Fixture):
    binary = "./ae7-receiver-test"
    set_mode = "write IEC958 Playback Default=02:12"
    reset_mode = "write IEC958 Playback Default=00:12"
    enable = "write IEC958 Playback Switch=1"
    disable = "write IEC958 Playback Switch=0"

    def setUp(self):
        super().setUp()
        self.card(9)
        self.source = self.root / "in.spdif"
        self.recorded = self.root / "transport"
        self.log_pcm = self.root / "pcm-log"

    def transfer(self, case, *, layout="stereo", answer="APPLY AC3\n", error="",
                 reviewed=None, sizes=()):
        self.data = (STEREO if layout == "stereo" else SURROUND) * 3
        self.source.write_bytes(self.data)
        self.log_pcm.write_text("")
        self.recorded.unlink(missing_ok=True)
        report = self.cli("pcm", "optical", "ac3", layout, str(self.source), "--receiver", "ac3",
                          *sizes, "--apply", pcm=True, samples=self.recorded, case=case,
                          writable=True, answer=answer, error=error, reviewed=reviewed)
        self.streams = self.log_pcm.read_text().splitlines()
        self.writes = [entry for entry in self.operations if entry.startswith("write ")]
        return report

    def test_exact_split_and_whole_bursts(self):
        for case, layout, timing in (
                ("burst-whole", "stereo", ("--period", "384", "--buffer", "1536")),
                ("burst", "stereo", ("--period", "43", "--buffer", "129")),
                ("burst-51", "5.1", ())):
            with self.subTest(case=case):
                report = self.transfer(case, layout=layout, sizes=timing)
                self.assertIn("carrier frames=4608", report)
                self.assertIn("restored", report)
                self.assertNotIn("peak", report)
                self.assertNotIn("playback frames=", report)
                self.assertEqual(self.recorded.read_bytes(), self.data)
                self.assertEqual(self.streams[:4], ["open 9 1 playback", "params 48000 S16_LE 2",
                                                   "prepare non-audio", "write"])
                self.assertEqual(self.streams[-1], "close playback")
                self.assertEqual(self.writes, [self.set_mode, self.enable, self.disable, self.reset_mode])
                if case == "burst-whole":
                    self.assertIn("carrier frames=4608 calls=3", self.streams)

    def test_receiver_source_and_confirmation(self):
        for case, answer, reason in (
                ("burst-no-receiver", "APPLY AC3\n", "decoder unconfirmed"),
                ("burst-51", "APPLY AC3\n", "decoder mode mismatch"),
                ("burst", "APPLY PCM\n", "canceled"), ("burst", "APPLY\n", "canceled")):
            with self.subTest(case=case, answer=answer):
                self.transfer(case, answer=answer, error=reason)
                self.assertEqual(self.streams, [])
                self.assertEqual(self.operations, ["ro 9"])
        self.transfer("burst", error="stale optical source",
                      reviewed=lambda: self.source.write_bytes(HIGH_RATE * 3))
        self.assertEqual(self.streams, [])
        self.assertFalse(self.writes)

    def test_prepare_and_cache_failures(self):
        for case, reason, writes in (
                ("burst-config", "apply PCM parameters", []),
                ("burst-swap", "unexpected PCM channel map", []),
                ("burst-unlock", "decoder lock lost", []),
                ("burst-prepare", "prepare non-audio", [self.set_mode, self.reset_mode]),
                ("burst-cache", "write IEC958 Playback Default", [self.set_mode, self.reset_mode])):
            with self.subTest(case=case):
                self.transfer(case, error=reason)
                self.assertFalse(self.recorded.exists())
                self.assertEqual(self.streams[-1], "close playback")
                self.assertEqual(self.writes, writes)

    def test_stop_before_the_next_fragment(self):
        for case, reason in (("burst-xrun", "XRUN"), ("burst-lost", "decoder lock lost"),
                             ("burst-cancel", "canceled"), ("burst-drift", "IEC958 status lost")):
            with self.subTest(case=case):
                self.transfer(case, error=reason)
                self.assertEqual(self.recorded.read_bytes(), self.data[:37 * 4])
                self.assertIn("playback=37", self.diagnostic)
                self.assertTrue(self.streams[-2].startswith("drop playback"))
                self.assertEqual(self.streams[-1], "close playback")
                expected = [self.set_mode, self.enable, self.disable]
                if case == "burst-drift":
                    self.assertIn("partial restoration", self.diagnostic)
                else:
                    expected.append(self.reset_mode)
                self.assertEqual(self.writes, expected)

    def test_restore_failure_remains_visible(self):
        self.transfer("burst-restore", error="partial restoration")
        self.assertIn("write IEC958 Playback Default", self.diagnostic)
        self.assertEqual(self.writes, [self.set_mode, self.enable, self.disable, self.reset_mode])
        self.assertEqual(self.streams[-1], "close playback")


if __name__ == "__main__":
    unittest.main()
