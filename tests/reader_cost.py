"""Disposable reader comparisons. Compare identical work on fixtures only."""
import argparse
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import struct
import subprocess
import tempfile
import time

import analysis_cost
import benchmark
from cli import Fixture
from quality_cost import BUILD, compare, sha


def candidate(root, variant):
    # Use the generic production recipe, changing one reader operation only.
    shutil.copytree(BUILD.parent / "src", root / "src")
    (root / "build").mkdir()
    shutil.copyfile(BUILD / "version.blood", root / "build/version.blood")
    shutil.copyfile(BUILD.parent / "package.blood", root / "package.blood")
    source = root / "src/samples.blood"
    code = source.read_text()
    old = """let i = n * 4
                    if burst_preamble(bytes[i..i + 4]) ||
                       (bytes[i] == 0xf8 && bytes[i + 1] == 0x72 && bytes[i + 2] == 0x4e && bytes[i + 3] == 0x1f) {"""
    new = """let word = std.bytes.load_i32_le(bytes, n * 4)
                    if word == 0x4e1ff872 || word == 0x1f4e72f8 {"""
    if variant == "lanes":
        old = "for n in 0..(bytes.len() / 4) {\n                    " + old
        new = """let a = std.simd.i32x8.splat(0x4e1ff872)
                let b = std.simd.i32x8.splat(0x1f4e72f8)
                let one = std.simd.i32x8.splat(1)
                let hits = std.simd.i32x8.splat(0)
                for block in 0..(bytes.len() / 32) {
                    let words = std.simd.i32x8.load(bytes, block * 32)
                    hits = std.simd.i32x8.select(words == a, one, hits)
                    hits = std.simd.i32x8.select(words == b, one, hits)
                }
                for hit in std.simd.i32x8.to_array(hits) {
                    if hit != 0 { fail Error { message: "IEC 61937 data is not PCM material" } }
                }
                for n in ((bytes.len() / 32) * 8)..(bytes.len() / 4) {
                    """ + new
    changes = [(old, new)]
    if variant == "reuse":
        # Keep one owned chunk in the trial. Borrow only its current
        # filled bytes, even for the last single-frame read.
        loop = "let offset: u64 = 0\n        while offset < frames"
        read = "let bytes = std.sys.Fs.read_exact_at(file, offset * stride, count * stride)?"
        changes = [(loop, "let chunk = std.bytes.Bytes.new()\n        " + loop),
                   (read, """let start = offset * stride
            let amount = count * stride
            if amount > std.sys.MAX_FILE_LEN || start > std.sys.MAX_FILE_LEN - amount {
                fail std.sys.io(.Invalid, "")
            }
            chunk.clear()
            while chunk.len() < amount {
                let prior_len = chunk.len()
                let left = amount - prior_len
                let got = std.sys.Fs.read_at(file, start + prior_len, left, mut chunk)?
                if got > left || chunk.len() != prior_len + got { fail std.sys.io(.Invalid, "") }
                if got == 0 { fail std.sys.io(.UnexpectedEof, "") }
            }
            let bytes = chunk.view_of()""")]
    if variant == "defer24":
        # Both raw preambles have a high byte outside {0x00, 0xff}.
        # A failed sign check still needs the original scan of this whole
        # chunk, even if the first bad word was not itself a preamble.
        start = "            if !checking {\n                for n in 0..(bytes.len() / 4) {"
        block = (start + "\n                    " + old +
                 '\n                        fail Error { message: "IEC 61937 data is not PCM material" }'
                 '\n                    }\n                }\n            }')
        error = '                            fail Error { message: "invalid signed 24-bit source sample" }'
        recheck = "\n".join(" "*16 + line for line in block.splitlines())
        changes = [(block, block.replace("if !checking {", "if !checking && !align24 {")),
                   (error, recheck + "\n" + error)]
    if variant == "indexed":
        changes = [("program.wide = Vec.with_capacity<i32>(frames * 2)",
                    "program.wide = Vec.filled<i32>(frames * 2, 0)"),
                   ("program.wide.push(value.to_i32())",
                    "program.wide[offset * 2 + i] = value.to_i32()")]
    if variant == "chunk":
        # Keep lazy snapshot writes. Publish the running maximum once
        # per successfully decoded wide chunk, including the last word.
        start = "for i in 0..(count * 2) {\n                    let value = std.bytes.load_i32_le"
        finish = "            }\n            offset = offset + count"
        changes = [(start, "let highest = program.peak\n                " + start),
                   ("program.peak = std.num.max(program.peak, magnitude(value))",
                    "highest = std.num.max(highest, magnitude(value))"),
                   (finish, "                if !checking { program.peak = highest }\n" + finish)]
    if variant == "bulk":
        # Stage at most one wide block. Do not touch pages for unvalidated
        # later blocks. The final block is the only one that may shrink.
        begin = "let offset: u64 = 0\n        while offset < frames"
        end = "            }\n            offset = offset + count"
        changes = [(begin, """let scratch = if narrow || checking { Vec.new<i32>() }
                      else { Vec.filled<i32>(std.num.min(8192, frames * 2), 0) }
        """ + begin),
                   ("program.wide.push(value.to_i32())", "scratch[i] = value.to_i32()"),
                   (end, """                if !checking {
                    scratch.truncate(count * 2)
                    program.wide.append_copy(scratch)
                }
""" + end)]
    for old, new in changes:
        if code.count(old) != 1:
            raise ValueError("review reader before comparison")
        code = code.replace(old, new)
    source.write_text(code)
    binary = root / "build/ae7"
    subprocess.run(["blood", "build", "--offline", "-o", binary], cwd=root, check=True, timeout=150,
                   env=dict(os.environ, BLOOD_CPU="generic", BLOOD_CC="clang-19", BLOOD_OFFLINE="1"),
                   stdout=subprocess.PIPE)
    return binary


