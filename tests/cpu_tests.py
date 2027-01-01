"""Public CPU audit checks. Assert observable work, never elapsed time."""
import hashlib
import json
import os
from pathlib import Path
import shutil
from statistics import median
import subprocess
import sys
import tempfile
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

    def test_reader_comparison(self):
        self.compare_reader("scalar")

    def test_lane_comparison(self):
        self.compare_reader("lanes")

    def test_indexed_comparison(self):
        self.compare_reader("indexed")

    def test_chunk_comparison(self):
        self.compare_reader("chunk")

    def test_bulk_comparison(self):
        self.compare_reader("bulk")

    def test_failed_read_costs(self):
        self.failed_reads("indexed")

    def test_bulk_refusals(self):
        self.failed_reads("bulk")

    def test_signed_range_comparison(self):
        self.compare_reader("defer24")

    def test_signed_range_refusals(self):
        self.failed_reads("defer24")

    def test_reuse_comparison(self):
        self.compare_reader("reuse")

    def test_reuse_refusals(self):
        self.failed_reads("reuse")

    def test_reuse_profile_refused(self):
        if os.path.lexists("/dev/snd") or not os.geteuid():
            self.skipTest("requires an ordinary account without /dev/snd")
        with tempfile.TemporaryDirectory() as tmp:
            # Leave the real executable, outputs and heap totals intact.
            # Misattribute the trial's scratch buffer in the external reply.
            program = Path(tmp)/"blood"
            program.write_text("""#!/usr/bin/env python3
import json, os, subprocess, sys
cmd = [os.environ["REAL_BLOOD"], *sys.argv[1:]]
if (sys.argv[1] != "profile" or "--alloc" not in sys.argv or sys.argv[-1] != "4097"
        or sys.argv[sys.argv.index("--bin")+1] == os.environ["CONTROL"]):
    os.execv(cmd[0], cmd)
data = json.loads(subprocess.check_output(cmd, timeout=30))
for site in data["alloc"]["runtime_sites"]:
    if site["fn_name"] == "std.vec_grow_u8_raw":
        site["fn_name"] = "PRIVATE-CANARY"
print(json.dumps(data))
""")
            program.chmod(0o700)
            env = dict(os.environ, REAL_BLOOD=shutil.which("blood"), CONTROL=str(CLI),
                       PATH=tmp+os.pathsep+os.environ["PATH"])
            command = [sys.executable, "-B", "tests/reader_cost.py", "--reuse", "--runs", "4"]
            result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, timeout=300)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(result.stdout, b"")
            self.assertTrue(result.stderr.endswith(b"reader allocation comparison failed\n"), result.stderr)
            self.assertNotIn(b"PRIVATE-CANARY", result.stderr)

    def failed_reads(self, mode):
        if os.path.lexists("/dev/snd") or not os.geteuid():
            self.skipTest("requires an ordinary account without /dev/snd")
        command = [sys.executable, "-B", "tests/reader_cost.py", "--runs", "4", "--"+mode, "--refusals"]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=240)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(str(Path.home()).encode(), result.stdout)
        self.assertNotIn(b"/tmp/", result.stdout)
        data = json.loads(result.stdout)
        self.assertEqual(data["variant"], mode)
        if mode in ("defer24", "reuse"):
            self.assertEqual(data["signed_guards"], dict(same=32, later=16, near=64, valid=4))
        self.assertEqual(data["sha256"]["control"], hashlib.sha256(CLI.read_bytes()).hexdigest())
        self.assertNotEqual(data["sha256"]["trial"], data["sha256"]["control"])
        reasons = {"size": "PCM source size must be 7680000 bytes",
                   "head": "invalid signed 24-bit source sample", "last": "invalid signed 24-bit source sample",
                   "marker": "IEC 61937 data is not PCM material", "io": "cannot read PCM source: Input/output error",
                   "interrupt": "canceled by signal 2", "calculation": "canceled by signal 2",
                   "swap": "PCM source changed while reading"}
        for row in data["rows"]:
            self.assertEqual(row["error"], reasons.pop(row["case"]))
            self.assertEqual(len(row["warmup"]), 2)
            self.assertEqual(len(row["observations"]), 4)
            for pair in row["observations"]:
                for key in ("control", "trial"):
                    self.assertGreater(pair[key]["peak_kib"], 0)
                    self.assertGreaterEqual(pair[key]["minor_faults"], 0)
        self.assertFalse(reasons)

    def test_reader_stages(self):
        if os.path.lexists("/dev/snd") or not os.geteuid():
            self.skipTest("requires an ordinary account without /dev/snd")
        command = [sys.executable, "-B", "tests/reader_cost.py", "--runs", "4", "--stages"]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=240)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(str(Path.home()).encode(), result.stdout)
        self.assertNotIn(b"/tmp/", result.stdout)
        data = json.loads(result.stdout)
        self.assertEqual(data["variant"], "stages")
        self.assertEqual(data["refusals"], 21)
        cases = {(n, bits, kind, trial) for n, bits, kind in (
            (1, 24, "rails"), (4097, 24, "rails"), (960000, 24, "rails"), (960000, 32, "rails"),
            (960000, 24, "zero"), (960000, 32, "zero")) for trial in ("combined", "split")}
        self.assertEqual(len(data["rows"]), len(cases))
        for row in data["rows"]:
            n = row["frames"]
            cases.remove((n, row["bits"], row["pattern"], row["mode"]))
            self.assertEqual(len(row["warmup"]), 2)
            self.assertEqual(len(row["observations"]), 4)
            for pair in row["observations"]:
                for side, mode in (("control", row["against"]), ("trial", row["mode"])):
                    stats = pair[side]
                    self.assertEqual(stats["verified"], 2*n)
                    self.assertEqual(stats["chunks"], 0 if mode == "plain" else (n+4095)//4096)
                    self.assertEqual(stats["staged_words"], 2*n if mode == "split" else 0)
                    self.assertEqual(stats["peak"], (2**31 if row["bits"] == 24 else 2**23)
                                     if row["pattern"] == "rails" else 0)
                    for key in ("reader_ns", "input_ns", "scan_ns", "convert_ns", "append_ns"):
                        self.assertIs(type(stats[key]), int)
                        self.assertGreaterEqual(stats[key], 0)
        self.assertFalse(cases)

    def compare_reader(self, mode):
        if os.path.lexists("/dev/snd") or not os.geteuid():
            self.skipTest("requires an ordinary account without /dev/snd")
        args = [] if mode == "scalar" else ["--" + mode]
        result = subprocess.run([sys.executable, "-B", "tests/reader_cost.py", "--runs", "4", *args],
                                cwd=ROOT, capture_output=True, timeout=300)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(b"/tmp/", result.stdout)
        self.assertNotIn(str(Path.home()).encode(), result.stdout)
        report = json.loads(result.stdout)
        control, trial = (report["sha256"][k] for k in ("control", "trial"))
        self.assertEqual(control, hashlib.sha256(CLI.read_bytes()).hexdigest())
        self.assertNotEqual(control, trial)
        self.assertEqual(report["variant"], mode)
        if mode in ("defer24", "reuse"):
            self.assertEqual(report["signed_guards"], dict(same=32, later=16, near=64, valid=4))
        if mode in ("bulk", "defer24", "reuse"):
            self.assertEqual(report["wide_frames"],
                             [1, 2, 3, 31, 32, 33, 4095, 4096, 4097, 8191, 8192, 8193, 16387])
            self.assertEqual(report["wide_checks"], 26)
        if mode == "reuse":
            self.assertEqual(report["io_checks"], {"S16_LE": 12, "S24_IN32_LE": 12, "S32_LE": 12})
            self.assertEqual(len(report["heap"]), 12)
            expected = {(bits, n) for bits in (16, 24, 32) for n in (1, 4096, 4097, 960000)}
            for case in report["heap"]:
                n = case["frames"]
                expected.remove((case["bits"], n))
                before, after = (case[key] for key in ("control", "trial"))
                self.assertEqual(before["sites"]["buffers"]["count"], (n+4095)//4096)
                self.assertEqual(after["sites"]["buffers"]["count"], 1)
                for k in ("snapshot", "output", "energy"):
                    self.assertEqual(before["sites"][k], after["sites"][k])
                for data in (before, after):
                    self.assertEqual((data["buffer_copies"], data["live_count"], data["live_bytes"]), (0, 0, 0))
                if n > 4096:
                    self.assertLess(after["heap_bytes"], before["heap_bytes"])
            self.assertFalse(expected)
        self.assertEqual(report["preview_peaks"], 12)
        self.assertEqual(report["exact_markers"], 36)
        # Both byte orders on all lanes and one scalar word after a vector.
        self.assertEqual(report["lanes"], 16)
        self.assertEqual(report["tails"], [0, 1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(report["near_markers"], 64)
        self.assertEqual({row["case"] for row in report["analysis"]},
                         {"startup", "one", "tail", "second", "silence", "full", "prefix", "wide24"})
        self.assertEqual({row["case"] for row in report["native"]},
                         {"status", "duplex", "preview24", "program16", "program24", "program32"})
        for row in report["analysis"] + report["native"]:
            self.assertEqual(len(row["observations"]), 4)
            self.assertEqual(len(row["warmup"]), 2)
        for row in report["native"]:
            self.assertEqual(row["before"]["binary"], control)
            self.assertEqual(row["current"]["binary"], trial)
            self.assertEqual(row["current"]["sample_calls"], row["before"]["sample_calls"])
            if row["case"].startswith("program"):
                self.assertEqual(len(row["accepted_sha256"]), 64)

    def test_observations(self):
        digest = hashlib.sha256(CLI.read_bytes()).hexdigest()
        data = self.invoke("--case", "duplex", "--runs", "4", "--observations",
                           "--compare", CLI, "--sha256", digest)
        if os.path.lexists("/dev/snd"):
            return
        self.assertEqual(len(data), 2)
        for row, calls in zip(data, (2613, 752), strict=True):
            self.assertEqual(len(row["warmup"]), 2)
            self.assertEqual(len(row["observations"]), 4)
            for i, pair in enumerate(row["warmup"] + row["observations"]):
                self.assertEqual(pair["order"], ["before", "current"][::1 if i%2 == 0 else -1])
                for name in pair["order"]:
                    obs = pair[name]
                    self.assertEqual(obs["sample_calls"], calls)
                    self.assertGreaterEqual(obs["polls"], calls//2)
                    self.assertEqual(obs["voluntary"] + obs["involuntary"], obs["switches"])
                    self.assertGreaterEqual(min(obs["minor_faults"], obs["major_faults"]), 0)
                    self.assertNotIn("binary", obs)
            for name in ("current", "before"):
                values = [p[name]["cpu_ms"] for p in row["observations"]]
                self.assertEqual(row[name]["cpu_ms"], round(median(values), 4))
                self.assertEqual(row[name]["binary"], digest)

    def test_no_observations_outside_cpu_audit(self):
        result = subprocess.run([sys.executable, "-B", "tests/benchmark.py", "--observations"],
                                cwd=ROOT, text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--observations requires --cpu", result.stderr)
        self.assertEqual(result.stdout, "")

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
            self.assertNotIn("observations", row)
            self.assertNotIn("warmup", row)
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
