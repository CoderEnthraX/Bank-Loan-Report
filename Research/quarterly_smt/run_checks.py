"""Checks for Quarterly_SMT.pine through its Python twin.
  python3 -I run_checks.py qk                 f_qk (twin) vs spec_quarter (brute) on every data minute + DST/month edges
  python3 -I run_checks.py engine SLOTS SET   twin engine vs brute-force reference (SET = quick | full)
Gold = real 1-minute data; the other market is synthetic (gold x slow random factor, with missing minutes)."""
import bisect
import itertools
import json
import math
import os
import random
import sys
import time as _time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brute  # noqa: E402
import twin   # noqa: E402

from zoneinfo import ZoneInfo  # noqa: E402

NY = ZoneInfo("America/New_York")
# gold 1-minute data: QSMT_DATA = the repository's MT5 export (.zip, server time UTC+2/+3) or a csv of
# "unix_ts, server_offset_s, open, high, low, close, spread"
DATA = os.environ.get("QSMT_DATA", os.path.join(HERE, "..", "inputs", "GOLD_M1_2021_01_04_to_2026_10_02.zip"))
LOG = os.environ.get("QSMT_LOG", os.path.join(HERE, "checks.log"))
TF_MIN = {0: 1, 1: 3, 2: 5, 3: 15, 4: 30, 5: 60, 6: 120, 7: 240, 8: 360}
TF_SEC = {0: 60, 1: 180, 2: 300, 3: 900, 4: 1800, 5: 3600, 6: 7200, 7: 14400, 8: 21600, 9: 86400, 10: 604800, 11: 2628003}


def log(msg):
    print(msg, flush=True)
    with open(LOG, "a") as f:
        f.write(msg + "\n")


