"""Q11. Generated placements only. No listener, equipment or asset inputs."""
from dataclasses import dataclass, replace
import itertools
import math
from statistics import fmean


@dataclass(frozen=True)
class Placement:
    identity: int
    ears: tuple
    response: tuple
    radius: float


def generated(identity, offset, radius):
    levels = [1.6*math.exp(-((i-15)/9)**2)+.55*math.exp(-((i-29)/7)**2) for i in range(33)]
    ears = tuple(tuple(v+offset+ear for v in levels) for ear in (-.05, .05))
    return Placement(identity, ("left", "right"), ears, radius)


def validate(training, held):
    if not training or not held:
        raise ValueError("missing placements")
    seen = set()
    for row in (*training, *held):
        if row.identity in seen:
            raise ValueError("repeated placement")
        seen.add(row.identity)
        if row.ears != ("left", "right"):
            raise ValueError("invalid ear labels")
        if len(row.response) != 2 or any(len(ear) != 33 or not all(map(math.isfinite, ear))
                                        for ear in row.response):
            raise ValueError("invalid response")
        if not math.isfinite(row.radius) or row.radius < 0:
            raise ValueError("invalid uncertainty")


def responses(weights):
    # One center tap and three nonnegative pairs, total exactly 160/160.
    # A nonnegative real response follows after removing four frames.
    for k in range(33):
        loss = sum(a*math.sin(k*math.pi*delay/64)**2
                   for a, delay in zip(weights, (1, 2, 4), strict=True))
        yield 20*math.log10(1-loss/40)


def train(training, simple):
    # Select an actual FIR by its frequency response, with no validation
    # measurements in the selection loop. A simple fit uses one tap pair.
    masked = []
    criteria = []
    for k in range(33):
        pts = [(ear[k], row.radius) for row in training for ear in row.response]
        low = min(v-u for v, u in pts)
        spread = max(v+u for v, u in pts)-low
        if low <= -12 or spread > 1:
            masked.append(k)
        criteria.append((fmean(v for v, _ in pts), 1/(1+spread*spread)))
    candidates = []
    for a, b, c in itertools.product(range(9), repeat=3):
        if a+b+c > 8 or (simple and (a or c)):
            continue
        gains = tuple(responses((a, b, c)))
        if any(abs(gains[k]) > 1e-12 for k in masked):
            continue
        if any(abs(x-y) > .6 for x, y in itertools.pairwise(gains)):
            continue
        loss = fmean(w*(x+y)**2 + .05*y*y for (x, w), y in zip(criteria, gains, strict=True))
        candidates.append((loss, (a, b, c)))
    return masked, min(candidates)


def assess(held, fit, unequal, delay, headroom):
    loss, weights = fit
    change = tuple(responses(weights))
    right = (0.,)*33 if unequal else change
    worst = lower = math.inf
    scores = []
    disparity = 0.
    for row in held:
        for ear, gain in zip(row.response, (change, right), strict=True):
            final = fmean((x+y)**2 for x, y in zip(ear, gain, strict=True))
            scores.append(final)
            benefit = fmean(x*x for x in ear)-final
            worst = min(worst, benefit)
            # The squared-error difference is affine in each uncertainty.
            lower = min(lower, benefit - 2*row.radius*fmean(map(abs, gain)))
        for l, r, a, b in zip(*row.response, change, right, strict=True):
            # Worst increase in absolute imbalance over the uncertainty interval.
            for d in (l-r-2*row.radius, l-r+2*row.radius, min(max(0., l-r-2*row.radius), l-r+2*row.radius)):
                disparity = max(disparity, abs(d+a-b)-abs(d))
    if not any(weights):
        decision = "no useful fit"
    elif disparity > 1e-12:
        decision = "balance loss"
    elif headroom < 0:
        decision = "headroom loss"
    elif delay > 4:
        decision = "delay loss"
    elif worst < .25:
        decision = "held-out loss"
    elif lower < .25:
        decision = "uncertain benefit"
    else:
        decision = "synthetic improvement"
    return dict(decision=decision, weights=weights, training_loss=loss, held_mse=fmean(scores),
                worst_nominal=worst, worst_lower=lower, balance_loss=disparity)


def study(case, method=None):
    if method not in (None, "dry", "simple", "flexible"):
        raise ValueError("unknown method")
    if case not in {"stable", "uncertain", "one-ear", "null", "variable", "unequal", "late",
                    "peak", "overlap", "duplicate", "swap", "empty", "missing", "invalid", "nonfinite"}:
        raise ValueError("unknown trial")
    training = [generated(i, x, .05) for i, x in enumerate((-.16, -.08, 0, .12, .16))]
    held = [generated(i, x, .5 if case == "uncertain" else .1)
            for i, x in enumerate((-.12, .03, .17), 5)]
    if case in {"null", "variable"}:
        for i, row in enumerate(training):
            ears = tuple(tuple(v if j != 15+i%2 else -18. if case == "null" else v+2
                               for j, v in enumerate(ear)) for ear in row.response)
            training[i] = replace(row, response=ears)
    if case == "one-ear":
        held[-1] = replace(held[-1], response=(held[-1].response[0], (0.,)*33))
    if case in {"overlap", "duplicate"}:
        held[-1] = training[0] if case == "overlap" else held[0]
    if case == "swap":
        held[0] = replace(held[0], ears=("right", "left"))
    if case == "invalid":
        held[0] = replace(held[0], radius=-.5)
    if case in {"missing", "nonfinite"}:
        right = (math.nan,)*33 if case == "nonfinite" else ()
        held[0] = replace(held[0], response=(held[0].response[0], right))
    if case == "empty":
        held = []
    validate(training, held)
    result = dict(training=len(training), held=len(held), qualified=False,
                  dry_mse=fmean(v*v for row in held for ear in row.response for v in ear))
    for name in ("simple", "flexible"):
        if method is not None and method != name:
            continue
        masked, fit = train(training, name == "simple")
        result["masked"] = masked
        result[name] = assess(held, fit, case == "unequal", 5 if case == "late" else 4,
                              -1 if case == "peak" else 0)
    return result
