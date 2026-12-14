#!/usr/bin/env python3
"""Python twin of the Strong OB + FVG engine of StrongObFvgGridEA.mq5 / Strong_OB_FVG_Grid_Strategy.pine (SobBar: zones from the last
three CLOSED zone-timeframe candles, life, tap, close beyond, displacement FVG, EMA filters, live-zone cap). It reads the broker
simulator's M1 file, builds the chart and zone-timeframe candles like the simulator (server time buckets) and lists every setup
(time, zone timeframe, direction, zone top, entry, passed). With a simulator log it compares the EA's SIMSETUP lines with it.
Run: python3 -I ea_twin.py M1.csv CHART_MIN ZI FLT [MAXLIVE] [LOG]   (ZI 0 5m, 1 15m, 2 1h, 3 4h, 4 chart; FLT 0 researched, 1 custom, 2 off)"""
import sys

SEC = (300, 900, 3600, 14400)


def load(path, sec):
    T, O, H, L, C = [], [], [], [], []
    for ln in open(path):
        p = ln.split(',')
        t = int(p[0]); o, h, l, c = float(p[2]), float(p[3]), float(p[4]), float(p[5])
        bt = t - t % sec
        if T and T[-1] == bt:
            H[-1] = max(H[-1], h); L[-1] = min(L[-1], l); C[-1] = c
        else:
            T.append(bt); O.append(o); H.append(h); L.append(l); C.append(c)
    return T, O, H, L, C


def ema_seq(x, n):
    out, s, e = [None] * len(x), 0.0, 0.0
    for i, v in enumerate(x):
        if i < n:
            s += v
            if i + 1 == n: e = s / n
        else:
            e += 2.0 / (n + 1) * (v - e)
        out[i] = e if i + 1 >= n else None
    return out


