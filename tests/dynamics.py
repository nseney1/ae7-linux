"""Q09. Synthetic linked gain, lookahead and refusal checks, no live path."""
import json
import math
from fractions import Fraction
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

import lookahead
from peaks import FACTORS, convolution
from peak_reference import peak_interval
from quality_build import build


def check_ceiling(words, ceiling, measured):
    """Negative controls only. No measured allowance exists for protection."""
    if max(map(abs, words))/32768 > ceiling:
        raise ValueError("integer overshoot")
    if max(measured["peak"], measured["right_peak"]) > ceiling:
        raise ValueError("reconstructed overshoot")
    # Separately challenge the measured finite filter with an ideal model.
    # Even a narrow interval cannot qualify a protective allowance.
    bounds = [peak_interval(words[i::2], 16) for i in (0, 1)]
    if max(lo for lo, _ in bounds) > ceiling:
        raise ValueError("ideal overshoot")
    if max(hi for _, hi in bounds) > ceiling:
        raise ValueError("unresolved ideal peak")
    raise ValueError("unqualified allowance")


def component(values, index):
    """Complex one-sided coefficient over a complete generated period."""
    step = math.tau*index/len(values)
    real = math.fsum(x*math.cos(step*i) for i, x in enumerate(values))
    imag = math.fsum(x*math.sin(step*i) for i, x in enumerate(values))
    return 2*complex(real, -imag)/len(values)


def probe(factor, bins=(79,)):
    """Sample the analytic periodic stimulus directly. No interpolation."""
    n = 240*factor
    return [(.8*math.fsum(math.cos(math.tau*k*j/n) for k in bins)/len(bins), 0.)
            for j in range(n)]


def instantaneous(sample):
    # Closed form for T=-20, W=6, ratio=4 and instantaneous smoothing.
    if sample == 0:
        return 0.
    x = abs(sample)/.1
    if x <= 10**(-3/20):
        return sample
    if x >= 10**(3/20):
        return math.copysign(.1*x**.25, sample)
    return sample*10**(-((20*math.log10(x)+3)**2)/320)


