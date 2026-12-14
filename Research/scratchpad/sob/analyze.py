#!/usr/bin/env python3
"""Condition analysis of trades.pkl -> results.json + printed tables. Run: python3 -I analyze.py OUTDIR"""
import sys, os, json, pickle, math, datetime as dt
import numpy as np

SPLIT = 1704067200 + 7200          # 2024-01-01 00:00 server time
RAND = [2 / 3, 1 / 2, 2 / 5, 1 / 3]  # kR before a 1R stop on a random walk: 1 / (1 + k)


def rates(rs):
    n = len(rs)
    return n, [sum(r['tp%d' % q] for r in rs) / n if n else float('nan') for q in (1, 2, 3, 4)]


def within(rs, hours):
    """share of trades whose TPq was hit within `hours` of the fill"""
    out = []
    for q in (1, 2, 3, 4):
        out.append(sum(1 for r in rs if r['tp%d' % q] and r['t_tp%d' % q] - r['fill_t'] <= hours * 3600) / len(rs) if rs else float('nan'))
    return out


def pval(k, n, p):
    """two-sided normal approximation of a binomial test"""
    if n == 0: return float('nan')
    z = (k - n * p) / math.sqrt(n * p * (1 - p))
    return math.erfc(abs(z) / math.sqrt(2))


def session(t):
    h = dt.datetime.fromtimestamp(t - 7200, dt.UTC).hour   # roughly UTC (server is UTC+2/+3)
    return 'Asia 00-07 UTC' if h < 7 else 'London 07-12 UTC' if h < 12 else 'New York 12-17 UTC' if h < 17 else 'Late 17-24 UTC'


def groups(rs):
    """(feature, label, predicate) list; numeric features in terciles of the 2021-23 trades"""
    G = []
    tr = [r for r in rs if r['t_sig'] < SPLIT]
    G.append(('OB strength', 'strong (IDM swept before the BOS / CHOCH)', lambda r: r['strong']))
    G.append(('OB strength', 'not strong', lambda r: not r['strong']))
    G.append(('Direction', 'long', lambda r: r['d'] == 1))
    G.append(('Direction', 'short', lambda r: r['d'] == -1))
    for n in (20, 50, 100, 200):
        G.append(('LTF EMA%d' % n, 'price on the trade side', lambda r, n=n: r['ltf_ema%d' % n]))
        G.append(('LTF EMA%d' % n, 'price against', lambda r, n=n: not r['ltf_ema%d' % n]))
    for n in (20, 50, 100, 200):
        G.append(('HTF EMA%d' % n, 'price on the trade side', lambda r, n=n: r['htf_ema%d' % n]))
        G.append(('HTF EMA%d' % n, 'price against', lambda r, n=n: not r['htf_ema%d' % n]))
    G.append(('LTF EMA stack 20>50>100>200', 'stacked with the trade', lambda r: r['ltf_stack']))
    G.append(('LTF EMA stack 20>50>100>200', 'not stacked', lambda r: not r['ltf_stack']))
    G.append(('HTF EMA stack 20>50>100>200', 'stacked with the trade', lambda r: r['htf_stack']))
    G.append(('HTF EMA stack 20>50>100>200', 'not stacked', lambda r: not r['htf_stack']))
    G.append(('Day VWAP', 'price on the trade side', lambda r: r['vwap_side']))
    G.append(('Day VWAP', 'price against', lambda r: not r['vwap_side']))
    G.append(('LTF OB candle before the FVG', 'yes (c1 opposite colour)', lambda r: r['ltf_ob']))
    G.append(('LTF OB candle before the FVG', 'no', lambda r: not r['ltf_ob']))
    G.append(('Premium / discount in the leg', 'discount half (longs low / shorts high)', lambda r: r['leg_pos'] == r['leg_pos'] and r['leg_pos'] < 0.5))
    G.append(('Premium / discount in the leg', 'premium half', lambda r: r['leg_pos'] == r['leg_pos'] and r['leg_pos'] >= 0.5))
    for s in ('Asia 00-07 UTC', 'London 07-12 UTC', 'New York 12-17 UTC', 'Late 17-24 UTC'):
        G.append(('Session of the signal', s, lambda r, s=s: session(r['t_sig']) == s))
    for f, name in (('ob_size_atr', 'HTF OB size (HTF ATR)'), ('R_atr_ltf', 'Stop distance (LTF ATR)'), ('fvg_atr', 'FVG size (LTF ATR)'),
                    ('disp_atr', 'Displacement candle range (LTF ATR)'), ('age_htf', 'OB age at the tap (HTF bars)'),
                    ('tap_depth', 'Tap depth into the OB (share of the OB)'), ('vwap_dist_atr', 'Distance from VWAP, trade side (LTF ATR)')):
        v = np.array([r[f] for r in tr if r[f] == r[f]])
        if len(v) < 9: continue
        a, b = np.quantile(v, [1 / 3, 2 / 3])
        G.append((name, 'low (< %.2f)' % a, lambda r, f=f, a=a: r[f] < a))
        G.append((name, 'mid (%.2f - %.2f)' % (a, b), lambda r, f=f, a=a, b=b: a <= r[f] < b))
        G.append((name, 'high (>= %.2f)' % b, lambda r, f=f, b=b: r[f] >= b))
    return G


