"""Replay synthetic analyzer traces, or collect them in make isolation-fixtures."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from isolation import CLI, LIBRARIES


ARGS = ["analyze", "pcm", "input", "48000", "S16_LE", "2"]
TRACE = "%file,%desc,%network,%process,%ipc,mmap"
LOADER = {"/etc/ld.so.cache", "/lib/x86_64-linux-gnu/libm.so.6",
          "/lib/x86_64-linux-gnu/libasound.so.2", "/lib/x86_64-linux-gnu/libc.so.6"}
STAT = r"\{st_mode=S_IFREG\|0[0-7]{3}, st_size=(\d+), \.\.\.\}"
MAPPING = (r"mmap\((?:NULL|0x[0-9a-f]+), \d+, PROT_READ(?:\|PROT_(?:WRITE|EXEC))?, "
           r"MAP_PRIVATE(?:\|MAP_FIXED)?")


def audit(trace, args, status, report_bytes, events, source_bytes=8):
    # With stdin, stdout and stderr fixed and close_fds=True, each library
    # must own and close fd 3. Only then can signalfd and the source reuse it.
    lines = iter(trace.splitlines())
    pid, _, first = next(lines, "").partition(" ")
    argv = json.dumps([str(CLI), *args])
    invocation = re.escape(f'execve("{CLI}", {argv}, ') + r'0x[0-9a-f]+ /\* \d+ vars \*/\) += 0'
    if not pid.isdigit() or not re.fullmatch(invocation, first.lstrip()):
        raise ValueError("execution")
    libraries = LOADER.copy()
    loading = signal = False
    source = None
    observed = []
    written = 0
    done = False
    for number, line in enumerate(lines, 2):
        owner, _, call = line.partition(" ")
        call = re.sub(r" +=", " =", call.lstrip())
        if done or owner != pid:
            raise ValueError(f"process at line {number}")
        if re.fullmatch(MAPPING + r"\|MAP_ANONYMOUS, -1, 0\) = 0x[0-9a-f]+", call):
            continue
        if loading:
            if call == "close(3) = 0":
                loading = False
            elif not (re.fullmatch(r"fstat\(3, " + STAT + r"\) = 0", call) or
                      re.fullmatch(MAPPING + r"(?:\|MAP_DENYWRITE)?, 3, (?:0|0x[0-9a-f]+)\) = 0x[0-9a-f]+", call) or
                      re.fullmatch(r"(?:read|pread64)\(0x3, 0x[0-9a-f]+, (0x[0-9a-f]+)(?:, 0x[0-9a-f]+)?\) = \1", call)):
                raise ValueError(f"loader at line {number}")
        elif libraries:
            if call == 'access("/etc/ld.so.preload", R_OK) = -1 ENOENT (No such file or directory)':
                continue
            match = re.fullmatch(r'openat\(AT_FDCWD, "([^"]+)", O_RDONLY\|O_CLOEXEC\) = 3', call)
            if not match or match[1] not in libraries:
                raise ValueError(f"dependency at line {number}")
            libraries.remove(match[1])
            loading = True
        elif re.fullmatch(r"fcntl\([012], F_GETFD\) = 0", call):
            continue
        elif (not signal and source is None and
              call == "signalfd4(-1, [HUP INT TERM], 8, SFD_CLOEXEC|SFD_NONBLOCK) = 3"):
            signal = True
        elif signal and re.fullmatch(r"read\(0x3, 0x[0-9a-f]+, 0x80\) = -1 EAGAIN \(Resource temporarily unavailable\)", call):
            continue
        elif signal and call == "close(3) = 0":
            signal = False
        elif match := re.fullmatch(r'newfstatat\(AT_FDCWD, "input", ' + STAT + r', AT_SYMLINK_NOFOLLOW\) = 0', call):
            if int(match[1]) != source_bytes:
                raise ValueError(f"path size at line {number}")
            observed.append("path")
        elif re.fullmatch(r'newfstatat\(AT_FDCWD, "input", 0x[0-9a-f]+, AT_SYMLINK_NOFOLLOW\) = -1 ENOENT \(No such file or directory\)', call):
            observed.append("missing")
        elif (source is None and call == 'openat(AT_FDCWD, "input", O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC) = '
              + ("4" if signal else "3")):
            source = 4 if signal else 3
            observed.append("open")
        elif source and (match := re.fullmatch(rf"fstat\({source}, " + STAT + r"\) = 0", call)):
            if int(match[1]) != source_bytes:
                raise ValueError(f"descriptor size at line {number}")
            observed.append("fd")
        elif source and re.fullmatch(rf"pread64\(0x{source}, 0x[0-9a-f]+, 0x8, 0\) = 0x8", call):
            observed.append("read")
        elif source and call == f"close({source}) = 0":
            source = None
            observed.append("close")
        elif match := re.fullmatch(rf"write\(0x{1 + status}, 0x[0-9a-f]+, (0x[0-9a-f]+)\) = \1", call):
            if source or observed != events.split():
                raise ValueError(f"premature output at line {number}")
            written += int(match[1], 16)
        elif call == f"exit_group({status}) = ?":
            done = True
        else:
            raise ValueError(f"syscall at line {number}")
    if (not done or libraries or loading or signal or source or observed != events.split()
            or written != report_bytes or not 0 < written <= 4096):
        raise ValueError("incomplete trace")


def isolated(root):
    env = dict(PATH="/usr/bin:/bin", LC_ALL="C", HOME=str(root), XDG_RUNTIME_DIR=str(root),
               ALSA_CONFIG_PATH=str(root / "missing"), PIPEWIRE_RUNTIME_DIR=str(root),
               PULSE_SERVER=f"unix:{root}/missing")

    def run(*command):
        return subprocess.run(command, env=env, cwd=root, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=5)

    linked = run("ldd", CLI)
    libs = {Path(line.split()[0]).name for line in linked.stdout.splitlines() if line.strip()}
    if linked.returncode or linked.stderr or libs != LIBRARIES or "not found" in linked.stdout:
        raise ValueError("unexpected dependencies")

    sample = root / "input"
    trace = root / "trace"
    invalid = [*ARGS[:4], "S24_IN32_LE", "1"]
    for case, args, content, events in (
            ("silence", ARGS, bytes(8), "path open fd read fd path close"),
            ("missing", ARGS, None, "missing"),
            ("wrong size", ARGS, bytes(7), "path"),
            ("invalid sign", invalid, bytes(7) + b"\x01", "path open fd read close"),
            ("denied option", [*ARGS, "--apply"], bytes(8), ""),
            ("denied side file", [*ARGS, "--save-review", "new"], bytes(8), ""),
            ("bad rate", [*ARGS[:3], "048000", *ARGS[4:]], bytes(8), "")):
        if content is None:
            sample.unlink()
        else:
            sample.write_bytes(content)
        # Hide both payloads and results in the temporary trace. The syscall
        # arguments still expose the requested count, offset and destination.
        result = run("strace", "-f", "-qq", "-s", "512", "-e", f"trace={TRACE}",
                     "-e", "raw=read,pread64,write", "-o", trace, CLI, *args)
        status = int(case != "silence")
        if result.returncode != status or (status and (result.stdout or not result.stderr.startswith("ae7: "))) or (
                not status and (result.stderr or json.loads(result.stdout)["schema"] != "ae7.analysis.v1")):
            raise ValueError(f"{case} returned unexpected output ({result.returncode})")
        audit(trace.read_text(), args, status, len((result.stdout or result.stderr).encode()),
              events, len(content or b""))
        print(f"isolated analysis passed ({case})")


class AnalysisTrace(unittest.TestCase):
    def setUp(self):
        argv = json.dumps([str(CLI), *ARGS])
        calls = [f'execve("{CLI}", {argv}, 0x1 /* 3 vars */) = 0',
                 'access("/etc/ld.so.preload", R_OK) = -1 ENOENT (No such file or directory)']
        for path in ("/etc/ld.so.cache", "/lib/x86_64-linux-gnu/libm.so.6",
                     "/lib/x86_64-linux-gnu/libasound.so.2", "/lib/x86_64-linux-gnu/libc.so.6"):
            calls += [f'openat(AT_FDCWD, "{path}", O_RDONLY|O_CLOEXEC) = 3',
                      'fstat(3, {st_mode=S_IFREG|0644, st_size=1234, ...}) = 0',
                      'mmap(NULL, 1234, PROT_READ, MAP_PRIVATE, 3, 0) = 0x1', 'close(3) = 0']
        stat = '{st_mode=S_IFREG|0644, st_size=8, ...}'
        path = f'newfstatat(AT_FDCWD, "input", {stat}, AT_SYMLINK_NOFOLLOW) = 0'
        fd = f'fstat(4, {stat}) = 0'
        calls += ['signalfd4(-1, [HUP INT TERM], 8, SFD_CLOEXEC|SFD_NONBLOCK) = 3',
                  'read(0x3, 0x1, 0x80) = -1 EAGAIN (Resource temporarily unavailable)', path,
                  'openat(AT_FDCWD, "input", O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC) = 4',
                  fd, 'pread64(0x4, 0x1, 0x8, 0) = 0x8', fd, path, 'close(4) = 0',
                  'close(3) = 0', 'write(0x1, 0x1, 0x100) = 0x100', 'exit_group(0) = ?']
        self.trace = "".join(f"42  {call}\n" for call in calls)

    def verify(self, trace, expected=1):
        result = subprocess.run([sys.executable, "-B", __file__, "--trace"],
                                input=trace, capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertEqual(result.stderr, "unexpected analysis trace\n" if expected else "")

    def test_no_control_required(self):
        self.verify(self.trace, 0)

    def test_isolation_required(self):
        if os.path.lexists("/sys/class/sound") or os.path.lexists("/dev/snd"):
            result = subprocess.run([sys.executable, "-B", __file__, "--isolated"],
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(result.stderr, "analysis tracing requires isolated /dev and /sys\n")

    def test_attempts_even_when_denied(self):
        for call in ('openat(AT_FDCWD, "/dev/snd/controlC0", O_RDONLY)',
                     'openat(AT_FDCWD, "/dev/snd/pcmC0D0p", O_RDWR)',
                     'newfstatat(AT_FDCWD, "/sys/class/sound", 0x1, 0)',
                     'access("/proc/asound/cards", F_OK)', 'access("/etc/asound.conf", F_OK)',
                     'openat(AT_FDCWD, "private-marker", O_WRONLY|O_CREAT, 0600)',
                     'socket(AF_UNIX, SOCK_STREAM, 0)', 'connect(3, {sa_family=AF_UNIX}, 10)',
                     'execve("/bin/sh", ["sh"], 0x1)', 'clone(child_stack=NULL, flags=SIGCHLD)',
                     'dup(4)', 'dup2(4, 1)', 'fcntl(4, F_DUPFD, 1)', 'write(0x4, 0x1, 0x1)'):
            for outcome in ("1", "-1 EACCES (Permission denied)"):
                with self.subTest(call=call, outcome=outcome):
                    line = f"42  {call} = {outcome}\n"
                    self.verify(self.trace.replace("42  pread64", line + "42  pread64"))

    def test_invocation_identity_and_descriptor_lifetime(self):
        for before, after in (('"pcm"', '"pcm", "--apply"'), ('42  write', '43  write'),
                              ('libm.so.6', 'libpulse.so.0'), ('O_NOFOLLOW|', ''),
                              ('fstat(4', 'fstat(3'), ('0x8, 0) = 0x8', '0x8, 0) = 0x7'),
                              ('fstat(4, {st_mode=S_IFREG|0644, st_size=8', 'fstat(4, {st_mode=S_IFREG|0644, st_size=9'),
                              ('42  close(4) = 0\n', ''), ('pread64(0x4', 'pread64(0x3'),
                              ('write(0x1', 'write(0x2'), ('exit_group(0)', 'exit_group(1)')):
            with self.subTest(before=before):
                self.verify(self.trace.replace(before, after))

    def test_output_before_snapshot_close(self):
        line = "42  write(0x1, 0x1, 0x100) = 0x100\n"
        self.verify(self.trace.replace(line, "").replace("42  close(4)", line + "42  close(4)"))


if __name__ == "__main__":
    if sys.argv[1:] == ["--isolated"]:
        if os.path.lexists("/dev/snd") or os.path.lexists("/sys/class/sound"):
            sys.exit("analysis tracing requires isolated /dev and /sys")
        with tempfile.TemporaryDirectory() as tmp:
            isolated(Path(tmp))
        sys.exit(0)
    if sys.argv[1:] == ["--trace"]:
        try:
            audit(sys.stdin.read(), ARGS, 0, 256, "path open fd read fd path close")
        except ValueError:
            sys.exit("unexpected analysis trace")
        sys.exit(0)
    unittest.main()
