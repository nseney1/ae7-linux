"""A finite offline distribution comparison. No installation or device access."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cli import BUILD

ROOT = BUILD.parent
CHECK = ROOT / "tests/quality_scope.py"
SOURCE = ["a"*40, "b"*40, "c"*64]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    raw = json.dumps(data).encode()
    path.write_bytes(raw)
    return [path, digest(raw)]


class Scope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.getuid() or os.path.lexists("/dev/snd"):
            raise RuntimeError("requires an ordinary account without /dev/snd")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.paths = {}
        version = (ROOT / "packaging/debian/changelog").read_text().splitlines()[0].split()[1].strip("()")
        for component, suffix in (("cli", ""), ("desktop", "-desktop")):
            subprocess.run([sys.executable, "-B", "packaging/build.py", *(["--desktop"] if suffix else [])],
                           env=dict(os.environ, AE7_OUT=str(cls.root)), cwd=ROOT,
                           capture_output=True, timeout=60, check=True)
            cls.paths[component] = [BUILD / ("ae7"+suffix), cls.root / f"ae7-linux{suffix}_{version}_amd64.deb"]
        run = subprocess.run([sys.executable, "-B", ROOT / "tests/quality_matrix.py", "--measure"],
                             cwd=ROOT, capture_output=True, timeout=200, check=True)
        cls.grid = json.loads(run.stdout)
        native = {"schema": 2, "kernels": {"mint-22.3": "7.0.0-56-generic",
                                           "ubuntu-24.04": "6.8.0-100-generic"}, "records": []}
        # Obtain the actual native inventory from its public checker. The
        # following passes describe a disposable accounting fixture only.
        fixture = cls.root / "fixture.json"
        for component, (exe, deb) in cls.paths.items():
            write(fixture, native)
            raw = subprocess.check_output([sys.executable, "-B", ROOT / "tests/qualification.py", component,
                                           "--binary", exe, "--archive", deb, "--records", fixture, "--json"],
                                          timeout=5)
            report = json.loads(raw)
            for cell in report["missing"]:
                row = dict(cell, component=component, result="passed", binary=report["binary"],
                           archive=report["archive"] if cell["route"] in ("package", "release") else None,
                           date="2026-01-01", method="fixture", observation="private-marker",
                           settings="simulated", endpoint="synthetic", evidence="docs/compatibility.md#operator-result")
                if row["route"] == "release":
                    row["additional_routes"] = []
                native["records"].append(row)
        cls.fixture = native
        cls.pair = json.loads((ROOT / "docs/specs/audio-quality/analysis-evidence-delivery.json").read_bytes())
        for row in cls.pair:
            row["build"].update(dirty=False, revision=SOURCE[0], inputs=SOURCE[2],
                                binary=cls.grid["binary"], archive=digest(cls.paths["cli"][1].read_bytes()))

    def setUp(self):
        self.native = deepcopy(self.fixture)
        self.matrix = deepcopy(self.grid)
        self.history = deepcopy(self.pair)
        self.artifacts = deepcopy(self.paths)
        self.source = SOURCE.copy()
        self.probe = self.grid["probe"]
        self.routes = []

    def command(self, *options, raw=b"", code=0, sealed=None):
        pins = {}
        for key in ("native", "history", "matrix"):
            pins[key] = write(self.root / (key+".json"), getattr(self, key))
            if sealed and key in sealed:
                pins[key][1] = sealed[key]
        inputs = ["--source", *self.source, "--probe", self.probe, "--native", *pins["native"]]
        for component, paths in self.artifacts.items():
            inputs += ["--"+component, *paths]
        for route in self.routes:
            inputs += ["--include", route]
        if "--check" in options:
            inputs += ["--matrix", *pins["matrix"], "--history", *pins["history"]]
        result = subprocess.run([sys.executable, "-B", CHECK, *options, *inputs], input=raw,
                                capture_output=True, cwd=self.root, timeout=12)
        self.assertEqual(result.returncode, code, result.stderr or result.stdout[:250])
        self.assertNotIn(b"private-marker", result.stdout+result.stderr)
        self.assertNotIn(str(self.root).encode(), result.stdout+result.stderr)
        if code == 2:
            self.assertEqual((result.stdout, result.stderr), (b"", b"invalid quality scope\n"))
            return
        self.assertEqual(result.stderr, b"")
        self.assertLessEqual(len(result.stdout), 65536)
        self.assertEqual(result.stdout.count(b"\n"), 1)
        data = json.loads(result.stdout)
        self.assertFalse(data["publication_authorized"])
        self.assertFalse(data["release"])
        return data

    def plan(self):
        return self.command("--plan")

    def check(self, plan, code=1, *, pin=None, sealed=None):
        raw = plan if isinstance(plan, bytes) else json.dumps(plan).encode()
        result = self.command("--check", pin or digest(raw), code=code, raw=raw, sealed=sealed)
        if result is not None:
            self.assertIs(result["comparison_complete"], code == 0)
        return result

    def test_exact_scope(self):
        plan = self.plan()
        self.assertEqual(plan["schema"], "ae7.quality-scope.v1")
        self.assertEqual(plan["source"]["tree"], SOURCE[1])
        self.assertEqual(plan["analysis"]["slots"], ["FL", "FR"])
        self.assertEqual(plan["analysis"]["rates_hz"], [44100, 48000, 88200, 96000])
        self.assertEqual(plan["analysis"]["formats"]["S24_IN32_LE"], [24, 32])
        self.assertEqual(plan["analysis"]["processing"], [])
        self.assertEqual(plan["analysis"]["excluded_tasks"], [f"Q{i:02d}" for i in range(3, 17)])
        self.assertEqual(plan["native"]["additional_routes"], [])
        self.assertEqual(plan["native"]["environments"], ["alsa-only", "desktop"])
        for component, pair in self.paths.items():
            actual = plan["artifacts"][component]
            self.assertEqual(actual["binary"], digest(pair[0].read_bytes()))
            self.assertEqual(actual["archive"], digest(pair[1].read_bytes()))
            self.assertEqual(actual["abi"], "linux-amd64")
            self.assertEqual(set(actual["notices"]), {"LICENSE", "blood/LICENSE", "blood/UNICODE-LICENSE.txt",
                                                      "blood/THIRD-PARTY-NOTICES.md", "copyright"})
            self.assertIn("libasound.so.2", actual["needed"])
        result = self.check(plan, 0)
        self.assertEqual(result["native"]["cli"]["passed"], 100)
        self.assertEqual(result["native"]["desktop"]["passed"], 58)
        self.assertTrue(result["quality_complete"])
        self.assertEqual(result["matrix"]["observed"], 26)

    def test_native_pass_cannot_fill_missing_quality(self):
        plan = self.plan()
        self.history.pop()
        result = self.check(plan)
        self.assertTrue(result["native_complete"])
        self.assertFalse(result["quality_complete"])
        self.assertEqual(result["history"]["missing"], ["Q02"])
        self.history = deepcopy(self.pair)
        self.matrix["cases"][-1]["channels"][1]["energy"] += 1
        result = self.check(plan)
        self.assertEqual(result["matrix"]["failures"], [26])
        self.assertTrue(result["native_complete"])
        self.matrix = deepcopy(self.grid)
        self.history[0]["stimulus"]["rights"] = "withdrawn"
        self.check(plan, 2)

    def test_even_a_passing_history_cannot_lose_a_trial(self):
        plan = self.plan()
        self.history.append(dict(self.history[-1], id=3))
        pins = {"history": digest(json.dumps(self.history).encode())}
        self.check(plan, 0, sealed=pins)
        self.history.pop()
        self.assertEqual(self.check(plan, sealed=pins)["changed_records"], ["history"])
        other = deepcopy(self.history[-1])
        other.update(id=3, results=None, status="timed-out", reason="timeout")
        self.history.extend([other, dict(self.history[-1], id=4)])
        self.assertEqual(self.check(plan)["history"]["failures"], [3])
        for key in ("matrix", "native"):
            self.assertIn(key, self.check(plan, sealed={key: "0"*64})["changed_records"])

    def test_native_package_and_kernel_identity(self):
        plan = self.plan()
        for name in self.paths:
            for route in ("package", "release"):
                row = next(r for r in self.native["records"] if r["component"] == name and r["route"] == route)
                old = row["archive"]
                row["archive"] = "f"*64
                result = self.check(plan)
                self.assertTrue(result["quality_complete"])
                self.assertFalse(result["native_complete"])
                self.assertEqual(result["native"][name]["missing"], 1)
                row["archive"] = old
        self.native["kernels"]["mint-22.3"] = "7.0.0-57-generic"
        self.assertFalse(self.check(plan)["scope_matches"])
        self.native["kernels"]["ubuntu-24.04"] = None
        self.assertFalse(self.check(self.plan())["native_complete"])

    def test_union_and_explicit_optional_routes(self):
        plan = self.plan()
        self.routes = ["optical-pcm"]
        extra = self.plan()
        self.assertEqual(extra["native"]["additional_routes"], self.routes)
        self.assertFalse(self.check(plan)["scope_matches"])
        self.assertFalse(self.check(extra)["native_complete"])
        self.routes = []
        retained = self.check(extra)
        self.assertFalse(retained["native_complete"])
        self.assertTrue(retained["scope_matches"])
        self.assertEqual(retained["native"]["cli"]["missing"], 20)
        self.assertEqual(retained["additional_routes"], ["optical-pcm"])
        self.assertFalse(self.check(extra, pin="f"*64)["scope_matches"])
        release = next(r for r in self.native["records"] if r["route"] == "release")
        release["additional_routes"] = ["optical-pcm"]
        result = self.check(extra)
        self.assertTrue(result["scope_matches"])
        self.assertFalse(result["native_complete"])
        self.assertFalse(self.check(plan)["scope_matches"])
        self.routes = ["private-marker"]
        self.command("--plan", code=2)

    def test_manifest_tamper_and_resubmission(self):
        plan = self.plan()
        self.assertFalse(self.check(plan, pin="f"*64)["scope_matches"])
        for group, field, bad in (("analysis", "methods", ["Q03"]), ("analysis", "processing", ["amplify"]),
                                  ("analysis", "order", list(reversed(plan["analysis"]["order"]))),
                                  ("analysis", "output", "private-marker"), ("analysis", "formats", {}),
                                  ("analysis", "rights", "withdrawn"), ("analysis", "calibration", "acoustic"),
                                  ("analysis", "slots", ["FR", "FL"]), ("source", "dirty", 0),
                                  ("native", "environments", ["desktop"]), ("native", "additional_routes", ["mirror"])):
            forged = deepcopy(plan)
            forged[group][field] = bad
            self.assertFalse(self.check(forged)["scope_matches"])
        for i, change in enumerate(("d"*40, "e"*40, "f"*64)):
            self.source[i] = change
            self.assertFalse(self.check(plan)["scope_matches"])
            self.source[i] = SOURCE[i]
        self.probe = "d"*64
        self.assertFalse(self.check(plan)["matrix"]["matched"])
        self.history[0]["build"]["dirty"] = True
        self.assertEqual(self.check(plan)["history"]["stale"], [1])

    def test_bounded_records_and_arguments(self):
        plan = self.plan()
        for raw in (b"{", b'{"k":0,"k":1}', b"["*10000+b"]"*10000, b"\xff", b"{}"+b" "*65535):
            self.check(raw, 2)
        self.command("--plan", "--secret", "private-marker", code=2)
        self.command("--plan", "--source", *SOURCE, code=2)
        self.command("--plan", "--check", "0"*64, code=2)
        self.probe = self.grid["binary"]
        self.command("--plan", code=2)
        self.probe = self.grid["probe"]
        self.native["schema"] = 1
        self.check(plan, 2)
        self.native = deepcopy(self.fixture)
        self.native["kernels"]["mint-22.3"] = "private-marker"
        self.command("--plan", code=2)
        self.native = deepcopy(self.fixture)
        self.native["records"][-1]["date"] = "2999-01-01"
        self.command("--plan", code=2)

    def test_supplied_files_do_not_select_other_packages(self):
        plan = self.plan()
        for index in range(2):
            self.artifacts["desktop"][index] = self.paths["cli"][index]
            self.check(plan, 2)
            self.artifacts = deepcopy(self.paths)
        fake = self.root / "private-marker"
        fake.write_bytes(b"malformed package")
        self.artifacts["cli"][1] = fake
        self.check(plan, 2)
        link = self.root / "linked"
        link.symlink_to(self.paths["cli"][1])
        self.artifacts["cli"][1] = link
        self.check(plan, 2)
        fifo = self.root / "pipe"
        os.mkfifo(fifo)
        self.artifacts["cli"][1] = fifo
        self.check(plan, 2)

    def test_changed_notice_and_undisclosed_payload(self):
        plan = self.plan()
        for idx, relative in enumerate(("LICENSE", "blood/UNICODE-LICENSE.txt", "private-marker")):
            directory = self.root / f"stage{idx}"
            out = self.root / f"changed{idx}.deb"
            subprocess.run(["dpkg-deb", "--raw-extract", self.paths["cli"][1], directory],
                           capture_output=True, check=True, timeout=10)
            (directory / "usr/share/doc/ae7-linux" / relative).write_bytes(b"private-marker")
            subprocess.run(["dpkg-deb", "--root-owner-group", "--threads-max=1", "--build", directory, out],
                           capture_output=True, check=True, timeout=15)
            self.artifacts["cli"][1] = out
            self.check(plan, 2)

    def test_control_file_policy_and_checksums(self):
        for fault in ("dependencies", "additional", "version", "contact", "size", "description",
                      "checksum", "missing"):
            with self.subTest(fault=fault):
                folder = self.root / fault
                out = self.root / (fault+".deb")
                subprocess.run(["dpkg-deb", "--raw-extract", self.paths["desktop"][1], folder],
                               capture_output=True, check=True, timeout=10)
                control = folder / "DEBIAN/control"
                checksums = folder / "DEBIAN/md5sums"
                if fault == "dependencies":
                    control.write_text(control.read_text().replace("libasound2t64", "libc6"))
                elif fault == "additional":
                    control.write_text(control.read_text().replace("Depends:", "Pre-Depends: libc6\nDepends:"))
                elif fault == "version":
                    before, after = control.read_text().split("libc6 (>= ")
                    control.write_text(before+"libc6 (>= 1.0-private-marker)"+after.split(")", 1)[1])
                elif fault == "contact":
                    control.write_text(control.read_text().replace("ae7-linux.invalid", "private-marker.invalid"))
                elif fault == "size":
                    before, after = control.read_text().split("Installed-Size: ")
                    control.write_text(before+"Installed-Size: 1\n"+after.split("\n", 1)[1])
                elif fault == "description":
                    control.write_text(control.read_text().replace(" AE-7.", " private-marker."))
                elif fault == "checksum":
                    checksums.write_bytes(b"0" * 32 + checksums.read_bytes()[32:])
                else:
                    checksums.rename(self.root / "removed-checksums")
                subprocess.run(["dpkg-deb", "--root-owner-group", "--threads-max=1", "--build", folder, out],
                               capture_output=True, check=True, timeout=15)
                self.artifacts["desktop"][1] = out
                self.command("--plan", code=2)


if __name__ == "__main__":
    unittest.main()
