"""Negative cases for the disposable Debian rehearsal entry point."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("package_lifecycle.py")


class Lifecycle(unittest.TestCase):
    def reject(self, *args, reason):
        p = subprocess.run([sys.executable, "-B", SCRIPT, *args], capture_output=True,
                           text=True, timeout=5)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn(reason, p.stderr)
        self.assertNotIn("Traceback", p.stderr)

    def test_worker_requires_disposable_namespace(self):
        self.reject("--inside", reason="requires private package namespace")

    def test_missing_partial_or_indirect_archive_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.reject(root / "absent", reason="missing rehearsal directory")
            self.reject(root, reason="expected two versions of each package")
            (root / "unrelated.deb").write_bytes(b"wrong")
            self.reject(root, reason="expected two versions of each package")
            for i in range(3):
                (root / f"{i}.deb").symlink_to(root / "unrelated.deb")
            self.reject(root, reason="expected four regular archive files")

    def test_help_documents_no_default_package_operation(self):
        p = subprocess.run([sys.executable, "-B", SCRIPT, "--help"],
                           capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("inspect only", p.stdout)
        self.assertIn("--run-disposable", p.stdout)


if __name__ == "__main__":
    unittest.main()
