"""Trades of the default and the best settings of one setup / timeframe (from best_search's json) -> $SP/tpr/trades_SETUP_TF.npz.
usage: python3 -I dump_trades.py SETUP TF"""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
setup, tf = sys.argv[1], sys.argv[2]
sys.argv = ['best_search.py', setup, tf]
import best_search as B
st = json.load(open(B.OUT))
out = {}
best = dict(st['best'])
if setup == 'vw': best['maxFills'] = 20          # the shared Max Fills Per Day of the Pine preset (one input for every leg)
for nm, cfg in (('base', {}), ('best', best)):
    T = B.trades(cfg)
    for k, v in T.items(): out['%s_%s' % (nm, k)] = v
np.savez_compressed('%s/tpr/trades_%s_%s.npz' % (B.SP, setup, tf), **out)
print(setup, tf, 'base', len(out['base_t']), 'best', len(out['best_t']))
