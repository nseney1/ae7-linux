"""Synthetic scalar filter checks, independent of any mixer or playback route."""
import cmath
import json
import math
from pathlib import Path
import subprocess
import tempfile
import unittest

from peaks import FACTORS, SCALE, convolution
from quality_build import build


# Derive via the normalized analog peaking prototype and bilinear
# substitution at a quarter of the sample rate. Q = 1, midpoint gain 1/2.
def prototype(s):
    a = math.sqrt(0.5)
    return (s*s + a*s + 1) / (s*s + s/a + 1)


def reference(data):
    # Direct form I, unnormalized coefficients, with 64 additional frames.
    a = math.sqrt(0.5)
    output = []
    for n, value in enumerate(data + [0]*64):
        delayed = data[n-2] if 2 <= n < len(data)+2 else 0
        feedback = output[n-2] if n >= 2 else 0
        output.append(((2+a)*value + (2-a)*delayed - (2-1/a)*feedback)/(2+1/a))
    return output


def transform(samples, omega):
    return sum(v*cmath.exp(-1j*omega*n) for n, v in enumerate(samples))


def delay(samples, omega):
    weighted = [n*v for n, v in enumerate(samples)]
    return (transform(weighted, omega) / transform(samples, omega)).real


CASES = {"impulse": [1]+[0]*64, "last": [0]*64+[1], "step": [1]*65,
         "nyquist": [(-1)**i for i in range(65)],
         "aligned": [(-1)**(i//2+1) if i % 2 == 0 else 0 for i in range(64)]+[1],
         "edges": [0]*60+[-1, 1, 1, 1, -1]}


class Filter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = tempfile.TemporaryDirectory()
        cls.addClassCleanup(root.cleanup)
        cls.binary = build(Path(root.name), "filter")

    def trial(self, mode, signal="impulse", rate=48000, slot="FL", error=None):
        result = subprocess.run([self.binary, mode, signal, str(rate), slot],
                                cwd=self.binary.parent, capture_output=True, env={},
                                stdin=subprocess.DEVNULL, timeout=5)
        if error:
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (1, b"", (error + "\n").encode()))
            return
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        output = json.loads(result.stdout)
        self.assertEqual(len(output["left"]), len(output["right"]))
        self.assertEqual(set(output["right" if slot == "FL" else "left"]), {0})
        self.assertLessEqual(output["max_state"], 2)
        self.assertLessEqual(output["tail_energy"], 1e-48)
        return output, output["left" if slot == "FL" else "right"]

    def test_impulse_and_unstable_rounding(self):
        _, actual = self.trial("cut")
        expected = reference([1]+[0]*64)
        self.assertLess(max(abs(x-y) for x, y in zip(actual, expected, strict=True)), 1e-12)
        self.trial("rounded", error="insufficient pole margin")

    def test_transfer_and_delay(self):
        def response(w):
            return prototype(1j*math.tan(w/2))

        for rate in FACTORS:
            row, impulse = self.trial("cut", rate=rate, slot="FR")
            self.assertEqual(row["center_hz"], rate/4)
            a = math.sqrt(0.5)
            self.assertAlmostEqual(row["radius"], math.sqrt((2-1/a)/(2+1/a)), delta=1e-12)
            self.assertLessEqual(row["radius"], 0.5)
            for i in range(129):
                w = math.pi*i/128
                self.assertLess(abs(transform(impulse, w)-response(w)), 1e-11)
                if 0 < i < 128:
                    change = response(w+1e-5)/response(w-1e-5)
                    self.assertAlmostEqual(delay(impulse, w), -cmath.phase(change)/2e-5, delta=1e-7)
            self.assertAlmostEqual(abs(transform(impulse, math.pi/2)), 0.5, delta=1e-12)
            self.assertAlmostEqual(sum(impulse), 1, delta=1e-12)
            self.assertAlmostEqual(sum(y*(-1)**i for i, y in enumerate(impulse)), 1, delta=1e-12)

    def test_transients_and_bounds(self):
        differences = []
        for rate, factor in FACTORS.items():
            for name, data in CASES.items():
                row, y = self.trial("cut", name, rate)
                expected = reference(data)
                differences.extend(abs(a-b) for a, b in zip(y, expected, strict=True))
                decay = reference(data + [0]*128)[len(expected):]
                self.assertTrue(math.isclose(row["tail_energy"], math.fsum(v*v for v in decay),
                                             rel_tol=1e-11))
                sample = max(map(abs, y))
                self.assertLessEqual(sample, row["bound"] + 1e-12)
                if name == "aligned":
                    self.assertAlmostEqual(sample, row["bound"], delta=1e-12)
                    self.assertGreater(sample, 1)
                    crest = sample / math.sqrt(math.fsum(v*v for v in y)/len(y))
                    estimate = max(map(abs, convolution([v*SCALE for v in y], factor)))
                    self.assertGreaterEqual(estimate, sample - 1e-12)
                    print(f"Q08 {rate} Hz aligned peak {sample:.9f} FS, estimated {estimate:.9f}, "
                          f"crest {crest:.6f}, omitted energy {row['tail_energy']:.4g} FS^2")
        self.assertLess(max(differences), 1e-12)
        print(f"Q08 maximum cut sample error {max(differences):.4g} FS")

    def test_unity_attenuation_and_direct_fir(self):
        for rate in FACTORS:
            for name, data in CASES.items():
                self.assertEqual(self.trial("unity", name, rate)[1], data)
                self.assertEqual(self.trial("half", name, rate)[1], [x/2 for x in data])
                row, actual = self.trial("fir", name, rate)
                expected = [0.]*(len(data)+4)
                for i, value in enumerate(data):
                    for j, tap in enumerate((-1, 4, 10, 4, -1)):
                        expected[i+j] += value*tap/16
                self.assertEqual(actual, expected)
                self.assertEqual(row["bound"], 1.25)
                if name == "edges":
                    self.assertEqual(max(actual), row["bound"])
                if name == "impulse":
                    self.assertAlmostEqual(delay(actual, math.pi/3), 2, delta=1e-12)

    def test_closed_domain(self):
        for mode, message in (("nonfinite", "invalid section"), ("overflow", "excessive bound"),
                              ("boost", "invalid filter")):
            self.trial(mode, error=message)
        self.trial("cut", rate=0, error="invalid rate")
        self.trial("cut", slot="other", error="invalid channel")
        self.trial("cut", signal="private-marker", error="invalid signal")


if __name__ == "__main__":
    unittest.main()
