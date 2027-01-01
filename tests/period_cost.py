"""Q16 unpaced, linked duplex turn costs. No real streams or deadline verdict."""
import argparse
import hashlib
import json
import os
import platform
import resource
from statistics import median
import sys
import time

from period import SETTINGS
from quality_cost import BUILD, duplex_fixture, sha, verify_stream


def distribution(values, rate, size):
    ordered = sorted(values)
    return dict({f"p{q}": ordered[(len(values)*q+99)//100-1] for q in (50, 95, 99)
                 if q < 99 or len(values) >= 100}, max=ordered[-1],
                over_nominal=sum(n*rate > size*10**9 for n in values))


def deltas(pairs):
    def spread(field):
        values = [b[field] - a[field] for a, b in pairs]
        mid = median(values)
        return dict(median=mid, mad=median(abs(x-mid) for x in values), lo=min(values), hi=max(values))

    return {field: spread(field) for field in ("cpu_ms", "wall_ms", "peak_kib", "loop_ns", "sample_ns")}


def workload(p, bins, settings, runs):
    rate, fmt, size, capacity = settings
    count = (rate + size-1)//size
    reference = None
    # First observe the full sequence, including any final short period.
    # Control may request more, but receives exactly the same bytes per turn.
    for binary in bins.values():
        io, lines, payload, _ = p.duplex(binary, "period-paced", size, capacity, rate=rate, fmt=fmt)
        p.assertEqual(len(io), 2*count)
        for index, (side, request, accepted) in enumerate(io):
            remaining = rate - size*(index//2)
            p.assertEqual((side, accepted), (("playback", "capture")[index%2], min(size, remaining)))
            p.assertGreaterEqual(request, accepted)
        if reference is None:
            reference = payload
        verify_stream(payload, len(io), reference, 2*count)
        p.assertEqual(lines.count("state"), 3)

    def sample(name, mode):
        fields = p.profile(bins[name], "period-"+mode, reference, 2*count, settings)
        if mode == "timed":
            # Trace through the next wait, or first close. The last data
            # turn includes the first drain attempt and capture drop.
            calls = [n for wall, cpu, n in p.turns]
            p.assertTrue(all(n == 2 for n in calls[:count]), "unequal transfer cadence")
            p.assertTrue(len(calls) > count and not any(calls[count:]))
            data = [(wall, cpu) for wall, cpu, _ in p.turns]
            fields.update(turns=data[:count], drain=data[count:],
                          wall_ns=distribution([x for x, _ in data[:count]], rate, size),
                          thread_ns=distribution([y for _, y in data[:count]], rate, size))
        return fields

    # Both arms alternate. Each side is first equally often within a mode.
    modes = ["paced", "timed"]
    order = list(bins)
    pairs = [{m: {name: sample(name, m) for name in (order if i%2 == 0 else order[::-1])}
              for m in (modes if i%2 == 0 else modes[::-1])} for i in range(runs+2)]
    measured = pairs[2:]
    diff = {m: deltas([(pair[m]["control"], pair[m]["trial"]) for pair in measured]) for m in modes}
    for name in bins:
        diff[name+"_clock"] = deltas([(pair["paced"][name], pair["timed"][name]) for pair in measured])
    return dict(settings=settings, accepted_sha256=hashlib.sha256(reference).hexdigest(),
                warmup=pairs[:2], observations=measured, paired_delta=diff)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    runs = parser.parse_args().runs
    if not 2 <= runs <= 100 or runs % 2:
        parser.error("expected an even number of runs from 2 to 100")
    report = dict(started_utc=time.strftime("%FT%TZ", time.gmtime()), runs=runs, warmups=2,
                  kernel=platform.release(), machine=platform.machine(), cpus=len(os.sched_getaffinity(0)),
                  load_before=os.getloadavg(), clock=time.get_clock_info("perf_counter").implementation,
                  cpu_limit=resource.getrlimit(resource.RLIMIT_CPU), as_limit=resource.getrlimit(resource.RLIMIT_AS),
                  flags="generic clang-19 offline", fixture_sha256=sha(BUILD / "pcm.so"),
                  limits=["Unpaced eventfds, PTY, clocks and temporary file I/O. No sound device.",
                          "Paced means one accepted period per ready direction. No real time pacing.",
                          "Turns include wait, guards, synthesis, I/O and the last turn starts drain.",
                          "Drain continues to first close. Trace serialization included in process time.",
                          "Raw pairs are monotonic and thread CPU ns. Quantiles nearest rank per session.",
                          "Over nominal is strictly greater than P/F. No hardware slack or XRUN claim."])
    with duplex_fixture() as p:
        bins = dict(control=p.control, trial=p.trial)
        report["binary_sha256"] = {k: sha(v) for k, v in bins.items()}
        report["workloads"] = [workload(p, bins, settings, runs) for settings in SETTINGS]
    report["load_after"] = os.getloadavg()
    print(json.dumps(report, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    if os.path.lexists("/dev/snd") or not os.geteuid():
        sys.exit("requires an ordinary account without /dev/snd")
    main()
