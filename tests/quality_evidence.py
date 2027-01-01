"""Validate the Q01/02 synthetic subset only. No publication or native credit.

Read a bounded array of runs from stdin. The caller supplies the expected
artifacts and source pins separately. An unresolved historical result blocks
the offline comparison even after a new pass. Never follow evidence links.
"""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

from qualification import digest, sha, unique


METHODS = {"Q01": ("silence-v1", "exact-silence", 48000, "S16_LE", 2),
           "Q02": ("energy-v1", "python-integer-limbs", 96000, "S32_LE", 960000)}
REASONS = {"passed": None, "failed": "mismatch", "timed-out": "timeout",
           "cancelled": "signal", "rejected": "input", "blocked": "unavailable",
           "unrun": "pending"}
FIELDS = {"schema", "task", "id", "at", "supersedes", "claim", "class", "status",
          "reason", "build", "environment", "stimulus", "path", "apparatus",
          "protocol", "results", "recovery", "evidence"}
BUILD = {"component": "cli", "dirty": True, "toolchain": "blood-0.0.29-clang-19.1.1-generic",
         "alsa": "1.2.11"}


def require(ok):
    if not ok:
        raise ValueError("invalid record")


def reject_number(_):
    raise ValueError("integer observations only")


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
    parent = row["supersedes"]
    if parent is not None:
        require(type(parent) is int and 1 <= parent < index)
        earlier = prior[parent-1]
        require(earlier["task"] == task and earlier["at"] < stamp and earlier["build"] == row["build"])

    require(row["schema"] == "ae7.quality-evidence.v1" and row["class"] == "fixture")
    require(row["environment"] == "linux-amd64-device-free" and row["path"] == "analyze-pcm-v1")
    require(row["claim"] == method and row["protocol"] == protocol)
    require(row["apparatus"] == "digital-only" and row["recovery"] == "unchanged")
    require(row["evidence"] == "docs/specs/audio-quality/evidence.md#offline-analysis")
    require(row["stimulus"] == dict(generator=method, rights="original-MIT", slots=["FL", "FR"],
                                    rate_hz=rate, format=fmt, frames=frames))
    build = row["build"]
    require(isinstance(build, dict) and build.keys() == (BUILD | pins).keys())
    require(build["dirty"] is True and isinstance(build["revision"], str) and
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


def check(binary, archive, revision, inputs):
    require(re.fullmatch("[0-9a-f]{40}", revision) and sha(inputs))
    pins = dict(binary=digest(Path(binary)), archive=digest(Path(archive)),
                revision=revision, inputs=inputs)
    data = sys.stdin.buffer.read(65537)
    require(len(data) <= 65536)
    rows = json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                      parse_float=reject_number, parse_constant=reject_number)
    require(isinstance(rows, list) and len(rows) <= 256)
    now = datetime.now(timezone.utc)
    counts = Counter()
    failed = []
    stale = []
    seen = set()
    for index, row in enumerate(rows, 1):
        if not validate(row, index, rows, pins, now):
            stale.append(index)
        counts[row["status"]] += 1
        if row["status"] != "passed":
            failed.append(index)
        else:
            seen.add(row["task"])
    missing = sorted(METHODS.keys() - seen)
    complete = not (failed or stale or missing)
    print(json.dumps(dict(offline_complete=complete, release=False, missing=missing,
                          counts=counts, stale=stale, first_failure=failed[0] if failed else None)))
    return int(not complete)


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 5)
        sys.exit(check(*sys.argv[1:]))
    except (OSError, ValueError, RecursionError):
        print("invalid offline evidence", file=sys.stderr)
        sys.exit(2)
