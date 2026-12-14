"""Context of every signal, known at the close of its signal candle (no look-ahead).
usage: python3 -I features.py TF -> $SP/tpr/feat_TF.npz (one row per signal of sig_TF.npz, keys <setup>_X and names)"""
import sys, os
import numpy as np
SP = '/tmp/claude-0/-home-user-Bank-Loan-Report/21ed2550-acec-5cf1-bf01-a24cbf22fe18/scratchpad'
TF = int(sys.argv[1]); SEC = TF * 60
M = dict(np.load(SP + '/snr/m1.npz')); MS = M['srv']; NM = len(MS)


def bars(sec):
    k = MS // sec * sec
    st = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; en = np.r_[st[1:], NM]
    return dict(t=k[st], o=M['o'][st], h=np.maximum.reduceat(M['h'], st), l=np.minimum.reduceat(M['l'], st), c=M['c'][en - 1],
                v=np.add.reduceat(M['v'], st).astype(float), tc=MS[en - 1] + 60)


def ema(x, n):
    a = 2.0 / (n + 1); out = np.empty_like(x); out[0] = x[0]
    for i in range(1, len(x)): out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def rma(x, n):
    out = np.empty_like(x); out[0] = x[0]
    for i in range(1, len(x)): out[i] = (out[i - 1] * (n - 1) + x[i]) / n
    return out


def atr(b, n=14):
    pc = np.r_[b['c'][0], b['c'][:-1]]
    tr = np.maximum(b['h'] - b['l'], np.maximum(abs(b['h'] - pc), abs(b['l'] - pc)))
    return rma(tr, n), tr


def roll_max(x, n):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    p = np.r_[np.full(n - 1, x[0]), x]; return sw(p, n).max(1)


def roll_min(x, n):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    p = np.r_[np.full(n - 1, x[0]), x]; return sw(p, n).min(1)


B = bars(SEC); n = len(B['t']); o, h, l, c, v = B['o'], B['h'], B['l'], B['c'], B['v']
A, TR = atr(B)
F = {}
# ---- day (server day) context
day = B['t'] // 86400
dst = np.r_[0, np.nonzero(np.diff(day))[0] + 1]; dg = np.repeat(np.arange(len(dst)), np.diff(np.r_[dst, n]))
dOpen = o[dst][dg]
dHi = np.empty(n); dLo = np.empty(n); vw = np.empty(n); vsd = np.empty(n); xc = np.zeros(n)
tp = (h + l + c) / 3
for g in range(len(dst)):
    a = dst[g]; z = dst[g + 1] if g + 1 < len(dst) else n
    dHi[a:z] = np.maximum.accumulate(h[a:z]); dLo[a:z] = np.minimum.accumulate(l[a:z])
    vv = np.maximum(v[a:z], 1); cv = np.cumsum(vv); w = np.cumsum(vv * tp[a:z]) / cv
    vw[a:z] = w; vsd[a:z] = np.sqrt(np.maximum(np.cumsum(vv * tp[a:z] ** 2) / cv - w ** 2, 0))
    side = np.sign(c[a:z] - w); xc[a:z] = np.r_[0, np.cumsum(np.abs(np.diff(side)) > 0)]
