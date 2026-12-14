#!/usr/bin/env python3
"""Python twin of Strong_OB_FVG (Pine): bar-by-bar port of the zone / tap / FVG / trade logic for one zone timeframe on one
chart timeframe, filters off, no live-zone cap. Compares the signal list with the research setups (trades_candle.pkl, strong,
main variant) and the Pine bar-level TP counts with the research M1 outcomes.
Run: python3 -I pine_twin.py M1.npz SOBDIR"""
import sys, os, pickle
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sob'))
from trades import bars  # noqa: E402

TPR = (0.5, 1.0, 1.5, 2.0)


def pine_atr(h, l, c, n=14):          # ta.atr: RMA of true range, seeded with the SMA of the first n values
    pc = np.r_[np.nan, c[:-1]]
    tr = np.where(np.isnan(pc), h - l, np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))))
    out = np.full(len(tr), np.nan)
    out[n - 1] = tr[:n].mean()
    for i in range(n, len(tr)):
        out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def run(B, H, P, W, maxAge=120, body=0.6, disp=1.0):
    o, h, l, c, t = B['o'], B['h'], B['l'], B['c'], B['t']
    Ho, Hh, Hl, Hc, Ht = H['o'], H['h'], H['l'], H['c'], H['t']
    hix = np.searchsorted(Ht, t, 'right') - 1                    # zone-timeframe bar holding each chart bar
    atr = pine_atr(h, l, c)
    obs, trs, sig = [], [], []
    for i in range(len(t)):
        # 1) trades
        for tr in list(trs):
            done = False
            if not tr['filled']:
                if i > tr['exp']: done = True
                elif (l[i] <= tr['e']) if tr['d'] == 1 else (h[i] >= tr['e']):
                    tr['filled'] = True; tr['row']['filled'] = True
                    done = (l[i] <= tr['sl']) if tr['d'] == 1 else (h[i] >= tr['sl'])
            elif (l[i] <= tr['sl']) if tr['d'] == 1 else (h[i] >= tr['sl']):
                done = True
            else:
                while tr['hits'] < 4 and ((h[i] >= tr['e'] + TPR[tr['hits']] * tr['r']) if tr['d'] == 1 else (l[i] <= tr['e'] - TPR[tr['hits']] * tr['r'])):
                    tr['hits'] += 1
                tr['row']['hits'] = tr['hits']
                done = tr['hits'] >= 4
            if done: trs.remove(tr)
        # 2) new zone: first chart bar of a new zone-timeframe bar N; pattern on N-3, N-2, N-1
        N = hix[i]
        if N >= 3 and (i == 0 or hix[i - 1] != N):
            a, b, k = N - 3, N - 2, N - 1
            bu = Hc[a] < Ho[a] and Hl[b] >= Hl[a] and Hh[k] > Hh[b]
            be = Hc[a] > Ho[a] and Hh[b] <= Hh[a] and Hl[k] < Hl[b]
            if bu or be:
                obs.append(dict(d=1 if bu else -1, top=Hh[a], bot=Hl[a], tEnd=Ht[k] + (maxAge + 1) * P, tap=-1, we=0))
        # 3) zones
        if i >= 2 and not np.isnan(atr[i - 1]):
            rB = h[i - 1] - l[i - 1]
            dOk = rB > 0 and abs(c[i - 1] - o[i - 1]) >= body * rB and rB >= disp * atr[i - 1]
            up = dOk and l[i] > h[i - 2] and c[i - 1] > o[i - 1]
            dn = dOk and h[i] < l[i - 2] and c[i - 1] < o[i - 1]
        else:
            up = dn = False
        for z in reversed(list(obs)):
            rm = False
            if z['tap'] < 0:
                if t[i] >= z['tEnd']: rm = True
                elif (l[i] <= z['top']) if z['d'] == 1 else (h[i] >= z['bot']):
                    z['tap'] = i; z['we'] = i + W
            if not rm and z['tap'] >= 0:
                if (c[i] < z['bot']) if z['d'] == 1 else (c[i] > z['top']): rm = True
                else:
                    if z['d'] == 1:
                        s = i - 1 >= z['tap'] and up and min(l[i - 2], l[i - 1]) <= z['top'] and min(l[i - 2], l[i - 1], l[i]) > z['bot']
                    else:
                        s = i - 1 >= z['tap'] and dn and max(h[i - 2], h[i - 1]) >= z['bot'] and max(h[i - 2], h[i - 1], h[i]) < z['top']
                    if s:
                        e = l[i] if z['d'] == 1 else h[i]; sl = z['bot'] if z['d'] == 1 else z['top']
                        row = dict(t_sig=int(t[i]) + (t[1] - t[0] if False else 0), d=z['d'], top=z['top'], entry=e, filled=False, hits=0, i=i)
                        sig.append(row)
                        trs.append(dict(d=z['d'], e=e, sl=sl, r=abs(e - sl), exp=i + W, filled=False, hits=0, row=row))
                        rm = True
                    elif i >= z['we']: rm = True
            if rm: obs.remove(z)
    return sig


