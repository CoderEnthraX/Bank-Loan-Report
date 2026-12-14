#!/usr/bin/env python3
"""Build TradingView/Strong_OB_FVG_Grid_Strategy.pine: the Strong Order Block + FVG signal inside the execution / money framework of
Auction_Retest_Sniper_SMC_Strategy.pine (targets, stop moves, partials, sizing, costs, days and hours, kill zones, streaks, monthly lock,
force-close / news, loss recovery, money rules, true grid). The framework's code is copied unchanged; only the three setups' engines and
their inputs are replaced by the strong order block engine, and the money settings default to off.
Run: python3 -I build_grid.py   (also writes Research/scratchpad/Strong_OB_FVG_Grid_Strategy.txt)"""
import os, re

H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(H, '..', '..', '..'))
SRC = os.path.join(ROOT, 'TradingView', 'Auction_Retest_Sniper_SMC_Strategy.pine')
L = open(SRC, encoding='utf-8').read().split('\n')


def find(s, start=0, exact=False):
    for i in range(start, len(L)):
        if (L[i] == s) if exact else (s in L[i]):
            return i
    raise SystemExit('anchor not found: ' + s)


def block(a, b):          # lines a .. b-1
    return L[a:b]


HEADER = r'''// ═══════════════════════════════════════════════════════════════════════════════════════
//  STRONG ORDER BLOCK + FVG STRATEGY [GRID] — v1.1
//
//  SIGNAL. STRONG ORDER BLOCK on 1m / 3m / 5m / 15m / 30m / 1h / 2h / 4h or the chart's own timeframe (bullish; bearish mirrored): candle 1 red = the zone
//  (its high - low), candle 2 does NOT sweep candle 1 (low 2 >= low 1), candle 3's high above candle 2's high (candle 3 may close inside
//  candle 2). The zone is live from the close of candle 3 (each timeframe is read one closed candle back: no repainting). On the chart
//  timeframe price taps the zone, then within the window (2 zone candles) a displacement FVG leaves it: c1 c2 c3 with low 3 > high 1,
//  c2 green with a body >= 60% of its range and a range >= 1 ATR, starting in the zone and staying above its low. Limit at low 3 (the FVG
//  edge), stop at the zone's low; the limit lives for the same window. A chart close below the zone's low first, or no FVG in the window,
//  ends the zone. EMA filters: the researched set per timeframe (see EMA FILTERS), custom switches or off.
//
//  MODE. Single timeframe (default): one leg, the zones of "Zone Timeframe" (default: the chart's own timeframe; a higher one gives
//  entries on the chart below it, e.g. 1h zones on a 5m chart = the researched model). One trade at a time: one leg trading the zones of
//  every ticked timeframe (1m 3m 5m 15m 30m 1h 2h 4h) at or above the chart's; the newest zone's passing setup is the signal (the old
//  Strong_OB_FVG_Strategy = a 15m chart with 1h + 4h ticked). True grid: every ticked timeframe at or above the chart's trades as its own
//  leg, with its own trade, loss recovery and money rules (at most 3 legs, the lowest ticked first). TradingView holds one net position, so
//  the legs trade in the same direction at one time (a leg's signal against another leg's open trade or working order is skipped); the EA
//  trades both directions on a hedging account.
//
//  EVERYTHING ELSE is the execution of Auction_Retest_Sniper_SMC_Strategy (v7.0.1), unchanged: targets TP1 - TP4 and the final exit,
//  stop moves, BE / salvage triggers, partial profits, position size (fixed $, lots, % of equity; risk or profit), hard cap, leverage and
//  lots, spread and commission, days and hours, kill zones, streak stops and pauses, monthly profit lock and restart, force-close /
//  weekend / news windows, loss recovery (Crooks A - X and the rest), money rules (Kelly, 1-3-2-6, equity filter, drawdown cut, cooling-off,
//  Combos 1 - 5). They are all OFF by default (every day and hour, exit at TP4 = 2R, no recovery, no costs): switch on what you use.
//  The engine decides every fill, stop move and exit from the chart's bars; the execution copies it into orders (the table shows where
//  TradingView's fill simulator differs). The same as the MT5 EA StrongObFvgGridEA.
//
//  RESEARCH (gold, Jan 2021 - Oct 2026, minute data, signals only, no money rules): 1h zones with 5m entries 67 / 51 / 42 / 35% TP1 - TP4
//  (0.5 / 1 / 1.5 / 2R); researched filter 70 / 54 / 46 / 40%. 4h zones with 15m entries 68 / 53 / 43 / 35%; filtered 74 / 63 / 50 / 43%.
//  5m / 15m zones (1m entries): no edge. Zones traded on their own timeframe were not researched. Random entry: 66.7 / 50 / 40 / 33.3%.
//  Past results; the filters were chosen after seeing the data.
//
//  COSTS: TradingView only charges what is set in Settings -> Properties -> Commission. With spread / commission set in SPREAD AND
//  COMMISSION, enter the value shown in the table row "SET PROPERTIES COMMISSION". LEVERAGE: the "Leverage" input (TradingView's own margin
//  check is off: margin 0 in Properties).
// ═══════════════════════════════════════════════════════════════════════════════════════'''

