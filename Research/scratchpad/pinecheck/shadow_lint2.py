"""shadow_lint2.py: scope-aware check for TradingView's warning
    "Shadowing variable 'x' which exists in parent scope. Did you want to use the ':=' operator instead of '='?"
It replaces shadow_lint.py, which missed variables declared with a user-defined type (e.g. `var SmSt sm = ...`), so a local
`float sm = 0.0` inside a function was not reported although TradingView warns about it.

How it works: comments and strings are removed, continuation lines (indent not a multiple of 4, or inside open brackets) are joined to
their statement, and a stack of scopes is built from the indentation (global, function / method bodies, if / else / for / while / switch
blocks; `type` and `enum` blocks are skipped: their fields are not variables). Every declaration is checked against the names already
declared, at an earlier line, in the enclosing scopes. Declarations: `[var|varip] [type] name = ...` with built-in, user-defined, dotted
(chart.point), generic (array<T>, map<K, V>, matrix<T>) or legacy (float[]) types, tuples `[a, b] = ...`, for-loop variables and function /
method parameters.

Categories:
  A  local declaration (or for variable) that hides a variable of an enclosing scope declared earlier  -> TradingView warns
  P  function / method parameter with the name of a global declared earlier in the script                -> reported for review
  L  local or parameter with the name of a global declared LATER in the script (not visible there)       -> information only
usage: python3 -I shadow_lint2.py file.pine [...]   (exit code 1 when category A or P is found)"""
import re, sys

KEYWORDS = {'if', 'else', 'for', 'while', 'switch', 'var', 'varip', 'type', 'enum', 'method', 'import', 'export', 'break', 'continue',
            'and', 'or', 'not', 'true', 'false', 'na', 'to', 'by', 'in', 'return'}
TYPE = r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*(?:\s*<[^<>=]*>)?(?:\[\])?'
DECL = re.compile(r'^(?:(?:var|varip)\s+)?(?:(?:const|simple|series)\s+)?(?:(' + TYPE + r')\s+)?([A-Za-z_]\w*)\s*=(?![=>])')
TUP = re.compile(r'^\[([^\]]+)\]\s*=(?![=>])')
FN = re.compile(r'^(?:export\s+)?(?:method\s+)?([A-Za-z_]\w*)\s*\((.*)\)\s*=>')
FOR1 = re.compile(r'^for\s+([A-Za-z_]\w*)\s*=')
FOR2 = re.compile(r'^for\s+([A-Za-z_]\w*)\s+in\b')
FOR3 = re.compile(r'^for\s+\[\s*([A-Za-z_]\w*)\s*,\s*([A-Za-z_]\w*)\s*\]\s+in\b')


def strip(line):
    out, q, i = [], None, 0
    while i < len(line):
        ch = line[i]
        if q:
            if ch == '\\':
                i += 2; continue
            if ch == q: q = None
            out.append(' '); i += 1; continue
        if ch in '"\'':
            q = ch; out.append(' '); i += 1; continue
        if line.startswith('//', i): break
        out.append(ch); i += 1
    return ''.join(out).rstrip()


def logical_lines(path):
    """[(line number, indent, text)] with continuation lines joined to their statement."""
    out, depth = [], 0
    for n, raw in enumerate(open(path, encoding='utf8'), 1):
        s = strip(raw.rstrip('\n').replace('\t', '    '))
        if not s.strip():
            continue
        ind = len(s) - len(s.lstrip(' '))
        cont = out and (depth > 0 or ind % 4 != 0)
        if cont:
            ln, li, lt = out[-1]
            out[-1] = (ln, li, lt + ' ' + s.strip())
        else:
            out.append((n, ind, s.strip()))
        for ch in s:
            if ch in '([': depth += 1
            elif ch in ')]': depth = max(0, depth - 1)
    return out


def params(txt):
    names, cur, d = [], '', 0
    for ch in txt + ',':
        if ch in '(<[': d += 1
        elif ch in ')>]': d -= 1
        if ch == ',' and d == 0:
            p = cur.split('=')[0].split()
            if p: names.append(p[-1])
            cur = ''
        else:
            cur += ch
    return names


def segments(t):
    """split a statement at top-level commas"""
    out, cur, d = [], '', 0
    for ch in t:
        if ch in '([': d += 1
        elif ch in ')]': d -= 1
        if ch == ',' and d == 0:
            out.append(cur.strip()); cur = ''
        else:
            cur += ch
    out.append(cur.strip())
    return out


