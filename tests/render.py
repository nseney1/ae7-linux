"""A disposable bypass comparison on original synthetic inputs. No output sink."""
import json
import os
from pathlib import Path
import select
import signal
import struct
import subprocess
import tempfile
import unittest

from chain_reference import WIDTH, input_frames, pack, reference
from quality_build import ROOT, build


def plan(**values):
    spec = dict(schema="ae7.render.fixture.v1", rate_hz=48000, format="S32_LE", frames=2,
                channels=["FL", "FR"], nodes=[], tail="aligned", destination="memory")
    spec.update(values)
    return json.dumps(spec, separators=(",", ":"))


def chain(**values):
    spec = dict(schema="ae7.chain.fixture.v1", rate_hz=48000, format="S32_LE", frames=1,
                channels=["FL", "FR"], stages=["half", "fir5", "quantize"], initial="zero",
                tail="full", output_hz=48000, output_format="S16_LE", dither="none",
                seeds=[], block=64, peak_policy="observe", destination="compare")
    spec.update(values)
    return json.dumps(spec, separators=(",", ":"))


class Bypass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.binary = build(Path(tmp.name), "render")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source"

    def invoke(self, *args, data=b"", expected=b"", error=b""):
        result = subprocess.run([self.binary, *args], cwd=self.root, input=data,
                                env={}, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stderr, result.stdout),
                         (int(bool(error)), error, expected))

    def test_final_chain_impulse(self):
        raw = struct.pack("<ii", -2**31, 0)
        self.source.write_bytes(raw)
        expected = b"".join(struct.pack("<hh", -2**14*tap//16, 0) for tap in (-1, 4, 10, 4, -1))
        result = subprocess.run([self.binary, "compare-chain", chain(), chain()], cwd=self.root,
                                input=expected, env={}, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        marker, line = result.stdout.splitlines()
        self.assertEqual(marker, b"frozen")
        summary = json.loads(line)
        self.assertEqual((summary["full"], summary["frames"], summary["bytes"]), (5, 5, 20))
        self.assertEqual(summary["sample_peak"], [10/32, 0])
        self.assertEqual(summary["qualified"], False)
        self.assertEqual(self.source.read_bytes(), raw)
        self.assertEqual(list(self.root.iterdir()), [self.source])

    def compare_chain(self, spec, frames=None, *, fault=None, changed=None, corrupt=False):
        config = json.loads(spec)
        if frames is None:
            frames = input_frames(config["frames"], config["format"])
        raw = pack(frames, config["format"])
        self.source.write_bytes(raw)
        expected, summary = reference(config, frames)
        env = {} if not fault else dict(LD_PRELOAD=str(ROOT/"build/analysis_io.so"), ANALYSIS_FAULT=fault)
        if corrupt:
            expected = expected[:-1] + bytes([expected[-1] ^ 1])
        result = subprocess.run([self.binary, "compare-chain", spec, changed or spec], cwd=self.root,
                                env=env, input=expected, capture_output=True, timeout=5)
        self.assertEqual(self.source.read_bytes(), raw)
        self.assertEqual(list(self.root.iterdir()), [self.source])
        if fault or changed or corrupt:
            error = b"plan changed" if changed else b"byte mismatch" if corrupt else b"canceled by signal 2"
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (1, b"" if fault else b"frozen\n", error+b"\n"))
            return
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        marker, line = result.stdout.splitlines()
        self.assertEqual(marker, b"frozen")
        self.assertLessEqual(len(line), 1024)
        out = json.loads(line)
        self.assertEqual(out.keys(), summary.keys())
        for key, value in summary.items():
            if key == "peak":
                for observed, target in zip(out[key], value, strict=True):
                    self.assertAlmostEqual(observed, target, delta=1e-11)
            elif key == "minimum_db":
                self.assertAlmostEqual(out[key], value, delta=1e-11)
            else:
                self.assertEqual(out[key], value, key)
        self.assertIs(out["qualified"], False)
        return out

    def test_chain_widths_tails_and_reset(self):
        for rate in (44100, 48000, 88200, 96000):
            for fmt in WIDTH:
                for sink in WIDTH:
                    with self.subTest(rate=rate, fmt=fmt, sink=sink):
                        for policy in ("full", "aligned"):
                            self.compare_chain(chain(rate_hz=rate, output_hz=rate, format=fmt,
                                                     output_format=sink, tail=policy, frames=37))
        options = dict(frames=257, dither="tpdf", seeds=[7, 83],
                       stages=["half", "fir5", "linked", "quantize"])
        base = self.compare_chain(chain(**options))
        self.assertLess(base["minimum_db"], 0)
        for block in (1, 7, 64, 256):
            self.assertEqual(self.compare_chain(chain(block=block, **options)), base)
        self.compare_chain(chain(**dict(options, seeds=[83, 7])))
        silence = [(0, 0)]*257
        dithered = self.compare_chain(chain(**options), silence)
        self.assertEqual(dithered["sample_peak"], [2**-15, 2**-15])
        self.assertEqual(self.compare_chain(chain(frames=257), silence)["peak"], [0, 0])

    def test_chain_conversion(self):
        for fi in (44100, 48000, 88200, 96000):
            for fo in (44100, 48000, 88200, 96000):
                if fi == fo:
                    continue
                for policy in ("full", "aligned"):
                    spec = chain(rate_hz=fi, output_hz=fo, format="S24_IN32_LE", frames=173,
                                 stages=["half", "fir5", "linked", "convert", "quantize"],
                                 tail=policy, dither="tpdf", seeds=[7, 83], block=37)
                    self.compare_chain(spec)

    def test_chain_binding(self):
        good = chain(frames=65, dither="tpdf", seeds=[7, 83])
        for change in (chain(), chain(block=1), chain(destination="file"), chain(tail="aligned"),
                       chain(frames=65, dither="tpdf", seeds=[7, 84]),
                       chain(stages=["fir5", "half", "quantize"]), chain(asset="private-marker")):
            self.compare_chain(good, changed=change)
        self.compare_chain(good, corrupt=True)
        for fault in ("interrupt", "calculation"):
            self.compare_chain(good, fault=fault)
        self.compare_chain(chain(frames=8189))
        self.compare_chain(chain(frames=8193, tail="aligned"))

    def test_ineligible_chain_before_read(self):
        for opts in (dict(destination="file"), dict(channels=["FR", "FL"]), dict(initial="prior"),
                     dict(rate_hz=1000), dict(output_hz=44100), dict(frames=0), dict(tail="implicit"),
                     dict(seed=17), dict(block=0), dict(block=257), dict(asset="private-marker"),
                     dict(stages=[]), dict(stages=["fir5", "half", "quantize"]),
                     dict(stages=["half", "fir5", "fir5", "quantize"]),
                     dict(stages=["half", "fir5", "convert", "quantize"]),
                     dict(format="S24_LE"), dict(output_format="S24_LE"),
                     dict(dither="none", seeds=[7, 83]), dict(dither="tpdf", seeds=[7, 7]),
                     dict(dither="tpdf", seeds=[0, 2]), dict(dither="tpdf", seeds=[1, 2**31]),
                     dict(dither="tpdf", seeds=[7, 83], format="S16_LE")):
            x = chain(**opts)
            self.invoke("compare-chain", x, x, error=b"invalid chain\n")
        for x in ('{"frames":1,' + chain()[1:], " " * 1024+chain(), "{", chain(frames=2**64)):
            self.invoke("compare-chain", x, x, error=b"invalid chain\n")
        for x in (chain(frames=8190), chain(frames=2**64-1), chain(frames=8194, tail="aligned"),
                  chain(frames=4097, output_hz=96000, stages=["half", "fir5", "convert", "quantize"])):
            self.invoke("compare-chain", x, x, error=b"chain budget\n")
        x = chain(peak_policy="protect")
        self.invoke("compare-chain", x, x, error=b"unqualified peak\n")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_blocked_comparison_can_be_interrupted(self):
        raw = struct.pack("<ii", -2**31, 0)
        self.source.write_bytes(raw)
        for command, spec in (("compare-chain", chain()), ("compare", plan(frames=1))):
            with self.subTest(command=command), subprocess.Popen(
                    [self.binary, command, spec, spec], stdin=subprocess.PIPE, env={}, cwd=self.root,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
                try:
                    self.assertTrue(select.select([child.stdout], [], [], 5)[0], "snapshot timeout")
                    self.assertEqual(os.read(child.stdout.fileno(), 7), b"frozen\n")
                    child.send_signal(signal.SIGINT)
                    self.assertEqual(child.wait(timeout=2), -signal.SIGINT)
                    self.assertEqual((child.stdout.read(), child.stderr.read()), (b"", b""))
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait(timeout=2)
                self.assertEqual(self.source.read_bytes(), raw)

    def test_chain_clock_and_source_binding(self):
        spec = chain(frames=2, rate_hz=44100, output_hz=96000,
                     stages=["half", "fir5", "linked", "convert", "quantize"],
                     dither="tpdf", seeds=[7, 83])
        original = [(-2**31, 2**31-1), (2**30, 2**30-1)]
        raw = pack(original, "S32_LE")
        expected, _ = reference(json.loads(spec), original)
        # Choose a change hidden by final quantization. The source still matters.
        other, _ = reference(json.loads(spec), [original[0], (2**30, 2**30)])
        self.assertEqual(expected, other)
        self.assert_changed_last_sample(["compare-chain", spec, spec], raw, expected)
        self.compare_chain(spec, original)

    def test_bypass_and_changed_final_sample(self):
        raw = struct.pack("<iiii", -2**31, 2**31-1, 2**30, 2**30-1)
        self.source.write_bytes(raw)
        args = ["compare", plan(), plan()]
        self.invoke(*args, data=raw, expected=b"frozen\nequal 16\n")
        self.assert_changed_last_sample(args, raw, raw)

    def assert_changed_last_sample(self, args, raw, expected):
        self.source.write_bytes(raw)
        with subprocess.Popen([self.binary, *args], stdin=subprocess.PIPE, env={}, cwd=self.root,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
            try:
                self.assertTrue(select.select([child.stdout], [], [], 5)[0], "snapshot timeout")
                self.assertEqual(os.read(child.stdout.fileno(), 7), b"frozen\n")
                # Same inode, timestamp, size, signed endpoints and peak.
                st = self.source.stat()
                self.source.write_bytes(raw[:-4] + struct.pack("<i", 2**30))
                os.utime(self.source, ns=(st.st_atime_ns, st.st_mtime_ns))
                out, err = child.communicate(expected, timeout=5)
                self.assertEqual((child.returncode, out, err), (1, b"", b"source changed\n"))
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=2)

    def test_original_bytes_at_every_depth(self):
        for fmt, bits in (("S16_LE", 16), ("S24_IN32_LE", 24), ("S32_LE", 32)):
            limit = 1 << (bits - 1)
            frame = struct.Struct("<hh" if bits == 16 else "<ii").pack
            pair = frame(-limit, limit - 1) + frame(-1, 0)
            for rate, count in ((44100, 1), (48000, 4096), (88200, 4097), (96000, 960000)):
                tail = frame(limit // 2, limit // 2 - 1)
                raw = (pair * (count // 2))[:(count - 1) * len(tail)] + tail
                self.source.write_bytes(raw)
                spec = plan(frames=count, rate_hz=rate, format=fmt)
                self.invoke("compare", spec, spec, data=raw, expected=f"frozen\nequal {len(raw)}\n".encode())
                self.assertEqual(self.source.read_bytes(), raw)
        self.assertEqual(list(self.root.iterdir()), [self.source])

    def test_explicit_identity_and_wrong_reference(self):
        raw = bytes(range(16))
        self.source.write_bytes(raw)
        spec = plan(nodes=[dict(id="bypass", input="source")])
        for _ in range(2):
            self.invoke("compare", spec, spec, data=raw, expected=b"frozen\nequal 16\n")
        for changed in (raw[:-1], raw[:-1] + b"\0", raw[4:8] + raw[:4] + raw[8:]):
            self.invoke("compare", spec, spec, data=changed, expected=b"frozen\n", error=b"byte mismatch\n")
        self.invoke("compare", spec, spec, data=raw+b"\0", expected=b"frozen\n", error=b"fixture I/O failed\n")

    def test_invalid_before_source_access(self):
        # No source exists here. Every malformed request must fail before open.
        identity = dict(id="bypass", input="source")
        for nodes in ([dict(id="filter", input="source")], [identity, identity],
                      [dict(id="bypass", input="bypass")], [dict(id="bypass", input="sidechain")]):
            spec = plan(nodes=nodes)
            self.invoke("compare", spec, spec, error=b"unsupported graph\n")
        for spec in ("{", '{"nodes":[],' + plan()[1:], plan(seed=0), plan(asset="private-marker"),
                     plan(nodes=[dict(identity, coefficient=1)]), plan(permission=True),
                     plan(destination="file"), plan(tail="full"), plan(schema="other"),
                     plan(channels=["FR", "FL"]), " " * 1024 + plan()):
            self.invoke("compare", spec, spec, error=b"invalid plan\n")
        for spec, message in ((plan(rate_hz=192000), b"invalid PCM rate\n"),
                              (plan(format="S24_LE"), b"invalid PCM format\n"),
                              (plan(frames=480001), b"invalid PCM frame count (maximum 10 seconds)\n")):
            self.invoke("compare", spec, spec, error=message)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_changed_plan_invalidates_frozen_output(self):
        raw = bytes(16)
        self.source.write_bytes(raw)
        for change in (plan(rate_hz=44100), plan(format="S24_IN32_LE"), plan(frames=1),
                       plan(seed=1), plan(asset="private-marker"), plan(destination="export"),
                       plan(tail="full"), plan(channels=["FR", "FL"]), plan(permission=True),
                       plan(nodes=[dict(id="bypass", input="source")]),
                       plan(nodes=["eq", "delay"]), plan(nodes=["delay", "eq"])):
            self.invoke("compare", plan(), change, data=raw, expected=b"frozen\n", error=b"plan changed\n")

    def test_extent_budget_before_any_sink(self):
        # Geometry only. An aligned odd-length symmetric FIR omits equal ends.
        for rate in (44100, 48000, 88200, 96000):
            n = rate * 10
            def extent(count, taps, policy, expected=b"", error=b""):
                self.invoke("extent", str(rate), str(count), str(taps), policy, expected=expected, error=error)
            extent(n, 513, "reference", f"full {n+512} start 0 kept {n+512}\n".encode())
            extent(n, 513, "aligned", f"full {n+512} start 256 kept {n}\n".encode())
            extent(n, 513, "full", error=b"output limit\n")
            extent(n-512, 513, "full", f"full {n} start 0 kept {n}\n".encode())
            extent(n-511, 513, "full", error=b"output limit\n")
            extent(n, 65537, "reference", f"full {n+65536} start 0 kept {n+65536}\n".encode())
            for count, taps in ((0, 1), (n+1, 1), (n, 65538), (n, 0), (2**64-1, 1), (n, 2**64-1)):
                extent(count, taps, "reference", error=b"invalid extent\n")
            extent(n, 512, "aligned", error=b"fractional crop\n")
        self.invoke("extent", "192000", "1", "1", "full", error=b"invalid extent\n")
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
