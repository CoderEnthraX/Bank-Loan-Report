"""Chart-side mirror of Quarterly_SMT.pine (f_slot / f_take / f_draw / f_fade / f_del / f_find / eviction / active
state / alerts), fed by the twin engines through a lookahead_on mapping. Checks: every SMT handled once, at the first
chart candle after its end candle closed; line ends on the right chart candles; same-swing fading / hiding; alert rule;
eviction (keep150).
  python3 -I chart_sim.py CHART_SLOT DUPMODE(fade|hide|keep) ALERTMODE(all|chart|htf) [TYPE] [same|next] [keep150]"""
import bisect
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_checks as rc  # noqa: E402
import twin  # noqa: E402

NMS = ["1m", "3m", "5m", "15m", "30m", "1H", "2H", "4H", "6H", "D", "W", "M"]
DEFAULT_ON = [True, False, True, True, False, True, False, True, False, True, True, True]
LB_DAYS = {0: 2, 1: 2, 2: 3, 3: 3, 4: 3, 5: 6, 6: 6, 7: 30, 8: 6, 9: 120, 10: 1100, 11: 1100}


class Smt:
    def __init__(self, sl, d, sT, sTC, eT, eTC, ln, txt, up):
        self.sl, self.dir, self.sT, self.sTC, self.eT, self.eTC, self.ln, self.txt = sl, d, sT, sTC, eT, eTC, ln, txt
        self.up = up            # the highest timeframe of a higher SMT on the same swings, -1 = none
        self.tag = None


def contains(q, r):
    """q (higher) uses the same swings as r: same direction, r's start and end candles open inside q's"""
    return q.dir == r.dir and q.sl > r.sl and q.sT <= r.sT < q.sTC and q.eT <= r.eT < q.eTC


KEEP = 10 ** 9   # all records kept so the fade check sees every pair (set by "keep150" runs)


