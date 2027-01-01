"""Q07 synthetic stereo rate conversion. No assets, output sink or live route."""
from decimal import Decimal, localcontext
from functools import lru_cache
import json
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from quality_build import build

RATES = (44100, 48000, 88200, 96000)
SCALE = 2**31
PAIRS = [(a, b) for a in RATES for b in RATES if a != b]


def ratio(fi, fo):
    g = math.gcd(fi, fo)
    return fo // g, fi // g


@lru_cache(maxsize=16)
def kernel(p, q, radius=160):
    """Prepare taps independently in centered coordinates."""
    width = max(p, q)
    delay = radius * width
    taps = []
    for d in range(-delay, delay + 1):
        x = math.pi * d * .95 / width
        taps.append(math.sin(x)/x * math.cos(math.pi*d/(2*delay))**12 if d else 1)
    sums = [math.fsum(taps[phase::p]) for phase in range(p)]
    return [h / sums[i % p] for i, h in enumerate(taps)]


def db(value):
    return 20*math.log10(max(abs(value), 1e-20))


def response(p, q, taps, ratio):
    # Normalized to the lower Nyquist. Use symmetry about the FIR center.
    d = len(taps)//2
    step = math.pi * ratio / max(p, q)
    return db((taps[d] + 2*math.fsum(h*math.cos(k*step)
                                   for k, h in enumerate(taps[d+1:], 1))) / p)


