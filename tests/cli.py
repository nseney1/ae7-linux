"""Run the real CLI with a temporary sysfs tree and a fake sound device."""
from pathlib import Path
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

BUILD = Path(__file__).resolve().parents[1] / "build"


class Fixture(unittest.TestCase):
    binary = "./ae7"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sound = self.root / "sys/class/sound"
        self.sound.mkdir(parents=True)
        self.hda = self.root / "sys/bus/hdaudio/devices"
        self.hda.mkdir(parents=True)
        self.log = self.root / "operations"

    def card(self, n, pci="1102:0081", codec="0x11020011"):
        card = self.sound / f"card{n}"
        (card / "device").mkdir(parents=True)
        (card / "id").write_text("Creative\n")
        (card / "device/uevent").write_text(
            f"DRIVER=snd_hda_intel\nPCI_ID=1102:0010\nPCI_SUBSYS_ID={pci}\n"
            f"PCI_SLOT_NAME=0000:{n:02x}:00.0\n")
        chip = self.hda / f"hdaudioC{n}D3"
        chip.mkdir()
        (chip / "vendor_id").write_text(codec + "\n")
        (chip / "subsystem_id").write_text("0x11020081\n")
        (chip / "uevent").write_text("DRIVER=snd_hda_codec_ca0132\n")
        return card

    def invoke(self, args, env, answer, reviewed, terminal, umask):
        challenge = answer == "challenge"
        if "--apply" not in args or (not terminal and not challenge):
            return subprocess.run([self.binary, *args], cwd=BUILD, capture_output=True,
                                  text=True, input=answer, timeout=3, env=env, umask=umask)
        # Only the simulated-device process receives a terminal and a response.
        master, slave = pty.openpty()
        try:
            with subprocess.Popen([self.binary, *args], cwd=BUILD, env=env, stdin=subprocess.PIPE if challenge else slave,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, umask=umask) as proc:
                output = b""
                try:
                    if reviewed or challenge:
                        deadline = time.monotonic() + 3
                        while b"to confirm" not in output:
                            ready = select.select([proc.stdout], [], [], max(0, deadline - time.monotonic()))[0]
                            self.assertTrue(ready, "timed out waiting for review")
                            data = os.read(proc.stdout.fileno(), 65536)
                            self.assertTrue(data, "process exited before review")
                            output += data
                            self.assertLess(len(output), 65536)
                        self.assertFalse(any(x.startswith(("rw ", "write ")) for x in self.log.read_text().splitlines()))
                        if reviewed:
                            reviewed()
                    if challenge:
                        prompt = re.search(rb"Type (APPLY [0-9a-f]{16}) to confirm", output)
                        self.assertIsNotNone(prompt, output)
                        proc.stdin.write(prompt[1] + b"\n")
                        proc.stdin.flush()
                    else:
                        os.write(master, answer.encode())
                    out, err = proc.communicate(timeout=3)
                    return subprocess.CompletedProcess(args, proc.returncode, (output + out).decode(), err.decode())
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait(timeout=2)
        finally:
            os.close(slave)
            os.close(master)

    def cli(self, *args, case="", error="", writable=False, pcm=False, expect_pcm=None,
            answer=None, reviewed=None, terminal=True, umask=-1, samples=None):
        self.log.write_text("")
        fixture = BUILD / "sound.so"
        self.assertTrue(fixture.is_file(), "sound device fixture must be built")
        preload = "./sound.so"
        if pcm:
            self.assertTrue((BUILD / "pcm.so").is_file())
            preload = "./pcm.so:./sound.so"
        env = dict(LD_PRELOAD=preload, AE7_ROOT=str(self.root), AE7_LOG=str(self.log),
                   AE7_EXPANDED="0" if args[0] == "status" else "1",
                   AE7_CASE=case, AE7_PCM_LOG=str(self.root / "pcm-log"),
                   ALSA_CONFIG_PATH="/no/system/config")
        if self.binary == "./ae7-receiver-test":
            # This executable is linked directly to both device fixtures.
            del env["LD_PRELOAD"]
        if samples is not None:
            env["AE7_BYTES"] = str(samples)
        if "--apply" in args:
            # Refuse to exercise mutating commands if the loader ignored a fixture.
            check = subprocess.run([self.binary, "status"], cwd=BUILD, env=env,
                                   capture_output=True, timeout=2)
            self.assertNotIn(b"cannot be preloaded", check.stderr)
            self.assertTrue(self.log.read_text().startswith("ro "), check.stderr)
            self.log.write_text("")
        if answer is None:
            answer = "APPLY LEVELS\n" if "--accept-levels" in args else "APPLY\n"
        result = self.invoke(args, env, answer, reviewed, terminal, umask)
        self.diagnostic = result.stderr
        self.operations = self.log.read_text().splitlines()
        if not writable and not expect_pcm:
            self.assertTrue(all(x.startswith("ro ") for x in self.operations), self.operations)
        self.assertEqual([x for x in self.operations if x.startswith("pcm ")], expect_pcm or [])
        self.assertEqual(result.returncode, int(bool(error)), result.stderr or result.stdout)
        if error:
            self.assertIn(error, result.stderr)
        return result.stdout


