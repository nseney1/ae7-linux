"""Public CPU audit checks. Assert observable work, never elapsed time."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "build/ae7"


class CpuAudit(unittest.TestCase):
    def invoke(self, *args, error=""):
        result = subprocess.run([sys.executable, "-B", "tests/benchmark.py", "--cpu", *args],
                                cwd=ROOT, text=True, capture_output=True, timeout=20)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            self.assertEqual(result.stdout, "")
            return
        if os.path.lexists("/dev/snd"):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("requires an environment without /dev/snd", result.stderr)
            self.assertEqual(result.stdout, "")
            return []
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertNotIn("/tmp/", result.stdout)
        return json.loads(result.stdout)

    def test_earlier_artifact_must_be_explicit_and_matched(self):
        self.invoke("--compare", CLI, error="supply --compare and --sha256 together")
        self.invoke("--compare", CLI, "--sha256", "a" * 64, error="comparison binary hash mismatch")
        self.invoke("--compare", CLI.with_suffix(".absent"), "--sha256", "b" * 64,
                    error="missing comparison binary")
        self.invoke("--runs", "0", error="even number of runs from 4 to 100")

    def test_both_io_sizes_match_feedback_and_keep_polling(self):
        digest = hashlib.sha256(CLI.read_bytes()).hexdigest()
        result = self.invoke("--case", "stereo", "--runs", "4", "--compare", CLI, "--sha256", digest)
        if os.path.lexists("/dev/snd"):
            return
        self.assertEqual([(r["case"], r["quantum"]) for r in result],
                         [("stereo", "short"), ("stereo", "period")])
        for row, calls in zip(result, (1314, 376), strict=True):
            self.assertEqual(row["runs"], 4)
            self.assertEqual(row["matched_pairs"], 4)
            self.assertIn("paired_cpu_delta_ms", row)
            for key in ("before", "current"):
                item = row[key]
                self.assertEqual(item["binary"], digest)
                self.assertEqual(item["sample_calls"], calls)
                self.assertGreaterEqual(item["polls"], calls)
                for name in ("cpu_ms", "user_ms", "system_ms", "post_ms", "peak_kib", "wall_p95_ms"):
                    self.assertIsInstance(item[name], (float, int))

    def test_duplex_completion_order_depends_on_transfer_size(self):
        result = self.invoke("--case", "duplex", "--runs", "4")
        if os.path.lexists("/dev/snd"):
            return
        short, period = result
        self.assertEqual(short["current"]["sample_calls"], 2613)
        self.assertEqual(period["current"]["sample_calls"], 752)

    def test_route_audit_counts_driver_queries_without_a_stream(self):
        result = self.invoke("--case", "route", "--case", "restore", "--runs", "4")
        if os.path.lexists("/dev/snd"):
            return
        preview, restore = (r["current"] for r in result)
        self.assertGreater(preview["info_queries"], 0)
        self.assertGreater(restore["info_queries"], preview["info_queries"])
        self.assertEqual(restore["sample_calls"], 0)

    def test_full_material_is_checked_separately_from_timing(self):
        result = self.invoke("--case", "program16", "--case", "program24", "--case", "program32",
                             "--runs", "4")
        if os.path.lexists("/dev/snd"):
            return
        self.assertEqual([(r["case"], r["quantum"]) for r in result],
                         [(f"program{bits}", q) for bits in (16, 24, 32) for q in ("short", "period")])
        for row in result:
            bits = int(row["case"][-2:])
            width = 2 if bits == 16 else 4
            scale = 256 if bits == 24 else 1
            low = -(1 << (bits - 1))
            cycle = b"".join((v * scale).to_bytes(width, "little", signed=True)
                             for v in (low, -low - 1, -1, 0))
            self.assertEqual(row["accepted_sha256"], hashlib.sha256(cycle * 480000).hexdigest())

    def test_capture_costs_cover_both_widths_and_tails(self):
        result = self.invoke("--case", "meter16", "--case", "record16", "--runs", "4")
        if os.path.lexists("/dev/snd"):
            return
        self.assertEqual([(r["case"], r["quantum"]) for r in result],
                         [(op, q) for op in ("meter16", "record16") for q in ("short", "period")])
        for row in result:
            self.assertGreater(row["current"]["sample_calls"], 0)
            self.assertGreaterEqual(row["current"]["polls"], row["current"]["sample_calls"])

    def test_diagnostics_and_measurement_are_separate(self):
        result = self.invoke("--case", "levels", "--case", "marker", "--case", "scaled",
                             "--case", "sparse", "--runs", "4")
        if os.path.lexists("/dev/snd"):
            return
        self.assertEqual([(r["case"], r["quantum"]) for r in result],
                         [("levels", "none"), ("marker", "marker"), ("scaled", "marker"),
                          ("sparse", "marker")])
        self.assertEqual(result[0]["current"]["sample_calls"], 0)
        self.assertGreater(result[1]["current"]["sample_calls"], 0)
        for row in result:
            self.assertNotIn("before", row)
            self.assertNotIn("paired_cpu_delta_ms", row)


if __name__ == "__main__":
    unittest.main()
