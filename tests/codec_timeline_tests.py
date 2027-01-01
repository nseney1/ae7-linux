"""Optional external process comparison on generated files, outside make test."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Timeline(unittest.TestCase):
    def run_tool(self, *args):
        with tempfile.TemporaryDirectory(prefix="private-input-") as tmp:
            marker = Path(tmp)/"private-source"
            marker.write_bytes(b"untouched")
            script = Path(__file__).with_name("codec_timeline.py")
            r = subprocess.run([sys.executable, "-B", script, *args], cwd=tmp, env={},
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=240)
            self.assertEqual(list(Path(tmp).iterdir()), [marker])
            self.assertEqual(marker.read_bytes(), b"untouched")
            return r

    def test_stored_input(self):
        r = self.run_tool("--runs", "2")
        self.assertEqual((r.returncode, r.stderr), (0, b""))
        self.assertEqual(r.stdout.count(b"\n"), 1)
        for label in (b"/tmp/", b"/home/", b"private-", b"OggS", b"fLaC", b"OpusHead"):
            self.assertNotIn(label, r.stdout)
        report = json.loads(r.stdout)
        self.assertEqual(report["executable_sha256"], hashlib.sha256(Path("/usr/bin/ffmpeg").read_bytes()).hexdigest())
        self.assertIs(report["qualified"], False)
        self.assertEqual((report["runs"], report["warmups"]), (2, 2))
        fixtures = [(rate, bits, 0, "flac") for bits in (16, 24, 32) for rate in (44100, 48000, 88200, 96000)]
        fixtures.extend((48000, 16, k, dec) for k in (64, 96, 128, 192) for dec in ("opus", "libopus"))
        for row, (rate, bits, kb, decoder) in zip(report["cases"], fixtures, strict=True):
            self.assertEqual((row["rate"], row["bits"], row["kbps"], row["decoder"]), (rate, bits, kb, decoder))
            self.assertEqual(len(row["full"]["actual_sha256"]), 64)
            self.assertEqual(row["full"]["received"], rate+1)
            self.assertEqual(row["full"]["exact"], not kb and bits < 32)
            if not kb:
                self.assertEqual(row["container"]["bits"], min(bits, 24))
            for check, ms in zip(row["positions"], (20, 80, 500, 980, 1000), strict=True):
                start = rate*ms//1000
                self.assertEqual((check["ms"], check["start"]), (ms, start))
                self.assertIs(check["trim"]["exact"], True)
                for name in ("trim", "seek", "early") if kb else ("trim", "seek"):
                    result = check[name]
                    self.assertEqual(result["expected"], rate+1-start)
                    self.assertEqual(result["expected_sha256"], check["trim"]["actual_sha256"])
                    self.assertEqual(result["exact"], result["actual_sha256"] == result["expected_sha256"])
                    if result["expected"] != result["received"]:
                        self.assertIsNone(result["difference"])
                        continue
                    delta = result["difference"]
                    self.assertEqual(delta["frames"], rate+1-start)
                    self.assertEqual(delta["changed"] == 0, result["exact"])
                    self.assertEqual(delta["first"] is None, result["exact"])
                    self.assertEqual(delta["last"] is None, result["exact"])
                    for i in (0, 1):
                        self.assertLessEqual(delta["sum"][i]**2, delta["frames"]*delta["energy"][i])
                        self.assertGreaterEqual(delta["energy"][i], delta["maximum"][i]**2)
                        self.assertLessEqual(delta["energy"][i], delta["changed"]*delta["maximum"][i]**2)
            if not kb:
                self.assertFalse(row["loss"])
                continue
            if kb == 128:
                self.assertFalse(row["positions"][2]["seek"]["exact"])
            for event, slots in zip(row["loss"], ([21], [21, 22, 23], [5, 21, 42]), strict=True):
                self.assertEqual(event["slots"], slots)
                self.assertEqual(event["start"], slots[0]*960-row["container"]["pre_skip"])
                self.assertEqual(event["dropped_frames"], 48001-960*len(slots))
                self.assertEqual(event["filled"]["received"], 48001)
                self.assertFalse(event["filled"]["exact"])
                self.assertGreaterEqual(event["filled"]["difference"]["first"], event["start"])
                for ref in ("original", "uninterrupted"):
                    scores = event[ref]
                    self.assertEqual(scores["gap"]["frames"], 960*len(slots))
                    self.assertEqual(scores["other"]["frames"], 48001-960*len(slots))
                    for channel, energy in enumerate(scores["all"]["energy"]):
                        self.assertEqual(energy, scores["gap"]["energy"][channel]+scores["other"]["energy"][channel])
                self.assertEqual(event["uninterrupted"]["all"], event["filled"]["difference"])
                self.assertEqual(event["zero"]["frames"], 960*len(slots))
        rows = report["workloads"]
        self.assertEqual(len({row["case"] for row in rows}), 11)
        self.assertEqual(len(rows), 11)
        for row in rows:
            self.assertEqual((len(row["warmup"]), len(row["observations"])), (2, 2))
            for i, pair in enumerate(row["warmup"]+row["observations"]):
                self.assertEqual(list(pair), ["control", "trial"][::1 if i%2 == 0 else -1])
                for v in pair.values():
                    self.assertAlmostEqual(v["cpu_ms"], v["user_ms"]+v["system_ms"])
                    self.assertGreater(v["peak_kib"], 0)

    def test_no_file_or_other_options(self):
        for args, message in ((("private-source",), b"expected --runs and an even count from 2 to 100"),
                              (("--runs", "3"), b"expected --runs and an even count from 2 to 100"),
                              (("--runs", "0"), b"expected --runs and an even count from 2 to 100"),
                              (("--runs", "2", "--apply"), b"expected --runs and an even count from 2 to 100")):
            r = self.run_tool(*args)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (2, b"", message+b"\n"))


if __name__ == "__main__":
    if not os.geteuid() or os.path.lexists("/dev/snd"):
        sys.exit("requires an ordinary account without /dev/snd")
    unittest.main()
