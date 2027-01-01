"""Full convolution cost on two generated channels, including tail verification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
from random import Random
import signal
import subprocess
import tempfile
import time

from analysis_cost import BUILD, measure
from convolution import check, coefficients, fixtures, scatter, summaries
from quality_build import build
from quality_cost import compare, sha


WORK = {"one": (44100, 1, 5, 8),
        **{f"m{m}": (48000, 24579, m, max(8, m-1)) for m in (5, 17, 33, 65, 129, 257, 513, 1025, 2049)},
        "long": (96000, 960000, 65, 64)}


def generated(n, m):
    # Scatter one period and the last partial period independently.
    # Superpose shifted integer responses without rounding or cropping.
    rng = Random(8271)
    taps = coefficients(m)
    pair, truth = [], []
    for side in range(2):
        period = [rng.randrange(-32768, 32768) for _ in range(257)]
        period[0] = 32767 if side else -32768
        copies, rest = divmod(n, len(period))
        pair.append(period*copies + period[:rest])
        y = [0]*(n+m-1)
        response = scatter(period, taps)
        for i in range(copies):
            offset = i*len(period)
            for j, v in enumerate(response):
                y[offset+j] += v
        if rest:
            for j, v in enumerate(scatter(period[:rest], taps)):
                y[n-rest+j] += v
        truth.append(y)
    return fixtures(pair, truth), summaries(pair, truth, m)


def paired(root, binary, methods, case, runs):
    rate, n, m, block = WORK[case]
    data, reference = generated(n, m)
    for name, raw in data.items():
        (root/name).write_bytes(raw)
    args = {}
    checks = 0
    expected = {}
    for name, method in methods.items():
        args[name] = [method, *map(str, (rate, n, m, block))]
        for fault, code in (("interrupt", 1), ("emit", -signal.SIGINT)):
            env = dict(LD_PRELOAD=str(BUILD/"analysis_io.so"), ANALYSIS_FAULT=fault)
            r = subprocess.run([binary, *args[name]], cwd=root, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=60)
            if r.returncode != code or r.stdout:
                raise ValueError("incorrect interruption")
            checks += 1

    def sample(name):
        line, metrics = measure(root, data["source"], binary, args[name], expected.get(name), timeout=60)
        if any((root/k).read_bytes() != v for k, v in data.items() if k != "source"):
            raise ValueError("reference changed")
        if name not in expected:
            check(line, methods[name], rate, n, m, block, reference)
            expected[name] = line
        return metrics

    result = compare(runs, case, sample)
    result.update(rate=rate, frames=n, taps=m, block=block, fault_checks=checks,
                  inputs={k: hashlib.sha256(v).hexdigest() for k, v in data.items()},
                  summary=json.loads(expected["trial"]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--ola", action="store_true", help="compare overlap-add against direct")
    parser.add_argument("--case", choices=WORK, action="append")
    options = parser.parse_args()
    cases = options.case or list(WORK)
    if not 2 <= options.runs <= 100 or options.runs % 2 or len(cases) != len(set(cases)):
        parser.error("expected unique cases and even runs from 2 to 100")
    if os.path.lexists("/dev/snd") or not os.geteuid():
        parser.error("requires an ordinary account without /dev/snd")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        binary = build(root, "convolution")
        methods = (dict(control="direct", trial="ola") if options.ola
                   else dict(control="validate", trial="direct"))
        report = dict(started_utc=time.strftime("%FT%TZ", time.gmtime()), runs=options.runs, warmups=2,
                      kernel=platform.release(), machine=platform.machine(), cpus=len(os.sched_getaffinity(0)),
                      load_before=os.getloadavg(), clock=time.get_clock_info("perf_counter").implementation,
                      flags="generic clang-19 offline", fixture_sha256=sha(BUILD/"pcm.so"),
                      faults_sha256=sha(BUILD/"analysis_io.so"), methods=list(methods.values()),
                      sha256=sha(binary), limits="Whole process, shared host and generated data. No live claim.")
        report["workloads"] = [paired(root, binary, methods, case, options.runs) for case in cases]
        report.update(load_after=os.getloadavg(), ended_utc=time.strftime("%FT%TZ", time.gmtime()))
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