# previous day high / low / close, average daily range (10 days)
dH = np.maximum.reduceat(h, dst); dL = np.minimum.reduceat(l, dst); dC = c[np.r_[dst[1:], n] - 1]; dO = o[dst]
pdh = np.r_[np.nan, dH[:-1]][dg]; pdl = np.r_[np.nan, dL[:-1]][dg]
pdDir = np.r_[0, np.sign(dC - dO)[:-1]][dg]
rng = dH - dL; adr = np.array([np.mean(rng[max(0, g - 10):g]) if g > 0 else np.nan for g in range(len(dst))])[dg]
F['vwDistAtr'] = (c - vw) / A                # signed, made trade-relative later
F['vwBand'] = (c - vw) / np.maximum(vsd, 1e-9)
F['vwSlope'] = (vw - np.r_[vw[:5], vw[:-5]]) / A
F['vwCross'] = xc
F['dayRangeAdr'] = (dHi - dLo) / adr
F['dayMoveAtr'] = (c - dOpen) / A
F['dayPos'] = (c - dLo) / np.maximum(dHi - dLo, 1e-9)       # 0 = day low, 1 = day high
F['pdDir'] = pdDir
F['roomPdh'] = (pdh - c) / A; F['roomPdl'] = (c - pdl) / A
# ---- trend / range on the chart timeframe
pdm = np.r_[0, np.maximum(h[1:] - h[:-1], 0)]; ndm = np.r_[0, np.maximum(l[:-1] - l[1:], 0)]
pdm2 = np.where(pdm > ndm, pdm, 0); ndm2 = np.where(ndm > pdm, ndm, 0)
pdi = 100 * rma(pdm2, 14) / A; ndi = 100 * rma(ndm2, 14) / A
F['adx'] = rma(100 * np.abs(pdi - ndi) / np.maximum(pdi + ndi, 1e-9), 14)
F['diDir'] = np.sign(pdi - ndi)
ch = np.abs(c - np.r_[np.full(20, c[0]), c[:-20]]); vol = np.convolve(np.abs(np.diff(c, prepend=c[0])), np.ones(20), 'full')[:n]
F['effRatio'] = ch / np.maximum(vol, 1e-9)
F['chop'] = 100 * np.log10(np.convolve(TR, np.ones(14), 'full')[:n] / np.maximum(roll_max(h, 14) - roll_min(l, 14), 1e-9)) / np.log10(14)
e20, e50 = ema(c, 20), ema(c, 50)
F['emaSide'] = np.sign(c - e50); F['emaSlope'] = (e50 - np.r_[e50[:10], e50[:-10]]) / A
F['move20'] = (c - np.r_[np.full(20, c[0]), c[:-20]]) / A           # recent swing direction
F['move5'] = (c - np.r_[np.full(5, c[0]), c[:-5]]) / A
hh = roll_max(h, 50); ll = roll_min(l, 50)
F['rangePos50'] = (c - ll) / np.maximum(hh - ll, 1e-9)
F['atrPct'] = A / np.array([np.median(A[max(0, i - 500):i + 1]) for i in range(n)]) if n < 60000 else A / rma(A, 500)
F['bodyAtr'] = np.abs(c - o) / A; F['barDir'] = np.sign(c - o)
F['relVol'] = v / np.maximum(rma(v, 20), 1)
# liquidity sweep in the last 3 candles: took the previous day / session extreme and closed back inside
sh = roll_max(np.r_[h[0], h[:-1]], 30); sl_ = roll_min(np.r_[l[0], l[:-1]], 30)           # 30-candle swing before this candle
F['sweepLow'] = ((l < sl_) & (c > sl_)).astype(float); F['sweepHigh'] = ((h > sh) & (c < sh)).astype(float)
F['sweepLow3'] = roll_max(F['sweepLow'], 3); F['sweepHigh3'] = roll_max(F['sweepHigh'], 3)
F['roomSwH'] = (sh - c) / A; F['roomSwL'] = (c - sl_) / A
# ---- session (server time GMT+2/+3: London ~ 09-12, New York ~ 15-19)
hr = (B['t'] % 86400) // 3600
F['hour'] = hr.astype(float); F['dow'] = ((B['t'] // 86400 + 4) % 7).astype(float)
# ---- higher timeframes (last CLOSED candle)
for nm, hs in (('h1', 3600), ('h4', 14400), ('d1', 86400)):
    if hs <= SEC and nm != 'd1':
        continue
    HB = bars(hs); he = ema(HB['c'], 50); ha, _ = atr(HB)
    k = np.searchsorted(HB['tc'], B['tc'], side='right') - 1            # last HTF candle closed at / before this candle's close
    k = np.clip(k, 0, len(HB['t']) - 1)
    F[nm + 'Side'] = np.sign(HB['c'][k] - he[k]); F[nm + 'Slope'] = ((he - np.r_[he[:5], he[:-5]]) / ha)[k]
    F[nm + 'Move'] = ((HB['c'] - np.r_[np.full(10, HB['c'][0]), HB['c'][:-10]]) / ha)[k]
# H1 fair value gaps still open: is the price inside a bullish / bearish FVG of H1 (formed in the last 48 H1 candles)?
HB = bars(3600); hk = np.searchsorted(HB['tc'], B['tc'], side='right') - 1
bu = HB['l'][2:] > HB['h'][:-2]; be = HB['h'][2:] < HB['l'][:-2]
fvgU = np.zeros(n); fvgD = np.zeros(n)
ub = np.nonzero(bu)[0] + 2; db = np.nonzero(be)[0] + 2
for arr, top_, bot_, out, isU in ((ub, HB['l'], HB['h'], fvgU, True), (db, HB['l'], HB['h'], fvgD, False)):
    for j in arr:                               # gap between candle j-2 and j
        lo_, hi_ = (HB['h'][j - 2], HB['l'][j]) if isU else (HB['h'][j], HB['l'][j - 2])
        a = np.searchsorted(hk, j, side='left'); z = np.searchsorted(hk, j + 48, side='right')
        seg = slice(a, z)
        inside = (l[seg] <= hi_) & (h[seg] >= lo_)
        out[seg] = np.maximum(out[seg], inside)
F['inFvgU'] = fvgU; F['inFvgD'] = fvgD
names = sorted(F)
X = np.column_stack([F[k] for k in names]).astype(np.float32)
S = dict(np.load(SP + '/tpr/sig_%d.npz' % TF))
res = dict(names=np.array(names))
for a in ('vw', 'sn', 'smc'):
    i = np.searchsorted(B['t'], S[a + '_bar_srv'])
    assert (B['t'][np.minimum(i, n - 1)] == S[a + '_bar_srv']).mean() > 0.99, a
    res[a + '_X'] = X[np.minimum(i, n - 1)]
    res[a + '_atr'] = A[np.minimum(i, n - 1)]
np.savez_compressed(SP + '/tpr/feat_%d.npz' % TF, **res)
print('features', len(names), 'bars', n, {a: res[a + '_X'].shape[0] for a in ('vw', 'sn', 'smc')})
