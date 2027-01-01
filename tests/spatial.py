"""Q12 original impulse fixtures. No imported HRIR, route or listener data."""
import cmath
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from quality_build import build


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


def mix_response(paths, events):
    length = 1+max(start+delay for source, start, _ in events for delay, _ in paths[source])
    ears = [[0.]*length for _ in range(2)]
    for source, start, amplitude in events:
        for ear, (delay, gain) in zip(ears, paths[source], strict=True):
            ear[start+delay] += amplitude*gain
    mono = sum(((l+r)/2)**2 for l, r in zip(*ears, strict=True))
    peak = max(abs(x) for ear in ears for x in ear)
    return dict(ears=ears, mono_energy=mono, mono_loss=peak > 0 and mono == 0,
                overload=peak > 1, qualified=False)


def experiment(case):
    geometry = dict(axes=("front", "left", "up"), origin=(0, 0, 0),
                    units="metres", delay_units="frames", rate=48000)
    dry = ((-32768, 32767), (-1, 0), (3, -17), (317, -4231))
    arrivals = (("front", 2), ("rear", 0), ("up", 1), ("left", 2), ("right", 2))
    plan = dict(owners=("fixture",), rate=48000, generated=True, ears=("left", "right"),
                delay_count=1, gain_count=1, polarity=1, slots=SLOTS, crossover=(1, 1), restored=SLOTS,
                geometry=geometry, vectors=SOURCES, words=dry, events=(("front", 0, 1),))
    changes = {"reference": {}, "swapped": dict(ears=("right", "left")),
               "missing": dict(slots=SLOTS[:-1]), "polarity": dict(polarity=-1),
               "double-delay": dict(delay_count=2), "stacked": dict(owners=("fixture", "card")),
               "double-gain": dict(gain_count=2), "unknown": dict(owners=("unknown",)),
               "rate": dict(rate=44100), "unlicensed": dict(generated=False),
               "crossover": dict(crossover=(1, 2)), "return": dict(restored=("FR", "FL", *SLOTS[2:])),
               "axis": dict(geometry=geometry | dict(axes=("front", "right", "up"))),
               "origin": dict(geometry=geometry | dict(origin=(0, 0, 1))),
               "distance": dict(geometry=geometry | dict(units="feet")),
               "time-unit": dict(geometry=geometry | dict(delay_units="ms")),
               "sample-rate": dict(geometry=geometry | dict(rate=44100)),
               "coordinate": dict(vectors=SOURCES | dict(front=(0, 0, 1))),
               "return-word": dict(words=(*dry[:-1], (317, -4230))),
               "return-channel": dict(words=tuple((r, l) for l, r in dry)),
               "return-delay": dict(words=((0, 0), *dry[:-1])),
               "simultaneous": dict(events=tuple((*event, 1) for event in arrivals)),
               "attenuated": dict(events=tuple((*event, .25) for event in arrivals)),
               "opposed": dict(events=(("left", 0, 1), ("right", 0, -1)))}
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
    if trial["geometry"] != geometry or trial["vectors"] != SOURCES:
        sys.exit("invalid geometry")
    before = impulses(plan["slots"])
    result = speaker_trial(trial["slots"], trial["crossover"])
    result["geometry"] = trial["geometry"]
    result["sources"] = {name: response(vector, trial["ears"], trial["delay_count"],
                                        trial["gain_count"], trial["polarity"])
                         for name, vector in trial["vectors"].items()}
    result["render"] = mix_response(result["sources"], trial["events"])
    if impulses(trial["restored"]) != before or trial["words"] != dry:
        sys.exit("invalid dry return")
    return result


WIDTH = 266
DELAY = WIDTH-1
DEN = WIDTH*WIDTH
BINS = (0, 20, 40, 60, 80, 100, 120, 160, 240, 320)


def bass_frame(case, i, n):
    if case in SLOTS:
        return [16384*int(name == case and i+1 == n) for name in SLOTS]
    if case == "coherent":
        return [16384]*6
    if case == "opposed":
        return [16384, -16384, 0, 0, 0, 8192]
    if case == "dense":
        return [((i+1)*(k+7)*3217 % 65536)-32768 for k in range(6)]
    if case == "zero":
        return [0]*6
    raise ValueError("unrecognized stimulus")


def box(values):
    # Full convolution including each flush. Use a rolling integer sum
    # for the oracle, independently of the triangular direct form.
    padded = [0]*WIDTH + values + [0]*DELAY
    total = 0
    for i in range(WIDTH, len(padded)):
        total += padded[i]-padded[i-WIDTH]
        yield total


def expected_feeds(mode, case, n):
    channels = list(zip(*(bass_frame(case, i, n) for i in range(n)), strict=True))
    frames = n+2*DELAY
    direct = [[0]*DELAY+[v*DEN for v in c]+[0]*DELAY for c in channels]
    low = [list(box(list(box(list(c))))) if mode == "split" else [0]*frames for c in channels[:-1]]
    high = [direct[s][i]-low[s][i] for i in range(frames) for s in range(5)]
    redirected = list(map(sum, zip(*low, strict=True)))
    sub = [a+b for a, b in zip(redirected, direct[-1], strict=True)]

    def overload(words):
        return min(words) < -32768*DEN or max(words) > 32767*DEN

    return dict(frames=frames, delay=DELAY, denominator=DEN, slots=list(SLOTS), main=high, sub=sub,
                lfe=direct[-1], redirected=redirected, overload=overload(sub) or overload(high),
                qualified=False)


def spectrum(signal, hz):
    # Common time origin, retaining the relative delay on the sub path.
    step = math.tau*hz/48000
    return sum(x*cmath.exp(-1j*step*(i-DELAY)) for i, x in enumerate(signal))/(16384*DEN)


