"""Exact lookahead references and paired process costs for generated stereo S32."""
import argparse
from collections import deque
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
import time

from analysis_cost import BUILD, measure
from quality_build import build
from quality_cost import compare, sha


METHODS = ("direct", "block", "deque", "bounded")
PAIR = struct.Struct("<ii")


def stimulus(case, frames):
    for i in range(frames):
        if case == "fall":
            yield (frames-i, 0)
        elif case == "rise":
            yield (0, -i)
        elif case == "tied":
            yield (-2**31, 0) if i % 4 == 0 else (0, -2**31)
        elif case == "pulse":
            yield (0, -2**31) if i % 481 == 0 else (0, 0)
        elif case == "burst":
            # One new maximum after a full descending window.
            yield (0, 2**31-1) if i % 482 == 481 else (481-i % 482, 0)
        elif case == "dense":
            yield ((i*33737 % 65537)-32768, -(i*139901 % 1000003))
        elif case == "zero":
            yield (0, 0)
        else:
            raise ValueError("invalid stimulus")


def prepare(root, samples, delay):
    raw = b"".join(PAIR.pack(*pair) for pair in samples)
    peaks = [max(abs(l), abs(r)) for l, r in PAIR.iter_unpack(raw)]
    # No ring, recurrence or padded frames in the reference.
    expected = b"".join(PAIR.pack(-max(peaks[i:i+delay+1]), 0) for i in range(len(peaks)))
    (root/"source").write_bytes(raw)
    (root/"oracle").write_bytes(expected)
    return raw, expected, peaks


def work(method, peaks, delay):
    """Independent counts of pairwise magnitude comparisons only."""
    w = delay+1
    h = w//2
    queue = deque()
    for t in range(len(peaks)+delay):
        if not delay:
            yield 0
        elif method == "direct":
            yield delay if t >= delay else 0
        elif method == "block":
            # Forward scan, burst at each complete block, then a join.
            yield int(t % w != 0) + delay*(t % w == delay) + (t >= delay and t % w != delay)
        elif method == "bounded":
            joins = t//h - (t-delay)//h if t >= delay else 0
            yield (t % h > 0) + (t >= h and t % h > 0) + joins
        elif method == "deque":
            value = peaks[t] if t < len(peaks) else 0
            if queue and queue[0][0] <= t-w:
                queue.popleft()
            before = len(queue)
            while queue and queue[-1][1] <= value:
                queue.pop()
            yield before - len(queue) + bool(queue)
            queue.append((t, value))
        else:
            raise ValueError("invalid method")


def summary(method, peaks, delay, period):
    counts = list(work(method, peaks, delay))
    total = rolling = busiest = 0
    for i, count in enumerate(counts):
        total += count
        rolling += count
        if i >= period:
            rolling -= counts[i-period]
        busiest = max(busiest, rolling)
    return dict(method=method, verified=len(peaks), delay=delay, period=period,
                ticks=len(counts), comparisons=total, max_update=max(counts), max_period=busiest,
                aligned_max=max(sum(counts[i:i+period]) for i in range(0, len(counts), period)))


def profile(binary, root, runs, case, frames, delay, period, targets):
    raw, expected, peaks = prepare(root, stimulus(case, frames), delay)
    rows = []
    for target in targets:
        methods = dict(control="direct", trial=target)
        reference = {k: summary(m, peaks, delay, period) for k, m in methods.items()}
        lines = {}

        def sample(name):
            args = ["windows", methods[name], str(frames), str(delay), str(period)]
            line, metrics = measure(root, raw, binary, args, lines.get(name), timeout=15)
            if json.loads(line) != reference[name] or (root/"oracle").read_bytes() != expected:
                raise ValueError("incorrect comparison or changed oracle")
            lines[name] = line
            return metrics

        row = compare(runs, f"{case} {frames} / {delay} / {period} {target}", sample)
        row.update(reference=reference, source=hashlib.sha256(raw).hexdigest(),
                   oracle=hashlib.sha256(expected).hexdigest())
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    args = parser.parse_args()
    if not 30 <= args.runs <= 300:
        parser.error("use 30 to 300 pairs")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        binary = build(root, "dynamics")
        data = dict(binary=sha(binary), probe=sha(BUILD/"pcm.so"), start=time.time(),
                    load=os.getloadavg(), rows=[])
        for case, n, delay, period in (("zero", 1, 0, 32), ("pulse", 4097, 32, 32),
                                       ("dense", 96000, 480, 64), ("burst", 96000, 480, 32),
                                       ("tied", 96000, 480, 128), ("fall", 960000, 480, 128)):
            data["rows"].extend(profile(binary, root, args.runs, case, n, delay, period, METHODS[1:]))
        data.update(end_load=os.getloadavg(), end=time.time())
        print(json.dumps(data))


if __name__ == "__main__":
    main()
