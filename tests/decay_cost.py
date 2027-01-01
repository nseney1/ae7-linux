"""Independent zero-state filter decay, including the subnormal range."""
import argparse
from fractions import Fraction
import hashlib
import json
from math import isqrt
import os
from pathlib import Path
import platform
import signal
import struct
import subprocess
import tempfile
import time

from analysis import distinct, invalid_number
from analysis_cost import BUILD, measure
from quality_build import build
from quality_cost import compare, sha


# Each extra pass restarts at zero. The 64-frame tails count against
# the work bound. The one-pass cases distinguish startup from repetition.
# label: (rate, frames, passes, stimulus)
WORK = {"one": (44100, 1, 1, "pulse"),
        "short": (48000, 65, 1024, "pulse"),
        "underflow": (48000, 512, 1024, "pulse"),
        "transition": (88200, 768, 1024, "pulse"),
        "once": (96000, 1024, 1, "pulse"),
        "silence": (96000, 1024, 882, "silence"),
        "pulse": (96000, 1024, 882, "pulse"),
        "delayed": (96000, 1024, 882, "delayed"),
        "cancel": (96000, 1024, 882, "cancel"),
        "dense": (96000, 1024, 882, "dense")}


def source(n, case):
    # The near cancellation uses the closest S32 input to oppose the
    # second nonzero output after a negative endpoint. Keep both signs.
    data = [(0, 0)]*n
    if case == "pulse":
        data[0] = (-2**31, 1)
    elif case == "delayed":
        data[n-2:] = [(0, 2**31-1), (-1, 0)]
    elif case == "cancel":
        data[0], data[2] = (-2**31, 2**31-1), (657171603, -657171603)
    elif case == "dense":
        data = [(-2**31, 2**31-1), (2**31-1, -2**31)]*(n//2)+data[:n%2]
    elif case != "silence":
        raise ValueError("unknown stimulus")
    return b"".join(struct.pack("<ii", *pair) for pair in data)


def nearest(x):
    """Round a bounded rational once to the nearest binary64 lattice point."""
    if not x:
        return Fraction()
    a, b = abs(x.numerator), x.denominator
    e = a.bit_length()-b.bit_length()
    if a << max(0, -e) < b << max(0, e):
        e -= 1
    unit = max(-1074, e-52)
    denominator = b << max(0, unit)
    q, r = divmod(a << max(0, -unit), denominator)
    q += 2*r > denominator or (2*r == denominator and q%2)
    sign = -1 if x < 0 else 1
    return Fraction(sign*q << max(0, unit), 1 << max(0, -unit))


def section():
    # Nearest to sqrt(1/2) in units of 2^-53, using integer comparisons.
    floor = isqrt(2**105)
    a = Fraction(floor + ((2*floor+1)**2 < 2**107), 2**53)
    alpha = nearest(Fraction(1, 2)/a)
    d = nearest(1+alpha)
    return tuple(nearest(nearest(x)/d) for x in (1+a/2, 1-a/2, 1-alpha))


def bits(x):
    value = float(x)
    if Fraction(value) != x:
        raise ValueError("reference is not exactly representable")
    return struct.unpack("<Q", struct.pack("<d", value))[0]


def channel(values, passes):
    # Direct delayed equation. Round each real operation separately.
    # Zero input is +0. All exact cancellations produce +0 in this test.
    b0, b2, a2 = section()
    x = [Fraction(v, 2**31) for v in values]+[Fraction()]*66
    y = []
    for i, sample in enumerate(x):
        delay = nearest(nearest(b2*x[i-2])-nearest(a2*y[i-2])) if i >= 2 else Fraction()
        y.append(nearest(nearest(b0*sample)+delay))
    u, v = y[-2:]
    power = nearest(nearest(u*u)+nearest(v*v))
    energy = nearest(power/nearest(1-nearest(a2*a2)))
    words = [bits(z) for z in y[:-2]]
    active = bool(u or v)
    return dict(words=words, following=[bits(u), bits(v)], energy_bits=bits(energy),
                active=active, rounded_to_zero=active and not energy,
                subnormals=sum(0 < (w & (2**63-1)) < 2**52 for w in words),
                checked=len(words)*passes)


def reference(raw, rate, passes):
    sides = zip(*struct.iter_unpack("<ii", raw), strict=True)
    return dict(rate_hz=rate, frames=len(raw)//8, passes=passes,
                channels=[channel(v, passes) for v in sides], qualified=False)


def verify(data, expected, method):
    if len(data) > 65536 or data.count(b"\n") != 1 or not data.endswith(b"\n"):
        raise ValueError("invalid decay line")
    actual = json.loads(data, object_pairs_hook=distinct, parse_constant=invalid_number)
    # Keep booleans and integer words distinct, including a returned 0 or 1.
    if json.dumps(actual, sort_keys=True) != json.dumps(dict(expected, method=method), sort_keys=True):
        raise ValueError("filter words or state changed")


def paired(root, binary, name, runs):
    rate, n, passes, stimulus = WORK[name]
    raw = source(n, stimulus)
    expected = reference(raw, rate, passes)
    (root/"source").write_bytes(raw)
    methods = {"control": "check", "trial": "repeat"}
    args, lines = {}, {}
    faults = 0
    stops = [("interrupt", 1), ("calculation", 1), ("emit", -signal.SIGINT)]
    if passes >= 41:
        # The first input is only one chunk. The existing 41st-poll
        # injection falls inside the first channel's repeated checks.
        stops.append(("adaptive", 1))
    for key, method in methods.items():
        args[key] = ["decay", method, str(rate), str(n), str(passes)]
        for fault, status in stops:
            env = dict(LD_PRELOAD=str(BUILD/"analysis_io.so"), ANALYSIS_FAULT=fault)
            r = subprocess.run([binary, *args[key]], cwd=root, env=env, capture_output=True,
                               stdin=subprocess.DEVNULL, timeout=15)
            error = b"canceled by signal 2\n" if status == 1 else b""
            if (r.returncode, r.stdout, r.stderr) != (status, b"", error) or (root/"source").read_bytes() != raw:
                raise ValueError("incorrect decay interruption")
            faults += 1

    def sample(key):
        data, costs = measure(root, raw, binary, args[key], lines.get(key), timeout=15)
        if key not in lines:
            verify(data, expected, methods[key])
            lines[key] = data
        return costs

    row = compare(runs, name, sample)
    channels = []
    for side in expected["channels"]:
        words = side["words"]
        late = [i for i, w in enumerate(words) if 0 < (w & (2**63-1)) < 2**52]
        channels.append(dict(subnormals=len(late), first=late[0] if late else None,
                             last=late[-1] if late else None, active=side["active"],
                             rounded_to_zero=side["rounded_to_zero"], checked=side["checked"]))
    row.update(rate=rate, frames=n, passes=passes, channels=channels, fault_checks=faults,
               source=hashlib.sha256(raw).hexdigest(),
               reports={k: hashlib.sha256(line).hexdigest() for k, line in lines.items()})
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--case", choices=WORK, action="append")
    args = parser.parse_args()
    cases = args.case or list(WORK)
    if not 2 <= args.runs <= 100 or args.runs%2 or len(cases) != len(set(cases)):
        parser.error("expected unique cases and even runs from 2 to 100")
    if not os.geteuid() or os.path.lexists("/dev/snd"):
        parser.error("requires an ordinary account without /dev/snd")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        binary = build(root, "filter")
        report = dict(started_utc=time.strftime("%FT%TZ", time.gmtime()), methods=["check", "repeat"],
                      runs=args.runs, warmups=2, sha256=sha(binary), kernel=platform.release(),
                      machine=platform.machine(), cpus=len(os.sched_getaffinity(0)), load_before=os.getloadavg(),
                      clock=time.get_clock_info("perf_counter").implementation, flags="generic clang-19 offline",
                      fixture_sha256=sha(BUILD/"pcm.so"), faults_sha256=sha(BUILD/"analysis_io.so"),
                      limits="Generated finite stereo sections with zero state. No hardware or timing claim.")
        report["rows"] = [paired(root, binary, case, args.runs) for case in cases]
        report.update(load_after=os.getloadavg(), ended_utc=time.strftime("%FT%TZ", time.gmtime()))
        if sha(binary) != report["sha256"]:
            raise ValueError("changed decay executable")
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