def direct(samples, p, q, taps):
    """Scalar sum in chronological input order. The time origin includes the crop."""
    d = len(taps) // 2
    for m in range((len(samples)*p+q-1)//q):
        t = d + m*q
        first = max(0, (t-2*d+p-1)//p)
        end = min(len(samples), t//p+1)
        yield math.fsum(samples[k]*taps[t-k*p] for k in range(first, end))/SCALE


class Conversion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.binary = build(cls.root, "resample")

    def convert(self, fi, fo, raw, fmt=None):
        n = len(raw) // (4 if fmt == "S16_LE" else 8)
        (self.root / "source").write_bytes(raw)
        args = [self.binary, str(fi), str(fo), str(n)]
        if fmt is not None:
            args.append(fmt)
        result = subprocess.run(args, cwd=self.root, env={},
                                capture_output=True, timeout=15, stdin=subprocess.DEVNULL)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        actual = json.loads(result.stdout)
        p, q = ratio(fi, fo)
        self.assertEqual((actual["p"], actual["q"], actual["frames"]), (p, q, (n*p+q-1)//q))
        self.assertEqual(actual["delay"], 0 if fi == fo else 160*max(p, q))
        self.assertEqual(actual["tick_hz"], fi*p)
        self.assertEqual(actual["max_lookahead"], max((actual["delay"] + m*q)//p - m*q//p
                                                     for m in range(p)))
        self.assertEqual(actual["taps"], 2*actual["delay"] + 1)
        self.assertEqual(actual["format"], fmt or "S32_LE")
        self.assertEqual((self.root / "source").read_bytes(), raw)
        return actual

    def test_precision_and_clock(self):
        worst = 0.
        for bits, fmt, packed in ((16, "S16_LE", "<hh"), (24, "S24_IN32_LE", "<ii"),
                                  (32, "S32_LE", "<ii")):
            half = 1 << (bits-1)
            frames = [(-half, half-1), (1, 0), (0, -1)] + [(0, 0)]*503 + [(1, 3)]
            raw = b"".join(struct.pack(packed, *frame) for frame in frames)
            for fi in RATES:
                y = self.convert(fi, fi, raw, fmt)
                self.assertEqual(b"".join(struct.pack(packed, round(l*half), round(r*half))
                                          for l, r in zip(y["left"], y["right"], strict=True)), raw)
            for fi, fo in PAIRS:
                p, q = ratio(fi, fo)
                taps = kernel(p, q)
                y = self.convert(fi, fo, raw, fmt)
                for slot, data in zip(("left", "right"), zip(*frames, strict=True), strict=True):
                    # Sum only the nonzero input positions, including
                    # the last low bit beyond the other impulses' support.
                    positions = [(i, value) for i, value in enumerate(data) if value]
                    self.assertEqual(len(y[slot]), y["frames"])
                    for m, actual in enumerate(y[slot]):
                        t = m*q + len(taps)//2
                        expected = math.fsum(x*taps[t-k*p] for k, x in positions
                                             if 0 <= t-k*p < len(taps))/half
                        worst = max(worst, abs(actual-expected))
                        self.assertAlmostEqual(actual, expected, delta=1e-13)
                    self.assertNotEqual(y[slot][-1], 0)
        print(f"Q07 all-width sparse reference worst error {worst:.6g} FS")

    def test_bad_precision(self):
        path = self.root / "source"
        for fmt, data, message in (("S24_IN32_LE", struct.pack("<ii", -8388609, 0),
                                    b"invalid signed 24-bit source sample"),
                                   ("S24_LE", bytes(6), b"invalid PCM format")):
            path.write_bytes(data)
            result = subprocess.run([self.binary, "48000", "44100", "1", fmt], cwd=self.root, env={},
                                    stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"", message + b"\n"))
            self.assertEqual(path.read_bytes(), data)

    def test_boundary_impulse(self):
        raw = bytes(4096 * 8) + struct.pack("<ii", -SCALE, 0)
        result = self.convert(44100, 48000, raw)
        taps = kernel(160, 147)
        delay = len(taps) // 2
        for m, value in enumerate(result["left"]):
            i = delay + m * 147 - 4096 * 160
            self.assertAlmostEqual(value, -taps[i] if 0 <= i < len(taps) else 0, delta=1e-11)
        self.assertEqual(len(result["left"]), result["frames"])
        self.assertEqual(result["right"], [0] * result["frames"])

    def test_equal_rate_identity(self):
        raw = struct.pack("<iiii", -SCALE, SCALE - 1, 2**30 - 1, 2**30)
        for rate in RATES:
            y = self.convert(rate, rate, raw)
            self.assertEqual(b"".join(struct.pack("<ii", round(l*SCALE), round(r*SCALE))
                                      for l, r in zip(y["left"], y["right"], strict=True)), raw)

    def test_direct_every_phase_and_crop(self):
        worst = 0.0
        # Prime length includes steady signal and both zero-extended edges.
        signal = [round(.4*SCALE*(math.sin(.002*i*i)+math.cos(.06*i))) for i in range(521)]
        for fi, fo in PAIRS:
            p, q = ratio(fi, fo)
            taps = kernel(p, q)
            for size in (1, 2, 17, 521):
                raw = b"".join(struct.pack("<ii", x, -x) for x in signal[:size])
                actual = self.convert(fi, fo, raw)
                expected = list(direct(signal[:size], p, q, taps))
                self.assertEqual(len(actual["left"]), len(expected))
                worst = max(worst, max(abs(a-b) for a, b in zip(actual["left"], expected)))
                self.assertEqual(actual["right"], [-x for x in actual["left"]])
            self.assertGreaterEqual(len(expected), p)
            # Check edge, interior and final phase with high precision summation.
            with localcontext() as ctx:
                ctx.prec = 60
                for m in (0, len(expected)//2, len(expected)-1):
                    t = len(taps)//2 + m*q
                    exact = sum(Decimal.from_float(taps[t-k*p])*sample
                                for k, sample in enumerate(signal) if 0 <= t-k*p < len(taps))
                    self.assertAlmostEqual(float(exact/SCALE), actual["left"][m], delta=1e-11)
        print(f"Q07 direct worst error {worst:.3g}")
        self.assertLessEqual(worst, 1e-11)

    def test_duration_and_drift(self):
        for fi in (88200, 96000):
            for hops in (4, 5, 30):
                for delta in (-1, 0, 1):
                    n = fi*hops//10 + delta
                    actual = self.convert(fi, 48000, bytes(8*n))
                    self.assertEqual(actual["complete_hops"], hops - (delta < 0))
        for fi, fo in PAIRS:
            n = fi * 10
            actual = self.convert(fi, fo, bytes(8*(n-1)) + struct.pack("<ii", 0, SCALE//2))
            self.assertEqual(actual["frames"], fo * 10)
            p, q = ratio(fi, fo)
            taps = kernel(p, q)
            i = len(taps)//2 + (fo*10-1)*q - (n-1)*p
            self.assertAlmostEqual(actual["right"][-1], taps[i]/2, delta=1e-11)
            self.assertEqual(actual["left"], [0])

    def test_no_result_after_interruption(self):
        shim = Path(__file__).resolve().parents[1] / "build/analysis_io.so"
        source = self.root / "source"
        for fo in (44100, 96000):
            raw = bytes(96000*8)
            source.write_bytes(raw)
            env = dict(LD_PRELOAD=str(shim), ANALYSIS_FAULT="calculation")
            result = subprocess.run([self.binary, "96000", str(fo), "96000", "S24_IN32_LE"],
                                    cwd=self.root, env=env, stdin=subprocess.DEVNULL,
                                    capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (1, b"", b"canceled by signal 2\n"))
            self.assertEqual(source.read_bytes(), raw)

    def test_pass_edge_and_stopband_grid(self):
        # Grid evidence for the independently prepared normalized kernel.
        ripple = stop = dc = None
        for fi, fo in PAIRS:
            p, q = ratio(fi, fo)
            taps = kernel(p, q)
            levels = [response(p, q, taps, f) for f in (0, .1, .4, .7, .85, .88, .89, .895, .9)]
            upper = max(response(p, q, taps, f) for f in
                        (1, 1.001, 1.002, 1.005, 1.01, 1.02, 1.05, 1.1, 1.5, 2, max(p, q)))
            error, phase = max((abs(db(math.fsum(taps[k::p]))), k) for k in range(p))
            result = (max(levels)-min(levels), upper, error, phase, fi, fo)
            ripple = max(ripple or result, result)
            stop = max(stop or result, result, key=lambda x: x[1])
            dc = max(dc or result, result, key=lambda x: x[2])
        print(f"Q07 grid ripple {ripple[0]:.4g} dB, stop {stop[1]:.4f} dB, "
              f"phase DC {dc[2]:.3g} dB at {dc[3]} ({dc[4]} to {dc[5]})")
        self.assertLessEqual(ripple[0], .01)
        self.assertLessEqual(dc[2], .01)
        self.assertLessEqual(stop[1], -100)

    def test_coherent_tones_and_dc(self):
        residuals, gains, dc = [], [], []
        for fi, fo in PAIRS:
            folded = 100*round((fi+fo)/400)
            tone = fi-folded if fi < fo else folded
            edge = int(.45*min(fi, fo)//100)*100
            # Separate channel for 1/4-scale DC. Coherent 80 ms retained.
            raw = b"".join(struct.pack("<ii", round(SCALE/4*(math.cos(math.tau*tone*i/fi)
                                      + math.sin(math.tau*edge*i/fi))), SCALE//4) for i in range(fi//10))
            result = self.convert(fi, fo, raw)
            y = result["left"][fo//100:-fo//100]
            dc.extend(abs(4*x-1) for x in result["right"][fo//100:-fo//100])
            def level(freq):
                a = math.fsum(x*math.cos(math.tau*freq*i/fo) for i, x in enumerate(y))
                b = math.fsum(x*math.sin(math.tau*freq*i/fo) for i, x in enumerate(y))
                return db(8*math.hypot(a, b)/len(y))
            gains.append(abs(level(edge)))
            residuals.append((level(folded if fi < fo else fo-folded), fi, fo))
        print(f"Q07 coherent worst residual {max(residuals)}, edge deviation {max(gains):.4g} dB, "
              f"DC relative {max(dc):.3g}")
        self.assertLessEqual(max(residuals)[0], -100)
        self.assertLessEqual(max(gains), .01)
        self.assertLessEqual(max(dc), 1e-11)

    def test_longer_design(self):
        for fi, fo in ((44100, 48000), (96000, 48000)):
            p, q = ratio(fi, fo)
            long = kernel(p, q, 192)
            raw = struct.pack("<ii", SCALE//2, 0)*997
            y = self.convert(fi, fo, raw)["left"]
            z = list(direct([SCALE//2]*997, p, q, long))
            print(f"Q07 {fi} to {fo} step peak {max(y):.8f} vs {max(z):.8f}, "
                  f"longer stop edge {response(p, q, long, 1):.3f} dB")
            self.assertAlmostEqual(y[len(y)//2], .5, delta=1e-11)
            self.assertAlmostEqual(z[len(z)//2], .5, delta=1e-11)

    def test_invalid(self):
        for args, message in ((["44100", "96000", "0"], b"invalid PCM frame count (maximum 10 seconds)"),
                              (["44100", "0", "10"], b"invalid rate"),
                              (["96000", "48000", "960001"], b"invalid PCM frame count (maximum 10 seconds)")):
            result = subprocess.run([self.binary, *args], cwd=self.root, env={}, capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"", message+b"\n"))


if __name__ == "__main__":
    unittest.main()
