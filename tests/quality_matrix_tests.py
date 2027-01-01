"""Exercise the device-free measurement and validation processes."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from analysis import BITS, BUILD, RATES


SCRIPT = Path(__file__).with_name("quality_matrix.py")


def invoke(*args, raw=b"", timeout=5):
    return subprocess.run([sys.executable, "-B", SCRIPT, *args], input=raw,
                          capture_output=True, timeout=timeout)


class Matrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = invoke("--measure", timeout=200)
        if run.returncode:
            raise AssertionError((run.returncode, run.stderr[:200]))
        cls.measured = run.stdout
        cls.diagnostic = run.stderr
        cls.data = json.loads(run.stdout)
        cls.cli = hashlib.sha256((BUILD / "ae7").read_bytes()).hexdigest()

    def verify(self, raw, code, *pins):
        result = invoke("--check", *(pins or (self.cli, self.data["probe"])), raw=raw)
        self.assertNotIn(b"private-marker", result.stdout+result.stderr)
        self.assertEqual(result.returncode, code, result.stderr)
        if code == 2:
            self.assertEqual((result.stdout, result.stderr), (b"", b"invalid analysis matrix\n"))
        else:
            self.assertEqual(result.stderr, b"")
            report = json.loads(result.stdout)
            self.assertIs(report["release"], False)
            self.assertIs(report["matched"], code == 0)
            return report

    def test_actual_matrix(self):
        self.assertEqual(self.diagnostic, b"")
        self.assertLessEqual(len(self.measured), 65536)
        self.assertEqual(self.measured.count(b"\n"), 1)
        self.assertNotIn(b"/", self.measured)
        self.assertEqual(self.data["schema"], "ae7.analysis-matrix.v1")
        self.assertEqual(self.data["binary"], self.cli)
        self.assertRegex(self.data["probe"], "^[a-f0-9]{64}$")
        self.assertNotEqual(self.data["probe"], self.cli)
        report = self.verify(self.measured, 0)
        self.assertEqual((report["expected"], report["observed"], report["failures"]), (26, 26, []))
        cases = self.data["cases"]
        self.assertEqual(len(cases), 26)
        self.assertEqual([row["pattern"] for row in cases[:2]], ["silence-v1", "energy-v1"])
        self.assertEqual([row["frames"] for row in cases[:2]], [2, 960000])
        for slot in cases[0]["channels"]:
            self.assertEqual(slot["energy"], 0)
            self.assertIsNone(slot["rms_nanodbfs"])
        for index, scale in enumerate((2**31, 2**31-1)):
            self.assertEqual(cases[1]["channels"][index]["energy"], 960000*scale*scale)
        expected = {(rate, fmt, method) for rate in RATES for fmt in BITS
                    for method in ("tail-v1", "maximum-v1")}
        self.assertEqual({(c["rate_hz"], c["format"], c["pattern"]) for c in cases[2:]}, expected)
        for row in cases[2:]:
            left, right = row["channels"]
            self.assertEqual((left["slot"], right["slot"]), ("FL", "FR"))
            scale = 1 << (BITS[row["format"]]-1)
            if row["pattern"] == "tail-v1":
                self.assertEqual(row["frames"], 4097)
                self.assertEqual(left["energy"], 1024*(scale**2+(scale-1)**2+1)+9)
                self.assertEqual(right["energy"], 1024*(1+4+(scale//2)**2)+49)
                self.assertEqual(left["zeros"], 1024)
            else:
                frames = row["rate_hz"]*10
                self.assertEqual(row["frames"], frames)
                self.assertEqual(left["energy"], (frames-1)*scale**2+1)
                self.assertEqual(right["energy"], (frames-1)*(scale-1)**2+1)
                self.assertEqual(left["negative_full_scale"], frames-1)
                self.assertEqual(right["positive_full_scale"], frames-1)

    def test_lost_trial_wrong_limb_and_rounded_levels(self):
        for field in ("energy", "zeros", "negative_full_scale", "peak_abs", "positive_full_scale",
                      "peak_nanodbfs", "rms_nanodbfs"):
            with self.subTest(field=field):
                bad = deepcopy(self.data)
                bad["cases"][-1]["channels"][1][field] += 1001 if field.endswith("nanodbfs") else 1
                result = self.verify(json.dumps(bad).encode(), 1)
                self.assertEqual(result["failures"], [26])
        bad = deepcopy(self.data)
        bad["cases"].pop()
        missing = self.verify(json.dumps(bad).encode(), 1)
        self.assertEqual((missing["observed"], missing["failures"]), (25, [26]))
        bad["cases"].append(bad["cases"][-1])
        self.verify(json.dumps(bad).encode(), 1)
        bad["cases"][0]["channels"].reverse()
        self.assertIn(1, self.verify(json.dumps(bad).encode(), 1)["failures"])

    def test_scope_and_privacy(self):
        for key in ("binary", "probe"):
            bad = deepcopy(self.data)
            bad[key] = "f"*64
            self.assertTrue(self.verify(json.dumps(bad).encode(), 1)["stale"])
        for key in ("state", "slot", "energy", "action"):
            bad = deepcopy(self.data)
            bad["cases"][1]["channels"][0][key] = "private-marker"
            self.verify(json.dumps(bad).encode(), 2)
        for value in (True, 0.0, -1, 2**90):
            bad = deepcopy(self.data)
            bad["cases"][0]["channels"][0]["energy"] = value
            self.verify(json.dumps(bad).encode(), 2)
        for raw in (b"[]", b'{"foo":1,"foo":1}', b"\xff", self.measured.ljust(65537)):
            self.verify(raw, 2)
        self.verify(self.measured, 2, "private-marker", self.data["probe"])
        invalid = invoke("--measure", "private-marker")
        self.assertEqual((invalid.returncode, invalid.stdout, invalid.stderr),
                         (2, b"", b"invalid analysis matrix\n"))

    def test_unwritable_report(self):
        with open("/dev/full", "wb") as sink:
            result = subprocess.run([sys.executable, "-B", SCRIPT, "--check", self.cli, self.data["probe"]],
                                    input=self.measured, stdout=sink, stderr=subprocess.PIPE, timeout=5)
        self.assertEqual((result.returncode, result.stderr), (2, b"offline report failed\n"))

    def test_missing_compiler_does_not_block_read_only_check(self):
        program = [sys.executable, "-B", SCRIPT]
        env = {"PATH": "/unavailable-private-marker"}
        build = subprocess.run([*program, "--measure"], env=env, capture_output=True, timeout=5)
        self.assertEqual((build.returncode, build.stdout, build.stderr),
                         (2, b"", b"cannot build analysis probe\n"))
        check = subprocess.run([*program, "--check", self.cli, self.data["probe"]], env=env,
                               input=self.measured, capture_output=True, timeout=5)
        self.assertEqual((check.returncode, check.stderr), (0, b""))
        self.assertTrue(json.loads(check.stdout)["matched"])


if __name__ == "__main__":
    unittest.main()
