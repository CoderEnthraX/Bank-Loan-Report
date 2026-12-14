"""Deeper TP study: named trading scenarios, cross-setup confluence, 'veto' rules that drop only the worst signals,
yearly stability, and a combined context score (LightGBM fitted on 2021-2023, judged on 2024-2026).
usage: python3 -I deep.py -> $SP/tpr/deep.pkl + deep.txt"""
import sys, os, pickle, itertools, datetime
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import load, rates, SPLIT, SETUPS, SP, TPS

ALL = list(SETUPS) + ['grid']
TFN = {5: 'M5', 15: 'M15', 60: 'H1'}


def scenarios(g, t):
    """named, trader-readable contexts -> {scenario group: [(label, mask)]}"""
    S = {}
    v = g['VWAP distance with the trade (ATR)']; a = np.abs(v)
    zone = np.where(a <= 1, 'near VWAP (<=1 ATR)', np.where(a <= 2.5, 'mid (1-2.5 ATR)', 'far from VWAP (>2.5 ATR)'))
    side = np.where(v >= 0, 'on trade side', 'wrong side')
    typ = g['Type: 1 continuation / 2 pullback / 3 reversal']; tn = {1: 'continuation', 2: 'pullback', 3: 'reversal'}
    S['VWAP distance'] = [(z, zone == z) for z in ('near VWAP (<=1 ATR)', 'mid (1-2.5 ATR)', 'far from VWAP (>2.5 ATR)')]
    S['VWAP side (buy above / sell below)'] = [(s, side == s) for s in ('on trade side', 'wrong side')]
    S['Trade type (vs H4 trend)'] = [(tn[k], typ == k) for k in (1, 2, 3)]
    S['VWAP distance x trade type'] = [('%s + %s' % (z.split(' (')[0], tn[k]), (zone == z) & (typ == k))
                                       for z in ('near VWAP (<=1 ATR)', 'mid (1-2.5 ATR)', 'far from VWAP (>2.5 ATR)') for k in (1, 2, 3)]
    adx = g['ADX (trend strength)']; ef = g['Efficiency ratio (20)']
    dt = np.where((adx >= 25) & (ef >= 0.3), 1, np.where((adx < 20) & (ef < 0.2), 3, 2)); dn = {1: 'trending now', 2: 'normal', 3: 'ranging now'}
    S['Market now (live: ADX 14 + efficiency 20)'] = [(dn[k], dt == k) for k in (1, 2, 3)]
    hd = g['_hdtype']; hdir = g['_hddir']
    S['Day type (hindsight, whole day)'] = [('trend day', hd == 1), ('normal day', hd == 2), ('range day', hd == 3)]
    S['Hindsight: day closes in the trade direction'] = [('trend day with the trade', (hd == 1) & (hdir > 0)), ('trend day against the trade', (hd == 1) & (hdir < 0)),
                                                         ('other day, close with the trade', (hd != 1) & (hdir > 0)), ('other day, close against the trade', (hd != 1) & (hdir <= 0))]
    bias = g.get('H4 EMA50 side with the trade (bias)', g.get('D1 EMA50 side with the trade (bias)'))
    d1 = g['D1 EMA50 side with the trade (bias)']
    S['H4 bias'] = [('with the trade', bias > 0), ('against the trade', bias < 0)]
    S['D1 bias'] = [('with the trade', d1 > 0), ('against the trade', d1 < 0)]
    S['H4 + D1 bias'] = [('both with', (bias > 0) & (d1 > 0)), ('mixed', (bias > 0) != (d1 > 0)), ('both against', (bias < 0) & (d1 < 0))]
    S['Market now x H4 bias'] = [('%s, bias %s' % (dn[k], b), (dt == k) & ((bias > 0) == (b == 'with'))) for k in (1, 2, 3) for b in ('with', 'against')]
    fw = g['Entry inside an H1 FVG of the trade direction'] > 0; fa = g['Entry inside an H1 FVG against the trade'] > 0
    S['H1 fair value gap'] = [('inside FVG of trade direction', fw), ('inside FVG against trade', fa & ~fw), ('no FVG', ~fw & ~fa)]
    sa = g['Liquidity swept against the trade (last 3 candles)'] > 0; sw = g['Liquidity swept with the trade (last 3 candles)'] > 0
    S['Liquidity sweep (last 3 candles)'] = [('swept liquidity on the stop side (sweep & reverse)', sa & ~sw), ('swept liquidity in trade direction (chasing)', sw & ~sa),
                                             ('both', sa & sw), ('none', ~sa & ~sw)]
    pos = g['Position in day range (0 = cheap for the trade)']
    S['Price in day range'] = [('discount for the trade (0-33%)', pos <= 1 / 3), ('middle', (pos > 1 / 3) & (pos < 2 / 3)), ('premium for the trade (67-100%)', pos >= 2 / 3)]
    dm = g['Day move with the trade (ATR)']
    S['Day move so far'] = [('strongly against (< -2 ATR)', dm < -2), ('small (-2..2 ATR)', np.abs(dm) <= 2), ('extended with (> 2 ATR)', dm > 2)]
    rm = g['Room to 30-candle swing high/low (R)']
    S['Room to next swing (R)'] = [('swing already broken (<0)', rm < 0), ('blocked (0-1R)', (rm >= 0) & (rm < 1)), ('1-2R', (rm >= 1) & (rm < 2)), ('open (>=2R)', rm >= 2)]
    h = g['Hour (server time)']
    S['Session (server time)'] = [('Asia 01-09', (h >= 1) & (h < 10)), ('London 10-14', (h >= 10) & (h < 15)), ('New York 15-19', (h >= 15) & (h < 20)), ('late 20-00', (h >= 20) | (h < 1))]
    ef = g['Efficiency ratio (20)']
    S['Market state (efficiency ratio 20)'] = [('choppy (<0.15)', ef < 0.15), ('mixed (0.15-0.30)', (ef >= 0.15) & (ef < 0.30)), ('trending (>=0.30)', ef >= 0.30)]
    cf = g['_confluence']
    S['Confluence with another setup (same direction, +-3 candles)'] = [('yes', cf > 0), ('no', cf == 0)]
    return S


