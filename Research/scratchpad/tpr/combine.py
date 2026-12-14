"""Legs together, default vs best settings, per timeframe: each leg alone, all three one trade at a time (priority VWAP > Sniper > SMC on
the same minute), and the TradingView true grid (each leg its own slot; a trade is skipped while another leg holds the opposite direction).
Also the daily cap of 20 fills per leg (server day). Train 2021-2023 / test 2024 - Oct 2026. Exit at TP4 (2R) or the stop; no costs.
usage: python3 -I combine.py -> $SP/tpr/combine.json + printed table"""
import json, itertools
import numpy as np
SP = '/tmp/claude-0/-home-user-Bank-Loan-Report/21ed2550-acec-5cf1-bf01-a24cbf22fe18/scratchpad'
SPLIT = 1704067200 + 2 * 3600
LEGS = ('vw', 'sn', 'smc')


def leg(setup, tf, which):
    z = np.load('%s/tpr/trades_%s_%d.npz' % (SP, setup, tf))
    T = {k: z['%s_%s' % (which, k)] for k in ('t', 'd', 'mfe', 'end', 'jend', 'js')}
    # daily cap: 20 fills per server day per leg
    day = T["t"] // 86400
    o = np.argsort(T['js'], kind='stable'); keep = np.zeros(len(o), bool); cnt = {}
    for i in o:
        c = cnt.get(day[i], 0)
        if c < 20: keep[i] = True; cnt[day[i]] = c + 1
    return {k: v[keep] for k, v in T.items()}


def stats(T):
    out = {}
    for nm, m in (('tr', T['t'] < SPLIT), ('te', T['t'] >= SPLIT)):
        x = T['mfe'][m]; n = len(x); tp = [int(np.sum(x >= q - 1e-9)) for q in (0.6, 1.0, 1.5, 2.0)]
        out[nm] = dict(n=n, tp=tp, rate=[v / n if n else 0 for v in tp], netR=2 * tp[3] - (n - tp[3]))
    return out


def merge(legs, mode):
    """legs: list of trade dicts (priority order). mode 'one' = one trade at a time; 'grid' = one per leg, no opposite directions open"""
    ev = []
    for li, T in enumerate(legs):
        for i in range(len(T['t'])): ev.append((T['js'][i], li, i))
    ev.sort()
    open_ = {}                      # leg -> (end minute, dir)
    take = [np.zeros(len(T['t']), bool) for T in legs]
    for js, li, i in ev:
        open_ = {k: v for k, v in open_.items() if v[0] >= js}
        T = legs[li]
        if mode == 'one' and open_: continue
        if mode == 'grid' and (li in open_ or any(v[1] != T['d'][i] for v in open_.values())): continue
        take[li][i] = True; open_[li] = (T['jend'][i], T['d'][i])
    return {k: np.concatenate([T[k][take[j]] for j, T in enumerate(legs)]) for k in legs[0]}


def main():
    R = {}
    for tf in (5, 15, 60):
        for which in ('base', 'best'):
            L = [leg(s, tf, which) for s in LEGS]
            for s, T in zip(LEGS, L): R['%d_%s_%s' % (tf, which, s)] = stats(T)
            R['%d_%s_one' % (tf, which)] = stats(merge(L, 'one'))
            R['%d_%s_grid' % (tf, which)] = stats(merge(L, 'grid'))
        # one trade at a time: every mix of default / best per leg (does a leg's best setting crowd out the others?)
        mixes = []
        for combo in itertools.product(('base', 'best'), repeat=3):
            L = [leg(s, tf, w) for s, w in zip(LEGS, combo)]
            st = stats(merge(L, 'one')); mixes.append((combo, st))
        R['%d_onemix' % tf] = [(list(c), s) for c, s in mixes]
    json.dump(R, open(SP + '/tpr/combine.json', 'w'))
    for tf in (5, 15, 60):
        print('=== TF', tf)
        for k in LEGS + ('one', 'grid'):
            b = R['%d_base_%s' % (tf, k)]; s = R['%d_best_%s' % (tf, k)]
            print('  %-5s ' % k + '  '.join('%s: n %5d->%5d TP4 %5d->%5d (%.1f%%->%.1f%%) netR %+5d->%+5d' % (
                p, b[p]['n'], s[p]['n'], b[p]['tp'][3], s[p]['tp'][3], 100 * b[p]['rate'][3], 100 * s[p]['rate'][3], b[p]['netR'], s[p]['netR']) for p in ('tr', 'te')))
        for c, s in R['%d_onemix' % tf]:
            print('    one-at-a-time %-20s tr TP4 %5d (%.1f%%)  te TP4 %5d (%.1f%%)' % ('/'.join(c), s['tr']['tp'][3], 100 * s['tr']['rate'][3], s['te']['tp'][3], 100 * s['te']['rate'][3]))


if __name__ == '__main__':
    main()
