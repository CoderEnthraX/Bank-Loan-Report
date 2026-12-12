"""Build TradingView/Auction_Retest_Sniper_SMC_Strategy.pine from Auction_Retest_Sniper_Strategy.pine (v6.2) + smc_block.pine.
Every edit asserts how often its anchor occurs, so a changed base file stops the build instead of producing a wrong script.
Run: python3 -I build_pine.py [output path]   (default: TradingView/Auction_Retest_Sniper_SMC_Strategy.pine)"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'TradingView')) + os.sep   # Research/scratchpad/smcgrid -> TradingView
SRC = REPO + 'Auction_Retest_Sniper_Strategy.pine'
OUT = sys.argv[1] if len(sys.argv) > 1 else REPO + 'Auction_Retest_Sniper_SMC_Strategy.pine'   # optional output path
BLOCK = os.path.join(HERE, 'smc_block.pine')

txt = open(SRC, encoding='utf8').read()


def rep(old, new, n=1):
    global txt
    c = txt.count(old)
    if c != n:
        sys.exit('anchor found %d times (want %d): %r' % (c, n, old[:120]))
    txt = txt.replace(old, new)


def lines():
    return txt.split('\n')


def set_lines(ls):
    global txt
    txt = '\n'.join(ls)


def find_line(prefix, start=0):
    ls = lines()
    hits = [i for i, l in enumerate(ls) if l.startswith(prefix) and i >= start]
    if len(hits) != 1:
        sys.exit('line prefix found %d times: %r' % (len(hits), prefix[:100]))
    return hits[0]


def rep_line(prefix, new):
    ls = lines()
    i = find_line(prefix)
    ls[i] = new
    set_lines(ls)


def del_range(p0, p1):
    ls = lines()
    i = find_line(p0); j = find_line(p1)
    assert j >= i
    del ls[i:j + 1]
    set_lines(ls)


# ── A. header ──
rep('//  AUCTION RETEST STRATEGY — the Auction Retest Model as a backtestable strategy\n',
    '//  AUCTION RETEST + SNIPER + SMC ORDER BLOCK STRATEGY [GRID] — three setups in one strategy, each its own leg in the true grid\n'
    '//\n'
    '//  v7.0 (this file): the v6.2 Auction Retest + VWAP Orderflow Sniper strategy with a third setup, the SMC ORDER BLOCK + FVG signal of the\n'
    '//  "SMC Order Block + FVG Strategy v1.0" (its main / internal / inner market structure, legs, higher-timeframe sweep check and order\n'
    '//  blocks). Setups: VWAP retest only · Sniper only · SMC order block only · all three, one trade at a time · all three, true grid (default:\n'
    '//  each setup trades in its own slot with its own loss recovery and money rules; on TradingView only in the same direction at one time).\n'
    '//  The SMC setup waits with a limit at the tradable order block nearest to the close (stop: the OB\'s far edge + buffer); a new choice\n'
    '//  replaces it, and after the Retest Window it is placed again while its OB is still the choice. The targets TP1 - TP4 (R), partials,\n'
    '//  stop moves, filters, kill zones, sizing and loss recovery are the framework\'s, the same for all three setups.\n'
    '//  The strategy presets of v4.8 are not in this file (the three engines would not fit in TradingView\'s script limits with them).\n'
    '//  The same as the MT5 EA AuctionRetestSniperSmcEA.\n'
    '//  v7.0.1: a local variable of the money rules was renamed - it had the name of the SMC state, and TradingView warned "Shadowing\n'
    '//  variable sm". No other change: the trades are the same as v7.0.\n'
    '//\n'
    '//  THE AUCTION RETEST PART — the Auction Retest Model as a backtestable strategy\n')

# ── B. strategy() ──
rep('strategy("Auction Retest + VWAP Orderflow Sniper Strategy [Grid]", shorttitle = "ARSN", overlay = true,',
    'strategy("Auction Retest + Sniper + SMC Order Block Strategy [Grid]", shorttitle = "ARSM", overlay = true,')
rep('default_qty_value = 1, pyramiding = 2, close_entries_rule', 'default_qty_value = 1, pyramiding = 3, close_entries_rule')

# ── C. presets out: names / inputs, the mapping block, the news and partial mappings ──
rep('// >>> ENGINE INPUTS BEGIN (shared: byte-identical in Auction_Retest_Model.pine and Auction_Retest_Strategy.pine)\n',
    '// >>> ENGINE INPUTS BEGIN\n')
del_range('// ── v4.8 STRATEGY PRESET (the top of the settings)', 'addMine   = input.bool(false, "Add My Filters')
# simple mappings "T name = PC ? nameIn : ..." -> the input is renamed to name, the mapping line goes
ls = lines()
names = []
keep = []
for l in ls:
    m = re.match(r'^(int|float|bool|string)\s+(\w+)\s*=\s*PC \? \2In\b', l)
    if m:
        names.append(m.group(2)); continue
    keep.append(l)
set_lines(keep)
# the time-filter and news mappings ("myF and xIn", "ownS ? ... : xIn") also go; tzHr = tzUse
for nm in ['dayOn', 'hoursOn', 'hoursSess', 'kzOn', 'kzAsia', 'kzLon', 'kzNy', 'kzLc', 'kzAuto', 'kzShift', 'dNewsOn', 'n1On', 'n2On', 'n3On', 'n4On', 'n5On']:
    ls = lines()
    hit = [i for i, l in enumerate(ls) if re.match(r'^(int|float|bool|string)\s+' + nm + r'\s*=\s*(myF and|ownS \?)', l)]
    assert len(hit) == 1, nm
    del ls[hit[0]]
    set_lines(ls)
    names.append(nm)
for p in ['// ── v4.8 the values the engine uses:', 'int  PI = presetIn == PS_1', 'bool PC = PI == 0', 'string presetTxt = PC ?',
          '// time filters: your days / news windows only for Custom', 'bool   myF  = PC or addMine', 'bool   ownS = not PC and not',
          'string tzHr = ownS ?', '// a preset trades only on its own chart timeframe', 'string presetTf = PC ?', 'string presetTfTxt = presetTf ==',
          'bool   presetTfOk = PC or', '// v4.8: a preset closes its own partial at TP1', '// v4.8: your news windows apply with Custom or with Add My Filters']:
    ls = lines()
    i = find_line(p)
    del ls[i]
    set_lines(ls)
assert len(names) == len(set(names))
for nm in names:
    old = nm + 'In'
    c = len(re.findall(r'\b' + old + r'\b', txt))
    if c != 1:
        sys.exit('%s occurs %d times' % (old, c))
    txt = re.sub(r'^' + old + r'(\s*)=', lambda m: nm + m.group(1) + '  =', txt, count=1, flags=re.M)
    assert re.search(r'^' + nm + r'\s+= input\.', txt, flags=re.M), nm
rep('bool inHours = not na(time(timeframe.period, hoursSess, tzHr))', 'bool inHours = not na(time(timeframe.period, hoursSess, tzUse))')
print('presets out: %d inputs renamed' % len(names))

# ── D. Setups: five choices, default true grid ──
rep('S_ONE  = "Both: one trade at a time"\nS_GRID = "Both: true grid (same direction)"\n',
    'S_SMC  = "SMC order block only"\nS_ONE  = "All three: one trade at a time"\nS_GRID = "All three: true grid (same direction)"\n')
rep_line('setupIn    = input.string(S_ONE, "Setups"',
         'setupMode  = input.string(S_GRID, "Setups", options = [S_VWAP, S_SN, S_SMC, S_ONE, S_GRID], group = GRP_SN, tooltip = "VWAP retest only: the Auction Retest setup. '
         'Sniper only: the VWAP Orderflow Sniper setup. SMC order block only: the order block + FVG setup (its settings: SMC ORDER BLOCK + FVG). '
         'All three, one trade at a time: one trade; a VWAP or Sniper signal replaces a waiting SMC limit (and a VWAP setup comes first on its bar), '
         'an SMC limit waits only while nothing else is armed. All three, true grid (default): each setup has its own trade, loss recovery and money rules '
         '(on TradingView only in the same direction at one time: a strategy holds one net position; the EA trades both directions on a hedging account).")')
rep('string setupMode = PC ? setupIn : S_VWAP   // a strategy preset trades the VWAP retest setup only (as tested)\n', '')
rep('var int  trSrc = 0           // v6.0: the setup\'s source: 1 VWAP retest, 2 Sniper',
    'var int  trSrc = 0           // v6.0: the setup\'s source: 1 VWAP retest, 2 Sniper, 3 SMC order block (v7.0)')
rep('var int  curSlot = 0         // v6.0: the slot the engine and the execution run for (true grid: 0 VWAP retest, 1 Sniper)',
    'var int  curSlot = 0         // v6.0: the slot the engine and the execution run for (true grid: 0 VWAP retest, 1 Sniper, 2 SMC order block)')
rep('bool  snAny   = setupMode != S_VWAP\n', 'bool  snAny   = setupMode != S_VWAP and setupMode != S_SMC\n')

# ── K. the SMC block: inputs after the Sniper inputs, the engine after the Sniper signal ──
blk = open(BLOCK, encoding='utf8').read().rstrip('\n')
cut = blk.index('\ntype SmTr')
blk_in, blk_eng = blk[:cut].rstrip('\n'), blk[cut + 1:]
rep('snShowZone = input.bool(true, "Draw The Absorption Zones", group = GRP_SN)\n',
    'snShowZone = input.bool(true, "Draw The Absorption Zones", group = GRP_SN)\n\n' + blk_in + '\n')
rep('    if sd == 1\n        snBullArm := na\n    else\n        snBearArm := na\n\n',
    '    if sd == 1\n        snBullArm := na\n    else\n        snBearArm := na\n\n' + blk_eng + '\n\n')

# ── M / N. slot 2 (SMC): its saved state, closed profit and position ──
rep('// ── v6.0 this bar\'s closed trades and open position of each slot (true grid: slot 1 = the Sniper, entries L2 / S2) ──',
    '// ── v6.0 this bar\'s closed trades and open position of each slot (true grid: slot 1 = the Sniper, entries L2 / S2; v7.0 slot 2 = SMC, L3 / S3) ──')
rep('float cpB = 0.0\nbool  ccA = false\nbool  ccB = false\n', 'float cpB = 0.0\nfloat cpC = 0.0\nbool  ccA = false\nbool  ccB = false\nbool  ccC = false\n')
rep('        if gridOn and (cid == "L2" or cid == "S2")\n            cpB += strategy.closedtrades.profit(k)\n            ccB := true\n',
    '        if gridOn and (cid == "L2" or cid == "S2")\n            cpB += strategy.closedtrades.profit(k)\n            ccB := true\n'
    '        else if gridOn and (cid == "L3" or cid == "S3")\n            cpC += strategy.closedtrades.profit(k)\n            ccC := true\n')
rep('float posB = 0.0\nfloat avgA = na\nfloat avgB = na\n', 'float posB = 0.0\nfloat posM = 0.0\nfloat avgA = na\nfloat avgB = na\nfloat avgC = na\n')
rep('    float vB = 0.0\n', '    float vB = 0.0\n    float vC = 0.0\n')
rep('        if oid == "L2" or oid == "S2"\n            posB += osz\n            vB   += math.abs(osz) * strategy.opentrades.entry_price(k)\n',
    '        if oid == "L2" or oid == "S2"\n            posB += osz\n            vB   += math.abs(osz) * strategy.opentrades.entry_price(k)\n'
    '        else if oid == "L3" or oid == "S3"\n            posM += osz\n            vC   += math.abs(osz) * strategy.opentrades.entry_price(k)\n')
rep('    avgB := posB != 0 ? vB / math.abs(posB) : na\n', '    avgB := posB != 0 ? vB / math.abs(posB) : na\n    avgC := posM != 0 ? vC / math.abs(posM) : na\n')
rep('// ── v6.1 true grid: slot 1 (Sniper) keeps its engine and execution state here between its passes ──',
    '// ── v6.1 true grid: slot 1 (Sniper, sb) and v7.0 slot 2 (SMC order block, sc) keep their engine and execution state here between their passes ──')
i = find_line('var Slot sb = Slot.new(')
ls = lines()
ls.insert(i + 1, ls[i].replace('var Slot sb = ', 'var Slot sc = '))
set_lines(ls)
rep('if newDay and gridOn           // the engine\'s day counters of slot 1 (slot 0\'s are reset by the engine above)\n'
    '    sb.dayFills   := 0\n    sb.dayW       := 0\n    sb.dayL       := 0\n    sb.dayR       := 0.0\n    sb.dayRiskR   := 0.0\n    sb.lossDirBlk := 0\n',
    'if newDay and gridOn           // the engine\'s day counters of slots 1 and 2 (slot 0\'s are reset by the engine above)\n'
    '    sb.dayFills   := 0\n    sb.dayW       := 0\n    sb.dayL       := 0\n    sb.dayR       := 0.0\n    sb.dayRiskR   := 0.0\n    sb.lossDirBlk := 0\n'
    '    sc.dayFills   := 0\n    sc.dayW       := 0\n    sc.dayL       := 0\n    sc.dayR       := 0.0\n    sc.dayRiskR   := 0.0\n    sc.lossDirBlk := 0\n')

# ── L. the slot loop: three slots; slots 1 and 2 swap their state with the globals around their pass ──
rep('// ── v6.0 the slots: 0 = the VWAP setup (or the only one), 1 = the Sniper setup (true grid) ──\nfor slot = 0 to (gridOn ? 1 : 0)\n    for ph = 0 to 2\n        if ph != 1\n            if slot == 1\n',
    '// ── v6.0 the slots: 0 = the VWAP setup (or the only one), 1 = the Sniper setup, 2 = the SMC order block setup (true grid) ──\nfor slot = 0 to (gridOn ? 2 : 0)\n    for ph = 0 to 2\n        if ph != 1\n            if slot >= 1\n                Slot so = slot == 1 ? sb : sc\n')
i0 = find_line('                Slot so = slot == 1 ? sb : sc')
i1 = find_line('            curSlot := ph == 0 ? slot : 0')
ls = lines()
nsw = 0
for i in range(i0 + 1, i1):
    if 'sb.' in ls[i]:
        nsw += ls[i].count('sb.')
        ls[i] = ls[i].replace('sb.', 'so.')
set_lines(ls)
print('swap: %d sb. -> so.' % nsw)

# ── O. section 2: market entries only for the VWAP setup (an SMC limit expires like the others and re-arms at once while its OB is still chosen) ──
rep('                bool touched = (trSrc != 2 and entryMode == E_MARKET) or trMkt ? true :',
    '                bool touched = (trSrc == 1 and entryMode == E_MARKET) or trMkt ? true :')

# ── P. section 3: the setups of this pass and the SMC arming ──
rep('bool canArm  = barstate.isconfirmed and warm and presetTfOk and dayOk', 'bool canArm  = barstate.isconfirmed and warm and dayOk')
# a waiting SMC limit never blocks a VWAP setup (Same-Direction Re-arm = Keep first is about VWAP / Sniper limits)
rep('bool keepArm = rearmMode == REARM_KEEP and ((st == 1 and bullDisp) or (st == -1 and bearDisp))', 'bool keepArm = rearmMode == REARM_KEEP and trSrc != 3 and ((st == 1 and bullDisp) or (st == -1 and bearDisp))')
rep('            bool srcV    = gridOn ? curSlot == 0 : setupMode != S_SN     // v6.1: the setups this pass arms (srcO = the Sniper)\n'
    '            bool srcO    = gridOn ? curSlot == 1 : setupMode != S_VWAP\n',
    '            bool srcV    = gridOn ? curSlot == 0 : setupMode == S_VWAP or setupMode == S_ONE     // v6.1: the setups this pass arms (srcO = the Sniper, srcM = SMC)\n'
    '            bool srcO    = gridOn ? curSlot == 1 : setupMode == S_SN or setupMode == S_ONE\n'
    '            bool srcM    = gridOn ? curSlot == 2 : setupMode == S_SMC or setupMode == S_ONE\n')
SMC_ARM = '''            // v7.0 SMC order block setup: a limit at this bar's chosen OB (the tradable OB nearest to the close), its stop the OB's far edge (+ buffer).
            // It follows the choice: a new choice replaces the limit, no OB or a filter cancels it; after the retest window it expires and arms again
            // at once while its OB is still chosen (so a limit the strategy skipped, e.g. in a news window, is offered again). One trade at a time: it
            // never replaces a VWAP / Sniper setup (they replace it)
            bool smArmed = math.abs(st) == 1 and trSrc == 3
            if srcM and (st == 0 or smArmed)
                bool  mIsL  = smSig == 1
                float mD    = mIsL ? 1.0 : -1.0
                float mRisk = mD * (smEnt - smStp)
                bool  mOk   = canArm and smSig != 0 and mRisk >= syminfo.mintick and math.round_to_mintick(smStp) != math.round_to_mintick(smEnt)
                bool  mSame = smArmed and mOk and st == (mIsL ? 1 : -1) and lim == smEnt and stp0 == smStp
                if smArmed and not mOk
                    st := 0
                    if not trGhost
                        evCancel := "NO ORDER BLOCK"
                else if mOk and not mSame
                    if smArmed and not trGhost
                        evCancel := "REPLACED"
                    st      := mIsL ? 1 : -1
                    armBar  := bar_index
                    lim     := smEnt
                    stp     := smStp
                    stp0    := smStp
                    trRisk  := mRisk
                    trHalf  := false
                    trGhost := false
                    trSkip  := ""
                    trMkt   := false
                    trSrc   := 3
                    t1      := lim + mD * tp1R * mRisk
                    t2      := lim + mD * tp2R * mRisk
                    t3      := lim + mD * tp3R * mRisk
                    t4      := lim + mD * tp4R * mRisk
                    tF      := exitK == 1 ? t1 : exitK == 2 ? t2 : exitK == 3 ? t3 : t4
                    evArm   := true
                    evArmL  := mIsL
'''
rep('                    trSrc   := 2\n                    t1      := lim + oD * tp1R * oRisk\n                    t2      := lim + oD * tp2R * oRisk\n'
    '                    t3      := lim + oD * tp3R * oRisk\n                    t4      := lim + oD * tp4R * oRisk\n'
    '                    tF      := exitK == 1 ? t1 : exitK == 2 ? t2 : exitK == 3 ? t3 : t4\n                    evArm   := true\n                    evArmL  := oIsL\n',
    '                    trSrc   := 2\n                    t1      := lim + oD * tp1R * oRisk\n                    t2      := lim + oD * tp2R * oRisk\n'
    '                    t3      := lim + oD * tp3R * oRisk\n                    t4      := lim + oD * tp4R * oRisk\n'
    '                    tF      := exitK == 1 ? t1 : exitK == 2 ? t2 : exitK == 3 ? t3 : t4\n                    evArm   := true\n                    evArmL  := oIsL\n' + SMC_ARM)

# ── Q. execution: the slot's closed profit / position, order names, the other slots' positions ──
rep('f_eid(bool isL) => curSlot == 0 ? (isL ? "L" : "S") : (isL ? "L2" : "S2")\nf_xid(int k) => (curSlot == 0 ? "X" : "Y") + str.tostring(k)\n',
    'f_eid(bool isL) => curSlot == 0 ? (isL ? "L" : "S") : curSlot == 1 ? (isL ? "L2" : "S2") : (isL ? "L3" : "S3")\nf_xid(int k) => (curSlot == 0 ? "X" : curSlot == 1 ? "Y" : "Z") + str.tostring(k)\n')
rep('            float newPnl    = curSlot == 0 ? cpA : cpB\n            bool  closedNew = curSlot == 0 ? ccA : ccB\n',
    '            float newPnl    = curSlot == 0 ? cpA : curSlot == 1 ? cpB : cpC\n            bool  closedNew = curSlot == 0 ? ccA : curSlot == 1 ? ccB : ccC\n')
rep('            float pos = gridOn ? (curSlot == 0 ? posA : posB) : strategy.position_size\n            slAvg := curSlot == 0 ? avgA : avgB\n',
    '            float pos = gridOn ? (curSlot == 0 ? posA : curSlot == 1 ? posB : posM) : strategy.position_size\n            slAvg := curSlot == 0 ? avgA : curSlot == 1 ? avgB : avgC\n')
rep('                float oPos   = curSlot == 0 ? posB : posA      // v6.0 true grid: one net position on TradingView: the other slot position now, or its working entry\n'
    '                bool oppSkip = gridOn and ((oPos != 0 and (oPos > 0) != isL) or (sb.exState == 1 and sb.exL != isL))\n',
    '                float oPos   = curSlot == 0 ? posB : posA      // v6.0 true grid: one net position on TradingView: the other slots\' positions now, or their working entries\n'
    '                float oPos2  = curSlot == 2 ? posB : posM      // (during a slot\'s pass the other two slots\' states are in sb and sc)\n'
    '                bool oppSkip = gridOn and ((oPos != 0 and (oPos > 0) != isL) or (oPos2 != 0 and (oPos2 > 0) != isL) or (sb.exState == 1 and sb.exL != isL) or (sc.exState == 1 and sc.exL != isL))\n')
rep('                    if (trSrc != 2 and entryMode == E_MARKET) or trMkt      // v6.1: Entry Price = Market is for the VWAP setup; a Sniper setup at its signal close enters at market\n',
    '                    if (trSrc == 1 and entryMode == E_MARKET) or trMkt      // v6.1: Entry Price = Market is for the VWAP setup; a Sniper setup at its signal close enters at market; SMC: always a limit\n')

# ── R. fill markers of all slots ──
rep('plotshape(showMarks and ((evFill and evFillL) or (gridOn and sb.evFill and sb.evFillL)), "Long Fill"',
    'plotshape(showMarks and ((evFill and evFillL) or (gridOn and ((sb.evFill and sb.evFillL) or (sc.evFill and sc.evFillL)))), "Long Fill"')
rep('plotshape(showMarks and ((evFill and not evFillL) or (gridOn and sb.evFill and not sb.evFillL)), "Short Fill"',
    'plotshape(showMarks and ((evFill and not evFillL) or (gridOn and ((sb.evFill and not sb.evFillL) or (sc.evFill and not sc.evFillL)))), "Short Fill"')

# ── S. table ──
rep('mon := table.new(f_pos(tablePos), 2, 13 + (gridOn ? 1 : 0) + (PC ? 0 : 1) + (mvAny ? 1 : 0)', 'mon := table.new(f_pos(tablePos), 2, 13 + (gridOn ? 2 : 0) + (mvAny ? 1 : 0)')
rep('    string stTxt = not presetTfOk ? "WRONG CHART: " + presetTfTxt + " PRESET, NO TRADES" : st != 0 and trGhost ?', '    string stTxt = st != 0 and trGhost ?')
rep('table.cell(mon, 0, 0, setupMode == S_VWAP ? "AUCTION RETEST" : setupMode == S_SN ? "VWAP ORDERFLOW SNIPER" : gridOn ? "GRID: VWAP RETEST + SNIPER" : "VWAP RETEST + SNIPER",',
    'table.cell(mon, 0, 0, setupMode == S_VWAP ? "AUCTION RETEST" : setupMode == S_SN ? "VWAP ORDERFLOW SNIPER" : setupMode == S_SMC ? "SMC ORDER BLOCK + FVG" : gridOn ? "GRID: VWAP RETEST + SNIPER + SMC" : "VWAP RETEST + SNIPER + SMC",')
rep('(st != 0 and not trGhost and setupMode == S_ONE ? (trSrc == 2 ? " (Sniper)" : " (VWAP retest)") : "")',
    '(st != 0 and not trGhost and setupMode == S_ONE ? (trSrc == 2 ? " (Sniper)" : trSrc == 3 ? " (SMC order block)" : " (VWAP retest)") : "")')
ls = lines()
i = find_line('    if not PC')
assert ls[i + 1].startswith('        f_row(mon, r, "PRESET"') and ls[i + 2] == '        r += 1'
del ls[i:i + 3]
set_lines(ls)
rep('''    if gridOn
        string sbSt = sb.st == 2 ? "LONG ACTIVE" : sb.st == -2 ? "SHORT ACTIVE" : sb.st == 1 ? "BUY ARMED" : sb.st == -1 ? "SELL ARMED" : "SCANNING"
        f_row(mon, r, "SNIPER SLOT", sbSt + (sb.exState == 2 ? " · in trade " + str.tostring(sb.exQty / unitsPer, "#,##0.##") + " lots" : sb.exState == 1 ? " · order working" : "") + " · net " + f_usd(sb.slNet) + " · " + str.tostring(sb.exW) + "W/" + str.tostring(sb.exLn) + "L", white)
        r += 1
''', '''    if gridOn
        f_row(mon, r, "SNIPER SLOT", f_slotTxt(sb), white)
        f_row(mon, r + 1, "SMC ORDER BLOCK SLOT", f_slotTxt(sc), white)
        r += 2
''')
rep('''f_row(table tb, int r, string k, string v, color vc) =>''', '''// v7.0 one grid slot's line in the table: its state, trade, closed profit and wins / losses
f_slotTxt(Slot x) => (x.st == 2 ? "LONG ACTIVE" : x.st == -2 ? "SHORT ACTIVE" : x.st == 1 ? "BUY ARMED" : x.st == -1 ? "SELL ARMED" : "SCANNING") + (x.exState == 2 ? " · in trade " + str.tostring(x.exQty / unitsPer, "#,##0.##") + " lots" : x.exState == 1 ? " · order working" : "") + " · net " + f_usd(x.slNet) + " · " + str.tostring(x.exW) + "W/" + str.tostring(x.exLn) + "L"
f_row(table tb, int r, string k, string v, color vc) =>''')

# ── checks: nothing of the presets is left ──
# v7.0.1: the local sum of f_mmMA was called sm, the name of the SMC state (global) -> TradingView warned "Shadowing variable 'sm'"
rep('''        float sm = 0.0
        for q = n0 - n to n0 - 1
            sm += array.get(mmEqA, q)
        out := sm / n
''', '''        float mmSum = 0.0
        for q = n0 - n to n0 - 1
            mmSum += array.get(mmEqA, q)
        out := mmSum / n
''')
for w in ['PC', 'PI', 'presetIn', 'presetTxt', 'presetTf', 'presetTfTxt', 'presetTfOk', 'myF', 'ownS', 'tzHr', 'addMine', 'setupIn', 'GRP_PS', 'PS_CUSTOM']:
    code = '\n'.join(re.sub(r'"(?:\\.|[^"\\])*"', '""', l.split('//')[0]) for l in lines())
    if re.search(r'\b' + w + r'\b', code):
        sys.exit('left over: ' + w)
open(OUT, 'w', encoding='utf8').write(txt)
print('wrote', OUT, len(lines()), 'lines')
