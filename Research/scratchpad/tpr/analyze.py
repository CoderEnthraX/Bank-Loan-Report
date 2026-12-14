"""TP1-4 / stop rates of every setup by trading context, and the rules that raise TP4, chosen on 2021-2023 and checked on 2024-2026.
usage: python3 -I analyze.py -> $SP/tpr/analysis.pkl + analysis.txt"""
import sys, os, pickle, itertools
import numpy as np
SP = '/tmp/claude-0/-home-user-Bank-Loan-Report/21ed2550-acec-5cf1-bf01-a24cbf22fe18/scratchpad'
TPS = (0.6, 1.0, 1.5, 2.0)
SPLIT = 1704067200 + 2 * 3600            # 2024-01-01 server time (GMT+2)
SETUPS = {'vw': 'VWAP retest', 'sn': 'Sniper', 'smc': 'SMC order block'}


def load(tf):
    S = dict(np.load(SP + '/tpr/sig_%d.npz' % tf)); Fz = dict(np.load(SP + '/tpr/feat_%d.npz' % tf)); names = list(Fz['names'])
    out = {}
    for a in SETUPS:
        ok = S[a + '_filled'] & (S[a + '_end'] >= 0)
        X = Fz[a + '_X'][ok].astype(float); fx = {k: X[:, i] for i, k in enumerate(names)}
        d = S[a + '_d'][ok].astype(float); r = np.abs(S[a + '_e'] - S[a + '_s'])[ok]; at = Fz[a + '_atr'][ok]
        g = {}                                   # trade-relative context (positive = in favour of the trade)
        g['VWAP distance with the trade (ATR)'] = fx['vwDistAtr'] * d
        g['VWAP band position with the trade (SD)'] = fx['vwBand'] * d
        g['VWAP slope with the trade'] = fx['vwSlope'] * d
        g['VWAP crosses today (chop)'] = fx['vwCross']
        g['Day range / average daily range'] = fx['dayRangeAdr']
        g['Day move with the trade (ATR)'] = fx['dayMoveAtr'] * d
        g['Position in day range (0 = cheap for the trade)'] = np.where(d > 0, fx['dayPos'], 1 - fx['dayPos'])
        g['Previous day candle with the trade'] = fx['pdDir'] * d
        g['ADX (trend strength)'] = fx['adx']
        g['DI direction with the trade'] = fx['diDir'] * d
        g['Efficiency ratio (20)'] = fx['effRatio']
        g['Choppiness index'] = fx['chop']
        g['Chart EMA50 side with the trade'] = fx['emaSide'] * d
        g['Chart EMA50 slope with the trade'] = fx['emaSlope'] * d
        g['Last 20 candles move with the trade (ATR)'] = fx['move20'] * d
        g['Last 5 candles move with the trade (ATR)'] = fx['move5'] * d
        g['Position in 50-candle range (0 = discount for the trade)'] = np.where(d > 0, fx['rangePos50'], 1 - fx['rangePos50'])
        g['ATR vs its normal level'] = fx['atrPct']
        g['Signal candle body (ATR)'] = fx['bodyAtr']
        g['Signal candle colour with the trade'] = fx['barDir'] * d
        g['Relative volume of signal candle'] = fx['relVol']
        g['Liquidity swept against the trade (last 3 candles)'] = np.where(d > 0, fx['sweepLow3'], fx['sweepHigh3'])
        g['Liquidity swept with the trade (last 3 candles)'] = np.where(d > 0, fx['sweepHigh3'], fx['sweepLow3'])
        g['Room to previous-day high/low (R)'] = np.where(d > 0, fx['roomPdh'], fx['roomPdl']) * at / r
        g['Room to 30-candle swing high/low (R)'] = np.where(d > 0, fx['roomSwH'], fx['roomSwL']) * at / r
        g['Stop size (ATR)'] = r / at
        g['Hour (server time)'] = fx['hour']
        g['Weekday (0 = Mon)'] = fx['dow']
        for nm, lab in (('h1', 'H1'), ('h4', 'H4'), ('d1', 'D1')):
            if nm + 'Side' in fx:
                g[lab + ' EMA50 side with the trade (bias)'] = fx[nm + 'Side'] * d
                g[lab + ' EMA50 slope with the trade'] = fx[nm + 'Slope'] * d
                g[lab + ' 10-candle move with the trade'] = fx[nm + 'Move'] * d
        g['Entry inside an H1 FVG of the trade direction'] = np.where(d > 0, fx['inFvgU'], fx['inFvgD'])
        g['Entry inside an H1 FVG against the trade'] = np.where(d > 0, fx['inFvgD'], fx['inFvgU'])
        htf = g.get('H4 EMA50 side with the trade (bias)', g.get('D1 EMA50 side with the trade (bias)'))
        mv = g['Last 5 candles move with the trade (ATR)']
        g['Type: 1 continuation / 2 pullback / 3 reversal'] = np.where(htf < 0, 3, np.where(mv < 0, 2, 1)).astype(float)
        adx = fx['adx']; ch = fx['vwCross']
        g['Day type: 1 trend / 2 normal / 3 range'] = np.where((adx >= 25) & (ch <= 2), 1, np.where((adx < 20) | (ch >= 5), 3, 2)).astype(float)
        out[a] = dict(t=S[a + '_bar_srv'][ok], mfe=S[a + '_mfe'][ok], d=d, g=g)
    return out


