"""vigro_bt.py: backtest of a RECONSTRUCTION of the "VIGRO-PRO EA V7" (7.77) from its input names (no source code), on gold M1 bars.

The rules are read from the input screenshots (see CHECKPOINT.md). What the inputs do not say is a switch here (pip size, entry type,
pending-order expiry, orders per timeframe), so the workbook can show how much the result depends on that reading.

Price path inside an M1 bar like MT5's "1 minute OHLC" mode: open -> low -> high -> close for an up bar, open -> high -> low -> close for a
down bar. Bars are bid prices; ask = bid + spread (the bar's spread, at least spread_floor). Times are broker server time (GMT+2/+3).
usage: python3 -I vigro_bt.py NPZ [key=value ...]     (prints the summary; run(cfg, data) is used by build_xlsx.py)"""
import os, sys, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bridge import bridge

DEF = dict(
    base_lot=0.01, lot_step=0.01, min_lot=0.01, contract=100.0,          # 0.01 lot of gold = 1 ounce: $1 per $1 move
    lot_round='floor',     # base lot x weight to the lot step: 'floor' (0.015 -> 0.01) or 'round' (0.015 -> 0.02)
    session=True, s_open=8, s_close=22,                                   # new trades only 08:00 - 22:00 server time
    tf_on={'M15': True, 'M30': True, 'H1': True, 'H4': True},
    tf_w={'M15': 0.5, 'M30': 0.75, 'H1': 1.0, 'H4': 1.5},               # lot = base lot x weight (rounded to the lot step)
    entry_pips=200, sl_pips=500, tp_pips=0,                              # "prove intent" distance, stop loss, take profit (0 = none)
    trail=True, trail_start=10, trail_gap=10,
    pause=True, pause_min=60, mature=3,                                  # minutes between fresh orders (>= 30), candles per timeframe
    trend=True, compass=True, ema_c=20, ema_f=20, ema_s=50, ema_g=200,
    momentum=True, rsi_n=14, rsi_hi=70.0, rsi_lo=30.0, macd_f=12, macd_s=26, macd_sig=9,
    macd_rule='signal',    # MACD may not oppose: 'signal' = main line vs signal line; 'zero' = main line vs 0
    # how the inputs are read (not stated by the EA)
    pip=0.10,              # 1 pip in price: 0.10 (10 points) or 0.01 (1 point)
    entry='stop',          # 'stop': buy stop / sell stop entry_pips beyond price; 'market': enter at the signal
    expiry='signal',       # pending stop order: 'signal' = kept while the timeframe's signal holds; 'bar' = one candle of its timeframe
    one_per_tf=True,       # True: one order or position per timeframe (up to 4); False: one at a time in total
    spread_floor=0.10, spread_mult=1.0, comm_per_lot=0.0,
    path='ohlc',           # price path inside a 1-minute bar: 'ohlc' = 4 points like MT5 '1 minute OHLC'; 'bridge' = random walk
    path_n=600, kappa=0.8, seed=1,  # bridge: steps a minute (~10 a second), noise (0.8 fits 2025 data at 600 steps: calib.py), seed
    t0='2026-01-01', t1='2026-12-31', warm='2025-06-01',
)
TFS = [('M15', 900), ('M30', 1800), ('H1', 3600), ('H4', 14400)]


def ts(s):
    return int(dt.datetime.strptime(s, '%Y-%m-%d').replace(tzinfo=dt.timezone.utc).timestamp())


def tstr(t):
    return dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime('%Y-%m-%d %H:%M')


def ema(x, n):
    a = 2.0 / (n + 1.0)
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1.0 - a) * out[i - 1]
    return out


