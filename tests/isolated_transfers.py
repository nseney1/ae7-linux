"""Trace fixture operations only inside a private device and sysfs namespace."""
import json
import os
from pathlib import Path
import pty
import re
import subprocess
import struct

from cli import BUILD, Fixture
from isolation import CLI, EXEC, LIBRARIES, LISTENING, TRACE
from optical_vectors import STEREO

RECEIVER = BUILD / "ae7-receiver-test"
RECEIVER_EXEC = re.compile(r'execve\("([^"]*/ae7-receiver-test)", \["\1", (.*)\], 0x[0-9a-f]+ /\* \d+ vars \*/\) += 0')


def carrier_args(root):
    return ["pcm", "optical", "ac3", "stereo", str(root / "silence.spdif"),
            "--receiver", "ac3", "--period", "384", "--buffer", "1536"]


def response(args):
    if args[:2] == ["pcm", "optical"]:
        return "APPLY AC3"
    if args[:3] == ["pcm", "test", "digital"]:
        return "APPLY PCM"
    return "APPLY"


def audit(trace, args, root):
    lines = iter(trace.splitlines())
    pid, _, first = next(lines, "").partition(" ")
    encoded = args in (carrier_args(root), [*carrier_args(root), "--apply"])
    invocation = (RECEIVER_EXEC if encoded else EXEC).fullmatch(first.lstrip())
    # Authorize one particular source only for its corresponding command.
    inputs = {("profile", "load-eq"): "eq", ("profile", "load-listening"): "listening",
              ("pcm", "play"): "silence"}
    expected_source = root / "silence.spdif" if encoded else None
    if name := inputs.get(tuple(args[:2])):
        expected_source = root / name
        if args[2] != str(expected_source):
            raise ValueError("unexpected input argument")
    source = None
    reads = 0
    if (not pid.isdigit() or not invocation or invocation[1] != str(RECEIVER if encoded else CLI)
            or invocation[2] != ", ".join(json.dumps(item) for item in args)):
        raise ValueError("missing fixture command")
    recording = args == ["pcm", "record", "mic", str(root / "take.raw"), "48000", "S16_LE", "173", "--apply"]
    directory = output = None
    created = False
    for number, line in enumerate(lines, 2):
        owner, _, call = line.partition(" ")
        call = call.lstrip()
        if owner != pid:
            raise ValueError(f"unexpected child {number}")
        closed = re.fullmatch(r"close\((\d+)\) += 0", call)
        if closed:
            if closed[1] == source:
                source = None
            if closed[1] == output:
                output = None
            elif closed[1] == directory:
                if output is not None or not created:
                    raise ValueError("recording directory closed before file")
                directory = None
            continue
        if recording and not created:
            if directory is None:
                parent = re.fullmatch(
                    rf'openat\(AT_FDCWD, "{re.escape(str(root))}", '
                    r'O_RDONLY\|O_NOFOLLOW\|O_CLOEXEC\|O_PATH\|O_DIRECTORY\) += (\d+)', call)
                if parent:
                    directory = parent[1]
                    continue
            else:
                file = re.fullmatch(
                    rf'openat\({directory}, "take.raw", '
                    r'O_WRONLY\|O_CREAT\|O_EXCL\|O_NOFOLLOW\|O_CLOEXEC, 0600\) += (\d+)', call)
                if file and file[1] != directory:
                    created = True
                    output = file[1]
                    continue
        if re.fullmatch(r"ioctl\(0, TCGETS, .*\) += 0", call):
            continue
        opened = re.fullmatch(r'openat\(AT_FDCWD, "([^"]+)", ([A-Z0-9_|]+)(?:, 0[0-7]+)?\) += .*', call)
        if opened:
            path = Path(opened[1])
            flags = set(opened[2].split("|"))
            if ".." in path.parts:
                raise ValueError("unexpected relative path")
            if path == expected_source:
                fd = re.search(r" += (\d+)$", call)
                if (source is not None or fd is None or flags != {
                        "O_RDONLY", "O_CLOEXEC", "O_NONBLOCK", "O_NOFOLLOW"}):
                    raise ValueError("unexpected input access")
                source = fd[1]
                reads += 1
                continue
            if path in (root / "operations", root / "streams") and flags == {
                    "O_WRONLY", "O_CREAT", "O_APPEND"}:
                continue
            if "O_RDONLY" in flags and flags <= {
                    "O_RDONLY", "O_CLOEXEC", "O_NONBLOCK", "O_DIRECTORY", "O_NOFOLLOW"}:
                if (path.is_relative_to(root / "sys")
                        or (not encoded and path in (BUILD / "pcm.so", BUILD / "sound.so"))
                        or path == Path("/etc/ld.so.cache")
                        or (opened[1].startswith(("/lib/", "/usr/lib/")) and path.name in LIBRARIES)):
                    continue
        raise ValueError(f"unexpected syscall on line {number}: {call}")
    if expected_source and (source is not None or reads != (2 if "--apply" in args else 1)):
        raise ValueError(f"missing {expected_source.name} snapshot, recheck or close")
    if recording and (not created or directory is not None or output is not None):
        raise ValueError("missing exclusive recording creation or close")


