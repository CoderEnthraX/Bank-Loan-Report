#!/usr/bin/env python3
"""Build MetaTrader5/AuctionRetestSniperSmcBestEA.mq5 (v7.1) from AuctionRetestSniperSmcEA.mq5 (v7.0).

Adds the BEST SETTINGS (AUTO) switch (InpBestOn, on by default). With it on, the signal, stop, target, filter, day,
hour and kill-zone settings of all three legs take the researched values of best_settings.json: the M5 set on charts
up to 7.5 minutes, the M15 set up to 37.5 minutes, the H1 set above (the Pine v7.1 rule). Off = v7.0 exactly.
  - VWAP retest leg: the gp* working values (CLeg::PresetApply) are overwritten at the end of PresetApply.
  - Sniper / SMC legs and the BE / salvage switches read their inputs directly: each such input X is renamed XIn and a
    global X (same type) is set from XIn, or from the best value, at the start of OnInit, before any leg starts.
Run: python3 -I build_best_ea.py
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC = os.path.join(ROOT, 'MetaTrader5', 'AuctionRetestSniperSmcEA.mq5')
DST = os.path.join(ROOT, 'MetaTrader5', 'AuctionRetestSniperSmcBestEA.mq5')
VALS = json.load(open(os.path.join(HERE, 'best_settings.json')))['values']

# Pine name -> ('gp', EA working variable) or ('inp', EA input name)
GP = {'structLen': 'StructLen', 'brkLen': 'BrkLen', 'entryLen': 'EntryLen', 'retestBars': 'RetestBars',
      'dispAtr': 'DispAtr', 'dispBodyPct': 'BodyPct', 'dispClosePct': 'ClosePct', 'momLen': 'MomLen',
      'momAtr': 'MomAtr', 'cmoMin': 'CmoMin', 'stopAtr': 'StopAtr', 'stopLen': 'StopLen', 'stopBufAtr': 'StopBufAtr',
      'halfStopOn': 'HalfStop', 'halfStopAtr': 'HalfStopAtr', 'biasNet': 'BiasNet', 'impBodyPct': 'ImpBody',
      'halfOpenOut': 'HalfOpenOut', 'halfStrict': 'HalfStrict', 'halfCap': 'HalfCap', 'cooldownBars': 'Cooldown',
      'maxFills': 'MaxFills', 'dayStopR': 'DayStopR', 'fillBarStopR': 'FillBarStopR', 'legReset': 'LegReset',
      'atrLen': 'AtrLen', 'vwapFilter': 'VwapFilter', 'slopeBars': 'SlopeBars', 'slopeCross': 'SlopeCross',
      'minOpenBars': 'MinOpenBars', 'skipSunday': 'SkipSunday', 'deepOn': 'DeepOn', 'allowLong': 'AllowLong',
      'allowShort': 'AllowShort', 'tp1R': 'Tp1R', 'tp2R': 'Tp2R', 'tp3R': 'Tp3R', 'tp4R': 'Tp4R',
      'rearmMode': 'Rearm', 'stopMode': 'StopMode', 'entryMode': 'EntryMode', 'exitAt': 'ExitAt',
      'vwapAnchor': 'VwapAnchor', 'vwapSrc': 'VwapSrc', 'mv1On': 'Mv1On', 'mv2On': 'Mv2On', 'mv3On': 'Mv3On',
      'noChase': 'NoChase', 'lossBlock': 'LossBlock', 'chopOn': 'ChopOn', 'emaOn': 'EmaOn', 'minVwOn': 'MinVwOn',
      'maxVwOn': 'MaxVwOn', 'stopVwOn': 'StopVwOn', 'touchVwOn': 'TouchVwOn', 'entVwOn': 'EntVwOn',
      'dayOn': 'DayOn', 'hoursOn': 'HoursOn', 'kzOn': 'KzOn'}
INP = {'beOn': 'BeOn', 'svOn': 'SvOn',
       'snAggRatio': 'SnAggRatio', 'snAbsSens': 'SnAbsSens', 'snDeltaSrc': 'SnDelta', 'snVolLen': 'SnVolLen',
       'snAtrLen': 'SnAtrLen', 'snAbsLen': 'SnAbsLen', 'snDivMin': 'SnDivMin', 'snWickPct': 'SnWickPct',
       'snAggRelV': 'SnAggRelV', 'snAggBody': 'SnAggBody', 'snMode': 'SnMode', 'snExpiry': 'SnExpiry',
       'snZone': 'SnZone', 'snBandMode': 'SnBandMode', 'snBandMult': 'SnBandMult', 'snZoneAtr': 'SnZoneAtr',
       'snMaxDist': 'SnMaxDist', 'snCvd': 'SnCvd', 'snCvdLen': 'SnCvdLen', 'snSlopeOn': 'SnSlopeOn',
       'snSlopeLen': 'SnSlopeLen', 'snCool': 'SnCool', 'snEntry': 'SnEntry', 'snOffset': 'SnOffset',
       'snSlMode': 'SnSlMode', 'snSlAtr': 'SnSlAtr', 'snSlPts': 'SnSlPts', 'snSlPct': 'SnSlPct', 'snSlBuf': 'SnSlBuf',
       'snSwingLen': 'SnSwingLen', 'snMinRisk': 'SnMinRisk', 'snMaxRisk': 'SnMaxRisk', 'snCustOn': 'SnCustOn',
       'smSwing': 'SmSwing', 'smEq': 'SmEq', 'smMinF': 'SmMinF', 'smExp': 'SmExp', 'smMain': 'SmMain', 'smInt': 'SmInt',
       'smInn': 'SmInn', 'smNone': 'SmNone', 'smAft': 'SmAft', 'smDisc': 'SmDisc', 'smPct': 'SmPct', 'smOld': 'SmOld',
       'smStr': 'SmStr', 'smSwp': 'SmSwp', 'smEntIn': 'SmEnt', 'smStpIn': 'SmStp', 'smBuf': 'SmBuf', 'smAlt': 'SmAlt',
       'smPivK': 'SmPivK', 'smPbBody': 'SmPbBody', 'smPbRef': 'SmPbRef', 'smPbSwp': 'SmPbSwp', 'smUnit': 'SmUnit',
       'smSwTf': 'SmHtf'}
ENUM = {'REARM_KEEP': 'REARM_KEEP', 'STOP_ATR': 'STOP_ATR', 'E_MODEL': 'ENTRY_MODEL', '"TP4"': 'EXIT_TP4',
        '"Session"': 'VW_SESSION', 'hlc3': 'PRICE_TYPICAL', 'DS_LTF': 'SNDS_LTF', 'SM_SNIPER': 'SNM_SNIPER',
        'SM_AGGR': 'SNM_AGGR', 'SM_BRK': 'SNM_BRK', 'ZN_VWAP': 'SNZ_VWAP', 'ZN_BAND': 'SNZ_BAND', 'ZN_ANY': 'SNZ_ANY',
        'BM_SD': 'SNB_SD', 'CV_OFF': 'SNC_OFF', 'CV_ROLL': 'SNC_ROLL', 'CV_SESS': 'SNC_SESS', 'SE_CLOSE': 'SNE_CLOSE',
        'SL_STRUCT': 'SNS_STRUCT', 'SL_ATR': 'SNS_ATR', 'SL_PTS': 'SNS_PTS', 'SL_PCT': 'SNS_PCT',
        '"OB near edge"': 'SME_OB', '"OB far edge"': 'SMS_OB', '"Price"': 'SMU_PRICE',
        '"Auto - next timeframe up"': 'SMH_AUTO'}
missing = set(VALS) - set(GP) - set(INP)
assert not missing, missing

src = open(SRC, encoding='utf-8').read()
lines = src.split('\n')
assert lines[-1] == '' or True


def lit(v, typ):
    if v in ENUM:
        return ENUM[v]
    if v in ('true', 'false'):
        assert typ == 'bool', (v, typ)
        return v
    assert re.fullmatch(r'-?\d+(\.\d+)?', v), v
    if typ == 'double' and '.' not in v:
        v += '.0'
    if typ == 'int':
        assert '.' not in v or float(v) == int(float(v)), v
        v = str(int(float(v)))
    return v


def pick(vals, typ):
    a, b, c = (lit(x, typ) for x in vals)
    if a == b == c:
        return a
    if b == c:
        return '(bt == 0 ? %s : %s)' % (a, b)
    if a == b:
        return '(bt == 2 ? %s : %s)' % (c, a)
    return '(bt == 0 ? %s : bt == 1 ? %s : %s)' % (a, b, c)


# --- input declarations (type, default) by name
inp_re = re.compile(r'^input\s+(\w+)\s+(Inp\w+)\s*=\s*([^;]+);')
inputs = {}
for i, l in enumerate(lines):
    m = inp_re.match(l)
    if m:
        inputs[m.group(2)] = (m.group(1), m.group(3).strip(), i)
# gp declarations
gptype = {}
for m in re.finditer(r'^   (\w+) (gp\w+);', src, re.M):
    gptype[m.group(2)] = m.group(1)

# 1) direct-use inputs -> XIn + global X
conv = []
for p, e in INP.items():
    name = 'Inp' + e
    typ, dflt, i = inputs[name]
    conv.append((name, typ, p))
    l = lines[i]
    new = re.sub(r'\b%s\b' % name, name + 'In', l, count=1)
    lines[i] = new + '\n' + '%s %s;' % (typ, name)
src = '\n'.join(lines)

# 2) the switch: first input group of the EA
head = ('input group "BEST SETTINGS (AUTO)"\n'
        'input bool   InpBestOn    = true;  // Best settings for TP4 (auto by chart timeframe: M5 set up to 7.5 min, M15 set up to 37.5 min, H1 set above)\n'
        'int BestTf() { int s = PeriodSeconds(_Period); return s <= 450 ? 0 : s <= 2250 ? 1 : 2; }   // v7.1: the best-settings set of this chart\n'
        'string BestTxt() { return !InpBestOn ? "your settings" : BestTf() == 0 ? "best M5 set" : BestTf() == 1 ? "best M15 set" : "best H1 set"; }\n\n')
anchor = 'input group "SETUPS AND VWAP ORDERFLOW SNIPER"'
assert src.count(anchor) == 1
src = src.replace(anchor, head + anchor)

# 3) the global inputs set at the start of OnInit
body = ['//--- v7.1: the Sniper / SMC / BE / salvage inputs the legs read: yours, or the best set of this chart (BEST SETTINGS on)',
        'void BestInputs()', '{', '   int  bt = BestTf();', '   bool b = InpBestOn;']
for name, typ, p in conv:
    body.append('   %s = b ? %s : %sIn;' % (name, pick(VALS[p], typ), name))
body.append('}')
fn = '\n'.join(body) + '\n\n'
oi = 'int OnInit()\n{\n'
assert src.count(oi) == 1
src = src.replace(oi, fn + oi + '   BestInputs();\n')

# 4) the VWAP retest leg's working values at the end of PresetApply
gpl = ['   if(!InpBestOn) return;                             // v7.1 BEST SETTINGS: the researched set of this chart timeframe',
       '   int bt = BestTf();']
for p, e in GP.items():
    g = 'gp' + e
    typ = gptype[g]
    gpl.append('   %s = %s;' % (g, pick(VALS[p], typ)))
tail = '   gpTfOk = pc || (int)_Period == gpTf;\n}\n'
assert src.count(tail) == 1
src = src.replace(tail, '   gpTfOk = pc || (int)_Period == gpTf;\n' + '\n'.join(gpl) + '\n}\n')

# 5) display: version + SETTINGS row
src = src.replace('"EA v7.0 | "', '"EA v7.1 | "')
dr = '   TblAdd("DATA RANGE",'
assert src.count(dr) == 1
src = src.replace(dr, '   TblAdd("SETTINGS", BestTxt(), InpBestOn ? posC : white, cell);\n' + dr)
src = src.replace('#property version   "7.00"', '#property version   "7.10"')
src = src.replace('| AuctionRetestSniperSmcEA.mq5 (v7.0, from AuctionRetestSniperEA   |',
                  '| AuctionRetestSniperSmcBestEA.mq5 (v7.1, from the v7.0 EA): v7.0 + |\n'
                  '//| BEST SETTINGS (AUTO): the TP4 best set of each chart timeframe   |\n'
                  '//| (M5 / M15 / H1), on by default; off = v7.0 exactly.              |\n'
                  '//| v7.0 notes: AuctionRetestSniperSmcEA.mq5 (from AuctionRetestSniperEA |')
src = src.replace('Auction_Retest_Sniper_SMC_Strategy.pine (v7.0).                  |',
                  'Auction_Retest_Sniper_SMC_Best_Strategy.pine (v7.1).             |')
open(DST, 'w', encoding='utf-8').write(src)
print('wrote', DST, 'converted inputs', len(conv), 'gp lines', len(GP))