def confluence(data):
    """for each signal: does another setup give the same direction within +-3 chart candles"""
    tf_sec = data['_tf'] * 60
    for a in SETUPS:
        c = np.zeros(len(data[a]['t']))
        for b in SETUPS:
            if b == a: continue
            tb = data[b]['t']; db = data[b]['d']; o = np.argsort(tb); tb = tb[o]; db = db[o]
            for i, (t, d) in enumerate(zip(data[a]['t'], data[a]['d'])):
                lo = np.searchsorted(tb, t - 3 * tf_sec); hi = np.searchsorted(tb, t + 3 * tf_sec, 'right')
                if np.any(db[lo:hi] == d): c[i] = 1
        data[a]['g']['_confluence'] = c


def hindsight(data):
    """whole-day type and close direction of each signal's server day (NOT known at entry; shows where the TP4 hits come from)"""
    M = np.load(SP + '/snr/m1.npz'); ms = M['srv']; day = ms // 86400
    st = np.r_[0, np.nonzero(np.diff(day))[0] + 1]; en = np.r_[st[1:], len(ms)]
    dO = M['o'][st]; dC = M['c'][en - 1]; dH = np.maximum.reduceat(M['h'], st); dL = np.minimum.reduceat(M['l'], st); rg = dH - dL
    adr = np.array([np.mean(rg[max(0, i - 10):i]) if i else rg[0] for i in range(len(st))])
    body = np.abs(dC - dO) / np.maximum(rg, 1e-9)
    typ = np.where((body >= 0.55) & (rg >= 0.8 * adr), 1, np.where((body <= 0.25) | (rg < 0.7 * adr), 3, 2)); dd = np.sign(dC - dO); keys = day[st]
    for a in SETUPS:
        i = np.clip(np.searchsorted(keys, data[a]['t'] // 86400), 0, len(keys) - 1)
        data[a]['g']['_hdtype'] = typ[i].astype(float); data[a]['g']['_hddir'] = dd[i] * data[a]['d']


def years(t):
    return np.array([datetime.datetime.fromtimestamp(int(x), datetime.timezone.utc).year for x in t])


def veto_search(D, max_drop=0.25, minn=60):
    """greedy: add up to 3 'skip' conditions, each the train-optimal one, keeping >= 1-max_drop of train signals in total"""
    tr = D['t'] < SPLIT; mfe = D['mfe']; keep = np.ones(len(mfe), bool); chosen = []
    cands = []
    for nm, v in D['g'].items():
        if nm.startswith('_'): continue
        vv = np.nan_to_num(v, nan=np.nanmedian(v)); u = np.unique(vv[tr])
        ths = u if len(u) <= 6 else np.unique(np.quantile(vv[tr], [0.03, 0.05, 0.08, 0.1, 0.15, 0.2, 0.8, 0.85, 0.9, 0.92, 0.95, 0.97]))
        for th in ths:
            for sd in ('>=', '<='):
                m = vv >= th if sd == '>=' else vv <= th
                if 0.02 <= m[tr].mean() <= 0.15 and m[tr].sum() >= minn:
                    cands.append(('%s %s %.3g' % (nm, sd, th), m))
    for step in range(3):
        best = None
        for c, m in cands:
            k2 = keep & ~m
            if k2[tr].mean() < 1 - max_drop or c in chosen: continue
            # demand the skipped group itself is clearly bad on train (not just a rate lift by chance)
            sk = tr & keep & m
            if sk.sum() < minn: continue
            r_sk = np.mean(mfe[sk] >= 2.0); r_k = np.mean(mfe[tr & k2] >= 2.0)
            score = r_k - np.mean(mfe[tr & keep] >= 2.0)
            if r_sk < np.mean(mfe[tr & keep] >= 2.0) - 0.06 and (best is None or score > best[0]):
                best = (score, c, m)
        if best is None or best[0] < 0.003: break
        chosen.append(best[1]); keep &= ~best[2]
    return chosen, keep


def score_model(D):
    """LightGBM on train contexts -> quintiles of the test score; does a combined context rank TP4 at all?"""
    import lightgbm as lgb
    from sklearn.metrics import roc_auc_score
    names = [k for k in D['g'] if not k.startswith('_')] + ['_confluence']
    X = np.column_stack([D['g'][k] for k in names]); y = (D['mfe'] >= 2.0).astype(int)
    tr = D['t'] < SPLIT; te = ~tr
    if tr.sum() < 400 or te.sum() < 200: return None
    m = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=8, min_child_samples=60, subsample=0.8, subsample_freq=1,
                           colsample_bytree=0.7, reg_lambda=5, verbose=-1, random_state=1)
    m.fit(X[tr], y[tr]); p = m.predict_proba(X[te])[:, 1]
    auc = roc_auc_score(y[te], p)
    q = np.quantile(p, np.linspace(0, 1, 6)); qi = np.clip(np.searchsorted(q, p, 'right') - 1, 0, 4)
    top = [float(np.mean(y[te][qi == i])) for i in range(5)]
    imp = sorted(zip(m.feature_importances_, names), reverse=True)[:8]
    return dict(auc=float(auc), quint=top, imp=[n for _, n in imp])


def main():
    R = {}; L = []
    for tf in (5, 15, 60):
        data = load(tf); data['_tf'] = tf; confluence(data); hindsight(data)
        data['grid'] = {k: (np.concatenate([data[a][k] for a in SETUPS]) if k != 'g' else
                            {f: np.concatenate([data[a]['g'][f] for a in SETUPS]) for f in data['vw']['g']}) for k in ('t', 'mfe', 'd', 'g')}
        for a in ALL:
            D = data[a]
            if len(D['t']) < 200: continue
            tr = D['t'] < SPLIT; te = ~tr; mfe = D['mfe']; yr = years(D['t'])
            sc = {}
            for grp, rows in scenarios(D['g'], D['t']).items():
                sc[grp] = [(lab, rates(mfe, m), rates(mfe, tr & m), rates(mfe, te & m)) for lab, m in rows]
            chosen, keep = veto_search(D)
            vt = dict(rules=chosen, all=rates(mfe, keep), tr=rates(mfe, tr & keep), te=rates(mfe, te & keep),
                      base_tr=rates(mfe, tr), base_te=rates(mfe, te), keep_tr=float(keep[tr].mean()), keep_te=float(keep[te].mean()),
                      yearly=[(int(y), rates(mfe, yr == y), rates(mfe, (yr == y) & keep)) for y in np.unique(yr)])
            sm = score_model(D)
            R[(a, tf)] = dict(scen=sc, veto=vt, model=sm, n=len(mfe), all=rates(mfe, np.ones(len(mfe), bool)),
                              yearly=[(int(y), rates(mfe, yr == y)) for y in np.unique(yr)])
            L.append('\n=== %s %s  n=%d  TP1-4 %s  SL %.1f' % (a, TFN[tf], len(mfe), ' / '.join('%.1f' % (100 * x) for x in R[(a, tf)]['all']['tp']), 100 * R[(a, tf)]['all']['sl']))
            L.append('  veto %s -> keep %.0f%%/%.0f%%  TP4 tr %.1f->%.1f  te %.1f->%.1f   TP1 te %.1f->%.1f' % (
                chosen, 100 * vt['keep_tr'], 100 * vt['keep_te'], 100 * vt['base_tr']['tp'][3], 100 * vt['tr']['tp'][3],
                100 * vt['base_te']['tp'][3], 100 * vt['te']['tp'][3], 100 * vt['base_te']['tp'][0], 100 * vt['te']['tp'][0]))
            L.append('  yearly TP4 base/veto: ' + '  '.join('%d %.0f/%.0f' % (y, 100 * b['tp'][3], 100 * k['tp'][3]) for y, b, k in vt['yearly']))
            if sm: L.append('  model AUC %.3f  test TP4 by score quintile %s  top: %s' % (sm['auc'], ' '.join('%.0f' % (100 * x) for x in sm['quint']), ', '.join(sm['imp'][:5])))
            for grp, rows in sc.items():
                L.append('  [%s] ' % grp + ' | '.join('%s n%d TP4 %.0f (tr %.0f te %.0f) TP2 %.0f SL %.0f' % (lab, al['n'], 100 * al['tp'][3], 100 * t1['tp'][3] if t1['n'] else -1,
                                                                                                         100 * t2['tp'][3] if t2['n'] else -1, 100 * al['tp'][1] if al['n'] else -1,
                                                                                                         100 * al['sl'] if al['n'] else -1)
                                                       for lab, al, t1, t2 in rows))
    pickle.dump(R, open(SP + '/tpr/deep.pkl', 'wb')); open(SP + '/tpr/deep.txt', 'w').write('\n'.join(L)); print('\n'.join(L))


if __name__ == '__main__':
    main()
