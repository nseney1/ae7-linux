"""Matched whole-process costs for preparing and checking the synthetic converter."""
import argparse
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import tempfile
import time

from analysis import distinct, invalid_number
from analysis_cost import BUILD, measure
from quality_build import build
from quality_cost import compare, sha
from response import PAIRS, check


def invoke(folder, binary, args, fault=""):
    env = dict(LD_PRELOAD=str(BUILD/"analysis_io.so"), ANALYSIS_FAULT=fault) if fault else {}
    return subprocess.run([binary, *args], cwd=folder, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=30)


def observe(folder, binary, key, fi, fo, spike=False):
    args = [key, str(fi), str(fo)]
    if spike:
        args.append("spike")
    result = invoke(folder, binary, args)
    if (result.returncode or result.stderr or len(result.stdout) > 2048 or not result.stdout.endswith(b"\n")
            or result.stdout.count(b"\n") != 1 or list(folder.iterdir())):
        raise ValueError("unexpected response output")
    actual = json.loads(result.stdout, object_pairs_hook=distinct, parse_constant=invalid_number)
    check(actual, fi, fo, key, spike)
    return args, result.stdout, actual


def workload(binary, case, runs):
    fi, fo = PAIRS[case-1]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        methods = {side: observe(root, binary, method, fi, fo)
                   for side, method in (("control", "setup"), ("trial", "grid"))}
        trial = methods["trial"][2]
        if dict(trial, grid=None) != methods["control"][2]:
            raise ValueError("different filter setup")
        checks = 0
        for key, fault, status, message in (("control", "emit", -signal.SIGINT, b""),
                                            ("trial", "emit", -signal.SIGINT, b""),
                                            ("trial", "batch", 1, b"canceled by signal 2\n")):
            result = invoke(root, binary, methods[key][0], fault)
            if (result.returncode, result.stdout, result.stderr) != (status, b"", message) or list(root.iterdir()):
                raise ValueError("incorrect response cancellation")
            checks += 1
        # The common observer verifies an untouched sentinel and zero PCM work.
        (root/"source").write_bytes(b"")

        def sample(key):
            args, line, _ = methods[key]
            _, stats = measure(root, b"", binary, args, line, timeout=30)
            if {p.name for p in root.iterdir()} != {"source", "profile"}:
                raise ValueError("unexpected file")
            return stats

        return dict(compare(runs, case, sample), summary=trial, interruptions=checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--case", type=int, action="append")
    parser.add_argument("--runs", type=int, default=30)
    args = parser.parse_args()
    cases = args.case or list(range(1, len(PAIRS)+1))
    if len(cases) != len(set(cases)) or any(c < 1 or c > len(PAIRS) for c in cases):
        parser.error("expected distinct converter cases in range")
    if args.runs % 2 or not 2 <= args.runs <= 100:
        parser.error("expected an even number of runs from 2 to 100")
    if not os.geteuid() or os.path.lexists("/dev/snd"):
        parser.error("requires an ordinary account without /dev/snd")
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as run:
        binary = build(Path(tmp), "response", stderr=subprocess.PIPE)
        pins = {key: sha(path) for key, path in (("binary_sha256", binary), ("observer", BUILD/"pcm.so"),
                                                ("injector", BUILD/"analysis_io.so"))}
        _, _, negative = observe(Path(run), binary, "grid", 96000, 48000, True)
        report = dict(pins, kernel=platform.release(), machine=platform.machine(), cpus=len(os.sched_getaffinity(0)),
                      runs=args.runs, warmups=2, clock=time.get_clock_info("perf_counter").implementation,
                      load_before=os.getloadavg(), started_utc=time.strftime("%FT%TZ", time.gmtime()),
                      negative=negative, workloads=[])
        for case in cases:
            report["workloads"].append(workload(binary, case, args.runs))
        if (sha(binary) != report["binary_sha256"] or sha(BUILD/"pcm.so") != report["observer"]
                or sha(BUILD/"analysis_io.so") != report["injector"]):
            raise ValueError("changed measurement build")
        report.update(load_after=os.getloadavg(), ended_utc=time.strftime("%FT%TZ", time.gmtime()))
        print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
