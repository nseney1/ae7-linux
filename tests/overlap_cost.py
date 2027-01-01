"""Held-out double-talk controls and matched process costs. Generated data only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import tempfile
import time

from analysis_cost import BUILD, measure
from overlap import HELD, POLICIES, SCENES, files, misses, oracle, scene
from quality_build import build
from quality_cost import compare, sha


def prepared(root, name, seed, width):
    pair = scene(name, seed, width)
    data = files(pair)
    for key, raw in data.items():
        (root/key).write_bytes(raw)
    return pair, data, {key: hashlib.sha256(raw).hexdigest() for key, raw in data.items()}


def verify(line, reference):
    if len(line) > 4096 or line.count(b"\n") != 1 or not line.endswith(b"\n"):
        raise ValueError("unbounded report")
    result = json.loads(line)
    if (result != reference or result["qualified"] is not False or result["retained"] is not False
            or any(type(v) is not int for row in result["windows"] for v in row.values())):
        raise ValueError("unexpected detector statistics")
    return result


def held_out(root, binary):
    reports = []
    for seed in HELD:
        blind = {}
        for name in SCENES:
            pair, data, inputs = prepared(root, name, seed, 1024)
            for policy in POLICIES:
                r = subprocess.run([binary, "overlap", policy, "bound", "1024"], cwd=root, env={},
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=15)
                if (r.returncode or r.stderr or {p.name: p.read_bytes() for p in root.iterdir()} != data):
                    raise ValueError("comparison failed or changed files")
                result = verify(r.stdout, oracle(pair, policy, 1024))
                row = dict(seed=seed, case=name, **inputs, **result, missed=misses(result))
                reports.append(row)
                if policy == "blind":
                    blind[name] = row
        a, b = blind["aligned"], blind["change"]
        if a["source"] != b["source"] or a["oracle"] == b["oracle"]:
            raise ValueError("invalid paired scenes")
        for x, y in zip(a["windows"], b["windows"], strict=True):
            for key in ("updates", "update_index", "output_energy", "output_sum", "prediction_energy"):
                if x[key] != y[key]:
                    raise ValueError("blind comparison depends on scoring labels")
    return dict(qualified=False, seeds=HELD, results=reports)


def timed(root, binary, methods, case, runs):
    width = 1024 if case == "short" else 32768
    name = "independent" if case == "short" else case
    pair, data, inputs = prepared(root, name, 911, width)
    answers, references, args = {}, {}, {}
    checks = 0
    for key, policy in methods.items():
        args[key] = ["overlap", policy, "bound", str(width)]
        references[key] = oracle(pair, policy, width)
        for fault, code in (("adaptive", 1), ("emit", -signal.SIGINT)):
            env = dict(LD_PRELOAD=str(BUILD/"analysis_io.so"), ANALYSIS_FAULT=fault)
            r = subprocess.run([binary, *args[key]], cwd=root, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=30)
            message = b"canceled by signal 2\n" if code == 1 else b""
            if r.returncode != code or r.stdout or r.stderr != message:
                raise ValueError("unexpected interruption")
            if {p.name: p.read_bytes() for p in root.iterdir()} != data:
                raise ValueError("unexpected files at interruption")
            checks += 1

    def sample(key):
        line, metrics = measure(root, data["source"], binary, args[key], answers.get(key), timeout=30)
        if {p.name for p in root.iterdir()} != {"source", "oracle", "profile"}:
            raise ValueError("unexpected measurement files")
        if (root/"oracle").read_bytes() != data["oracle"]:
            raise ValueError("scoring reference changed")
        if key not in answers:
            verify(line, references[key])
            answers[key] = line
        return metrics

    result = compare(runs, case, sample)
    result.update(seed=911, frames=6*width+37, width=width, inputs=inputs, fault_checks=checks,
                  summary=references["trial"], missed=misses(references["trial"]),
                  baseline=references["control"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--runs", type=int)
    parser.add_argument("--case", choices=("short", *SCENES), action="append")
    parser.add_argument("--control", choices=("dry", "labels"))
    parser.add_argument("--held-out", action="store_true")
    options = parser.parse_args()
    cases = options.case or ["short", *SCENES]
    runs = options.runs if options.runs is not None else 30
    if options.held_out and (options.control or options.case or options.runs is not None):
        parser.error("held-out check uses its own fixed cases")
    if not 2 <= runs <= 100 or runs % 2 or len(cases) != len(set(cases)):
        parser.error("expected unique cases and even runs from 2 to 100")
    if os.path.lexists("/dev/snd") or not os.geteuid():
        parser.error("requires an ordinary account without /dev/snd")
    with tempfile.TemporaryDirectory() as tmp:
        binary = build(Path(tmp), "overlap")
        root = Path(tmp)/"generated"
        root.mkdir()
        report = dict(started_utc=time.strftime("%FT%TZ", time.gmtime()), sha256=sha(binary),
                      flags="generic clang-19 offline", kernel=platform.release(), machine=platform.machine(),
                      cpus=len(os.sched_getaffinity(0)), load_before=os.getloadavg(),
                      limits="Generated controls. No speech, listening or real-time conclusion.")
        if options.held_out:
            report.update(held_out(root, binary))
        else:
            methods = dict(control=options.control or "dry", trial="blind")
            report.update(runs=runs, warmups=2, methods=list(methods.values()),
                          clock=time.get_clock_info("perf_counter").implementation,
                          fixture_sha256=sha(BUILD/"pcm.so"), faults_sha256=sha(BUILD/"analysis_io.so"))
            report["workloads"] = []
            for case in cases:
                # A completed comparison leaves its measured memory profile.
                # Start each interruption check with only the two inputs.
                with tempfile.TemporaryDirectory(dir=root) as work:
                    report["workloads"].append(timed(Path(work), binary, methods, case, runs))
        report.update(load_after=os.getloadavg(), ended_utc=time.strftime("%FT%TZ", time.gmtime()))
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
