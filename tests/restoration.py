"""Closed synthetic reference trials. No recordings, file inputs or sample outputs."""
import fcntl
import json
import os
from pathlib import Path
import signal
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


def echo_reference(strategy, case, seed, window):
    """Independent full convolution of the two known paths before scoring."""
    n = 8*window+257
    far = [0]*n
    state = seed
    for i in range(n):
        state = (1664525*state + 1013904223) % 2**32
        if i >= window:
            far[i] = 2*(state // 2**31) - 1
    first = ((3, 2048), (8, -1024), (17, 512), (23, 256))
    second = ((5, -1536), (12, 768), (21, 384), (28, -192))
    if case == "late":
        second += ((41, 1024),)
    echo = [0]*n
    for bounds, taps in (((0, 5*window), first), ((5*window, n), second)):
        for lag, level in taps:
            for j in range(max(0, bounds[0]-lag), bounds[1]-lag):
                echo[j+lag] += level*far[j]

    # Newest sample is last. Coefficients are in 1/65536 count units.
    history = [0]*31+far
    coefficients = [0]*32
    rows = []
    for k in range(9):
        size = 257 if k == 8 else window
        near = []
        before = []
        after = []
        damaged = []
        updates = disturbed = 0
        for p in range(size):
            i = k*window+p
            voice = (i*313+seed) % 4096-2048 if k in (0, 3, 7) else 0
            if k in (3, 7):
                # Include desired content exactly correlated with a far tap.
                voice += 1536*far[i-3]
            raw = voice+echo[i]
            if k == 7:
                if case == "noise":
                    raw += (-1)**p * (256 if 2*p < window else 1024)
                if case == "clip":
                    raw = min(1500, max(-1500, raw))
                if case == "gap" and 71 <= p < 87:
                    raw = 0
            disturbed += raw != voice+echo[i]
            damaged.append(raw != voice+echo[i])
            near.append(voice)
            before.append(raw-voice)
            if strategy == "dry":
                after.append(before[-1])
                continue
            x = history[i:i+32]
            y = sum(b*r for b, r in zip(coefficients, x, strict=True))
            estimate = ((abs(y)+32768)//65536)*(1 if y >= 0 else -1)
            after.append(raw-estimate-voice)
            update = (k == 1 and p >= 31) or (k == 5 and strategy != "stale")
            if update or (strategy == "unfrozen" and k in (3, 7)):
                error = raw*65536-y
                step = (abs(error)//64)*(1 if error >= 0 else -1)
                coefficients = [b+step*r for b, r in zip(coefficients, x, strict=True)]
                updates += 1

        def energy(v):
            return sum(x*x for x in v)

        lag = None
        correlation = 0
        if k in (1, 5) and updates:
            start, end = k*window+size-updates, (k+1)*window
            scores = [sum(echo[j]*far[j-d] for j in range(start, end)) for d in range(32)]
            lag = max(range(32), key=lambda d: abs(scores[d]))
            correlation = scores[lag]
            if sum(abs(s) == abs(correlation) for s in scores) != 1 or not correlation:
                raise ValueError("nonunique test reference")
        power = energy(after)
        adjacent = sum(x*y for x, y in zip(after, after[1:]))
        final = [x+y for x, y in zip(near, after, strict=True)]
        rows.append(dict(frames=size, updates=updates, disturbed=disturbed, lag=lag, correlation=correlation,
                         near=energy(near), raw=energy(before), residual=power,
                         low4=2*(power+adjacent), high4=2*(power-adjacent),
                         peak_error=max(map(abs, after)), bias=sum(after),
                         peak_output=max(map(abs, final)),
                         output_over=sum(not -32768 <= x <= 32767 for x in final),
                         damage_error=energy(x for x, bad in zip(after, damaged, strict=True) if bad),
                         early=energy(after[:128]), late=energy(after[-128:]),
                         changed_clean=sum(x == 0 and y != 0
                                           for x, y in zip(before, after, strict=True))))
    return dict(rate=48000, qualified=False, retained=False, windows=rows)


class Restoration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = tempfile.TemporaryDirectory()
        cls.addClassCleanup(root.cleanup)
        cls.binary = build(Path(root.name), "restoration")
        cls.work = Path(root.name) / "empty"
        cls.work.mkdir()

    def trial(self, mode, seed=17, error=None, *, sink=subprocess.PIPE):
        result = subprocess.run([self.binary, mode, str(seed)], cwd=self.work, env={}, timeout=5,
                                stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.PIPE)
        self.assertEqual(list(self.work.iterdir()), [])
        if error:
            self.assertEqual((result.returncode, result.stderr), (1, (error + "\n").encode()))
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
        with open("/dev/full", "wb") as sink:
            self.trial("gap", sink=sink, error="output failed")

    def test_blocked_summary(self):
        reader, writer = os.pipe()
        self.addCleanup(os.close, writer)
        args = (("overlap", "17"), ("adaptive", "freeze", "bound", "103", "2048"))
        env = dict(LD_PRELOAD=str(ROOT/"build/analysis_io.so"), ANALYSIS_FAULT="emit")
        with os.fdopen(reader, "rb"):
            capacity = fcntl.fcntl(writer, fcntl.F_GETPIPE_SZ)
            self.assertEqual(os.write(writer, bytes(capacity)), capacity)
            for argv in args:
                with self.subTest(mode=argv[0]):
                    result = subprocess.run([self.binary, *argv], cwd=self.work, env=env, timeout=2,
                                            stdin=subprocess.DEVNULL, stdout=writer, stderr=subprocess.PIPE)
                    self.assertEqual((result.returncode, result.stderr), (-signal.SIGINT, b""))
            self.assertEqual(os.read(reader, capacity), bytes(capacity))
        self.assertEqual(list(self.work.iterdir()), [])

    def adaptive(self, strategy="freeze", case="bound", seed=103, window=2048, *,
                 error=None, fault=None, sink=subprocess.PIPE, extra=()):
        env = dict(LD_PRELOAD=str(ROOT/"build/analysis_io.so"), ANALYSIS_FAULT=fault) if fault else {}
        result = subprocess.run([self.binary, "adaptive", strategy, case, str(seed), str(window), *extra],
                                cwd=self.work, env=env, timeout=5, stdin=subprocess.DEVNULL,
                                stdout=sink, stderr=subprocess.PIPE)
        self.assertEqual(list(self.work.iterdir()), [])
        if error:
            self.assertEqual((result.returncode, result.stderr), (1, (error+"\n").encode()))
            self.assertFalse(result.stdout)
            return
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return json.loads(result.stdout)

    def test_adaptive_path(self):
        for seed in (103, 271):
            runs = {}
            for strategy in ("freeze", "dry", "unfrozen", "stale"):
                actual = self.adaptive(strategy, seed=seed)
                self.assertEqual(actual, echo_reference(strategy, "bound", seed, 2048))
                runs[strategy] = actual["windows"]
            good = runs["freeze"]
            self.assertEqual([r["updates"] for r in good], [0, 2017, 0, 0, 0, 2048, 0, 0, 0])
            self.assertEqual(good[0], runs["dry"][0])
            self.assertEqual(good[0]["residual"], 0)
            self.assertEqual(good[-1]["frames"], 257)
            for k in (1, 5):
                self.assertGreater(good[k]["early"], good[k]["late"])
            for k in (2, 3, 4, 6, 7, 8):
                self.assertGreater(good[k]["raw"], 0)
                self.assertEqual(good[k]["residual"], 0)
                self.assertEqual(good[k]["changed_clean"], 0)
                self.assertEqual(runs["dry"][k]["residual"], good[k]["raw"])
            for k in (3, 7):
                self.assertGreater(good[k]["near"], 0)
                self.assertGreater(runs["unfrozen"][k]["residual"], 0)
                self.assertGreater(runs["unfrozen"][k+1]["residual"], 0)
            self.assertGreater(runs["stale"][6]["residual"], runs["dry"][6]["raw"])
            print("Q14 seed", seed, "residual after shift, dry / stale / adaptive",
                  *(runs[s][6]["residual"] for s in ("dry", "stale", "freeze")))

    def test_held_out_damage(self):
        for case in ("late", "noise", "clip", "gap"):
            actual = self.adaptive(case=case)
            self.assertEqual(actual, echo_reference("freeze", case, 103, 2048))
            rows = actual["windows"]
            self.assertGreater(rows[7]["residual"], 0)
            if case == "late":
                self.assertGreater(rows[6]["residual"], 0)
                self.assertGreater(rows[8]["residual"], 0)
            else:
                self.assertGreater(rows[7]["disturbed"], 0)
                self.assertEqual(rows[8]["residual"], 0)
            if case == "noise":
                self.assertEqual(rows[7]["late"], 16*rows[7]["early"])
            if case == "clip":
                self.assertGreater(rows[7]["residual"], rows[7]["raw"])
            if case == "gap":
                self.assertEqual(rows[7]["disturbed"], 16)
                self.assertEqual(rows[7]["early"], rows[7]["residual"])

    def test_dominant_delay(self):
        for seed in (103, 271):
            rows = self.adaptive(seed=seed)["windows"]
            self.assertEqual([r["lag"] for r in rows], [None, 3, None, None, None, 5, None, None, None])
            self.assertGreater(rows[1]["correlation"], 0)
            self.assertLess(rows[5]["correlation"], 0)
        for case in ("periodic", "absent"):
            self.adaptive(case=case, error="ambiguous reference")

    def test_residual_shape(self):
        for case in ("noise", "gap", "late", "clip"):
            windows = self.adaptive(case=case)["windows"]
            for row in windows:
                self.assertEqual(row["low4"]+row["high4"], 4*row["residual"])
                self.assertLessEqual(row["bias"]**2, row["frames"]*row["residual"])
                self.assertLessEqual(row["damage_error"], row["residual"])
                self.assertEqual(row["output_over"], 0)
            if case == "noise":
                row = windows[7]
                self.assertEqual(row["bias"], 0)
                self.assertEqual(row["peak_error"], 1024)
                self.assertEqual(row["low4"], 256**2+(1024-256)**2+1024**2)
            if case in ("gap", "clip", "noise"):
                self.assertEqual(windows[7]["damage_error"], windows[7]["residual"])
            if case == "late":
                self.assertGreater(windows[-1]["low4"], 0)
                self.assertGreater(windows[-1]["high4"], 0)

    def test_alignment_and_permission(self):
        for case in ("jitter", "tick", "drift", "route", "source", "clock", "lost", "short"):
            with self.subTest(case=case):
                self.adaptive(case=case, error="echo reference invalid")
        self.adaptive(case="retain", error="retention unavailable")
        self.adaptive(case="withheld", error="comparison refused")
        self.adaptive(case="revoked", error="comparison revoked")
        for kwargs in (dict(seed="0103"), dict(seed=7), dict(window=0), dict(window=48001),
                       dict(window=2047), dict(window=2049), dict(window="048000"),
                       dict(strategy="activate"), dict(case="private-marker"), dict(extra=("keep",))):
            self.adaptive(**kwargs, error="invalid adaptive trial")
        self.adaptive(fault="adaptive", error="canceled by signal 2")
        with open("/dev/full", "wb") as sink:
            self.adaptive(sink=sink, error="output failed")


if __name__ == "__main__":
    unittest.main()