def preview_peaks(binaries):
    checked = 0
    devices = Fixture()
    devices.setUp()
    try:
        devices.card(9)
        path = devices.root / "peaks"
        for bits, fmt in ((24, "S24_IN32_LE"), (32, "S32_LE")):
            for index in (0, 8191, 8192, 16383, 16384, 16385):
                data = bytearray(8193*8)
                value = -(1 << (bits-1)) if index % 2 == 0 else (1 << (bits-1)) - 1
                struct.pack_into("<i", data, index*4, value)
                path.write_bytes(data)
                expected = abs(value) << (32-bits)
                for program in binaries.values():
                    devices.binary = str(program)
                    out = devices.cli("pcm", "play", path, "96000", fmt, "8193", pcm=True)
                    if f"frames=8193 peak={expected}/2147483648\n" not in out or path.read_bytes() != data:
                        raise ValueError("preview peak or source changed")
                checked += 1
    finally:
        devices.doCleanups()
    return checked


def wide_tails(binaries):
    """Compare every accepted byte for full and short blocks before timing."""
    sizes = [1, 2, 3, 31, 32, 33, 4095, 4096, 4097, 8191, 8192, 8193, 16387]
    checked = 0
    fixture = Fixture()
    fixture.setUp()
    try:
        fixture.card(9)
        path = fixture.root / "source"
        for bits, fmt in ((24, "S24_IN32_LE"), (32, "S32_LE")):
            low = -(1 << (bits-1))
            shift = 32-bits
            for frames in sizes:
                pairs = [(low+i, -low-1-7*i) for i in range(frames)]
                raw = b"".join(struct.pack("<ii", a, b) for a, b in pairs)
                expected = b"".join(struct.pack("<ii", a << shift, b << shift) for a, b in pairs)
                path.write_bytes(raw)
                for label, program in binaries.items():
                    fixture.binary = str(program)
                    target = fixture.root / f"{label}-{bits}-{frames}"
                    fixture.cli("pcm", "play", path, "96000", fmt, str(frames), "--apply",
                                pcm=True, writable=True, case="program", samples=target)
                    if (target.read_bytes() != expected or path.read_bytes() != raw or
                            fixture.operations != ["ro 9", "rw 9"]):
                        raise ValueError("wide snapshot differs")
                checked += 1
    finally:
        fixture.doCleanups()
    return dict(wide_frames=sizes, wide_checks=checked)


def signed_guards(check):
    fmt = "S24_IN32_LE"
    sign = b"invalid signed 24-bit source sample"
    carrier = b"IEC 61937 data is not PCM material"
    counts = dict(same=0, later=0, near=0, valid=0)
    for mark in (bytes.fromhex("72f81f4e"), bytes.fromhex("f8724e1f")):
        for invalid in (8388608, -8388609):
            word = struct.pack("<i", invalid)
            for prior in (0, 8192):
                for pos, bad in ((0, 8191), (1, 8190), (8190, 1), (8191, 0)):
                    data = bytearray(4*(prior+8192))
                    for offset, value in ((pos, mark), (bad, word)):
                        i = 4*(prior+offset)
                        data[i:i+4] = value
                    check(data, fmt, carrier)
                    counts["same"] += 1
                for bad in (0, 8191):
                    data = bytearray(4*(prior+8192))
                    i = 4*(prior+bad)
                    data[i:i+4] = word
                    check(data+mark+bytes(4), fmt, sign)
                    counts["later"] += 1
        for bit in range(32):
            word = (int.from_bytes(mark, "little") ^ (1 << bit)).to_bytes(4, "little")
            check(word*2, fmt, sign)
            counts["near"] += 1
        for high in (0, 255):
            low = mark[:2] + bytes([mark[2] | (high & 128)])
            check((low + bytes([high]))*2, fmt)
            counts["valid"] += 1
    return counts


