"""Compare clean CLI builds, optionally with the standalone comparison package."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile


def stage(root):
    root.mkdir()
    for name in ("Makefile", "package.blood", "LICENSE", "README.md"):
        shutil.copyfile(name, root / name)
    for folder in ("src", "docs", "packaging"):
        shutil.copytree(folder, root / folder, ignore=shutil.ignore_patterns("__pycache__", "specs", "corpus"))


def add_adapter(root):
    shutil.copytree("integration", root / "integration", ignore=shutil.ignore_patterns("__pycache__"))


def build(root, suffix, desktop=False, revise=False):
    cache = root.with_name(root.name + "-cache")
    env = dict(os.environ, XDG_CACHE_HOME=str(cache), BLOOD_OFFLINE="1", LC_ALL="C")

    def run(*command, timeout=15):
        return subprocess.run(command, cwd=root, env=env, check=True, capture_output=True,
                              timeout=timeout).stdout

    changelog = root / "packaging/debian/changelog"
    version = run("dpkg-parsechangelog", "-lpackaging/debian/changelog", "-S", "Version").decode().strip()
    if revise:
        previous = version
        version += suffix
        changelog.write_text(changelog.read_text().replace(f"({previous})", f"({version})", 1))
    if suffix and not version.endswith(suffix):
        raise ValueError("wrong rehearsal version")
    name = "ae7-desktop" if desktop else "ae7"
    package = "ae7-linux-desktop" if desktop else "ae7-linux"
    target = "package-desktop" if desktop else "package"
    subprocess.run(["make", target], cwd=root, env=env, timeout=240, check=True)
    expected = f"ae7-linux {version}\n".encode()
    binary = root / "build" / name
    archive = root / f"build/{package}_{version}_amd64.deb"
    if run(binary, "--version") != expected or not run(binary, "--help").startswith(f"usage: {name} ".encode()):
        raise ValueError(f"native version or entry mismatch for {name}")
    if run("dpkg-deb", "--field", archive, "Version") != (version + "\n").encode():
        raise ValueError("package version mismatch")
    extracted = root / ("unpacked-" + name + suffix)
    run("dpkg-deb", "--raw-extract", archive, extracted)
    installed = extracted / "usr/bin" / name
    if installed.read_bytes() != binary.read_bytes() or run(installed, "--version") != expected:
        raise ValueError("extracted executable or version mismatch")
    tree = {}
    for item in sorted(extracted.rglob("*")):
        mode = item.lstat().st_mode
        if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
            raise ValueError(f"unexpected object {item}")
        digest = hashlib.sha256(item.read_bytes()).hexdigest() if stat.S_ISREG(mode) else None
        tree[item.relative_to(extracted)] = (mode, digest)
    if not suffix:
        # The compiler can reuse identical bytes and keep their old mtime.
        # After one successful refresh make must see the output as current.
        (root / "Makefile").touch()
        run("make", f"build/{name}", timeout=240)
        run("make", "--question", f"build/{name}")
        if installed.read_bytes() != binary.read_bytes():
            raise ValueError("timestamp-only rebuild changed executable")
    return tree[Path("usr/bin") / name][1], hashlib.sha256(archive.read_bytes()).hexdigest(), tree


def compare(name, a, b):
    if a[0] != b[0]:
        raise ValueError(f"{name} native builds differ {a[0]} and {b[0]}")
    if a[1] != b[1]:
        raise ValueError(f"{name} archives differ {a[1]} and {b[1]}")
    if a[2] != b[2]:
        raise ValueError("extracted file sets, modes or contents differ")
    print(f"{name} identical native builds {a[0]}")
    print(f"{name} identical archives {a[1]} and {len(a[2])} extracted entries")


def verify(base, desktop, keep):
    first, second = base / "first", base / "different-path"
    stage(first)
    stage(second)
    # The first CLI has no adapter sources. Reverse the order in tree two,
    # proving the desktop archive can build there without a CLI executable.
    a = build(first, "")
    if desktop:
        add_adapter(first)
        add_adapter(second)
        da = build(first, "", desktop=True)
        db = build(second, "", desktop=True)
        if (second / "build/ae7").exists():
            raise ValueError("desktop package built the CLI")
        compare("ae7-desktop", da, db)
    b = build(second, "")
    compare("ae7", a, b)
    # Exercise incremental dependencies in an already-built tree.
    suffix = "+rehearsal1"
    updated = build(second, suffix, revise=True)
    if updated[0] == b[0] or updated[1] == b[1]:
        raise ValueError("changelog update did not change both CLI artifacts")
    if desktop:
        revised = build(second, suffix, desktop=True)
        if revised[0] == db[0] or revised[1] == db[1]:
            raise ValueError("changelog update did not change both adapter artifacts")
    print("changelog revision propagated to each executable, archive name, metadata and extracted binary")
    if keep:
        directory = Path(tempfile.mkdtemp(prefix="rehearsal-", dir="build"))
        for archive in sorted((second / "build").glob("*.deb")):
            shutil.copyfile(archive, directory / archive.name)
        print(f"rehearsal archives {directory}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-desktop", action="store_true")
    parser.add_argument("--keep-rehearsal", action="store_true",
                        help="copy both versions to a new private directory under build")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        verify(Path(directory), args.with_desktop, args.keep_rehearsal)
