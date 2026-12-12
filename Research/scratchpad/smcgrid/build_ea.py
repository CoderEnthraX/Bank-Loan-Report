"""build_ea.py: AuctionRetestSniperEA.mq5 (v6.3) -> AuctionRetestSniperSmcEA.mq5 (v7.0): the SMC order block setup (leg 2 of the grid).
Every edit is a checked string replacement (each old text must occur exactly as often as stated).
Run: python3 -I build_ea.py [output path]   (default: MetaTrader5/AuctionRetestSniperSmcEA.mq5)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'MetaTrader5'))   # Research/scratchpad/smcgrid -> MetaTrader5
src = open(os.path.join(REPO, 'AuctionRetestSniperEA.mq5'), encoding='utf8').read()
csmc = open(os.path.join(HERE, 'csmc_part.mq5'), encoding='utf8').read()
W = len('//+------------------------------------------------------------------+')


def box(*lines):
    out = []
    for t in lines:
        s = '//| ' + t
        assert len(s) <= W - 2, (len(s), t)
        out.append(s.ljust(W - 1) + '|')
    return '\n'.join(out) + '\n'


EDITS = []


def ed(old, new, n=1):
    EDITS.append((old, new, n))


# A. header
ed('//| AuctionRetestSniperEA.mq5 (v6.1, from AuctionRetestEA.mq5 v5.40) |\n'
   '//| MetaTrader 5 port of the TradingView "Auction Retest" model and  |\n'
   '//| strategy (v3).                                                   |\n',
   box('AuctionRetestSniperSmcEA.mq5 (v7.0, from AuctionRetestSniperEA',
       'v6.3): three setups in one EA - the VWAP retest, the VWAP',
       'Orderflow Sniper and the SMC order block + FVG - one trade at a',
       'time, or the true grid (each setup its own trade, money',
       'management and magic number; hedging account). TradingView twin:',
       'Auction_Retest_Sniper_SMC_Strategy.pine (v7.0).',
       'MetaTrader 5 port of the TradingView "Auction Retest" model and',
       'strategy (v3).'))
ed('//| from the signal\'s entry price (input in RESTART MEMORY).         |\n'
   '//+------------------------------------------------------------------+\n',
   '//| from the signal\'s entry price (input in RESTART MEMORY).         |\n' +
   box('v7.0: SMC ORDER BLOCK + FVG setup (the "SMC Order Block + FVG',
       'Strategy v1.0"): its market structure (main BOS / CHOCH with',
       'sweeps and inducement, internal and inner structure, the higher-',
       'timeframe sweep check) and its order blocks (candle 1 of a',
       '3-candle fair value gap). The setup waits with a limit at the',
       'tradable OB nearest to the close, the stop at the OB\'s far edge',
       '(+ buffer); after the retest window the limit is placed again',
       'while its OB is still the choice. Targets, partials, stop moves,',
       'filters, sizing and loss recovery are the EA\'s, the same for all',
       'three setups. SETUPS: VWAP retest / Sniper / SMC order block /',
       'all three one trade at a time / all three true grid (hedging',
       'account: magic, magic + 1, magic + 2). No strategy presets.') +
   '//+------------------------------------------------------------------+\n')
ed('#property version   "6.30"\n'
   '#property description "VWAP retest and VWAP Orderflow Sniper EA: one trade at a time, or the true grid (each setup its own trade and magic, hedging account)."\n',
   '#property version   "7.00"\n'
   '#property description "VWAP retest, VWAP Orderflow Sniper and SMC order block + FVG EA: one trade at a time, or the true grid (each setup its own trade and magic, hedging account)."\n')

# B. presets: not offered (always Custom); the tables stay
ed('//--- v4.8 STRATEGY PRESET (the top of the inputs): Custom = your settings below; a preset = a tested catalogue strategy (every signal setting,\n'
   '//--- its own hours or kill zone, the 70% partial close of M15-S2 / S4 / S5 and H1-S2 / S4 / S5), only on its own chart timeframe\n',
   '//--- v4.8 STRATEGY PRESETS (tested VWAP retest catalogue strategies). v7.0: this EA does not offer them (it always trades your inputs,\n'
   '//--- "Custom"); the preset tables stay so the engine code is the same as the VWAP retest EA\'s\n')
ed('input group "STRATEGY PRESET"\n'
   'input ENUM_PRESET InpPreset = PRE_CUSTOM; // Strategy preset (only on its own chart timeframe; force-close, risk, recovery stay yours)\n'
   'input bool   InpAddMine  = false;  // Add my filters to the preset (days, news; my hours / kill zones replace its own)\n',
   'const ENUM_PRESET InpPreset = PRE_CUSTOM;   // v7.0: always Custom\n'
   'const bool   InpAddMine  = false;\n')

# C. setups
ed('//--- v6.1 SETUPS: the VWAP retest setup, the VWAP Orderflow Sniper setup, or both (one trade at a time; or the true grid: each setup its own\n'
   '//--- trade, magic and money)\n'
   'enum ENUM_SETUPS { SET_VWAP = 0,   // VWAP retest only\n'
   '                   SET_SN   = 1,   // Sniper only\n'
   '                   SET_ONE  = 2,   // Both: one trade at a time\n'
   '                   SET_GRID = 3 }; // Both: true grid (hedging account; Sniper magic = magic + 1)\n',
   '//--- v6.1 / v7.0 SETUPS: the VWAP retest setup, the VWAP Orderflow Sniper setup, the SMC order block setup, or all three (one trade at a time;\n'
   '//--- or the true grid: each setup its own trade, magic and money)\n'
   'enum ENUM_SETUPS { SET_VWAP = 0,   // VWAP retest only\n'
   '                   SET_SN   = 1,   // Sniper only\n'
   '                   SET_SMC  = 2,   // SMC order block only\n'
   '                   SET_ONE  = 3,   // All three: one trade at a time\n'
   '                   SET_GRID = 4 }; // All three: true grid (hedging account; Sniper magic + 1, SMC magic + 2)\n')
ed('input ENUM_SETUPS InpSetups    = SET_ONE;      // Setups to trade (a strategy preset: VWAP retest only, as tested)\n',
   'input ENUM_SETUPS InpSetups    = SET_GRID;     // Setups to trade (true grid: a hedging account)\n')

# D. SMC inputs (same names, order and defaults as the TradingView strategy's SMC group)
ed('ENUM_SETUPS SetupsUse() { return InpPreset == PRE_CUSTOM ? InpSetups : SET_VWAP; }   // a strategy preset trades the VWAP retest setup only\n',
   'ENUM_SETUPS SetupsUse() { return InpSetups; }   // v7.0: no strategy presets\n'
   '\n'
   '//--- v7.0 SMC ORDER BLOCK + FVG (setup 3): the signal of the "SMC Order Block + FVG Strategy v1.0" (the TradingView strategy\'s SMC inputs).\n'
   '//--- An OB is candle 1 of a 3-candle fair value gap: bullish = a red candle 1 whose high stays below candle 3\'s low (bearish: green, low above\n'
   '//--- candle 3\'s high), candle 3 not inside candle 2, candle 2 not beyond the OB\'s far edge. The setup trades the tradable OB nearest to the\n'
   '//--- close with a limit; an OB counts for a structure (main / internal / inner) when it points the way of that structure\'s last BOS / CHOCH\n'
   '//--- and was formed in the leg that made it\n'
   'enum ENUM_SM_HTF  { SMH_AUTO = 0,   // Auto - next timeframe up\n'
   '                    SMH_M5   = 1,   // 5 minutes\n'
   '                    SMH_M15  = 2,   // 15 minutes\n'
   '                    SMH_H1   = 3,   // 1 hour\n'
   '                    SMH_H4   = 4,   // 4 hours\n'
   '                    SMH_D1   = 5 }; // 1 day\n'
   'enum ENUM_SM_ENT  { SME_OB  = 0,    // OB near edge\n'
   '                    SME_FVG = 1,    // FVG near edge\n'
   '                    SME_MID = 2 };  // FVG 50%\n'
   'enum ENUM_SM_STP  { SMS_OB  = 0,    // OB far edge\n'
   '                    SMS_FVG = 1 };  // FVG far edge\n'
   'enum ENUM_SM_UNIT { SMU_PRICE = 0,  // Price\n'
   '                    SMU_PIPS  = 1,  // Pips\n'
   '                    SMU_PCT   = 2 };// % of price\n'
   'input group "SMC ORDER BLOCK + FVG (setup 3)"\n'
   'input bool   InpSmSwing  = true;    // SMC: OB candle must be a swing (the candle before it: a higher low / lower high too)\n'
   'input bool   InpSmEq     = true;    // SMC: equal lows / highs still count\n'
   'input double InpSmMinF   = 0.0;     // SMC: minimum FVG size (0 = off; in the unit below)\n'
   'input int    InpSmExp    = 0;       // SMC: an untouched OB expires after N candles (0 = never)\n'
   'input bool   InpSmMain   = true;    // SMC: follow main BOS / CHOCH\n'
   'input bool   InpSmInt    = false;   // SMC: follow internal iBOS / iCHOCH\n'
   'input bool   InpSmInn    = false;   // SMC: follow inner nBOS / nCHOCH\n'
   'input bool   InpSmNone   = false;   // SMC: trade every OB WITHOUT market structure (both directions)\n'
   'input bool   InpSmAft    = true;    // SMC: also OBs formed after the BOS / CHOCH candle (same leg)\n'
   'input bool   InpSmDisc   = false;   // SMC: only OBs at or beyond this retracement of the leg\n'
   'input double InpSmPct    = 50.0;    //   ...retracement (%, measured back from the leg\'s extreme)\n'
   'input bool   InpSmOld    = false;   // SMC: only the oldest OB of the leg\n'
   'input bool   InpSmStr    = false;   // SMC: only STRONG BOS / CHOCH (inducement taken first)\n'
   'input bool   InpSmSwp    = true;    // SMC: ignore a BOS / CHOCH that is only a sweep on the higher timeframe\n'
   'input ENUM_SM_HTF InpSmHtf = SMH_AUTO; //   ...higher timeframe (Auto: M1 > M5, M5 > M15, M15 > H1, H1 > H4, H4 > D1)\n'
   'input ENUM_SM_ENT InpSmEnt = SME_OB;   // SMC: OB entry (limit order)\n'
   'input ENUM_SM_STP InpSmStp = SMS_OB;   // SMC: OB stop (TP1 - TP4 are R multiples of it)\n'
   'input ENUM_SM_UNIT InpSmUnit = SMU_PRICE; // SMC: unit of the stop buffer and the minimum FVG size\n'
   'input double InpSmPip    = 0.0;     //   ...pip size (0 = auto: gold 0.1, silver 0.01, forex 0.0001, JPY 0.01, else 10 x tick)\n'
   'input double InpSmBuf    = 0.0;     // SMC: stop buffer beyond the edge\n'
   'input bool   InpSmAlt    = false;   // SMC: alternate rule: a BOS is valid only after the IDM\n'
   'input int    InpSmPivK   = 1;       // SMC: internal pivot strength (candles before the swing; 1 = off, up to 5)\n'
   'input bool   InpSmPbBody = false;   // SMC: pullback rule 1: bodies bigger than their longest wick\n'
   'input bool   InpSmPbRef  = false;   // SMC: pullback rule 2: close beyond the previous BODY (adds rule 1)\n'
   'input bool   InpSmPbSwp  = false;   // SMC: pullback rule 3: two candles once the opposite level is taken\n')

# E. warm-up
ed('input int    InpWarmBars = 3000;   // Bars used to warm up the engine (VWAP / ATR / counters / state)\n',
   'input int    InpWarmBars = 5000;   // Bars used to warm up the engine (VWAP / ATR / counters / SMC structure / state)\n')

# F. the SMC engine class, before the leg class
ed('//=== v6.0 TRUE GRID: the whole EA is one class; a leg = one copy (the grid runs leg 0 = VWAP retest and leg 1 = Sniper) ===\n',
   csmc +
   '//=== v6.0 TRUE GRID: the whole EA is one class; a leg = one copy (the grid runs leg 0 = VWAP retest, leg 1 = Sniper, leg 2 = SMC order block) ===\n')

# G. the leg: members, constructor, reset, engine
ed('   int trSrc;   // v6.1: the setup\'s source: 1 VWAP retest, 2 Sniper\n'
   '   bool gSrcV;\n'
   '   bool gSrcO;   // the setups this engine arms: VWAP retest, Sniper\n'
   '   int gLeg;   // 0 = the VWAP retest leg (or the only one), 1 = the Sniper leg of the true grid\n',
   '   int trSrc;   // v6.1: the setup\'s source: 1 VWAP retest, 2 Sniper, 3 SMC order block (v7.0)\n'
   '   bool gSrcV;\n'
   '   bool gSrcO;\n'
   '   bool gSrcM;   // the setups this engine arms: VWAP retest, Sniper, SMC order block\n'
   '   int gLeg;   // 0 = the VWAP retest leg (or the only one), 1 = the Sniper leg, 2 = the SMC order block leg of the true grid\n'
   '   CSmc smc;   // v7.0: the SMC order block engine; this bar\'s choice: smSig (1 long, -1 short, 0 none), smEnt (entry), smStp (stop)\n'
   '   int smSig;\n'
   '   double smEnt;\n'
   '   double smStp;\n')
ed('   int evCancel;   // 0 none, 1 expired, 2 replaced\n',
   '   int evCancel;   // 0 none, 1 expired, 2 replaced, 3 no order block (SMC)\n')
ed('   gSrcO = false;\n'
   '   gLeg = 0;\n',
   '   gSrcO = false;\n'
   '   gSrcM = false;\n'
   '   gLeg = 0;\n'
   '   smSig = 0;\n'
   '   smEnt = 0;\n'
   '   smStp = 0;\n')
ed('trSkip = 0; trMkt = false; trSrc = 0; SnReset(); lastRes = "-";',
   'trSkip = 0; trMkt = false; trSrc = 0; SnReset(); smc.Reset(); smSig = 0; smEnt = 0; smStp = 0; lastRes = "-";')
# market entry: the VWAP retest setup's entry mode only (the Sniper at its close, trMkt; the SMC setup always a limit)
ed('(trSrc != 2 && gpEntryMode == ENTRY_MARKET)', '(trSrc == 1 && gpEntryMode == ENTRY_MARKET)', 3)
ed('|| trMkt)        // v6.1: a Sniper setup at its signal close enters at market\n',
   '|| trMkt)        // v6.1: a Sniper setup at its signal close enters at market (the entry mode is the VWAP retest\'s)\n')
ed('   if(gSrcO) SnBar(s, t, o, h, l, c, vwap, vwSd, newAnchor); else snSig = 0;   // v6.1: the Sniper on this bar\n',
   '   if(gSrcO) SnBar(s, t, o, h, l, c, vwap, vwSd, newAnchor); else snSig = 0;   // v6.1: the Sniper on this bar\n'
   '   if(gSrcM) smc.Bar(bi, s, smSig, smEnt, smStp); else { smSig = 0; smEnt = 0; smStp = 0; }   // v7.0: the SMC order block engine on this bar\n')
ed('   bool keepArm = gpRearm == REARM_KEEP && ((st == 1 && bullDisp) || (st == -1 && bearDisp));\n',
   '   bool keepArm = gpRearm == REARM_KEEP && trSrc != 3 && ((st == 1 && bullDisp) || (st == -1 && bearDisp));   // v7.0: an SMC setup is replaced\n')
ed('\n   // accuracy of the shown trades (shared Pine STATS block)',
   '   // v7.0 SMC order block setup: a limit at this bar\'s chosen OB (the tradable OB nearest to the close), its stop the OB\'s far edge (+ buffer).\n'
   '   // It follows the choice: a new choice replaces the limit, no OB or a filter cancels it; after the retest window it expires and arms again\n'
   '   // at once while its OB is still chosen (so a limit the EA skipped, e.g. in a news window, is offered again). One trade at a time: it\n'
   '   // never replaces a VWAP retest / Sniper setup (they replace it)\n'
   '   bool smArmed = MathAbs(st) == 1 && trSrc == 3;\n'
   '   if(gSrcM && (st == 0 || smArmed))\n'
   '   {\n'
   '      bool mIsL = smSig == 1; double mD = mIsL ? 1 : -1;\n'
   '      double mRisk = mD * (smEnt - smStp);\n'
   '      bool mOk = canArm && warm && smSig != 0 && mRisk >= TickSize() && RoundTick(smStp) != RoundTick(smEnt);\n'
   '      bool mSame = smArmed && mOk && st == (mIsL ? 1 : -1) && lim == smEnt && stp0 == smStp;\n'
   '      if(smArmed && !mOk)\n'
   '      {\n'
   '         st = 0;\n'
   '         if(!trGhost) evCancel = 3;\n'
   '      }\n'
   '      else if(mOk && !mSame)\n'
   '      {\n'
   '         if(smArmed && !trGhost) evCancel = 2;\n'
   '         st = mIsL ? 1 : -1; armBar = bi; lim = smEnt; stp = smStp; stp0 = smStp; trRisk = mRisk; trHalf = false; trGhost = false; trSkip = 0; trMkt = false; trSrc = 3;\n'
   '         t1 = lim + mD * gpTp1R * mRisk; t2 = lim + mD * gpTp2R * mRisk; t3 = lim + mD * gpTp3R * mRisk; t4 = lim + mD * gpTp4R * mRisk;\n'
   '         tF = gpExitAt == EXIT_TP1 ? t1 : gpExitAt == EXIT_TP2 ? t2 : gpExitAt == EXIT_TP3 ? t3 : t4;\n'
   '         evArm = true; evArmL = mIsL;\n'
   '      }\n'
   '   }\n'
   '\n   // accuracy of the shown trades (shared Pine STATS block)')

# H. table
ed('   TblAdd(SetupsUse() == SET_GRID ? (gLeg == 0 ? "GRID LEG 1: VWAP RETEST" : "GRID LEG 2: SNIPER") : "AUCTION RETEST + SNIPER", "EA v6.3 | " + (SetupsUse() == SET_VWAP ? "VWAP retest only" : SetupsUse() == SET_SN ? "Sniper only" : SetupsUse() == SET_ONE ? "both, one trade at a time" : "true grid, magic " + IntegerToString(gMagic)), white, C\'61,143,214\');\n'
   '   if(InpPreset != PRE_CUSTOM) TblAdd("PRESET", PresetName() + (gpTfOk ? "" : " | needs an " + TfName(gpTf) + " chart") + (InpAddMine ? " | + my filters" : ""), gpTfOk ? posC : negC, cell);\n'
   '   TblAdd("STATE", gStateTxt + (has && trSrc == 2 ? " (Sniper)" : has && trSrc == 1 && gSrcO ? " (VWAP retest)" : ""), white,',
   '   TblAdd(SetupsUse() == SET_GRID ? (gLeg == 0 ? "GRID LEG 1: VWAP RETEST" : gLeg == 1 ? "GRID LEG 2: SNIPER" : "GRID LEG 3: SMC ORDER BLOCK") : "AUCTION RETEST + SNIPER + SMC", "EA v7.0 | " + (SetupsUse() == SET_VWAP ? "VWAP retest only" : SetupsUse() == SET_SN ? "Sniper only" : SetupsUse() == SET_SMC ? "SMC order block only" : SetupsUse() == SET_ONE ? "all three, one trade at a time" : "true grid, magic " + IntegerToString(gMagic)), white, C\'61,143,214\');\n'
   '   TblAdd("STATE", gStateTxt + (has && trSrc == 2 ? " (Sniper)" : has && trSrc == 3 ? " (SMC order block)" : has && trSrc == 1 && (gSrcO || gSrcM) ? " (VWAP retest)" : ""), white,')
ed('   if(gLeg == 1) right = !right;                        // v6.1 true grid: the Sniper leg\'s table on the other side\n',
   '   if(gLeg == 1) right = !right;                        // v6.1 true grid: the Sniper leg\'s table on the other side\n'
   '   if(gLeg == 2) bottom = !bottom;                      // v7.0: the SMC leg\'s table on the first leg\'s side, at the other end\n')

# I. start
ed('   gMagic = InpMagic + gLeg; gPfx = gLeg == 0 ? "ARM_" : "ARN_";   // v6.1: the leg\'s magic number and chart objects\n',
   '   gMagic = InpMagic + gLeg; gPfx = gLeg == 0 ? "ARM_" : gLeg == 1 ? "ARN_" : "ARO_";   // v6.1: the leg\'s magic number and chart objects\n')
ed('   gSrcV = SetupsUse() == SET_GRID ? gLeg == 0 : SetupsUse() != SET_SN;   // v6.1: the setups this engine arms\n'
   '   gSrcO = SetupsUse() == SET_GRID ? gLeg == 1 : SetupsUse() != SET_VWAP;\n',
   '   gSrcV = SetupsUse() == SET_GRID ? gLeg == 0 : (SetupsUse() == SET_VWAP || SetupsUse() == SET_ONE);   // v6.1 / v7.0: the setups this engine arms\n'
   '   gSrcO = SetupsUse() == SET_GRID ? gLeg == 1 : (SetupsUse() == SET_SN || SetupsUse() == SET_ONE);\n'
   '   gSrcM = SetupsUse() == SET_GRID ? gLeg == 2 : (SetupsUse() == SET_SMC || SetupsUse() == SET_ONE);\n'
   '   smc.Init();                                           // v7.0: the SMC settings (tick, pip, higher timeframe) before the reset and warm-up\n')
ed('   { Print("Sniper: aggression ratio 1 or more, the lengths 1 - 200 (volume average and absorption lookback 2 - 200), expiry 1 or more, divergence 1 - 100 %, wick 10 - 90 %, body 0 - 100 %, the zone width 0.05 ATR or more, the stop values above 0 and the offset 0 or more."); return INIT_PARAMETERS_INCORRECT; }\n',
   '   { Print("Sniper: aggression ratio 1 or more, the lengths 1 - 200 (volume average and absorption lookback 2 - 200), expiry 1 or more, divergence 1 - 100 %, wick 10 - 90 %, body 0 - 100 %, the zone width 0.05 ATR or more, the stop values above 0 and the offset 0 or more."); return INIT_PARAMETERS_INCORRECT; }\n'
   '   if(InpSmMinF < 0 || InpSmExp < 0 || InpSmPct < 0 || InpSmPct > 100 || InpSmPip < 0 || InpSmBuf < 0 || InpSmPivK < 1 || InpSmPivK > 5)\n'
   '   { Print("SMC: the minimum FVG size, the expiry, the pip size and the stop buffer 0 or more, the retracement 0 - 100 %, the internal pivot strength 1 - 5."); return INIT_PARAMETERS_INCORRECT; }\n')

# J. the event handlers: leg 2
ed('//=== v6.1 the event handlers: leg 0 always; with the true grid also leg 1 (the Sniper setup, magic + 1) ===\n'
   'CLeg gEA0;\n'
   'CLeg gEA1;\n',
   '//=== v6.1 the event handlers: leg 0 always; with the true grid also leg 1 (the Sniper setup, magic + 1) and leg 2 (v7.0: the SMC order block\n'
   '//=== setup, magic + 2) ===\n'
   'CLeg gEA0;\n'
   'CLeg gEA1;\n'
   'CLeg gEA2;\n')
ed('   gEA0.gLeg = 0; gEA1.gLeg = 1;\n', '   gEA0.gLeg = 0; gEA1.gLeg = 1; gEA2.gLeg = 2;\n')
ed('"True grid: this account is not a hedging account, so the VWAP retest leg and the Sniper leg cannot hold their own trades. Use a hedging account, or choose \'Both: one trade at a time\'."',
   '"True grid: this account is not a hedging account, so the three legs (VWAP retest, Sniper, SMC order block) cannot hold their own trades. Use a hedging account, or choose \'All three: one trade at a time\'."')
ed('   if(r != INIT_SUCCEEDED) { gEA0.Deinit(REASON_INITFAILED); return r; }\n'
   '   Print("True grid: the VWAP retest leg trades with magic ", IntegerToString(gEA0.gMagic), ", the Sniper leg with magic ", IntegerToString(gEA1.gMagic), ".");\n',
   '   if(r != INIT_SUCCEEDED) { gEA0.Deinit(REASON_INITFAILED); return r; }\n'
   '   r = gEA2.Init();\n'
   '   if(r != INIT_SUCCEEDED) { gEA0.Deinit(REASON_INITFAILED); gEA1.Deinit(REASON_INITFAILED); return r; }\n'
   '   Print("True grid: the VWAP retest leg trades with magic ", IntegerToString(gEA0.gMagic), ", the Sniper leg with magic ", IntegerToString(gEA1.gMagic),\n'
   '         ", the SMC order block leg with magic ", IntegerToString(gEA2.gMagic), ".");\n')
ed('   if(gGridOn) gEA1.Deinit(reason);\n', '   if(gGridOn) { gEA1.Deinit(reason); gEA2.Deinit(reason); }\n')
ed('   if(gGridOn) gEA1.ChartEvt(id, lparam, dparam, sparam);\n', '   if(gGridOn) { gEA1.ChartEvt(id, lparam, dparam, sparam); gEA2.ChartEvt(id, lparam, dparam, sparam); }\n')
ed('   if(gGridOn) gEA1.Tick();\n', '   if(gGridOn) { gEA1.Tick(); gEA2.Tick(); }\n')

out = src
for old, new, n in EDITS:
    c = out.count(old)
    assert c == n, (c, n, old[:120])
    out = out.replace(old, new)
dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, 'AuctionRetestSniperSmcEA.mq5')   # optional output path
open(dst, 'w', encoding='utf8', newline='\n').write(out)
print('wrote', dst, out.count('\n'), 'lines,', len(EDITS), 'edits')
