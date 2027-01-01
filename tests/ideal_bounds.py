"""Check the actual ideal-sinc recurrence tables from a disposable executable.

Standard input contains only the generated integer pairs, never any samples.
The analytic hypotheses and bounds are in docs/specs/audio-quality/ideal.md.
"""
from decimal import Decimal, localcontext
from fractions import Fraction as Q
import math
import sys

from quality_evidence import emit, parse, require


RADII = [24, 8, 5, 4, 3]
STEPS = 1_700_000
U = Q(1, 2**53)


def numbers(pairs, count):
    require(type(pairs) is list and len(pairs) == count)
    result = []
    for entry in pairs:
        require(type(entry) is list and len(entry) == 2)
        a, b = entry
        require(type(a) is type(b) is int and 2**52 <= abs(a) < 2**53 and 0 <= b <= 256)
        result.append(Q(a, 2**b))
    return result


def atan(q):
    return sum(Q((-1)**j, (2*j+1)*q**(2*j+1)) for j in range(40))


def half_step(weights, multipliers):
    # Machin with alternating terms. The omitted part is bounded by
    # 20/(81*5**81). The decimal exponentials are rounded to 70 digits.
    # Here 0 < t < 91 and both outer exponentials have slope <= 1.
    # The absolute slack includes their rounding and the error in pi.
    pi = 16*atan(5) - 4*atan(239)
    slack = Q(1, 10**46)
    require(Q(20, 81*5**81) < slack/1000)
    error = magnitude = Q(0)
    with localcontext() as ctx:
        ctx.prec = 70
        for k, (w, r) in enumerate(zip(weights, multipliers, strict=True), -120):
            require(0 < w < 1 and 0 < r <= 1)
            t = (Decimal(k)*Decimal("0.3")).exp()
            require(0 < t < 91)
            w0 = Q(3, 10)*Q(t)*Q((-t/2).exp())/pi
            r0 = Q((-t).exp())
            d = max(r, r0+slack)
            require(d <= 1)
            total = STEPS if d == 1 else min(STEPS, 1/(1-d))
            slope = total**2
            error += 2*((abs(w-w0)+slack)*total + (w0+slack)*(abs(r-r0)+slack)*slope)
            magnitude += 2*w*total
    require(error < Q(5, 10**9) and magnitude < 11)
    length = 2*STEPS + 150
    rounding = 11*length*U/(1-length*U)
    require(rounding < Q(5, 10**9))
    cost = Q(1, 10**9) + error + rounding
    require(cost < Q(2, 10**8))
    return dict(coefficient=float(error), magnitude=float(magnitude), roundoff=float(rounding),
                half=float(cost))


def grid(weights):
    offset = guard = 0
    error = Q(2, 10**8)
    levels = []
    for level, m in enumerate(RADII, 1):
        # Exact Lagrange coefficients for a point halfway from 0 to 1.
        nodes = range(1-m, m+1)
        rule = [math.prod(Q(1-2*j, 2*(i-j)) for j in nodes if j != i) for i in range(0, -m, -1)]
        rounded = weights[offset:offset+m]
        offset += m
        guard += (m-1)*(64 >> level)
        require(2*sum(rule) == 1 and 2*sum(map(abs, rule)) < 3)
        coefficient = 2*sum(abs(x-y) for x, y in zip(rounded, rule, strict=True))
        length = 3*m
        require(2*(coefficient + 2*sum(map(abs, rounded))*length*U/(1-length*U)) < Q(1, 10**11))
        term = ((Q(22, 7)/2**level)**(2*m) * math.prod(Q(2*j+1, 2)**2 for j in range(m))
                / math.factorial(2*m))
        error = 2*sum(map(abs, rule))*error + term + Q(1, 10**11)
        levels.append(float(error))
    require(guard <= 16*64 and error < Q(7, 10**6))
    lower, upper = Q(999992, 10**6), Q(100032, 10**5)
    require(lower*(1+error)*(1+3*U) < 1)
    require(upper*(1-error-Q(22, 7)**2/(8*64**2))*(1-3*U) > 1)
    require(upper/lower*(1+5*U) < Q(100033, 10**5))
    return dict(levels=levels, guard_ticks=guard, ratio=float(upper/lower))


def main():
    require(len(sys.argv) == 1)
    raw = sys.stdin.buffer.read(16385)
    require(len(raw) <= 16384)
    data = parse(raw)
    require(type(data) is dict and set(data) == {"weights", "multipliers", "radii", "midpoint"})
    require(data["radii"] == RADII and all(type(v) is int for v in data["radii"]))
    values = half_step(numbers(data["weights"], 136), numbers(data["multipliers"], 136))
    values.update(grid(numbers(data["midpoint"], sum(RADII))))
    return emit(values, 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, RecursionError):
        print("invalid ideal tables", file=sys.stderr)
        sys.exit(1)
