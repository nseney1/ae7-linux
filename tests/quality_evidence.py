"""Validate the Q01/02 synthetic subset only. No publication or native credit.

Read a bounded array of runs from stdin. Supply BINARY ARCHIVE REVISION INPUTS
and append --clean to require a clean build instead of the original dirty
checkpoint. The source pins are caller assertions. A historical failure blocks
the offline comparison even after a new pass. Never follow evidence links.
"""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

from qualification import sha, unique


METHODS = {"Q01": ("silence-v1", "exact-silence", 48000, "S16_LE", 2),
           "Q02": ("energy-v1", "python-integer-limbs", 96000, "S32_LE", 960000)}
REASONS = {"passed": None, "failed": "mismatch", "timed-out": "timeout",
           "cancelled": "signal", "rejected": "input", "blocked": "unavailable",
           "unrun": "pending"}
FIELDS = {"schema", "task", "id", "at", "supersedes", "claim", "class", "status",
          "reason", "build", "environment", "stimulus", "path", "apparatus",
          "protocol", "results", "recovery", "evidence"}
BUILD = {"component": "cli", "toolchain": "blood-0.0.29-clang-19.1.1-generic",
         "alsa": "1.2.11"}


def require(ok):
    if not ok:
        raise ValueError("invalid record")


def reject_number(_):
    raise ValueError("integer observations only")


def regular(path, limit=64*1024**2):
    """Read the specified file once. Check the name and the open object."""
    def identity(s):
        require(stat.S_ISREG(s.st_mode) and 0 < s.st_size <= limit)
        return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns

    before = path.lstat()
    expected = identity(before)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as handle:
        require(identity(os.fstat(handle.fileno())) == expected)
        data = handle.read(before.st_size+1)
        require(len(data) == before.st_size)
        require(identity(os.fstat(handle.fileno())) == expected == identity(path.lstat()))
    return data


def parse(data):
    require(len(data) <= 65536)
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                      parse_float=reject_number, parse_constant=reject_number)


def emit(report, status):
    """Return the requested status only after delivering the complete line."""
    data = memoryview((json.dumps(report, separators=(",", ":"), sort_keys=True)+"\n").encode("ascii"))
    require(len(data) <= 65536)
    try:
        while data:
            written = os.write(1, data)
            if not written:
                raise OSError("no progress")
            data = data[written:]
    except OSError:
        print("offline report failed", file=sys.stderr)
        return 2
    return status


def validate(row, index, prior, pins, now):
    require(isinstance(row, dict) and row.keys() == FIELDS)
    require(type(row["id"]) is int and row["id"] == index)
    task = row["task"]
    require(isinstance(task, str) and task in METHODS)
    method, protocol, rate, fmt, frames = METHODS[task]
    stamp = row["at"]
    require(isinstance(stamp, str) and len(stamp) == 20)
    at = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    require(at.strftime("%Y-%m-%dT%H:%M:%SZ") == stamp and at <= now)
    require(index == 1 or prior[index-2]["at"] <= stamp)
    parent = row["supersedes"]
    if parent is not None:
        require(type(parent) is int and 1 <= parent < index)
        earlier = prior[parent-1]
        require(earlier["task"] == task and earlier["at"] < stamp and earlier["build"] == row["build"])
        require(not any(r["task"] == task and r["build"] == row["build"] for r in prior[parent:index-1]))

    require(row["schema"] == "ae7.quality-evidence.v1" and row["class"] == "fixture")
    require(row["environment"] == "linux-amd64-device-free" and row["path"] == "analyze-pcm-v1")
    require(row["claim"] == method and row["protocol"] == protocol)
    require(row["apparatus"] == "digital-only" and row["recovery"] == "unchanged")
    require(row["evidence"] == "docs/specs/audio-quality/evidence.md#offline-analysis")
    require(row["stimulus"] == dict(generator=method, rights="original-MIT", slots=["FL", "FR"],
                                    rate_hz=rate, format=fmt, frames=frames))
    build = row["build"]
    require(isinstance(build, dict) and build.keys() == (BUILD | pins).keys())
    require(type(build["dirty"]) is bool and isinstance(build["revision"], str) and
            re.fullmatch("[0-9a-f]{40}", build["revision"]))
    require(all(sha(build[key]) for key in ("binary", "archive", "inputs")))
    require(all(build[key] == value for key, value in BUILD.items()))
    status = row["status"]
    require(isinstance(status, str) and status in REASONS and row["reason"] == REASONS[status])
    results = row["results"]
    if status in ("passed", "failed"):
        require(isinstance(results, dict) and set(results) == {"quantity", "unit", "value"})
        require(results["quantity"] == "mismatches" and results["unit"] == "count")
        value = results["value"]
        require(type(value) is int and 0 <= value <= 2 and (value == 0) == (status == "passed"))
    else:
        require(results is None)
    return all(build[key] == value for key, value in pins.items())


def assess(rows, pins):
    require(isinstance(rows, list) and len(rows) <= 256)
    now = datetime.now(timezone.utc)
    counts = Counter()
    failed = []
    stale = []
    seen = set()
    for index, row in enumerate(rows, 1):
        current = validate(row, index, rows, pins, now)
        if not current:
            stale.append(index)
        counts[row["status"]] += 1
        if row["status"] != "passed":
            failed.append(index)
        elif current:
            seen.add(row["task"])
    missing = sorted(METHODS.keys() - seen)
    complete = not (failed or stale or missing)
    return dict(offline_complete=complete, release=False, missing=missing, counts=counts,
                records=len(rows), failures=failed, stale=stale, first_failure=failed[0] if failed else None)


def check(binary, archive, revision, inputs, *options):
    require(options in ((), ("--clean",)))
    require(re.fullmatch("[0-9a-f]{40}", revision) and sha(inputs))
    rows = parse(sys.stdin.buffer.read(65537))
    pins = dict(binary=hashlib.sha256(regular(Path(binary))).hexdigest(),
                archive=hashlib.sha256(regular(Path(archive))).hexdigest(),
                revision=revision, inputs=inputs, dirty=not options)
    report = assess(rows, pins)
    return emit(report, int(not report["offline_complete"]))


if __name__ == "__main__":
    try:
        require(len(sys.argv) in (5, 6))
        sys.exit(check(*sys.argv[1:]))
    except (OSError, ValueError, RecursionError):
        print("invalid offline evidence", file=sys.stderr)
        sys.exit(2)