def rates(mfe, m):
    n = int(m.sum())
    if n == 0: return dict(n=0, tp=[np.nan] * 4, sl=np.nan)
    x = mfe[m]
    return dict(n=n, tp=[float(np.mean(x >= q)) for q in TPS], sl=float(np.mean(x < TPS[0])))


def buckets(v, tr, k=5):
    u = np.unique(v[tr & ~np.isnan(v)])
    if len(u) <= 6:
        return [('= %g' % x, v == x) for x in u]
    q = np.unique(np.nanquantile(v[tr], np.linspace(0, 1, k + 1)))
    out = []
    for i in range(len(q) - 1):
        lo, hi = q[i], q[i + 1]
        m = (v >= lo) & ((v < hi) if i < len(q) - 2 else (v <= hi))
        out.append(('%.2f .. %.2f' % (lo, hi), m))
    return out


def search(D, keep=0.5, minn=150):
    """single and paired conditions (threshold at train deciles, keep >= `keep` of the train signals): best train TP4 rate"""
    tr = D['t'] < SPLIT; te = ~tr; mfe = D['mfe']
    base_tr = np.mean(mfe[tr] >= 2.0); conds = []
    for nm, v in D['g'].items():
        vv = np.nan_to_num(v, nan=-1e9)
        u = np.unique(v[tr])
        ths = u if len(u) <= 6 else np.unique(np.nanquantile(v[tr], np.linspace(0.05, 0.6, 12)))
        for th in ths:
            for sd in ('>=', '<='):
                m = vv >= th if sd == '>=' else (vv <= th) & (vv > -1e8)
                if m[tr].mean() >= keep and m[tr].sum() >= minn:
                    conds.append(('%s %s %.3g' % (nm, sd, th), m))
    sc = [(np.mean(mfe[tr & m] >= 2.0), c, m) for c, m in conds]
    sc.sort(key=lambda x: -x[0]); top = sc[:40]
    pairs = []
    for (a1, c1, m1), (a2, c2, m2) in itertools.combinations(top, 2):
        m = m1 & m2
        if m[tr].mean() >= keep and m[tr].sum() >= minn:
            pairs.append((np.mean(mfe[tr & m] >= 2.0), c1 + '  AND  ' + c2, m))
    pairs.sort(key=lambda x: -x[0])
    res = []
    for s, c, m in sc[:10] + pairs[:10]:
        res.append(dict(rule=c, keep_tr=float(m[tr].mean()), keep_te=float(m[te].mean()), tr=rates(mfe, tr & m), te=rates(mfe, te & m)))
    return dict(base_tr=rates(mfe, tr), base_te=rates(mfe, te), rules=res)


def main():
    R = {}
    lines = []
    for tf in (5, 15, 60):
        data = load(tf)
        data['grid'] = {k: (np.concatenate([data[a][k] for a in SETUPS]) if k != 'g' else
                            {f: np.concatenate([data[a]['g'][f] for a in SETUPS]) for f in data['vw']['g']}) for k in ('t', 'mfe', 'd', 'g')}
        for a in list(SETUPS) + ['grid']:
            D = data[a]; tr = D['t'] < SPLIT; te = ~tr
            if len(D['t']) < 200:
                lines.append('%s TF%d: only %d signals - skipped' % (a, tf, len(D['t']))); continue
            tab = {}
            for nm, v in D['g'].items():
                tab[nm] = [(lab, rates(D['mfe'], tr & m), rates(D['mfe'], te & m)) for lab, m in buckets(v, tr)]
            se = search(D)
            R[(a, tf)] = dict(n=len(D['t']), all=rates(D['mfe'], np.ones(len(D['t']), bool)), tab=tab, search=se)
            b = se['base_tr']; bt = se['base_te']
            lines.append('\n=== %s %s: %d signals  TP4 train %.1f%% test %.1f%%' % (a, 'M%d' % tf if tf < 60 else 'H1', len(D['t']), 100 * b['tp'][3], 100 * bt['tp'][3]))
            for r in se['rules'][:6] + se['rules'][10:14]:
                lines.append('  TP4 tr %.1f%% te %.1f%% (keep %.0f%%/%.0f%%) TP1 te %.1f%%  %s' % (100 * r['tr']['tp'][3], 100 * r['te']['tp'][3], 100 * r['keep_tr'],
                                                                                                    100 * r['keep_te'], 100 * r['te']['tp'][0], r['rule']))
            # strongest single-feature spreads (test-confirmed): bucket with best and worst TP4 on train, test rate of the same buckets
            spread = []
            for nm, rows in tab.items():
                ok = [x for x in rows if x[1]['n'] >= 100 and x[2]['n'] >= 60]
                if len(ok) < 2: continue
                hi = max(ok, key=lambda x: x[1]['tp'][3]); lo = min(ok, key=lambda x: x[1]['tp'][3])
                spread.append((hi[2]['tp'][3] - lo[2]['tp'][3], nm, hi, lo))
            spread.sort(key=lambda x: -x[0])
            for sp, nm, hi, lo in spread[:6]:
                lines.append('    %-55s best %s: TP4 tr %.1f te %.1f | worst %s: tr %.1f te %.1f' % (nm, hi[0], 100 * hi[1]['tp'][3], 100 * hi[2]['tp'][3], lo[0],
                                                                                                    100 * lo[1]['tp'][3], 100 * lo[2]['tp'][3]))
    pickle.dump(R, open(SP + '/tpr/analysis.pkl', 'wb'))
    open(SP + '/tpr/analysis.txt', 'w').write('\n'.join(lines))
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
