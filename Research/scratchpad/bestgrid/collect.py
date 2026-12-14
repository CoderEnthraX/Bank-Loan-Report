"""best_search.py results (best_<setup>_<tf>.json) -> best_settings.json: every replaced Pine input with its value for M5 / M15 / H1
as a Pine literal, plus the result rows for the README / report.
usage: python3 -I collect.py"""
import os, sys, json, re
HERE = os.path.dirname(os.path.abspath(__file__))
SP = '/tmp/claude-0/-home-user-Bank-Loan-Report/21ed2550-acec-5cf1-bf01-a24cbf22fe18/scratchpad'
PINE = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'TradingView', 'Auction_Retest_Sniper_SMC_Strategy.pine'))
sys.path.insert(0, SP + '/gold')
import greedy
import importlib.util as _iu
_sp = _iu.spec_from_file_location('sn_engine', SP + '/snr/engine.py'); E = _iu.module_from_spec(_sp); _sp.loader.exec_module(E)   # the Sniper engine (name clash with gold/engine.py)
TFS = (5, 15, 60)
KIND = {}; CONST = set()
for l in open(PINE, encoding='utf8'):
    m = re.match(r'^([A-Za-z_]\w*)\s*=\s*input\.(\w+)\(', l)
    if m and m.group(1) not in KIND: KIND[m.group(1)] = m.group(2)
    m = re.match(r'^([A-Z][A-Z0-9_]*)\s*=\s*"', l)          # string option constants (S_VWAP = "...")
    if m: CONST.add(m.group(1))
SHARED_MAXFILLS = 20                 # one input for every leg; the VWAP M5 search chose 20 and the other legs were searched without a cap


def lit(name, v):
    k = KIND[name]
    if k == 'bool': return 'true' if v else 'false'
    if k == 'int': return str(int(v))
    if k == 'float': return repr(float(v))
    if k == 'source': return v
    return v if v in CONST else '"%s"' % v


def load(setup, tf):
    return json.load(open('%s/tpr/best_%s_%d.json' % (SP, setup, tf)))


VAL = {}


def put(name, per_tf):
    VAL[name] = [lit(name, x) for x in per_tf]


# ---------------- VWAP retest (reference engine names = Pine names, except the noted ones)
VW = []
for tf in TFS:
    p = dict(greedy.defaults()); p.update(load('vw', tf)['best']); p['maxFills'] = SHARED_MAXFILLS; VW.append(p)
for k in ('structLen', 'brkLen', 'entryLen', 'retestBars', 'dispAtr', 'dispBodyPct', 'dispClosePct', 'momLen', 'momAtr', 'cmoMin', 'stopAtr',
          'stopLen', 'stopBufAtr', 'halfStopOn', 'halfStopAtr', 'biasNet', 'impBodyPct', 'halfOpenOut', 'halfStrict', 'halfCap', 'cooldownBars',
          'maxFills', 'dayStopR', 'fillBarStopR', 'legReset', 'atrLen', 'vwapFilter', 'slopeBars', 'slopeCross', 'minOpenBars', 'skipSunday',
          'deepOn', 'allowLong', 'allowShort', 'tp1R', 'tp2R', 'tp3R', 'tp4R'):
    put(k, [p[k] for p in VW])
put('rearmMode', ['REARM_KEEP' if p['rearmKeep'] else 'REARM_NEW' for p in VW])
put('stopMode', ['STOP_ATR' if p['stopMode'] == 'atr' else 'STOP_SWING' for p in VW])
put('entryMode', [{'model': 'E_MODEL', 'pct': 'E_PCT', 'market': 'E_MARKET'}[p['entryMode']] for p in VW])
put('exitAt', ['TP%d' % p['exitAt'] for p in VW])
put('vwapAnchor', ['Session'] * 3); put('vwapSrc', ['hlc3'] * 3)
for k in ('mv1On', 'mv2On', 'mv3On', 'noChase', 'lossBlock', 'chopOn', 'emaOn', 'minVwOn', 'maxVwOn', 'stopVwOn', 'touchVwOn', 'entVwOn', 'dayOn',
          'hoursOn', 'kzOn'):
    put(k, [p[k] for p in VW])
put('beOn', [False] * 3); put('svOn', [False] * 3)
# ---------------- Sniper (engine ints -> Pine option constants)
OPT = dict(mode=['SM_SNIPER', 'SM_AGGR', 'SM_BRK'], zone=['ZN_VWAP', 'ZN_BAND', 'ZN_ANY'], bandMode=['BM_SD', 'BM_PCT'], cvd=['CV_OFF', 'CV_ROLL', 'CV_SESS'],
           entry=['SE_CLOSE', 'SE_MID', 'SE_VWAP'], slMode=['SL_STRUCT', 'SL_ATR', 'SL_PTS', 'SL_PCT'], deltaSrc=['DS_LTF', 'DS_EST'])
