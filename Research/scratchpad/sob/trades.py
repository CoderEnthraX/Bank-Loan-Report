#!/usr/bin/env python3
"""H1 / H4 strong order block -> M5 / M15 displacement FVG -> limit entry at the FVG -> stop at the OB's far edge.
Outcomes on the M1 path: 0.5R / 1R / 1.5R / 2R hit before the stop. Writes trades.pkl (one row per trade with features).
Run: python3 -I trades.py M1.npz OUTDIR [smc|candle]   (OUTDIR holds htf_obs.pkl / candle_obs.pkl)

Rules (bullish; bearish mirrored):
 1. HTF OB (SMC indicator, defaults) is live from the close of the bar it became tradable (t_sup).
 2. Tap: the first LTF bar whose low reaches the OB's top (near edge), within MAXAGE HTF bars. An LTF close below the
    OB's bottom (far edge) before the setup kills the OB.
 3. Displacement FVG after the tap (window W LTF bars from the tap bar; H1: 24 M5 bars = 2 h, H4: 32 M15 bars = 8 h; x6 in the
    'long' variants): candles c1 c2 c3 with low3 > high1 (the FVG),
    c2 bullish with body >= BODY of its range and range >= DISP x ATR14 (LTF) (main: 60% / 1.0 ATR; relaxed: 50% / 0.7 ATR), c2 at or after the tap bar, the move starting
    in the zone (min(low1, low2) <= OB top) and every low of c1..c3 above the OB bottom. The first such FVG is the setup.
 4. Entry: buy limit at low3 (the FVG's near edge) from the close of c3, valid W LTF bars; stop = OB bottom; R = entry - stop.
 5. M1 path: filled when an M1 low reaches the entry; a stop in the fill minute counts (targets in the fill minute do not);
    after that, a minute reaching both the stop and a target counts as the stop (conservative). Run until the stop or 2R,
    at most 30 days. No spread or commission.
"""
import sys, os, pickle, numpy as np

KS = (0.5, 1.0, 1.5, 2.0)
CFG = {'H1': dict(P=3600, L=300, W=24, MAXAGE=120), 'H4': dict(P=14400, L=900, W=32, MAXAGE=120),
       'M5': dict(P=300, L=60, W=10, MAXAGE=120), 'M15': dict(P=900, L=60, W=30, MAXAGE=120)}   # 5m / 15m OB: M1 entries, window 2 OB bars
VARIANTS = {'main': (0.6, 1.0, 1), 'relaxed': (0.5, 0.7, 1), 'long': (0.6, 1.0, 6), 'relaxed_long': (0.5, 0.7, 6)}


def bars(d, P):
    k = d['srv'] // P * P
    idx = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
    end = np.r_[idx[1:], len(k)]
    return dict(t=k[idx], o=d['O'][idx], h=np.maximum.reduceat(d['H'], idx), l=np.minimum.reduceat(d['L'], idx),
                c=d['C'][end - 1], v=np.add.reduceat(d['TV'], idx), i0=idx)


def ema(x, n):
    a = 2.0 / (n + 1); out = np.empty_like(x); m = x[0]
    for i in range(len(x)):
        m = x[i] if i == 0 else m + a * (x[i] - m); out[i] = m
    return out


def atr(B, n=14):
    pc = np.r_[B['c'][0], B['c'][:-1]]
    tr = np.maximum(B['h'] - B['l'], np.maximum(abs(B['h'] - pc), abs(B['l'] - pc)))
    out = np.empty_like(tr); m = tr[0]
    for i in range(len(tr)):
        m = tr[i] if i == 0 else m + (tr[i] - m) / n; out[i] = m
    return out


def vwap_day(B):
    day = B['t'] // 86400
    tp = (B['h'] + B['l'] + B['c']) / 3.0; v = np.maximum(B['v'], 1.0)
    out = np.empty_like(tp); s = sv = 0.0; cur = None
    for i in range(len(tp)):
        if day[i] != cur: cur = day[i]; s = sv = 0.0
        s += tp[i] * v[i]; sv += v[i]; out[i] = s / sv
    return out


def feats(B):
    F = {'atr': atr(B), 'vwap': vwap_day(B)}
    for n in (20, 50, 100, 200): F['ema%d' % n] = ema(B['c'], n)
    return F


