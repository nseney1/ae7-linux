"""Independent byte and peak oracle for finite generated stereo patterns."""
from fractions import Fraction
import math
import struct

from peaks import FACTORS, convolution
from resample import direct, kernel, ratio


WIDTH = {"S16_LE": 16, "S24_IN32_LE": 24, "S32_LE": 32}


def pack(frames, fmt):
    pair = struct.Struct("<hh" if fmt == "S16_LE" else "<ii")
    return b"".join(pair.pack(*frame) for frame in frames)


def input_frames(n, fmt):
    """Unrelated left and right extrema, low bits, ties and a final pulse."""
    half = 1 << (WIDTH[fmt]-1)
    pattern = [(-half, half-1), (0, -1), (1, 0), (half//4, 0), (0, -half//8),
               (half-1, 1), (half//16+1, -2), (0, 0)]
    return [pattern[i % len(pattern)] for i in range(n-1)] + [(0, -half)]


def quantized(x, bits, seed, index):
    # Index the modular sequence directly so no loop or chunk state
    # is shared with the executable. Round a rational before packing.
    scale = 1 << (bits-1)
    y = Fraction(x) * scale
    if seed:
        p = 2147483647
        a = seed*pow(48271, 2*index+1, p) % p
        b = a*48271 % p
        y += Fraction(a-b, p)
    code = round(y)
    if not -scale <= code < scale:
        raise ValueError("target range")
    return code


def reference(spec, frames, measure=True):
    rate, out_rate = spec["rate_hz"], spec["output_hz"]
    bits, target = WIDTH[spec["format"]], WIDTH[spec["output_format"]]
    # Accumulate in exact integer units. /16 is the filter denominator,
    # /2 is fixed attenuation. This gives raw units of 2^-(bits+4).
    taps = [-1, 4, 10, 4, -1]
    left, right = [0]*(len(frames)+4), [0]*(len(frames)+4)
    for i, (l, r) in enumerate(frames):
        for j, h in enumerate(taps):
            left[i+j] += l*h
            right[i+j] += r*h
    start = 2 if spec["tail"] == "aligned" else 0
    end = len(left)-start
    gain = minimum = 0.
    kept = []
    for l, r in zip(left[start:end], right[start:end], strict=True):
        l, r = l / 2**(bits+4), r / 2**(bits+4)
        if "linked" in spec["stages"]:
            m = max(abs(l), abs(r))
            delta = 20*math.log10(m)+20 if m else -math.inf
            reduction = (0 if delta <= -3 else -.75*delta if delta >= 3
                         else -.75*(delta+3)**2/12)
            seconds = .001 if reduction < gain else .01
            gain += (reduction-gain)*(-math.expm1(-1/(rate*seconds)))
            minimum = min(gain, minimum)
            factor = 10**(gain/20)
            l, r = l*factor, r*factor
        kept.append((l, r))
    p, q = ratio(rate, out_rate)
    delay = 0
    if rate != out_rate:
        taps = kernel(p, q)
        delay = len(taps)//2
        sides = [direct([x*2**31 for x in side], p, q, taps) for side in zip(*kept, strict=True)]
        kept = list(zip(*sides, strict=True))
    a, b = spec["seeds"] or [None, None]
    words = [(quantized(l, target, a, i), quantized(r, target, b, i))
             for i, (l, r) in enumerate(kept)]
    factor = FACTORS[out_rate]
    summary = dict(full=len(left), start=start, kept=end-start, frames=len(words), factor=factor,
                   rate_hz=out_rate, format=spec["output_format"], fir_delay_frames=2, minimum_db=minimum,
                   src_tick_hz=rate*p, src_delay_ticks=delay,
                   src_lookahead_frames=max((delay + j*q)//p - j*q//p for j in range(p)),
                   qualified=False, state="unqualified", sample_peak=[], peak=[])
    if measure:
        for side in zip(*words, strict=True):
            summary["sample_peak"].append(max(map(abs, side))/2**(target-1))
            high = convolution([x << (32-target) for x in side], factor)
            summary["peak"].append(max(map(abs, high)))
    data = pack(words, spec["output_format"])
    return data, dict(summary, bytes=len(data))