INPUTS = r'''// ── ORDER BLOCK TIMEFRAMES AND GRID ──
GRP_Z  = "ORDER BLOCK TIMEFRAMES AND GRID"
Z_CH   = "Chart timeframe"
Z_1    = "1m"
Z_3    = "3m"
Z_5    = "5m"
Z_15   = "15m"
Z_30   = "30m"
Z_60   = "1h"
Z_120  = "2h"
Z_240  = "4h"
M_ONE  = "Single timeframe (Zone Timeframe below)"
M_OTA  = "Ticked timeframes: one trade at a time"
M_GRID = "Ticked timeframes: true grid (each its own trade)"
modeIn    = input.string(M_ONE, "Mode", options = [M_ONE, M_OTA, M_GRID], group = GRP_Z, tooltip = "Single timeframe (default): one leg, the zones of 'Zone Timeframe'. One trade at a time: one leg that trades the zones of every ticked timeframe at or above the chart's; on each bar the newest zone's setup that passed the filters is the signal, a newer signal replaces a waiting limit, and nothing new is armed while a trade is open (the old Strong_OB_FVG_Strategy: on a 15m chart tick 1h + 4h). True grid: every ticked timeframe at or above the chart's is its own leg with its own trade, loss recovery and money rules (at most 3 legs, the lowest ticked first; TradingView: the legs trade in the same direction at one time).")
zoneTfIn  = input.string(Z_CH, "Zone Timeframe (single timeframe mode)", options = [Z_CH, Z_1, Z_3, Z_5, Z_15, Z_30, Z_60, Z_120, Z_240], group = GRP_Z, tooltip = "Single timeframe mode: the one timeframe whose strong order blocks are traded. Chart timeframe (default) = the chart's own candles. A higher timeframe gives entries on the chart below it (researched: 1h zones on a 5m chart, 4h zones on a 15m chart). It cannot be lower than the chart's.")
g1        = input.bool(false, "Ticked: 1m", group = GRP_Z)
g3        = input.bool(false, "Ticked: 3m", group = GRP_Z)
g5        = input.bool(true, "Ticked: 5m", group = GRP_Z)
g15       = input.bool(true, "Ticked: 15m", group = GRP_Z, tooltip = "The ticked timeframes (one trade at a time and true grid modes). A ticked timeframe is traded when it is at or above the chart's timeframe.")
g30       = input.bool(false, "Ticked: 30m", group = GRP_Z)
g60       = input.bool(true, "Ticked: 1h", group = GRP_Z)
g120      = input.bool(false, "Ticked: 2h", group = GRP_Z)
g240      = input.bool(false, "Ticked: 4h", group = GRP_Z, tooltip = "1m, 3m, 30m and 2h zones were not researched; they use the 5m / 15m filter set.")
maxLive   = input.int(10, "Live Zones Kept Per Timeframe", minval = 1, maxval = 50, group = GRP_Z, tooltip = "The oldest live zone of a timeframe is dropped when a new one would exceed this.")
maxAge    = input.int(120, "Zone Life Until The First Tap (its own candles)", minval = 1, maxval = 1000, group = GRP_Z)
allowLong  = input.bool(true, "Longs", group = GRP_Z)
allowShort = input.bool(true, "Shorts", group = GRP_Z)

// ── EMA FILTERS ──
GRP_FLT = "EMA FILTERS"
F_RES   = "Researched set per timeframe"
F_CUS   = "Custom (the switches below)"
F_OFF   = "Off (every signal)"
fltMode = input.string(F_RES, "Filter Set", options = [F_RES, F_CUS, F_OFF], group = GRP_FLT, tooltip = "Researched (gold 2021-2026, held in 2021-23 and 2024-26): 4h and 5m / 15m zones: chart EMA 200 side + the zone timeframe's EMAs stacked with the trade (5m / 15m also displacement under 1.6 ATR). 1h zones: the 1h EMA 200 side + candle 3 closing with the trade + displacement under 1.6 ATR. 'Side' = price above the EMA for longs, below for shorts. Zones on the chart's own timeframe use the set of that timeframe (others: the 5m / 15m set); this was not researched.")
cObE    = input.bool(true, "Custom: Price On The Trade Side Of The Zone Timeframe's Slow EMA", group = GRP_FLT)
cObStk  = input.bool(false, "Custom: Zone Timeframe EMAs Fast > 2 > 3 > Slow With The Trade", group = GRP_FLT)
cEnE    = input.bool(true, "Custom: Price On The Trade Side Of The Chart's Slow EMA", group = GRP_FLT)
cC3     = input.bool(false, "Custom: Candle 3 Of The Zone Closes In The Trade Direction", group = GRP_FLT)
cDispMx = input.float(0.0, "Custom: Max Displacement Candle (x ATR, 0 = off)", minval = 0.0, step = 0.1, group = GRP_FLT)
eLen1   = input.int(20, "EMA Lengths: Fast", minval = 1, group = GRP_FLT)
eLen2   = input.int(50, "EMA Lengths: 2", minval = 1, group = GRP_FLT)
eLen3   = input.int(100, "EMA Lengths: 3", minval = 1, group = GRP_FLT)
eLen4   = input.int(200, "EMA Lengths: Slow", minval = 1, group = GRP_FLT)

// ── ENTRY: DISPLACEMENT FVG ──
GRP_ENT = "ENTRY: DISPLACEMENT FVG ON THE CHART TIMEFRAME"
bodyMin = input.float(60.0, "Displacement Candle: Min Body (% of its range)", minval = 0.0, maxval = 100.0, step = 5.0, group = GRP_ENT)
dispMin = input.float(1.0, "Displacement Candle: Min Range (x ATR)", minval = 0.0, step = 0.1, group = GRP_ENT)
atrLen  = input.int(14, "ATR Length", minval = 1, group = GRP_ENT)
winOb   = input.float(2.0, "Window After The Tap And Order Life (zone candles)", minval = 0.1, step = 0.5, group = GRP_ENT, tooltip = "2 = two candles of the zone's timeframe: 2 hours for a 1h zone (24 five-minute candles); 2 chart candles for zones on the chart's own timeframe.")

// ── ZONE DISPLAY ──
GRP_ZD   = "ZONE DISPLAY"
showZone = input.bool(true, "Draw The Zones", group = GRP_ZD)
bullCol  = input.color(color.new(#26A69A, 82), "Bullish Zone · Bearish Zone", inline = "zc", group = GRP_ZD)
bearCol  = input.color(color.new(#EF5350, 82), "", inline = "zc", group = GRP_ZD)
keepDone = input.bool(false, "Keep Ended Zones On The Chart", group = GRP_ZD)
showEma  = input.bool(false, "Plot The Chart's Slow EMA", group = GRP_ZD)

'''

