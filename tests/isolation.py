"""Verify native status on Linux x86-64, or audit an existing filtered trace."""
import argparse
import json
from collections import Counter
from difflib import unified_diff
from itertools import islice
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


CLI = Path(__file__).resolve().parents[1] / "build/ae7"
DESKTOP = CLI.with_name("ae7-desktop")
LIBRARIES = {"linux-vdso.so.1", "ld-linux-x86-64.so.2", "libasound.so.2",
             "libc.so.6", "libm.so.6"}
IOCTLS = {"PVERSION", "CARD_INFO", "SUBSCRIBE_EVENTS", "PCM_NEXT_DEVICE",
          "PCM_INFO", "ELEM_LIST", "ELEM_INFO", "ELEM_READ"}
TRACE = "%network,execve,execveat,clone,clone3,fork,vfork,open,openat,openat2,creat,ioctl,close"
PREVIEWS = {
    "route": ("route", "headphones"),
    "listening": ("profile", "load-listening", "listening.json", "--restore"),
    "eq": ("profile", "load-eq", "example.json"),
    "play": ("pcm", "play", "silence.raw", "48000", "S16_LE", "1"),
    "probe": ("pcm", "probe", "duplex", "48000", "S16_LE"),
    "duplex": ("pcm", "test", "duplex"),
    "headphones": ("pcm", "test", "headphones"),
    "stereo": ("pcm", "test", "stereo", "--rate", "44100", "--format", "S32_LE"),
    "speaker": ("pcm", "speaker", "5.1", "RL"),
    "surround": ("pcm", "test", "5.1"),
    "digital": ("pcm", "test", "digital"),
    "digital-pcm": ("pcm", "test", "digital", "--receiver", "pcm"),
    "optical": ("pcm", "optical", "ac3", "stereo", "silence.spdif"),
    "input": ("pcm", "test", "input"),
    "monitor": ("pcm", "test", "monitor"),
    "record": ("pcm", "record", "mic", "take.raw", "48000", "S16_LE", "173"),
    "meter": ("pcm", "meter", "mic", "48000", "S16_LE", "173"),
    "compare": ("pcm", "compare", "sb1521-3.5", "music", "none", "band", "4", "22"),
    "direct-ref": ("pcm", "reference", "direct", "manual"),
    "module-ref": ("pcm", "reference", "sb1521-3.5", "manual"),
    "large-ref": ("pcm", "reference", "sb1521-6.3", "auto"),
    "delay": ("pcm", "measure", "line", "left", "uncalibrated", "idle"),
}
SOURCES = {PREVIEWS[k]: PREVIEWS[k][2] for k in ("listening", "eq", "play")}
SOURCES[PREVIEWS["optical"]] = PREVIEWS["optical"][-1]
LISTENING = dict(version=2, model="SB1800", purpose="music", bands=[24] * 10,
                 equalizer=True, out_fx=True, surround=False)
EXEC = re.compile(r'execve\("([^"]*/ae7(?:-desktop)?)", \["\1", (.*)\], 0x[0-9a-f]+ /\* \d+ vars \*/\) += 0')
FAILURE = r"-1 [A-Z][A-Z0-9_]+(?: \([^()]*\))?"
RESULT = rf" += (\d+|{FAILURE})"
OPEN = re.compile(r'openat\(AT_FDCWD, "([^"]+)", ([A-Z0-9_|]+)\)' + RESULT)
IOCTL = re.compile(r'ioctl\((\d+), SNDRV_CTL_IOCTL_(\w+), 0x[0-9a-f]+\)' + RESULT)