class Hardware(Fixture):
    def check_kernel_consumers(self, report):
        for checker, key, code, expected in (
                ("input", "Input Source", 0, "AE-7 Input Source = Microphone [Microphone | Line In]"),
                ("wedge", "Wedge Angle Capture Volume", 1, "Wedge Angle 10 outside 20..180")):
            script = BUILD.parent / "kernel" / f"check_{checker}.py"
            row, = [line for line in report.splitlines(keepends=True)
                    if line.startswith(f"MIXER[0,0,0] {key} = ")]
            for text, status in ((report, code), (report.replace(row, ""), 2), (report + row, 2)):
                with self.subTest(checker=checker, status=status):
                    result = subprocess.run([sys.executable, script], input=text, text=True,
                                            capture_output=True, timeout=3)
                    self.assertEqual(result.returncode, status, result.stderr or result.stdout)
                    if status == 2:
                        self.assertIn("expected one", result.stderr)
                    else:
                        self.assertEqual((result.stderr if status else result.stdout).strip(),
                                         expected)

    def test_enum_choice_resolves_the_same_key_after_renumbering(self):
        self.card(12)
        for flags in ((), ("--levels",)):
            with self.subTest(flags=flags):
                expected = self.cli("status", *flags)
                self.assertEqual(self.cli("status", *flags, case="enum-reused"), expected)
                self.assertEqual(self.operations, ["ro 12"])

    def test_inconsistent_enum_metadata_produces_no_snapshot(self):
        self.card(12)
        for case in ("enum-items", "enum-count", "enum-type", "enum-access"):
            with self.subTest(case=case):
                self.assertEqual(self.cli("status", case=case,
                                          error="enum metadata changed for Output Select"), "")
                self.assertEqual(self.operations, ["ro 12"])

    def test_kernel_consumers(self):
        self.card(12)
        report = self.cli("status")
        self.assertNotIn("LEVEL ", report)
        self.check_kernel_consumers(report)

    def test_levels(self):
        self.card(12)
        raw = self.cli("status")
        report = self.cli("status", "--levels")
        self.assertEqual(report.partition("LEVEL ")[0], raw)
        self.assertIn("LEVEL MIXER[0,0,0] Master Playback Volume channel=0 raw=20 "
                      "dB=unknown (no readable scale)", report)
        self.assertIn("Wedge Angle Capture Volume channel=0 raw=10 dB=unknown (outside range)",
                      report)
        self.check_kernel_consumers(report)

    def test_invalid_switches_remain_raw_diagnostics(self):
        self.card(12)
        for flags in ((), ("--levels",)):
            out = self.cli("status", *flags, case="invalid-switch")
            self.assertIn("Master Playback Switch = on,-1  BOOLEAN count=2 rw outside advertised range", out)
            self.assertIn("Enable OutFX Playback Switch = 2  BOOLEAN count=1 rw outside advertised range", out)
            self.assertEqual(self.operations, ["ro 12"])

    def test_driver_scales(self):
        self.card(8)
        plain = self.cli("status", case="levels")
        self.assertEqual(self.operations, ["ro 8"])
        out = self.cli("status", "--levels", case="levels")
        self.assertEqual(out.partition("LEVEL ")[0], plain)
        for row in ("Master Playback Volume channel=0 raw=99 dB=0.00 range=-99.00..0.00",
                    "Master Playback Volume channel=1 raw=85 dB=-14.00 range=-99.00..0.00",
                    "Front Playback Volume channel=0 raw=99 dB=+9.00 range=-90.00..+9.00",
                    "Front Playback Volume channel=1 raw=90 dB=0.00 range=-90.00..+9.00",
                    "Center Playback Volume channel=0 raw=0 dB=mute range=mute..+9.00",
                    "Surround Playback Volume channel=0 raw=40 dB=-0.05",
                    "LFE Playback Volume channel=0 raw=40 dB=unknown (unsupported scale)"):
            self.assertIn("LEVEL MIXER[0,0,0] " + row, out)
        self.check_kernel_consumers(out)

    def test_levels_watch_and_failures(self):
        self.card(8)
        self.assertIn("watch timeout", self.cli("status", "--levels", "--watch", "1"))
        for case, mask in (("event", 1), ("topology", 4)):
            report = self.cli("status", "--levels", "--watch", "60000", case=case)
            self.assertIn("initial snapshot", report)
            self.assertEqual(report.count("event Output Select"), 1)
            self.assertTrue(report.endswith(f"event Output Select mask={mask}\n"))
        for case, error in [("disconnect", "disconnected"), ("denied", "Permission denied"),
                            ("swapped", "identity changed"), ("ctl-busy", "Device or resource busy"),
                            ("tlv-error", "Master Playback Volume: Input/output error (-5)"),
                            ("tlv-gone", "Master Playback Volume: No such device (-19)"),
                            ("tlv-drift", "level metadata changed"),
                            ("tlv-invalid", "invalid dB range")]:
            with self.subTest(case=case):
                self.cli("status", "--levels", "--watch", "1", case=case, error=error)
        self.assertIn("dB=unknown (outside range)",
                      self.cli("status", "--levels", case="tlv-outlier"))
        self.assertIn("raw=120 dB=unknown (outside range)",
                      self.cli("status", "--levels", case="tlv-outlier"))
        self.assertIn("locked", self.cli("status", "--levels", case="tlv-locked"))

    def test_levels_arguments(self):
        self.cli("status", "--levels", error="no AE-7 found")
        for args in (("--levels", "--levels"), ("--watch", "1", "--watch", "2"),
                     ("--levels", "--watch"), ("--levels", "--apply-later")):
            self.cli("status", *args, error="usage")
            self.assertEqual(self.operations, [])
        for value in ("0", "60001", "-1", "a"):
            self.cli("status", "--levels", "--watch", value, error="watch requires 1..60000 ms")
            self.assertEqual(self.operations, [])

    def test_help(self):
        out = self.cli("--help")
        for command in ("ae7 status", "ae7 route", "ae7 pcm probe", "ae7 pcm test", "--apply"):
            self.assertIn(command, out)
        self.assertIn("File playback, recording, digital playback tests and optical bursts require a terminal", out)
        self.assertIn("Only --expect accepts a piped confirmation", out)
        self.assertEqual(self.operations, [])

    def test_version_without_card(self):
        changes = (BUILD.parent / "packaging/debian/changelog").read_text()
        expected = changes.splitlines()[0].split()[1].strip("()")
        self.assertEqual(self.cli("--version"), f"ae7-linux {expected}\n")
        self.assertEqual(self.operations, [])
        self.cli("--version", "status", error="usage")
        self.assertEqual(self.operations, [])

    def test_invalid_pci_address(self):
        path = self.card(9) / "device/uevent"
        path.write_text(path.read_text().replace("00.0", "20.8"))
        self.cli("status", error="invalid PCI_SLOT_NAME")
        self.assertEqual(self.operations, [])

    def test_duplicate_codec(self):
        self.card(5)
        shutil.copytree(self.hda / "hdaudioC5D3", self.hda / "hdaudioC5D0")
        self.cli("status", error="ambiguous AE-7 codec")
        self.assertEqual(self.operations, [])

    def test_wrong_driver(self):
        path = self.card(8) / "device/uevent"
        path.write_text(path.read_text().replace("snd_hda_intel", "unrelated"))
        self.cli("status", error="unexpected PCI driver")
        self.assertEqual(self.operations, [])

    def test_no_card(self):
        self.cli("status", error="no AE-7 found")
        self.assertEqual(self.operations, [])

    def test_wrong_subsystem(self):
        self.card(5, pci="1102:0080")
        self.cli("status", error="no AE-7 found")
        self.assertEqual(self.operations, [])

    def test_wrong_card_codec(self):
        self.card(5, codec="0x11020010")
        self.card(12, pci="1102:0080")
        self.cli("status", error="codec mismatch")
        self.assertEqual(self.operations, [])

    def test_malformed(self):
        self.card(3, pci="1102:0081x")
        self.cli("status", error="invalid PCI_SUBSYS_ID")
        self.assertEqual(self.operations, [])

    def test_absent_metadata(self):
        (self.card(3) / "id").unlink()
        self.cli("status", error="card3/id")
        self.assertEqual(self.operations, [])

    def test_ambiguous(self):
        self.card(7)
        self.card(9)
        self.cli("status", error="ambiguous AE-7")
        self.assertEqual(self.operations, [])

    def test_inventory(self):
        self.card(1, pci="1102:0080")
        self.card(12)
        out = self.cli("status")
        self.assertEqual(self.operations, ["ro 12"])
        for item in ["hw:12", "1102:0010", "1102:0081", "0x11020011",
                     "DSP state unknown", "Output Select = Speakers", "Headphone",
                     "Master Playback Volume = 20,21", "range=0..100",
                     "IEC958 Playback Default = 02:8a:00:01",
                     "Headphone Jack = off", "playback hw:12,0 CA0132 Analog",
                     "capture hw:12,0 CA0132 Analog", "playback hw:12,1 CA0132 Digital",
                     "capture hw:12,2 CA0132 What U Hear available=0/1"]:
            self.assertIn(item, out)

    def test_endpoint_identity_and_raw_subdevice_counts(self):
        self.card(7)
        for change in ("card", "device", "subdevice", "direction"):
            with self.subTest(change=change):
                self.cli("status", "--levels", case="ep-wrong-" + change,
                         error="PCM inventory identity mismatch")
                self.assertEqual(self.operations, ["ro 7"])
        for case, counts in (("ep-multiple", "1/2"), ("ep-absent", "0/0"), ("ep-overcount", "2/1")):
            with self.subTest(case=case):
                self.assertIn("capture hw:7,0 CA0132 Analog available=" + counts,
                              self.cli("status", case=case))

    def test_inconsistent_driver_range(self):
        self.card(7)
        out = self.cli("status")
        self.assertIn("Wedge Angle Capture Volume = 10", out)
        self.assertIn("outside advertised range", out)

    def test_errors(self):
        self.card(8)
        for case, message in [("denied", "Permission denied"), ("swapped", "identity changed"),
                              ("invalid", "invalid enum"), ("read-error", "Input/output error")]:
            with self.subTest(case=case):
                self.cli("status", case=case, error=message)

    def test_watch(self):
        self.card(5)
        self.assertIn("watch timeout", self.cli("status", "--watch", "30"))
        self.assertIn("event Output Select", self.cli("status", "--watch", "30", case="event"))
        self.cli("status", "--watch", "30", case="disconnect", error="disconnected")

    def test_invalid_timeout(self):
        for value in ("-1", "0", "60001", "5s", "999999999999999999999"):
            self.cli("status", "--watch", value, error="watch requires 1..60000 ms")
            self.assertEqual(self.operations, [])


if __name__ == "__main__":
    unittest.main()