LIMITS = r'''GRP_DL = "DAILY LIMITS AND COOLDOWN"
cooldownBars = input.int(1, "Cooldown After Exit (bars)", minval = 0, group = GRP_DL, tooltip = "Bars to wait after a leg's exit before it arms a new setup. 0 and 1 are the same: never on the exit bar itself.")
maxFills     = input.int(10, "Max Fills Per Day (each leg)", minval = 1, group = GRP_DL)
dayStopR     = input.float(0.0, "Daily Stop (R lost, 0 = off)", minval = 0.0, step = 0.5, group = GRP_DL, tooltip = "No new setups for the rest of the day once the leg's closed trades of the day total this many R lost.")
fillBarStopR = input.bool(false, "Count Fill-Bar Stops In Daily Stop", group = GRP_DL)

'''

ENGINE = r'''// ── new day, ATR ──
bool  newDay = timeframe.change("D")
float atr    = ta.atr(atrLen)
bool  warm   = bar_index >= 3 and not na(atr)

// ── session counters (each leg's day) ──
var int   dayFills   = 0
var int   dayW       = 0
var int   dayL       = 0
var float dayR       = 0.0
var float dayRiskR   = 0.0     // R counted toward the daily stop
var int   lossDirBlk = 0       // direction of the last loss this session
if newDay
    dayFills   := 0
    dayW       := 0
    dayL       := 0
    dayR       := 0.0
    dayRiskR   := 0.0
    lossDirBlk := 0

@@STATE@@
@@SLOTVARS@@
bool  gridOn  = modeIn == M_GRID     // true grid: up to 3 legs (slots)
bool  otaOn   = modeIn == M_OTA      // one trade at a time across the ticked timeframes

// ══ STRONG ORDER BLOCK ENGINE: zones (0 = 1m, 1 = 3m, 2 = 5m, 3 = 15m, 4 = 30m, 5 = 1h, 6 = 2h, 7 = 4h, 8 = the chart's own timeframe), tap, displacement FVG, EMA filters ══
int chartSec = timeframe.in_seconds(timeframe.period)
f_zWin(int s) =>
    math.max(1, int(math.round(winOb * s / chartSec)))
f_zIdx(string s) =>
    s == Z_1 ? 0 : s == Z_3 ? 1 : s == Z_5 ? 2 : s == Z_15 ? 3 : s == Z_30 ? 4 : s == Z_60 ? 5 : s == Z_120 ? 6 : s == Z_240 ? 7 : 8
// a zone timeframe's request: its own timeframe at or above the chart's, else the chart's (a lower timeframe is never traded)
f_tfReq(string tf, int s) =>
    s >= chartSec ? tf : timeframe.period

type Zn
    int   dir
    int   tfi
    float top
    float bot
    int   tEnd
    int   tap = -1
    int   winEnd = 0
    bool  c3w
    box   bx

var array<string> TFN  = array.from("1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "chart")
var array<int>    TSEC = array.from(60, 180, 300, 900, 1800, 3600, 7200, 14400, chartSec)
var array<int>    WIN  = array.from(f_zWin(60), f_zWin(180), f_zWin(300), f_zWin(900), f_zWin(1800), f_zWin(3600), f_zWin(7200), f_zWin(14400), f_zWin(chartSec))
var array<int>    LEG  = array.from(-1, -1, -1)            // the zone timeframe of each leg (slot), -1 = none; 9 = the ticked set (one trade at a time)
var array<int>    SWIN = array.from(1, 1, 1)               // each leg's armed signal window (chart bars)
var array<bool>   USE  = array.new<bool>(9, false)
var array<bool>   FOE  = array.new<bool>(9, false)        // filters per zone timeframe: its slow EMA side · its EMA stack · chart slow EMA side
var array<bool>   FST  = array.new<bool>(9, false)        // · candle 3 with the trade · max displacement (x ATR, 0 = off)
var array<bool>   FEN  = array.new<bool>(9, false)
var array<bool>   FC3  = array.new<bool>(9, false)
var array<float>  FDM  = array.new<float>(9, 0.0)
var string        legNote = ""
var string        otaNames = ""
if barstate.isfirst
    if gridOn or otaOn
        array<bool> tick = array.from(g1, g3, g5, g15, g30, g60, g120, g240)
        int n = 0
        for k = 0 to 7
            if tick.get(k) and TSEC.get(k) >= chartSec
                if otaOn
                    USE.set(k, true)
                    otaNames := otaNames + (n > 0 ? " + " : "") + TFN.get(k)
                    n += 1
                else if n < 3
                    LEG.set(n, k)
                    n += 1
                else
                    legNote := "at most 3 legs: " + TFN.get(k) + " is not traded"
        if n == 0
            legNote := "no ticked timeframe at or above the chart's"
        else if otaOn
            LEG.set(0, 9)
    else
        int zi = f_zIdx(zoneTfIn)
        if zi == 8 or TSEC.get(zi) >= chartSec
            LEG.set(0, zi)
        else
            legNote := zoneTfIn + " zones need a chart of " + zoneTfIn + " or lower"
    bool fRes = fltMode == F_RES
    bool fCus = fltMode == F_CUS
    for k = 0 to 8
        int ks = TSEC.get(k)
        int rk = ks == 3600 ? 2 : ks == 14400 ? 3 : 0
        FOE.set(k, fRes ? rk == 2 : fCus and cObE)
        FST.set(k, fRes ? rk != 2 : fCus and cObStk)
        FEN.set(k, fRes ? rk != 2 : fCus and cEnE)
        FC3.set(k, fRes ? rk == 2 : fCus and cC3)
        FDM.set(k, fRes ? (rk == 3 ? 0.0 : 1.6) : fCus ? cDispMx : 0.0)
    for s = 0 to 2
        int lk = LEG.get(s)
        if lk >= 0 and lk <= 8
            USE.set(lk, true)

// the zone timeframes' candles, one CLOSED candle back: pattern (bull / bear), zone high / low / candle 1 time, candle 3 with the trade,
// slow EMA, EMA stack, candle 3 open time (changes when a new candle of that timeframe starts)
f_ob(int n1, int n2, int n3, int n4) =>
    bool  bu = close[2] < open[2] and low[1] >= low[2] and high > high[1]
    bool  be = close[2] > open[2] and high[1] <= high[2] and low < low[1]
    float ea = ta.ema(close, n1)
    float eb = ta.ema(close, n2)
    float ec = ta.ema(close, n3)
    float ed = ta.ema(close, n4)
    int   sk = ea > eb and eb > ec and ec > ed ? 1 : ea < eb and eb < ec and ec < ed ? -1 : 0
    [bu[1], be[1], high[3], low[3], time[3], close[1] > open[1], close[1] < open[1], ed[1], sk[1], time[1]]

[bu0, be0, hi0, lo0, tc0, cu0, cd0, es0, sk0, tb0] = request.security(syminfo.tickerid, f_tfReq("1", 60), f_ob(eLen1, eLen2, eLen3, eLen4), lookahead = barmerge.lookahead_on)
[bu1, be1, hi1, lo1, tc1, cu1, cd1, es1, sk1, tb1] = request.security(syminfo.tickerid, f_tfReq("3", 180), f_ob(eLen1, eLen2, eLen3, eLen4), lookahead = barmerge.lookahead_on)
[bu2, be2, hi2, lo2, tc2, cu2, cd2, es2, sk2, tb2] = request.security(syminfo.tickerid, f_tfReq("5", 300), f_ob(eLen1, eLen2, eLen3, eLen4), lookahead = barmerge.lookahead_on)
[bu3, be3, hi3, lo3, tc3, cu3, cd3, es3, sk3, tb3] = request.security(syminfo.tickerid, f_tfReq("15", 900), f_ob(eLen1, eLen2, eLen3, eLen4), lookahead = barmerge.lookahead_on)
[bu4, be4, hi4, lo4, tc4, cu4, cd4, es4, sk4, tb4] = request.security(syminfo.tickerid, f_tfReq("30", 1800), f_ob(eLen1, eLen2, eLen3, eLen4), lookahead = barmerge.lookahead_on)
[bu5, be5, hi5, lo5, tc5, cu5, cd5, es5, sk5, tb5] = request.security(syminfo.tickerid, f_tfReq("60", 3600), f_ob(eLen1, eLen2, eLen3, eLen4), lookahead = barmerge.lookahead_on)
[bu6, be6, hi6, lo6, tc6, cu6, cd6, es6, sk6, tb6] = request.security(syminfo.tickerid, f_tfReq("120", 7200), f_ob(eLen1, eLen2, eLen3, eLen4), lookahead = barmerge.lookahead_on)
[bu7, be7, hi7, lo7, tc7, cu7, cd7, es7, sk7, tb7] = request.security(syminfo.tickerid, f_tfReq("240", 14400), f_ob(eLen1, eLen2, eLen3, eLen4), lookahead = barmerge.lookahead_on)
[bu8, be8, hi8, lo8, tc8, cu8, cd8, es8, sk8, tb8] = f_ob(eLen1, eLen2, eLen3, eLen4)

f_isNew(int tb) =>
    not na(tb) and (na(tb[1]) or tb != tb[1])
bool nw0 = f_isNew(tb0)
bool nw1 = f_isNew(tb1)
bool nw2 = f_isNew(tb2)
bool nw3 = f_isNew(tb3)
bool nw4 = f_isNew(tb4)
bool nw5 = f_isNew(tb5)
bool nw6 = f_isNew(tb6)
bool nw7 = f_isNew(tb7)
bool nw8 = f_isNew(tb8)

// the chart's displacement FVG on this bar (c1 = 2 bars back, c2 = 1 bar back, c3 = this bar)
float enSlow = ta.ema(close, eLen4)
float atrP   = atr[1]
float rngB   = high[1] - low[1]
bool  dispOk = rngB > 0 and math.abs(close[1] - open[1]) >= bodyMin / 100.0 * rngB and rngB >= dispMin * atrP
bool  fvgUp  = dispOk and low > high[2] and close[1] > open[1]
bool  fvgDn  = dispOk and high < low[2] and close[1] < open[1]
plot(showEma ? enSlow : na, "Chart Slow EMA", color.new(#9598A1, 0), 1)

var array<Zn> zns = array.new<Zn>()
f_zEnd(Zn z) =>
    if not na(z.bx)
        if keepDone
            z.bx.set_right(time)
            z.bx.set_extend(extend.none)
        else
            z.bx.delete()
f_zNew(int tfi, bool bu, bool be, float zh, float zl, int t1c, int tb, bool cu, bool cd) =>
    if USE.get(tfi) and (bu or be) and not na(tb) and not na(zh) and not na(zl) and not na(t1c)
        int   d = bu ? 1 : -1
        color c = d == 1 ? bullCol : bearCol
        box   b = showZone ? box.new(t1c, zh, time, zl, xloc = xloc.bar_time, extend = extend.right, border_color = color.new(c, 40), bgcolor = c, text = TFN.get(tfi), text_size = size.tiny, text_halign = text.align_right, text_valign = d == 1 ? text.align_bottom : text.align_top, text_color = color.new(c, 0)) : na
        zns.push(Zn.new(d, tfi, zh, zl, tb + (maxAge + 1) * TSEC.get(tfi) * 1000, c3w = d == 1 ? cu : cd, bx = b))
        int n = 0
        int first = -1
        for [j, q] in zns
            if q.tfi == tfi
                n += 1
                if first < 0
                    first := j
        if n > maxLive and first >= 0
            f_zEnd(zns.get(first))
            zns.remove(first)

// this bar's signal per zone timeframe (the newest zone's setup that passed the filters): direction, entry (FVG edge), stop (zone edge)
array<int>   sgD = array.new<int>(9, 0)
array<float> sgE = array.new<float>(9, na)
array<float> sgS = array.new<float>(9, na)
int          sgK = -1      // the zone timeframe of this bar's newest passing setup (one trade at a time)
var int sobSig = 0         // setups found / passed the filters (all legs)
var int sobPass = 0
if barstate.isconfirmed
    if nw0
        f_zNew(0, bu0, be0, hi0, lo0, tc0, tb0, cu0, cd0)
    if nw1
        f_zNew(1, bu1, be1, hi1, lo1, tc1, tb1, cu1, cd1)
    if nw2
        f_zNew(2, bu2, be2, hi2, lo2, tc2, tb2, cu2, cd2)
    if nw3
        f_zNew(3, bu3, be3, hi3, lo3, tc3, tb3, cu3, cd3)
    if nw4
        f_zNew(4, bu4, be4, hi4, lo4, tc4, tb4, cu4, cd4)
    if nw5
        f_zNew(5, bu5, be5, hi5, lo5, tc5, tb5, cu5, cd5)
    if nw6
        f_zNew(6, bu6, be6, hi6, lo6, tc6, tb6, cu6, cd6)
    if nw7
        f_zNew(7, bu7, be7, hi7, lo7, tc7, tb7, cu7, cd7)
    if nw8
        f_zNew(8, bu8, be8, hi8, lo8, tc8, tb8, cu8, cd8)
    if zns.size() > 0
        array<float> eS = array.from(es0, es1, es2, es3, es4, es5, es6, es7, es8)
        array<int>   eK = array.from(sk0, sk1, sk2, sk3, sk4, sk5, sk6, sk7, sk8)
        for i = zns.size() - 1 to 0
            Zn   z  = zns.get(i)
            bool rm = false
            if z.tap < 0
                if time >= z.tEnd
                    rm := true
                else if z.dir == 1 ? low <= z.top : high >= z.bot
                    z.tap    := bar_index
                    z.winEnd := bar_index + WIN.get(z.tfi)
            if not rm and z.tap >= 0
                if z.dir == 1 ? close < z.bot : close > z.top
                    rm := true
                else
                    bool setup = bar_index - 1 >= z.tap and (z.dir == 1 ? fvgUp and math.min(low[2], low[1]) <= z.top and math.min(low[2], low[1], low) > z.bot : fvgDn and math.max(high[2], high[1]) >= z.bot and math.max(high[2], high[1], high) < z.top)
                    if setup
                        int   k    = z.tfi
                        float dm   = FDM.get(k)
                        bool  pass = (z.dir == 1 ? allowLong : allowShort) and (not FOE.get(k) or z.dir * (close - eS.get(k)) > 0) and (not FST.get(k) or eK.get(k) == z.dir) and (not FEN.get(k) or z.dir * (close - enSlow) > 0) and (not FC3.get(k) or z.c3w) and (dm <= 0 or rngB < dm * atrP)
                        sobSig += 1
                        if pass
                            sobPass += 1
                            if sgK < 0
                                sgK := k
                            if sgD.get(k) == 0
                                sgD.set(k, z.dir)
                                sgE.set(k, z.dir == 1 ? low : high)
                                sgS.set(k, z.dir == 1 ? z.bot : z.top)
                        rm := true
                    else if bar_index >= z.winEnd
                        rm := true
            if rm
                f_zEnd(z)
                zns.remove(i)
// the leg's (slot's) window in chart bars: how long the limit stays armed
f_slotWin() =>
    SWIN.get(curSlot)

'''

