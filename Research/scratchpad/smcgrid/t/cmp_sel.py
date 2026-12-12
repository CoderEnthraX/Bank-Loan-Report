"""compare the EA's SMSEL lines (simulator log) with the twin's SM lines: cmp_sel.py ea.log twin.txt [leg]"""
import sys
ea, tw = {}, {}
leg = sys.argv[3] if len(sys.argv) > 3 else None
for l in open(sys.argv[1]):
    i = l.find('SMSEL ')
    if i < 0: continue
    f = l[i:].split()
    if leg is not None and f[6] != 'leg' + leg: continue
    t = int(f[1]); v = (int(f[2]), f[3], f[4]) if int(f[2]) != 0 else (0, '-', '-')
    if t in ea and ea[t] != v: print('EA bar printed twice with different values', t, ea[t], v)
    ea[t] = v
for l in open(sys.argv[2]):
    f = l.split()
    if not f or f[0] != 'SM': continue
    t = int(f[1]); d = int(f[2])
    tw[t] = (d, f[3], f[4]) if d != 0 else (0, '-', '-')
common = sorted(set(ea) & set(tw))
mis = [t for t in common if ea[t] != tw[t]]
print('EA bars %d, twin bars %d, common %d, EA picks %d, mismatches %d' % (len(ea), len(tw), len(common), sum(1 for t in common if ea[t][0] != 0), len(mis)))
for t in mis[:5]: print('  ', t, 'EA', ea[t], 'twin', tw[t])
only = sorted(set(ea) - set(tw)); 
if only: print('EA-only bars:', len(only), only[:3], '...', only[-3:])
