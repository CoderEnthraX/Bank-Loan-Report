"""TP research (asked 2026-12-14): every signal of the three setups at DEFAULT settings on gold M5 / M15 / H1, 2021 - 2 Oct 2026, with
the furthest TP reached before the stop (TP1-4 = 0.6 / 1 / 1.5 / 2 R; stop-first on M1; no costs, no force close).
Engines (all validated against the EA earlier): VWAP retest = bese/ref_gbe (via conf/confirm.engine, cfg {}), Sniper = snr/engine,
SMC order block = smcgrid/smc_twin.  usage: python3 -I build_signals.py TF(5|15|60) -> $SP/tpr/sig_TF.npz"""
import sys, os, time
SP = '/tmp/claude-0/-home-user-Bank-Loan-Report/21ed2550-acec-5cf1-bf01-a24cbf22fe18/scratchpad'
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ('conf', 'bese', 'gold', 'build', 'snr'):
    sys.path.insert(0, os.path.join(SP, p))
sys.path.insert(0, os.path.join(HERE, '..', 'smcgrid'))
import numpy as np
import engine as E, outcome as O

TF = int(sys.argv[1]); SEC = TF * 60
M = O.m1(); MS = M['srv']; MU = M['utc']
NM = len(MS)


def scan(js, d, e, s, lim, wait):
    mfe, end, lossR, exitR, jend, filled = O.scan(M['o'], M['h'], M['l'], M['c'], M['fc'], np.asarray(js, np.int64), np.asarray(d, np.int64),
                                                  np.asarray(e, float), np.asarray(s, float), np.asarray(lim, bool), np.asarray(wait, np.int64), False, 3.0)
    return mfe, end, filled, jend


out = {}
t0 = time.time()
# ---- Sniper
b = E.load(TF)
si, sd, se, ss, sf = E.run(TF, E.params())
o = O.outcomes(TF, si, sd, se, ss, entry_mode=0, usecut=False, cap=3.0)
out['sn'] = dict(bar_srv=b['t'][si].astype(np.int64), j=o['js'], d=sd.astype(int), e=se, s=ss, mfe=o['mfe'], end=o['end'], filled=o['filled'])
print('sniper', len(si), round(time.time() - t0)); sys.stdout.flush()
# ---- VWAP retest (Auction Retest): its own module named engine (gold/engine.py) must replace the Sniper's
del sys.modules['engine']; sys.path.remove(os.path.join(SP, 'snr'))
import confirm as Q
P, p, tr = Q.engine(dict(key='d', tf={5: 'M5', 15: 'M15', 60: 'H1'}[TF], cfg={}))
import calendar
srv = np.array([calendar.timegm(x.timetuple()) for x in P['srv']], np.int64)   # server-time datetimes -> seconds
fb = np.array([x['fill'] for x in tr]); ab = np.array([x['arm'] for x in tr])
js = np.searchsorted(MS, srv[fb]); d = np.array([x['dir'] for x in tr]); e = np.array([x['entry'] for x in tr]); s = np.array([x['stop'] for x in tr])
mfe, end, filled, jend = scan(js, d, e, s, np.ones(len(tr), bool), np.full(len(tr), TF))
out['vw'] = dict(bar_srv=srv[ab], j=js, d=d, e=e, s=s, mfe=mfe, end=end, filled=filled, res=np.array([x['res'] for x in tr], float))
print('vwap', len(tr), round(time.time() - t0)); sys.stdout.flush()
# ---- SMC order block
from smc_twin import SmcTwin, Cfg
m = MS >= MS[0]
k = MS // SEC * SEC
st = np.r_[0, np.nonzero(np.diff(k))[0] + 1]
bo, bh, bl, bc = M['o'][st], np.maximum.reduceat(M['h'], st), np.minimum.reduceat(M['l'], st), M['c'][np.r_[st[1:], NM] - 1]
bt = k[st]
tw = SmcTwin(Cfg(tfSec=SEC))
sel = []                                   # (bar index, d, ent, sl, uid)
for i in range(len(bt)):
    r = tw.step(int(bt[i]), float(bo[i]), float(bh[i]), float(bl[i]), float(bc[i]))
    if r is not None and r.d != 0:
        sel.append((i, r.d, r.ent, r.sl, r.uid))
print('smc twin bars', len(bt), 'selected bars', len(sel), round(time.time() - t0)); sys.stdout.flush()
# group consecutive selections of the same uid: order live from the next bar until one bar after the last selected bar
grp = []
for i, d_, en, sl, uid in sel:
    if grp and grp[-1][4] == uid and grp[-1][5] == i - 1:
        grp[-1][5] = i
    else:
        grp.append([i, d_, en, sl, uid, i])
gi = np.array([g[0] for g in grp]); gl = np.array([g[5] for g in grp])
js = st[np.minimum(gi + 1, len(st) - 1)]
je = np.r_[st, NM][np.minimum(gl + 2, len(st))]
d = np.array([g[1] for g in grp]); e = np.array([g[2] for g in grp]); s = np.array([g[3] for g in grp])
mfe, end, filled, jend = scan(js, d, e, s, np.ones(len(grp), bool), je - js)
out['smc'] = dict(bar_srv=bt[gi], j=js, d=d, e=e, s=s, mfe=mfe, end=end, filled=filled)
print('smc', len(grp), round(time.time() - t0))
np.savez_compressed(os.path.join(SP, 'tpr', 'sig_%d.npz' % TF), **{'%s_%s' % (a, k2): v for a, dd in out.items() for k2, v in dd.items()})
for a, dd in out.items():
    f = dd['filled'] & (dd['end'] >= 0); x = dd['mfe'][f]
    print('%-4s TF%d filled %d  TP1 %.1f%%  TP2 %.1f%%  TP3 %.1f%%  TP4 %.1f%%' % (a, TF, f.sum(), *[100 * np.mean(x >= q) for q in (0.6, 1, 1.5, 2)]))