def main(chart_slot, dupIn, alWhenIn, typ="Sequential", cyc="same"):
    gold = rc.load_gold()
    t, h, l = gold
    other = rc.make_other(*gold, "silver", 7)
    # chart window: about 9 months in the middle of the data
    a = len(t) // 3
    b = a + (270 * 1380 if chart_slot >= 3 else 30 * 1380)
    cT, cTC, cH, cL = rc.candles(t[a:b], h[a:b], l[a:b], chart_slot)
    chSec = rc.TF_SEC[chart_slot]
    shown = [DEFAULT_ON[s] and rc.TF_SEC[s] >= chSec for s in range(12)]
    cfg = twin.Cfg(typ, "A", cyc == "next", False, False, 18, False, 20)
    outs, htfT, engs = {}, {}, {}
    for s in range(12):
        if not shown[s]:
            continue
        a0 = max(0, a - LB_DAYS[s] * 1380)
        gT, gTC, gH, gL = rc.candles(t[a0:b], h[a0:b], l[a0:b], s)
        bt, bh, bl = other
        m = (bt >= t[a0]) & (bt <= t[b - 1])
        hagg = 6 <= s <= 8
        bT, _, bH, bL = rc.candles(bt[m], bh[m], bl[m], 5 if hagg else s)
        inner = rc.inner_values(gT, gTC, bT, bH, bL, hagg)
        runs = [(None, None, None, None)] * len(gT)
        if s >= 9:
            b1T, _, b1H, b1L = rc.candles(bt[m], bh[m], bl[m], 5)
            runs = rc.inner_run(gT, gTC, b1T, b1H, b1L, s)
        eng = twin.TF(cfg, s, rc.TF_SEC[s])
        o = []
        for i in range(len(gT)):
            us, hs, ls = inner[i]
            o.append(eng.step(gT[i], gTC[i], gH[i], gL[i], us, hs, ls, runs[i]))
        outs[s], htfT[s], engs[s] = o, gT, (eng, gT, gTC)
    # chart side state
    lastCnt = [0] * 24
    actOn = [False] * 24
    actP = [None] * 24
    recs = []
    allrecs = []
    hidden = []
    probes = []         # every SMT handled, drawn or not
    calls = []          # one per f_draw call: (chart bar idx, slot, dir, sT, eT, eTC, record or None, sP, eP, sX, eX, alerted, agree, hiSl)
    keepIn = KEEP
    perSl = [0] * 12
    evicted = []
    alerts = 0
    cTa = []

    def f_find(a_, b_, hi):
        nb = len(cTa)
        lo, up = 0, nb
        while lo < up:
            md = (lo + up) // 2
            if cTa[md] < a_:
                lo = md + 1
            else:
                up = md
        best = bv = None
        i = lo
        while i < nb and b_ is not None and cTa[i] < b_:
            v = cH[i] if hi else cL[i]
            if bv is None or (v > bv if hi else v < bv):
                bv, best = v, cTa[i]
            i += 1
        return best

    def f_fade(r):
        if r.ln is not None:
            r.ln = "faded"
        r.tag = NMS[r.up]

    def f_draw(bi, sl, d, sT, sTC, sP, eT, eTC, eP):
        nonlocal alerts
        bear = d == 0
        isCh = rc.TF_SEC[sl] == chSec
        probe = Smt(sl, d, sT, sTC, eT, eTC, None, "", -1)
        probes.append(probe)
        hiSl = -1
        nr = len(recs)
        for r in recs:
            if contains(r, probe):
                hiSl = max(hiSl, r.sl, r.up)
        if dupIn != "keep" and nr > 0:
            top = max(sl, hiSl)
            for i in range(nr - 1, -1, -1):
                r = recs[i]
                if contains(probe, r):
                    if dupIn == "hide":
                        del recs[i]
                        perSl[r.sl] -= 1
                        hidden.append(r)
                    else:
                        r.up = max(r.up, top)
                        f_fade(r)
        nw = sX = eX = None
        if hiSl < 0 or dupIn != "hide":
            sX = f_find(sT, sTC, bear)
            eX = f_find(eT, eTC, bear)
            nw = Smt(sl, d, sT, sTC, eT, eTC, "solid" if isCh else "dashed", NMS[sl], -1 if dupIn == "keep" else hiSl)
            if nw.up >= 0:
                f_fade(nw)
            recs.append(nw)
            allrecs.append(nw)
            perSl[sl] += 1
            if len(recs) > keepIn:
                # remove the oldest SMT of the timeframe that has the most on the chart (ties: the lower timeframe)
                big = 0
                for j in range(1, 12):
                    if perSl[j] > perSl[big]:
                        big = j
                for i, od in enumerate(recs):
                    if od.sl == big:
                        del recs[i]
                        perSl[big] -= 1
                        evicted.append(big)
                        break
        agree = any(shown[j] and actOn[j * 2 + d] for j in range(sl + 1, 12))
        actOn[sl * 2 + d] = True
        actP[sl * 2 + d] = eP
        actOn[sl * 2 + 1 - d] = False
        whenOk = alWhenIn == "all" or (alWhenIn == "chart" and isCh) or (alWhenIn == "htf" and agree)
        al = whenOk and (hiSl < 0 or alWhenIn == "chart")
        if al:
            alerts += 1
        calls.append((bi, sl, d, sT, eT, eTC, nw, sP, eP, sX, eX, al, agree, hiSl))

    for bi in range(len(cT)):
        cTa.append(cT[bi])
        T = cT[bi]
        for s in range(11, -1, -1):
            if not shown[s]:
                continue
            j = bisect.bisect_right(htfT[s], T) - 1
            if j < 0:
                continue
            o = outs[s][j]
            for d in (0, 1):
                cnt, sT, sTC, sP, eT, eTC, eP = (o[0:7] if d == 0 else o[9:16])
                k = s * 2 + d
                last = lastCnt[k]
                if cnt is not None and cnt != last:
                    lastCnt[k] = cnt
                    if bi > 0 and cnt > last and None not in (sT, eT, sP, eP):
                        f_draw(bi, s, d, sT, sTC, sP, eT, eTC, eP)
        for ki in range(24):
            if actOn[ki]:
                if (ki % 2 == 0 and cH[bi] > actP[ki]) or (ki % 2 == 1 and cL[bi] < actP[ki]):
                    actOn[ki] = False

    # ── checks ──
    problems = 0
    # 1. every engine SMT whose end candle closed after the chart's first candle is drawn exactly once, at the first
    #    chart candle of the next higher-timeframe candle
    for s, (eng, gT, gTC) in engs.items():
        exp = []
        for (d, E, eTm, sTm, lvl, bR, kd) in eng.smts:
            if E + 1 >= len(gT):
                continue
            nxt = gT[E + 1]
            bi = bisect.bisect_left(cT, nxt)
            if bi <= 0 or bi >= len(cT):
                continue
            # the chart candle that first maps to candle E+1
            exp.append((bi, s, d, eTm, sTm))
        got = [(c[0], c[1], c[2], c[4], c[3]) for c in calls if c[1] == s]
        if sorted(exp) != sorted(got):
            problems += 1
            print(f"slot {s}: expected {len(exp)} drawn {len(got)}; first diffs", sorted(set(exp) ^ set(got))[:5])
    # 2. no SMT drawn before its end candle closed
    early = sum(1 for c in calls if cT[c[0]] < c[5])
    problems += early
    # 3. line ends on the chart candle holding the start / end extreme
    wrong_end = 0
    fallback = 0
    pos = {tt: i for i, tt in enumerate(cT)}
    for (bi, sl_, d_, sT_, eT_, eTC_, r, sP, eP, sX, eX, al, agree, hiSl) in calls:
        if r is None:
            continue
        for x, p in ((sX, sP), (eX, eP)):
            if x is None:
                fallback += 1
                continue
            v = cH[pos[x]] if r.dir == 0 else cL[pos[x]]
            if v != p:
                wrong_end += 1
    problems += wrong_end
    if KEEP < 10 ** 9:
        cnt = [sum(1 for r in recs if r.sl == j) for j in range(12)]
        ok = len(recs) <= KEEP and cnt == perSl and (dupIn != "hide" or not any(contains(q, r) for r in recs for q in recs))
        print(f"eviction run keepIn={KEEP}: records {len(recs)}, per timeframe {dict((NMS[j], c) for j, c in enumerate(cnt) if c)}, "
              f"evicted from {dict((NMS[j], evicted.count(j)) for j in set(evicted))} -> {'PASS' if ok else 'FAIL'}")
        return 0 if ok else 1
    # 4. same swings (all records kept in this run)
    #    fade: a record is faded exactly when a higher record holds it; its tag is at least the highest such timeframe and
    #          at most the top of the chain (the higher ones' own tags)
    #    hide: no remaining record is held by another; every hidden one (removed later, or never drawn) was held by one
    #    keep: nothing is faded
    memo = {}

    def chain_top(r):
        k = id(r)
        if k not in memo:
            memo[k] = max([max(q.sl, chain_top(q)) for q in allrecs if contains(q, r)], default=-1)
        return memo[k]

    bad_dup = 0
    below_top = 0
    if dupIn == "fade":
        for r in recs:
            hi = [q.sl for q in recs if contains(q, r)]
            if hi:
                ct = chain_top(r)
                if not (r.up >= max(hi) and r.up <= ct and r.ln == "faded" and r.tag == NMS[r.up]):
                    bad_dup += 1
                below_top += r.up < ct
            elif r.up != -1 or r.ln == "faded":
                bad_dup += 1
    elif dupIn == "hide":
        bad_dup += sum(1 for r in recs for q in recs if contains(q, r))
        bad_dup += sum(1 for r in hidden if not any(contains(q, r) for q in probes))
        bad_dup += sum(1 for c in calls if c[6] is None and c[13] < 0)
    else:
        bad_dup += sum(1 for r in recs if r.up != -1 or r.ln == "faded")
    # 5. alerts: every shown timeframe -> SMTs that repeat no higher one; chart only -> every chart-timeframe SMT;
    #    higher agrees -> SMTs that repeat no higher one while a higher shown timeframe has an active SMT that way
    if alWhenIn == "all":
        exp_al = sum(1 for c in calls if c[13] < 0)
    elif alWhenIn == "chart":
        exp_al = sum(1 for c in calls if rc.TF_SEC[c[1]] == chSec)
    else:
        exp_al = sum(1 for c in calls if c[12] and c[13] < 0)
    bad_al = int(exp_al != alerts)
    problems += bad_dup + bad_al
    per = {NMS[s]: sum(1 for c in calls if c[1] == s) for s in engs}
    nrep = sum(1 for c in calls if c[13] >= 0)
    nf = sum(1 for r in recs if r.up >= 0)
    print(f"chart {NMS[chart_slot]} {typ}/{cyc} dup={dupIn} alerts={alWhenIn}: {len(cT)} chart candles, SMTs {len(calls)} {per}, "
          f"repeats of a higher one at birth {nrep}, faded {nf}, hidden {len(hidden) + sum(1 for c in calls if c[6] is None)}, "
          f"tags below the chain top {below_top}, alerts {alerts}, early {early}, wrong line ends {wrong_end}, fallback ends {fallback}, "
          f"same-swing errors {bad_dup}, alert errors {bad_al} -> {'PASS' if problems == 0 else 'FAIL'}")
    return problems


if __name__ == "__main__":
    if "allon" in sys.argv:
        # every timeframe ticked, so the same-tier repeats (5m/15m/30m, 1H/2H/6H, W/M) and chains of them occur
        DEFAULT_ON = [True] * 12
        sys.argv.remove("allon")
    if sys.argv[-1] == "keep150":
        KEEP = 150
        sys.argv.pop()
    sys.exit(1 if main(int(sys.argv[1]), sys.argv[2], sys.argv[3], *sys.argv[4:]) else 0)