ARM = r'''            // strong order block setup of this leg's zone timeframe (this bar's newest signal that passed the filters): a limit at the FVG edge,
            // the stop at the zone's far edge; a newer signal replaces a waiting limit; never while the leg's trade is live
            bool canArm = barstate.isconfirmed and warm and dayOk and hourOk and kzOk and math.abs(st) != 2 and cooled and dayFills < maxFills and dayOpen and atr > 0
            int  zk     = otaOn ? (LEG.get(curSlot) == 9 ? sgK : -1) : LEG.get(curSlot)
            int  zSig   = zk >= 0 ? sgD.get(zk) : 0
            if canArm and zSig != 0
                bool  zIsL  = zSig == 1
                float zD    = zIsL ? 1.0 : -1.0
                float zEnt  = sgE.get(zk)
                float zStp  = sgS.get(zk)
                float zRisk = zD * (zEnt - zStp)
                if zRisk >= syminfo.mintick and math.round_to_mintick(zStp) != math.round_to_mintick(zEnt)
                    if math.abs(st) == 1 and not trGhost
                        evCancel := "REPLACED"
                    st      := zIsL ? 1 : -1
                    armBar  := bar_index
                    lim     := zEnt
                    stp     := zStp
                    stp0    := zStp
                    trRisk  := zRisk
                    trHalf  := false
                    trGhost := false
                    trSkip  := ""
                    trMkt   := false
                    trSrc   := zk + 1
                    SWIN.set(curSlot, WIN.get(zk))
                    t1      := lim + zD * tp1R * zRisk
                    t2      := lim + zD * tp2R * zRisk
                    t3      := lim + zD * tp3R * zRisk
                    t4      := lim + zD * tp4R * zRisk
                    tF      := exitK == 1 ? t1 : exitK == 2 ? t2 : exitK == 3 ? t3 : t4
                    evArm   := true
                    evArmL  := zIsL'''