def invoke(fixture, args, scenario=""):
    root = fixture.root
    trace = root / "trace"
    streams = root / "streams"
    streams.write_bytes(b"")
    fixture.log.write_bytes(b"")
    variables = dict(LD_PRELOAD=f"{BUILD}/pcm.so:{BUILD}/sound.so", AE7_ROOT=str(root),
                     AE7_LOG=str(fixture.log), AE7_PCM_LOG=str(streams), AE7_CASE=scenario,
                     AE7_EXPANDED="1", ALSA_CONFIG_PATH="/no/system/config")
    binary = CLI
    if args in (carrier_args(root), [*carrier_args(root), "--apply"]):
        binary = RECEIVER
        del variables["LD_PRELOAD"]
    env = {"PATH": "/usr/bin:/bin", "HOME": str(root), "XDG_RUNTIME_DIR": str(root)}
    # Do not preload either fixture into the tracer itself.
    options = [item for k, v in variables.items() for item in ("-E", f"{k}={v}")]
    master, slave = pty.openpty()
    try:
        if "--apply" in args:
            os.write(master, (response(args) + "\n").encode())
        result = subprocess.run(["strace", "-f", "-qq", "-s", "4096", "-e", f"trace={TRACE}",
                                 "-o", trace, *options, binary, *args],
                                stdin=slave, env=env, capture_output=True, timeout=12, text=True)
    finally:
        os.close(slave)
        os.close(master)
    if result.returncode or result.stderr:
        raise ValueError(f"{args} failed ({result.returncode}) {result.stderr}")
    audit(trace.read_text(), args, root)
    return result.stdout, fixture.log.read_text().splitlines(), streams.read_text().splitlines()


