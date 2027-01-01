"""Public, device-free behavior on synthetic local stereo files."""
from decimal import Decimal, localcontext
import fcntl
import json
import os
from pathlib import Path
import resource
import signal
import struct
import subprocess
import tempfile
import unittest

BUILD = Path(__file__).resolve().parents[1] / "build"
RATES = (44100, 48000, 88200, 96000)
BITS = {"S16_LE": 16, "S24_IN32_LE": 24, "S32_LE": 32}


def distinct(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def invalid_number(_):
    raise ValueError("non-finite number")


def channel(slot, samples, scale):
    peak = max(map(abs, samples))
    energy = sum(x*x for x in samples)
    with localcontext() as ctx:
        ctx.prec = 60
        return energy, dict(slot=slot, zeros=samples.count(0),
                            negative_full_scale=samples.count(-scale),
                            positive_full_scale=samples.count(scale-1), peak_abs=peak,
                            peak_dbfs=20 * (Decimal(peak)/scale).log10() if peak else None,
                            rms_dbfs=10 * (Decimal(energy)/(len(samples)*scale**2)).log10()
                            if energy else None, state="signal" if peak else "silence")


def reference(raw, rate, fmt):
    bits = BITS[fmt]
    width = 2 if bits == 16 else 4
    data = struct.unpack(f"<{len(raw)//width}{'h' if width == 2 else 'i'}", raw)
    energies, channels = zip(*(channel(slot, data[i::2], 2**(bits-1))
                               for i, slot in enumerate(("FL", "FR"))))
    return energies, {"schema": "ae7.analysis.v1", "rate_hz": rate, "format": fmt,
                      "frames": len(data)//2, "channels": list(channels)}


class Analysis(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.sample = self.root / "private-marker.pcm"

    def invoke(self, *args, fault=None, stdout=subprocess.PIPE, sink_limit=None):
        def limit_output():
            # Only the child. Keep stderr on a pipe so the diagnostic can complete.
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
            resource.setrlimit(resource.RLIMIT_FSIZE, (sink_limit, sink_limit))

        env = {}
        if fault:
            env.update(LD_PRELOAD=str(BUILD / "analysis_io.so"), ANALYSIS_FAULT=fault)
        result = subprocess.run([BUILD / "ae7", "analyze", *args], cwd=self.root, env=env,
                                stdin=subprocess.DEVNULL, stdout=stdout, stderr=subprocess.PIPE, timeout=5,
                                preexec_fn=limit_output if sink_limit is not None else None)
        self.assertNotIn(b"private-marker", result.stderr + (result.stdout or b""))
        return result

    def reject(self, reason, *args, fault=None):
        result = self.invoke(*args, fault=fault)
        self.assertEqual((result.returncode, result.stdout), (1, b""))
        self.assertEqual(result.stderr, f"ae7: {reason}\n".encode())

    def compare(self, actual, expected):
        if isinstance(expected, Decimal):
            self.assertIn(type(actual), (int, Decimal))
            self.assertTrue(Decimal(actual).is_finite())
            self.assertLessEqual(abs(expected - actual), Decimal("0.000001"))
            return
        self.assertIs(type(actual), type(expected))
        if isinstance(expected, dict):
            self.assertEqual(actual.keys(), expected.keys())
            for key, value in expected.items():
                self.compare(actual[key], value)
        elif isinstance(expected, list):
            self.assertEqual(len(actual), len(expected))
            for a, e in zip(actual, expected):
                self.compare(a, e)
        else:
            self.assertEqual(actual, expected)

    def check(self, raw, rate=48000, fmt="S16_LE", fault=None):
        self.sample.write_bytes(raw)
        _, expected = reference(raw, rate, fmt)
        result = self.invoke("pcm", self.sample, str(rate), fmt, str(expected["frames"]), fault=fault)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertLessEqual(len(result.stdout), 4096)
        self.assertEqual(result.stdout.count(b"\n"), 1)
        self.assertTrue(result.stdout.endswith(b"\n"))
        self.compare(json.loads(result.stdout.decode(), object_pairs_hook=distinct,
                                parse_float=Decimal, parse_constant=invalid_number), expected)
        self.assertEqual(self.sample.read_bytes(), raw)
        return result.stdout

    def test_two_silent_frames(self):
        self.sample.write_bytes(bytes(8))
        result = self.invoke("pcm", self.sample, "48000", "S16_LE", "2")
        self.assertEqual(result.returncode, 0, result.stderr[:160])
        self.assertEqual(result.stderr, b"")
        self.assertLessEqual(len(result.stdout), 4096)
        self.assertTrue(result.stdout.endswith(b"\n"))
        self.assertEqual(result.stdout.count(b"\n"), 1)
        self.assertEqual(json.loads(result.stdout), {
            "schema": "ae7.analysis.v1", "rate_hz": 48000, "format": "S16_LE",
            "frames": 2, "channels": [
                {"slot": slot, "zeros": 2, "positive_full_scale": 0,
                 "negative_full_scale": 0, "peak_abs": 0, "peak_dbfs": None,
                 "rms_dbfs": None, "state": "silence"} for slot in ("FL", "FR")
            ]})
        self.assertEqual(list(self.root.iterdir()), [self.sample])
        self.assertEqual(self.sample.read_bytes(), bytes(8))

    def test_grammar_and_precedence(self):
        bad = "invalid analysis request"
        args = ["pcm", self.sample, "48000", "S16_LE", "1"]
        for i in range(len(args)):
            self.reject(bad, *args[:i])
            for flag in ("--apply", "--restore", "--save-review", "--expect", "--energy"):
                self.reject(bad, *args[:i], flag, *args[i+1:])
        for extra in (["2"], ["--apply"], ["--save-review", "private-marker"],
                      ["--expect", "private-marker", "--apply"]):
            self.reject(bad, *args, *extra)
        self.reject(bad, "energy", *args[1:])
        for name in ("", "-1", "-private-marker"):
            self.reject(bad, "pcm", name, *args[2:])
        self.reject(bad, "pcm", self.sample, "invalid", "--no", "0")
        for rate in ("", "-1", "048000", "+44100", "0", "96001", "192000", "9"*32):
            self.reject("invalid PCM rate", "pcm", self.sample, rate, "bad", "0")
        for fmt in ("", "-1", "S24_LE", "FLOAT", "S32_BE", "private-marker"):
            self.reject("invalid PCM format", "pcm", self.sample, "48000", fmt, "0")
        for rate in RATES:
            for count in ("", "01", "+1", "-1", "0", "1 ", "9"*32, str(rate*10 + 1)):
                self.reject("invalid PCM frame count (maximum 10 seconds)",
                            "pcm", self.sample, str(rate), "S32_LE", count)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_unrepresentable_path(self):
        # The two names must never select each other's samples.
        path = self.root / "private-marker-\ufffd"
        path.write_bytes(bytes(8))
        arg = b"private-marker-\xff"
        (self.root / os.fsdecode(arg)).write_bytes(struct.pack("<hh", 90, 13)*2)
        rest = ("48000", "S16_LE", "2")
        self.reject("invalid analysis request", "pcm", arg, *rest)
        valid = self.invoke("pcm", path, *rest)
        self.assertEqual((valid.returncode, valid.stderr), (0, b""))
        self.assertEqual(json.loads(valid.stdout), reference(bytes(8), 48000, "S16_LE")[1])

    def test_pipe(self):
        self.sample.write_bytes(bytes(8))
        args = ("pcm", self.sample, "48000", "S16_LE", "2")
        reader, writer = os.pipe()
        self.addCleanup(os.close, writer)
        with os.fdopen(reader, "rb"):
            # Raise SIGINT on entry to the real, otherwise blocking write.
            capacity = fcntl.fcntl(writer, fcntl.F_GETPIPE_SZ)
            self.assertEqual(os.write(writer, bytes(capacity)), capacity)
            stopped = self.invoke(*args, stdout=writer, fault="emit")
            self.assertEqual((stopped.returncode, stopped.stderr), (-signal.SIGINT, b""))
        closed = self.invoke(*args, stdout=writer)
        self.assertEqual((closed.returncode, closed.stderr), (1, b"ae7: output failed\n"))

    def test_source(self):
        rest = ("48000", "S16_LE", "2")
        self.reject("cannot read PCM source: No such file or directory", "pcm", self.sample, *rest)
        fifo = self.root / "fifo"
        os.mkfifo(fifo)
        link = self.root / "link"
        self.sample.write_bytes(bytes(8))
        link.symlink_to(self.sample)
        for path in (self.root, fifo, link):
            self.reject("expected regular PCM source", "pcm", path, *rest)
        self.sample.chmod(0)
        self.reject("cannot read PCM source: Permission denied", "pcm", self.sample, *rest)
        self.sample.chmod(0o600)
        for size in (0, 7, 9):
            self.sample.write_bytes(bytes(size))
            self.reject("PCM source size must be 8 bytes", "pcm", self.sample, *rest)

    def test_samples_and_carrier(self):
        for bad in (8388608, -8388609):
            for offset in (0, 8193):
                raw = bytearray(4097*8)
                struct.pack_into("<i", raw, offset * 4, bad)
                self.sample.write_bytes(raw)
                self.reject("invalid signed 24-bit source sample", "pcm", self.sample,
                            "44100", "S24_IN32_LE", "4097")
        for marker in ("72f81f4e", "f8724e1f"):
            for offset in (0, 4096):
                self.sample.write_bytes(bytes(offset*4) + bytes.fromhex(marker))
                self.reject("IEC 61937 data is not PCM material", "pcm", self.sample,
                            "48000", "S16_LE", str(offset + 1))

    def test_extrema_and_channel_order(self):
        for fmt, bits in BITS.items():
            limit = 2**(bits-1)
            pack = struct.Struct("<hh" if bits == 16 else "<ii").pack
            for rate in RATES:
                self.check(pack(-limit, limit-1), rate, fmt)
                self.check(pack(limit-1, -limit) + pack(0, 0), rate, fmt)
                self.check(pack(0, -1) + pack(0, limit//2), rate, fmt)
                self.check(pack(limit-1, 0) + pack(limit-2, 0), rate, fmt)
                for n in (4095, 4096, 4097):
                    self.check(pack(7, -93)*(n-1) + pack(-limit, 1), rate, fmt)

    def test_full_length(self):
        for rate in RATES:
            self.check(bytes(8*(10*rate - 1)) + struct.pack("<ii", 1, 0), rate, "S32_LE")
        for pair in ((-2**31, -2**31), (65535, 65536), (65537, 2**31-1), (0, 0)):
            self.check(struct.pack("<ii", *pair)*960000, 96000, "S32_LE")

    def test_privacy_and_sink(self):
        raw = b"secret!!"
        text = self.check(raw)
        self.assertNotIn(raw, text)
        second = self.root / "-renamed"
        second.write_bytes(raw)
        args = ("pcm", "./-renamed", "48000", "S16_LE", "2")
        other = self.invoke(*args)
        self.assertEqual((other.returncode, other.stdout, other.stderr), (0, text, b""))
        with open("/dev/full", "wb") as sink:
            failed = self.invoke(*args, stdout=sink)
        self.assertEqual((failed.returncode, failed.stderr), (1, b"ae7: output failed\n"))
        self.assertCountEqual(self.root.iterdir(), [second, self.sample])

    def test_partial_output(self):
        raw = b"secret!!"
        expected = self.check(raw)
        output = self.root / "private-marker.json"
        for limit in (0, 31, len(expected)-1, len(expected)):
            with self.subTest(limit=limit):
                with output.open("wb") as sink:
                    result = self.invoke("pcm", self.sample, "48000", "S16_LE", "2",
                                         stdout=sink, sink_limit=limit)
                self.assertEqual((result.returncode, result.stderr),
                                 (0, b"") if limit == len(expected) else (1, b"ae7: output failed\n"))
                self.assertEqual(output.read_bytes(), expected[:limit])
                self.assertNotIn(raw, output.read_bytes())
                self.assertNotIn(b"private-marker", output.read_bytes())
                self.assertCountEqual(self.root.iterdir(), [self.sample, output])
                self.assertEqual(self.sample.read_bytes(), raw)

    def test_read_boundaries_and_cancellation(self):
        raw = struct.pack("<hh", -5, 91)*4097
        self.check(raw, fault="short")
        args = ("pcm", self.sample, "48000", "S16_LE", "4097")
        for fault, message in (("eof", "cannot read PCM source: Unexpected end of file"),
                               ("close", "cannot read PCM source: Input/output error"),
                               ("path", "PCM source changed while reading"),
                               ("io", "cannot read PCM source: Input/output error"),
                               ("swap", "PCM source changed while reading"),
                               ("size", "PCM source changed while reading"),
                               ("interrupt", "canceled by signal 2"),
                               ("calculation", "canceled by signal 2")):
            with self.subTest(fault=fault):
                self.reject(message, *args, fault=fault)
        interrupted = self.invoke(*args, fault="emit")
        self.assertEqual((interrupted.returncode, interrupted.stderr),
                         (-signal.SIGINT, b""))
        self.assertEqual(interrupted.stdout, b"")

    def test_system_call_interruption(self):
        self.check(struct.pack("<hh", -35, 79)*4097, fault="eintr")


class ExactEnergy(unittest.TestCase):
    def test_limbs(self):
        from quality_build import build
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary = build(root, "energy")
            path = root / "synthetic.raw"
            for fmt, bits in BITS.items():
                limit = 2**(bits-1)
                pack = struct.Struct("<hh" if bits == 16 else "<ii").pack
                extrema = b"".join(pack(x, 65535 % limit) for x in (-limit, -1, 0, 1, limit-1))
                for raw in (extrema, pack(-limit, limit-1)*960000,
                            pack(limit//2, limit//2)*480000 + pack(limit//2-1, limit//2)
                            + pack(limit//2, limit//2)*479999,
                            pack(1, -1)*4096 + pack(limit-1, -limit)):
                    path.write_bytes(raw)
                    exact, obj = reference(raw, 96000, fmt)
                    result = subprocess.run([binary, "analyze", "energy", path, "96000", fmt,
                                             str(obj["frames"])], capture_output=True, timeout=5)
                    self.assertEqual((result.returncode, result.stderr), (0, b""))
                    words = [list(map(int, line.split())) for line in result.stdout.splitlines()]
                    self.assertEqual(words, [[value >> shift & 0xffffffff for shift in (0, 32, 64)]
                                             for value in exact])
                    self.assertEqual(tuple(sum(w << (32*i) for i, w in enumerate(row))
                                           for row in words), exact)


if __name__ == "__main__":
    unittest.main()