def table(rs):
    n0, all_r = rates(rs)
    tr = [r for r in rs if r['t_sig'] < SPLIT]; te = [r for r in rs if r['t_sig'] >= SPLIT]
    _, trA = rates(tr); _, teA = rates(te)
    out = []
    for feat, lab, pr in groups(rs):
        g = [r for r in rs if pr(r)]
        if not g: continue
        n, rt = rates(g)
        gtr = [r for r in g if r['t_sig'] < SPLIT]; gte = [r for r in g if r['t_sig'] >= SPLIT]
        ntr, rtr = rates(gtr); nte, rte = rates(gte)
        k4 = sum(r['tp4'] for r in g)
        both = ntr >= 20 and nte >= 20 and rtr[3] - trA[3] >= 0.05 and rte[3] - teA[3] >= 0.05
        out.append(dict(feature=feat, group=lab, n=n, tp=rt, lift4=rt[3] - all_r[3], n_tr=ntr, tp4_tr=rtr[3], n_te=nte, tp4_te=rte[3],
                        p_rand4=pval(k4, n, RAND[3]), holds=both))
    return out


if __name__ == '__main__':
    out = sys.argv[1]
    T = pickle.load(open(os.path.join(out, 'trades.pkl'), 'rb'))
    res = {'variants': [], 'within': [], 'cond': {}, 'strong': []}
    for tf in ('H1', 'H4'):
        for sw in (True, False):
            for vn in ('main', 'relaxed', 'long', 'relaxed_long'):
                rs = [r for r in T if r['tf'] == tf and r['ob_swing'] == sw and r['variant'] == vn]
                f = [r for r in rs if r['filled']]
                n, rt = rates(f)
                tr = [r for r in f if r['t_sig'] < SPLIT]; te = [r for r in f if r['t_sig'] >= SPLIT]
                res['variants'].append(dict(tf=tf, swing=sw, variant=vn, setups=len(rs), filled=n, tp=rt, tp_tr=rates(tr)[1], tp_te=rates(te)[1],
                                            n_tr=len(tr), n_te=len(te), p4=pval(sum(r['tp4'] for r in f), n, RAND[3]),
                                            mfe_med=float(np.median([r['mfe'] for r in f])) if f else None))
                res['within'].append(dict(tf=tf, swing=sw, variant=vn, n=n, w=[within(f, h) for h in (0.5, 1, 1.5, 2)]))
                for strong in (True, False):
                    g = [r for r in f if bool(r['strong']) == strong]
                    res['strong'].append(dict(tf=tf, swing=sw, variant=vn, strong=strong, n=len(g), tp=rates(g)[1]))
    for tf in ('H1', 'H4'):
        rs = [r for r in T if r['tf'] == tf and not r['ob_swing'] and r['variant'] == 'relaxed_long' and r['filled']]
        res['cond'][tf] = dict(n=len(rs), tp=rates(rs)[1], rows=table(rs))
    json.dump(res, open(os.path.join(out, 'results.json'), 'w'), indent=1, default=float)
    for v in res['variants']:
        print('%s %-5s %-12s setups %3d filled %3d  TP %s  train %s test %s  p(TP4 vs 1/3) %.2f' % (
            v['tf'], 'swing' if v['swing'] else 'any', v['variant'], v['setups'], v['filled'], ' '.join('%4.1f' % (100 * x) for x in v['tp']),
            ' '.join('%4.1f' % (100 * x) for x in v['tp_tr']), ' '.join('%4.1f' % (100 * x) for x in v['tp_te']), v['p4']))
    for tf in ('H1', 'H4'):
        c = res['cond'][tf]
        print('\n== conditions %s (any OB candle, relaxed_long), n=%d, TP %s' % (tf, c['n'], ' '.join('%.1f' % (100 * x) for x in c['tp'])))
        for r in c['rows']:
            print('%-42s %-42s n %3d  TP %s  TP4 train %5.1f (%3d) test %5.1f (%3d) p %.3f %s' % (r['feature'], r['group'], r['n'],
                  ' '.join('%4.1f' % (100 * x) for x in r['tp']), 100 * r['tp4_tr'], r['n_tr'], 100 * r['tp4_te'], r['n_te'], r['p_rand4'], 'HOLDS' if r['holds'] else ''))