def exercise(root, binaries, *, signed=False):
    def check(data, fmt, error=None):
        frames = len(data)//(4 if fmt == "S16_LE" else 8)
        path = root / "source"
        path.write_bytes(data)
        expected = None
        for program in binaries.values():
            result = subprocess.run([program, "analyze", "pcm", "source", "48000", fmt, str(frames)],
                                    cwd=root, env={}, capture_output=True, timeout=5, stdin=subprocess.DEVNULL)
            status = (result.returncode, result.stdout, result.stderr)
            if error:
                if status != (1, b"", b"ae7: "+error+b"\n"):
                    raise ValueError("changed carrier rejection")
            elif result.returncode or result.stderr or json.loads(result.stdout)["frames"] != frames:
                raise ValueError("incorrect near match rejection")
            if (expected is not None and status != expected) or path.read_bytes() != data:
                raise ValueError("changed command result or input")
            expected = status

    exact = near = lanes = 0
    tails = set()
    carrier = b"IEC 61937 data is not PCM material"
    for marker in (bytes.fromhex("72f81f4e"), bytes.fromhex("f8724e1f")):
        for fmt in ("S16_LE", "S24_IN32_LE", "S32_LE"):
            words = 1 if fmt == "S16_LE" else 2
            for where in (0, 1, 4096*words-2, 4096*words-1, 4096*words, 4096*words+1):
                data = bytearray(4098*words*4)
                data[4*where:4*where+4] = marker
                check(data, fmt, carrier)
                exact += 1
        for pos in range(8):
            for fmt in ("S16_LE", "S24_IN32_LE", "S32_LE"):
                # Preserve a match through later vectors in the same chunk.
                check(bytes(4*pos)+marker+bytes(4*(23-pos)), fmt, carrier)
            lanes += 1
        for count in range(8, 16):
            tails.add(count % 8)
            check(bytes(count*4), "S16_LE")
            for j in range(8, count):
                check(bytes(4*j)+marker+bytes((count-1-j)*4), "S16_LE", carrier)
            if count % 2 == 0:
                for fmt in ("S24_IN32_LE", "S32_LE"):
                    check(bytes(count*4), fmt)
                    for j in range(8, count):
                        check(bytes(4*j)+marker+bytes((count-1-j)*4), fmt, carrier)
        # All one-bit changes in both byte orders. Misaligned preambles
        # are also ordinary PCM, including across a read boundary.
        for bit in range(32):
            word = (int.from_bytes(marker, "little") ^ (1 << bit)).to_bytes(4, "little")
            for fmt in ("S16_LE", "S32_LE"):
                check(word*2, fmt)
            near += 1
        for offset in range(1, 4):
            check(bytes(4095*4+offset)+marker+bytes(4-offset), "S16_LE")
        # Scan before decoding each chunk. Preserve the original error order.
        invalid = struct.pack("<i", 8388608)
        check(invalid+marker, "S24_IN32_LE", carrier)
        check(invalid+bytes(4096*8-4)+marker+bytes(4), "S24_IN32_LE", b"invalid signed 24-bit source sample")
    results = dict(exact_markers=exact, near_markers=near, lanes=lanes, tails=sorted(tails),
                   preview_peaks=preview_peaks(binaries))
    if signed:
        results["signed_guards"] = signed_guards(check)
    return results


