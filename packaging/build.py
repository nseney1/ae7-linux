"""Stage a single local development package, without installing it."""
import argparse
import gzip
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

BLOOD = Path(os.environ.get("BLOOD_ROOT", Path.home() / ".blood/toolchains/v0.0.29"))
OUT = Path(os.environ.get("AE7_OUT", "build")).resolve()


def tool(*cmd):
    return subprocess.run(cmd, cwd="packaging", check=True, stdout=subprocess.PIPE,
                          text=True, timeout=30).stdout.strip()


def verify_binary(binary, version, source, desktop):
    # Never execute an arbitrary AE7_BINARY during packaging. Check the
    # declared ABI and catch accidental use of a fixture or another build.
    elf = subprocess.run(["readelf", "-W", "-hld", "--dyn-syms", binary], text=True,
                         capture_output=True, timeout=5)
    if elf.returncode or "X86-64" not in elf.stdout or "ld-linux-x86-64.so.2" not in elf.stdout:
        raise SystemExit(f"expected an amd64 Linux executable at {source}")
    needed = set(re.findall(r"\(NEEDED\).*?\[([^\]]+)\]", elf.stdout))
    imports = set(re.findall(r"\bUND (snd_\w+)@", elf.stdout))
    expected = {"libasound.so.2", "libc.so.6"}
    readonly = {"snd_ctl_open_lconf", "snd_ctl_elem_read", "snd_ctl_pcm_info"}
    if desktop:
        forbidden = {"snd_ctl_elem_write", "snd_ctl_elem_lock", "snd_ctl_elem_unlock"}
        if (not readonly <= imports or imports & forbidden or
                any(name.startswith(("snd_use_case_", "snd_pcm_open")) for name in imports) or
                re.search(r"\bUND (?:connect|socket|system|execve|posix_spawn)@", elf.stdout)):
            raise SystemExit("expected read-only ALSA desktop adapter")
    else:
        expected.add("libm.so.6")
        if not readonly | {"snd_pcm_open_lconf", "snd_pcm_writei", "snd_pcm_readi"} <= imports:
            raise SystemExit("expected direct libasound imports from the production CLI")
    if needed != expected or re.search(r"\((?:RPATH|RUNPATH)\)", elf.stdout):
        raise SystemExit("unexpected runtime library or search path in executable")
    if f"ae7-linux {version}\n".encode() not in binary.read_bytes():
        raise SystemExit("ae7 binary does not match changelog version, rebuild with make")


def stage(root, version, package, desktop):
    command = "ae7-desktop" if desktop else "ae7"
    override = "AE7_DESKTOP_BINARY" if desktop else "AE7_BINARY"
    source = Path(os.environ.get(override, f"build/{command}"))
    if not source.is_file():
        raise SystemExit(f"missing ae7 executable at {source}, build {command} first")
    binary = root / "usr/bin" / command
    binary.parent.mkdir(parents=True)
    shutil.copyfile(source, binary)
    binary.chmod(0o755)
    verify_binary(binary, version, source, desktop)

    page = Path("packaging/man") / f"{command}.1"
    manual = root / "usr/share/man/man1" / f"{page.name}.gz"
    manual.parent.mkdir(parents=True)
    manual.write_bytes(gzip.compress(page.read_bytes(), compresslevel=9, mtime=0))

    doc = root / "usr/share/doc" / package
    (doc / "blood").mkdir(parents=True)
    shutil.copyfile("LICENSE", doc / "copyright")
    shutil.copyfile("LICENSE", doc / "LICENSE")
    if desktop:
        shutil.copyfile("integration/README.md", doc / "README.md")
    else:
        (doc / "docs/audio").mkdir(parents=True)
        (doc / "packaging").mkdir()
        for path in ("README.md", "packaging/README.md"):
            shutil.copyfile(path, doc / path)
        for name in ("design.md", "testing.md", "compatibility.md", "headphone-quality.md",
                     "performance.md", "kernel.md", "commands.md", "audio/README.md",
                     "audio/signal.md", "audio/codecs.md", "audio/dynamics.md", "audio/listening.md",
                     "audio/engineering.md", "audio/restoration.md", "audio/evidence.md"):
            shutil.copyfile(Path("docs") / name, doc / "docs" / name)
    for name in ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt"):
        shutil.copyfile(BLOOD / name, doc / "blood" / name)
    changes = Path("packaging/debian/changelog").read_bytes()
    (doc / "changelog.gz").write_bytes(gzip.compress(changes, mtime=0))

    control = root / "DEBIAN"
    control.mkdir()
    files = sorted(p for p in (root / "usr").rglob("*") if p.is_file())
    with (control / "md5sums").open("w") as manifest:
        for path in files:
            digest = hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()
            manifest.write(f"{digest}  {path.relative_to(root)}\n")
    subst = root.parent / "substvars"
    tool("dpkg-shlibdeps", f"-T{subst}", binary)
    tool("dpkg-gencontrol", f"-p{package}", f"-T{subst}", f"-P{root}", f"-f{root.parent / 'files'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--desktop", action="store_true", help="package only the optional comparison adapter")
    desktop = parser.parse_args().desktop
    package = "ae7-linux-desktop" if desktop else "ae7-linux"
    os.environ["LC_ALL"] = "C"
    os.umask(0o022)
    version = tool("dpkg-parsechangelog", "-S", "Version")
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH") or tool("dpkg-parsechangelog", "-S", "Timestamp"))
    os.environ["SOURCE_DATE_EPOCH"] = str(epoch)
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"{package}_{version}_amd64.deb"
    with tempfile.TemporaryDirectory(dir=OUT) as directory:
        root = Path(directory) / "root"
        stage(root, version, package, desktop)
        for path in [root, *root.rglob("*")]:
            os.utime(path, (epoch, epoch))
        archive = root.parent / target.name
        tool("dpkg-deb", "--root-owner-group", "--threads-max=1", "-Zxz", "--build", root, archive)
        archive.replace(target)
    print(target)


if __name__ == "__main__":
    main()