def decls(t):
    """declarations of a statement: the first one (`[var] [type] name = ...`) and further `name = ...` after top-level commas"""
    if t.split()[0] in ('if', 'else', 'while', 'switch', 'for'):
        return []
    m = DECL.match(t)
    if not m:
        return []
    out = [m]
    for seg in segments(t[m.end():])[1:]:
        m2 = DECL.match(seg)
        if m2: out.append(m2)
    return out


def check(path):
    L = logical_lines(path)
    # globals with the line of their first declaration (for the "declared later" category)
    glob = {}
    for n, ind, t in L:
        if ind: continue
        for m in decls(t):
            if (m.group(1) or '') not in KEYWORDS and m.group(2) not in KEYWORDS:
                glob.setdefault(m.group(2), n)
        m = TUP.match(t)
        if m:
            for v in m.group(1).split(','): glob.setdefault(v.strip(), n)
    hits = []
    stack = [{'ind': 0, 'names': {}, 'kind': 'global'}]   # names: name -> line
    for k, (n, ind, t) in enumerate(L):
        while len(stack) > 1 and stack[-1]['ind'] > ind:
            stack.pop()
        top = stack[-1]
        nxt = L[k + 1][1] if k + 1 < len(L) else 0
        opens = nxt > ind
        if top['kind'] in ('type', 'enum'):
            continue

        def report(name, what):
            if what == 'param':
                if name in glob and glob[name] < n: hits.append(('P', n, name, 'parameter; global declared at line %d' % glob[name]))
                elif name in glob: hits.append(('L', n, name, 'parameter; global declared later at line %d' % glob[name]))
                return
            outer = None
            for s in reversed(stack[:-1]):
                if name in s['names']:
                    outer = s['names'][name]; break
            if outer is not None:
                hits.append(('A', n, name, '%s; already declared at line %d' % (what, outer)))
            elif name in glob and glob[name] > n and len(stack) > 1:
                hits.append(('L', n, name, '%s; global declared later at line %d' % (what, glob[name])))

        new_scope = None
        m = FN.match(t)
        if m and ind == 0:
            ps = params(m.group(2))
            sc = {'ind': nxt if opens else 10 ** 6, 'names': {}, 'kind': 'func'}
            for p in ps:
                report(p, 'param')
                sc['names'][p] = n
            if opens: new_scope = sc
        elif t.startswith('type ') or t.startswith('export type ') or t.startswith('enum ') or t.startswith('export enum '):
            if opens: new_scope = {'ind': nxt, 'names': {}, 'kind': 'type'}
        elif t.startswith('for ') or t.startswith('for['):
            vs = []
            m3 = FOR3.match(t); m2 = FOR2.match(t); m1 = FOR1.match(t)
            if m3: vs = [m3.group(1), m3.group(2)]
            elif m2: vs = [m2.group(1)]
            elif m1: vs = [m1.group(1)]
            sc = {'ind': nxt if opens else 10 ** 6, 'names': {}, 'kind': 'block'}
            stack.append(sc)
            for v in vs:
                report(v, 'for variable')
                sc['names'][v] = n
            stack.pop()
            if opens: new_scope = sc
        else:
            first = t.split()[0] if t.split() else ''
            if first not in ('if', 'else', 'while', 'switch'):
                for m in decls(t):   # `a = 1, b = 2` declares two variables
                    if (m.group(1) or '') not in KEYWORDS and m.group(2) not in KEYWORDS:
                        nm = m.group(2)
                        if nm in top['names'] and top['names'][nm] != n:
                            hits.append(('A', n, nm, 'declared twice in one scope (first at line %d)' % top['names'][nm]))
                        elif len(stack) > 1:
                            report(nm, 'local')
                        top['names'].setdefault(nm, n)
                m = TUP.match(t)
                if m:
                    for v in m.group(1).split(','):
                        v = v.strip()
                        if v and v != '_':
                            if len(stack) > 1: report(v, 'tuple element')
                            top['names'].setdefault(v, n)
            if opens: new_scope = {'ind': nxt, 'names': {}, 'kind': 'block'}
        if new_scope:
            stack.append(new_scope)
    return hits


bad = 0
for p in sys.argv[1:]:
    hits = check(p)
    cnt = {c: sum(1 for h in hits if h[0] == c) for c in 'APL'}
    print('%s: A (TradingView warns) %d, P (parameter = earlier global) %d, L (later global, info) %d' % (p.split('/')[-1], cnt['A'], cnt['P'], cnt['L']))
    for h in sorted(hits, key=lambda h: ('APL'.index(h[0]), h[1])):
        print('   %s line %d: %s (%s)' % h)
    bad += cnt['A'] + cnt['P']
sys.exit(1 if bad else 0)