def reuse_checks(programs):
    """Check guard behavior and retained heap on the actual disposable build."""
    from analysis_memory import profile

    cat = shutil.which("cat")
    if not cat:
        raise ValueError("missing profile replay")
    faults = {
        "short": "", "eintr": "", "eof": "cannot read PCM source: Unexpected end of file",
        "close": "cannot read PCM source: Input/output error", "path": "PCM source changed while reading",
        "io": "cannot read PCM source: Input/output error", "swap": "PCM source changed while reading",
        "size": "PCM source changed while reading", "interrupt": "canceled by signal 2",
        "calculation": "canceled by signal 2", "emit": "", "full": "output failed",
    }
    io_checks, samples = {}, []
    with tempfile.TemporaryDirectory() as tmp, open("/dev/full", "wb") as full:
        root = Path(tmp)
        path = root/"source"
        for fmt, bits in (("S16_LE", 16), ("S24_IN32_LE", 24), ("S32_LE", 32)):
            io_checks[fmt] = 0
            low = -(1 << (bits-1))
            pair = struct.Struct("<hh" if bits == 16 else "<ii").pack
            for n in (1, 4096, 4097, 960000):
                raw = pair(low, -low-1)*(n-1)+pair(1, -1)
                path.write_bytes(raw)
                args = ["analyze", "pcm", "source", "96000", fmt, str(n)]
                row = dict(frames=n, bits=bits)
                expected = None
                for side, binary in programs.items():
                    result = subprocess.run([binary, *args], cwd=root, env={}, capture_output=True,
                                            stdin=subprocess.DEVNULL, timeout=10)
                    if result.returncode or result.stderr or path.read_bytes() != raw:
                        raise ValueError("reader changed input or failed")
                    if expected is None:
                        expected = result.stdout
                        if json.loads(expected)["frames"] != n:
                            raise ValueError("incomplete reader output")
                        (root/"answer").write_bytes(expected)
                        replay = profile(root, cat, ["answer"])
                        if replay == profile(root, cat, ["answer", "answer"]):
                            raise ValueError("indistinguishable replay")
                    elif result.stdout != expected:
                        raise ValueError("reader output changed")
                    check, row[side] = profile(root, binary, args, allocations=True)
                    if (check != replay or path.read_bytes() != raw or (root/"answer").read_bytes() != expected
                            or {p.name for p in root.iterdir()} != {"source", "answer"}):
                        raise ValueError("changed reader profile")
                    stats = row[side]
                    sites = stats["sites"]
                    buffers = (n+4095)//4096 if side == "control" else 1
                    if (sites["buffers"]["count"] != buffers or sites["snapshot"]["count"] != 1
                            or sites["energy"]["count"] or stats["buffer_copies"]
                            or stats["live_count"] or stats["live_bytes"]
                            or any(v != row["control"]["sites"][k] for k, v in sites.items() if k != "buffers")):
                        raise ValueError("unexpected allocation sites")
                samples.append(row)
                if n != 4097:
                    continue
                for fault, message in faults.items():
                    env = {} if fault == "full" else dict(LD_PRELOAD=str(BUILD/"analysis_io.so"), ANALYSIS_FAULT=fault)
                    stdout = full if fault == "full" else subprocess.PIPE
                    code = -signal.SIGINT if fault == "emit" else int(bool(message))
                    want = (code, b"" if code else expected, f"ae7: {message}\n".encode() if message else b"")
                    for binary in programs.values():
                        r = subprocess.run([binary, *args], cwd=root, env=env, stdout=stdout,
                                           stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, timeout=10)
                        if ((r.returncode, r.stdout or b"", r.stderr) != want or path.read_bytes() != raw
                                or (root/"answer").read_bytes() != expected
                                or {p.name for p in root.iterdir()} != {"source", "answer"}):
                            raise ValueError("changed reader I/O behavior")
                    io_checks[fmt] += 1
    return dict(heap=samples, io_checks=io_checks)


def analysis_pair(root, programs, case, runs):
    if case == "prefix":
        raw = bytes.fromhex("72f81f00f8724e00") * 480000
        args = ["analyze", "pcm", "source", "96000", "S16_LE", "960000"]
    elif case == "wide24":
        raw = struct.pack("<iiii", -8388608, 8388607, -1, 0) * 480000
        args = ["analyze", "pcm", "source", "96000", "S24_IN32_LE", "960000"]
    else:
        raw, args, _ = analysis_cost.prepare(case)
    source = root / "source"
    source.write_bytes(raw)
    expected = None
    if case != "startup":
        for program in programs.values():
            for fault, code, error in (("interrupt", 1, b"ae7: canceled by signal 2\n"),
                                       ("emit", -signal.SIGINT, b"")):
                env = dict(LD_PRELOAD=str(BUILD / "analysis_io.so"), ANALYSIS_FAULT=fault)
                r = subprocess.run([program, *args], cwd=root, env=env, capture_output=True,
                                   timeout=5, stdin=subprocess.DEVNULL)
                if (r.returncode, r.stdout, r.stderr) != (code, b"", error) or source.read_bytes() != raw:
                    raise ValueError("changed cancellation")

    def sample(key):
        nonlocal expected
        line, metrics = analysis_cost.measure(root, raw, programs[key], args, expected)
        if expected is None:
            if case in ("wide24", "prefix"):
                if json.loads(line)["frames"] != 960000:
                    raise ValueError("incomplete analysis")
            elif case != "startup":
                analysis_cost.verify_summary(case, line, args[4])
            expected = line
        return metrics

    return compare(runs, case, sample)


