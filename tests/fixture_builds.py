"""Independent linked fixture builds. Requires Linux bubblewrap, never a device."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
TRIALS = ("receiver", "period", "bound", "fresh", "guarded", "retries")


def namespace():
    """Only the system tools and the existing offline compiler installations."""
    blood = Path(os.environ.get("BLOOD_ROOT", Path.home()/".blood/toolchains/v0.0.29"))
    compiler = shutil.which("clang-19")
    if not compiler or not (blood/"blood").is_file() or not (blood/"std-store").is_dir():
        raise RuntimeError("requires Blood 0.0.29 and Clang 19")
    args = ["bwrap", "--unshare-all", "--die-with-parent", "--clearenv",
            "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
            "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
            "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
            "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
            "--ro-bind", blood/"blood", "/tools/blood",
            "--ro-bind", blood/"std-store", "/tools/std-store",
            "--setenv", "PATH", "/tools:/usr/bin:/bin", "--setenv", "HOME", "/tmp",
            "--setenv", "BLOOD_JOBS", "2", "--setenv", "BLOOD_OFFLINE", "1"]
    clang = Path(compiler).resolve()
    if not clang.is_relative_to("/usr"):
        # The local unpacked LLVM layout has the same lib/llvm-19 subtree
        # and sibling runtime library as the Ubuntu packages.
        prefix = clang.parent.parent
        library = prefix.parent/"x86_64-linux-gnu/libclang-cpp.so.19.1"
        if prefix.name != "llvm-19" or clang.name != "clang" or not library.is_file():
            raise RuntimeError("unsupported Clang 19 layout")
        args.extend(["--ro-bind", prefix, "/llvm", "--symlink", "/llvm/bin/clang", "/tools/clang-19",
                     "--ro-bind", library, "/libs/libclang-cpp.so.19.1",
                     "--setenv", "LD_LIBRARY_PATH", "/libs"])
    for item in ("src", "tests", "package.blood", "build/version.blood", "build/ae7"):
        args.extend(["--ro-bind", ROOT/item, "/project/"+item])
    return args


def worker(trial):
    """Runs exclusively inside a new private filesystem and network namespace."""
    from authority_build import bound, fresh, guarded, interruptible
    from build_receiver import build_in
    from period import candidate

    if not os.geteuid() or os.path.lexists("/dev/snd") or Path.cwd() != Path("/project"):
        raise RuntimeError("requires an isolated ordinary account")
    changes = dict(receiver={}, period={"audio": candidate}, bound={"audio": bound},
                   fresh={"audio": fresh}, guarded={"audio": guarded}, retries=interruptible)
    root = Path("/work/fixture")
    root.mkdir()
    target = Path("/work/linked")
    build_in(root, target, changes=changes[trial])
    for flag in ("--help", "--version"):
        reference = subprocess.check_output(["build/ae7", flag], env={}, timeout=5)
        if subprocess.check_output([target, flag], env={}, timeout=5) != reference:
            raise ValueError("changed fixture entry point")


def compare(trial):
    copies = []
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("first", "second independent root"):
            work = Path(tmp)/name
            work.mkdir()
            command = [*namespace(), "--bind", work, "/work", "--chdir", "/project", "--",
                       "python3", "-B", "tests/fixture_builds.py", "--worker", trial]
            subprocess.run(command, check=True, timeout=210, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            raw = (work/"linked").read_bytes()
            for marker in (b".debug_info", b".debug_line", b"snd_ae7_receiver_channels", b"snd_pcm_writei"):
                if marker not in raw:
                    raise ValueError("missing linked debug information")
            copies.append(raw)
    if any(os.fsencode(tmp) in raw for raw in copies):
        raise ValueError("temporary build name escaped")
    if copies[0] != copies[1]:
        raise ValueError("independent fixture bytes differ")
    return copies[0]


def measure(binaries, digests, runs):
    # Give the private child no writable access to any executable. It
    # receives only exact matched pairs, never a caller-supplied program.
    with tempfile.TemporaryDirectory() as tmp:
        for name, data in binaries.items():
            path = Path(tmp)/name
            path.write_bytes(data)
            path.chmod(0o500)
        before = time.monotonic_ns()
        command = [*namespace(), "--ro-bind", tmp, "/programs", "--chdir", "/project", "--",
                   "python3", "-B", "tests/fixture_cost.py", str(runs)]
        result = subprocess.run(command, timeout=600, stdin=subprocess.DEVNULL, capture_output=True)
        after = time.monotonic_ns()
        if result.returncode or result.stderr:
            raise RuntimeError("receiver observation failed")
        if any((Path(tmp)/name).read_bytes() != raw for name, raw in binaries.items()):
            raise ValueError("changed receiver build")
        line = result.stdout
        if (line.count(b"\n") != 1 or not line.endswith(b"\n")
                or any(marker in line for marker in (os.fsencode(tmp), b"/tmp/", b"/home/", b"PLAY "))):
            raise ValueError("unexpected receiver output")
        data = json.loads(line)
        if (not isinstance(data, dict) or data.get("binary_sha256") != digests or data.get("runs") != runs
                or data.get("warmups") != 2 or len(data.get("interruptions", [])) != 2
                or len(data.get("duplex", [])) != 4 or list(data.get("dry", {})) != list(TRIALS[2:])
                or not before <= data["started_ns"] <= data["ended_ns"] <= after
                or line != (json.dumps(data, allow_nan=False, separators=(",", ":"))+"\n").encode()):
            raise ValueError("inconsistent receiver report")
        rows = list(data["duplex"])
        for group in data["dry"].values():
            if len(group) != 9:
                raise ValueError("missing receiver comparison")
            rows.extend(group)
        if any(len(row["warmup"]) != 2 or len(row["observations"]) != runs for row in rows):
            raise ValueError("missing paired observations")
        data.update(namespace_setup_ns=data["started_ns"]-before, namespace_finish_ns=after-data["ended_ns"])
        return data


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--worker", choices=TRIALS, help=argparse.SUPPRESS)
    action.add_argument("--case", choices=TRIALS)
    action.add_argument("--runs", type=int, help="measure synthetic transfers on the matching pairs")
    args = parser.parse_args()
    if args.runs is not None and (not 2 <= args.runs <= 100 or args.runs % 2):
        parser.error("expected an even number of runs from 2 to 100")
    if not os.geteuid():
        parser.error("requires an ordinary account")
    if args.worker:
        worker(args.worker)
        return
    cases = [args.case] if args.case else TRIALS
    start = time.monotonic_ns()
    binaries = {trial: compare(trial) for trial in cases}
    build_ns = time.monotonic_ns() - start
    digests = {trial: hashlib.sha256(data).hexdigest() for trial, data in binaries.items()}
    if len(set(digests.values())) != len(cases):
        raise ValueError("indistinguishable linked builds")
    if args.runs is None:
        print(json.dumps(digests))
    else:
        report = measure(binaries, digests, args.runs)
        report["build_ns"] = build_ns
        print(json.dumps(report, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except subprocess.TimeoutExpired:
        sys.exit("isolated receiver build timed out")
    except (OSError, subprocess.CalledProcessError):
        sys.exit("isolated receiver build failed")
    except (RuntimeError, ValueError, KeyError, TypeError):
        sys.exit("isolated receiver verification failed")
