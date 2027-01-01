"""Profile the real analyzer and its validation control on the generated stereo grid."""
import argparse
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time

from analysis import Analysis, distinct, invalid_number, reference
from analysis_cost import BUILD, invoke_timed, measure
from quality_build import build
from quality_cost import compare, sha
from quality_matrix import CASES, sequence


SITES = {
    "args": ("std.os.args",),
    "signal": ("ae7:ae7.cancellation", "ae7:ae7.end_cancel"),
    "snapshot": ("ae7:ae7.program_file",),
    "buffers": ("std.vec_grow_u8_raw",),
    "energy": ("ae7:ae7.stereo_energy", "ae7:ae7.accumulate"),
    "output": ("ae7:ae7.analyze", "ae7:ae7.summarize", "ae7:ae7.validated", "std.json.encode"),
    "other": (),
}


def require(condition, failure):
    if not condition:
        raise ValueError(failure)


def count(number):
    require(type(number) is int and 0 <= number < 2**64, "invalid counter")
    return number


def profile(root, binary, args, *, allocations=False):
    flags = ["--alloc", "--heap-live"] if allocations else []
    process = subprocess.run(["blood", "profile", "--bin", binary, "--runs", "1", "--warmup", "0",
                              *flags, "--json", "--", *args], cwd=root, stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=30,
                             env=dict(os.environ, BLOOD_CPU="generic", BLOOD_OFFLINE="1", BLOOD_CC="clang-19"))
    require(process.returncode == 0 and not process.stderr and len(process.stdout) <= 1024*1024, "profiler failed")
    data = json.loads(process.stdout, object_pairs_hook=distinct, parse_constant=invalid_number)
    require(data["schema"] == "blood.profile.v1" and data["ok"] is True
            and data["failure"] is None and count(data["exit_code"]) == 0, "invalid profile")
    summary = data["summary"]
    target = data["target"]
    require(target["entry"] == str(binary) and target["build_mode"] == "bin"
            and count(summary["binary_bytes"]) == Path(binary).stat().st_size, "unexpected target")
    check = count(target["checksum"])
    run, = summary["run_results"]
    require(count(summary["runs"]) == 1 and count(summary["warmup"]) == 0
            and run["signal"] is None and count(run["exit_code"]) == 0 and count(run["checksum"]) == check,
            "unexpected profile run")
    if not allocations:
        return check
    heap, live = data["alloc"], data["heap_live"]
    for report in (heap, live):
        require((report["incomplete"] is None or report["incomplete"] is False)
                and all(report[k] is None or count(report[k]) == 0 for k in ("overflow_count", "overflow_bytes")),
                "incomplete profile")
    require(count(live["dropped"]) == 0, "dropped allocations")
    result = {k: count(heap[k]) for k in ("heap_allocs", "heap_bytes", "buffer_copies")}
    require(all(count(summary[k]) == v for k, v in result.items()), "contradictory profile")
    result.update({k: count(live[k]) for k in ("peak_bytes", "live_count", "live_bytes")})
    require(result["live_bytes"] <= result["peak_bytes"] <= result["heap_bytes"] and
            result["live_count"] <= result["heap_allocs"], "inconsistent live heap")
    # Emit only fixed categories and counts. Never forward profiler diagnostics,
    # file names, arbitrary function names or output checksums.
    totals = {key: dict(count=0, bytes=0) for key in SITES}
    for site in heap["runtime_sites"]:
        group = next((k for k, names in SITES.items() if site["fn_name"] in names), "other")
        for key in ("count", "bytes"):
            totals[group][key] += count(site[key])
    for key, total in (("count", "heap_allocs"), ("bytes", "heap_bytes")):
        require(sum(row[key] for row in totals.values()) == result[total], "inconsistent allocation sites")
    return check, dict(result, sites=totals)


