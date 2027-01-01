"""Q03 finite reconstructed peak experiment on generated stereo only."""
import cmath
import json
from fractions import Fraction
from functools import lru_cache
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from quality_build import ROOT, build
from peak_reference import peak_interval

FACTORS = {44100: 8, 48000: 4, 88200: 4, 96000: 2}
SCALE = 2**31


@lru_cache(maxsize=18)
def long_peak(samples):
    return max(map(abs, convolution(samples, 32, 48)))


def convolution(samples, factor, radius=16):
    """Independent scatter convolution with phase-normalized symmetric taps."""
    delay = factor*radius
    kernel = []
    for i in range(2*delay+1):
        angle = math.pi*i/delay
        x = math.pi*(i-delay)/factor
        window = .42 - .5*math.cos(angle) + .08*math.cos(2*angle)
        kernel.append(window*math.sin(x)/x if x else 1)
    sums = [math.fsum(kernel[p::factor]) for p in range(factor)]
    out = [0.0]*((len(samples)-1)*factor + len(kernel))
    for n, sample in enumerate(samples):
        for k, h in enumerate(kernel):
            out[n*factor+k] += sample/SCALE*h/sums[k % factor]
    return out


class Peaks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.binary = build(cls.root, "peaks")

    def run_peak(self, rate, samples):
        path = self.root / "synthetic"
        path.write_bytes(b"".join(struct.pack("<ii", x, -x) for x in samples))
        result = subprocess.run([self.binary, "analyze", "pcm", path, str(rate), "S32_LE",
                                 str(len(samples))], capture_output=True, timeout=8)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return json.loads(result.stdout)

    def test_interrupt_during_reconstruction(self):
        source = self.root / "partial"
        raw = bytes(4097*8)
        source.write_bytes(raw)
        env = dict(LD_PRELOAD=str(ROOT/"build/analysis_io.so"), ANALYSIS_FAULT="calculation")
        r = subprocess.run([self.binary, "analyze", "pcm", source, "44100", "S32_LE", "4097"],
                           cwd=self.root, env=env, capture_output=True, timeout=5,
                           stdin=subprocess.DEVNULL)
        self.assertEqual((r.returncode, r.stderr, r.stdout), (1, b"", b""))
        self.assertEqual(source.read_bytes(), raw)

    def test_phase_offset_at_end(self):
        # A quarter-rate cosine offset half a sample, ending at its high pair.
        samples = [round(0.8*SCALE*math.cos((n-30.5)*math.pi/2)) for n in range(32)]
        for rate, factor in FACTORS.items():
            result = self.run_peak(rate, samples)
            self.assertGreater(result["peak"], max(map(abs, samples))/SCALE)
            expected = convolution(samples, factor)
            self.assertAlmostEqual(result["peak"], max(map(abs, expected)), delta=1e-11)
            # Both ends give equal extrema. Check the chosen aligned time.
            index = result["index"] + result["delay"]
            self.assertIn(index, range(len(expected)))
            self.assertAlmostEqual(abs(expected[index]), result["peak"], delta=1e-11)
            # Removing the symmetric beginning leaves one unambiguous end maximum.
            pair = [0]*4095 + samples[-2:]
            self.assertEqual(self.run_peak(rate, pair)["index"], 4095*factor + factor//2)

    def test_quantized_stereo(self):
        # The last two FR words peak between frames while FL stays silent.
        path = self.root / "stereo"
        for fmt, code, bits in (("S16_LE", "h", 16), ("S24_IN32_LE", "i", 24), ("S32_LE", "i", 32)):
            rail = 1 << (bits-1)
            for rate, factor in FACTORS.items():
                for left, right in (([0, 0, 0], [0, rail//2, rail//2]),
                                    ([-rail, 0, 0], [0, 0, 0]),
                                    ([rail-1, 0, 0], [-rail//2, rail//2, 0])):
                    with self.subTest(fmt=fmt, rate=rate, first=left[0]):
                        raw = b"".join(struct.pack("<"+code*2, a, b) for a, b in zip(left, right))
                        path.write_bytes(raw)
                        r = subprocess.run([self.binary, "analyze", "pcm", path, str(rate), fmt, "3"],
                                           capture_output=True, timeout=5)
                        self.assertEqual((r.returncode, r.stderr), (0, b""))
                        self.assertEqual(path.read_bytes(), raw)
                        row = json.loads(r.stdout)
                        self.assertIs(row.get("qualified"), False)
                        for prefix, channel in (("", left), ("right_", right)):
                            reference = convolution([x << (32-bits) for x in channel], factor)
                            peak = max(map(abs, reference))
                            self.assertEqual(row[prefix+"sample_peak"], max(map(abs, channel))/rail)
                            self.assertAlmostEqual(row[prefix+"peak"], peak, delta=1e-11)
                            if not any(channel):
                                self.assertIsNone(row[prefix+"dbtp"])
                                self.assertIsNone(row[prefix+"index"])
                            else:
                                self.assertAlmostEqual(row[prefix+"dbtp"], 20*math.log10(peak), delta=1e-10)
                                index = row[prefix+"index"] + row["delay"]
                                self.assertIn(index, range(len(reference)))
                                self.assertAlmostEqual(abs(reference[index]), peak, delta=1e-11)

    def test_full_impulse_and_phase_grid(self):
        for rate, factor in FACTORS.items():
            for x in ([SCALE-1] + [0]*16, [0]*16 + [-SCALE+1], [SCALE//2]*48,
                      [1, 0, -1], [0]*25, [int(1e7*math.sin(3.08*i)) for i in range(36)]):
                actual = self.run_peak(rate, x)
                self.assertEqual((actual["factor"], actual["delay"]), (factor, 16*factor))
                expected = convolution(x, factor)
                for values, sign in ((actual["left"], 1), (actual["right"], -1)):
                    self.assertEqual(len(values), len(expected))
                    self.assertLess(max(abs(a-sign*b) for a, b in zip(values, expected)), 1e-11)
                self.assertEqual(actual["right_peak"], actual["peak"])
                if not any(x):
                    self.assertIsNone(actual["dbtp"])
                else:
                    self.assertAlmostEqual(actual["dbtp"], 20*math.log10(actual["peak"]), delta=1e-10)
        self.assertEqual(self.run_peak(96000, [0]*8193)["peak"], 0)

    def test_long_summary_and_source_limit(self):
        for rate, factor in FACTORS.items():
            with self.subTest(rate=rate):
                p = self.root / "private-marker"
                p.write_bytes(bytes(8*10*rate))
                command = [self.binary, "analyze", "pcm", p, str(rate), "S32_LE", str(10*rate)]
                ok = subprocess.run(command, env={}, capture_output=True, timeout=30)
                self.assertEqual((ok.returncode, ok.stderr), (0, b""))
                data = json.loads(ok.stdout)
                self.assertEqual((data["left"], data["right"], data["peak"], data["factor"]),
                                 ([], [], 0, factor))
                self.assertLess(len(ok.stdout), 4096)
                self.assertNotIn(b"private-marker", ok.stdout)
                p.write_bytes(bytes(8*(10*rate+1)))
                over = subprocess.run(command[:-1]+[str(10*rate+1)], env={}, capture_output=True, timeout=5)
                self.assertEqual((over.returncode, over.stderr, over.stdout), (1, b"", b""))

    def test_response_grid(self):
        # Descriptive grid only. A sampled limit is neither a continuous
        # bound nor an allowance for under-read. Keep the transition out.
        divisions = 2000
        for rate, factor in FACTORS.items():
            output = self.run_peak(rate, [SCALE//2])
            taps = [2*h for h in output["left"]]
            self.assertEqual(len(taps), 32*factor+1)
            for phase in range(factor):
                self.assertAlmostEqual(math.fsum(taps[phase::factor]), 1, delta=1e-12)

            # Evaluate the emitted impulse, independently of convolution().
            # Compensate for the declared delay and the zero-insertion gain.
            magnitudes = []
            for k in range(divisions*factor//2 + 1):
                angle = -1j * math.tau * k / (divisions*factor)
                value = sum(h*cmath.exp(angle*(n-output["delay"]))
                            for n, h in enumerate(taps)) / factor
                self.assertLess(abs(value.imag), 1e-12)
                magnitudes.append(abs(value))

            # Last contiguous pass point from DC and first contiguous stop
            # point back from output Nyquist. Count every sampled image.
            low, high = 10**(-.01/20), 10**(.01/20)
            last_pass = next(k for k, v in enumerate(magnitudes) if not low <= v <= high) - 1
            first_stop = max(k for k, v in enumerate(magnitudes) if v > 10**(-60/20)) + 1
            self.assertGreaterEqual(last_pass, 2*divisions//5)
            self.assertLessEqual(first_stop, 3*divisions//5)
            self.assertLess(last_pass, divisions//2)
            self.assertGreater(first_stop, divisions//2)
            step = rate/divisions
            print(f"Q03 {rate} Hz, {len(magnitudes)} points every {step:g} Hz, "
                  f"+/-0.01 dB through {last_pass*step:.2f} Hz ({last_pass/divisions:.4f} Fi), "
                  f"<=-60 dB from {first_stop*step:.2f} Hz ({first_stop/divisions:.4f} Fi) "
                  f"to {factor*rate//2} Hz, "
                  f"input Nyquist {20*math.log10(magnitudes[divisions//2]):.6f} dB")

    def test_longer_reference(self):
        # This grid quantifies error only on these synthetic cases.
        cases = []
        for cycles in (.03, .19, .32, .41, .45, .48):
            for phase in (.1, .4, .7):
                x = [round(.8*SCALE*math.sin(math.tau*cycles*i+phase)) for i in range(97)]
                lo, hi = peak_interval(x, 32)
                self.assertGreaterEqual(lo, Fraction(max(map(abs, x)), SCALE))
                self.assertLessEqual(hi-lo, lo/2**24)
                cases.append((x, long_peak(tuple(x)), lo, hi))
        for rate in FACTORS:
            misses = []
            ideal = []
            for x, ref, lo, hi in cases:
                result = self.run_peak(rate, x)
                self.assertIs(result["qualified"], False)
                peak = result["peak"]
                self.assertGreaterEqual(peak, max(map(abs, x))/SCALE)
                self.assertAlmostEqual(peak, max(map(abs, convolution(x, FACTORS[rate]))), delta=1e-11)
                misses.append(20*math.log10(ref/peak))
                ideal.append((20*math.log10(lo/peak), 20*math.log10(hi/peak)))
            print(f"Q03 {rate} Hz, {len(misses)} cases, worst reference minus estimate {max(misses):.6f} dB")
            print(f"Q03 {rate} Hz, maximum ideal minus estimate "
                  f"[{max(a for a, _ in ideal):.9f}, {max(b for _, b in ideal):.9f}] dB")

    def test_analytic_peaks(self):
        # Centering these even-length vectors gives a constant-sign
        # spectrum. The triangle inequality is tight at m-1/2.
        for bits in (16, 24, 32):
            rail = 1 << (bits-1)
            for m in (1, 3, 32, 64):
                for a in (1, -rail//4):
                    half = [a*(-1)**j for j in range(m)]
                    channel = half[::-1]+half
                    lo, hi = peak_interval(channel, bits)
                    harmonic = sum(Fraction(1, 2*j+1) for j in range(m))
                    # Independent decimal bracket for pi, distinct from
                    # the reference's alternating arctangent series.
                    pi = 3141592653589793238462643383279
                    numerator = 4*abs(a)*harmonic*10**30/rail
                    self.assertLessEqual(lo, numerator/(pi+1))
                    self.assertGreaterEqual(hi, numerator/pi)
                    self.assertLessEqual(hi-lo, Fraction(abs(a), rail << 24))
            for x in (-rail, rail-1, 0):
                target = Fraction(abs(x), rail)
                lo, hi = peak_interval([0, x, 0], bits)
                self.assertLessEqual(lo, target)
                self.assertGreaterEqual(hi, target)
                self.assertLessEqual(hi-lo, target/2**24)

    def test_ideal_tails_and_limits(self):
        # Opposite half-scale words stay within half scale between
        # samples. The large extrema lie outside the two sample times.
        bounds = []
        for x in ([16384, -16384], [-16384, 16384], [0, 0, 16384, -16384, 0]):
            lo, hi = peak_interval(x, 16)
            self.assertGreater(lo, Fraction(54, 100))
            self.assertLessEqual(hi-lo, Fraction(1, 2**25))
            bounds.append((lo, hi))
        self.assertLessEqual(max(a for a, _ in bounds), min(b for _, b in bounds))
        for values, bits in (([], 16), ([0]*129, 32), ([True], 16), ([0.5], 16),
                             ([32768], 16), ([-8388609], 24), ([0], 8)):
            with self.assertRaisesRegex(ValueError, "^invalid peak vector$"):
                peak_interval(values, bits)
        with self.assertRaisesRegex(ArithmeticError, "^peak budget exhausted$"):
            peak_interval([1, -1], 16, budget=1)
        for budget in (True, 0, 16385):
            with self.assertRaisesRegex(ValueError, "^invalid peak budget$"):
                peak_interval([0], 16, budget=budget)


if __name__ == "__main__":
    unittest.main()
