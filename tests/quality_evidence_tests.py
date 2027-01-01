"""Exercise only the separate, finite offline evidence profile."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.binary = self.root / "cli"
        self.archive = self.root / "package"
        self.binary.write_bytes(b"synthetic binary")
        self.archive.write_bytes(b"synthetic archive")
        self.records = []
        for task, method in (("Q01", "silence-v1"), ("Q02", "energy-v1")):
            self.records.append({
                "schema": "ae7.quality-evidence.v1", "task": task, "id": len(self.records)+1,
                "at": "2026-01-01T00:00:00Z", "supersedes": None, "claim": method,
                "class": "fixture", "status": "passed", "reason": None,
                "build": {"component": "cli", "revision": "a"*40, "inputs": "b"*64, "dirty": True,
                          "binary": hashlib.sha256(self.binary.read_bytes()).hexdigest(),
                          "archive": hashlib.sha256(self.archive.read_bytes()).hexdigest(),
                          "toolchain": "blood-0.0.29-clang-19.1.1-generic", "alsa": "1.2.11"},
                "environment": "linux-amd64-device-free",
                "stimulus": {"generator": method, "rights": "original-MIT", "slots": ["FL","FR"],
                             "rate_hz": 48000 if task == "Q01" else 96000,
                             "format": "S16_LE" if task == "Q01" else "S32_LE",
                             "frames": 2 if task == "Q01" else 960000},
                "path": "analyze-pcm-v1", "apparatus": "digital-only",
                "protocol": "exact-silence" if task == "Q01" else "python-integer-limbs",
                "results": {"quantity": "mismatches", "unit": "count", "value": 0},
                "recovery": "unchanged", "evidence": "docs/specs/audio-quality/evidence.md#offline-analysis"
            })

    def check(self, code, raw=None):
        result = subprocess.run([sys.executable, "-B", Path(__file__).with_name("quality_evidence.py"),
                                 self.binary, self.archive, "a"*40, "b"*64],
                                input=raw if raw is not None else json.dumps(self.records).encode(),
                                capture_output=True, timeout=5)
        self.assertNotIn(b"private-marker", result.stdout + result.stderr)
        self.assertEqual(result.returncode, code, result.stderr)
        if code == 2:
            self.assertEqual((result.stdout, result.stderr), (b"", b"invalid offline evidence\n"))
        else:
            self.assertEqual(result.stderr, b"")
            self.assertFalse(json.loads(result.stdout)["release"])
            return json.loads(result.stdout)

    def test_changed_artifact(self):
        self.check(0)
        self.binary.write_bytes(b"replacement")
        self.check(1)
        self.binary.write_bytes(b"synthetic binary")
        self.archive.write_bytes(b"new package")
        self.check(1)

    def test_missing_and_conflicting(self):
        good = self.records.pop()
        self.assertEqual(self.check(1)["missing"], ["Q02"])
        failed = deepcopy(good)
        failed.update(status="failed", reason="mismatch")
        failed["results"]["value"] = 1
        self.records.append(failed)
        good.update(id=3, at="2026-01-01T00:00:01Z")
        self.records.append(good)
        self.assertEqual(self.check(1)["first_failure"], 2)
        good["supersedes"] = 2
        self.assertEqual(self.check(1)["counts"], {"passed": 2, "failed": 1})
        good["supersedes"] = 3
        self.check(2)

    def test_changed_identity_and_scope(self):
        for field, value in (("revision", "c"*40), ("inputs", "d"*64)):
            self.records[0]["build"][field] = value
            self.check(1)
        for field, value in (("claim", "optional"), ("class", "electrical"),
                             ("recovery", "unknown"), ("task", "Q08"),
                             ("evidence", "https://private-marker"), ("at", "2999-01-01T00:00:00Z")):
            bad = deepcopy(self.records)
            bad[0][field] = value
            self.check(2, json.dumps(bad).encode())
        self.records[0]["stimulus"]["rights"] = "withdrawn"
        self.check(2)

    def test_canaries_and_types(self):
        for field in self.records[0]:
            bad = deepcopy(self.records)
            bad[0][field] = "private-marker"
            self.check(2, json.dumps(bad).encode())
        for group, key, value in (("stimulus", "frames", True), ("stimulus", "frames", 2.0),
                                  ("results", "unit", "LU"), ("results", "value", False),
                                  ("build", "dirty", 1), ("build", "action", "private-marker")):
            bad = deepcopy(self.records)
            bad[0][group][key] = value
            self.check(2, json.dumps(bad).encode())

    def test_bounded_strict_input(self):
        for raw in (b"x"*65537, b"\xff", b"[[[[[[[[[0]]]]]]]]]", b"[NaN]", b"[1e999]",
                    b'[{"task":"Q01","task":"Q02"}]', b"[null]", b"{}"):
            self.check(2, raw)

    def test_unavailable(self):
        row = self.records[1]
        row.update(status="timed-out", reason="timeout", results=None)
        self.assertEqual(self.check(1)["missing"], ["Q02"])
        row["reason"] = None
        self.check(2)


if __name__ == "__main__":
    unittest.main()
