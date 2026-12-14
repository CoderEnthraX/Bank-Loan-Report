#!/usr/bin/env python3
"""Strong order blocks on H1 / H4 (gold, 2021 - Oct 2026) with the SMC indicator's own engine (smcgrid/smc_twin.py).
An OB is listed when the engine would trade it (f_obSup true at some bar before its near edge is touched).
Variants: (TF, 0, obSwing): every BOS / CHOCH makes a leg (msStr off); each OB gets strong = the main leg holding it was made by a\nSTRONG BOS / CHOCH (the inducement of the broken level swept before the break, the indicator's 'strong' rule), else False.
Run: python3 -I htf_obs.py M1.npz OUTDIR"""
import sys, os, pickle, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'smcgrid'))
from smc_twin import SmcTwin, Cfg

def bars(d, P):
    k = d['srv'] // P * P
    idx = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
    end = np.r_[idx[1:], len(k)]
    return dict(t=k[idx], o=d['O'][idx], h=np.maximum.reduceat(d['H'], idx), l=np.minimum.reduceat(d['L'], idx), c=d['C'][end - 1],
                v=np.add.reduceat(d['TV'], idx))

class Rec(SmcTwin):
    def __init__(self, cfg):
        super().__init__(cfg); self.rec = {}; self.legStrong = {}
    def lgSet(self, k, d, sb, sp, lvl, strong):
        super().lgSet(k, d, sb, sp, lvl, strong)
        if sb is not None and not (sp is None or sp != sp) and (strong or not self.c.msStr):
            self.legStrong[(k, d, sb, self.bi)] = bool(strong)
    def strategy_part(self):
        r = super().strategy_part()
        for o in self.obA:
            if o.uid not in self.rec and self.obSup(o):
                g = self.lgC[0]
                self.rec[o.uid] = dict(uid=o.uid, d=o.d, b1=o.b1, top=o.top, bot=o.bot, sup_bi=self.bi, lg_p=g.p, lg_x=g.x, lg_s=g.s, lg_k=g.k,
                                      strong=self.legStrong.get((0, g.d, g.s, g.k)))
        return r

if __name__ == '__main__':
    npz, out = sys.argv[1], sys.argv[2]
    d = dict(np.load(npz))
    res = {}
    for name, P in (('H1', 3600), ('H4', 14400)):
        B = bars(d, P)
        for strong, swing in ((0, True), (0, False)):
            tw = Rec(Cfg(tfSec=P, msStr=bool(strong), obSwing=swing))
            for i in range(len(B['t'])):
                tw.step(int(B['t'][i]), float(B['o'][i]), float(B['h'][i]), float(B['l'][i]), float(B['c'][i]))
            obs = list(tw.rec.values())
            for o in obs:
                o['t1'] = int(B['t'][o['b1']]); o['t_conf'] = int(B['t'][o['b1'] + 2]) + P   # close of candle 3
                o['t_sup'] = int(B['t'][o['sup_bi']]) + P                                    # close of the bar it became tradable
            res[(name, strong, swing)] = obs
            print(name, 'swing' if swing else 'any', len(obs), 'OBs', sum(1 for o in obs if o['strong']), 'strong', sum(1 for o in obs if o['strong'] is None), 'unknown', tw.uid, 'patterns', flush=True)
    pickle.dump(res, open(os.path.join(out, 'htf_obs.pkl'), 'wb'))
