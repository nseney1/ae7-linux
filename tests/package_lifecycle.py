"""Inspect only by default. Rehearse trusted local packages in a disposable Linux namespace."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile

from cli import BUILD, Fixture
from desktop import graph


NAMES = {"ae7-linux": "ae7", "ae7-linux-desktop": "ae7-desktop"}
PACKAGES = Path("/archives")


def checked(*args, **options):
    result = subprocess.run(args, timeout=25, text=True, capture_output=True, **options)
    if result.returncode:
        raise ValueError(f"{args[0]} exited {result.returncode}: {result.stderr.strip()}")
    return result.stdout


def manifest(archive, package, *, stderr=None, expected_control=None):
    doc = Path("usr/share/doc") / package
    executable = Path("usr/bin") / NAMES[package]
    manual = Path("usr/share/man/man1") / (NAMES[package] + ".1.gz")
    files = {}
    controls = {}
    for kind in ("ctrl", "fsys"):
        data = subprocess.check_output(["dpkg-deb", f"--{kind}-tarfile", archive], timeout=10, stderr=stderr)
        found = set()
        with tarfile.open(fileobj=io.BytesIO(data)) as payload:
            for item in payload:
                path = Path(item.name)
                if path.is_absolute() or ".." in path.parts or path in found:
                    raise ValueError("unexpected archive path")
                if (item.uid, item.gid) != (0, 0):
                    raise ValueError("unexpected archive ownership")
                found.add(path)
                if item.isdir():
                    if (path not in (*doc.parents, *executable.parents, *manual.parents) and not path.is_relative_to(doc)
                            or item.mode != 0o755):
                        raise ValueError("unexpected archive directory")
                    continue
                if not item.isfile() or item.mode != (0o755 if path == executable else 0o644):
                    raise ValueError("unexpected archive member")
                if kind == "ctrl":
                    if path.name not in ("control", "md5sums") or path.parent != Path("."):
                        raise ValueError("package control must contain no maintainer scripts or configuration")
                    if expected_control is not None:
                        controls[path.name] = payload.extractfile(item).read()
                elif path in (executable, manual) or path.is_relative_to(doc):
                    files[path] = hashlib.sha256(payload.extractfile(item).read()).digest()
                else:
                    raise ValueError("unexpected installed path")
        if kind == "fsys" and found != set(files) | {parent for path in files for parent in path.parents}:
            raise ValueError("unexpected archive directory")
    if executable not in files or doc / "copyright" not in files:
        raise ValueError("missing package executable or license")
    if manual not in files:
        raise ValueError("missing package manual")
    if expected_control is not None and controls != expected_control:
        raise ValueError("missing or inconsistent package metadata")
    return files


def inspect(directory):
    if not directory.is_dir():
        raise ValueError("missing rehearsal directory")
    archives = sorted(directory.glob("*.deb"))
    if len(archives) != 4:
        raise ValueError("expected two versions of each package")
    if any(not stat.S_ISREG(p.lstat().st_mode) or p.stat().st_size > 8 * 1024**2 for p in archives):
        raise ValueError("expected four regular archive files")
    inventory = {}
    for p in archives:
        metadata = checked("dpkg-deb", "--field", p, "Package", "Version", "Architecture", "Depends")
        fields = dict(line.split(": ", 1) for line in metadata.splitlines())
        package, version = fields["Package"], fields["Version"]
        if (package not in NAMES or fields["Architecture"] != "amd64" or
                p.name != f"{package}_{version}_amd64.deb" or
                {entry.strip().split()[0] for entry in fields["Depends"].split(",")} != {"libc6", "libasound2t64"}):
            raise ValueError("unexpected package identity or dependencies")
        inventory[package, version] = p, manifest(p, package)
    versions = sorted({version for _, version in inventory})
    if len(versions) != 2 or versions[1] != versions[0] + "+rehearsal1" or len(inventory) != 4:
        raise ValueError("mismatched rehearsal versions")
    for package in NAMES:
        old, new = (inventory[package, version][1] for version in versions)
        if old.keys() != new.keys() or old == new:
            raise ValueError("rehearsal must update the same paths")
    return inventory, versions


def stage_database(directory):
    # Only the two real runtime library versions, in a synthetic status
    # database. The package manager never sees the host database.
    status = []
    for library in ("libc6", "libasound2t64"):
        version = checked("dpkg-query", "-W", "-f=${Version}", library + ":amd64").strip()
        if not re.fullmatch(r"[0-9][0-9A-Za-z.+:~-]*", version):
            raise ValueError("unexpected library version")
        status.append(f"Package: {library}\nStatus: install ok installed\nArchitecture: amd64\n"
                      f"Version: {version}\nMaintainer: fixture <test@example.invalid>\n"
                      f"Description: simulated installed library\n\n")
    (directory / "status").write_text("".join(status))


def sandbox(archives, apply):
    uid, gid = os.getuid(), os.getgid()
    if not uid or os.geteuid() != uid:
        raise ValueError("use an ordinary account")
    with tempfile.TemporaryDirectory() as tmp:
        private = Path(tmp)
        stage_database(private)
        command = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
                   "--uid", str(uid), "--gid", str(gid), "--cap-drop", "ALL",
                   "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
                   "--symlink", "usr/sbin", "/sbin", "--symlink", "usr/lib", "/lib",
                   "--symlink", "usr/lib64", "/lib64", "--dev", "/dev", "--proc", "/proc",
                   "--tmpfs", "/tmp", "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
                   "--ro-bind", BUILD.parent / "tests", "/work/tests",
                   "--ro-bind", BUILD / "sound.so", "/work/build/sound.so",
                   "--ro-bind", private, "/fixture", "--ro-bind", archives.resolve(), PACKAGES,
                   "--chdir", "/work", "--setenv", "LC_ALL", "C",
                   "--setenv", "PATH", "/usr/sbin:/usr/bin:/bin:/sbin",
                   "--setenv", "HOME", "/tmp/home", "--", "/usr/bin/python3", "-B",
                   "/work/tests/package_lifecycle.py", "--inside"]
        if apply:
            command.append("--run-disposable")
        subprocess.run(command, check=True, timeout=90)


def map_ownership(root, inventory):
    # Root in the archive is deliberately unmapped by this one-user
    # namespace. Preserve the validated modes, mapping only uid and gid.
    paths = {path for _, files in inventory.values() for path in files}
    modes = {parent: 0o755 for path in paths for parent in path.parents if parent != Path(".")}
    modes.update({path: 0o755 if path.parent == Path("usr/bin") else 0o644 for path in paths})
    uid, gid = f"#{os.getuid()}", f"#{os.getgid()}"
    command = ["dpkg-statoverride", f"--root={root}", "--force-not-root"]
    wanted = set()
    for path, mode in sorted(modes.items()):
        args = [uid, gid, f"{mode:o}", f"/{path}"]
        checked(*command, "--add", *args)
        wanted.add(" ".join(args))
    if set(checked(*command, "--list").splitlines()) != wanted:
        raise ValueError("incomplete disposable ownership mapping")
    print(f"verified {len(wanted)} ownership overrides in private database", flush=True)


def inside(apply):
    if (Path.cwd() != Path("/work") or not Path("/fixture/status").is_file() or
            not PACKAGES.is_mount() or not Path("/tmp").is_mount() or
            any(Path(p).exists() for p in ("/sys", "/var/lib/dpkg", "/dev/snd")) or
            not os.getuid() or os.geteuid() != os.getuid()):
        raise ValueError("requires private package namespace")
    inventory, versions = inspect(PACKAGES)
    root = Path("/tmp/target")
    admin = root / "var/lib/dpkg"
    for name in ("updates", "info", "triggers"):
        (admin / name).mkdir(parents=True)
    shutil.copyfile("/fixture/status", admin / "status")
    for library in ("libc6", "libasound2t64"):
        (admin / "info" / (library + ".list")).write_text("/.\n")
    map_ownership(root, inventory)
    home = Path("/tmp/home")
    home.mkdir(mode=0o700)
    sentinels = (home / ".asoundrc", home / "other-card-default", home / "user-profile.json",
                 root / "etc/asound.conf", root / "usr/share/alsa/ucm2/HDA/HDA.conf")
    for file in sentinels:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("unchanged\n")
    dpkg = ["dpkg", f"--root={root}", f"--admindir={admin}", "--log=/tmp/dpkg.log",
            "--force-not-root", "--no-triggers"]
    for package in NAMES:
        checked(*dpkg, "--no-act", "--install", inventory[package, versions[0]][0])
    if (root / "usr/bin").exists():
        raise ValueError("dpkg dry run changed the image")
    print(f"private root uid={os.getuid()} dpkg dry runs passed", flush=True)
    device = Fixture()
    device.setUp()
    try:
        device.card(1, pci="1102:0061")
        device.card(9)
        device.log.touch()
        exercise(root, home, device, inventory, versions, dpkg, sentinels, apply)
    finally:
        device.doCleanups()


def exercise(root, home, fixture, inventory, versions, dpkg, sentinels, apply):
    base, revision = versions
    cli, adapter = NAMES
    old_defaults = {p: p.read_bytes() for p in sentinels}
    hw = {p: p.read_bytes() for p in (fixture.root / "sys").rglob("*") if p.is_file()}

    def run(package, *args, data="", error=""):
        exe = root / "usr/bin" / NAMES[package]
        env = dict(HOME=str(home), PATH="/missing", ALSA_CONFIG_PATH="/missing",
                   LD_PRELOAD=str(BUILD / "sound.so"), AE7_ROOT=str(fixture.root),
                   AE7_CASE="levels", AE7_EXPANDED="1", AE7_LOG=str(fixture.log))
        result = subprocess.run([exe, *args], cwd=home, env=env, input=data, text=True,
                                timeout=5, capture_output=True)
        if result.returncode != int(bool(error)) or (error and error not in result.stderr) or (
                not error and result.stderr):
            raise ValueError(f"{package} {args} failed: {result.stderr}")
        return result.stdout

    def verify(package, version):
        _, files = inventory[package, version]
        for path, digest in files.items():
            file = root / path
            info = file.lstat()
            mode = 0o755 if path.parent == Path("usr/bin") else 0o644
            if (not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != mode
                    or (info.st_uid, info.st_gid) != (os.getuid(), os.getgid())
                    or hashlib.sha256(file.read_bytes()).digest() != digest):
                raise ValueError(f"changed installed file {path}")
        if run(package, "--version") != f"ae7-linux {version}\n":
            raise ValueError("installed version mismatch")
        if apply:
            state = checked("dpkg-query", f"--admindir={root / 'var/lib/dpkg'}",
                            "-W", "-f=${db:Status-Abbrev} ${Version}", package)
            if state != f"ii  {version}":
                raise ValueError(f"unexpected dpkg state {state}")

    def unpack(package, version):
        archive = inventory[package, version][0]
        if apply:
            checked(*dpkg, "--install", archive)
        else:
            checked("dpkg-deb", "--extract", archive, root)
        verify(package, version)

    def remove(package):
        checked(*dpkg, "--remove", package)
        if any((root / path).exists() for path in inventory[package, revision][1]):
            raise ValueError(f"{package} left installed files")

    def unchanged():
        if (old_defaults != {p: p.read_bytes() for p in sentinels} or
                hw != {p: p.read_bytes() for p in (fixture.root / "sys").rglob("*") if p.is_file()} or
                set(home.iterdir()) != {p for p in sentinels if p.parent == home} or
                set(fixture.log.read_text().splitlines()) - {"ro 9"}):
            raise ValueError("unexpected hardware operation or change to fixture defaults")

    def compare():
        report = run(adapter, "--compare", data=json.dumps(graph()))
        if "labels=differ" not in report or "other-card" in report or "private" in report:
            raise ValueError("unexpected desktop comparison")

    unpack(cli, base)
    baseline = run(cli, "status", "--levels")
    if ("hw:9 " not in baseline or "LEVEL MIXER" not in baseline or
            (root / "usr/bin/ae7-desktop").exists() or fixture.log.read_text() != "ro 9\n"):
        raise ValueError("unexpected CLI-only behavior")

    def native(stage):
        if run(cli, "status", "--levels") != baseline:
            raise ValueError(f"native status changed at {stage}")
        unchanged()
        print(f"native status unchanged at {stage}", flush=True)

    unpack(adapter, base)
    if fixture.log.read_text() != "ro 9\n":
        raise ValueError("unexpected adapter activation")
    native("optional package present, disabled")
    compare()
    native("explicit two-card comparison")
    run(adapter, "--compare", error="desktop snapshot missing")
    native("desktop unavailable")
    unpack(cli, revision)
    verify(adapter, base)
    native("CLI revision")
    unpack(adapter, revision)
    verify(cli, revision)
    compare()
    native("adapter revision")
    if apply:
        remove(adapter)
        verify(cli, revision)
        native("adapter removed")
        remove(cli)
        unchanged()
        print("private dpkg install, upgrade and removal passed for both packages")
    else:
        print("archive extraction and simulated devices only, no dpkg installation")


def main():
    parser = argparse.ArgumentParser(description="Local Debian rehearsal. Default is to inspect only.")
    parser.add_argument("directory", nargs="?", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--probe-disposable", action="store_true",
                       help="run dry checks and extraction in an isolated root")
    modes.add_argument("--run-disposable", action="store_true",
                       help="requires approval for one private dpkg lifecycle per package")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.inside:
        inside(args.run_disposable)
        return
    if args.directory is None:
        parser.error("supply a trusted local rehearsal directory")
    _, versions = inspect(args.directory)
    print(f"verified two separate archives for {versions[0]} and {versions[1]}", flush=True)
    if args.probe_disposable or args.run_disposable:
        sandbox(args.directory, args.run_disposable)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, tarfile.TarError) as error:
        sys.exit(f"rehearsal failed: {error}")