class Dynamics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.binary = build(cls.root, "dynamics")
        for name in ("export", "peaks"):
            base = cls.root / name
            base.mkdir()
            setattr(cls, name, build(base, name))

    def quantize(self, mode, values):
        result = subprocess.run([self.export, mode, *map(str, values)], cwd=self.root, env={},
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return list(map(int, result.stdout.split()))

    def measure(self, words, rate=48000):
        source = self.root / "final"
        raw = struct.pack(f"<{len(words)}h", *words)
        source.write_bytes(raw)
        r = subprocess.run([self.peaks, "analyze", "pcm", source, str(rate), "S16_LE",
                            str(len(words)//2)], cwd=self.root, env={},
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
        self.assertEqual((r.returncode, r.stderr), (0, b""))
        self.assertEqual(source.read_bytes(), raw)
        row = json.loads(r.stdout)
        self.assertIs(row["qualified"], False)
        self.assertEqual(row["factor"], FACTORS[rate])
        for i, field in enumerate(("peak", "right_peak")):
            ref = convolution([x << 16 for x in words[i::2]], FACTORS[rate])
            self.assertAlmostEqual(row[field], max(map(abs, ref)), delta=1e-11)
        return row

    def trial(self, samples, settings=("compress", -20, 4, 6, 0, 0, 0), error=""):
        flat = [x for pair in samples for x in pair]
        result = subprocess.run([self.binary, *map(str, settings), *map(str, flat)],
                                cwd=self.root, env={}, stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, timeout=5)
        self.assertEqual((result.returncode, result.stderr), (int(bool(error)), error))
        if error:
            self.assertEqual(result.stdout, "")
            return
        rows = json.loads(result.stdout)
        self.assertEqual(len(rows), 4*len(samples))
        return [rows[n:n+4] for n in range(0, len(rows), 4)]

    def test_linked_transient(self):
        control = (.01, -.02)
        peak = (10**(-8/20), -.02)
        rows = self.trial([control, peak, control])
        self.assertAlmostEqual(rows[1][0], -9, delta=1e-10)
        for i in range(2):
            self.assertAlmostEqual(rows[1][i+1], peak[i]*10**(-9/20), delta=1e-12)
        self.assertEqual(rows[0][1:3], list(control))
        self.assertEqual(rows[2], rows[0])

    def test_knee_and_fixed_attenuation(self):
        levels = [-23, -20, -17, -8]
        samples = [(0, -10**(x/20)) for x in levels]
        for width, expected in ((0, [0, 0, -2.25, -9]), (6, [0, -.5625, -2.25, -9])):
            out = self.trial(samples, ("compress", -20, 4, width, 0, 0, 0))
            for row, gain in zip(out, expected):
                self.assertAlmostEqual(row[0], gain, delta=1e-10)
        for db in (-6, 0):
            for row, pair in zip(self.trial(samples, ("fixed", db, 1, 0, 0, 0, 0)), samples):
                self.assertEqual(row[0], db)
                self.assertAlmostEqual(row[2], pair[1] * 10**(db/20), delta=1e-12)

    def test_attack_release_and_partial_block(self):
        samples = [(0, 0)]*31 + [(0, -1)]*19 + [(0, 0)]*72
        samples += [(.8*math.sin(i*math.tau/600), -.01) for i in range(601)]
        rows = self.trial(samples, ("compress", -18, 3, 0, .001, .01, 0))
        gain = worst = 0.
        for (left, right), row in zip(samples, rows):
            peak = max(abs(left), abs(right))
            target = -2/3 * max(0, 20*math.log10(peak)+18) if peak else 0
            tau = .001 if target < gain else .01
            gain += -math.expm1(-1/(48000*tau)) * (target-gain)
            worst = max(worst, abs(row[0] - gain))
            for actual, dry in zip(row[1:3], (left, right)):
                self.assertAlmostEqual(actual, dry*10**(gain/20), delta=1e-12)
        self.assertLess(worst, 1e-10)
        print(f"Q09, {len(rows)} frames, maximum gain difference {worst:.6g} dB")

    def test_alias_probe(self):
        # Over exactly 5 ms at 48 kHz, the 15.8 kHz tone's third harmonic
        # folds onto bin 3. Compare ideal periodic baseband coefficients,
        # retaining the failed base-rate control and its original threshold.
        targets = {}
        for factor in (64, 128):
            ref = [instantaneous(x) for x, _ in probe(factor)]
            targets[factor] = [component(ref, k) for k in (3, 79)]
        for a, b in zip(targets[64], targets[128], strict=True):
            self.assertLess(abs(a-b), 1e-8)
        for factor in (1, 2, 4, 8):
            samples = probe(factor)
            self.assertLess(abs(component([x for x, _ in samples], 3)), 1e-12)
            out = self.trial(samples)
            for row, (x, _) in zip(out, samples, strict=True):
                self.assertAlmostEqual(row[1], instantaneous(x), delta=1e-12)
                self.assertEqual(row[2], 0)
            values = [r[1] for r in out]
            amplitude, fundamental = (component(values, k) for k in (3, 79))
            self.assertLess(abs(fundamental-targets[128][1]), 1e-6)
            if factor == 1:
                self.assertGreater(abs(amplitude), .04)
            else:
                self.assertLess(abs(amplitude), 1e-5)
                self.assertLess(abs(amplitude-targets[128][0]), 1e-5)
            print(f"Q09 grid {factor}x, 600 Hz {abs(amplitude):.12g}, 15800 Hz {abs(fundamental):.12g}")
        print("Q09 finer grids at 600 Hz", *(abs(t[0]) for t in targets.values()))

    def test_harmonics_and_intermodulation(self):
        samples = probe(1, (19, 29))
        dry = [x for x, _ in samples]
        wet = [row[1] for row in self.trial(samples)]
        independent = [instantaneous(x) for x in dry]
        for k in (9, 39, 57, 87, 67, 77):
            self.assertLess(abs(component(dry, k)), 1e-12)
            product = component(wet, k)
            self.assertGreater(abs(product), .001)
            self.assertLess(abs(product-component(independent, k)), 1e-12)
            print(f"Q09 {k*200} Hz product {abs(product):.9g}")

    def test_linked_modulation(self):
        # FL bass affects FR through the common gain. Evaluate one
        # full 50 Hz period after the first cycle, including its state.
        samples = [(.8*math.sin(math.tau*i/960), .01*math.cos(math.tau*i/48)) for i in range(1920)]
        settings = ("compress", -20, 4, 6, .001, .01, 0)
        rows = self.trial(samples, settings)
        quiet = self.trial([(0., r) for _, r in samples], settings)
        self.assertEqual([r[2] for r in quiet], [r for _, r in samples])
        gain = 0.
        expected = []
        for (l, r), row in zip(samples, rows, strict=True):
            p = max(abs(l), abs(r))
            target = 20*math.log10(instantaneous(p)/p) if p else 0.
            gain += -math.expm1(-1/(48 if target < gain else 480))*(target-gain)
            expected.append(r*10**(gain/20))
            self.assertAlmostEqual(row[1]*r, row[2]*l, delta=1e-15)
            self.assertAlmostEqual(row[2], expected[-1], delta=1e-12)
        control = [row[2] for row in quiet[960:]]
        output = [row[2] for row in rows[960:]]
        for k in (18, 22):
            self.assertLess(abs(component(control, k)), 1e-12)
            sideband = component(output, k)
            self.assertGreater(abs(sideband), 1e-7)
            self.assertLess(abs(sideband-component(expected[960:], k)), 1e-12)
            print(f"Q09 {k*50} Hz linked sideband {abs(sideband):.9g}")

    def test_inclusive_lookahead(self):
        samples = [(0., i/1024) for i in range(257)] + [(-1., 0.)]*2
        samples += [(0., -i/1024) for i in reversed(range(257))] + [(0., 0.), (.75, 0.)]
        for delay in (0, 1, 32, 480):
            out = self.trial(samples, ("compress", -12, 1, 0, 0, 0, delay))
            for n, row in enumerate(out):
                self.assertEqual(row[1:3], list(samples[n]))
                expected = max(abs(x) for pair in samples[n:n+delay+1] for x in pair)
                self.assertEqual(row[3], expected)

    def test_window_compare(self):
        # A full detector reaches the last peak exactly at the right edge.
        raw = bytes(480*8) + struct.pack("<ii", 0, -2**31)
        (self.root/"source").write_bytes(raw)
        (self.root/"oracle").write_bytes(struct.pack("<ii", -2**31, 0)*481)
        child = subprocess.run([self.binary, "windows", "direct", "481", "480", "32"],
                               cwd=self.root, env={}, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=5)
        self.assertEqual((child.returncode, child.stderr), (0, b""))
        self.assertEqual(json.loads(child.stdout)["verified"], 481)

    def windows(self, args, error="", fault=""):
        env = {} if not fault else dict(LD_PRELOAD=str(lookahead.BUILD/"analysis_io.so"), ANALYSIS_FAULT=fault)
        r = subprocess.run([self.binary, "windows", *map(str, args)], cwd=self.root, env=env,
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=5, text=True)
        self.assertEqual((r.returncode, r.stderr), (int(bool(error)), error))
        if error:
            self.assertEqual(r.stdout, "")
        else:
            return json.loads(r.stdout)

    def test_window_costs(self):
        for case in ("tied", "pulse", "rise", "fall", "burst", "dense", "zero"):
            for n, delay, period in ((1, 480, 32), (65, 0, 32), (129, 1, 64), (407, 31, 128),
                                     (4097, 480, 32), (1001, 479, 64)):
                raw, oracle, peaks = lookahead.prepare(self.root, lookahead.stimulus(case, n), delay)
                for method in lookahead.METHODS:
                    with self.subTest(case=case, n=n, method=method):
                        out = self.windows([method, n, delay, period])
                        self.assertEqual(out, lookahead.summary(method, peaks, delay, period))
                        if method == "bounded":
                            self.assertLessEqual(out["max_update"], 4)
                            self.assertLessEqual(out["max_period"], 4*period)
                self.assertEqual((self.root/"source").read_bytes(), raw)
                self.assertEqual((self.root/"oracle").read_bytes(), oracle)

    def test_every_bounded_delay(self):
        for delay in range(481):
            with self.subTest(delay=delay):
                frames = 3*(delay+1)+7
                _, _, peaks = lookahead.prepare(self.root, lookahead.stimulus("dense", frames), delay)
                out = self.windows(["bounded", frames, delay, 32])
                self.assertEqual(out, lookahead.summary("bounded", peaks, delay, 32))
                self.assertLessEqual(out["max_update"], 4)

    def test_expiry_at_period_boundary(self):
        # Input tick 512 starts a new period. Its window must omit the
        # peak at 31, keep the lower peak at 32, and see the final one.
        frames = [(0, 0)]*1025
        frames[31], frames[32], frames[-1] = (-2**31, 0), (0, 1), (0, 2**31-1)
        _, oracle, peaks = lookahead.prepare(self.root, frames, 480)
        self.assertEqual(struct.unpack_from("<iiiiii", oracle, 31*8), (-2**31, 0, -1, 0, 0, 0))
        for period in (32, 64, 128):
            for method in lookahead.METHODS:
                out = self.windows([method, len(frames), 480, period])
                self.assertEqual(out, lookahead.summary(method, peaks, 480, period))

    def test_window_rejections(self):
        for args in ([], ["other", 10, 1, 32], ["direct", 10, "00", 32], ["block", 0, 5, 32],
                     ["deque", 1, 481, 32], ["direct", 1, 1, 0], ["bounded", 1, 1, 1025],
                     ["bounded", 960001, 0, 32], ["block", 5, 5, 32, "live"]):
            self.windows(args, "invalid window\n")
        _, oracle, _ = lookahead.prepare(self.root, lookahead.stimulus("dense", 4097), 480)
        for method in lookahead.METHODS:
            args = [method, 4097, 480, 32]
            (self.root/"oracle").write_bytes(oracle)
            for fault in ("interrupt", "calculation"):
                self.windows(args, "canceled by signal 2\n", fault=fault)
            for i in (0, len(oracle)-8, len(oracle)-4):
                (self.root/"oracle").write_bytes(oracle[:i]+bytes([oracle[i]^1])+oracle[i+1:])
                self.windows(args, "window mismatch\n")
            (self.root/"oracle").write_bytes(oracle[:-1])
            self.windows(args, "PCM source size must be 32776 bytes\n")

    def test_window_profile(self):
        rows = lookahead.profile(self.binary, self.root, 2, "burst", 4097, 480, 32, ["bounded"])
        self.assertEqual(len(rows[0]["observations"]), 2)
        for name in ("control", "trial"):
            self.assertGreater(rows[0][name]["peak_kib"], 0)

    def test_no_gain_or_automatic_target(self):
        for config in (("fixed", 1, 1, 0, 0, 0, 0), ("compress", -20, .5, 6, 0, 0, 0),
                       ("compress", -20, 4, -1, 0, 0, 0), ("compress", -20, 4, 6, -1, 0, 0),
                       ("compress", -20, 4, 6, 0, -1, 0), ("compress", -20, 4, 6, 0, 0, 481),
                       ("compress", "NaN", 4, 6, 0, 0, 0), ("compress", -20, "inf", 6, 0, 0, 0)):
            self.trial([(0., 0.)], config, "settings\n")
        self.trial([(.5, 0.)], ("normalize", -23, -30, 0, 0, 0, 0), "normalization unavailable\n")
        self.trial([(0., 0.)], ("normalize", -23, -40, 0, 0, 0, 0), "normalization unavailable\n")
        self.trial([(1.1, 0)], error="sample\n")
        self.trial([], error="shape\n")

    def test_negative_ceiling_controls(self):
        # Only Q10's in-memory rounding operation. Never enter file export.
        for signal, ceiling, refusal in (
                ([(.5, 0.)], .6, "unqualified allowance"),
                ([(1000.6/32768, 0.)], 1000.8/32768, "integer overshoot"),
                ([(0., .5), (0., .5)], .55, "reconstructed overshoot")):
            rows = self.trial(signal, ("compress", -12, 1, 0, 0, 0, 0))
            values = [v*32768 for row in rows for v in row[1:3]]
            self.assertLess(max(map(abs, values))/32768, ceiling)
            words = self.quantize("round", values)
            self.assertEqual(words, list(map(round, values)))
            row = self.measure(words)
            with self.assertRaisesRegex(ValueError, "^"+refusal+"$"):
                check_ceiling(words, ceiling, row)

    def test_finite_filter_miss(self):
        # An independent ideal sinc model can disprove a proposed ceiling
        # even when both the sample and the discrete FIR estimates fit.
        half = [8192*(-1)**i for i in range(32)]
        for channel, limit in (([16384, 16384], .635),
                               ([16384, -16384], .539),
                               (half[::-1] + half, .75)):
            with self.subTest(length=len(channel), limit=limit):
                estimate = max(map(abs, convolution([x << 16 for x in channel], 4)))
                self.assertLess(estimate, limit)
                for side in (0, 1):
                    words = [0]*(2*len(channel))
                    words[side::2] = channel
                    row = self.measure(words)
                    with self.assertRaisesRegex(ValueError, "^ideal overshoot$"):
                        check_ceiling(words, limit, row)

    def test_final_words(self):
        # Unity at 48 kHz. Separately interpret each resulting integer
        # fixture at each Q03 rate. No export sink or real-time chain.
        half = [8192*(-1)**j for j in range(32)]
        mirror = [(x, 0) for x in half[::-1]+half]
        tie = Fraction(636610, 1000000)
        self.assertLess(peak_interval([32767 << 7]*2, 24)[1], tie)
        self.assertGreater(peak_interval([16384]*2, 16)[0], tie)
        for mode, counts, expected, limit in (
                ("round", [(0, 16383.5)]*2, [0, 16384]*2, tie),
                ("round", [(16384, 0), (-16384, 0)], [16384, 0, -16384, 0], .539),
                ("round", mirror, [x for pair in mirror for x in pair], .75),
                ("tpdf", [(0, 0)]*2, [-1, 0, 0, 1], .5/32768)):
            samples = [(l/32768, r/32768) for l, r in counts]
            rows = self.trial(samples, ("fixed", 0, 1, 0, 0, 0, 0))
            dry = [v*32768 for row in rows for v in row[1:3]]
            self.assertEqual(dry, [v for pair in counts for v in pair])
            words = self.quantize(mode, dry)
            self.assertEqual(words, expected)
            for rate in FACTORS:
                with self.subTest(rate=rate, limit=limit):
                    row = self.measure(words, rate)
                    refusal = "ideal overshoot"
                    if mode == "tpdf":
                        refusal = "integer overshoot"
                    elif limit == .539 and rate == 44100:
                        refusal = "reconstructed overshoot"
                    with self.assertRaisesRegex(ValueError, "^"+refusal+"$"):
                        check_ceiling(words, limit, row)

    def test_uncertain_peak(self):
        # This rational lies inside the interval for the two-word pair.
        words = [16384, 0, 16384, 0]
        row = self.measure(words)
        with self.assertRaisesRegex(ValueError, "^unresolved ideal peak$"):
            check_ceiling(words, Fraction(63661978, 100000000), row)


if __name__ == "__main__":
    unittest.main()
