//+------------------------------------------------------------------+
//| AuctionRetestSniperSmcBestEA.mq5 (v7.1, from the v7.0 EA): v7.0 + |
//| BEST SETTINGS (AUTO): the TP4 best set of each chart timeframe   |
//| (M5 / M15 / H1), on by default; off = v7.0 exactly.              |
//| v7.0 notes: AuctionRetestSniperSmcEA.mq5 (from AuctionRetestSniperEA |
//| v6.3): three setups in one EA - the VWAP retest, the VWAP        |
//| Orderflow Sniper and the SMC order block + FVG - one trade at a  |
//| time, or the true grid (each setup its own trade, money          |
//| management and magic number; hedging account). TradingView twin: |
//| Auction_Retest_Sniper_SMC_Best_Strategy.pine (v7.1).             |
//| MetaTrader 5 port of the TradingView "Auction Retest" model and  |
//| strategy (v3).                                                   |
//|                                                                  |
//| SAME SIGNALS AS THE TRADINGVIEW FILES: ProcessBar() is a line-by- |
//| line port of the shared ENGINE block of Auction_Retest_Model.pine |
//| and Auction_Retest_Strategy.pine. It decides every setup, fill,   |
//| stop move and exit from closed bars only. The execution part      |
//| copies those decisions into broker orders and never feeds back    |
//| into them, so broker fills cannot change the signals.            |
//|                                                                  |
//| Differences from TradingView that come from the platform:        |
//|  - The broker's own bars and tick volume are used (other feed).  |
//|  - The trading day / VWAP reset is the broker's server midnight. |
//|  - Charts are BID: with "Match bid-chart levels" on, buy limits   |
//|    and short stops/targets are shifted by the live spread so they |
//|    trigger at the same bid levels the engine uses.               |
//|  - Lot size, tick value and volume step come from the broker.    |
//|  - Partials close at market when price reaches the target.       |
//|                                                                  |
//| v3.1: optional filters (half-stop cap, choppy-session VWAP-cross |
//| gate, 1h EMA20 speed gate; all off), on-chart table with target  |
//| and breakeven statistics, trade markings (entry, stop, targets,  |
//| result). Use "Visualization" in the Strategy Tester to see them. |
//| v3.2: optional kill zones (Indian time, four sessions, +-2 h).   |
//| v3.3: optional minimum distance of the signal from the VWAP.     |
//| v3.4: Crooks A and Crooks B loss recovery.                       |
//| v3.5: Crooks at exit TP1: half banks the loss, rest runs to TP2. |
//| v3.6: Crooks C and D; optional max distance from the VWAP.       |
//| v3.7: TP1-rule stop choices, Crooks C over N wins, lot rounding. |
//| v3.7.1: server clock option for EU summer time (e.g. FxPro).     |
//| v3.8: VWAP skip rules (stop beyond / touched / entry too close), |
//| kill zones and daily news follow summer time, TP1 rule % and     |
//| any final exit.                                                  |
//| v3.9: Crooks C rule after N losing recovery trades in a row:     |
//| forget the loss, a % of it, wait for M wins, or skip D days.     |
//| v4.0: defaults = the TradingView strategy's v4.0 defaults (gold, |
//| FxPro): Tue-Thu 06:00-23:00 IST in the Asia / London / New York  |
//| kill zones, exit TP1, Crooks C, news 17:45-18:15 IST,            |
//| force-close 23:55, server clock EU summer time, max 10 fills,    |
//| half-stop cap.                                                   |
//| New Spread input: the costs (sizing, earn-back) use 0.16 like    |
//| TradingView, so lots and target levels match it (0 = live).      |
//| v4.1 (EA only): Crooks C hedge rule: after N losing recovery     |
//| trades in a row, the next signal opens a buy and a sell at the   |
//| same entry (hedging account), with their own stop loss and take  |
//| profit; then forget the loss, or go on from the last trade.      |
//| v4.2: MONTHLY PROFIT LOCK (same as the TradingView strategy):    |
//| stop for the month once it is up $X; lock a % of the month's     |
//| profit once it is up $Y; restart the loss recovery on the 1st.   |
//| v4.3: RESTART MEMORY: the loss recovery, streaks, pauses and the |
//| open trade go on after MT5 or the EA restarts (MT5 global        |
//| variables; trades that closed meanwhile are booked).             |
//| v4.4: no early closes: the take profit goes to the broker with   |
//| the order, and a trade the engine stops following runs to its    |
//| own stop loss and take profit. Trades closed by hand, the phone  |
//| app or another EA are booked with their real profit; the log     |
//| says who closed each trade and why. One copy per symbol and      |
//| magic number. The broker server clock is read from MT5 (Auto).   |
//| The VWAP line the EA trades on is drawn on the chart (on by      |
//| default; DISPLAY inputs).                                        |
//| v4.5: Crooks E - J: Crooks C with smaller trades or a limit on   |
//| the recovery trade, so a long losing run costs less.             |
//| v4.6: PROFIT LADDER for Crooks F - J: after a first profit the   |
//| risk grows, paid only from the profit above a lock (5 levels).   |
//| v4.7: POSITION SIZE: Fixed $ risk, Fixed lots or % of equity at  |
//| risk; the loss recovery sizes every trade from that base.        |
//| v4.8: STRATEGY PRESET (top of the inputs): Custom or one of the  |
//| 25 tested catalogue strategies (M1 S1-S4, M5 S1-S4, M15 S1-S9,   |
//| H1 S1-S8), each on its own chart timeframe; "Add my filters"     |
//| adds your days, hours, kill zones and news. The monthly restart  |
//| also restarts the profit ladder and a hard-cap stop.             |
//| v4.9: BE TRIGGER (stop to the entry once the trade is X R up)    |
//| and SALVAGE TRIGGER (target to the entry once it is X R down),   |
//| off by default; they work with any preset (TradingView too).     |
//| v5.0: SIZE BY: the base and every loss-recovery amount can be    |
//| the PROFIT at the final TP (the stop-out loss follows from it).  |
//| Crooks K: Crooks J above the start, below it a careful size      |
//| after a win (lots, $ or % of base) and 0.01 lot after a loss.    |
//| Crooks L: 0.01 lot until a win, then the loss is split by the    |
//| drawdown (below the start / below the best); at a new best the   |
//| base grows with the profit.                                      |
//| v5.1: Size by Profit includes the costs: a final-TP win is the   |
//| amount itself (v5.0 came short by the spread and commission).    |
//| v5.2: Crooks X: Crooks E with the loss to win back taken from    |
//| the levels: below the start the gap to it, above it the gap to   |
//| the next step ($1,000 by default) up to the best; N trades each. |
//| v5.3: Recovery part size: recalculate after each win (as before) |
//| or fixed when recovery starts (the same amount for the N trades). |
//| v5.4: 10 money rules: Kelly, 1-3-2-6, Equity-curve filter,       |
//| Drawdown cut, Cooling-off and the combinations C1 - C5.          |
//| v6.1: VWAP ORDERFLOW SNIPER setup: absorption (heavy volume that |
//| fails to move the price) near the VWAP / band #1 arms a setup;   |
//| the next aggressive candle (buy / sell volume ratio, full body)  |
//| on the right side of the VWAP is the signal. Delta from the M1   |
//| candles inside each bar (or a candle estimate).                  |
//| SETUPS: VWAP retest / Sniper / both one trade at a time / both   |
//| true grid (hedging account: each setup its own trade, money      |
//| management and magic number; Sniper = magic + 1).                |
//| v6.2: loss recovery "0.01 lot after a loss, base after a win":   |
//| the base trade; after a loss the small lot until a trade wins.   |
//| v6.3: after a restart (MT5 opened, EA re-attached, reconnect) a  |
//| market-entry signal is skipped when the price has moved away     |
//| from the signal's entry price (input in RESTART MEMORY).         |
//| v7.0: SMC ORDER BLOCK + FVG setup (the "SMC Order Block + FVG    |
//| Strategy v1.0"): its market structure (main BOS / CHOCH with     |
//| sweeps and inducement, internal and inner structure, the higher- |
//| timeframe sweep check) and its order blocks (candle 1 of a       |
//| 3-candle fair value gap). The setup waits with a limit at the    |
//| tradable OB nearest to the close, the stop at the OB's far edge  |
//| (+ buffer); after the retest window the limit is placed again    |
//| while its OB is still the choice. Targets, partials, stop moves, |
//| filters, sizing and loss recovery are the EA's, the same for all |
//| three setups. SETUPS: VWAP retest / Sniper / SMC order block /   |
//| all three one trade at a time / all three true grid (hedging     |
//| account: magic, magic + 1, magic + 2). No strategy presets.      |
//+------------------------------------------------------------------+
#property copyright "Auction Retest Model"
#property version   "7.10"
#property description "VWAP retest, VWAP Orderflow Sniper and SMC order block + FVG EA: one trade at a time, or the true grid (each setup its own trade and magic, hedging account)."

#include <Trade/Trade.mqh>

//--- enums
enum ENUM_ENTRY_MODE { ENTRY_MODEL = 0,   // Model (body mid or 6-bar level)
                       ENTRY_PCT   = 1,   // Custom % of signal candle
                       ENTRY_MARKET = 2 };// Market (next bar open)
enum ENUM_EXIT_AT { EXIT_TP1 = 1, EXIT_TP2 = 2, EXIT_TP3 = 3, EXIT_TP4 = 4 };
enum ENUM_REARM { REARM_KEEP = 0,  // Keep first
                  REARM_NEW  = 1 };// Replace with newer
enum ENUM_STOP_MODE { STOP_ATR = 0,    // ATR model
                      STOP_SWING = 1 };// Swing + buffer (ATR capped)
enum ENUM_CAP_ACTION { CAP_CLAMP = 0,  // Clamp risk to the cap
                       CAP_STOP  = 1,  // Stop trading
                       CAP_RESET = 2 };// Start again from the base risk
enum ENUM_VW_UNIT { VWU_ATR   = 0,  // x ATR
                   VWU_PRICE = 1 };// Price
enum ENUM_T1_STOP { T1S_TIGHT = 0,   // Tight: % x TP1 (TP1 / 2 at 50%; a stop-out loses the amount)
                    T1S_K45   = 1,   // 0.45R
                    T1S_K60   = 2,   // 0.6R
                    T1S_FULL  = 3,   // Normal stop
                    T1S_FILL  = 4,   // Normal stop on the entry candle, then tight
                    T1S_PT    = 5,   // Normal stop, tight after a candle closes in profit
                    T1S_PBE   = 6 }; // Normal stop, breakeven after a candle closes in profit
enum ENUM_LOT_ROUND { LOTR_DOWN = 0,  // Down (never risks more)
                      LOTR_NEAR = 1 };// To the nearest lot step
enum ENUM_SMALL_LOT { SMALLL_MIN  = 0,  // Trade the minimum lot (risks more)
                      SMALLL_SKIP = 1 };// Skip the trade
enum ENUM_SIZE_MODE { PSZ_USD = 0,     // Fixed $ risk (Base risk per trade)
                      PSZ_LOT = 1,     // Fixed lots (Base lots)
                      PSZ_PCT = 2 };   // % of equity at risk (Risk % of equity)
enum ENUM_SIZE_BY   { SZB_RISK   = 0,  // Risk: the loss at the stop
                      SZB_PROFIT = 1 };// Profit: the win at the final TP
enum ENUM_REC {
   REC_OFF   = 0,  // Off
   REC_ALL   = 1,  // Recover all losses on the next trade
   REC_SPLIT = 2,  // Recover losses over N trades
   REC_PART  = 3,  // Recover a % of losses per trade
   REC_MART  = 4,  // Martingale (multiply after each loss)
   REC_EXACT = 5,  // Exact recovery at final TP
   REC_STEP  = 6,  // Step-up (+$ per loss in a row)
   REC_FIB   = 7,  // Fibonacci (1,1,2,3,5... x base)
   REC_DALE  = 8,  // D'Alembert (+1 unit per loss, -1 per win)
   REC_C     = 9,  // Rule C: carry the losses
   REC_CS    = 10, // Rule C split: carry losses + base grows with profit
   REC_LAB   = 11, // Labouchere (cancellation 1-2-3)
   REC_GMART = 12, // Grand Martingale
   REC_PAR   = 13, // Paroli (double after wins, reset after N)
   REC_RDALE = 14, // Reverse D'Alembert
   REC_DELAY = 15, // Delayed recovery (after N losses)
   REC_EQPCT = 16, // % of equity
   REC_OSC   = 17, // Oscar's Grind
   REC_CRA   = 18, // Crooks A (base, base, then recovery every 2nd trade)
   REC_CRB   = 19, // Crooks B (Crooks A with the loss split over N trades)
   REC_CRC   = 20, // Crooks C (base until a win, then one recovery trade)
   REC_CRD   = 21, // Crooks D (base, base, recovery: every 3rd trade)
   REC_CRE   = 22, // Crooks E (Crooks C, 0.01 lot while waiting for a win)
   REC_CRF   = 23, // Crooks F (Crooks C, recovery at most K x base)
   REC_CRG   = 24, // Crooks G (Crooks C, loss to win back at most X x base)
   REC_CRH   = 25, // Crooks H (Crooks C, recovery at most % of equity)
   REC_CRI   = 26, // Crooks I (Crooks E + recovery at most K x base)
   REC_CRJ   = 27, // Crooks J (Crooks C, recovery shrinks in a drawdown)
   REC_CRK   = 28, // Crooks K (Crooks J above the start, careful size below it)
   REC_CRL   = 29, // Crooks L (0.01 lot until a win, the loss split by the drawdown)
   REC_CRX   = 30, // Crooks X (Crooks E, the loss = the gap to the start / the next step)
   REC_KELLY = 31, // Kelly (learned from the last trades)
   REC_1326  = 32, // 1-3-2-6 (after each win)
   REC_EQF   = 33, // Equity-curve filter
   REC_DDCUT = 34, // Drawdown cut
   REC_COOL  = 35, // Cooling-off after losses in a row
   REC_C1    = 36, // Combo 1: Paroli up / brake down
   REC_C2    = 37, // Combo 2: 1-3-2-6 up / small lot down
   REC_C3    = 38, // Combo 3: % of equity + equity-curve filter
   REC_C4    = 39, // Combo 4: Kelly + brake
   REC_C5    = 40, // Combo 5: profit-paid recovery + brake
   REC_PZ    = 41  // 0.01 lot after a loss, base after a win
};
enum ENUM_CRK_PR { CPR_OFF    = 0,   // Off (Crooks C as now)
                   CPR_FORGET = 1,   // Forget the loss
                   CPR_PCT    = 2,   // Go for a % of the loss, forget it after N
                   CPR_WAIT   = 3,   // Wait for M wins in a row, then a loss and a win
                   CPR_SKIP   = 4,   // Skip D trading days
                   CPR_HEDGE  = 5 }; // Hedge: a buy and a sell on the next signal (hedging account)
enum ENUM_HG_UNIT { HGU_R     = 0,   // R (x the signal's stop distance)
                    HGU_PRICE = 1 }; // Price (e.g. 5.0 = $5 on gold)

//--- v4.8 STRATEGY PRESETS (tested VWAP retest catalogue strategies). v7.0: this EA does not offer them (it always trades your inputs,
//--- "Custom"); the preset tables stay so the engine code is the same as the VWAP retest EA's
enum ENUM_PRESET { PRE_CUSTOM  =  0, // Custom (my settings below)
                   PRE_M1_S1   =  1, // M1-S1 Most profit
                   PRE_M1_S2   =  2, // M1-S2 Shortest losing streak
                   PRE_M1_S3   =  3, // M1-S3 Most trades a day
                   PRE_M1_S4   =  4, // M1-S4 Simplest
                   PRE_M5_S1   =  5, // M5-S1 Most profit
                   PRE_M5_S2   =  6, // M5-S2 Shortest losing streak
                   PRE_M5_S3   =  7, // M5-S3 Most trades a day
                   PRE_M5_S4   =  8, // M5-S4 Simplest
                   PRE_M15_S1  =  9, // M15-S1 Most profit
                   PRE_M15_S2  = 10, // M15-S2 Shortest losing streak (70% closed at TP1)
                   PRE_M15_S3  = 11, // M15-S3 Shortest losing streak, no partial close
                   PRE_M15_S4  = 12, // M15-S4 Longest winning streak (70% closed at TP1)
                   PRE_M15_S5  = 13, // M15-S5 Highest win rate (70% closed at TP1)
                   PRE_M15_S6  = 14, // M15-S6 Most trades a day
                   PRE_M15_S7  = 15, // M15-S7 Every year positive
                   PRE_M15_S8  = 16, // M15-S8 Simplest
                   PRE_M15_S9  = 17, // M15-S9 Asia session only
                   PRE_H1_S1   = 18, // H1-S1 Most profit
                   PRE_H1_S2   = 19, // H1-S2 Shortest losing streak (70% closed at TP1)
                   PRE_H1_S3   = 20, // H1-S3 Shortest losing streak, no partial close
                   PRE_H1_S4   = 21, // H1-S4 Longest winning streak (70% closed at TP1)
                   PRE_H1_S5   = 22, // H1-S5 Highest win rate (70% closed at TP1)
                   PRE_H1_S6   = 23, // H1-S6 Most trades a day
                   PRE_H1_S7   = 24, // H1-S7 Smoothest
                   PRE_H1_S8   = 25  // H1-S8 Simplest
                 };
const ENUM_PRESET InpPreset = PRE_CUSTOM;   // v7.0: always Custom
const bool   InpAddMine  = false;

//--- ENGINE inputs: same names, order and defaults as the shared Pine inputs
//--- v6.1 / v7.0 SETUPS: the VWAP retest setup, the VWAP Orderflow Sniper setup, the SMC order block setup, or all three (one trade at a time;
//--- or the true grid: each setup its own trade, magic and money)
enum ENUM_SETUPS { SET_VWAP = 0,   // VWAP retest only
                   SET_SN   = 1,   // Sniper only
                   SET_SMC  = 2,   // SMC order block only
                   SET_ONE  = 3,   // All three: one trade at a time
                   SET_GRID = 4 }; // All three: true grid (hedging account; Sniper magic + 1, SMC magic + 2)
enum ENUM_SN_DS   { SNDS_LTF = 0,   // Intrabar (lower timeframe)
                    SNDS_EST = 1 }; // Candle estimate
enum ENUM_SN_MODE { SNM_SNIPER = 0, // Sniper (absorption + aggression)
                    SNM_AGGR   = 1, // Aggression only
                    SNM_BRK    = 2 };// Absorption breakout
enum ENUM_SN_ZONE { SNZ_VWAP = 0,   // VWAP
                    SNZ_BAND = 1,   // VWAP or band #1
                    SNZ_ANY  = 2 }; // Anywhere
enum ENUM_SN_BAND { SNB_SD  = 0,    // Standard deviation
                    SNB_PCT = 1 };  // Percentage
enum ENUM_SN_CVD  { SNC_OFF  = 0,   // Off
                    SNC_ROLL = 1,   // Rolling delta
                    SNC_SESS = 2 }; // Session CVD
enum ENUM_SN_ENTRY { SNE_CLOSE = 0, // Signal close (market)
                     SNE_MID   = 1, // Signal bar midpoint (limit)
                     SNE_VWAP  = 2 };// VWAP retest (limit)
enum ENUM_SN_STOP { SNS_STRUCT = 0, // Absorption / swing
                    SNS_ATR    = 1, // ATR
                    SNS_PTS    = 2, // Fixed points
                    SNS_PCT    = 3 };// Percent

input group "BEST SETTINGS (AUTO)"
input bool   InpBestOn    = true;  // Best settings for TP4 (auto by chart timeframe: M5 set up to 7.5 min, M15 set up to 37.5 min, H1 set above)
int BestTf() { int s = PeriodSeconds(_Period); return s <= 450 ? 0 : s <= 2250 ? 1 : 2; }   // v7.1: the best-settings set of this chart
string BestTxt() { return !InpBestOn ? "your settings" : BestTf() == 0 ? "best M5 set" : BestTf() == 1 ? "best M15 set" : "best H1 set"; }

input group "SETUPS AND VWAP ORDERFLOW SNIPER"
input ENUM_SETUPS InpSetups    = SET_GRID;     // Setups to trade (true grid: a hedging account)
input double InpSnAggRatioIn  = 2.2;     // Sniper: aggression ratio (one side x the other)
double InpSnAggRatio;
input double InpSnAbsSensIn   = 1.2;     // Sniper: absorption sensitivity (relative volume)
double InpSnAbsSens;
input ENUM_SN_DS InpSnDeltaIn = SNDS_LTF; // Sniper: delta source (intrabar: lower-timeframe candles; candle estimate below 2 of them)
ENUM_SN_DS InpSnDelta;
input bool   InpSnCustOnIn    = false;   // Sniper: custom lower timeframe
bool InpSnCustOn;
input ENUM_TIMEFRAMES InpSnCustLtf = PERIOD_M1; //   ...lower timeframe (used when below the chart's; else auto: M1 up to H1, M5 up to H4, M15 on D1)
input int    InpSnVolLenIn    = 20;      // Sniper: volume average length (2 - 200)
int InpSnVolLen;
input int    InpSnAtrLenIn    = 14;      // Sniper: ATR length (1 - 200)
int InpSnAtrLen;
input int    InpSnAbsLenIn    = 5;       // Sniper: absorption lookback (bars, 2 - 200)
int InpSnAbsLen;
input double InpSnDivMinIn    = 15.0;    // Sniper: delta divergence min %
double InpSnDivMin;
input double InpSnWickPctIn   = 40.0;    // Sniper: rejection wick min %
double InpSnWickPct;
input double InpSnAggRelVIn   = 1.0;     // Sniper: aggression min relative volume
double InpSnAggRelV;
input double InpSnAggBodyIn   = 50.0;    // Sniper: aggression min body %
double InpSnAggBody;
input ENUM_SN_MODE InpSnModeIn = SNM_SNIPER; // Sniper: signal mode
ENUM_SN_MODE InpSnMode;
input int    InpSnExpiryIn    = 10;      // Sniper: setup expiry (bars)
int InpSnExpiry;
input ENUM_SN_ZONE InpSnZoneIn = SNZ_BAND; // Sniper: absorption location
ENUM_SN_ZONE InpSnZone;
input ENUM_SN_BAND InpSnBandModeIn = SNB_SD; // Sniper: band #1 by
ENUM_SN_BAND InpSnBandMode;
input double InpSnBandMultIn  = 1.0;     //   ...band #1 x
double InpSnBandMult;
input double InpSnZoneAtrIn   = 0.75;    // Sniper: VWAP zone width (ATR)
double InpSnZoneAtr;
input double InpSnMaxDistIn   = 2.5;     // Sniper: max distance from the VWAP (ATR, 0 = off)
double InpSnMaxDist;
input ENUM_SN_CVD InpSnCvdIn  = SNC_ROLL; // Sniper: CVD confirmation
ENUM_SN_CVD InpSnCvd;
input int    InpSnCvdLenIn    = 3;       //   ...rolling delta length (1 - 200)
int InpSnCvdLen;
input bool   InpSnSlopeOnIn   = false;   // Sniper: VWAP slope filter
bool InpSnSlopeOn;
input int    InpSnSlopeLenIn  = 5;       //   ...slope length (1 - 200)
int InpSnSlopeLen;
input int    InpSnCoolIn      = 3;       // Sniper: bars between signals
int InpSnCool;
input ENUM_SN_ENTRY InpSnEntryIn = SNE_CLOSE; // Sniper: entry (a limit waits for the retest window)
ENUM_SN_ENTRY InpSnEntry;
input double InpSnOffsetIn    = 0.0;     // Sniper: entry offset (price, a better price; above 0 = a limit)
double InpSnOffset;
input ENUM_SN_STOP InpSnSlModeIn = SNS_STRUCT; // Sniper: stop
ENUM_SN_STOP InpSnSlMode;
input double InpSnSlAtrIn     = 1.5;     //   ...ATR x
double InpSnSlAtr;
input double InpSnSlPtsIn     = 5.0;     //   ...fixed points (price)
double InpSnSlPts;
input double InpSnSlPctIn     = 0.25;    //   ...percent %
double InpSnSlPct;
input double InpSnSlBufIn     = 0.15;    //   ...structure buffer (ATR)
double InpSnSlBuf;
input int    InpSnSwingLenIn  = 5;       //   ...swing lookback (bars, 1 - 200)
int InpSnSwingLen;
input double InpSnMinRiskIn   = 0.3;     //   ...structure risk min (ATR)
double InpSnMinRisk;
input double InpSnMaxRiskIn   = 4.0;     //   ...structure risk max (ATR)
double InpSnMaxRisk;
input bool   InpSnShowZone  = true;    // Sniper: draw the absorption zones
ENUM_SETUPS SetupsUse() { return InpSetups; }   // v7.0: no strategy presets

//--- v7.0 SMC ORDER BLOCK + FVG (setup 3): the signal of the "SMC Order Block + FVG Strategy v1.0" (the TradingView strategy's SMC inputs).
//--- An OB is candle 1 of a 3-candle fair value gap: bullish = a red candle 1 whose high stays below candle 3's low (bearish: green, low above
//--- candle 3's high), candle 3 not inside candle 2, candle 2 not beyond the OB's far edge. The setup trades the tradable OB nearest to the
//--- close with a limit; an OB counts for a structure (main / internal / inner) when it points the way of that structure's last BOS / CHOCH
//--- and was formed in the leg that made it
enum ENUM_SM_HTF  { SMH_AUTO = 0,   // Auto - next timeframe up
                    SMH_M5   = 1,   // 5 minutes
                    SMH_M15  = 2,   // 15 minutes
                    SMH_H1   = 3,   // 1 hour
                    SMH_H4   = 4,   // 4 hours
                    SMH_D1   = 5 }; // 1 day
enum ENUM_SM_ENT  { SME_OB  = 0,    // OB near edge
                    SME_FVG = 1,    // FVG near edge
                    SME_MID = 2 };  // FVG 50%
enum ENUM_SM_STP  { SMS_OB  = 0,    // OB far edge
                    SMS_FVG = 1 };  // FVG far edge
enum ENUM_SM_UNIT { SMU_PRICE = 0,  // Price
                    SMU_PIPS  = 1,  // Pips
                    SMU_PCT   = 2 };// % of price
input group "SMC ORDER BLOCK + FVG (setup 3)"
input bool   InpSmSwingIn  = true;    // SMC: OB candle must be a swing (the candle before it: a higher low / lower high too)
bool InpSmSwing;
input bool   InpSmEqIn     = true;    // SMC: equal lows / highs still count
bool InpSmEq;
input double InpSmMinFIn   = 0.0;     // SMC: minimum FVG size (0 = off; in the unit below)
double InpSmMinF;
input int    InpSmExpIn    = 0;       // SMC: an untouched OB expires after N candles (0 = never)
int InpSmExp;
input bool   InpSmMainIn   = true;    // SMC: follow main BOS / CHOCH
bool InpSmMain;
input bool   InpSmIntIn    = false;   // SMC: follow internal iBOS / iCHOCH
bool InpSmInt;
input bool   InpSmInnIn    = false;   // SMC: follow inner nBOS / nCHOCH
bool InpSmInn;
input bool   InpSmNoneIn   = false;   // SMC: trade every OB WITHOUT market structure (both directions)
bool InpSmNone;
input bool   InpSmAftIn    = true;    // SMC: also OBs formed after the BOS / CHOCH candle (same leg)
bool InpSmAft;
input bool   InpSmDiscIn   = false;   // SMC: only OBs at or beyond this retracement of the leg
bool InpSmDisc;
input double InpSmPctIn    = 50.0;    //   ...retracement (%, measured back from the leg's extreme)
double InpSmPct;
input bool   InpSmOldIn    = false;   // SMC: only the oldest OB of the leg
bool InpSmOld;
input bool   InpSmStrIn    = false;   // SMC: only STRONG BOS / CHOCH (inducement taken first)
bool InpSmStr;
input bool   InpSmSwpIn    = true;    // SMC: ignore a BOS / CHOCH that is only a sweep on the higher timeframe
bool InpSmSwp;
input ENUM_SM_HTF InpSmHtfIn = SMH_AUTO; //   ...higher timeframe (Auto: M1 > M5, M5 > M15, M15 > H1, H1 > H4, H4 > D1)
ENUM_SM_HTF InpSmHtf;
input ENUM_SM_ENT InpSmEntIn = SME_OB;   // SMC: OB entry (limit order)
ENUM_SM_ENT InpSmEnt;
input ENUM_SM_STP InpSmStpIn = SMS_OB;   // SMC: OB stop (TP1 - TP4 are R multiples of it)
ENUM_SM_STP InpSmStp;
input ENUM_SM_UNIT InpSmUnitIn = SMU_PRICE; // SMC: unit of the stop buffer and the minimum FVG size
ENUM_SM_UNIT InpSmUnit;
input double InpSmPip    = 0.0;     //   ...pip size (0 = auto: gold 0.1, silver 0.01, forex 0.0001, JPY 0.01, else 10 x tick)
input double InpSmBufIn    = 0.0;     // SMC: stop buffer beyond the edge
double InpSmBuf;
input bool   InpSmAltIn    = false;   // SMC: alternate rule: a BOS is valid only after the IDM
bool InpSmAlt;
input int    InpSmPivKIn   = 1;       // SMC: internal pivot strength (candles before the swing; 1 = off, up to 5)
int InpSmPivK;
input bool   InpSmPbBodyIn = false;   // SMC: pullback rule 1: bodies bigger than their longest wick
bool InpSmPbBody;
input bool   InpSmPbRefIn  = false;   // SMC: pullback rule 2: close beyond the previous BODY (adds rule 1)
bool InpSmPbRef;
input bool   InpSmPbSwpIn  = false;   // SMC: pullback rule 3: two candles once the opposite level is taken
bool InpSmPbSwp;

input group "SIGNAL MODEL (same as the indicator)"
input int    InpStructLen    = 10;    // Structure lookback (bars)
input int    InpBrkLen       = 6;     // Signal break lookback (bars)
input int    InpEntryLen     = 6;     // Entry level lookback (bars)
input int    InpRetestBars   = 5;     // Retest window (bars)
input double InpDispAtr      = 0.8;   // Min displacement range (x ATR)
input double InpBodyPct      = 55.0;  // Min displacement body (% of range)
input double InpClosePct     = 25.0;  // Max close distance from extreme (% of range)
input int    InpMomLen       = 10;    // Momentum lookback (bars)
input double InpMomAtr       = 0.85;  // Min momentum (x ATR, 0 = off)
input double InpCmoMin       = 20.0;  // Min CMO, clean move (0 = off)
input ENUM_REARM InpRearm    = REARM_KEEP; // Same-direction re-arm
input ENUM_STOP_MODE InpStopMode = STOP_ATR; // Stop mode
input double InpStopAtr      = 1.8;   // Stop distance (x ATR)
input int    InpStopLen      = 6;     // Swing lookback (bars)
input double InpStopBufAtr   = 0.22;  // Swing buffer (x ATR)
input bool   InpHalfStop     = true;  // Half stop on first counter-bias impulse
input double InpHalfStopAtr  = 0.9;   // Half stop (x ATR)
input int    InpBiasNet      = 3;     // Prev session net impulses
input double InpImpBody      = 50.0;  // Impulse min body (% of range)
input bool   InpHalfOpenOut  = true;  // Half stop when session opens outside prev range
input bool   InpHalfStrict   = false; // Strict bias check (optional)
input bool   InpHalfCap      = true;  // Half stop never wider than the normal stop (optional)
input int    InpCooldown     = 1;     // Cooldown after exit (bars)
input int    InpMaxFills     = 10;    // Max fills per day
input double InpDayStopR     = 0.0;   // Daily stop (R lost, 0 = off)
input bool   InpFillBarStopR = false; // Count fill-bar stops in daily stop
input bool   InpLegReset     = true;  // Re-anchor breakout after a trade
input int    InpAtrLen       = 14;    // ATR length (Wilder / RMA)
input bool   InpVwapFilter   = true;  // Longs above VWAP / shorts below
input int    InpSlopeBars    = 3;     // VWAP slope bars (0 = off)
input bool   InpSlopeCross   = true;  // Slope looks across the session start
input int    InpMinOpenBars  = 0;     // Skip first bars after the daily reset
input bool   InpSkipSunday   = true;  // Skip Sunday (UTC) weekly open
input bool   InpDeepOn       = false; // Deep pullback signal (optional)
input double InpDeepFar      = 2.0;   //   min depth (x ATR)
input bool   InpAllowLong    = true;  // Longs
input bool   InpAllowShort   = true;  // Shorts

enum ENUM_VW_ANCHOR { VW_SESSION = 0, // Session
                      VW_WEEK    = 1, // Week
                      VW_MONTH   = 2 };// Month
input group "VWAP"
input ENUM_VW_ANCHOR     InpVwapAnchor = VW_SESSION;    // Anchor
input ENUM_APPLIED_PRICE InpVwapSrc    = PRICE_TYPICAL; // Source (typical = hlc3)

input group "ENTRY PRICE"
input ENUM_ENTRY_MODE InpEntryMode = ENTRY_MODEL; // Entry price
input double InpEntryPct     = 25.0;  // Custom % (0 = close, 50 = mid, 100 = low/high)

input group "TARGETS, EXIT AND STOP MOVES"
input double InpTp1R = 0.6;  // TP1 (R)
input double InpTp2R = 1.0;  // TP2 (R)
input double InpTp3R = 1.5;  // TP3 (R)
input double InpTp4R = 2.0;  // TP4 (R)
input ENUM_EXIT_AT InpExitAt = EXIT_TP1; // Final exit at
input bool   InpMv1On = false; // When TP1 hits, move stop
input double InpMv1R  = 0.0;   //   ...to (R, 0 = breakeven)
input bool   InpMv2On = false; // When TP2 hits, move stop (breakeven at +1R: on, 0)
input double InpMv2R  = 0.6;   //   ...to (R)
input bool   InpMv3On = false; // When TP3 hits, move stop
input double InpMv3R  = 0.0;   //   ...to (R)
input bool   InpBeOnIn  = false; // BE trigger: stop to the entry once the trade is up (R; works with any preset)
bool InpBeOn;
input double InpBeR   = 1.5;   //   ...R in profit (gold test: 1.5 best on M5 and M15; early values lose)
input bool   InpSvOnIn  = false; // Salvage trigger: target to the entry once the trade is down (R; any preset)
bool InpSvOn;
input double InpSvR   = 0.9;   //   ...R against the trade (below 1; gold test: best off, 0.9 the least harm)

input group "ACCURACY FILTERS (research, off = original)"
input bool   InpNoChase    = false; // Don't chase: skip signals beyond N sigma from VWAP
input double InpNoChaseSig = 2.0;   //   sigma from VWAP
input bool   InpLossBlock  = false; // After a loss, no same-direction trade until a win
input bool   InpChopOn     = false; // Skip choppy sessions (too many VWAP crosses)
input double InpChopMax    = 13.5;  //   max VWAP crosses per 100 bars
input bool   InpEmaOn      = false; // Skip when the 1h EMA20 moved too fast (natural gas: worse)
input double InpEmaMax     = 1.65;  //   max 1h EMA20 move in 3 hours (x ATR)
input bool   InpMinVwOn    = false; // Skip signals too close to VWAP (min distance)
input double InpMinVwAtr   = 1.0;   //   min distance of the signal close from VWAP (x ATR)
input bool   InpMaxVwOn    = false; // Skip signals too far from VWAP (max distance)
input double InpMaxVwDist  = 5.0;   //   max distance of the signal close from VWAP, above or below
input ENUM_VW_UNIT InpMaxVwUnit = VWU_ATR; //   ...measured in ATR or in price
input bool   InpStopVwOn   = false; // Skip when the stop is beyond the VWAP
input double InpStopVwBuf  = 0.0;   //   buffer (x ATR; 0 = stop on the trade's side, -1 = up to 1 ATR past it)
input bool   InpTouchVwOn  = false; // Skip when the VWAP was touched in the last N candles
input int    InpTouchVwN   = 3;     //   N candles (1 = the signal candle only)
input bool   InpEntVwOn    = false; // Skip when the entry is too close to the VWAP
input double InpEntVwAtr   = 0.75;  //   min distance of the entry from the VWAP (x ATR)

input group "DAYS AND HOURS (YOUR time zone)"
enum ENUM_SRV_TZ { SRV_NYCLOSE = 0,   // GMT+2 winter / GMT+3 US summer time (most FX brokers)
                   SRV_FIXED   = 1,   // Fixed: the GMT offset below
                   SRV_EET     = 2,   // GMT+2 winter / GMT+3 EU summer time (EET brokers, e.g. FxPro)
                   SRV_AUTO    = 3 }; // Auto: read the broker's clock from MT5 (Strategy Tester: EU summer time)
input ENUM_SRV_TZ InpServerTz = SRV_AUTO;    // Broker server clock
input double InpServerGMT = 2.0;   // Broker server time zone if fixed (GMT +h; check Market Watch time)
input double InpUserGMT   = 5.5;   // Your time zone (GMT +h; India = 5.5)
input bool   InpDayOn     = true;  // Trade only on the ticked days
input bool   InpMon       = false; //   Monday
input bool   InpTue       = true;  //   Tuesday
input bool   InpWed       = true;  //   Wednesday
input bool   InpThu       = true;  //   Thursday
input bool   InpFri       = false; //   Friday
input bool   InpSat       = false; //   Saturday
input bool   InpSun       = false; //   Sunday
input bool   InpHoursOn   = true;  // Trade only between
input int    InpStartH    = 6;     //   start hour
input int    InpStartM    = 0;     //   start minute
input int    InpEndH      = 23;    //   end hour
input int    InpEndM      = 0;     //   end minute
enum ENUM_KZ_SHIFT { KZ_M2 = -2,  // -2 hours
                     KZ_M1 = -1,  // -1 hour
                     KZ_0  = 0,   // 0 (as listed)
                     KZ_P1 = 1,   // +1 hour
                     KZ_P2 = 2 }; // +2 hours
input bool   InpKzOn      = true;  // Trade only in kill zones (Indian time, IST)
input bool   InpKzAsia    = true;  //   Asia 05:30-09:30 IST
input bool   InpKzLon     = true;  //   London 11:30-14:30 IST (UK winter time: 1 hour later with the switch below)
input bool   InpKzNy      = true;  //   New York 16:30-19:30 IST (US winter time: 1 hour later with the switch below)
input bool   InpKzLc      = false; //   London close 19:30-21:30 IST (UK winter time: 1 hour later with the switch below)
input bool   InpKzAuto    = true;  //   follow London / New York summer time (winter: those zones 1 hour later)
input ENUM_KZ_SHIFT InpKzShift = KZ_0; //   shift all kill zones (on top of the summer time switch)

//--- EXECUTION inputs (EA only)
input group "PARTIAL PROFITS (EA only)"
input double InpP1   = 0.0;  // Close % at TP1 (0 = no partial)
input double InpP2   = 0.0;  // Close % at TP2
input double InpP3   = 0.0;  // Close % at TP3

input group "RISK AND POSITION SIZE"
input ENUM_SIZE_MODE InpSizeMode = PSZ_USD; // Position size: the base trade (the loss recovery sizes every trade from it)
input ENUM_SIZE_BY InpSizeBy = SZB_RISK;     // Base and recovery amounts are (Risk: lost at the stop; Profit: won at the final TP)
input double InpBaseRisk = 50.0;   // Base risk per trade (account currency; Fixed $ risk)
input double InpBaseLots = 0.01;   // Base lots (Fixed lots)
input double InpEqPct    = 1.0;    // Risk % of equity (% of equity at risk, and the % of equity rule)
input bool   InpCapOn    = false;  // Hard cap: max loss per trade
input double InpHardCap  = 250.0;  // Hard cap amount
input ENUM_CAP_ACTION InpCapAction = CAP_RESET; // If the risk would exceed the cap
input double InpLeverage = 100.0;  // Leverage cap 1:x (0 = broker margin only)
input double InpLotStep  = 0.0;    // Lot step (0 = broker's volume step)
input ENUM_LOT_ROUND InpLotRound = LOTR_DOWN;  // Lot rounding (nearest: 0.125 -> 0.13; never past the hard cap or leverage)
input ENUM_SMALL_LOT InpSmallLot = SMALLL_MIN; // Size below the minimum lot (e.g. 0.004 -> 0.01)

input group "COMMISSION AND BID/ASK"
input double InpSpread   = 0.16;   // Spread for sizing and earn-back (price, like TradingView's Spread; 0 = the live spread)
input double InpCommLot  = 7.0;    // Commission per lot, round trip (sizing / earn-back; FxPro gold: 7)
input bool   InpEarnBack = true;   // Extend targets to earn back commission + spread
input bool   InpBidChart = true;   // Match bid-chart levels (shift buy-side orders by the spread)

input group "STREAKS AND PAUSES"
input bool InpLStopOn = false; // Stop for the day after N losses in a row
input int  InpLStopN  = 23;    //   N losses
input bool InpWStopOn = false; // Stop for the day after N wins in a row
input int  InpWStopN  = 3;     //   N wins
input bool InpPauseOn = false; // Pause after N losses in a row
input int  InpPauseN  = 3;     //   N losses
input int  InpPauseDays = 1;   //   Days to pause (1-3)

input group "MONTHLY PROFIT LOCK"
input bool   InpMLockOn  = false;  // Stop for the month once it is up (closed profit this month, your time zone)
input double InpMLockAmt = 150.0;  //   amount (account currency)
input bool   InpPLockOn  = false;  // Lock profit once the month is up (stop when it falls back to the locked part)
input double InpPLockAt  = 500.0;  //   amount (account currency)
input double InpPLockPct = 20.0;   //   lock % of the month's highest profit (rises with new highs)
input bool   InpMRestart = false;  // Restart the loss recovery on the 1st of each month (also the profit ladder and a hard-cap stop; after a trade still open closes)

input group "RESTART MEMORY"
input bool   InpRemember = true;   // Continue after a restart (keep the loss recovery, streaks and pauses when MT5 or the EA restarts)
input bool   InpMemFresh = false;  // Start fresh once: forget the loss recovery, streaks and pauses (true + OK; set false again later)
input double InpRearmTol = 0.0;    // After a restart: market entry only if the price is at most this far ($) past the signal's entry (else skipped)

input group "FORCE-CLOSE, WEEKEND AND NEWS (YOUR time zone)"
input bool   InpFcOn      = true;  // Force-close open trades daily at
input int    InpFcH       = 23;    //   hour
input int    InpFcM       = 55;    //   minute
input bool   InpWeekendOn = true;  // Close open trades when Saturday starts
input int    InpNewsPre   = 60;    // No new trades before news (minutes)
input bool   InpDNewsOn   = true;  // Daily news window
input int    InpDNewsH    = 17;    //   start hour
input int    InpDNewsM    = 45;    //   start minute
input int    InpDNewsDur  = 30;    //   length (minutes)
input bool   InpDNewsAuto = true;  //   keep the same New York time all year (US winter time: 1 hour later)
input bool     InpN1On = false;        // News 1
input datetime InpN1T  = D'2026.01.01 23:30'; //   date and time (your time zone)
input int      InpN1Dur = 60;          //   length (minutes)
input bool     InpN2On = false;        // News 2
input datetime InpN2T  = D'2026.01.01 23:30'; //   date and time
input int      InpN2Dur = 60;          //   length (minutes)
input bool     InpN3On = false;        // News 3
input datetime InpN3T  = D'2026.01.01 23:30'; //   date and time
input int      InpN3Dur = 60;          //   length (minutes)
input bool     InpN4On = false;        // News 4
input datetime InpN4T  = D'2026.01.01 23:30'; //   date and time
input int      InpN4Dur = 60;          //   length (minutes)
input bool     InpN5On = false;        // News 5
input datetime InpN5T  = D'2026.01.01 23:30'; //   date and time
input int      InpN5Dur = 60;          //   length (minutes)

enum ENUM_LADDER { LAD_OFF   = 0,  // Off
                   LAD_LOW   = 1,  // Low (keeps 80% of the best profit, base up to 2x)
                   LAD_MED   = 2,  // Medium (keeps 70%, base up to 3x)
                   LAD_HIGH  = 3,  // High (keeps 60%, base up to 5x)
                   LAD_XHIGH = 4,  // Extra high (keeps 50%, base up to 8x)
                   LAD_MAX   = 5   // Max (keeps 40%, base up to 12x)
};
enum ENUM_CRK_PART { CPS_RECALC = 0,   // Recalculate after each win
                     CPS_FIXED  = 1 }; // Fixed when recovery starts
enum ENUM_CRK_XLIM { CXL_CAP   = 0,   // Hard cap only
                     CXL_TRADE = 1 }; // Per-trade limit ($)
enum ENUM_CRK_K { CKM_LOTS = 0,  // Lots
                  CKM_USD  = 1,  // Fixed amount (account currency)
                  CKM_PCT  = 2 };// % of the base
input group "LOSS RECOVERY"
input ENUM_REC InpRec    = REC_CRC; // Loss recovery
input int    InpRecN     = 3;      // N trades (Over N / Delayed)
input double InpRecPct   = 50.0;   // % of losses (% mode)
input double InpRecMult  = 2.0;    // Multiplier (Martingale / Grand)
input double InpRecStep  = 25.0;   // Step amount (Step-up)
input int    InpCSplit   = 2;      // Rule C / Crooks B: split the loss over this many trades
input bool   InpCrkT1    = false;   // Crooks TP1 rule (exit TP1): bank the loss at TP1 with part, rest to TP2
input ENUM_T1_STOP InpCrkT1Stop = T1S_FULL; //   ...stop before TP1 (the size is the same; the hard cap covers the real stop-out loss)
input double InpCrkT1Pct = 50.0;   //   ...% closed at TP1 (10-90; that part alone banks the whole loss)
input bool   InpCrkT1Any = false;  //   ...with any final exit (not only TP1; the rest still runs to TP2)
input bool   InpCrkCnOn  = false;  // Crooks C (and E-J): win the loss back over N wins
input int    InpCrkCn    = 1;      //   ...N (1 = all on the trade after a win, 2 = half then the rest, ...)
input ENUM_CRK_PART InpCrkPart = CPS_RECALC; // Crooks C (and E-X): recovery part size (fixed: set at the first win, the same for the N trades)
input ENUM_CRK_PR InpCrkPr = CPR_OFF; // Crooks C (and E-J): after N losing recovery trades in a row
input int    InpCrkPrN   = 2;      //   ...N losing recovery trades in a row
input double InpCrkPrPct = 50.0;   //   ...% of the loss each recovery trade goes for (the % rule, 10-100)
input int    InpCrkPrM   = 2;      //   ...M wins in a row to wait for (the wait rule)
input int    InpCrkPrD   = 4;      //   ...D trading days to skip (the skip rule; the rest of that day is skipped too)
input bool   InpCrkPrForget = false; //   ...forget the loss after the skipped days (the skip rule)
input bool   InpCrkPrAll = false;  //   ...count every day, not only the trading days (the skip rule)
input double InpCrkHgSl  = 1.0;    //   ...hedge rule: stop loss of the buy and the sell (R: 1 = the signal's own stop)
input double InpCrkHgTp  = 0.6;    //   ...hedge rule: take profit of the buy and the sell (R: 0.6 = TP1)
input ENUM_HG_UNIT InpCrkHgUnit = HGU_R; //   ...hedge rule: stop loss and take profit in R or in price
input bool   InpCrkHgForget = true; //   ...hedge rule: forget the loss after the pair (off: Crooks C goes on from the trade that closed last)
input double InpCrkELot  = 0.01;   // Crooks E / I / K / L / X and "0.01 lot after a loss": lot of the trades while a loss waits for a win (the normal size if smaller)
input double InpCrkFK    = 3.0;    // Crooks F / I: a recovery trade risks at most this many x the base risk
input double InpCrkGX    = 10.0;   // Crooks G: the loss to win back is at most this many x the base risk (the rest is accepted)
input double InpCrkHPct  = 1.0;    // Crooks H: a recovery trade risks at most this % of the equity
input double InpCrkJX    = 20.0;   // Crooks J / K: drawdown (x the base risk) at which a recovery trade is back to the base risk
input ENUM_CRK_K InpCrkKMode = CKM_LOTS; // Crooks K: careful size below the start, after a win (after a loss: the E / I lot)
input double InpCrkKLots = 0.02;   //   ...lots (Lots)
input double InpCrkKUsd  = 25.0;   //   ...amount (Fixed amount; with Size by Profit: the win at the final TP)
input double InpCrkKPct  = 50.0;   //   ...% of the base (% of the base)
input double InpCrkLZ1   = 2.0;    // Crooks L: below the start, 1 part per this many x base of drawdown (from the start)
input int    InpCrkLZ1N  = 6;      //   ...most parts below the start
input double InpCrkLZ2   = 5.0;    // Crooks L: above the start, 1 part per this many x base below the best
input int    InpCrkLZ2N  = 3;      //   ...most parts above the start
input double InpCrkLGrow = 10.0;   // Crooks L: at a new best the base grows by this % of the profit
input double InpCrkLGrowX = 4.0;   //   ...base at most this many x
input double InpCrkXStep  = 1000.0; // Crooks X: above the start, win back up to the next level every this much (account currency)
input ENUM_CRK_XLIM InpCrkXLim = CXL_CAP; // Crooks X: limit of a recovery trade
input double InpCrkXLimUsd = 500.0; //   ...per-trade limit: a recovery trade risks at most this (account currency, the loss at the stop)
input double InpMmKFrac  = 0.25;   // Kelly / Combo 4: fraction of the Kelly size (0.25 = quarter Kelly)
input int    InpMmKWin   = 100;    // Kelly / Combo 4: learn from the last this many trades (at most 200)
input int    InpMmKMin   = 30;     // Kelly / Combo 4: trades before Kelly starts (the base until then)
input int    InpMmEqN    = 20;     // Equity-curve filter / Combo 3: average of the last this many closed balances (at most 200)
input double InpMmEqLow  = 0.25;   //   ...size while the balance is under its average (x)
input double InpMmDd1    = 10.0;   // Drawdown cut / brakes: half size from this % below the best
input double InpMmDd2    = 20.0;   // Drawdown cut / brakes: quarter size from this % below the best
input int    InpMmCoolL  = 2;      // Cooling-off: after this many losses in a row ...
input int    InpMmCoolN  = 3;      //   ...skip this many signals
input double InpMmCap    = 3.0;    // Combos 1 - 5: a trade risks at most this % of the equity
input double InpMmC3Pct  = 1.5;    // Combo 3: % of the equity at risk
input double InpMmC5Share = 30.0;  // Combo 5: above the start, the recovery extra at most this % of the profit
input ENUM_LADDER InpLadder = LAD_OFF; // Profit ladder (Crooks F-K): risk appetite once the profit target is reached
input double InpLadT     = 1000.0; //   ...profit target before the risk goes up ($, closed profit of this EA)
input int    InpParN     = 3;      // Paroli: wins before reset
input int    InpDelayN   = 2;      // Delayed: losses before recovery starts

enum ENUM_TBL_POS { TBL_TOP_RIGHT    = 0,  // Top right
                    TBL_TOP_LEFT     = 1,  // Top left
                    TBL_BOTTOM_RIGHT = 2,  // Bottom right
                    TBL_BOTTOM_LEFT  = 3 };// Bottom left
input group "DISPLAY (chart and Strategy Tester visualization)"
input bool   InpDraw      = true;              // Show trade markings (entry, stop, targets, result)
input int    InpMaxDrawn  = 0;                 //   trades kept on the chart (0 = all)
input color  InpColTarget = clrMediumSeaGreen; //   target box and TP lines
input color  InpColStop   = clrIndianRed;      //   stop box
input color  InpColEntry  = clrDodgerBlue;     //   entry line and armed limit
input bool   InpVwapShow  = true;              // Show the VWAP line (the one the EA trades on)
input color  InpVwapColor = C'77,208,225';     //   VWAP color
input int    InpVwapWidth = 2;                 //   VWAP line width (1-5)
input int    InpVwapBars  = 1500;              //   bars of VWAP drawn (50-20000; older parts are removed)
input bool   InpShowTable = true;              // Show the table
input ENUM_TBL_POS InpTablePos = TBL_TOP_RIGHT;//   table position
input int    InpTableFont = 8;                 //   table font size

input group "GENERAL"
input long   InpMagic    = 240611; // Magic number
input int    InpWarmBars = 5000;   // Bars used to warm up the engine (VWAP / ATR / counters / SMC structure / state)

#define  SN_RING 256
#define  MM_MAX 200

//=== v7.0 SMC ORDER BLOCK + FVG (setup 3): the engine of the "SMC Order Block + FVG Strategy v1.0" - its market structure (main BOS / CHOCH
//=== with sweeps, inducement and the higher-timeframe sweep check, internal iBOS / iCHOCH, inner nBOS / nCHOCH), its legs and its order blocks
//=== (candle 1 of a 3-candle fair value gap). A line-by-line port of the SMC block of the TradingView strategy, every step in the same order.
//=== "na" (no value yet) is SM_NA for a price and SM_NB for a bar index ===
#define  SM_NA   (-1.0e300)
#define  SM_NB   LONG_MIN
#define  SM_BUF  5152      // high / low / direction of the last bars (TradingView: trimmed to the last 4,900 above 5,150)
#define  SM_MS   200       // minor swings
#define  SM_MN   300       // main and alternating pivots
#define  SM_OB   160       // order blocks waiting for their entry (151 at most)

bool SmNa(double v) { return v < -1.0e299; }
bool SmNb(long b)   { return b == SM_NB; }

struct SSmTr   // the three-candle pullback swing tracker
{
   bool   isHigh;
   double potential;
   long   potentialBar;
   int    count;
   double refLevel;
   bool   swept;
};
struct SSmLn   // a main structure level (ceiling / floor) with its sweep, reference and inducement (IDM); on = false: none
{
   bool   on;
   long   x1;
   double price;
   int    sid;
   long   born;
   double swpP;
   long   swpB;
   double refP;
   double idmP;
   long   idmB;
   bool   idmHit;
   bool   swpT;
};
struct SSmLv   // the internal (1) or inner (2) structure: trend, anchor, ceiling (c) and floor (f)
{
   int    tr;
   long   anc;
   double cP;
   long   cB;
   long   cBorn;
   double cSwp;
   long   cSwpB;
   bool   cSwpT;
   double cRef;
   double cIdmP;
   bool   cIdmHit;
   double fP;
   long   fB;
   long   fBorn;
   double fSwp;
   long   fSwpB;
   bool   fSwpT;
   double fRef;
   double fIdmP;
   bool   fIdmHit;
};
struct SSmLg   // a structure's leg: direction, start bar, break bar, higher-timeframe close time, oldest OB, start price, extreme, broken level
{
   int    d;
   long   s;
   long   k;
   long   t;
   long   o;
   double p;
   double x;
   double l;
};
struct SSmOb   // an order block waiting for its entry
{
   long   uid;
   int    d;
   long   b1;
   double ent;
   double sl;
};

class CSmc
{
public:
   double bufHi[SM_BUF];
   double bufLo[SM_BUF];
   int    bufDir[SM_BUF];
   int    nBuf;
   long   msLoB[SM_MS];
   double msLoP[SM_MS];
   int    nMsLo;
   long   msHiB[SM_MS];
   double msHiP[SM_MS];
   int    nMsHi;
   long   mnHiB[SM_MN];
   int    nMnHi;
   long   mnLoB[SM_MN];
   int    nMnLo;
   double pvHiP[SM_MN];
   long   pvHiB[SM_MN];
   int    nPvHi;
   double pvLoP[SM_MN];
   long   pvLoB[SM_MN];
   int    nPvLo;
   SSmTr  hiT;
   SSmTr  loT;
   SSmTr  aHiT;
   SSmTr  aLoT;
   bool   huntHi;
   bool   huntLo;
   double lastAHiP;
   double lastALoP;
   int    trendDir;
   SSmLn  ceilS;
   SSmLn  florS;
   double allHi;
   double allLo;
   SSmLv  iL;
   SSmLv  nL;
   SSmLg  lgC[3];
   SSmLg  lgN[3];
   SSmOb  obA[SM_OB];
   int    nOb;
   long   uid;
   //--- this bar
   long   bar;
   long   tm;
   long   tmC;
   long   swEnd;
   double bO;
   double bH;
   double bL;
   double bC;
   //--- settings (Init)
   double cfTick;
   double cfPip;
   int    cfCs;
   int    cfHtf;
   bool   cfSwOn;

          CSmc();
   void   Init();
   void   Reset();
   void   Bar(long b, int s, int &sig, double &ent, double &stp);
   double AutoPip();
   long   HtfEnd(long t);
   double RTick(double v);
   double Dist(double v, double ref);
   void   TrNew(SSmTr &t, bool hi);
   void   LnClr(SSmLn &ln);
   void   LvClr(SSmLv &v);
   void   LgClr(SSmLg &g);
   void   MsPush(bool lo, long b, double p);
   void   MnPush(bool hi, long b);
   void   PvPush(bool hi, double p, long b);
   void   ObDel(int i);
   void   Upd(SSmTr &t, double swpLvl, double &cfP, long &cfB);
   void   Ret(long fromBar, bool findHigh, bool inc, double &p, long &b);
   void   Rearm(SSmTr &t, double p, long b);
   void   Here(SSmTr &t);
   bool   IsSw(long pb, bool isHigh, int k);
   bool   Conf(int which, long swpB);
   void   Idm(long pivB, bool isCeil, double &ip, long &ib, bool &hit);
   void   Ln(SSmLn &ln, double p, long b, int sid);
   void   LgSet(int k, int d, long sb, double sp, double lvl, bool strong);
   bool   Lv(SSmLv &v, int k, long anchor, bool blocked, double aPhP, long aPhB, double aPlP, long aPlB);
   void   Eng(double lo1, double lo2, double hi1, double hi2);
   bool   ObIn(int i, int k);
   bool   ObSup(int i);
   void   ObStep(bool up, bool dn, double t1h, double l1l, double pc1, int &sig, double &ent, double &stp);
};

CSmc::CSmc()
{
   cfTick = 0.01; cfPip = 0.1; cfCs = 300; cfHtf = 900; cfSwOn = false;
   Reset();
}

//--- the settings that follow from the inputs and the chart
void CSmc::Init()
{
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   cfTick = ts > 0 ? ts : _Point;
   cfPip = InpSmPip > 0 ? InpSmPip : AutoPip();
   cfCs = PeriodSeconds(_Period);
   cfHtf = InpSmHtf == SMH_M5 ? 300 : InpSmHtf == SMH_M15 ? 900 : InpSmHtf == SMH_H1 ? 3600 : InpSmHtf == SMH_H4 ? 14400 : InpSmHtf == SMH_D1 ? 86400 :
           cfCs < 300 ? 300 : cfCs < 900 ? 900 : cfCs < 3600 ? 3600 : cfCs < 14400 ? 14400 : cfCs < 86400 ? 86400 : cfCs < 604800 ? 604800 : 2592000;
   cfSwOn = InpSmSwp && cfHtf > cfCs;                   // a higher timeframe that is not above the chart's switches the sweep check off
}

//--- everything back to the start (no bars seen)
void CSmc::Reset()
{
   nBuf = 0; nMsLo = 0; nMsHi = 0; nMnHi = 0; nMnLo = 0; nPvHi = 0; nPvLo = 0; nOb = 0; uid = 0;
   TrNew(hiT, true); TrNew(loT, false); TrNew(aHiT, true); TrNew(aLoT, false);
   huntHi = true; huntLo = true; lastAHiP = SM_NA; lastALoP = SM_NA; trendDir = 0;
   LnClr(ceilS); LnClr(florS);
   allHi = SM_NA; allLo = SM_NA;
   LvClr(iL); LvClr(nL);
   for(int k = 0; k < 3; k++) { LgClr(lgC[k]); LgClr(lgN[k]); }
   bar = -1; tm = 0; tmC = 0; swEnd = 0; bO = 0; bH = 0; bL = 0; bC = 0;
}

//--- pip size 0 = auto: gold 0.1, silver 0.01, forex 0.0001 (JPY 0.01), else 10 x the tick size
double CSmc::AutoPip()
{
   string sy = _Symbol;
   StringToUpper(sy);
   if(StringFind(sy, "XAU") >= 0 || StringFind(sy, "GOLD") >= 0) return 0.1;
   if(StringFind(sy, "XAG") >= 0 || StringFind(sy, "SILVER") >= 0) return 0.01;
   ENUM_SYMBOL_CALC_MODE cm = (ENUM_SYMBOL_CALC_MODE)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_CALC_MODE);
   if(cm == SYMBOL_CALC_MODE_FOREX || cm == SYMBOL_CALC_MODE_FOREX_NO_LEVERAGE) return SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT) == "JPY" ? 0.01 : 0.0001;
   return 10.0 * cfTick;
}

//--- the close time of the higher-timeframe candle of the bar that opens at t (the broker's server time, like MT5's own candles); without the
//--- sweep check the bar's own close time
long CSmc::HtfEnd(long t)
{
   if(!cfSwOn) return t + cfCs;
   if(cfHtf <= 86400) return (t / cfHtf + 1) * cfHtf;
   if(cfHtf == 604800) return ((t - 259200) / 604800 + 1) * 604800 + 259200;   // the week starts on Sunday 00:00
   MqlDateTime dt;
   TimeToStruct((datetime)t, dt);
   int yy = dt.year, mm = dt.mon + 1;
   if(mm > 12) { mm = 1; yy++; }
   return (long)StringToTime(StringFormat("%04d.%02d.01 00:00", yy, mm));
}

double CSmc::RTick(double v) { return MathFloor(v / cfTick + 0.5) * cfTick; }   // TradingView math.round_to_mintick
double CSmc::Dist(double v, double ref) { return InpSmUnit == SMU_PIPS ? v * cfPip : InpSmUnit == SMU_PCT ? ref * v / 100.0 : v; }

void CSmc::TrNew(SSmTr &t, bool hi) { t.isHigh = hi; t.potential = SM_NA; t.potentialBar = SM_NB; t.count = 0; t.refLevel = SM_NA; t.swept = false; }
void CSmc::LnClr(SSmLn &ln)
{
   ln.on = false; ln.x1 = SM_NB; ln.price = SM_NA; ln.sid = 0; ln.born = SM_NB; ln.swpP = SM_NA; ln.swpB = SM_NB; ln.refP = SM_NA;
   ln.idmP = SM_NA; ln.idmB = SM_NB; ln.idmHit = false; ln.swpT = false;
}
void CSmc::LvClr(SSmLv &v)
{
   v.tr = 0; v.anc = SM_NB;
   v.cP = SM_NA; v.cB = SM_NB; v.cBorn = SM_NB; v.cSwp = SM_NA; v.cSwpB = SM_NB; v.cSwpT = false; v.cRef = SM_NA; v.cIdmP = SM_NA; v.cIdmHit = false;
   v.fP = SM_NA; v.fB = SM_NB; v.fBorn = SM_NB; v.fSwp = SM_NA; v.fSwpB = SM_NB; v.fSwpT = false; v.fRef = SM_NA; v.fIdmP = SM_NA; v.fIdmHit = false;
}
void CSmc::LgClr(SSmLg &g) { g.d = 0; g.s = 0; g.k = 0; g.t = 0; g.o = -1; g.p = 0.0; g.x = 0.0; g.l = 0.0; }

//--- the swing lists keep their newest entries (a push beyond the size drops the oldest)
void CSmc::MsPush(bool lo, long b, double p)
{
   if(lo)
   {
      if(nMsLo >= SM_MS) { for(int j = 1; j < nMsLo; j++) { msLoB[j - 1] = msLoB[j]; msLoP[j - 1] = msLoP[j]; } nMsLo--; }
      msLoB[nMsLo] = b; msLoP[nMsLo] = p; nMsLo++;
   }
   else
   {
      if(nMsHi >= SM_MS) { for(int j = 1; j < nMsHi; j++) { msHiB[j - 1] = msHiB[j]; msHiP[j - 1] = msHiP[j]; } nMsHi--; }
      msHiB[nMsHi] = b; msHiP[nMsHi] = p; nMsHi++;
   }
}
void CSmc::MnPush(bool hi, long b)
{
   if(hi)
   {
      if(nMnHi >= SM_MN) { for(int j = 1; j < nMnHi; j++) mnHiB[j - 1] = mnHiB[j]; nMnHi--; }
      mnHiB[nMnHi] = b; nMnHi++;
   }
   else
   {
      if(nMnLo >= SM_MN) { for(int j = 1; j < nMnLo; j++) mnLoB[j - 1] = mnLoB[j]; nMnLo--; }
      mnLoB[nMnLo] = b; nMnLo++;
   }
}
void CSmc::PvPush(bool hi, double p, long b)
{
   if(hi)
   {
      if(nPvHi >= SM_MN) { for(int j = 1; j < nPvHi; j++) { pvHiP[j - 1] = pvHiP[j]; pvHiB[j - 1] = pvHiB[j]; } nPvHi--; }
      pvHiP[nPvHi] = p; pvHiB[nPvHi] = b; nPvHi++;
   }
   else
   {
      if(nPvLo >= SM_MN) { for(int j = 1; j < nPvLo; j++) { pvLoP[j - 1] = pvLoP[j]; pvLoB[j - 1] = pvLoB[j]; } nPvLo--; }
      pvLoP[nPvLo] = p; pvLoB[nPvLo] = b; nPvLo++;
   }
}
void CSmc::ObDel(int i)
{
   for(int j = i + 1; j < nOb; j++) obA[j - 1] = obA[j];
   nOb--;
}

//--- the swing tracker on this bar: a new extreme restarts the count; three pullback candles (two after a sweep with rule 3) confirm the
//--- extreme (cfP / cfB: the confirmed swing, else na)
void CSmc::Upd(SSmTr &t, double swpLvl, double &cfP, long &cfB)
{
   cfP = SM_NA; cfB = SM_NB;
   double pbBd = MathAbs(bC - bO);
   double pbWk = MathMax(bH - MathMax(bO, bC), MathMin(bO, bC) - bL);
   bool   pb   = (t.isHigh ? bC < bO : bC > bO) && (!(InpSmPbBody || InpSmPbRef) || pbBd > pbWk);
   double pbRf = InpSmPbRef ? (t.isHigh ? MathMin(bO, bC) : MathMax(bO, bC)) : (t.isHigh ? bL : bH);
   if(SmNa(t.potential) || (t.isHigh ? bH >= t.potential : bL <= t.potential))
   {
      t.potential = t.isHigh ? bH : bL; t.potentialBar = bar; t.count = pb ? 1 : 0; t.refLevel = pb ? pbRf : SM_NA; t.swept = false;
   }
   else
   {
      if(!SmNa(swpLvl) && (t.isHigh ? bL < swpLvl : bH > swpLvl)) t.swept = true;
      if(pb)
      {
         bool bey = !SmNa(t.refLevel) && (t.isHigh ? bC < t.refLevel : bC > t.refLevel);
         if(t.count == 0) { t.count = 1; t.refLevel = pbRf; }
         else if(t.count == 1 && bey && !t.swept) { t.count = 2; t.refLevel = pbRf; }
         else if(bey)
         {
            cfP = t.potential; cfB = t.potentialBar;
            t.potential = t.isHigh ? bH : bL; t.potentialBar = bar; t.count = 1; t.refLevel = pbRf; t.swept = false;
         }
      }
   }
}

//--- the highest high (findHigh) / lowest low of the bars after fromBar up to the previous bar (inc: up to this bar); a tie goes to the later bar
void CSmc::Ret(long fromBar, bool findHigh, bool inc, double &p, long &b)
{
   p = SM_NA; b = SM_NB;
   int jEnd = inc ? nBuf - 1 : nBuf - 2;
   if(jEnd < 0 || SmNb(fromBar)) return;
   long j0 = fromBar - bar + nBuf;
   if(j0 > jEnd) j0 = jEnd;
   if(j0 < 0) j0 = 0;
   for(int j = (int)j0; j <= jEnd; j++)
   {
      double v = findHigh ? bufHi[j] : bufLo[j];
      if(SmNa(p) || (findHigh ? v >= p : v <= p)) { p = v; b = bar - nBuf + 1 + j; }
   }
}

//--- restart a tracker from an earlier extreme (its candle decides the first pullback count) / from this bar
void CSmc::Rearm(SSmTr &t, double p, long b)
{
   long idx = SmNb(b) ? -1 : b - bar + nBuf - 1;
   int  dr  = idx >= 0 && idx <= nBuf - 1 ? bufDir[(int)idx] : 0;
   bool pb  = t.isHigh ? dr == -1 : dr == 1;
   t.potential = p; t.potentialBar = b; t.count = pb ? 1 : 0; t.swept = false;
   t.refLevel = SM_NA;
   if(pb) t.refLevel = t.isHigh ? bufLo[(int)idx] : bufHi[(int)idx];
}
void CSmc::Here(SSmTr &t)
{
   bool pb = t.isHigh ? bC < bO : bC > bO;
   t.potential = t.isHigh ? bH : bL; t.potentialBar = bar; t.count = pb ? 1 : 0; t.refLevel = pb ? (t.isHigh ? bL : bH) : SM_NA; t.swept = false;
}

//--- internal pivot strength: none of the k bars before the pivot goes beyond it
bool CSmc::IsSw(long pb, bool isHigh, int k)
{
   if(SmNb(pb)) return false;
   long idx = pb - bar + nBuf - 1;
   if(idx - k < 0 || idx > nBuf - 1) return false;
   double pv = isHigh ? bufHi[(int)idx] : bufLo[(int)idx];
   for(int j = 1; j <= k; j++)
   {
      double v = isHigh ? bufHi[(int)idx - j] : bufLo[(int)idx - j];
      if(isHigh ? v > pv : v < pv) return false;
   }
   return true;
}

//--- a sweep high / low that was itself confirmed as a pivot (which: 0 / 1 the main highs / lows, 2 / 3 the alternating highs / lows)
bool CSmc::Conf(int which, long swpB)
{
   int n = which == 0 ? nMnHi : which == 1 ? nMnLo : which == 2 ? nPvHi : nPvLo;
   if(SmNb(swpB) || n <= 0) return false;
   for(int i = n - 1; i >= 0; i--)
   {
      long cb = which == 0 ? mnHiB[i] : which == 1 ? mnLoB[i] : which == 2 ? pvHiB[i] : pvLoB[i];
      if(cb == swpB) return true;
      if(cb < swpB) break;
   }
   return false;
}

//--- the inducement (IDM) of a level at bar pivB: the last minor swing before it (a low for a ceiling), and whether price already took it
void CSmc::Idm(long pivB, bool isCeil, double &ip, long &ib, bool &hit)
{
   ip = SM_NA; ib = SM_NB; hit = false;
   int n = isCeil ? nMsLo : nMsHi;
   for(int i = n - 1; i >= 0; i--)
   {
      long cb = isCeil ? msLoB[i] : msHiB[i];
      if(cb < pivB) { ip = isCeil ? msLoP[i] : msHiP[i]; ib = cb; break; }
   }
   if(!SmNa(ip))
   {
      double xp = SM_NA; long xb = SM_NB;
      Ret(pivB, !isCeil, false, xp, xb);
      hit = (!SmNa(xp) && (isCeil ? xp < ip : xp > ip)) || (isCeil ? bL < ip : bH > ip);
   }
}

//--- a new main level (sid 0 / 2 ceiling, 1 / 3 floor) with its inducement
void CSmc::Ln(SSmLn &ln, double p, long b, int sid)
{
   ln.on = true; ln.x1 = b; ln.price = p; ln.sid = sid; ln.born = bar;
   ln.swpP = SM_NA; ln.swpB = SM_NB; ln.refP = SM_NA; ln.swpT = false;
   double ip = SM_NA; long ib = SM_NB; bool ih = false;
   Idm(b, sid == 0 || sid == 2, ip, ib, ih);
   ln.idmP = ip; ln.idmB = ib; ln.idmHit = ih;
}

//--- a BOS / CHOCH of structure k (0 main, 1 internal, 2 inner) starts its leg: confirmed now, or after the higher-timeframe candle closes beyond
void CSmc::LgSet(int k, int d, long sb, double sp, double lvl, bool strong)
{
   if(SmNb(sb) || SmNa(sp) || !(strong || !InpSmStr)) return;
   double xp = SM_NA; long xb = SM_NB;
   Ret(sb - 1, d == 1, true, xp, xb);
   double xv = SmNa(xp) ? (d == 1 ? bH : bL) : xp;
   if(cfSwOn) { lgN[k].d = d; lgN[k].s = sb; lgN[k].k = bar; lgN[k].t = swEnd; lgN[k].o = -1; lgN[k].p = sp; lgN[k].x = xv; lgN[k].l = lvl; }
   else       { lgC[k].d = d; lgC[k].s = sb; lgC[k].k = bar; lgC[k].t = swEnd; lgC[k].o = -1; lgC[k].p = sp; lgC[k].x = xv; lgC[k].l = lvl; }
}

//--- the internal (k 1) / inner (k 2) structure on this bar; true on its BOS / CHOCH
bool CSmc::Lv(SSmLv &v, int k, long anchor, bool blocked, double aPhP, long aPhB, double aPlP, long aPlB)
{
   bool evt = false;
   double ip = SM_NA; long ib = SM_NB; bool ih = false;
   if(SmNb(v.anc) && !SmNb(anchor))
   {
      v.anc = anchor;
      if(SmNa(v.cP) && nPvHi > 0)
         for(int j = 0; j <= nPvHi - 1; j++)
         {
            long jb = pvHiB[j];
            if(jb > v.anc && bC < pvHiP[j] && (InpSmPivK <= 1 || IsSw(jb, true, InpSmPivK)))
            {
               v.cP = pvHiP[j]; v.cB = jb; v.cBorn = bar;
               Idm(jb, true, ip, ib, ih); v.cIdmP = ip; v.cIdmHit = ih;
               break;
            }
         }
      if(SmNa(v.fP) && nPvLo > 0)
         for(int j = 0; j <= nPvLo - 1; j++)
         {
            long jb = pvLoB[j];
            if(jb > v.anc && bC > pvLoP[j] && (InpSmPivK <= 1 || IsSw(jb, false, InpSmPivK)))
            {
               v.fP = pvLoP[j]; v.fB = jb; v.fBorn = bar;
               Idm(jb, false, ip, ib, ih); v.fIdmP = ip; v.fIdmHit = ih;
               break;
            }
         }
   }
   if(blocked || SmNb(v.anc)) return evt;
   if(!SmNa(aPhP) && aPhB > v.anc && bC < aPhP && (InpSmPivK <= 1 || IsSw(aPhB, true, InpSmPivK)) && SmNa(v.cP))
   {
      v.cP = aPhP; v.cB = aPhB; v.cBorn = bar; v.cSwp = SM_NA; v.cSwpB = SM_NB; v.cRef = SM_NA;
      Idm(aPhB, true, ip, ib, ih); v.cIdmP = ip; v.cIdmHit = ih;
   }
   if(!SmNa(aPlP) && aPlB > v.anc && bC > aPlP && (InpSmPivK <= 1 || IsSw(aPlB, false, InpSmPivK)) && SmNa(v.fP))
   {
      v.fP = aPlP; v.fB = aPlB; v.fBorn = bar; v.fSwp = SM_NA; v.fSwpB = SM_NB; v.fRef = SM_NA;
      Idm(aPlB, false, ip, ib, ih); v.fIdmP = ip; v.fIdmHit = ih;
   }
   if(!SmNa(v.cP) && !v.cIdmHit && !SmNa(v.cIdmP) && bL < v.cIdmP) v.cIdmHit = true;
   if(!SmNa(v.fP) && !v.fIdmHit && !SmNa(v.fIdmP) && bH > v.fIdmP) v.fIdmHit = true;
   // the ceiling: a close above it is a BOS / CHOCH up, a wick above it a sweep
   if(!SmNa(v.cP) && !SmNb(v.cBorn) && bar > v.cBorn)
   {
      if(bC > v.cP && (v.tr != 1 || !InpSmAlt || v.cIdmHit || SmNa(v.cIdmP)))
      {
         evt = true;
         double rpU = SM_NA; long rbU = SM_NB;
         Ret(v.cB, false, true, rpU, rbU);
         LgSet(k, 1, rbU, rpU, v.cP, v.cIdmHit);
         if(!SmNa(rpU))
         {
            v.fP = rpU; v.fB = rbU; v.fBorn = bar; v.fSwp = SM_NA; v.fSwpB = SM_NB; v.fRef = SM_NA;
            Idm(rbU, false, ip, ib, ih); v.fIdmP = ip; v.fIdmHit = ih;
         }
         v.tr = 1; v.cP = SM_NA; v.cB = SM_NB; v.cBorn = SM_NB; v.cSwp = SM_NA; v.cSwpB = SM_NB; v.cRef = SM_NA; v.cIdmP = SM_NA; v.cIdmHit = false;
      }
      else
      {
         if(bH > v.cP)
         {
            if(SmNa(v.cRef)) { double rfU = SM_NA; long rfbU = SM_NB; Ret(v.cB, false, false, rfU, rfbU); v.cRef = rfU; }
            if(SmNa(v.cSwp) || bH > v.cSwp) { v.cSwp = bH; v.cSwpB = bar; v.cSwpT = false; }
            if(InpSmAlt && !v.cIdmHit && !SmNa(v.cIdmP) && bC > v.cP && !SmNa(v.cSwp))
            {
               long amB = v.cSwpB;
               v.cP = v.cSwp; v.cB = amB; v.cBorn = bar; v.cSwp = SM_NA; v.cSwpB = SM_NB; v.cSwpT = false; v.cRef = SM_NA;
               Idm(amB, true, ip, ib, ih); v.cIdmP = ip; v.cIdmHit = ih;
            }
         }
         if(!SmNb(v.cSwpB) && v.cSwpB == bar && v.tr == 1 && !SmNa(v.cRef) && bL < v.cRef) v.cSwpT = true;
         if(v.tr == 1 && !SmNa(v.cSwp) && !SmNa(v.cRef) && bL < v.cRef && (!v.cSwpT || Conf(2, v.cSwpB)))
         {
            v.cP = v.cSwp; v.cBorn = bar; v.cSwp = SM_NA; v.cSwpB = SM_NB; v.cRef = SM_NA;
            Idm(v.cB, true, ip, ib, ih); v.cIdmP = ip; v.cIdmHit = ih;
         }
      }
   }
   // the floor: a close below it is a BOS / CHOCH down, a wick below it a sweep
   if(!SmNa(v.fP) && !SmNb(v.fBorn) && bar > v.fBorn)
   {
      if(bC < v.fP && (v.tr != -1 || !InpSmAlt || v.fIdmHit || SmNa(v.fIdmP)))
      {
         evt = true;
         double rpD = SM_NA; long rbD = SM_NB;
         Ret(v.fB, true, true, rpD, rbD);
         LgSet(k, -1, rbD, rpD, v.fP, v.fIdmHit);
         if(!SmNa(rpD))
         {
            v.cP = rpD; v.cB = rbD; v.cBorn = bar; v.cSwp = SM_NA; v.cSwpB = SM_NB; v.cRef = SM_NA;
            Idm(rbD, true, ip, ib, ih); v.cIdmP = ip; v.cIdmHit = ih;
         }
         v.tr = -1; v.fP = SM_NA; v.fB = SM_NB; v.fBorn = SM_NB; v.fSwp = SM_NA; v.fSwpB = SM_NB; v.fRef = SM_NA; v.fIdmP = SM_NA; v.fIdmHit = false;
      }
      else
      {
         if(bL < v.fP)
         {
            if(SmNa(v.fRef)) { double rfD = SM_NA; long rfbD = SM_NB; Ret(v.fB, true, false, rfD, rfbD); v.fRef = rfD; }
            if(SmNa(v.fSwp) || bL < v.fSwp) { v.fSwp = bL; v.fSwpB = bar; v.fSwpT = false; }
            if(InpSmAlt && !v.fIdmHit && !SmNa(v.fIdmP) && bC < v.fP && !SmNa(v.fSwp))
            {
               long amB2 = v.fSwpB;
               v.fP = v.fSwp; v.fB = amB2; v.fBorn = bar; v.fSwp = SM_NA; v.fSwpB = SM_NB; v.fSwpT = false; v.fRef = SM_NA;
               Idm(amB2, false, ip, ib, ih); v.fIdmP = ip; v.fIdmHit = ih;
            }
         }
         if(!SmNb(v.fSwpB) && v.fSwpB == bar && v.tr == -1 && !SmNa(v.fRef) && bH > v.fRef) v.fSwpT = true;
         if(v.tr == -1 && !SmNa(v.fSwp) && !SmNa(v.fRef) && bH > v.fRef && (!v.fSwpT || Conf(3, v.fSwpB)))
         {
            v.fP = v.fSwp; v.fBorn = bar; v.fSwp = SM_NA; v.fSwpB = SM_NB; v.fRef = SM_NA;
            Idm(v.fB, false, ip, ib, ih); v.fIdmP = ip; v.fIdmHit = ih;
         }
      }
   }
   return evt;
}

//--- the structure engine on a closed bar (lo1 / lo2 / hi1 / hi2 = the low / high of the previous two bars)
void CSmc::Eng(double lo1, double lo2, double hi1, double hi2)
{
   bufHi[nBuf] = bH; bufLo[nBuf] = bL; bufDir[nBuf] = bC > bO ? 1 : (bC < bO ? -1 : 0); nBuf++;
   if(nBuf > 5150)
   {
      int off = nBuf - 4900;
      for(int j = 0; j < 4900; j++) { bufHi[j] = bufHi[j + off]; bufLo[j] = bufLo[j + off]; bufDir[j] = bufDir[j + off]; }
      nBuf = 4900;
   }
   allHi = SmNa(allHi) ? bH : MathMax(allHi, bH);
   allLo = SmNa(allLo) ? bL : MathMin(allLo, bL);
   if(bar >= 2)
   {
      if(lo1 < lo2 && lo1 < bL) MsPush(true, bar - 1, lo1);
      if(hi1 > hi2 && hi1 > bH) MsPush(false, bar - 1, hi1);
   }
   double phP = SM_NA, plP = SM_NA; long phB = SM_NB, plB = SM_NB;
   Upd(hiT, InpSmPbSwp && florS.on ? florS.price : SM_NA, phP, phB);
   Upd(loT, InpSmPbSwp && ceilS.on ? ceilS.price : SM_NA, plP, plB);
   if(!SmNa(phP)) MnPush(true, phB);
   if(!SmNa(plP)) MnPush(false, plB);
   // alternating swings (high, low, high ...) for the internal and inner structures
   double aPhP = SM_NA, aPlP = SM_NA; long aPhB = SM_NB, aPlB = SM_NB;
   if(huntHi) Upd(aHiT, InpSmPbSwp ? iL.fP : SM_NA, aPhP, aPhB);
   if(huntLo) Upd(aLoT, InpSmPbSwp ? iL.cP : SM_NA, aPlP, aPlB);
   if(!SmNa(aPhP))
   {
      huntHi = false; huntLo = true; lastAHiP = aPhP;
      double rlp = SM_NA; long rlb = SM_NB;
      Ret(aPhB, false, false, rlp, rlb);
      bool atNow = SmNa(rlp) || bL <= rlp;
      Rearm(aLoT, atNow ? bL : rlp, atNow ? bar : rlb);
   }
   if(!SmNa(aPlP))
   {
      huntLo = false; huntHi = true; lastALoP = aPlP;
      double rhp = SM_NA; long rhb = SM_NB;
      Ret(aPlB, true, false, rhp, rhb);
      bool atNowH = SmNa(rhp) || bH >= rhp;
      Rearm(aHiT, atNowH ? bH : rhp, atNowH ? bar : rhb);
   }
   if(!huntHi && !SmNa(lastAHiP) && bH >= lastAHiP) { huntHi = true; huntLo = false; Here(aHiT); }
   else if(!huntLo && !SmNa(lastALoP) && bL <= lastALoP) { huntLo = true; huntHi = false; Here(aLoT); }
   if(!SmNa(aPhP)) PvPush(true, aPhP, aPhB);
   if(!SmNa(aPlP)) PvPush(false, aPlP, aPlB);
   // main structure: adopt the levels, inducement, BOS / CHOCH, sweeps
   if(!SmNa(phP))
   {
      bool cSw = false, cEq = false;
      if(ceilS.on) { cSw = !SmNa(ceilS.swpP); cEq = phP == ceilS.price; }
      if(trendDir == 0 ? (phP >= allHi && !cSw && !cEq) : !ceilS.on) Ln(ceilS, phP, phB, trendDir == -1 ? 2 : 0);
   }
   if(!SmNa(plP))
   {
      bool fSw = false, fEq = false;
      if(florS.on) { fSw = !SmNa(florS.swpP); fEq = plP == florS.price; }
      if(trendDir == 0 ? (plP <= allLo && !fSw && !fEq) : !florS.on) Ln(florS, plP, plB, trendDir == 1 ? 3 : 1);
   }
   if(ceilS.on && !ceilS.idmHit && !SmNa(ceilS.idmP) && bL < ceilS.idmP) ceilS.idmHit = true;
   if(florS.on && !florS.idmHit && !SmNa(florS.idmP) && bH > florS.idmP) florS.idmHit = true;
   bool evM = false;
   if(ceilS.on && bar > ceilS.born)
   {
      if(bC > ceilS.price && (trendDir == -1 || !InpSmAlt || ceilS.idmHit || SmNa(ceilS.idmP)))
      {
         evM = true;
         double rpC = SM_NA; long rbC = SM_NB;
         Ret(ceilS.x1, false, true, rpC, rbC);
         LgSet(0, 1, rbC, rpC, ceilS.price, ceilS.idmHit);
         if(!SmNa(rpC)) Ln(florS, rpC, rbC, 3);
         trendDir = 1;
         LnClr(ceilS);
      }
      else
      {
         if(bH > ceilS.price)
         {
            if(SmNa(ceilS.swpP) || bH > ceilS.swpP) { ceilS.swpP = bH; ceilS.swpB = bar; ceilS.swpT = false; }
            if(InpSmAlt && !ceilS.idmHit && !SmNa(ceilS.idmP) && bC > ceilS.price && !SmNa(ceilS.swpP)) Ln(ceilS, ceilS.swpP, ceilS.swpB, ceilS.sid);
         }
         if(!SmNa(ceilS.swpP) && SmNa(ceilS.refP)) { double rfC = SM_NA; long rfbC = SM_NB; Ret(ceilS.x1, false, false, rfC, rfbC); ceilS.refP = rfC; }
         if(!SmNb(ceilS.swpB) && ceilS.swpB == bar && trendDir == 1 && !SmNa(ceilS.refP) && bL < ceilS.refP) ceilS.swpT = true;
         if(trendDir == 1 && !SmNa(ceilS.swpP) && !SmNa(ceilS.refP) && bL < ceilS.refP && (!ceilS.swpT || Conf(0, ceilS.swpB)))
            Ln(ceilS, ceilS.swpP, ceilS.x1, ceilS.sid);
      }
   }
   if(florS.on && bar > florS.born)
   {
      if(bC < florS.price && (trendDir == 1 || !InpSmAlt || florS.idmHit || SmNa(florS.idmP)))
      {
         evM = true;
         double rpF = SM_NA; long rbF = SM_NB;
         Ret(florS.x1, true, true, rpF, rbF);
         LgSet(0, -1, rbF, rpF, florS.price, florS.idmHit);
         if(!SmNa(rpF)) Ln(ceilS, rpF, rbF, 2);
         trendDir = -1;
         LnClr(florS);
      }
      else
      {
         if(bL < florS.price)
         {
            if(SmNa(florS.swpP) || bL < florS.swpP) { florS.swpP = bL; florS.swpB = bar; florS.swpT = false; }
            if(InpSmAlt && !florS.idmHit && !SmNa(florS.idmP) && bC < florS.price && !SmNa(florS.swpP)) Ln(florS, florS.swpP, florS.swpB, florS.sid);
         }
         if(!SmNa(florS.swpP) && SmNa(florS.refP)) { double rfF = SM_NA; long rfbF = SM_NB; Ret(florS.x1, true, false, rfF, rfbF); florS.refP = rfF; }
         if(!SmNb(florS.swpB) && florS.swpB == bar && trendDir == -1 && !SmNa(florS.refP) && bH > florS.refP) florS.swpT = true;
         if(trendDir == -1 && !SmNa(florS.swpP) && !SmNa(florS.refP) && bH > florS.refP && (!florS.swpT || Conf(1, florS.swpB)))
            Ln(florS, florS.swpP, florS.x1, florS.sid);
      }
   }
   // internal structure, anchored at the main trend-side level; inner structure, anchored at the internal one
   long iAnc = SM_NB;
   if(trendDir == 1) { if(ceilS.on) iAnc = ceilS.x1; }
   else if(trendDir == -1) { if(florS.on) iAnc = florS.x1; }
   if(evM) LvClr(iL);
   bool evI = Lv(iL, 1, iAnc, evM, aPhP, aPhB, aPlP, aPlB);
   long nAnc = SM_NB;
   if(iL.tr == 1) { if(!SmNb(iL.cB)) nAnc = iL.cB; }
   else if(iL.tr == -1) { if(!SmNb(iL.fB)) nAnc = iL.fB; }
   if(evM || evI) LvClr(nL);
   Lv(nL, 2, nAnc, evM || evI, aPhP, aPhB, aPlP, aPlB);
}

//--- an OB counts for structure k: the same direction as its last confirmed BOS / CHOCH, formed in its leg
bool CSmc::ObIn(int i, int k) { return lgC[k].d == obA[i].d && obA[i].b1 >= lgC[k].s && (InpSmAft || obA[i].b1 <= lgC[k].k); }
bool CSmc::ObSup(int i)
{
   if(InpSmNone) return true;
   for(int k = 0; k <= 2; k++)
   {
      bool use = k == 0 ? InpSmMain : k == 1 ? InpSmInt : InpSmInn;
      if(use && lgN[k].d == 0 && ObIn(i, k) && (!InpSmDisc || obA[i].d * (lgC[k].x - (lgC[k].x - lgC[k].p) * InpSmPct / 100.0 - obA[i].ent) >= 0) &&
         (!InpSmOld || lgC[k].o == obA[i].uid)) return true;
   }
   return false;
}

//--- the legs, the OB list and this bar's choice: the tradable OB nearest to the close (sig = direction, 0 = none; ent = entry; stp = stop)
void CSmc::ObStep(bool up, bool dn, double t1h, double l1l, double pc1, int &sig, double &ent, double &stp)
{
   for(int k = 0; k <= 2; k++)
   {
      if(lgN[k].d != 0)                                  // a break waiting for its higher-timeframe candle: real when it closes beyond the level
      {
         lgN[k].x = lgN[k].d == 1 ? MathMax(lgN[k].x, bH) : MathMin(lgN[k].x, bL);
         bool past = tm >= lgN[k].t;
         if(past || tmC >= lgN[k].t)
         {
            if(lgN[k].d * ((past ? pc1 : bC) - lgN[k].l) > 0) lgC[k] = lgN[k];
            LgClr(lgN[k]);
         }
      }
      if(lgC[k].d != 0) lgC[k].x = lgC[k].d == 1 ? MathMax(lgC[k].x, bH) : MathMin(lgC[k].x, bL);
   }
   for(int i = nOb - 1; i >= 0; i--)                     // a touched OB (its entry reached) or an expired one is gone
      if((obA[i].d == 1 ? bL <= obA[i].ent : bH >= obA[i].ent) || (InpSmExp > 0 && bar - obA[i].b1 > InpSmExp)) ObDel(i);
   while(nOb > 150) ObDel(0);
   if(up || dn)
   {
      int    d  = up ? 1 : -1;
      double c3 = up ? bL : bH;
      double nr = up ? t1h : l1l;
      double e  = RTick(InpSmEnt == SME_OB ? nr : InpSmEnt == SME_FVG ? c3 : (nr + c3) / 2.0);
      double sb = InpSmStp == SMS_OB ? (up ? l1l : t1h) : nr;
      double sl = RTick(sb - d * Dist(InpSmBuf, sb));
      if(d * (e - sl) > 0) { obA[nOb].uid = uid; obA[nOb].d = d; obA[nOb].b1 = bar - 2; obA[nOb].ent = e; obA[nOb].sl = sl; nOb++; uid++; }
   }
   if(InpSmOld)
      for(int k = 0; k <= 2; k++)
         if(lgC[k].d != 0 && lgC[k].o == -1)
         {
            long bb = SM_NB;
            for(int i = 0; i < nOb; i++)
               if(ObIn(i, k) && (SmNb(bb) || obA[i].b1 < bb)) { bb = obA[i].b1; lgC[k].o = obA[i].uid; }
         }
   sig = 0; ent = 0; stp = 0;
   double bd = SM_NA;
   for(int i = 0; i < nOb; i++)
      if(ObSup(i) && (SmNa(bd) || MathAbs(bC - obA[i].ent) < bd)) { bd = MathAbs(bC - obA[i].ent); sig = obA[i].d; ent = obA[i].ent; stp = obA[i].sl; }
}

//--- one closed bar (shift s, engine bar index b): the OB candles (this bar = candle 3), the engine, this bar's choice. TradingView has no
//--- candle before its first one ("na"), so the first bars of the warm-up see no earlier candles either
void CSmc::Bar(long b, int s, int &sig, double &ent, double &stp)
{
   bar = b; tm = (long)iTime(_Symbol, _Period, s); tmC = tm + cfCs; swEnd = HtfEnd(tm);
   bO = iOpen(_Symbol, _Period, s); bH = iHigh(_Symbol, _Period, s); bL = iLow(_Symbol, _Period, s); bC = iClose(_Symbol, _Period, s);
   bool   hv1 = b >= 1, hv2 = b >= 2, hv3 = b >= 3;
   double h1 = hv1 ? iHigh(_Symbol, _Period, s + 1) : 0, l1 = hv1 ? iLow(_Symbol, _Period, s + 1) : 0, c1 = hv1 ? iClose(_Symbol, _Period, s + 1) : bC;
   double h2 = hv2 ? iHigh(_Symbol, _Period, s + 2) : 0, l2 = hv2 ? iLow(_Symbol, _Period, s + 2) : 0;
   double o2 = hv2 ? iOpen(_Symbol, _Period, s + 2) : 0, c2 = hv2 ? iClose(_Symbol, _Period, s + 2) : 0;
   double h3 = hv3 ? iHigh(_Symbol, _Period, s + 3) : 0, l3 = hv3 ? iLow(_Symbol, _Period, s + 3) : 0;
   bool   in3 = hv1 && bH <= h1 && bL >= l1;
   double gap = Dist(InpSmMinF, bC);
   bool   up  = hv2 && c2 < o2 && bL > h2 && !in3 && (InpSmEq ? l1 >= l2 : l1 > l2) && (!InpSmSwing || (hv3 && (InpSmEq ? l3 >= l2 : l3 > l2))) && bL - h2 >= gap;
   bool   dn  = hv2 && c2 > o2 && bH < l2 && !in3 && (InpSmEq ? h1 <= h2 : h1 < h2) && (!InpSmSwing || (hv3 && (InpSmEq ? h3 <= h2 : h3 < h2))) && l2 - bH >= gap;
   Eng(l1, l2, h1, h2);
   ObStep(up, dn, h2, l2, c1, sig, ent, stp);
}

//=== v6.0 TRUE GRID: the whole EA is one class; a leg = one copy (the grid runs leg 0 = VWAP retest, leg 1 = Sniper, leg 2 = SMC order block) ===
class CLeg
{
public:
   long   gMagic;                // this leg's magic number (InpMagic + leg)
   string gPfx;                  // this leg's chart object prefix
   //--- globals ----------------------------------------------------------
   CTrade trade;
   datetime gLastBarTime;
   long bi;   // bar_index of the last processed (closed) bar
   bool gLive;   // false while warming up: no orders
   // ENGINE state (names as in the Pine engine)
   double cumPV;
   double cumPV2;
   double cumW;
   double cumP;
   double cumP2;
   int cumN;
   int vwBars;
   int sessN;
   double vwHist[];   // vwap of processed bars, [0] = latest
   double atrV;
   int atrN;
   double atrSum;
   int lastDayKey;
   int dayFills;
   int dayW;
   int dayL;
   double dayR;
   double dayRiskR;
   int lossDirBlk;
   int bullN;
   int bearN;
   int prevNet;
   bool havePrev;
   double sesO;
   double sesH;
   double sesL;
   double pdH;
   double pdL;
   bool haveSes;
   bool havePd;
   int st;
   long armBar;
   long fillBar;
   long lastExit;
   long lastFill;
   int lastDir;
   double lim;
   double stp;
   double stp0;
   double trRisk;
   double t1;
   double t2;
   double t3;
   double t4;
   double tF;
   int tpHit;
   int trTrig;   // v4.9: the trigger that acted in the live trade (0 none, 1 BE, 2 salvage)
   bool trHalf;
   bool trGhost;
   int trSkip;   // why the setup is a ghost: 1 too far from VWAP, 2 choppy VWAP session, 3 1h EMA20 too fast, 4 too close to VWAP, 5 beyond max VWAP distance,
   bool trMkt;   // v6.1: the setup enters at market (a Sniper signal at its close)
   int trSrc;   // v6.1: the setup's source: 1 VWAP retest, 2 Sniper, 3 SMC order block (v7.0)
   bool gSrcV;
   bool gSrcO;
   bool gSrcM;   // the setups this engine arms: VWAP retest, Sniper, SMC order block
   int gLeg;   // 0 = the VWAP retest leg (or the only one), 1 = the Sniper leg, 2 = the SMC order block leg of the true grid
   CSmc smc;   // v7.0: the SMC order block engine; this bar's choice: smSig (1 long, -1 short, 0 none), smEnt (entry), smStp (stop)
   int smSig;
   double smEnt;
   double smStp;
   double snDl[SN_RING];
   double snTv[SN_RING];
   double snRv[SN_RING];
   double snVw[SN_RING];   // delta, buy + sell volume, volume, VWAP of each bar
   double snTrSum;
   double snAtrV;
   int snTrN;   // the Sniper ATR (Wilder, like ta.atr)
   double snCvdS;   // the delta since the VWAP started
   long snBullArm;
   long snBearArm;
   long snLastSig;   // armed setups (bar index; -1 = none), the last signal
   double snBullLo;
   double snBullHi;
   double snBearLo;
   double snBearHi;
   long snBullBox;
   long snBearBox;
   long snBoxSeq;   // their drawn zones (0 = none)
   int snSig;
   double snEnt;
   double snStp;   // this bar's Sniper signal, its entry and stop
   // 6 stop beyond the VWAP, 7 VWAP touched recently, 8 entry too close to the VWAP
   int totW;
   int totL;
   double totR;
   string lastRes;
   double bestPx;   // best price after the fill (the fill bar and stop bars add nothing)
   int ghW;
   int ghL;
   double ghR;   // results the skipped (invisible) trades would have had
   // optional filters: VWAP crosses of this VWAP period; 1-hour (UTC) candles built from the bars and their EMA20
   int vxSide;
   int vxN;
   int tchL;
   int tchS;   // candles since the candle range last reached the VWAP (long side: the low, short side: the high); 0 = this candle
   long hK;   // hour of the last bar (-1 = none yet)
   double hC;
   double hSum;   // close of the forming hour, sum of the first 20 hourly closes
   int hNum;   // completed hours
   double hE[4];   // EMA20 of the last four completed hours, [0] = latest; [k] is valid once hNum >= 20 + k
   // accuracy of the shown trades (port of the shared Pine STATS block)
   int tpHitN[4];   // closed trades that reached TP1..TP4 before the stop
   int beN;
   int lkN;   // closed at a stop moved to the entry (breakeven) / into profit
   int svN;   // v4.9: closed at the entry by the salvage target (0R)
   datetime gFirstT;   // first bar the engine processed
   // events of the last processed bar (shown setups / trades only)
   bool evArm;
   bool evArmL;
   bool evFill;
   bool evFillL;
   bool evExit;
   bool evWin;
   bool evMove;
   bool evTp;
   double evRes;
   int evCancel;   // 0 none, 1 expired, 2 replaced, 3 no order block (SMC)
   bool evSalv;
   int evTrig;   // v4.9: an exit at the entry by the salvage target; a BE (1) / salvage (2) trigger acted on this bar
   bool gNewDay;
   bool gDayOk;
   bool gHourOk;
   bool gKzOk;
   bool gT1Seen;   // Crooks TP1 rule: TP1 was reached (on a bar caught up after a disconnect, or the partial close failed) and the TP1 part is still to be booked
   int lastAnchorKey;
   datetime gLastDone;   // open time of the last bar the engine processed
   // EXECUTION state
   int exState;   // 0 nothing, 1 entry order working, 2 in a position
   bool exL;
   double exLots;
   double exRiskAmt;
   double exCostPx;
   double exPnl;
   double gBase;   // v4.7: the base risk of the setup being sized (NextRisk); the trade keeps it in exBase
   double exBase;   // v4.7: the base risk of the EA's trade (its booking: Oscar's Grind, Crooks G)
   double gBaseWin;
   double exBaseWin;   // v5.1: the base WIN at the final TP of the setup being sized / of the EA's trade (Profit: Oscar's goal)
   long exArm;   // engine armBar of the setup the EA took
   bool exSynced;   // the broker position is the engine's live trade
   bool gRearm;   // re-place the engine's armed setup after a restart / catch-up
   bool gRearmNow;   // v6.3: TakeSetup runs for a restart / catch-up re-arm (not at the signal's own bar close)
   bool gVirt;   // entry inside the stops distance: VirtualEntry() enters at market at the level
   int gDayPendN;   // new days on bars caught up after a disconnect or replayed after a restart, not counted yet
   datetime gPrevT;   // open time of the bar before the one OnNewBar handles (catch-up aware)
   bool pDone[3];
   ulong lastDeal;
   int sigN;
   int takenN;
   int skipN;
   int missN;
   string skipWhy;
   datetime gDrawT;
   bool gDrawOn;
   bool gCanDraw;   // false in non-visual testing and optimisation (nothing would be seen)
   long gDrawn[];   // fill times of the drawn trades, oldest first
   string gStateTxt;   // table: state line
   int gTblW;
   int gTblH;   // chart size the table was laid out for
   string tblKey[];
   string tblVal[];
   color tblCol[];
   color tblBg[];
   double dayPnl;
   int lossRow;
   int winRow;
   bool dayBlock;
   int pauseLeft;
   bool paused;
   //--- v4.8 the values the EA uses: the inputs (Custom) or the preset's (PresetApply)
   int gpStructLen;
   int gpBrkLen;
   int gpEntryLen;
   int gpRetestBars;
   double gpDispAtr;
   double gpBodyPct;
   double gpClosePct;
   int gpMomLen;
   double gpMomAtr;
   double gpCmoMin;
   ENUM_REARM gpRearm;
   ENUM_STOP_MODE gpStopMode;
   double gpStopAtr;
   int gpStopLen;
   double gpStopBufAtr;
   bool gpHalfStop;
   double gpHalfStopAtr;
   int gpBiasNet;
   double gpImpBody;
   bool gpHalfOpenOut;
   bool gpHalfStrict;
   bool gpHalfCap;
   int gpCooldown;
   int gpMaxFills;
   double gpDayStopR;
   bool gpFillBarStopR;
   bool gpLegReset;
   int gpAtrLen;
   bool gpVwapFilter;
   int gpSlopeBars;
   bool gpSlopeCross;
   int gpMinOpenBars;
   bool gpSkipSunday;
   bool gpDeepOn;
   double gpDeepFar;
   bool gpAllowLong;
   bool gpAllowShort;
   ENUM_VW_ANCHOR gpVwapAnchor;
   ENUM_APPLIED_PRICE gpVwapSrc;
   ENUM_ENTRY_MODE gpEntryMode;
   double gpEntryPct;
   double gpTp1R;
   double gpTp2R;
   double gpTp3R;
   double gpTp4R;
   ENUM_EXIT_AT gpExitAt;
   bool gpMv1On;
   double gpMv1R;
   bool gpMv2On;
   double gpMv2R;
   bool gpMv3On;
   double gpMv3R;
   bool gpNoChase;
   double gpNoChaseSig;
   bool gpLossBlock;
   bool gpMinVwOn;
   double gpMinVwAtr;
   bool gpMaxVwOn;
   double gpMaxVwDist;
   ENUM_VW_UNIT gpMaxVwUnit;
   bool gpStopVwOn;
   double gpStopVwBuf;
   bool gpTouchVwOn;
   int gpTouchVwN;
   bool gpEntVwOn;
   double gpEntVwAtr;
   bool gpChopOn;
   double gpChopMax;
   bool gpEmaOn;
   double gpEmaMax;
   bool gpDayOn;
   bool gpHoursOn;
   int gpStartH;
   int gpStartM;
   int gpEndH;
   int gpEndM;
   bool gpKzOn;
   bool gpKzAsia;
   bool gpKzLon;
   bool gpKzNy;
   bool gpKzLc;
   bool gpKzAuto;
   int gpKzShift;
   bool gpDNewsOn;
   bool gpN1On;
   bool gpN2On;
   bool gpN3On;
   bool gpN4On;
   bool gpN5On;
   double gpP1;
   double gpP2;
   double gpP3;
   bool gpHrIst;   // the preset's own hours: Indian times
   bool gpTfOk;   // the chart is on the preset's timeframe (always with Custom)
   int gpTf;   // the preset's timeframe (0 = Custom)
   double gNet0;   // v4.8 monthly restart: the closed profit at the last restart (the money rules count from it)
   double recPool;
   int recLosses;
   int dUnits;
   double carried;
   bool capStop;
   double labSeq[];
   int parWins;
   int rdUnits;
   int oscU;
   double oscP;
   double crkFx;   // v5.3: the fixed recovery part ($ to win back; 0 = not set)
   double mmR[MM_MAX];
   double mmEq[MM_MAX];
   int mmRn;
   int mmEn;   // v5.4: the R of the last trades; the closed profit after each trade (none = [0])
   int s1326;
   int mmLossRow;
   int mmCoolLeft;   // v5.4: 1-3-2-6 step; losses in a row and signals still to skip (Cooling-off)
   double gRisk;
   double exRisk0;   // v5.4: the risk NextRisk planned; of the EA's trade (its R = P&L / this)
   double crkL;
   int crkN;
   bool crkRec;   // Crooks: $ loss to win back, closed trades in the cycle, the open trade is a recovery trade
   double crkPk;   // v4.5 Crooks J: the highest closed profit so far (its drawdown = crkPk - totalNet)
   bool crkW;   // Crooks C: the last closed trade was a win
   bool pzLoss;   // v6.2 0.01 lot after a loss: the last closed trade lost (the small lot until a win)
   int crkP;   // Crooks C over N wins: parts of the loss still to win back (0 = not set yet)
   int crkF;   // Crooks C rule: losing recovery trades in a row in this cycle
   bool crkWait;
   int crkWW;
   bool crkNeedL;   // wait rule: waiting for M wins in a row (wins so far); then the next recovery needs a loss first
   bool crkSkip;
   int crkSkipLeft;
   int crkUDay;   // skip rule: trading paused, counted days still to skip, your day of the last live bar
   bool crkHg;   // hedge rule: the next signal opens a buy and a sell
   bool exHg;
   double exHgS;
   double exHgT;   // hedge rule: the working setup / open trades are the pair; its stop loss and take profit distances
   double gLastOutProfit;   // profit of the last closing deal (hedge rule: did the trade that closed last win)
   int gMonKey;   // monthly lock: the month (your time zone) of the last processed bar
   double monPnl;
   double monPeak;   //   this month's closed profit (costs included) and its high
   bool monStop;
   bool monLocked;
   bool monRestPend;   //   no new trades until next month; profit lock armed; restart the recovery once flat
   bool gHedgeOk;   // the account can hold a buy and a sell at the same time (hedging)
   long gPauseArm;   // skip rule: armBar of a setup armed on a caught-up bar while trading was paused (never placed)
   int gCrkPrPrev;   // the Crooks C rule the state belongs to (a new choice starts its state again)
   bool gInitDone;   // restart memory: OnInit finished once (MT5 keeps globals when inputs or the timeframe change: nothing is reloaded then)
   bool gPersist;
   string gSvBase;   //   on (live / demo, not in the Strategy Tester); the names' prefix of this EA (symbol, magic, account)
   bool gRestored;
   datetime gSvT;
   datetime gSvLast;   //   state reloaded at this start; when it was saved; the last processed bar it belongs to
   string gIoN[];
   double gIoV[];
   int gIoC;
   bool gIoSave;   //   the values being written / read
   string gSvN[];
   double gSvV[];
   int gSvC;   //   the values last written (only changes are written)
   bool gBrokerPend;   //   the broker part of the start waits until MT5 is connected (positions and deals visible)
   bool gRestFlat;   //   a force-close, weekend start or news start passed while the EA was off
   datetime gSvFullT;
   long gSvAcc;   //   the last full rewrite (daily: MT5 deletes global variables not accessed for 4 weeks); the saved account
   // v4.4
   int gTzMode;
   double gTzFix;
   double gTzDet;
   bool gTzWarned;   // broker clock: the rule in use (Auto) and its fixed offset; the offset read now (-99 unknown)
   string gCloseWhy;
   long gCloseId;   // why this EA closed a trade last, and that trade's position id
   long gClosedIds[8];
   int gClosedN;   // the last positions this EA closed (fully or partly): their reports say "this EA"
   string gLastClose;
   bool gLastCloseOut;   // table: the last close; closed outside this EA (by hand, phone, another EA)
   datetime exArmT;
   double exLim;   // the EA's trade: its setup's arm bar time and entry level (re-linked after a restart / new inputs)
   double exTpL[3];   // the trade's own TP1-TP3 levels (partials)
   bool gOurFill;
   bool gOurExit;
   bool gOurWin;
   bool gOurMove;   // the engine's events for the EA's setup (arm bar exArm) on the last processed bar
   bool gMissFill;
   bool gMissExit;
   bool gMissWin;
   bool gMissMove;   //   ... on bars caught up after a disconnect
   string gLockN;
   double gLockV;   // one copy per symbol + magic number (temporary global variable)
   int gTfTrade;   // the timeframe the EA trades: the one it was attached to (0 = not known yet)
   datetime gTakenT;   // arm bar time of the last setup the EA placed: never placed again (restart, new inputs)
   datetime gVwPrevT;
   datetime gVwCut;
   double gVwPrev;
   int gVwN;   // VWAP line: the previous bar and its VWAP, the oldest bar drawn, bars kept
   bool gExitRetry;
   string gExitWhy;   // a close that failed: tried again at every bar close, and why it was due
   bool gExitSeen;
   bool gGoneWait;   // a closing deal of the EA's trade was seen; its position is gone but no closing deal yet
   bool exT1MvPend;   // Crooks TP1 rule: a stop move before TP1 still has to reach the broker
   bool exT1;
   bool exT1Half;
   bool exT1Be;   // Crooks TP1 rule: this trade, its TP1 half is booked, the rest's stop is at the entry
   double exT1Stop;
   double exT1Tp1;
   double exT1Tp2;   // its stop and its own TP1 / TP2 (the engine's levels change with its next setup)
   double exT1Tight;
   double exT1Entry;   // its tight stop (TP1 / 2) and its entry level (bid chart)
   double exKeepSl;   // restart: the adopted position's stop when it was tighter than the engine's; never widened
   double totalNet;
   int exW;
   int exLn;
   CLeg();
   double Pt();
   double TickSize();
   double FloorTick(double p);
   double CeilTick(double p);
   double CostSpr();
   double RoundTick(double p);
   int NthSunday(int y, int mon, int n);
   int LastSunday(int y, int mon);
   datetime MkTime(int y, int mon, int day, int hr);
   bool UkSummer(datetime utc);
   bool NySummer(datetime utc);
   double RuleGMT(int md, datetime server);
   double SrvGMT(datetime server);
   datetime UserTime(datetime server);
   datetime UtcTime(datetime server);
   string SvExtra(string k);
   void ExtraRefresh();
   bool TfHold();
   string TfName(int p);
   double TzNow();
   string GmtTxt(double h);
   string TzTxt();
   void TzPick(bool atStart);
   int MinOfDay(datetime t);
   int DowOf(datetime t);
   int DayKey(datetime t);
   double Hi(int s);
   double Lo(int s);
   double Cl(int s);
   double Op(int s);
   bool InKz(int m, int startM, int endM, int extra);
   double ExitR();
   void LabReset();
   double LabUnits();
   bool HasPosition(ulong &ticket, double &volume, double &openPrice);
   void CancelPending();
   void NoteClose(long pid);
   bool ClosedByUs(long pid);
   void CloseAll(string why);
   bool OurPosId(long pid, int n);
   bool IsExitDeal(ulong tk);
   bool DealIsMine(ulong tk, int n);
   string CloseBy(ulong tk);
   void CloseReport(ulong tk, int n);
   double NewDealsPnl(bool &closed, bool quiet = false);
   double SnVol(ENUM_TIMEFRAMES tf, int s);
   ENUM_TIMEFRAMES SnLtf();
   bool SnIntra(datetime t, double &bv, double &sv);
   double SnSum(const double &r[], int n);
   void SnZoneDraw(long &id, datetime t, double hi, double lo, bool bull);
   void SnReset();
   void SnBar(int s, datetime t, double o, double h, double l, double c, double vwap, double vwSd, bool newAnchor);
   void ProcessBar(int s);
   bool CrkCFam();
   bool CrkPrOn();
   double CrkPrPct();
   bool CrkPause();
   bool CrkHedgeNow();
   bool CrkRecNext();
   bool LadFam();
   bool LadOn();
   bool LadGuard();
   void LadPar(double &lam, double &phi, double &bmax, double &gam);
   double LadBase(double base, double &cush);
   double BaseRisk(double stopDist);
   bool SizeProfit();
   double PDiv(double exitR);
   double BookBase();
   double ShowBase();
   string BaseTxt(double &cush);
   string LadTxt();
   bool KZone();
   double KCare(double base, double dv, double kRisk);
   double LBase(double base, double dv);
   int XIdx(double nr);
   double XTarget(double nr);
   int LParts();
   double CrkT1P();
   double CrkT1Dist();
   int CrkNp();
   int CrkParts();
   void CrkCycle();
   void CrkDayCount(bool counted);
   void CrkDayTick(datetime t);
   double CrkT1Stop0Dist(double d);
   double CrkT1Mult();
   void PresetApply();
   string PresetName();
   void RecoveryRestart();
   void MonthRestart();
   void MonthTick(datetime ut);
   void MonthCheck();
   void MonthFromHistory();
   double CrkRecLimit(double r, double base);
   double CrkRule(double base, double exitR, double minRisk);
   void MmPushR(double v);
   void MmPushEq(double v);
   double MmMA();
   double MmKelly(double base, double eq, double ml);
   bool MmRule();
   double NextRisk(double exitR, bool canTake = true, double minRisk = 0, double kRisk = 0);
   void EngStep(int s);
   datetime BarTimeOf(long idx);
   double LotsFor(double riskAmt, double stopDist, double entry, bool isL, double lossDist = 0);
   double LotRisk(double lotsIn, double stopDist);
   double MinLotRisk(double stopDist);
   bool NewsBlock(datetime ut, bool &startNow, datetime utPrev);
   double Spr();
   double EntryPx(bool isL);
   double StopPx(bool isL);
   double TgtPx(bool isL, double lvl);
   double TgtPx0(bool isL, double lvl);
   double T1StopPx(bool isL, double d);
   double T1Stop0Px(bool isL, double d);
   double MinDist();
   bool OrderExits(bool isL, double ep, bool market, double &sl, double &tp);
   double HgDist(double x);
   void HgLevels(bool buy, double &sl, double &tp);
   bool HgMarket(double v);
   bool PlaceHedge(bool isL, double v);
   bool HgOpen();
   void SetExits(bool withTarget);
   void T1StopMove();
   void T1Half(ulong tk, double vol);
   string SgnR(double r);
   string Share(int n, int total);
   string AccTxt();
   string TpTxt();
   string BeTxt();
   string FltTxt();
   string MonTxt(int m);
   string DateTxt(datetime tm, bool withYear);
   string TrId(datetime tf);
   void MarkLine(string nm, datetime ta, double pa, datetime tb, double pb, color clr, int width, ENUM_LINE_STYLE sty);
   void MarkBox(string nm, datetime ta, double pa, datetime tb, double pb, color clr);
   void MarkText(string nm, datetime ta, double pa, string txt, color clr, ENUM_ANCHOR_POINT anc);
   void VwDraw(datetime bt);
   void DrawBar(datetime bt);
   string StateText(bool newsBlk);
   void TblAdd(string k, string v, color vc, color bg);
   void TblCell(string nm, int x, int y, int w, int hgt, color bg, string txt, color fg, int fs);
   void UpdateTable();
   void TakeSetup(bool isL, bool newsBlk, bool flatNow);
   void VirtualEntry();
   void CloseRule(string why);
   void BookClosed();
   void DayStart(int nd);
   void OnNewBar();
   void ManagePartials();
   int SvVer();
   string SvBaseName();
   void IoD(string n, double &x);
   void IoI(string n, int &x);
   void IoB(string n, bool &x);
   void MmIo();
   void IoT(string n, datetime &x);
   void IoU(string n, ulong &x);
   void StateIO(bool save);
   void StateSave(bool force);
   bool StateLoad();
   void SvWipe();
   void TradeClear();
   bool ExitDealAfter(ulong cursor);
   void RestoreTrade();
   void BookBrokerDeals();
   void MemoryFresh();
   bool FlatBetween(datetime utPrev, datetime ut);
   void ResetEngine();
   void BrokerStart();
   bool LockTake();
   void LockFree();
   void OtherEAs();
   int Init();
   void Deinit(const int reason);
   void ChartEvt(const int id, const long &lparam, const double &dparam, const string &sparam);
   void Tick();
};

CLeg::CLeg()
{
   gMagic = InpMagic; gPfx = "ARM_";
   gLastBarTime = 0;
   bi = -1;
   gLive = false;
   cumPV = 0;
   cumPV2 = 0;
   cumW = 0;
   cumP = 0;
   cumP2 = 0;
   cumN = 0;
   vwBars = 0;
   sessN = 0;
   atrV = 0;
   atrN = 0;
   atrSum = 0;
   lastDayKey = -1;
   dayFills = 0;
   dayW = 0;
   dayL = 0;
   dayR = 0;
   dayRiskR = 0;
   lossDirBlk = 0;
   bullN = 0;
   bearN = 0;
   prevNet = 0;
   havePrev = false;
   sesO = 0;
   sesH = 0;
   sesL = 0;
   pdH = 0;
   pdL = 0;
   haveSes = false;
   havePd = false;
   st = 0;
   armBar = -1;
   fillBar = -1;
   lastExit = -1;
   lastFill = -1;
   lastDir = 0;
   lim = 0;
   stp = 0;
   stp0 = 0;
   trRisk = 0;
   t1 = 0;
   t2 = 0;
   t3 = 0;
   t4 = 0;
   tF = 0;
   tpHit = 0;
   trTrig = 0;
   trHalf = false;
   trGhost = false;
   trSkip = 0;
   trMkt = false;
   trSrc = 0;
   gSrcV = true;
   gSrcO = false;
   gSrcM = false;
   gLeg = 0;
   smSig = 0;
   smEnt = 0;
   smStp = 0;
   snTrSum = 0;
   snAtrV = 0;
   snTrN = 0;
   snCvdS = 0;
   snBullArm = -1;
   snBearArm = -1;
   snLastSig = -1;
   snBullLo = 0;
   snBullHi = 0;
   snBearLo = 0;
   snBearHi = 0;
   snBullBox = 0;
   snBearBox = 0;
   snBoxSeq = 0;
   snSig = 0;
   snEnt = 0;
   snStp = 0;
   totW = 0;
   totL = 0;
   totR = 0;
   lastRes = "-";
   bestPx = 0;
   ghW = 0;
   ghL = 0;
   ghR = 0;
   vxSide = 0;
   vxN = 0;
   tchL = 1000000;
   tchS = 1000000;
   hK = -1;
   hC = 0;
   hSum = 0;
   hNum = 0;
   beN = 0;
   lkN = 0;
   svN = 0;
   gFirstT = 0;
   gNewDay = false;
   gDayOk = true;
   gHourOk = true;
   gKzOk = true;
   gT1Seen = false;
   lastAnchorKey = -1;
   gLastDone = 0;
   exState = 0;
   exL = true;
   exLots = 0;
   exRiskAmt = 0;
   exCostPx = 0;
   exPnl = 0;
   gBase = 0;
   exBase = 0;
   gBaseWin = 0;
   exBaseWin = 0;
   exArm = -1;
   exSynced = false;
   gRearm = false;
   gRearmNow = false;
   gVirt = false;
   gDayPendN = 0;
   gPrevT = 0;
   lastDeal = 0;
   sigN = 0;
   takenN = 0;
   skipN = 0;
   missN = 0;
   skipWhy = "";
   gDrawT = 0;
   gDrawOn = false;
   gCanDraw = true;
   gStateTxt = "SCANNING";
   gTblW = -1;
   gTblH = -1;
   dayPnl = 0;
   lossRow = 0;
   winRow = 0;
   dayBlock = false;
   pauseLeft = 0;
   paused = false;
   gpHrIst = false;
   gpTfOk = true;
   gpTf = 0;
   gNet0 = 0;
   recPool = 0;
   recLosses = 0;
   dUnits = 1;
   carried = 0;
   capStop = false;
   parWins = 0;
   rdUnits = 1;
   oscU = 1;
   oscP = 0;
   crkFx = 0;
   mmRn = 0;
   mmEn = 0;
   s1326 = 0;
   mmLossRow = 0;
   mmCoolLeft = 0;
   gRisk = 0;
   exRisk0 = 0;
   crkL = 0;
   crkN = 0;
   crkRec = false;
   crkPk = 0;
   crkW = false;
   pzLoss = false;
   crkP = 0;
   crkF = 0;
   crkWait = false;
   crkWW = 0;
   crkNeedL = false;
   crkSkip = false;
   crkSkipLeft = 0;
   crkUDay = -1;
   crkHg = false;
   exHg = false;
   exHgS = 0;
   exHgT = 0;
   gLastOutProfit = 0;
   gMonKey = -1;
   monPnl = 0;
   monPeak = 0;
   monStop = false;
   monLocked = false;
   monRestPend = false;
   gHedgeOk = false;
   gPauseArm = -1;
   gCrkPrPrev = -1;
   gInitDone = false;
   gPersist = false;
   gSvBase = "";
   gRestored = false;
   gSvT = 0;
   gSvLast = 0;
   gIoC = 0;
   gIoSave = true;
   gSvC = 0;
   gBrokerPend = false;
   gRestFlat = false;
   gSvFullT = 0;
   gSvAcc = 0;
   gTzMode = SRV_EET;
   gTzFix = 2.0;
   gTzDet = -99;
   gTzWarned = false;
   gCloseWhy = "";
   gCloseId = 0;
   gClosedN = 0;
   gLastClose = "-";
   gLastCloseOut = false;
   exArmT = 0;
   exLim = 0;
   gOurFill = false;
   gOurExit = false;
   gOurWin = false;
   gOurMove = false;
   gMissFill = false;
   gMissExit = false;
   gMissWin = false;
   gMissMove = false;
   gLockN = "";
   gLockV = 0;
   gTfTrade = 0;
   gTakenT = 0;
   gVwPrevT = 0;
   gVwCut = 0;
   gVwPrev = 0;
   gVwN = 1500;
   gExitRetry = false;
   gExitWhy = "";
   gExitSeen = false;
   gGoneWait = false;
   exT1MvPend = false;
   exT1 = false;
   exT1Half = false;
   exT1Be = false;
   exT1Stop = 0;
   exT1Tp1 = 0;
   exT1Tp2 = 0;
   exT1Tight = 0;
   exT1Entry = 0;
   exKeepSl = 0;
   totalNet = 0;
   exW = 0;
   exLn = 0;
}

//--- v6.1 VWAP Orderflow Sniper state (the same steps as the TradingView file; per bar values kept in rings of the last SN_RING bars)


//--- helpers ----------------------------------------------------------
double CLeg::Pt()        { return SymbolInfoDouble(_Symbol, SYMBOL_POINT); }
double CLeg::TickSize()  { double t = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); return t > 0 ? t : Pt(); }
double CLeg::FloorTick(double p) { double ts = TickSize(); return NormalizeDouble(MathFloor(p / ts + 1e-6) * ts, _Digits); }
double CLeg::CeilTick(double p)  { double ts = TickSize(); return NormalizeDouble(MathCeil(p / ts - 1e-6) * ts, _Digits); }
// spread counted as a cost (lot size, earn-back, Crooks TP1-rule distance): the Spread input like TradingView, or the live spread when it is 0
double CLeg::CostSpr() { return InpSpread > 0 ? InpSpread : MathMax(0.0, SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID)); }
double CLeg::RoundTick(double p) { double ts = TickSize(); return NormalizeDouble(MathRound(p / ts) * ts, _Digits); }
int CLeg::NthSunday(int y, int mon, int n)
{
   MqlDateTime d; ZeroMemory(d); d.year = y; d.mon = mon; d.day = 1;
   MqlDateTime f; TimeToStruct(StructToTime(d), f);
   return 1 + (7 - f.day_of_week) % 7 + 7 * (n - 1);
}
int CLeg::LastSunday(int y, int mon) { int d = NthSunday(y, mon, 1); while(d + 7 <= 31) d += 7; return d; }   // March / October (31 days)
datetime CLeg::MkTime(int y, int mon, int day, int hr) { MqlDateTime d; ZeroMemory(d); d.year = y; d.mon = mon; d.day = day; d.hour = hr; return StructToTime(d); }
// British summer time at a UTC time: 01:00 UTC on the last Sunday of March to 01:00 UTC on the last Sunday of October
bool CLeg::UkSummer(datetime utc) { MqlDateTime d; TimeToStruct(utc, d); return utc >= MkTime(d.year, 3, LastSunday(d.year, 3), 1) && utc < MkTime(d.year, 10, LastSunday(d.year, 10), 1); }
// New York daylight time at a UTC time: 07:00 UTC on the second Sunday of March to 06:00 UTC on the first Sunday of November
bool CLeg::NySummer(datetime utc) { MqlDateTime d; TimeToStruct(utc, d); return utc >= MkTime(d.year, 3, NthSunday(d.year, 3, 2), 7) && utc < MkTime(d.year, 11, NthSunday(d.year, 11, 1), 6); }
// the GMT offset of a summer-time rule (SRV_EET or SRV_NYCLOSE) at a server time
double CLeg::RuleGMT(int md, datetime server)
{
   MqlDateTime d; TimeToStruct(server, d);
   if(md == SRV_EET)                                  // EU summer time: last Sunday of March to last Sunday of October
   {
      int es = LastSunday(d.year, 3), ee = LastSunday(d.year, 10);
      bool sum = (d.mon > 3 && d.mon < 10) || (d.mon == 3 && d.day >= es) || (d.mon == 10 && d.day < ee);
      return sum ? 3.0 : 2.0;
   }
   int ds = NthSunday(d.year, 3, 2), de = NthSunday(d.year, 11, 1);
   bool dst = (d.mon > 3 && d.mon < 11) || (d.mon == 3 && d.day >= ds) || (d.mon == 11 && d.day < de);
   return dst ? 3.0 : 2.0;
}
double CLeg::SrvGMT(datetime server)
{
   int md = InpServerTz == SRV_AUTO ? gTzMode : (int)InpServerTz;   // Auto: the rule picked from the broker's clock (TzPick)
   if(md == SRV_FIXED) return InpServerTz == SRV_AUTO ? gTzFix : InpServerGMT;
   return RuleGMT(md, server);
}
datetime CLeg::UserTime(datetime server) { return server - (datetime)(SrvGMT(server) * 3600) + (datetime)(InpUserGMT * 3600); }
datetime CLeg::UtcTime(datetime server)  { return server - (datetime)(SrvGMT(server) * 3600); }
//--- names the restart memory never deletes ("Continue after a restart" off): the copy lock, the broker clock, "Start fresh once"
string CLeg::SvExtra(string k) { return "ARX" + StringSubstr(gSvBase, 3) + k; }
//--- MT5 deletes global variables not used for 4 weeks: the EA's own ones are rewritten once a day (the copy lock is temporary)
void CLeg::ExtraRefresh()
{
   if(MQLInfoInteger(MQL_TESTER) != 0) return;
   if(InpMemFresh) GlobalVariableSet(SvExtra("rsd"), 1);
   if(gTfTrade > 0) GlobalVariableSet(SvExtra("tf"), gTfTrade);
}
//--- the chart shows another timeframe than the one the EA was attached to: no new trades until it is back (live only)
bool CLeg::TfHold() { return gTfTrade > 0 && (int)_Period != gTfTrade && MQLInfoInteger(MQL_TESTER) == 0; }
string CLeg::TfName(int p) { return p == PERIOD_M1 ? "M1" : p == PERIOD_M5 ? "M5" : p == PERIOD_M15 ? "M15" : p == PERIOD_M30 ? "M30" : p == PERIOD_H1 ? "H1" : p == PERIOD_H4 ? "H4" : p == PERIOD_D1 ? "D1" : IntegerToString(p) + " min"; }
//--- the broker's GMT offset now, read from MT5 (server time - GMT, to the nearest half hour); live and connected only, -99 = unknown
double CLeg::TzNow()
{
   if(MQLInfoInteger(MQL_TESTER) != 0 || TerminalInfoInteger(TERMINAL_CONNECTED) == 0) return -99;
   datetime sv = TimeTradeServer(), g = TimeGMT();
   if(sv <= 0 || g <= 0) return -99;
   double d = MathRound((double)(sv - g) / 1800.0) / 2.0;
   return MathAbs(d) <= 14 ? d : -99;
}
string CLeg::GmtTxt(double h) { return "GMT" + (h >= 0 ? "+" : "") + (MathAbs(h - MathRound(h)) < 0.01 ? IntegerToString((int)MathRound(h)) : DoubleToString(h, 1)); }
string CLeg::TzTxt()                                          // the broker clock in use now (table)
{
   int md = InpServerTz == SRV_AUTO ? gTzMode : (int)InpServerTz;
   string r = GmtTxt(SrvGMT(TimeCurrent())) + (InpServerTz == SRV_AUTO ? " auto" : "") + (md == SRV_EET ? " (EU summer time)" : md == SRV_NYCLOSE ? " (US summer time)" : " (fixed)");
   if(gTzDet > -90 && MathAbs(SrvGMT(TimeCurrent()) - gTzDet) > 0.01) r += " | broker " + GmtTxt(gTzDet) + ": CHECK";
   return r;
}
//--- Auto: the summer-time rule that gives the broker's offset now (EU first, as FxPro; then US), else that offset fixed. While MT5 is not
//--- connected yet, the clock read last time. Any choice: one message when the broker's clock differs from it (your days, hours, kill zones,
//--- news and force-close would be off by the difference)
void CLeg::TzPick(bool atStart)
{
   if(MQLInfoInteger(MQL_TESTER) != 0) return;          // Strategy Tester: no real clock (Auto = EU summer time)
   gTzDet = TzNow();
   int md = gTzMode; double fx = gTzFix;
   if(gTzDet > -90)
   {
      datetime now = TimeTradeServer();
      if(RuleGMT(SRV_EET, now) == gTzDet) md = SRV_EET;
      else if(RuleGMT(SRV_NYCLOSE, now) == gTzDet) md = SRV_NYCLOSE;
      else { md = SRV_FIXED; fx = gTzDet; }
      GlobalVariableSet(SvExtra("tzm"), md); GlobalVariableSet(SvExtra("tzf"), fx);
   }
   else if(atStart && GlobalVariableCheck(SvExtra("tzm")))   // not connected yet: the clock read last time
   {
      md = (int)MathRound(GlobalVariableGet(SvExtra("tzm")));
      if(GlobalVariableCheck(SvExtra("tzf"))) fx = GlobalVariableGet(SvExtra("tzf"));
      if(md != SRV_EET && md != SRV_NYCLOSE && md != SRV_FIXED) md = SRV_EET;
   }
   if(InpServerTz == SRV_AUTO)
   {
      bool chg = md != gTzMode || (md == SRV_FIXED && fx != gTzFix);
      gTzMode = md; gTzFix = fx;
      if(chg && !atStart) Print("Broker server clock is ", GmtTxt(SrvGMT(TimeTradeServer())), " now (read from MT5): your times follow it from here on.");
      if(atStart && gTzDet > -90) Print("Broker server clock: ", TzTxt(), " (read from MT5).");
   }
   else if(gTzDet > -90 && MathAbs(SrvGMT(TimeTradeServer()) - gTzDet) > 0.01 && !gTzWarned)
   {
      gTzWarned = true;
      string m = "The broker's server clock is " + GmtTxt(gTzDet) + ", but 'Broker server clock' gives " + GmtTxt(SrvGMT(TimeTradeServer())) +
                 ": your days, hours, kill zones, news and force-close times are off. Choose 'Auto: read the broker's clock from MT5'.";
      Print(m); Alert(m);
   }
}
int CLeg::MinOfDay(datetime t) { MqlDateTime d; TimeToStruct(t, d); return d.hour * 60 + d.min; }
int CLeg::DowOf(datetime t)    { MqlDateTime d; TimeToStruct(t, d); return d.day_of_week; }   // 0 = Sunday
int CLeg::DayKey(datetime t)   { MqlDateTime d; TimeToStruct(t, d); return d.year * 1000 + d.day_of_year; }
double CLeg::Hi(int s) { return iHigh(_Symbol, _Period, s); }
double CLeg::Lo(int s) { return iLow(_Symbol, _Period, s); }
double CLeg::Cl(int s) { return iClose(_Symbol, _Period, s); }
double CLeg::Op(int s) { return iOpen(_Symbol, _Period, s); }
// kill zone in Indian minutes of the day, moved by the shift input and by extra minutes (winter time); the end is exclusive
bool CLeg::InKz(int m, int startM, int endM, int extra)
{
   int sh = gpKzShift * 60 + extra;
   int ks = (startM + sh + 1440) % 1440, ke = (endM + sh + 1440) % 1440;
   return ks < ke ? (m >= ks && m < ke) : (m >= ks || m < ke);
}
double CLeg::ExitR() { return gpExitAt == EXIT_TP1 ? gpTp1R : gpExitAt == EXIT_TP2 ? gpTp2R : gpExitAt == EXIT_TP3 ? gpTp3R : gpTp4R; }

void CLeg::LabReset() { ArrayResize(labSeq, 3); labSeq[0] = 1; labSeq[1] = 2; labSeq[2] = 3; }
double CLeg::LabUnits() { int n = ArraySize(labSeq); if(n == 0) { LabReset(); n = 3; } return n > 1 ? labSeq[0] + labSeq[n - 1] : labSeq[0]; }

bool CLeg::HasPosition(ulong &ticket, double &volume, double &openPrice)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != gMagic) continue;
      ticket = tk; volume = PositionGetDouble(POSITION_VOLUME); openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
      return true;
   }
   return false;
}

void CLeg::CancelPending()
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong tk = OrderGetTicket(i);
      if(tk == 0) continue;
      if(OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == gMagic) trade.OrderDelete(tk);
   }
}

void CLeg::NoteClose(long pid) { gCloseId = pid; gClosedIds[gClosedN % 8] = pid; gClosedN++; }   // a position this EA closes now (fully or partly)
bool CLeg::ClosedByUs(long pid) { if(pid > 0 && pid == gCloseId) return true; for(int q = 0; q < 8; q++) if(gClosedIds[q] == pid && pid > 0) return true; return false; }
void CLeg::CloseAll(string why)
{
   ulong tk; double v, op;
   int guard = 0;
   while(HasPosition(tk, v, op) && guard++ < 5)
   {
      gCloseWhy = why; NoteClose(PositionGetInteger(POSITION_IDENTIFIER));
      Print("Closing #", tk, " (", DoubleToString(v, 2), " lots): ", why);
      if(!trade.PositionClose(tk)) { Print("Close of #", tk, " failed: ", trade.ResultRetcodeDescription()); break; }
   }
}            // defined below
// a position this EA opened: a deal with its magic number for that position id in the selected history (n deals)
bool CLeg::OurPosId(long pid, int n)
{
   if(pid <= 0) return false;
   for(int i = 0; i < n; i++)
   {
      ulong tk = HistoryDealGetTicket(i);
      if(tk != 0 && HistoryDealGetInteger(tk, DEAL_POSITION_ID) == pid && HistoryDealGetInteger(tk, DEAL_MAGIC) == gMagic && HistoryDealGetString(tk, DEAL_SYMBOL) == _Symbol) return true;
   }
   return false;
}
bool CLeg::IsExitDeal(ulong tk) { long e = HistoryDealGetInteger(tk, DEAL_ENTRY); return e == DEAL_ENTRY_OUT || e == DEAL_ENTRY_INOUT || e == DEAL_ENTRY_OUT_BY; }
// a deal of this EA: its magic number, or the exit of a trade it opened (closed by hand, from the phone app or by another EA)
bool CLeg::DealIsMine(ulong tk, int n)
{
   if(HistoryDealGetString(tk, DEAL_SYMBOL) != _Symbol) return false;
   if(HistoryDealGetInteger(tk, DEAL_MAGIC) == gMagic) return true;
   return (gHedgeOk || exState != 0) && IsExitDeal(tk) && OurPosId(HistoryDealGetInteger(tk, DEAL_POSITION_ID), n);   // netting (one position per symbol): while the EA holds a trade
}
// who closed a trade, from its exit deal
string CLeg::CloseBy(ulong tk)
{
   long rs = HistoryDealGetInteger(tk, DEAL_REASON), mg = HistoryDealGetInteger(tk, DEAL_MAGIC), pid = HistoryDealGetInteger(tk, DEAL_POSITION_ID);
   if(rs == DEAL_REASON_SL) return "its stop loss";
   if(rs == DEAL_REASON_TP) return "its take profit";
   if(rs == DEAL_REASON_SO) return "a margin stop-out";
   if(rs == DEAL_REASON_EXPERT)
      return mg != gMagic ? "ANOTHER EA OR SCRIPT (magic " + IntegerToString(mg) + ")" :
             ClosedByUs(pid) ? (gCloseWhy != "" ? "this EA: " + gCloseWhy : "this EA (before a restart)") : "an EA with this magic number (a second copy of this EA?)";
   if(rs == DEAL_REASON_CLIENT) return "HAND (MetaTrader on the computer)";
   if(rs == DEAL_REASON_MOBILE) return "HAND (the phone app)";
   if(rs == DEAL_REASON_WEB) return "HAND (the web terminal)";
   return "the broker (reason " + IntegerToString(rs) + ")";
}
// one line in the log (Experts tab) and the table for every closing deal of this EA's trades: the trade's P&L from all its deals (n = deals)
void CLeg::CloseReport(ulong tk, int n)
{
   long rs = HistoryDealGetInteger(tk, DEAL_REASON), pid = HistoryDealGetInteger(tk, DEAL_POSITION_ID);
   string who = CloseBy(tk);
   double p = 0;
   for(int i = 0; i < n; i++)
   {
      ulong d = HistoryDealGetTicket(i);
      if(d != 0 && HistoryDealGetInteger(d, DEAL_POSITION_ID) == pid && HistoryDealGetString(d, DEAL_SYMBOL) == _Symbol)
         p += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_COMMISSION) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_FEE);
   }
   gLastCloseOut = !(rs == DEAL_REASON_SL || rs == DEAL_REASON_TP || (rs == DEAL_REASON_EXPERT && HistoryDealGetInteger(tk, DEAL_MAGIC) == gMagic && ClosedByUs(pid)));
   gLastClose = (p >= 0 ? "+" : "") + DoubleToString(p, 2) + " | " + who + " | " + DateTxt(UserTime((datetime)HistoryDealGetInteger(tk, DEAL_TIME)), false);
   bool still = false;                                  // part of the trade is still open (a partial close)
   for(int q = PositionsTotal() - 1; q >= 0 && !still; q--) { ulong pt = PositionGetTicket(q); if(pt != 0 && PositionGetInteger(POSITION_IDENTIFIER) == pid) still = true; }
   Print("Trade #", pid, still ? " partly closed: " : " closed: ", DoubleToString(HistoryDealGetDouble(tk, DEAL_VOLUME), 2), " lots at ", DoubleToString(HistoryDealGetDouble(tk, DEAL_PRICE), _Digits),
         " | trade P&L ", (p >= 0 ? "+" : ""), DoubleToString(p, 2), " (costs included) | closed by ", who);
   if(gLastCloseOut && rs != DEAL_REASON_SO) Print("This trade was closed outside this EA's rules. Its profit is booked, and the loss recovery goes on from it.");
}
// realised P&L of this EA's deals since the last call (profit + commission + swap + fee); closed = an exit deal was seen; quiet: no report
// (skipping old history)
double CLeg::NewDealsPnl(bool &closed, bool quiet)
{
   closed = false;
   double sum = 0;
   if(!HistorySelect(0, TimeCurrent() + 86400)) return 0;
   int n = HistoryDealsTotal();
   ulong maxTk = lastDeal;
   if(quiet) { for(int i = 0; i < n; i++) { ulong tq = HistoryDealGetTicket(i); if(tq > maxTk) maxTk = tq; } lastDeal = maxTk; return 0; }   // old history: only the cursor moves
   for(int i = 0; i < n; i++)
   {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0 || tk <= lastDeal) continue;
      if(tk > maxTk) maxTk = tk;
      if(!DealIsMine(tk, n)) continue;                  // v4.4: also the exit of this EA's trade by hand, from the phone app or by another EA
      double p = HistoryDealGetDouble(tk, DEAL_PROFIT) + HistoryDealGetDouble(tk, DEAL_COMMISSION) + HistoryDealGetDouble(tk, DEAL_SWAP) + HistoryDealGetDouble(tk, DEAL_FEE);
      sum += p;
      if(IsExitDeal(tk)) { closed = true; gExitSeen = true; gLastOutProfit = HistoryDealGetDouble(tk, DEAL_PROFIT); if(!quiet) CloseReport(tk, n); }
   }
   lastDeal = maxTk;
   return sum;
}   // trade markings, defined below

//=== v6.1 VWAP ORDERFLOW SNIPER (same as the TradingView file) ===========
double CLeg::SnVol(ENUM_TIMEFRAMES tf, int s)
{
   long rv = iVolume(_Symbol, tf, s), tv = iTickVolume(_Symbol, tf, s);
   return rv > 0 ? (double)rv : (double)tv;
}
//--- the lower timeframe of the intrabar delta: custom when below the chart's, else M1 up to H1, M5 up to H4, M15 up to D1, H1 above
ENUM_TIMEFRAMES CLeg::SnLtf()
{
   int cs = PeriodSeconds(_Period);
   if(InpSnCustOn && PeriodSeconds(InpSnCustLtf) < cs) return InpSnCustLtf;
   return cs <= 60 ? _Period : cs <= 3600 ? PERIOD_M1 : cs <= 14400 ? PERIOD_M5 : cs <= 86400 ? PERIOD_M15 : PERIOD_H1;
}
//--- the chart bar opening at t split into its lower-timeframe candles: up = buying, down = selling, unchanged = by the previous close
bool CLeg::SnIntra(datetime t, double &bv, double &sv)
{
   bv = 0; sv = 0;
   ENUM_TIMEFRAMES lt = SnLtf();
   int cs = PeriodSeconds(_Period), nb = Bars(_Symbol, lt), k = iBarShift(_Symbol, lt, t, false), n = 0;
   if(k < 0) return false;
   if(iTime(_Symbol, lt, k) < t) k--;
   for(; k >= 0; k--)
   {
      datetime tk = iTime(_Symbol, lt, k);
      if(tk >= t + cs) break;
      if(tk < t) continue;
      double o1 = iOpen(_Symbol, lt, k), c1 = iClose(_Symbol, lt, k), pc = k + 1 < nb ? iClose(_Symbol, lt, k + 1) : c1;
      double dr = c1 > o1 ? 1.0 : c1 < o1 ? -1.0 : (c1 > pc ? 1.0 : c1 < pc ? -1.0 : 0.0);
      double v = SnVol(lt, k);
      bv += dr > 0 ? v : dr < 0 ? 0.0 : v * 0.5;
      sv += dr < 0 ? v : dr > 0 ? 0.0 : v * 0.5;
      n++;
   }
   return n >= 2;
}
//--- the sum of the last n values of a ring (oldest first)
double CLeg::SnSum(const double &r[], int n)
{
   double sm = 0;
   for(int i = n - 1; i >= 0; i--) sm += r[(int)((bi - i) % SN_RING)];
   return sm;
}
void CLeg::SnZoneDraw(long &id, datetime t, double hi, double lo, bool bull)
{
   if(!gCanDraw || !InpSnShowZone) return;
   if(id == 0)
   {
      snBoxSeq++; id = snBoxSeq;
      string nm = (gPfx + "SNZ") + IntegerToString(id);
      ObjectCreate(0, nm, OBJ_RECTANGLE, 0, t, hi, t + PeriodSeconds(_Period) * InpSnExpiry, lo);
      ObjectSetInteger(0, nm, OBJPROP_COLOR, bull ? C'41,98,255' : C'255,152,0');
      ObjectSetInteger(0, nm, OBJPROP_FILL, false);
      ObjectSetInteger(0, nm, OBJPROP_STYLE, STYLE_DOT);
      ObjectSetInteger(0, nm, OBJPROP_BACK, true);
      ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, nm, OBJPROP_HIDDEN, true);
   }
   else
   {
      string nm = (gPfx + "SNZ") + IntegerToString(id);
      ObjectSetDouble(0, nm, OBJPROP_PRICE, 0, hi);
      ObjectSetDouble(0, nm, OBJPROP_PRICE, 1, lo);
   }
}
void CLeg::SnReset()
{
   ArrayInitialize(snDl, 0.0); ArrayInitialize(snTv, 0.0); ArrayInitialize(snRv, 0.0); ArrayInitialize(snVw, 0.0);
   snTrSum = 0; snAtrV = 0; snTrN = 0; snCvdS = 0;
   snBullArm = -1; snBearArm = -1; snLastSig = -1; snBullLo = 0; snBullHi = 0; snBearLo = 0; snBearHi = 0;
   snBullBox = 0; snBearBox = 0; snBoxSeq = 0; snSig = 0; snEnt = 0; snStp = 0;
}
//--- one closed chart bar (shift s, open time t) with the engine's VWAP: buy / sell volume, absorption, aggression, the armed setups and
//--- the signal -> snSig (1 buy, -1 sell, 0 none) with its entry snEnt and stop snStp
void CLeg::SnBar(int s, datetime t, double o, double h, double l, double c, double vwap, double vwSd, bool newAnchor)
{
   snSig = 0; snEnt = 0; snStp = 0;
   int ri = (int)(bi % SN_RING);
   long nb = bi + 1;                                     // bars processed (Pine: na until a window is full)
   double v = SnVol(_Period, s);
   double tr = bi == 0 ? h - l : MathMax(MathMax(h - l, MathAbs(h - Cl(s + 1))), MathAbs(l - Cl(s + 1)));
   if(snTrN < InpSnAtrLen) { snTrSum += tr; snTrN++; if(snTrN == InpSnAtrLen) snAtrV = snTrSum / InpSnAtrLen; }
   else snAtrV = (1.0 / InpSnAtrLen) * tr + (1.0 - 1.0 / InpSnAtrLen) * snAtrV;
   bool atrOk = snTrN >= InpSnAtrLen;
   double sAtr = atrOk ? snAtrV : 0.0;
   bool avgOk = nb >= InpSnVolLen;
   double avg = 0;
   if(avgOk) { for(int j = InpSnVolLen - 1; j >= 0; j--) avg += SnVol(_Period, s + j); avg /= InpSnVolLen; }
   double relV = avgOk && avg > 0 ? v / avg : 0.0;
   double rng = h - l, bodyP = rng > 0 ? MathAbs(c - o) / rng : 0.0, clPos = rng > 0 ? (c - l) / rng : 0.5;
   double loW = MathMin(o, c) - l, upW = h - MathMax(o, c);
   double buyV = 0, sellV = 0;
   bool intra = InpSnDelta == SNDS_LTF && SnIntra(t, buyV, sellV);
   if(!intra) { buyV = rng > 0 ? v * (c - l) / rng : v * 0.5; sellV = v - buyV; }
   double totV = buyV + sellV, delta = buyV - sellV;
   double bullR = buyV / MathMax(MathMax(sellV, totV * 0.01), 0.000001), bearR = sellV / MathMax(MathMax(buyV, totV * 0.01), 0.000001);
   snDl[ri] = delta; snTv[ri] = totV; snRv[ri] = v; snVw[ri] = vwap;
   snCvdS = newAnchor ? delta : snCvdS + delta;
   bool rollOk = nb >= InpSnCvdLen; double roll = rollOk ? SnSum(snDl, InpSnCvdLen) : 0.0;
   bool bullAg = c > o && bullR >= InpSnAggRatio && relV >= InpSnAggRelV && bodyP * 100.0 >= InpSnAggBody;
   bool bearAg = c < o && bearR >= InpSnAggRatio && relV >= InpSnAggRelV && bodyP * 100.0 >= InpSnAggBody;
   bool winOk = nb >= InpSnAbsLen;
   double loL = 0, hiH = 0, winD = 0, winV = 0, winRV = 0;
   if(winOk)
   {
      loL = Lo(s); hiH = Hi(s);
      for(int j = 1; j < InpSnAbsLen; j++) { loL = MathMin(loL, Lo(s + j)); hiH = MathMax(hiH, Hi(s + j)); }
      winD = SnSum(snDl, InpSnAbsLen); winV = SnSum(snTv, InpSnAbsLen); winRV = SnSum(snRv, InpSnAbsLen);
   }
   double winDP = winOk && winV > 0 ? 100.0 * winD / winV : 0.0;
   double winRel = avgOk && avg > 0 && winOk ? winRV / (avg * InpSnAbsLen) : 0.0;
   bool backOk = nb > InpSnAbsLen; double back = backOk ? Cl(s + InpSnAbsLen) : 0.0;
   bool effort = relV >= InpSnAbsSens;
   bool bullAb = (effort && loW >= rng * InpSnWickPct / 100.0 && clPos >= 0.5) || (intra && effort && delta < 0 && c >= o) ||
                 (relV >= InpSnAbsSens * 1.5 && atrOk && rng <= sAtr * 0.7 && winOk && l <= loL) || (winDP <= -InpSnDivMin && backOk && c >= back && winRel >= 1.0);
   bool bearAb = (effort && upW >= rng * InpSnWickPct / 100.0 && clPos <= 0.5) || (intra && effort && delta > 0 && c <= o) ||
                 (relV >= InpSnAbsSens * 1.5 && atrOk && rng <= sAtr * 0.7 && winOk && h >= hiH) || (winDP >= InpSnDivMin && backOk && c <= back && winRel >= 1.0);
   double basis = InpSnBandMode == SNB_SD ? vwSd : vwap * 0.01;
   double up1 = vwap + basis * InpSnBandMult, lo1 = vwap - basis * InpSnBandMult;
   double zw = InpSnZoneAtr * sAtr;
   bool tV = atrOk && l <= vwap + zw && h >= vwap - zw, tU = atrOk && l <= up1 + zw && h >= up1 - zw, tL = atrOk && l <= lo1 + zw && h >= lo1 - zw;
   bool bullCtx = atrOk && c >= vwap - zw && (InpSnZone == SNZ_ANY || tV || (InpSnZone == SNZ_BAND && tU));
   bool bearCtx = atrOk && c <= vwap + zw && (InpSnZone == SNZ_ANY || tV || (InpSnZone == SNZ_BAND && tL));
   double dist = atrOk && sAtr > 0 ? MathAbs(c - vwap) / sAtr : 0.0;
   bool distOk = InpSnMaxDist <= 0 || dist <= InpSnMaxDist;
   bool slopeOk = nb > InpSnSlopeLen; double slope = slopeOk ? vwap - snVw[(int)((bi - InpSnSlopeLen) % SN_RING)] : 0.0;
   bool swOk = nb >= InpSnSwingLen;
   double swLo = 0, swHi = 0;
   if(swOk) { swLo = Lo(s); swHi = Hi(s); for(int j = 1; j < InpSnSwingLen; j++) { swLo = MathMin(swLo, Lo(s + j)); swHi = MathMax(swHi, Hi(s + j)); } }
   bool bullArmed = snBullArm >= 0 && bi - snBullArm <= InpSnExpiry;
   bool bearArmed = snBearArm >= 0 && bi - snBearArm <= InpSnExpiry;
   if(bullArmed && ((atrOk && c < vwap - zw) || c < snBullLo)) { snBullArm = -1; bullArmed = false; }   // the setup ends: the VWAP side lost or the zone broken
   if(bearArmed && ((atrOk && c > vwap + zw) || c > snBearHi)) { snBearArm = -1; bearArmed = false; }
   if(bullAb && bullCtx)
   {
      if(bullArmed) { snBullLo = MathMin(snBullLo, l); snBullHi = MathMax(snBullHi, h); if(snBullBox != 0) SnZoneDraw(snBullBox, t, snBullHi, snBullLo, true); }
      else { snBullLo = l; snBullHi = h; snBullBox = 0; SnZoneDraw(snBullBox, t, h, l, true); }
      snBullArm = bi; bullArmed = true;
   }
   if(bearAb && bearCtx)
   {
      if(bearArmed) { snBearLo = MathMin(snBearLo, l); snBearHi = MathMax(snBearHi, h); if(snBearBox != 0) SnZoneDraw(snBearBox, t, snBearHi, snBearLo, false); }
      else { snBearLo = l; snBearHi = h; snBearBox = 0; SnZoneDraw(snBearBox, t, h, l, false); }
      snBearArm = bi; bearArmed = true;
   }
   bool coolOk = snLastSig < 0 || bi - snLastSig >= InpSnCool;
   bool bullF = c > vwap && distOk && (!InpSnSlopeOn || (slopeOk && slope > 0)) && (InpSnCvd == SNC_OFF || (InpSnCvd == SNC_ROLL ? (rollOk && roll > 0) : snCvdS > 0)) && coolOk;
   bool bearF = c < vwap && distOk && (!InpSnSlopeOn || (slopeOk && slope < 0)) && (InpSnCvd == SNC_OFF || (InpSnCvd == SNC_ROLL ? (rollOk && roll < 0) : snCvdS < 0)) && coolOk;
   bool buy  = bullF && (InpSnMode == SNM_AGGR ? bullAg : InpSnMode == SNM_BRK ? (bullArmed && c > snBullHi && c > o) : (bullArmed && bullAg));
   bool sell = bearF && !buy && (InpSnMode == SNM_AGGR ? bearAg : InpSnMode == SNM_BRK ? (bearArmed && c < snBearLo && c < o) : (bearArmed && bearAg));
   if(!buy && !sell) return;
   int sd = buy ? 1 : -1;
   bool hasZ = sd == 1 ? bullArmed : bearArmed;
   double zExt = sd == 1 ? snBullLo : snBearHi;
   double base = InpSnEntry == SNE_MID ? (h + l) / 2.0 : InpSnEntry == SNE_VWAP ? (sd == 1 ? MathMin(c, vwap) : MathMax(c, vwap)) : c;
   double ent = base - sd * InpSnOffset;
   bool strOk = hasZ || swOk;
   double sStr = sd == 1 ? (hasZ ? MathMin(zExt, l) : swLo) - InpSnSlBuf * sAtr : (hasZ ? MathMax(zExt, h) : swHi) + InpSnSlBuf * sAtr;
   double risk = InpSnSlMode == SNS_ATR ? sAtr * InpSnSlAtr : InpSnSlMode == SNS_PTS ? InpSnSlPts : InpSnSlMode == SNS_PCT ? ent * InpSnSlPct / 100.0 : sd * (ent - sStr);
   if(InpSnSlMode == SNS_STRUCT) risk = MathMax(InpSnMinRisk * sAtr, MathMin(InpSnMaxRisk * sAtr, strOk ? risk : InpSnMinRisk * sAtr));
   if(!(risk > 0)) risk = MathMax(sAtr * 0.5, TickSize() * 10);
   snSig = sd; snEnt = ent; snStp = ent - sd * risk; snLastSig = bi;
   if(sd == 1) snBullArm = -1; else snBearArm = -1;
}

//=== ENGINE: one CLOSED bar (shift s) = one Pine bar ===================
// Port of the shared Pine ENGINE block. Every step is in the same order as in Pine.
void CLeg::ProcessBar(int s)
{
   bi++;
   evArm = false; evArmL = false; evFill = false; evFillL = false; evExit = false; evWin = false; evMove = false; evTp = false; evRes = 0; evCancel = 0;
   evSalv = false; evTrig = 0;
   datetime t = iTime(_Symbol, _Period, s);
   double o = Op(s), h = Hi(s), l = Lo(s), c = Cl(s);
   long   rv = iVolume(_Symbol, _Period, s);
   long   tv = iTickVolume(_Symbol, _Period, s);
   double w  = rv > 0 ? (double)rv : (tv > 0 ? (double)tv : 1.0);
   double src = gpVwapSrc == PRICE_CLOSE ? c : gpVwapSrc == PRICE_OPEN ? o : gpVwapSrc == PRICE_HIGH ? h : gpVwapSrc == PRICE_LOW ? l :
                gpVwapSrc == PRICE_MEDIAN ? (h + l) / 2.0 : gpVwapSrc == PRICE_WEIGHTED ? (h + l + 2.0 * c) / 4.0 : (h + l + c) / 3.0;
   gLastDone = t;

   // VWAP (reset on the broker's server date change, or week / month) and its standard deviation
   int key = DayKey(t);
   bool newDay = (lastDayKey == -1) || (key != lastDayKey);
   lastDayKey = key;
   gNewDay = newDay;
   MqlDateTime md; TimeToStruct(t, md);
   int aKey = gpVwapAnchor == VW_WEEK ? (int)(((long)t + 3 * 86400) / (7 * 86400)) : gpVwapAnchor == VW_MONTH ? md.year * 12 + md.mon : key;   // weeks start Monday 00:00
   bool newAnchor = (lastAnchorKey == -1) || (aKey != lastAnchorKey);
   lastAnchorKey = aKey;
   if(newAnchor) { cumPV = 0; cumPV2 = 0; cumW = 0; cumP = 0; cumP2 = 0; cumN = 0; vwBars = 0; if(bi > 0) sessN++; }
   else vwBars++;
   cumPV += src * w; cumPV2 += src * src * w; cumW += w; cumP += src; cumP2 += src * src; cumN++;
   double vwap = cumW > 0 ? cumPV / cumW : cumP / cumN;
   tchL = l <= vwap ? 0 : (tchL < 1000000 ? tchL + 1 : 1000000);   // candles since the range last reached the VWAP (every bar, warm or not)
   tchS = h >= vwap ? 0 : (tchS < 1000000 ? tchS + 1 : 1000000);
   double vwVar = cumW > 0 ? cumPV2 / cumW - vwap * vwap : cumP2 / cumN - vwap * vwap;
   double vwSd = MathSqrt(MathMax(vwVar, 0.0));
   int hn = ArraySize(vwHist);
   if(hn < 600) ArrayResize(vwHist, hn + 1);
   for(int k = ArraySize(vwHist) - 1; k > 0; k--) vwHist[k] = vwHist[k - 1];
   vwHist[0] = vwap;
   int nHist = (int)MathMin((long)ArraySize(vwHist), bi + 1);

   // ATR (Wilder RMA, like ta.atr: the first value is the SMA of the first N true ranges)
   double pc = Cl(s + 1);
   double tr = bi == 0 ? h - l : MathMax(h - l, MathMax(MathAbs(h - pc), MathAbs(l - pc)));
   if(atrN < gpAtrLen) { atrSum += tr; atrN++; atrV = atrN == gpAtrLen ? atrSum / gpAtrLen : 0; }
   else atrV = (atrV * (gpAtrLen - 1) + tr) / gpAtrLen;
   double atr = atrV;
   bool   haveAtr = atrN >= gpAtrLen;
   bool   warm = bi >= MathMax(MathMax(gpStructLen, gpBrkLen), MathMax(MathMax(gpEntryLen, gpMomLen), MathMax(gpSlopeBars, gpStopLen))) + 1 && haveAtr;

   // optional accuracy filters (off by default)
   // VWAP crosses in this VWAP period: the close moving from more than 0.2 ATR on one side of the VWAP to more than 0.2 ATR on the other
   if(newAnchor) { vxSide = 0; vxN = 0; }
   double vxDev = haveAtr && atr > 0 ? (c - vwap) / atr : 0.0;
   int    vxZ = vxDev > 0.2 ? 1 : (vxDev < -0.2 ? -1 : 0);
   if(vxZ != 0) { if(vxSide != 0 && vxZ != vxSide) vxN++; vxSide = vxZ; }
   double vxRate = 100.0 * vxN / (vwBars + 1);
   // 1-hour candles (UTC hours) built from the bars; the EMA starts from the average of the first 20 hours
   long hKey = (long)UtcTime(t) / 3600;
   if(hK >= 0 && hKey != hK)
   {
      hNum++;
      double hNew = 0;
      if(hNum <= 20) { hSum += hC; hNew = hNum == 20 ? hSum / 20.0 : 0; }
      else hNew = 2.0 / 21.0 * hC + (1.0 - 2.0 / 21.0) * hE[0];
      hE[3] = hE[2]; hE[2] = hE[1]; hE[1] = hE[0]; hE[0] = hNew;
   }
   hK = hKey; hC = c;
   bool   haveSpd = hNum >= 23 && haveAtr && atr > 0;
   double emaSpd = haveSpd ? MathAbs(hE[0] - hE[3]) / atr : 0;

   // market structure and the displacement candle
   double priorHigh = -DBL_MAX, priorLow = DBL_MAX, sigHigh = -DBL_MAX, sigLow = DBL_MAX, entHigh = -DBL_MAX, entLow = DBL_MAX;
   for(int j = 1; j <= gpStructLen; j++) { priorHigh = MathMax(priorHigh, Hi(s + j)); priorLow = MathMin(priorLow, Lo(s + j)); }
   for(int j = 1; j <= gpBrkLen; j++) { sigHigh = MathMax(sigHigh, Hi(s + j)); sigLow = MathMin(sigLow, Lo(s + j)); }
   int eln = (int)MathMin(gpEntryLen, gpStructLen);
   for(int j = 1; j <= eln; j++) { entHigh = MathMax(entHigh, Hi(s + j)); entLow = MathMin(entLow, Lo(s + j)); }
   double swingLow = DBL_MAX, swingHigh = -DBL_MAX;
   for(int j = 0; j < gpStopLen; j++) { swingLow = MathMin(swingLow, Lo(s + j)); swingHigh = MathMax(swingHigh, Hi(s + j)); }
   double rng = h - l, body = MathAbs(c - o), bodyMid = (o + c) / 2.0;
   double momMove = c - Cl(s + gpMomLen);
   double erDen = 0; for(int k = 0; k < gpMomLen; k++) erDen += MathAbs(Cl(s + k) - Cl(s + k + 1));
   bool erUp = gpCmoMin <= 0 || (erDen > 0 && momMove / erDen >= gpCmoMin / 100.0);
   bool erDn = gpCmoMin <= 0 || (erDen > 0 && -momMove / erDen >= gpCmoMin / 100.0);
   bool haveSlope = gpSlopeBars > 0 && vwBars >= gpSlopeBars && nHist > gpSlopeBars;
   double vwSlope = haveSlope ? vwap - vwHist[gpSlopeBars] : 0;
   bool slopeUp = !haveSlope || vwSlope > 0, slopeDn = !haveSlope || vwSlope < 0;
   bool haveSg = gpSlopeBars > 0 && (gpSlopeCross ? nHist > gpSlopeBars : haveSlope);
   double sgSlope = haveSg ? vwap - vwHist[gpSlopeBars] : 0;
   bool sigUp = !haveSg || sgSlope > 0, sigDn = !haveSg || sgSlope < 0;
   bool bigCandle = haveAtr && rng > 0 && rng >= gpDispAtr * atr && body / rng * 100.0 >= gpBodyPct - 1e-7;
   bool bigImp    = haveAtr && rng > 0 && rng >= gpDispAtr * atr && body / rng * 100.0 >= gpImpBody - 1e-7;
   bool closeHi   = rng > 0 && (h - c) / rng * 100.0 <= gpClosePct + 1e-7;
   bool closeLo   = rng > 0 && (c - l) / rng * 100.0 <= gpClosePct + 1e-7;
   bool bullImp   = warm && c > o && h > priorHigh && bigImp && closeHi && slopeUp;
   bool bearImp   = warm && c < o && l < priorLow && bigImp && closeLo && slopeDn;
   bool setupOk   = vwBars >= gpMinOpenBars && !(gpSkipSunday && DowOf(UtcTime(t)) == 0);
   bool bullBase  = warm && gpAllowLong && setupOk && c > o && bigCandle && closeHi && sigUp && (!gpVwapFilter || c > vwap) && (gpMomAtr <= 0 || momMove >= gpMomAtr * atr) && erUp;
   bool bearBase  = warm && gpAllowShort && setupOk && c < o && bigCandle && closeLo && sigDn && (!gpVwapFilter || c < vwap) && (gpMomAtr <= 0 || -momMove >= gpMomAtr * atr) && erDn;
   double momB = c - Cl(s + gpBrkLen);
   double erDenB = 0; for(int k = 0; k < gpBrkLen; k++) erDenB += MathAbs(Cl(s + k) - Cl(s + k + 1));
   bool deepL = warm && gpDeepOn && gpAllowLong && setupOk && c > o && bigCandle && closeHi && sigUp && c > vwap && c > sigHigh && momB >= gpMomAtr * atr && erDenB > 0 && momB / erDenB >= gpCmoMin / 100.0 && priorHigh - c >= gpDeepFar * atr;
   bool deepS = warm && gpDeepOn && gpAllowShort && setupOk && c < o && bigCandle && closeLo && sigDn && c < vwap && c < sigLow && -momB >= gpMomAtr * atr && erDenB > 0 && -momB / erDenB >= gpCmoMin / 100.0 && c - priorLow >= gpDeepFar * atr;

   // session counters: day stats, impulses for the half stop, session range
   if(newDay)
   {
      dayFills = 0; dayW = 0; dayL = 0; dayR = 0; dayRiskR = 0; lossDirBlk = 0;
      if(bi > 0) { prevNet = bullN - bearN; havePrev = true; }
      bullN = 0; bearN = 0;
      if(haveSes) { pdH = sesH; pdL = sesL; havePd = true; }
      sesH = h; sesL = l; sesO = o; haveSes = true;
   }
   else { sesH = MathMax(sesH, h); sesL = MathMin(sesL, l); }
   bool halfL = gpHalfStop && bullN == 0 && havePrev && prevNet <= -gpBiasNet;
   bool halfS = gpHalfStop && bearN == 0 && havePrev && prevNet >= gpBiasNet;
   if(gpHalfStrict && havePrev)
   {
      halfL = halfL && (prevNet <= -5 || (prevNet + bullN - bearN <= -1 && bearN >= 1));
      halfS = halfS && (prevNet >= 5 || (prevNet + bullN - bearN >= 1 && bullN >= 1));
   }
   if(gpHalfOpenOut && havePd)
   {
      halfL = halfL || (gpHalfStop && bullN == 0 && sesO < pdL);
      halfS = halfS || (gpHalfStop && bearN == 0 && sesO > pdH);
   }
   if(bullImp) bullN++;
   if(bearImp) bearN++;

   double exitR = ExitR();
   // 1. live trade: stop first, then the final target, else stop moves (from the next bar)
   if(MathAbs(st) == 2 && bi > fillBar)
   {
      bool isL = st == 2; double d = isL ? 1 : -1;
      double tol = TickSize() * 0.001;   // a print exactly at a level counts (float noise of unrounded levels)
      bool stopHit = isL ? l <= stp + tol : h >= stp - tol;
      bool tgtHit  = isL ? h >= tF - tol : l <= tF + tol;
      int reached = (isL ? h >= t3 : l <= t3) ? 3 : (isL ? h >= t2 : l <= t2) ? 2 : (isL ? h >= t1 : l <= t1) ? 1 : 0;
      int prevHit = tpHit;
      tpHit = (int)MathMax(tpHit, reached);
      if(!stopHit) bestPx = isL ? MathMax(bestPx, h) : MathMin(bestPx, l);
      if(stopHit || tgtHit)
      {
         bool salv = !stopHit && trTrig == 2;           // v4.9: the salvage target (the entry): 0R, not a win
         bool win = !stopHit && !salv;
         double res = win ? exitR : (salv ? 0.0 : (stp == stp0 ? -1.0 : d * (stp - lim) / trRisk));
         if(!trGhost)
         {
            dayRiskR += res;
            lossDirBlk = res < 0 ? (isL ? 1 : -1) : (res > 0 ? 0 : lossDirBlk);
            totR += res; dayR += res;
            if(win) { totW++; dayW++; } else { totL++; dayL++; }
            lastRes = (win ? "TP" + IntegerToString((int)gpExitAt) + " " : (salv ? "SALVAGE " : "STOP ")) + (res >= 0 ? "+" : "") + DoubleToString(res, 2) + "R";
            evExit = true; evWin = win; evRes = res; evSalv = salv;
         }
         else { if(win) ghW++; else ghL++; ghR += res; }
         lastExit = bi; st = 0;
      }
      else
      {
         if(tpHit > prevHit)
         {
            double ns = stp;
            if(gpMv1On && tpHit >= 1) ns = isL ? MathMax(ns, lim + gpMv1R * trRisk) : MathMin(ns, lim - gpMv1R * trRisk);
            if(gpMv2On && tpHit >= 2) ns = isL ? MathMax(ns, lim + gpMv2R * trRisk) : MathMin(ns, lim - gpMv2R * trRisk);
            if(gpMv3On && tpHit >= 3) ns = isL ? MathMax(ns, lim + gpMv3R * trRisk) : MathMin(ns, lim - gpMv3R * trRisk);
            if(ns != stp) { stp = ns; evMove = !trGhost; }
            evTp = !trGhost;
         }
         // v4.9 BE / salvage trigger: only the first acts in a trade; both on one bar: the extreme nearer the open came first (from the next bar)
         if(trTrig == 0 && (InpBeOn || InpSvOn))
         {
            double beL = lim + d * InpBeR * trRisk, svL = lim - d * InpSvR * trRisk;
            bool beH = InpBeOn && (isL ? h >= beL - tol : l <= beL + tol);
            bool svH = InpSvOn && (isL ? l <= svL + tol : h >= svL - tol);
            if(beH && svH)
            {
               bool hiFirst = MathAbs(h - o) < MathAbs(o - l);
               if(hiFirst == isL) svH = false; else beH = false;
            }
            if(beH)
            {
               trTrig = 1; evTrig = trGhost ? 0 : 1;
               double nb = isL ? MathMax(stp, lim) : MathMin(stp, lim);
               if(nb != stp) { stp = nb; evMove = !trGhost; }
            }
            else if(svH) { trTrig = 2; evTrig = trGhost ? 0 : 2; tF = lim; evMove = !trGhost; }
         }
      }
   }
   // 2. armed setup: fill (limit touch, or the next bar for market entries) or expiry
   if(MathAbs(st) == 1 && bi > armBar)
   {
      bool isL = st == 1;
      double mt = TickSize();
      bool touched = (trSrc == 1 && gpEntryMode == ENTRY_MARKET) || trMkt ? true : (isL ? l <= lim + mt * 0.001 : h >= lim - mt * 0.001);
      if(touched && dayFills < gpMaxFills)
      {
         st = isL ? 2 : -2; fillBar = bi; lastFill = bi; lastDir = isL ? 1 : -1; tpHit = 0; trTrig = 0; dayFills++;
         bestPx = lim;
         if(!trGhost) { evFill = true; evFillL = isL; }
         if(isL ? l <= stp + mt * 0.001 : h >= stp - mt * 0.001)
         {
            if(!trGhost)
            {
               dayRiskR += gpFillBarStopR ? -1.0 : 0.0;
               lossDirBlk = isL ? 1 : -1;
               totR += -1.0; dayR += -1.0; totL++; dayL++;
               lastRes = "STOP -1.00R";
               evExit = true; evWin = false; evRes = -1.0;
            }
            else { ghL++; ghR += -1.0; }
            lastExit = bi; st = 0;
         }
      }
      else if(bi - armBar >= gpRetestBars)
      {
         st = 0;
         if(!trGhost) evCancel = 1;
      }
   }
   if(gSrcO) SnBar(s, t, o, h, l, c, vwap, vwSd, newAnchor); else snSig = 0;   // v6.1: the Sniper on this bar
   if(gSrcM) smc.Bar(bi, s, smSig, smEnt, smStp); else { smSig = 0; smEnt = 0; smStp = 0; }   // v7.0: the SMC order block engine on this bar
   // 3. arm a new setup on the closed displacement candle
   bool cooled = lastExit < 0 || bi - lastExit >= MathMax(gpCooldown, 1);
   bool dayOpen = gpDayStopR <= 0 || dayRiskR > -gpDayStopR;
   long legN = lastFill < 0 ? 0 : bi - lastFill;
   bool legOn = gpLegReset && MathAbs(st) != 2 && legN > 0 && legN < gpStructLen;
   double brkHigh = sigHigh, brkLow = sigLow;
   if(legOn)
   {
      double lh = Hi(s + 1), ll = Lo(s + 1);
      for(int j = 1; j <= legN; j++) { lh = MathMax(lh, Hi(s + j)); ll = MathMin(ll, Lo(s + j)); }
      if(lastDir == 1) brkHigh = lh; else brkLow = ll;
   }
   bool bullDisp = (bullBase && c > brkHigh) || deepL;
   bool bearDisp = (bearBase && c < brkLow) || deepS;
   if(gpLossBlock && lossDirBlk == 1) bullDisp = false;
   if(gpLossBlock && lossDirBlk == -1) bearDisp = false;
   datetime ut = UserTime(t);
   int dw = DowOf(ut);
   gDayOk = !gpDayOn || (dw == 1 && InpMon) || (dw == 2 && InpTue) || (dw == 3 && InpWed) || (dw == 4 && InpThu) || (dw == 5 && InpFri) || (dw == 6 && InpSat) || (dw == 0 && InpSun);
   int cur = gpHrIst ? MinOfDay(UtcTime(t) + 19800) : MinOfDay(ut), a0 = gpStartH * 60 + gpStartM, b0 = gpEndH * 60 + gpEndM;   // v4.8: a preset's hours are IST
   gHourOk = !gpHoursOn || (a0 < b0 ? (cur >= a0 && cur < b0) : (cur >= a0 || cur < b0));
   datetime utcT = UtcTime(t);
   int kzM = MinOfDay(utcT + 19800);   // Indian Standard Time = UTC + 5:30
   // the times are the summer times: London / London close move 1 hour later in London winter time, New York in New York winter time
   int lonSh = gpKzAuto && !UkSummer(utcT) ? 60 : 0, nySh = gpKzAuto && !NySummer(utcT) ? 60 : 0;
   gKzOk = !gpKzOn || (gpKzAsia && InKz(kzM, 330, 570, 0)) || (gpKzLon && InKz(kzM, 690, 870, lonSh)) || (gpKzNy && InKz(kzM, 990, 1170, nySh)) || (gpKzLc && InKz(kzM, 1170, 1290, lonSh));
   bool canArm = gpTfOk && gDayOk && gHourOk && gKzOk && MathAbs(st) != 2 && cooled && dayFills < gpMaxFills && dayOpen && atr > 0;
   bool keepArm = gpRearm == REARM_KEEP && trSrc != 3 && ((st == 1 && bullDisp) || (st == -1 && bearDisp));   // v7.0: an SMC setup is replaced
   bool vArmed = false;
   if(gSrcV && canArm && (bullDisp || bearDisp) && !keepArm)
   {
      bool isL = bullDisp; double d = isL ? 1 : -1;
      double entry = gpEntryMode == ENTRY_MODEL ? (isL ? MathMax(bodyMid, entHigh) : MathMin(bodyMid, entLow)) : gpEntryMode == ENTRY_PCT ? c - d * gpEntryPct / 100.0 * rng : c;
      bool half = gpStopMode == STOP_ATR && (isL ? halfL : halfS);
      double cStop = entry - d * gpStopAtr * atr;
      double hStop = isL ? MathMin(entry - gpHalfStopAtr * atr, l) : MathMax(entry + gpHalfStopAtr * atr, h);
      if(gpHalfCap) hStop = isL ? MathMax(hStop, cStop) : MathMin(hStop, cStop);
      double sStop = isL ? swingLow - gpStopBufAtr * atr : swingHigh + gpStopBufAtr * atr;
      double stop  = gpStopMode == STOP_ATR ? (half ? hStop : cStop) : (isL ? MathMax(sStop, cStop) : MathMin(sStop, cStop));
      double risk = d * (entry - stop);
      if(risk >= TickSize() && RoundTick(stop) != RoundTick(entry))
      {
         bool haveZ = gpNoChase && vwSd > 0 && vwBars >= 3 && sessN >= 1;
         bool zNo = haveZ && d * (c - vwap) / vwSd > gpNoChaseSig;
         // choppy session (VWAP crosses) / over-extended 1h EMA20; a skipped setup runs on invisibly like the no-chase one
         bool chopNo = gpChopOn && vxRate > gpChopMax;
         bool emaNo = gpEmaOn && haveSpd && emaSpd > gpEmaMax;
         // signal close still hugging the VWAP (less than the minimum distance in ATR on the trade's side)
         bool nearNo = gpMinVwOn && d * (c - vwap) < gpMinVwAtr * atr;
         bool farNo = gpMaxVwOn && MathAbs(c - vwap) > (gpMaxVwUnit == VWU_PRICE ? gpMaxVwDist : gpMaxVwDist * atr);   // above or below
         // signal still on the VWAP: the stop on the other side of it, the VWAP touched in the last N candles, the entry too close to it
         bool stopNo = gpStopVwOn && d * (stop - vwap) < gpStopVwBuf * atr;
         bool tchNo = gpTouchVwOn && (isL ? tchL : tchS) < gpTouchVwN;
         bool entNo = gpEntVwOn && d * (entry - vwap) < gpEntVwAtr * atr;
         bool ghost = zNo || chopNo || emaNo || nearNo || farNo || stopNo || tchNo || entNo;
         if(MathAbs(st) == 1 && !trGhost) evCancel = 2;
         st = isL ? 1 : -1; armBar = bi; lim = entry; stp = stop; stp0 = stop; trRisk = risk; trHalf = half; trGhost = ghost; trMkt = false; trSrc = 1; vArmed = true;
         trSkip = zNo ? 1 : (chopNo ? 2 : (emaNo ? 3 : (nearNo ? 4 : (farNo ? 5 : (stopNo ? 6 : (tchNo ? 7 : (entNo ? 8 : 0)))))));
         t1 = lim + d * gpTp1R * risk; t2 = lim + d * gpTp2R * risk; t3 = lim + d * gpTp3R * risk; t4 = lim + d * gpTp4R * risk;
         tF = gpExitAt == EXIT_TP1 ? t1 : gpExitAt == EXIT_TP2 ? t2 : gpExitAt == EXIT_TP3 ? t3 : t4;
         if(!ghost) { evArm = true; evArmL = isL; }
      }
   }
   // v6.1 Sniper setup: its entry (market at the signal close, or a limit) and stop (one trade at a time: a VWAP setup armed on this bar comes first)
   if(gSrcO && !vArmed && canArm && snSig != 0)
   {
      bool isL = snSig == 1; double d = isL ? 1 : -1;
      double risk = d * (snEnt - snStp);
      if(risk >= TickSize() && RoundTick(snStp) != RoundTick(snEnt))
      {
         if(MathAbs(st) == 1 && !trGhost) evCancel = 2;
         st = isL ? 1 : -1; armBar = bi; lim = snEnt; stp = snStp; stp0 = snStp; trRisk = risk; trHalf = false; trGhost = false; trSkip = 0; trMkt = snEnt == c; trSrc = 2;
         t1 = lim + d * gpTp1R * risk; t2 = lim + d * gpTp2R * risk; t3 = lim + d * gpTp3R * risk; t4 = lim + d * gpTp4R * risk;
         tF = gpExitAt == EXIT_TP1 ? t1 : gpExitAt == EXIT_TP2 ? t2 : gpExitAt == EXIT_TP3 ? t3 : t4;
         evArm = true; evArmL = isL;
      }
   }
   // v7.0 SMC order block setup: a limit at this bar's chosen OB (the tradable OB nearest to the close), its stop the OB's far edge (+ buffer).
   // It follows the choice: a new choice replaces the limit, no OB or a filter cancels it; after the retest window it expires and arms again
   // at once while its OB is still chosen (so a limit the EA skipped, e.g. in a news window, is offered again). One trade at a time: it
   // never replaces a VWAP retest / Sniper setup (they replace it)
   bool smArmed = MathAbs(st) == 1 && trSrc == 3;
   if(gSrcM && (st == 0 || smArmed))
   {
      bool mIsL = smSig == 1; double mD = mIsL ? 1 : -1;
      double mRisk = mD * (smEnt - smStp);
      bool mOk = canArm && warm && smSig != 0 && mRisk >= TickSize() && RoundTick(smStp) != RoundTick(smEnt);
      bool mSame = smArmed && mOk && st == (mIsL ? 1 : -1) && lim == smEnt && stp0 == smStp;
      if(smArmed && !mOk)
      {
         st = 0;
         if(!trGhost) evCancel = 3;
      }
      else if(mOk && !mSame)
      {
         if(smArmed && !trGhost) evCancel = 2;
         st = mIsL ? 1 : -1; armBar = bi; lim = smEnt; stp = smStp; stp0 = smStp; trRisk = mRisk; trHalf = false; trGhost = false; trSkip = 0; trMkt = false; trSrc = 3;
         t1 = lim + mD * gpTp1R * mRisk; t2 = lim + mD * gpTp2R * mRisk; t3 = lim + mD * gpTp3R * mRisk; t4 = lim + mD * gpTp4R * mRisk;
         tF = gpExitAt == EXIT_TP1 ? t1 : gpExitAt == EXIT_TP2 ? t2 : gpExitAt == EXIT_TP3 ? t3 : t4;
         evArm = true; evArmL = mIsL;
      }
   }

   // accuracy of the shown trades (shared Pine STATS block): a target counts when the best price after the fill reached it
   // before the stop; the final target is reached exactly when the trade is a win
   if(evExit)
   {
      double sd = lastDir == 1 ? 1.0 : -1.0;
      int    xk = (int)gpExitAt;
      for(int k = 1; k <= 4; k++)
      {
         double lvl = k == 1 ? t1 : (k == 2 ? t2 : (k == 3 ? t3 : t4));
         if(evWin ? k <= xk : (k < xk && sd * (bestPx - lvl) >= -TickSize() * 0.001)) tpHitN[k - 1]++;
      }
      if(evSalv) svN++;
      else if(!evWin && stp != stp0) { if(evRes == 0.0) beN++; else if(evRes > 0.0) lkN++; }
   }
   if(gFirstT == 0) gFirstT = t;
   DrawBar(t);
}

//--- v4.5: Crooks C and the rules built on it (E - J): everything of Crooks C applies to them
bool CLeg::CrkCFam()  { return InpRec == REC_CRC || (InpRec >= REC_CRE && InpRec <= REC_CRX); }   // v5.0: + K, L; v5.2: + X
//--- Crooks C rule after N losing recovery trades in a row (Crooks C and E - J)
bool CLeg::CrkPrOn()  { return CrkCFam() && InpCrkPr != CPR_OFF; }
double CLeg::CrkPrPct() { return CrkPrOn() && InpCrkPr == CPR_PCT ? MathMax(10.0, MathMin(100.0, InpCrkPrPct)) / 100.0 : 1.0; }
bool CLeg::CrkPause() { return CrkPrOn() && InpCrkPr == CPR_SKIP && crkSkip; }   // the skip rule pauses trading
bool CLeg::CrkHedgeNow() { return CrkPrOn() && InpCrkPr == CPR_HEDGE && crkHg && crkL > 0; }   // hedge rule: this signal opens the pair
//--- Crooks: the next trade is a recovery trade. A / B: trades 3, 5, 7 ... of the cycle; C: the trade after a win while a loss is owed; D: trades 3, 6, 9 ...
bool CLeg::CrkRecNext()
{
   if(InpRec == REC_CRA || InpRec == REC_CRB) return crkN >= 2 && crkN % 2 == 0;
   if(CrkCFam()) return (crkW && crkL > 0 && !(CrkPrOn() && InpCrkPr == CPR_WAIT && (crkWait || crkNeedL))) || CrkHedgeNow();   // wait rule: not while waiting; the hedge pair is sized as a recovery trade
   if(InpRec == REC_CRD) return crkN >= 2 && (crkN - 2) % 3 == 0;
   return false;
}
//--- v4.6 PROFIT LADDER (Crooks F - J): once the highest closed profit has reached InpLadT, the trades grow with the profit above a lock and the
//--- extra risk is paid from that profit only; back at the start (closed profit 0 or less) every trade is the 0.01 lot until it is in profit again
bool CLeg::LadFam()   { return (InpRec >= REC_CRF && InpRec <= REC_CRJ) || InpRec == REC_CRK; }   // v5.0: + K
bool CLeg::LadOn()    { return InpLadder != LAD_OFF && LadFam() && InpLadT > 0 && crkPk >= InpLadT; }
bool CLeg::LadGuard() { return LadOn() && InpRec != REC_CRK && totalNet - gNet0 <= 0; }   // v5.0: Crooks K has its own zone below the start instead
//--- the level: lock (share of the best profit kept out of the extra risk), share of the cushion added to the base, most base (x), most extra loss
void CLeg::LadPar(double &lam, double &phi, double &bmax, double &gam)
{
   lam = 0.8; phi = 0.10; bmax = 2.0; gam = 0.25;
   if(InpLadder == LAD_MED)   { lam = 0.7; phi = 0.15; bmax = 3.0;  gam = 0.30; }
   if(InpLadder == LAD_HIGH)  { lam = 0.6; phi = 0.20; bmax = 5.0;  gam = 0.35; }
   if(InpLadder == LAD_XHIGH) { lam = 0.5; phi = 0.25; bmax = 8.0;  gam = 0.40; }
   if(InpLadder == LAD_MAX)   { lam = 0.4; phi = 0.30; bmax = 12.0; gam = 0.50; }
}
//--- the ladder's base (the plain base while it is off) and the cushion (the closed profit above the lock)
double CLeg::LadBase(double base, double &cush)
{
   cush = 0;
   if(!LadOn()) return base;
   double lam = 0, phi = 0, bmax = 0, gam = 0; LadPar(lam, phi, bmax, gam);
   cush = MathMax(0.0, totalNet - gNet0 - lam * crkPk);
   return base + MathMin((bmax - 1.0) * base, phi * cush);
}
//--- v4.7 position size: the base trade's $ risk on a setup with this stop distance: Fixed $ risk, the Fixed lots' stop-out loss (spread and
//--- commission included, like LotsFor), or % of the equity. 0 = no base (no equity, no tick value): the setup gets size 0
double CLeg::BaseRisk(double stopDist)
{
   if(InpSizeMode == PSZ_PCT) return MathMax(0.0, AccountInfoDouble(ACCOUNT_EQUITY)) * InpEqPct / 100.0;
   if(InpSizeMode == PSZ_LOT)
   {
      double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = TickSize();
      if(tv <= 0 || ts <= 0 || stopDist <= 0) return 0;
      return InpBaseLots * ((stopDist + MathMax(CostSpr(), 0)) / ts * tv + InpCommLot);
   }
   return InpBaseRisk;
}
//--- the base of the EA's trade for its booking (Fixed $ risk: the input, as in v4.6)
//--- v5.0 SIZE BY: with Profit the base and the amounts a recovery rule adds are the win at the final TP (the risk = amount / its R)
bool CLeg::SizeProfit() { return InpSizeBy == SZB_PROFIT; }
//--- v5.1 Size by Profit: what a final-TP win brings per $ of stop-out loss on this setup, costs included (with earn-back the target is
//--- pushed by the costs, so a win nets the R x the stop distance); no tick value / stop distance, or a target inside the costs: the R alone
double CLeg::PDiv(double exitR)
{
   if(exitR <= 0) return 1.0;
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = TickSize();
   if(tv <= 0 || ts <= 0 || trRisk <= 0) return exitR;
   double spr = MathMax(CostSpr(), 0), loss = (trRisk + spr) / ts * tv + InpCommLot;
   double win = exitR * trRisk / ts * tv;
   if(!InpEarnBack) win -= spr / ts * tv + InpCommLot;
   return (loss > 0 && win > 0) ? win / loss : exitR;
}
double CLeg::BookBase() { return InpSizeMode == PSZ_USD && !SizeProfit() ? InpBaseRisk : (exBase > 0 ? exBase : SizeProfit() && InpSizeMode != PSZ_LOT && ExitR() > 0 ? InpBaseRisk / ExitR() : InpBaseRisk); }
//--- the base shown in the table (Fixed lots: on the last setup's stop)
double CLeg::ShowBase() { double b = InpSizeMode == PSZ_USD ? InpBaseRisk : BaseRisk(trRisk); return SizeProfit() && InpSizeMode != PSZ_LOT && ExitR() > 0 ? b / PDiv(ExitR()) : b; }
string CLeg::BaseTxt(double &cush)
{
   cush = 0;
   if(InpSizeMode == PSZ_LOT && !LadOn()) return "base " + DoubleToString(InpBaseLots, 2) + " lot";
   double b = LadBase(ShowBase(), cush);
   string pct = InpSizeMode == PSZ_PCT ? " (" + DoubleToString(InpEqPct, 2) + "% of equity" + (SizeProfit() ? " as the win" : "") + ")" : "";
   if(SizeProfit() && InpSizeMode != PSZ_LOT) return "base risk " + DoubleToString(b, 2) + " = win " + DoubleToString(b * PDiv(ExitR()), 2) + " at TP" + IntegerToString((int)gpExitAt) + pct;   // v5.0
   return "base " + DoubleToString(b, 2) + pct;
}
string CLeg::LadTxt()
{
   string lv = InpLadder == LAD_LOW ? "Low" : InpLadder == LAD_MED ? "Medium" : InpLadder == LAD_HIGH ? "High" : InpLadder == LAD_XHIGH ? "Extra high" : "Max";
   if(!LadFam()) return lv + " | only with Crooks F, G, H, I, J or K";
   if(!LadOn()) return lv + " | best profit " + DoubleToString(MathMax(0.0, crkPk), 2) + " of " + DoubleToString(InpLadT, 0) + " to start";
   if(LadGuard()) return lv + " | back at the start: 0.01 lot until in profit";
   double cush = 0, lam = 0, phi = 0, bmax = 0, gam = 0;
   double b = LadBase(ShowBase(), cush); LadPar(lam, phi, bmax, gam);
   return lv + " | lock " + DoubleToString(lam * crkPk, 2) + " | cushion " + DoubleToString(cush, 2) + " | base " + DoubleToString(b, 2);
}
//--- v5.0 Crooks K: below the start (the closed profit since the restart is under 0): after a win the careful size, after a loss the E / I lot
bool CLeg::KZone() { return InpRec == REC_CRK && totalNet - gNet0 < 0; }
double CLeg::KCare(double base, double dv, double kRisk)
{
   if(InpCrkKMode == CKM_USD) return SizeProfit() && dv > 0 ? InpCrkKUsd / dv : InpCrkKUsd;   // v5.1: dv = PDiv (Risk: 1)
   if(InpCrkKMode == CKM_PCT) return base * InpCrkKPct / 100.0;
   return kRisk > 0 ? kRisk : base;                     // the careful lots' stop-out loss on this setup (0 = not known: the base)
}
//--- v5.0 Crooks L: at a new best (the closed profit since the restart at its high; also at the start) the base grows with the profit
double CLeg::LBase(double base, double dv)
{
   double nr = totalNet - gNet0;
   if(InpRec != REC_CRL || nr < crkPk) return base;
   double g = InpCrkLGrow / 100.0 * nr / (SizeProfit() && dv > 0 ? dv : 1.0);   // v5.1: dv = PDiv (Risk: 1)
   return base + MathMin((MathMax(1.0, InpCrkLGrowX) - 1.0) * base, MathMax(0.0, g));
}
//--- v5.2 Crooks X: the step the closed profit nr is in (-1 below the start), and the loss to win back from the levels: below the start the gap to it,
//--- above it the gap to the next InpCrkXStep level (at most the best crkPk); at the best nothing (0.005: a fraction of a cent under a level counts as at it)
int CLeg::XIdx(double nr) { return nr < -0.005 ? -1 : (int)MathFloor((nr + 0.005) / MathMax(0.01, InpCrkXStep)); }
double CLeg::XTarget(double nr)
{
   if(nr < -0.005) return -nr;
   if(nr >= crkPk - 0.005) return 0;
   double xs = MathMax(0.01, InpCrkXStep);
   return MathMax(0.0, MathMin(crkPk, (MathFloor((nr + 0.005) / xs) + 1) * xs) - nr);
}
//--- v5.0 Crooks L: the parts of a loss just booked, from the drawdown after it (below the start: from the start; above it: from the best)
int CLeg::LParts()
{
   double b = BookBase(), nr = totalNet - gNet0, dd = 0, step = 0; int mx = 1;
   if(nr < 0) { dd = -nr; step = InpCrkLZ1 * b; mx = InpCrkLZ1N > 1 ? InpCrkLZ1N : 1; }
   else if(nr < crkPk) { dd = crkPk - nr; step = InpCrkLZ2 * b; mx = InpCrkLZ2N > 1 ? InpCrkLZ2N : 1; }
   else return 1;
   if(step <= 0) return 1;
   double np = MathCeil(dd / step - 1e-9);
   if(np > mx) np = mx;
   if(np < 1) np = 1;
   return (int)np;
}

//--- Crooks TP1 rule (exit at TP1, or any exit with InpCrkT1Any; recovery trades): the part p closed at TP1 banks the recovery amount, the rest runs to TP2.
//--- The size is the one whose stop-out at distance d loses exactly that amount: d = p x TP1 - (1 + p) x costs (p = 0.5: TP1 / 2 - 1.5 x costs),
//--- on the tick grid toward the entry (bid chart); 0 = not possible
double CLeg::CrkT1P() { return MathMax(10.0, MathMin(90.0, InpCrkT1Pct)) / 100.0; }
double CLeg::CrkT1Dist()
{
   if(!InpCrkT1 || (gpExitAt != EXIT_TP1 && !InpCrkT1Any) || !CrkRecNext() || CrkHedgeNow() || LadGuard() || KZone()) return 0;   // v4.6: not while the ladder's guard is on (v5.0: nor in the Crooks K zone)
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = TickSize();
   if(tv <= 0 || ts <= 0) return 0;
   double spr = CostSpr(), p = CrkT1P();
   double d = MathFloor((p * gpTp1R * trRisk - (1.0 + p) * (spr + InpCommLot * ts / tv)) / ts + 1e-9) * ts;
   return d >= ts ? d : 0;
}

//--- Crooks C over N wins: N, and the parts of the loss still to win back
int CLeg::CrkNp() { return InpRec == REC_CRL ? 1 : InpCrkCnOn ? MathMax(1, InpCrkCn) : 1; }   // v5.0: Crooks L takes its parts from the drawdown
int CLeg::CrkParts()
{
   if(InpRec == REC_CRL) { int mx = InpCrkLZ1N > InpCrkLZ2N ? InpCrkLZ1N : InpCrkLZ2N; if(mx < 1) mx = 1; return crkP < 1 ? 1 : crkP > mx ? mx : crkP; }
   int np = CrkNp(); return (crkP < 1 || crkP > np) ? np : crkP;
}
void CLeg::CrkCycle() { crkL = 0; crkN = 0; crkP = CrkNp(); crkF = 0; crkWait = false; crkWW = 0; crkNeedL = false; crkHg = false; crkFx = 0; }   // a new cycle at the base risk
//--- skip rule: a new day in your time zone while trading is paused; counted days end the pause (the day the count reaches 0 is still skipped)
void CLeg::CrkDayCount(bool counted) { if(!crkSkip) return; if(crkSkipLeft <= 0) crkSkip = false; else if(counted) crkSkipLeft--; }
//--- called for every live bar right after ProcessBar() (gDayOk is that bar's day filter): counted = every day, the ticked days, or Monday-Friday
void CLeg::CrkDayTick(datetime t)
{
   datetime ut = UserTime(t); int k = DayKey(ut);
   if(crkUDay == -1 || k == crkUDay) { crkUDay = k; return; }
   crkUDay = k;
   int dw = DowOf(ut);
   CrkDayCount(InpCrkPrAll || (gpDayOn ? gDayOk : (dw >= 1 && dw <= 5)));
}
//--- Crooks TP1 rule, stop before TP1: its distance from the entry (bid chart; the size always uses the tight distance d)
double CLeg::CrkT1Stop0Dist(double d)
{
   double ts = TickSize();
   if(InpCrkT1Stop == T1S_TIGHT || ts <= 0) return d;
   if(InpCrkT1Stop == T1S_K45) return MathFloor(0.45 * trRisk / ts + 1e-9) * ts;
   if(InpCrkT1Stop == T1S_K60) return MathFloor(0.6 * trRisk / ts + 1e-9) * ts;
   return trRisk;                                       // the normal stop
}
//--- stop-out loss at that stop / the recovery amount (1 for the tight stop, and for every trade without the TP1 rule)
double CLeg::CrkT1Mult()
{
   double d = CrkT1Dist();
   if(d <= 0) return 1.0;
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = TickSize();
   double spr = CostSpr();
   double per = (d + spr) / ts * tv + InpCommLot, perL = (CrkT1Stop0Dist(d) + spr) / ts * tv + InpCommLot;
   return per > 0 ? perL / per : 1.0;
}

//--- v4.8: the values the EA uses: the inputs (Custom) or the preset's tested values (written by build/patch_ea_v48.py from presets/preset_data.py)
void CLeg::PresetApply()
{
   int  pi = (int)InpPreset;
   bool pc = pi == 0;
   gpStructLen = pc ? InpStructLen : ((pi == 19 || pi == 21 || pi == 23 || pi == 24) ? 20 : 10);
   gpBrkLen = pc ? InpBrkLen : ((pi == 15) ? 8 : 6);
   gpEntryLen = pc ? InpEntryLen : ((pi == 17) ? 8 : 6);
   gpRetestBars = pc ? InpRetestBars : (5);
   gpDispAtr = pc ? InpDispAtr : ((pi == 3) ? 0.4 : (pi == 18) ? 0.65 : (pi == 21 || pi == 23) ? 0.5 : 0.8);
   gpBodyPct = pc ? InpBodyPct : ((pi == 20) ? 60.0 : (pi == 23) ? 45.0 : 55.0);
   gpClosePct = pc ? InpClosePct : (25.0);
   gpMomLen = pc ? InpMomLen : ((pi == 7 || pi == 18 || pi == 21) ? 5 : 10);
   gpMomAtr = pc ? InpMomAtr : (0.85);
   gpCmoMin = pc ? InpCmoMin : ((pi == 10) ? 30.0 : 20.0);
   gpRearm = pc ? InpRearm : (ENUM_REARM)(REARM_KEEP);
   gpStopMode = pc ? InpStopMode : (ENUM_STOP_MODE)(STOP_ATR);
   gpStopAtr = pc ? InpStopAtr : ((pi == 5 || pi == 6 || pi == 7 || pi == 18) ? 2.4 : (pi == 8 || pi == 25) ? 1.8 : (pi == 19 || pi == 20 || pi == 21 || pi == 22 || pi == 23 || pi == 24) ? 2.2 : 4.0);
   gpStopLen = pc ? InpStopLen : (6);
   gpStopBufAtr = pc ? InpStopBufAtr : (0.22);
   gpHalfStop = pc ? InpHalfStop : (true);
   gpHalfStopAtr = pc ? InpHalfStopAtr : ((pi == 9 || pi == 10 || pi == 11 || pi == 12 || pi == 13 || pi == 14 || pi == 15 || pi == 17) ? 1.2 : 0.9);
   gpBiasNet = pc ? InpBiasNet : (3);
   gpImpBody = pc ? InpImpBody : (50.0);
   gpHalfOpenOut = pc ? InpHalfOpenOut : (true);
   gpHalfStrict = pc ? InpHalfStrict : (false);
   gpHalfCap = pc ? InpHalfCap : (false);
   gpCooldown = pc ? InpCooldown : ((pi == 1) ? 8 : (pi == 2) ? 30 : (pi == 18) ? 12 : 1);
   gpMaxFills = pc ? InpMaxFills : ((pi == 19 || pi == 22) ? 1 : 5);
   gpDayStopR = pc ? InpDayStopR : (0.0);
   gpFillBarStopR = pc ? InpFillBarStopR : (false);
   gpLegReset = pc ? InpLegReset : (true);
   gpAtrLen = pc ? InpAtrLen : (14);
   gpVwapFilter = pc ? InpVwapFilter : (true);
   gpSlopeBars = pc ? InpSlopeBars : ((pi == 11) ? 0 : 3);
   gpSlopeCross = pc ? InpSlopeCross : (true);
   gpMinOpenBars = pc ? InpMinOpenBars : (0);
   gpSkipSunday = pc ? InpSkipSunday : ((pi == 24) ? false : true);
   gpDeepOn = pc ? InpDeepOn : (false);
   gpDeepFar = pc ? InpDeepFar : (2.0);
   gpAllowLong = pc ? InpAllowLong : (true);
   gpAllowShort = pc ? InpAllowShort : (true);
   gpVwapAnchor = pc ? InpVwapAnchor : (ENUM_VW_ANCHOR)((pi == 9 || pi == 10 || pi == 11 || pi == 12 || pi == 13 || pi == 14 || pi == 15 || pi == 16 || pi == 17 || pi == 18 || pi == 20) ? VW_SESSION : VW_MONTH);
   gpVwapSrc = pc ? InpVwapSrc : (ENUM_APPLIED_PRICE)(PRICE_TYPICAL);
   gpEntryMode = pc ? InpEntryMode : (ENUM_ENTRY_MODE)((pi == 5 || pi == 6 || pi == 7 || pi == 8) ? ENTRY_MARKET : ENTRY_MODEL);
   gpEntryPct = pc ? InpEntryPct : (50.0);
   gpTp1R = pc ? InpTp1R : ((pi == 13) ? 0.5 : 0.6);
   gpTp2R = pc ? InpTp2R : (1.0);
   gpTp3R = pc ? InpTp3R : (1.5);
   gpTp4R = pc ? InpTp4R : ((pi == 5) ? 2.5 : (pi == 23) ? 3.0 : 2.0);
   gpExitAt = pc ? InpExitAt : (ENUM_EXIT_AT)(EXIT_TP4);
   gpMv1On = pc ? InpMv1On : (false);
   gpMv1R = pc ? InpMv1R : (0.0);
   gpMv2On = pc ? InpMv2On : ((pi == 6 || pi == 14) ? true : false);
   gpMv2R = pc ? InpMv2R : (0.6);
   gpMv3On = pc ? InpMv3On : ((pi == 9 || pi == 10 || pi == 11 || pi == 12 || pi == 13 || pi == 14 || pi == 15 || pi == 17) ? true : false);
   gpMv3R = pc ? InpMv3R : (1.0);
   gpNoChase = pc ? InpNoChase : ((pi == 18 || pi == 19 || pi == 20 || pi == 21 || pi == 22 || pi == 24 || pi == 25) ? true : false);
   gpNoChaseSig = pc ? InpNoChaseSig : ((pi == 18 || pi == 20) ? 2.0 : (pi == 19 || pi == 21 || pi == 22 || pi == 24) ? 1.25 : (pi == 25) ? 2.2 : 2.4);
   gpLossBlock = pc ? InpLossBlock : (false);
   gpMinVwOn = pc ? InpMinVwOn : (false);
   gpMinVwAtr = pc ? InpMinVwAtr : (1.0);
   gpMaxVwOn = pc ? InpMaxVwOn : (false);
   gpMaxVwDist = pc ? InpMaxVwDist : (5.0);
   gpMaxVwUnit = pc ? InpMaxVwUnit : (ENUM_VW_UNIT)(VWU_ATR);
   gpStopVwOn = pc ? InpStopVwOn : (false);
   gpStopVwBuf = pc ? InpStopVwBuf : (0.0);
   gpTouchVwOn = pc ? InpTouchVwOn : (false);
   gpTouchVwN = pc ? InpTouchVwN : (3);
   gpEntVwOn = pc ? InpEntVwOn : (false);
   gpEntVwAtr = pc ? InpEntVwAtr : (0.75);
   gpChopOn = pc ? InpChopOn : ((pi == 5 || pi == 6 || pi == 7 || pi == 8 || pi == 12) ? true : false);
   gpChopMax = pc ? InpChopMax : ((pi == 5 || pi == 6 || pi == 7 || pi == 8) ? 8.0 : (pi == 12) ? 16.0 : 12.0);
   gpEmaOn = pc ? InpEmaOn : ((pi == 8 || pi == 10 || pi == 11 || pi == 17) ? true : false);
   gpEmaMax = pc ? InpEmaMax : ((pi == 8) ? 1.4 : (pi == 10 || pi == 11 || pi == 17) ? 1.2 : 1.65);
   // time filters: your days and news windows only for Custom or with Add my filters; the preset's own hours / kill zone unless your hours or kill zones replace them
   bool myF = pc || InpAddMine;
   bool ownS = !pc && !(InpAddMine && (InpHoursOn || InpKzOn));
   gpDayOn = myF && InpDayOn;
   gpHoursOn = ownS ? ((pi == 5 || pi == 6 || pi == 7 || pi == 8) ? true : false) : InpHoursOn;
   gpStartH = ownS ? ((pi == 5 || pi == 6 || pi == 7 || pi == 8) ? 18 : 0) : InpStartH;
   gpStartM = ownS ? ((pi == 5 || pi == 6 || pi == 7 || pi == 8) ? 30 : 0) : InpStartM;
   gpEndH = ownS ? ((pi == 5 || pi == 6 || pi == 7 || pi == 8) ? 22 : 0) : InpEndH;
   gpEndM = ownS ? ((pi == 5 || pi == 6 || pi == 7 || pi == 8) ? 30 : 0) : InpEndM;
   gpHrIst = ownS;
   gpKzOn = ownS ? ((pi == 1 || pi == 2 || pi == 3 || pi == 4 || pi == 17) ? true : false) : InpKzOn;
   gpKzAsia = ownS ? ((pi == 17) ? true : false) : InpKzAsia;
   gpKzLon = ownS ? (false) : InpKzLon;
   gpKzNy = ownS ? (false) : InpKzNy;
   gpKzLc = ownS ? ((pi == 1 || pi == 2 || pi == 3 || pi == 4) ? true : false) : InpKzLc;
   gpKzAuto = ownS ? (false) : InpKzAuto;
   gpKzShift = ownS ? (0) : (int)InpKzShift;
   gpDNewsOn = myF && InpDNewsOn;
   gpN1On = myF && InpN1On;
   gpN2On = myF && InpN2On;
   gpN3On = myF && InpN3On;
   gpN4On = myF && InpN4On;
   gpN5On = myF && InpN5On;
   gpP1 = pc ? InpP1 : (pi == 10 || pi == 12 || pi == 13 || pi == 19 || pi == 21 || pi == 22) ? 70.0 : 0.0;
   gpP2 = pc ? InpP2 : 0.0;
   gpP3 = pc ? InpP3 : 0.0;
   gpTf = pc ? 0 : ((pi == 1 || pi == 2 || pi == 3 || pi == 4) ? (int)PERIOD_M1 : (pi == 5 || pi == 6 || pi == 7 || pi == 8) ? (int)PERIOD_M5 : (pi == 18 || pi == 19 || pi == 20 || pi == 21 || pi == 22 || pi == 23 || pi == 24 || pi == 25) ? (int)PERIOD_H1 : (int)PERIOD_M15);
   gpTfOk = pc || (int)_Period == gpTf;
   if(!InpBestOn) return;                             // v7.1 BEST SETTINGS: the researched set of this chart timeframe
   int bt = BestTf();
   gpStructLen = (bt == 2 ? 6 : 10);
   gpBrkLen = (bt == 2 ? 4 : 6);
   gpEntryLen = 6;
   gpRetestBars = 5;
   gpDispAtr = (bt == 0 ? 0.5 : bt == 1 ? 0.8 : 0.5);
   gpBodyPct = (bt == 0 ? 55.0 : 40.0);
   gpClosePct = 45.0;
   gpMomLen = 5;
   gpMomAtr = (bt == 2 ? 0.85 : 0.5);
   gpCmoMin = 20.0;
   gpStopAtr = 1.4;
   gpStopLen = 6;
   gpStopBufAtr = 0.22;
   gpHalfStop = true;
   gpHalfStopAtr = 0.9;
   gpBiasNet = 3;
   gpImpBody = 50.0;
   gpHalfOpenOut = true;
   gpHalfStrict = false;
   gpHalfCap = (bt == 2 ? true : false);
   gpCooldown = 1;
   gpMaxFills = 20;
   gpDayStopR = 0.0;
   gpFillBarStopR = false;
   gpLegReset = true;
   gpAtrLen = 14;
   gpVwapFilter = (bt == 0 ? true : bt == 1 ? false : true);
   gpSlopeBars = (bt == 0 ? 3 : 0);
   gpSlopeCross = true;
   gpMinOpenBars = 0;
   gpSkipSunday = true;
   gpDeepOn = false;
   gpAllowLong = true;
   gpAllowShort = true;
   gpTp1R = 0.6;
   gpTp2R = 1.0;
   gpTp3R = 1.5;
   gpTp4R = 2.0;
   gpRearm = REARM_KEEP;
   gpStopMode = STOP_ATR;
   gpEntryMode = ENTRY_MODEL;
   gpExitAt = EXIT_TP4;
   gpVwapAnchor = VW_SESSION;
   gpVwapSrc = PRICE_TYPICAL;
   gpMv1On = false;
   gpMv2On = false;
   gpMv3On = false;
   gpNoChase = false;
   gpLossBlock = false;
   gpChopOn = false;
   gpEmaOn = false;
   gpMinVwOn = false;
   gpMaxVwOn = false;
   gpStopVwOn = false;
   gpTouchVwOn = false;
   gpEntVwOn = false;
   gpDayOn = false;
   gpHoursOn = false;
   gpKzOn = false;
}
string CLeg::PresetName()
{
   switch(InpPreset)
   {
      case PRE_M1_S1: return "M1-S1";
      case PRE_M1_S2: return "M1-S2";
      case PRE_M1_S3: return "M1-S3";
      case PRE_M1_S4: return "M1-S4";
      case PRE_M5_S1: return "M5-S1";
      case PRE_M5_S2: return "M5-S2";
      case PRE_M5_S3: return "M5-S3";
      case PRE_M5_S4: return "M5-S4";
      case PRE_M15_S1: return "M15-S1";
      case PRE_M15_S2: return "M15-S2";
      case PRE_M15_S3: return "M15-S3";
      case PRE_M15_S4: return "M15-S4";
      case PRE_M15_S5: return "M15-S5";
      case PRE_M15_S6: return "M15-S6";
      case PRE_M15_S7: return "M15-S7";
      case PRE_M15_S8: return "M15-S8";
      case PRE_M15_S9: return "M15-S9";
      case PRE_H1_S1: return "H1-S1";
      case PRE_H1_S2: return "H1-S2";
      case PRE_H1_S3: return "H1-S3";
      case PRE_H1_S4: return "H1-S4";
      case PRE_H1_S5: return "H1-S5";
      case PRE_H1_S6: return "H1-S6";
      case PRE_H1_S7: return "H1-S7";
      case PRE_H1_S8: return "H1-S8";
      default: break;
   }
   return "Custom";
}

//--- monthly profit lock (calendar month in your time zone; closed deals, costs included) and the monthly restart of the loss recovery
void CLeg::RecoveryRestart()                                // like the hard cap's Start again: the loss recovery starts again from the base risk
{
   recPool = 0; recLosses = 0; dUnits = 1; carried = 0; LabReset(); parWins = 0; rdUnits = 1; oscU = 1; oscP = 0; CrkCycle(); crkW = false;
   crkSkip = false; crkSkipLeft = 0; s1326 = 0; mmLossRow = 0; mmCoolLeft = 0; pzLoss = false;
}
void CLeg::MonthRestart()                                   // v4.8: the monthly restart: the loss recovery, the profit ladder / Crooks J / Rule C split count from here, a hard-cap stop ends
{
   RecoveryRestart(); gNet0 = totalNet; crkPk = 0; capStop = false; mmEn = 0;   // v5.4: the balance average starts again
}
void CLeg::MonthTick(datetime ut)                           // a new month: the locks start again; the recovery restart waits until no trade of the old month is left
{
   MqlDateTime d; TimeToStruct(ut, d);
   int k = d.year * 100 + d.mon;
   if(gMonKey != -1 && k != gMonKey) { monPnl = 0; monPeak = 0; monStop = false; monLocked = false; if(InpMRestart) monRestPend = true; }
   gMonKey = k;
}
void CLeg::MonthCheck()                                     // stop for the month at the lock amount, or when the profit falls back to the locked part of its high
{
   if(InpMLockOn && monPnl >= InpMLockAmt) monStop = true;
   if(InpPLockOn)
   {
      monPeak = MathMax(monPeak, monPnl);
      if(monPnl >= InpPLockAt) monLocked = true;
      if(monLocked && monPnl <= InpPLockPct / 100.0 * monPeak) monStop = true;
   }
}
void CLeg::MonthFromHistory()                               // after a restart: this month's closed trades, its high and the locks from the deal history
{
   datetime b1 = iTime(_Symbol, _Period, 1), now = TimeCurrent();
   MqlDateTime d; TimeToStruct(UserTime(b1 > 0 ? b1 : now), d);
   gMonKey = d.year * 100 + d.mon;                    // the month of the last closed bar, as MonthTick will see it
   monPnl = 0; monPeak = 0; monLocked = false; monStop = false;
   long open[]; int no = 0;                           // positions still open: their deals are not closed profit yet
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong pt = PositionGetTicket(i);
      if(pt == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != gMagic) continue;
      ArrayResize(open, no + 1); open[no++] = PositionGetInteger(POSITION_IDENTIFIER);
   }
   if(!HistorySelect(now - 40 * 86400, now + 86400)) return;
   int n = HistoryDealsTotal();
   for(int i = 0; i < n; i++)
   {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0 || !DealIsMine(tk, n)) continue;      // v4.4: also an exit by hand, from the phone app or by another EA
      MqlDateTime dd; TimeToStruct(UserTime((datetime)HistoryDealGetInteger(tk, DEAL_TIME)), dd);
      if(dd.year * 100 + dd.mon != gMonKey) continue;  // only this month's deals (your time zone)
      long pid = HistoryDealGetInteger(tk, DEAL_POSITION_ID); bool isOpen = false;
      for(int q = 0; q < no; q++) if(open[q] == pid) { isOpen = true; break; }
      if(isOpen) continue;
      monPnl += HistoryDealGetDouble(tk, DEAL_PROFIT) + HistoryDealGetDouble(tk, DEAL_COMMISSION) + HistoryDealGetDouble(tk, DEAL_SWAP) + HistoryDealGetDouble(tk, DEAL_FEE);
      long e = HistoryDealGetInteger(tk, DEAL_ENTRY);
      if(e == DEAL_ENTRY_OUT || e == DEAL_ENTRY_INOUT || e == DEAL_ENTRY_OUT_BY) MonthCheck();
   }
}

//--- risk $ for the next trade (loss recovery + hard cap) -------------------
//--- v4.5 Crooks F / H / I / J: the most a recovery trade may risk (F / H / I: its real stop-out loss, a TP1-rule trade's wider stop included)
double CLeg::CrkRecLimit(double r, double base)
{
   double mul = CrkT1Mult();
   if(InpRec == REC_CRF || InpRec == REC_CRI) r = MathMin(r, MathMax(1.0, InpCrkFK) * base / mul);
   else if(InpRec == REC_CRX && InpCrkXLim == CXL_TRADE) r = MathMin(r, MathMax(base, InpCrkXLimUsd) / mul);   // v5.2 Crooks X: the per-trade limit
   else if(InpRec == REC_CRH) r = MathMin(r, MathMax(base, AccountInfoDouble(ACCOUNT_EQUITY) * InpCrkHPct / 100.0) / mul);
   else if((InpRec == REC_CRJ || InpRec == REC_CRK) && InpCrkJX > 0) r = MathMax(base, r * MathMax(0.0, 1.0 - MathMax(0.0, crkPk - (totalNet - gNet0)) / (InpCrkJX * base)));   // v5.0: K too
   return r;
}
//--- the risk of a Crooks rule's next trade at this base (v4.6: also at the profit ladder's base)
double CLeg::CrkRule(double base, double exitR, double minRisk)
{
   double x = (CrkCFam() && InpCrkPart == CPS_FIXED && crkFx > 0 ? MathMin(crkFx, crkL) : crkL / (InpRec == REC_CRB ? InpCSplit : CrkCFam() ? CrkParts() : 1)) * (CrkCFam() ? CrkPrPct() : 1.0);   // v5.3: the fixed part   // % rule: a part of the loss
   bool rn = CrkRecNext();
   double r = !rn ? base : CrkT1Dist() > 0 ? MathMax(base, x) : exitR > 0 ? MathMax(base, x / exitR) : base;   // TP1 rule: a stop-out loses x
   if(rn) r = CrkRecLimit(r, base);                                  // v4.5 Crooks F / H / I / J
   else if(crkL > 0 && (InpRec == REC_CRE || InpRec == REC_CRI || InpRec == REC_CRL || InpRec == REC_CRX) && minRisk > 0) r = MathMin(base, minRisk);   // v4.5 Crooks E / I (v5.0: L): the small lot while waiting
   return r;
}
//--- the $ risk of the next trade; minRisk: the stop-out loss of the 0.01 lot (Crooks E / I lot) on this setup (0 = not known: the base is used);
//--- kRisk: the stop-out loss of the Crooks K careful lots on this setup (0 = not known: the base)
//--- v5.4 money rules: the kept R values and closed balances (oldest first), Kelly learned from them, the average closed profit
void CLeg::MmPushR(double v)  { if(mmRn >= MM_MAX) { for(int q = 1; q < MM_MAX; q++) mmR[q - 1] = mmR[q]; mmRn = MM_MAX - 1; } mmR[mmRn++] = v; }
void CLeg::MmPushEq(double v)
{
   if(mmEn <= 0) { mmEq[0] = 0; mmEn = 1; }
   if(mmEn >= MM_MAX) { for(int q = 1; q < MM_MAX; q++) mmEq[q - 1] = mmEq[q]; mmEn = MM_MAX - 1; }
   mmEq[mmEn++] = v;
}
double CLeg::MmMA()
{
   if(mmEn <= 0) return 0;
   int n = MathMax(1, MathMin(MathMin(InpMmEqN, MM_MAX), mmEn)); double sm = 0;
   for(int q = mmEn - n; q < mmEn; q++) sm += mmEq[q];
   return sm / n;
}
double CLeg::MmKelly(double base, double eq, double ml)
{
   if(mmRn < MathMax(1, InpMmKMin)) return base;
   int w0 = MathMax(0, mmRn - MathMax(1, MathMin(InpMmKWin, MM_MAX))), n = mmRn - w0, nw = 0, nl = 0; double sw = 0, sl = 0;
   for(int q = w0; q < mmRn; q++) { if(mmR[q] > 0) { nw++; sw += mmR[q]; } else { nl++; sl += mmR[q]; } }
   double p = (double)nw / n, rw = nw > 0 ? sw / nw : 0, lw = nl > 0 ? -sl / nl : 1.0;
   double f = (rw > 0 && lw > 0) ? MathMax(0.0, (p * rw - (1 - p) * lw) / (rw * lw)) * InpMmKFrac : 0;
   return f > 0 ? f * eq * lw : ml;
}
bool CLeg::MmRule() { return InpRec >= REC_KELLY && InpRec <= REC_C5; }
double CLeg::NextRisk(double exitR, bool canTake, double minRisk, double kRisk)
{
   gRisk = 0;
   double base = BaseRisk(trRisk);                    // v4.7: the base of this setup (Position size)
   double dv = SizeProfit() ? PDiv(exitR) : 1.0;      // v5.1: Profit: a final-TP win per $ of stop-out loss here, costs included (Risk: 1)
   double xr = SizeProfit() ? dv : exitR;             //   Exact and the Crooks recovery divide by it (Risk: the final TP's R)
   if(SizeProfit() && InpSizeMode != PSZ_LOT && dv > 0) base = base / dv;   // v5.0: the base is the win at the final TP (v5.1: with costs)
   double r = base;
   gBase = base; gBaseWin = SizeProfit() ? base * dv : base;
   if(base <= 0) return 0;                            // no base: size 0 (never a zero divide below)
   double stepBase = 0;
   double netR = totalNet - gNet0;                    // v4.8: the closed profit since the monthly restart
   if(netR >= 1000) { int kk = (int)MathFloor((netR - 1000) / 500); stepBase = (1000.0 + 500.0 * kk) / (8 + kk); }
   else if(netR >= 500) stepBase = 100.0;
   else if(netR >= 200) stepBase = 200.0 / 3.0;
   stepBase = stepBase / dv;                          // v5.0: a base amount
   double baseC = InpRec == REC_CS ? MathMax(base, InpCapOn ? MathMin(stepBase, InpHardCap) : stepBase) : base;
   double fa = 1, fb = 1;
   for(int k = 2; k <= recLosses; k++) { double fc = fa + fb; fa = fb; fb = fc; }
   double oscGoal = SizeProfit() ? base * dv : base;   // v5.0: with Profit the cycle goal is one base win
   int oscNeed = xr > 0 ? (int)MathMax(1, MathMin(1e9, MathCeil((oscGoal - oscP) / (base * xr)))) : 1;   // v4.7: no int overflow
   switch(InpRec)
   {
      case REC_ALL:   r = base + recPool / dv; break;
      case REC_SPLIT: r = base + recPool / InpRecN / dv; break;
      case REC_PART:  r = base + recPool * InpRecPct / 100.0 / dv; break;
      case REC_MART:  r = base * MathPow(InpRecMult, recLosses); break;
      case REC_EXACT: r = base + recPool / xr; break;
      case REC_STEP:  r = base + InpRecStep * recLosses / dv; break;
      case REC_FIB:   r = base * (recLosses == 0 ? 1.0 : fb); break;
      case REC_DALE:  r = base * dUnits; break;
      case REC_C:
      case REC_CS:    r = MathMax(baseC, carried / InpCSplit / dv); break;
      case REC_LAB:   r = base * LabUnits(); break;
      case REC_GMART: r = base * MathPow(InpRecMult, recLosses) + base * recLosses; break;
      case REC_PAR:   r = base * MathPow(2, parWins); break;
      case REC_RDALE: r = base * rdUnits; break;
      case REC_DELAY: r = recLosses >= InpDelayN ? base + recPool / InpRecN / dv : base; break;
      case REC_EQPCT: r = AccountInfoDouble(ACCOUNT_EQUITY) * InpEqPct / 100.0 / dv; break;
      case REC_OSC:   r = base * MathMin(oscU, oscNeed); break;
      case REC_CRA:
      case REC_CRB:
      case REC_CRC:
      case REC_CRD:
      case REC_CRE:
      case REC_CRF:
      case REC_CRG:
      case REC_CRH:
      case REC_CRI:
      case REC_CRJ:
      case REC_CRK:
      case REC_CRL:
      case REC_CRX:
      {
         r = CrkRule(LBase(base, dv), xr, minRisk);   // v5.0 Crooks L: the base grows at a new best (v5.1: Profit divides by dv)
         if(LadOn())                                                       // v4.6 profit ladder: the rule at the ladder's base, the extra paid from the cushion
         {
            double cush = 0, lam = 0, phi = 0, bmax = 0, gam = 0;
            double lb = LadBase(base, cush); LadPar(lam, phi, bmax, gam);
            r = LadGuard() ? (minRisk > 0 ? MathMin(base, minRisk) : base) : MathMin(CrkRule(lb, xr, minRisk), r + gam * cush / CrkT1Mult());
         }
         if(KZone()) r = crkW ? KCare(base, dv, kRisk) : (minRisk > 0 ? MathMin(base, minRisk) : base);   // v5.0 Crooks K below the start
         break;
      }
      case REC_KELLY:
      case REC_1326:
      case REC_EQF:
      case REC_DDCUT:
      case REC_COOL:
      case REC_C1:
      case REC_C2:
      case REC_C3:
      case REC_C4:
      case REC_C5:
      {
         double eq = AccountInfoDouble(ACCOUNT_EQUITY), nr = totalNet - gNet0, st0 = eq - nr;
         double dd = (crkPk > nr && st0 + crkPk > 0) ? (crkPk - nr) / (st0 + crkPk) : 0;
         double ml = minRisk > 0 ? minRisk : base, ma = MmMA(), u[4] = {1, 3, 2, 6};
         double brake = base * MathMin(1.0, st0 > 0 ? eq / st0 : 1.0) * (dd < InpMmDd2 / 100.0 ? 0.5 : 0.25);
         int k = s1326 < 0 ? 0 : s1326 > 3 ? 3 : s1326;
         if(InpRec == REC_KELLY) r = MmKelly(base, eq, ml);
         else if(InpRec == REC_1326) r = base * u[k];
         else if(InpRec == REC_EQF) r = base * (nr >= ma - 1e-9 ? 1.0 : InpMmEqLow);
         else if(InpRec == REC_DDCUT) r = base * (dd < InpMmDd1 / 100.0 ? 1.0 : dd < InpMmDd2 / 100.0 ? 0.5 : 0.25);
         else if(InpRec == REC_COOL) r = base;
         else if(InpRec == REC_C1) r = nr >= 0 && dd < InpMmDd1 / 100.0 ? base * MathPow(2, parWins) : brake;
         else if(InpRec == REC_C2) r = nr >= 0 ? base * u[k] : MathMin(base, ml);
         else if(InpRec == REC_C3) r = eq * InpMmC3Pct / 100.0 / dv * (nr >= ma - 1e-9 ? 1.0 : InpMmEqLow);
         else if(InpRec == REC_C4) r = MmKelly(base, eq, ml) * (dd >= InpMmDd1 / 100.0 ? 0.5 : 1.0);
         else r = nr >= 0 ? base + MathMin(recPool / MathMax(1, InpRecN) / dv, InpMmC5Share / 100.0 * nr) : brake;
         if(InpRec >= REC_C1) r = MathMin(r, InpMmCap / 100.0 * eq);   // the combinations: never more than Cap % of the equity
         break;
      }
      case REC_PZ:    r = pzLoss && minRisk > 0 ? MathMin(base, minRisk) : base; break;   // v6.2: the small lot after a loss, the base after a win
      default:        r = base;
   }
   double mul = CrkT1Mult();                       // the hard cap covers the real stop-out loss of a TP1-rule trade
   if(InpCapOn && r * mul > InpHardCap && canTake)   // a signal that is skipped anyway never restarts the cycle or stops trading
   {
      if(InpCapAction == CAP_STOP) capStop = true;
      else if(InpCapAction == CAP_RESET)
      {
         recPool = 0; recLosses = 0; dUnits = 1; carried = 0; LabReset(); parWins = 0; rdUnits = 1; oscU = 1; oscP = 0; CrkCycle(); crkW = false;
         s1326 = 0; mmLossRow = 0; mmCoolLeft = 0; pzLoss = false;   // v5.4, v6.2
         r = MathMin(baseC, InpHardCap);
      }
      else r = InpHardCap / mul;
   }
   gRisk = r;                                      // v5.4: the planned risk (a trade's R = its P&L / this)
   return r;
}

//--- the engine's events for the EA's own setup (arm bar exArm): ProcessBar plus which of its events are this trade's. A fill (step 2) is
//--- always the setup armed before the bar; an exit is the live trade's (step 1) or a stop on its fill bar (step 2); a stop move is the
//--- live trade's. ProcessBar itself is untouched (the same engine as the TradingView files)
void CLeg::EngStep(int s)
{
   long pa = armBar; int ps = st;
   ProcessBar(s);
   bool mine = exArm >= 0 && pa == exArm;
   gOurFill = mine && evFill;
   gOurExit = evExit && ((mine && MathAbs(ps) == 2) || gOurFill);
   gOurWin  = gOurExit && evWin;
   gOurMove = mine && MathAbs(ps) == 2 && evMove;
}
//--- open time of the bar with engine index idx (the last processed bar is shift 1: after OnNewBar, a start, a catch-up)
datetime CLeg::BarTimeOf(long idx)
{
   if(idx < 0 || idx > bi || gLastDone <= 0) return 0;
   int s0 = iBarShift(_Symbol, _Period, gLastDone, true);   // the last processed bar: shift 1 after a bar close, more when bars arrived since
   if(s0 < 0) return 0;
   int s = s0 + (int)(bi - idx);
   return s < Bars(_Symbol, _Period) ? iTime(_Symbol, _Period, s) : 0;
}

//--- lots for a $ risk and a stop distance --------------------------------
double CLeg::LotsFor(double riskAmt, double stopDist, double entry, bool isL, double lossDist)
{
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double ts = TickSize();
   if(tv <= 0 || ts <= 0 || stopDist <= 0) return 0;
   double spr = CostSpr();
   double perLot = (stopDist + MathMax(spr, 0)) / ts * tv + InpCommLot;   // stop-out loss per lot incl. spread and commission
   double lossPerLot = ((lossDist > 0 ? lossDist : stopDist) + MathMax(spr, 0)) / ts * tv + InpCommLot;   // the real stop-out loss per lot
   double v = riskAmt / perLot;
   double notionalPerLot = entry / ts * tv, vLev = DBL_MAX;
   if(InpLeverage > 0 && notionalPerLot > 0) vLev = AccountInfoDouble(ACCOUNT_EQUITY) * InpLeverage / notionalPerLot;
   v = MathMin(v, vLev);
   double step = InpLotStep > 0 ? InpLotStep : SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = vmin > 0 ? vmin : 0.01;
   double v0 = v, vDown = MathFloor(v / step + 1e-9) * step, vNear = MathRound(v / step + 1e-9) * step;
   // to the nearest step only while the stop-out loss stays inside the hard cap and the size inside the leverage limit
   bool nearOk = InpLotRound == LOTR_NEAR && vNear > vDown + step * 0.5 && !(InpCapOn && vNear * lossPerLot > InpHardCap + 1e-9) && vNear <= vLev + 1e-9;
   v = nearOk ? vNear : vDown;
   // below the broker's minimum lot: trade the minimum (unless it breaks the hard cap or the leverage limit) or skip
   double vMinT = MathCeil(vmin / step - 1e-9) * step;         // the smallest multiple of the lot step the broker accepts
   if(v < vMinT - 1e-12 && v0 > 0)
      v = (InpSmallLot == SMALLL_MIN && !(InpCapOn && vMinT * lossPerLot > InpHardCap + 1e-9) && vMinT <= vLev + 1e-9) ? vMinT : 0;
   v = MathMin(v, vmax);
   double margin;
   ENUM_ORDER_TYPE ot = isL ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   while(v >= vmin && OrderCalcMargin(ot, _Symbol, v, entry, margin) && margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE)) v -= step;
   if(v < vmin) return 0;
   return NormalizeDouble(v, 8);
}
//--- v4.5 Crooks E / I: the stop-out loss (spread and commission included, as LotsFor) of the lot used while a loss waits for a win:
//--- InpCrkELot, at least the broker's minimum, on its lot grid (LotsFor turns this amount back into exactly that lot)
double CLeg::LotRisk(double lotsIn, double stopDist)        // v5.0: any lot (the E / I lot, the Crooks K careful lots)
{
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = TickSize();
   if(tv <= 0 || ts <= 0 || stopDist <= 0) return 0;
   double step = InpLotStep > 0 ? InpLotStep : SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(step <= 0) step = vmin > 0 ? vmin : 0.01;
   double lots = MathCeil(MathMax(lotsIn, vmin) / step - 1e-9) * step;
   return lots * ((stopDist + MathMax(CostSpr(), 0)) / ts * tv + InpCommLot);
}
double CLeg::MinLotRisk(double stopDist) { return LotRisk(InpCrkELot, stopDist); }

//--- time filters (execution only) --------------------------------------------
bool CLeg::NewsBlock(datetime ut, bool &startNow, datetime utPrev)
{
   startNow = false;
   bool blk = false;
   long pre = (long)InpNewsPre * 60;
   bool on[5]; datetime ts[5]; int du[5];
   on[0] = gpN1On; on[1] = gpN2On; on[2] = gpN3On; on[3] = gpN4On; on[4] = gpN5On;
   ts[0] = InpN1T;  ts[1] = InpN2T;  ts[2] = InpN3T;  ts[3] = InpN4T;  ts[4] = InpN5T;
   du[0] = InpN1Dur; du[1] = InpN2Dur; du[2] = InpN3Dur; du[3] = InpN4Dur; du[4] = InpN5Dur;
   for(int k = 0; k < 5; k++)
   {
      if(!on[k]) continue;
      if(ut >= ts[k] - pre && ut < ts[k] + du[k] * 60) blk = true;
      if(ut >= ts[k] && utPrev < ts[k]) startNow = true;
   }
   if(gpDNewsOn)
   {
      // the window is set in summer time; with InpDNewsAuto it moves 1 hour later while New York is on winter time (same New York time all year)
      int sh = InpDNewsAuto && !NySummer(ut - (datetime)(InpUserGMT * 3600)) ? 60 : 0;
      int cur = MinOfDay(ut), prv = MinOfDay(utPrev), s0 = (InpDNewsH * 60 + InpDNewsM + sh) % 1440, e0 = s0 + InpDNewsDur;
      bool inWin = (cur >= s0 && cur < e0) || (e0 > 1440 && cur < e0 - 1440);
      int diff = (s0 - cur + 1440) % 1440;
      if(inWin || (InpNewsPre > 0 && diff > 0 && diff <= InpNewsPre)) blk = true;
      bool prevIn = (prv >= s0 && prv < e0) || (e0 > 1440 && prv < e0 - 1440);
      if(inWin && !prevIn) startNow = true;
   }
   return blk;
}

//--- broker order levels that trigger at the engine's (bid-chart) levels ------
double CLeg::Spr() { return InpBidChart ? MathMax(0.0, SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID)) : 0.0; }
double CLeg::EntryPx(bool isL) { return isL ? FloorTick(lim + TickSize() * 0.001 + Spr()) : CeilTick(lim - TickSize() * 0.001); }
double CLeg::StopPx(bool isL)  { double tl = TickSize() * 0.001; return isL ? FloorTick(stp + tl) : CeilTick(stp - tl + Spr()); }
double CLeg::TgtPx(bool isL, double lvl) { double tl = TickSize() * 0.001; return isL ? CeilTick(lvl + exCostPx - tl) : FloorTick(lvl - exCostPx + tl + Spr()); }
double CLeg::TgtPx0(bool isL, double lvl) { double tl = TickSize() * 0.001; return isL ? CeilTick(lvl - tl) : FloorTick(lvl + tl + Spr()); }   // v4.9: the salvage target (the entry), no earn-back push
double CLeg::T1StopPx(bool isL, double d) { return isL ? CeilTick(lim - d) : FloorTick(lim + d + Spr()); }   // Crooks TP1 rule stop, toward the entry
// the TP1-rule trade's first stop (Crooks TP1 rule, stop before TP1)
double CLeg::T1Stop0Px(bool isL, double d)
{
   if(InpCrkT1Stop == T1S_TIGHT || InpCrkT1Stop == T1S_K45 || InpCrkT1Stop == T1S_K60) return T1StopPx(isL, CrkT1Stop0Dist(d));
   return StopPx(isL);
}

double CLeg::MinDist() { return MathMax((double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL), (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL)) * _Point; }
//--- an entry order's stop loss and take profit (v4.4: the target goes to the broker with the order): the engine's levels for this setup, kept
//--- outside the stops level from what MT5 checks them against: the order's price (pending) or the price that closes the trade (market).
//--- SetExits re-sends the engine's levels once it has filled. false: a market entry with the price already past the target (no entry)
bool CLeg::OrderExits(bool isL, double ep, bool market, double &sl, double &tp)
{
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), minD = MinDist();
   double ref = market ? (isL ? bid : ask) : ep;
   sl = exT1 ? exT1Stop : StopPx(isL);
   tp = exT1 ? TgtPx(isL, exT1Tp2) : TgtPx(isL, tF);   // Crooks TP1 rule: the rest's TP2 (its TP1 part closes at market)
   if(market && (isL ? ref >= tp : ref <= tp)) return false;
   if(isL) { sl = MathMin(sl, FloorTick(MathMin(ep, ref) - minD)); tp = MathMax(tp, CeilTick(ref + minD)); }
   else    { sl = MathMax(sl, CeilTick(MathMax(ep, ref) + minD)); tp = MathMin(tp, FloorTick(ref - minD)); }
   return true;
}
//--- Crooks C hedge rule: a buy and a sell at the engine's entry level with the hedge stop loss and take profit
//--- (bid-chart levels: the buy-side prices are shifted by the spread, like the normal orders)
double CLeg::HgDist(double x)                                 // at least the stops level + the spread + 1 tick, or the broker rejects the order
{
   double ts = TickSize(), d = InpCrkHgUnit == HGU_R ? x * trRisk : x;
   double sp = MathMax(0.0, SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID));
   return MathMax(MinDist() + sp + ts, MathRound(d / ts) * ts);
}
void CLeg::HgLevels(bool buy, double &sl, double &tp)
{
   double tl = TickSize() * 0.001;
   if(buy) { sl = FloorTick(lim - exHgS + tl); tp = CeilTick(lim + exHgT - tl); }
   else    { sl = CeilTick(lim + exHgS - tl + Spr()); tp = FloorTick(lim - exHgT + tl + Spr()); }
}
bool CLeg::HgMarket(double v)                                // both trades at market (the level is reached, or Market entry); one trade alone is closed again
{
   double slB, tpB, slS, tpS; HgLevels(true, slB, tpB); HgLevels(false, slS, tpS);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), g = MinDist() + TickSize();
   slB = MathMin(slB, FloorTick(bid - g)); tpB = MathMax(tpB, CeilTick(bid + g));   // the price already past a level (a gap): keep the order valid
   slS = MathMax(slS, CeilTick(ask + g)); tpS = MathMin(tpS, FloorTick(ask - g));
   bool a = trade.Buy(v, _Symbol, 0, slB, tpB, "HEDGE");
   if(!a) Print("Hedge buy failed: ", trade.ResultRetcodeDescription());
   bool b = trade.Sell(v, _Symbol, 0, slS, tpS, "HEDGE");
   if(!b) Print("Hedge sell failed: ", trade.ResultRetcodeDescription());
   if(a != b) { CloseAll("hedge pair: only one of the two trades opened"); return false; }
   return a && b;
}
bool CLeg::PlaceHedge(bool isL, double v)                    // the pair's orders: a limit in the signal's direction and a stop the other way, both at the entry level
{
   if((trSrc == 1 && gpEntryMode == ENTRY_MARKET) || trMkt) return HgMarket(v);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), gap = MathMax(MinDist(), TickSize());
   double pB = EntryPx(true), pS = EntryPx(false);       // the buy and the sell trigger when the bid reaches the entry level
   double slB, tpB, slS, tpS; HgLevels(true, slB, tpB); HgLevels(false, slS, tpS);
   if(isL ? (ask <= pB || bid <= pS) : (bid >= pS || ask >= pB)) return HgMarket(v);   // at / through the level: both now
   if(isL ? (ask - pB < gap || bid - pS < gap) : (pS - bid < gap || pB - ask < gap)) { gVirt = true; return true; }   // inside the stops distance: VirtualEntry opens both
   bool a = isL ? trade.BuyLimit(v, pB, _Symbol, slB, tpB, ORDER_TIME_GTC, 0, "HEDGE") : trade.SellLimit(v, pS, _Symbol, slS, tpS, ORDER_TIME_GTC, 0, "HEDGE");
   bool b = a && (isL ? trade.SellStop(v, pS, _Symbol, slS, tpS, ORDER_TIME_GTC, 0, "HEDGE") : trade.BuyStop(v, pB, _Symbol, slB, tpB, ORDER_TIME_GTC, 0, "HEDGE"));
   if(!b) { Print("Hedge orders failed: ", trade.ResultRetcodeDescription()); CancelPending(); return false; }
   return true;
}
bool CLeg::HgOpen()                                          // a hedge trade of this EA is open (e.g. after a restart)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == gMagic && PositionGetString(POSITION_COMMENT) == "HEDGE") return true;
   }
   return false;
}
void CLeg::SetExits(bool withTarget)
{
   ulong tk; double vol, op;
   if(!HasPosition(tk, vol, op)) return;
   double sl = StopPx(exL), tp = withTarget ? (trTrig == 2 && exArm == armBar ? TgtPx0(exL, tF) : TgtPx(exL, tF)) : 0;   // v4.9: salvage: at the entry
   if(exT1) { sl = exT1Half ? NormalizeDouble(op, _Digits) : exT1Stop; tp = withTarget ? TgtPx(exL, exT1Tp2) : 0; }   // Crooks TP1 rule: rest to TP2, at the entry after TP1
   if(exKeepSl > 0 && (exL ? exKeepSl > sl : exKeepSl < sl)) sl = exKeepSl;   // an adopted position keeps its tighter stop
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double minD = MinDist();
   // price is already through the engine's stop or target: the engine exits on this bar, so exit now
   if(exL ? (bid <= sl || (tp > 0 && bid >= tp)) : (ask >= sl || (tp > 0 && ask <= tp)))
   { CloseAll((exL ? bid <= sl : ask >= sl) ? "the price is already past the stop" : "the price is already past the target"); return; }
   if(exL) { if(bid - sl < minD) sl = FloorTick(bid - minD); if(tp > 0 && tp - bid < minD) tp = CeilTick(bid + minD); }
   else    { if(sl - ask < minD) sl = CeilTick(ask + minD); if(tp > 0 && ask - tp < minD) tp = FloorTick(ask - minD); }
   bool same = MathAbs(PositionGetDouble(POSITION_SL) - sl) < TickSize() * 0.5 && MathAbs(PositionGetDouble(POSITION_TP) - tp) < TickSize() * 0.5;
   if(same || trade.PositionModify(tk, sl, tp)) { if(exT1 && exT1Half) exT1Be = true; if(exT1 && !exT1Half) exT1MvPend = false; }
   else Print("Stop/target update rejected (", trade.ResultRetcodeDescription(), "): SL ", DoubleToString(sl, _Digits), " TP ", DoubleToString(tp, _Digits));
}

//--- Crooks TP1 rule: move the stop before TP1 at a bar close (entry candle -> tight; a candle closed in profit -> tight or the entry)
void CLeg::T1StopMove()
{
   ulong tk; double vol, op;
   if(!HasPosition(tk, vol, op)) return;
   double c1 = iClose(_Symbol, PERIOD_CURRENT, 1);
   bool prof = exL ? c1 > exT1Entry : c1 < exT1Entry;
   double tgt = exT1Stop;
   if(InpCrkT1Stop == T1S_FILL || (InpCrkT1Stop == T1S_PT && prof)) tgt = exT1Tight;
   else if(InpCrkT1Stop == T1S_PBE && prof) tgt = exL ? FloorTick(exT1Entry + TickSize() * 0.001) : CeilTick(exT1Entry - TickSize() * 0.001 + Spr());   // the chart entry, like the strategy
   if(exL ? tgt > exT1Stop : tgt < exT1Stop) { exT1Stop = tgt; exT1MvPend = true; SetExits(true); }
}

//--- Crooks TP1 rule: close the TP1 part at market (rounded UP to the lot step, so it banks at least the recovery amount); the rest's stop then moves to the entry
void CLeg::T1Half(ulong tk, double vol)
{
   double step = InpLotStep > 0 ? InpLotStep : SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double cv = MathCeil(exLots * CrkT1P() / step - 1e-9) * step;
   if(cv >= vmin && vol - cv >= vmin - 1e-9)
   {
      gCloseWhy = "Crooks TP1 rule: the TP1 part"; if(PositionSelectByTicket(tk)) NoteClose(PositionGetInteger(POSITION_IDENTIFIER));
      if(trade.PositionClosePartial(tk, NormalizeDouble(cv, 8))) { exT1Half = true; SetExits(true); }
      else { Print("TP1 partial close failed (", trade.ResultRetcodeDescription(), "), retrying"); gT1Seen = true; }   // ticks retry while price is past TP1, the next bar close in any case
   }
   else CloseAll("Crooks TP1 rule: TP1 reached, too small to split, all closed");   // too small to split: close it all at TP1
}

//--- text helpers (table and markings) ----------------------------------------
string CLeg::SgnR(double r) { return (r >= 0 ? "+" : "") + DoubleToString(r, 2) + "R"; }
string CLeg::Share(int n, int total) { return total > 0 ? IntegerToString((int)MathRound(100.0 * n / total)) + "%" : "-"; }
string CLeg::AccTxt() { int n = totW + totL; return IntegerToString(n) + " trades | " + Share(totW, n) + " (" + IntegerToString(totW) + "W/" + IntegerToString(totL) + "L) | " + SgnR(totR); }
string CLeg::TpTxt()
{
   int n = totW + totL, xk = (int)gpExitAt;
   string s = "";
   for(int k = 1; k <= 4; k++) s += (k > 1 ? " | " : "") + "TP" + IntegerToString(k) + " " + (k > xk ? "n/a" : Share(tpHitN[k - 1], n) + " (" + IntegerToString(tpHitN[k - 1]) + ")");
   return s;
}
string CLeg::BeTxt() { int n = totW + totL; return "BE " + IntegerToString(beN) + " (" + Share(beN, n) + ") | locked profit " + IntegerToString(lkN) + " (" + Share(lkN, n) + ")" +
                 (InpSvOn ? " | salvage " + IntegerToString(svN) + " (" + Share(svN, n) + ")" : ""); }
string CLeg::FltTxt() { return IntegerToString(ghW + ghL) + " skipped | would have been " + IntegerToString(ghW) + "W/" + IntegerToString(ghL) + "L | " + SgnR(ghR); }
string CLeg::MonTxt(int m) { string a[12] = {"Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"}; return a[(m + 11) % 12]; }
string CLeg::DateTxt(datetime tm, bool withYear)
{
   MqlDateTime d; TimeToStruct(tm, d);
   return StringFormat("%02d %s ", d.day, MonTxt(d.mon)) + (withYear ? StringFormat("%02d", d.year % 100) : StringFormat("%02d:%02d", d.hour, d.min));
}

//--- trade markings: drawn for every bar the engine processes (history included), same events as the TradingView files
string CLeg::TrId(datetime tf) { return (gPfx + "X") + IntegerToString((long)tf) + "_"; }
void CLeg::MarkLine(string nm, datetime ta, double pa, datetime tb, double pb, color clr, int width, ENUM_LINE_STYLE sty)
{
   if(ObjectFind(0, nm) < 0) ObjectCreate(0, nm, OBJ_TREND, 0, ta, pa, tb, pb);
   else { ObjectMove(0, nm, 0, ta, pa); ObjectMove(0, nm, 1, tb, pb); }
   ObjectSetInteger(0, nm, OBJPROP_COLOR, clr);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, width);
   ObjectSetInteger(0, nm, OBJPROP_STYLE, sty);
   ObjectSetInteger(0, nm, OBJPROP_RAY_RIGHT, false);
   ObjectSetInteger(0, nm, OBJPROP_BACK, true);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, nm, OBJPROP_HIDDEN, true);
}
void CLeg::MarkBox(string nm, datetime ta, double pa, datetime tb, double pb, color clr)
{
   if(ObjectFind(0, nm) < 0) ObjectCreate(0, nm, OBJ_RECTANGLE, 0, ta, pa, tb, pb);
   else { ObjectMove(0, nm, 0, ta, pa); ObjectMove(0, nm, 1, tb, pb); }
   ObjectSetInteger(0, nm, OBJPROP_COLOR, clr);
   ObjectSetInteger(0, nm, OBJPROP_FILL, true);
   ObjectSetInteger(0, nm, OBJPROP_BACK, true);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, nm, OBJPROP_HIDDEN, true);
}
void CLeg::MarkText(string nm, datetime ta, double pa, string txt, color clr, ENUM_ANCHOR_POINT anc)
{
   if(ObjectFind(0, nm) < 0) ObjectCreate(0, nm, OBJ_TEXT, 0, ta, pa);
   else ObjectMove(0, nm, 0, ta, pa);
   ObjectSetString(0, nm, OBJPROP_TEXT, txt);
   ObjectSetString(0, nm, OBJPROP_FONT, "Arial");
   ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, 7);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, clr);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, anc);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, nm, OBJPROP_HIDDEN, true);
}
//--- the VWAP line: the engine's VWAP of this bar (vwHist[0], same anchor, source and volume as the signals), one segment from the previous
//--- bar, for the last gVwN bars (live: the segment that falls out of the window is removed); like the TradingView indicator's VWAP plot
void CLeg::VwDraw(datetime bt)
{
   double v = ArraySize(vwHist) > 0 ? vwHist[0] : 0;
   if(InpVwapShow && gCanDraw && gVwPrevT > 0 && v > 0 && gVwPrev > 0 && bt >= gVwCut)
   {
      string nm = (gPfx + "VW") + IntegerToString((long)bt);
      if(ObjectFind(0, nm) < 0) ObjectCreate(0, nm, OBJ_TREND, 0, gVwPrevT, gVwPrev, bt, v);
      else { ObjectMove(0, nm, 0, gVwPrevT, gVwPrev); ObjectMove(0, nm, 1, bt, v); }
      ObjectSetInteger(0, nm, OBJPROP_COLOR, InpVwapColor);
      ObjectSetInteger(0, nm, OBJPROP_WIDTH, (int)MathMax(1, MathMin(5, InpVwapWidth)));
      ObjectSetInteger(0, nm, OBJPROP_STYLE, STYLE_SOLID);
      ObjectSetInteger(0, nm, OBJPROP_RAY_RIGHT, false);
      ObjectSetInteger(0, nm, OBJPROP_BACK, false);           // over the candles, like the TradingView plot
      ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, nm, OBJPROP_HIDDEN, true);
      ObjectSetString(0, nm, OBJPROP_TOOLTIP, "VWAP " + DoubleToString(v, _Digits));
      if(gLive)                                         // the bars that left the window since the last cutoff (several after a disconnect)
      {
         for(int q = gVwN + 1; q < Bars(_Symbol, _Period); q++)
         {
            datetime ot = iTime(_Symbol, _Period, q);
            if(ot <= 0 || ot < gVwCut) break;
            ObjectDelete(0, (gPfx + "VW") + IntegerToString((long)ot));
         }
         datetime cut = iTime(_Symbol, _Period, gVwN);
         if(cut > gVwCut) gVwCut = cut;
      }
   }
   gVwPrevT = bt; gVwPrev = v;
}

// one engine bar: armed limit, then a filled trade's boxes, entry / TP lines, fill arrow and price labels, then its result
void CLeg::DrawBar(datetime bt)
{
   VwDraw(bt);                                          // v4.4: the VWAP line (its own switch, also with the markings off)
   if(!InpDraw || !gCanDraw) return;
   if(evCancel != 0 || evFill) ObjectDelete(0, (gPfx + "limit"));
   if(evArm) MarkLine((gPfx + "limit"), bt, lim, bt + PeriodSeconds() * gpRetestBars, lim, InpColEntry, 1, STYLE_DASH);   // MT5 dashes only width-1 lines
   int xk = (int)gpExitAt;
   if(evFill)
   {
      string id = TrId(bt);
      bool   isL = evFillL;
      MarkBox(id + "tgt", bt, MathMax(lim, tF), bt, MathMin(lim, tF), InpColTarget);
      MarkBox(id + "stp", bt, MathMax(lim, stp0), bt, MathMin(lim, stp0), InpColStop);
      MarkLine(id + "en", bt, lim, bt, lim, InpColEntry, 2, STYLE_SOLID);
      if(xk > 1) MarkLine(id + "tp1", bt, t1, bt, t1, InpColTarget, 1, STYLE_DOT);
      if(xk > 2) MarkLine(id + "tp2", bt, t2, bt, t2, InpColTarget, 1, STYLE_DOT);
      if(xk > 3) MarkLine(id + "tp3", bt, t3, bt, t3, InpColTarget, 1, STYLE_DOT);
      string an = id + "ar";
      if(ObjectFind(0, an) < 0) ObjectCreate(0, an, isL ? OBJ_ARROW_BUY : OBJ_ARROW_SELL, 0, bt, lim);
      ObjectSetInteger(0, an, OBJPROP_COLOR, isL ? InpColEntry : InpColStop);
      ObjectSetInteger(0, an, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, an, OBJPROP_HIDDEN, true);
      MarkText(id + "le", bt, lim, (isL ? "BUY " : "SELL ") + DoubleToString(lim, _Digits), InpColEntry, isL ? ANCHOR_LEFT_LOWER : ANCHOR_LEFT_UPPER);
      MarkText(id + "ls", bt, stp0, "SL " + DoubleToString(stp0, _Digits) + (trHalf ? " (half)" : ""), InpColStop, isL ? ANCHOR_LEFT_UPPER : ANCHOR_LEFT_LOWER);
      MarkText(id + "lt", bt, tF, "TP" + IntegerToString(xk) + " " + DoubleToString(tF, _Digits), InpColTarget, isL ? ANCHOR_LEFT_LOWER : ANCHOR_LEFT_UPPER);
      gDrawT = bt; gDrawOn = true;
      int n = ArraySize(gDrawn);
      ArrayResize(gDrawn, n + 1);
      gDrawn[n] = (long)bt;
      if(InpMaxDrawn > 0 && n + 1 > InpMaxDrawn) { ObjectsDeleteAll(0, TrId((datetime)gDrawn[0])); ArrayRemove(gDrawn, 0, 1); }
   }
   else if(gDrawOn)
   {
      string id = TrId(gDrawT);
      ObjectMove(0, id + "tgt", 1, bt, MathMin(lim, tF));
      ObjectMove(0, id + "stp", 1, bt, MathMin(lim, stp0));
      ObjectMove(0, id + "en", 1, bt, lim);
      if(xk > 1) ObjectMove(0, id + "tp1", 1, bt, t1);
      if(xk > 2) ObjectMove(0, id + "tp2", 1, bt, t2);
      if(xk > 3) ObjectMove(0, id + "tp3", 1, bt, t3);
   }
   if(evExit && gDrawOn)
   {
      bool   above = (lastDir == 1) == evWin;   // long target / short stop: above the level
      string txt = evWin ? "TP" + IntegerToString(xk) + " " + SgnR(evRes) : (stp != stp0 && evRes == 0.0 ? "BE " : "STOP ") + SgnR(evRes);
      color  cl = evWin ? InpColTarget : (evRes >= 0.0 ? clrSilver : InpColStop);
      MarkText(TrId(gDrawT) + "rx", bt, evWin ? tF : stp, txt, cl, above ? ANCHOR_RIGHT_LOWER : ANCHOR_RIGHT_UPPER);
      gDrawOn = false;
   }
}

//--- on-chart table (rebuilt on every new bar so it stays on top of the markings) ----
string CLeg::StateText(bool newsBlk)
{
   string why = trSkip == 1 ? "TOO FAR FROM VWAP" : (trSkip == 2 ? "CHOPPY VWAP SESSION" : (trSkip == 3 ? "1H EMA20 TOO FAST" : (trSkip == 4 ? "TOO CLOSE TO VWAP" :
                (trSkip == 5 ? "BEYOND MAX VWAP DISTANCE" : (trSkip == 6 ? "STOP BEYOND VWAP" : (trSkip == 7 ? "VWAP TOUCHED RECENTLY" : "ENTRY TOO CLOSE TO VWAP"))))));
   string s = st != 0 && trGhost ? "SKIPPED (" + why + ")" : st == 2 ? "LONG ACTIVE" : st == -2 ? "SHORT ACTIVE" : st == 1 ? "BUY LIMIT ARMED" : st == -1 ? "SELL LIMIT ARMED" :
              capStop ? "HARD CAP: STOPPED" : newsBlk ? "NEWS WINDOW" : paused ? "PAUSED" : CrkPause() ? "CROOKS C PAUSE (" + IntegerToString(crkSkipLeft) + "d left)" : monStop ? "MONTHLY LOCK (until the 1st)" : dayBlock ? "STREAK STOP TODAY" :
              !gDayOk ? "DAY SWITCHED OFF" : !gHourOk ? "OUTSIDE HOURS" : !gKzOk ? "OUTSIDE KILL ZONES" : CrkHedgeNow() ? "SCANNING (HEDGE PAIR ON THE NEXT SIGNAL)" : "SCANNING";
   if(TfHold()) s = "CHART ON " + TfName((int)_Period) + ": NO NEW TRADES (EA TRADES " + TfName(gTfTrade) + ")";
   if(!gpTfOk) s = "WRONG CHART: " + TfName(gpTf) + " PRESET, NO TRADES";
   string ex = exState == 2 ? (exHg ? " (hedge pair open)" : exArm < 0 ? " (in trade, own stop and target)" : " (in trade)") : (exState == 1 ? (gVirt ? " (waiting for the level)" : exHg ? " (hedge orders working)" : " (order working)") : "");
   return s + ex;
}
void CLeg::TblAdd(string k, string v, color vc, color bg)
{
   int n = ArraySize(tblKey);
   ArrayResize(tblKey, n + 1); ArrayResize(tblVal, n + 1); ArrayResize(tblCol, n + 1); ArrayResize(tblBg, n + 1);
   tblKey[n] = k; tblVal[n] = v; tblCol[n] = vc; tblBg[n] = bg;
}
void CLeg::TblCell(string nm, int x, int y, int w, int hgt, color bg, string txt, color fg, int fs)
{
   string rb = nm + "b", lb = nm + "t";
   ObjectCreate(0, rb, OBJ_RECTANGLE_LABEL, 0, 0, 0);
   ObjectSetInteger(0, rb, OBJPROP_CORNER, CORNER_LEFT_UPPER);
   ObjectSetInteger(0, rb, OBJPROP_XDISTANCE, x);
   ObjectSetInteger(0, rb, OBJPROP_YDISTANCE, y);
   ObjectSetInteger(0, rb, OBJPROP_XSIZE, w);
   ObjectSetInteger(0, rb, OBJPROP_YSIZE, hgt);
   ObjectSetInteger(0, rb, OBJPROP_BGCOLOR, bg);
   ObjectSetInteger(0, rb, OBJPROP_BORDER_TYPE, BORDER_FLAT);
   ObjectSetInteger(0, rb, OBJPROP_COLOR, C'74,78,90');
   ObjectSetInteger(0, rb, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, rb, OBJPROP_HIDDEN, true);
   ObjectCreate(0, lb, OBJ_LABEL, 0, 0, 0);
   ObjectSetInteger(0, lb, OBJPROP_CORNER, CORNER_LEFT_UPPER);
   ObjectSetInteger(0, lb, OBJPROP_ANCHOR, ANCHOR_LEFT);
   ObjectSetInteger(0, lb, OBJPROP_XDISTANCE, x + 6);
   ObjectSetInteger(0, lb, OBJPROP_YDISTANCE, y + hgt / 2);
   ObjectSetString(0, lb, OBJPROP_FONT, "Arial");
   ObjectSetInteger(0, lb, OBJPROP_FONTSIZE, fs);
   ObjectSetInteger(0, lb, OBJPROP_COLOR, fg);
   ObjectSetString(0, lb, OBJPROP_TEXT, txt);
   ObjectSetInteger(0, lb, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, lb, OBJPROP_HIDDEN, true);
}
void CLeg::UpdateTable()
{
   if(!InpShowTable || !gCanDraw) return;
   ObjectsDeleteAll(0, (gPfx + "TB_"));
   ArrayResize(tblKey, 0); ArrayResize(tblVal, 0); ArrayResize(tblCol, 0); ArrayResize(tblBg, 0);
   color  white = clrWhite, posC = C'105,240,174', negC = C'255,128,171', cell = C'30,34,45';
   bool   act = MathAbs(st) == 2 && !trGhost, armed = MathAbs(st) == 1 && !trGhost, has = act || armed;
   int    xk = (int)gpExitAt;
   string tps = has ? DoubleToString(t1, _Digits) + " | " + DoubleToString(t2, _Digits) + " | " + DoubleToString(t3, _Digits) + " | " + DoubleToString(t4, _Digits) : "-";
   bool   isC = InpRec == REC_C || InpRec == REC_CS, isK = InpRec == REC_CRA || InpRec == REC_CRB || InpRec == REC_CRD || CrkCFam();
   bool   kRec = exState != 0 ? crkRec : CrkRecNext();
   string kLim = InpRec == REC_CRF || InpRec == REC_CRI ? ", at most " + DoubleToString(InpCrkFK, 1) + "x base" : InpRec == REC_CRH ? ", at most " + DoubleToString(InpCrkHPct, 1) + "% of equity" :
                 InpRec == REC_CRJ || InpRec == REC_CRK ? ", drawdown " + DoubleToString(MathMax(0.0, crkPk - (totalNet - gNet0)), 2) : "";
   string kWait = InpRec == REC_CRE || InpRec == REC_CRI || InpRec == REC_CRL || InpRec == REC_CRX ? " | " + DoubleToString(InpCrkELot, 2) + " lot, waiting for a win" : " | base, waiting for a win";
   double nrT = totalNet - gNet0;                       // v5.0 Crooks K / L: where the closed profit is (since the restart)
   string kCare = InpCrkKMode == CKM_USD ? DoubleToString(InpCrkKUsd, 2) + (SizeProfit() ? " win" : "") : InpCrkKMode == CKM_PCT ? DoubleToString(InpCrkKPct, 0) + "% of the base" : DoubleToString(InpCrkKLots, 2) + " lot";
   string kZn = InpRec == REC_CRK ? (KZone() ? " | below the start: " + (crkW ? "careful " + kCare + " after a win" : DoubleToString(InpCrkELot, 2) + " lot until a win") : " | above the start (Crooks J)") :
                InpRec == REC_CRL ? (nrT < 0 ? " | below the start" : nrT < crkPk ? " | below the best" : " | at the best, base " + DoubleToString(LBase(ShowBase(), SizeProfit() ? PDiv(ExitR()) : 1.0), 2)) :
                InpRec == REC_CRX ? (crkL <= 0 ? "" : nrT < -0.005 ? " | below the start: back to it" : " | up to " + DoubleToString(MathMin(crkPk, (MathFloor((nrT + 0.005) / MathMax(0.01, InpCrkXStep)) + 1) * MathMax(0.01, InpCrkXStep)), 0) + " above the start") +
                                    (InpCrkXLim == CXL_TRADE ? ", at most " + DoubleToString(InpCrkXLimUsd, 0) + " a trade" : "") : "";
   string kTxt = DoubleToString(crkL, 2) + (InpRec == REC_CRG ? " (at most " + DoubleToString(InpCrkGX * ShowBase(), 0) + ")" : "") +
                 (CrkCFam() && InpCrkPart == CPS_FIXED && crkFx > 0 ? " | part fixed " + DoubleToString(crkFx, 2) : "") +
                 (CrkCFam() ? (kRec ? " | recovery trade" + (CrkNp() > 1 ? ", part " + IntegerToString(CrkNp() - CrkParts() + 1) + " of " + IntegerToString(CrkNp()) : "") +
                  (InpRec == REC_CRL ? ", " + IntegerToString(CrkParts()) + (CrkParts() == 1 ? " part" : " parts") + " to go" : "") + kLim : (crkL > 0 ? kWait : " | base")) + kZn : " | trade " + IntegerToString(crkN + 1) + (kRec ? " recovery" : " base")) + (InpRec == REC_CRB ? " | split " + IntegerToString(InpCSplit) : "")
                 + (exState != 0 && exT1 ? (exT1Half ? " | TP1 booked, rest to TP2" : " | TP1 rule, stop " + DoubleToString(exT1Stop, _Digits)) : "")
                 + (!CrkPrOn() ? "" : CrkPause() ? " | paused, " + IntegerToString(crkSkipLeft) + " days left" : crkWait ? " | waiting for " + IntegerToString(InpCrkPrM) + " wins in a row (" + IntegerToString(crkWW) + ")" :
                    crkNeedL ? " | waiting for a loss, then a win" : crkHg ? " | hedge pair on the next signal" : crkF > 0 ? " | lost recoveries in a row " + IntegerToString(crkF) + "/" + IntegerToString(InpCrkPrN) : "");
   string rec = InpRec == REC_OFF ? "off" : InpRec == REC_PZ ? (pzLoss ? DoubleToString(InpCrkELot, 2) + " lot until a win" : "base") : (isC ? DoubleToString(carried, 2) + " | split " + IntegerToString(InpCSplit) : isK ? kTxt : DoubleToString(recPool, 2) + " | " + IntegerToString(recLosses) + " losses in a row");
   TblAdd(SetupsUse() == SET_GRID ? (gLeg == 0 ? "GRID LEG 1: VWAP RETEST" : gLeg == 1 ? "GRID LEG 2: SNIPER" : "GRID LEG 3: SMC ORDER BLOCK") : "AUCTION RETEST + SNIPER + SMC", "EA v7.1 | " + (SetupsUse() == SET_VWAP ? "VWAP retest only" : SetupsUse() == SET_SN ? "Sniper only" : SetupsUse() == SET_SMC ? "SMC order block only" : SetupsUse() == SET_ONE ? "all three, one trade at a time" : "true grid, magic " + IntegerToString(gMagic)), white, C'61,143,214');
   TblAdd("STATE", gStateTxt + (has && trSrc == 2 ? " (Sniper)" : has && trSrc == 3 ? " (SMC order block)" : has && trSrc == 1 && (gSrcO || gSrcM) ? " (VWAP retest)" : ""), white, act ? (st == 2 ? C'76,175,80' : C'242,54,69') : (armed ? C'255,152,0' : C'93,96,107'));
   TblAdd("ENTRY / STOP", has ? DoubleToString(lim, _Digits) + " / " + DoubleToString(stp, _Digits) + (trHalf ? " (half stop)" : "") : "-", white, cell);
   TblAdd("TP1 | TP2 | TP3 | TP4 (exit TP" + IntegerToString(xk) + ")", tps, posC, cell);
   double lCu = 0;
   TblAdd("RISK | LOTS", exState != 0 ? DoubleToString(exRiskAmt, 2) + " | " + DoubleToString(exLots, 2) : BaseTxt(lCu), white, cell);
   TblAdd(isC ? "LOSSES CARRIED" : isK ? "CROOKS: LOSS TO WIN BACK" : "RECOVERY POOL", rec, (isC ? carried : isK ? crkL : recPool) > 0 ? negC : white, cell);
   if(InpLadder != LAD_OFF) TblAdd("PROFIT LADDER", LadTxt(), LadGuard() ? negC : LadOn() ? posC : white, cell);
   TblAdd("STREAK W | L", IntegerToString(winRow) + " | " + IntegerToString(lossRow) + " | total " + IntegerToString(exW) + "W/" + IntegerToString(exLn) + "L", white, cell);
   TblAdd("DAY P&L | FILLS", DoubleToString(dayPnl, 2) + " | " + IntegerToString(dayFills) + "/" + IntegerToString(gpMaxFills) + (InpMLockOn || InpPLockOn ? " | month " + DoubleToString(monPnl, 2) + (monLocked ? " (locked " + DoubleToString(InpPLockPct / 100.0 * monPeak, 2) + ")" : "") : ""), dayPnl >= 0 ? posC : negC, cell);
   TblAdd("SIGNALS | TAKEN | SKIPPED", IntegerToString(sigN) + " | " + IntegerToString(takenN) + " | " + IntegerToString(skipN) + (missN > 0 ? " | missed " + IntegerToString(missN) : "") + (skipWhy != "" ? " (last: " + skipWhy + ")" : ""), skipN + missN > 0 ? negC : white, cell);
   TblAdd("SIGNAL TRADES | WIN % | R", AccTxt() + " | last " + lastRes, totR >= 0 ? posC : negC, cell);
   TblAdd("TP HIT", TpTxt(), posC, cell);
   if(gpMv1On || gpMv2On || gpMv3On || InpBeOn || InpSvOn) TblAdd("BREAKEVEN", BeTxt(), white, cell);
   if(gpNoChase || gpChopOn || gpEmaOn || gpMinVwOn || gpMaxVwOn || gpStopVwOn || gpTouchVwOn || gpEntVwOn) TblAdd("SKIPPED BY FILTERS", FltTxt(), ghR <= 0 ? posC : negC, cell);
   TblAdd("SETTINGS", BestTxt(), InpBestOn ? posC : white, cell);
   TblAdd("DATA RANGE", gFirstT > 0 ? DateTxt(UserTime(gFirstT), true) + " -> " + DateTxt(UserTime(gLastDone), false) + " | " + IntegerToString(bi + 1) + " bars" : "-", white, cell);
   TblAdd("RESTART MEMORY", gPersist ? (gRestored ? "on | continued from " + DateTxt(UserTime(gSvT), true) : "on") : InpRemember ? "off in the Strategy Tester" : "off", white, cell);
   TblAdd("LAST CLOSE", gLastClose, gLastCloseOut ? negC : white, cell);
   TblAdd("BROKER CLOCK", MQLInfoInteger(MQL_TESTER) != 0 ? GmtTxt(SrvGMT(TimeCurrent())) + " (Strategy Tester)" : TzTxt(), StringFind(TzTxt(), "CHECK") >= 0 ? negC : white, cell);
   // column widths from the longest text in each column
   int  fs = (int)MathMax(6, InpTableFont), n = ArraySize(tblKey), kw = 0, vw = 0, th = 0;
   uint tw = 0, tht = 0;
   TextSetFont("Arial", -fs * 10);
   for(int i = 0; i < n; i++)
   {
      TextGetSize(tblKey[i], tw, tht); kw = (int)MathMax(kw, (int)tw); th = (int)MathMax(th, (int)tht);
      TextGetSize(tblVal[i], tw, tht); vw = (int)MathMax(vw, (int)tw); th = (int)MathMax(th, (int)tht);
   }
   int  rowH = th + 6, c0 = kw + 12, c1 = vw + 12;
   int  cw = (int)ChartGetInteger(0, CHART_WIDTH_IN_PIXELS), chh = (int)ChartGetInteger(0, CHART_HEIGHT_IN_PIXELS);
   gTblW = cw; gTblH = chh;
   bool right = InpTablePos == TBL_TOP_RIGHT || InpTablePos == TBL_BOTTOM_RIGHT, bottom = InpTablePos == TBL_BOTTOM_RIGHT || InpTablePos == TBL_BOTTOM_LEFT;
   if(gLeg == 1) right = !right;                        // v6.1 true grid: the Sniper leg's table on the other side
   if(gLeg == 2) bottom = !bottom;                      // v7.0: the SMC leg's table on the first leg's side, at the other end
   int  x0 = right ? (int)MathMax(0, cw - c0 - c1 - 8) : 8, y0 = bottom ? (int)MathMax(0, chh - n * rowH - 8) : 22;
   for(int i = 0; i < n; i++)
   {
      int y = y0 + i * rowH;
      TblCell((gPfx + "TB_k") + IntegerToString(i), x0, y, c0, rowH, i == 0 ? C'41,163,224' : C'42,46,57', tblKey[i], i == 0 ? white : C'209,212,220', fs);
      TblCell((gPfx + "TB_v") + IntegerToString(i), x0 + c0, y, c1, rowH, tblBg[i], tblVal[i], tblCol[i], fs);
   }
   ChartRedraw(0);
}

//--- place the engine's setup at the broker (sizing, filters, pending or market order) ----
void CLeg::TakeSetup(bool isL, bool newsBlk, bool flatNow)
{
   sigN++;
   if(!TfHold()) gTakenT = BarTimeOf(armBar);         // decided on now (taken, skipped or rejected): a restart does not take it again (not on another timeframe)
   ulong pTk; double pVol, pOpen;
   bool posNow = HasPosition(pTk, pVol, pOpen);
   bool crkPs = CrkPause();
   bool tfHold = TfHold();                           // v4.4: the chart shows another timeframe than the one the EA trades
   bool canTake = !(exState != 0 || posNow || newsBlk || flatNow || capStop || paused || dayBlock || crkPs || monStop || tfHold);   // the hard cap acts only on a signal that can be taken
   double minR = (InpRec == REC_PZ || InpRec == REC_CRE || InpRec == REC_CRI || InpRec == REC_CRK || InpRec == REC_CRL || InpRec == REC_CRX || InpRec == REC_KELLY || InpRec == REC_C2 || InpRec == REC_C4 || LadOn()) ? MinLotRisk(trRisk) : 0;   // v4.5 Crooks E / I, v4.6 ladder guard, v5.0 K / L: the 0.01 lot on this setup
   if(canTake && InpRec == REC_COOL && mmCoolLeft > 0) { mmCoolLeft--; skipN++; skipWhy = "cooling-off"; return; }   // v5.4: a signal skipped by the cooling-off
   double kR = InpRec == REC_CRK && InpCrkKMode == CKM_LOTS ? LotRisk(InpCrkKLots, trRisk) : 0;   // v5.0 Crooks K: the careful lots on this setup
   double rAmt = NextRisk(ExitR(), canTake, minR, kR);
   bool   hg = CrkHedgeNow();                        // Crooks C hedge rule: a buy and a sell (after NextRisk: a hard-cap restart cancels it)
   double hgS = hg ? HgDist(InpCrkHgSl) : 0, hgT = hg ? HgDist(InpCrkHgTp) : 0;
   if(hg && InpCapOn && hgT > hgS) rAmt = MathMin(rAmt, InpHardCap / 2.0);   // both trades can lose: the pair stays inside the hard cap
   double t1d = CrkT1Dist();                         // after a cap restart this is 0: trade 1 of a new cycle
   double sd = hg ? hgS : t1d > 0 ? t1d : trRisk;    // stop distance used for the size
   double ld = hg ? hgS : t1d > 0 ? CrkT1Stop0Dist(t1d) : trRisk;   // the real stop-out distance (a wider TP1-rule stop)
   double v = (capStop || crkPs) ? 0 : LotsFor(rAmt, sd, lim, isL, ld);
   if(hg && v > 0)                                   // hedge pair: the free margin must carry both trades
   {
      double vst = InpLotStep > 0 ? InpLotStep : SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), vmn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mg;
      if(vst <= 0) vst = vmn > 0 ? vmn : 0.01;
      while(v >= vmn && OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, 2 * v, lim, mg) && mg > AccountInfoDouble(ACCOUNT_MARGIN_FREE)) v = NormalizeDouble(v - vst, 8);
      if(v < vmn) v = 0;
   }
   skipWhy = (exState != 0 || posNow) ? "still in a trade" : tfHold ? "chart on " + TfName((int)_Period) + ", the EA trades " + TfName(gTfTrade) : (newsBlk || flatNow) ? "news / force-close" : capStop ? "hard cap stop" : paused ? "paused" : dayBlock ? "streak stop" : crkPs ? "Crooks C pause" : monStop ? "monthly lock" : v <= 0 ? "size 0" : "";
   if(skipWhy != "") { skipN++; return; }
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = TickSize();
   double sprNow = CostSpr();
   exCostPx = InpEarnBack && tv > 0 && !hg ? InpCommLot / (tv / ts) + sprNow : 0;   // no earn-back on the hedge pair: its levels are the inputs
   exL = isL; exLots = v; exPnl = 0; exRiskAmt = v * ((ld + sprNow) / ts * tv + InpCommLot); exBase = gBase; exBaseWin = gBaseWin; exRisk0 = gRisk;
   exT1 = t1d > 0; exT1Half = false; exT1Be = false; exT1MvPend = false; exT1Stop = exT1 ? T1Stop0Px(isL, t1d) : 0; exT1Tight = exT1 ? T1StopPx(isL, t1d) : 0; exT1Entry = lim;
   exT1Tp1 = t1; exT1Tp2 = t2; exKeepSl = 0; exHg = false; exHgS = hgS; exHgT = hgT; gLastOutProfit = 0;
   exTpL[0] = t1; exTpL[1] = t2; exTpL[2] = t3; exLim = lim;   // the trade's own levels (partials, restart)
   for(int q = 0; q < 3; q++) pDone[q] = false;
   CancelPending();
   gVirt = false;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double ep = EntryPx(isL), sl = 0, tp = 0;           // v4.4: the stop loss and the take profit go with the order (OrderExits)
   double minD = MinDist();
   bool ok, past = false, stale = false;
   if(hg) ok = PlaceHedge(isL, v);
   else if((trSrc == 1 && gpEntryMode == ENTRY_MARKET) || trMkt)        // v6.1: a Sniper setup at its signal close enters at market (the entry mode is the VWAP retest's)
   {
      // v6.3: after a restart the signal's bar closed earlier: enter only if the price is still at the signal's entry (or better)
      stale = gRearmNow && (isL ? ask > ep + MathMax(0.0, InpRearmTol) : bid < ep - MathMax(0.0, InpRearmTol));
      past = !stale && !OrderExits(isL, ep, true, sl, tp);
      ok = !stale && !past && (isL ? trade.Buy(v, _Symbol, 0, sl, tp, "ARM") : trade.Sell(v, _Symbol, 0, sl, tp, "ARM"));
   }
   else if(isL)
   {
      if(ask - ep >= MathMax(minD, ts)) { OrderExits(isL, ep, false, sl, tp); ok = trade.BuyLimit(v, ep, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "ARM"); }
      else if(ask <= ep)                { past = !OrderExits(isL, ep, true, sl, tp); ok = !past && trade.Buy(v, _Symbol, 0, sl, tp, "ARM"); }   // at / through the level: the engine fills on this bar
      else { ok = true; gVirt = true; }                                                  // inside the stops distance: wait for the level (VirtualEntry)
   }
   else
   {
      if(ep - bid >= MathMax(minD, ts)) { OrderExits(isL, ep, false, sl, tp); ok = trade.SellLimit(v, ep, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "ARM"); }
      else if(bid >= ep)                { past = !OrderExits(isL, ep, true, sl, tp); ok = !past && trade.Sell(v, _Symbol, 0, sl, tp, "ARM"); }
      else { ok = true; gVirt = true; }
   }
   if(ok)
   {
      exState = 1; exArm = armBar; exArmT = gTakenT; exSynced = false; takenN++; crkRec = CrkRecNext(); exHg = hg;
      gMissFill = false; gMissExit = false; gMissWin = false; gMissMove = false; gT1Seen = false; gExitSeen = false; gGoneWait = false;   // no events of an earlier trade
   }
   else if(stale) { skipN++; skipWhy = "restart: price moved from the signal"; Print("ARM entry skipped after a restart: the price (", DoubleToString(isL ? ask : bid, _Digits), ") moved away from the signal's entry (", DoubleToString(ep, _Digits), ")."); }
   else if(past) { skipN++; skipWhy = "price already past the target"; }
   else { skipN++; skipWhy = "order rejected"; Print("ARM order failed: ", trade.ResultRetcodeDescription()); }
}

//--- an entry that could not be a pending order (inside the stops distance): enter at market when the level is reached
void CLeg::VirtualEntry()
{
   if(!gVirt) return;
   if(exState != 1) { gVirt = false; return; }
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(exHg)                                             // hedge pair: both trades at market when the level is reached
   {
      if(exL ? (ask <= EntryPx(true) || bid <= EntryPx(false)) : (bid >= EntryPx(false) || ask >= EntryPx(true))) { gVirt = false; HgMarket(exLots); }
      return;
   }
   double ep = EntryPx(exL), sl = 0, tp = 0;
   if(exL ? ask <= ep : bid >= ep)
   {
      gVirt = false;
      if(!OrderExits(exL, ep, true, sl, tp)) { Print("ARM entry skipped: the price is already past the target."); return; }   // v4.4: the take profit goes with the order
      if(!(exL ? trade.Buy(exLots, _Symbol, 0, sl, tp, "ARM") : trade.Sell(exLots, _Symbol, 0, sl, tp, "ARM")))
         Print("ARM entry failed: ", trade.ResultRetcodeDescription());
   }
}

//--- close the EA's trade for a rule; if MT5 refuses (off quotes, trading disabled, market closed) it is tried again at every bar close
void CLeg::CloseRule(string why)
{
   CloseAll(why);
   ulong k; double kv, ko;
   if(HasPosition(k, kv, ko)) { gExitRetry = true; gExitWhy = why; } else gExitRetry = false;
}

//--- an executed trade has closed: streaks, pauses and loss recovery
void CLeg::BookClosed()
{
   bool win = exPnl > 0;
   monPnl += exPnl;                                     // monthly locks: the whole trade counts in the month it closes
   dayPnl += exPnl;
   if(win) exW++; else exLn++;
   lossRow = win ? 0 : lossRow + 1; winRow = win ? winRow + 1 : 0;
   if(InpLStopOn && lossRow >= InpLStopN) dayBlock = true;
   if(InpWStopOn && winRow >= InpWStopN) dayBlock = true;
   if(InpPauseOn && lossRow >= InpPauseN) { dayBlock = true; pauseLeft = (int)MathMax(1, MathMin(3, InpPauseDays)); lossRow = 0; }
   if(win)
   {
      recPool = MathMax(0.0, recPool - exPnl); recLosses = recPool > 0 ? recLosses : 0;
      dUnits = (int)MathMax(1, dUnits - 1); rdUnits++;
      parWins = parWins + 1 >= InpParN ? 0 : parWins + 1;
      int n = ArraySize(labSeq);
      if(n <= 2) LabReset();
      else { double tmp[]; ArrayResize(tmp, n - 2); for(int q = 0; q < n - 2; q++) tmp[q] = labSeq[q + 1]; ArrayResize(labSeq, n - 2); for(int q = 0; q < n - 2; q++) labSeq[q] = tmp[q]; }
   }
   else
   {
      recPool += -exPnl; recLosses++; dUnits++; rdUnits = (int)MathMax(1, rdUnits - 1); parWins = 0;
      double used = LabUnits(); int n = ArraySize(labSeq); ArrayResize(labSeq, n + 1); labSeq[n] = used;
   }
   oscP += exPnl;
   if(oscP >= (SizeProfit() ? (exBaseWin > 0 ? exBaseWin : BookBase() * ExitR()) : BookBase())) { oscU = 1; oscP = 0; } else if(win) oscU++;   // v5.0: with Profit the goal is one base win (v5.1: the trade's own)
   // Crooks: losses add to the loss to win back, wins reduce it; a new cycle when it is all back, less than a cent left (A, D: also when a recovery trade wins; C keeps a leftover)
   bool lastPart = CrkParts() == 1;                     // this recovery trade went for the last part of the loss (Crooks C over N wins)
   crkL = MathMax(0.0, crkL - exPnl);
   crkPk = MathMax(crkPk, totalNet - gNet0);            // v4.5 Crooks J, v4.6 ladder: the highest closed profit (whatever the rule, so a switch knows it; v4.8: since the monthly restart)
   bool xNew = false;                                  // v5.2 Crooks X: the loss is the gap to the level; a win into another step: N parts again
   if(InpRec == REC_CRX) { double nrA = totalNet - gNet0; crkL = XTarget(nrA); xNew = win && XIdx(nrA - exPnl) != XIdx(nrA); }
   double gCush = 0;
   if(InpRec == REC_CRG && InpCrkGX > 0) crkL = MathMin(crkL, InpCrkGX * LadBase(BookBase(), gCush));   // v4.5 Crooks G: never more than X x base (v4.6: the ladder's base)
   if(exHg)                                             // the hedge pair closed (exPnl = both trades): forget the loss, or Crooks C goes on from the trade that closed last
   {
      crkF = 0; crkHg = false;
      if(InpCrkHgForget || crkL < 0.01) CrkCycle(); else { crkN++; crkP = InpRec == REC_CRL ? LParts() : CrkNp(); crkFx = 0; }
   }
   else if(crkL < 0.01 || ((InpRec == REC_CRA || InpRec == REC_CRD) && win && crkRec)) CrkCycle();
   else
   {
      crkN++; crkP = !win ? (InpRec == REC_CRL ? LParts() : CrkNp()) : crkRec ? MathMax(1, CrkParts() - 1) : CrkParts();   // Crooks C over N wins: a loss starts the parts again (v5.0 L: from the drawdown)
      if(xNew) crkP = CrkNp();                          // v5.2 Crooks X: a new step is won back in N trades
      if(InpCrkPart == CPS_FIXED && CrkCFam())          // v5.3: the recovery part fixed at the first win
      {
         if(!win) crkFx = 0;
         else
         {
            if(xNew) crkFx = 0;
            if(crkRec && lastPart && !xNew)              // the last part won: a leftover below the base amount is forgotten, else one more trade for it
            {
               double bAmt = SizeProfit() ? (exBaseWin > 0 ? exBaseWin : BookBase() * ExitR()) : BookBase();
               if(crkL < bAmt) CrkCycle(); else { crkFx = crkL; crkP = 1; }
            }
            else if(crkFx <= 0) crkFx = crkL / CrkParts();
         }
      }
      if(CrkPrOn())                                     // Crooks C rule after N losing recovery trades in a row
      {
         if(crkWait) { crkWW = win ? crkWW + 1 : 0; if(crkWW >= MathMax(1, InpCrkPrM)) { crkWait = false; crkWW = 0; crkNeedL = true; } }   // M wins in a row end the wait
         else if(crkNeedL && !win) crkNeedL = false;   // ... then a loss: the trade after the next win is the recovery trade
         if(crkRec && win) { crkF = 0; if(InpCrkPr == CPR_PCT && lastPart) CrkCycle(); }   // % rule: the % went for is back, the rest is forgotten
         else if(crkRec && ++crkF >= MathMax(1, InpCrkPrN))
         {
            crkF = 0;
            if(InpCrkPr == CPR_FORGET || InpCrkPr == CPR_PCT) CrkCycle();
            else if(InpCrkPr == CPR_WAIT) { crkWait = true; crkWW = 0; crkNeedL = false; }
            else if(InpCrkPr == CPR_SKIP) { crkSkip = true; crkSkipLeft = MathMax(1, InpCrkPrD); if(InpCrkPrForget) CrkCycle(); }
            else if(InpCrkPr == CPR_HEDGE) { if(gHedgeOk) crkHg = true; else CrkCycle(); }   // hedge rule: the next signal opens the pair (netting account: forget the loss)
         }
      }
   }
   crkW = exHg ? gLastOutProfit > 0 : win;             // hedge pair: the trade that closed last decides (a win -> the next trade is a recovery trade)
   pzLoss = !win;                                     // v6.2: a loss -> the small lot until a win
   if(exRisk0 > 0) MmPushR(exPnl / exRisk0);           // v5.4: the trade's R, the closed profit after it, 1-3-2-6, Cooling-off
   MmPushEq(totalNet - gNet0); s1326 = win ? (s1326 + 1) % 4 : 0;
   if(win) mmLossRow = 0; else if(++mmLossRow >= MathMax(1, InpMmCoolL)) { mmCoolLeft = MathMax(0, InpMmCoolN); mmLossRow = 0; }
   crkRec = false; exT1 = false; exT1Half = false; exT1Be = false; exKeepSl = 0;
   exState = 0; exPnl = 0; exArm = -1; exSynced = false; gVirt = false; exHg = false;
   exArmT = 0; exLim = 0; for(int q = 0; q < 3; q++) exTpL[q] = 0; gExitRetry = false;
   gT1Seen = false; gExitSeen = false; gGoneWait = false; gMissFill = false; gMissExit = false; gMissWin = false; gMissMove = false;
   CancelPending();
}

//--- every new day since the last booking (more than one after a disconnect or a restart): the day's P&L and streak stop start again, each
//    new day ends one pause day
void CLeg::DayStart(int nd)
{
   if(nd <= 0) return;
   dayPnl = 0; dayBlock = false;
   for(int q = 0; q < nd; q++) { paused = pauseLeft > 0; if(pauseLeft > 0) pauseLeft--; }
}

//=== EXECUTION: runs once per new bar, after the engine processed the bar that just closed ===
void CLeg::OnNewBar()
{
   EngStep(1);
   if(gMissFill) gOurFill = true;                       // the engine's events for the EA's setup on bars caught up after a disconnect
   if(gMissMove) gOurMove = true;
   if(gMissExit && !gOurExit) { gOurExit = true; gOurWin = gMissWin; }
   gMissFill = false; gMissExit = false; gMissWin = false; gMissMove = false;
   CrkDayTick(iTime(_Symbol, _Period, 1));              // Crooks C skip rule: a new day in your time zone counts before this bar's booking
   datetime bt = iTime(_Symbol, _Period, 1);
   datetime ut = UserTime(bt), utPrev = UserTime(gPrevT > 0 ? gPrevT : iTime(_Symbol, _Period, 2));
   MonthTick(ut);                                     // a new month (your time zone): its closed deals count from this bar on

   DayStart(gDayPendN + (gNewDay ? 1 : 0)); gDayPendN = 0;   // each new day since the last bar (several after a disconnect or a restart)
   if(gNewDay) { TzPick(false); ExtraRefresh(); }        // the broker's clock and the EA's own global variables, once a day

   // 1. what the broker did since the last bar
   bool closedNew; double newPnl = NewDealsPnl(closedNew);
   exPnl += newPnl; totalNet += newPnl;
   if(newPnl != 0 || closedNew) carried = MathMax(0.0, carried - newPnl);
   ulong pTk; double pVol, pOpen; bool pos = HasPosition(pTk, pVol, pOpen);
   if(exState == 1 && pos) exState = 2;
   if(exState == 0 && pos && !exHg)                    // the order filled while it was being cancelled: a trade of this EA, kept on its own levels
   {
      exState = 2; exArm = -1; exSynced = false;
      Print("Position #", pTk, " of this EA filled while its order was being cancelled: kept, it runs to its own stop loss and take profit.");
   }
   bool gone = exState == 2 && !pos;
   if(gone && !closedNew && !gExitSeen && !gGoneWait) { gGoneWait = true; gone = false; }   // no closing deal in the history yet: booked at the next bar, with it
   bool exClosed = (exState == 1 && !pos && closedNew) || gone;

   // 2. an executed trade has closed
   if(exClosed) BookClosed();
   if(gExitRetry)                                       // a close that failed before: again
   {
      if(exState != 2 || !pos) gExitRetry = false;
      else { CloseRule((gExitWhy != "" ? gExitWhy : "a close that failed before a restart") + " (again)"); pos = HasPosition(pTk, pVol, pOpen); }
   }

   // 3. follow the engine for the EA's own setup only (its arm bar exArm). The engine's fill confirms the trade (its levels are re-sent), a stop
   //    move moves the broker's stop, and the engine's stop (or its final target without earn-back) on the bar chart closes it. v4.4: a trade
   //    the engine is not in (filled before the engine on a narrower spread, its setup ended, new inputs, another timeframe) is never closed
   //    early: it runs to its own stop loss and take profit, which went to the broker with the order
   bool exMine = exArm >= 0 && armBar == exArm;
   if(exState == 1 && !(MathAbs(st) == 1 && exMine))   // the engine no longer holds the EA's armed setup: expired, replaced or filled
   {
      CancelPending();
      if(exMine && lastFill > exArm) missN++;          // engine filled, broker did not
      exState = 0; exArm = -1; gVirt = false; exHg = false;
   }
   if(exState == 2 && exArm >= 0 && !exHg)
   {
      if(gOurFill || (exMine && MathAbs(st) == 2)) exSynced = true;   // the engine filled the EA's setup (this bar, a caught-up bar, or before)
      if(!exSynced && !(exMine && MathAbs(st) == 1))   // filled at the broker first, and the engine's setup ended without its fill
      {
         Print("Trade #", pTk, " filled before the engine's fill (bid chart) and its setup ended: kept, it runs to its own stop loss and take profit.");
         exArm = -1;
      }
   }
   // Crooks TP1 rule: TP1 was reached but no tick booked the TP1 part (missed tick, failed close, disconnect): book it now, before the
   // stop / target update below (exit TP1: the engine won on the bar that just closed; any exit: that bar, after the fill bar, reached
   // TP1; or a bar caught up after a disconnect did)
   bool t1Bar = exT1 && exSynced && lastFill >= 0 && lastFill < bi && (exL ? Hi(1) >= exT1Tp1 + exCostPx : Lo(1) <= exT1Tp1 - exCostPx);
   bool t1Due = (gOurExit && gOurWin) || t1Bar || gT1Seen;
   gT1Seen = false;                                                  // a failed close below sets it again: retried at the next bar close
   if(t1Due && exState == 2 && exT1 && !exT1Half && pos) { T1Half(pTk, pVol); pos = HasPosition(pTk, pVol, pOpen); }
   if(exState == 2 && exMine && MathAbs(st) == 2 && !exHg && (gOurFill || gOurMove)) SetExits(true);   // the engine's levels are this trade's only while it is in it
   if(gOurExit && exState == 2 && !exHg)
   {
      // the engine's trade ended: its stop, or its final target without earn-back, closes the trade (earn-back and the Crooks TP1 rule only outlive a win)
      if((!InpEarnBack || !gOurWin) && !(exT1 && (gOurWin || exT1Half)))
         CloseRule(gOurWin ? "the engine's final target was reached (bar close, bid chart)" : "the engine's stop was hit (bar close, bid chart)");
      exArm = -1;                                       // the engine is done with this trade: a runner goes on to its own levels
   }
   // Crooks TP1 rule: stop choices that move the stop at a bar close, before the TP1 half is booked
   if(exState == 2 && exT1 && !exT1Half && (InpCrkT1Stop == T1S_FILL || InpCrkT1Stop == T1S_PT || InpCrkT1Stop == T1S_PBE)) T1StopMove();
   // v4.4: no "engine wins" close any more (v4.3 closed a trade the engine was not in at the next bar, at whatever price it was)

   // 4. force-close time / weekend start / news
   bool nStart; bool newsBlk = NewsBlock(ut, nStart, utPrev);
   int  fcM = InpFcH * 60 + InpFcM, curM = MinOfDay(ut), prvM = MinOfDay(utPrev);
   bool fcNow = InpFcOn && (curM >= prvM ? (prvM < fcM && curM >= fcM) : (fcM > prvM || fcM <= curM));
   bool wkndStart = InpWeekendOn && DowOf(ut) == 6 && DowOf(utPrev) != 6;
   bool flatNow = fcNow || wkndStart || nStart;
   if(flatNow && pos) CloseRule(fcNow ? "the daily force-close time" : wkndStart ? "the weekend starts (Saturday)" : "a news window starts");
   if(exHg && exState == 2 && (flatNow || newsBlk)) CancelPending();   // hedge pair: a trade still waiting is not opened after force-close, weekend or news
   if(exState == 1 && (flatNow || newsBlk)) { CancelPending(); exState = 0; exArm = -1; gVirt = false; exHg = false; }

   // monthly restart (once no trade of the old month is left) and the monthly locks, after every booking of this bar
   if(monRestPend && exState == 0 && !HasPosition(pTk, pVol, pOpen)) { monRestPend = false; MonthRestart(); }
   MonthCheck();

   // 5. take the engine's new setup
   if(evArm) TakeSetup(evArmL, newsBlk, flatNow);

   // on-chart table
   gStateTxt = StateText(newsBlk);
   UpdateTable();
}

//--- partial closes, intrabar (execution only) ---------------------------------
void CLeg::ManagePartials()
{
   if(exState != 2 || exHg) return;
   int exitK = (int)gpExitAt;
   ulong tk; double vol, op;
   if(!HasPosition(tk, vol, op)) return;
   double px = SymbolInfoDouble(_Symbol, SYMBOL_BID);   // the engine's levels are bid-chart levels for both directions
   double tp[3]; double pp[3];
   bool eng = exArm >= 0 && armBar == exArm && MathAbs(st) == 2;   // the engine's levels are this trade's while it is in it
   tp[0] = exTpL[0] > 0 ? exTpL[0] : eng ? t1 : 0; tp[1] = exTpL[1] > 0 ? exTpL[1] : eng ? t2 : 0; tp[2] = exTpL[2] > 0 ? exTpL[2] : eng ? t3 : 0;   // the trade's own levels (v4.4)
   pp[0] = gpP1; pp[1] = gpP2; pp[2] = gpP3;
   double step = InpLotStep > 0 ? InpLotStep : SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(exT1)
   {
      // Crooks TP1 rule: the TP1 part closes at TP1 and banks the whole recovery amount, then the rest's stop moves to the entry (it runs to TP2)
      if(exT1Half) { if(!exT1Be) SetExits(true); return; }          // retry the move to the entry until the broker accepts it
      if(exT1MvPend) SetExits(true);                                 // retry a stop move before TP1 until the broker accepts it
      if(exL ? px >= exT1Tp1 + exCostPx : px <= exT1Tp1 - exCostPx) T1Half(tk, vol);
      return;
   }
   for(int k = 0; k < 3; k++)
   {
      if(k + 1 >= exitK || pp[k] <= 0 || pDone[k] || tp[k] <= 0) continue;
      if(exL ? px >= tp[k] + exCostPx : px <= tp[k] - exCostPx)
      {
         double cv = MathFloor(exLots * pp[k] / 100.0 / step + 1e-9) * step;
         if(cv >= vmin && vol - cv >= vmin - 1e-9)
         {
            gCloseWhy = "partial close at TP" + IntegerToString(k + 1); if(PositionSelectByTicket(tk)) NoteClose(PositionGetInteger(POSITION_IDENTIFIER));
            trade.PositionClosePartial(tk, NormalizeDouble(cv, 8));
         }
         pDone[k] = true;
      }
   }
}

//=== RESTART MEMORY (v4.3) =================================================================================================
// The loss recovery (every rule's state), streaks and pauses, the Crooks C rule state, the hard-cap stop, total profit, the month-change flag
// and the open trade's bookkeeping live in the EA's memory. MT5 keeps that memory when inputs or the timeframe change, but not when MT5 or
// the EA restarts. They are written to MT5 global variables (Tools -> Global Variables, F3; names ARS|symbol|magic|...) whenever they
// change, flushed to disk, and read back when the EA starts fresh; the bars and broker deals since then are caught up like after a disconnect.
int CLeg::SvVer() { return 1; }                            // layout version of the saved values
string CLeg::SvBaseName()                                     // ARS|symbol|magic| (a short hash when that is too long: names have at most 63 characters)
{
   string b = "ARS|" + _Symbol + "|" + IntegerToString(gMagic) + "|";
   if(StringLen(b) <= 57) return b;
   string k = _Symbol + "|" + IntegerToString(gMagic);
   uint h = (uint)2166136261;                           // FNV-1a
   for(int q = 0; q < StringLen(k); q++) { h ^= (uint)StringGetCharacter(k, q); h *= (uint)16777619; }
   return "ARS|" + StringFormat("%08X", h) + "|";
}
void CLeg::IoD(string n, double &x)
{
   if(gIoSave)
   {
      if(gIoC >= ArraySize(gIoN)) { ArrayResize(gIoN, gIoC + 32); ArrayResize(gIoV, gIoC + 32); }
      gIoN[gIoC] = n; gIoV[gIoC] = x; gIoC++;
   }
   else if(GlobalVariableCheck(gSvBase + n)) x = GlobalVariableGet(gSvBase + n);
}
void CLeg::IoI(string n, int &x)      { double d = x; IoD(n, d); x = (int)MathRound(d); }
void CLeg::IoB(string n, bool &x)     { double d = x ? 1.0 : 0.0; IoD(n, d); x = d != 0.0; }
void CLeg::MmIo()                                             // v5.4: the money rules' state (saved: the counts first, then the values)
{
   IoI("zrn", mmRn); mmRn = mmRn < 0 ? 0 : mmRn > MM_MAX ? MM_MAX : mmRn;
   for(int q = 0; q < mmRn; q++) IoD("zr" + IntegerToString(q), mmR[q]);
   IoI("zen", mmEn); mmEn = mmEn < 0 ? 0 : mmEn > MM_MAX ? MM_MAX : mmEn;
   for(int q = 0; q < mmEn; q++) IoD("ze" + IntegerToString(q), mmEq[q]);
   IoI("z6", s1326); IoI("zlr", mmLossRow); IoI("zcl", mmCoolLeft); IoD("zx0", exRisk0);
}
void CLeg::IoT(string n, datetime &x) { double d = (double)x; IoD(n, d); x = (datetime)(long)MathRound(d); }
void CLeg::IoU(string n, ulong &x)    { double hi = (double)(x >> 32), lo = (double)(x & 0xFFFFFFFF); IoD(n + "h", hi); IoD(n + "l", lo); x = ((ulong)MathRound(hi) << 32) | (ulong)MathRound(lo); }
//--- the saved state: one list for writing and reading, so both always match
void CLeg::StateIO(bool save)
{
   gIoSave = save; gIoC = 0;
   int ver = SvVer(); IoI("ver", ver);
   datetime lb = gLastDone, sv = TimeCurrent();           // the last processed bar, and when it was saved (both not a reason to write)
   IoT("lb", lb); IoT("sv", sv);
   double acc = (double)AccountInfoInteger(ACCOUNT_LOGIN); IoD("acc", acc);   // the account it belongs to (checked when loading)
   if(!save) { gSvLast = lb; gSvT = sv; }
   // loss recovery (every rule's state, whichever rule is chosen), total profit (Step-up rule), the hard-cap stop
   IoD("rp", recPool); IoI("rl", recLosses); IoI("du", dUnits); IoD("ca", carried); IoI("pw", parWins); IoI("rd", rdUnits);
   IoI("ou", oscU); IoD("op", oscP); IoD("tn", totalNet); IoD("pk", crkPk); IoD("rn", gNet0); IoI("ew", exW); IoI("el", exLn); IoB("cs", capStop);
   IoD("kl", crkL); IoD("kq", crkFx); MmIo(); IoI("kn", crkN); IoB("kw", crkW); IoB("zp", pzLoss); IoI("kp", crkP); IoI("kf", crkF); IoB("ka", crkWait); IoI("kb", crkWW);
   IoB("kc", crkNeedL); IoB("ks", crkSkip); IoI("kt", crkSkipLeft); IoI("ku", crkUDay); IoB("kh", crkHg); IoI("kx", gCrkPrPrev);
   // streaks and pauses; the month of the last bar (a new month while the EA was off) and a restart still waiting for a trade to close
   IoD("dp", dayPnl); IoI("lr", lossRow); IoI("wr", winRow); IoB("db", dayBlock); IoI("pl", pauseLeft); IoB("pa", paused);
   IoI("mk", gMonKey); IoB("mr", monRestPend); IoD("mp", monPnl); IoD("mq", monPeak); IoB("ms", monStop); IoB("ml", monLocked);
   // the trade the EA is in, or its working order: its type and what it booked so far; the broker deals already counted
   IoI("xs", exState); IoB("xl", exL); IoD("xv", exLots); IoD("xr", exRiskAmt); IoD("xb", exBase); IoD("xw", exBaseWin); IoD("xc", exCostPx); IoD("xp", exPnl); IoD("xk", exKeepSl);
   IoB("kr", crkRec); IoB("xy", exSynced);
   double xe = exLim, x1 = exTpL[0], x2 = exTpL[1], x3 = exTpL[2];   // v4.4: the trade's setup (arm bar time, entry) and its own TP1-TP3
   IoT("xa", exArmT); IoD("xe", xe); IoD("x1", x1); IoD("x2", x2); IoD("x3", x3); IoT("xt", gTakenT); IoB("xq", gExitRetry);
   ulong cw = (ulong)gCloseId; IoU("xw", cw); gCloseId = (long)cw;   // the last position this EA closed (its report after a restart)
   exLim = xe; exTpL[0] = x1; exTpL[1] = x2; exTpL[2] = x3;
   bool p0 = pDone[0], p1 = pDone[1], p2 = pDone[2];
   IoB("p0", p0); IoB("p1", p1); IoB("p2", p2);
   pDone[0] = p0; pDone[1] = p1; pDone[2] = p2;
   IoB("t1", exT1); IoB("th", exT1Half); IoB("tb", exT1Be); IoB("tm", exT1MvPend); IoD("ts", exT1Stop); IoD("tp", exT1Tp1); IoD("tq", exT1Tp2);
   IoD("tt", exT1Tight); IoD("te", exT1Entry); IoB("hg", exHg); IoD("hs", exHgS); IoD("ht", exHgT);
   IoU("ld", lastDeal);
   // the Labouchere list, last (its length changes)
   int ln = ArraySize(labSeq); IoI("ln", ln);
   if(!save) { if(ln < 1 || ln > 10000) ln = 0; ArrayResize(labSeq, ln); }
   for(int q = 0; q < ln; q++) { double x = save ? labSeq[q] : 0.0; IoD("L" + IntegerToString(q), x); if(!save) labSeq[q] = x; }
   if(!save)
   {
      bool ok = ArraySize(labSeq) > 0;
      for(int q = 0; q < ArraySize(labSeq); q++) if(labSeq[q] <= 0) ok = false;
      if(!ok) LabReset();
      if(exState < 0 || exState > 2) exState = 0;
   }
}
//--- write what changed (force: everything), then flush to disk so it survives a crash or a power cut
void CLeg::StateSave(bool force)
{
   if(!gPersist || gLastDone <= 0 || gBrokerPend) return;   // not before the engine processed a bar (OnDeinit after a failed start) or the broker part ran
   if(TimeCurrent() - gSvFullT >= 86400) force = true;   // every value at least once a day: MT5 deletes global variables not accessed for 4 weeks
   StateIO(true);
   bool ch = force || gIoC != gSvC;
   for(int q = 0; q < gIoC && !ch; q++)
      if(gIoN[q] != gSvN[q] || (gIoV[q] != gSvV[q] && gIoN[q] != "lb" && gIoN[q] != "sv")) ch = true;
   if(!ch) return;
   for(int q = 0; q < gIoC; q++)
      if(force || q >= gSvC || gIoN[q] != gSvN[q] || gIoV[q] != gSvV[q]) GlobalVariableSet(gSvBase + gIoN[q], gIoV[q]);
   for(int q = gIoC; q < gSvC; q++) GlobalVariableDel(gSvBase + gSvN[q]);   // a shorter Labouchere list
   if(ArraySize(gSvN) < gIoC) { ArrayResize(gSvN, gIoC); ArrayResize(gSvV, gIoC); }
   for(int q = 0; q < gIoC; q++) { gSvN[q] = gIoN[q]; gSvV[q] = gIoV[q]; }
   gSvC = gIoC;
   if(force) gSvFullT = TimeCurrent();
   GlobalVariablesFlush();
}
//--- read the saved state back (false: nothing saved for this symbol, magic number and account)
bool CLeg::StateLoad()
{
   if(!GlobalVariableCheck(gSvBase + "ver") || (int)MathRound(GlobalVariableGet(gSvBase + "ver")) != SvVer())
   {
      if(GlobalVariableCheck(gSvBase + "lb")) Print("Restart memory: the saved state is incomplete (unused for 4 weeks?): starting fresh.");
      return false;
   }
   double svAcc = GlobalVariableCheck(gSvBase + "acc") ? GlobalVariableGet(gSvBase + "acc") : 0, nowAcc = (double)AccountInfoInteger(ACCOUNT_LOGIN);
   if(svAcc != 0 && nowAcc != 0 && svAcc != nowAcc)    // saved by another account (same symbol and magic number): start fresh
   {
      Print("Restart memory: the saved state belongs to account ", (long)svAcc, ", not ", (long)nowAcc, ": starting fresh.");
      return false;
   }
   bool pkSaved = GlobalVariableCheck(gSvBase + "pk");  // v4.5: Crooks J's peak (a state saved before v4.5 has none)
   StateIO(false);
   if(!pkSaved) crkPk = MathMax(crkPk, totalNet - gNet0);   // ... then the closed profit itself is the peak
   gSvAcc = (long)MathRound(svAcc);
   for(int q = ArraySize(labSeq); q < 100000 && GlobalVariableCheck(gSvBase + "L" + IntegerToString(q)); q++) GlobalVariableDel(gSvBase + "L" + IntegerToString(q));   // a longer old list
   gSvC = 0;                                            // the next save writes every value again
   return true;
}
//--- restart memory switched off: forget what was saved
void CLeg::SvWipe() { GlobalVariablesDeleteAll(gSvBase); GlobalVariablesFlush(); gSvC = 0; }
//--- no trade or working order of this EA: its bookkeeping starts again
void CLeg::TradeClear()
{
   exState = 0; exPnl = 0; exLots = 0; exRiskAmt = 0; exCostPx = 0; exKeepSl = 0; exArm = -1; exSynced = false; gVirt = false;
   exArmT = 0; exLim = 0; for(int q = 0; q < 3; q++) exTpL[q] = 0; gExitRetry = false; gExitSeen = false; gGoneWait = false;
   crkRec = false; exT1 = false; exT1Half = false; exT1Be = false; exT1MvPend = false; exT1Stop = 0; exT1Tp1 = 0; exT1Tp2 = 0; exT1Tight = 0; exT1Entry = 0;
   exHg = false; exHgS = 0; exHgT = 0;
   for(int q = 0; q < 3; q++) pDone[q] = false;
}
//--- an exit deal of this EA after the deals already counted (a trade closed while the EA was off)
bool CLeg::ExitDealAfter(ulong cursor)
{
   if(!HistorySelect(0, TimeCurrent() + 86400)) return false;
   int n = HistoryDealsTotal();
   for(int i = n - 1; i >= 0; i--)
   {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0 || tk <= cursor) continue;
      if(IsExitDeal(tk) && DealIsMine(tk, n)) return true;   // v4.4: also closed by hand, from the phone app or by another EA
   }
   return false;
}
//--- the saved trade after a restart: still open or closed meanwhile (its bookkeeping is kept; booked like after a disconnect), or gone
void CLeg::RestoreTrade()
{
   int sx = exState;
   ulong tk; double v, op;
   bool posNow = HasPosition(tk, v, op);
   if(sx == 2 || (sx == 1 && (posNow || ExitDealAfter(lastDeal)))) { exState = 2; return; }
   if(sx == 1) gTakenT = 0;                             // an order still waiting when the EA stopped: it is placed again (below)
   TradeClear();                                        // nothing filled: a waiting order is re-placed from the engine's setup (CancelPending, gRearm)
   bool c; NewDealsPnl(c, true);                        // no trade of this EA was open: later deals are not its trades
}
//--- OnNewBar's steps 1-2 at start-up: the deals since the saved state, and a trade that closed while the EA was off
void CLeg::BookBrokerDeals()
{
   bool closedNew; double newPnl = NewDealsPnl(closedNew);
   exPnl += newPnl; totalNet += newPnl;
   if(newPnl != 0 || closedNew) carried = MathMax(0.0, carried - newPnl);
   ulong pTk; double pVol, pOpen; bool pos = HasPosition(pTk, pVol, pOpen);
   if(exState == 1 && pos) exState = 2;
   if((exState == 1 && !pos && closedNew) || (exState == 2 && !pos && gExitSeen)) BookClosed();   // without a closing deal yet: the next bar books it
}

//--- the saved state was not this account's: the money-management state starts fresh (as without restart memory)
void CLeg::MemoryFresh()
{
   recPool = 0; recLosses = 0; dUnits = 1; carried = 0; LabReset(); parWins = 0; rdUnits = 1; oscU = 1; oscP = 0; totalNet = 0; crkPk = 0; gNet0 = 0; exW = 0; exLn = 0; capStop = false;
   crkL = 0; crkN = 0; crkW = false; crkP = 0; crkF = 0; crkWait = false; crkWW = 0; crkNeedL = false; crkSkip = false; crkSkipLeft = 0; crkHg = false; crkFx = 0;
   mmRn = 0; mmEn = 0; s1326 = 0; mmLossRow = 0; mmCoolLeft = 0; gRisk = 0; exRisk0 = 0; pzLoss = false;
   dayPnl = 0; lossRow = 0; winRow = 0; dayBlock = false; pauseLeft = 0; paused = false; monRestPend = false;
   TradeClear(); gDayPendN = 0; gRestFlat = false; gPauseArm = -1; gRestored = false;
}
//--- a force-close time, a weekend start or a news start between two bars (your time zone), as OnNewBar checks it
bool CLeg::FlatBetween(datetime utPrev, datetime ut)
{
   bool nStart; NewsBlock(ut, nStart, utPrev);
   int fcM = InpFcH * 60 + InpFcM, curM = MinOfDay(ut), prvM = MinOfDay(utPrev);
   bool fcNow = InpFcOn && (curM >= prvM ? (prvM < fcM && curM >= fcM) : (fcM > prvM || fcM <= curM));
   bool wkndStart = InpWeekendOn && DowOf(ut) == 6 && DowOf(utPrev) != 6;
   return fcNow || wkndStart || nStart;
}

//--- reset every engine / execution variable (MT5 keeps globals when inputs or the timeframe change) ---
void CLeg::ResetEngine()
{
   bi = -1; cumPV = 0; cumPV2 = 0; cumW = 0; cumP = 0; cumP2 = 0; cumN = 0; vwBars = 0; sessN = 0; ArrayResize(vwHist, 0);
   atrV = 0; atrN = 0; atrSum = 0; lastDayKey = -1; lastAnchorKey = -1; gLastDone = 0;
   dayFills = 0; dayW = 0; dayL = 0; dayR = 0; dayRiskR = 0; lossDirBlk = 0;
   bullN = 0; bearN = 0; prevNet = 0; havePrev = false;
   sesO = 0; sesH = 0; sesL = 0; pdH = 0; pdL = 0; haveSes = false; havePd = false;
   st = 0; armBar = -1; fillBar = -1; lastExit = -1; lastFill = -1; lastDir = 0;
   lim = 0; stp = 0; stp0 = 0; trRisk = 0; t1 = 0; t2 = 0; t3 = 0; t4 = 0; tF = 0; tpHit = 0; trHalf = false; trGhost = false;
   totW = 0; totL = 0; totR = 0; gNewDay = false; gDayOk = true; gHourOk = true; gKzOk = true;
   exState = 0; exLots = 0; exRiskAmt = 0; exCostPx = 0; exPnl = 0; exArm = -1; exSynced = false; gRearm = false; gDrawOn = false; exT1 = false; exT1Half = false; exT1Be = false; exT1MvPend = false; exT1Stop = 0; exT1Tp1 = 0; exT1Tp2 = 0; exKeepSl = 0; exHg = false; exHgS = 0; exHgT = 0; gLastOutProfit = 0;
   sigN = 0; takenN = 0; skipN = 0; missN = 0; skipWhy = "";
   gVirt = false; gDayPendN = 0; gPrevT = 0; capStop = false; gT1Seen = false; gPauseArm = -1;   // crkUDay is kept with the pause (MT5 keeps globals)
   for(int q = 0; q < 3; q++) pDone[q] = false;
   trSkip = 0; trMkt = false; trSrc = 0; SnReset(); smc.Reset(); smSig = 0; smEnt = 0; smStp = 0; lastRes = "-"; bestPx = 0; ghW = 0; ghL = 0; ghR = 0;
   vxSide = 0; vxN = 0; tchL = 1000000; tchS = 1000000; hK = -1; hC = 0; hSum = 0; hNum = 0; ArrayInitialize(hE, 0.0);
   ArrayInitialize(tpHitN, 0); beN = 0; lkN = 0; svN = 0; gFirstT = 0; trTrig = 0;
   gDrawT = 0; ArrayResize(gDrawn, 0); gStateTxt = "SCANNING";
   exArmT = 0; exLim = 0; ArrayInitialize(exTpL, 0.0); gExitRetry = false; gExitWhy = ""; gExitSeen = false; gGoneWait = false;
   gVwPrevT = 0; gVwPrev = 0;
   gOurFill = false; gOurExit = false; gOurWin = false; gOurMove = false; gMissFill = false; gMissExit = false; gMissWin = false; gMissMove = false;
}

//--- events -----------------------------------------------------------------
//--- the broker part of a start: the deals since the saved state, the month, the saved trade, adoption, orders (restart memory: once connected)
void CLeg::BrokerStart()
{
   long nowAcc = AccountInfoInteger(ACCOUNT_LOGIN);
   if(gRestored && gSvAcc != 0 && nowAcc != 0 && gSvAcc != nowAcc)   // only known now: the saved state belongs to another account
   {
      Print("Restart memory: the saved state belongs to account ", gSvAcc, ", not ", nowAcc, ": starting fresh.");
      MemoryFresh();
   }
   TzPick(false);                                        // the broker's clock, now that MT5 is connected
   gHedgeOk = (ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;   // known for sure once connected
   if(!gRestored) { bool c; NewDealsPnl(c, true); }      // do not count old history (restored: the deals since the saved state are booked below)
   if(!gRestored) MonthFromHistory();                    // this month's closed profit and the monthly locks from the deal history
   else
   {
      datetime b1 = iTime(_Symbol, _Period, 1);
      MonthTick(UserTime(b1 > 0 ? b1 : TimeCurrent()));  // restored: the saved month goes on, or a new month began while the EA was off (locks start again)
      RestoreTrade();                                    // the saved trade: still open, closed while the EA was off, or gone
   }
   // restart: adopt this EA's open position if the engine is in the same trade, keep managing it
   ulong tk; double vol, op;
   if(HgOpen()) { exState = 2; exHg = true; Print("Hedge pair still open: its trades run to their own stop loss and take profit."); }
   else if(HasPosition(tk, vol, op) && PositionSelectByTicket(tk))
   {
      bool isL = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
      double pSl = PositionGetDouble(POSITION_SL), pTp = PositionGetDouble(POSITION_TP);
      datetime aT = MathAbs(st) >= 1 && !trGhost ? BarTimeOf(armBar) : 0;
      // v4.4: the engine's setup is this trade's when it is the saved setup, re-linked in the warm-up (restart memory) and still the engine's;
      // without a saved setup, when it has the trade's direction and was armed before the trade opened. Never on another timeframe than
      // the one the EA trades: the trade keeps its own stop loss and take profit until the chart is back
      bool same = !TfHold() && MathAbs(st) >= 1 && !trGhost && (st > 0) == isL &&
                  (gRestored && exArmT > 0 ? exArm >= 0 && armBar == exArm
                                           : aT > 0 && (datetime)PositionGetInteger(POSITION_TIME) >= aT + PeriodSeconds(_Period));
      exState = 2; exL = isL; if(!(gRestored && exLots > 0)) exLots = vol;   // a restored trade keeps its lots (partials)
      if(same && exTpL[0] <= 0) { exTpL[0] = t1; exTpL[1] = t2; exTpL[2] = t3; }   // the trade's own TP1-TP3 (partials)
      if(same && MathAbs(st) == 2)
      {
         exArm = armBar; if(exArmT <= 0) exArmT = aT; exLim = lim; exSynced = true;
         for(int q = 0; q < 3; q++) pDone[q] = pDone[q] || tpHit >= q + 1;
         Print("Adopted open position #", tk, " (engine is in the same trade).");
         // never widen the stop of an adopted position (a Crooks TP1-rule position is sized for its tighter stop): SetExits keeps it from now on
         exKeepSl = pSl > 0 && (isL ? pSl > StopPx(isL) : pSl < StopPx(isL)) ? pSl : 0;
         SetExits(true);
      }
      else if(same)
      {
         exArm = armBar; if(exArmT <= 0) exArmT = aT; exLim = lim; exSynced = false;
         Print("Open position #", tk, " kept: it filled before the engine's fill (bid chart); the engine's setup is still armed.");
      }
      else
      {
         exArm = -1; exSynced = gRestored && exSynced;
         Print("Open position #", tk, " kept: the engine is not in it (its setup ended, new inputs or another timeframe). It runs to its own stop loss ",
               DoubleToString(pSl, _Digits), " and take profit ", pTp > 0 ? DoubleToString(pTp, _Digits) : "(none)", ".");
      }
   }
   if(!(gRestored && exHg && exState == 2)) CancelPending();   // a pending order from before the restart has no tracked state (a restored hedge pair keeps its waiting trade)
   if(gRestored)                                         // the days and the broker's deals since the saved state, booked like after a disconnect
   {
      DayStart(gDayPendN); gDayPendN = 0;
      // Crooks TP1 rule: TP1 was reached while the EA was off and its part is not booked yet: it is booked at the next bar close
      int s0 = iBarShift(_Symbol, _Period, gLastDone, true); if(s0 < 1) s0 = 1;   // the last processed bar (later bars: the catch-up checks them)
      if(exState == 2 && exT1 && !exT1Half && exSynced)
         for(int s = s0; s < Bars(_Symbol, _Period); s++)
         {
            if(iTime(_Symbol, _Period, s) <= gSvLast || bi - (s - s0) <= lastFill) break;
            if(exL ? Hi(s) >= exT1Tp1 + exCostPx : Lo(s) <= exT1Tp1 - exCostPx) { gT1Seen = true; break; }
         }
      BookBrokerDeals();
      ulong rTk; double rVol, rOp;
      if(gRestFlat && HasPosition(rTk, rVol, rOp)) { CloseRule("a force-close, weekend start or news start passed while the EA was off"); BookBrokerDeals(); }
      // v4.4: the engine's stop (or its final target without earn-back) of this trade was reached while the EA was off: closed now, as after a
      // disconnect (earn-back and the Crooks TP1 rule only outlive a win; its TP1 part is booked at the next bar close)
      if(gMissExit && exState == 2 && !exHg && HasPosition(rTk, rVol, rOp) && (!InpEarnBack || !gMissWin) && !(exT1 && (gMissWin || exT1Half)))
      { CloseRule(gMissWin ? "the engine's final target was reached while the EA was off" : "the engine's stop was hit while the EA was off"); BookBrokerDeals(); }
      if(gRestFlat && exHg && exState == 2) CancelPending();
      if(monRestPend && exState == 0 && !HasPosition(rTk, rVol, rOp)) { monRestPend = false; MonthRestart(); }
      MonthCheck();
      bool isCC = InpRec == REC_C || InpRec == REC_CS, isKK = InpRec == REC_CRA || InpRec == REC_CRB || InpRec == REC_CRD || CrkCFam();
      Print("Restart memory: continued from ", DateTxt(UserTime(gSvT), true), " | loss to win back ", DoubleToString(isCC ? carried : isKK ? crkL : recPool, 2),
            " | streak ", winRow, "W / ", lossRow, "L", (paused || pauseLeft > 0) ? " | paused" : "", CrkPause() ? " | Crooks C pause" : "",
            capStop ? " | hard cap stop" : "", exState == 2 ? " | trade still open" : "");
   }
   gMissFill = false; gMissExit = false; gMissWin = false; gMissMove = false;   // the warm-up's events for the saved trade are handled above
   gRearm = MathAbs(st) == 1 && !trGhost && exState == 0 && armBar != gPauseArm && (gTakenT == 0 || BarTimeOf(armBar) != gTakenT);   // re-place the engine's armed setup on the first tick (not one armed while paused, not one already decided on)
}

//--- one copy per symbol + magic number: two copies cancel and close each other's trades and share one restart memory. A temporary global
//--- variable (gone when MT5 closes) holds the chart of the copy that runs; a lock of a chart that no longer runs an EA is taken over
bool CLeg::LockTake()
{
   if(MQLInfoInteger(MQL_TESTER) != 0) return true;
   gLockN = SvExtra("run");
   gLockV = (double)(ChartID() & 0xFFFFFFFFFFFF) + 1.0;  // 48 bits of the chart id (exact in a double), never 0
   if(!GlobalVariableCheck(gLockN)) GlobalVariableTemp(gLockN);
   if(GlobalVariableSetOnCondition(gLockN, gLockV, 0)) return true;
   double cur = GlobalVariableGet(gLockN);
   if(cur == gLockV) return true;                        // this chart (new inputs, another timeframe)
   for(long id = ChartFirst(); id >= 0; id = ChartNext(id))
      if(id != ChartID() && (double)(id & 0xFFFFFFFFFFFF) + 1.0 == cur && ChartGetString(id, CHART_EXPERT_NAME) != "") return false;   // that chart still runs it
   return GlobalVariableSetOnCondition(gLockN, gLockV, cur);   // that chart is gone: take over
}
void CLeg::LockFree() { if(gLockN != "" && MQLInfoInteger(MQL_TESTER) == 0) GlobalVariableSetOnCondition(gLockN, 0, gLockV); }
//--- a note on the other EAs in this MetaTrader: one that manages every trade of the account can close this EA's trades (the log then names
//--- who closed each trade); an alert for an older copy of this EA on the same symbol (it has no lock and may use the same magic number)
void CLeg::OtherEAs()
{
   if(MQLInfoInteger(MQL_TESTER) != 0) return;
   string lst = ""; bool twin = false;
   for(long id = ChartFirst(); id >= 0; id = ChartNext(id))
   {
      if(id == ChartID()) continue;
      string nm = ChartGetString(id, CHART_EXPERT_NAME);
      if(nm == "") continue;
      lst += (lst == "" ? "" : ", ") + nm + " (" + ChartSymbol(id) + " " + StringSubstr(EnumToString(ChartPeriod(id)), 7) + ")";
      if(ChartSymbol(id) != _Symbol || StringFind(nm, "AuctionRetest") != 0) continue;
      bool locked = false;                               // a v4.4+ copy holds a lock (its own magic number, else this start would have failed)
      for(int q = GlobalVariablesTotal() - 1; q >= 0 && !locked; q--)
      {
         string g = GlobalVariableName(q);
         if(StringFind(g, "ARX|") == 0 && StringFind(g, "|run") == StringLen(g) - 4 && GlobalVariableGet(g) == (double)(id & 0xFFFFFFFFFFFF) + 1.0) locked = true;
      }
      if(!locked) twin = true;
   }
   if(lst != "") Print("Other EAs running in this MetaTrader: ", lst, ". An EA that manages every trade of the account can close this EA's trades: the log names who closed each trade.");
   if(twin)
   {
      string m = "Another chart on " + _Symbol + " runs an older AuctionRetestEA. If it uses the same magic number (" + IntegerToString(gMagic) +
                 "), the two copies cancel and close each other's trades: remove one, or give each its own magic number.";
      Print(m); Alert(m);
   }
}

int CLeg::Init()
{
   gMagic = InpMagic + gLeg; gPfx = gLeg == 0 ? "ARM_" : gLeg == 1 ? "ARN_" : "ARO_";   // v6.1: the leg's magic number and chart objects
   trade.SetExpertMagicNumber(gMagic);
   trade.SetDeviationInPoints(50);
   trade.SetTypeFillingBySymbol(_Symbol);
   PresetApply();                                        // v4.8: the preset's values (or the inputs) before anything uses them
   gSrcV = SetupsUse() == SET_GRID ? gLeg == 0 : (SetupsUse() == SET_VWAP || SetupsUse() == SET_ONE);   // v6.1 / v7.0: the setups this engine arms
   gSrcO = SetupsUse() == SET_GRID ? gLeg == 1 : (SetupsUse() == SET_SN || SetupsUse() == SET_ONE);
   gSrcM = SetupsUse() == SET_GRID ? gLeg == 2 : (SetupsUse() == SET_SMC || SetupsUse() == SET_ONE);
   smc.Init();                                           // v7.0: the SMC settings (tick, pip, higher timeframe) before the reset and warm-up
   ResetEngine();
   if(ArraySize(labSeq) == 0) LabReset();               // the Labouchere list is kept with the other recovery states when inputs change
   // restart memory: on a fresh start (MT5 or the EA restarted) continue from the saved state; switched off: forget it
   gPersist = InpRemember && MQLInfoInteger(MQL_TESTER) == 0 && MQLInfoInteger(MQL_OPTIMIZATION) == 0;
   gSvBase = SvBaseName(); gRestored = false;
   if(!LockTake())
   {
      string m = "Another copy of this EA runs on " + _Symbol + " with magic number " + IntegerToString(gMagic) + " (another chart). Two copies cancel and close " +
                 "each other's trades: remove one, or give each its own magic number.";
      Print(m); Alert(m);
      return INIT_FAILED;
   }
   TzPick(true);                                         // the broker's clock (Auto), before the warm-up uses it
   if(MQLInfoInteger(MQL_TESTER) == 0)                   // the timeframe the EA trades: the one it was attached to (also after a restart)
   {
      string tfN = SvExtra("tf");
      string tpN = SvExtra("tfp");                      // v4.8: 1 = the timeframe was set by a preset
      bool fromPreset = GlobalVariableCheck(tpN) && GlobalVariableGet(tpN) > 0;
      if(gpTf > 0) gTfTrade = gpTf;                     // v4.8: a preset trades only its own timeframe
      else if(fromPreset) gTfTrade = (int)_Period;      // back to Custom after a preset: the chart's timeframe, as if attached now
      else if(gTfTrade == 0) gTfTrade = GlobalVariableCheck(tfN) ? (int)MathRound(GlobalVariableGet(tfN)) : (int)_Period;
      GlobalVariableSet(tfN, gTfTrade);
      GlobalVariableSet(tpN, gpTf > 0 ? 1 : 0);
      if(TfHold() && gpTf == 0)                         // (a preset on another chart has its own message below)
      {
         string m = "The chart is on " + TfName((int)_Period) + ", but this EA trades " + TfName(gTfTrade) + " (the timeframe it was attached to): no new trades until the chart is back on " +
                    TfName(gTfTrade) + ". The open trade keeps its stop loss and take profit. To trade " + TfName((int)_Period) + ", remove the EA and attach it again.";
         Print(m); Alert(m);
      }
   }
   if(!gpTfOk)                                          // v4.8: a preset trades only on its own chart timeframe
   {
      string m = "Strategy preset " + PresetName() + " trades only on an " + TfName(gpTf) + " chart; this chart is " + TfName((int)_Period) +
                 ": no trades. Switch the chart to " + TfName(gpTf) + ", or choose another preset or Custom.";
      Print(m); Alert(m);
   }
   if(!InpRemember && MQLInfoInteger(MQL_TESTER) == 0) SvWipe();
   gRestFlat = false; gBrokerPend = false;
   // Start fresh once: forget the money-management state (kept by MT5 on new inputs and by the restart memory); done once while it is on
   string rsN = SvExtra("rsd");
   if(MQLInfoInteger(MQL_TESTER) == 0)
   {
      if(!InpMemFresh) GlobalVariableDel(rsN);
      else if(!GlobalVariableCheck(rsN))
      {
         SvWipe(); MemoryFresh(); GlobalVariableSet(rsN, 1);
         Print("Started fresh: the loss recovery, streaks and pauses start again from the base risk. Set 'Start fresh once' back to false.");
      }
   }
   if(gPersist) gRestored = StateLoad();                 // a fresh start or new inputs: continue from the saved state (written at OnDeinit)
   if(gRestored && (gInitDone || !InpCapOn || InpCapAction != CAP_STOP)) capStop = false;   // a hard-cap Stop ends with new inputs (as before) or a cap that no longer stops
   if(gCrkPrPrev != (int)InpCrkPr || !CrkCFam()) { crkF = 0; crkWait = false; crkWW = 0; crkNeedL = false; crkSkip = false; crkSkipLeft = 0; crkHg = false; }
   gCrkPrPrev = (int)InpCrkPr;
   gHedgeOk = (ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
   if(CrkCFam() && InpCrkPr == CPR_HEDGE && !gHedgeOk) Print("Crooks C hedge rule: this account cannot hold a buy and a sell together (netting), so the rule forgets the loss instead.");
   // markings and table only where they can be seen (not in non-visual tests or optimisation)
   gCanDraw = MQLInfoInteger(MQL_OPTIMIZATION) == 0 && (MQLInfoInteger(MQL_TESTER) == 0 || MQLInfoInteger(MQL_VISUAL_MODE) != 0);
   ObjectsDeleteAll(0, gPfx);
   if(InpSpread < 0 || InpCommLot < 0) { Print("Spread and commission must be 0 or more."); return INIT_PARAMETERS_INCORRECT; }
   if(InpSnAggRatio < 1 || InpSnAbsSens <= 0 || InpSnVolLen < 2 || InpSnVolLen > 200 || InpSnAtrLen < 1 || InpSnAtrLen > 200 || InpSnAbsLen < 2 || InpSnAbsLen > 200 ||
      InpSnCvdLen < 1 || InpSnCvdLen > 200 || InpSnSlopeLen < 1 || InpSnSlopeLen > 200 || InpSnSwingLen < 1 || InpSnSwingLen > 200 || InpSnExpiry < 1 || InpSnCool < 0 ||
      InpSnDivMin < 1 || InpSnDivMin > 100 || InpSnWickPct < 10 || InpSnWickPct > 90 || InpSnAggRelV < 0 || InpSnAggBody < 0 || InpSnAggBody > 100 || InpSnBandMult < 0 ||
      InpSnZoneAtr < 0.05 || InpSnMaxDist < 0 || InpSnOffset < 0 || InpSnSlAtr < 0.1 || InpSnSlPts < 0.01 || InpSnSlPct < 0.01 || InpSnSlBuf < 0 || InpSnMinRisk < 0 || InpSnMaxRisk < 0.1)
   { Print("Sniper: aggression ratio 1 or more, the lengths 1 - 200 (volume average and absorption lookback 2 - 200), expiry 1 or more, divergence 1 - 100 %, wick 10 - 90 %, body 0 - 100 %, the zone width 0.05 ATR or more, the stop values above 0 and the offset 0 or more."); return INIT_PARAMETERS_INCORRECT; }
   if(InpSmMinF < 0 || InpSmExp < 0 || InpSmPct < 0 || InpSmPct > 100 || InpSmPip < 0 || InpSmBuf < 0 || InpSmPivK < 1 || InpSmPivK > 5)
   { Print("SMC: the minimum FVG size, the expiry, the pip size and the stop buffer 0 or more, the retracement 0 - 100 %, the internal pivot strength 1 - 5."); return INIT_PARAMETERS_INCORRECT; }
   if((InpSizeMode == PSZ_USD && InpBaseRisk <= 0) || (InpSizeMode == PSZ_LOT && InpBaseLots <= 0) || (InpSizeMode == PSZ_PCT && InpEqPct <= 0))
   { Print("Position size: the base risk, base lots or risk % of equity must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if(gpTp1R > gpTp2R || gpTp2R > gpTp3R || gpTp3R > gpTp4R) { Print("Targets must be in order: TP1 <= TP2 <= TP3 <= TP4."); return INIT_PARAMETERS_INCORRECT; }
   if(gpMaxVwOn && gpMaxVwDist <= 0) { Print("Max distance from VWAP must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if(InpBeOn && InpBeR <= 0) { Print("BE trigger: the R in profit must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if(InpSvOn && (InpSvR <= 0 || InpSvR >= 1)) { Print("Salvage trigger: the R against the trade must be above 0 and below 1 (the stop is at 1R)."); return INIT_PARAMETERS_INCORRECT; }
   if(gpTouchVwOn && gpTouchVwN < 1) { Print("VWAP touched in the last N candles: N must be 1 or more."); return INIT_PARAMETERS_INCORRECT; }
   if(InpCrkT1 && (InpCrkT1Pct < 10 || InpCrkT1Pct > 90)) { Print("Crooks TP1 rule: % closed at TP1 must be 10 to 90."); return INIT_PARAMETERS_INCORRECT; }
   if(CrkCFam() && InpCrkPr != CPR_OFF && (InpCrkPrN < 1 || InpCrkPrM < 1 || InpCrkPrD < 1)) { Print("Crooks C rule: N, M and D must be 1 or more."); return INIT_PARAMETERS_INCORRECT; }
   if((InpMLockOn && InpMLockAmt <= 0) || (InpPLockOn && (InpPLockAt <= 0 || InpPLockPct < 1 || InpPLockPct > 100))) { Print("Monthly profit lock: the amounts must be above 0 and the lock % 1 to 100."); return INIT_PARAMETERS_INCORRECT; }
   if(CrkCFam() && InpCrkPr == CPR_HEDGE && (InpCrkHgSl <= 0 || InpCrkHgTp <= 0)) { Print("Crooks C hedge rule: stop loss and take profit must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if(CrkCFam() && InpCrkPr == CPR_PCT && (InpCrkPrPct < 10 || InpCrkPrPct > 100)) { Print("Crooks C rule: % of the loss must be 10 to 100."); return INIT_PARAMETERS_INCORRECT; }
   if(MmRule() && (InpMmKFrac <= 0 || InpMmKWin < 2 || InpMmKWin > MM_MAX || InpMmKMin < 2 || InpMmEqN < 1 || InpMmEqN > MM_MAX || InpMmEqLow < 0 || InpMmEqLow > 1 ||
      InpMmDd1 <= 0 || InpMmDd2 < InpMmDd1 || InpMmCoolL < 1 || InpMmCoolN < 0 || InpMmCap <= 0 || InpMmC3Pct <= 0 || InpMmC5Share < 0))
   { Print("Money rules: Kelly fraction > 0, learn from 2 - 200 trades, at least 2 to start, average of 1 - 200 balances, reduced size 0 - 1, drawdown steps > 0 (the second not below the first), losses before cooling-off 1 or more, cap and % above 0."); return INIT_PARAMETERS_INCORRECT; }
   if(InpRec == REC_CRX && (InpCrkXStep <= 0 || (InpCrkXLim == CXL_TRADE && InpCrkXLimUsd <= 0))) { Print("Crooks X: the step and the per-trade limit must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if((InpRec == REC_PZ || InpRec == REC_CRE || InpRec == REC_CRI || InpRec == REC_CRK || InpRec == REC_CRL || InpRec == REC_CRX) && InpCrkELot <= 0) { Print("0.01 lot after a loss / Crooks E / I / K / L / X: the lot while waiting for a win must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if((InpRec == REC_CRF || InpRec == REC_CRI) && InpCrkFK < 1) { Print("Crooks F / I: the recovery limit must be 1 x the base risk or more."); return INIT_PARAMETERS_INCORRECT; }
   if(InpRec == REC_CRG && InpCrkGX <= 0) { Print("Crooks G: the limit of the loss to win back must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if(InpRec == REC_CRH && InpCrkHPct <= 0) { Print("Crooks H: the % of the equity must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if((InpRec == REC_CRJ || InpRec == REC_CRK) && InpCrkJX <= 0) { Print("Crooks J / K: the drawdown must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if(InpRec == REC_CRK && ((InpCrkKMode == CKM_LOTS && InpCrkKLots <= 0) || (InpCrkKMode == CKM_USD && InpCrkKUsd <= 0) || (InpCrkKMode == CKM_PCT && InpCrkKPct <= 0)))
   { Print("Crooks K: the careful size must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if(InpRec == REC_CRL && (InpCrkLZ1 <= 0 || InpCrkLZ2 <= 0 || InpCrkLZ1N < 1 || InpCrkLZ2N < 1 || InpCrkLGrow < 0 || InpCrkLGrowX < 1))
   { Print("Crooks L: the part steps must be above 0, the most parts 1 or more, the growth 0 or more and its limit 1 x or more."); return INIT_PARAMETERS_INCORRECT; }
   if(SizeProfit() && ExitR() <= 0) { Print("Size by Profit: the final TP must be above 0 R."); return INIT_PARAMETERS_INCORRECT; }
   if(InpLadder != LAD_OFF && InpLadT <= 0) { Print("Profit ladder: the profit target must be above 0."); return INIT_PARAMETERS_INCORRECT; }
   if(InpLadder != LAD_OFF && !LadFam()) Print("Profit ladder: it works with Crooks F, G, H, I or J only; with this loss recovery it is off.");
   // warm up the engine on history (no orders): it ends in the same state as the TradingView engine would
   int bars = Bars(_Symbol, _Period);
   int look = (int)MathMax(MathMax(gpStructLen, gpBrkLen + 1), MathMax(gpMomLen + 1, gpStopLen)) + 2;
   int need = look + gpAtrLen + 10;
   if(bars < need) { Print("Not enough chart history yet (", bars, " bars, need ", need, "); scroll the chart back or load more history, then attach the EA again."); return INIT_FAILED; }
   int start = (int)MathMin(InpWarmBars, bars - look - 1);
   if(gRestored && gSvLast > 0)                         // reach back to the saved bar, so every day since then is counted (at most 100,000 bars)
   {
      int sh = iBarShift(_Symbol, _Period, gSvLast, false);
      if(sh < 0 || sh > start) start = (int)MathMin(sh < 0 ? 100000 : MathMin(sh, 100000), bars - look - 1);
   }
   if(gpVwapAnchor != VW_SESSION)                       // v4.8: a Week / Month VWAP needs its whole current week / month (at most 100,000 bars)
   {
      datetime vwT = iTime(_Symbol, _Period, 1);
      MqlDateTime vwM; TimeToStruct(vwT, vwM);
      datetime vwA = gpVwapAnchor == VW_MONTH ? StringToTime(StringFormat("%04d.%02d.01 00:00", vwM.year, vwM.mon))
                                             : (datetime)((((long)vwT + 3 * 86400) / (7 * 86400)) * (7 * 86400) - 3 * 86400);   // Monday 00:00 (server)
      int vwS = iBarShift(_Symbol, _Period, vwA, false), vwL = (int)MathMin(100000, bars - look - 1);
      int vwN = vwS >= 0 ? vwS + 1 : vwL;
      if(vwN > start) start = (int)MathMin(vwN, vwL);
      if(iTime(_Symbol, _Period, bars - 1) > vwA || vwN > vwL)
         Print("VWAP ", gpVwapAnchor == VW_MONTH ? "Month" : "Week", ": the chart history does not reach back to ", TimeToString(vwA, TIME_DATE),
               ", so the VWAP starts later than TradingView's; scroll the chart back to load more history, then attach the EA again.");
   }
   gVwN = (int)MathMax(50, MathMin(20000, InpVwapBars));   // the VWAP line: the last gVwN bars
   gVwCut = iTime(_Symbol, _Period, (int)MathMin(gVwN, bars - 1));
   gLive = false;
   for(int s = start; s >= 1; s--)
   {
      bool offBar = gRestored && gSvLast > 0 && iTime(_Symbol, _Period, s) > gSvLast;   // the bars since the saved state count like bars missed in a disconnect
      if(offBar) EngStep(s); else ProcessBar(s);
      // v4.4: the saved trade's setup is re-linked when the engine arms it again (its arm bar, direction and entry): its fill, stop moves and
      // exit on the bars since the saved state then reach the trade (gMiss*), like after a disconnect
      if(gRestored && exArmT > 0 && exState != 0 && !exHg && evArm && iTime(_Symbol, _Period, s) == exArmT && (st > 0) == exL &&
         (exLim <= 0 || MathAbs(lim - exLim) <= TickSize() * 2.5) && !TfHold()) exArm = armBar;   // not on another timeframe
      if(offBar)
      {
         if(gOurFill) gMissFill = true;
         if(gOurMove) gMissMove = true;
         if(gOurExit) { gMissExit = true; gMissWin = gOurWin; }
         if(gNewDay) gDayPendN++;
         CrkDayTick(iTime(_Symbol, _Period, s));          // Crooks C skip rule: the days that passed
         if(evArm && CrkPause()) gPauseArm = armBar;      // armed while paused: the strategy skips it, so it is not placed now
         if(FlatBetween(UserTime(iTime(_Symbol, _Period, s + 1)), UserTime(iTime(_Symbol, _Period, s)))) gRestFlat = true;
      }
   }
   gLive = true;
   gLastBarTime = iTime(_Symbol, _Period, 0);
   // the broker part (deals, positions, orders): now when MT5 is connected, else at the first tick once it is (positions are not visible before)
   gBrokerPend = MQLInfoInteger(MQL_TESTER) == 0 && (TerminalInfoInteger(TERMINAL_CONNECTED) == 0 || AccountInfoInteger(ACCOUNT_LOGIN) == 0);
   if(gBrokerPend) Print("Waiting for the connection to the trade server before checking positions and deals.");
   else BrokerStart();
   gStateTxt = StateText(false);
   UpdateTable();
   if(gCanDraw) ChartRedraw(0);                          // the VWAP line and markings show at once (also with the market closed)
   StateSave(true);                                      // restart memory: the state after this start
   if(gLeg == 0) OtherEAs();
   gInitDone = true;
   return INIT_SUCCEEDED;
}

void CLeg::Deinit(const int reason)
{
   trade.SetExpertMagicNumber(gMagic);                  // v6.1: every order of this call is the leg's
   StateSave(true);                                      // restart memory: the latest state on disk (MT5 closing, the EA removed, new inputs)
   // restart memory off, new inputs or another timeframe: MT5 keeps the money management, but the start that follows skips earlier deals,
   // so a trade that has just closed is booked now
   if(!gPersist && (reason == REASON_PARAMETERS || reason == REASON_CHARTCHANGE) && exState != 0) BookBrokerDeals();
   LockFree();
   bool gone = reason == REASON_REMOVE || reason == REASON_CHARTCLOSE || reason == REASON_INITFAILED || reason == REASON_PROGRAM || reason == REASON_TEMPLATE;
   if(gone && gTfTrade > 0 && MQLInfoInteger(MQL_TESTER) == 0) { GlobalVariableDel(SvExtra("tf")); GlobalVariableDel(SvExtra("tfp")); }   // left the chart: attach it again on any timeframe
   Comment("");
   // after a Strategy Tester run the markings stay on the visual chart; everywhere else they are removed with the EA
   if(MQLInfoInteger(MQL_TESTER) == 0) ObjectsDeleteAll(0, gPfx);
}

void CLeg::ChartEvt(const int id, const long &lparam, const double &dparam, const string &sparam)
{
   trade.SetExpertMagicNumber(gMagic);                  // v6.1: every order of this call is the leg's
   if(id != CHARTEVENT_CHART_CHANGE || !InpShowTable || !gCanDraw) return;
   // keep the table in its corner when the chart window is resized (scrolling does not move it)
   int cw = (int)ChartGetInteger(0, CHART_WIDTH_IN_PIXELS), chh = (int)ChartGetInteger(0, CHART_HEIGHT_IN_PIXELS);
   if(cw != gTblW || chh != gTblH) UpdateTable();
}

void CLeg::Tick()
{
   trade.SetExpertMagicNumber(gMagic);                  // v6.1: every order of this call is the leg's
   if(gBrokerPend)                                       // restart memory: the broker part of the start, once MT5 is connected
   {
      if(TerminalInfoInteger(TERMINAL_CONNECTED) == 0 || AccountInfoInteger(ACCOUNT_LOGIN) == 0) return;
      gBrokerPend = false; BrokerStart(); gStateTxt = StateText(false); UpdateTable();
   }
   datetime t0 = iTime(_Symbol, _Period, 0);
   if(t0 != gLastBarTime)
   {
      gLastBarTime = t0;
      int sh = gLastDone > 0 ? iBarShift(_Symbol, _Period, gLastDone, true) : -1;   // 2 = nothing missed, 1 = bar 1 already processed
      if(sh == 1) { VirtualEntry(); ManagePartials(); StateSave(false); return; }
      gPrevT = gLastDone;
      bool caught = false; long biBefore = bi;
      for(int s = sh - 1; s >= 2; s--)                                 // bars missed while offline: engine only
      {
         EngStep(s); caught = true; if(gNewDay) gDayPendN++;
         if(gOurFill) gMissFill = true;                                  // this trade's fill, stop move or exit on a missed bar: handled by OnNewBar
         if(gOurMove) gMissMove = true;
         if(gOurExit) { gMissExit = true; gMissWin = gOurWin; }
         CrkDayTick(iTime(_Symbol, _Period, s));                          // Crooks C skip rule: count the missed days too
         if(evArm && CrkPause()) gPauseArm = armBar;                      // armed while paused: the strategy skips it, so it is not placed on reconnect
         // Crooks TP1 rule: a missed bar after the engine's fill of this setup reached TP1 and the TP1 part is not booked: book it on this bar
         // (exState may still be 1 when the broker filled during the disconnect; with no position nothing is booked)
         if(exState != 0 && exT1 && !exT1Half && exArm >= 0 && exArm == armBar && lastFill > exArm && lastFill < bi && (exL ? Hi(s) >= exT1Tp1 + exCostPx : Lo(s) <= exT1Tp1 - exCostPx)) gT1Seen = true;
      }
      OnNewBar();
      if(caught && exState == 2 && MathAbs(st) == 2 && exArm == armBar && !exHg) SetExits(true);   // re-sync stop moves of the missed bars
      if(caught && !evArm && MathAbs(st) == 1 && !trGhost && exState == 0 && armBar > biBefore && armBar != gPauseArm) gRearm = true;   // armed on a caught-up bar: place it now
   }
   if(gRearm)
   {
      gRearm = false;
      if(MathAbs(st) == 1 && !trGhost && exState == 0)
      {
         bool ns; datetime un = UserTime(TimeCurrent());
         bool nb = NewsBlock(un, ns, un);
         gRearmNow = true;
         TakeSetup(st == 1, nb, false);
         gRearmNow = false;
      }
   }
   VirtualEntry();
   ManagePartials();
   StateSave(false);                                    // restart memory: written only when something changed
}

//=== v6.1 the event handlers: leg 0 always; with the true grid also leg 1 (the Sniper setup, magic + 1) and leg 2 (v7.0: the SMC order block
//=== setup, magic + 2) ===
CLeg gEA0;
CLeg gEA1;
CLeg gEA2;
bool gGridOn = false;

//--- v7.1: the Sniper / SMC / BE / salvage inputs the legs read: yours, or the best set of this chart (BEST SETTINGS on)
void BestInputs()
{
   int  bt = BestTf();
   bool b = InpBestOn;
   InpBeOn = b ? false : InpBeOnIn;
   InpSvOn = b ? false : InpSvOnIn;
   InpSnAggRatio = b ? 2.2 : InpSnAggRatioIn;
   InpSnAbsSens = b ? 0.8 : InpSnAbsSensIn;
   InpSnDelta = b ? SNDS_LTF : InpSnDeltaIn;
   InpSnVolLen = b ? (bt == 0 ? 20 : 10) : InpSnVolLenIn;
   InpSnAtrLen = b ? 14 : InpSnAtrLenIn;
   InpSnAbsLen = b ? 5 : InpSnAbsLenIn;
   InpSnDivMin = b ? 15.0 : InpSnDivMinIn;
   InpSnWickPct = b ? (bt == 2 ? 30.0 : 40.0) : InpSnWickPctIn;
   InpSnAggRelV = b ? 1.0 : InpSnAggRelVIn;
   InpSnAggBody = b ? 50.0 : InpSnAggBodyIn;
   InpSnMode = b ? SNM_BRK : InpSnModeIn;
   InpSnExpiry = b ? 10 : InpSnExpiryIn;
   InpSnZone = b ? (bt == 0 ? SNZ_BAND : bt == 1 ? SNZ_ANY : SNZ_BAND) : InpSnZoneIn;
   InpSnBandMode = b ? SNB_SD : InpSnBandModeIn;
   InpSnBandMult = b ? (bt == 0 ? 0.5 : 1.0) : InpSnBandMultIn;
   InpSnZoneAtr = b ? (bt == 0 ? 0.75 : 1.5) : InpSnZoneAtrIn;
   InpSnMaxDist = b ? (bt == 0 ? 2.5 : 0.0) : InpSnMaxDistIn;
   InpSnCvd = b ? SNC_OFF : InpSnCvdIn;
   InpSnCvdLen = b ? 3 : InpSnCvdLenIn;
   InpSnSlopeOn = b ? false : InpSnSlopeOnIn;
   InpSnSlopeLen = b ? 5 : InpSnSlopeLenIn;
   InpSnCool = b ? (bt == 0 ? 3 : bt == 1 ? 0 : 3) : InpSnCoolIn;
   InpSnEntry = b ? SNE_CLOSE : InpSnEntryIn;
   InpSnOffset = b ? 0.0 : InpSnOffsetIn;
   InpSnSlMode = b ? (bt == 0 ? SNS_STRUCT : SNS_ATR) : InpSnSlModeIn;
   InpSnSlAtr = b ? (bt == 0 ? 1.5 : 1.0) : InpSnSlAtrIn;
   InpSnSlPts = b ? 5.0 : InpSnSlPtsIn;
   InpSnSlPct = b ? 0.25 : InpSnSlPctIn;
   InpSnSlBuf = b ? 0.15 : InpSnSlBufIn;
   InpSnSwingLen = b ? 5 : InpSnSwingLenIn;
   InpSnMinRisk = b ? 0.3 : InpSnMinRiskIn;
   InpSnMaxRisk = b ? (bt == 0 ? 2.0 : 4.0) : InpSnMaxRiskIn;
   InpSnCustOn = b ? false : InpSnCustOnIn;
   InpSmSwing = b ? (bt == 2 ? true : false) : InpSmSwingIn;
   InpSmEq = b ? true : InpSmEqIn;
   InpSmMinF = b ? 0.0 : InpSmMinFIn;
   InpSmExp = b ? 0 : InpSmExpIn;
   InpSmMain = b ? true : InpSmMainIn;
   InpSmInt = b ? false : InpSmIntIn;
   InpSmInn = b ? false : InpSmInnIn;
   InpSmNone = b ? (bt == 0 ? false : bt == 1 ? true : false) : InpSmNoneIn;
   InpSmAft = b ? true : InpSmAftIn;
   InpSmDisc = b ? false : InpSmDiscIn;
   InpSmPct = b ? 50.0 : InpSmPctIn;
   InpSmOld = b ? false : InpSmOldIn;
   InpSmStr = b ? false : InpSmStrIn;
   InpSmSwp = b ? true : InpSmSwpIn;
   InpSmEnt = b ? SME_OB : InpSmEntIn;
   InpSmStp = b ? SMS_OB : InpSmStpIn;
   InpSmBuf = b ? 0.0 : InpSmBufIn;
   InpSmAlt = b ? false : InpSmAltIn;
   InpSmPivK = b ? 1 : InpSmPivKIn;
   InpSmPbBody = b ? false : InpSmPbBodyIn;
   InpSmPbRef = b ? false : InpSmPbRefIn;
   InpSmPbSwp = b ? false : InpSmPbSwpIn;
   InpSmUnit = b ? SMU_PRICE : InpSmUnitIn;
   InpSmHtf = b ? SMH_AUTO : InpSmHtfIn;
}

int OnInit()
{
   BestInputs();
   gGridOn = SetupsUse() == SET_GRID;
   gEA0.gLeg = 0; gEA1.gLeg = 1; gEA2.gLeg = 2;
   if(gGridOn && AccountInfoInteger(ACCOUNT_LOGIN) != 0 && (ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
   {
      string m = "True grid: this account is not a hedging account, so the three legs (VWAP retest, Sniper, SMC order block) cannot hold their own trades. Use a hedging account, or choose 'All three: one trade at a time'.";
      Print(m); Alert(m);
      return INIT_PARAMETERS_INCORRECT;
   }
   int r = gEA0.Init();
   if(r != INIT_SUCCEEDED || !gGridOn) return r;
   r = gEA1.Init();
   if(r != INIT_SUCCEEDED) { gEA0.Deinit(REASON_INITFAILED); return r; }
   r = gEA2.Init();
   if(r != INIT_SUCCEEDED) { gEA0.Deinit(REASON_INITFAILED); gEA1.Deinit(REASON_INITFAILED); return r; }
   Print("True grid: the VWAP retest leg trades with magic ", IntegerToString(gEA0.gMagic), ", the Sniper leg with magic ", IntegerToString(gEA1.gMagic),
         ", the SMC order block leg with magic ", IntegerToString(gEA2.gMagic), ".");
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   gEA0.Deinit(reason);
   if(gGridOn) { gEA1.Deinit(reason); gEA2.Deinit(reason); }
}

void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
{
   gEA0.ChartEvt(id, lparam, dparam, sparam);
   if(gGridOn) { gEA1.ChartEvt(id, lparam, dparam, sparam); gEA2.ChartEvt(id, lparam, dparam, sparam); }
}

void OnTick()
{
   gEA0.Tick();
   if(gGridOn) { gEA1.Tick(); gEA2.Tick(); }
}
//+------------------------------------------------------------------+
