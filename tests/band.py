"""Candidate Q03 reconstruction bounds. Generated integer data only."""
from fractions import Fraction as Q
import json
import math
import os
from random import Random
import signal
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from peak_reference import band_interval, band_kernel, peak_interval
from quality_build import ROOT, build


RATES = (44100, 48000, 88200, 96000)
BITS = {"S16_LE": 16, "S24_IN32_LE": 24, "S32_LE": 32}


def gap(words, scale):
    # Exact integer first differences, with zeros on both sides at each pass.
    x = list(words)
    for _ in range(8):
        x = [b-a for a, b in zip([0]+x, x+[0])]
    return .45*math.sqrt(sum(v*v for v in x))/scale/1.9**8


def at_tick(words, scale, tick):
    n = tick//128
    y = Q(0)
    for j in range(max(0, n-63), min(len(words), n+65)):
        if words[j]:
            a, b = band_kernel(tick-j*128, 128)
            y += words[j]*(a+b)/2
    return abs(y)/scale


class Bounds(unittest.TestCase):
    def test_arithmetic(self):
        # Rational worst-case bounds, independent of the implementation.
        p, q = Q(22, 7), Q(314, 100)
        tail = 2*Q(40**8)/(q**9*64**8)*(Q(1, 64)+Q(1, 8))
        total = 2*(1+sum(Q(1, d) for d in range(1, 64))/q)
        curv = 2*(p*p*(1+Q(8, 1600))/3 + sum(
            Q(31, 25)*p/d+Q(11, 5*d*d)+2/(q*d**3) for d in range(1, 64)))
        weight = max(sum(map(abs, lagrange(i))) for i in range(16))
        remainder = (980*(Q(6, 5)*p/8)**12*math.prod((Q(i)+Q(1, 2))**2 for i in range(6))
                     / math.factorial(12))
        point = (tail*(1+total/(1-tail))+Q(1, 10**8))*weight+remainder+Q(1, 10**8)
        continuous = point + 2*tail + curv/(8*128**2)
        self.assertLess(point, Q(8685, 10**9))
        self.assertLess(continuous, Q(408, 10**6))
        self.assertLess((Q(1, 10**12)*128 + 256*Q(10, 2**53-256)), Q(1, 10**8))
        self.assertLess(p**2*(1+Q(8, 1600)), 10)
        self.assertGreater(980**2, 960000)
        print("Q03 normalized tail, coarse norm, curvature, gain, remainder, grid, total",
              *(float(x) for x in (tail, total, curv, weight, remainder, point, continuous)))

    def test_analytic(self):
        self.assertEqual(band_kernel(0, 8), (1, 1))
        for k in (8, -8, 320, 328):
            self.assertEqual(band_kernel(k, 8), (0, 0))
        # Independent decimal bracket on the half-frame kernel.
        low = Q("0.635312053108941")
        high = Q("0.635312053108944")
        lo, hi = band_kernel(1, 2)
        self.assertLess(low, lo)
        self.assertLessEqual(lo, hi)
        self.assertLess(hi, high)
        self.assertEqual(band_kernel(-5, 10), (lo, hi))
        # The centered spectrum of two equal words is not nonnegative
        # beyond Nyquist. Use the midpoint as a lower bound only.
        a, b = band_interval([16384, 16384], 16)
        self.assertGreaterEqual(b, hi)
        self.assertGreater(a, low-Q(1, 1 << 24))
        self.assertLessEqual(b-a, Q(1, 1 << 25))
        self.assertEqual(band_interval([0]*128, 32), (0, 0))
        with self.assertRaisesRegex(ValueError, "^invalid peak vector$"):
            band_interval([1]*129, 32)
        with self.assertRaisesRegex(ArithmeticError, "^peak budget exhausted$"):
            band_interval([1, -1], 16, budget=1)


def lagrange(phase):
    nodes = range(-5, 7)
    return [math.prod((Q(phase, 16)-k)/(j-k) for k in nodes if k != j) for j in nodes]