def workload(index, programs, runs, cat):
    pattern, rate, fmt = CASES[index-1]
    block, repeats, tail = sequence(pattern, rate, fmt)
    pack = struct.Struct("<hh" if fmt == "S16_LE" else "<ii").pack
    raw = b"".join(pack(*p) for p in block)*repeats + b"".join(pack(*p) for p in tail)
    _, summary = reference(raw, rate, fmt)
    frames = summary["frames"]
    args = ["analyze", "pcm", "source", str(rate), fmt, str(frames)]
    peak = max(c["peak_abs"] for c in summary["channels"]) * (256 if fmt == "S24_IN32_LE" else 1)
    answers, heap = {}, {}
    faults = 0
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/"source").write_bytes(raw)
        for key, binary in programs.items():
            result = subprocess.run([binary, *args], cwd=root, stdin=subprocess.DEVNULL, env={},
                                    capture_output=True, timeout=10)
            line = result.stdout
            require(not result.returncode and not result.stderr and len(line) <= 4096 and
                    line.count(b"\n") == 1 and line.endswith(b"\n"), "unexpected output")
            if key == "validate":
                require(line == f"{frames} {peak}\n".encode(), "incorrect validation summary")
            else:
                actual = json.loads(line, object_pairs_hook=distinct, parse_float=Decimal, parse_constant=invalid_number)
                Analysis().compare(actual, summary)
            answers[key] = line
            for fault, code, message in (("interrupt", 1, b"ae7: canceled by signal 2\n"),
                                         ("emit", -signal.SIGINT, b"")):
                env = dict(LD_PRELOAD=str(BUILD/"analysis_io.so"), ANALYSIS_FAULT=fault)
                stopped = subprocess.run([binary, *args], cwd=root, stdin=subprocess.DEVNULL,
                                         capture_output=True, timeout=10, env=env)
                require((stopped.returncode, stopped.stdout, stopped.stderr) == (code, b"", message)
                        and (root/"source").read_bytes() == raw, "unexpected interruption")
                faults += 1
            (root/"answer").write_bytes(line)
            check, heap[key] = profile(root, binary, args, allocations=True)
            require(check == profile(root, cat, ["answer"]) != profile(root, cat, ["answer", "answer"]),
                    "changed profile output")
            require((root/"answer").read_bytes() == line and (root/"source").read_bytes() == raw and
                    {p.name for p in root.iterdir()} == {"answer", "source"}, "profile side effect")

        def intact():
            return ((root/"answer").read_bytes() == answers["analyze"]
                    and {p.name for p in root.iterdir()} == {"answer", "source", "profile"})

        def measured(key):
            _, stats = measure(root, raw, programs[key], args, answers[key], timeout=10)
            require(intact(), "unexpected measurement files")
            return stats

        def observer(side):
            if side == "trial":
                stats = measured("analyze")
                stats["observed_kib"] = stats.pop("peak_kib")
                return stats
            (root/"profile").write_bytes(b"")
            result, stats = invoke_timed(root, programs["analyze"], args, {}, 10)
            require((result.returncode, result.stdout, result.stderr) == (0, answers["analyze"], b"")
                    and (root/"source").read_bytes() == raw and (root/"profile").read_bytes() == b""
                    and intact(), "plain result changed")
            return stats

        timing = compare(runs, index, lambda side: measured("validate" if side == "control" else "analyze"))
        overhead = compare(runs, index, observer)
    return dict(case=index, pattern=pattern, frames=frames, rate=rate, format=fmt, source_bytes=len(raw),
                source_sha256=hashlib.sha256(raw).hexdigest(), fault_checks=faults, heap=heap,
                timing=timing, observer=overhead)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--case", type=int, action="append")
    parser.add_argument("--runs", type=int, default=30)
    args = parser.parse_args()
    cases = args.case or list(range(1, len(CASES)+1))
    if len(set(cases)) != len(cases) or any(i < 1 or i > len(CASES) for i in cases):
        parser.error("expected distinct grid cases in range")
    if args.runs % 2 or not 2 <= args.runs <= 100:
        parser.error("expected an even number of runs from 2 to 100")
    if not os.geteuid() or os.path.lexists("/dev/snd"):
        parser.error("requires an ordinary account without /dev/snd")
    cat = shutil.which("cat")
    if not cat:
        parser.error("missing replay utility")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            programs = dict(validate=build(Path(tmp), "analysis_control", stderr=subprocess.PIPE), analyze=BUILD/"ae7")
            artifacts = dict(programs, observer=BUILD/"pcm.so", fault=BUILD/"analysis_io.so")
            hashes = {k: sha(p) for k, p in artifacts.items()}
            report = dict(sha256=hashes, kernel=platform.release(), machine=platform.machine(),
                          cpus=len(os.sched_getaffinity(0)), clock=time.get_clock_info("perf_counter").implementation,
                          load_before=os.getloadavg(), started_utc=time.strftime("%FT%TZ", time.gmtime()),
                          runs=args.runs, warmups=2, workloads=[])
        except (OSError, ValueError, subprocess.SubprocessError):
            print("cannot prepare allocation comparison", file=sys.stderr)
            return 2
        for index in cases:
            try:
                report["workloads"].append(workload(index, programs, args.runs, cat))
                require(all(sha(p) == hashes[k] for k, p in artifacts.items()), "changed artifacts")
            except (OSError, ValueError, AssertionError, KeyError, TypeError, subprocess.SubprocessError):
                print(f"allocation comparison failed for case {index}", file=sys.stderr)
                return 1
        report.update(load_after=os.getloadavg(), ended_utc=time.strftime("%FT%TZ", time.gmtime()))
    print(json.dumps(report, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
