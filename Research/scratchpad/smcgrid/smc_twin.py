"""A line-by-line Python copy of the uploaded Pine "SMC Order Block + FVG Strategy v1.0" signal engine (structure engine lines 773-1468,
legs f_lgSet / f_lgStep, OB detection, f_obScan, f_obNew, f_obPick, f_obSup and the nearest-OB choice of f_obOrders with one free slot,
no kill zone, flat). Display code is left out. Pine's na rules: na compares false, nz(), math.max/min with na -> na.

Use as a module (SmcTwin(cfg).step(bar) per closed bar) or run: python3 -I smc_twin.py M1.npz FIRST_T LAST_T [key=value ...]
which builds M5 bars from M1 rows (server time) and prints one line per bar: "SM t sel_d sel_ent sel_stp sel_uid nOB legs".
"""
import math, sys

NA = float('nan')


def na(x):
    return x is None or (isinstance(x, float) and x != x)


def nz(x, y=0.0):
    return y if na(x) else x


class Cfg:
    def __init__(self, **kw):
        # STRATEGY 1-3 (defaults of v1.0)
        self.obSwing = True; self.obEq = True; self.obMinF = 0.0; self.obExp = 0
        self.msMain = True; self.msInt = False; self.msInn = False; self.msNone = False; self.msAft = True
        self.msDisc = False; self.msPct = 50.0; self.msOld = False; self.msStr = False; self.msSwp = True; self.msSwTf = 'Auto - next timeframe up'
        self.obEnt = 'OB near edge'; self.obStp = 'OB far edge'; self.obUnit = 'Price'; self.obPip = 0.0; self.obBuf = 0.0
        # indicator settings that change the engine
        self.altMode = False; self.inPivK = 1; self.pbBodyOn = False; self.pbBodyRef = False; self.pbSwp2 = False
        self.mintick = 0.01; self.tfSec = 300; self.pipSz = 0.1   # gold: pip 0.1 (obPip 0 = auto)
        for k, v in kw.items():
            if not hasattr(self, k): raise KeyError(k)
            cur = getattr(self, k)
            setattr(self, k, v if not isinstance(v, str) or isinstance(cur, str) else (v in ('1', 'true', 'True') if isinstance(cur, bool) else type(cur)(v)))


class SLine:
    __slots__ = ('x1', 'price', 'sid', 'born', 'done', 'swpP', 'swpB', 'refP', 'idmP', 'idmB', 'idmHit', 'swpT')

    def __init__(self, p, b, sid, born):
        self.x1 = b; self.price = p; self.sid = sid; self.born = born; self.done = False
        self.swpP = NA; self.swpB = None; self.refP = NA; self.idmP = NA; self.idmB = None; self.idmHit = False; self.swpT = False


class Tracker:
    __slots__ = ('isHigh', 'potential', 'potentialBar', 'count', 'refLevel', 'swept')

    def __init__(self, isHigh):
        self.isHigh = isHigh; self.potential = NA; self.potentialBar = None; self.count = 0; self.refLevel = NA; self.swept = False


class LG:
    __slots__ = ('d', 's', 'k', 't', 'o', 'p', 'x', 'l')

    def __init__(self, d=0, s=0, k=0, t=0, o=-1, p=0.0, x=0.0, l=0.0):
        self.d = d; self.s = s; self.k = k; self.t = t; self.o = o; self.p = p; self.x = x; self.l = l


class OB:
    __slots__ = ('uid', 'd', 'b1', 'top', 'bot', 'ent', 'sl')

    def __init__(self, uid, d, b1, top, bot, ent, sl):
        self.uid = uid; self.d = d; self.b1 = b1; self.top = top; self.bot = bot; self.ent = ent; self.sl = sl


def round_to_mintick(x, mt):
    # Pine: the nearest multiple of mintick, ties up
    return math.floor(x / mt + 0.5) * mt


