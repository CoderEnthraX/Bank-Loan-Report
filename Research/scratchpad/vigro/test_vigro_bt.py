"""hand-made M1 bars with known answers for vigro_bt.run()   usage: python3 -I test_vigro_bt.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import vigro_bt as V

SPR = 0.2


def mk(day, bars, start_h=8):
    t0 = V.ts(day) + start_h * 3600
    n = len(bars)
    a = np.array(bars, float)
    return dict(srv=t0 + 60 * np.arange(n, dtype=np.int64), O=a[:, 0], H=a[:, 1], L=a[:, 2], C=a[:, 3], SP=np.full(n, SPR)), t0


def sig_for(tf, sec, d, marks):
    """S entry for one timeframe: marks = {bar start time: signal}; every other bar has no signal"""
    ids = np.unique(d['srv'] // sec)
    return dict(idx={int(v): k for k, v in enumerate(ids)}, sig=np.array([marks.get(int(v) * sec, 0) for v in ids]))


def cfg_for(day, tfs, **kw):
    c = dict(V.DEF)
    c.update(t0=day, t1=day, tf_on={tf: tf in tfs for tf in ('M15', 'M30', 'H1', 'H4')})
    c.update(kw)
    return c


def flat(n, px=2000.0):
    return [(px, px, px, px)] * n


fails = 0


def check(name, got, want, tol=1e-6):
    global fails
    ok = abs(got - want) <= tol if isinstance(want, float) else got == want
    fails += 0 if ok else 1
    print('%-4s %-58s got %-14s want %s' % ('ok' if ok else 'FAIL', name, got, want))


# 1) buy stop 200 pips (= $20) above the ask, filled on the way up, trailing stop exit
day = '2026-01-05'
bars = flat(60)
bars += [(2000 + j, 2001 + j, 2000 + j, 2001 + j) for j in range(23)]     # 09:00 .. 09:22, up $1 a minute
bars += [(2023, 2023.5, 2021, 2021.5)] + flat(60, 2021.5)                 # 09:23 down bar: O-H-L-C path
d, t0 = mk(day, bars)
S = {'H1': sig_for('H1', 3600, d, {t0: 1})}
r = V.run(cfg_for(day, ['H1']), d, S)
tr = r['trades']
check('1 one trade', len(tr), 1)
if tr:
    x = tr[0]
    check('1 entry at the stop level 2000+0.2+20', x['entry'], 2020.2)
    check('1 opened 09:19', x['opened'][-5:], '09:19')
    check('1 initial stop 500 pips below', x['sl0'], 1970.2)
    check('1 exit at trailing stop 2023.5-1', x['exit'], 2022.5)
    check('1 reason', x['reason'], 'Trailing stop')
    check('1 profit $2.30 (0.01 lot = 1 oz)', x['profit'], 2.3)
    check('1 pips 23', x['pips'], 23.0)

# 2) sell stop $20 below the bid, filled at the open of a gap bar, then the 500-pip stop loss
day = '2026-01-06'
bars = flat(60) + [(2000, 2000, 1999, 1999), (1975, 1976, 1975, 1976)]
bars += [(1976 + 2 * j, 1978 + 2 * j, 1976 + 2 * j, 1978 + 2 * j) for j in range(30)]
d, t0 = mk(day, bars)
S = {'H1': sig_for('H1', 3600, d, {t0: -1})}
r = V.run(cfg_for(day, ['H1']), d, S)
tr = r['trades']
check('2 one trade', len(tr), 1)
if tr:
    x = tr[0]
    check('2 gap fill at the open bid 1975', x['entry'], 1975.0)
    check('2 stop loss at ask 2025', x['exit'], 2025.0)
    check('2 reason', x['reason'], 'Stop loss')
    check('2 profit -$50', x['profit'], -50.0)

# 3) an order placed at 21:00 that has not filled by 22:00 is cancelled (session 08-22)
day = '2026-01-07'
d, t0 = mk(day, flat(180), start_h=20)
S = {'H1': sig_for('H1', 3600, d, {t0: 1, t0 + 3600: 1})}      # the signal still holds at 22:00: the session cancels it
r = V.run(cfg_for(day, ['H1']), d, S)
check('3 placed', r['placed'], 1)
check('3 cancelled', r['cancelled'], 1)
check('3 no trade', len(r['trades']), 0)

# 4) expiry 'signal': the order goes when the next candle closes without the signal
day = '2026-01-08'
d, t0 = mk(day, flat(150))
S = {'H1': sig_for('H1', 3600, d, {t0: 1})}
r = V.run(cfg_for(day, ['H1']), d, S)
check('4 placed', r['placed'], 1)
check('4 cancelled', r['cancelled'], 1)

# 5) expiry 'bar' + 3 candles between orders: signal on every H1 candle 08..20 -> orders at 09, 12, 15, 18, 21
day = '2026-01-09'
d, t0 = mk(day, flat(16 * 60))
S = {'H1': sig_for('H1', 3600, d, {t0 + 3600 * h: 1 for h in range(13)})}
r = V.run(cfg_for(day, ['H1'], expiry='bar'), d, S)
check('5 placed', r['placed'], 5)
check('5 cancelled', r['cancelled'], 5)

# 6) 60-minute pause is shared by all timeframes: M15 and H1 both signal at 09:00 -> M15 at 09:00, H1 only at 10:00
day = '2026-01-12'
d, t0 = mk(day, flat(150))
S = {'M15': sig_for('M15', 900, d, {t0 + 900 * q: 1 for q in range(3, 10)}), 'H1': sig_for('H1', 3600, d, {t0: 1, t0 + 3600: 1})}
r = V.run(cfg_for(day, ['M15', 'H1']), d, S)
check('6 orders: M15 at 09:00, H1 only at 10:00', [(o[0][-5:], o[1]) for o in r['orders']], [('09:00', 'M15'), ('10:00', 'H1')])

# 7) market entry: buy at the ask of the next open, trailing exit
day = '2026-01-13'
bars = flat(60) + [(2000, 2003, 2000, 2003), (2003, 2003, 2001, 2001)] + flat(30, 2001)
d, t0 = mk(day, bars)
S = {'H1': sig_for('H1', 3600, d, {t0: 1})}
r = V.run(cfg_for(day, ['H1'], entry='market'), d, S)
tr = r['trades']
check('7 one trade', len(tr), 1)
if tr:
    check('7 entry at ask 2000.2', tr[0]['entry'], 2000.2)
    check('7 exit at 2003-1', tr[0]['exit'], 2002.0)
    check('7 profit $1.80', tr[0]['profit'], 1.8)

# 8) lots: base 0.01 x weights 0.5 / 0.75 / 1 / 1.5
c = dict(V.DEF)
check('8 floor lots', [V.lots_for(tf, c) for tf in ('M15', 'M30', 'H1', 'H4')], [0.01, 0.01, 0.01, 0.01])
c['lot_round'] = 'round'
check('8 rounded lots', [V.lots_for(tf, c) for tf in ('M15', 'M30', 'H1', 'H4')], [0.01, 0.01, 0.01, 0.02])

# 9) pip = $0.01: the same bars as test 1 give an entry $2 above, trailing $0.10
day = '2026-01-14'
bars = flat(60) + [(2000, 2002.5, 2000, 2002.5), (2002.5, 2002.5, 2002.0, 2002.1)] + flat(30, 2002.1)
d, t0 = mk(day, bars)
S = {'H1': sig_for('H1', 3600, d, {t0: 1})}
r = V.run(cfg_for(day, ['H1'], pip=0.01), d, S)
tr = r['trades']
check('9 one trade', len(tr), 1)
if tr:
    check('9 entry 2000+0.2+2', tr[0]['entry'], 2002.2)
    check('9 exit 2002.5-0.1', tr[0]['exit'], 2002.4)

print('\n%s: %d failed' % ('PASS' if fails == 0 else 'FAIL', fails))
sys.exit(1 if fails else 0)