def m1_outcome(d, j0, entry, stop, dirn, fill_until):
    """j0: first M1 index after the signal. Returns dict or None (not filled)."""
    H, L, T = d['H'], d['L'], d['srv']
    j1 = np.searchsorted(T, fill_until, 'left')
    seg = (L[j0:j1] <= entry) if dirn == 1 else (H[j0:j1] >= entry)
    if not seg.any(): return None
    f = j0 + int(np.argmax(seg))
    R = abs(entry - stop)
    out = {'fill_t': int(T[f]), 'hit': [False] * 4, 't_hit': [None] * 4}
    # fill minute: the stop only
    if (L[f] <= stop) if dirn == 1 else (H[f] >= stop):
        out.update(stop_t=int(T[f]), mfe=0.0); return out
    end = np.searchsorted(T, T[f] + 30 * 86400, 'left')
    h, l = H[f + 1:end], L[f + 1:end]
    st = (l <= stop) if dirn == 1 else (h >= stop)
    si = int(np.argmax(st)) if st.any() else len(st)
    fav = (h - entry) if dirn == 1 else (entry - l)
    for q, k in enumerate(KS):
        hk = fav[:si] >= k * R - 1e-9
        if hk.any():
            out['hit'][q] = True; out['t_hit'][q] = int(T[f + 1 + int(np.argmax(hk))])
    out['stop_t'] = int(T[f + 1 + si]) if si < len(st) else None
    out['mfe'] = float(fav[:si].max() / R) if si > 0 else 0.0
    return out


def run(d, obs, tf, HTF, HF, LTF, LF, BODY=0.6, DISP=1.0, WM=1):
    c = CFG[tf]; P, Lsec, W = c['P'], c['L'], c['W'] * WM
    lt, lo, lh, ll, lc = LTF['t'], LTF['o'], LTF['h'], LTF['l'], LTF['c']
    rows = []
    for ob in obs:
        dirn, top, bot = ob['d'], ob['top'], ob['bot']
        near, far = (top, bot) if dirn == 1 else (bot, top)
        ta = ob['t_sup']
        j = int(np.searchsorted(lt, ta, 'left'))
        jmax = int(np.searchsorted(lt, ta + c['MAXAGE'] * P, 'left'))
        tap = None
        while j < min(jmax, len(lt)):
            if (ll[j] <= near) if dirn == 1 else (lh[j] >= near): tap = j; break
            j += 1
        if tap is None: continue
        setup = None; dead = False
        for j in range(tap, min(tap + W, len(lt) - 1) + 1):
            if (lc[j] < far) if dirn == 1 else (lc[j] > far): dead = True; break
            if j - 1 < tap or j - 2 < 0: continue
            a, b = j - 2, j - 1                                       # c1, c2; c3 = j
            rng = lh[b] - ll[b]; body = abs(lc[b] - lo[b])
            if rng <= 0: continue
            if dirn == 1:
                ok = ll[j] > lh[a] and lc[b] > lo[b] and min(ll[a], ll[b]) <= near and min(ll[a], ll[b], ll[j]) > far
            else:
                ok = lh[j] < ll[a] and lc[b] < lo[b] and max(lh[a], lh[b]) >= near and max(lh[a], lh[b], lh[j]) < far
            if not ok: continue
            disp = body / rng >= BODY and rng >= DISP * LF['atr'][b]
            if disp: setup = (a, b, j); break
        if setup is None: continue
        a, b, j = setup
        entry = ll[j] if dirn == 1 else lh[j]
        R = abs(entry - far)
        t_sig = int(lt[j]) + Lsec
        j0 = int(np.searchsorted(d['srv'], t_sig, 'left'))
        res = m1_outcome(d, j0, entry, far, dirn, t_sig + W * Lsec)
        hi = int(np.searchsorted(HTF['t'], t_sig, 'right')) - 1 - 1   # last HTF bar closed by t_sig
        r = dict(tf=tf, uid=ob['uid'], strong=ob['strong'], d=dirn, top=top, bot=bot, t_ob=ob['t1'], t_sup=ta, t_tap=int(lt[tap]),
                 t_sig=t_sig, entry=entry, stop=far, R=R, filled=res is not None,
                 ob_size_atr=(top - bot) / HF['atr'][max(hi, 0)], R_atr_ltf=R / LF['atr'][b], fvg_atr=((ll[j] - lh[a]) if dirn == 1 else (ll[a] - lh[j])) / LF['atr'][b],
                 disp_atr=(lh[b] - ll[b]) / LF['atr'][b], disp_body=abs(lc[b] - lo[b]) / (lh[b] - ll[b]),
                 ltf_ob=(lc[a] < lo[a]) if dirn == 1 else (lc[a] > lo[a]),
                 age_htf=(int(lt[tap]) - ta) / P, tap_depth=((near - min(ll[tap:j + 1])) if dirn == 1 else (max(lh[tap:j + 1]) - near)) / max(top - bot, 1e-9),
                 leg_pos=(entry - ob['lg_p']) / (ob['lg_x'] - ob['lg_p']) if ob['lg_x'] != ob['lg_p'] else np.nan,
                 price=lc[j])
        r.update({k: v for k, v in ob.items() if k.startswith('x_')})
        for n in (20, 50, 100, 200):
            r['ltf_ema%d' % n] = dirn * (lc[j] - LF['ema%d' % n][j]) > 0          # price on the trade's side of the EMA
            r['htf_ema%d' % n] = dirn * (lc[j] - HF['ema%d' % n][max(hi, 0)]) > 0
        r['vwap_side'] = dirn * (lc[j] - LF['vwap'][j]) > 0
        r['vwap_dist_atr'] = dirn * (lc[j] - LF['vwap'][j]) / LF['atr'][b]
        r['ltf_stack'] = dirn * (LF['ema20'][j] - LF['ema50'][j]) > 0 and dirn * (LF['ema50'][j] - LF['ema100'][j]) > 0 and dirn * (LF['ema100'][j] - LF['ema200'][j]) > 0
        r['htf_stack'] = all(dirn * (HF['ema%d' % x][max(hi, 0)] - HF['ema%d' % y][max(hi, 0)]) > 0 for x, y in ((20, 50), (50, 100), (100, 200)))
        if res:
            r.update(fill_t=res['fill_t'], stop_t=res['stop_t'], mfe=res['mfe'])
            for q, k in enumerate(KS):
                r['tp%d' % (q + 1)] = res['hit'][q]; r['t_tp%d' % (q + 1)] = res['t_hit'][q]
        rows.append(r)
    return rows


