"""Bounded, test-only CPU work after a synthetic capture. No ALSA imports."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

from analysis import distinct, invalid_number
from analysis_workers import ROOT, build
from analysis_cost import BUILD, measure
from quality_cost import compare, sha


def expected(sets):
    return [8192*j+(0, 96, 4800)[(j+j//3) % 3] for j in range(3*sets)]


def guards(count):
    return [x for i in range(0, count, 4) for x in (i, min(i+4, count))]


def verify(payload, capacity, sets, pattern):
    """Check the requested job identities, policy, guard coverage and both CPU clocks."""
    if len(payload) > 16384:
        raise ValueError("invalid batch report")
    try:
        row = json.loads(payload.decode(), object_pairs_hook=distinct, parse_constant=invalid_number)
    except (ValueError, RecursionError):
        raise ValueError("invalid batch report") from None
    fields = {"pattern", "marks", "guards", "turns_ns", "limit", "fallback", "qualified",
              "process_ns", "owner_ns", "other_ns"}
    if not isinstance(row, dict) or row.keys() != fields:
        raise ValueError("invalid batch report")
    if capacity not in ("serial", "0", "1", "2", "4") or not 1 <= sets <= 32 or (
            pattern not in ("sparse", "skew", "dense")):
        raise ValueError("invalid batch")
    limit = int(capacity) if capacity in ("2", "4") else 1
    if (row["pattern"] != pattern or type(row["limit"]) is not int or row["limit"] != limit
            or row["fallback"] is not (capacity in ("0", "1")) or row["qualified"] is not False):
        raise ValueError("dispatch mismatch")

    def counts(values):
        return isinstance(values, list) and all(type(x) is int and 0 <= x < 2**63 for x in values)

    if not counts(row["marks"]) or row["marks"] != expected(sets):
        raise ValueError("ordered result mismatch")
    if not counts(row["guards"]) or row["guards"] != guards(3*sets):
        raise ValueError("missing batch guard")
    if not counts(row["turns_ns"]) or len(row["turns_ns"])*2 != len(row["guards"]):
        raise ValueError("missing group time")
    # Read the owner clocks outside the process interval. Keep even small
    # negative differences from non-simultaneous clock observations.
    if (not counts([row["owner_ns"], row["process_ns"]]) or type(row["other_ns"]) is not int
            or row["process_ns"] != row["owner_ns"]+row["other_ns"]):
        raise ValueError("invalid CPU accounting")
    return row


def measure_batches(runs):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        binary = build(root)
        (root/"source").write_bytes(b"")
        cases = [("0", 1, "sparse"), ("1", 32, "dense")]
        for cap in ("2", "4"):
            for n, pattern in ((1, "sparse"), (5, "skew"), (32, "sparse"),
                               (32, "skew"), (32, "dense")):
                cases.append((cap, n, pattern))
        data = dict(binary=sha(binary), probe=sha(BUILD/"pcm.so"), start=time.time(),
                    load=os.getloadavg(), rows=[])
        for cap, sets, pattern in cases:
            turns = []

            def sample(name):
                mode = "serial" if name == "control" else cap
                line, metrics = measure(root, b"", binary, ["batch", mode, str(sets), pattern], None)
                row = verify(line, mode, sets, pattern)
                if not turns or len(turns[-1]) == 2:
                    turns.append({})
                turns[-1][name] = row["turns_ns"]
                metrics.update(owner_ms=row["owner_ns"]/1e6, other_ms=row["other_ns"]/1e6,
                               process_ms=row["process_ns"]/1e6, report_bytes=len(line))
                return metrics

            row = compare(runs, f"{cap} / {sets} {pattern}", sample)
            row.update(sets=sets, turns=turns)
            data["rows"].append(row)
        data.update(end=time.time(), end_load=os.getloadavg())
        return data


class Batches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        root = Path(temp.name)
        cls.binary = build(root)
        cls.work = root/"empty"
        cls.work.mkdir()

    def invoke(self, capacity, sets, pattern, *extra, error=None, fault=None, sink=subprocess.PIPE):
        env = dict(LD_PRELOAD=str(ROOT/"build/analysis_io.so"), ANALYSIS_FAULT=fault) if fault else {}
        result = subprocess.run([self.binary, "batch", str(capacity), str(sets), pattern, *extra],
                                env=env, cwd=self.work, stdin=subprocess.DEVNULL,
                                stderr=subprocess.PIPE, stdout=sink, timeout=8)
        self.assertEqual(list(self.work.iterdir()), [])
        if fault == "emit":
            self.assertEqual((result.returncode, result.stdout, result.stderr), (-signal.SIGINT, b"", b""))
        elif error:
            self.assertEqual((result.returncode, result.stderr), (1, (error+"\n").encode()))
            self.assertFalse(result.stdout)
        else:
            self.assertEqual((result.returncode, result.stderr), (0, b""))
            return json.loads(result.stdout)

    def test_order_and_coverage(self):
        for sets, pattern in ((1, "sparse"), (5, "skew"), (32, "dense")):
            for capacity in ("serial", 0, 1, 2, 4):
                row = self.invoke(capacity, sets, pattern)
                self.assertEqual(row["pattern"], pattern)
                self.assertEqual(row["marks"], expected(sets))
                self.assertEqual(row["guards"], guards(3*sets))
                self.assertEqual(row["limit"], capacity if capacity in (2, 4) else 1)
                self.assertEqual(row["fallback"], capacity in (0, 1))
                self.assertEqual(len(row["turns_ns"]), len(row["guards"])//2)
                self.assertEqual(row["process_ns"], row["owner_ns"]+row["other_ns"])
                self.assertIs(row["qualified"], False)

    def test_no_partial_success(self):
        for capacity in ("serial", 0, 2, 4):
            self.invoke(capacity, 5, "failed", error="marker failed")
            self.invoke(capacity, 32, "changed", error="batch changed")
            self.invoke(capacity, 32, "skew", fault="batch", error="canceled by signal 2")
            self.invoke(capacity, 5, "dense", fault="emit")
            with open("/dev/full", "wb") as sink:
                self.invoke(capacity, 1, "sparse", sink=sink, error="output failed")

    def test_invalid_plan(self):
        for args in ((3, 1, "sparse"), (4, 0, "dense"), ("02", 2, "skew"),
                     (2, 33, "sparse"), (2, "01", "skew"), (2, 5, "private-name"),
                     (4, 1, "dense", "play")):
            self.invoke(*args, error="invalid batch")

    def test_existing_report(self):
        for mode in ("serial", "pool"):
            r = subprocess.run([self.binary, mode, "1"], env={}, cwd=self.work, timeout=5,
                               stdin=subprocess.DEVNULL, capture_output=True)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"0 96 4800\n", b""))

    def inspect(self, receipt, error=""):
        p = subprocess.run([sys.executable, "-B", __file__, "--check", "2", "5", "skew"],
                           input=receipt, cwd=self.work, capture_output=True, timeout=5)
        self.assertEqual((p.returncode, p.stdout, p.stderr),
                         (1, b"", (error+"\n").encode()) if error else (0, b"verified\n", b""))

    def test_reject_incomplete_accounting(self):
        row = self.invoke(2, 5, "skew")
        self.inspect(json.dumps(row).encode())
        # Apparent speed cannot excuse a changed answer or a missing guard.
        for key, error in (("marks", "ordered result mismatch"), ("guards", "missing batch guard"),
                           ("turns_ns", "missing group time")):
            changed = row | dict(process_ns=0, owner_ns=0, other_ns=0)
            changed[key] = row[key][:-1]
            if key == "marks":
                changed[key].append(row[key][-1]-1)
            self.inspect(json.dumps(changed).encode(), error)
        for variant in (row | dict(other_ns=row["other_ns"]+1), row | dict(owner_ns=True),
                        row | dict(owner_ns=-1), row | dict(process_ns="0")):
            self.inspect(json.dumps(variant).encode(), "invalid CPU accounting")
        for key in ("owner_ns", "other_ns", "process_ns"):
            self.inspect(json.dumps({k:v for k, v in row.items() if k != key}).encode(),
                         "invalid batch report")
        for variant in (row | dict(fallback=0), row | dict(qualified=True), row | dict(limit=4),
                        row | dict(pattern="dense")):
            self.inspect(json.dumps(variant).encode(), "dispatch mismatch")
        for raw in (b"{", b'{"other_ns":1,"other_ns":2}', b"private-name", bytes(16385)):
            self.inspect(raw, "invalid batch report")

    def test_reproducible_workloads(self):
        # Check the experiment via its own command. No wall time assertions.
        r = subprocess.run([sys.executable, "-B", __file__, "--runs", "2"], cwd=self.work,
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=160)
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        data = json.loads(r.stdout)
        self.assertEqual(len(data["rows"]), 12)
        for row in data["rows"]:
            self.assertEqual(len(row["warmup"]), 2)
            self.assertEqual(len(row["observations"]), 2)
            self.assertEqual(list(row["observations"][0]), ["control", "trial"])
            self.assertEqual(list(row["observations"][1]), ["trial", "control"])
            self.assertEqual(len(row["turns"]), 4)
            size = (3*row["sets"]+3)//4
            for turn in row["turns"]:
                for side in ("control", "trial"):
                    self.assertEqual(len(turn[side]), size)
            for name in ("control", "trial"):
                for key in ("owner_ms", "other_ms", "process_ms", "peak_max_kib", "wall_p95_ms"):
                    self.assertIn(key, row[name])
        self.assertNotIn(b"/tmp/", r.stdout)
        self.assertNotIn(str(Path.home()).encode(), r.stdout)


if __name__ == "__main__":
    if os.path.lexists("/dev/snd") or not os.geteuid():
        sys.exit("requires an ordinary account without /dev/snd")
    if sys.argv[1:2] == ["--runs"]:
        if len(sys.argv) != 3 or sys.argv[2] not in {str(k) for k in range(2, 101, 2)}:
            sys.exit("use an even number of pairs from 2 to 100")
        print(json.dumps(measure_batches(int(sys.argv[2]))))
        sys.exit(0)
    if sys.argv[1:2] == ["--check"]:
        if len(sys.argv) != 5 or sys.argv[3] not in {str(k) for k in range(1, 33)}:
            sys.exit("invalid batch")
        try:
            verify(sys.stdin.buffer.read(16385), sys.argv[2], int(sys.argv[3]), sys.argv[4])
        except ValueError as exc:
            sys.exit(str(exc))
        print("verified")
        sys.exit(0)
    unittest.main()