if __name__ == '__main__':
    d = dict(np.load(sys.argv[1])); sob = sys.argv[2]
    R = pickle.load(open(os.path.join(sob, 'trades_candle.pkl'), 'rb'))
    for tf, P, L in (('H1', 3600, 300), ('H4', 14400, 900)):
        B, H = bars(d, L), bars(d, P)
        sig = run(B, H, P, int(round(2 * P / L)))
        for s in sig: s['t_sig'] = int(B['t'][s['i']]) + L
        ref = [r for r in R if r['tf'] == tf and r['strong'] and r['variant'] == 'main']
        kp = {(s['t_sig'], s['d'], round(s['top'], 2)): s for s in sig}
        kr = {(r['t_sig'], r['d'], round(r['top'], 2)): r for r in ref}
        both = kp.keys() & kr.keys()
        ent_bad = sum(abs(kp[k]['entry'] - kr[k]['entry']) > 1e-6 for k in both)
        onlyP = sorted(kp.keys() - kr.keys()); onlyR = sorted(kr.keys() - kp.keys())
        print(tf, 'twin', len(sig), 'research', len(ref), 'matched', len(both), 'entry diffs', ent_bad, 'twin only', len(onlyP), 'research only', len(onlyR))
        print('   first twin-only', [(k[0], k[1]) for k in onlyP[:5]], 'first research-only', [(k[0], k[1]) for k in onlyR[:5]])
        fp = [s for s in sig if s['filled']]; fr = [r for r in ref if r['filled']]
        print('   filled twin', len(fp), 'research', len(fr), '| bar-level TP% (Pine table)', [round(100 * np.mean([s['hits'] > q for s in fp]), 1) for q in range(4)],
              '| M1 TP% (research)', [round(100 * np.mean([r['tp%d' % (q + 1)] for r in fr]), 1) for q in range(4)])

    # filter check: the researched sets with Pine's timing (zone-timeframe values from the last CLOSED zone candle before the
    # signal candle opened; the research used the zone candle closed by the signal's close)
    from trades import ema
    for tf, P, L, name in (('H1', 3600, 300, 'H1 set'), ('H4', 14400, 900, 'H4 set')):
        B, H = bars(d, L), bars(d, P)
        sig = run(B, H, P, int(round(2 * P / L)))
        hix = np.searchsorted(H['t'], B['t'], 'right') - 1
        He = {n: ema(H['c'], n) for n in (20, 50, 100, 200)}; Ce = ema(B['c'], 200)
        R2 = {(r['t_sig'], r['d'], round(r['top'], 2)): r for r in R if r['tf'] == tf and r['strong'] and r['variant'] == 'main'}
        same = diff = 0
        for s in sig:
            i = s['i']; k = hix[i] - 1; dd = s['d']; r = R2[(int(B['t'][i]) + L, dd, round(s['top'], 2))]
            if tf == 'H1':
                pine = dd * (B['c'][i] - He[200][k]) > 0 and r['x_c3_with'] and r['disp_atr'] < 1.6
                res = r['htf_ema200'] and r['x_c3_with'] and r['disp_atr'] < 1.6
            else:
                stk = all(dd * (He[x][k] - He[y][k]) > 0 for x, y in ((20, 50), (50, 100), (100, 200)))
                pine = dd * (B['c'][i] - Ce[i]) > 0 and stk
                res = r['ltf_ema200'] and r['htf_stack']
            same += pine == res; diff += pine != res
        print(name, 'filter verdict same', same, 'different', diff)
