"""Rough source-token count of a Pine file (comments removed): identifiers, numbers, strings, operators. Optional line range."""
import re, sys
TOK = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|#[0-9A-Fa-f]{6,8}|\d+\.?\d*(?:e[-+]?\d+)?|[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*|:=|==|!=|<=|>=|=>|\+=|-=|\*=|/=|[-+*/%<>=?:,()\[\]]')
def count(lines):
    n = 0
    for l in lines:
        s = re.sub(r'//.*$', '', l) if '"' not in l else l
        if '"' in l:
            # remove comment only outside strings
            out, q = [], None
            i = 0
            while i < len(l):
                ch = l[i]
                if q:
                    out.append(ch)
                    if ch == '\\': out.append(l[i+1:i+2]); i += 2; continue
                    if ch == q: q = None
                    i += 1; continue
                if ch in '"\'': q = ch; out.append(ch); i += 1; continue
                if l.startswith('//', i): break
                out.append(ch); i += 1
            s = ''.join(out)
        n += len(TOK.findall(s))
    return n
p = sys.argv[1]
L = open(p, encoding='utf8').read().split('\n')
a = int(sys.argv[2]) if len(sys.argv) > 2 else 1
b = int(sys.argv[3]) if len(sys.argv) > 3 else len(L)
print(p.split('/')[-1], 'lines %d-%d' % (a, b), 'tokens', count(L[a-1:b]))