# ---------------------------------------------------------------- assemble
i_strat = find('strategy("Auction Retest + Sniper + SMC Order Block Strategy [Grid]"')
i_inp = find('// >>> ENGINE INPUTS BEGIN')
i_grpT = find('GRP_T = "TARGETS, EXIT AND STOP MOVES"', exact=True)
i_grpF = find('GRP_F = "ACCURACY FILTERS', 0)
i_grpW = find('GRP_W = "DAYS AND HOURS"', exact=True)
i_eng = find('// >>> ENGINE BEGIN')
i_vw = find('// ── session VWAP', i_eng)
i_state = find('// ── model state ──', i_eng)
i_evc = find('string evCancel  = ""', i_state)
i_trmkt = find('var bool trMkt = false', i_evc)
i_cur = find('var int  curSlot = 0', i_trmkt)
i_dow = find('int  dowUse = dayofweek(time, tzUse)', i_cur)

strat = L[i_strat]
strat = strat.replace('"Auction Retest + Sniper + SMC Order Block Strategy [Grid]", shorttitle = "ARSM"', '"Strong Order Block + FVG Strategy [Grid]", shorttitle = "SOB-GRID"')
strat = strat.replace('commission_value = 0.115', 'commission_value = 0')
assert 'SOB-GRID' in strat and 'commission_value = 0,' in strat

