# SPDX-License-Identifier: MIT
"""The offline module check must reject other trees before invoking Kbuild."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


VERIFY = Path(__file__).resolve().with_name("verify_candidates.py")


class Candidates(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "sound/hda/codecs/ca0132.c"
        self.source.parent.mkdir(parents=True)

    def reject(self, reason):
        before = sorted(self.root.rglob("*"))
        result = subprocess.run(
            [sys.executable, VERIFY, "--ubuntu", self.root, "--release", self.root / "v7.0.c",
             "--upstream", self.root / "master.c", "--link"],
            cwd=self.root, capture_output=True, text=True, timeout=4,
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stderr.strip(), "candidate check: " + reason)
        self.assertEqual(result.stdout, "")
        self.assertEqual(before, sorted(self.root.rglob("*")))

    def test_missing_source(self):
        self.reject("expected a regular file: " + str(self.source))

    def test_unmatched_source(self):
        self.source.write_bytes(b"/* different distribution */\n")
        self.reject("SHA-256 mismatch: " + str(self.source))
        self.assertEqual(self.source.read_bytes(), b"/* different distribution */\n")

    def test_symbolic_link(self):
        other = self.root / "other.c"
        other.write_bytes(b"unrelated")
        self.source.symlink_to(other)
        self.reject("expected a regular file: " + str(self.source))

    def test_help_defines_opt_in_linking(self):
        result = subprocess.run([sys.executable, VERIFY, "--help"], capture_output=True,
                                text=True, timeout=4)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--link", result.stdout)
        self.assertIn("never install or load", " ".join(result.stdout.split()))


if __name__ == "__main__":
    unittest.main()
