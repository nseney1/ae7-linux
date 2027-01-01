"""Q11 synthetic rejection experiment. No device or owner measurements."""
import cmath
import itertools
import json
import math
import statistics
import subprocess
import sys
import unittest

import seating


# Seven half-octave log-magnitude deviations from an arbitrary zero target.
# Each seating keeps both ears together. These invented dB values are not
# measurements, transfer functions or filter recommendations.
DRY = (0,)*7
PEAK = (0, .45, 1.25, 1.8, 1.25, .45, 0)


def seat(shape, offset):
    return tuple(tuple(x + offset + ear for x in shape) for ear in (-.05, .05))


def ear_mse(ear, fit=DRY):
    return statistics.fmean((level+change)**2 for level, change in zip(ear, fit, strict=True))


def mse(seats, left=DRY, right=DRY):
    return statistics.fmean((ear_mse(a, left)+ear_mse(b, right))/2 for a, b in seats)


def fit_training(seats):
    readings = tuple(zip(*(ear for pair in seats for ear in pair), strict=True))
    spreads = [max(values)-min(values) for values in readings]
    masked = [i for i, values in enumerate(readings) if min(values) <= -12 or spreads[i] > 1]

    def loss(change):
        # Lower weights for variable bands and penalize large corrections.
        return sum(((statistics.fmean(values)+c)**2 / (1 + spans**2) + .05*c*c)
                   for c, values, spans in zip(change, readings, spreads, strict=True))

    def fit(centers):
        # Broad triangular basis only. No sub-band or narrow peak fitting.
        choices = []
        for steps in itertools.product(range(5), repeat=len(centers)):
            candidate = tuple(-sum(s*max(0, 2-abs(k-c))/4 for s, c in zip(steps, centers, strict=True))
                              for k in range(7))
            if (min(candidate) >= -2 and all(candidate[i] == 0 for i in masked)
                    and all(abs(a-b) <= 1 for a, b in itertools.pairwise(candidate))):
                choices.append(candidate)
        return min(choices, key=loss)

    inverse = tuple(-statistics.fmean(column) for column in readings)
    return masked, inverse, fit((3,)), fit((2, 3, 4))


def assess(held, left, right, margin_change=0, added_delay=0):
    if min(*left, *right) < -2 or max(*left, *right) > 0:
        return "gain rejected"
    if left == right == DRY:
        return "no useful fit"
    if margin_change < 0:
        return "headroom loss"
    if added_delay:
        return "delay loss"
    for a, b in held:
        if any(abs(x-y+l-r) > abs(x-y)+1e-12 for x, y, l, r in zip(a, b, left, right, strict=True)):
            return "balance loss"
        for ear, candidate in ((a, left), (b, right)):
            if ear_mse(ear)-ear_mse(ear, candidate) < .25:
                return "held-out loss"
    return "improved"


def experiment(case, method=None):
    if case.startswith("fit-"):
        try:
            return seating.study(case[4:], method)
        except ValueError as error:
            sys.exit(str(error))
    if method is not None:
        sys.exit("unknown method")
    if case not in {"stable", "overfit", "null", "balance", "delay", "headroom"}:
        sys.exit("unknown trial")
    training = [seat(PEAK, x) for x in (-.15, 0, .15)]
    if case == "null":
        training = [seat((0, 0, 0, -18, -2, 0, 0), 0), seat((0, 0, 0, -2, -18, 0, 0), 0)]
    masked, inverse, simple, flexible = fit_training(training)
    held = [seat(PEAK if case != "overfit" else DRY, x) for x in (-.25, .20)]
    right = DRY if case == "balance" else flexible
    return dict(masked=masked, inverse=assess(held, inverse, inverse), simple=assess(held, simple, simple),
                flexible=assess(held, flexible, right,
                                -1 if case == "headroom" else 0, int(case == "delay")),
                dry_training_mse=mse(training), training_mse=mse(training, flexible, right),
                dry_held_mse=mse(held), held_mse=mse(held, flexible, right))


