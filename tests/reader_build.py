"""Instrument the generic wide reader only inside a disposable test build."""
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import tempfile
import time

from analysis_cost import BUILD, measure
from quality_cost import compare, sha


def reader(source, split):
    # Require a single copy of every instrumented site. Keep all original
    # input, carrier, sign, descriptor, identity and length checks intact.
    start, end = "priv fn program_file(", "priv fn material_frames("
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError("review reader boundaries")
    code = start + source.partition(start)[2].partition(end)[0]
    mode = "split" if split else "combined"

    def change(old, new):
        nonlocal code
        if code.count(old) != 1:
            raise ValueError("review reader measurement sites")
        code = code.replace(old, new)

    change(start, f"priv fn {mode}_read(mut timing: ReadTiming, ")
    change("std.sys.Fs, Interrupt", "std.sys.Fs, Interrupt, BatchClock")
    change("while offset < frames {", """while offset < frames {
            let begin = batch_ns(3)?""")
    change("// Reject an IEC preamble", """let fetched = batch_ns(3)?
            // Reject an IEC preamble""")
    change("// read_exact_at above", """let inspected = batch_ns(3)?
            // read_exact_at above""")
    tail = "let converted = batch_ns(3)?"
    if split:
        # Time an additional store pass over the same, validated words.
        # This includes one extra scratch write and read per sample.
        change("let offset: u64 = 0", """let scratch = Vec.filled<i32>(8192, 0)
        let offset: u64 = 0""")
        change("program.wide.push(value.to_i32())", "scratch[i] = value.to_i32()")
        tail += """
            for j in 0..(2*count) { program.wide.push(scratch[j]) }
            let stored = batch_ns(3)?
            timing.append_ns = timing.append_ns+(stored-converted)
            timing.staged_words = timing.staged_words+2*count"""
    change("offset = offset + count", tail + """
            timing.chunks = timing.chunks+1
            timing.input_ns = timing.input_ns+(fetched-begin)
            timing.scan_ns = timing.scan_ns+(inspected-fetched)
            timing.convert_ns = timing.convert_ns+(converted-inspected)
            offset = offset + count""")
    return code


def fixture(frames, pattern):
    cycle = struct.pack("<iiii", -8388608, 8388607, -1, 0)
    return (cycle*((frames+1)//2))[:8*frames] if pattern == "rails" else bytes(8*frames)


def failures(binary):
    count = 0
    raw = fixture(4097, "rails")
    invalid = struct.pack("<i", 8388608)
    marker = bytes.fromhex("72f81f4e")
    for mode in ("plain", "combined", "split"):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"source"
            args = [binary, mode, "24", "4097", "rails"]
            for data, fault, error in (
                    (None, "", "cannot read PCM source: No such file or directory"),
                    (raw[:-4]+invalid, "", "invalid signed 24-bit source sample"),
                    (raw[:-8]+invalid+marker, "", "IEC 61937 data is not PCM material"),
                    (raw[:-1], "", "PCM source size must be 32776 bytes"),
                    (raw[:-4]+bytes(4), "", "snapshot mismatch"),
                    (raw, "interrupt", "canceled by signal 2"), (raw, "emit", "")):
                if data is not None:
                    source.write_bytes(data)
                env = dict(LD_PRELOAD=str(BUILD/"analysis_io.so"), ANALYSIS_FAULT=fault) if fault else {}
                result = subprocess.run(args, env=env, cwd=tmp, capture_output=True,
                                        timeout=5, stdin=subprocess.DEVNULL)
                expected = (1, b"", (error+"\n").encode()) if error else (-signal.SIGINT, b"", b"")
                if (result.returncode, result.stdout, result.stderr) != expected:
                    raise ValueError(f"{mode} did not preserve {error or fault}: {result.stderr!r}")
                if data is not None and source.read_bytes() != data:
                    raise ValueError("source changed")
                count += 1
    return count


def profile_reader(runs):
    from quality_build import build

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        binary = build(root, "stages")
        data = dict(variant="stages", binary=sha(binary), probe=sha(BUILD/"pcm.so"),
                    refusals=failures(binary), start=time.time(), load=os.getloadavg(), rows=[])
        for n, bits, pattern in ((1, 24, "rails"), (4097, 24, "rails"),
                                 (960000, 24, "rails"), (960000, 32, "rails"),
                                 (960000, 24, "zero"), (960000, 32, "zero")):
            raw = fixture(n, pattern)
            (root/"source").write_bytes(raw)
            peak = (2**31 if bits == 24 else 2**23) if pattern == "rails" else 0
            for old, new in (("plain", "combined"), ("combined", "split")):
                def sample(side):
                    mode = old if side == "control" else new
                    line, stats = measure(root, raw, binary, [mode, str(bits), str(n), pattern], None)
                    report = json.loads(line)
                    expected = dict(peak=peak, verified=2*n, chunks=0 if mode == "plain" else (n+4095)//4096,
                                    staged_words=2*n if mode == "split" else 0)
                    clocks = ("reader_ns", "input_ns", "scan_ns", "convert_ns", "append_ns")
                    if (set(report) != set(expected).union(clocks)
                            or any(type(v) is not int or v < 0 for v in report.values())
                            or any(report[k] != v for k, v in expected.items())
                            or sum(report[k] for k in clocks[1:]) > report["reader_ns"]):
                        raise ValueError("invalid phase measurement")
                    stats.update(report)
                    return stats

                row = compare(runs, f"{bits} / {n} {pattern} {new}", sample)
                row.update(frames=n, bits=bits, pattern=pattern, against=old, mode=new)
                data["rows"].append(row)
        data.update(end=time.time(), end_load=os.getloadavg())
        return data
