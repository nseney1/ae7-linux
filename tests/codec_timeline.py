"""Optional Q13 comparison of generated file seeks and explicit loss requests.

Uses only the existing, identified external tool. Does not take a media path.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import resource
import struct
import subprocess
import sys
import tempfile
import time

from codec_frames import RATES, compare_pcm, flac_info, loss_streams, ogg_info, require
from quality_cost import compare, sha

EXE = Path("/usr/bin/ffmpeg")
IDENTITY = "ed16af623947494a72e284b6eb8ff225f2da22b38b5d5069c2fd4b4ba3384e41"
LOSSES = {"one": (21,), "burst": (21, 22, 23), "apart": (5, 21, 42)}


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def source(rate, bits):
    scale = (1 << (bits-1))-1
    result = bytearray()
    for n in range(rate+1):
        t = n/rate
        a = int(scale*.46*math.sin(2*math.pi*(133*t+8000*t*t)))
        b = int(scale*.31*math.cos(2*math.pi*(11000*t-4900*t*t)))
        if n in (0, rate//2, rate):
            a, b = ((-scale-1, scale) if n == 0 else (1, -1))
        for value in (a, b):
            result.extend(value.to_bytes(bits//8, "little", signed=True))
    return bytes(result)


def stereo(data, bits):
    if bits == 24:
        for i in range(0, len(data), 6):
            yield (int.from_bytes(data[i:i+3], "little", signed=True),
                   int.from_bytes(data[i+3:i+6], "little", signed=True))
    else:
        yield from struct.iter_unpack("<hh" if bits == 16 else "<ii", data)


def difference(reference, actual, bits):
    """Count signed errors and exact integer energy, with no delay search."""
    require(len(reference) == len(actual) and len(actual) % (bits//4) == 0, "decoded length")
    total, energy, maximum = [0, 0], [0, 0], [0, 0]
    changed = 0
    first = last = None
    for i, (a, b) in enumerate(zip(stereo(reference, bits), stereo(actual, bits), strict=True)):
        if a != b:
            if not changed:
                first = i
            last = i
            changed += 1
            for c in (0, 1):
                error = b[c] - a[c]
                total[c] += error
                energy[c] += error*error
                maximum[c] = max(maximum[c], abs(error))
    return dict(frames=len(actual)//(bits//4), changed=changed, first=first, last=last,
                sum=total, energy=energy, maximum=maximum)


def result(reference, actual, bits):
    size = bits//4
    require(len(actual) % size == 0, "partial frame")
    return dict(expected=len(reference)//size, received=len(actual)//size, exact=actual == reference,
                expected_sha256=digest(reference), actual_sha256=digest(actual),
                difference=difference(reference, actual, bits) if len(reference) == len(actual) else None)


def run(root, args, raw=None):
    cmd = [EXE, "-v", "info", "-nostdin", "-nostats", "-benchmark", "-hide_banner",
           "-cpuflags", "0", "-filter_threads", "1", "-threads", "1",
           "-protocol_whitelist", "file" if raw is None else "pipe", *args, "pipe:1"]
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.monotonic_ns()
    proc = subprocess.run(cmd, cwd=root, env={}, input=raw, capture_output=True, timeout=12,
                          stdin=subprocess.DEVNULL if raw is None else None)
    elapsed = (time.monotonic_ns()-start)/1e6
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    user = (after.ru_utime-before.ru_utime)*1000
    system = (after.ru_stime-before.ru_stime)*1000
    peak = re.findall(rb"maxrss=(\d+)kB", proc.stderr)
    require(not proc.returncode and len(proc.stdout) <= 2**23 and len(peak) == 1 and int(peak[0]) > 0,
            "external comparison failed")
    return proc.stdout, dict(wall_ms=elapsed, user_ms=user, system_ms=system, cpu_ms=user+system,
                             peak_kib=int(peak[0]), minor_faults=after.ru_minflt-before.ru_minflt,
                             major_faults=after.ru_majflt-before.ru_majflt,
                             voluntary=after.ru_nvcsw-before.ru_nvcsw, involuntary=after.ru_nivcsw-before.ru_nivcsw)


def encode(root, raw, rate, bits, kbps):
    target = (["-c:a", "libopus", "-b:a", str(1000*kbps), "-vbr", "off",
               "-frame_duration", "20", "-page_duration", "20000", "-f", "opus"]
              if kbps else ["-c:a", "flac", "-f", "flac"])
    args = ["-f", f"s{bits}le", "-ar", str(rate), "-ac", "2", "-i", "pipe:0",
            "-threads", "1", "-map_metadata", "-1", "-bitexact", *target]
    return run(root, args, raw)[0]


def command(name, decoder, bits, mode="full", ms=0):
    position = max(0, ms-80) if mode == "early" else ms if mode == "seek" else 0
    before = ["-ss", f"{position}ms", "-accurate_seek"] if mode in ("early", "seek") else []
    after = ["-ss", f"{ms-position}ms"] if mode in ("early", "trim") else []
    fmt = "flac" if decoder == "flac" else "ogg"
    return [*before, "-c:a", decoder, "-f", fmt, "-i", name, *after, "-threads", "1",
            "-map_metadata", "-1", "-bitexact", "-f", f"s{bits}le"]


def scores(raw, reference, filled, slots, skip):
    # Map each missing 20 ms packet onto the retained signed S16 timeline.
    def split(data):
        gap, other = bytearray(), bytearray()
        offset = 0
        for slot in slots:
            start = (slot*960-skip)*4
            require(offset <= start and start+3840 <= len(data), "invalid missing span")
            other.extend(data[offset:start])
            gap.extend(data[start:start+3840])
            offset = start+3840
        other.extend(data[offset:])
        return gap, other

    new_gap, new_other = split(filled)

    def score(base):
        gap, other = split(base)
        return dict(gap=difference(gap, new_gap, 16), other=difference(other, new_other, 16),
                    all=difference(base, filled, 16))

    start = slots[0]*960-skip
    require(filled[:4*start] == reference[:4*start], "changed prefix before loss")
    return dict(start=start, original=score(raw), uninterrupted=score(reference),
                zero=difference(split(raw)[0], bytes(len(new_gap)), 16))


def experiment(root, report, rate, bits, kbps, decoder):
    frames = rate+1
    fmt = bits//4
    raw = source(rate, bits)
    blob = encode(root, raw, rate, bits, kbps)
    if kbps:
        info = ogg_info(blob, frames)
    else:
        # This pinned encoder writes 24 valid bits on the S32 trial.
        info = flac_info(blob, rate, min(24, bits), frames)
    files = {"complete": blob}
    (root/"complete").write_bytes(blob)
    baseline = command("complete", decoder, bits)
    pcm = run(root, baseline)[0]
    full = result(raw, pcm, bits)
    cross = compare_pcm(raw, pcm, bits, lossless=not kbps and bits < 32)
    require(cross["changed_frames"] == full["difference"]["changed"]
            and cross["error_energy"] == full["difference"]["energy"], "inconsistent decoded samples")
    require(kbps or full["exact"] == (info["bits"] == bits), "changed encoder precision")
    record = dict(rate=rate, bits=bits, kbps=kbps, decoder=decoder, container=info,
                  encoded_sha256=digest(blob), stored_bytes=len(blob), full=full, positions=[], loss=[])
    comparisons = {}
    for ms in (20, 80, 500, 980, 1000):
        start = rate*ms//1000
        expected = pcm[start*fmt:]
        row = dict(ms=ms, start=start)
        for mode in ("trim", "seek", "early") if kbps else ("trim", "seek"):
            cmd = command("complete", decoder, bits, mode, ms)
            data = run(root, cmd)[0]
            row[mode] = result(expected, data, bits)
            if mode == "trim":
                require(data == expected, "changed uninterrupted trim")
                control = (cmd, data)
            elif ms == 500:
                comparisons[mode] = (control, (cmd, data))
        record["positions"].append(row)
    if kbps:
        for name, slots in LOSSES.items():
            missing, requested = loss_streams(blob, frames, slots)
            try:
                ogg_info(missing, frames)
            except ValueError as exc:
                require(str(exc) == "Ogg page order", "unexpected page rejection")
            else:
                raise ValueError("accepted missing page")
            repaired = ogg_info(requested, frames, concealed=slots)
            for key in ("pre_skip", "packets", "pad"):
                require(repaired[key] == info[key], "changed Opus timing")
            files[name+"-missing"], files[name] = missing, requested
            (root/(name+"-missing")).write_bytes(missing)
            (root/name).write_bytes(requested)
            dropped = run(root, command(name+"-missing", decoder, bits))[0]
            require(len(dropped) % fmt == 0, "partial dropped decode")
            cmd = command(name, decoder, bits)
            filled = run(root, cmd)[0]
            require(len(filled) == len(pcm), "incomplete concealment timeline")
            record["loss"].append(dict(slots=slots, dropped_frames=len(dropped)//fmt, dropped_sha256=digest(dropped),
                                       requested_sha256=digest(requested), requested_bytes=len(requested),
                                       filled=result(pcm, filled, bits),
                                       **scores(raw, pcm, filled, slots, info["pre_skip"])))
            comparisons[name] = ((baseline, pcm), (cmd, filled))

    if rate == 48000 and bits == 16 and kbps in (0, 128):
        for label, (a, b) in comparisons.items():
            def sample(side):
                cmd, expected = a if side == "control" else b
                actual, metrics = run(root, cmd)
                require(actual == expected, "changed timed output")
                return metrics

            pair = compare(report["runs"], decoder+"-"+label, sample)
            pair.update(control_sha256=digest(a[1]), trial_sha256=digest(b[1]))
            report["workloads"].append(pair)
    require(set(p.name for p in root.iterdir()) == set(files)
            and all((root/name).read_bytes() == data for name, data in files.items()), "changed generated files")
    return record


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "--runs" or sys.argv[2] not in {str(n) for n in range(2, 101, 2)}:
        sys.stderr.write("expected --runs and an even count from 2 to 100\n")
        return 2
    if not os.geteuid() or os.path.lexists("/dev/snd"):
        sys.exit("requires an ordinary account without /dev/snd")
    require(sha(EXE) == IDENTITY, "requires the identified external tool")
    report = dict(qualified=False, executable_sha256=IDENTITY, runs=int(sys.argv[2]), warmups=2,
                  kernel=platform.release(), machine=platform.machine(), cpus=len(os.sched_getaffinity(0)),
                  clock=time.get_clock_info("monotonic").implementation, load_before=os.getloadavg(),
                  started_utc=time.strftime("%FT%TZ", time.gmtime()), cases=[], workloads=[])
    jobs = [(rate, bits, 0, "flac") for bits in (16, 24, 32) for rate in RATES]
    jobs.extend((48000, 16, k, name) for k in (64, 96, 128, 192) for name in ("opus", "libopus"))
    for job in jobs:
        with tempfile.TemporaryDirectory() as tmp:
            report["cases"].append(experiment(Path(tmp), report, *job))
    require(sha(EXE) == IDENTITY, "changed external executable")
    report.update(load_after=os.getloadavg(), ended_utc=time.strftime("%FT%TZ", time.gmtime()))
    print(json.dumps(report, allow_nan=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.TimeoutExpired:
        sys.exit("external codec comparison timed out")
    except OSError:
        sys.exit("external codec comparison unavailable")
    except ValueError as exc:
        sys.exit(str(exc))