def check(fixture):
    root = fixture.root
    (root / "eq").write_text(json.dumps({"version": 1, "model": "SB1800", "bands": [22] * 10}))
    (root / "listening").write_text(json.dumps(LISTENING))
    (root / "silence").write_bytes(bytes(512))
    (root / "silence.spdif").write_bytes(STEREO)
    snapshot, controls, streams = invoke(fixture, ["status"])
    if controls != ["ro 9"] or streams:
        raise ValueError("fixture loader was not active")
    route = ["write Output Select=1", "write HP/Speaker Auto Detect Playback Switch=0",
             "write HP/Speaker Auto Detect Playback Switch=1", "write Output Select=0"]
    mute = "write Master Playback Switch=0"
    resume = "write Master Playback Switch=1"
    reference = [mute, "write Enable OutFX Playback Switch=0", *route[:2], resume,
                 mute, *route[2:], "write Enable OutFX Playback Switch=1", resume]
    speaker = [mute, "write Full-Range Rear Speakers=0", "write Surround Channel Config=1",
               route[1], "write Bass Redirection=1", "write Bass Redirection Crossover=10",
               resume, mute, "write Bass Redirection Crossover=8", "write Bass Redirection=0",
               route[2], "write Surround Channel Config=0", "write Full-Range Rear Speakers=1", resume]
    effects = ["Crystalizer", "Dialog Plus", "Smart Volume", "X-Bass"]
    trial = [mute, *[f"write FX: {name} Playback Switch=0" for name in effects],
             "write EQ Band4 Playback Volume=22", *route[:2], "write Enable OutFX Playback Switch=1",
             resume, mute, "write Enable OutFX Playback Switch=0", *route[2:],
             "write EQ Band4 Playback Volume=24",
             *[f"write FX: {name} Playback Switch=1" for name in reversed(effects)], resume]
    eq = [f"write EQ Band{i} Playback Volume=22" for i in range(10)]
    eq += [f"write EQ Band{i} Playback Volume=24" for i in reversed(range(10))]
    play = ["open 9 0 playback", "params 48000 S16_LE 2"]
    capture = ["open 9 0 capture", "params 48000 S16_LE 2"]
    drain = "drain frames=48000 peak=32 channels=2"
    digital = ["open 9 1 playback", "params 48000 S16_LE 2"]
    switches = ["write IEC958 Playback Switch=1", "write IEC958 Playback Switch=0"]
    for case, args, changes, expected in (
            ("", ["route", "headphones", "--restore"], route, []),
            ("", ["profile", "load-eq", str(root / "eq"), "--restore"], eq, []),
            ("", ["profile", "load-listening", str(root / "listening"), "--restore"],
             ["write Enable OutFX Playback Switch=1", "write Enable OutFX Playback Switch=0"], []),
            ("", ["pcm", "probe", "duplex", "48000", "S16_LE"], [],
             [*play, *capture, "close capture", "close playback"]),
            # max(abs(round(32 * 65536 * sin(2*pi*500*n/44100)))) over 441 frames.
            ("", ["pcm", "test", "stereo", "--rate", "44100", "--format", "S32_LE"], [],
             ["open 9 0 playback", "params 44100 S32_LE 2", "write",
              "drain frames=44100 peak=2097139 channels=2", "close playback"]),
            ("six", ["pcm", "test", "5.1"], [],
             ["open 9 0 playback", "params 48000 S16_LE 6", "write",
              "drain frames=144000 peak=32 channels=6", "close playback"]),
            ("", ["pcm", "test", "input"], [],
             [*capture, "start capture", "read", "drop capture frames=48000", "close capture"]),
            ("", ["pcm", "test", "monitor"], [],
             ["open 9 2 capture", capture[1], "start capture", "read",
              "drop capture frames=48000", "close capture"]),
            ("", ["pcm", "test", "headphones"], route, [*play, "write", drain, "close playback"]),
            ("opt-off", ["pcm", "test", "digital", "--receiver", "pcm"], switches,
             [*digital, "write", drain, "close playback"]),
            ("burst-whole", carrier_args(root),
             ["write IEC958 Playback Default=02:12", *switches, "write IEC958 Playback Default=00:12"],
             [*digital, "prepare non-audio", "write", "carrier frames=1536 calls=1", "close playback"]),
            ("", ["pcm", "test", "duplex"], [],
             [*play, *capture, "start capture", "write", "read", "drop capture frames=48000",
              drain, "close capture", "close playback"]),
            ("", ["pcm", "meter", "mic", "48000", "S16_LE", "173"], [],
             [*capture, "start capture", "read", "drop capture frames=173", "close capture"]),
            ("rec-wire", ["pcm", "record", "mic", str(root / "take.raw"), "48000", "S16_LE", "173"], [],
             [*capture, "start capture", "read", "drop capture frames=173", "close capture"]),
            ("slot-bass", ["pcm", "speaker", "5.1", "RL", "--bass", "rear", "10", "--hz", "40"],
             speaker, ["open 9 0 playback", "params 48000 S16_LE 6", "write",
                       "isolated slot frames=24000", "close playback"]),
            ("trial", ["pcm", "compare", "sb1521-3.5", "music", "none", "band", "4", "22"], trial,
             [*play, "write", drain, "close playback"]),
            ("reference", ["pcm", "reference", "sb1521-3.5", "manual"], reference,
             [*play, "write", drain, "close playback"]),
            ("marker", ["pcm", "measure", "line", "left", "12", "idle"], [],
             [*play, *capture, "start capture", "write", "read", "marker frames=48000",
              "drop capture frames=48000", "close capture", "close playback"]),
            ("program", ["pcm", "play", str(root / "silence"), "48000", "S24_IN32_LE", "64"], [],
             [play[0], "params 48000 S32_LE 2", "write", "program frames=64", "close playback"]),
            ("program", ["pcm", "play", str(root / "silence"), "48000", "S16_LE", "128"], [],
             [*play, "write", "program frames=128", "close playback"])):
        text, controls, streams = invoke(fixture, args, case)
        if not text.startswith("Preview ") or controls != ["ro 9"] or streams:
            raise ValueError(f"unexpected preview {args}: {controls} / {streams}")
        if args[1] in ("record", "meter") and (root / "take.raw").exists():
            raise ValueError("unapproved recording")
        text, controls, streams = invoke(fixture, [*args, "--apply"], case)
        if args[1] == "record":
            take = root / "take.raw"
            exact = b"".join(struct.pack("<hh", 32767-i, -32768+i) for i in range(173))
            if take.read_bytes() != exact or (take.stat().st_mode & 0o777) != 0o600:
                raise ValueError("unexpected recording data or mode")
        access = ["ro 9", "ro 9"] if args[1] == "probe" else ["ro 9", "rw 9"]
        if f"Type {response(args)} to confirm" not in text or controls != access + changes or streams != expected:
            raise ValueError(f"unexpected apply {args}: {controls} / {streams}")
        if invoke(fixture, ["status"])[0] != snapshot:
            raise ValueError("fixture status changed")
        print("isolated fixture preview and apply passed", *args[:3])


if __name__ == "__main__":
    if os.path.lexists("/dev/snd") or os.path.lexists("/sys/class/sound"):
        raise SystemExit("fixture tracing requires isolated /dev and /sys")
    fixture = Fixture()
    fixture.setUp()
    try:
        fixture.card(9)
        check(fixture)
    finally:
        fixture.doCleanups()
