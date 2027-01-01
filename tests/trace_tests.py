"""Exercise the public offline verifier. Never invoke a sound device."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


VERIFY = Path(__file__).with_name("isolation.py")
GOOD = """\
42 execve("./build/ae7", ["./build/ae7", "status", "--watch", "100"], 0x1 /* 6 vars */) = 0
42 openat(AT_FDCWD, "/lib/x86_64-linux-gnu/libasound.so.2", O_RDONLY|O_CLOEXEC) = 3
42 openat(AT_FDCWD, "/dev/snd/controlC12", O_RDONLY|O_NONBLOCK|O_CLOEXEC) = 3
42 ioctl(3, SNDRV_CTL_IOCTL_CARD_INFO, 0x1) = 0
42 ioctl(3, SNDRV_CTL_IOCTL_SUBSCRIBE_EVENTS, 0x1) = 0
42 ioctl(3, SNDRV_CTL_IOCTL_PCM_INFO, 0x1) = -1 ENOENT (No such file or directory)
42 ioctl(3, SNDRV_CTL_IOCTL_PCM_INFO, 0x1) = 0
42 ioctl(3, SNDRV_CTL_IOCTL_ELEM_READ, 0x1) = 0
42 close(3) = 0
"""
LEVELS = GOOD.replace('"status",', '"status", "--levels",').replace(
    "42 close", "42 ioctl(3, SNDRV_CTL_IOCTL_TLV_READ, 0x1) = 0\n42 close")


class Trace(unittest.TestCase):
    def test_transfer_harness_requires_isolation(self):
        if Path("/sys/class/sound").exists() or Path("/dev/snd").exists():
            result = subprocess.run([sys.executable, VERIFY.with_name("isolated_transfers.py")],
                                    capture_output=True, text=True, timeout=3)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("requires isolated /dev and /sys", result.stderr)

    def test_help(self):
        result = subprocess.run([sys.executable, VERIFY, "--help"],
                                capture_output=True, text=True, timeout=3)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("%network", result.stdout)

    def verify(self, data, error="", card="12", levels=False, preview=None, desktop=False, snapshots=None):
        with tempfile.TemporaryDirectory() as directory:
            trace = Path(directory) / "trace"
            if data is not None:
                trace.write_text(data)
            args = [sys.executable, VERIFY, "--trace", trace, "--card", card]
            if snapshots:
                files = [Path(directory) / name for name in ("before", "after")]
                for file, text in zip(files, snapshots, strict=True):
                    file.write_text(text)
                args.extend(["--snapshots", *files])
            if desktop:
                args.append("--desktop")
            if preview:
                args.extend(["--preview", preview])
            if levels:
                args.append("--levels")
            result = subprocess.run(args, capture_output=True, text=True, timeout=3)
        self.assertEqual(result.returncode, int(bool(error)), result.stderr or result.stdout)
        if error:
            self.assertIn(error, result.stderr)
        return result.stdout

    def test_read_only(self):
        self.assertIn("hw:12", self.verify(GOOD))
        self.verify(GOOD, "unexpected open", card="1")
        self.verify(GOOD.replace("O_RDONLY|O_NONBLOCK", "O_RDWR"), "read-only")
        self.verify(GOOD.replace("O_RDONLY|O_NONBLOCK", "O_WRONLY"), "read-only")

    def test_snapshot_drift_is_reported_and_remains_a_failure(self):
        before = ("Sound Blaster AE-7 (SB1800)  hw:12 [Creative]\n"
                  "playback hw:12,0 CA0132 Analog available=1/1\n"
                  "MIXER[0,0,0] Input Source = Microphone\n")
        self.assertIn("passed", self.verify(GOOD, snapshots=(before, before)))
        after = before.replace("available=1", "available=0").replace("Microphone", "Line In")
        self.verify(GOOD, "-playback hw:12,0 CA0132 Analog available=1/1", snapshots=(before, after))
        self.verify(GOOD, "+MIXER[0,0,0] Input Source = Line In", snapshots=(before, after))
        self.verify(GOOD, "snapshot card mismatch", snapshots=(before, before.replace("hw:12", "hw:3")))
        self.verify(GOOD, "snapshot card mismatch", snapshots=("", ""))

    def test_desktop_cannot_relax_native_trace(self):
        tty = "42 ioctl(0, TCGETS, 0x1) = -1 ENOTTY (Inappropriate ioctl for device)"
        args = '"status", "--watch", "100"'
        data = GOOD.replace("/ae7", "/ae7-desktop").replace(args, '"--compare"')
        data = data.replace("42 ioctl(3, SNDRV_CTL_IOCTL_SUBSCRIBE_EVENTS, 0x1) = 0", tty)
        self.assertIn("--compare hw:12 passed", self.verify(data, desktop=True))
        for before, after, error in [
                ("/ae7-desktop", "/ae7", "missing"),
                ('"--compare"', '"--compare", "--apply"', "missing"),
                (tty, tty.replace("ioctl(0", "ioctl(3"), "unexpected"),
                (tty, "42 socket(AF_UNIX, SOCK_STREAM, 0) = -1 EACCES", "unexpected"),
                (tty, "42 ioctl(3, SNDRV_CTL_IOCTL_TLV_READ, 0x1) = 0", "unexpected"),
                (tty, "42 ioctl(3, SNDRV_CTL_IOCTL_ELEM_LOCK, 0x1) = 0", "unexpected")]:
            self.verify(data.replace(before, after), error, desktop=True)
        self.verify(GOOD.replace("/ae7", "/ae7-desktop"), "missing")
        self.verify(GOOD + tty + "\n", "unexpected")

    def test_levels_invocation(self):
        self.assertIn("1 TLV read", self.verify(LEVELS, levels=True))
        self.verify(LEVELS, "missing status")
        self.verify(GOOD, "missing status", levels=True)
        self.verify(LEVELS.replace('"--levels", ', ''), "unexpected ioctl")
        for altered in ('"--apply", ', '"--levels", "--levels", ', ''):
            self.verify(LEVELS.replace('"--levels", ', altered), "missing status", levels=True)
        self.verify(LEVELS.replace("TLV_READ, 0x1) = 0", "TLV_READ, 0x1) = -1 ENXIO"),
                    "missing successful TLV_READ", levels=True)

    def test_levels_rejects_forbidden_attempts(self):
        for line in ("ioctl(3, SNDRV_CTL_IOCTL_TLV_WRITE, 0x1)",
                     "ioctl(3, SNDRV_CTL_IOCTL_TLV_COMMAND, 0x1)",
                     "ioctl(5, SNDRV_CTL_IOCTL_TLV_READ, 0x1)",
                     "ioctl(3, SNDRV_CTL_IOCTL_ELEM_LOCK, 0x1)",
                     "ioctl(3, SNDRV_CTL_IOCTL_ELEM_WRITE, 0x1)",
                     "clone(child_stack=NULL, flags=SIGCHLD)",
                     "socket(AF_UNIX, SOCK_STREAM, 0)"):
            for rc in ("0", "-1 EACCES (Permission denied)"):
                with self.subTest(call=line, result=rc):
                    self.verify(LEVELS.replace("42 close", f"42 {line} = {rc}\n42 close"),
                                "unexpected", levels=True)
        for line in ("43 ioctl(3, SNDRV_CTL_IOCTL_TLV_READ, 0x1) = 0",
                     "42 ioctl(3, SNDRV_CTL_IOCTL_TLV_READ, 0x1) = 0 garbage",
                     "42 close(3) = 0\n42 ioctl(3, SNDRV_CTL_IOCTL_TLV_READ, 0x1) = 0"):
            self.verify(LEVELS + line + "\n", "unexpected", levels=True)

    def test_failed_attempts_count(self):
        for call in (
            'openat(AT_FDCWD, "/dev/snd/controlC2", O_RDONLY)',
            'openat(AT_FDCWD, "/dev/snd/pcmC12D0p", O_RDONLY)',
            'openat(AT_FDCWD, "/dev/snd/pcmC12D0c", O_RDONLY)',
            'openat(AT_FDCWD, "/usr/share/alsa/alsa.conf", O_RDONLY)',
            'openat(AT_FDCWD, "/sys/class/sound/../../../etc/asound.conf", O_RDONLY)',
            'openat(AT_FDCWD, "/lib/libpipewire-0.3.so.0", O_RDONLY)',
            'openat(AT_FDCWD, "/lib/libpulse.so.0", O_RDONLY)',
            'openat(AT_FDCWD, "/lib/libwireplumber-0.5.so.0", O_RDONLY)',
            'openat2(5, "pcmC12D0p", {flags=O_RDONLY}, 24)',
            'ioctl(3, SNDRV_CTL_IOCTL_ELEM_WRITE, 0x1)',
            'ioctl(3, SNDRV_CTL_IOCTL_ELEM_LOCK, 0x1)',
            'ioctl(3, SNDRV_CTL_IOCTL_ELEM_UNLOCK, 0x1)',
            'socket(AF_UNIX, SOCK_STREAM, 0)',
            'connect(3, {sa_family=AF_UNIX}, 10)',
            'execve("/bin/sh", ["sh"], 0x1)',
        ):
            with self.subTest(call=call):
                self.verify(GOOD + f"42 {call} = -1 EACCES (Permission denied)\n",
                            "unexpected")

    def test_consistent_return_and_closure(self):
        for invalid in ("0 EIO", "0 ENXIO (Missing)", "0x0", "-1", "3"):
            self.verify(LEVELS.replace("TLV_READ, 0x1) = 0", f"TLV_READ, 0x1) = {invalid}"),
                        "unexpected", levels=True)
        self.verify(GOOD.replace("42 close(3) = 0\n", ""), "unclosed control")
        self.verify(GOOD.replace("42 close", '42 openat(AT_FDCWD, "/etc/ld.so.cache", O_RDONLY) = 3\n42 close'),
                    "unexpected")

    def test_safe_previews(self):
        for name, arguments in (("route", '"route", "headphones"'),
                                ("digital-pcm", '"pcm", "test", "digital", "--receiver", "pcm"'),
                                ("probe", '"pcm", "probe", "duplex", "48000", "S16_LE"'),
                                ("duplex", '"pcm", "test", "duplex"'),
                                ("speaker", '"pcm", "speaker", "5.1", "RL"'),
                                ("record", '"pcm", "record", "mic", "take.raw", "48000", "S16_LE", "173"'),
                                ("meter", '"pcm", "meter", "mic", "48000", "S16_LE", "173"'),
                                ("compare", '"pcm", "compare", "sb1521-3.5", "music", "none", "band", "4", "22"'),
                                ("headphones", '"pcm", "test", "headphones"')):
            data = GOOD if name == "probe" else LEVELS
            data = data.replace('"status", "--levels", "--watch", "100"', arguments)
            data = data.replace('"status", "--watch", "100"', arguments)
            data = data.replace("42 ioctl(3, SNDRV_CTL_IOCTL_SUBSCRIBE_EVENTS, 0x1) = 0\n", "")
            if name == "probe":
                data = data.replace("42 ioctl(3, SNDRV_CTL_IOCTL_ELEM_READ, 0x1) = 0\n", "")
            self.assertIn("passed", self.verify(data, preview=name))
            self.verify(data.replace(arguments, arguments + ', "--apply"'), "missing", preview=name)
            for call in ('ioctl(3, SNDRV_CTL_IOCTL_ELEM_LOCK, 0x1)',
                         'ioctl(3, SNDRV_CTL_IOCTL_ELEM_WRITE, 0x1)',
                         'openat(AT_FDCWD, "/dev/snd/pcmC12D0p", O_RDONLY)',
                         'socket(AF_UNIX, SOCK_STREAM, 0)'):
                self.verify(data.replace("42 close", f"42 {call} = -1 EACCES\n42 close"),
                            "unexpected", preview=name)

    def test_file_previews_require_their_own_closed_source(self):
        for name, args, path in (
                ("listening", '"profile", "load-listening", "listening.json", "--restore"', "listening.json"),
                ("eq", '"profile", "load-eq", "example.json"', "example.json"),
                ("play", '"pcm", "play", "silence.raw", "48000", "S16_LE", "1"', "silence.raw")):
            with self.subTest(preview=name):
                trace = GOOD.replace('"status", "--watch", "100"', args)
                source = (f'42 openat(AT_FDCWD, "{path}", O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC) = 4\n'
                          '42 close(4) = 0')
                trace = trace.replace("42 ioctl(3, SNDRV_CTL_IOCTL_SUBSCRIBE_EVENTS, 0x1) = 0", source)
                self.assertIn("passed", self.verify(trace, preview=name))
                for before, after, error in (
                        (args, args + ', "--apply"', "missing"),
                        (source + "\n", "", "unique read-only source"),
                        (source, source + "\n" + source, "unique read-only source"),
                        ("42 close(4) = 0\n", "", "unclosed source"),
                        ("O_NOFOLLOW|", "", "unexpected preview source"),
                        (f'"{path}", O_RDONLY', '"other.json", O_RDONLY', "read-only"),
                        ("O_RDONLY|O_NONBLOCK|O_NOFOLLOW", "O_RDWR|O_NONBLOCK", "unexpected preview source")):
                    self.verify(trace.replace(before, after), error, preview=name)

    def test_encoded_preview_needs_one_closed_source(self):
        args = '"pcm", "optical", "ac3", "stereo", "silence.spdif"'
        trace = GOOD.replace('"status", "--watch", "100"', args)
        source = ('42 openat(AT_FDCWD, "silence.spdif", O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC) = 4\n'
                  '42 close(4) = 0')
        trace = trace.replace("42 ioctl(3, SNDRV_CTL_IOCTL_SUBSCRIBE_EVENTS, 0x1) = 0", source)
        self.assertIn("passed", self.verify(trace, preview="optical"))
        for before, after, error in (
                (args, args + ', "--apply"', "missing"),
                (source + "\n", "", "unique read-only source"),
                (source, source + "\n" + source, "unique read-only source"),
                ("42 close(4) = 0\n", "", "unclosed source"),
                ("O_NOFOLLOW|", "", "unexpected preview source"),
                ('"silence.spdif", O_RDONLY|O_NONBLOCK|O_NOFOLLOW',
                 '"/dev/snd/pcmC12D1p", O_RDONLY|O_NONBLOCK', "unexpected open"),
                ("42 close(4)", "42 ioctl(4, SNDRV_CTL_IOCTL_ELEM_READ, 0x1)", "unexpected")):
            self.verify(trace.replace(before, after), error, preview="optical")

    def test_incomplete_evidence(self):
        self.verify(None, "No such file")
        self.verify("", "missing status")
        self.verify(GOOD.replace('"status"', '"route"'), "missing status")
        self.verify(GOOD.replace("ioctl(3,", "ioctl(4,"), "unexpected ioctl")
        self.verify(GOOD + "42 close(3) = 0\n42 ioctl(3, SNDRV_CTL_IOCTL_ELEM_READ, 0x1) = 0\n",
                    "unexpected ioctl")
        self.verify(GOOD.replace("ELEM_READ, 0x1) = 0", "ELEM_READ, 0x1) = -1 EIO"),
                    "missing successful")
        self.verify(GOOD.replace("PCM_INFO, 0x1) = 0", "PCM_INFO, 0x1) = -1 ENOENT"),
                    "missing successful")
        self.verify(GOOD + "42 malformed\n", "unexpected")


if __name__ == "__main__":
    unittest.main()
