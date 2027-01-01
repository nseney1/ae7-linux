"""Public checks for evidence accounting. No kernel, device or service access."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("qualification.py")
BUILD = SCRIPT.parents[1] / "build/ae7"
PLATFORM = "mint-22.3"
KERNEL = "7.0.0-56-generic"


class Qualification(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "matrix.json"
        self.records = []
        self.data = {"schema": 1, "kernels": {PLATFORM: KERNEL, "ubuntu-24.04": None},
                     "records": self.records}
        self.sample = dict(component="cli", platform=PLATFORM, kernel=KERNEL,
                           environment="desktop", route="sb1521-3.5", test="operator",
                           result="passed", date="2027-01-01", endpoint="inner socket",
                           settings="synthetic stereo", method="fixture example",
                           observation="synthetic result only", evidence="docs/compatibility.md#operator-result",
                           binary=hashlib.sha256(BUILD.read_bytes()).hexdigest(), archive=None)

    def invoke(self, *args, result=0, message="", raw=None, component="cli"):
        self.file.write_text(json.dumps(self.data) if raw is None else raw)
        p = subprocess.run([sys.executable, "-B", SCRIPT, component, "--records", self.file,
                            "--binary", BUILD, "--json", *args], timeout=5, text=True, capture_output=True)
        self.assertEqual(p.returncode, result, p.stderr or p.stdout[:300])
        self.assertNotIn("Traceback", p.stderr)
        if message:
            self.assertIn(message, p.stderr)
            self.assertFalse(p.stdout)
            return
        return json.loads(p.stdout)

    def test_inventory_identifies_missing_cells_before_release(self):
        data = self.invoke("--require", result=1)
        self.assertFalse(data["complete"])
        self.assertEqual(data["passed"], [])
        self.assertEqual({row["platform"] for row in data["missing"]}, {PLATFORM, "ubuntu-24.04"})
        groups = {(r["platform"], r["environment"]) for r in data["missing"]}
        self.assertEqual(groups, {(p, e) for p in (PLATFORM, "ubuntu-24.04")
                                  for e in ("alsa-only", "desktop")})
        tests = {r["test"] for r in data["missing"]}
        self.assertTrue({"cold-boot", "resume", "alternate-order", "multiple-cards", "install",
                         "upgrade", "removal", "operator", "configuration", "transfer",
                         "qualification"}.issubset(tests))
        self.assertTrue(all(r["kernel"] is None for r in data["missing"]
                            if r["platform"] == "ubuntu-24.04"))

    def test_a_pass_is_bound_to_one_environment_kernel_build_route_and_method(self):
        self.records.append(self.sample)
        data = self.invoke("--require", result=1)
        row, = data["passed"]
        self.assertEqual((row["platform"], row["environment"], row["test"], row["route"]),
                         (PLATFORM, "desktop", "operator", "sb1521-3.5"))
        for field, value in (("kernel", "other"), ("environment", "fixture"),
                             ("environment", "socket-isolated"), ("environment", "disposable"),
                             ("binary", "f" * 64), ("platform", "ubuntu-24.04"),
                             ("result", "blocked"), ("result", "rejected"), ("result", "unsupported")):
            with self.subTest(field=field, value=value):
                self.records[:] = [{**self.sample, field: value}]
                data = self.invoke("--require", result=1)
                self.assertEqual(data["passed"], [])
                self.assertEqual(len(data["other"]), 1)

    def test_no_cross_component_or_route_credit(self):
        self.records.append(self.sample)
        data = self.invoke(component="desktop")
        self.assertEqual(data["passed"], [])
        self.assertTrue(all(r["route"] not in ("sb1521-3.5", "stereo") for r in data["missing"]))
        self.assertFalse(any(r["test"] == "enabled" and r["environment"] == "alsa-only"
                             for r in data["missing"]))
        self.assertTrue({"absent", "disabled", "enabled", "disconnected", "removed"}.issubset(
            {r["test"] for r in data["missing"]}))
        data = self.invoke("--include", "optical-ac3", "--include", "duplex-latency")
        self.assertTrue(any(row["route"] == "optical-ac3" and row["test"] == "receiver"
                            for row in data["missing"]))
        self.assertTrue(any(row["route"] == "duplex-latency" and row["test"] == "measurement"
                            for row in data["missing"]))

    def test_duplicate_or_invalid_evidence_fails_closed(self):
        self.records.extend([self.sample, {**self.sample, "result": "blocked"}])
        self.invoke(result=2, message="duplicate evidence cell")
        self.invoke(result=2, raw='{"schema":1,"schema":1}', message="duplicate JSON key")
        self.invoke(result=2, raw="{", message="invalid JSON")
        for field, value in (("binary", "short"), ("archive", "wrong"), ("date", "2026-02-30"),
                             ("evidence", "../unrelated"), ("method", " "),
                             ("observation", ""), ("kernel", ""),
                             ("result", "supported"), ("test", "measured-by-sight")):
            self.records[:] = [{**self.sample, field: value}]
            self.invoke(result=2, message=field)
        self.records[:] = [{**self.sample, "route": "package", "test": "install"}]
        self.invoke(result=2, message="archive")

    def test_release_decision_is_specific_to_the_archive(self):
        self.records.append({**self.sample, "route": "release", "test": "qualification"})
        self.invoke(result=2, message="archive")
        self.records[:] = [{**self.sample, "archive": "c" * 64}]
        self.invoke(result=2, message="archive")

    def test_full_synthetic_coverage_still_needs_exact_package_and_explicit_qualification(self):
        self.data["kernels"]["ubuntu-24.04"] = "ubuntu-kernel"
        archive = Path(self.file.parent) / "package"
        archive.write_bytes(b"fixture package identity only")
        sha = hashlib.sha256(archive.read_bytes()).hexdigest()
        args = ("--archive", archive, "--require")
        empty = self.invoke(*args, result=1)
        for row in empty["missing"]:
            self.records.append({**self.sample, **row, "archive": sha if row["route"] in ("package", "release") else None})
        # The legacy proof omits the route scope of its release decisions.
        # It preserves the other results but cannot qualify a new release.
        legacy = self.invoke(*args, result=1)
        self.assertEqual({row["route"] for row in legacy["missing"]}, {"release"})
        self.data["schema"] = 2
        for row in self.records:
            if row["route"] == "release":
                row["additional_routes"] = []
        data = self.invoke(*args)
        self.assertTrue(data["complete"])
        self.assertEqual(data["missing"], [])
        self.assertFalse(data["publication_authorized"])
        expanded = self.invoke(*args, "--include", "monitor", result=1)
        self.assertEqual({r["route"] for r in expanded["missing"]}, {"release", "monitor"})
        for row in self.records:
            if row["route"] == "release":
                row["additional_routes"] = ["monitor"]
        required = self.invoke(*args, result=1)
        self.assertEqual(required["additional_routes"], ["monitor"])
        self.assertEqual({r["route"] for r in required["missing"]}, {"monitor"})
        self.records.extend({**self.sample, **r} for r in required["missing"])
        self.assertTrue(self.invoke(*args)["complete"])
        self.assertFalse(self.invoke("--require", result=1)["complete"])
        archive.write_bytes(b"changed package")
        changed = self.invoke(*args, result=1)
        self.assertEqual(changed["additional_routes"], [])
        self.assertEqual({row["route"] for row in changed["missing"]}, {"package", "release"})

    def test_route_claims_are_explicit_and_component_specific(self):
        self.data["schema"] = 2
        row = {**self.sample, "archive": "a" * 64, "route": "release", "test": "qualification"}
        self.records[:] = [row]
        self.invoke(result=2, message="additional_routes")
        for routes in (True, "monitor", ["status"], ["monitor", "monitor"], ["monitor", "line"], [[]]):
            self.records[:] = [dict(row, additional_routes=routes)]
            self.invoke(result=2, message="additional_routes")
        self.records[:] = [dict(row, component="desktop", additional_routes=["monitor"])]
        self.invoke(result=2, message="additional_routes")
        self.records[:] = [dict(row, component="desktop", additional_routes=[])]
        self.assertEqual(self.invoke(component="desktop")["additional_routes"], [])
        self.records[:] = [dict(self.sample, additional_routes=[])]
        self.invoke(result=2, message="unknown record fields")

    def test_conflicting_declarations_cannot_reduce_scope(self):
        self.data["schema"] = 2
        archive = self.file.parent / "archive"
        archive.write_bytes(b"fixture")
        row = dict(self.sample, archive=hashlib.sha256(archive.read_bytes()).hexdigest(),
                   route="release", test="qualification")
        self.records.extend([dict(row, additional_routes=["line"]),
                             dict(row, environment="alsa-only", additional_routes=["monitor"]),
                             dict(row, binary="0" * 64, additional_routes=["mirror"]),
                             dict(row, environment="fixture", additional_routes=["optical-pcm"])])
        data = self.invoke("--archive", archive, "--require", result=1)
        self.assertEqual(data["additional_routes"], ["line", "monitor"])
        self.assertEqual(data["passed"], [])


if __name__ == "__main__":
    unittest.main()
