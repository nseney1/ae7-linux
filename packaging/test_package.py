"""Exercise the package target without installing anything."""
import gzip
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import unittest

BLOOD = Path(os.environ.get("BLOOD_ROOT", Path.home() / ".blood/toolchains/v0.0.29"))
CHANGELOG = Path("packaging/debian/changelog")
VERSION = CHANGELOG.read_text().splitlines()[0].split()[1].strip("()")


def run(*command, **kwargs):
    return subprocess.run(command, capture_output=True, timeout=30, **kwargs)


def read(*command):
    return run(*command, check=True).stdout


class Package(unittest.TestCase):
    command = "ae7"
    package = "ae7-linux"
    target = "package"
    override = "AE7_BINARY"
    help_text = b"ae7 status"

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.binary = self.work / self.command
        self.filename = f"{self.package}_{VERSION}_amd64.deb"
        shutil.copyfile(Path("build") / self.command, self.binary)

    def build(self, out, mask=0o022, cwd=None):
        return run("make", "--no-print-directory", "-f", "packaging/Makefile", self.target,
                   f"{self.override}={self.binary}", f"AE7_OUT={out}", umask=mask, text=True, cwd=cwd)

    def test_reject_stale_version(self):
        tree = self.work / "tree"
        tree.mkdir()
        for directory in ("docs", "packaging"):
            shutil.copytree(directory, tree / directory)
        for name in ("README.md", "LICENSE"):
            shutil.copyfile(name, tree / name)
        new = VERSION + "+rehearsal1"
        (tree / CHANGELOG).write_text(CHANGELOG.read_text().replace(f"({VERSION})", f"({new})", 1))
        result = self.build(self.work, cwd=tree)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ae7 binary does not match changelog version", result.stderr)
        self.assertFalse(any(self.work.glob("*.deb")))

    def test_reject_non_production_binary(self):
        shutil.copyfile("build/ae7-receiver-test", self.binary)
        result = self.build(self.work)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("expected direct libasound imports", result.stderr)
        self.assertFalse(any(self.work.glob("*.deb")))

    def test_reject_invalid_inputs(self):
        self.binary.write_bytes(b"invalid")
        result = self.build(self.work)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("expected an amd64 Linux executable", result.stderr)
        self.binary.unlink()
        result = self.build(self.work)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing ae7 executable", result.stderr)
        self.assertFalse((self.work / self.filename).exists())

    def test_rehearsal_checks_ownership_and_the_manual_for_each_command(self):
        # The public, inspect-only mode reads real archives but never
        # installs a package or runs any of the fixture files.
        def archive(package, command, version, page):
            root = self.work / (package + version + "-" + (page or "none"))
            (root / "DEBIAN").mkdir(parents=True)
            (root / "DEBIAN/control").write_text(
                f"Package: {package}\nVersion: {version}\nArchitecture: amd64\n"
                "Depends: libasound2t64, libc6\nDescription: test archive\n"
                "Maintainer: Test <example@example.invalid>\n")
            binary = root / "usr/bin" / command
            binary.parent.mkdir(parents=True)
            binary.write_text(version)
            license_file = root / "usr/share/doc" / package / "copyright"
            license_file.parent.mkdir(parents=True)
            license_file.write_text("fixture")
            if page:
                man = root / "usr/share/man/man1" / (page + ".1.gz")
                man.parent.mkdir(parents=True)
                man.write_bytes(gzip.compress(b"fixture", mtime=0))
            for entry in (root, *root.rglob("*")):
                entry.chmod(0o755 if entry.is_dir() or entry == binary else 0o644)
            target = self.work / f"{package}_{version}_amd64.deb"
            read("dpkg-deb", "--root-owner-group", "--build", root, target)

        def inspect():
            return run("python3", "-B", "tests/package_lifecycle.py", self.work, text=True)

        for package, command in (("ae7-linux", "ae7"), ("ae7-linux-desktop", "ae7-desktop")):
            for version in ("1", "1+rehearsal1"):
                archive(package, command, version, command)
        result = inspect()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("verified two separate archives", result.stdout)
        # Change a single owner in the archive itself, without chown or
        # assumptions about the account that runs the test.
        original = self.work / f"{self.package}_1_amd64.deb"
        control = self.work / "control.tar"
        control.write_bytes(read("dpkg-deb", "--ctrl-tarfile", original))
        data = self.work / "data.tar"
        raw = read("dpkg-deb", "--fsys-tarfile", original)
        with tarfile.open(fileobj=io.BytesIO(raw)) as source, tarfile.open(data, "w") as target:
            for item in source:
                if Path(item.name) == Path("usr/bin") / self.command:
                    item.uid = 123
                target.addfile(item, source.extractfile(item) if item.isfile() else None)
        header = self.work / "debian-binary"
        header.write_text("2.0\n")
        bad = self.work / "bad-owner.ar"
        read("ar", "rc", bad, header, control, data)
        bad.replace(original)
        result = inspect()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("unexpected archive ownership", result.stderr)

        other = "ae7" if self.command == "ae7-desktop" else "ae7-desktop"
        for page, reason in ((other, "unexpected installed path"), ("", "missing package manual")):
            archive(self.package, self.command, "1", page)
            result = inspect()
            self.assertEqual(result.returncode, 1)
            self.assertIn(reason, result.stderr)

    def test_package(self):
        a, b = self.work / "first", self.work / "second"
        for out, mask in [(a, 0o022), (b, 0o077)]:
            result = self.build(out, mask)
            self.assertEqual(result.returncode, 0, result.stderr)
        deb = a / self.filename
        self.assertEqual(deb.read_bytes(), (b / self.filename).read_bytes())

        def field(key):
            return read("dpkg-deb", "--field", deb, key).decode().strip()

        self.assertEqual(field("Package"), self.package)
        self.assertEqual(field("Version"), VERSION)
        self.assertEqual(field("Architecture"), "amd64")
        self.assertIn("@ae7-linux.invalid>", field("Maintainer"))
        self.assertEqual({d.strip().split()[0] for d in field("Depends").split(",")},
                         {"libasound2t64", "libc6"})
        doc = f"usr/share/doc/{self.package}"
        executable = f"usr/bin/{self.command}"
        files = {executable: self.binary, f"{doc}/copyright": Path("LICENSE"),
                 f"{doc}/LICENSE": Path("LICENSE")}
        if self.command == "ae7":
            files[f"{doc}/README.md"] = Path("README.md")
            files[f"{doc}/packaging/README.md"] = Path("packaging/README.md")
            for name in ["compatibility.md", "design.md", "testing.md", "headphone-quality.md",
                         "performance.md", "kernel.md", "commands.md", "audio/README.md",
                         "audio/signal.md", "audio/codecs.md", "audio/dynamics.md", "audio/listening.md",
                         "audio/engineering.md", "audio/restoration.md", "audio/evidence.md"]:
                files[f"{doc}/docs/{name}"] = Path("docs") / name
        else:
            files[f"{doc}/README.md"] = Path("integration/README.md")
        for name in ["LICENSE", "UNICODE-LICENSE.txt", "THIRD-PARTY-NOTICES.md"]:
            files[f"{doc}/blood/{name}"] = BLOOD / name
        manual = f"usr/share/man/man1/{self.command}.1.gz"
        payload = set(files) | {f"{doc}/changelog.gz", manual}
        for kind, expected in [("ctrl", {"control", "md5sums"}), ("fsys", payload)]:
            raw = read("dpkg-deb", f"--{kind}-tarfile", deb)
            with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
                seen = []
                dirs = []
                for item in archive:
                    self.assertEqual((item.uid, item.gid), (0, 0))
                    path = item.name.removeprefix("./")
                    if item.isdir():
                        self.assertEqual(item.mode, 0o755)
                        dirs.append(path)
                    else:
                        self.assertTrue(item.isfile())
                        self.assertEqual(item.mode, 0o755 if path == executable else 0o644)
                        seen.append(path)
                self.assertCountEqual(seen, expected)
                self.assertCountEqual(dirs, {str(p) for file in expected for p in Path(file).parents})
        root = self.work / "root"
        read("dpkg-deb", "--raw-extract", deb, root)
        for path, source in files.items():
            self.assertEqual((root / path).read_bytes(), source.read_bytes(), path)
        self.assertEqual(gzip.decompress((root / doc / "changelog.gz").read_bytes()),
                         Path("packaging/debian/changelog").read_bytes())
        compressed = (root / manual).read_bytes()
        self.assertEqual(compressed[4:8], bytes(4))  # reproducible gzip timestamp
        source = gzip.decompress(compressed)
        self.assertEqual(source, Path(f"packaging/man/{self.command}.1").read_bytes())
        for section in (b"NAME", b"SYNOPSIS", b"DESCRIPTION", b"EXIT STATUS", b"EXAMPLES"):
            self.assertIn(b".SH " + section + b"\n", source)
        self.assertIn(self.command.encode(), source.replace(b"\\-", b"-"))
        checksums = (root / "DEBIAN/md5sums").read_text().splitlines()
        self.assertEqual(checksums, [
            hashlib.md5((root / path).read_bytes(), usedforsecurity=False).hexdigest() + "  " + path
            for path in sorted(payload)])
        self.assertIn(self.help_text, read(root / executable, "--help"))
        if self.command == "ae7":
            sample = self.work / "synthetic.raw"
            sample.write_bytes(bytes(8))
            args = (sample, "48000", "S16_LE", "2")
            self.assertIn(b'"ae7.analysis.v1"', read(root / executable, "analyze", "pcm", *args))
            refused = run(root / executable, "analyze", "energy", *args)
            self.assertEqual((refused.returncode, refused.stdout, refused.stderr),
                             (1, b"", b"ae7: invalid analysis request\n"))
        self.assertEqual(read(root / executable, "--version"), f"ae7-linux {VERSION}\n".encode())
        # Standalone guides must not depend on unpackaged sources or specs.
        for path in (root / doc).rglob("*.md"):
            if path.parent.name == "blood":
                continue
            for link in re.findall(r"\]\(([^ )]+)\)", path.read_text()):
                target = link.partition("#")[0]
                if target and ":" not in target:
                    linked = (path.parent / target).resolve()
                    self.assertTrue(linked.is_relative_to(root / doc) and linked.is_file(), (path, link))


class DesktopPackage(Package):
    command = "ae7-desktop"
    package = "ae7-linux-desktop"
    target = "package-desktop"
    override = "AE7_DESKTOP_BINARY"
    help_text = b"ae7-desktop --compare"

    def test_reject_non_production_binary(self):
        shutil.copyfile("build/ae7", self.binary)
        result = self.build(self.work)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("expected read-only ALSA desktop adapter", result.stderr)
        self.assertFalse(any(self.work.glob("*.deb")))


if __name__ == "__main__":
    unittest.main()
