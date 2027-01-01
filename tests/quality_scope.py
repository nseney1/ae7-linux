"""Compare the fixed stereo analysis profile and both native package scopes.

Use --plan first with trusted local executables, archives, source pins and the
schema 2 ledger. Review and pin the resulting bytes separately. --check reads
the frozen plan on stdin. Neither operation authorizes a release.
"""
import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

import qualification as native
import quality_evidence as history
import quality_matrix as matrix
from quality_evidence import emit, parse, regular, require
from quality_packages import inspect, sha256


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("invalid arguments")


def arguments(argv):
    parser = Parser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--plan", action="store_true")
    action.add_argument("--check", metavar="PLAN_SHA256")
    parser.add_argument("--source", nargs=3, metavar=("REVISION", "TREE", "INPUTS"), required=True)
    parser.add_argument("--probe", metavar="PROBE_SHA256", required=True)
    for key in native.PROGRAMS:
        parser.add_argument("--"+key, nargs=2, metavar=("EXE", "DEB"), required=True)
    for key in ("native", "history", "matrix"):
        parser.add_argument("--"+key, nargs=2, metavar=("JSON", "SHA256"), required=key == "native")
    parser.add_argument("--include", choices=native.ADDITIONAL, action="append", default=[])
    require(len(argv) <= 64)
    flags = [arg for arg in argv if arg.startswith("--") and arg != "--include"]
    require(len(flags) == len(set(flags)) and all("=" not in key for key in flags))
    args = parser.parse_args(argv)
    require(len(args.include) == len(set(args.include)))
    if args.plan:
        require(args.history is None and args.matrix is None)
    else:
        require(native.sha(args.check) and args.history and args.matrix)
    revision, tree, inputs = args.source
    require(all(re.fullmatch("[a-f0-9]{40}", s) for s in (revision, tree)))
    require(native.sha(inputs) and native.sha(args.probe))
    return args


def observation(pin, limit=65536):
    path, expected = pin
    require(native.sha(expected))
    raw = regular(Path(path), limit)
    return raw, sha256(raw) == expected


def inventory(ledger, artifacts, routes):
    require(ledger["schema"] == 2)
    require(all(k is None or re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+-[0-9]+-generic", k)
                for k in ledger["kernels"].values()))
    today = datetime.now(timezone.utc).date()
    require(all(date.fromisoformat(row["date"]) <= today for row in ledger["records"]))
    counts, coverage = {}, {}
    for name, artifact in artifacts.items():
        report = native.inventory(ledger, name, artifact["binary"], artifact["archive"],
                                  routes if name == "cli" else [])
        counts[name] = {key: len(report[key]) for key in ("passed", "missing", "other")}
        # Freeze all expected cells independently of how many passed.
        cells = sorted([tuple(row[field] for field in native.COORDS)
                        for group in ("passed", "missing") for row in report[group]])
        coverage[name] = dict(count=len(cells), sha256=sha256(json.dumps(cells, separators=(",", ":")).encode()))
        if name == "cli":
            declared = report["additional_routes"]
    shape = dict(platforms=ledger["kernels"], environments=native.ENVIRONMENTS, additional_routes=declared,
                 excluded_routes=sorted(native.ADDITIONAL.keys()-set(declared)), coverage=coverage)
    return counts, shape


def profile(args, artifacts, native_scope):
    revision, tree, inputs = args.source
    source = dict(revision=revision, tree=tree, inputs=inputs, dirty=False, toolchain=history.BUILD["toolchain"],
                  alsa=history.BUILD["alsa"], license="MIT", kernel="separate-unpackaged")
    analysis = dict(component="cli", route="linux-amd64-device-free", input="raw-signed-little-endian",
                    formats={key: [bits, 16 if bits == 16 else 32] for key, bits in matrix.BITS.items()},
                    rates_hz=matrix.RATES, slots=matrix.SLOTS, max_seconds=10, processing=[],
                    order=["pcm-snapshot-v1", "channel-energy-v1", "summary-v1"],
                    output="ae7.analysis.v1", calibration="digital-only", rights="original-MIT",
                    methods={key: list(method) for key, method in history.METHODS.items()},
                    matrix=matrix.SCHEMA, cases=matrix.CASES, probe=args.probe,
                    excluded_tasks=[f"Q{i:02d}" for i in range(3, 17)])
    return dict(schema="ae7.quality-scope.v1", source=source, artifacts=artifacts, native=native_scope,
                analysis=analysis, release=False, publication_authorized=False)


def main(argv):
    args = arguments(argv)
    routes = set(args.include)
    if not args.plan:
        raw_plan = sys.stdin.buffer.read(65537)
        frozen = parse(raw_plan)
        require(isinstance(frozen, dict))
        pinned = sha256(raw_plan) == args.check
        if pinned:
            # Omitting an option cannot narrow the reviewed scope. Accept
            # only existing native route names, never a path or a command.
            selection = frozen.get("native")
            require(isinstance(selection, dict))
            declared = selection.get("additional_routes")
            require(isinstance(declared, list) and
                    all(isinstance(route, str) and route in native.ADDITIONAL for route in declared))
            routes.update(declared)
    raw, native_current = observation(args.native, 4*1024**2)
    ledger = native.parse_records(raw.decode("utf-8"))
    artifacts = {key: inspect(key, *getattr(args, key)) for key in native.PROGRAMS}
    require(all(args.probe not in (a["binary"], a["archive"]) for a in artifacts.values()))
    counts, shape = inventory(ledger, artifacts, routes)
    expected = profile(args, artifacts, shape)
    if args.plan:
        require(native_current)
        return emit(expected, 0)

    # Unlike dict equality this comparison distinguishes JSON booleans from integers.
    scope_matches = pinned and json.dumps(frozen, sort_keys=True) == json.dumps(expected, sort_keys=True)
    records, history_current = observation(args.history)
    grid, matrix_current = observation(args.matrix)
    changed = [key for key, current in (("native", native_current), ("history", history_current),
                                         ("matrix", matrix_current)) if not current]
    cli = artifacts["cli"]
    pins = dict(binary=cli["binary"], archive=cli["archive"], revision=args.source[0],
                inputs=args.source[2], dirty=False)
    pair = history.assess(parse(records), pins)
    measured = matrix.assess(parse(grid), cli["binary"], args.probe)
    quality_ok = (history_current and matrix_current and pair["offline_complete"] and measured["matched"])
    native_ok = native_current and all(not item["missing"] for item in counts.values())
    complete = scope_matches and quality_ok and native_ok
    return emit(dict(scope_matches=scope_matches, changed_records=changed, native=counts,
                     additional_routes=shape["additional_routes"],
                     native_complete=native_ok, history=pair, matrix=measured, quality_complete=quality_ok,
                     comparison_complete=complete, release=False, publication_authorized=False), int(not complete))


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError, RecursionError, tarfile.TarError, subprocess.SubprocessError):
        print("invalid quality scope", file=sys.stderr)
        sys.exit(2)