if __name__ == '__main__':
    npz, out = sys.argv[1], sys.argv[2]
    d = dict(np.load(npz))
    mode = sys.argv[3] if len(sys.argv) > 3 else 'smc'          # smc: htf_obs.pkl (SMC indicator OBs); candle: candle_obs.pkl
    obs = pickle.load(open(os.path.join(out, {'smc': 'htf_obs.pkl', 'candle': 'candle_obs.pkl', 'candle_lt': 'candle_obs_lt.pkl'}[mode]), 'rb'))
    sets = (True, False) if mode == 'smc' else (True,)
    key = (lambda tf, sw: (tf, 0, sw)) if mode == 'smc' else (lambda tf, sw: (tf, 'candle', True))
    allrows = []
    for tf, ltf in ((('M5', 60), ('M15', 60)) if mode == 'candle_lt' else (('H1', 300), ('H4', 900))):
        HTF = bars(d, CFG[tf]['P']); LTF = bars(d, ltf)
        HF, LF = feats(HTF), feats(LTF)
        for swing in sets:
          for vn, (bd, dp, wm) in VARIANTS.items():
            rows = run(d, obs[key(tf, swing)], tf, HTF, HF, LTF, LF, bd, dp, wm)
            for r in rows: r['ob_swing'] = swing; r['variant'] = vn
            allrows += rows
            f = [r for r in rows if r['filled']]
            print(tf, 'swing' if swing else 'any', vn, 'OBs', len(obs[key(tf, swing)]), 'setups', len(rows), 'filled', len(f),
                  'TP%', [round(100 * np.mean([r['tp%d' % q] for r in f]), 1) for q in (1, 2, 3, 4)] if f else '-', flush=True)
    pickle.dump(allrows, open(os.path.join(out, {'smc': 'trades.pkl', 'candle': 'trades_candle.pkl', 'candle_lt': 'trades_candle_lt.pkl'}[mode]), 'wb'))
