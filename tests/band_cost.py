"""Matched validation and reconstruction costs on generated stereo only."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import signal
import struct
import subprocess
import tempfile
import time

from analysis_cost import BUILD, measure
from band import at_tick, BITS, gap
from quality_build import build
from quality_cost import compare, sha


CASES = {"one": (44100, "S16_LE", 1), "tail": (48000, "S24_IN32_LE", 4097),
         "sparse": (44100, "S32_LE", 8193), "silence": (96000, "S32_LE", 8193),
         "dense": (88200, "S32_LE", 8193), "alternating": (48000, "S16_LE", 8193),
         "last": (96000, "S32_LE", 8193), "unequal": (96000, "S32_LE", 8193),
         "maximum": (96000, "S32_LE", 960000)}


def inputs(name):
    rate, fmt, n = CASES[name]
    bits = BITS[fmt]
    scale = 1 << (bits-1)
    left, right = [0]*n, [0]*n
    if name in ("one", "maximum"):
        left, right = [-scale]*n, [scale-1]*n
    elif name in ("tail", "sparse"):
        left[-2:] = [scale//2]*2
        right[n//2-1:n//2+1] = [-3*scale//4]*2
    elif name in ("last", "unequal"):
        left[-1] = -scale
        if name == "last":
            right[-1] = scale-1
        else:
            right = [1-2*(i % 2) for i in range(n)]
    elif name == "alternating":
        left = [scale-1 if i % 2 else -scale for i in range(n)]
        right = [-1-x for x in left]
    elif name == "dense":
        left = [round(.9375*scale*math.cos(i*.41*math.tau+.1)) for i in range(n)]
        right = [1-x for x in left]
    pack = struct.Struct("<hh" if bits == 16 else "<ii").pack
    raw = pack(left[0], right[0])*n if name == "maximum" else b"".join(
        pack(x, y) for x, y in zip(left, right, strict=True))
    peak = max(max(map(abs, x)) for x in (left, right)) << (8 if bits == 24 else 0)
    return raw, ["analyze", "pcm", "source", str(rate), fmt, str(n)], (left, right), f"{n} {peak}\n".encode()


def check(row, words, scale, slot):
    peak = max(map(abs, words))/scale
    if (row["slot"] != slot or row["sample_peak"] != peak
            or not peak <= row["lower"] <= row["peak"] <= row["upper"]
            or row["upper"]-row["lower"] > .00050*peak):
        raise ValueError("incorrect peak interval")
    if not peak:
        if row["index"] is not None or row["estimate_db"] is not None or row["sinc_gap"]:
            raise ValueError("incorrect silence result")
        return
    expected = (.45*peak*math.sqrt(2*math.comb(14, 7))/1.9**8
                if len(words) == 960000 else gap(words, scale))
    if (type(row["index"]) is not int or
            not abs(row["peak"]-at_tick(words, scale, row["index"])) <= 9e-6*peak
            or not math.isclose(row["sinc_gap"], expected, rel_tol=1e-10)
            or not math.isclose(row["estimate_db"], 20*math.log10(row["peak"]), abs_tol=1e-11)):
        raise ValueError("incorrect peak or allowance")


def paired(root, bins, case, runs, screen):
    raw, args, words, validated = inputs(case)
    rate, fmt, n = CASES[case]
    (root / "source").write_bytes(raw)
    requests = {"control": args, "trial": args+["--screen"] if screen else args}
    for name, binary in bins.items():
        for fault, code in (("interrupt", 1), ("emit", -signal.SIGINT)):
            env = dict(LD_PRELOAD=str(BUILD / "analysis_io.so"), ANALYSIS_FAULT=fault)
            r = subprocess.run([binary, *requests[name]], cwd=root, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=90)
            if r.returncode != code or r.stdout or (root / "source").read_bytes() != raw:
                raise ValueError("incorrect interrupt behavior")
    expected = {"control": None if screen else validated, "trial": None}

    def sample(name):
        line, metrics = measure(root, raw, bins[name], requests[name], expected[name], timeout=90)
        if expected[name] is None:
            summary = json.loads(line)
            if not (summary["method"] == "sinc8-40-v1" and summary["qualified"] is False
                    and (summary["rate_hz"], summary["format"], summary["frames"]) == (rate, fmt, n)):
                raise ValueError("incorrect method")
            for row, x, slot in zip(summary["channels"], words, ("FL", "FR"), strict=True):
                check(row, x, 1 << (BITS[fmt]-1), slot)
            expected[name] = line
            if screen:
                # The first warmup runs the reference before the screened
                # calculation. Require identical bytes from the first pair.
                expected["trial"] = line
        return metrics

    result = compare(runs, case, sample)
    result.update(rate=rate, format=fmt, frames=n, source_sha256=hashlib.sha256(raw).hexdigest(),
                  summary=json.loads(expected["trial"]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--screen", action="store_true", help="compare the same executable with screening")
    parser.add_argument("--case", choices=CASES, action="append")
    options = parser.parse_args()
    if not 2 <= options.runs <= 100 or options.runs % 2:
        parser.error("expected an even number of runs from 2 to 100")
    if os.path.lexists("/dev/snd") or not os.geteuid():
        parser.error("requires an ordinary account without /dev/snd")
    report = dict(started_utc=time.strftime("%FT%TZ", time.gmtime()), runs=options.runs, warmups=2,
                  kernel=platform.release(), machine=platform.machine(), cpus=len(os.sched_getaffinity(0)),
                  load_before=os.getloadavg(), clock=time.get_clock_info("perf_counter").implementation,
                  flags="generic clang-19 offline", fixture_sha256=sha(BUILD / "pcm.so"),
                  comparison="serial against screened" if options.screen else "validation against serial model",
                  limits="Whole child processes with profiling. Uncontrolled load. No device or deadline evidence.")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bins = {}
        for name, module in (("trial", "band"), ("control", "analysis_control")):
            work = root / name
            work.mkdir()
            bins[name] = bins["trial"] if name == "control" and options.screen else build(work, module)
        report["sha256"] = {k: sha(v) for k, v in bins.items()}
        report["workloads"] = [paired(root, bins, case, options.runs, options.screen) for case in options.case or CASES]
    report["load_after"] = os.getloadavg()
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
