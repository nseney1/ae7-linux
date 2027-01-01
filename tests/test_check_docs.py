"""Compare a real built entry point with a small disposable copy of its documentation."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class Documentation(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.guide = self.root / "docs/commands.md"
        self.manual = self.root / "packaging/man/ae7.1"
        self.intro = self.root / "README.md"
        for name in ("build/ae7", "packaging/debian/changelog", "packaging/man/ae7.1",
                     "docs/commands.md", "tools/check_docs.py"):
            destination = self.root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, destination)
        (self.root / "build/ae7").chmod(0o755)
        # Retain the real guide text. Only the two fixture links need their targets here.
        self.guide.write_text(self.guide.read_text().replace("](", "] ("))
        self.intro.write_text("# Top\n\n## Read the guide\n[Top](#read-the-guide) [CLI](docs/commands.md)\n")

    def check(self, error=None):
        result = subprocess.run([sys.executable, "-B", "tools/check_docs.py"], cwd=self.root,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1 if error else 0, result.stderr)
        if error:
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.stdout, "")
        else:
            self.assertEqual(result.stderr, "")
            self.assertIn("ae7 signatures=", result.stdout)
            self.assertIn("links=2", result.stdout)

    def test_real_help_and_version_without_desktop(self):
        self.check()

    def test_empty_or_truncated_measurement_table(self):
        note = self.guide.parent / "costs.md"
        header = "| Work | CPU ms | Peak KiB |\n| --- | ---: | ---: |\n"
        row = "| left \\| right | 1.2 | 4088 |\n"
        for text in ("", "\n", "undefined\n", "A paragraph.\n", "```\n" + row + "```\n"):
            with self.subTest(text=text):
                note.write_text(header + text)
                self.check("docs/costs.md:2: empty table")
        note.write_text(header + row + "| tail | 2.1 |\n")
        self.check("docs/costs.md:4: inconsistent table width")
        note.write_text("| Work | CPU ms |\n" + header.splitlines()[1] + "\n" + row)
        self.check("docs/costs.md:1: inconsistent table width")
        note.write_text(header + row + "\n```\n" + header + "```\n")
        self.check()

    def test_removed_new_and_duplicated_syntax(self):
        original = self.guide.read_text()
        self.guide.write_text(original.replace("[--levels]", "[--old]"))
        self.check("missing signature: ae7 status [--levels] [--watch MS]")
        self.guide.write_text(original + "- `ae7 retired`\n")
        self.check("stale signature: ae7 retired")
        self.guide.write_text(original + "- `ae7 --version`\n")
        self.check("duplicate signature: ae7 --version")

    def test_manual_and_review_options(self):
        original = self.manual.read_text()
        self.manual.write_text(original.replace(r"\-\-expect", "expect"))
        self.check("ae7.1: missing option --expect")
        self.manual.write_text(original.replace(".SH SYNOPSIS", ".SH OLD"))
        self.check("ae7.1: missing section SYNOPSIS")
        self.manual.unlink()
        self.check("packaging/man/ae7.1")

    def test_broken_heading_missing_file_and_escape(self):
        for target in ("#old-heading", "docs/missing.md", "%2e%2e/README.md"):
            with self.subTest(target=target):
                self.intro.write_text(f"# Top\n[Broken]({target})\n")
                self.check(f"README.md:2: broken local link {target}")

    def test_bad_changelog_and_stale_binary(self):
        changes = self.root / "packaging/debian/changelog"
        changes.write_text("not a version\n")
        self.check("invalid changelog header")
        changes.write_text("ae7-linux (0~test) UNRELEASED; urgency=low\n")
        self.check("ae7: version disagrees with changelog")

    def test_missing_or_unsuccessful_command(self):
        binary = self.root / "build/ae7"
        binary.unlink()
        self.check("build/ae7")
        binary.write_text("#!/bin/sh\nexit 42\n")
        binary.chmod(0o755)
        self.check("ae7 --help exited 42")
        binary.write_text("#!/bin/sh\nexec /bin/sleep 15\n")
        self.check("ae7 --help timed out")


if __name__ == "__main__":
    unittest.main()