class Seating(unittest.TestCase):
    def trial(self, case):
        result = subprocess.run([sys.executable, "-B", __file__, "--trial", case],
                                capture_output=True, timeout=5, stdin=subprocess.DEVNULL)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return json.loads(result.stdout)

    def test_null(self):
        row = self.trial("null")
        self.assertEqual(row["inverse"], "gain rejected")
        self.assertEqual(row["masked"], [3, 4])
        self.assertEqual(row["flexible"], "no useful fit")

    def test_uncertainty_can_reverse_an_improvement(self):
        row = self.trial("fit-uncertain")
        for method in ("simple", "flexible"):
            result = row[method]
            self.assertGreater(result["worst_nominal"], .25)
            self.assertLess(result["worst_lower"], .25)
            self.assertEqual(result["decision"], "uncertain benefit")

    def test_full_seating_holdout(self):
        stable = self.trial("fit-stable")
        uncertain = self.trial("fit-uncertain")
        change = self.trial("fit-one-ear")
        self.assertEqual((stable["training"], stable["held"]), (5, 3))
        self.assertIs(stable["qualified"], False)
        for method in ("simple", "flexible"):
            base = stable[method]
            self.assertEqual(base["decision"], "synthetic improvement")
            for run in (uncertain, change):
                self.assertEqual(run[method]["weights"], base["weights"])
                self.assertEqual(run[method]["training_loss"], base["training_loss"])
            self.assertEqual(uncertain[method]["worst_nominal"], base["worst_nominal"])
            self.assertGreaterEqual(base["worst_lower"], .25)
            self.assertLess(change[method]["held_mse"], change["dry_mse"])
            self.assertLess(change[method]["worst_nominal"], 0)
            self.assertEqual(change[method]["decision"], "held-out loss")
        self.assertLessEqual(stable["flexible"]["training_loss"], stable["simple"]["training_loss"])
        print("Q11 held (dry, simple, flexible)", stable["dry_mse"],
              stable["simple"]["held_mse"], stable["flexible"]["held_mse"])

    def test_single_method_control(self):
        both = self.trial("fit-stable")
        for method in ("dry", "simple", "flexible", "other"):
            r = subprocess.run([sys.executable, "-B", __file__, "--trial", "fit-stable", method],
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
            if method == "other":
                self.assertEqual((r.returncode, r.stdout, r.stderr), (1, b"", b"unknown method\n"))
                continue
            self.assertEqual((r.returncode, r.stderr), (0, b""))
            out = json.loads(r.stdout)
            keep = {"dry_mse", "training", "held", "qualified"}
            if method != "dry":
                keep.update({"masked", method})
            self.assertEqual(out, {k: v for k, v in both.items() if k in keep})

    def test_robust_bound(self):
        # Independent complex tap response and adverse endpoint enumeration.
        # The planted input has one common uncertainty radius per record.
        stable = self.trial("fit-stable")
        for method in ("simple", "flexible"):
            report = stable[method]
            weights = report["weights"]
            self.assertEqual(len(weights), 3)
            self.assertTrue(all(type(x) is int and x >= 0 for x in weights))
            self.assertLessEqual(sum(weights), 8)
            taps = [0]*9
            taps[4] = 160-2*sum(weights)
            for d, value in zip((1, 2, 4), weights, strict=True):
                taps[4-d] = taps[4+d] = value
            changes = []
            for i in range(33):
                f = sum(x*cmath.exp(-1j*math.pi*i*n/32) for n, x in enumerate(taps))/160
                changes.append(20*math.log10(abs(f)))
            self.assertGreater(min(changes), -2)
            self.assertLessEqual(max(changes), 1e-12)
            worst = []
            for offset in (-.12, .03, .17):
                for ear in (-.05, .05):
                    values = [1.6*math.exp(-((i-15)/9)**2) + .55*math.exp(-((i-29)/7)**2)
                              + offset+ear for i in range(33)]
                    worst.append(min(ear_mse([v+e for v in values], [0]*33) -
                                     ear_mse([v+e for v in values], changes) for e in (-.1, .1)))
            self.assertAlmostEqual(report["worst_lower"], min(worst), delta=1e-12)

    def test_study_guards(self):
        for case, error in (("fit-overlap", "repeated placement"), ("fit-duplicate", "repeated placement"),
                            ("fit-swap", "invalid ear labels"), ("fit-empty", "missing placements"),
                            ("fit-missing", "invalid response"), ("fit-invalid", "invalid uncertainty"),
                            ("fit-nonfinite", "invalid response"), ("fit-other", "unknown trial")):
            proc = subprocess.run([sys.executable, "-B", __file__, "--trial", case],
                                  stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
            self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (1, b"", (error+"\n").encode()))
        for case, reason in (("fit-null", "no useful fit"), ("fit-variable", "no useful fit"),
                             ("fit-unequal", "balance loss"), ("fit-late", "delay loss"),
                             ("fit-peak", "headroom loss")):
            out = self.trial(case)
            self.assertEqual(out["flexible"]["decision"], reason)
            if case in ("fit-null", "fit-variable"):
                self.assertIn(15, out["masked"])
                self.assertEqual(out["flexible"]["weights"], [0,0,0])

    def test_withheld_positions(self):
        row = self.trial("overfit")
        self.assertLess(row["training_mse"], row["dry_training_mse"])
        self.assertEqual((row["simple"], row["flexible"]), ("held-out loss", "held-out loss"))
        self.assertGreater(row["held_mse"], row["dry_held_mse"])
        control = self.trial("stable")
        self.assertEqual((control["simple"], control["flexible"]), ("improved", "improved"))
        self.assertEqual(row["training_mse"], control["training_mse"])
        self.assertLess(control["held_mse"], control["dry_held_mse"])
        print("Q11 stable and overfit held-out MSE (dry, flexible)",
              [(r["dry_held_mse"], r["held_mse"]) for r in (control, row)])

    def test_reject_other_losses(self):
        for case in ("balance", "headroom", "delay"):
            self.assertEqual(self.trial(case)["flexible"], case + " loss")
        stable = self.trial("stable")
        self.assertGreater(self.trial("balance")["held_mse"], stable["held_mse"])


if __name__ == "__main__":
    if len(sys.argv) in (3, 4) and sys.argv[1] == "--trial":
        print(json.dumps(experiment(*sys.argv[2:])))
        sys.exit(0)
    unittest.main()
