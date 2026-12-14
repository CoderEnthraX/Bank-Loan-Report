#!/usr/bin/env python3
"""Analysis of trades_candle.pkl (the user's 3-candle strong OB) -> results_candle.json + printed tables.
Run: python3 -I analyze_candle.py OUTDIR"""
import sys, os, json, pickle
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
BASE_GROUPS = A.groups

VARS = ('main', 'relaxed', 'long', 'relaxed_long')


def groups(rs):
    G = [g for g in BASE_GROUPS(rs) if g[0] not in ('OB strength', 'Premium / discount in the leg')]
    G.insert(0, ('Candle 3 close', 'closed beyond candle 2 (above its high for longs)', lambda r: r['x_c3_close_beyond_c2']))
    G.insert(1, ('Candle 3 close', 'closed inside candle 2', lambda r: not r['x_c3_close_beyond_c2']))
    G.insert(2, ('Candle 2 colour', 'with the trade (green for longs)', lambda r: r['x_c2_with']))
    G.insert(3, ('Candle 2 colour', 'against the trade', lambda r: not r['x_c2_with']))
    G.insert(4, ('Candle 3 colour', 'with the trade', lambda r: r['x_c3_with']))
    G.insert(5, ('Candle 3 colour', 'against the trade', lambda r: not r['x_c3_with']))
    return G


def uniq(rs):
    """one trade per LTF signal (several overlapping OBs can give the same FVG entry): keep the first (tightest stop wins nothing)"""
    seen = set(); out = []
    for r in sorted(rs, key=lambda r: (r['t_sig'], r['d'], -r['top'] if r['d'] == 1 else r['bot'])):
        k = (r['tf'], r['t_sig'], r['d'], r['entry'])
        if k in seen: continue
        seen.add(k); out.append(r)
    return out


if __name__ == '__main__':
    out = sys.argv[1]
    T = [r for r in pickle.load(open(os.path.join(out, 'trades_candle.pkl'), 'rb')) if r['filled']]
    A.groups = groups
    res = {'variants': [], 'within': [], 'cond': {}, 'cost': []}
    for tf in ('H1', 'H4'):
        for vn in VARS:
            for strong in (True, False):
                f = [r for r in T if r['tf'] == tf and r['variant'] == vn and r['strong'] == strong]
                for dd, rs in (('all OBs', f), ('one per signal', uniq(f))):
                    n, rt = A.rates(rs)
                    tr = [r for r in rs if r['t_sig'] < A.SPLIT]; te = [r for r in rs if r['t_sig'] >= A.SPLIT]
                    res['variants'].append(dict(tf=tf, variant=vn, strong=strong, dedup=dd, filled=n, tp=rt, n_tr=len(tr), n_te=len(te),
                                                tp_tr=A.rates(tr)[1], tp_te=A.rates(te)[1], p4=A.pval(sum(r['tp4'] for r in rs), n, A.RAND[3]),
                                                mfe_med=float(np.median([r['mfe'] for r in rs])),
                                                net2=float(np.mean([(2 if r['tp4'] else -1) - 0.23 / r['R'] for r in rs])),
                                                R_med=float(np.median([r['R'] for r in rs]))))
                    if dd == 'all OBs':
                        res['within'].append(dict(tf=tf, variant=vn, strong=strong, n=n, w=[A.within(rs, h) for h in (0.5, 1, 1.5, 2)]))
        rs = [r for r in T if r['tf'] == tf and r['variant'] == 'main' and r['strong']]
        res['cond'][tf] = dict(n=len(rs), tp=A.rates(rs)[1], rows=A.table(rs))
    json.dump(res, open(os.path.join(out, 'results_candle.json'), 'w'), indent=1, default=float)
    for v in res['variants']:
        print('%s %-12s %-6s %-14s n %5d TP %s | 21-23 %s | 24-26 %s | p %.3f net2R %+.3f R$ %.2f' % (
            v['tf'], v['variant'], 'strong' if v['strong'] else 'swept', v['dedup'], v['filled'], ' '.join('%4.1f' % (100 * x) for x in v['tp']),
            ' '.join('%4.1f' % (100 * x) for x in v['tp_tr']), ' '.join('%4.1f' % (100 * x) for x in v['tp_te']), v['p4'], v['net2'], v['R_med']))
    for w in res['within']:
        if w['variant'] == 'main' and w['strong']:
            print('within', w['tf'], [[round(100 * x, 1) for x in ws] for ws in w['w']])
    for tf in ('H1', 'H4'):
        c = res['cond'][tf]
        print('\n== conditions %s strong main n=%d TP %s' % (tf, c['n'], ' '.join('%.1f' % (100 * x) for x in c['tp'])))
        for r in c['rows']:
            print('%-40s %-45s n %4d TP %s  TP4 21-23 %5.1f (%4d) 24-26 %5.1f (%4d) p %.3f %s' % (r['feature'], r['group'], r['n'],
                  ' '.join('%4.1f' % (100 * x) for x in r['tp']), 100 * r['tp4_tr'], r['n_tr'], 100 * r['tp4_te'], r['n_te'], r['p_rand4'], 'HOLDS' if r['holds'] else ''))
