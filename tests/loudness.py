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

from peaks import convolution
from quality_build import ROOT, build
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


def remap(section, rate=44100):
    """Substitute z48^-1 = (a+z^-1)/(1+a*z^-1), normalize the denominator."""
    with localcontext() as ctx:
        ctx.prec = 48
        a = Decimal(48000-rate)/(48000+rate)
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


def native_reference(n, rate, impulses):
    """Scatter a sparse stereo signal, then apply direct-form I sections."""
    # 96 kHz example from BS.1770-6 Annex 1 Attachment 2 Tables 4 and 5.
    sections = ((1.55978397166762, -2.92661847363708, 1.37813638333508,
                 -1.84454902516884, 0.855850906534456),
                (1.00249278122733, -2.00498556245465, 1.00249278122733,
                 -1.99501752926450, 0.995023743619322))
    if rate == 88200:
        sections = [remap(section, rate) for section in SECTIONS]
    taps = []
    for i in range(301):
        phase = math.tau * i / 300
        w = (.35875 - .48829*math.cos(phase) + .14128*math.cos(2*phase)
             - .01168*math.cos(3*phase))
        x = math.pi*(i-150)
        taps.append(w*math.sin(x*48000/rate)/x if x else 48000/rate)
    channels = []
    for side in (0, 1):
        values = [0.] * n
        for pos, pair in impulses:
            for i, h in enumerate(taps, pos-150):
                if 0 <= i < n:
                    values[i] += h*pair[side]/2**31
        channels.append(filtered(filtered(values, *sections[0]), *sections[1]))
    power = [l*l+r*r for l, r in zip(*channels, strict=True)]
    end = (n*10//rate)*(rate//10)
    return level(math.fsum(power[end-rate*4//10:end])/(rate*4//10))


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


def candidate(raw, target):
    """Independent direct-form reading, then decimal scale and ties to even."""
    before = reference(raw)["integrated"]
    if before[-1] is None or before[-1] < target:
        return before, None
    with localcontext() as ctx:
        ctx.prec = 50
        scale = Decimal(10)**((Decimal(str(target))-Decimal(str(before[-1])))/20)
        values = struct.unpack(f"<{len(raw)//2}h", raw)
        table = {x: round(Decimal(x)*scale) for x in set(values)}
        return before, struct.pack(f"<{len(values)}h", *(table[x] for x in values))


def final_peaks(raw):
    frames = list(struct.iter_unpack("<hh", raw))
    sample = max(abs(x) for f in frames for x in f)/32768
    peak = max(max(map(abs, convolution([x << 16 for x in side], 4))) if any(side) else 0
               for side in zip(*frames, strict=True))
    return sample, peak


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

    def measure(self, raw, rate=RATE, fmt="S16_LE", *, native=False):
        sample = self.root / "synthetic.raw"
        sample.write_bytes(raw)
        suffix = ("high-rate",) if native else ()
        result = self.invoke("analyze", "pcm", sample, rate, fmt,
                             len(raw)//(4 if fmt == "S16_LE" else 8), *suffix)
        self.assertEqual(sample.read_bytes(), raw)
        return result

    def test_explicit_lower_target(self):
        raw = signal((4, 16384, 0))
        (self.root/"source").write_bytes(raw)
        _, expected = candidate(raw, -30)
        (self.root/"oracle").write_bytes(expected)
        out = self.invoke("target", "19200", "-30", "0.9", "observe")
        self.assertLess(out["requested_db"], 0)
        self.assertAlmostEqual(out["after"]["value"], -30, delta=.01)
        self.assertEqual(out["reason"], "unqualified allowance")
        self.assertIs(out["qualified"], False)
        self.assertEqual((self.root/"source").read_bytes(), raw)

    def projection(self, raw, target, limit, reason):
        before, expected = candidate(raw, target)
        (self.root/"source").write_bytes(raw)
        # No readable candidate exists for an unavailable or positive gain.
        (self.root/"oracle").write_bytes(expected or b"")
        fields = self.invoke("target", len(raw)//4, target, limit, "observe")
        self.assertEqual(fields.keys(), {"target_lkfs", "limit_fs", "before", "after", "requested_db",
                                        "error_lu", "sample_peak", "estimated_peak", "verified",
                                        "qualified", "reason"})
        self.assertEqual((fields["reason"], fields["target_lkfs"], fields["limit_fs"]),
                         (reason, target, limit))
        self.assertIs(fields["qualified"], False)
        self.assertEqual((self.root/"source").read_bytes(), raw)
        self.assertEqual((self.root/"oracle").read_bytes(), expected or b"")

        def reading(name, value):
            row = fields[name]
            self.assertEqual((row["absolute"], row["used"]), value[:2])
            if value[-1] is None:
                self.assertIsNone(row["value"])
                self.assertTrue(row["reason"])
            else:
                self.assertAlmostEqual(row["value"], value[-1], delta=LIMIT)

        reading("before", before)
        if before[-1] is None:
            self.assertIsNone(fields["requested_db"])
        else:
            self.assertAlmostEqual(fields["requested_db"], target-before[-1], delta=LIMIT)
        if expected is None:
            self.assertEqual(fields["verified"], 0)
            for key in ("after", "error_lu", "sample_peak", "estimated_peak"):
                self.assertIsNone(fields[key])
            return fields
        after = reference(expected)["integrated"]
        reading("after", after)
        self.assertEqual(fields["verified"], len(raw)//4)
        if after[-1] is None:
            self.assertIsNone(fields["error_lu"])
        else:
            self.assertAlmostEqual(fields["error_lu"], after[-1]-target, delta=LIMIT)
        sample, peak = final_peaks(expected)
        self.assertEqual(fields["sample_peak"], sample)
        self.assertAlmostEqual(fields["estimated_peak"], peak, delta=1e-11)
        return fields

    def test_unavailable_targets(self):
        for raw, target, reason in ((bytes(19199*4), -30, "too short"),
                                    (bytes(19200*4), -30, "silence"),
                                    (signal((4, 1, 1)), -30, "below gate"),
                                    (signal((4, 0, 512)), -12, "gain increase"),
                                    (signal((4, 8192, 0)), -90, "no final reading")):
            self.projection(raw, target, 1, reason)

    def test_gate_membership_changes(self):
        raw = signal((5, 16384, 0), (12, 8192, 0))
        out = self.projection(raw, -68, 1, "unqualified allowance")
        self.assertLess(out["after"]["used"], out["before"]["used"])
        self.assertGreater(out["error_lu"], 1)

    def test_unmeasured_last_frames(self):
        # One complete block plus two samples outside the integration grid.
        raw = signal((4, 8192, 0)) + struct.pack("<hhhh", 0, 16384, 0, 16384)
        _, expected = candidate(raw, -25)
        sample, peak = final_peaks(expected)
        self.assertGreater(peak, sample)
        self.projection(raw, -25, (peak+sample)/2, "reconstructed overshoot")
        self.projection(raw, -25, sample/2, "integer overshoot")

    def test_target_binding_and_refusal(self):
        raw = signal((4, 8192, 128))
        _, expected = candidate(raw, -23)
        (self.root/"source").write_bytes(raw)
        oracle = self.root/"oracle"
        args = ["target", "19200", "-23", "1", "observe"]
        for data in (expected[:-1], expected+b"x", expected[:-2]+bytes([expected[-2]^1, expected[-1]])):
            oracle.write_bytes(data)
            self.invoke(*args, rejected=True)
        oracle.write_bytes(expected)
        for index, change in ((1, "019200"), (2, "NaN"), (2, "-121"), (2, "1"),
                              (3, "inf"), (3, "0"), (3, "2"), (4, "apply"), (4, "protect")):
            self.invoke(*args[:index], change, *args[index+1:], rejected=True)
        self.invoke(*args, "again", rejected=True)
        for fault in ("interrupt", "calculation"):
            env = dict(LD_PRELOAD=str(ROOT/"build/analysis_io.so"), ANALYSIS_FAULT=fault)
            r = subprocess.run([self.binary, *args], cwd=self.root, env=env,
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (1, b"", b""))
        self.assertEqual(oracle.read_bytes(), expected)
        self.assertEqual((self.root/"source").read_bytes(), raw)

    def test_low_bit_and_meter_clock(self):
        worst = 0.
        for rate in (44100, 48000, 88200, 96000):
            n = rate//2
            frames = [(-1 if i % 16 < 8 else 1, 0) for i in range(n)]
            control = self.measure(b"".join(struct.pack("<hh", *f) for f in frames), rate)
            for bits, fmt in ((24, "S24_IN32_LE"), (32, "S32_LE")):
                raw = b"".join(struct.pack("<ii", r, l) for l, r in frames)
                out = self.measure(raw, rate, fmt)
                db = 20*math.log10(2**(bits-16))
                error = abs(out["momentary"]["value"] + db - control["momentary"]["value"])
                self.assertLess(error, LIMIT)
                worst = max(worst, error)
                self.assertEqual(out["integrated"]["reason"], "below gate")
                self.assertEqual((out["format"], out["source_frames"], out["measurement_hz"],
                                  out["end_frame"]), (fmt, n, min(rate, RATE), min(rate, RATE)//2))
                self.assertEqual((out["weights"], out["level_units"], out["range_units"]),
                                 ([1, 1], "LKFS", "LU"))
                self.assertEqual(self.measure(raw[:-8], rate, fmt)["blocks"], 1)
                self.assertEqual(self.measure(raw+bytes(8), rate, fmt)["blocks"], 2)
        print(f"Q04 single low bit and swapped channel maximum {worst:.6g} LU")

    def test_lossless_promotion(self):
        for rate in (44100, 48000, 88200, 96000):
            source = [(-32768, 32767), (0, 0), (0, -1), (128, 0)] * (rate//10)
            control = self.measure(b"".join(struct.pack("<hh", *f) for f in source), rate)
            self.assertIsNotNone(control["integrated"]["value"])
            for shift, fmt in ((8, "S24_IN32_LE"), (16, "S32_LE")):
                raw = b"".join(struct.pack("<ii", l << shift, r << shift) for l, r in source)
                self.assertEqual(self.measure(raw, rate, fmt), dict(control, format=fmt))

    def test_wide_refusals_and_interruption(self):
        path = self.root / "synthetic.raw"
        path.write_bytes(struct.pack("<ii", 0, 8388608))
        self.invoke("analyze", "pcm", path, RATE, "S24_IN32_LE", 1, rejected=True)
        for rate in (48000, 96000):
            n = rate//2
            raw = bytes(8*n)
            path.write_bytes(raw)
            for fault in ("interrupt", "calculation"):
                env = dict(LD_PRELOAD=str(ROOT / "build/analysis_io.so"), ANALYSIS_FAULT=fault)
                result = subprocess.run([self.binary, "analyze", "pcm", path, str(rate), "S32_LE", str(n)],
                                        cwd=self.root, env=env, stdin=subprocess.DEVNULL,
                                        capture_output=True, timeout=5)
                self.assertEqual((result.returncode, result.stderr, result.stdout), (1, b"", b""))
                self.assertEqual(path.read_bytes(), raw)

    def test_native_filter(self):
        worst = 0.
        for rate in (88200, 96000):
            for delta in (-1, 0, 1):
                n = rate//2 + delta
                raw = bytearray(8*n)
                # Test both zero extensions and lookahead across a hop.
                impulses = [(0, (2**31-1, -1)), (rate//10-2, (0, -2**31)),
                            (rate//10+1, (2**30, 0)), (n-1, (-2**31, 2**30))]
                for pos, pair in impulses:
                    struct.pack_into("<ii", raw, 8*pos, *pair)
                out = self.measure(raw, rate, "S32_LE", native=True)
                self.assertEqual((out["blocks"], out["measurement_hz"], out["fir_delay"]),
                                 (2-int(delta < 0), rate, 150))
                self.assertIn("high-rate", out["scope"])
                expected = native_reference(n, rate, impulses)
                worst = max(worst, abs(out["momentary"]["value"] - expected))
                self.assertAlmostEqual(out["momentary"]["value"], expected, delta=LIMIT)
        print(f"Q04 native-rate FIR and IIR maximum {worst:.6g} LU")

    def test_high_rate_methods(self):
        for rate in (88200, 96000):
            n = rate//2
            for hz in (1000, 20000, 23000, 24000, 30000):
                raw = b"".join(struct.pack("<ii", round(2**30*math.sin(math.pi*i/n)**2
                                          *math.cos(math.tau*hz*i/rate)), 0) for i in range(n))
                a, b = [self.measure(raw, rate, "S32_LE", native=native) for native in (False, True)]
                first, second = (r["momentary"]["value"] for r in (a, b))
                print(f"Q04 {rate} Hz, {hz} Hz input. Converted {first:.6f}, native {second:.6f} LKFS")
                if hz <= 20000:
                    self.assertAlmostEqual(first, second, delta=.1)
                elif hz == 23000:
                    self.assertGreater(abs(first-second), 1.)
                elif hz == 30000:
                    self.assertEqual([r["integrated"]["reason"] for r in (a, b)], ["below gate"]*2)
        path = self.root / "synthetic.raw"
        path.write_bytes(bytes(4))
        for rate in (44100, 48000):
            self.invoke("analyze", "pcm", path, rate, "S16_LE", 1, "high-rate", rejected=True)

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
