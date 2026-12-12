"""noise level of the random-walk path: 5-minute bars of 2025 (Jun-Dec, 08-22 server) are rebuilt from their O/H/L/C with bridge();
the 1-minute bars inside the simulated path are compared with the real ones.  usage: python3 -I calib.py NPZ"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import vigro_bt as V
from bridge import bridge

d = V.load(sys.argv[1], dict(V.DEF))
m = d['srv'] < V.ts('2026-01-01')
srv, H, L, O, C = d['srv'][m], d['H'][m], d['L'][m], d['O'][m], d['C'][m]
g = srv // 300
u, first, cnt = np.unique(g, return_index=True, return_counts=True)
hr = (u * 300) // 3600 % 24
first = first[(cnt == 5) & (hr >= 8) & (hr < 22)]
rng = np.random.default_rng(1)
first = first[rng.choice(len(first), min(20000, len(first)), replace=False)]


def stat(rs, R):
    return rs.sum() / R, (rs >= 1.0).mean(), float(np.argmax(rs) == 0)


real = []
for f in first:
    R = H[f:f + 5].max() - L[f:f + 5].min()
    if R > 0:
        real.append(stat(H[f:f + 5] - L[f:f + 5], R))
real = np.array(real)
print('real 2025 (%d five-minute bars): sum of 1-min ranges / 5-min range: mean %.3f median %.3f | share of 1-min ranges >= $1: %.3f'
      % (len(real), real[:, 0].mean(), np.median(real[:, 0]), real[:, 1].mean()))
args = [a for a in sys.argv[2:] if not a.startswith('spm=')]
spm = int(([a[4:] for a in sys.argv[2:] if a.startswith('spm=')] or ['60'])[0])   # steps a minute (60 = the backtest's path_n)
for k in [float(a) for a in (args or ['0.5', '0.6', '0.7', '0.8', '0.9'])]:
    sim = []
    for f in first:
        o, c, h, l = O[f], C[f + 4], H[f:f + 5].max(), L[f:f + 5].min()
        if h - l <= 0:
            continue
        p = np.array(bridge(o, h, l, c, 5 * spm, k, rng))
        rs = np.array([p[j * spm:(j + 1) * spm + 1].max() - p[j * spm:(j + 1) * spm + 1].min() for j in range(5)])
        sim.append(stat(rs, h - l))
    sim = np.array(sim)
    print('kappa %.2f: mean %.3f median %.3f | share >= $1: %.3f' % (k, sim[:, 0].mean(), np.median(sim[:, 0]), sim[:, 1].mean()))
