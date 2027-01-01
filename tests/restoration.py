"""Closed synthetic reference trials. No recordings, file inputs or sample outputs."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from quality_build import build, ROOT


def reference(case, seed):
    x = seed
    far = []
    for _ in range(400):
        x = (1664525*x + 1013904223) % 2**32
        far.append(x // 2**19 - 4096)  # quarter amplitude
    clean = [(313*n + seed) % 8192 - 4096 for n in range(128)]
    lag = gain = None
    raw = clean.copy()
    if case in ("far", "overlap", "retrain"):
        lag, gain, start = (11, -1, 272) if case == "retrain" else (7, 2, 144)
        delayed = far[start-lag:start-lag+128]
        # Deliberate correlation. A canceller fitted on this interval
        # would remove desired near-end content.
        clean = [0 if case == "far" else a + b for a, b in zip(clean, delayed, strict=True)]
        raw = [a + gain*b for a, b in zip(clean, delayed, strict=True)]
    if case == "noise":
        raw = [v + (-1)**i * (32 if i < 64 else 64) for i, v in enumerate(clean)]
    if case == "clip":
        raw = [max(-1500, min(1500, v)) for v in clean]
    if case == "gap":
        raw[48:56] = [0]*8
    result = raw.copy()
    if lag is not None:
        result = clean.copy()
    if case == "gap":
        for i in range(48, 56):
            result[i] = int(raw[47] + (raw[56]-raw[47])*(i-47)/9)
    errors = [(x-y)**2 for x, y in zip(result, clean, strict=True)]
    return dict(lag=lag, gain_quarters=gain, reference_energy=sum(x*x for x in clean),
                raw_error=sum((x-y)**2 for x, y in zip(raw, clean, strict=True)),
                residual=sum(errors), first_half=sum(errors[:64]), trusted_changes=0)


class Restoration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = tempfile.TemporaryDirectory()
        cls.addClassCleanup(root.cleanup)
        cls.binary = build(Path(root.name), "restoration")
        cls.work = Path(root.name) / "empty"
        cls.work.mkdir()

    def trial(self, mode, seed=17, error=None, *, fault=False, sink=subprocess.PIPE):
        env = {}
        if fault:
            env.update(LD_PRELOAD=str(ROOT / "build/analysis_io.so"), ANALYSIS_FAULT="emit")
        result = subprocess.run([self.binary, mode, str(seed)], cwd=self.work, env=env, timeout=5,
                                stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.PIPE)
        self.assertEqual(list(self.work.iterdir()), [])
        if error:
            self.assertEqual((result.returncode, result.stderr), (1, (error + "\n").encode()))
            if not fault:
                self.assertFalse(result.stdout)
            return
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return json.loads(result.stdout)

    def test_clean_and_lost_alignment(self):
        row = self.trial("clean")
        self.assertEqual((row["raw_error"], row["residual"], row["trusted_changes"]), (0, 0, 0))
        for case in ("clock", "route", "source", "drift", "lost"):
            self.trial(case, error="echo reference invalid")

    def test_no_unique_exact_tap(self):
        for case, error in (("mute", "ambiguous echo"), ("multipath", "unmodeled echo")):
            with self.subTest(case=case):
                self.trial(case, error=error)

    def test_controlled_corruption_and_frozen_echo(self):
        for seed in (17, 23):
            for case in ("clean", "far", "overlap", "retrain", "noise", "clip", "gap"):
                with self.subTest(seed=seed, case=case):
                    row = self.trial(case, seed)
                    self.assertEqual(row, reference(case, seed))
                    if case != "clean":
                        self.assertGreater(row["raw_error"], 0)
                    if seed == 17:
                        print(f'Q14 {case} input error {row["raw_error"]}, residual {row["residual"]}')

    def test_private_aggregate_only(self):
        self.trial("private-marker", error="invalid trial")
        self.trial("retain", error="retention unavailable")
        self.trial("clean", 99, error="invalid trial")
        self.trial("overlap", fault=True, error="canceled by signal 2")
        with open("/dev/full", "wb") as sink:
            self.trial("gap", sink=sink, error="output failed")


if __name__ == "__main__":
    unittest.main()
