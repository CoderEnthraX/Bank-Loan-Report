#!/usr/bin/env python3
"""The user's STRONG order block (3 candles on H1 / H4), and its 'swept' twin for comparison.
Bullish: candle 1 red (close < open) = the OB; candle 2 does NOT sweep candle 1 (low2 >= low1); candle 3's high above candle 2's
high (high3 > high2), wherever candle 3 closes. Bearish mirrored: candle 1 green, high2 <= high1, low3 < low2.
strong=False: the same pattern but candle 2 sweeps candle 1 (low2 < low1 / high2 > high1).
OB zone = candle 1's high - low; live from the close of candle 3. Output: candle_obs.pkl {(TF, 'candle', True): [ob dicts]}.
Run: python3 -I candle_obs.py M1.npz OUTDIR [lt]"""
import sys, os, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trades import bars

if __name__ == '__main__':
    npz, out = sys.argv[1], sys.argv[2]
    d = dict(np.load(npz))
    res = {}
    lt = len(sys.argv) > 3 and sys.argv[3] == 'lt'               # lt: the 5m / 15m order blocks (entries on M1)
    for tf, P in ((('M5', 300), ('M15', 900)) if lt else (('H1', 3600), ('H4', 14400))):
        B = bars(d, P); o, h, l, c, t = B['o'], B['h'], B['l'], B['c'], B['t']
        obs = []
        for i in range(2, len(t)):
            a, b = i - 2, i - 1
            for dirn in (1, -1):
                if dirn == 1:
                    if not (c[a] < o[a] and h[i] > h[b]): continue
                    strong = l[b] >= l[a]
                else:
                    if not (c[a] > o[a] and l[i] < l[b]): continue
                    strong = h[b] <= h[a]
                obs.append(dict(uid=len(obs), d=dirn, b1=a, top=float(h[a]), bot=float(l[a]), t1=int(t[a]), t_conf=int(t[i]) + P,
                                t_sup=int(t[i]) + P, strong=bool(strong), lg_p=0.0, lg_x=0.0,
                                x_c3_close_beyond_c2=bool(c[i] > h[b]) if dirn == 1 else bool(c[i] < l[b]),
                                x_c2_with=bool(c[b] > o[b]) if dirn == 1 else bool(c[b] < o[b]),
                                x_c3_with=bool(c[i] > o[i]) if dirn == 1 else bool(c[i] < o[i])))
        res[(tf, 'candle', True)] = obs
        print(tf, len(t), 'bars', len(obs), 'patterns', sum(x['strong'] for x in obs), 'strong', flush=True)
    pickle.dump(res, open(os.path.join(out, 'candle_obs_lt.pkl' if lt else 'candle_obs.pkl'), 'wb'))
