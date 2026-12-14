"""Independent check: re-walk the M1 path minute by minute for random trades and compare fill / TP / stop with trades.pkl."""
import sys, pickle, random, numpy as np
d = dict(np.load(sys.argv[1])); T = pickle.load(open(sys.argv[2], 'rb'))
W = {'H1': 24 * 300, 'H4': 32 * 900}; WM = {'main': 1, 'relaxed': 1, 'long': 6, 'relaxed_long': 6}
srv, H, L = d['srv'], d['H'], d['L']
random.seed(7); bad = 0; sample = random.sample(T, 300)
for x in sample:
    e, s, dr = x['entry'], x['stop'], x['d']; R = abs(e - s)
    i = int(np.searchsorted(srv, x['t_sig'])); lim = x['t_sig'] + W[x['tf']] * WM[x['variant']]
    fill = None
    while i < len(srv) and srv[i] < lim:
        if (L[i] <= e if dr == 1 else H[i] >= e): fill = i; break
        i += 1
    if fill is None:
        ok = not x['filled']
    else:
        hit = [False] * 4; stopped = (L[fill] <= s if dr == 1 else H[fill] >= s); j = fill + 1
        while not stopped and j < len(srv) and srv[j] < srv[fill] + 30 * 86400:
            if (L[j] <= s if dr == 1 else H[j] >= s): stopped = True; break
            best = (H[j] - e) if dr == 1 else (e - L[j])
            for q, k in enumerate((0.5, 1, 1.5, 2)):
                if best >= k * R - 1e-9: hit[q] = True
            j += 1
        ok = x['filled'] and int(srv[fill]) == x['fill_t'] and hit == [x['tp%d' % q] for q in (1, 2, 3, 4)]
    bad += not ok
print('checked', len(sample), 'mismatches', bad)
