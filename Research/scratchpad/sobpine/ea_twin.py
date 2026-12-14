#!/usr/bin/env python3
"""Python twin of the Strong OB + FVG engine of StrongObFvgGridEA.mq5 / Strong_OB_FVG_Grid_Strategy.pine (SobBar: zones from the last
three CLOSED zone-timeframe candles, life, tap, close beyond, displacement FVG, EMA filters, live-zone cap). It reads the broker
simulator's M1 file, builds the chart and zone-timeframe candles like the simulator (server time buckets) and lists every setup
(time, zone timeframe, direction, zone top, entry, passed). With a simulator log it compares the EA's SIMSETUP lines with it.
Run: python3 -I ea_twin.py M1.csv CHART_MIN ZIS FLT [MAXLIVE] [LOG]   (ZIS: one index or a comma list (one trade at a time) of 0 1m,
1 3m, 2 5m, 3 15m, 4 30m, 5 1h, 6 2h, 7 4h, 8 chart; FLT 0 researched, 1 custom, 2 off). With a log of the one-at-a-time mode it also
checks that every SIMARM line is that bar's newest passing setup."""
import sys

SEC = (60, 180, 300, 900, 1800, 3600, 7200, 14400)   # 0 1m, 1 3m, 2 5m, 3 15m, 4 30m, 5 1h, 6 2h, 7 4h; 8 = the chart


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


def run(path, cmin, zis, flt, maxLive=10, maxAge=120, body=60.0, disp=1.0, atrLen=14, winOb=2.0, lens=(20, 50, 100, 200),
        cust=(True, False, True, False, 0.0), along=True, ashort=True, sig=None):
    """zis: one zone timeframe index or a list (one trade at a time: one combined zone list, lowest timeframe's new zone first).
    Returns every setup (t, zi, d, top, entry, passed) in the EA's order (per bar, newest zone first); sig (a dict) gets each bar's
    signal: t -> (zi, d, entry) of the newest zone's passing setup."""
    import bisect
    if isinstance(zis, int): zis = [zis]
    zis = sorted(zis)
    cs = cmin * 60
    T, O, H, L, C = load(path, cs)
    tfs = []
    for zi in zis:
        zs = SEC[zi] if zi < 8 else cs
        HT, HO, HH, HL, HC = load(path, zs) if zs != cs else (T, O, H, L, C)
        rk = 2 if zs == 3600 else 3 if zs == 14400 else 0
        fres, fcus = flt == 0, flt == 1
        tfs.append(dict(zi=zi, zs=zs, HT=HT, HO=HO, HH=HH, HL=HL, HC=HC, win=max(1, int(_round(winOb * zs / cs))),
                        foe=rk == 2 if fres else (fcus and cust[0]), fst=rk != 2 if fres else (fcus and cust[1]),
                        fen=rk != 2 if fres else (fcus and cust[2]), fc3=rk == 2 if fres else (fcus and cust[3]),
                        fdm=(0.0 if rk == 3 else 1.6) if fres else (cust[4] if fcus else 0.0),
                        HE=[ema_seq(HC, n) for n in lens], lastC3=None, kc3=-1))
    CE = ema_seq(C, lens[3])
    zones, out = [], []
    atrV, atrN, atrSum = 0.0, 0, 0.0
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
        for j, f in enumerate(tfs):          # new zones, lowest timeframe first
            HT, HO, HH, HL, HC = f['HT'], f['HO'], f['HH'], f['HL'], f['HC']
            N = bisect.bisect_right(HT, t) - 1
            f['kc3'] = (N - 1) if N >= 1 else -1
            if N - 3 >= 0 and HT[N - 1] != f['lastC3']:
                f['lastC3'] = HT[N - 1]
                a, b, k = N - 3, N - 2, N - 1
                bu = HC[a] < HO[a] and HL[b] >= HL[a] and HH[k] > HH[b]
                be = HC[a] > HO[a] and HH[b] <= HH[a] and HL[k] < HL[b]
                if bu or be:
                    d = 1 if bu else -1
                    zones.append(dict(j=j, d=d, top=HH[a], bot=HL[a], tEnd=HT[k] + (maxAge + 1) * f['zs'], tap=-1, we=0,
                                      c3w=(HC[k] > HO[k]) if d == 1 else (HC[k] < HO[k])))
                    mine = [z for z in zones if z['j'] == j]
                    if len(mine) > maxLive: zones.remove(mine[0])
        if not zones: continue
        rB = H[i - 1] - L[i - 1]
        dOk = haveP and rB > 0 and abs(C[i - 1] - O[i - 1]) >= body / 100.0 * rB and rB >= disp * atrP
        up = dOk and l > H[i - 2] and C[i - 1] > O[i - 1]
        dn = dOk and h < L[i - 2] and C[i - 1] < O[i - 1]
        lo12, hi12 = min(L[i - 2], L[i - 1]), max(H[i - 2], H[i - 1])
        ce = CE[i]
        for z in reversed(list(zones)):
            rm = False; d = z['d']; f = tfs[z['j']]
            if z['tap'] < 0:
                if t >= z['tEnd']: rm = True
                elif (l <= z['top']) if d == 1 else (h >= z['bot']):
                    z['tap'] = bi; z['we'] = bi + f['win']
            if not rm and z['tap'] >= 0:
                if (c < z['bot']) if d == 1 else (c > z['top']): rm = True
                else:
                    if d == 1:
                        s = bi - 1 >= z['tap'] and up and lo12 <= z['top'] and min(lo12, l) > z['bot']
                    else:
                        s = bi - 1 >= z['tap'] and dn and hi12 >= z['bot'] and max(hi12, h) < z['top']
                    if s:
                        kc3 = f['kc3']
                        ev = [f['HE'][q][kc3] for q in range(4)] if kc3 >= 0 else [None] * 4
                        es = ev[3]
                        stk = 0
                        if None not in ev:
                            stk = 1 if ev[0] > ev[1] > ev[2] > ev[3] else -1 if ev[0] < ev[1] < ev[2] < ev[3] else 0
                        ps = (along if d == 1 else ashort) and (not f['foe'] or (es is not None and d * (c - es) > 0)) and (not f['fst'] or stk == d) and \
                             (not f['fen'] or (ce is not None and d * (c - ce) > 0)) and (not f['fc3'] or z['c3w']) and (f['fdm'] <= 0 or rB < f['fdm'] * atrP)
                        ent = round(l if d == 1 else h, 2)
                        out.append((t, f['zi'], d, round(z['top'], 2), ent, 1 if ps else 0))
                        if ps and sig is not None and t not in sig: sig[t] = (f['zi'], d, ent)
                        rm = True
                    elif bi >= z['we']: rm = True
            if rm: zones.remove(z)
    return out


