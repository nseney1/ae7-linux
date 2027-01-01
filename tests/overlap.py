"""Can a blind echo decision distinguish identical observed inputs? Synthetic only."""
import json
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


def scene(name, seed, width):
    n = 6*width+37
    far_rng, near_rng = Random(seed), Random(seed+65536)
    x = [0]*width+[2*far_rng.getrandbits(1)-1 for _ in range(n-width)]
    if name == "periodic":
        x[width:] = [1-2*(i%2) for i in range(n-width)]
    signs = [2*near_rng.getrandbits(1)-1 for _ in range(n)]
    observed, reference = [], []
    for i, far in enumerate(x):
        delayed = x[i-3] if i >= 3 else 0
        echo = 2048*delayed
        near = 1536*signs[i] if i < width else 0
        active = 3*width+13 <= i < 5*width-7
        if active:
            if name == "change":
                echo += 1024*delayed
            if name == "aligned":
                near = 1024*delayed
            if name == "independent":
                near = 1536*signs[i]
            if name == "weak":
                near = 128*signs[i]
            if name == "multiple":
                echo += 1536*x[i-11]
        mic = echo+near
        if active:
            if name == "noise":
                mic += 256*signs[i]
            if name == "clip":
                mic = max(-1600, min(1600, mic))
            if name == "gap" and 61 <= (i-3*width) < 77:
                mic = 0
        observed.append((far, mic))
        reference.append((near, echo))
    return observed, reference


def files(pair):
    pack = struct.Struct("<hh").pack
    return {name: b"".join(pack(x, y) for x, y in rows)
            for name, rows in zip(("source", "oracle"), pair, strict=True)}


SCENES = ("clean", "independent", "weak", "aligned", "change",
          "multiple", "noise", "clip", "gap", "periodic")
POLICIES = ("dry", "labels", "blind")
HELD = (911, 1237, 2027, 4099)


