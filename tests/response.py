"""Q07 coverage of the frequencies between independent direct-sum checks."""
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest

from analysis_cost import BUILD
from quality_build import build
from resample import PAIRS, kernel, ratio, response


def perturb(taps):
    d = len(taps)//2
    return [v+1e-6*math.cos(math.pi*(i-d)*1.25/2)*math.cos(math.pi*(i-d)/(2*d))**12
            for i, v in enumerate(taps)]


def direct(taps, p, k, n):
    """Centered real and imaginary sums, no symmetry assumption."""
    d = len(taps)//2
    angle = -math.tau*k/n
    real = math.fsum(v*math.cos(angle*(j-d)) for j, v in enumerate(taps))/p
    imag = math.fsum(v*math.sin(angle*(j-d)) for j, v in enumerate(taps))/p
    return complex(real, imag)


def check(result, fi, fo, mode, spike=False):
    """Check a public result before using it in a timing comparison."""
    p, q = ratio(fi, fo)
    w = max(p, q)
    d = 160*w
    taps = kernel(p, q)
    if spike:
        taps = perturb(taps)
    expected = dict(input_hz=fi, output_hz=fo, p=p, q=q, delay=d, taps=2*d+1, method="bounded-fir-v1",
                    qualified=False, spike=spike)
    if (result.keys() != expected.keys() | {"norm", "phase", "phase_error", "grid"}
            or any(type(result[k]) is not type(v) or result[k] != v for k, v in expected.items())):
        raise ValueError("changed filter specification")
    phase = result["phase"]
    errors = [abs(math.fsum(taps[j::p])-1) for j in range(p)]
    if (type(phase) is not int or not 0 <= phase < p or not 0 <= result["phase_error"] < 1e-10
            or abs(result["phase_error"]-max(errors)) > 1e-12
            or abs(result["phase_error"]-errors[phase]) > 1e-12
            or not math.isclose(math.fsum(map(abs, taps))/p, result["norm"], rel_tol=1e-11)):
        raise ValueError("changed filter coefficients")
    grid = result["grid"]
    if mode == "setup":
        if grid is not None:
            raise ValueError("unexpected grid")
        return
    n = 1 << (16*d-1).bit_length()
    last = 9*n//(20*w)
    first = math.ceil(Fraction(n, 2*w))
    if (grid.keys() != {"size", "pass_last", "stop_first", "pass_bin", "stop_bin", "pass_error", "stop",
                        "pass_extended", "stop_extended", "remainder", "pass_bound", "stop_bound", "within_limits"}
            or (grid["size"], grid["pass_last"], grid["stop_first"]) != (n, last, first)
            or not 0 <= grid["pass_bin"] <= last or not first <= grid["stop_bin"] <= n//2
            or grid["within_limits"] is not (not spike)):
        raise ValueError("changed grid")
    remainder = Fraction(4*44, math.factorial(8)) * Fraction(44*d, 7*n)**8
    if not math.isclose(grid["remainder"], float(remainder), rel_tol=1e-13):
        raise ValueError("wrong interpolation remainder")
    for band, goal, field in (("pass", 1, "pass_error"), ("stop", 0, "stop")):
        point = direct(taps, p, grid[band+"_bin"], n) - goal
        measured = grid[field]
        extended = grid[band+"_extended"]
        limit = grid[band+"_bound"]
        estimate = 11*(extended+1e-8) + float(remainder) + 1e-12
        if (not 0 <= measured <= extended <= limit or abs(abs(point.real)+abs(point.imag)-measured) > 1e-11
                or not math.isclose(estimate, limit, rel_tol=1e-13)):
            raise ValueError("wrong response or bound")
    b = grid["pass_bound"]
    if (not 0 <= b < 1 or 20*math.log10((1+b)/(1-b)) > .01
            or -20*math.log10(1-result["phase_error"]-1e-10) > .01
            or (grid["stop_bound"] <= 1e-5) == spike):
        raise ValueError("wrong response classification")