class Bass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        work = tempfile.TemporaryDirectory()
        cls.addClassCleanup(work.cleanup)
        cls.root = Path(work.name)
        cls.binary = build(cls.root, "filter")

    def crossover(self, *args, error=""):
        result = subprocess.run([self.binary, "crossover", *map(str, args)], cwd=self.root,
                                env={}, capture_output=True, timeout=5, stdin=subprocess.DEVNULL)
        self.assertEqual((result.returncode, result.stderr), (int(bool(error)), error.encode()))
        if error:
            self.assertEqual(result.stdout, b"")
            return
        return json.loads(result.stdout)

    def test_separate_lfe(self):
        out = self.crossover("split", "LFE", 1, 48000)
        self.assertEqual(out["frames"], 531)
        self.assertEqual(out["delay"], 265)
        self.assertEqual(out["lfe"][265], 16384*266**2)
        self.assertEqual(out["sub"], out["lfe"])
        self.assertFalse(any(out["redirected"]))
        self.assertFalse(any(out["main"]))


    def test_each_bus_and_tail(self):
        for mode in ("aligned", "split"):
            for case in (*SLOTS, "zero", "coherent", "opposed", "dense"):
                n = 7 if case in SLOTS else 4097 if case == "dense" else 601
                with self.subTest(mode=mode, case=case):
                    data = self.crossover(mode, case, n, 48000)
                    self.assertEqual(data, expected_feeds(mode, case, n))
                    self.assertIs(data["qualified"], False)
                    for i in range(data["frames"]):
                        j = i-DELAY
                        expected = sum(bass_frame(case, j, n))*DEN if 0 <= j < n else 0
                        self.assertEqual(sum(data["main"][5*i:5*i+5])+data["sub"][i], expected)
                    if mode == "split" and case == "coherent":
                        self.assertTrue(data["overload"])
                        self.assertEqual(max(data["redirected"]), 5*16384*DEN)
                        self.assertEqual(max(data["sub"]), 6*16384*DEN)
                    if case == "opposed":
                        self.assertFalse(any(data["redirected"]))
                        self.assertEqual(data["sub"], data["lfe"])

    def test_position_responses(self):
        out = self.crossover("split", "FL", 1, 48000)
        under = out["redirected"]
        front = out["main"][::5]
        self.assertEqual(out["sub"], under)
        # Relative paths are static, synthetic and known before rendering.
        paths = ((1.,0), (.5,0), (-1.,0), (1.,150), (1.,300), (1.25,0), (.75,0))
        for hz in BINS:
            theta = math.pi*hz/48000
            low = (math.sin(WIDTH*theta)/(WIDTH*math.sin(theta)))**2 if hz else 1.
            self.assertLess(abs(spectrum(under, hz)-low), 1e-12)
            self.assertLess(abs(spectrum(front, hz)-(1-low)), 1e-12)
            levels = []
            for gain, shift in paths:
                # Sum delayed time-domain contributions before transforming.
                position = [float(v) for v in front]+[0.]*shift
                for i, v in enumerate(under):
                    position[i+shift] += gain*v
                pressure = spectrum(position, hz)
                self.assertLess(abs(pressure-(1-low+gain*low*cmath.exp(-2j*shift*theta))), 1e-12)
                levels.append(abs(pressure))
            if hz in (40, 80, 120, 160):
                print(f"Q12 {hz} Hz, low {low:.9f}, position magnitudes", *map(lambda x: round(x,9), levels))
            if hz == 80:
                self.assertLess(levels[2], .002)
                self.assertLess(levels[4], .002)
                # A smaller sub contribution improves one seat and hurts another.
                for i, change in ((5, -1), (6, 1)):
                    corrected = abs(1-low+.8*paths[i][0]*low)
                    self.assertGreater(change*(abs(1-corrected)-abs(1-levels[i])), 0)
            if hz == 160:
                self.assertGreater(levels[4], .99)
                self.assertLess(levels[2], .98)

    def test_invalid_split(self):
        for args in ((), ("split", "LFE", 0, 48000), ("split", "FL", 4098, 48000),
                     ("split", "FR", "01", 48000), ("split", "LFE", 3, 96000),
                     ("split", "sub", 1, 48000), ("automatic", "LFE", 1, 48000),
                     ("split", "RR", 1, 48000, "play")):
            self.crossover(*args, error="invalid crossover trial\n")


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

    def test_combined_paths(self):
        for case, scale in (("simultaneous", 1), ("attenuated", .25)):
            out = self.invoke(case)
            self.assertEqual(out["geometry"], dict(axes=["front", "left", "up"], origin=[0, 0, 0],
                                                   units="metres", delay_units="frames", rate=48000))
            trace = [0, 0, 0, 2*scale, 0, .25*scale]
            self.assertEqual(out["render"]["ears"], [trace, trace])
            self.assertEqual(out["render"]["mono_energy"], sum(x*x for x in trace))
            self.assertIs(out["render"]["overload"], scale == 1)
            self.assertIs(out["render"]["qualified"], False)
        row = self.invoke("opposed")["render"]
        self.assertEqual(row["ears"][0], [0, .5, 0, -.25])
        self.assertEqual(row["ears"][1], [0, -.5, 0, .25])
        self.assertEqual(row["mono_energy"], 0)
        self.assertTrue(row["mono_loss"])

    def test_geometry_and_return(self):
        for case in ("axis", "origin", "distance", "time-unit", "sample-rate", "coordinate"):
            self.invoke(case, "invalid geometry")
        self.invoke("return-word", "invalid dry return")
        self.invoke("return-channel", "invalid dry return")
        self.invoke("return-delay", "invalid dry return")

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
