"""Generated two-channel files. Compare the reported power, never retain a spectrum."""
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

from quality_build import ROOT, build
from spectrum import oracle


BITS = {"S16_LE": 16, "S24_IN32_LE": 24, "S32_LE": 32}


def pack(fmt, left, right):
    encode = struct.Struct("<hh" if BITS[fmt] == 16 else "<ii").pack
    return b"".join(encode(x, y) for x, y in zip(left, right, strict=True))


def expected(samples, rate, band, length, size, hop):
    # Use rational bin coordinates. Compute both halves and the weighted
    # time energy independently of the candidate's normalization.
    lo, hi = (Q(f*size, rate) for f in band)
    shares = []
    for k in range(size//2+1):
        a, b = max(0, k-Q(1, 2)), min(size//2, k+Q(1, 2))
        shares.append(float(max(0, min(b, hi)-max(a, lo))/(b-a)))
    powers, integrals, selected = [], [], []
    for start in range(0, len(samples)-length+1, hop):
        bins, power, _ = oracle(samples[start:start+length], size, rate)
        powers.append(power)
        integrals.append(math.fsum(bins)*rate/size)
        selected.append(math.fsum(x*y for x, y in zip(bins, shares, strict=True))*rate/size)
    return tuple(math.fsum(values)/len(values) for values in (powers, integrals, selected))


def check(row, rate, fmt, n, slot, band, length, size, hop, method, reference, state="signal"):
    count, ignored = divmod(n-length, hop)
    fixed = dict(rate_hz=rate, format=fmt, frames=n, method=method, slot=slot,
                 qualified=False, edge_hz=list(band), edge_cycles=[f/rate for f in band],
                 length=length, size=size, padding=size-length, window="periodic Hann",
                 origin=0, hop=hop, windows=count+1, ignored=ignored, detrend=False,
                 averaging="linear power", units="FS^2", state=state,
                 spacing_hz=rate/size, spacing_cycles=1/size)
    fields = {"enbw_hz", "power", "band_power"}
    if (row.keys() != fixed.keys() | fields or {k: row[k] for k in fixed} != fixed or
            row["qualified"] is not False or row["detrend"] is not False or
            not math.isclose(row["enbw_hz"], 1.5*rate/length, rel_tol=1e-12)):
        raise ValueError("incorrect band description")
    time, integral, selected = reference
    errors = (abs(row["power"]-time), abs(row["power"]-integral), abs(row["band_power"]-selected))
    if not 0 <= row["band_power"] <= row["power"] or not all(e <= 1e-10*time for e in errors):
        raise ValueError("incorrect integrated power")
    return max(errors)/time if time else 0


class FileSpectrum(unittest.TestCase):
    methods = ("direct", "radix2")

    @classmethod
    def setUpClass(cls):
        if not os.getuid() or os.path.lexists("/dev/snd"):
            raise RuntimeError("requires an ordinary account without /dev/snd")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.binary = build(cls.root, "file_spectrum")

    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory(dir=self.root)))
        self.source = self.work / "private-marker"

    def invoke(self, data, rate, fmt, n, slot, band, length, size, hop, method="direct"):
        self.source.write_bytes(data)
        options = ["analyze", "pcm", self.source, rate, fmt, n, "band", slot, *band, length, size, hop, method]
        run = subprocess.run([self.binary, *map(str, options)], cwd=self.work, env={},
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=45)
        self.assertEqual((run.returncode, run.stderr), (0, b""))
        self.assertEqual(list(self.work.iterdir()), [self.source])
        self.assertEqual(self.source.read_bytes(), data)
        self.assertNotIn(b"private-marker", run.stdout)
        self.assertLessEqual(len(run.stdout), 4096)
        self.assertEqual(run.stdout.count(b"\n"), 1)
        return json.loads(run.stdout)

    def test_low_bit_and_tail(self):
        # 17 samples, one 16-frame window. The Hann is 1 at frame 8.
        raw = bytearray(8*17)
        raw[8*16:8*16+4] = struct.pack("<i", -2**31)
        args = (96000, "S32_LE", 17, "FL", (0, 48000), 16, 16, 8)
        dry = self.invoke(raw, *args)
        self.assertEqual([dry[k] for k in ("windows", "ignored", "state", "power", "band_power")],
                         [1, 1, "silence", 0, 0])
        raw[8*8+4] = 1
        self.assertEqual(self.invoke(raw, *args), dry)
        fr = self.invoke(raw, *args[:3], "FR", *args[4:])
        self.assertEqual(fr["state"], "signal")
        self.assertAlmostEqual(fr["power"]*2**62, 1/6, delta=1e-13)
        self.assertEqual(fr["power"], fr["band_power"])

    def test_rates_widths_and_windows(self):
        rng = Random(735)
        worst = []
        for fmt, bits in BITS.items():
            scale = 1 << (bits-1)
            for rate in (44100, 48000, 88200, 96000):
                n = 103
                for length, size, hop in ((32, 32, 16), (29, 64, 8), (16, 64, 16)):
                    left = [rng.randrange(-scale, scale) for _ in range(n)]
                    left[0:2] = [-scale, scale-1]
                    right = [round(scale*(math.cos(3*math.tau*i/size+0.7)*0.5+
                                          math.sin(6.5*math.tau*i/size)*0.25)) for i in range(n)]
                    raw = pack(fmt, left, right)
                    for slot, samples in (("FL", left), ("FR", right)):
                        args = (rate, fmt, n, slot, (543, rate//2-287), length, size, hop)
                        ref = expected([v/scale for v in samples], rate, *args[4:])
                        for method in self.methods:
                            with self.subTest(args=args, method=method):
                                row = self.invoke(raw, *args, method)
                                worst.append(check(row, *args, method, ref))
        print(f"File band {len(worst)} comparisons, max error / full power {max(worst):.8g}")

    def test_cells_sum_and_distinct_silence(self):
        n, rate, fmt = 64, 48000, "S24_IN32_LE"
        left = [-2**23]*n
        right = [2**22*(-1)**i for i in range(n)]
        edges = (0, 19, 750, 9302, 23331, 23999, 24000)
        for method in self.methods:
            for slot, words in (("FL", left), ("FR", right)):
                powers = []
                for band in zip(edges, edges[1:]):
                    args = (rate, fmt, n, slot, band, n, n, n)
                    row = self.invoke(pack(fmt, left, right), *args, method)
                    ref = expected([v/2**23 for v in words], rate, *args[4:])
                    check(row, *args, method, ref)
                    powers.append(row["band_power"])
                target = 1 if slot == "FL" else 0.25
                self.assertAlmostEqual(math.fsum(powers), target, delta=target*1e-10)
            for word in (0, 1, -2**23):
                words = [word]+[0]*(n-1)
                args = (rate, fmt, n, "FR", (100, 16000), n, n, n)
                row = self.invoke(pack(fmt, left, words), *args, method)
                check(row, *args, method, (0, 0, 0), "window-null" if word else "silence")

    def test_transform_lengths(self):
        worst = []
        rng = Random(9911)
        rate, fmt = 88200, "S32_LE"
        for power in range(4, 13):
            size = 1 << power
            length = size if power == 4 else size-3
            hop = (length+3)//4
            n = length+hop+1
            left = [rng.randrange(-2**31, 2**31) for _ in range(n)]
            raw = pack(fmt, left, [0]*n)
            args = (rate, fmt, n, "FL", (1, 21017), length, size, hop)
            a = self.invoke(raw, *args)
            b = self.invoke(raw, *args, "radix2")
            window = [math.sin(math.pi*i/length)**2 for i in range(length)]
            norm = math.fsum(w*w for w in window)
            energy = math.fsum((w*left[i+j]/2**31)**2 for j in (0, hop)
                               for i, w in enumerate(window))/(2*norm)
            for method, row in (("direct", a), ("radix2", b)):
                worst.append(check(row, *args, method, (energy, a["power"], a["band_power"])))
        print(f"Nine lengths, max error / full power {max(worst):.8g}")

    def test_long_periodic(self):
        n = 960000
        block = [-(1 << 31), 1, 0, (1 << 31)-1]*16
        raw = pack("S32_LE", [0]*64, block)*(n//64)
        args = (96000, "S32_LE", n, "FR", (75, 40071), 128, 128, 64)
        # All 14999 windows have the same contents.
        ref = expected([v/2**31 for v in block*2], args[0], *args[4:])
        for method in self.methods:
            row = self.invoke(raw, *args, method)
            check(row, *args, method, ref)

    def test_refusals_and_interrupts(self):
        base = ["analyze", "pcm", self.source, "48000", "S16_LE", "32", "band", "FR",
                "0", "24000", "16", "32", "8", "direct"]
        raw = bytes(128)

        def failed(args, data=raw, fault=None, sink=subprocess.PIPE, code=1):
            if data is not None:
                self.source.write_bytes(data)
            env = {} if not fault else dict(ANALYSIS_FAULT=fault, LD_PRELOAD=str(ROOT/"build/analysis_io.so"))
            result = subprocess.run([self.binary, *args], cwd=self.work, env=env, stdin=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE, stdout=sink, timeout=10)
            self.assertEqual((result.returncode, result.stdout or b"", result.stderr), (code, b"", b""))
            self.assertEqual(list(self.work.iterdir()), [] if data is None else [self.source])
            if data is not None:
                self.assertEqual(self.source.read_bytes(), data)

        failed(base, None)
        failed(base[:-1])
        failed(base+["--device"])
        for field, invalid in enumerate((("pcm",), ("input",), ("--help", b"\xff"), ("32000", "048000"),
                                          ("S24_LE",), ("15", "032", "-1", "480001"), ("bins",), ("both",),
                                          ("+1", "-1", "24000", "00"), ("0", "24001", "18446744073709551616"),
                                          ("15", "33", "016"), ("0", "8", "24", "128", "8192"),
                                          ("3", "0", "17"), ("default", "--play"))):
            for arg in invalid:
                with self.subTest(field=field, invalid=arg):
                    args = base.copy()
                    args[field] = arg
                    failed(args)
        failed(base, raw[:-1])
        failed(base, raw+b"\0")
        failed(base, raw[:-4]+bytes.fromhex("72f81f4e"))
        failed(base[:4]+["S24_IN32_LE"]+base[5:], bytes(252)+struct.pack("<i", -8388609))
        for method in self.methods:
            args = base[:-1]+[method]
            for fault in ("path", "size", "swap", "close", "interrupt", "calculation", "io", "eof"):
                with self.subTest(fault=fault, method=method):
                    failed(args, fault=fault)
            failed(args, fault="emit", code=-signal.SIGINT)
            with open("/dev/full", "wb") as sink:
                failed(args, sink=sink)
            read, write = os.pipe()
            os.close(read)
            with os.fdopen(write, "wb") as sink:
                failed(args, sink=sink)
            # The existing short-read boundary returns 88 if offset 3 is
            # never reached. A valid reader would complete the short read.
            over = args[:5]+["480000"]+args[6:10]+["4096", "4096", "1024", method]
            failed(over, bytes(480000*4), fault="short", code=88)
            failed(over, bytes(480000*4))


class Cost(unittest.TestCase):
    def test_paired_processes(self):
        cmd = [sys.executable, "-B", ROOT/"tests/spectrum_cost.py"]
        for options, names in (([], ["validation", "direct"]), (["--radix2"], ["direct", "radix2"])):
            r = subprocess.run([*cmd, *options, "--case", "one", "--case", "k64", "--runs", "2"],
                               cwd=ROOT, capture_output=True, timeout=350)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotIn(b"/tmp/", r.stdout)
            self.assertNotIn(str(Path.home()).encode(), r.stdout)
            data = json.loads(r.stdout)
            self.assertEqual((data["runs"], data["warmups"], data["methods"]), (2, 2, names))
            self.assertEqual([row["case"] for row in data["workloads"]], ["one", "k64"])
            for row in data["workloads"]:
                self.assertEqual(row["fault_checks"], 4)
                self.assertEqual(row["summary"]["method"], names[1])
                self.assertIs(row["summary"]["qualified"], False)
                self.assertLessEqual(row["relative_error"], 1e-10)
                for field in ("observations", "warmup"):
                    self.assertEqual([list(x) for x in row[field]], [["control", "trial"], ["trial", "control"]])
                for arm in ("control", "trial"):
                    for key in ("cpu_ms", "wall_p95_ms", "wall_max_ms", "peak_max_kib", "cpu_mad_ms"):
                        self.assertIsInstance(row[arm][key], (float, int))
        for args in (["--runs", "1"], ["--runs", "102"], ["--case", "one", "--case", "one"]):
            r = subprocess.run(cmd+args, cwd=ROOT, capture_output=True, timeout=10)
            self.assertEqual((r.returncode, r.stdout), (2, b""))
            self.assertIn(b"expected unique cases and even runs from 2 to 100", r.stderr)


if __name__ == "__main__":
    unittest.main()