SNMAP = dict(aggRatio='snAggRatio', absSens='snAbsSens', deltaSrc='snDeltaSrc', volLen='snVolLen', atrLen='snAtrLen', absLen='snAbsLen', divMin='snDivMin',
             wickPct='snWickPct', aggRelV='snAggRelV', aggBody='snAggBody', mode='snMode', expiry='snExpiry', zone='snZone', bandMode='snBandMode',
             bandMult='snBandMult', zoneAtr='snZoneAtr', maxDist='snMaxDist', cvd='snCvd', cvdLen='snCvdLen', slopeOn='snSlopeOn', slopeLen='snSlopeLen',
             cool='snCool', entry='snEntry', offset='snOffset', slMode='snSlMode', slAtr='snSlAtr', slPts='snSlPts', slPct='snSlPct', slBuf='snSlBuf',
             swingLen='snSwingLen', minRisk='snMinRisk', maxRisk='snMaxRisk')
SN = []
for tf in TFS:
    p = dict(E.DEF); p.update(load('sn', tf)['best']); SN.append(p)
for k, pn in SNMAP.items():
    put(pn, [OPT[k][int(p[k])] if k in OPT else (bool(p[k]) if KIND[pn] == 'bool' else p[k]) for p in SN])
put('snCustOn', [False] * 3)
# ---------------- SMC order block (twin names -> Pine names)
SMMAP = dict(obSwing='smSwing', obEq='smEq', obMinF='smMinF', obExp='smExp', msMain='smMain', msInt='smInt', msInn='smInn', msNone='smNone',
             msAft='smAft', msDisc='smDisc', msPct='smPct', msOld='smOld', msStr='smStr', msSwp='smSwp', obEnt='smEntIn', obStp='smStpIn',
             obBuf='smBuf', altMode='smAlt', inPivK='smPivK', pbBodyOn='smPbBody', pbBodyRef='smPbRef', pbSwp2='smPbSwp')
SMDEF = dict(obSwing=True, obEq=True, obMinF=0.0, obExp=0, msMain=True, msInt=False, msInn=False, msNone=False, msAft=True, msDisc=False,
             msPct=50.0, msOld=False, msStr=False, msSwp=True, obEnt='OB near edge', obStp='OB far edge', obBuf=0.0, altMode=False, inPivK=1,
             pbBodyOn=False, pbBodyRef=False, pbSwp2=False)
SM = []
for tf in TFS:
    p = dict(SMDEF); p.update(load('smc', tf)['best']); SM.append(p)
for k, pn in SMMAP.items():
    put(pn, [p[k] for p in SM])
put('smUnit', ['Price'] * 3); put('smSwTf', ['Auto - next timeframe up'] * 3)

# ---------------- results for the report
RES = {}
for s in ('vw', 'sn', 'smc'):
    for tf in TFS:
        j = load(s, tf); RES['%s_%d' % (s, tf)] = dict(best=j['best'], base=j['base'], best_m=j['best_m'])
hdr = ['v7.1 (this file, Auction_Retest_Sniper_SMC_Best_Strategy): BEST SETTINGS (AUTO), the first switch in the settings, on by',
       'default. It replaces the signal, stop, target, filter, day, hour and kill-zone settings of all three setups with the settings that',
       'gave the most TP4 hits on gold in 2021-2023 without a lower TP4 rate (checked on 2024 - Oct 2026): the M5 set on 1-7.5 minute',
       'charts, the M15 set on 10-37.5 minute charts, the H1 set above. It works for every Setups mode (one setup, all three one at a time,',
       'the true grid): each leg keeps its own best settings in every mode (mixing default and best legs never gave more TP4 hits). Exit at',
       'TP4 (2R), no stop moves, every day and hour, max 20 fills per day per leg. Risk, sizing, loss recovery, costs, news window,',
       'force-close and the display stay as you set them. Off = your own settings, exactly as v7.0.1. The table row SETTINGS shows the set.']
json.dump(dict(values=VAL, header=hdr, results=RES), open(os.path.join(HERE, 'best_settings.json'), 'w'), indent=1)
print(len(VAL), 'inputs')
for k, v in VAL.items():
    if len(set(v)) > 1: print('  %-14s %s' % (k, v))