def run(path, cmin, zi, flt, maxLive=10, maxAge=120, body=60.0, disp=1.0, atrLen=14, winOb=2.0, lens=(20, 50, 100, 200),
        cust=(True, False, True, False, 0.0), along=True, ashort=True):
    cs = cmin * 60
    T, O, H, L, C = load(path, cs)
    zs = SEC[zi] if zi < 4 else cs
    HT, HO, HH, HL, HC = load(path, zs) if zs != cs else (T, O, H, L, C)
    win = max(1, int(_round(winOb * zs / cs)))
    rk = zi if zi < 4 else (1 if cs == 900 else 2 if cs == 3600 else 3 if cs == 14400 else 0)
    fres, fcus = flt == 0, flt == 1
    foe = rk == 2 if fres else (fcus and cust[0]); fst = rk != 2 if fres else (fcus and cust[1])
    fen = rk != 2 if fres else (fcus and cust[2]); fc3 = rk == 2 if fres else (fcus and cust[3])
    fdm = (0.0 if rk == 3 else 1.6) if fres else (cust[4] if fcus else 0.0)
    HE = [ema_seq(HC, n) for n in lens]
    CE = ema_seq(C, lens[3])
    import bisect
    zones, out = [], []
    atrV, atrN, atrSum = 0.0, 0, 0.0
    lastC3 = None
    i0 = 5
    for i in range(i0, len(T) - 1):
        bi = i - i0
        t, h, l, c = T[i], H[i], L[i], C[i]
        atrP, haveP = atrV, atrN >= atrLen
        pc = C[i - 1]
        tr = h - l if bi == 0 else max(h - l, abs(h - pc), abs(l - pc))
        if atrN < atrLen:
            atrSum += tr; atrN += 1; atrV = atrSum / atrLen if atrN == atrLen else 0.0
        else:
            atrV = (atrV * (atrLen - 1) + tr) / atrLen
        # new zone
        N = bisect.bisect_right(HT, t) - 1
        if N - 3 >= 0 and HT[N - 1] != lastC3:
            lastC3 = HT[N - 1]
            a, b, k = N - 3, N - 2, N - 1
            bu = HC[a] < HO[a] and HL[b] >= HL[a] and HH[k] > HH[b]
            be = HC[a] > HO[a] and HH[b] <= HH[a] and HL[k] < HL[b]
            if bu or be:
                d = 1 if bu else -1
                zones.append(dict(d=d, top=HH[a], bot=HL[a], tEnd=HT[k] + (maxAge + 1) * zs, tap=-1, we=0,
                                  c3w=(HC[k] > HO[k]) if d == 1 else (HC[k] < HO[k]), k=k))
                if len(zones) > maxLive: zones.pop(0)
        kc3 = (N - 1) if N >= 1 else -1      # the zone timeframe's last closed candle (its EMAs)
        if not zones: continue
        rB = H[i - 1] - L[i - 1]
        dOk = haveP and rB > 0 and abs(C[i - 1] - O[i - 1]) >= body / 100.0 * rB and rB >= disp * atrP
        up = dOk and l > H[i - 2] and C[i - 1] > O[i - 1]
        dn = dOk and h < L[i - 2] and C[i - 1] < O[i - 1]
        lo12, hi12 = min(L[i - 2], L[i - 1]), max(H[i - 2], H[i - 1])
        es = HE[3][kc3] if kc3 >= 0 and lastC3 is not None else None
        stk = 0
        ev = [HE[q][kc3] for q in range(4)] if kc3 >= 0 else [None] * 4
        if None not in ev:
            stk = 1 if ev[0] > ev[1] > ev[2] > ev[3] else -1 if ev[0] < ev[1] < ev[2] < ev[3] else 0
        ce = CE[i]
        got = False
        for z in reversed(list(zones)):
            rm = False; d = z['d']
            if z['tap'] < 0:
                if t >= z['tEnd']: rm = True
                elif (l <= z['top']) if d == 1 else (h >= z['bot']):
                    z['tap'] = bi; z['we'] = bi + win
            if not rm and z['tap'] >= 0:
                if (c < z['bot']) if d == 1 else (c > z['top']): rm = True
                else:
                    if d == 1:
                        s = bi - 1 >= z['tap'] and up and lo12 <= z['top'] and min(lo12, l) > z['bot']
                    else:
                        s = bi - 1 >= z['tap'] and dn and hi12 >= z['bot'] and max(hi12, h) < z['top']
                    if s:
                        ps = (along if d == 1 else ashort) and (not foe or (es is not None and d * (c - es) > 0)) and (not fst or stk == d) and \
                             (not fen or (ce is not None and d * (c - ce) > 0)) and (not fc3 or z['c3w']) and (fdm <= 0 or rB < fdm * atrP)
                        out.append((t, zi, d, round(z['top'], 2), round(l if d == 1 else h, 2), 1 if ps else 0))
                        rm = True
                    elif bi >= z['we']: rm = True
            if rm: zones.remove(z)
    return out


def _round(x):            # MathRound / math.round: half away from zero
    import math
    return math.floor(x + 0.5) if x >= 0 else -math.floor(-x + 0.5)


if __name__ == '__main__':
    path, cmin, zi, flt = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    ml = int(sys.argv[5]) if len(sys.argv) > 5 else 10
    tw = run(path, cmin, zi, flt, ml)
    print('twin setups', len(tw), 'passed', sum(r[5] for r in tw))
    if len(sys.argv) > 6:
        ea = []
        for ln in open(sys.argv[6]):
            if 'SIMSETUP' in ln:
                p = ln.split('SIMSETUP ')[1].split()
                if int(p[1]) == zi:
                    ea.append((int(p[0]), int(p[1]), int(p[2]), round(float(p[3]), 2), round(float(p[4]), 2), int(p[5])))
        A, B = set(tw), set(ea)
        print('EA setups', len(ea), 'passed', sum(r[5] for r in ea), '| same', len(A & B), '| twin only', len(A - B), '| EA only', len(B - A))
        for r in sorted(A - B)[:5]: print('  twin only', r)
        for r in sorted(B - A)[:5]: print('  EA only  ', r)
