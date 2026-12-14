"""Best settings per setup and timeframe for the most TP4 hits (asked 2026-12-14).
Score = TP4 hits on 2021-2023 (train), allowed only while the train TP4 rate stays at or above the default settings' rate
(1/3 when the default has < 100 train trades). Greedy: every single change from the current best, keep the best improvement, repeat.
Each leg holds one trade at a time (VWAP: the reference engine does it; Sniper / SMC: a signal is skipped while the leg's trade is open).
Exit at TP4 (2R) or the stop, M1 path, stop first, no costs; time filters off (every day, every hour, no kill zones).
usage: python3 -I best_search.py SETUP(vw|sn|smc) TF(5|15|60) [ROUNDS] -> $SP/tpr/best_SETUP_TF.json (+ .log progress, resumable)"""
import sys, os, json, time, itertools
import numpy as np
SP = '/tmp/claude-0/-home-user-Bank-Loan-Report/21ed2550-acec-5cf1-bf01-a24cbf22fe18/scratchpad'
HERE = os.path.dirname(os.path.abspath(__file__))
SETUP = sys.argv[1]; TF = int(sys.argv[2]); ROUNDS = int(sys.argv[3]) if len(sys.argv) > 3 else 5
SPLIT = 1704067200 + 2 * 3600
OUT = '%s/tpr/best_%s_%d.json' % (SP, SETUP, TF)
for p in ('conf', 'bese', 'gold', 'build', 'snr'):
    sys.path.insert(0, os.path.join(SP, p))
import outcome as O
M = O.m1(); MS = M['srv']; NM = len(MS)

# ---------------- candidate values (engine units); the first value of each list is NOT necessarily the default
if SETUP == 'sn':
    import engine as E
    DEF = {k: v for k, v in E.DEF.items() if k in E.PNAMES[:32]}
    SPACE = dict(aggRatio=[1.6, 1.8, 2.0, 2.2, 2.6, 3.0], absSens=[0.8, 1.0, 1.2, 1.5, 2.0], volLen=[10, 20, 50, 80], absLen=[3, 5, 8],
                 divMin=[5.0, 10.0, 15.0, 25.0], wickPct=[25.0, 30.0, 40.0, 50.0], aggRelV=[0.6, 0.8, 1.0, 1.3], aggBody=[30.0, 40.0, 50.0, 60.0],
                 mode=[0, 1, 2], expiry=[5, 10, 20, 40], zone=[0, 1, 2], bandMult=[0.5, 1.0, 1.5, 2.0], zoneAtr=[0.5, 0.75, 1.0, 1.5],
                 maxDist=[0.0, 1.5, 2.5, 4.0], cvd=[0, 1, 2], cvdLen=[1, 3, 5], slopeOn=[0, 1], cool=[0, 1, 3, 6], entry=[0, 1, 2],
                 slMode=[0, 1], slAtr=[1.0, 1.5, 2.0], slBuf=[0.05, 0.15, 0.3, 0.5], swingLen=[3, 5, 10], minRisk=[0.0, 0.3, 0.6], maxRisk=[2.0, 4.0, 8.0])
elif SETUP == 'vw':
    import confirm as Q, greedy
    DEF = {k: v for k, v in greedy.defaults().items() if k not in ('p1', 'vwAnchorG', 'vwSrcG')}
    SPACE = dict(dispAtr=[0.5, 0.6, 0.7, 0.8, 1.0], dispBodyPct=[40.0, 50.0, 55.0, 65.0], dispClosePct=[25.0, 35.0, 45.0], momAtr=[0.5, 0.7, 0.85, 1.0],
                 cmoMin=[0.0, 10.0, 20.0, 30.0], retestBars=[3, 5, 8, 12], brkLen=[4, 6, 10], entryLen=[3, 6, 10], structLen=[6, 10, 20],
                 stopAtr=[1.4, 1.8, 2.2, 2.8], halfStopOn=[True, False], halfCap=[True, False], vwapFilter=[True, False], slopeBars=[0, 3, 6],
                 cooldownBars=[0, 1, 3], maxFills=[5, 10, 20], legReset=[True, False], momLen=[5, 10, 20])
