"""Private child for fixture_builds.py. Only generated input and linked ALSA doubles."""
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import sys
import time

from authority_cost import DryCosts
from fixture_builds import TRIALS
from period import SETTINGS
from period_cost import workload
from quality_cost import Timed, sha


def stops(p):
    """Keep cancellation observations separate from the profiling passes."""
    checks = []
    for case, error in (("period-write", "canceled by signal 2"),
                        ("period-guard", "mixer event invalidated transfer")):
        original, _, full, _ = p.duplex(p.control, case, 43, 129, error)
        short, log, prefix, _ = p.duplex(p.trial, case, 43, 129, error)
        p.assertEqual(original, [("playback", 129, 129), ("capture", 43, 43)])
        p.assertEqual(short, [("playback", 43, 43)])
        p.assertEqual(prefix, full[:172])
        p.assertNotIn("state", log)
        checks.append(dict(case=case, control=original, trial=short,
                           prefix_sha256=hashlib.sha256(prefix).hexdigest()))
    p.test_queued_stop()
    p.test_ready_partial_and_peer()
    p.test_drain()
    p.test_waiting_for_drain()
    return checks


def observe(programs, runs):
    report = dict(binary_sha256={name: sha(path) for name, path in programs.items()},
                  runs=runs, warmups=2, kernel=platform.release(), machine=platform.machine(),
                  cpus=len(os.sched_getaffinity(0)), clock=time.get_clock_info("perf_counter").implementation,
                  flags="generic clang-19 offline", cpu_limit=resource.getrlimit(resource.RLIMIT_CPU),
                  as_limit=resource.getrlimit(resource.RLIMIT_AS), load_before=os.getloadavg(),
                  started_utc=time.strftime("%FT%TZ", time.gmtime()), started_ns=time.monotonic_ns())
    p = Timed()
    p.control, p.trial = programs["receiver"], programs["period"]
    try:
        p.setUp()
        report["interruptions"] = stops(p)
        bins = dict(control=p.control, trial=p.trial)
        report["duplex"] = [workload(p, bins, setting, runs) for setting in SETTINGS]
    finally:
        p.doCleanups()
    report["dry"] = {}
    for previous, name in zip(TRIALS[1:-1], TRIALS[2:], strict=True):
        dry = DryCosts()
        try:
            dry.setUp()
            dry.matched_terminal = name in ("fresh", "guarded", "retries")
            dry.guarded = name in ("guarded", "retries")
            bins = dict(control=programs[previous], trial=programs[name])
            rows = dry.comparisons(bins, runs)
            for row in rows:
                if name == "retries":
                    for pair in row["warmup"]+row["observations"]:
                        dry.assertEqual(pair["control"]["polls"], pair["trial"]["polls"])
                dry.prepare(row["bits"], row["frames"], row["rate"])
                accepted = dry.expected if row["accepted"] else b""
                row["accepted_sha256"] = hashlib.sha256(accepted).hexdigest()
            report["dry"][name] = rows
        finally:
            dry.doCleanups()
    report.update(load_after=os.getloadavg(), ended_ns=time.monotonic_ns(),
                  ended_utc=time.strftime("%FT%TZ", time.gmtime()))
    if report["binary_sha256"] != {name: sha(path) for name, path in programs.items()}:
        raise ValueError("changed receiver build")
    return report


if __name__ == "__main__":
    root = Path("/programs")
    if (not os.geteuid() or os.path.lexists("/dev/snd") or Path.cwd() != Path("/project")
            or not root.is_dir() or not os.statvfs(root).f_flag & os.ST_RDONLY
            or set(path.name for path in root.iterdir()) != set(TRIALS)):
        sys.exit("requires isolated read-only receiver builds")
    if len(sys.argv) != 2 or sys.argv[1] not in {str(n) for n in range(2, 101, 2)}:
        sys.exit("expected an even number of runs from 2 to 100")
    result = observe({name: root/name for name in TRIALS}, int(sys.argv[1]))
    print(json.dumps(result, allow_nan=False, separators=(",", ":")))
