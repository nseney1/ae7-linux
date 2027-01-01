"""Public behavior of a non-shipping ideal sinc peak reference."""
from fractions import Fraction as Q
import json
import math
import os
from pathlib import Path
from random import Random
import signal
import struct
import subprocess
import sys
import tempfile
import unittest

from peak_reference import peak_interval
from peaks import FACTORS, convolution
from quality_build import ROOT, build


RATES = (44100, 48000, 88200, 96000)
BITS = {"S16_LE": 16, "S24_IN32_LE": 24, "S32_LE": 32}


def at_tick(x, scale, tick):
    """One direct evaluation. No recurrences, interpolation or long sine arguments."""
    n, phase = divmod(tick, 64)
    if not phase:
        return abs(x[n])/scale if 0 <= n < len(x) else 0
    total = math.fsum((word if i % 2 == 0 else -word)/(tick-64*i) for i, word in enumerate(x))
    return abs(total)*64*math.sin(math.pi*phase/64)/(math.pi*scale)


def harmonic(n):
    """Enclose (4/pi) sum 1/(2j+1), j in [0,n), in exact rational units."""
    unit = 2**80
    total = sum(unit//(2*j+1) for j in range(n))
    # Adjacent rational bounds on pi. Only the interval is used.
    a = 314159265358979323846
    return Q(4*total*10**20, unit*(a+1)), Q(4*(total+n)*10**20, unit*a)


def check_row(row, words, bits, slot):
    scale = 1 << (bits-1)
    m = max(map(abs, words))/scale
    low, value, high = (row[k] for k in ("lower", "peak", "upper"))
    if (row["slot"] != slot or row["sample_peak"] != m or
            set(row) != {"slot", "sample_peak", "peak", "index", "estimate_db", "lower", "upper"} or
            not m <= low <= value <= high <= low*1.00033):
        raise ValueError("incorrect ideal interval")
    if not m:
        if value or row["index"] is not None or row["estimate_db"] is not None:
            raise ValueError("incorrect silence result")
        return 0
    tick = row["index"]
    radius = (len(words)+2)//3
    if (type(tick) is not int or not -64*radius <= tick <= 64*(len(words)-1+radius)
            or not math.isclose(row["estimate_db"], 20*math.log10(value), rel_tol=0, abs_tol=1e-11)):
        raise ValueError("invalid tick or level")
    error = abs(value - at_tick(words, scale, tick))/high
    if error > 7e-6:
        raise ValueError("peak differs from direct sum")
    if len(words) <= 128:
        a, b = peak_interval(words, bits)
        if not low <= a <= b <= high:
            raise ValueError("missed independent continuous interval")
    return error


class Ideal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.getuid() or os.path.lexists("/dev/snd"):
            raise RuntimeError("requires an ordinary account without /dev/snd")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.binary = build(cls.root, "ideal")

    def analyze(self, raw, rate, fmt, frames):
        path = self.root / "private-marker"
        path.write_bytes(raw)
        result = subprocess.run([self.binary, "analyze", "pcm", path, str(rate), fmt, str(frames)],
                                cwd=self.root, env={}, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=90)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertEqual(path.read_bytes(), raw)
        self.assertNotIn(b"private-marker", result.stdout)
        self.assertLessEqual(len(result.stdout), 4096)
        self.assertEqual(result.stdout.count(b"\n"), 1)
        return json.loads(result.stdout)

    def test_reflected_alternation(self):
        half = [8192*(-1)**i for i in range(32)]
        words = half[::-1]+half
        lo, hi = peak_interval(words, 16)
        raw = b"".join(struct.pack("<hh", x, -x) for x in words)
        rows = self.analyze(raw, 96000, "S16_LE", len(words))["channels"]
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertLessEqual(row["lower"], lo)
            self.assertGreaterEqual(row["upper"], hi)
            self.assertLessEqual(row["upper"]/row["lower"], 1.00033)
            self.assertEqual(row["index"], 31*64+32)
        self.assertEqual(rows[0]["peak"], rows[1]["peak"])

    def words(self, rate, fmt, left, right):
        pack = struct.Struct("<hh" if BITS[fmt] == 16 else "<ii").pack
        raw = b"".join(pack(x, y) for x, y in zip(left, right, strict=True))
        line = self.analyze(raw, rate, fmt, len(left))
        rows = line.pop("channels")
        self.assertEqual(line, dict(method="ideal-sinc-v1", qualified=False, grid=64, rate_hz=rate,
                                    frames=len(left), format=fmt))
        errors = [check_row(row, x, BITS[fmt], slot)
                  for row, x, slot in zip(rows, (left, right), ("FL", "FR"), strict=True)]
        return rows, max(errors)

    def test_formats_and_tails(self):
        for rate in RATES:
            for fmt, bits in BITS.items():
                s = 1 << (bits-1)
                with self.subTest(rate=rate, fmt=fmt):
                    self.words(rate, fmt, [-s], [s-1])
                    self.words(rate, fmt, [1, -1, 0], [0]*3)
                    self.words(rate, fmt, [0]*5, [s-1, -s, 0, 1, -1])
                    # An extremum outside the file on each side.
                    (a, b), _ = self.words(rate, fmt, [-1, 1, 0, 0], [0, 0, -1, 1])
                    self.assertTrue(a["index"] < 0 or a["index"] > 64)
                    self.assertEqual(b["index"]-a["index"], 128)

    def test_short_reference(self):
        rng = Random(71)
        cases = []
        for n in (7, 32, 65, 127, 128):
            cases.append([[rng.randrange(-32768, 32768) for _ in range(n)] for _ in range(2)])
        for f in (.03, .19, .32, .40, .41, .45, .48, .5):
            cases.append([[round(26000*math.cos(i*math.tau*f+phase)) for i in range(97)]
                          for phase in (.1, .7)])
        worst = miss = 0
        for pair in cases:
            rows, error = self.words(48000, "S16_LE", *pair)
            worst = max(worst, error)
            for row, x in zip(rows, pair, strict=True):
                high = peak_interval(x, 16)[1]
                miss = max(miss, 20*math.log10(high/row["peak"]))
        print("Q03 ideal short", 2*len(cases), "max tick difference", worst,
              "largest under-read bound dB", miss)

    def test_phase_sweep(self):
        worst = 0
        for p in range(64):
            pair = []
            for phase, sign in ((p, 1), (63-p, -1)):
                def word(n):
                    t = n-512-phase/64
                    return (0 if abs(t) >= 512 else
                            round(sign*2**30*math.cos(5*math.tau*t/32)*math.cos(math.pi*t/1024)**2))
                pair.append([word(i) for i in range(1025)])
            rows, error = self.words(RATES[p % 4], "S32_LE", *pair)
            worst = max(worst, error)
            for row, phase in zip(rows, (p, 63-p), strict=True):
                self.assertEqual(row["index"], 512*64+phase)
                self.assertLessEqual(row["lower"], .5)
                self.assertGreaterEqual(row["upper"], .5)
        print("Q03 ideal phase sweep, max tick difference", worst)

    def test_final_and_block_boundaries(self):
        for n in (127, 128, 129, 4095, 4096, 4097, 8193):
            left = [0]*(n-2)+[4194304]*2
            # Peak at the join between two adjacent 128-frame blocks.
            center = 128-(n+2)//3 % 128
            if center >= n-1:
                center = n//2
            right = [0]*n
            right[center] = -1
            (a, b), _ = self.words(88200, "S24_IN32_LE", left, right)
            self.assertEqual(a["index"], (n-2)*64+32)
            self.assertEqual(b["index"], center*64)
            self.assertLessEqual(a["lower"], 2/math.pi)
            self.assertGreaterEqual(a["upper"], 2/math.pi)

    def test_full_length(self):
        # All terms reinforce at the central half frame. Any 32-tap
        # neighborhood also occurs up to sign in the short mirror.
        root = self.root / "windowed"
        root.mkdir()
        meter = build(root, "peaks")
        short = [1-2*(j % 2) for j in range(32)]
        for rate, factor in FACTORS.items():
            n = 5*rate
            half = [1-2*(j % 2) for j in range(n)]
            right = half[::-1]+half
            left = [-(2**31-1)*x for x in right]
            rows, error = self.words(rate, "S32_LE", left, right)
            lo, hi = harmonic(n)
            source = self.root / "private-marker"
            command = [meter, "analyze", "pcm", source, str(rate), "S32_LE", str(2*n)]
            finite = json.loads(subprocess.check_output(command, env={}, cwd=root, timeout=60))
            self.assertIs(finite["qualified"], False)
            self.assertEqual(finite["factor"], factor)
            gain = max(map(abs, convolution(short[::-1]+short, factor)))*2**31
            for row, amplitude, key in zip(rows, (2**31-1, 1), ("peak", "right_peak"), strict=True):
                self.assertEqual(row["index"], n*64-32)
                self.assertLessEqual(row["lower"], lo*amplitude/2**31)
                self.assertGreaterEqual(row["upper"], hi*amplitude/2**31)
                self.assertLess(abs(row["peak"]/row["sample_peak"]-lo), 2e-8*hi)
                self.assertAlmostEqual(finite[key]/row["sample_peak"], gain, delta=1e-12)
                self.assertGreater(row["lower"], finite[key])
            print("Q03 ideal full", rate, rows, "harmonic", float(lo), float(hi), "tick difference", error,
                  "finite", finite["peak"], "miss dB", 20*math.log10(lo/gain), 20*math.log10(hi/gain))

    def test_rejections(self):
        source = self.root / "private-marker"
        source.write_bytes(struct.pack("<ii", -8388608, 8388607)*4097)
        command = [self.binary, "analyze", "pcm", source, "44100", "S24_IN32_LE", "4097"]

        def rejected(args, fault=None, stdout=subprocess.PIPE):
            env = dict(LD_PRELOAD=str(ROOT / "build/analysis_io.so"), ANALYSIS_FAULT=fault) if fault else {}
            r = subprocess.run(args, env=env, stdin=subprocess.DEVNULL, cwd=self.root,
                               stdout=stdout, stderr=subprocess.PIPE, timeout=8)
            code = -signal.SIGINT if fault == "emit" else 1
            self.assertEqual((r.returncode, r.stdout or b"", r.stderr), (code, b"", b""))

        for fault in ("interrupt", "calculation", "adaptive", "emit", "swap", "size", "io", "close"):
            rejected(command, fault)
        with open("/dev/full", "wb") as sink:
            rejected(command, stdout=sink)
        reader, writer = os.pipe()
        os.close(reader)
        with os.fdopen(writer, "wb") as pipe:
            rejected(command, stdout=pipe)
        for flag in ("--apply", "--coefficients", "--save-review"):
            rejected(command+[flag])
        rejected(command[:3]+[b"private-marker-\xff"]+command[4:])
        rejected(command[:3]+["missing"]+command[4:])
        rejected(command[:-1]+["4096"])
        source.write_bytes(bytes(4097*8-4)+struct.pack("<i", -8388609))
        rejected(command)

    def test_method(self):
        line = self.analyze(bytes(8), 48000, "S16_LE", 2)
        self.assertEqual(line.pop("channels"), [
            dict(slot=slot, sample_peak=0, peak=0, lower=0, upper=0, index=None, estimate_db=None)
            for slot in ("FL", "FR")])
        self.assertEqual(line, dict(method="ideal-sinc-v1", qualified=False, grid=64, rate_hz=48000,
                                    frames=2, format="S16_LE"))

    def test_coefficients(self):
        raw = subprocess.check_output([self.binary, "--coefficients"], env={}, timeout=5)
        table = json.loads(raw)
        self.assertEqual(set(table), {"weights", "multipliers", "radii", "midpoint"})
        self.assertEqual(table["radii"], [24, 8, 5, 4, 3])
        self.assertEqual(len(table["midpoint"]), sum(table["radii"]))
        for group in ("multipliers", "weights"):
            self.assertEqual(len(table[group]), 136)
        # Recover the exact binary64 entries, independent of float formatting.
        for key in ("weights", "multipliers", "midpoint"):
            for entry in table[key]:
                self.assertIs(type(entry), list)
                self.assertEqual(len(entry), 2)
                mantissa, shift = entry
                self.assertIs(type(shift), int)
                self.assertTrue(0 <= shift <= 256)
                self.assertIs(type(mantissa), int)
                self.assertTrue(2**52 <= abs(mantissa) < 2**53)

    def test_numeric_allowance(self):
        raw = subprocess.check_output([self.binary, "--coefficients"], env={}, timeout=5)

        def check(line, status):
            result = subprocess.run([sys.executable, "-B", ROOT / "tests/ideal_bounds.py"],
                                    input=line, capture_output=True, cwd=self.root, timeout=12)
            self.assertEqual(result.returncode, status, result.stderr)
            if status:
                self.assertEqual((result.stdout, result.stderr), (b"", b"invalid ideal tables\n"))
                return
            self.assertEqual(result.stderr, b"")
            return json.loads(result.stdout)

        bounds = check(raw, 0)
        self.assertLess(bounds["coefficient"], 5e-9)
        self.assertLess(bounds["magnitude"], 11)
        self.assertLess(bounds["roundoff"], 5e-9)
        self.assertLess(bounds["half"], 2e-8)
        self.assertEqual(len(bounds["levels"]), 5)
        self.assertLess(bounds["levels"][-1], 7e-6)
        self.assertLess(bounds["ratio"], 1.00033)
        print("Q03 ideal bounds", bounds)
        for key, j, value in (("radii", 1, 7), ("radii", 0, 24.0), ("weights", 1, [2**52, 80]),
                              ("multipliers", 120, [2**52, 53]), ("multipliers", 0, [2**53-1, 52]),
                              ("midpoint", 2, [2**52, 55]), ("weights", 4, math.nan),
                              ("weights", 1, [2**52, 10**8]), ("weights", 1, [True, 0])):
            changed = json.loads(raw)
            changed[key][j] = value
            check(json.dumps(changed).encode(), 1)
        for line in (b"", b"private-marker", raw[:-2], b"[0]"+bytes(16384),
                     b'{"radii":[],' + raw[1:]):
            check(line, 1)


class IdealCost(unittest.TestCase):
    def test_measure(self):
        if not os.getuid() or os.path.lexists("/dev/snd"):
            self.skipTest("requires device-free host")
        args = [sys.executable, "-B", ROOT / "tests/ideal_cost.py"]
        result = subprocess.run([*args, "--runs", "2", "--case", "one", "--case", "tail",
                                 "--case", "silence"], cwd=ROOT, capture_output=True, timeout=350)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(b"/tmp/", result.stdout)
        self.assertNotIn(str(Path.home()).encode(), result.stdout)
        data = json.loads(result.stdout)
        self.assertEqual((data["runs"], data["warmups"]), (2, 2))
        self.assertNotEqual(data["sha256"]["control"], data["sha256"]["trial"])
        self.assertLess(data["bounds"]["ratio"], 1.00033)
        self.assertEqual([r["case"] for r in data["workloads"]], ["one", "tail", "silence"])
        for row in data["workloads"]:
            self.assertEqual(row["summary"]["method"], "ideal-sinc-v1")
            self.assertFalse(row["summary"]["qualified"])
            self.assertEqual(len(row["summary"]["channels"]), 2)
            self.assertEqual(row["fault_checks"], 4)
            for field in ("warmup", "observations"):
                self.assertEqual(len(row[field]), 2)
                self.assertEqual(list(row[field][0]), ["control", "trial"])
                self.assertEqual(list(row[field][1]), ["trial", "control"])
            for name in ("control", "trial"):
                for key in ("cpu_ms", "wall_p95_ms", "wall_max_ms", "peak_max_kib", "cpu_mad_ms"):
                    self.assertIsInstance(row[name][key], (float, int))
        for tail in (["--runs", "3"], ["--runs", "102"], ["--case", "one", "--case", "one"]):
            result = subprocess.run(args+tail, capture_output=True, cwd=ROOT, timeout=10)
            self.assertEqual((result.returncode, result.stdout), (2, b""))
            self.assertIn(b"expected unique cases and even runs from 2 to 100", result.stderr)


if __name__ == "__main__":
    unittest.main()
