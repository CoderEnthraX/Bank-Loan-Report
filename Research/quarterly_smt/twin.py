"""Line-by-line Python mirror of the Pine engine in Quarterly_SMT.pine (f_qk, f_pm, f_agg6, f_dir, f_tf).
na -> None. Pine comparisons with na are false; every place the Pine relies on that is guarded the same way here."""
import calendar
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
_cache = {}


def _ny(ms):
    # Pine year()/month()/dayofmonth()/hour()/minute() with timezone "America/New_York"
    k = ms // 60000
    v = _cache.get(k)
    if v is None:
        d = datetime.fromtimestamp(k * 60, tz=timezone.utc).astimezone(NY)
        v = (d.year, d.month, d.day, d.hour, d.minute)
        if len(_cache) > 3_000_000:
            _cache.clear()
        _cache[k] = v
    return v


def f_mx(a, b):
    return b if a is None else a if b is None else max(a, b)


def f_mn(a, b):
    return b if a is None else a if b is None else min(a, b)


def f_qk(sch, t, friJn):
    ts = t + 25200000
    yy, mo, dd, _, _ = _ny(ts)
    dn = (calendar.timegm((yy, mo, dd, 0, 0, 0)) * 1000) // 86400000
    wd = (dn + 3) % 7
    _, _, _, hh, mi = _ny(t)
    blk = 0 if hh >= 17 else 1 if hh < 6 else 2 if hh < 12 else 3
    m6 = (((hh - 18) * 60 + mi) if hh >= 18 else 0) if blk == 0 else (hh - (0 if blk == 1 else 6 if blk == 2 else 12)) * 60 + mi
    i90 = min(3, m6 // 90)
    if sch == 0:
        ck = (dn * 4 + blk) * 4 + i90
        qi = min(3, ((m6 - i90 * 90) * 2) // 45)
    elif sch == 1:
        ck = dn * 4 + blk
        qi = i90
    elif sch == 2:
        ck = dn
        qi = blk
    elif sch == 3:
        ck = (dn + 3) // 7
        qi = wd if wd <= 3 else 3 if (wd == 4 and friJn) else -1
    elif sch == 4:
        d1 = dn - dd + 1
        w1 = (d1 + 3) % 7
        fw = d1 + (2 if w1 == 5 else 1 if w1 == 6 else 0)
        ck = yy * 12 + mo - 1
        qi = min(3, (dn + 3) // 7 - (fw + 3) // 7)
    else:
        ck = yy
        qi = (mo - 1) // 3
    return ck, qi


def f_sch(sl):
    return 0 if sl <= 1 else 1 if sl <= 4 else 3 if sl == 7 else 2 if sl <= 8 else 4 if sl == 9 else 5


def f_pm(p2, p1, p0):
    r = f_mx(f_mx(p2, p1), p0)
    aft = None
    if r is not None:
        if p2 is not None and p2 == r:
            aft = f_mx(p1, p0)
        elif p1 is not None and p1 == r:
            aft = p0
    return r, aft


def f_in(t, a, b):
    return t is not None and a <= t < b


def f_agg6(a, b, us, hs, ls):
    mx = mn = None
    for u, h, l in zip(us, hs, ls):
        if f_in(u, a, b):
            mx = f_mx(mx, h)
            mn = f_mn(mn, l)
    return mx, mn


class Cfg:
    def __init__(self, typeIn="Sequential", lenIn="A", cycNext=False, pm1=False, friJn=False, maxC=18, invB=False, norCap=20):
        self.useSeq = typeIn != "Normal"
        self.useNor = typeIn != "Sequential"
        self.pm1 = pm1
        self.cycN = 1 if cycNext else 0
        self.rulB = lenIn in ("AB", "ABC")
        self.rulC = lenIn in ("AC", "ABC")
        self.friJn = friJn
        self.maxC = maxC
        self.invB = invB
        self.norCap = norCap


class Cand:
    __slots__ = ("lvl", "sT", "sTC", "sN", "qo", "co", "bRef", "bAft")

    def __init__(self, lvl, sT, sTC, sN, qo, co, bRef, bAft):
        self.lvl, self.sT, self.sTC, self.sN, self.qo, self.co, self.bRef, self.bAft = lvl, sT, sTC, sN, qo, co, bRef, bAft


class Dir:
    """f_dir: one call site = one instance of its var state."""

    def __init__(self, cfg):
        self.c = cfg
        self.a1 = self.a2 = self.b1 = self.b2 = None
        self.t1 = self.tc1 = None
        self.x1 = True
        self.q1 = self.c1 = None
        self.cq = self.cc = None
        self.qP = self.qT = self.qTC = self.qN = None
        self.qBr = False
        self.qbP = self.qbA = self.qmP = self.qmA = self.qpR = self.qpA = None
        self.seqC = []
        self.norC = []

    def step(self, n, t, tc, aX, bX, qo, co, exc):
        c = self.c
        hit = False
        hT = hTC = hP = hB = None
        hK = 0
        # 1.
        sw = (not self.x1) and self.a1 is not None and self.a2 is not None and self.a1 > self.a2 and self.a1 > aX
        pmR = pmA = None
        if sw:
            pmR, pmA = f_pm(self.b2, self.b1, bX)
        if c.useSeq and self.cq is not None and self.q1 is not None and self.q1 == self.cq:
            if sw and (self.qP is None or self.a1 > self.qP):
                self.qP = self.a1
                self.qT = self.t1
                self.qTC = self.tc1
                self.qN = n - 1
                self.qBr = False
                self.qpR = pmR
                self.qpA = pmA
            if (not self.x1) and self.b2 is not None and self.b1 is not None and bX is not None and self.b1 > self.b2 and self.b1 > bX and (self.qbP is None or self.b1 > self.qbP):
                self.qbP = self.b1
                self.qbA = None
        if c.useNor and sw:
            self.norC.append(Cand(self.a1, self.t1, self.tc1, n - 1, self.q1, self.c1, pmR, pmA))
            if len(self.norC) > c.norCap:
                self.norC.pop(0)
        # 2.
        if c.useSeq and (exc or self.cq is None or qo != self.cq):
            if self.cq is not None and self.qP is not None and not self.qBr:
                bR = self.qpR if c.pm1 else (self.qbP if self.qbP is not None else self.qmP)
                bA = self.qpA if c.pm1 else (self.qbA if self.qbP is not None else self.qmA)
                self.seqC.append(Cand(self.qP, self.qT, self.qTC, self.qN, self.cq, self.cc, bR, bA))
                if len(self.seqC) > 8:
                    self.seqC.pop(0)
            self.cq = None if exc else qo
            self.cc = None if exc else co
            self.qP = self.qT = self.qTC = self.qN = None
            self.qBr = False
            self.qbP = self.qbA = self.qmP = self.qmA = self.qpR = self.qpA = None
        # 3.
        if c.useSeq and not exc and self.cq is not None:
            if self.qP is not None and aX > self.qP:
                self.qBr = True
            if bX is not None:
                if self.qbP is not None:
                    self.qbA = f_mx(self.qbA, bX)
                if self.qmP is None or bX > self.qmP:
                    self.qmP = bX
                    self.qmA = None
                else:
                    self.qmA = f_mx(self.qmA, bX)
                if self.qpR is not None:
                    self.qpA = f_mx(self.qpA, bX)
        # 4. / 5.
        for lst, kind in ((self.seqC, 0), (self.norC, 1)):
            ns = len(lst)
            if ns > 0:
                for i in range(ns - 1, -1, -1):
                    cd = lst[i]
                    gone = (co - cd.co > c.cycN) or (c.rulB and qo - cd.qo > 1) or (c.rulC and n - cd.sN + 1 > c.maxC)
                    if not gone:
                        cd.bAft = f_mx(cd.bAft, bX)
                        if aX > cd.lvl:
                            gone = True
                            if (not exc) and n - cd.sN >= 2 and cd.bRef is not None and (cd.bAft is None or cd.bAft <= cd.bRef) and ((not hit) or cd.lvl > hP):
                                hit = True
                                hT = cd.sT
                                hTC = cd.sTC
                                hP = cd.lvl
                                hB = cd.bRef
                                hK = kind
                    if gone:
                        del lst[i]
        # remember this candle
        self.a2 = self.a1
        self.a1 = aX
        self.b2 = self.b1
        self.b1 = bX
        self.t1 = t
        self.tc1 = tc
        self.x1 = exc
        self.q1 = qo
        self.c1 = co
        return hit, hT, hTC, hP, hB, hK


class Brun:
    """f_brun: runs on the other market's 1-hour candles for the Daily, Weekly and Monthly slots (the first period of its
    history may be incomplete, so that one gives no key)"""

    def __init__(self, sl, friJn=False):
        self.sl = sl
        self.friJn = friJn
        self.pk = None
        self.rh = None
        self.rl = None
        self.ok = False

    def step(self, time, high, low):
        if self.sl >= 9:
            bk, _ = f_qk(2 if self.sl == 9 else 3 if self.sl == 10 else 4, time, self.friJn)
            if self.pk is None or bk != self.pk:
                self.ok = self.pk is not None
                self.pk, self.rh, self.rl = bk, high, low
            else:
                self.rh = max(self.rh, high)
                self.rl = min(self.rl, low)
        return (time, self.rh, self.rl, self.pk if self.ok else None)


class TF:
    """f_tf for one slot. step() takes the gold candle and the nested-request tuple; returns the 19 lagged outputs and
    also records the SMTs found on this candle (for the checks)."""

    def __init__(self, cfg, sl, tf_sec):
        self.c = cfg
        self.sl = sl
        self.hAgg = 6 <= sl <= 8
        self.pAgg = sl >= 9
        self.tf_sec = tf_sec
        self.n = 0
        self.bCnt = 0
        self.qo = 0
        self.co = 0
        self.lCk = None
        self.lQi = None
        self.st = {"cBe": 0, "sTBe": None, "sCBe": None, "sPBe": None, "eTBe": None, "eCBe": None, "ePBe": None, "bRBe": None, "kBe": 0,
                   "cBu": 0, "sTBu": None, "sCBu": None, "sPBu": None, "eTBu": None, "eCBu": None, "ePBu": None, "bRBu": None, "kBu": 0}
        self.dE = Dir(cfg)
        self.dU = Dir(cfg)
        self.smts = []      # (dir, end idx, end time, start time, start level, other-market ref, kind)
        self.trace = []     # per candle: (aX bear, bX bear, aX bull, bX bull, qo, co, exc)

    def step(self, time, time_close, high, low, us, hs, ls, run=(None, None, None, None)):
        """run = (rT, rH, rL, rK): what the second nested request (f_brun on the other market's 1-hour candles) gives
        on this candle; only used by the Daily, Weekly and Monthly slots"""
        s = self.st
        out = (s["cBe"], s["sTBe"], s["sCBe"], s["sPBe"], s["eTBe"], s["eCBe"], s["ePBe"], s["bRBe"], s["kBe"],
               s["cBu"], s["sTBu"], s["sCBu"], s["sPBu"], s["eTBu"], s["eCBu"], s["ePBu"], s["bRBu"], s["kBu"], self.bCnt)
        self.n += 1
        n = self.n
        tc = time + self.tf_sec * 1000 if time_close is None else time_close
        aH, aL = f_agg6(time, tc, us, hs, ls)
        rT, rH, rL, rK = run
        runOk = False
        if self.pAgg and f_in(rT, time, tc) and rK is not None:
            gk, _ = f_qk(2 if self.sl == 9 else 3 if self.sl == 10 else 4, time, self.c.friJn)
            runOk = rK == gk
        sameOk = f_in(us[0], time, tc)
        bH = (None if us[5] is None else aH) if self.hAgg else hs[0] if sameOk else rH if runOk else None
        bL = (None if us[5] is None else aL) if self.hAgg else ls[0] if sameOk else rL if runOk else None
        self.used = "agg" if self.hAgg else "same" if sameOk else "run" if runOk else "none"
        if bH is not None:
            self.bCnt += 1
        ck, qi = f_qk(f_sch(self.sl), time, self.c.friJn)
        exc = qi < 0
        if (not exc) and (self.lCk is None or ck != self.lCk or qi != self.lQi):
            if self.lCk is None or ck != self.lCk:
                self.co += 1
            self.qo += 1
            self.lCk = ck
            self.lQi = qi
        inv = self.c.invB
        neg = (lambda v: None if v is None else -v)
        bXe = neg(bL) if inv else bH
        bXu = bH if inv else neg(bL)
        self.trace.append((high, bXe, -low, bXu, self.qo, self.co, exc))
        hitE, tE, cE, pE, rE, kE = self.dE.step(n, time, tc, high, bXe, self.qo, self.co, exc)
        hitU, tU, cU, pU, rU, kU = self.dU.step(n, time, tc, -low, bXu, self.qo, self.co, exc)
        if hitE:
            s["cBe"] += 1
            s["sTBe"], s["sCBe"], s["sPBe"], s["eTBe"], s["eCBe"], s["ePBe"] = tE, cE, pE, time, tc, high
            s["bRBe"] = -rE if inv else rE
            s["kBe"] = kE
            self.smts.append((0, n - 1, time, tE, pE, rE, kE))
        if hitU:
            s["cBu"] += 1
            s["sTBu"], s["sCBu"], s["sPBu"], s["eTBu"], s["eCBu"], s["ePBu"] = tU, cU, -pU, time, tc, low
            s["bRBu"] = rU if inv else -rU
            s["kBu"] = kU
            self.smts.append((1, n - 1, time, tU, pU, rU, kU))
        return out
