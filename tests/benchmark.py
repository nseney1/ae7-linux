"""Matched subprocess costs on the fake AE-7. No sound hardware or timing gate."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import pty
import resource
import statistics
import struct
import subprocess
import time

from cli import BUILD, Fixture

REVIEWED = "da62ed0008227a875ef2d93bd3c27a2d90441a85723268a0349ce7f13f976b79"
CASES = (("status",), ("route", "headphones"), ("pcm", "test", "stereo", "--apply"),
         ("pcm", "test", "5.1", "--apply"), ("pcm", "test", "duplex", "--apply"))


def check_fixture(exe, env, log):
    log.write_bytes(b"")
    result = subprocess.run([exe, "status"], env=env, capture_output=True, timeout=3, check=True)
    if result.stderr or log.read_text().splitlines() != ["ro 9"]:
        raise RuntimeError(f"refuse to test without isolated loader {result.stderr!r}")


def sample(exe, args, env, fixture, *, details=False):
    fixture.log.write_bytes(b"")
    pcm = Path(env["AE7_PCM_LOG"])
    pcm.write_bytes(b"")
    profile = Path(env["AE7_PROFILE"])
    profile.write_bytes(b"")
    master, slave = pty.openpty()
    try:
        if "--apply" in args:
            os.write(master, b"APPLY\n")
        previous = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.perf_counter_ns()
        result = subprocess.run([exe, *args], stdin=slave, env=env, capture_output=True,
                                timeout=5, check=True)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        current = resource.getrusage(resource.RUSAGE_CHILDREN)
    finally:
        os.close(master)
        os.close(slave)
    operations = pcm.read_text().splitlines()
    control = fixture.log.read_text().splitlines()
    if "--restore" in args:
        auto = "HP/Speaker Auto Detect Playback Switch"
        if control[:-1] != ["ro 9", "rw 9", "write Output Select=1", f"write {auto}=0",
                            f"write {auto}=1", "write Output Select=0"] or operations:
            raise RuntimeError(f"unexpected simulated restoration {control}")
    elif any(line.startswith("write ") for line in control):
        raise RuntimeError("unexpected mixer write")
    if not result.stdout or result.stderr:
        raise RuntimeError(f"unexpected CLI result {result.stderr!r}")
    cpu = "AE7_CPU_QUANTUM" in env
    if cpu:
        if not control or not control[-1].startswith("info_queries "):
            raise RuntimeError("missing driver query count")
        queries = int(control.pop().split()[1])
        observed = feedback(args, result.stdout, operations, fixture, env["AE7_CPU_QUANTUM"]), control
    elif "--apply" in args:
        if "write" not in operations or not any(op.startswith("drain frames=") for op in operations):
            raise RuntimeError("expected complete playback")
        if ("duplex" in args) != ("drop capture frames=48000" in operations):
            raise RuntimeError("unexpected capture")
    elif operations:
        raise RuntimeError("unexpected PCM access")
    values = profile.read_text().split()
    if len(values) != (8 if cpu else 7):
        raise RuntimeError("missing PCM fixture CPU or VmHWM measurements")
    high, before_io, loop, fixture_cpu, calls, polls, wakes = map(int, values[:7])
    if high <= 0 or (args[0] == "pcm" and "--apply" in args and (not calls or not before_io or loop < fixture_cpu)):
        raise RuntimeError("incomplete PCM fixture profile")
    cpu_ms = (current.ru_utime + current.ru_stime - previous.ru_utime - previous.ru_stime) * 1000
    switches = current.ru_nvcsw + current.ru_nivcsw - previous.ru_nvcsw - previous.ru_nivcsw
    if cpu:
        fields = dict(cpu_ms=cpu_ms, wall_ms=elapsed, peak_kib=high, switches=switches,
                      user_ms=(current.ru_utime - previous.ru_utime) * 1000,
                      system_ms=(current.ru_stime - previous.ru_stime) * 1000,
                      prep_ms=before_io / 1e6, io_ms=loop / 1e6, post_ms=int(values[7]) / 1e6,
                      sample_calls=calls, polls=polls, ready=wakes, info_queries=queries)
        if details:
            fields.update(minor_faults=current.ru_minflt - previous.ru_minflt,
                          major_faults=current.ru_majflt - previous.ru_majflt,
                          voluntary=current.ru_nvcsw - previous.ru_nvcsw,
                          involuntary=current.ru_nivcsw - previous.ru_nivcsw)
        return observed, fields
    return (elapsed, cpu_ms, high, switches, before_io / 1e6, loop / 1e6,
            fixture_cpu / 1e6, (loop - fixture_cpu) / 1e6, calls, polls, wakes)


# The CPU audit measures the full subprocess with thread clocks only at
# phase boundaries. Preserve the original instrumented benchmark separately.
CPU_CASES = ("status", "levels", "route", "restore", "stereo", "5.1", "duplex", "meter", "record", "meter16", "record16",
             "preview24", "program16", "program24", "program32", "marker", "scaled", "sparse")


def workload(name, fixture):
    source = fixture.root / "test.raw"
    take = fixture.root / "take.raw"
    if name in ("status", "levels", "route"):
        return {"status": ["status"], "levels": ["status", "--levels"],
                "route": ["route", "headphones"]}[name], "", ("none",)
    if name == "restore":
        return ["route", "headphones", "--restore", "--apply"], "", ("none",)
    if name in ("marker", "scaled", "sparse"):
        channel, case = {"marker": ("left", "marker"), "scaled": ("right", "marker-scaled"),
                         "sparse": ("left", "marker-sparse-328")}[name]
        return ["pcm", "measure", "line", channel, "12", "idle", "--apply"], case, ("marker",)
    if name in ("meter", "record", "meter16", "record16"):
        operation = name.removesuffix("16")
        narrow = name.endswith("16")
        args = ["pcm", operation, "mic", *([str(take)] if operation == "record" else []),
                "96000", "S16_LE" if narrow else "S32_LE", "960000"]
        case = "rec-pattern" if narrow else ("rec-wire" if operation == "record" else "")
    elif name in ("preview24", "program16", "program24", "program32"):
        bits = int(name[-2:])
        low = -(1 << (bits - 1))
        fmt = {16: "S16_LE", 24: "S24_IN32_LE", 32: "S32_LE"}[bits]
        source.write_bytes(struct.pack("<4h" if bits == 16 else "<4i", low, -low - 1, -1, 0) * 480000)
        args = ["pcm", "play", str(source), "96000", fmt, "960000"]
        if name == "preview24":
            return args, "program", ("none",)
        case = "program"
    else:
        args, case = ["pcm", "test", name], "six" if name == "5.1" else ""
    return [*args, "--apply"], case, ("short", "period")


def feedback(args, output, operations, fixture, quantum):
    recording = None
    if "--apply" in args and args[0] == "pcm":
        if args[1] in ("record", "meter"):
            needed = ["start capture", "read", "drop capture frames=960000", "close capture"]
            narrow = "S16_LE" in args
            if narrow and b"full-scale samples=576000,192000 zero samples=192000,576000" not in output:
                raise RuntimeError("unexpected narrow meter counts")
            if args[1] == "record":
                take = fixture.root / "take.raw"
                if take.stat().st_size != 960000 * (4 if narrow else 8) or take.stat().st_mode & 0o077:
                    raise RuntimeError("unexpected synthetic recording size or mode")
                recording = hashlib.sha256(take.read_bytes()).digest()
                if narrow:
                    cycle = struct.pack("<10h", -32768, 0, 32767, 32767, -32768, 0, 0, 1, -1, 0)
                    if recording != hashlib.sha256(cycle * 192000).digest():
                        raise RuntimeError("unexpected narrow capture bytes")
                take.unlink()
        elif args[1] == "play":
            needed = ["write", "program frames=960000", "close playback"]
        elif args[1] == "measure":
            needed = ["start capture", "read", "write", "marker frames=48000",
                      "drop capture frames=48000", "close capture", "close playback"]
            lags = b"raw frames=4800,4800,4800" if "right" in args else b"raw frames=96,96,96"
            if lags not in output or b"XRUNs=0" not in output:
                raise RuntimeError("unexpected marker result")
        else:
            channels = 6 if "5.1" in args else 2
            needed = ["write", f"drain frames={24000 * channels} peak=32 channels={channels}", "close playback"]
            if "duplex" in args:
                needed += ["start capture", "read", "drop capture frames=48000", "close capture"]
        if any(operations.count(line) != 1 for line in needed):
            raise RuntimeError("incomplete simulated transfer")
        if "duplex" in args:
            # A 512-frame playback block ends with a short tail in the
            # 37-frame case, so capture finishes first. Whole periods tie
            # and playback gets the first opportunity in the final turn.
            done = ["drop capture frames=48000", "drain frames=48000 peak=32 channels=2"]
            order = done if quantum == "short" else done[::-1]
            if operations[-4:] != [*order, "close capture", "close playback"]:
                raise RuntimeError("unexpected duplex completion order")
            operations = [*operations[:-4], *done, *operations[-2:]]
    elif operations:
        raise RuntimeError("unexpected PCM access")
    return output, operations, recording


def check_accepted(executables, args, env, fixture):
    # Verify every accepted sample in separate runs. Writing the fixture
    # file must stay out of the measured subprocess.
    accepted = fixture.root / "accepted.raw"
    bits = {"S16_LE": 16, "S24_IN32_LE": 24, "S32_LE": 32}[args[4]]
    low = -(1 << (bits - 1))
    scale = 256 if bits == 24 else 1
    pattern = struct.pack("<4h" if bits == 16 else "<4i", low * scale, (-low - 1) * scale, -scale, 0)
    expected = hashlib.sha256(pattern * 480000).digest()
    for _, binary in executables:
        sample(binary, args, dict(env, AE7_BYTES=str(accepted)), fixture)
        if hashlib.sha256(accepted.read_bytes()).digest() != expected:
            raise RuntimeError("accepted PCM samples disagree with the source")
        accepted.unlink()
    return expected.hex()


def cpu_work(name, executables, hashes, repeats, fixture, base_env, observations):
    args, scenario, modes = workload(name, fixture)
    expected = None
    for quantum in modes:
        env = dict(base_env, AE7_CASE=scenario, AE7_CPU_QUANTUM=quantum,
                   AE7_EXPANDED="0" if args[0] == "status" else "1")
        row = {"case": name, "quantum": quantum, "runs": repeats}
        if args[1:2] == ["play"] and "--apply" in args:
            row["accepted_sha256"] = check_accepted(executables, args, env, fixture)
        stats = {key: [] for key, _ in executables}
        if observations:
            row.update(warmup=[], observations=[])
        for index in range(repeats + 2):
            order = executables[::1 if index % 2 == 0 else -1]
            if observations:
                pair = {"order": [name for name, _ in order]}
                row["warmup" if index < 2 else "observations"].append(pair)
            for key, binary in order:
                result, metrics = sample(binary, args, env, fixture, details=observations)
                if observations:
                    pair[key] = metrics
                if expected is None:
                    expected = result
                if result != expected:
                    raise RuntimeError(f"observable result changed in {name} {quantum}")
                if index >= 2:
                    stats[key].append(metrics)
        for key, values in stats.items():
            row[key] = {k: round(statistics.median(r[k] for r in values), 4) for k in values[0]}
            row[key]["binary"] = hashes[key]
            wall = sorted(r["wall_ms"] for r in values)
            row[key]["wall_p95_ms"] = round(wall[math.ceil(len(wall) * .95) - 1], 4)
        if "before" in stats:
            delta = [b["cpu_ms"] - a["cpu_ms"]
                     for a, b in zip(stats["before"], stats["current"], strict=True)]
            row["matched_pairs"] = len(delta)
            row["paired_cpu_delta_ms"] = round(statistics.median(delta), 4)
            row["lower_cpu_pairs"] = sum(d < 0 for d in delta)
        yield row


def run(executables, cpu_cases=(), repeats=30, observations=False):
    if os.path.lexists("/dev/snd"):
        raise SystemExit("benchmark requires an environment without /dev/snd")
    fixture = Fixture()
    fixture.setUp()
    try:
        fixture.card(9)
        env = dict(LD_PRELOAD=f"{BUILD}/pcm.so:{BUILD}/sound.so", AE7_ROOT=str(fixture.root),
                   AE7_LOG=str(fixture.log), AE7_PCM_LOG=str(fixture.root / "streams"), AE7_CASE="",
                   AE7_PROFILE=str(fixture.root / "cost"), ALSA_CONFIG_PATH="/no/system/config")
        hashes = {}
        for name, exe in executables:
            digest = hashlib.sha256(exe.read_bytes()).hexdigest()
            if name == "base" and digest != REVIEWED:
                raise SystemExit("reviewed binary hash mismatch")
            hashes[name] = digest
            if not cpu_cases:
                print(name, digest, flush=True)
            check_fixture(exe, env, fixture.log)
        if cpu_cases:
            rows = [row for name in cpu_cases
                    for row in cpu_work(name, executables, hashes, repeats, fixture, env, observations)]
            print(json.dumps(rows, sort_keys=True))
            return
        print("case build first_ms median_ms p95_ms cpu_ms hwm_KiB switches prep_ms "
              "io_ms fixture_sample_ms other_io_ms calls polls ready", flush=True)
        for case in CASES:
            env["AE7_CASE"] = "six" if "5.1" in case else ""
            env["AE7_EXPANDED"] = "0" if case[0] == "status" else "1"
            stats = {key: [] for key, _ in executables}
            for index in range(33):
                for key, binary in executables[::1 if index % 2 == 0 else -1]:
                    stats[key].append(sample(binary, case, env, fixture))
            for key, runs in stats.items():
                columns = list(zip(*runs[3:], strict=True))
                p95 = sorted(columns[0])[math.ceil(len(columns[0]) * .95) - 1]
                medians = list(map(statistics.median, columns))
                metrics = (runs[0][0], medians[0], p95, *medians[1:])
                print(case[-2] if "--apply" in case else case[0], key,
                      " ".join(f"{value:.3f}" for value in metrics), flush=True)
    finally:
        fixture.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, help="reviewed da62ed00 executable")
    parser.add_argument("--cpu", action="store_true", help="compare full-process CPU without per-call clocks")
    parser.add_argument("--case", choices=CPU_CASES, action="append", help="CPU workload, repeatable")
    parser.add_argument("--runs", type=int, help="even CPU repetitions per binary after two warmups (default 30)")
    parser.add_argument("--compare", type=Path, help="trusted earlier build with the same CLI behavior")
    parser.add_argument("--sha256", help="expected digest of the earlier build")
    parser.add_argument("--observations", action="store_true", help="include CPU samples and warmups")
    options = parser.parse_args()
    if options.observations and not options.cpu:
        parser.error("--observations requires --cpu")
    if not options.cpu and any(opt is not None for opt in
                               (options.case, options.runs, options.compare, options.sha256)):
        parser.error("--case, --runs, --compare and --sha256 require --cpu")
    if options.cpu and options.baseline:
        parser.error("--baseline is for the original instrumented benchmark")
    if (options.compare is None) != (options.sha256 is None):
        parser.error("supply --compare and --sha256 together")
    if options.runs is not None and (options.runs % 2 or not 4 <= options.runs <= 100):
        parser.error("expected an even number of runs from 4 to 100")
    builds = [("base", options.baseline.resolve())] if options.baseline else []
    if options.compare:
        if not options.compare.is_file():
            parser.error("missing comparison binary")
        if hashlib.sha256(options.compare.read_bytes()).hexdigest() != options.sha256:
            parser.error("comparison binary hash mismatch")
        builds.append(("before", options.compare.resolve()))
    cases = (options.case or CPU_CASES) if options.cpu else ()
    run([*builds, ("current", BUILD / "ae7")], cases, options.runs or 30, options.observations)