def audit(trace, card, levels=False, binary=None, preview=None, desktop=False):
    # Allow only the syscalls expected in the requested strace filter.
    # Count successful operations, but reject even failed forbidden calls.
    lines = iter(trace.splitlines())
    start = next(lines, "").split(maxsplit=1)
    flags = ("--levels",) if levels else ()
    arguments = ("--compare",) if desktop else preview or ("status", *flags, "--watch", "100")
    command = " ".join(arguments)
    expected = ", ".join(json.dumps(word) for word in arguments)
    match = EXEC.fullmatch(start[1]) if len(start) == 2 and start[0].isdigit() else None
    name = DESKTOP.name if desktop else CLI.name
    if (not match or match[2] != expected or Path(match[1]).name != name or
            (binary is not None and match[1] != str(binary))):
        raise ValueError(f"missing {command} execution")
    selected = f"/dev/snd/controlC{card}"
    controls = set()
    sources = set()
    source = SOURCES.get(preview)
    calls = Counter()
    for number, line in enumerate(lines, 2):
        pid, _, call = line.partition(" ")
        call = call.lstrip()
        if pid != start[0]:
            raise ValueError(f"unexpected process on line {number}")
        if match := OPEN.fullmatch(call):
            path, flags, fd = match.groups()
            if ".." in Path(path).parts:
                raise ValueError(f"unexpected open on line {number}")
            modes = set(flags.split("|"))
            if fd in controls:
                raise ValueError(f"unexpected control fd reuse on line {number}")
            if fd in sources:
                raise ValueError(f"unexpected source fd reuse on line {number}")
            if path == source:
                if modes != {"O_RDONLY", "O_NONBLOCK", "O_NOFOLLOW", "O_CLOEXEC"} or fd.startswith("-"):
                    raise ValueError(f"unexpected preview source open on line {number}")
                calls["source"] += 1
                sources.add(fd)
                continue
            if "O_RDONLY" not in modes or modes - {
                    "O_RDONLY", "O_CLOEXEC", "O_NONBLOCK", "O_DIRECTORY"}:
                raise ValueError(f"expected read-only open on line {number}")
            if path == selected:
                if fd.startswith("-"):
                    raise ValueError(f"control open failed on line {number}")
                calls["open"] += 1
                controls.add(fd)
            elif (path == "/etc/ld.so.cache" or
                  Path(path).is_relative_to("/sys/class/sound") or
                  Path(path).is_relative_to("/sys/bus/hdaudio/devices")):
                continue
            elif path.startswith(("/lib/", "/usr/lib/")) and Path(path).name in LIBRARIES:
                continue
            else:
                raise ValueError(f"unexpected open on line {number}")
        elif desktop and re.fullmatch(
                r"ioctl\(0, TCGETS, 0x[0-9a-f]+\) += -1 ENOTTY \(Inappropriate ioctl for device\)", call):
            calls["stdin"] += 1
            if calls["stdin"] > 1:
                raise ValueError(f"unexpected stdin check on line {number}")
        elif match := IOCTL.fullmatch(call):
            fd, name, result = match.groups()
            allowed = name in IOCTLS or ((levels or preview and preview != PREVIEWS["probe"]) and name == "TLV_READ")
            if (desktop or preview) and name == "SUBSCRIBE_EVENTS":
                allowed = False
            if fd not in controls or not allowed or (result != "0" and not result.startswith("-1 ")):
                raise ValueError(f"unexpected ioctl on line {number}")
            if result == "0":
                calls[name] += 1
        elif match := re.fullmatch(r"close\((\d+)\) += 0", call):
            controls.discard(match[1])
            sources.discard(match[1])
        else:
            raise ValueError(f"unexpected syscall or malformed trace on line {number}")
    if source and calls["source"] != 1:
        raise ValueError("missing unique read-only source open")
    if sources:
        raise ValueError("unclosed source descriptor")
    if controls:
        raise ValueError("unclosed control descriptor")
    needed = ["open", "CARD_INFO", "PCM_INFO"]
    if not preview and not desktop:
        needed.append("SUBSCRIBE_EVENTS")
    if preview != PREVIEWS["probe"]:
        needed.append("ELEM_READ")
    for required in needed:
        if not calls[required]:
            raise ValueError(f"missing successful {required}")
    if calls["open"] != 1:
        raise ValueError("expected a single read-only control open")
    if levels and not calls["TLV_READ"]:
        raise ValueError("missing successful TLV_READ")
    print(f"{command} hw:{card} passed with {calls['open']} read-only control open(s), "
          f"{calls['ELEM_READ']} mixer reads, {calls['TLV_READ']} TLV reads "
          f"and {calls['PCM_INFO']} PCM queries")


def unchanged(before, after, card):
    for snapshot in (before, after):
        first = snapshot.partition("\n")[0]
        if not first.startswith(f"Sound Blaster AE-7 (SB1800)  hw:{card} ["):
            raise ValueError("snapshot card mismatch")
    if before != after:
        # Keep drift as a failure, including an endpoint's transient availability.
        # Escape non-printable input and limit diagnostics on an offline trace.
        changes = unified_diff(before.split("\n"), after.split("\n"), "before", "after", n=0, lineterm="")
        lines = [ascii(line[:320])[1:-1] for line in islice(changes, 24)]
        raise ValueError("native status changed\n" + "\n".join(lines))