def refusals(root, programs, runs):
    # A full logical extent may still fail on the first word. Include
    # the resident pages and fault counts before and after this boundary.
    raw = struct.pack("<iiii", -8388608, 8388607, -1, 0) * 480000
    invalid = struct.pack("<i", 8388608)
    sign = "invalid signed 24-bit source sample"
    cancel = "canceled by signal 2"
    args = ["analyze", "pcm", "source", "96000", "S24_IN32_LE", "960000"]
    rows = []
    for case, fault, data, error in (
            ("size", "", raw[:-1], "PCM source size must be 7680000 bytes"),
            ("head", "", invalid+raw[4:], sign),
            ("last", "", raw[:-4]+invalid, sign),
            ("marker", "", bytes.fromhex("72f81f4e")+raw[4:], "IEC 61937 data is not PCM material"),
            ("io", "io", raw, "cannot read PCM source: Input/output error"),
            ("interrupt", "interrupt", raw, cancel),
            ("calculation", "calculation", raw, cancel),
            ("swap", "swap", raw, "PCM source changed while reading")):
        (root/"source").write_bytes(data)

        def sample(key):
            _, stats = analysis_cost.measure(root, data, programs[key], args, b"",
                                             error=f"ae7: {error}\n".encode(), fault=fault)
            return stats

        rows.append(dict(compare(runs, case, sample), error=error))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    variant = parser.add_mutually_exclusive_group()
    parser.set_defaults(mode="scalar")
    for mode, description in (("lanes", "compare an eight-lane check instead"),
                              ("indexed", "compare prefilled wide sample storage"),
                              ("chunk", "compare a chunk-local peak accumulator"),
                              ("bulk", "compare appending a validated block of wide samples"),
                              ("defer24", "use the signed 24-bit range before a conditional carrier scan"),
                              ("reuse", "keep one byte buffer across positional reads"),
                              ("stages", "time validation and snapshot construction")):
        variant.add_argument("--"+mode, action="store_const", const=mode, dest="mode", help=description)
    parser.add_argument("--refusals", action="store_true", help="time early and late input failures only")
    options = parser.parse_args()
    runs = options.runs
    if runs % 2 or not 4 <= runs <= 100:
        parser.error("expected an even number of runs from 4 to 100")
    if os.path.lexists("/dev/snd") or not os.geteuid():
        parser.error("requires an ordinary account without /dev/snd")
    if options.mode == "stages":
        if options.refusals:
            parser.error("--refusals requires a reader comparison")
        from reader_build import profile_reader
        print(json.dumps(profile_reader(runs), allow_nan=False))
        return
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        programs = dict(control=BUILD / "ae7", trial=candidate(root, options.mode))
        info = exercise(root, programs, signed=options.mode in ("defer24", "reuse"))
        if options.mode in ("bulk", "defer24", "reuse"):
            info.update(wide_tails(programs))
        if options.mode == "reuse" and not options.refusals:
            try:
                info.update(reuse_checks(programs))
            except (ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError):
                parser.exit(1, "reader allocation comparison failed\n")
        info["variant"] = options.mode
        info.update(sha256={k: sha(v) for k, v in programs.items()},
                    fixture_sha256=sha(BUILD / "pcm.so"), started=time.strftime("%FT%TZ", time.gmtime()),
                    cpus=len(os.sched_getaffinity(0)), machine=platform.machine(), kernel=platform.release(),
                    load_before=os.getloadavg(), runs=runs)
        if options.refusals:
            info.update(rows=refusals(root, programs, runs), injector=sha(BUILD / "analysis_io.so"),
                        load_after=os.getloadavg())
            print(json.dumps(info, allow_nan=False))
            return
        cases = [*analysis_cost.CASES, "prefix", "wide24"]
        info["analysis"] = [analysis_pair(root, programs, case, runs) for case in cases]
        capture = io.StringIO()
        with redirect_stdout(capture):
            benchmark.run([("before", programs["control"]), ("current", programs["trial"])],
                          ("status", "duplex", "preview24", "program16", "program24", "program32"),
                          runs, observations=True)
        info.update(native=json.loads(capture.getvalue()), load_after=os.getloadavg())
    print(json.dumps(info, allow_nan=False))


if __name__ == "__main__":
    main()