out = ['//@version=6'] + HEADER.split('\n') + [strat] + L[i_strat + 1:i_inp + 1] + INPUTS.split('\n')
out += L[i_grpT:i_grpF] + LIMITS.split('\n') + L[i_grpW:i_eng + 1]
state = '\n'.join(L[i_state:i_evc + 1])
slotv = '\n'.join(L[i_trmkt:i_cur + 1]).replace('1 VWAP retest, 2 Sniper, 3 SMC order block (v7.0)', 'the zone timeframe index + 1 (1 = 1m ... 8 = 4h, 9 = chart)').replace('(true grid: 0 VWAP retest, 1 Sniper, 2 SMC order block)', '(the grid leg)')
eng_comment = L[i_eng + 1:i_vw]
out += eng_comment + ENGINE.replace('@@STATE@@', state).replace('@@SLOTVARS@@', slotv).split('\n') + L[i_dow:]
src = '\n'.join(out)


def sub(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:90])
    src = src.replace(old, new)


# inputs: STYLE without the VWAP line, neutral defaults for the money settings
sub('showVwap   = input.bool(true, "Show VWAP", inline = "vw", group = GRP_S)\n', '')
sub('vwapCol    = input.color(#4DD0E1, "", inline = "vw", group = GRP_S)\n', '')
sub('tp1R   = input.float(0.6,', 'tp1R   = input.float(0.5,')
sub('exitAt   = input.string("TP1", "Final Exit At"', 'exitAt   = input.string("TP4", "Final Exit At"')
sub('dayOn     = input.bool(true, "Trade Only On The Ticked Days"', 'dayOn     = input.bool(false, "Trade Only On The Ticked Days"')
sub('hoursOn   = input.bool(true, "Trade Only Between"', 'hoursOn   = input.bool(false, "Trade Only Between"')
sub('kzOn      = input.bool(true, "Trade Only In Kill Zones (Indian time)"', 'kzOn      = input.bool(false, "Trade Only In Kill Zones (Indian time)"')
sub('spreadIn  = input.float(0.16, "Spread (price)"', 'spreadIn  = input.float(0.0, "Spread (price)"')
sub('commLot   = input.float(7.0, "Commission ($ per lot, round trip)"', 'commLot   = input.float(0.0, "Commission ($ per lot, round trip)"')
sub('earnBack  = input.bool(true, "Extend Targets', 'earnBack  = input.bool(false, "Extend Targets')
sub('fcOn      = input.bool(true, "Force-Close Open Trades At', 'fcOn      = input.bool(false, "Force-Close Open Trades At')
sub('weekendOn = input.bool(true, "Close Open Trades When Saturday Starts"', 'weekendOn = input.bool(false, "Close Open Trades When Saturday Starts"')
sub('dNewsOn   = input.bool(true, "Daily News Window"', 'dNewsOn   = input.bool(false, "Daily News Window"')
sub('recMode  = input.string(L_CRC, "Loss Recovery"', 'recMode  = input.string(L_OFF, "Loss Recovery"')
# stats: no accuracy filters
sub('bool fltAny = noChase or chopOn or emaOn or minVwOn or maxVwOn or stopVwOn or touchVwOn or entVwOn\n', '')
src = re.sub(r'\nf_fltTxt\(\) => [^\n]*', '', src, count=1)
# engine step 2: limit only, the leg's window
sub('bool touched = (trSrc == 1 and entryMode == E_MARKET) or trMkt ? true : isL', 'bool touched = trMkt ? true : isL')
sub('else if bar_index - armBar >= retestBars and barstate.isconfirmed', 'else if bar_index - armBar >= f_slotWin() and barstate.isconfirmed')
sub('limLine := line.new(bar_index, lim, bar_index + retestBars, lim,', 'limLine := line.new(bar_index, lim, bar_index + f_slotWin(), lim,')
# engine step 3: the strong order block arms the leg
a = src.index('            // structure break: the signal-break extreme')
b = src.index('            if evExit\n                float sd = lastDir == 1 ? 1.0 : -1.0')
src = src[:a] + ARM + '\n' + src[b:]
# execution step 5: always a limit
sub('''                    if (trSrc == 1 and entryMode == E_MARKET) or trMkt      // v6.1: Entry Price = Market is for the VWAP setup; a Sniper setup at its signal close enters at market; SMC: always a limit
                        strategy.entry(eid, isL ? strategy.long : strategy.short, qty = q)
                    else
                        strategy.entry(eid, isL ? strategy.long : strategy.short, qty = q, limit = f_entryPx(isL))''',
    '''                    strategy.entry(eid, isL ? strategy.long : strategy.short, qty = q, limit = f_entryPx(isL))''')