def rsi(c, n):
    """Wilder's RSI (as MT5's iRSI): simple average of the first n changes, then smoothed."""
    d = np.diff(c, prepend=c[0])
    g, l = np.maximum(d, 0.0), np.maximum(-d, 0.0)
    out = np.full(len(c), 50.0)
    if len(c) <= n:
        return out
    ag, al = g[1:n + 1].mean(), l[1:n + 1].mean()
    for i in range(n + 1, len(c)):
        ag = (ag * (n - 1) + g[i]) / n
        al = (al * (n - 1) + l[i]) / n
        out[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out


def sma(x, n):
    cs = np.cumsum(np.r_[0.0, x])
    out = np.empty_like(x)
    for i in range(len(x)):
        j = max(0, i - n + 1)
        out[i] = (cs[i + 1] - cs[j]) / (i + 1 - j)
    return out


def load(npz, cfg):
    z = np.load(npz)
    srv = z['srv']
    m = (srv >= ts(cfg['warm'])) & (srv < ts(cfg['t1']) + 86400)
    return {k: z[k][m] for k in ('srv', 'O', 'H', 'L', 'C', 'SP')}


def signals(d, cfg):
    """per timeframe: bar ids, closes and the signal of each closed bar (+1 buy, -1 sell, 0 none)"""
    out = {}
    for tf, sec in TFS:
        ids = d['srv'] // sec
        u, first = np.unique(ids, return_index=True)
        last = np.r_[first[1:] - 1, len(ids) - 1]
        c = d['C'][last]
        ec, ef, es, eg = ema(c, cfg['ema_c']), ema(c, cfg['ema_f']), ema(c, cfg['ema_s']), ema(c, cfg['ema_g'])
        r = rsi(c, cfg['rsi_n'])
        main = ema(c, cfg['macd_f']) - ema(c, cfg['macd_s'])
        sig_line = sma(main, cfg['macd_sig'])                      # MT5's MACD signal line is a simple average of the main line
        up = np.ones(len(c), bool); dn = np.ones(len(c), bool)
        if cfg['trend']:
            up &= (ef > es) & (c > eg); dn &= (ef < es) & (c < eg)
            if cfg['compass']:
                up &= c > ec; dn &= c < ec
        if cfg['momentum']:
            ref = sig_line if cfg['macd_rule'] == 'signal' else 0.0
            up &= (r < cfg['rsi_hi']) & (main >= ref); dn &= (r > cfg['rsi_lo']) & (main <= ref)
        s = np.where(up, 1, np.where(dn, -1, 0))
        out[tf] = dict(ids=u, idx={int(v): k for k, v in enumerate(u)}, sig=s, c=c, ef=ef, es=es, eg=eg, ec=ec, rsi=r,
                       macd=main, macd_sig=sig_line)
    return out


def lots_for(tf, cfg):
    raw = cfg['base_lot'] * cfg['tf_w'][tf] / cfg['lot_step']
    lot = (np.floor(raw + 1e-9) if cfg['lot_round'] == 'floor' else np.floor(raw + 0.5 + 1e-9)) * cfg['lot_step']
    return float(round(max(cfg["min_lot"], lot), 2))


def run(cfg, d, S=None):
    pip = cfg['pip']
    if S is None:
        S = signals(d, cfg)
    srv, O, H, L, C, SP = d['srv'], d['O'], d['H'], d['L'], d['C'], d['SP']
    i0 = int(np.searchsorted(srv, ts(cfg['t0'])))
    i1 = int(np.searchsorted(srv, ts(cfg['t1']) + 86400))
    on = [(tf, sec) for tf, sec in TFS if cfg['tf_on'][tf]]
    prev = {tf: int(srv[i0 - 1] // sec) if i0 > 0 else None for tf, sec in on}
    pend, pos, trades, orders = {}, [], [], []
    last_t, last_k = -10 ** 12, {tf: -10 ** 9 for tf, _ in on}
    pause_s = max(30, cfg['pause_min']) * 60
    bal = 0.0; peak_eq = 0.0; max_dd = 0.0; dd_t = None
    n_place = n_cancel = 0
    rng = np.random.default_rng(cfg['seed'])
    n_bridge = 0

    def may_act(h, l, s):
        """can anything trigger or move inside this bar? (if not, the 4-point path gives the same result)"""
        for q in pend.values():
            if (q['dir'] == 1 and q['lvl'] - s <= h) or (q['dir'] == -1 and q['lvl'] >= l):
                return True
        for p in pos:
            if p['dir'] == 1 and (l <= p['sl'] or (cfg['trail'] and h > p['pk'])):
                return True
            if p['dir'] == -1 and (h + s >= p['sl'] or (cfg['trail'] and l + s < p['pk'])):
                return True
        return False

    def close(p, px, t, why):
        nonlocal bal
        pnl = (px - p['entry'] if p['dir'] == 1 else p['entry'] - px) * p['lots'] * cfg['contract'] - cfg['comm_per_lot'] * p['lots']
        bal += pnl
        trades.append(dict(tf=p['tf'], side='Buy' if p['dir'] == 1 else 'Sell', placed=tstr(p['placed']), opened=tstr(p['t']),
                           entry=round(float(p['entry']), 5), sl0=round(float(p['sl0']), 5), closed=tstr(t), exit=round(float(px), 5),
                           reason=why, lots=p['lots'], pips=round(float(px - p['entry'] if p['dir'] == 1 else p['entry'] - px) / pip, 1),
                           profit=round(float(pnl), 6), mae=round(float(p['mae']) / pip, 1), mfe=round(float(p['mfe']) / pip, 1),
                           minutes=int((t - p['t']) // 60)))
        pos[:] = [q for q in pos if q is not p]

    def reason(p):
        return 'Trailing stop' if p['trailed'] else 'Stop loss'

    def manage(p, x, y, s, t):
        """move position p along the bid path x -> y (inside one bar, spread s); True when it closed"""
        if p['dir'] == 1:
            p['mfe'] = max(p['mfe'], max(x, y) - p['entry']); p['mae'] = max(p['mae'], p['entry'] - min(x, y))
            if y > x:
                p['pk'] = max(p['pk'], y)
                if cfg['trail'] and p['pk'] - p['entry'] >= cfg['trail_start'] * pip - 1e-9:
                    nsl = p['pk'] - cfg['trail_gap'] * pip
                    if nsl > p['sl']:
                        p['sl'] = nsl; p['trailed'] = True
            elif y <= p['sl']:
                close(p, p['sl'], t, reason(p)); return True
        else:
            ax, ay = x + s, y + s
            p['mfe'] = max(p['mfe'], p['entry'] - min(ax, ay)); p['mae'] = max(p['mae'], max(ax, ay) - p['entry'])
            if ay < ax:
                p['pk'] = min(p['pk'], ay)
                if cfg['trail'] and p['entry'] - p['pk'] >= cfg['trail_start'] * pip - 1e-9:
                    nsl = p['pk'] + cfg['trail_gap'] * pip
                    if nsl < p['sl']:
                        p['sl'] = nsl; p['trailed'] = True
            elif ay >= p['sl']:
                close(p, p['sl'], t, reason(p)); return True
        return False

    def open_pos(tf, dr, px, bidpx, t, placed):
        sl = px - cfg['sl_pips'] * pip if dr == 1 else px + cfg['sl_pips'] * pip
        p = dict(tf=tf, dir=dr, entry=px, sl=sl, sl0=sl, pk=bidpx if dr == 1 else px, t=t, placed=placed, lots=lots_for(tf, cfg),
                 trailed=False, mfe=0.0, mae=0.0)
        pos.append(p)
        return p

    for i in range(i0, i1):
        t, o, h, l, c = int(srv[i]), O[i], H[i], L[i], C[i]
        s = max(SP[i], cfg['spread_floor']) * cfg['spread_mult']
        hour = (t // 3600) % 24
        in_s = (not cfg['session']) or (cfg['s_open'] <= hour < cfg['s_close'])
        new_mkt = []
        # 1) a timeframe bar closed: expiry of its pending order, then maybe a new order
        for tf, sec in on:
            cur = t // sec
            if cur == prev[tf]:
                continue
            k = S[tf]['idx'].get(prev[tf]) if prev[tf] is not None else None
            prev[tf] = cur
            if k is None:
                continue
            sg = int(S[tf]['sig'][k])
            pd_ = pend.get(tf)
            if pd_ and ((cfg['expiry'] == 'signal' and sg != pd_['dir']) or (cfg['expiry'] == 'bar' and k >= pd_['k'] + 1)):
                del pend[tf]; n_cancel += 1
            if sg == 0 or not in_s:
                continue
            busy = (tf in pend or any(p['tf'] == tf for p in pos)) if cfg['one_per_tf'] else (bool(pend) or bool(pos))
            if busy:
                continue
            if cfg['pause'] and (t - last_t < pause_s or k - last_k[tf] < cfg['mature']):
                continue
            last_t, last_k[tf] = t, k
            n_place += 1
            if cfg['entry'] == 'market':
                new_mkt.append(open_pos(tf, sg, o + s if sg == 1 else o, o, t, t))
                orders.append((tstr(t), tf, sg, round(o + s if sg == 1 else o, 2)))
            else:
                lvl = (o + s + cfg['entry_pips'] * pip) if sg == 1 else (o - cfg['entry_pips'] * pip)
                pend[tf] = dict(dir=sg, lvl=lvl, k=k, t=t)
                orders.append((tstr(t), tf, sg, round(lvl, 2)))
        # 2) outside the session no trade may open: pending orders are cancelled
        if not in_s and pend:
            n_cancel += len(pend); pend.clear()
        # 3) gap at the open against an open position
        for p in list(pos):
            if any(p is q for q in new_mkt):
                continue
            if p['dir'] == 1 and o <= p['sl']:
                close(p, o, t, reason(p))
            elif p['dir'] == -1 and o + s >= p['sl']:
                close(p, o + s, t, reason(p))
        # 4) the price path inside the bar
        if cfg['path'] == 'bridge' and (pend or pos) and may_act(h, l, s):
            pts = bridge(o, h, l, c, cfg['path_n'], cfg['kappa'], rng); n_bridge += 1
        else:
            pts = (o, l, h, c) if c >= o else (o, h, l, c)
        for g in range(len(pts) - 1):
            a, b = pts[g], pts[g + 1]
            fresh = []
            for tf in list(pend):
                q = pend[tf]
                if q['dir'] == 1:
                    trig = q['lvl'] - s
                    if g == 0 and a >= trig:
                        fresh.append((open_pos(tf, 1, a + s, a, t, q['t']), a)); del pend[tf]
                    elif b > a and a < trig <= b:
                        fresh.append((open_pos(tf, 1, q['lvl'], trig, t, q['t']), trig)); del pend[tf]
                else:
                    if g == 0 and a <= q['lvl']:
                        fresh.append((open_pos(tf, -1, a, a, t, q['t']), a)); del pend[tf]
                    elif b < a and b <= q['lvl'] < a:
                        fresh.append((open_pos(tf, -1, q['lvl'], q['lvl'], t, q['t']), q['lvl'])); del pend[tf]
            fp = {id(f[0]) for f in fresh}
            for p in list(pos):
                if id(p) in fp:
                    continue
                manage(p, a, b, s, t)
            for p, x in fresh:
                if any(p is q for q in pos):
                    manage(p, x, b, s, t)
        # 5) equity at the bar close
        fl = sum(((c - p['entry']) if p['dir'] == 1 else (p['entry'] - c - s)) * p['lots'] * cfg['contract'] for p in pos)
        eq = bal + fl
        if eq > peak_eq:
            peak_eq = eq
        elif peak_eq - eq > max_dd:
            max_dd = peak_eq - eq; dd_t = t
    tl = int(srv[i1 - 1]); cl = C[i1 - 1]; sl_ = max(SP[i1 - 1], cfg['spread_floor']) * cfg['spread_mult']
    for p in list(pos):
        close(p, cl if p['dir'] == 1 else cl + sl_, tl, 'End of test')
    n_cancel += len(pend)
    return dict(trades=trades, orders=orders, n_bridge=n_bridge, placed=n_place, cancelled=n_cancel, max_eq_dd=round(max_dd, 2),
                max_eq_dd_t=tstr(dd_t) if dd_t else '', first=tstr(srv[i0]), last=tstr(srv[i1 - 1]), signals=S)


def stats(tr):
    p = np.array([x['profit'] for x in tr]) if tr else np.zeros(0)
    w, ls = p[p > 0.005], p[p < -0.005]
    eq = np.cumsum(p); dd = float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max()) if len(p) else 0.0
    return dict(n=len(p), wins=len(w), losses=len(ls), be=len(p) - len(w) - len(ls), win_rate=len(w) / len(p) if len(p) else 0.0,
                net=float(p.sum()), gross_win=float(w.sum()), gross_loss=float(ls.sum()),
                pf=float(w.sum() / -ls.sum()) if len(ls) else float('inf'), avg_win=float(w.mean()) if len(w) else 0.0,
                avg_loss=float(ls.mean()) if len(ls) else 0.0, max_win=float(p.max()) if len(p) else 0.0,
                max_loss=float(p.min()) if len(p) else 0.0, closed_dd=dd,
                sl_hits=sum(1 for x in tr if x['reason'] == 'Stop loss'), trail_exits=sum(1 for x in tr if x['reason'] == 'Trailing stop'))


if __name__ == '__main__':
    cfg = dict(DEF)
    for a in sys.argv[2:]:
        k, v = a.split('=', 1)
        cfg[k] = type(DEF[k])(v) if not isinstance(DEF[k], bool) else v in ('1', 'true', 'True')
    d = load(sys.argv[1], cfg)
    r = run(cfg, d)
    st = stats(r['trades'])
    print('%s .. %s  placed %d  cancelled %d  trades %d  win %.1f%%  net $%.2f  PF %.2f  avg win %.2f  avg loss %.2f  max loss %.2f  '
          'closed DD %.2f  equity DD %.2f  SL hits %d  trailing exits %d' % (r['first'], r['last'], r['placed'], r['cancelled'], st['n'],
          100 * st['win_rate'], st['net'], st['pf'], st['avg_win'], st['avg_loss'], st['max_loss'], st['closed_dd'], r['max_eq_dd'],
          st['sl_hits'], st['trail_exits']))
