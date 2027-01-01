"""Q10 synthetic-only file boundary and final rounding. No live request."""
import cmath
import fcntl
from fractions import Fraction
import math
import os
from pathlib import Path
import pty
import re
from random import Random
import select
import signal
import statistics
import struct
import subprocess
import tempfile
import termios
import unittest

from quality_build import ROOT, build
from render import plan


def bands(errors, roots):
    """Rectangular DFT. Each band has 64 equivalent two-sided bins.

    Split shared edge bins equally and count DC and Nyquist only once.
    The arithmetic mean of the four bands must give the time-domain MSE.
    """
    n = len(errors)
    power = [abs(sum(x*roots[k*j % n] for j, x in enumerate(errors)))**2/n
             for k in range(n//2+1)]
    return [(power[i] + 2*math.fsum(power[i+1:i+32]) + power[i+32])/64
            for i in range(0, n//2, 32)]


def terminal():
    os.setsid()
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)


class Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.binary = build(Path(tmp.name), "export")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "private-marker"
        self.folder.mkdir(mode=0o700)
        self.dest = self.folder / "take.raw"
        self.raw = struct.pack("<iiii", -2**31, 2**31-1, 1, -1)
        self.command = "export-fixture"
        self.summary = b"synthetic S32_LE 48000 stereo 2 frames dry"
        self.plan_path = self.root / "private-plan"
        (self.root / "source").write_bytes(self.raw)

    def prepare(self, rate, fmt, frames, nodes=()):
        self.command = "save-plan"
        bits = {"S16_LE": 16, "S24_IN32_LE": 24, "S32_LE": 32}[fmt]
        pack = struct.Struct("<hh" if bits == 16 else "<ii").pack
        half = 1 << (bits-1)
        self.raw = pack(-half, half-1) + pack(1, -1)*(frames-1)
        (self.root / "source").write_bytes(self.raw)
        self.plan_path.write_text(plan(rate_hz=rate, format=fmt, frames=frames,
                                       destination="private-fixture", nodes=nodes))
        self.summary = f"synthetic {fmt} {rate} FL FR {frames} frames dry {len(self.raw)} bytes".encode()

    def invoke(self, *args):
        return subprocess.run([self.binary, *(args or (self.command,))], cwd=self.root, env={},
                              capture_output=True, stdin=subprocess.DEVNULL, timeout=5)

    def test_private_plan(self):
        for fmt in ("S16_LE", "S24_IN32_LE", "S32_LE"):
            for rate, frames in ((44100, 1), (48000, 4096), (88200, 4097), (96000, 960000)):
                with self.subTest(fmt=fmt, frames=frames):
                    nodes = [dict(id="bypass", input="source")] if frames % 2 else []
                    self.prepare(rate, fmt, frames, nodes)
                    original = self.plan_path.read_bytes()
                    preview = self.invoke("preview-plan")
                    self.assertEqual((preview.returncode, preview.stdout, preview.stderr),
                                     (0, self.summary+b"\n", b""))
                    self.assertEqual(list(self.folder.iterdir()), [])
                    self.assertEqual(self.invoke().stderr, b"not created: terminal required\n")
                    self.trial()
                    self.assertEqual(self.dest.read_bytes(), self.raw)
                    self.assertEqual(self.plan_path.read_bytes(), original)
                    self.assertEqual((self.root / "source").read_bytes(), self.raw)
                    st = self.dest.stat()
                    self.assertEqual((st.st_mode & 0o7777, st.st_uid, st.st_nlink), (0o600, os.getuid(), 1))
                    self.dest.rename(self.root / f"{fmt}-{frames}")

    def test_bound_bytes_and_plan(self):
        self.prepare(88200, "S24_IN32_LE", 4097)
        # Verify the complete final low word even with no change to
        # size, path, descriptor identity, timestamp or peak.
        edited = self.folder / "edited.raw"
        os.link(self.root / "source", edited)
        self.trial(b"not created: changed\n", fault="program-edit32")
        self.assertFalse(self.dest.exists())
        self.assertEqual(edited.read_bytes(), self.raw)
        self.trial(b"not created: changed\n", fault="program-s24-alias")
        self.assertFalse(self.dest.exists())
        self.plan_path.write_bytes(self.plan_path.read_bytes()+b" ")
        def edit_plan():
            st = self.plan_path.stat()
            self.plan_path.write_bytes(self.plan_path.read_bytes()[:-1]+b"\n")
            os.utime(self.plan_path, ns=(st.st_atime_ns, st.st_mtime_ns))
        self.trial(b"not created: changed\n", change=edit_plan)
        self.assertFalse(self.dest.exists())
        def swap_plan():
            replacement = self.root / "replacement"
            replacement.write_bytes(self.plan_path.read_bytes())
            replacement.replace(self.plan_path)
        self.trial(b"not created: changed\n", change=swap_plan)
        self.assertFalse(self.dest.exists())
        def place_link():
            self.dest.symlink_to(edited)
        self.trial(b"not created: changed\n", change=place_link)
        self.assertTrue(self.dest.is_symlink())
        self.assertEqual(edited.read_bytes(), self.raw)

    def test_denied_plan(self):
        for spec in (b"", b"x"*1025, b"[", b"\xff", plan().encode(),
                     ('{"schema":"other",'+plan(destination="private-fixture")[1:]).encode(),
                     plan(destination="private-fixture", asset="private-marker").encode(),
                     plan(destination="../take.raw").encode(),
                     plan(destination="private-fixture", nodes=[dict(id="gain", input="source")]).encode()):
            self.plan_path.write_bytes(spec)
            result = self.invoke("save-plan")
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (1, b"", b"not created: invalid plan\n"))
        self.plan_path.rename(self.root / "saved")
        self.assertEqual(self.invoke("preview-plan").stderr, b"not created: invalid plan\n")
        os.mkfifo(self.plan_path)
        self.assertEqual(self.invoke("preview-plan").stderr, b"not created: invalid plan\n")
        self.plan_path.rename(self.root / "fifo")
        self.plan_path.symlink_to(self.root / "saved")
        self.assertEqual(self.invoke("preview-plan").stderr, b"not created: invalid plan\n")
        self.assertEqual(list(self.folder.iterdir()), [])
        self.plan_path.rename(self.root / "link")
        self.prepare(48000, "S16_LE", 2)
        (self.root / "source").write_bytes(bytes(8))
        self.assertEqual(self.invoke().stderr, b"not created: wrong fixture\n")
        for flag in ("--apply", "--accept-levels", "private-marker"):
            result = self.invoke("save-plan", flag)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b"", b""))
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_one_off_grant(self):
        self.prepare(96000, "S32_LE", 4097)
        replay = self.trial(b"not created: canceled\n", answer=b"no\n")
        self.trial(b"not created: canceled\n", answer=replay)
        self.trial(b"not created: canceled\n", answer="signal")
        self.trial(b"not created: expired\n", answer="expire")
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_planned_partial_write(self):
        self.prepare(44100, "S16_LE", 4097)
        self.trial(b"incomplete: write 7 close-failed\n", fault="rec-both")
        self.assertEqual(self.dest.read_bytes(), self.raw[:7])

    def test_resumed_and_revoked_write(self):
        self.prepare(88200, "S24_IN32_LE", 4097)
        self.trial(fault="export-short")
        self.assertEqual(self.dest.read_bytes(), self.raw)
        self.dest.rename(self.root / "short")
        self.trial(b"incomplete: interrupted 7 closed\n", fault="export-short-cancel")
        self.assertEqual(self.dest.read_bytes(), self.raw[:7])
        self.dest.rename(self.root / "short-cancel")
        self.prepare(96000, "S32_LE", 960000)
        self.trial(b"incomplete: interrupted 65536 closed\n", fault="rec-interrupt")
        self.assertEqual(self.dest.read_bytes(), self.raw[:65536])

    def test_late_link(self):
        self.prepare(48000, "S32_LE", 4097)
        self.trial(b"incomplete: changed 32776 closed\n", fault="export-link")
        self.assertEqual(self.dest.read_bytes(), self.raw)
        self.assertTrue(self.dest.samefile(self.folder / "linked.raw"))
        self.assertEqual(self.dest.stat().st_nlink, 2)

    def test_late_permissions(self):
        self.prepare(48000, "S32_LE", 4097)
        self.trial(b"incomplete: changed 32776 closed\n", fault="export-mode")
        self.assertEqual(self.dest.read_bytes(), self.raw)
        self.assertEqual(self.dest.stat().st_mode & 0o7777, 0o640)

    def test_occupied(self):
        self.dest.write_bytes(b"keep")
        result = self.invoke()
        self.assertEqual(self.dest.read_bytes(), b"keep")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(result.stderr, b"not created: occupied or invalid destination\n")

    def trial(self, error=b"", change=None, answer=None, fault="", mask=0, stdout=subprocess.PIPE):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        env = dict(AE7_CASE=fault, LD_PRELOAD=str(ROOT / "build/sound.so"),
                   AE7_ROOT=str(self.folder))
        with subprocess.Popen([self.binary, self.command], cwd=self.root, env=env,
                              stdin=slave, stdout=stdout, stderr=subprocess.PIPE,
                              umask=mask, preexec_fn=terminal) as child:
            try:
                self.assertTrue(select.select([master, child.stderr], [], [], 5)[0])
                if not select.select([master], [], [], 0)[0]:
                    self.fail(child.communicate(timeout=1))
                prompt = os.read(master, 1024)
                match = re.fullmatch(re.escape(self.summary)
                                     + rb" private-marker/take\.raw (SAVE [a-f0-9]{16})\r?\n", prompt)
                self.assertIsNotNone(match, prompt)
                self.assertFalse(self.dest.exists())
                if change:
                    change()
                if answer == "signal":
                    child.send_signal(signal.SIGINT)
                elif answer != "expire":
                    os.write(master, answer if answer is not None else match[1]+b"\n")
                out, err = child.communicate(timeout=5)
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=2)
        self.assertEqual((child.returncode, out if out is not None else b"", err), (int(bool(error)),
                         b"" if error else f"complete {len(self.raw)} closed\n".encode(), error))
        return match[1]+b"\n"

    def test_dry(self):
        self.trial()
        self.assertEqual(self.dest.read_bytes(), self.raw)
        st = self.dest.stat()
        self.assertEqual((st.st_mode & 0o7777, st.st_uid, st.st_nlink), (0o600, os.getuid(), 1))

    def test_restrictive_umask(self):
        self.trial(mask=0o777)
        self.assertEqual(self.dest.stat().st_mode & 0o7777, 0)
        self.assertEqual(self.dest.stat().st_size, len(self.raw))

    def test_parent_after_close(self):
        self.trial(b"incomplete: changed 16 closed\n", fault="export-parent")
        self.assertFalse(self.dest.exists())
        self.assertEqual((self.root / "moved/take.raw").read_bytes(), self.raw)

    def test_interrupted_write(self):
        self.trial(b"complete 16 closed\ncanceled by signal 2\n", fault="rec-interrupt")
        self.assertEqual(self.dest.read_bytes(), self.raw)

    def test_report_failure(self):
        reader, writer = os.pipe()
        os.close(reader)
        with os.fdopen(writer, "wb") as broken, open("/dev/full", "wb") as full:
            for name, sink in (("full", full), ("broken", broken)):
                with self.subTest(sink=name):
                    self.trial(b"complete 16 closed\noutput failed\n", stdout=sink)
                    self.assertEqual(self.dest.read_bytes(), self.raw)
                self.dest.rename(self.root / name)

    def test_directory_close(self):
        for fault, status, count in (
                ("export-dir", "complete 16 closed", 16),
                ("export-dir-full", "incomplete: write 7 closed", 7)):
            with self.subTest(fault=fault):
                self.trial(f"{status}\ndirectory close failed\n".encode(), fault=fault)
                self.assertEqual(self.dest.read_bytes(), self.raw[:count])
            self.dest.rename(self.root / fault)

    def test_consent(self):
        self.assertEqual(self.invoke().stderr, b"not created: terminal required\n")
        for answer in (b"no\n", b"SAVE 0000000000000000\n", b"\x04"):
            self.trial(b"not created: canceled\n", answer=answer)
            self.assertFalse(self.dest.exists())
        self.folder.chmod(0o755)
        self.assertEqual(self.invoke().stderr, b"not created: private parent required\n")

    def test_identity(self):
        def swap():
            self.folder.rename(self.root / "old")
            self.folder.mkdir(mode=0o700)
        self.trial(b"not created: changed\n", change=swap)
        self.assertFalse((self.root / "old/take.raw").exists())
        def edit_last():
            source = self.root / "source"
            before = source.stat()
            source.write_bytes(self.raw[:-4]+bytes(4))
            os.utime(source, ns=(before.st_atime_ns, before.st_mtime_ns))
        self.trial(b"not created: changed\n", change=edit_last)
        self.assertFalse(self.dest.exists())

    def test_late_failures(self):
        for fault, report, length in (
                ("rec-full", "write 7 closed", 7), ("rec-sync", "sync 16 closed", 16),
                ("rec-both", "write 7 close-failed", 7), ("rec-close", "close 16 close-failed", 16),
                ("rec-replaced", "changed 16 closed", 5)):
            with self.subTest(fault=fault):
                self.trial(f"incomplete: {report}\n".encode(), fault=fault)
                self.assertEqual(self.dest.read_bytes(), b"other" if fault == "rec-replaced"
                                 else self.raw[:length])
                self.dest.rename(self.root / fault)
        self.trial(b"not created: exclusive\n", fault="rec-exclusive")
        self.assertEqual(self.dest.read_bytes(), b"other")

    def blocked(self, left, right, size, inputs, error=b""):
        r = subprocess.run([self.binary, "tpdf-blocks", str(left), str(right), str(size),
                            *map(str, inputs)], cwd=self.root, env={}, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=5)
        self.assertEqual((r.returncode, r.stderr), (int(bool(error)), error))
        self.assertFalse(self.dest.exists())
        if error:
            self.assertEqual(r.stdout, b"")
        return list(map(int, r.stdout.split()))

    def test_continuity(self):
        # Repeating silence makes a generator reset especially apparent.
        samples = [0]*510 + [-32766.5, 32765.5]
        p = 2147483647
        expected = []
        for i, x in enumerate(samples):
            a = (7, 83)[i%2]*pow(48271, 2*(i//2)+1, p) % p
            expected.append(round(Fraction(x) + Fraction(a-a*48271 % p, p)))
        for size in (1, 2, 31, 37, 64, 127, 255, 256):
            with self.subTest(size=size):
                self.assertEqual(self.blocked(7, 83, size, samples), expected)
        for bad in (0, -1, 257, "x", 2**65):
            self.blocked(7, 83, bad, [0, 0], b"block\n")
        self.blocked(7, 7, 1, [0, 0], b"seed\n")
        self.blocked(7, 83, 1, [0, 0, 0, "NaN"], b"range\n")

    def test_seeded_error(self):
        # Each pair of seeds is one observation. Descriptive 95% Student
        # intervals (31 df) for this generator, with no independence claim.
        modulus = 2147483647
        seeds = iter(Random(10).sample(range(1, modulus), 64))
        ramp = [(i-128)/16 for i in range(256)]
        fade = [0.25 + 2**(-i/32)*math.sin(math.tau*i/16) for i in range(256)]
        inputs = [v for pair in zip(ramp, fade) for v in pair]
        dry = [round(x)-x for x in inputs]
        roots = [cmath.exp(-1j*math.tau*k/256) for k in range(256)]
        for channel in (dry[::2], dry[1::2]):
            self.assertAlmostEqual(statistics.mean(bands(channel, roots)),
                                   statistics.mean(x*x for x in channel), delta=1e-12)
        print("Q10 undithered bands", bands(dry[::2], roots), bands(dry[1::2], roots))
        self.assertGreater(abs(statistics.mean(dry[1::2])), .1)
        trials = []
        for left, right in zip(seeds, seeds):
            result = subprocess.run([self.binary, "tpdf-seeds", str(left), str(right),
                                     *map(str, inputs)], cwd=self.root, env={},
                                    capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stderr), (0, b""))
            words = list(map(int, result.stdout.split()))
            expected = []
            for n, x in enumerate(inputs):
                # Direct random access to each pair of draws. Round the
                # exact rational sum independently of Blood's f64 addition.
                a = (left if n % 2 == 0 else right)*pow(48271, 2*(n//2)+1, modulus) % modulus
                b = a*48271 % modulus
                expected.append(round(Fraction(x) + Fraction(a-b, modulus)))
            self.assertEqual(words, expected)
            self.assertEqual(self.blocked(left, right, 37, inputs), expected)
            errors = [word-x for word, x in zip(words, inputs, strict=True)]
            a, b = errors[::2], errors[1::2]
            power = []
            for channel in (a, b):
                levels = bands(channel, roots)
                self.assertAlmostEqual(statistics.mean(levels),
                                       statistics.mean(x*x for x in channel), delta=1e-12)
                power.extend(levels)
            trials.append((statistics.mean(a), statistics.mean(b),
                           statistics.mean(e*e for e in errors),
                           statistics.correlation(a, b),
                           statistics.correlation(ramp, a), statistics.correlation(fade, b),
                           statistics.mean((sum(e[::2])-sum(e[1::2]))**2/len(e) for e in (a, b)),
                           *power))
        # Predeclared loose screening limits on means, in target units.
        limits = [(-.05, .05)]*2 + [(.2, .30)] + [(-.08, .08)]*3 + [(.05, .75)]
        limits.extend([(.18, .32)]*8)
        keys = ["bias FL", "bias FR", "MSE", "LR", "ramp", "fade", "Nyquist"]
        keys.extend(f"{side} band {i}" for side in ("FL", "FR") for i in range(4))
        for key, values, (lo, hi) in zip(keys, zip(*trials), limits, strict=True):
            m = statistics.mean(values)
            spread = 2.04*statistics.stdev(values)/math.sqrt(len(values))
            print(f"Q10 {key} mean {m:.6f}, interval [{m-spread:.6f}, {m+spread:.6f}]")
            self.assertTrue(lo < m < hi, key)

    def test_seed_limits(self):
        for left, right in ((0, 31), (7, 7), (2**31-1, 10), (8, "bad")):
            result = subprocess.run([self.binary, "tpdf-seeds", str(left), str(right), "0", "0"],
                                    cwd=self.root, env={}, capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"", b"seed\n"))

    def test_rounding_and_margin(self):
        def quantize(mode, *values):
            r = subprocess.run([self.binary, mode, *map(str, values)], cwd=self.root, env={},
                               capture_output=True, timeout=5)
            if r.returncode:
                self.assertEqual((r.returncode, r.stdout, r.stderr), (1, b"", b"range\n"))
                return None
            return list(map(int, r.stdout.split()))

        ties = [-32768, -2.5, -1.5, -.5, .5, 1.5, 2.5, 32767]
        self.assertEqual(quantize("round", *ties), list(map(round, ties)))
        for value in ("NaN", "inf", 32767.5, -32769):
            self.assertIsNone(quantize("round", value))
        for value in (-32766.6, 32765.6):
            self.assertIsNone(quantize("tpdf", value))
        self.assertEqual(quantize("tpdf", -32766.5, 32765.5), [-32767, 32765])
        states = [7, 83]
        expected = []
        for i in range(512):
            def uniform():
                states[i%2] = (48271*states[i%2]) % 2147483647
                return states[i%2]/2147483647
            expected.append(round(uniform()-uniform()))
        self.assertNotEqual(expected[::2], expected[1::2])
        for _ in range(2):
            self.assertEqual(quantize("tpdf", *([0]*512)), expected)


if __name__ == "__main__":
    unittest.main()
