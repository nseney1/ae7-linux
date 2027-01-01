# SPDX-License-Identifier: MIT
"""Exercise the regression checker through its public stdin interface."""
from pathlib import Path
import subprocess
import sys
import unittest


CHECK = Path(__file__).with_name("check_wedge.py")
ROW = "MIXER[0,0,0] Wedge Angle Capture Volume = {}  INTEGER count=1 rw range=20..180 step=1\n"


class WedgeAngle(unittest.TestCase):
    def check(self, report, expected, *args, error=0):
        run = subprocess.run([sys.executable, CHECK, *args], input=report,
                             capture_output=True, text=True, timeout=3)
        self.assertEqual(run.returncode, error, run.stderr)
        self.assertEqual((run.stderr if error else run.stdout).strip(), expected)

    def test_stock(self):
        for suffix in ("", " outside advertised range"):
            self.check(ROW.format(10).rstrip() + suffix + "\n",
                       "Wedge Angle 10 outside 20..180", error=1)

    def test_first_read(self):
        self.check(ROW.format(30), "Wedge Angle 30 in range", "--fresh")
        self.check(ROW.format(20), "expected initial Wedge Angle 30, got 20",
                   "--fresh", error=1)

    def test_restored_values(self):
        for value in (20, 75, 180):
            self.check("other control\n" + ROW.format(value), f"Wedge Angle {value} in range")
        self.check(ROW.format(181), "Wedge Angle 181 outside 20..180", error=1)

    def test_missing_or_ambiguous(self):
        for report in ("", ROW.format(30).replace("[0,0,0]", "[1,0,0]"), ROW.format(30) * 2):
            self.check(report, "expected one Wedge Angle mixer control", error=2)

    def test_invalid_metadata(self):
        for report in (ROW.format("unknown"), ROW.format(10).replace("20..180", "0..180"),
                       ROW.format(30).replace("rw", "rw user")):
            self.check(report, "unexpected Wedge Angle value or metadata", error=2)


if __name__ == "__main__":
    unittest.main()
