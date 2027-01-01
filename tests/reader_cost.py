"""A disposable scalar carrier check. Compare identical work on fixtures only."""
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
from quality_cost import BUILD, compare, sha


def candidate(root, lanes):
    # Use the generic production recipe, changing one predicate only.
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
    if lanes:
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
    if code.count(old) != 1:
        raise ValueError("review carrier scan before comparison")
    source.write_text(code.replace(old, new))
    binary = root / "build/ae7"
    subprocess.run(["blood", "build", "--offline", "-o", binary], cwd=root, check=True, timeout=150,
                   env=dict(os.environ, BLOOD_CPU="generic", BLOOD_CC="clang-19", BLOOD_OFFLINE="1"),
                   stdout=subprocess.PIPE)
    return binary


def exercise(root, binaries):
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
    return dict(exact_markers=exact, near_markers=near, lanes=lanes, tails=sorted(tails))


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--lanes", action="store_true", help="compare an eight-lane check instead")
    options = parser.parse_args()
    runs = options.runs
    if runs % 2 or not 4 <= runs <= 100:
        parser.error("expected an even number of runs from 4 to 100")
    if os.path.lexists("/dev/snd") or not os.geteuid():
        parser.error("requires an ordinary account without /dev/snd")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        programs = dict(control=BUILD / "ae7", trial=candidate(root, options.lanes))
        info = exercise(root, programs)
        info["variant"] = "lanes" if options.lanes else "scalar"
        info.update(sha256={k: sha(v) for k, v in programs.items()},
                    fixture_sha256=sha(BUILD / "pcm.so"), started=time.strftime("%FT%TZ", time.gmtime()),
                    cpus=len(os.sched_getaffinity(0)), machine=platform.machine(), kernel=platform.release(),
                    load_before=os.getloadavg(), runs=runs)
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