class BandCost(unittest.TestCase):
    def test_screen_cost(self):
        result = subprocess.run([sys.executable, "-B", ROOT / "tests/band_cost.py", "--screen",
                                 "--case", "dense", "--case", "last", "--case", "unequal", "--runs", "2"],
                                capture_output=True, timeout=320)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["comparison"], "serial against screened")
        self.assertEqual(data["sha256"]["control"], data["sha256"]["trial"])
        row, last, unequal = data["workloads"]
        self.assertEqual([x["case"] for x in (row, last, unequal)], ["dense", "last", "unequal"])
        for late in (last, unequal):
            self.assertEqual(late["summary"]["channels"][0]["index"], 8192*128)
        self.assertEqual(last["summary"]["channels"][1]["sample_peak"], 1-2**-31)
        self.assertEqual(unequal["summary"]["channels"][1]["sample_peak"], 2**-31)
        self.assertEqual(len(row["observations"]), 2)
        self.assertEqual(row["summary"]["qualified"], False)

    def test_cost(self):
        cmd = [sys.executable, "-B", ROOT / "tests/band_cost.py"]
        bad = subprocess.run([*cmd, "--runs", "3"], capture_output=True, timeout=5)
        self.assertEqual((bad.returncode, bad.stdout), (2, b""))
        self.assertTrue(bad.stderr.endswith(b"expected an even number of runs from 2 to 100\n"),
                        bad.stderr)
        r = subprocess.run([*cmd, "--case", "tail", "--runs", "2"], capture_output=True, timeout=320)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(b"/tmp/", r.stdout)
        self.assertNotIn(str(Path.home()).encode(), r.stdout)
        data = json.loads(r.stdout)
        self.assertEqual(data["runs"], 2)
        row, = data["workloads"]
        self.assertEqual((row["case"], row["frames"], row["format"]), ("tail", 4097, "S24_IN32_LE"))
        self.assertEqual(len(row["warmup"]), 2)
        a, b = row["observations"]
        self.assertEqual(list(a), ["control", "trial"])
        self.assertEqual(list(b), ["trial", "control"])
        self.assertEqual(row["summary"]["channels"][0]["index"], 4095*128+64)
        for name in a:
            for key in ("cpu_ms", "wall_p95_ms", "wall_max_ms", "peak_kib", "cpu_mad_ms"):
                self.assertIsInstance(row[name][key], (int, float))


