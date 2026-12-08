import sys,re
src=open(sys.argv[1]).read().split('\n')
def gen(keep):
    out=[];mode=None
    for l in src:
        if l in('//#S','//#I'): mode=l[-1]; continue
        if l=='//#E': mode=None; continue
        if mode and mode!=keep: continue
        out.append(l)
    return '\n'.join(out)
open(sys.argv[2],'w').write(gen('S')); open(sys.argv[3],'w').write(gen('I'))
