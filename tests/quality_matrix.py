"""Reproduce just the generated analysis cases. Never open a supplied PCM file."""
from collections import Counter
from decimal import Decimal, localcontext
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from analysis import Analysis, BITS, BUILD, RATES, distinct, invalid_number, reference
from qualification import sha
from quality_build import build
from quality_evidence import emit, parse, regular, require


SCHEMA = "ae7.analysis-matrix.v1"
NANO = 10**9
PATTERNS = ("silence-v1", "energy-v1", "tail-v1", "maximum-v1")
SLOTS = ("FL", "FR")
CASES = [(PATTERNS[0], 48000, "S16_LE"), (PATTERNS[1], 96000, "S32_LE")]
CASES += [(pattern, rate, fmt) for rate in RATES for fmt in BITS for pattern in PATTERNS[2:]]
LEVELS = ("peak_nanodbfs", "rms_nanodbfs")
COUNTS = ("zeros", "positive_full_scale", "negative_full_scale", "peak_abs", "energy")


def sequence(pattern, rate, fmt):
    """Short repeated block, repeat count and an optional single final frame."""
    scale = 1 << (BITS[fmt]-1)
    if pattern == "silence-v1":
        return [(0, 0)], 2, []
    if pattern == "tail-v1":
        return [(-scale, 0), (scale-1, 1), (-1, 2), (0, -scale//2)], 1024, [(3, -7)]
    last = [(1, -1)] if pattern == "maximum-v1" else []
    return [(-scale, scale-1)], 10*rate-len(last), last


def level(value):
    return None if value is None else round(Decimal(value)*NANO)


def expected(pattern, rate, fmt):
    """Recheck stored numbers from multiplicities without allocating the long file."""
    block, repeats, last = sequence(pattern, rate, fmt)
    frames = len(block)*repeats+len(last)
    scale = 1 << (BITS[fmt]-1)
    channels = []
    for i, slot in enumerate(SLOTS):
        counts = Counter()
        for pair in block:
            counts[pair[i]] += repeats
        counts.update(pair[i] for pair in last)
        energy = sum(x*x*n for x, n in counts.items())
        peak = max(map(abs, counts))
        with localcontext() as ctx:
            ctx.prec = 60
            pk = 20*(Decimal(peak)/scale).log10() if peak else None
            rms = 10*(Decimal(energy)/(frames*scale**2)).log10() if energy else None
            channels.append(dict(slot=slot, state="signal" if peak else "silence", energy=energy,
                                 peak_nanodbfs=level(pk), rms_nanodbfs=level(rms), zeros=counts[0],
                                 positive_full_scale=counts[scale-1], negative_full_scale=counts[-scale],
                                 peak_abs=peak))
    return dict(pattern=pattern, rate_hz=rate, format=fmt, frames=frames, channels=channels)


def check_channel(got, want):
    require(isinstance(got, dict) and got.keys() == want.keys())
    require(got["slot"] in SLOTS and got["state"] in ("silence", "signal"))
    for key in COUNTS:
        require(type(got[key]) is int and 0 <= got[key] < 2**82)
    exact = all(got[k] == want[k] for k in ("slot", "state", *COUNTS))
    for key in LEVELS:
        actual, target = got[key], want[key]
        if actual is not None:
            require(type(actual) is int and abs(actual) <= 300*NANO)
        if actual is None or target is None:
            exact &= actual == target
        else:
            exact &= abs(actual-target) <= 1000
    return exact


def assess(data, binary, probe):
    require(sha(binary) and sha(probe) and binary != probe)
    require(isinstance(data, dict) and data.keys() == {"schema", "binary", "probe", "cases"})
    require(data["schema"] == SCHEMA and sha(data["binary"]) and sha(data["probe"]))
    rows = data["cases"]
    require(isinstance(rows, list) and len(rows) <= len(CASES))
    stale = data["binary"] != binary or data["probe"] != probe
    failed = []
    for i, case in enumerate(CASES):
        want = expected(*case)
        if i >= len(rows):
            failed.append(i+1)
            continue
        row = rows[i]
        require(isinstance(row, dict) and row.keys() == want.keys())
        require(row["pattern"] in PATTERNS and type(row["rate_hz"]) is int and row["rate_hz"] in RATES)
        require(isinstance(row["format"], str) and row["format"] in BITS)
        require(type(row["frames"]) is int and 1 <= row["frames"] <= 960000)
        require(isinstance(row["channels"], list) and len(row["channels"]) == len(SLOTS))
        match = all(row[k] == want[k] for k in ("pattern", "format", "rate_hz", "frames"))
        for got, channel in zip(row["channels"], want["channels"], strict=True):
            match &= check_channel(got, channel)
        if not match:
            failed.append(i+1)
    return dict(matched=not (stale or failed), stale=stale, failures=failed,
                expected=len(CASES), observed=len(rows), release=False)


def observe(cli, probe, path, pattern, rate, fmt):
    block, repeats, last = sequence(pattern, rate, fmt)
    pack = struct.Struct("<hh" if fmt == "S16_LE" else "<ii").pack
    raw = b"".join(pack(*pair) for pair in block)*repeats + b"".join(pack(*pair) for pair in last)
    integers, summary = reference(raw, rate, fmt)
    path.write_bytes(raw)

    def invoke(program, command):
        result = subprocess.run([program, "analyze", command, path, str(rate), fmt, str(summary["frames"])],
                                env={}, cwd=path.parent, stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
        require(result.returncode == 0 and not result.stderr and len(result.stdout) <= 4096)
        require(path.read_bytes() == raw and list(path.parent.iterdir()) == [path])
        return result.stdout

    text = invoke(cli, "pcm")
    require(text.endswith(b"\n") and text.count(b"\n") == 1)
    row = json.loads(text.decode(), object_pairs_hook=distinct, parse_float=Decimal,
                     parse_constant=invalid_number)
    Analysis().compare(row, summary)
    words = invoke(probe, "energy").splitlines()
    for channel, line, integer in zip(row["channels"], words, integers, strict=True):
        limbs = list(map(int, line.split()))
        require(len(limbs) == 3 and all(0 <= w < 2**32 for w in limbs))
        value = sum(w << (32*i) for i, w in enumerate(limbs))
        require(value == integer)
        channel.update(energy=value, peak_nanodbfs=level(channel.pop("peak_dbfs")),
                       rms_nanodbfs=level(channel.pop("rms_dbfs")))
    del row["schema"]
    return dict(pattern=pattern, **row)


def measure():
    require(os.geteuid() and not os.path.lexists("/dev/snd"))
    cli = BUILD / "ae7"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        try:
            probe = build(root, "energy", stderr=subprocess.PIPE)
        except (ValueError, OSError, subprocess.SubprocessError):
            print("cannot build analysis probe", file=sys.stderr)
            return 2
        folder = root / "input"
        folder.mkdir()
        binary = hashlib.sha256(regular(cli)).hexdigest()
        test_binary = hashlib.sha256(regular(probe)).hexdigest()
        rows = []
        for i, case in enumerate(CASES, 1):
            try:
                rows.append(observe(cli, probe, folder / "private-marker.pcm", *case))
            except (AssertionError, ValueError, OSError, subprocess.SubprocessError):
                print(f"failed analysis case {i}", file=sys.stderr)
                return 1
        data = dict(schema=SCHEMA, binary=binary, probe=test_binary, cases=rows)
        require(assess(data, hashlib.sha256(regular(cli)).hexdigest(),
                       hashlib.sha256(regular(probe)).hexdigest())["matched"])
        return emit(data, 0)


def main(args):
    if args == ["--measure"]:
        return measure()
    require(len(args) == 3 and args[0] == "--check")
    report = assess(parse(sys.stdin.buffer.read(65537)), args[1], args[2])
    return emit(report, int(not report["matched"]))


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, OSError, RecursionError, subprocess.SubprocessError):
        print("invalid analysis matrix", file=sys.stderr)
        sys.exit(2)