else:
    sys.path.insert(0, os.path.join(HERE, '..', 'smcgrid'))
    from smc_twin import SmcTwin, Cfg
    DEF = dict(obSwing=True, obEq=True, obMinF=0.0, obExp=0, msMain=True, msInt=False, msInn=False, msNone=False, msAft=True, msDisc=False,
               msPct=50.0, msOld=False, msStr=False, msSwp=True, obEnt='OB near edge', obStp='OB far edge', obBuf=0.0, altMode=False, inPivK=1,
               pbBodyOn=False, pbBodyRef=False, pbSwp2=False)
    SPACE = dict(obSwing=[True, False], obEq=[True, False], obMinF=[0.0, 0.5, 1.0, 2.0], obExp=[0, 20, 50, 100, 300], msMain=[True, False],
                 msInt=[True, False], msInn=[True, False], msNone=[True, False], msAft=[True, False], msDisc=[False, True], msPct=[30.0, 50.0, 70.0],
                 msOld=[True, False], msStr=[True, False], msSwp=[True, False], obEnt=['OB near edge', 'FVG near edge', 'FVG 50%'],
                 obStp=['OB far edge', 'FVG far edge'], obBuf=[0.0, 0.5, 1.0, 2.0], altMode=[False, True], inPivK=[1, 2, 3],
                 pbBodyOn=[False, True], pbBodyRef=[False, True], pbSwp2=[False, True])
    SEC = TF * 60; k_ = MS // SEC * SEC; ST = np.r_[0, np.nonzero(np.diff(k_))[0] + 1]
    BO, BH, BL, BC = M['o'][ST], np.maximum.reduceat(M['h'], ST), np.minimum.reduceat(M['l'], ST), M['c'][np.r_[ST[1:], NM] - 1]; BT = k_[ST]


def scan(js, d, e, s, lim, wait):
    mfe, end, lossR, exitR, jend, filled = O.scan(M['o'], M['h'], M['l'], M['c'], M['fc'], np.asarray(js, np.int64), np.asarray(d, np.int64),
                                                  np.asarray(e, float), np.asarray(s, float), np.asarray(lim, bool), np.asarray(wait, np.int64), False, 2.0)
    return mfe, end, filled, jend


def occupy(js, jend, filled, end):
    """one trade per leg: skip a signal while the previous taken trade is still open"""
    keep = np.zeros(len(js), bool); busy = -1
    for i in np.argsort(js, kind='stable'):
        if js[i] < busy: continue
        if filled[i] and end[i] >= 0:
            keep[i] = True; busy = jend[i] + 1
    return keep


def trades(cfg):
    """-> dict t (signal server time), d, mfe, end, jend, js for every taken, filled, resolved trade"""
    if SETUP == 'sn':
        p = dict(DEF); p.update(cfg)
        si, sd, se, ss, sf = E.run(TF, E.params(**p))
        b = E.load(TF)
        if len(si) == 0: return None
        js = b['j1'][si] + 1
        lim = np.abs(se - b['c'][si]) > 1e-9                # entry away from the signal close = limit order for the Retest Window (5 bars)
        mfe, end, filled, jend = scan(js, sd, se, ss, lim, np.full(len(si), 5 * TF))
        t = b['t'][si].astype(np.int64); d = sd
        keep = occupy(js, jend, filled, end)
    elif SETUP == 'vw':
        import calendar
        P, p, tr = Q.engine(dict(key='d', tf={5: 'M5', 15: 'M15', 60: 'H1'}[TF], cfg=dict(cfg)))
        if not tr: return None
        srv = np.array([calendar.timegm(x.timetuple()) for x in P['srv']], np.int64)
        fb = np.array([x['fill'] for x in tr]); ab = np.array([x['arm'] for x in tr])
        js = np.searchsorted(MS, srv[fb]); d = np.array([x['dir'] for x in tr])
        mfe, end, filled, jend = scan(js, d, [x['entry'] for x in tr], [x['stop'] for x in tr], np.ones(len(tr), bool), np.full(len(tr), TF))
        t = srv[ab]; keep = filled & (end >= 0)
    else:
        c = dict(DEF); c.update(cfg)
        tw = SmcTwin(Cfg(tfSec=SEC, **c)); grp = []
        for i in range(len(BT)):
            r = tw.step(int(BT[i]), float(BO[i]), float(BH[i]), float(BL[i]), float(BC[i]))
            if r is not None and r.d != 0:
                if grp and grp[-1][4] == r.uid and grp[-1][5] == i - 1: grp[-1][5] = i
                else: grp.append([i, r.d, r.ent, r.sl, r.uid, i])
        if not grp: return None
        gi = np.array([g[0] for g in grp]); gl = np.array([g[5] for g in grp])
        js = ST[np.minimum(gi + 1, len(ST) - 1)]; je = np.r_[ST, NM][np.minimum(gl + 2, len(ST))]
        d = np.array([g[1] for g in grp])
        mfe, end, filled, jend = scan(js, d, [g[2] for g in grp], [g[3] for g in grp], np.ones(len(grp), bool), je - js)
        t = BT[gi]; keep = occupy(js, jend, filled, end)
    k = keep
    return dict(t=t[k], d=np.asarray(d)[k], mfe=mfe[k], end=end[k], jend=jend[k], js=np.asarray(js)[k])


