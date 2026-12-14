#!/usr/bin/env python3
"""Builds MetaTrader5/StrongObFvgGridEA.mq5 from MetaTrader5/AuctionRetestSniperSmcEA.mq5: the EA's execution, money management,
loss recovery, days / hours, partial profits, news and restart memory stay as they are; the VWAP retest, Sniper and SMC signal
engines (and the presets / accuracy filters) are replaced by the Strong Order Block + FVG engine with optional grid legs
(5m / 15m / 1h / 4h zones, each leg its own trade and magic number). Run: python3 -I build_ea.py"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
SRC = os.path.join(ROOT, 'MetaTrader5', 'AuctionRetestSniperSmcEA.mq5')
DST = os.path.join(ROOT, 'MetaTrader5', 'StrongObFvgGridEA.mq5')
TXT = os.path.join(ROOT, 'Research', 'scratchpad', 'StrongObFvgGridEA.txt')

s = open(SRC, encoding='utf8').read()


def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:120])
    s = s.replace(a, b)


def cut(start, end, new='', incl_end=True):
    """replace from the line starting with `start` up to (and incl.) the line starting with `end`"""
    global s
    i = s.index(start)
    assert s.count(start) == 1, start
    j = s.index(end, i)
    j = s.index('\n', j) + 1 if incl_end else j
    s = s[:i] + new + s[j:]


def func(sig, new=''):
    """replace a whole function body (from its signature line to the closing brace at column 0)"""
    global s
    assert s.count(sig) == 1, sig
    i = s.index(sig)
    i = s.rindex('\n', 0, i) + 1
    j = s.index('\n}\n', i) + 3
    s = s[:i] + new + s[j:]


# ---------------------------------------------------------------- header
HEADER = r'''//+------------------------------------------------------------------+
//| StrongObFvgGridEA.mq5 (v1.1): the Strong Order Block + FVG       |
//| setup in the full money framework of AuctionRetestSniperSmcEA     |
//| (v7.0). TradingView twin: Strong_OB_FVG_Grid_Strategy.pine.      |
//|                                                                  |
//| THE SETUP (bullish; bearish mirrored): candle 1 of the zone      |
//| timeframe is red, candle 2 keeps its low at or above candle 1's  |
//| low, candle 3's high breaks candle 2's high. The zone is candle  |
//| 1 (high to low), live from candle 3's close. After price taps    |
//| the zone, a displacement candle on the chart (body 60% of its    |
//| range, range 1 ATR or more) leaves a fair value gap whose candle |
//| 1 or 2 reached the zone and which stays above the zone's low:    |
//| a buy limit at the gap's edge (candle 3's low), the stop at the  |
//| zone's low. A close below the zone ends it. Optional EMA filters |
//| (the researched set per timeframe by default).                   |
//|                                                                  |
//| MODE. Single timeframe (default): one leg, the Zone timeframe    |
//| input (default the chart's own candles, magic + 0). One trade at |
//| a time: one leg trading the zones of every ticked timeframe (1m, |
//| 3m, 5m, 15m, 30m, 1h, 2h, 4h) at or above the chart's; the       |
//| newest zone's passing setup is the signal (magic + 0). True      |
//| grid: each ticked timeframe at or above the chart's is its own   |
//| leg, at most three: its own trade, loss recovery, money rules,   |
//| table and magic number (magic + the timeframe index: 0 1m, 1 3m, |
//| 2 5m, 3 15m, 4 30m, 5 1h, 6 2h, 7 4h; a hedging account).        |
//|                                                                  |
//| SAME SIGNALS AS THE TRADINGVIEW FILE: ProcessBar() decides every |
//| setup, fill, stop move and exit from closed bars only; the       |
//| execution copies those decisions into broker orders and never    |
//| feeds back into them. Zone-timeframe candles are read one closed |
//| candle back (no look-ahead), like the TradingView file.          |
//|                                                                  |
//| Differences from TradingView that come from the platform:        |
//|  - The broker's own candles (4h candles start at the broker's    |
//|    midnight; TradingView's follow the symbol's session).         |
//|  - The trading day is the broker's server midnight.              |
//|  - Charts are BID: with "Match bid-chart levels" on, buy limits  |
//|    and short stops/targets are shifted by the live spread.       |
//|  - Lot size, tick value and volume step come from the broker.    |
//|  - Partials close at market when price reaches the target.       |
//|  - The grid's legs hold their own trades (TradingView: one net   |
//|    position, so its legs trade in the same direction).           |
//|                                                                  |
//| Everything else (targets, stop moves, BE / salvage triggers,     |
//| partials, position size, loss recovery incl. Crooks A - X and    |
//| the money rules, streaks, monthly lock, restart memory,          |
//| force-close, weekend, news, days / hours / kill zones) is the    |
//| AuctionRetestSniperSmcEA's, unchanged. Money settings and time   |
//| filters are off by default.                                      |
//+------------------------------------------------------------------+
#property copyright "Strong Order Block + FVG"
#property version   "1.00"
#property description "Strong order block + FVG EA with optional grid legs (5m / 15m / 1h / 4h zones, each leg its own trade and magic number) and the full money settings of the Auction Retest EA."

'''
i = s.index('#include <Trade/Trade.mqh>')
s = HEADER + s[i:]

# ---------------------------------------------------------------- enums and inputs
cut('enum ENUM_ENTRY_MODE {', '                       ENTRY_MARKET = 2 };')
cut('enum ENUM_REARM {', '                      STOP_SWING = 1 };')
cut('enum ENUM_VW_UNIT {', '                   VWU_PRICE = 1 };')
cut('//--- v4.8 STRATEGY PRESETS', 'const bool   InpAddMine  = false;')

SOB_INPUTS = r'''//--- STRONG ORDER BLOCK + FVG inputs: the same names, order and defaults as the TradingView strategy
enum ENUM_SOB_MODE { SBM_ONE  = 0,  // Single timeframe (Zone timeframe below)
                     SBM_OTA  = 1,  // Ticked timeframes: one trade at a time
                     SBM_GRID = 2 };// Ticked timeframes: true grid (each its own trade)
enum ENUM_ZONE_TF { ZTF_CHART = 8,  // Chart timeframe
                    ZTF_M1    = 0,  // 1 minute
                    ZTF_M3    = 1,  // 3 minutes
                    ZTF_M5    = 2,  // 5 minutes
                    ZTF_M15   = 3,  // 15 minutes
                    ZTF_M30   = 4,  // 30 minutes
                    ZTF_H1    = 5,  // 1 hour
                    ZTF_H2    = 6,  // 2 hours
                    ZTF_H4    = 7 };// 4 hours
enum ENUM_SOB_FLT { SBF_RES = 0,    // Researched set per timeframe
                    SBF_CUS = 1,    // Custom (the switches below)
                    SBF_OFF = 2 };  // Off (every signal)
input group "ORDER BLOCK TIMEFRAMES AND GRID"
input ENUM_SOB_MODE InpMode  = SBM_ONE;   // Mode (one trade at a time = the newest passing setup of the ticked timeframes; true grid = a leg each, at most 3, hedging account)
input ENUM_ZONE_TF InpZoneTf = ZTF_CHART; // Zone timeframe (single timeframe mode; not below the chart's: 1h zones on M5, 4h zones on M15 researched)
input bool   InpG1      = false;  //   Ticked: 1m
input bool   InpG3      = false;  //   Ticked: 3m
input bool   InpG5      = true;   //   Ticked: 5m
input bool   InpG15     = true;   //   Ticked: 15m
input bool   InpG30     = false;  //   Ticked: 30m
input bool   InpG60     = true;   //   Ticked: 1h
input bool   InpG120    = false;  //   Ticked: 2h
input bool   InpG240    = false;  //   Ticked: 4h (a ticked timeframe below the chart's is not traded)
input int    InpMaxLive = 10;     // Live zones kept per timeframe (1 - 50; the oldest is dropped)
input int    InpMaxAge  = 120;    // Zone life until the first tap (its own candles, 1 - 1000)
input bool   InpAllowLong    = true;  // Longs
input bool   InpAllowShort   = true;  // Shorts

input group "EMA FILTERS"
input ENUM_SOB_FLT InpFltMode = SBF_RES; // Filter set (researched on gold 2021-2026; chart-timeframe zones use the set of that timeframe)
input bool   InpCObE    = true;   // Custom: price on the trade side of the zone timeframe's slow EMA
input bool   InpCObStk  = false;  // Custom: zone timeframe EMAs fast > 2 > 3 > slow with the trade
input bool   InpCEnE    = true;   // Custom: price on the trade side of the chart's slow EMA
input bool   InpCC3     = false;  // Custom: candle 3 of the zone closes in the trade direction
input double InpCDispMx = 0.0;    // Custom: max displacement candle (x ATR, 0 = off)
input int    InpELen1   = 20;     // EMA lengths: fast
input int    InpELen2   = 50;     // EMA lengths: 2
input int    InpELen3   = 100;    // EMA lengths: 3
input int    InpELen4   = 200;    // EMA lengths: slow

input group "ENTRY: DISPLACEMENT FVG ON THE CHART TIMEFRAME"
input double InpBodyMin = 60.0;   // Displacement candle: min body (% of its range)
input double InpDispMin = 1.0;    // Displacement candle: min range (x ATR)
input int    InpAtrLen  = 14;     // ATR length (Wilder / RMA)
input double InpWinOb   = 2.0;    // Window after the tap and order life (zone candles: 2 = 2 hours for 1h zones)

input group "DAILY LIMITS AND COOLDOWN"
input int    InpCooldown     = 1;     // Cooldown after exit (bars; 0 and 1: never on the exit bar)
input int    InpMaxFills     = 10;    // Max fills per day (each leg)
input double InpDayStopR     = 0.0;   // Daily stop (R lost, 0 = off)
input bool   InpFillBarStopR = false; // Count fill-bar stops in daily stop

'''
cut('//--- ENGINE inputs: same names', 'input double InpEntryPct', SOB_INPUTS)
cut('input group "ACCURACY FILTERS', 'input double InpEntVwAtr')
s = s.replace('\n\n\ninput group "DAYS AND HOURS', '\n\ninput group "DAYS AND HOURS')

# neutral defaults: time filters, costs, force-close / news and the loss recovery off; targets like the TradingView strategy
for a, b in [('input double InpTp1R = 0.6;  // TP1 (R)', 'input double InpTp1R = 0.5;  // TP1 (R)'),
             ('input ENUM_EXIT_AT InpExitAt = EXIT_TP1; // Final exit at', 'input ENUM_EXIT_AT InpExitAt = EXIT_TP4; // Final exit at'),
             ('input bool   InpDayOn     = true;  // Trade only on the ticked days', 'input bool   InpDayOn     = false; // Trade only on the ticked days'),
             ('input bool   InpHoursOn   = true;  // Trade only between', 'input bool   InpHoursOn   = false; // Trade only between'),
             ('input bool   InpKzOn      = true;  // Trade only in kill zones', 'input bool   InpKzOn      = false; // Trade only in kill zones'),
             ('input double InpSpread   = 0.16;   // Spread for sizing and earn-back (price, like TradingView\'s Spread; 0 = the live spread)',
              'input double InpSpread   = 0.0;    // Spread for sizing and earn-back (price, like TradingView\'s Spread; 0 = the live spread)'),
             ('input double InpCommLot  = 7.0;    // Commission per lot, round trip (sizing / earn-back; FxPro gold: 7)',
              'input double InpCommLot  = 0.0;    // Commission per lot, round trip (sizing / earn-back; FxPro gold: 7)'),
             ('input bool   InpEarnBack = true;   // Extend targets', 'input bool   InpEarnBack = false;  // Extend targets'),
             ('input bool   InpFcOn      = true;  // Force-close', 'input bool   InpFcOn      = false; // Force-close'),
             ('input bool   InpWeekendOn = true;  // Close open trades', 'input bool   InpWeekendOn = false; // Close open trades'),
             ('input bool   InpDNewsOn   = true;  // Daily news window', 'input bool   InpDNewsOn   = false; // Daily news window'),
             ('input ENUM_REC InpRec    = REC_CRC; // Loss recovery', 'input ENUM_REC InpRec    = REC_OFF; // Loss recovery'),
             ('input long   InpMagic    = 240611; // Magic number', 'input long   InpMagic    = 260614; // Magic number (grid: + 0 / 1 / 2 / 3 for the 5m / 15m / 1h / 4h leg)'),
             ('input int    InpWarmBars = 5000;   // Bars used to warm up the engine (VWAP / ATR / counters / SMC structure / state)',
              'input int    InpWarmBars = 5000;   // Bars used to warm up the engine (ATR / EMAs / zones / counters / state)')]:
    rep(a, b)

# setups, Sniper, SMC inputs and their enums
s = re.sub(r'\n\n\n+(input group "TARGETS)', r'\n\n\1', s)

# display: the chart's slow EMA line in place of the VWAP line, and the zones
cut('input bool   InpVwapShow  = true;', 'input int    InpVwapBars  = 1500;', r'''input bool   InpZoneShow  = true;              // Draw the zones (a live zone reaches the latest bar)
input color  InpZoneBull  = C'178,223,219';    //   bullish zone color
input color  InpZoneBear  = C'255,205,210';    //   bearish zone color
input bool   InpZoneKeep  = false;             //   keep ended zones on the chart
input bool   InpEmaShow   = false;             // Show the chart's slow EMA (the EMA filter's)
input color  InpEmaColor  = C'149,152,161';    //   EMA color
input int    InpEmaWidth  = 1;                 //   EMA line width (1-5)
input int    InpEmaBars   = 1500;              //   bars of EMA drawn (50-20000; older parts are removed)
''')
rep('#define  SN_RING 256\n', '')

# the SMC engine (structs, class and methods)
cut('//=== v7.0 SMC ORDER BLOCK + FVG (setup 3): the engine', 'void CSmc::Bar(long b, int s, int &sig, double &ent, double &stp)', incl_end=True)
# the cut above stopped at the signature line of CSmc::Bar; drop its body
i = s.index('{', s.index('#define  MM_MAX 200'))
j = s.index('\n}\n', i) + 3
assert 'class CLeg' not in s[i:j]
s = s[:i] + s[j:]
rep('#define  MM_MAX 200\n', '''#define  MM_MAX 200

//--- a strong order block zone of the leg's zone timeframe
struct SSbZn
{
   int      k;        // the leg's zone timeframe (j) it belongs to
   int      dir;      // 1 bullish, -1 bearish
   double   top;      // candle 1 high
   double   bot;      // candle 1 low
   datetime tEnd;     // untapped: ends at this time (candle 3 open + (life + 1) candles)
   long     tap;      // bar index of the first tap (-1 = none yet)
   long     winEnd;   // after the tap: the setup window ends at this bar index
   bool     c3w;      // candle 3 closed in the zone's direction
   string   bx;       // its rectangle ("" = not drawn)
};
''')

# ---------------------------------------------------------------- class members
REMOVE = set('''cumPV cumPV2 cumW cumP cumP2 cumN vwBars sessN vwHist bullN bearN prevNet havePrev sesO sesH sesL pdH pdL haveSes havePd
gSrcV gSrcO gSrcM smc smSig smEnt smStp snDl snTv snRv snVw snTrSum snAtrV snTrN snCvdS snBullArm snBearArm snLastSig snBullLo snBullHi
snBearLo snBearHi snBullBox snBearBox snBoxSeq snSig snEnt snStp vxSide vxN tchL tchS hK hC hSum hNum hE lastAnchorKey trSkip
gpStructLen gpBrkLen gpEntryLen gpRetestBars gpDispAtr gpBodyPct gpClosePct gpMomLen gpMomAtr gpCmoMin gpRearm gpStopMode gpStopAtr
gpStopLen gpStopBufAtr gpHalfStop gpHalfStopAtr gpBiasNet gpImpBody gpHalfOpenOut gpHalfStrict gpHalfCap gpLegReset gpVwapFilter
gpSlopeBars gpSlopeCross gpMinOpenBars gpSkipSunday gpDeepOn gpDeepFar gpVwapAnchor gpVwapSrc gpEntryMode gpEntryPct gpNoChase
gpNoChaseSig gpLossBlock gpMinVwOn gpMinVwAtr gpMaxVwOn gpMaxVwDist gpMaxVwUnit gpStopVwOn gpStopVwBuf gpTouchVwOn gpTouchVwN
gpEntVwOn gpEntVwAtr gpChopOn gpChopMax gpEmaOn gpEmaMax gpHrIst gpTfOk gpTf'''.split())
ci = s.index('class CLeg\n{')
ce = s.index('\n};\n', ci)
body = s[ci:ce].split('\n')
out = []
for ln in body:
    m = re.match(r'^   (?:[A-Za-z_][A-Za-z_0-9]*)\s+([A-Za-z_][A-Za-z_0-9]*)(\[[^\]]*\])?;', ln)
    if m and m.group(1) in REMOVE:
        continue
    out.append(ln)
s = s[:ci] + '\n'.join(out) + s[ce:]
# comment lines left over from removed members
for a in ['   // 6 stop beyond the VWAP, 7 VWAP touched recently, 8 entry too close to the VWAP\n',
          '   // optional filters: VWAP crosses of this VWAP period; 1-hour (UTC) candles built from the bars and their EMA20\n',
          '   // ENGINE state (names as in the Pine engine)\n']:
    if s.count(a) == 1:
        s = s.replace(a, '   // ENGINE state (names as in the Pine engine)\n' if 'ENGINE' in a else '')
rep('   bool trMkt;   // v6.1: the setup enters at market (a Sniper signal at its close)\n   int trSrc;   // v6.1: the setup\'s source: 1 VWAP retest, 2 Sniper, 3 SMC order block (v7.0)\n',
    '   bool trMkt;   // the setup enters at market (never: the order block setups wait with a limit)\n   int trSrc;   // the setup\'s source: the zone timeframe index + 1 (1 = 1m ... 8 = 4h, 9 = the chart\'s)\n')
rep('   int gLeg;   // 0 = the VWAP retest leg (or the only one), 1 = the Sniper leg, 2 = the SMC order block leg of the true grid\n',
    '''   int gLeg;   // the leg's slot (0 = the first or only leg)
   int gZi;    // the leg's zone timeframe: 0 1m, 1 3m, 2 5m, 3 15m, 4 30m, 5 1h, 6 2h, 7 4h, 8 the chart's own, 9 the ticked set (one at a time)
   int gZm;    // the zone timeframes the leg trades (one bit per index)
   int gMagOff;   // magic number offset (grid: the zone timeframe index; else 0)
   // STRONG ORDER BLOCK engine of this leg: per zone timeframe j < sbN
   int sbN;    // zone timeframes of this leg
   int sbZi[9];   // its index (0 1m ... 8 the chart's)
   ENUM_TIMEFRAMES sbTf[9];   // zone timeframe
   int sbSec[9];   // its seconds
   int sbWin[9];   // the window after the tap and the limit's life (chart bars)
   bool sbFoe[9];
   bool sbFst[9];
   bool sbFen[9];
   bool sbFc3[9];
   double sbFdm[9];   // filters: zone slow EMA side, zone EMA stack, chart slow EMA side, candle 3 with the trade, max displacement (x ATR)
   SSbZn sbZ[];   // live zones of all its timeframes, oldest first
   datetime sbC3T[9];   // open time of the last zone-timeframe candle 3 read
   double sbE[36];
   double sbES[36];
   int sbEN[9];
   datetime sbET[9];   // zone-timeframe EMAs (j * 4 + fast, 2, 3, slow), their SMA seed sums, candles folded, the last folded candle's open time
   int sbK;    // the zone timeframe (j) of this bar's signal
   int trWin;  // the armed setup's window (chart bars)
   double sbCE;
   double sbCES;
   int sbCEN;   // the chart's slow EMA, its seed sum, bars folded
   int sbSig;
   double sbEnt;
   double sbStp;   // this bar's signal (1 long, -1 short, 0 none), its entry (the gap's edge) and stop (the zone's far edge)
   int sbSigN;
   int sbPassN;   // setups found / passed the filters
   long sbBoxSeq;   // zone rectangles drawn (names)
''')
rep('   int evCancel;   // 0 none, 1 expired, 2 replaced, 3 no order block (SMC)\n', '   int evCancel;   // 0 none, 1 expired, 2 replaced\n')
rep('   int gVwN;   // VWAP line: the previous bar and its VWAP, the oldest bar drawn, bars kept\n',
    '   int gVwN;   // slow EMA line: the previous bar and its EMA, the oldest bar drawn, bars kept\n')
# method declarations
for a in ['   double SnVol(ENUM_TIMEFRAMES tf, int s);\n', '   ENUM_TIMEFRAMES SnLtf();\n', '   bool SnIntra(datetime t, double &bv, double &sv);\n',
          '   double SnSum(const double &r[], int n);\n', '   void SnZoneDraw(long &id, datetime t, double hi, double lo, bool bull);\n',
          '   void SnReset();\n', '   void SnBar(int s, datetime t, double o, double h, double l, double c, double vwap, double vwSd, bool newAnchor);\n',
          '   string PresetName();\n', '   string FltTxt();\n']:
    rep(a, '')
rep('   void ProcessBar(int s);\n', '''   void SbSetup();
   void SbEmaTo(int j, datetime c3t);
   void SbCEFold(double v);
   int SbStack(int j);
   void SbNew(int j, int d, double top, double bot, datetime t1c, datetime c3t, bool c3w, datetime tNow);
   void SbEnd(int i, datetime tNow);
   void SobBar(int s, datetime t, double h, double l, double c, double atrP, bool haveAtrP);
   void ProcessBar(int s);
''')
rep('   void PresetApply();\n', '   void InputsApply();\n')

# constructor: drop the removed members' lines, add the new ones
ki = s.index('CLeg::CLeg()\n{')
ke = s.index('\n}\n', ki)
kb = []
for ln in s[ki:ke].split('\n'):
    m = re.match(r'^   ([A-Za-z_][A-Za-z_0-9]*)\s*=', ln)
    if m and m.group(1) in REMOVE:
        continue
    m = re.match(r'^   ArrayInitialize\(([A-Za-z_0-9]+),', ln)
    if m and m.group(1) in REMOVE:
        continue
    kb.append(ln)
kb.append('''   gZi = 8;
   gZm = 1 << 8;
   gMagOff = 0;
   sbN = 0;
   for(int j = 0; j < 9; j++)
   {
      sbZi[j] = -1; sbTf[j] = PERIOD_CURRENT; sbSec[j] = 0; sbWin[j] = 1;
      sbFoe[j] = false; sbFst[j] = false; sbFen[j] = false; sbFc3[j] = false; sbFdm[j] = 0;
      sbC3T[j] = 0; sbEN[j] = 0; sbET[j] = 0;
   }
   ArrayInitialize(sbE, 0.0);
   ArrayInitialize(sbES, 0.0);
   sbK = -1;
   trWin = 1;
   sbCE = 0;
   sbCES = 0;
   sbCEN = 0;
   sbSig = 0;
   sbEnt = 0;
   sbStp = 0;
   sbSigN = 0;
   sbPassN = 0;
   sbBoxSeq = 0;''')
s = s[:ki] + '\n'.join(kb) + s[ke:]
rep('   gMagic = InpMagic; gPfx = "ARM_";\n', '   gMagic = InpMagic; gPfx = "SOB0_";\n')

# the Sniper state comment and functions
rep('//--- v6.1 VWAP Orderflow Sniper state (the same steps as the TradingView file; per bar values kept in rings of the last SN_RING bars)\n', '')
i = s.index('//=== v6.1 VWAP ORDERFLOW SNIPER (same as the TradingView file)')
j = s.index('void CLeg::ProcessBar(int s)')
j = s.rindex('\n', 0, j - 1) + 1
s = s[:i] + s[j:]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_ea2.py'), encoding='utf8').read())
open(DST, 'w', encoding='utf8').write(s)
open(TXT, 'w', encoding='utf8').write(s)
print('wrote', DST, 'and', TXT, s.count(chr(10)), 'lines')