# ── data ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def load_gold():
    if DATA.endswith(".zip"):
        df = pd.read_csv(DATA, sep="\t")
        # the broker's server clock is UTC+2 / UTC+3 with the European summer-time switch (as Europe/Athens)
        wall = pd.to_datetime(df["<DATE>"] + " " + df["<TIME>"], format="%Y.%m.%d %H:%M:%S")
        srv = wall.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
        ok = srv.notna().to_numpy()
        t = ((srv[ok] - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(milliseconds=1)).to_numpy(np.int64)
        return t, df["<HIGH>"].to_numpy(float)[ok], df["<LOW>"].to_numpy(float)[ok]
    df = pd.read_csv(DATA, header=None, names=["ts", "off", "o", "h", "l", "c", "sp"])
    t = ((df.ts - df.off) * 1000).to_numpy(np.int64)
    return t, df.h.to_numpy(float), df.l.to_numpy(float)


def make_other(t, h, l, kind, seed):
    """synthetic other market per minute: silver-like (gold x factor) or DXY-like (1/gold x factor); ~0.3 % of minutes
    and two whole days missing"""
    rng = np.random.default_rng(seed)
    n = len(t)
    fast = np.zeros(n)
    slow = np.zeros(n)
    e1 = rng.normal(0, 0.0003, n)
    e2 = rng.normal(0, 0.0001, n)
    for i in range(1, n):
        fast[i] = 0.998 * fast[i - 1] + e1[i]
        slow[i] = 0.99999 * slow[i - 1] + e2[i]
    f = np.exp(fast + slow)
    if kind == "silver":
        bh, bl = h * f / 80.0, l * f / 80.0
    else:
        bh, bl = 200000.0 / l * f / 2000.0, 200000.0 / h * f / 2000.0
    keep = rng.random(n) > 0.003
    days = (t // 86400000)
    for d in rng.choice(np.unique(days)[10:-10], 2, replace=False):
        keep &= days != d
    return t[keep], bh[keep], bl[keep]


_open_cache = {}


def day_open_ms(td):
    v = _open_cache.get(("o", td))
    if v is None:
        d = td - timedelta(days=1)
        v = int(datetime(d.year, d.month, d.day, 18, 0, tzinfo=NY).timestamp() * 1000)
        _open_cache[("o", td)] = v
    return v


def day_end_ms(td):
    v = _open_cache.get(("e", td))
    if v is None:
        v = int(datetime(td.year, td.month, td.day, 17, 0, tzinfo=NY).timestamp() * 1000)
        _open_cache[("e", td)] = v
    return v


def candles(t, h, l, sl, anchor_utc=False):
    """TradingView-like candles: intraday ones anchored at the 18:00 New York open (or at 00:00 UTC), cut at the
    17:00 close; D = trading day, W = trading week, M = month of the trading date. Returns lists time, close, high, low."""
    idx = pd.to_datetime(t, unit="ms", utc=True).tz_convert("America/New_York")
    hour = idx.hour.to_numpy()
    minute = idx.minute.to_numpy()
    ldate = idx.tz_localize(None).normalize()
    tdate = (ldate + pd.to_timedelta((hour >= 17).astype(int), unit="D")).date
    if sl <= 8:
        m = TF_MIN[sl]
        if anchor_utc:
            b = t // (m * 60000)
            key = list(zip(tdate, b))
        else:
            md = np.where(hour >= 18, hour * 60 + minute - 1080, np.where(hour == 17, 0, hour * 60 + minute + 360))
            key = list(zip(tdate, md // m))
    elif sl == 9:
        key = [(d, 0) for d in tdate]
    elif sl == 10:
        key = [(d - timedelta(days=d.weekday()), 0) for d in tdate]
    else:
        key = [((d.year, d.month), 0) for d in tdate]
    df = pd.DataFrame({"k": key, "td": tdate, "h": h, "l": l, "t": t})
    g = df.groupby("k", sort=False).agg(h=("h", "max"), l=("l", "min"), td0=("td", "first"), td1=("td", "last"), t0=("t", "first"))
    T, TC, H, L = [], [], [], []
    for k, r in g.iterrows():
        if sl <= 8:
            m = TF_MIN[sl]
            if anchor_utc:
                op = int(k[1]) * m * 60000
            else:
                op = day_open_ms(k[0]) + int(k[1]) * m * 60000
            cl = min(op + m * 60000, day_end_ms(r.td1))
        else:
            op = day_open_ms(r.td0)
            cl = day_end_ms(r.td1)
        T.append(int(op))
        TC.append(int(cl))
        H.append(float(r.h))
        L.append(float(r.l))
    order = np.argsort(T, kind="stable")
    return [T[i] for i in order], [TC[i] for i in order], [H[i] for i in order], [L[i] for i in order]


# ── nested request emulation ────────────────────────────────────────────────────────────────────────────────────────
def inner_values(gT, gTC, bT, bH, bL, hagg):
    """what request.security(symB, tfB, [time, high, low, time[1] ... low[5]], lookahead_off) gives on each gold candle:
    same timeframe = B's latest candle opening at or before the gold candle; 1-hour = B's last 1-hour candle opening
    before the gold candle's close. Gaps off: an older candle is repeated."""
    out = []
    for t0, tc in zip(gT, gTC):
        j = (bisect.bisect_left(bT, tc) - 1) if hagg else (bisect.bisect_right(bT, t0) - 1)
        us, hs, ls = [], [], []
        for k in range(6):
            jj = j - k
            if jj >= 0:
                us.append(bT[jj])
                hs.append(bH[jj])
                ls.append(bL[jj])
            else:
                us.append(None)
                hs.append(None)
                ls.append(None)
        out.append((us, hs, ls))
    return out


def inner_run(gT, gTC, b1T, b1H, b1L, sl):
    """what request.security(symB, "60", f_brun(sl), lookahead_off) gives on each gold candle: f_brun's state on B's
    last 1-hour candle opening before the gold candle's close (gaps off: an older state is repeated)"""
    br = twin.Brun(sl)
    states = [br.step(t, h, l) for t, h, l in zip(b1T, b1H, b1L)]
    out = []
    for tc in gTC:
        j = bisect.bisect_left(b1T, tc) - 1
        out.append(states[j] if j >= 0 else (None, None, None, None))
    return out


def exact_other(gT, gTC, bT1, bH1, bL1, same_T=None, same_H=None, same_L=None):
    """the other market's true high/low for each gold candle: B's 1-minute data inside [open, close) when aggregating
    hours, else B's candle with exactly the same open time"""
    res = []
    if same_T is not None:
        pos = {t: i for i, t in enumerate(same_T)}
        for t0 in gT:
            i = pos.get(t0)
            res.append((None, None) if i is None else (same_H[i], same_L[i]))
        return res
    for t0, tc in zip(gT, gTC):
        a = bisect.bisect_left(bT1, t0)
        b = bisect.bisect_left(bT1, tc)
        if a == b:
            res.append((None, None))
        else:
            res.append((max(bH1[a:b]), min(bL1[a:b])))
    return res


# ── checks ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def check_qk():
    t, _, _ = load_gold()
    extra = []
    for y in range(2023, 2028):
        for mo, day in ((3, 8), (11, 1)):
            d0 = datetime(y, mo, day, tzinfo=timezone.utc)
            for k in range(0, 9 * 24 * 60):
                extra.append(int((d0 + timedelta(minutes=k)).timestamp() * 1000))
        for mo in range(1, 13):
            d0 = datetime(y, mo, 1, tzinfo=timezone.utc) - timedelta(days=3)
            for k in range(0, 6 * 24 * 60, 7):
                extra.append(int((d0 + timedelta(minutes=k)).timestamp() * 1000))
    allt = np.unique(np.concatenate([t, np.array(extra, dtype=np.int64)]))
    log(f"qk: {len(allt)} timestamps ({len(t)} data minutes + {len(extra)} edge minutes)")
    bad = 0
    for sch, fj in ((0, False), (1, False), (2, False), (3, False), (3, True), (4, False), (5, False)):
        m_p2s, m_s2p = {}, {}
        nb = 0
        for tt in allt.tolist():
            ckp, qip = twin.f_qk(sch, tt, fj)
            cks, qis = brute.spec_quarter(sch, tt, fj)
            ok = qip == qis and m_p2s.setdefault(ckp, cks) == cks and m_s2p.setdefault(cks, ckp) == ckp
            if not ok:
                nb += 1
                if nb <= 5:
                    log(f"  MISMATCH sch={sch} fri={fj} t={datetime.fromtimestamp(tt / 1000, tz=NY)} pine={ckp, qip} spec={cks, qis}")
        log(f"  scheme {sch} friday-join={fj}: {nb} mismatches, {len(m_p2s)} cycles")
        bad += nb
    log(f"qk RESULT: {'PASS' if bad == 0 else 'FAIL'} ({bad} mismatches)")


SETS = {
    "quick": list(itertools.product(["Sequential", "Normal", "Both"], ["A", "ABC"], [False, True], [False, True])),
    "full": list(itertools.product(["Sequential", "Normal", "Both"], ["A", "AB", "AC", "ABC"], [False, True], [False, True])),
}
LIMIT = {0: 200000, 1: 150000, 2: 220000}


def run_slot(sl, setname, gold, others):
    t, h, l = gold
    if sl in LIMIT:
        # a window of minutes so the run stays short
        n1 = int(LIMIT[sl] * (TF_MIN[sl] if sl <= 8 else 1))
        s0 = len(t) // 3
        sel = slice(s0, min(len(t), s0 + n1))
    else:
        sel = slice(0, len(t))
    gT, gTC, gH, gL = candles(t[sel], h[sel], l[sel], sl)
    hagg = 6 <= sl <= 8
    tot = {"runs": 0, "smts": 0, "diff": 0, "capdiff": 0, "bmis": 0, "soh": 0}
    checked = set()
    feeds = []
    for okind, (bt, bh, bl) in others.items():
        m = (bt >= t[sel][0]) & (bt <= t[sel][-1])
        bt1, bh1, bl1 = bt[m], bh[m], bl[m]
        # the other market's true values on each gold candle: its minutes grouped exactly like gold's candle
        bTs, _, bHs, bLs = candles(bt1, bh1, bl1, sl)
        ex = exact_other(gT, gTC, None, None, None, bTs, bHs, bLs)
        none4 = [(None, None, None, None)] * len(gT)
        if hagg:
            b1T, _, b1H, b1L = candles(bt1, bh1, bl1, 5)
            feeds.append((okind, "1h-agg", inner_values(gT, gTC, b1T, b1H, b1L, True), none4, ex))
        else:
            inner = inner_values(gT, gTC, bTs, bHs, bLs, False)
            if sl >= 9:
                b1T, _, b1H, b1L = candles(bt1, bh1, bl1, 5)
                runs = inner_run(gT, gTC, b1T, b1H, b1L, sl)
                feeds.append((okind, "aligned", inner, runs, ex))
                # DXY-like: the other market's candles open 2 hours after gold's, so its same-timeframe candle never
                # opens inside gold's candle and the 1-hour fallback has to give the same values
                shifted = inner_values(gT, gTC, [x + 7200000 for x in bTs], bHs, bLs, False)
                feeds.append((okind, "shifted+2h", shifted, runs, ex))
            else:
                feeds.append((okind, "same-tf", inner, none4, ex))
    for okind, feed, inner, runs, ex in feeds:
        inv = okind == "dxy"
        fris = [False, True] if sl == 7 else [False]
        for (typ, ln, cyc, pm1), fj in itertools.product(SETS[setname], fris):
            for maxC in ([18, 5] if ln in ("AC", "ABC") else [18]):
                res = {}
                for cap in (10 ** 9, 20):
                    cfg = twin.Cfg(typ, ln, cyc, pm1, fj, maxC, inv, cap)
                    eng = twin.TF(cfg, sl, TF_SEC[sl])
                    used = {}
                    for i in range(len(gT)):
                        us, hs, ls = inner[i]
                        eng.step(gT[i], gTC[i], gH[i], gL[i], us, hs, ls, runs[i])
                        used[eng.used] = used.get(eng.used, 0) + 1
                    res[cap] = eng
                eng = res[10 ** 9]
                # the other market as the engine saw it vs its true values (once per market and feed)
                if (okind, feed) not in checked:
                    checked.add((okind, feed))
                    tot.setdefault("feeds", []).append(f"{okind}/{feed}: " + ", ".join(f"{k} {v}" for k, v in sorted(used.items())))
                    for i, (tr, e) in enumerate(zip(eng.trace, ex)):
                        bh_seen = tr[3] if inv else tr[1]
                        bl_raw = tr[1] if inv else tr[3]
                        bl_seen = None if bl_raw is None else -bl_raw
                        if (bh_seen, bl_seen) != e:
                            # by design no value at the start of the other market's 1-hour history: fewer than six
                            # 1-hour candles (2H/4H/6H), or its first, possibly incomplete, period (D/W/M fallback)
                            us0 = inner[i][0]
                            soh = bh_seen is None and ((hagg and us0[5] is None) or
                                                       (sl >= 9 and runs[i][3] is None and not twin.f_in(us0[0], gT[i], gTC[i])))
                            tot["soh" if soh else "bmis"] += 1
                # brute force on exactly the inputs the engine saw, with quarters from the spec
                keys = [brute.spec_quarter(twin.f_sch(sl), tt, fj) for tt in gT]
                qo, co, exc = brute.ordinals(keys)
                tq = [(tr[4], tr[5], tr[6]) for tr in eng.trace]
                assert tq == list(zip(qo, co, exc)), "quarter ordinals differ"
                tpos = {tt: i for i, tt in enumerate(gT)}
                for d in (0, 1):
                    aX = [tr[0 if d == 0 else 2] for tr in eng.trace]
                    bX = [tr[1 if d == 0 else 3] for tr in eng.trace]
                    ref = brute.brute_dir(aX, bX, qo, co, exc, typ, ln, cyc, pm1, maxC)
                    got = {E: (tpos[sT], lvl, bR, k) for (dd, E, _, sT, lvl, bR, k) in eng.smts if dd == d}
                    capgot = {E: (tpos[sT], lvl, bR, k) for (dd, E, _, sT, lvl, bR, k) in res[20].smts if dd == d}
                    tot["smts"] += len(ref)
                    if got != ref:
                        nd = len(set(got.items()) ^ set(ref.items()))
                        tot["diff"] += nd
                        if tot["diff"] <= 40:
                            ks = sorted(set(got) | set(ref))
                            shown = 0
                            for E in ks:
                                if got.get(E) != ref.get(E) and shown < 4:
                                    shown += 1
                                    log(f"  DIFF sl={sl} {okind}/{feed} {typ}/{ln}/cyc={cyc}/pm1={pm1}/fri={fj}/C={maxC} dir={d} E={E} "
                                        f"t={datetime.fromtimestamp(gT[E] / 1000, tz=NY):%Y-%m-%d %H:%M} twin={got.get(E)} brute={ref.get(E)}")
                    if capgot != got:
                        tot["capdiff"] += len(set(capgot.items()) ^ set(got.items()))
                tot["runs"] += 1
    return len(gT), tot


def check_engine(slots, setname):
    gold = load_gold()
    others = {"silver": make_other(*gold, "silver", 7), "dxy": make_other(*gold, "dxy", 11)}
    allok = True
    for sl in slots:
        t0 = _time.time()
        nc, tot = run_slot(sl, setname, gold, others)
        ok = tot["diff"] == 0 and tot["bmis"] == 0
        allok &= ok
        log(f"engine slot {sl} ({nc} candles): {tot['runs']} setting runs, {tot['smts']} SMTs, {tot['diff']} differences vs brute force, "
            f"{tot['capdiff']} differences from the 20-start cap, {tot['bmis']} candles where the other market's value differs from its true "
            f"value ({tot['soh']} left out on purpose at the start of its 1-hour history)  [{_time.time() - t0:.0f}s] {'PASS' if ok else 'FAIL'}")
        log("    other-market source per candle: " + "; ".join(tot.get("feeds", [])))
    log(f"engine RESULT {slots} {setname}: {'PASS' if allok else 'FAIL'}")


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "qk":
        check_qk()
    elif what == "engine":
        check_engine([int(x) for x in sys.argv[2].split(",")], sys.argv[3])
