"""Filter combinations on the user's strong OB (main rules): TP rates per period and net R at a 2R exit after $0.23/oz costs."""
import sys, os, pickle, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
T = [r for r in pickle.load(open(os.path.join(sys.argv[1], 'trades_candle.pkl'), 'rb')) if r['filled'] and r['strong'] and r['variant'] == 'main']
C = {'H1': [('all', lambda r: True), ('candle 3 with the trade', lambda r: r['x_c3_with']), ('price on the trade side of H1 EMA200', lambda r: r['htf_ema200']),
            ('displacement < 1.6 ATR', lambda r: r['disp_atr'] < 1.6),
            ('candle 3 with + H1 EMA200 side', lambda r: r['x_c3_with'] and r['htf_ema200']),
            ('candle 3 with + H1 EMA200 side + displacement < 1.6 ATR', lambda r: r['x_c3_with'] and r['htf_ema200'] and r['disp_atr'] < 1.6)],
     'H4': [('all', lambda r: True), ('price on the trade side of M15 EMA200', lambda r: r['ltf_ema200']), ('H4 EMA 20>50>100>200 stacked with the trade', lambda r: r['htf_stack']),
            ('price on the trade side of H4 EMA200', lambda r: r['htf_ema200']),
            ('M15 EMA200 side + H4 EMA stack', lambda r: r['ltf_ema200'] and r['htf_stack']),
            ('M15 EMA200 side + H4 EMA200 side', lambda r: r['ltf_ema200'] and r['htf_ema200'])]}
res = []
for tf, cs in C.items():
    for name, f in cs:
        g = [r for r in T if r['tf'] == tf and f(r)]
        tr = [r for r in g if r['t_sig'] < A.SPLIT]; te = [r for r in g if r['t_sig'] >= A.SPLIT]
        net = lambda rs: float(np.mean([(2 if r['tp4'] else -1) - 0.23 / r['R'] for r in rs])) if rs else float('nan')
        row = dict(tf=tf, filt=name, n=len(g), tp=A.rates(g)[1], n_tr=len(tr), tp_tr=A.rates(tr)[1], n_te=len(te), tp_te=A.rates(te)[1],
                   net=net(g), net_tr=net(tr), net_te=net(te), p4=A.pval(sum(r['tp4'] for r in g), len(g), A.RAND[3]))
        res.append(row)
        print('%s %-58s n %4d TP %s | TP4 21-23 %4.1f 24-26 %4.1f | net 2R %+.3f (21-23 %+.3f, 24-26 %+.3f) p %.3f' % (tf, name, len(g),
              ' '.join('%4.1f' % (100 * x) for x in row['tp']), 100 * row['tp_tr'][3], 100 * row['tp_te'][3], row['net'], row['net_tr'], row['net_te'], row['p4']))
json.dump(res, open(os.path.join(sys.argv[1], 'combos_candle.json'), 'w'), indent=1)