class Band(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.binary = build(cls.root, "band")

    def analyze(self, raw, rate, fmt, frames):
        path = self.root / "private-marker"
        path.write_bytes(raw)
        result = subprocess.run([self.binary, "analyze", "pcm", path, str(rate), fmt, str(frames)],
                                cwd=self.root, env={}, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=90)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        trial = subprocess.run([*result.args, "--screen"], cwd=self.root, env={},
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=90)
        self.assertEqual((trial.returncode, trial.stdout, trial.stderr), (0, result.stdout, b""))
        self.assertEqual(path.read_bytes(), raw)
        self.assertNotIn(b"private-marker", result.stdout)
        self.assertLessEqual(len(result.stdout), 4096)
        self.assertEqual(result.stdout.count(b"\n"), 1)
        summary = json.loads(result.stdout)
        channels = summary.pop("channels")
        self.assertEqual(summary, dict(method="sinc8-40-v1", qualified=False, grid=128, factor=8,
                                       rate_hz=rate, format=fmt, frames=frames))
        self.assertEqual([c["slot"] for c in channels], ["FL", "FR"])
        for row in channels:
            self.assertEqual(set(row), {"slot", "sample_peak", "peak", "index", "estimate_db",
                                        "lower", "upper", "sinc_gap"})
            self.assertLessEqual(row["sample_peak"], row["lower"])
            self.assertLessEqual(row["lower"], row["peak"])
            self.assertLessEqual(row["peak"], row["upper"])
            self.assertLessEqual(row["upper"]-row["lower"], .00050*row["sample_peak"])
            if row["sample_peak"]:
                self.assertIs(type(row["index"]), int)
                self.assertGreaterEqual(row["index"], -64*128)
                self.assertLessEqual(row["index"], (frames+63)*128)
                self.assertAlmostEqual(row["estimate_db"], 20*math.log10(row["peak"]), delta=1e-11)
            else:
                self.assertEqual((row["peak"], row["sinc_gap"], row["index"], row["estimate_db"]),
                                 (0, 0, None, None))
        return channels

    def words(self, rate, fmt, left, right):
        bits = BITS[fmt]
        code = "<hh" if bits == 16 else "<ii"
        raw = b"".join(struct.pack(code, *pair) for pair in zip(left, right, strict=True))
        channels = self.analyze(raw, rate, fmt, len(left))
        for row, x in zip(channels, (left, right), strict=True):
            scale = 1 << (bits-1)
            self.assertEqual(row["sample_peak"], max(map(abs, x))/scale)
            self.assertAlmostEqual(row["sinc_gap"], gap(x, scale),
                                   delta=1e-10*row["sinc_gap"])
            if row["index"] is not None:
                # All 128 retained terms evaluated at the reported time,
                # unnormalized and without a coarse or fine interpolation.
                self.assertLessEqual(abs(row["peak"]-at_tick(x, scale, row["index"])),
                                     (8.685e-6+2.207e-7)*row["sample_peak"])
            if len(x) <= 128:
                a, b = band_interval(x, bits)
                self.assertLessEqual(row["lower"], a)
                self.assertGreaterEqual(row["upper"], b)
                lo, hi = peak_interval(x, bits)
                self.assertLessEqual(row["lower"]-row["sinc_gap"], lo)
                self.assertGreaterEqual(row["upper"]+row["sinc_gap"], hi)
        return channels

    def test_screen(self):
        # The second cluster in FR has smaller samples but a larger
        # reconstructed peak. Never discard it based on sample values.
        high = [0]*69 + [18500, 18500] + [0]*208
        h = [8192*(-1)**i for i in range(32)]
        low = [0]*69 + [15500]*2 + [0]*144 + h[::-1]+h
        left, right = self.words(88200, "S16_LE", high, low)
        self.assertEqual(left["index"], 69*128+64)
        self.assertEqual(right["index"], 246*128+64)

    def test_formats(self):
        for fmt, bits in BITS.items():
            scale = 1 << (bits-1)
            for rate in RATES:
                with self.subTest(rate=rate, fmt=fmt):
                    self.words(rate, fmt, [0], [0])
                    self.words(rate, fmt, [-scale], [scale-1])
                    self.words(rate, fmt, [1, 0, 1], [0, -1, 0])
                    self.words(rate, fmt, [scale-1, -scale, scale-1, 0, 0], [-1, 0, 0, 1, -1])
                    a, b = self.words(rate, fmt, [-1, 1, 0, 0], [0, 0, -1, 1])
                    self.assertTrue(a["index"] < 0 or a["index"] > 128)
                    self.assertEqual(b["index"]-a["index"], 256)

    def test_short_enclosures(self):
        rng = Random(3)
        worst = 0
        pairs = []
        for n in (7, 32, 65, 128):
            pairs.append([[rng.randrange(-32768, 32768) for _ in range(n)] for _ in range(2)])
        for f in (.03, .19, .32, .4, .41, .45, .48, .5):
            pairs.append([[round(26000*math.cos(i*math.tau*f+phase)) for i in range(97)]
                          for phase in (.1, .7)])
        for pair in pairs:
            rows = self.words(48000, "S16_LE", *pair)
            for row, x in zip(rows, pair):
                lo, hi = band_interval(x, 16)
                worst = max(worst, *(abs(row["peak"]-limit)/row["sample_peak"] for limit in (lo, hi)))
        print("Q03 short signals", 2*len(pairs), "maximum normalized peak difference bound", worst)

    def test_transition(self):
        h = [8192*(-1)**i for i in range(32)]
        mirror = h[::-1]+h
        a, b = self.words(96000, "S16_LE", mirror, [-x for x in mirror])
        self.assertEqual(a["peak"], b["peak"])
        self.assertLess(a["upper"], .75)
        self.assertGreater(peak_interval(mirror, 16)[0], Q(3, 4))
        self.assertGreater(a["upper"]+a["sinc_gap"], .75)
        print("Q03 reflected alternating pair", a, "ideal", tuple(map(float, peak_interval(mirror, 16))))

    def test_phase_sweep(self):
        # Every fine offset in both slots. A cosine times a raised cosine
        # has three in-band lines before zero extension and quantization.
        worst = gap_max = 0
        for phase in range(128):
            pair = []
            offsets = (phase, 127-phase)
            for q, sign in zip(offsets, (1, -1)):
                def word(n):
                    t = n-512-q/128
                    if abs(t) >= 512:
                        return 0
                    return round(sign*2**30*math.cos(5*math.tau*t/32)*math.cos(math.pi*t/1024)**2)
                pair.append([word(i) for i in range(1025)])
            rows = self.words(RATES[phase % 4], "S32_LE", *pair)
            for q, row in zip(offsets, rows):
                self.assertEqual(row["index"], 512*128+q)
                self.assertLessEqual(row["lower"], .5)
                self.assertGreaterEqual(row["upper"], .5)
                worst = max(worst, abs(row["peak"]-.5))
                gap_max = max(gap_max, row["sinc_gap"])
        print("Q03 phase sweep, maximum difference from 0.5 and largest sinc gap", worst, gap_max)

    def test_final_words(self):
        # The only command-line values sent to the quantizer are synthetic.
        # Skip to the exact initial states for each new process. Compare all
        # returned words to independent random-access draws and rational ties.
        root = self.root / "quantizer"
        root.mkdir()
        binary = build(root, "export")
        n = 4097
        values = []
        for i in range(n):
            fade = math.sin(i*math.pi/(n-1))**2
            low = round(80000*fade*math.sin(i*math.tau/32))/8
            values.extend((low, 16383.5 if i >= n-2 else 0))
        modulus = 2147483647
        seeds = (7, 83)
        for dither in (False, True):
            words = []
            for start in range(0, n, 251):
                args = ["round"]
                if dither:
                    initial = [str(s*pow(48271, 2*start, modulus) % modulus) for s in seeds]
                    args = ["tpdf-blocks", *initial, "37"]
                batch = values[2*start:2*(start+251)]
                r = subprocess.run([binary, *args, *map(str, batch)], env={}, cwd=root,
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
                self.assertEqual((r.returncode, r.stderr), (0, b""))
                words.extend(map(int, r.stdout.split()))
            expected = []
            for i, x in enumerate(values):
                a = seeds[i % 2]*pow(48271, 2*(i//2)+1, modulus) % modulus
                diff = Q(a-a*48271 % modulus, modulus) if dither else 0
                expected.append(round(Q(x)+diff))
            self.assertEqual(words, expected)
            for rate in RATES:
                left, right = self.words(rate, "S16_LE", words[::2], words[1::2])
                if not dither:
                    self.assertEqual(words[-3::2], [16384, 16384])
                    self.assertEqual(right["index"], (n-2)*128+64)
                    # The continuous band estimate alone would miss this
                    # crossing under ideal sinc. The extra gap covers it.
                    target = Q(63661, 100000)
                    self.assertLess(peak_interval([32767 << 7]*2, 24)[1], target)
                    self.assertGreater(peak_interval(words[-3::2], 16)[0], target)
                    self.assertLess(right["upper"], target)
                    self.assertGreater(right["upper"]+right["sinc_gap"], target)
            print("Q10 dither", dither, "final words, peak and separate allowance",
                  words[-4:], [(x["peak"], x["sinc_gap"]) for x in (left, right)])

    def test_full_length(self):
        # Check both signs at max length, including the outside zeros in
        # the difference energy. An isolated step gives binomial row 7.
        n = 960000
        pair = (-2**31, 2**31-1)
        rows = self.analyze(struct.pack("<ii", *pair)*n, 96000, "S32_LE", n)
        for x, row in zip(pair, rows):
            m = abs(x)/2**31
            self.assertEqual(row["sample_peak"], m)
            self.assertAlmostEqual(row["sinc_gap"], .45*math.sqrt(2*math.comb(14, 7))*m/1.9**8,
                                   delta=1e-10)
            i = min(row["index"], (n-1)*128-row["index"])
            self.assertTrue(0 < i < 128)
            self.assertAlmostEqual(row["peak"], at_tick([x]*65, 2**31, i), delta=9e-6*m)
        print("Q03 960000 stereo endpoints", rows)

    def test_limits(self):
        source = self.root / "private-marker"
        source.write_bytes(bytes(4097*8))
        args = [self.binary, "analyze", "pcm", source, "44100", "S24_IN32_LE", "4097"]

        def rejected(argv, env=None, expected=1, stdout=subprocess.PIPE):
            for options in ([], ["--screen"]):
                r = subprocess.run(argv+options, stdin=subprocess.DEVNULL, stdout=stdout,
                                   stderr=subprocess.PIPE, env=env or {}, cwd=self.root, timeout=8)
                self.assertEqual((r.returncode, r.stdout or b"", r.stderr), (expected, b"", b""))

        for fault in ("interrupt", "calculation", "emit"):
            rejected(args, dict(LD_PRELOAD=str(ROOT / "build/analysis_io.so"), ANALYSIS_FAULT=fault),
                     -signal.SIGINT if fault == "emit" else 1)
        with open("/dev/full", "wb") as sink:
            rejected(args, stdout=sink)
        # A real closed pipe must not end the process with SIGPIPE.
        reader, writer = os.pipe()
        os.close(reader)
        with os.fdopen(writer, "wb") as pipe:
            rejected(args, stdout=pipe)
        for tail in (["--apply"], ["--coefficients"], ["--save-review", "private-marker"]):
            rejected(args+tail)
        rejected(args[:3]+[b"private-marker-\xff"]+args[4:])
        rejected(args[:-1]+["4096"])
        source.write_bytes(bytes(4097*8-4)+struct.pack("<i", -8388609))
        rejected(args)

    def test_tables(self):
        raw = subprocess.check_output([self.binary, "--coefficients"], env={}, timeout=5)
        tables = json.loads(raw)
        self.assertEqual(set(tables), {"taps", "weights"})
        self.assertEqual((len(tables["taps"]), len(tables["weights"])), (1024, 192))
        worst = Q(0)
        for p in range(8):
            terms = [band_kernel(p-8*k, 8) for k in range(-63, 65)]
            sums = [sum(values) for values in zip(*terms)]
            self.assertGreater(min(sums), Q(99999, 100000))
            taps = tables["taps"][128*p:128*(p+1)]
            for value, pair in zip(taps, terms, strict=True):
                for end in pair:
                    for total in sums:
                        worst = max(worst, abs(Q(value)-end/total))
        for a in range(16):
            for value, ref in zip(tables["weights"][12*a:12*(a+1)], lagrange(a), strict=True):
                worst = max(worst, abs(Q(value)-ref))
        self.assertLess(worst, Q(1, 10**12))
        print("Q03 maximum coefficient error bound", float(worst))

    def test_last_pair(self):
        path = self.root / "synthetic"
        path.write_bytes(bytes(4095*8) + struct.pack("<ii", 1 << 30, 0)*2)
        result = subprocess.run([self.binary, "analyze", "pcm", path, "48000",
                                 "S32_LE", "4097"], env={}, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=15)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        summary = json.loads(result.stdout)
        u = math.pi/80
        at_half = (2/math.pi)*(math.sin(u)/u)**8
        self.assertIs(summary["qualified"], False)
        self.assertEqual((summary["grid"], summary["factor"]), (128, 8))
        left, right = summary["channels"]
        self.assertEqual(left["sample_peak"], .5)
        self.assertEqual(left["index"], 4095*128+64)
        self.assertAlmostEqual(left["peak"], at_half, delta=8.685e-6*.5)
        self.assertGreaterEqual(left["peak"] + .00050*.5, at_half)
        self.assertLessEqual(left["lower"], at_half)
        self.assertGreaterEqual(left["upper"], at_half)
        self.assertLessEqual(left["upper"]-left["lower"], .00050*.5)
        self.assertEqual(right, dict(slot="FR", sample_peak=0, peak=0, index=None,
                                     estimate_db=None, lower=0, upper=0, sinc_gap=0))


if __name__ == "__main__":
    unittest.main()
