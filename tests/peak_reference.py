"""Continuous peak bounds for short synthetic integer vectors.

This independent offline oracle has no filter coefficients, time grid or
floating-point arithmetic in common with the finite Blood interpolator.
Its zero-extended signal model is not a DAC or a standards implementation.
"""
from fractions import Fraction
from functools import lru_cache
import heapq


# Fixed-point endpoints in units of one source count / UNIT.
UNIT = 1 << 80
MAX_WORK = 16384


def _atan(q):
    """Enclose atan(1/q) between adjacent alternating partial sums."""
    lo = sum(Fraction((-1)**j, (2*j+1)*q**(2*j+1)) for j in range(20))
    return lo, lo + Fraction(1, 41*q**41)


def _pi():
    a, b = _atan(5)
    c, d = _atan(239)
    # Machin's identity. Floor the lower endpoint and ceil the upper.
    return (16*a-4*d)*UNIT//1, -((4*c-16*b)*UNIT//1)


_PI_LO, _PI_HI = _pi()


@lru_cache(maxsize=512)
def _sine(r, den):
    """Enclose sin(pi*u)/pi for u = r/den in (0, 1/2], rational."""
    zlo = (_PI_LO*r)**2 // (UNIT*den**2)
    zhi = -(-(_PI_HI*r)**2 // (UNIT*den**2))
    # u is exactly representable on the original dyadic grid. The
    # extra window evaluates it on that grid divided by 40.
    lo = a = UNIT*r//den
    hi = b = -(-UNIT*r//den)
    for j in range(1, 15):
        divisor = UNIT*(2*j)*(2*j+1)
        a, b = a*zlo//divisor, -(-b*zhi//divisor)
        if j % 2:
            lo, hi = lo-b, hi-a
        else:
            lo, hi = lo+a, hi+b
    # The 14th partial sum is above the limit. Removing its last
    # positive term gives an enclosing lower bound.
    return lo-b, hi


def _midpoint(terms, k, den):
    # At noninteger k/den factor sin(pi*t) out of the cardinal sum.
    # Round each signed reciprocal term down and charge one unit for it.
    r = k % den
    s, t = _sine(min(r, den-r), den)
    lo = sum(word*den//(k-index*den) for index, word in terms)
    hi = lo + len(terms)
    small = max(0, lo, -hi)
    large = max(-lo, hi)
    return small*s//UNIT, -(-large*t//UNIT)


def _sinc(k, den):
    """Enclose sinc(k/den) in fixed units for any positive denominator."""
    whole, r = divmod(abs(k), den)
    if not r:
        return (0, 0) if whole else (UNIT, UNIT)
    lo, hi = _sine(min(r, den-r), den)
    lo, hi = lo*den//abs(k), -(-hi*den//abs(k))
    return (-hi, -lo) if whole % 2 else (lo, hi)


@lru_cache(maxsize=32768)
def _band(k, den):
    # Direct kernel at a rational offset. No normalization, frequency grid
    # or choice of finite support from the candidate algorithm enters here.
    s, t = _sinc(k, den)
    if not s and not t:
        return 0, 0
    a, b = _sinc(k, den*40)
    lo = max(0, a, -b)**8 // UNIT**7
    hi = -(-max(-a, b)**8 // UNIT**7)
    return min(s*lo, s*hi)//UNIT, -(-max(t*lo, t*hi)//UNIT)


def band_kernel(k, den):
    """Enclose sinc(t) sinc(t/40)^8 at t = k/den."""
    if type(k) is not int or type(den) is not int or den <= 0:
        raise ValueError("invalid kernel argument")
    a, b = _band(abs(k), den)
    return Fraction(a, UNIT), Fraction(b, UNIT)


def _band_midpoint(terms, k, den):
    lo = hi = 0
    for index, x in terms:
        a, b = _band(abs(k-index*den), den)
        lo += x*(a if x > 0 else b)
        hi += x*(b if x > 0 else a)
    return max(0, lo, -hi), max(-lo, hi)


def peak_interval(words, bits, *, budget=MAX_WORK):
    """Enclose sup |sum x[n] sinc(t-n)| in full-scale units, over real t.

    Maximum width is 2^-24 times the input sample peak. Reject rather than
    report a best-so-far value on work or dyadic precision exhaustion.
    """
    return _enclose(words, bits, budget, _midpoint)


def band_interval(words, bits, *, budget=MAX_WORK):
    """Same peak search with the exact sinc(t) sinc(t/40)^8 model."""
    return _enclose(words, bits, budget, _band_midpoint)


def _enclose(words, bits, budget, midpoint):
    if (type(bits) is not int or bits not in (16, 24, 32)
            or not isinstance(words, (tuple, list)) or not 1 <= len(words) <= 128):
        raise ValueError("invalid peak vector")
    rail = 1 << (bits-1)
    if any(type(x) is not int or not -rail <= x < rail for x in words):
        raise ValueError("invalid peak vector")
    if type(budget) is not int or not 1 <= budget <= MAX_WORK:
        raise ValueError("invalid peak budget")
    peak = max(map(abs, words))
    if not peak:
        return Fraction(0), Fraction(0)

    terms = [(i, x) for i, x in enumerate(words) if x]
    if midpoint is _midpoint:
        terms = [(i, (x if i % 2 == 0 else -x)*UNIT) for i, x in terms]
    total = sum(map(abs, words))
    # At distance >= D from the input, |y| <= total/(pi*D) < peak.
    distance = (total + 3*peak-1)//(3*peak)
    values = [0]*distance + [abs(x)*UNIT for x in words] + [0]*distance
    best = peak*UNIT
    tolerance = best >> 24
    heap = []

    def add(k, den, left, right):
        # sinc(t) = integral_0^1 cos(pi*v*t) dv, so |y''| <= pi^2*total/3.
        # The windowed model adds a factor of 1+8/1600 by the second
        # moment of the convolution of its nine unit-area boxes. Both
        # numerators are below ten. Both kernels are bounded by |sinc|.
        # Linear interpolation errs by at most sup|y''|/(8*den^2).
        error = -(-10*total*UNIT//(24*den**2))
        bound = max(left, right) + error
        heapq.heappush(heap, (-bound, k, den, left, right))

    for i in range(len(values)-1):
        add(i-distance, 1, values[i], values[i+1])
    for _ in range(budget):
        if -heap[0][0] <= best + tolerance:
            break
        _, k, den, left, right = heapq.heappop(heap)
        if den >= UNIT:
            raise ArithmeticError("peak budget exhausted")
        lower, upper = midpoint(terms, 2*k+1, 2*den)
        best = max(best, lower)
        add(2*k, 2*den, left, upper)
        add(2*k+1, 2*den, upper, right)
    top = max(best, -heap[0][0])
    if top > best + tolerance:
        raise ArithmeticError("peak budget exhausted")
    return Fraction(best, UNIT*rail), Fraction(top, UNIT*rail)
