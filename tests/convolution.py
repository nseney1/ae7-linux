"""Compare every stereo output of a finite, generated impulse response."""
import cmath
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

from quality_build import ROOT, build


def coefficients(m):
    return [(-1)**abs(i-m//2).bit_count() for i in range(m)]


def scatter(words, taps):
    y = [0]*(len(words)+len(taps)-1)
    for i, word in enumerate(words):
        if word:
            for j, tap in enumerate(taps):
                y[i+j] += word*tap
    return y


def stereo(pair, wide=False):
    pack = struct.Struct("<ii" if wide else "<hh").pack
    return b"".join(pack(x, y) for x, y in zip(*pair, strict=True))


def fixtures(pair, truth):
    n = len(pair[0])
    reference = stereo(truth, True)
    data = {"source": stereo(pair), "oracle": reference[:8*n]}
    if reference[8*n:]:
        data["tail"] = reference[8*n:]
    return data


def summaries(pair, truth, m):
    unit = 1 << (m-1).bit_length()
    rows = []
    for slot, x, y in zip(("FL", "FR"), pair, truth, strict=True):
        scale = 32768*unit
        rows.append(dict(slot=slot, first=y[0]/scale, last=y[-1]/scale,
                         peak=max(map(abs, y))/scale, bound=max(map(abs, x))*m/scale,
                         energy=sum(v*v for v in y)/scale**2,
                         tail_energy=sum(v*v for v in y[len(x):])/scale**2))
    return rows


def check(line, method, rate, n, m, block, reference):
    row = json.loads(line)
    count = 0 if method == "validate" else n+m-1
    fixed = dict(method=method, rate_hz=rate, frames=n, taps=m, divisor=1 << (m-1).bit_length(),
                 block=block, delay=m//2, tail=m-1, size=0, blocks=0, verified=count, qualified=False)
    if method == "ola":
        fixed.update(size=1 << (block+m-2).bit_length(), blocks=math.ceil(n/block))
    limit = 1e-11 if method == "ola" else 0
    if (len(line) > 4096 or line.count(b"\n") != 1 or not line.endswith(b"\n")
            or row.keys() != fixed.keys() | {"channels"} or row["qualified"] is not False
            or {k: row[k] for k in fixed} != fixed or len(row["channels"]) != (2 if count else 0)):
        raise ValueError("incorrect filter report")
    for channel, ref in zip(row["channels"], reference if count else [], strict=True):
        if (channel.keys() != ref.keys() | {"max_error", "max_imag"} or channel["slot"] != ref["slot"]
                or channel["bound"] != ref["bound"] or not 0 <= channel["max_error"] <= limit
                or not 0 <= channel["max_imag"] <= limit):
            raise ValueError("incorrect channel or error")
        for key in ("first", "last", "peak", "energy", "tail_energy"):
            # The unscaled integer sum of squares may exceed 53 bits.
            tolerance = limit
            if "energy" in key:
                # Cauchy-Schwarz for the cross term, plus the sum of
                # squared errors and a separate summation allowance.
                tolerance = (2*limit*math.sqrt(count*ref[key]) + count*limit**2
                             + 1e-10*max(1, ref[key]))
            if not abs(channel[key]-ref[key]) <= tolerance:
                raise ValueError(f"incorrect filter {key}")
    return row


class Convolution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.geteuid() or os.path.lexists("/dev/snd"):
            raise RuntimeError("requires an ordinary account without /dev/snd")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.binary = build(Path(tmp.name), "convolution")

    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory()))

    methods = ("direct", "ola")

    def run_case(self, args, data, code=0, fault="", sink=subprocess.PIPE):
        with tempfile.TemporaryDirectory(dir=self.work) as temp:
            root = Path(temp)
            for name, raw in data.items():
                (root/name).write_bytes(raw)
            env = {} if not fault else dict(ANALYSIS_FAULT=fault, LD_PRELOAD=str(ROOT/"build/analysis_io.so"))
            r = subprocess.run([self.binary, *map(str, args)], cwd=root, env=env, timeout=45,
                               stdin=subprocess.DEVNULL, stderr=subprocess.PIPE, stdout=sink)
            self.assertEqual((r.returncode, r.stderr), (code, b""))
            if code:
                self.assertFalse(r.stdout)
            self.assertEqual({p.name: p.read_bytes() for p in root.iterdir()}, data)
            return r.stdout

    def render(self, method, rate, pair, m, block):
        n = len(pair[0])
        args = method, rate, n, m, block
        truth = [scatter(x, coefficients(m)) for x in pair]
        line = self.run_case(args, fixtures(pair, truth))
        return check(line, *args, summaries(pair, truth, m))

    def test_rates_and_boundaries(self):
        rng = Random(193)
        reports = []
        for rate in (44100, 48000, 88200, 96000):
            for n, m, b in ((1, 1, 8), (7, 17, 8), (8, 7, 8), (9, 15, 8), (63, 65, 64),
                            (64, 129, 64), (65, 127, 64), (253, 193, 32), (2049, 5, 2048),
                            (67, 2049, 8), (4103, 513, 512)):
                pair = [[rng.randrange(-32768, 32768) for _ in range(n)] for _ in range(2)]
                for i in (0, b-1, b, b+1, n-1):
                    if i < n:
                        pair[0][i], pair[1][i] = -32768, 1
                for method in self.methods:
                    with self.subTest(method=method, n=n, m=m, rate=rate):
                        reports.append(self.render(method, rate, pair, m, b))
        print(f"FIR {len(reports)} stereo comparisons, {sum(r['verified'] for r in reports)} frames, "
              f"largest error {max(c['max_error'] for r in reports for c in r['channels']):.8g} FS")

    def test_dc_nyquist_impulse_and_bound(self):
        for m in (1, 5, 33, 257, 2049):
            taps = coefficients(m)
            impulse = [32767]+[0]*(m-1)
            factor = m/(1 << (m-1).bit_length())
            for method in self.methods:
                self.render(method, 48000, [[12345]*m, [(-1)**i*12345 for i in range(m)]], m, 128)
                a = self.render(method, 48000, [impulse, [0]*m], m, 64)
                b = self.render(method, 48000, [[0]*m, impulse], m, 64)
                self.assertEqual(a["channels"][0]["peak"], b["channels"][1]["peak"])
                self.assertEqual(a["channels"][1]["peak"], 0)
                aligned = self.render(method, 48000, [[32767*v for v in taps], [0]*m], m, 32)
                self.assertAlmostEqual(aligned["channels"][0]["peak"], factor*32767/32768, delta=1e-11)
                # The impulse comparison above verifies the actual coefficients.
                # Check -d phase / d omega via the complex logarithmic derivative.
                for w in (0, 0.717, 1.175, math.pi):
                    terms = [v*cmath.exp(-1j*w*i) for i, v in enumerate(taps)]
                    value = sum(terms)
                    self.assertGreater(abs(value), 1e-6)
                    delay = (sum(i*x for i, x in enumerate(terms))/value).real
                    self.assertAlmostEqual(delay, a["delay"], delta=1e-6)

    def test_changed_answers(self):
        n, m, b = 133, 257, 32
        pair = [[2]*n, [-1533]*n]
        truth = [scatter(x, coefficients(m)) for x in pair]
        raw = fixtures(pair, truth)
        for method in self.methods:
            args = method, 48000, n, m, b
            before = self.run_case(args, raw)
            for part, offsets in (("oracle", (0, b-1, b, b+1, n-1)), ("tail", (0, b-1, b, m-2))):
                for offset in offsets:
                    for side in range(2):
                        changed = bytearray(raw[part])
                        changed[8*offset+4*side] ^= 1
                        self.run_case(args, {**raw, part: changed}, code=1)
            self.assertEqual(before, self.run_case(args, raw))

    def test_control_and_refusals(self):
        n, m, block = 19, 17, 8
        pair = [[1]*n, [0]*n]
        truth = [scatter(x, coefficients(m)) for x in pair]
        data = fixtures(pair, truth)
        for method in ("validate", *self.methods):
            args = [method, 96000, n, m, block]
            check(self.run_case(args, data), *args, summaries(pair, truth, m))
            self.run_case(args[1:], data, code=1)
            self.run_case(args+["--apply"], data, code=1)
            for field, invalid in enumerate((("unknown", "--direct"), (8000, "096000"), (0, "019", 960001),
                                              ("017", 16, 0, 2051, 2**64), ("08", 0, 7, 10, 4096))):
                for value in invalid:
                    bad = args.copy()
                    bad[field] = value
                    self.run_case(bad, data, code=1)
            for name in data:
                self.run_case(args, {k: v for k, v in data.items() if k != name}, code=1)
                self.run_case(args, {**data, name: data[name][:-1]}, code=1)
            carrier = bytes.fromhex("72f81f4e")+data["source"][4:]
            self.run_case(args, {**data, "source": carrier}, code=1)
            for fault in ("path", "size", "swap", "close", "interrupt", "io", "eof"):
                self.run_case(args, data, code=1, fault=fault)
            self.run_case(args, data, code=-signal.SIGINT, fault="emit")
            with open("/dev/full", "wb") as sink:
                self.run_case(args, data, code=1, sink=sink)
            # The short-read hook sees no second read when rejected up front.
            self.run_case([method, 96000, 960000, 515, 512],
                          {"source": bytes(4*960000)}, code=88, fault="short")
        for method in self.methods:
            self.run_case([method, 48000, n, m, block], data, code=1, fault="calculation")

    def test_interrupt_inside_long_calculation(self):
        n, m, block = 8195, 129, 128
        pair = [[0]*(n-1)+[1], [0]*n]
        truth = [scatter(x, coefficients(m)) for x in pair]
        raw = fixtures(pair, truth)
        # At this extent the existing 41st-poll interrupt follows file
        # validation. Both complete reads and overlap summation must stop.
        for method in self.methods:
            args = [method, 44100, n, m, block]
            check(self.run_case(args, raw), *args, summaries(pair, truth, m))
            self.run_case(args, raw, code=1, fault="adaptive")

    def test_overlap_add(self):
        n, m, b = 131, 257, 64
        pair = [[0]*n for _ in range(2)]
        for i in (0, 63, 64, 65, 127, 128, 130):
            pair[0][i] = -32768
            pair[1][i] = 1
        truth = [scatter(x, coefficients(m)) for x in pair]
        raw = fixtures(pair, truth)
        line = self.run_case(["ola", 48000, n, m, b], raw)
        row = json.loads(line)
        self.assertEqual((row["verified"], row["size"], row["blocks"]), (387, 512, 3))
        for c in row["channels"]:
            self.assertLessEqual(c["max_error"], 1e-11)
            self.assertLessEqual(c["max_imag"], 1e-11)

    def test_last_impulse(self):
        n, m, block = 65, 129, 64
        pair = ([0]*n, [0]*(n-1)+[-32768])
        truth = [scatter(x, coefficients(m)) for x in pair]
        (self.work/"source").write_bytes(stereo(pair))
        (self.work/"oracle").write_bytes(stereo(truth, True)[:8*n])
        (self.work/"tail").write_bytes(stereo(truth, True)[8*n:])
        result = subprocess.run([self.binary, "direct", "48000", str(n), str(m), str(block)],
                                cwd=self.work, capture_output=True, env={}, timeout=10,
                                stdin=subprocess.DEVNULL)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        row = json.loads(result.stdout)
        self.assertEqual((row["verified"], row["delay"], row["tail"]), (193, 64, 128))
        self.assertEqual([c["last"] for c in row["channels"]], [0, 1/256])
        self.assertEqual([c["max_error"] for c in row["channels"]], [0, 0])

    def test_ten_seconds_plus_tail(self):
        n, m = 960000, 513
        coeff = coefficients(m)
        (self.work/"source").write_bytes(bytes(4*(n-1))+struct.pack("<hh", -32768, 1))
        encoded = b"".join(struct.pack("<ii", -32768*v, v) for v in coeff)
        (self.work/"oracle").write_bytes(bytes(8*(n-1))+encoded[:8])
        (self.work/"tail").write_bytes(encoded[8:])
        result = subprocess.run([self.binary, "direct", "96000", str(n), str(m), "512"],
                                cwd=self.work, capture_output=True, env={}, timeout=150,
                                stdin=subprocess.DEVNULL)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        row = json.loads(result.stdout)
        self.assertEqual((row["verified"], row["delay"], row["tail"]), (960512, 256, 512))
        self.assertEqual([c["last"] for c in row["channels"]], [1/1024, -1/2**25])
        result = subprocess.run([self.binary, "ola", "96000", str(n), str(m), "512"],
                                cwd=self.work, capture_output=True, env={}, timeout=150,
                                stdin=subprocess.DEVNULL)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        other = json.loads(result.stdout)
        self.assertEqual((other["verified"], other["delay"], other["tail"]), (960512, 256, 512))
        for a, b in zip(row["channels"], other["channels"], strict=True):
            self.assertAlmostEqual(a["last"], b["last"], delta=1e-11)
            self.assertLessEqual(b["max_error"], 1e-11)


class Cost(unittest.TestCase):
    def test_block_cost(self):
        cmd = [sys.executable, "-B", ROOT/"tests/convolution_cost.py", "--ola", "--runs", "2",
               "--case", "one", "--case", "m129", "--case", "m2049"]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, timeout=180)
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["methods"], ["direct", "ola"])
        self.assertEqual([row["case"] for row in data["workloads"]], ["one", "m129", "m2049"])
        for row in data["workloads"]:
            self.assertEqual(row["summary"]["method"], "ola")
            self.assertEqual(row["summary"]["blocks"], math.ceil(row["frames"]/row["block"]))
            self.assertIs(row["summary"]["qualified"], False)
            for channel in row["summary"]["channels"]:
                self.assertLessEqual(channel["max_error"], 1e-11)
                self.assertLessEqual(channel["max_imag"], 1e-11)

    def test_matched_convolution(self):
        cmd = [sys.executable, "-B", ROOT/"tests/convolution_cost.py"]
        r = subprocess.run([*cmd, "--case", "one", "--case", "m17", "--case", "m257", "--runs", "2"],
                           cwd=ROOT, capture_output=True, timeout=180)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(b"/tmp/", r.stdout)
        self.assertNotIn(str(Path.home()).encode(), r.stdout)
        data = json.loads(r.stdout)
        self.assertEqual((data["runs"], data["warmups"], data["methods"]), (2, 2, ["validate", "direct"]))
        self.assertEqual([r["case"] for r in data["workloads"]], ["one", "m17", "m257"])
        for row in data["workloads"]:
            self.assertEqual(row["fault_checks"], 4)
            self.assertEqual(row["summary"]["method"], "direct")
            self.assertIs(row["summary"]["qualified"], False)
            self.assertEqual(row["summary"]["verified"], row["frames"]+row["taps"]-1)
            for field in ("observations", "warmup"):
                self.assertEqual([list(x) for x in row[field]], [["control", "trial"], ["trial", "control"]])
            for arm in ("control", "trial"):
                for key in ("cpu_ms", "wall_p95_ms", "wall_max_ms", "peak_max_kib", "cpu_mad_ms"):
                    self.assertIsInstance(row[arm][key], (float, int))
        for args in (["--runs", "3"], ["--runs", "102"], ["--case", "one", "--case", "one"]):
            r = subprocess.run(cmd+args, cwd=ROOT, capture_output=True, timeout=10)
            self.assertEqual((r.returncode, r.stdout), (2, b""))
            self.assertIn(b"expected unique cases and even runs from 2 to 100", r.stderr)


if __name__ == "__main__":
    unittest.main()
