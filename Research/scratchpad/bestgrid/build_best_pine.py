"""Build TradingView/Auction_Retest_Sniper_SMC_Best_Strategy.pine (v7.1) from Auction_Retest_Sniper_SMC_Strategy.pine (v7.0.1):
a BEST SETTINGS switch (on by default) that replaces the signal, target, filter and time settings of all three setups with the values
found by best_search.py for the chart's timeframe (M5 set up to 7.5-minute charts, M15 set up to 37.5 minutes, H1 set above), for
whichever setup mode is chosen. Each replaced input is renamed <name>In and followed by `<name> = bestOn ? <preset> : <name>In`.
Values: best_settings.json (written by collect.py). Every edit checks its anchor count.
Run: python3 -I build_best_pine.py [output path]"""
import os, re, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
TV = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'TradingView')) + os.sep
SRC = TV + 'Auction_Retest_Sniper_SMC_Strategy.pine'
OUT = sys.argv[1] if len(sys.argv) > 1 else TV + 'Auction_Retest_Sniper_SMC_Best_Strategy.pine'
BS = json.load(open(os.path.join(HERE, 'best_settings.json')))
VALS = BS['values']                  # pine name -> [M5, M15, H1] as Pine literals (or one-element list for every timeframe)
txt = open(SRC, encoding='utf8').read()


def rep(old, new, n=1):
    global txt
    c = txt.count(old)
    if c != n:
        sys.exit('anchor found %d times (want %d): %r' % (c, n, old[:120]))
    txt = txt.replace(old, new)


def expr(v):
    v = list(v)
    if len(v) == 1 or (v[0] == v[1] == v[2]):
        return v[0]
    if v[1] == v[2]:
        return '(bestTf == 0 ? %s : %s)' % (v[0], v[1])
    if v[0] == v[1]:
        return '(bestTf == 2 ? %s : %s)' % (v[2], v[0])
    if v[0] == v[2]:
        return '(bestTf == 1 ? %s : %s)' % (v[1], v[0])
    return '(bestTf == 0 ? %s : bestTf == 1 ? %s : %s)' % tuple(v)


# ---- 1. the switch, right before the first group of inputs
rep('// ── v6.1 SETUPS AND VWAP ORDERFLOW SNIPER ──\n',
    '// ── v7.1 BEST SETTINGS (AUTO): one switch sets the researched best settings of every setup for the chart timeframe ──\n'
    'GRP_BS  = "BEST SETTINGS (AUTO)"\n'
    'bestOn  = input.bool(true, "Use The Best Settings For The Chart Timeframe", group = GRP_BS, tooltip = "ON (default): the signal, stop, '
    'target, filter, day, hour and kill-zone settings of all three setups (VWAP retest, Sniper, SMC order block) are replaced by the '
    'settings that gave the most TP4 hits on gold 2021-2023 without a lower TP4 rate (checked on 2024 - Oct 2026). They follow the chart '
    'timeframe: the M5 set on charts up to 7.5 minutes (1m, 3m, 5m), the M15 set up to 37.5 minutes (10m, 15m, 30m), the H1 set above (45m, 1h, 4h...). They apply to whatever is chosen in '
    'Setups (one setup, all three one at a time, or the true grid). The inputs further down still SHOW your own values but are not used '
    'while this is on (the table row SETTINGS says which set is active). Risk, sizing, loss recovery, costs, news window, force-close and '
    'the display are always yours. OFF = your own settings below, exactly as in v7.0.1.")\n'
    'int bestSec = timeframe.in_seconds(timeframe.period)\n'
    'int bestTf  = bestSec <= 450 ? 0 : bestSec <= 2250 ? 1 : 2\n'
    'string bestTxt = bestOn ? (bestTf == 0 ? "BEST (M5 set)" : bestTf == 1 ? "BEST (M15 set)" : "BEST (H1 set)") : "YOUR SETTINGS"\n\n'
    '// ── v6.1 SETUPS AND VWAP ORDERFLOW SNIPER ──\n')

# ---- 2. every replaced input: rename to <name>In and add the override line after it
def same(a, b, kind):
    if kind in ('int', 'float'):
        return float(a) == float(b)
    return a == b


ls = txt.split('\n'); out = []; done = set(); kept = []
pat = re.compile(r'^([A-Za-z_]\w*)(\s*)=(\s*)(input\.(int|float|bool|string|source|timeframe)\(.*)$')
for l in ls:
    m = pat.match(l)
    if m and m.group(1) in VALS and m.group(1) not in done:
        nm = m.group(1); kind = m.group(5)
        dflt = re.match(r'input\.\w+\(\s*("[^"]*"|[^,)]+)', m.group(4)).group(1).strip()
        if all(same(dflt, v, kind) for v in VALS[nm]):       # the input's own default already is the best value on every timeframe
            out.append(l); done.add(nm); kept.append(nm); continue
        out.append('%sIn%s=%s%s' % (nm, m.group(2), m.group(3), m.group(4)))
        e = expr(VALS[nm])
        out.append('%s = bestOn ? %s : %sIn' % (nm, e, nm))
        done.add(nm)
    else:
        out.append(l)
miss = set(VALS) - done
if miss:
    sys.exit('inputs not found: %s' % sorted(miss))
txt = '\n'.join(out)

# ---- 3. table: one more row, SETTINGS
rep('mon := table.new(f_pos(tablePos), 2, 13 + (gridOn ? 2 : 0)', 'mon := table.new(f_pos(tablePos), 2, 14 + (gridOn ? 2 : 0)')
rep('    string tz = tableTz == "Exchange" ? syminfo.timezone : tableTz\n',
    '    f_row(mon, r, "SETTINGS", bestTxt, bestOn ? posC : white)\n'
    '    r += 1\n'
    '    string tz = tableTz == "Exchange" ? syminfo.timezone : tableTz\n')

# ---- 4. title and header
rep('strategy("Auction Retest + Sniper + SMC Order Block Strategy [Grid]", shorttitle = "ARSM",',
    'strategy("Auction Retest + Sniper + SMC Order Block Strategy [Grid, Best Settings]", shorttitle = "ARSM-B",')
rep('//  v7.0.1: a local variable of the money rules was renamed - it had the name of the SMC state, and TradingView warned "Shadowing\n'
    '//  variable sm". No other change: the trades are the same as v7.0.\n',
    '//  v7.0.1: a local variable of the money rules was renamed - it had the name of the SMC state, and TradingView warned "Shadowing\n'
    '//  variable sm". No other change: the trades are the same as v7.0.\n'
    + ''.join('//  %s\n' % s for s in BS['header']))
open(OUT, 'w', encoding='utf8').write(txt)
print('wrote', OUT, len(txt.split('\n')), 'lines;', len(done) - len(kept), 'inputs replaced;', len(kept), 'already at the best value:', ' '.join(kept))
