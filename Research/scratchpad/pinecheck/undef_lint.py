"""undef_lint.py: names used but never declared anywhere in a Pine file (not scope-aware: a name declared anywhere counts).
Catches references left behind when code is removed. usage: python3 -I undef_lint.py file.pine"""
import re, sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
import types as _t
_src = open(__import__("os").path.join(__import__("os").path.dirname(__file__), "shadow_lint2.py")).read().split("\nfor p in sys.argv")[0].split("\nif __name__")[0]
_m = {}; exec(_src, _m)
logical_lines, DECL, TUP, FN, FOR1, FOR2, FOR3, KEYWORDS = (_m[k] for k in ("logical_lines", "DECL", "TUP", "FN", "FOR1", "FOR2", "FOR3", "KEYWORDS"))

BUILTIN = set('''close open high low volume time time_close time_tradingday bar_index last_bar_index na true false hl2 hlc3 ohlc4 hlcc4
timenow year month weekofyear dayofmonth dayofweek hour minute second ta math str array map matrix color line box label table linefill
polyline chart syminfo timeframe barstate strategy input request runtime alert alertcondition plot plotshape plotchar plotcandle plotbar
bgcolor barcolor fill hline indicator library int float bool string const simple series nz fixnan timestamp position size shape location
format extend xloc yloc text font display currency session barmerge dividends earnings splits adjustment order scale plot math ticker
max_bars_back footprint volume_row this varip log alert_freq position_size'''.split())
ID = re.compile(r'(?<![\w.#])([A-Za-z_]\w*)')


def main(p):
    L = list(logical_lines(p))
    dec = set()
    in_type = None
    for n, ind, t in L:
        if re.match(r'^(type|enum)\s+(\w+)', t):
            dec.add(re.match(r'^(type|enum)\s+(\w+)', t).group(2)); in_type = ind; continue
        if in_type is not None:
            if ind > in_type:
                m = re.match(r'^(?:[\w.<>\[\], ]+\s+)?(\w+)\s*(=|$)', t)
                if m: dec.add(m.group(1))
                continue
            in_type = None
        for R in (FOR1, FOR2):
            m = R.match(t)
            if m: dec.add(m.group(1))
        m = FOR3.match(t)
        if m: dec.update(m.groups())
        m = FN.match(t)
        if m:
            dec.add(m.group(1))
            for a in m.group(2).split(','):
                w = re.findall(r'\w+', a.split('=')[0])
                if w: dec.add(w[-1])
            t = t.split('=>', 1)[1]
        m = TUP.match(t)
        if m: dec.update(x.strip() for x in m.group(1).split(','))
        m = DECL.match(t)
        if m: dec.add(m.group(2))
    bad = {}
    for n, ind, t in L:
        if re.match(r'^(type|enum)\s', t) or t.startswith('//'): continue
        depth = 0
        for i, ch in enumerate(t):
            pass
        for m in ID.finditer(t):
            w = m.group(1)
            if w in dec or w in BUILTIN or w in KEYWORDS: continue
            pre = t[:m.start()]
            if pre.count('(') - pre.count(')') + pre.count('[') - pre.count(']') > 0 and re.match(r'\s*=(?![=>])', t[m.end():]): continue  # named argument
            if re.match(r'\s*<', t[m.end():]) and w in ('array', 'map', 'matrix'): continue
            if re.match(r'^\d', w): continue
            bad.setdefault(w, n)
    print(p.split('/')[-1] + ':', len(bad), 'undeclared names', sorted(bad.items(), key=lambda x: x[1])[:80])
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(max(main(p) for p in sys.argv[1:]))
