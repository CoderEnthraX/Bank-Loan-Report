import re, sys
def deals(f, magic=None):
    out = []
    for l in open(f):
        if not l.startswith('SIM DEAL'): continue
        mg = int(re.search(r'magic=(\d+)', l).group(1))
        if magic is not None and mg != magic: continue
        out.append(re.sub(r' magic=\d+', '', re.sub(r'tk=\d+ pos=\d+ ', '', l.strip())))
    return out
def same(a, b, name):
    print('%-52s %5d vs %5d deals: %s' % (name, len(a), len(b), 'IDENTICAL' if a == b else 'DIFFERENT'))
    if a != b:
        for i, (x, y) in enumerate(zip(a, b)):
            if x != y: print('   first diff', i, '\n   ', x, '\n   ', y); break
same(deals('g_old0.log'), deals('g_new0.log'), 'v6.3 VWAP only vs v7.0 VWAP only')
same(deals('g_old1.log'), deals('g_new1.log'), 'v6.3 Sniper only vs v7.0 Sniper only')
same(deals('g_oldG.log', 240611), deals('g_newG.log', 240611), 'v6.3 grid leg 1 (VWAP) vs v7.0 grid leg 1')
same(deals('g_oldG.log', 240612), deals('g_newG.log', 240612), 'v6.3 grid leg 2 (Sniper) vs v7.0 grid leg 2')
same(deals('g_newM.log'), deals('g_newG.log', 240613), 'v7.0 SMC only vs v7.0 grid leg 3 (SMC)')
for f in ('g_old0.log', 'g_new0.log', 'g_old1.log', 'g_new1.log', 'g_oldG.log', 'g_newG.log', 'g_newO.log', 'g_newM.log'):
    t = open(f).read()
    mg = sorted(set(re.findall(r'magic=(\d+)', t)))
    print('%-11s deals %4d  rejects %d  alerts %d  init-failed %d  magics %s' % (f, t.count('SIM DEAL'), t.count('SIM REJECT'), t.count('ALERT '), t.count('INIT FAILED'), ' '.join(mg)))
