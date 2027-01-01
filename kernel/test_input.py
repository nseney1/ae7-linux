# SPDX-License-Identifier: MIT
"""Exercise the AE-7 input regression checker with status reports on stdin."""
from pathlib import Path
import subprocess
import sys
import unittest


CHECK = Path(__file__).with_name("check_input.py")
ROW = "MIXER[0,0,0] Input Source = {}  ENUMERATED count=1 rw [{}]\n"
CHOICES = "Microphone | Line In"


class InputSource(unittest.TestCase):
    def check(self, report, expected, error=0):
        run = subprocess.run([sys.executable, CHECK], input=report,
                             capture_output=True, text=True, timeout=3)
        self.assertEqual(run.returncode, error, run.stderr)
        self.assertEqual((run.stderr if error else run.stdout).strip(), expected)

    def test_stock(self):
        labels = "Microphone | Line In | Front Microphone"
        self.check(ROW.format("Microphone", labels),
                   f"unexpected AE-7 Input Source choices [{labels}]", error=1)

    def test_valid_choices(self):
        for value in ("Microphone", "Line In"):
            self.check("other control\n" + ROW.format(value, CHOICES),
                       f"AE-7 Input Source = {value} [{CHOICES}]")

    def test_missing_or_reordered_choices(self):
        for labels in ("Microphone", "Line In | Microphone"):
            self.check(ROW.format("Microphone", labels),
                       f"unexpected AE-7 Input Source choices [{labels}]", error=1)

    def test_missing_or_ambiguous(self):
        row = ROW.format("Microphone", CHOICES)
        for report in ("", row.replace("[0,0,0]", "[1,0,0]"), row * 2):
            self.check(report, "expected one Input Source mixer control", error=2)

    def test_invalid_metadata(self):
        row = ROW.format("Line In", CHOICES)
        for report in (ROW.format("unknown", CHOICES), row.replace("rw", "rw user"),
                       row.replace("count=1", "count=2"), row.replace("ENUMERATED", "INTEGER")):
            self.check(report, "unexpected Input Source value or metadata", error=2)


if __name__ == "__main__":
    unittest.main()
