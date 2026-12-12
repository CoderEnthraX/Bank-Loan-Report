"""Run smc_block.pine in pine_mini on M5 bars and compare its signal with smc_twin.py bar by bar.
usage: python3 run_mini.py NPZ T0 T1 [maxbars] [key=value inputs by Pine title ...]"""
import sys, time as _t
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pine_mini import Interp
from smc_twin import SmcTwin, Cfg, m5_bars

npz, t0, t1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
maxb = int(sys.argv[4]) if len(sys.argv) > 4 else 10**9
over = dict(a.rsplit('=', 1) for a in sys.argv[5:])
block = open(os.path.join(HERE, 'smc_block.pine')).read()
src = '//@version=6\nindicator("smc test", overlay = true)\n' + block + '\nplot(smSig)\n'
# map Pine input titles -> twin cfg keys for the overrides used in tests
T2C = {'OB Candle Must Be A Swing': 'obSwing', 'Equal Lows / Highs Still Count': 'obEq', 'Minimum FVG Size (0 = off)': 'obMinF',
       'An Untouched OB Expires After N Candles (0 = never)': 'obExp', 'Follow Main BOS / CHOCH': 'msMain', 'Follow Internal iBOS / iCHOCH': 'msInt',
       'Follow Inner nBOS / nCHOCH': 'msInn', 'Trade Every OB WITHOUT Market Structure': 'msNone',
       'Also OBs Formed After The BOS / CHOCH Candle (same leg)': 'msAft', 'Only OBs At Or Beyond This Retracement Of The Leg (%)': 'msDisc',
       'Only The Oldest OB Of The Leg': 'msOld', 'Only STRONG BOS / CHOCH (inducement taken first)': 'msStr',
       'Ignore A BOS / CHOCH That Is Only A Sweep On The Higher Timeframe': 'msSwp', '  - Higher Timeframe': 'msSwTf',
       'OB Entry (limit order)': 'obEnt', 'OB Stop': 'obStp', 'Unit Of The Stop Buffer And The Minimum FVG Size': 'obUnit',
       'Stop Buffer Beyond The Edge': 'obBuf', 'Alternate Rule: A BOS Is Valid Only After The IDM': 'altMode',
       'Internal Pivot Strength (candles before the swing)': 'inPivK', 'Pullback Rule 1: Bodies Bigger Than Their Longest Wick': 'pbBodyOn',
       'Pullback Rule 2: Close Beyond The Previous BODY (adds rule 1)': 'pbBodyRef', 'Pullback Rule 3: Two Candles Once The Opposite Level Is Taken': 'pbSwp2'}
def conv(v):
    if v in ('true', 'false'): return v == 'true'
    try: return int(v)
    except ValueError:
        try: return float(v)
        except ValueError: return v
pin = {k: conv(v) for k, v in over.items()}
cfgkw = {T2C[k]: v for k, v in pin.items()}
it = Interp(src, inputs=pin)
tw = SmcTwin(Cfg(**cfgkw))
bars = m5_bars(npz, t0, t1)[:maxb]
mism = 0; nsel = 0; t_start = _t.time()
for n, (t, o, h, l, c) in enumerate(bars):
    it.bar(t * 1000, o, h, l, c)
    b = tw.step(t, o, h, l, c)
    ps = it.g['smSig']; pe = it.g['smEnt']; pst = it.g['smStp']
    ts = 0 if b is None else b.d
    ok = ps == ts and (ts == 0 or (abs(pe - b.ent) < 1e-6 and abs(pst - b.sl) < 1e-6))
    nsel += ts != 0
    if not ok:
        mism += 1
        if mism <= 10:
            print('MISMATCH bar %d t %d pine %s %s %s twin %s %s %s' % (n, t, ps, pe, pst, ts, None if b is None else b.ent, None if b is None else b.sl))
    # deeper state check every bar: trend, main levels, OB list, legs
    sm = it.g['sm']._f
    if sm['trendDir'] != tw.trendDir or len(sm['obA']) != len(tw.obA) or sm['uid'] != tw.uid:
        mism += 1
        if mism <= 10: print('STATE bar %d trend %s/%s nOB %d/%d uid %d/%d' % (n, sm['trendDir'], tw.trendDir, len(sm['obA']), len(tw.obA), sm['uid'], tw.uid))
    for k in range(3):
        a = sm['lgC'][k]._f; g = tw.lgC[k]
        if (a['d'], a['s'], a['k']) != (g.d, g.s, g.k):
            mism += 1
            if mism <= 10: print('LEG bar %d k %d pine %s twin %s' % (n, k, (a['d'], a['s'], a['k']), (g.d, g.s, g.k)))
    iv = sm['iL']._f; nv = sm['nL']._f
    if iv['tr'] != tw.iTrend or nv['tr'] != tw.nTrend or (iv['cP'] if iv['cP'] is not None else 'na') != (tw.iCeilP if tw.iCeilP == tw.iCeilP else 'na'):
        mism += 1
        if mism <= 10: print('LV bar %d iTr %s/%s nTr %s/%s iCeil %s/%s' % (n, iv['tr'], tw.iTrend, nv['tr'], tw.nTrend, iv['cP'], tw.iCeilP))
print('bars %d  selections %d  mismatches %d  (%.1f s, %d interpreter steps)' % (len(bars), nsel, mism, _t.time() - t_start, it.steps))
