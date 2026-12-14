"""Filters on the 5m / 15m strong OB (M1 entries, main rules): TP rates per period and net R at 2R after $0.23/oz costs."""
import sys, os, pickle, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
T = [r for r in pickle.load(open(os.path.join(sys.argv[1], 'trades_candle_lt.pkl'), 'rb')) if r['filled'] and r['variant'] == 'main']
F = [('all strong', lambda r: True), ('swept (comparison)', None), ('candle 3 with the trade', lambda r: r['x_c3_with']),
     ('OB-TF EMA200 side', lambda r: r['htf_ema200']), ('OB-TF EMA stack', lambda r: r['htf_stack']), ('M1 EMA200 side', lambda r: r['ltf_ema200']),
     ('displacement < 1.6 ATR', lambda r: r['disp_atr'] < 1.6),
     ('H4 set: M1 EMA200 side + OB-TF EMA stack', lambda r: r['ltf_ema200'] and r['htf_stack']),
     ('H1 set: c3 with + OB-TF EMA200 side + disp < 1.6', lambda r: r['x_c3_with'] and r['htf_ema200'] and r['disp_atr'] < 1.6),
     ('OB-TF EMA200 side + M1 EMA200 side', lambda r: r['htf_ema200'] and r['ltf_ema200']),
     ('OB-TF stack + M1 EMA200 side + disp < 1.6', lambda r: r['htf_stack'] and r['ltf_ema200'] and r['disp_atr'] < 1.6)]
res = []
net = lambda rs: float(np.mean([(2 if r['tp4'] else -1) - 0.23 / r['R'] for r in rs])) if rs else float('nan')
for tf in ('M5', 'M15'):
    for name, f in F:
        g = [r for r in T if r['tf'] == tf and (not r['strong'] if f is None else (r['strong'] and f(r)))]
        tr = [r for r in g if r['t_sig'] < A.SPLIT]; te = [r for r in g if r['t_sig'] >= A.SPLIT]
        row = dict(tf=tf, filt=name, n=len(g), tp=A.rates(g)[1], n_tr=len(tr), tp_tr=A.rates(tr)[1], n_te=len(te), tp_te=A.rates(te)[1],
                   net=net(g), net_tr=net(tr), net_te=net(te), p4=A.pval(sum(r['tp4'] for r in g), len(g), A.RAND[3]), R_med=float(np.median([r['R'] for r in g])))
        res.append(row)
        print('%s %-50s n %5d TP %s | TP4 21-23 %4.1f 24-26 %4.1f | net %+.3f (%+.3f, %+.3f) R$ %.2f' % (tf, name, len(g), ' '.join('%4.1f' % (100 * x) for x in row['tp']),
              100 * row['tp_tr'][3], 100 * row['tp_te'][3], row['net'], row['net_tr'], row['net_te'], row['R_med']))
json.dump(res, open(os.path.join(sys.argv[1], 'combos_candle_lt.json'), 'w'), indent=1)