sub('plot(showVwap ? vwap : na, "VWAP", color = vwapCol, linewidth = 2)\n', '')
# table
sub('13 + (gridOn ? 2 : 0) + (mvAny ? 1 : 0) + (fltAny ? 1 : 0) + (ladMode != LAD_OFF ? 1 : 0)', '14 + (gridOn ? 2 : 0) + (mvAny ? 1 : 0) + (ladMode != LAD_OFF ? 1 : 0)')
src = re.sub(r'table\.cell\(mon, 0, 0, setupMode == S_VWAP \? [^\n]*?, text_color = white',
             'table.cell(mon, 0, 0, gridOn ? "STRONG OB + FVG GRID" : otaOn ? "STRONG OB + FVG · ONE AT A TIME" : "STRONG ORDER BLOCK + FVG", text_color = white', src, count=1)
sub('''+ (st != 0 and not trGhost and setupMode == S_ONE ? (trSrc == 2 ? " (Sniper)" : trSrc == 3 ? " (SMC order block)" : " (VWAP retest)") : "")''', '')
sub('''    if fltAny
        f_row(mon, r, "SKIPPED BY FILTERS", f_fltTxt(), ghR <= 0 ? posC : negC)
        r += 1
''', '')
sub('''    if gridOn
        f_row(mon, r, "SNIPER SLOT", f_slotTxt(sb), white)
        f_row(mon, r + 1, "SMC ORDER BLOCK SLOT", f_slotTxt(sc), white)
        r += 2
''', '''    if gridOn
        f_row(mon, r, "LEG 2 · " + f_legName(1), LEG.get(1) >= 0 ? f_slotTxt(sb) : "none", white)
        f_row(mon, r + 1, "LEG 3 · " + f_legName(2), LEG.get(2) >= 0 ? f_slotTxt(sc) : "none", white)
        r += 2
    f_row(mon, r, "ZONES · SETUPS · PASSED FILTERS", (gridOn ? "legs " + f_legName(0) + (LEG.get(1) >= 0 ? " + " + f_legName(1) : "") + (LEG.get(2) >= 0 ? " + " + f_legName(2) : "") : (otaOn ? "one at a time " : "zones ") + f_legName(0)) + " · " + str.tostring(sobSig) + " · " + str.tostring(sobPass) + " (" + fltMode + ")" + (legNote != "" ? " · " + legNote : ""), legNote != "" ? negC : white)
    r += 1
''')
sub('f_row(mon, 1, "STATE", ', 'f_row(mon, 1, gridOn ? "LEG 1 · " + f_legName(0) : "STATE", ')
sub('''f_row(tb as_placeholder''' if False else '// v7.0 one grid slot\'s line in the table', '''// a leg's zone timeframe name
f_legName(int s) =>
    int zk = LEG.get(s)
    zk < 0 ? "-" : zk == 9 ? otaNames : zk == 8 ? timeframe.period + " (chart)" : TFN.get(zk)
// v7.0 one grid slot's line in the table''')