def _round(x):            # MathRound / math.round: half away from zero
    import math
    return math.floor(x + 0.5) if x >= 0 else -math.floor(-x + 0.5)


if __name__ == '__main__':
    path, cmin, flt = sys.argv[1], int(sys.argv[2]), int(sys.argv[4])
    zis = [int(x) for x in sys.argv[3].split(',')]
    ml = int(sys.argv[5]) if len(sys.argv) > 5 else 10
    sg = {}
    tw = run(path, cmin, zis, flt, ml, sig=sg)
    print('twin setups', len(tw), 'passed', sum(r[5] for r in tw), 'per tf', {z: sum(1 for r in tw if r[1] == z) for z in zis})
    if len(sys.argv) > 6:
        ea, arms = [], []
        for ln in open(sys.argv[6]):
            if 'SIMSETUP' in ln:
                p = ln.split('SIMSETUP ')[1].split()
                if int(p[1]) in zis:
                    ea.append((int(p[0]), int(p[1]), int(p[2]), round(float(p[3]), 2), round(float(p[4]), 2), int(p[5])))
            elif 'SIMARM' in ln:
                p = ln.split('SIMARM ')[1].split()
                arms.append((int(p[0]), int(p[2]), 1 if int(p[3]) > 0 else -1, round(float(p[4]), 2), int(p[5])))
        A, B = set(tw), set(ea)
        print('EA setups', len(ea), 'passed', sum(r[5] for r in ea), '| same', len(A & B), '| twin only', len(A - B), '| EA only', len(B - A),
              '| same order', [r for r in tw if r in B] == [r for r in ea if r in A])
        for r in sorted(A - B)[:5]: print('  twin only', r)
        for r in sorted(B - A)[:5]: print('  EA only  ', r)
        if len(zis) > 1 and arms:
            cmin_s = cmin * 60
            win = {z: max(1, int(_round(2.0 * (SEC[z] if z < 8 else cmin_s) / cmin_s))) for z in zis}
            bad = [a for a in arms if sg.get(a[0]) != (a[1], a[2], a[3]) or a[4] != win[a[1]]]
            print('SIMARM', len(arms), '| the bar\'s newest passing setup with its window:', len(arms) - len(bad), '| other', len(bad),
                  '| by tf', {z: sum(1 for a in arms if a[1] == z) for z in zis}, '| bars with a signal', len(sg))
            for a in bad[:5]: print('  bad arm', a, sg.get(a[0]))
