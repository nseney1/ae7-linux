"""Device-free Q04 experiment. Only locally generated synthetic stereo."""
import cmath
from decimal import Decimal, localcontext
import json
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from quality_build import build
from resample import direct, kernel, ratio


RATE = 48000
HOP = RATE // 10
# Fixed in advance for this independent arithmetic comparison, in LU.
LIMIT = 1e-8


def signal(*segments):
    """Duration in hops and independent signed peak levels on two channels."""
    raw = bytearray()
    for hops, left, right in segments:
        for n in range(hops * HOP):
            angle = 2 * math.pi * n / RATE
            raw.extend(struct.pack("<hh", round(left * math.sin(angle * 1000)),
                                  round(right * math.cos(angle * 370))))
    return raw


def filtered(samples, b0, b1, b2, a1, a2):
    # Direct form I, independently from the Blood transposed sections.
    x1 = x2 = y1 = y2 = 0.
    for x in samples:
        y = b0*x + b1*x1 + b2*x2 - a1*y1 - a2*y2
        yield y
        x1, x2, y1, y2 = x, x1, y, y1


# ITU-R BS.1770-6 Annex 1 Tables 1 and 2 at 48 kHz.
SECTIONS = ((1.53512485958697, -2.69169618940638, 1.19839281085285,
             -1.69065929318241, 0.73248077421585), (1., -2., 1., -1.99004745483398, 0.99007225036621))


def remap(section):
    """Substitute z48^-1 = (a+z44^-1)/(1+a*z44^-1), normalize the denominator."""
    with localcontext() as ctx:
        ctx.prec = 48
        a = Decimal(48000-44100)/(48000+44100)
        def sub(x, y, z):
            x, y, z = map(Decimal, map(str, (x, y, z)))
            return (x+y*a+z*a*a, 2*a*(x+z)+y*(1+a*a), x*a*a+y*a+z)
        numerator = sub(*section[:3])
        denominator = sub(1, *section[3:])
        return tuple(float(v/denominator[0]) for v in numerator + denominator[1:])


def weighted(samples, rate):
    shelf, high = SECTIONS if rate == 48000 else tuple(map(remap, SECTIONS))
    return filtered(filtered(samples, *shelf), *high)


def level(power):
    return -0.691 + 10 * math.log10(power) if power else None


