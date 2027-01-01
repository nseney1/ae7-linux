"""Check an extracted CLI on a minimal, unprivileged Linux runtime."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

from cli import BUILD, Fixture


def checked(*command):
    return subprocess.check_output(command, timeout=15, text=True).strip()


def verify(archive, root, fixture):
    uid, gid = os.getuid(), os.getgid()
    if uid == 0 or uid != os.geteuid():
        raise RuntimeError("run as an ordinary account")
    version = checked("dpkg-deb", "--field", archive, "Version")
    checked("dpkg-deb", "--extract", archive, root)
    program = root / "usr/bin/ae7"
    if program.is_symlink() or program.read_bytes() != (BUILD / "ae7").read_bytes():
        raise ValueError("archive does not contain this CLI build")
    exe = "/usr/bin/ae7"
    command = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
               "--uid", str(uid), "--gid", str(gid), "--cap-drop", "ALL", "--dev", "/dev",
               "--ro-bind", program, exe, "--dir", "/empty", "--chdir", "/empty"]
    # No host /usr, /etc, /sys, /dev/snd, user home, desktop or ALSA plugin directories.
    for path in ("/lib64/ld-linux-x86-64.so.2", "/lib/x86_64-linux-gnu/libc.so.6",
                 "/lib/x86_64-linux-gnu/libm.so.6", "/lib/x86_64-linux-gnu/libasound.so.2"):
        command.extend(["--ro-bind", path, path])

    def run(*args, options=(), expected=0):
        r = subprocess.run([*command, *options, "--", exe, *args], capture_output=True,
                           timeout=12, text=True)
        if r.returncode != expected or (not expected and r.stderr) or (expected and r.stdout):
            raise ValueError(f"{args} returned {r.returncode}: {r.stderr or r.stdout}")
        return r.stderr if expected else r.stdout

    if run("--version") != f"ae7-linux {version}\n" or not run("--help").startswith("usage: ae7"):
        raise ValueError("unexpected CLI identity")
    fixture.card(2, pci="1102:0010")
    sysfs = ["--ro-bind", fixture.root / "sys", "/sys"]
    missing = run("status", options=sysfs, expected=1)
    if "no AE-7 found" not in missing:
        raise ValueError(f"unexpected absence diagnostic {missing}")
    fixture.card(9)
    devices = fixture.root / "devices"
    devices.mkdir()
    # A new mode-000 file in the private fixture exercises EACCES in the
    # real libasound open, without using a host device or a mock errno.
    (devices / "controlC9").touch(mode=0)
    denied = run("status", "--levels", options=[*sysfs, "--ro-bind", devices, "/dev/snd"], expected=1)
    if "Permission denied" not in denied:
        raise ValueError(f"unexpected access diagnostic {denied}")
    fixture.log.touch()
    options = ["--ro-bind", fixture.root, "/fixture", "--bind", fixture.log, "/operations",
               "--ro-bind", BUILD / "sound.so", "/sound.so",
               "--setenv", "LD_PRELOAD", "/sound.so", "--setenv", "AE7_ROOT", "/fixture",
               "--setenv", "AE7_LOG", "/operations", "--setenv", "AE7_CASE", "levels"]
    report = run("status", "--levels", options=options)
    if ("hw:9 " not in report or "LEVEL MIXER" not in report or
            fixture.log.read_text().splitlines() != ["ro 9"]):
        raise ValueError("unexpected simulated ALSA status")
    print(f"uid={uid} ae7-linux {version} {hashlib.sha256(program.read_bytes()).hexdigest()}")
    print("minimal root passed help, version, absent card, kernel EACCES and simulated levels")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    cli = parser.parse_args()
    fixture = Fixture()
    fixture.setUp()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            verify(cli.archive, Path(tmp), fixture)
    finally:
        fixture.doCleanups()
