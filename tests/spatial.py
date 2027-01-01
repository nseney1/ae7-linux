"""Q12 original impulse fixtures. No imported HRIR, route or listener data."""
import cmath
import json
import math
import subprocess
import sys
import unittest


# Local synthetic convention only. Unit source vectors in metres around
# a fixed listener at the origin. +X forward, +Y left, +Z up. Delays are
# integer frames at 48 kHz. No external asset or coordinate inference.
SOURCES = {"front": (1, 0, 0), "rear": (-1, 0, 0), "up": (0, 0, 1),
           "left": (0, 1, 0), "right": (0, -1, 0)}
SLOTS = ("FL", "FR", "RL", "RR", "FC", "LFE")


def response(vector, ears, delay_count, gain_count, polarity):
    if ears != ("left", "right"):
        sys.exit("invalid receiver order")
    if delay_count != 1:
        sys.exit("invalid delay count")
    if gain_count != 1:
        sys.exit("invalid gain count")
    x, y, z = vector
    paths = []
    for side in (1, -1):
        opposite = side*y < 0
        delay = 1 + 2*(x < 0) + z + 2*opposite
        level = .25 if opposite else .5
        paths.append([0.]*delay + [level*polarity] + [0.]*(4-delay))
    if any(sum(ear) <= 0 for ear in paths):
        sys.exit("invalid polarity")
    mono = [(l+r)/2 for l, r in zip(*paths, strict=True)]
    if not 0 < sum(v*v for v in mono) <= .25:
        sys.exit("invalid mono sum")
    return [(ear.index(max(ear)), max(ear)) for ear in paths]


def impulses(slots):
    return {slot: [int(channel == slot) for channel in slots] for slot in SLOTS}


def speaker_trial(slots, crossover):
    if slots != SLOTS:
        sys.exit("invalid speaker layout")
    if crossover[0] != crossover[1]:
        sys.exit("invalid crossover")
    # Toy complementary split. Main plus redirected bass must equal a
    # one-frame delay. An explicit LFE input remains a separate bus.
    low = (.25, .5, .25)
    high = (-.25, .5, -.25)
    main = []
    direct = []
    for slot, source in impulses(slots).items():
        feeds = [[v*h for h in high] for v in source[:-1]]
        redirected = [sum(source[:-1])*h for h in low]
        lfe = [source[-1], 0, 0]
        if slot == "LFE":
            if any(redirected) or any(any(row) for row in feeds):
                sys.exit("invalid LFE leak")
            direct = lfe
        else:
            active = [label for label, row in zip(slots[:-1], feeds, strict=True) if any(row)]
            if active != [slot] or any(lfe) or tuple(redirected) != low:
                sys.exit("invalid feed")
            main.append(feeds[slots.index(slot)])

    def transfer(h):
        return sum(v*cmath.exp(-1j*math.pi*i/2) for i, v in enumerate(h))

    # Synthetic relative sub path at four positions. Compare complex
    # pressure sums at one quarter of the rate.
    levels = [(1, 0), (.5, 0), (-1, 0), (1, 1)]
    total = [abs(transfer(high) + gain*transfer(low)*cmath.exp(-1j*delay*math.pi/2))
             for gain, delay in levels]
    return dict(feeds=slots, main=main, lfe=direct, redirected=low,
                aligned=[a+b for a, b in zip(low, high, strict=True)],
                sum_magnitude=total)


def experiment(case):
    plan = dict(owners=("fixture",), rate=48000, generated=True, ears=("left", "right"),
                delay_count=1, gain_count=1, polarity=1, slots=SLOTS, crossover=(1, 1), restored=SLOTS)
    changes = {"reference": {}, "swapped": dict(ears=("right", "left")),
               "missing": dict(slots=SLOTS[:-1]), "polarity": dict(polarity=-1),
               "double-delay": dict(delay_count=2), "stacked": dict(owners=("fixture", "card")),
               "double-gain": dict(gain_count=2), "unknown": dict(owners=("unknown",)),
               "rate": dict(rate=44100), "unlicensed": dict(generated=False),
               "crossover": dict(crossover=(1, 2)), "return": dict(restored=("FR", "FL", *SLOTS[2:]))}
    if case not in changes:
        sys.exit("invalid trial")
    trial = plan | changes[case]
    if len(trial["owners"]) != 1:
        sys.exit("invalid renderer count")
    if trial["owners"] != ("fixture",):
        sys.exit("invalid renderer")
    if trial["rate"] != 48000:
        sys.exit("invalid rate")
    if not trial["generated"]:
        sys.exit("invalid asset")
    before = impulses(plan["slots"])
    result = speaker_trial(trial["slots"], trial["crossover"])
    result["sources"] = {name: response(vector, trial["ears"], trial["delay_count"],
                                        trial["gain_count"], trial["polarity"])
                         for name, vector in SOURCES.items()}
    if impulses(trial["restored"]) != before:
        sys.exit("invalid dry return")
    return result


class Spatial(unittest.TestCase):
    def invoke(self, case, error=None):
        result = subprocess.run([sys.executable, "-B", __file__, "--trial", case],
                                capture_output=True, timeout=5, stdin=subprocess.DEVNULL)
        if error:
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (1, b"", (error + "\n").encode()))
            return
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return json.loads(result.stdout)

    def test_invalid(self):
        for case, error in (("swapped", "receiver order"), ("missing", "speaker layout"),
                            ("polarity", "polarity"), ("double-delay", "delay count"),
                            ("stacked", "renderer count"), ("double-gain", "gain count"),
                            ("unknown", "renderer"), ("rate", "rate"), ("unlicensed", "asset"),
                            ("crossover", "crossover"), ("return", "dry return")):
            with self.subTest(case=case):
                self.invoke(case, "invalid " + error)

    def test_unit_responses(self):
        data = self.invoke("reference")["sources"]
        self.assertEqual(data["left"], [[1, 0.5], [3, 0.25]])
        self.assertEqual(data["right"], data["left"][::-1])
        for direction, delay in (("front", 1), ("rear", 3), ("up", 2)):
            self.assertEqual(data[direction], [[delay, 0.5]] * 2)
        for ears in data.values():
            self.assertLessEqual(sum(gain**2 for _, gain in ears), 0.5)

    def test_split_and_path_sum(self):
        row = self.invoke("reference")
        self.assertEqual(row["feeds"], ["FL", "FR", "RL", "RR", "FC", "LFE"])
        self.assertEqual(row["main"], [[-.25, .5, -.25]]*5)
        self.assertEqual(row["lfe"], [1, 0, 0])
        self.assertEqual(row["redirected"], [0.25, 0.5, 0.25])
        self.assertEqual(row["aligned"], [0, 1, 0])
        for actual, expected in zip(row["sum_magnitude"], (1, .75, 0, math.sqrt(.5)), strict=True):
            self.assertAlmostEqual(actual, expected, delta=1e-12)
        print("Q12 synthetic aligned, attenuated, reversed, delayed sums", row["sum_magnitude"])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--trial":
        print(json.dumps(experiment(sys.argv[2])))
        sys.exit(0)
    unittest.main()
