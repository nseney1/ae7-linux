"""Check a non-shipping direct DFT using only generated stereo signals."""
import cmath
import json
from math import cos, fsum, pi, sin, tau
from pathlib import Path
import subprocess
import tempfile
import unittest

from quality_build import build


def signal(name, length, size, tone):
    seed = 17
    for n in range(length):
        seed = (25173 * seed + 13849) % 65536
        theta = tau * n / size
        yield {"silence": 0, "cos": cos(tone * theta), "sin": sin(tone * theta),
               "offset": cos((tone + 0.5) * theta),
               "two": cos(2 * theta) / 4 + sin(5 * theta) / 2,
               "noise": seed / 32768 - 1}[name]


def oracle(samples, size, rate):
    # Compute both halves, then combine the power of distinct conjugate bins.
    # This uses neither the experiment's one-sided factor nor its Hann formula.
    window = [sin(pi * n / len(samples)) ** 2 for n in range(len(samples))]
    weighted = [x*w for x, w in zip(samples, window, strict=True)]
    transform = [sum(x * cmath.exp(-2j*pi*n*k/size) for n, x in enumerate(weighted))
                 for k in range(size)]
    norm = fsum(w*w for w in window)
    density = [fsum(abs(transform[j])**2 for j in {k, -k % size}) / (rate * norm)
               for k in range(size//2 + 1)]
    band = fsum(p for k, p in enumerate(density) if 1/8 <= k/size < 1/4) * rate/size
    return density, fsum(x*x for x in weighted) / norm, band


class Spectrum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = tempfile.TemporaryDirectory()
        cls.addClassCleanup(root.cleanup)
        cls.binary = build(Path(root.name), "spectrum")
        cls.work = Path(root.name) / "empty"
        cls.work.mkdir()
        cls.power_errors = []
        cls.window_counts = []
        cls.density_errors = []

    @classmethod
    def tearDownClass(cls):
        if cls.power_errors:
            print(f"Q05 {len(cls.power_errors)} comparisons, {sum(cls.window_counts)} windows. "
                  f"Worst absolute power error "
                  f"{max(cls.power_errors):.4g} FS^2, density error {max(cls.density_errors):.4g} FS^2/Hz.")

    def invoke(self, left, right="silence", slot="FL", rate=48000, length=16, size=16,
               tone=3, window="hann", error=None, span=()):
        args = [left, right, slot, str(rate), str(length), str(size), str(tone), window]
        args.extend(map(str, span))
        result = subprocess.run([self.binary, *args], cwd=self.work, env={},
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
        self.assertEqual(list(self.work.iterdir()), [])
        if error:
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (1, b"", (error + "\n").encode()))
            return
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        row = json.loads(result.stdout)
        metadata = dict(slot=slot, rate_hz=rate, length=length, size=size, padding=size-length,
                        window="periodic Hann", origin=0, hop=length, detrend=False, windows=1,
                        units="FS^2/Hz", band="[F/8,F/4)")
        frames, hop, lo, hi = span or (length, length, 0, 0)
        starts = range(0, frames-length+1, hop)
        if span:
            metadata.update(hop=hop, windows=len(starts), band="fractional cells",
                            band_eighths=[lo, hi], ignored=frames-starts[-1]-length,
                            averaging="linear power")
            self.assertEqual(row["edge_hz"], [rate*lo/(8*size), rate*hi/(8*size)])
        self.assertLessEqual(len(result.stdout), 4096)
        self.assertEqual({k: row[k] for k in metadata}, metadata)
        self.assertAlmostEqual(row["spacing_hz"], rate/size, delta=1e-8)
        self.assertAlmostEqual(row["spacing_cycles"], 1/size, delta=1e-12)
        self.assertAlmostEqual(row["enbw_hz"], 1.5*rate/length, delta=1e-8)
        samples = list(signal(left if slot == "FL" else right, frames, size, tone))
        rows = [oracle(samples[i:i+length], size, rate) for i in starts]
        density = [fsum(values)/len(rows) for values in zip(*(x[0] for x in rows), strict=True)]
        power = fsum(x[1] for x in rows)/len(rows)
        band = rows[0][2]
        if span:
            # Enumerate eighth-bin subcells, clipping at DC and Nyquist.
            # Divide each bin's mass evenly among its surviving subcells.
            cells = [(i+4)//8 for i in range(size*4)]
            band = fsum(density[k]/cells.count(k) for k in cells[lo:hi])*rate/size
        for actual, expected in zip(row["density"], density, strict=True):
            self.assertGreaterEqual(actual, 0)
            self.assertAlmostEqual(actual, expected, delta=1e-12)
            self.density_errors.append(abs(actual - expected))
        self.assertAlmostEqual(row["power"], power, delta=1e-11)
        self.power_errors.append(abs(row["power"] - power))
        self.window_counts.append(len(starts))
        self.assertAlmostEqual(row["power"], fsum(row["density"]) * rate/size, delta=1e-11)
        self.assertAlmostEqual(row["band_power"], band, delta=1e-11)
        return row

    def test_tone_and_dc(self):
        for tone, power in ((3, 0.5), (0, 1.0), (8, 1.0)):
            row = self.invoke("cos", tone=tone)
            self.assertEqual(row["state"], "resolved")
            self.assertEqual(row["tone_bin"], tone)
            self.assertAlmostEqual(row["amplitude"], 1.0, delta=1e-11)
            self.assertAlmostEqual(row["power"], power, delta=1e-11)

    def test_mirror_and_padding(self):
        for wave, naive in (("sin", 1.5), ("cos", 0.5)):
            good = self.invoke(wave, length=9, size=9, tone=2)
            self.assertAlmostEqual(good["amplitude"], 1.0, delta=1e-11)
            bad = self.invoke(wave, length=9, size=9, tone=4)
            self.assertEqual((bad["state"], bad["amplitude"]), ("overlap", None))
            self.assertAlmostEqual((2*bad["density"][4]*bad["enbw_hz"])**0.5, naive, delta=1e-11)
        paired = self.invoke("sin", length=16, size=32, tone=6)
        self.assertAlmostEqual(paired["amplitude"], 1.0, delta=1e-11)
        row = self.invoke("sin", length=16, size=32, tone=5)
        self.assertEqual((row["state"], row["amplitude"]), ("incoherent", None))

    def test_channel_power(self):
        for rate in (44100, 48000, 88200, 96000):
            for length, size in ((3, 8), (11, 11), (16, 31), (64, 128)):
                for wave in ("offset", "two", "noise", "silence"):
                    a = self.invoke(wave, "cos", "FL", rate, length, size)
                    b = self.invoke("sin", wave, "FR", rate, length, size)
                    self.assertEqual(a["density"], b["density"])
                    self.assertIsNone(a["amplitude"])
                    self.assertIsNone(a["tone_bin"])
                    if wave == "silence":
                        self.assertEqual((a["power"], a["state"]), (0, "silence"))

    def test_hopped_average_and_partial_edges(self):
        for length, size, frames, hop in ((16, 16, 53, 8), (11, 15, 33, 5), (11, 22, 41, 11),
                                          (64, 128, 512, 8), (3, 5, 66, 1)):
            center = size+1
            for wave in ("noise", "two", "silence", "offset"):
                def band(lo, hi):
                    return self.invoke("sin", wave, "FR", 44100, length, size, min(3, size//2),
                                       span=(frames, hop, lo, hi))
                low = band(0, center)
                high = band(center, size*4)
                self.assertAlmostEqual(low["band_power"] + high["band_power"], low["power"], delta=1e-11)
                self.assertEqual(low["density"], high["density"])
                self.assertIsNone(low["amplitude"])
        for tone in (0, 3, 8):
            row = self.invoke("cos", "noise", tone=tone, span=(103, 5, 0, 64))
            self.assertAlmostEqual(row["amplitude"], 1, delta=1e-11)
        odd = self.invoke("sin", length=9, size=9, tone=4, span=(55, 7, 0, 36))
        self.assertEqual((odd["amplitude"], odd["state"]), (None, "overlap"))

    def test_invalid_span(self):
        for span in ((15, 1, 0, 64), (16, 0, 1, 2), (17, 17, 1, 3),
                     (513, 16, 0, 64), (80, 1, 0, 64), (20, 2, 1, 1),
                     (20, 2, 2, 1), (20, 2, 0, 65), ("020", 2, 0, 64),
                     (20, 2, "private-marker", 2)):
            self.invoke("noise", span=span, error="invalid span")
        self.invoke("noise", span=(20,), error="invalid experiment")

    def test_refusals(self):
        for options, error in ((dict(length=2), "invalid dimensions"), (dict(size=15), "invalid dimensions"),
                               (dict(length=65, size=128), "invalid dimensions"),
                               (dict(length="016"), "invalid dimensions"), (dict(tone=-1), "invalid dimensions"),
                               (dict(size=129), "invalid dimensions"), (dict(tone=9), "invalid dimensions"),
                               (dict(window="zero-sum"), "zero window gain"),
                               (dict(window="zero-power"), "zero window power"),
                               (dict(window="other"), "invalid window"),
                               (dict(right="private-marker"), "invalid generator"),
                               (dict(slot="LFE"), "invalid channel"), (dict(rate=100), "invalid rate")):
            self.invoke("cos", **options, error=error)


if __name__ == "__main__":
    unittest.main()
