"""random-walk price path inside one bar that starts at O, ends at C and touches exactly H and L (pieces of Brownian bridge).
The times of the high and the low are taken from a free random walk from O to C, so an up bar tends to make its low early and its
high late (as real bars do), instead of a coin flip."""
import math
import numpy as np


def _walk(n, rng):
    w = np.cumsum(np.r_[0.0, rng.standard_normal(n)])
    return w - np.arange(n + 1) / n * w[-1]             # bridge from 0 to 0


def bridge(o, h, l, c, n, kappa, rng):
    """n steps; noise per step = kappa * (H - L) / sqrt(n)"""
    if h - l < 1e-9:
        return [o, c]
    eps = 1e-9
    sig = kappa * (h - l) / math.sqrt(n)
    x = np.arange(n + 1) / n
    tH = 0 if o >= h - eps else (n if c >= h - eps else None)
    tL = 0 if o <= l + eps else (n if c <= l + eps else None)
    if tH is None or tL is None:
        free = o + (c - o) * x + sig * _walk(n, rng)    # where would a random walk from O to C make its high / low?
        if tH is None:
            tH = 1 + int(np.argmax(free[1:n]))
        if tL is None:
            tL = 1 + int(np.argmin(free[1:n]))
            if tL == tH:
                tL = tL + 1 if tL + 1 < n else tL - 1
    an = {0: o, n: c}
    an[tH] = h
    an[tL] = l
    ks = sorted(an)
    path = np.empty(n + 1)
    for t1, t2 in zip(ks[:-1], ks[1:]):
        m = t2 - t1
        xx = np.arange(m + 1) / m
        path[t1:t2 + 1] = an[t1] + (an[t2] - an[t1]) * xx + sig * _walk(m, rng)
    np.clip(path, l, h, out=path)
    return path.tolist()