class SmcTwin:
    def __init__(self, cfg):
        c = self.c = cfg
        self.bi = -1
        self.O = []; self.H = []; self.L = []; self.C = []; self.T = []
        self.bufHi = []; self.bufLo = []; self.bufDir = []
        self.msLoB = []; self.msLoP = []; self.msHiB = []; self.msHiP = []
        self.mnHiP = []; self.mnHiB = []; self.mnLoP = []; self.mnLoB = []
        self.hiT = Tracker(True); self.loT = Tracker(False); self.aHiT = Tracker(True); self.aLoT = Tracker(False)
        self.huntHi = True; self.huntLo = True; self.lastAHiP = NA; self.lastALoP = NA
        self.trendDir = 0; self.ceilS = None; self.florS = None; self.allHi = NA; self.allLo = NA
        self.iTrend = 0; self.pvHiP = []; self.pvHiB = []; self.pvLoP = []; self.pvLoB = []
        self.iAncB = None
        self.iCeilP = NA; self.iCeilB = None; self.iCeilBorn = None; self.iCeilSwp = NA; self.iCeilSwpB = None; self.iCeilSwpT = False; self.iCeilRef = NA; self.iCeilIdmP = NA; self.iCeilIdmHit = False
        self.iFlorP = NA; self.iFlorB = None; self.iFlorBorn = None; self.iFlorSwp = NA; self.iFlorSwpB = None; self.iFlorSwpT = False; self.iFlorRef = NA; self.iFlorIdmP = NA; self.iFlorIdmHit = False
        self.nTrend = 0; self.nAncB = None
        self.nCeilP = NA; self.nCeilB = None; self.nCeilBorn = None; self.nCeilSwp = NA; self.nCeilSwpB = None; self.nCeilSwpT = False; self.nCeilRef = NA; self.nCeilIdmP = NA; self.nCeilIdmHit = False
        self.nFlorP = NA; self.nFlorB = None; self.nFlorBorn = None; self.nFlorSwp = NA; self.nFlorSwpB = None; self.nFlorSwpT = False; self.nFlorRef = NA; self.nFlorIdmP = NA; self.nFlorIdmHit = False
        self.lgC = [LG(), LG(), LG()]; self.lgN = [LG(), LG(), LG()]
        self.obA = []; self.uid = 0
        cs = c.tfSec
        m = c.msSwTf
        self.swTfSec = 300 if m == '5 minutes' else 900 if m == '15 minutes' else 3600 if m == '1 hour' else 14400 if m == '4 hours' else 86400 if m == '1 day' else \
            (300 if cs < 300 else 900 if cs < 900 else 3600 if cs < 3600 else 14400 if cs < 14400 else 86400 if cs < 86400 else 604800 if cs < 604800 else 2592000)
        self.swOn = c.msSwp and self.swTfSec > cs

    # history of the chart series: s bars ago (NA before the first bar)
    def h(self, s): return self.H[-1 - s] if s < len(self.H) else NA
    def l(self, s): return self.L[-1 - s] if s < len(self.L) else NA
    def cl(self, s): return self.C[-1 - s] if s < len(self.C) else NA
    def op(self, s): return self.O[-1 - s] if s < len(self.O) else NA

    # ---- helpers (Pine lines 432-626) ----
    def update(self, t, swpLvl):
        o, hi, lo, c = self.op(0), self.h(0), self.l(0), self.cl(0)
        confP = NA; confB = None
        bearC = c < o; bullC = c > o
        pbBd = abs(c - o); pbWk = max(hi - max(o, c), min(o, c) - lo)
        pbQ = not (self.c.pbBodyOn or self.c.pbBodyRef) or pbBd > pbWk
        pb = (bearC if t.isHigh else bullC) and pbQ
        pbRf = (min(o, c) if t.isHigh else max(o, c)) if self.c.pbBodyRef else (lo if t.isHigh else hi)
        newExt = na(t.potential) or (hi >= t.potential if t.isHigh else lo <= t.potential)
        if newExt:
            t.potential = hi if t.isHigh else lo; t.potentialBar = self.bi; t.count = 1 if pb else 0; t.refLevel = pbRf if pb else NA; t.swept = False
        else:
            if not na(swpLvl) and (lo < swpLvl if t.isHigh else hi > swpLvl):
                t.swept = True
            if pb:
                beyond = (not na(t.refLevel)) and (c < t.refLevel if t.isHigh else c > t.refLevel)
                if t.count == 0:
                    t.count = 1; t.refLevel = pbRf
                elif t.count == 1 and beyond and t.swept:
                    confP = t.potential; confB = t.potentialBar
                    t.potential = hi if t.isHigh else lo; t.potentialBar = self.bi; t.count = 1; t.refLevel = pbRf; t.swept = False
                elif t.count == 1 and beyond:
                    t.count = 2; t.refLevel = pbRf
                elif t.count == 2 and beyond:
                    confP = t.potential; confB = t.potentialBar
                    t.potential = hi if t.isHigh else lo; t.potentialBar = self.bi; t.count = 1; t.refLevel = pbRf; t.swept = False
        return confP, confB

    def retExtreme(self, fromBar, findHigh):
        sz = len(self.bufLo); jEnd = sz - 1; p = NA; b = None
        if jEnd > 0:
            j0 = max(0, min(fromBar - self.bi + sz, jEnd - 1))
            src = self.bufHi if findHigh else self.bufLo
            base = self.bi - sz + 1
            for j in range(j0, jEnd):
                v = src[j]
                if na(p) or (v >= p if findHigh else v <= p):
                    p = v; b = base + j
        return p, b

    def retExtInc(self, fromBar, findHigh):
        sz = len(self.bufLo); jEnd = sz - 1; p = NA; b = None
        if jEnd >= 0:
            j0 = max(0, min(fromBar - self.bi + sz, jEnd))
            src = self.bufHi if findHigh else self.bufLo
            base = self.bi - sz + 1
            for j in range(j0, jEnd + 1):
                v = src[j]
                if na(p) or (v >= p if findHigh else v <= p):
                    p = v; b = base + j
        return p, b

    def rearm(self, t, p, b):
        t.potential = p; t.potentialBar = b
        sz = len(self.bufHi); idx = (b - self.bi + sz - 1) if b is not None else -1
        ok = b is not None and 0 <= idx <= sz - 1
        dr = self.bufDir[idx] if ok else 0
        pb = dr == -1 if t.isHigh else dr == 1
        t.count = 1 if pb else 0
        t.refLevel = (self.bufLo[idx] if t.isHigh else self.bufHi[idx]) if pb else NA
        t.swept = False

    def armHere(self, t):
        hi, lo, o, c = self.h(0), self.l(0), self.op(0), self.cl(0)
        t.potential = hi if t.isHigh else lo; t.potentialBar = self.bi
        pb = c < o if t.isHigh else c > o
        t.count = 1 if pb else 0
        t.refLevel = (lo if t.isHigh else hi) if pb else NA
        t.swept = False

    def isSwing(self, pb, isHigh, k):
        sz = len(self.bufHi); idx = pb - self.bi + sz - 1
        ok = pb is not None and idx - k >= 0 and idx <= sz - 1
        if ok:
            p = self.bufHi[idx] if isHigh else self.bufLo[idx]
            for j in range(1, k + 1):
                v = self.bufHi[idx - j] if isHigh else self.bufLo[idx - j]
                if (v > p) if isHigh else (v < p):
                    ok = False
        return ok

    @staticmethod
    def swpConf(arrB, swpB):
        ok = False; n = len(arrB)
        if swpB is not None and n > 0:
            for i in range(n - 1, -1, -1):
                cb = arrB[i]
                if cb == swpB:
                    ok = True; break
                if cb < swpB:
                    break
        return ok

    def lastMinor(self, wantLow, beforeBar):
        arrB = self.msLoB if wantLow else self.msHiB
        arrP = self.msLoP if wantLow else self.msHiP
        p = NA; b = None
        for i in range(len(arrB) - 1, -1, -1):
            if arrB[i] < beforeBar:
                p = arrP[i]; b = arrB[i]; break
        return p, b

    def armIdm(self, s):
        if s is not None:
            isCeil = s.sid == 0 or s.sid == 2
            ip, ib = self.lastMinor(isCeil, s.x1)
            s.idmP = ip; s.idmB = ib; s.idmHit = False
            if not na(ip):
                xp, xb = self.retExtreme(s.x1, not isCeil)
                takenPast = not na(xp) and (xp < ip if isCeil else xp > ip)
                takenNow = self.l(0) < ip if isCeil else self.h(0) > ip
                if takenPast or takenNow:
                    s.idmHit = True

    def intArmIdm(self, pivB, isCeil):
        ip, ib = self.lastMinor(isCeil, pivB)
        hit = False
        if not na(ip):
            xp, xb = self.retExtreme(pivB, not isCeil)
            takenPast = not na(xp) and (xp < ip if isCeil else xp > ip)
            takenNow = self.l(0) < ip if isCeil else self.h(0) > ip
            hit = takenPast or takenNow
        return ip, hit

    def mkSLine(self, p, b, sid):
        return SLine(p, b, sid, self.bi)

    def lgSet(self, k, d, sb, sp, lvl, strong):
        c = self.c
        if sb is not None and not na(sp) and (strong or not c.msStr):
            xp, xb = self.retExtInc(sb - 1, d == 1)
            g = LG(d, sb, self.bi, self.swEnd, -1, sp, nz(xp, self.h(0) if d == 1 else self.l(0)), lvl)
            (self.lgN if self.swOn else self.lgC)[k] = g

    # ---- one closed bar ----
    def step(self, t, o, hi, lo, cl):
        c = self.c
        self.bi += 1; bi = self.bi
        self.T.append(t); self.O.append(o); self.H.append(hi); self.L.append(lo); self.C.append(cl)
        if len(self.H) > 64:
            del self.T[0], self.O[0], self.H[0], self.L[0], self.C[0]
        P = self.swTfSec
        self.swEnd = (t // P + 1) * P if self.swOn else t + c.tfSec          # time_close(_swTf) (aligned candles, server time)
        self.timeClose = t + c.tfSec
        self.engine()
        return self.strategy_part()

    def engine(self):
        c = self.c; bi = self.bi
        high, low, close, open_ = self.h(0), self.l(0), self.cl(0), self.op(0)
        self.bufHi.append(high); self.bufLo.append(low); self.bufDir.append(1 if close > open_ else -1 if close < open_ else 0)
        if len(self.bufHi) > 5150:
            sz = len(self.bufHi)
            self.bufHi = self.bufHi[sz - 4900:]; self.bufLo = self.bufLo[sz - 4900:]; self.bufDir = self.bufDir[sz - 4900:]
        self.allHi = high if na(self.allHi) else max(self.allHi, high)
        self.allLo = low if na(self.allLo) else min(self.allLo, low)
        if bi >= 2:
            if self.l(1) < self.l(2) and self.l(1) < low:
                self.msLoB.append(bi - 1); self.msLoP.append(self.l(1))
                if len(self.msLoB) > 200: del self.msLoB[0]; del self.msLoP[0]
            if self.h(1) > self.h(2) and self.h(1) > high:
                self.msHiB.append(bi - 1); self.msHiP.append(self.h(1))
                if len(self.msHiB) > 200: del self.msHiB[0]; del self.msHiP[0]
        swpH = self.florS.price if (c.pbSwp2 and self.florS is not None) else NA
        swpL = self.ceilS.price if (c.pbSwp2 and self.ceilS is not None) else NA
        phP, phB = self.update(self.hiT, swpH)
        plP, plB = self.update(self.loT, swpL)
        if not na(phP):
            self.mnHiP.append(phP); self.mnHiB.append(phB)
            if len(self.mnHiB) > 300: del self.mnHiP[0]; del self.mnHiB[0]
        if not na(plP):
            self.mnLoP.append(plP); self.mnLoB.append(plB)
            if len(self.mnLoB) > 300: del self.mnLoP[0]; del self.mnLoB[0]
        aPhP = NA; aPhB = None; aPlP = NA; aPlB = None
        if self.huntHi:
            aPhP, aPhB = self.update(self.aHiT, self.iFlorP if c.pbSwp2 else NA)
        if self.huntLo:
            aPlP, aPlB = self.update(self.aLoT, self.iCeilP if c.pbSwp2 else NA)
        if not na(aPhP):
            self.huntHi = False; self.huntLo = True; self.lastAHiP = aPhP
            rlp, rlb = self.retExtreme(aPhB, False)
            useNow = na(rlp) or low <= rlp
            self.rearm(self.aLoT, low if useNow else rlp, bi if useNow else rlb)
        if not na(aPlP):
            self.huntLo = False; self.huntHi = True; self.lastALoP = aPlP
            rhp, rhb = self.retExtreme(aPlB, True)
            useNowH = na(rhp) or high >= rhp
            self.rearm(self.aHiT, high if useNowH else rhp, bi if useNowH else rhb)
        if not self.huntHi and not na(self.lastAHiP) and high >= self.lastAHiP:
            self.huntHi = True; self.huntLo = False; self.armHere(self.aHiT)
        elif not self.huntLo and not na(self.lastALoP) and low <= self.lastALoP:
            self.huntLo = True; self.huntHi = False; self.armHere(self.aLoT)
        if not na(aPhP):
            self.pvHiP.append(aPhP); self.pvHiB.append(aPhB)
            if len(self.pvHiB) > 300: del self.pvHiP[0]; del self.pvHiB[0]
        if not na(aPlP):
            self.pvLoP.append(aPlP); self.pvLoB.append(aPlB)
            if len(self.pvLoB) > 300: del self.pvLoP[0]; del self.pvLoB[0]

        if not na(phP):
            cSwept = False; cEq = False
            if self.ceilS is not None:
                cSwept = not na(self.ceilS.swpP); cEq = phP == self.ceilS.price
            adoptC = (phP >= self.allHi and not cSwept and not cEq) if self.trendDir == 0 else self.ceilS is None
            if adoptC:
                self.ceilS = self.mkSLine(phP, phB, 2 if self.trendDir == -1 else 0)
                self.armIdm(self.ceilS)
        if not na(plP):
            fSwept = False; fEq = False
            if self.florS is not None:
                fSwept = not na(self.florS.swpP); fEq = plP == self.florS.price
            adoptF = (plP <= self.allLo and not fSwept and not fEq) if self.trendDir == 0 else self.florS is None
            if adoptF:
                self.florS = self.mkSLine(plP, plB, 3 if self.trendDir == 1 else 1)
                self.armIdm(self.florS)
        cS = self.ceilS
        if cS is not None and not cS.idmHit and not na(cS.idmP) and low < cS.idmP:
            cS.idmHit = True
        fS = self.florS
        if fS is not None and not fS.idmHit and not na(fS.idmP) and high > fS.idmP:
            fS.idmHit = True

        evBosUp = evBosDn = evChoUp = evChoDn = False
        if self.ceilS is not None and bi > self.ceilS.born:
            cS = self.ceilS
            if close > cS.price and (self.trendDir == -1 or not c.altMode or cS.idmHit or na(cS.idmP)):
                isCho = self.trendDir == -1
                evChoUp = isCho; evBosUp = not isCho
                srcC = cS.x1
                rpC, rbC = self.retExtInc(srcC, False)
                self.lgSet(0, 1, rbC, rpC, cS.price, cS.idmHit)
                if not na(rpC):
                    self.florS = self.mkSLine(rpC, rbC, 3); self.armIdm(self.florS)
                self.trendDir = 1
                self.ceilS = None
            else:
                if high > cS.price:
                    if na(cS.swpP) or high > cS.swpP:
                        cS.swpP = high; cS.swpB = bi; cS.swpT = False
                    if c.altMode and not cS.idmHit and not na(cS.idmP) and close > cS.price and not na(cS.swpP):
                        mpC, mbC, mdC = cS.swpP, cS.swpB, cS.sid
                        self.ceilS = cS = self.mkSLine(mpC, mbC, mdC); self.armIdm(cS)
                if not na(cS.swpP) and na(cS.refP):
                    cS.refP = self.retExtreme(cS.x1, False)[0]
                if cS.swpB is not None and cS.swpB == bi and self.trendDir == 1 and not na(cS.refP) and low < cS.refP:
                    cS.swpT = True
                if self.trendDir == 1 and not na(cS.swpP) and not na(cS.refP) and low < cS.refP and (not cS.swpT or self.swpConf(self.mnHiB, cS.swpB)):
                    spC = cS.swpP; sbC = cS.x1
                    if not na(spC):
                        sdC = cS.sid
                        self.ceilS = cS = self.mkSLine(spC, sbC, sdC); self.armIdm(cS)

        if self.florS is not None and bi > self.florS.born:
            fS = self.florS
            if close < fS.price and (self.trendDir == 1 or not c.altMode or fS.idmHit or na(fS.idmP)):
                isCho = self.trendDir == 1
                evChoDn = isCho; evBosDn = not isCho
                srcF = fS.x1
                rpF, rbF = self.retExtInc(srcF, True)
                self.lgSet(0, -1, rbF, rpF, fS.price, fS.idmHit)
                if not na(rpF):
                    self.ceilS = self.mkSLine(rpF, rbF, 2); self.armIdm(self.ceilS)
                self.trendDir = -1
                self.florS = None
            else:
                if low < fS.price:
                    if na(fS.swpP) or low < fS.swpP:
                        fS.swpP = low; fS.swpB = bi; fS.swpT = False
                    if c.altMode and not fS.idmHit and not na(fS.idmP) and close < fS.price and not na(fS.swpP):
                        mpF, mbF, mdF = fS.swpP, fS.swpB, fS.sid
                        self.florS = fS = self.mkSLine(mpF, mbF, mdF); self.armIdm(fS)
                if not na(fS.swpP) and na(fS.refP):
                    fS.refP = self.retExtreme(fS.x1, True)[0]
                if fS.swpB is not None and fS.swpB == bi and self.trendDir == -1 and not na(fS.refP) and high > fS.refP:
                    fS.swpT = True
                if self.trendDir == -1 and not na(fS.swpP) and not na(fS.refP) and high > fS.refP and (not fS.swpT or self.swpConf(self.mnLoB, fS.swpB)):
                    spF = fS.swpP; sbF = fS.x1
                    if not na(spF):
                        sdF = fS.sid
                        self.florS = fS = self.mkSLine(spF, sbF, sdF); self.armIdm(fS)

        mainEvt = evBosUp or evBosDn or evChoUp or evChoDn
        iAnchor = None
        if self.trendDir == 1:
            if self.ceilS is not None: iAnchor = self.ceilS.x1
        elif self.trendDir == -1:
            if self.florS is not None: iAnchor = self.florS.x1
        if mainEvt:
            self.iTrend = 0; self.iAncB = None
            self.iCeilP = NA; self.iCeilB = None; self.iCeilBorn = None; self.iCeilSwp = NA; self.iCeilSwpB = None; self.iCeilRef = NA; self.iCeilIdmP = NA; self.iCeilIdmHit = False
            self.iFlorP = NA; self.iFlorB = None; self.iFlorBorn = None; self.iFlorSwp = NA; self.iFlorSwpB = None; self.iFlorRef = NA; self.iFlorIdmP = NA; self.iFlorIdmHit = False
        intEvt = self.sub(1, iAnchor, mainEvt, aPhP, aPhB, aPlP, aPlB, close, high, low)
        nAnchor = None
        if self.iTrend == 1:
            if self.iCeilB is not None: nAnchor = self.iCeilB
        elif self.iTrend == -1:
            if self.iFlorB is not None: nAnchor = self.iFlorB
        if mainEvt or intEvt:
            self.nTrend = 0; self.nAncB = None
            self.nCeilP = NA; self.nCeilB = None; self.nCeilBorn = None; self.nCeilSwp = NA; self.nCeilSwpB = None; self.nCeilRef = NA; self.nCeilIdmP = NA; self.nCeilIdmHit = False
            self.nFlorP = NA; self.nFlorB = None; self.nFlorBorn = None; self.nFlorSwp = NA; self.nFlorSwpB = None; self.nFlorRef = NA; self.nFlorIdmP = NA; self.nFlorIdmHit = False
        self.sub(2, nAnchor, mainEvt or intEvt, aPhP, aPhB, aPlP, aPlB, close, high, low)

    # the internal (k = 1, prefix i) and inner (k = 2, prefix n) engines: the Pine code is the same text with other names
    def sub(self, k, anchor, blocked, aPhP, aPhB, aPlP, aPlB, close, high, low):
        c = self.c; bi = self.bi; pre = 'i' if k == 1 else 'n'
        g = lambda n: getattr(self, pre + n)
        def s(n, v): setattr(self, pre + n, v)
        if g('AncB') is None and anchor is not None:
            s('AncB', anchor)
            if na(g('CeilP')) and len(self.pvHiB) > 0:
                for j in range(len(self.pvHiB)):
                    sb = self.pvHiB[j]
                    if sb > g('AncB') and close < self.pvHiP[j] and (c.inPivK <= 1 or self.isSwing(sb, True, c.inPivK)):
                        s('CeilP', self.pvHiP[j]); s('CeilB', sb); s('CeilBorn', bi)
                        ip, ih = self.intArmIdm(sb, True); s('CeilIdmP', ip); s('CeilIdmHit', ih)
                        break
            if na(g('FlorP')) and len(self.pvLoB) > 0:
                for j in range(len(self.pvLoB)):
                    sb = self.pvLoB[j]
                    if sb > g('AncB') and close > self.pvLoP[j] and (c.inPivK <= 1 or self.isSwing(sb, False, c.inPivK)):
                        s('FlorP', self.pvLoP[j]); s('FlorB', sb); s('FlorBorn', bi)
                        ip, ih = self.intArmIdm(sb, False); s('FlorIdmP', ip); s('FlorIdmHit', ih)
                        break
        evUp = evDn = False
        if not blocked and g('AncB') is not None:
            if not na(aPhP) and aPhB > g('AncB') and close < aPhP and (c.inPivK <= 1 or self.isSwing(aPhB, True, c.inPivK)):
                if na(g('CeilP')):
                    s('CeilP', aPhP); s('CeilB', aPhB); s('CeilBorn', bi); s('CeilSwp', NA); s('CeilSwpB', None); s('CeilRef', NA)
                    ip, ih = self.intArmIdm(aPhB, True); s('CeilIdmP', ip); s('CeilIdmHit', ih)
            if not na(aPlP) and aPlB > g('AncB') and close > aPlP and (c.inPivK <= 1 or self.isSwing(aPlB, False, c.inPivK)):
                if na(g('FlorP')):
                    s('FlorP', aPlP); s('FlorB', aPlB); s('FlorBorn', bi); s('FlorSwp', NA); s('FlorSwpB', None); s('FlorRef', NA)
                    ip, ih = self.intArmIdm(aPlB, False); s('FlorIdmP', ip); s('FlorIdmHit', ih)
            if not na(g('CeilP')) and not g('CeilIdmHit') and not na(g('CeilIdmP')) and low < g('CeilIdmP'):
                s('CeilIdmHit', True)
            if not na(g('FlorP')) and not g('FlorIdmHit') and not na(g('FlorIdmP')) and high > g('FlorIdmP'):
                s('FlorIdmHit', True)

            if not na(g('CeilP')) and g('CeilBorn') is not None and bi > g('CeilBorn'):
                if close > g('CeilP') and (g('Trend') != 1 or not c.altMode or g('CeilIdmHit') or na(g('CeilIdmP'))):
                    evUp = True
                    rp, rb = self.retExtInc(g('CeilB'), False)
                    self.lgSet(k, 1, rb, rp, g('CeilP'), g('CeilIdmHit'))
                    if not na(rp):
                        s('FlorP', rp); s('FlorB', rb); s('FlorBorn', bi); s('FlorSwp', NA); s('FlorSwpB', None); s('FlorRef', NA)
                        ip, ih = self.intArmIdm(rb, False); s('FlorIdmP', ip); s('FlorIdmHit', ih)
                    s('Trend', 1)
                    s('CeilP', NA); s('CeilB', None); s('CeilBorn', None); s('CeilSwp', NA); s('CeilSwpB', None); s('CeilRef', NA); s('CeilIdmP', NA); s('CeilIdmHit', False)
                else:
                    if high > g('CeilP'):
                        if na(g('CeilRef')):
                            s('CeilRef', self.retExtreme(g('CeilB'), False)[0])
                        if na(g('CeilSwp')) or high > g('CeilSwp'):
                            s('CeilSwp', high); s('CeilSwpB', bi); s('CeilSwpT', False)
                        if c.altMode and not g('CeilIdmHit') and not na(g('CeilIdmP')) and close > g('CeilP') and not na(g('CeilSwp')):
                            amp = g('CeilSwp'); amb = g('CeilSwpB')
                            s('CeilP', amp); s('CeilB', amb); s('CeilBorn', bi); s('CeilSwp', NA); s('CeilSwpB', None); s('CeilSwpT', False); s('CeilRef', NA)
                            ip, ih = self.intArmIdm(amb, True); s('CeilIdmP', ip); s('CeilIdmHit', ih)
                    if g('CeilSwpB') is not None and g('CeilSwpB') == bi and g('Trend') == 1 and not na(g('CeilRef')) and low < g('CeilRef'):
                        s('CeilSwpT', True)
                    if g('Trend') == 1 and not na(g('CeilSwp')) and not na(g('CeilRef')) and low < g('CeilRef') and (not g('CeilSwpT') or self.swpConf(self.pvHiB, g('CeilSwpB'))):
                        ipC = g('CeilSwp'); ibC = g('CeilB')
                        if not na(ipC):
                            s('CeilP', ipC); s('CeilB', ibC); s('CeilBorn', bi); s('CeilSwp', NA); s('CeilSwpB', None); s('CeilRef', NA)
                            ip, ih = self.intArmIdm(ibC, True); s('CeilIdmP', ip); s('CeilIdmHit', ih)

            if not na(g('FlorP')) and g('FlorBorn') is not None and bi > g('FlorBorn'):
                if close < g('FlorP') and (g('Trend') != -1 or not c.altMode or g('FlorIdmHit') or na(g('FlorIdmP'))):
                    evDn = True
                    rp, rb = self.retExtInc(g('FlorB'), True)
                    self.lgSet(k, -1, rb, rp, g('FlorP'), g('FlorIdmHit'))
                    if not na(rp):
                        s('CeilP', rp); s('CeilB', rb); s('CeilBorn', bi); s('CeilSwp', NA); s('CeilSwpB', None); s('CeilRef', NA)
                        ip, ih = self.intArmIdm(rb, True); s('CeilIdmP', ip); s('CeilIdmHit', ih)
                    s('Trend', -1)
                    s('FlorP', NA); s('FlorB', None); s('FlorBorn', None); s('FlorSwp', NA); s('FlorSwpB', None); s('FlorRef', NA); s('FlorIdmP', NA); s('FlorIdmHit', False)
                else:
                    if low < g('FlorP'):
                        if na(g('FlorRef')):
                            s('FlorRef', self.retExtreme(g('FlorB'), True)[0])
                        if na(g('FlorSwp')) or low < g('FlorSwp'):
                            s('FlorSwp', low); s('FlorSwpB', bi); s('FlorSwpT', False)
                        if c.altMode and not g('FlorIdmHit') and not na(g('FlorIdmP')) and close < g('FlorP') and not na(g('FlorSwp')):
                            amp = g('FlorSwp'); amb = g('FlorSwpB')
                            s('FlorP', amp); s('FlorB', amb); s('FlorBorn', bi); s('FlorSwp', NA); s('FlorSwpB', None); s('FlorSwpT', False); s('FlorRef', NA)
                            ip, ih = self.intArmIdm(amb, False); s('FlorIdmP', ip); s('FlorIdmHit', ih)
                    if g('FlorSwpB') is not None and g('FlorSwpB') == bi and g('Trend') == -1 and not na(g('FlorRef')) and high > g('FlorRef'):
                        s('FlorSwpT', True)
                    if g('Trend') == -1 and not na(g('FlorSwp')) and not na(g('FlorRef')) and high > g('FlorRef') and (not g('FlorSwpT') or self.swpConf(self.pvLoB, g('FlorSwpB'))):
                        ipF = g('FlorSwp'); ibF = g('FlorB')
                        if not na(ipF):
                            s('FlorP', ipF); s('FlorB', ibF); s('FlorBorn', bi); s('FlorSwp', NA); s('FlorSwpB', None); s('FlorRef', NA)
                            ip, ih = self.intArmIdm(ibF, False); s('FlorIdmP', ip); s('FlorIdmHit', ih)
        return evUp or evDn

    # ---- the OB part (Pine lines 2982-2997) ----
    def dist(self, v, ref):
        c = self.c
        return v * (c.obPip if c.obPip > 0 else c.pipSz) if c.obUnit == 'Pips' else ref * v / 100.0 if c.obUnit == '% of price' else v

    def obIn(self, o, k):
        g = self.lgC[k]
        return g.d == o.d and o.b1 >= g.s and (self.c.msAft or o.b1 <= g.k)

    def obSup(self, o):
        c = self.c
        ok = c.msNone
        if not c.msNone:
            for k in range(3):
                g = self.lgC[k]; n = self.lgN[k]
                on = c.msMain if k == 0 else c.msInt if k == 1 else c.msInn
                if on and n.d == 0 and self.obIn(o, k) and (not c.msDisc or o.d * (g.x - (g.x - g.p) * c.msPct / 100.0 - o.ent) >= 0) and (not c.msOld or g.o == o.uid):
                    ok = True; break
        return ok

    def strategy_part(self):
        c = self.c; bi = self.bi
        high, low, close, open_ = self.h(0), self.l(0), self.cl(0), self.op(0)
        pc1 = nz(self.cl(1), close)
        h1, l1, h2, l2, h3, l3, c2, o2 = self.h(1), self.l(1), self.h(2), self.l(2), self.h(3), self.l(3), self.cl(2), self.op(2)
        ob3in = high <= h1 and low >= l1
        gap = self.dist(c.obMinF, close)
        obUp = c2 < o2 and low > h2 and not ob3in and (l1 >= l2 if c.obEq else l1 > l2) and (not c.obSwing or (l3 >= l2 if c.obEq else l3 > l2)) and low - h2 >= gap
        obDn = c2 > o2 and high < l2 and not ob3in and (h1 <= h2 if c.obEq else h1 < h2) and (not c.obSwing or (h3 <= h2 if c.obEq else h3 < h2)) and l2 - high >= gap
        # f_lgStep
        t = self.T[-1]
        for k in range(3):
            g = self.lgN[k]
            if g.d != 0:
                g.x = max(g.x, high) if g.d == 1 else min(g.x, low)
                past = t >= g.t
                if na(g.t) or past or self.timeClose >= g.t:
                    if na(g.t) or g.d * ((pc1 if past else close) - g.l) > 0:
                        self.lgC[k] = g
                    self.lgN[k] = LG()
            cc = self.lgC[k]
            if cc.d != 0:
                cc.x = max(cc.x, high) if cc.d == 1 else min(cc.x, low)
        # f_obScan
        for i in range(len(self.obA) - 1, -1, -1):
            o = self.obA[i]
            tch = low <= o.ent if o.d == 1 else high >= o.ent
            gone = tch or (c.obExp > 0 and bi - o.b1 > c.obExp)
            if gone:
                del self.obA[i]
        while len(self.obA) > 150:
            del self.obA[0]
        # f_obNew
        if obUp or obDn:
            d = 1 if obUp else -1
            t1, lo1, c3 = h2, l2, (low if obUp else high)
            near = t1 if d == 1 else lo1; far = lo1 if d == 1 else t1
            ent = round_to_mintick(near if c.obEnt == 'OB near edge' else c3 if c.obEnt == 'FVG near edge' else (near + c3) / 2.0, c.mintick)
            sb = far if c.obStp == 'OB far edge' else near
            sl = round_to_mintick(sb - d * self.dist(c.obBuf, sb), c.mintick)
            if d * (ent - sl) > 0:
                self.obA.append(OB(self.uid, d, bi - 2, t1, lo1, ent, sl)); self.uid += 1
        # f_obPick
        if c.msOld:
            for k in range(3):
                g = self.lgC[k]
                if g.d != 0 and g.o == -1:
                    bb = None
                    for o in self.obA:
                        if self.obIn(o, k) and (bb is None or o.b1 < bb):
                            bb = o.b1; g.o = o.uid
        # f_obOrders, one free slot, flat: the candidate nearest to the close (the first one in the list on a tie)
        best = None; bd = None
        for o in self.obA:
            if self.obSup(o) and (bd is None or abs(close - o.ent) < bd):
                bd = abs(close - o.ent); best = o
        return best


def m5_bars(npz, t0, t1):
    import numpy as np
    d = dict(np.load(npz))
    m = (d['srv'] >= t0) & (d['srv'] < t1)
    srv, O, H, L, C = d['srv'][m], d['O'][m], d['H'][m], d['L'][m], d['C'][m]
    out = []
    cur = None
    for i in range(len(srv)):
        k = int(srv[i]) // 300 * 300
        if cur is None or cur[0] != k:
            if cur is not None: out.append(tuple(cur))
            cur = [k, float(O[i]), float(H[i]), float(L[i]), float(C[i])]
        else:
            cur[2] = max(cur[2], float(H[i])); cur[3] = min(cur[3], float(L[i])); cur[4] = float(C[i])
    if cur is not None: out.append(tuple(cur))
    return out


if __name__ == '__main__':
    npz, t0, t1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    kw = dict(a.split('=', 1) for a in sys.argv[4:])
    tw = SmcTwin(Cfg(**kw))
    for (t, o, h, l, c) in m5_bars(npz, t0, t1):
        b = tw.step(t, o, h, l, c)
        lg = ' '.join('%d:%d' % (tw.lgC[k].d, tw.lgN[k].d) for k in range(3))
        if b is None: print('SM %d 0 0 0 -1 %d %s' % (t, len(tw.obA), lg))
        else: print('SM %d %d %.2f %.2f %d %d %s' % (t, b.d, b.ent, b.sl, b.uid, len(tw.obA), lg))