# wording: this file has no indicator twin and no VWAP / Sniper / SMC setups
for a_, b_, n_ in (
        ('like the indicator."', 'like the signal trades in the table."', 1),
        ('so the trades stay identical to the indicator."', 'so the trades stay identical to the engine\'s signal trades."', 1),
        ("The indicator's targets are not moved, so with this ON the strategy can exit later than the indicator (and skip the indicator's next signal while it is still in the trade).",
         "The engine's signal targets are not moved, so with this ON the strategy can exit later than the engine (and skip its next signal while it is still in the trade).", 1),
        ('(they then disappear from the indicator too)', '(no new setups are armed on them)', 1),
        ('(shared: byte-identical in Auction_Retest_Model.pine and Auction_Retest_Strategy.pine)', '(the framework of Auction_Retest_Sniper_SMC_Strategy.pine)', 3),
        ('// into orders, so the indicator and the strategy always show the same signals and trades.', '// into orders.', 1),
        ('(true grid: slot 1 = the Sniper, entries L2 / S2; v7.0 slot 2 = SMC, L3 / S3)', '(grid: leg 2 = entries L2 / S2, leg 3 = L3 / S3)', 1),
        ('slot 1 (Sniper, sb) and v7.0 slot 2 (SMC order block, sc)', 'leg 2 (sb) and leg 3 (sc)', 1),
        ('0 = the VWAP setup (or the only one), 1 = the Sniper setup, 2 = the SMC order block setup (true grid)', '0 = leg 1 (or the only one), 1 = leg 2, 2 = leg 3 (grid)', 1),
        ('the indicator takes no target on the fill bar', 'the engine takes no target on the fill bar', 1),
        ("(the indicator's trades, same numbers as its table)", "(the engine's trades)", 1)):
    sub(a_, b_, n_)

for p in (os.path.join(ROOT, 'TradingView', 'Strong_OB_FVG_Grid_Strategy.pine'), os.path.join(ROOT, 'Research', 'scratchpad', 'Strong_OB_FVG_Grid_Strategy.txt')):
    open(p, 'w', encoding='utf-8').write(src if src.endswith('\n') else src + '\n')
print('lines', src.count('\n') + 1)
