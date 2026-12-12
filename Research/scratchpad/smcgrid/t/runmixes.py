import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__))
jobs = []
for l in open(os.path.join(here, 'mixlist.txt')):
    l = l.rstrip('\n')
    if not l: continue
    name, eain, rest = l.split('|', 2)
    targs = [a for part in rest.split('|') for a in (part.split() if part.count('=') > 1 else [part])]
    jobs.append([os.path.join(here, 'mixes.sh'), name, eain] + targs)
def run(j): return subprocess.run(j, capture_output=True, text=True).stdout.strip()
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(run, jobs): print(r, flush=True)