def reference(raw, rate=RATE):
    frames = list(struct.iter_unpack("<hh", raw))
    if rate > RATE:
        p, q = ratio(rate, RATE)
        taps = kernel(p, q)
        def converted(channel):
            values = [pair[channel] << 16 for pair in frames]
            return direct(values, p, q, taps) if any(values) else [0.] * ((len(values)*p+q-1)//q)
        left = weighted(converted(0), RATE)
        right = weighted(converted(1), RATE)
    else:
        left = weighted((x / 32768 for x, _ in frames), rate)
        right = weighted((y / 32768 for _, y in frames), rate)
    power = [x*x + y*y for x, y in zip(left, right)]
    hop = min(rate, RATE)//10
    end = min(len(power), (len(frames)*10//rate)*hop)

    def windows(width):
        return [math.fsum(power[i:i+width]) / width
                for i in range(0, end - width + 1, hop)]

    def gate(values, spread):
        def keep(p, boundary):
            if not p:
                return False
            return level(p) >= boundary if spread else level(p) > boundary
        absolute = [p for p in values if keep(p, -70)]
        if not absolute:
            return 0, 0, None
        threshold = level(math.fsum(absolute)/len(absolute)) - (20 if spread else 10)
        passed = [p for p in absolute if keep(p, threshold)]
        if spread:
            values = sorted(map(level, passed))
            def quantile(q):
                return values[math.floor(q*(len(values)-1) + 0.5)]
            reading = quantile(.95) - quantile(.10) if len(values) > 1 else None
        else:
            reading = level(math.fsum(passed) / len(passed))
        return len(absolute), len(passed), reading

    blocks, long = windows(4*hop), windows(30*hop)
    return dict(integrated=gate(blocks, False), lra=gate(long, True),
                momentary=level(blocks[-1]) if blocks else None,
                short_term=level(long[-1]) if long else None)


class Loudness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        work = tempfile.TemporaryDirectory()
        cls.addClassCleanup(work.cleanup)
        cls.root = Path(work.name)
        cls.binary = build(cls.root, "loudness")

    def invoke(self, *args, rejected=False):
        result = subprocess.run([self.binary, *map(str, args)], cwd=self.root, env={},
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
        if rejected:
            self.assertEqual((result.returncode, result.stderr, result.stdout), (1, b"", b""))
            return
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return json.loads(result.stdout)

    def measure(self, raw, rate=RATE):
        sample = self.root / "synthetic.raw"
        sample.write_bytes(raw)
        result = self.invoke("analyze", "pcm", sample, rate, "S16_LE", len(raw)//4)
        self.assertEqual(sample.read_bytes(), raw)
        return result

    def test_first_complete_window(self):
        short = self.measure(bytes(19152 * 4))
        exact = self.measure(bytes(19200 * 4))
        self.assertEqual([short.get("blocks"), exact.get("blocks")], [0, 1])

    def test_source_duration(self):
        for rate in (44100, 48000, 88200, 96000):
            for hops in (4, 5, 30):
                for delta in (-1, 0, 1):
                    n = hops*rate//10 + delta
                    done = hops - int(delta < 0)
                    expected = [max(0, done-3), max(0, done-29)]
                    self.assertEqual(self.invoke("grid", rate, n), expected)
                    out = self.measure(bytes(n*4), rate)
                    self.assertEqual([out["blocks"], out["short_blocks"]], expected)
                    self.assertEqual(out["end_frame"], done*(min(rate, RATE)//10) if expected[0] else 0)
                    for name, count in zip(("integrated", "lra"), expected):
                        self.assertIsNone(out[name]["value"])
                        self.assertEqual(out[name]["reason"], "below gate" if count else "too short")
                    for name, count in zip(("momentary", "short_term"), expected):
                        self.assertIsNone(out[name]["value"])
                        self.assertEqual(out[name]["reason"], "silence" if count else "too short")

    def test_rate_response(self):
        def gain(rate, hz):
            z = cmath.exp(-2j*math.pi*hz/rate)
            sections = SECTIONS if rate == RATE else map(remap, SECTIONS)
            return 20*math.log10(abs(math.prod((a+b*z+c*z*z)/(1+d*z+e*z*z)
                                               for a, b, c, d, e in sections)))
        error = max(abs(gain(44100, f)-gain(RATE, f)) for f in range(10, 20001, 10))
        self.assertLess(error, .01)
        print(f"Q04 44.1 vs 48 kHz analytic grid maximum {error:.6g} dB")
        for rate in (44100, 88200, 96000):
            n = rate//2
            raw = b"".join(struct.pack("<hh", round(5000*math.sin(2*math.pi*i*1000/rate)), 0)
                           for i in range(n))
            result = self.measure(raw, rate)
            self.assertIn(str(rate), result["scope"])
            expected = reference(raw, rate)
            delta = abs(result["integrated"]["value"] - expected["integrated"][2])
            self.assertLess(delta, LIMIT)
            self.assertAlmostEqual(result["momentary"]["value"], expected["momentary"], delta=LIMIT)
            print(f"Q04 {rate} Hz 1 kHz integrated error {delta:.6g} LU")
            if rate > RATE:
                ultrasonic = b"".join(struct.pack("<hh", 0, round(20000*math.sin(math.pi*i/n)**2
                                             * math.sin(2*math.pi*i*30000/rate))) for i in range(n))
                high = self.measure(ultrasonic, rate)
                self.assertEqual(high["integrated"]["reason"], "below gate")
                print(f'Q04 {rate} Hz 30 kHz tapered final window {high["momentary"]["value"]:.4f} LKFS')

    def test_gate_edges(self):
        # Exact integer power units with the absolute cutoff at 10.
        for delta in (-1, 0, 1):
            out = self.invoke("gates", 10 + delta)
            self.assertEqual(out["integrated"]["absolute"], int(delta > 0))
            self.assertEqual(out["lra"]["absolute"], int(delta >= 0))
            # Pair mean is 1000 for integrated, 10000 for range.
            for key, high, keep in (("integrated", 1900, delta > 0),
                                    ("lra", 19900, delta >= 0)):
                results = self.invoke("gates", 100 + delta, high - delta)
                self.assertEqual(results[key]["used"], 1 + int(keep))
        # A half-index must round up at the 95th percentile.
        result = self.invoke("gates", *range(200, 211))
        self.assertAlmostEqual(result["lra"]["value"], 10*math.log10(210/201), delta=LIMIT)

    def test_uncertain_absolute_threshold(self):
        # Two impulses with unequal remaining filter tails put the combined
        # power within 1e-9 relative of the gate. Leave membership unresolved.
        raw = bytearray(19200*4)
        struct.pack_into("<h", raw, (19200-51)*4, 31)
        struct.pack_into("<h", raw, (19200-218)*4 + 2, 1000)
        self.assertAlmostEqual(reference(raw)["momentary"], -70, delta=LIMIT)
        result = self.measure(raw)["integrated"]
        self.assertEqual((result["value"], result["reason"]), (None, "unresolved gate"))

    def test_oracle(self):
        worst = 0.
        for raw in (signal((4, 0, 6000)), signal((30, 22000, 0)),
                    signal((31, 11000, -11000)), signal((32, 0, 0), (32, 2, 0)),
                    signal((20, 10, 1), (40, 19000, 10000), (40, 0, 900)),
                    signal((31, 300, 0), (31, 0, 28721)) + struct.pack("<hh", 32767, -32768)):
            out = self.measure(raw)
            self.assertEqual(out["scope"], "BS.1770-6 stereo 48000 experiment")
            self.assertFalse(out["stable_lra"])
            for name, expected in reference(raw).items():
                metric = out[name]
                if isinstance(expected, tuple):
                    first, final, expected = expected
                    self.assertEqual((metric["absolute"], metric["used"]), (first, final))
                if expected is None:
                    self.assertIsNone(metric["value"])
                    self.assertTrue(metric["reason"])
                else:
                    self.assertEqual(metric["reason"], "")
                    self.assertAlmostEqual(metric["value"], expected, delta=LIMIT)
                    worst = max(worst, abs(metric["value"] - expected))
        print(f"48 kHz stereo segment experiment, maximum observed difference {worst:.6g} LU")

    def test_refusals(self):
        sample = self.root / "generated"
        sample.write_bytes(bytes(4))
        for rate in (32000, 192000):
            self.invoke("analyze", "pcm", sample, rate, "S16_LE", 1, rejected=True)
        self.invoke("analyze", "pcm", sample, RATE, "S16_LE", 1, "--apply", rejected=True)
        self.invoke("analyze", "pcm", sample, RATE, "S16_LE", 2, rejected=True)
        for args in ((), ("gates",), ("gates", "-1"), ("grid", 0, 1), ("grid", 48000, 480001)):
            self.invoke(*args, rejected=True)


if __name__ == "__main__":
    unittest.main()