def oracle(pair, policy, width):
    """Independent integer model with padded full arrays, no circular indexing."""
    observations, truth = pair
    x, raw = map(list, zip(*observations))
    near, echo = map(list, zip(*truth))
    history = [0]*31+x
    n = len(raw)
    coeff = [0]*32
    updates = []
    predicted = []
    for start in range(0, n, 128):
        stop = min(start+128, n)
        take = False
        if stop-start == 128 and all(history[start:stop+31]):
            if policy == "labels":
                take = not any(near[start:stop]) and echo[start:stop] == raw[start:stop]
            if policy == "blind":
                mic = raw[start:stop]
                dots = sorted(abs(sum(a*b for a, b in zip(mic, history[pos:pos+128], strict=True)))
                              for pos in range(start, start+32))
                take = dots[-1] > dots[-2] and dots[-1]**2 >= 120*sum(v*v for v in mic)
        for i in range(start, stop):
            updates.append(take)
            delayed = history[i:i+32]
            total = sum(a*b for a, b in zip(coeff, delayed, strict=True))
            value = (abs(total)+32768)//65536
            predicted.append(-value if total < 0 else value)
            if take:
                loss = raw[i]*65536-total
                step = (abs(loss)//64)*(-1 if loss < 0 else 1)
                coeff = [a+step*b for a, b in zip(coeff, delayed, strict=True)]
    out = [v-e for v, e in zip(raw, predicted, strict=True)]
    error = [v-clean for v, clean in zip(out, near, strict=True)]
    windows = []
    edges = [0, width, 3*width, 5*width, 6*width, n]
    for start, end in zip(edges, edges[1:]):
        ix = range(start, end)
        chosen = [i for i in ix if updates[i]]
        eligible = [i for i in ix if not near[i] and x[i] and raw[i] == echo[i]]
        local = [i for i in ix if near[i]]
        windows.append(dict(
            frames=len(ix), updates=len(chosen), update_index=sum(chosen),
            near_updates=sum(near[i] != 0 for i in chosen),
            damaged_updates=sum(raw[i] != echo[i]+near[i] for i in chosen),
            opportunities=len(eligible), rejected=sum(not updates[i] for i in eligible),
            changed_clean=sum(not echo[i] and near[i] == raw[i] and error[i] != 0 for i in local),
            near_energy=sum(near[i]**2 for i in local), near_error=sum(error[i]**2 for i in local),
            near_cross=sum(error[i]*near[i] for i in local),
            echo_energy=sum(echo[i]**2 for i in ix), echo_error=sum((echo[i]-predicted[i])**2 for i in ix),
            total_error=sum(error[i]**2 for i in ix), output_energy=sum(out[i]**2 for i in ix),
            output_sum=sum(out[start:end]), prediction_energy=sum(predicted[i]**2 for i in ix)))
    return dict(policy=policy, rate=48000, block=128, retained=False, qualified=False, windows=windows)


def misses(result):
    windows = result["windows"]
    challenge, recovery = windows[2:4]
    return [name for name, failed in (
        ("near updates", any(w["near_updates"] for w in windows)),
        ("damaged updates", any(w["damaged_updates"] for w in windows)),
        ("clean changes", any(w["changed_clean"] for w in windows)),
        ("training", 10*sum(w["rejected"] for w in windows) > sum(w["opportunities"] for w in windows)),
        ("near error", 100*challenge["near_error"] > challenge["near_energy"]),
        ("recovery", 100*recovery["echo_error"] > recovery["echo_energy"])) if failed]


class Overlap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.geteuid() or os.path.lexists("/dev/snd"):
            raise RuntimeError("requires an ordinary account without /dev/snd")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.binary = build(Path(tmp.name), "overlap")

    def invoke(self, data, policy="blind", width=1024):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name, raw in data.items():
                (root/name).write_bytes(raw)
            r = subprocess.run([self.binary, "overlap", policy, "bound", str(width)], cwd=root,
                               env={}, stdin=subprocess.DEVNULL, capture_output=True, timeout=45)
            self.assertEqual({p.name: p.read_bytes() for p in root.iterdir()}, data)
            self.assertEqual((r.returncode, r.stderr), (0, b""))
            self.assertLessEqual(len(r.stdout), 4096)
            self.assertEqual(r.stdout.count(b"\n"), 1)
            return json.loads(r.stdout)

    def test_integer_statistics(self):
        for seed in (103, 271):
            for name in SCENES:
                pair = scene(name, seed, 1024)
                data = files(pair)
                for policy in POLICIES:
                    with self.subTest(name=name, policy=policy, seed=seed):
                        result = self.invoke(data, policy)
                        self.assertEqual(result, oracle(pair, policy, 1024))
                        self.assertIs(result["qualified"], False)
                        self.assertIs(result["retained"], False)
                        self.assertEqual(result["windows"][-1]["updates"], 0)
                        if policy == "dry":
                            self.assertFalse(any(w["updates"] or w["prediction_energy"]
                                                 for w in result["windows"]))
                        if policy == "blind" and name == "aligned":
                            self.assertIn("near error", misses(result))
                        if policy == "blind" and name == "periodic":
                            self.assertFalse(any(w["updates"] for w in result["windows"]))

    def test_label_boundary_and_faults(self):
        data = files(scene("independent", 271, 1024))
        valid = ["overlap", "blind", "bound", "1024"]

        def failed(args, raw, message=b"", code=1, fault="", sink=subprocess.PIPE):
            with tempfile.TemporaryDirectory() as d:
                folder = Path(d)
                for name, payload in raw.items():
                    (folder/name).write_bytes(payload)
                env = {} if not fault else dict(ANALYSIS_FAULT=fault, LD_PRELOAD=str(ROOT/"build/analysis_io.so"))
                r = subprocess.run([self.binary, *args], cwd=folder, env=env, timeout=10,
                                   stderr=subprocess.PIPE, stdout=sink, stdin=subprocess.DEVNULL)
                self.assertEqual((r.returncode, r.stderr, r.stdout or b""), (code, message, b""))
                self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, raw)

        for args in (valid[:-1], valid+["--retain"], ["overlap", "save", *valid[2:]],
                     valid[:3]+["01024"], valid[:2]+["gap", "1024"], valid[:3]+["-1"]):
            failed(args, data, b"invalid overlap trial\n")
        for key, message in (("retain", b"retention unavailable\n"), ("withheld", b"comparison refused\n")):
            failed(valid[:2]+[key, "1024"], {}, message)
        missing = b"cannot read PCM source: No such file or directory\n"
        failed(valid, {"source": data["source"]}, missing)
        failed(valid, {"oracle": data["oracle"]}, missing)
        # The last position is checked before a blind comparison reads
        # truth. The label control needs truth before the first update.
        source_only = {"source": data["source"]}
        for policy in POLICIES:
            req = ["overlap", policy, "revoked", "1024"]
            failed(req, source_only, missing if policy == "labels" else b"comparison revoked\n")
            failed(req, data, b"comparison revoked\n")
            for mode in ("route", "clock", "source", "short", "drift", "tick", "jitter", "lost"):
                failed(["overlap", policy, mode, "1024"], data, b"echo reference invalid\n")
        for key in ("source", "oracle"):
            failed(valid, {**data, key: data[key][:-1]}, b"PCM source size must be 24724 bytes\n")
        for offset, v in ((0, 2), (2, -8193)):
            bad = bytearray(data["source"])
            struct.pack_into("<h", bad, offset, v)
            failed(valid, {**data, "source": bad}, b"invalid overlap input\n")
        failed(valid, {**data, "source": bytes(len(data["source"]))}, b"absent far reference\n")
        failed(valid, {**data, "oracle": struct.pack("<h", 4097)+data["oracle"][2:]},
               b"invalid overlap reference\n")
        for fault in ("interrupt", "adaptive"):
            failed(valid, data, b"canceled by signal 2\n", fault=fault)
        failed(valid, data, code=-signal.SIGINT, fault="emit")
        with open("/dev/full", "wb") as sink:
            failed(valid, data, sink=sink)

    def test_indistinguishable_inputs(self):
        a, b = [files(scene(name, 103, 1024)) for name in ("change", "aligned")]
        self.assertEqual(a["source"], b["source"])
        self.assertNotEqual(a["oracle"], b["oracle"])
        path, near = [self.invoke(raw)["windows"][2] for raw in (a, b)]
        for key in ("updates", "update_index", "output_energy", "output_sum", "prediction_energy"):
            self.assertEqual(path[key], near[key])
        self.assertEqual(path["near_updates"], 0)
        self.assertGreater(near["near_updates"], 0)
        self.assertGreater(near["near_error"], near["near_energy"]//2)


class Comparison(unittest.TestCase):
    def run_report(self, *args):
        r = subprocess.run([sys.executable, "-B", ROOT/"tests/overlap_cost.py", *args],
                           cwd=ROOT, capture_output=True, timeout=350)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(b"/tmp/", r.stdout)
        self.assertNotIn(str(Path.home()).encode(), r.stdout)
        return json.loads(r.stdout)

    def test_held_out(self):
        report = self.run_report("--held-out")
        self.assertEqual(report["seeds"], list(HELD))
        self.assertEqual(len(report["results"]), len(HELD)*len(SCENES)*len(POLICIES))
        self.assertEqual(report["qualified"], False)
        for seed in HELD:
            by_name = {row["case"]: row for row in report["results"]
                       if row["seed"] == seed and row["policy"] == "blind"}
            path, near = by_name["change"], by_name["aligned"]
            self.assertEqual(path["source"], near["source"])
            self.assertNotEqual(path["oracle"], near["oracle"])
            self.assertGreater(near["windows"][2]["near_updates"], 0)
            self.assertIn("near error", near["missed"])
            self.assertEqual(path["windows"][2]["updates"], near["windows"][2]["updates"])

    def test_comparisons(self):
        for control in ("dry", "labels"):
            report = self.run_report("--control", control, "--runs", "2", "--case", "short", "--case", "clean")
            self.assertEqual(report["methods"], [control, "blind"])
            self.assertEqual([row["case"] for row in report["workloads"]], ["short", "clean"])
            self.assertEqual([row["fault_checks"] for row in report["workloads"]], [4, 4])
            row = report["workloads"][0]
            self.assertEqual(row["summary"]["policy"], "blind")
            self.assertIs(row["summary"]["retained"], False)
            for field in ("observations", "warmup"):
                self.assertEqual([list(x) for x in row[field]], [["control", "trial"], ["trial", "control"]])
            for arm in ("control", "trial"):
                for key in ("cpu_ms", "wall_p95_ms", "wall_max_ms", "peak_max_kib", "cpu_mad_ms"):
                    self.assertIsInstance(row[arm][key], (float, int))
        for options in (["--runs", "3"], ["--runs", "102"], ["--case", "short", "--case", "short"],
                        ["--held-out", "--control", "dry"], ["--held-out", "--case", "short"]):
            r = subprocess.run([sys.executable, "-B", ROOT/"tests/overlap_cost.py", *options],
                               cwd=ROOT, capture_output=True, timeout=10)
            self.assertEqual((r.returncode, r.stdout), (2, b""))
            self.assertIn(b"error:", r.stderr)


if __name__ == "__main__":
    unittest.main()