def live(temp, previews=False, desktop=False):
    home, runtime = temp / "home", temp / "run"
    home.mkdir(mode=0o700)
    runtime.mkdir(mode=0o700)
    env = dict(PATH="/usr/bin:/bin", LC_ALL="C", HOME=str(home),
               XDG_RUNTIME_DIR=str(runtime), PIPEWIRE_RUNTIME_DIR=str(runtime),
               PULSE_SERVER=f"unix:{runtime}/missing", ALSA_CONFIG_PATH=str(temp / "missing"))

    def run(*args, check=True):
        result = subprocess.run(args, cwd=temp, env=env, capture_output=True, text=True, timeout=10)
        if check and result.returncode:
            raise ValueError(f"{args[0]} failed ({result.returncode}) {result.stderr.strip()}")
        return result

    output = run("ldd", DESKTOP if desktop else CLI).stdout
    libs = {Path(line.split()[0]).name for line in output.splitlines() if line.strip()}
    if "libasound.so.2" not in libs or libs - LIBRARIES or "not found" in output:
        raise ValueError(f"unexpected dependencies\n{output}")
    print("Linked libraries include " + ", ".join(sorted(libs)))
    if shutil.which("wpctl", path=env["PATH"]):
        result = run("wpctl", "status", check=False)
        if result.returncode <= 0 or "connect" not in result.stderr.lower():
            raise ValueError("wpctl did not confirm desktop isolation")
        print("wpctl could not connect in the isolated environment")
    else:
        print("wpctl unavailable, desktop negative control skipped")
    if desktop:
        before = run(CLI, "status", "--levels").stdout
        selected = re.search(r"\bhw:([0-9]+) ", before.partition("\n")[0])
        if not selected:
            raise ValueError("missing card identity")
        trace = temp / "desktop.trace"
        report = run("strace", "-f", "-qq", "-s", "4096", "-e", f"trace={TRACE}",
                     "-o", trace, DESKTOP, "--compare").stdout
        if not report.startswith(f"AE-7 hw:{selected[1]} "):
            raise ValueError("unexpected desktop card")
        audit(trace.read_text(), int(selected[1]), binary=DESKTOP, desktop=True)
        unchanged(before, run(CLI, "status", "--levels").stdout, int(selected[1]))
        print(report, end="")
        print("Matching before and after native levels")
        return
    if previews:
        from optical_vectors import STEREO

        snapshot = run(CLI, "status").stdout
        selected = re.search(r"\bhw:([0-9]+) ", snapshot.partition("\n")[0])
        if not selected:
            raise ValueError("missing card identity")
        eq, audio = temp / "example.json", temp / "silence.raw"
        eq.write_text(json.dumps({"version": 1, "model": "SB1800", "bands": [24] * 10}))
        (temp / "listening.json").write_text(json.dumps(LISTENING))
        audio.write_bytes(bytes(4))
        (temp / "silence.spdif").write_bytes(STEREO)
        for name, args in PREVIEWS.items():
            trace = temp / f"{name}.trace"
            report = run("strace", "-f", "-qq", "-s", "4096", "-e", f"trace={TRACE}",
                         "-o", trace, CLI, *args).stdout
            if not report.startswith("Preview "):
                raise ValueError(f"expected {name} preview")
            audit(trace.read_text(), int(selected[1]), binary=CLI, preview=args)
        if (temp / "take.raw").exists():
            raise ValueError("recording preview created its destination")
        unchanged(snapshot, run(CLI, "status").stdout, int(selected[1]))
        print("Matching before and after status")
        return
    for flags in ([], ["--levels"]):
        trace = temp / ("levels.trace" if flags else "status.trace")
        report = run("strace", "-f", "-qq", "-s", "4096", "-e", f"trace={TRACE}",
                     "-o", trace, CLI, "status", *flags, "--watch", "100").stdout
        selected = re.search(r"\bhw:([0-9]+) ", report.partition("\n")[0])
        if not selected:
            raise ValueError("status did not identify a numeric card")
        audit(trace.read_text(), int(selected[1]), bool(flags), CLI)
        if flags and not re.search(r"^LEVEL MIXER\[.* Playback Volume channel=\d+ "
                                   r"raw=\d+ dB=[+-]?\d+\.\d{2} range=", report, re.M):
            raise ValueError("no converted playback level")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path,
                        help="strace -f -qq -s 4096 -e trace=" + TRACE.replace("%", "%%"))
    parser.add_argument("--card", type=int, help="expected card index in offline trace")
    parser.add_argument("--levels", action="store_true", help="expect the levels invocation in an offline trace")
    parser.add_argument("--preview", choices=PREVIEWS, help="expected preview in offline trace")
    parser.add_argument("--previews", action="store_true", help="trace read-only previews on the selected card")
    parser.add_argument("--desktop", action="store_true", help="audit ae7-desktop --compare with piped input")
    parser.add_argument("--snapshots", nargs=2, type=Path, metavar=("BEFORE", "AFTER"),
                        help="require matching status files for an offline trace")
    args = parser.parse_args()
    if args.snapshots and args.trace is None:
        parser.error("snapshot files require an offline trace")
    if args.desktop and (args.previews or args.levels or args.preview):
        parser.error("desktop trace needs its own verification mode")
    if (args.preview and (args.previews or args.levels or args.trace is None)) or (args.previews and args.trace):
        parser.error("select one verification mode")
    if args.trace is None and args.card is None and not args.levels:
        with tempfile.TemporaryDirectory() as tmp:
            live(Path(tmp), args.previews, args.desktop)
    elif args.trace is not None and args.card is not None and args.card >= 0:
        if args.snapshots:
            before, after = args.snapshots
            unchanged(before.read_bytes().decode(), after.read_bytes().decode(), args.card)
        audit(args.trace.read_text(), args.card, args.levels, preview=PREVIEWS.get(args.preview), desktop=args.desktop)
    else:
        parser.error("offline verification requires --trace FILE and --card N")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        sys.exit(f"isolation failed: {error}")
