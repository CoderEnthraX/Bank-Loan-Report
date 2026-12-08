"""Python twin of the QT-SMT engine (default inputs) to sanity-check the logic on real gold M5 + a synthetic silver."""
import sys, math, random
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
NY = ZoneInfo("America/New_York")
src, start, tfm = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 5
bars = []
with open(src) as f:
    for ln in f:
        t, _, o, h, l, c, _ = ln.split(',')
        t = int(t)
        if t < start: continue
        b = t - t % (tfm * 60)
        if bars and bars[-1][0] == b:
            x = bars[-1]; x[2] = max(x[2], float(h)); x[3] = min(x[3], float(l)); x[4] = float(c)
        else:
            bars.append([b, float(o), float(h), float(l), float(c)])
random.seed(7)
# synthetic silver: gold path * 0.0125 plus its own random walk (so divergences exist)
sil = []; w = 0.0
for b in bars:
    w += random.gauss(0, 0.0009)
    k = 0.0125 * math.exp(w)
    sil.append([b[1] * k, b[2] * k * (1 + abs(random.gauss(0, 0.0003))), b[3] * k * (1 - abs(random.gauss(0, 0.0003))), b[4] * k])
TF = tfm * 60
def ids(lv, ts):
    l = datetime.fromtimestamp(ts + 21600, NY)
    y, mo, d, h, mi, sc = l.year, l.month, l.day, l.hour, l.minute, l.second
    dw = l.isoweekday() % 7 + 1
    dk = y * 10000 + mo * 100 + d; blk = h // 6; m6 = (h % 6) * 60 + mi
    if lv == 0: qi, ck = (mo - 1) // 3, y
    elif lv == 1: qi, ck = min(3, (d - 1) // 7), y * 100 + mo
    elif lv == 2:
        dn = math.floor(datetime(y, mo, d, tzinfo=timezone.utc).timestamp() / 86400); ck = (dn + 3) // 7
        qi = {2: 0, 3: 1, 4: 2, 5: 3}.get(dw, -1)
    elif lv == 3: qi, ck = blk, dk
    elif lv == 4: qi, ck = m6 // 90, dk * 10 + blk
    else: qi, ck = ((m6 % 90) * 60 + sc) // 1350, (dk * 10 + blk) * 10 + m6 // 90
    return qi, ck, ck * 10 + qi
QL = [7776000, 604800, 86400, 21600, 5400, 1350]
avail = [TF * (1 if i <= 2 else 2) <= QL[i] for i in range(6)]
class Lv: pass
lvs = []
for i in range(6):
    L = Lv(); L.idx = i; L.q = -1; L.ck = None; L.qk = None; L.cv = False; L.pv = False; L.tOpen = None; L.dir = 0; L.sid = 0
    L.sQk = None; L.sQ = -1; L.age = 0; L.ext = None; L.extB = None; L.cisd = None; L.psp = False; L.fresh = False; L.bearDn = L.bullDn = False
    L.cur = None; L.prev = None; L.lastBar = False; L.n = {'smt': 0, 'cancel': 0, 'broken': 0, 'expired': 0}
    lvs.append(L)
tLv, bLv = 4, 3
H = []  # history (o,c,h,l, so, sc)
def cisd(d, off):
    lvl = None
    if 0 <= off < len(H):
        k = off; started = False; lim = min(off + 30, len(H) - 1)
        while k <= lim:
            o, c = H[-1 - k][0], H[-1 - k][1]
            wm = c > o if d < 0 else c < o
            if wm: lvl = o; started = True
            elif started: break
            k += 1
        if lvl is None: lvl = H[-1 - off][3] if d < 0 else H[-1 - off][2]
    return lvl
def psp(off):
    if 0 <= off < len(H):
        o, c, _, _, so, sc = H[-1 - off]
        return (sc > so) != (c > o)
    return False
# ATR (RMA 14)
atr = None; pc = None
tr = dict(dir=0); stats = dict(sig=0, tr=0, win=0, net=0.0, gw=0.0, gl=0.0, sk={})
pend = dict(dir=0, sid=0, bar=0); lastTQk = None; dayKey = None; dayCnt = 0
EXP = 4; pc1, pc2 = 0.5, 0.25; pc3 = 0.25
def skip(r): stats['sk'][r] = stats['sk'].get(r, 0) + 1
for bi, (t, o, h, l, c) in enumerate(bars):
    so, sh, sl_, sc = sil[bi]
    trv = h - l if pc is None else max(h - l, abs(h - pc), abs(l - pc)); pc = c
    atr = trv if atr is None else (atr * 13 + trv) / 14
    H.append((o, c, h, l, so, sc))
    tc = t + TF
    for L in lvs:
        L.fresh = False
        qi, ck, qk = ids(L.idx, t); _, ck2, _ = ids(L.idx, tc); L.lastBar = ck2 != ck
        if L.qk is None or qk != L.qk:
            newCyc = L.ck is None or ck != L.ck
            if L.cv: L.pv = True; L.prev = dict(L.cur); L.pq = L.q
            L.cv = False; L.cur = dict(cHi=None, cLo=None, cHiB=None, cLoB=None, bHi=None, bLo=None); L.bearDn = L.bullDn = False
            if newCyc: L.tOpen = None
            if qi >= 0 and L.dir != 0:
                L.age += 1
                if L.age > EXP: L.dir = 0; L.n['expired'] += 1
            if qi == 1 and L.tOpen is None: L.tOpen = o
            L.q, L.ck, L.qk = qi, ck, qk
        if qi >= 0:
            L.cv = True; C = L.cur
            if C['cHi'] is None or h > C['cHi']: C['cHi'] = h; C['cHiB'] = bi
            if C['cLo'] is None or l < C['cLo']: C['cLo'] = l; C['cLoB'] = bi
            C['bHi'] = sh if C['bHi'] is None else max(C['bHi'], sh); C['bLo'] = sl_ if C['bLo'] is None else min(C['bLo'], sl_)
        if avail[L.idx] and qi >= 0 and L.pv and L.cv:
            C, P = L.cur, L.prev
            aSwH = C['cHi'] > P['cHi']; aSwL = C['cLo'] < P['cLo']
            bSwH = C['bHi'] > P['bHi']; bSwL = C['bLo'] < P['bLo']
            dR = (aSwH and not bSwH) or (bSwH and not aSwH); dU = (aSwL and not bSwL) or (bSwL and not aSwL)
            sR = (aSwH and not bSwH and c < P['cHi']) or (bSwH and not aSwH and sc < P['bHi'])
            sU = (aSwL and not bSwL and c > P['cLo']) or (bSwL and not aSwL and sc > P['bLo'])
            if L.dir != 0 and L.sQk == L.qk:
                still = dR if L.dir < 0 else dU
                if not still: L.dir = 0; L.n['cancel'] += 1
                else:
                    nx = C['cHi'] if L.dir < 0 else C['cLo']
                    if (L.dir < 0 and nx > L.ext) or (L.dir > 0 and nx < L.ext):
                        L.ext = nx; L.extB = C['cHiB'] if L.dir < 0 else C['cLoB']; L.cisd = cisd(L.dir, bi - L.extB); L.psp = psp(bi - L.extB)
            nd = -1 if (sR and not sU and not L.bearDn) else 1 if (sU and not sR and not L.bullDn) else 0
            if nd:
                L.sid += 1; L.dir = nd; L.sQk = L.qk; L.sQ = L.q; L.age = 0; L.fresh = True; L.n['smt'] += 1
                L.ext = C['cHi'] if nd < 0 else C['cLo']; L.extB = C['cHiB'] if nd < 0 else C['cLoB']
                L.cisd = cisd(nd, bi - L.extB); L.psp = psp(bi - L.extB)
                if nd < 0: L.bearDn = True
                else: L.bullDn = True
        if L.dir != 0 and not L.fresh and ((L.dir < 0 and c > L.ext) or (L.dir > 0 and c < L.ext)):
            L.dir = 0; L.n['broken'] += 1
    T = lvs[tLv]
    lt = datetime.fromtimestamp(t + 21600, NY); dk = lt.year * 10000 + lt.month * 100 + lt.day; dw = lt.isoweekday() % 7 + 1; dq = lt.hour // 6
    dayLast = ids(3, tc)[1] != dk
    if dayKey != dk: dayKey = dk; dayCnt = 0
    if tr['dir'] and bi > tr['bar']:
        d = tr['dir']; ex = None
        if (h >= tr['s'] if d < 0 else l <= tr['s']):
            rem = sum(p for p, g in zip((pc1, pc2, pc3), tr['lg']) if g)
            tr['R'] += rem * ((tr['e'] - tr['s']) if d < 0 else (tr['s'] - tr['e'])) / tr['rk']; tr['lg'] = [False] * 3
            ex = 'BE' if abs(tr['s'] - tr['e']) < 0.005 else 'SL'
        else:
            be = False
            for k, p in enumerate((pc1, pc2, pc3)):
                if tr['lg'][k] and p > 0 and (l <= tr['t'][k] if d < 0 else h >= tr['t'][k]):
                    tr['R'] += p * abs(tr['t'][k] - tr['e']) / tr['rk']; tr['lg'][k] = False; be = be or k == 0 or k > 0
            if not any(tr['lg']): ex = 'TP'
            else:
                if be and tr['s'] != tr['e']: tr['s'] = tr['e']
                if T.lastBar or T.ck != tr['ck']:
                    rem = sum(p for p, g in zip((pc1, pc2, pc3), tr['lg']) if g)
                    tr['R'] += rem * ((tr['e'] - c) if d < 0 else (c - tr['e'])) / tr['rk']; tr['lg'] = [False] * 3; ex = 'Time'
        if ex:
            stats['tr'] += 1; R = tr['R']; stats['win'] += R > 0; stats['net'] += R; stats['gw'] += max(R, 0); stats['gl'] += max(-R, 0)
            stats.setdefault('ex', {}); stats['ex'][ex] = stats['ex'].get(ex, 0) + 1
            tr['dir'] = 0
    if T.fresh and avail[tLv]:
        stats['sig'] += 1; pend = dict(dir=T.dir, sid=T.sid, bar=bi)
    ok = pend['dir'] != 0 and T.dir == pend['dir'] and T.sid == pend['sid'] and bi - pend['bar'] <= 12
    if pend['dir'] and not ok: pend['dir'] = 0; skip('SMT ended')
    trig = ok and ((c < T.cisd) if pend['dir'] < 0 else (c > T.cisd))
    if trig:
        d = pend['dir']; pend['dir'] = 0
        dayOk = dw in (2, 3, 4, 5); sesOk = dq in (1, 2, 3); qOk = T.sQ in (1, 2); endOk = not T.lastBar
        toOk = T.tOpen is not None and (T.ext > T.tOpen if d < 0 else T.ext < T.tOpen)
        B = lvs[bLv]
        if B.dir != 0: bOk = B.dir == d
        else: bOk = B.tOpen is not None and (c < B.tOpen if d > 0 else c > B.tOpen)
        e = c; stp = T.ext + 0.1 * atr if d < 0 else T.ext - 0.1 * atr; rk = stp - e if d < 0 else e - stp
        rkOk = rk > 0 and rk <= 4 * atr
        tg = []
        if rkOk:
            pr = lambda X: None if X.prev is None else (X.prev['cLo'] if d < 0 else X.prev['cHi'])
            cand = [T.tOpen, pr(T), B.tOpen, pr(B)]
            dist = sorted(x for x in ((e - cc) if d < 0 else (cc - e) for cc in cand if cc is not None) if x > 0.05 * rk)
            last = 0.0
            for dd in dist:
                if len(tg) < 3 and dd - last >= 0.25 * rk: tg.append(dd); last = dd
            for rr in (1, 2, 3):
                dd = rr * rk
                if len(tg) < 3 and (not tg or dd - tg[-1] >= 0.25 * rk): tg.append(dd)
            while len(tg) < 3: tg.append(tg[-1] + rk if tg else rk)
        rrOk = rkOk and tg[0] / rk >= 1.0
        capOk = dayCnt < 3 and lastTQk != T.sQk
        if tr['dir']: skip('in trade')
        elif not (dayOk and sesOk and qOk and endOk): skip('time')
        elif not toOk: skip('TO')
        elif not bOk: skip('bias')
        elif not rrOk: skip('risk')
        elif not capOk: skip('cap')
        else:
            tr = dict(dir=d, e=e, s=stp, rk=rk, t=[(e - x) if d < 0 else (e + x) for x in tg], lg=[True] * 3, R=0.0, bar=bi, ck=T.ck)
            lastTQk = T.sQk; dayCnt += 1
print('bars', len(bars), 'avail', avail)
for L in lvs: print(L.idx, L.n)
s = stats; print('signals', s['sig'], 'trades', s['tr'], 'win%', round(100 * s['win'] / max(1, s['tr']), 1), 'netR', round(s['net'], 2), 'PF', round(s['gw'] / max(1e-9, s['gl']), 2), 'exits', s.get('ex'), 'skips', s['sk'])