def metrics(T):
    if T is None: return None
    out = {}
    for nm, m in (('tr', T['t'] < SPLIT), ('te', T['t'] >= SPLIT), ('all', np.ones(len(T['t']), bool))):
        x = T['mfe'][m]; n = len(x)
        tp = [int(np.sum(x >= q - 1e-9)) for q in (0.6, 1.0, 1.5, 2.0)]
        out[nm] = dict(n=n, tp=tp, rate=[v / n if n else 0.0 for v in tp], sl=n - tp[3], netR=float(2 * tp[3] - (n - tp[3])))
    return out


def evaluate(cfg):
    try:
        return metrics(trades(cfg))
    except Exception as ex:                       # an invalid combination: skip it
        return dict(err=repr(ex))


def score(m, base):
    if m is None or 'err' in m or m['tr']['n'] == 0: return -1.0
    floor = base['tr']['rate'][3] if base['tr']['n'] >= 100 else 1 / 3
    return float(m['tr']['tp'][3]) if m['tr']['rate'][3] >= floor - 1e-12 else -1.0


def main():
    state = json.load(open(OUT)) if os.path.exists(OUT) else None
    if state is None:
        base = evaluate({})
        state = dict(setup=SETUP, tf=TF, base=base, best={}, best_m=base, best_s=score(base, base) if base['tr']['n'] >= 100 else 0.0, rounds=[])
        json.dump(state, open(OUT, 'w'))
    base = state['base']
    from multiprocessing import Pool
    with Pool(4) as pool:
        while len(state['rounds']) < ROUNDS:
            cur = state['best']; cands = []
            for k, vals in SPACE.items():
                for v in vals:
                    c = dict(cur); c[k] = v
                    if c.get(k, DEF.get(k)) == cur.get(k, DEF.get(k)): continue
                    cands.append(c)
            t0 = time.time()
            res = pool.map(evaluate, cands)
            sc = [score(m, base) for m in res]
            i = int(np.argmax(sc))
            rec = dict(n=len(cands), best=sc[i], cfg=cands[i], secs=round(time.time() - t0),
                       top=[(cands[j], sc[j]) for j in np.argsort(sc)[::-1][:5]])
            state['rounds'].append(rec)
            if sc[i] > state['best_s'] * 1.01:
                state['best'] = cands[i]; state['best_m'] = res[i]; state['best_s'] = sc[i]
                print('round %d: %s -> %.0f TP4 train (secs %d)' % (len(state['rounds']), cands[i], sc[i], rec['secs'])); sys.stdout.flush()
                json.dump(state, open(OUT, 'w'))
            else:
                json.dump(state, open(OUT, 'w')); print('no improvement, stop'); break
    b = state['base']; m = state['best_m']
    for nm in ('tr', 'te'):
        print('%s base n %d TP4 %d (%.1f%%) | best n %d TP4 %d (%.1f%%)' % (nm, b[nm]['n'], b[nm]['tp'][3], 100 * b[nm]['rate'][3], m[nm]['n'], m[nm]['tp'][3], 100 * m[nm]['rate'][3]))


if __name__ == '__main__':
    main()
