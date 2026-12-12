"""runs the main reading and the variants (each with the 4-point path and the random-walk path) -> results.json
usage: python3 -I run_variants.py NPZ [OUT.json]"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import vigro_bt as V

SEEDS = (1, 2, 3, 4, 5)
VARS = [
    ('main', 'Main reading (see Settings & rules)', {}),
    ('pip001', 'One pip = $0.01 (entry $2 away, stop $5, trailing $0.10)', dict(pip=0.01)),
    ('exp1', 'Stop order lives for one candle only', dict(expiry='bar')),
    ('market', 'Market order at the signal (no 200-pip wait)', dict(entry='market')),
    ('one', 'Only one order or trade at a time (all timeframes share it)', dict(one_per_tf=False)),
    ('macd0', 'MACD read as main line above / below zero', dict(macd_rule='zero')),
    ('lots', 'Weights rounded: H4 trades use 0.02 lot', dict(lot_round='round')),
    ('spread2', 'Double spread', dict(spread_mult=2.0)),
    ('trail100', 'What-if (not your setting): trailing start 100 / gap 100 pips', dict(trail_start=100, trail_gap=100)),
]


def main():
    npz = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results.json')
    base = dict(V.DEF)
    d = V.load(npz, base)
    res = dict(variants=[], seeds=list(SEEDS))
    t_0 = time.time()
    for key, label, ch in VARS:
        cfg = dict(base); cfg.update(ch)
        S = V.signals(d, cfg)
        r = V.run(cfg, d, S)
        st = V.stats(r['trades'])
        br = []
        for sd in SEEDS:
            c2 = dict(cfg); c2.update(path='bridge', seed=sd)
            rb = V.run(c2, d, S)
            sb = V.stats(rb['trades']); sb['max_eq_dd'] = rb['max_eq_dd']; sb['n_bridge'] = rb['n_bridge']
            br.append(sb)
            if key == 'main':
                res.setdefault('main_bridge_trades', {})[str(sd)] = rb['trades']
        st.update(placed=r['placed'], cancelled=r['cancelled'], max_eq_dd=r['max_eq_dd'], max_eq_dd_t=r['max_eq_dd_t'])
        res['variants'].append(dict(key=key, label=label, change=ch, ohlc=st, bridge=br))
        if key == 'main':
            res['main_trades'] = r['trades']
            res['first'], res['last'] = r['first'], r['last']
            res['orders_by_tf'] = {tf: sum(1 for o in r['orders'] if o[1] == tf) for tf in ('M15', 'M30', 'H1', 'H4')}
        nb = [b['net'] for b in br]
        print('%-9s trades %4d  win %5.1f%%  net %8.2f  PF %5.2f  eqDD %6.2f  SL %2d | random-walk net %7.2f (%.2f .. %.2f)  [%.0fs]' % (
            key, st['n'], 100 * st['win_rate'], st['net'], st['pf'], r['max_eq_dd'], st['sl_hits'], np.mean(nb), min(nb), max(nb), time.time() - t_0))
    res['cfg'] = {k: v for k, v in base.items()}
    res['m1_bars_2026'] = int(((d['srv'] >= V.ts(base['t0'])) & (d['srv'] < V.ts(base['t1']) + 86400)).sum())
    json.dump(res, open(out, 'w'), indent=1, default=float)
    print('wrote', out)


if __name__ == '__main__':
    main()