class Response(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.binary = build(cls.root, "response")
        cls.run_dir = cls.root / "run"
        cls.run_dir.mkdir()

    def invoke(self, *args, env=None, stdout=subprocess.PIPE):
        result = subprocess.run([self.binary, *map(str, args)], env=env or {}, cwd=self.run_dir,
                                stdin=subprocess.DEVNULL, stdout=stdout, stderr=subprocess.PIPE, timeout=30)
        self.assertEqual(list(self.run_dir.iterdir()), [])
        return result

    def observe(self, *args):
        r = self.invoke(*args)
        self.assertEqual((r.returncode, r.stderr), (0, b""))
        self.assertLessEqual(len(r.stdout), 2048)
        self.assertEqual(r.stdout.count(b"\n"), 1)
        self.assertTrue(r.stdout.endswith(b"\n"))
        return json.loads(r.stdout)

    def test_hidden_peak(self):
        taps = perturb(kernel(1, 2))
        grid = (1, 1.001, 1.002, 1.005, 1.01, 1.02, 1.05, 1.1, 1.5, 2)
        self.assertLess(max(response(1, 2, taps, f) for f in grid), -100)
        actual = response(1, 2, taps, 1.25)
        self.assertGreater(actual, -100)
        result = self.observe("grid", 96000, 48000, "spike")
        check(result, 96000, 48000, "grid", spike=True)
        result = result["grid"]
        self.assertFalse(result["within_limits"])
        self.assertEqual(result["stop_bin"]*16, result["size"]*5)
        self.assertAlmostEqual(20*math.log10(result["stop"]), actual, delta=1e-6)

    def test_constants(self):
        nodes = range(-3, 5)
        bounds = [Fraction(math.prod(max(abs(t), abs(1-t)) for t in nodes if t != j),
                           math.factorial(j+3)*math.factorial(4-j)) for j in nodes]
        self.assertLess(sum(bounds), 11)
        self.assertLess(math.prod(Fraction(2*j+1, 2)**2 for j in range(4)), 44)
        self.assertLess(20*math.log10(1.00057/.99943), .01)
        self.assertLess(-20*math.log10(1-.00114), .01)

    def test_every_pair(self):
        for fi, fo in PAIRS:
            with self.subTest(fi=fi, fo=fo):
                setup = self.observe("setup", fi, fo)
                trial = self.observe("grid", fi, fo)
                check(setup, fi, fo, "setup")
                check(trial, fi, fo, "grid")
                self.assertEqual(dict(trial, grid=None), setup)
                p, q = ratio(fi, fo)
                w = max(p, q)
                h = kernel(p, q)
                grid = trial["grid"]
                for ratio_at in (.00007, .412345, .89999999, .9, 1, 1.0000001, 1.09971, 1.251257, .999*w, w):
                    f = direct(h, p, ratio_at, 2*w)
                    if ratio_at <= .9:
                        self.assertLessEqual(abs(f-1), grid["pass_bound"])
                    else:
                        self.assertLessEqual(abs(f), grid["stop_bound"])

    def test_complete_small_grid(self):
        h = kernel(1, 2)
        for changed in (False, True):
            taps = perturb(h) if changed else h
            trial = self.observe("grid", 96000, 48000, *(["spike"] if changed else []))
            grid = trial["grid"]
            n = grid["size"]
            points = [direct(taps, 1, k, n) for k in range(n//2+1)]
            for name, low, high, goal in (("pass_error", 0, 9*n//40, 1),
                                           ("pass_extended", 0, 9*n//40+4, 1),
                                           ("stop", n//4, n//2, 0),
                                           ("stop_extended", n//4-3, n//2, 0)):
                maximum = max(abs(z.real-goal)+abs(z.imag) for z in points[low:high+1])
                self.assertAlmostEqual(grid[name], maximum, delta=1e-11)

    def test_errors(self):
        request = b"invalid response request\n"
        pair = b"invalid rate pair\n"
        rate = b"invalid rate\n"
        for args, error in (([], request), (["grid", 44100], request), (["test", 44100, 48000], request),
                            (["grid", 44100, 44100], pair), (["grid", 0, 48000], rate),
                            (["grid", "048000", 44100], rate), (["grid", 44100, 192000], rate),
                            (["setup", 96000, 48000, "spike"], pair), (["grid", 96000, 48000, "--apply"], pair),
                            (["grid", 44100, 48000, "spike"], pair),
                            (["grid", 96000, 48000, "spike", "private-marker"], request)):
            r = self.invoke(*args)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (1, b"", error))
        with open("/dev/full", "wb") as full:
            r = self.invoke("grid", 96000, 48000, stdout=full)
            self.assertEqual((r.returncode, r.stderr), (1, b""))

    def test_interruption(self):
        for mode, kind, status, error in (("setup", "emit", -signal.SIGINT, b""),
                                          ("grid", "emit", -signal.SIGINT, b""),
                                          ("grid", "adaptive", 1, b"canceled by signal 2\n")):
            env = dict(LD_PRELOAD=str(BUILD/"analysis_io.so"), ANALYSIS_FAULT=kind)
            r = self.invoke(mode, 44100, 96000, env=env)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (status, b"", error))

    def test_cost(self):
        cmd = [sys.executable, "-B", Path(__file__).with_name("response_cost.py")]
        if not os.geteuid() or os.path.lexists("/dev/snd"):
            self.skipTest("cost comparison requires an ordinary account without /dev/snd")
        for extra, error in ((["--runs", "3"], b"expected an even number of runs from 2 to 100"),
                             (["--case", "0"], b"expected distinct converter cases in range"),
                             (["--case", "12", "--case", "12"], b"expected distinct converter cases in range")):
            p = subprocess.run([*cmd, *extra], capture_output=True, timeout=10)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
            self.assertTrue(p.stderr.endswith(error+b"\n"), p.stderr)
        p = subprocess.run([*cmd, "--runs", "2", "--case", "3", "--case", "11"],
                           capture_output=True, timeout=180)
        self.assertEqual((p.returncode, p.stderr), (0, b""))
        self.assertNotIn(b"/tmp/", p.stdout)
        self.assertNotIn(str(Path.home()).encode(), p.stdout)
        report = json.loads(p.stdout)
        self.assertEqual(len(report["binary_sha256"]), 64)
        self.assertEqual([item["case"] for item in report["workloads"]], [3, 11])
        self.assertFalse(report["negative"]["grid"]["within_limits"])
        for item in report["workloads"]:
            fi, fo = PAIRS[item["case"]-1]
            check(item["summary"], fi, fo, "grid")
            self.assertEqual(len(item["warmup"]), 2)
            self.assertEqual(len(item["observations"]), 2)
            self.assertEqual(item["interruptions"], 3)
            for i, pair in enumerate(item["warmup"]+item["observations"]):
                self.assertEqual(list(pair), ["control", "trial"][::1 if i%2 == 0 else -1])
                for stats in pair.values():
                    self.assertGreater(stats["peak_kib"], 0)
                    self.assertGreaterEqual(stats["minor_faults"], 0)


if __name__ == "__main__":
    unittest.main()
