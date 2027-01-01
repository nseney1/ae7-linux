"""Compare validation, direct and radix-2 integrals on generated signed PCM."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import struct
import subprocess
import tempfile
import time

from analysis_cost import BUILD, measure
from file_spectrum import check
from quality_build import build
from quality_cost import compare, sha


# Whole-process minimum, matched 49,159-frame files with seven extra
# samples, then the full ten seconds with a half-length hop.
WORK = {"one": (16, 16, 16),
        **{f"k{k}": (49159, k, k) for k in (1 << i for i in range(4, 13))},
        "long": (960000, 128, 64)}


def paired(root, bins, methods, case, runs):
    n, size, hop = WORK[case]
    rate, fmt = 96000, "S32_LE"
    lo, hi = 237, 38003
    pack = struct.Struct("<ii").pack
    period = b"".join(pack(i-1, -2**31 if i == (size//2) % hop else 0) for i in range(hop))
    raw = (period*((n+hop-1)//hop))[:8*n]
    source = root / "source"
    source.write_bytes(raw)
    base = ["analyze", "pcm", "source", str(rate), fmt, str(n)]
    band = ["band", "FR", str(lo), str(hi), str(size), str(size), str(hop)]
    args, expected = {}, {}
    checks = 0
    # Each complete weighted segment contains one unit impulse at its
    # center. Any other impulse in the unweighted segment is at weight 0.
    # Every cell has the same power per Hz including the half cells.
    power = 8/(3*size)
    ref = power, power, power*(hi-lo)*2/rate
    errors = []
    for name, binary in bins.items():
        method = methods[name]
        validation = method == "validation"
        args[name] = base if validation else base+band+[method]
        expected[name] = f"{n} {2**31}\n".encode() if validation else None
        for fault, code in (("interrupt", 1), ("emit", -signal.SIGINT)):
            env = dict(LD_PRELOAD=str(BUILD/"analysis_io.so"), ANALYSIS_FAULT=fault)
            r = subprocess.run([binary, *args[name]], cwd=root, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=45)
            if r.returncode != code or r.stdout or source.read_bytes() != raw:
                raise ValueError("incorrect interruption")
            checks += 1

    def sample(name):
        line, metrics = measure(root, raw, bins[name], args[name], expected[name], timeout=45)
        if expected[name] is None:
            if len(line) > 4096 or line.count(b"\n") != 1:
                raise ValueError("invalid output")
            errors.append(check(json.loads(line), rate, fmt, n, "FR", (lo, hi), size, size, hop,
                                methods[name], ref))
            expected[name] = line
        return metrics

    result = compare(runs, case, sample)
    result.update(rate=rate, format=fmt, frames=n, source_sha256=hashlib.sha256(raw).hexdigest(),
                  summary=json.loads(expected["trial"]), fault_checks=checks, relative_error=max(errors))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--case", choices=WORK, action="append")
    parser.add_argument("--radix2", action="store_true", help="compare radix-2 with direct")
    options = parser.parse_args()
    cases = options.case or list(WORK)
    if not 2 <= options.runs <= 100 or options.runs % 2 or len(cases) != len(set(cases)):
        parser.error("expected unique cases and even runs from 2 to 100")
    if os.path.lexists("/dev/snd") or not os.geteuid():
        parser.error("requires an ordinary account without /dev/snd")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        trial = root / "trial"
        trial.mkdir()
        binary = build(trial, "file_spectrum")
        if options.radix2:
            methods = dict(control="direct", trial="radix2")
            bins = dict(control=binary, trial=binary)
        else:
            control = root / "control"
            control.mkdir()
            methods = dict(control="validation", trial="direct")
            bins = dict(control=build(control, "analysis_control"), trial=binary)
        report = dict(started_utc=time.strftime("%FT%TZ", time.gmtime()), runs=options.runs, warmups=2,
                      kernel=platform.release(), machine=platform.machine(), cpus=len(os.sched_getaffinity(0)),
                      load_before=os.getloadavg(), clock=time.get_clock_info("perf_counter").implementation,
                      flags="generic clang-19 offline", fixture_sha256=sha(BUILD/"pcm.so"),
                      faults_sha256=sha(BUILD/"analysis_io.so"), methods=list(methods.values()),
                      sha256={k: sha(v) for k, v in bins.items()},
                      limits="Whole processes on a shared host. Generated data only. No deadline or live claim.")
        report["workloads"] = [paired(root, bins, methods, case, options.runs) for case in cases]
        report.update(load_after=os.getloadavg(), ended_utc=time.strftime("%FT%TZ", time.gmtime()))
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
