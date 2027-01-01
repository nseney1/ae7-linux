"""A disposable bypass comparison on original synthetic inputs. No output sink."""
import json
import os
from pathlib import Path
import select
import struct
import subprocess
import tempfile
import unittest

from quality_build import build


def plan(**values):
    spec = dict(schema="ae7.render.fixture.v1", rate_hz=48000, format="S32_LE", frames=2,
                channels=["FL", "FR"], nodes=[], tail="aligned", destination="memory")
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

    def test_bypass_and_changed_final_sample(self):
        raw = struct.pack("<iiii", -2**31, 2**31-1, 2**30, 2**30-1)
        self.source.write_bytes(raw)
        args = ["compare", plan(), plan()]
        self.invoke(*args, data=raw, expected=b"frozen\nequal 16\n")
        with subprocess.Popen([self.binary, *args], stdin=subprocess.PIPE, env={}, cwd=self.root,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
            try:
                self.assertTrue(select.select([child.stdout], [], [], 5)[0], "snapshot timeout")
                self.assertEqual(os.read(child.stdout.fileno(), 7), b"frozen\n")
                # Same inode, timestamp, size, signed endpoints and peak.
                st = self.source.stat()
                self.source.write_bytes(raw[:-4] + struct.pack("<i", 2**30))
                os.utime(self.source, ns=(st.st_atime_ns, st.st_mtime_ns))
                out, err = child.communicate(raw, timeout=5)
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
