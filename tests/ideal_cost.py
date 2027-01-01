"""Measure the non-shipping ideal peak model against its PCM validation control."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import struct
import subprocess
import sys
import tempfile
import time

from analysis_cost import BUILD, measure
from band_cost import CASES, inputs
from ideal import BITS, check_row, harmonic
from quality_build import ROOT, build
from quality_cost import compare, sha


WORK = {**CASES, "mirror": (96000, "S32_LE", 960000)}


def workload(case):
    if case != "mirror":
        return inputs(case)
    rate, fmt, n = WORK[case]
    half = [1-2*(j % 2) for j in range(n//2)]
    right = half[::-1]+half
    left = [-(2**31-1)*x for x in right]
    pack = struct.Struct("<ii").pack
    raw = b"".join(pack(x, y) for x, y in zip(left, right, strict=True))
    return (raw, ["analyze", "pcm", "source", str(rate), fmt, str(n)], (left, right),
            f"{n} {2**31-1}\n".encode())


def paired(root, bins, case, runs):
    raw, args, words, validated = workload(case)
    rate, fmt, n = WORK[case]
    source = root / "source"
    source.write_bytes(raw)
    checks = 0
    for binary in bins.values():
        for fault, code in (("interrupt", 1), ("emit", -signal.SIGINT)):
            env = dict(LD_PRELOAD=str(BUILD / "analysis_io.so"), ANALYSIS_FAULT=fault)
            r = subprocess.run([binary, *args], cwd=root, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=90)
            if r.returncode != code or r.stdout or source.read_bytes() != raw:
                raise ValueError("incorrect interruption")
            checks += 1
    expected = {"control": validated, "trial": None}

    def sample(name):
        line, metrics = measure(root, raw, bins[name], args, expected[name], timeout=90)
        if expected[name] is None:
            summary = json.loads(line)
            if (summary["method"] != "ideal-sinc-v1" or summary["qualified"] is not False
                    or summary["grid"] != 64 or len(line) > 4096
                    or (summary["rate_hz"], summary["format"], summary["frames"]) != (rate, fmt, n)):
                raise ValueError("incorrect ideal method")
            for row, x, slot in zip(summary["channels"], words, ("FL", "FR"), strict=True):
                check_row(row, x, BITS[fmt], slot)
                if case == "mirror":
                    lo, hi = harmonic(n//2)
                    m = row["sample_peak"]
                    if row["index"] != 32*(n-1) or not row["lower"] <= m*lo <= m*hi <= row["upper"]:
                        raise ValueError("missed reinforcing peak")
            expected[name] = line
        return metrics

    result = compare(runs, case, sample)
    result.update(rate=rate, format=fmt, frames=n, source_sha256=hashlib.sha256(raw).hexdigest(),
                  summary=json.loads(expected["trial"]), fault_checks=checks)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--case", choices=WORK, action="append")
    options = parser.parse_args()
    cases = options.case or list(WORK)
    if not 2 <= options.runs <= 100 or options.runs % 2 or len(cases) != len(set(cases)):
        parser.error("expected unique cases and even runs from 2 to 100")
    if os.path.lexists("/dev/snd") or not os.geteuid():
        parser.error("requires an ordinary account without /dev/snd")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bins = {}
        for name, module in (("control", "analysis_control"), ("trial", "ideal")):
            folder = root / name
            folder.mkdir()
            bins[name] = build(folder, module)
        raw = subprocess.check_output([bins["trial"], "--coefficients"], env={}, timeout=10)
        checked = subprocess.check_output([sys.executable, "-B", ROOT / "tests/ideal_bounds.py"],
                                          input=raw, cwd=root, timeout=12)
        report = dict(started_utc=time.strftime("%FT%TZ", time.gmtime()), runs=options.runs, warmups=2,
                      kernel=platform.release(), machine=platform.machine(), cpus=len(os.sched_getaffinity(0)),
                      load_before=os.getloadavg(), clock=time.get_clock_info("perf_counter").implementation,
                      flags="generic clang-19 offline", fixture_sha256=sha(BUILD / "pcm.so"),
                      faults_sha256=sha(BUILD / "analysis_io.so"), bounds=json.loads(checked),
                      coefficients_sha256=hashlib.sha256(raw).hexdigest(),
                      sha256={k: sha(v) for k, v in bins.items()},
                      comparison="validation against serial ideal reconstruction",
                      limits="Whole processes on a shared host. Generated data only. No deadlines or live claims.")
        report["workloads"] = [paired(root, bins, case, options.runs) for case in cases]
        report.update(load_after=os.getloadavg(), ended_utc=time.strftime("%FT%TZ", time.gmtime()))
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
