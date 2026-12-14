# part 2 of build_ea.py (exec'd in its namespace): the engine, the leg set-up and the texts
# ---------------------------------------------------------------- ProcessBar
pi0 = s.index('// Port of the shared Pine ENGINE block.')
pb0 = s.index('void CLeg::ProcessBar(int s)')
pb1 = s.index('\n}\n', pb0) + 3
old = s[pb0:pb1]
st1 = old[old.index('   double exitR = ExitR();'):old.index('   // 2. armed setup:')]
st2 = old[old.index('   // 2. armed setup:'):old.index('   if(gSrcO) SnBar(')]
a = '      bool touched = (trSrc == 1 && gpEntryMode == ENTRY_MARKET) || trMkt ? true : (isL ? l <= lim + mt * 0.001 : h >= lim - mt * 0.001);'
assert st2.count(a) == 1
st2 = st2.replace(a, '      bool touched = trMkt ? true : (isL ? l <= lim + mt * 0.001 : h >= lim - mt * 0.001);')
a = '      else if(bi - armBar >= gpRetestBars)'
assert st2.count(a) == 1
st2 = st2.replace(a, '      else if(bi - armBar >= trWin)                    // the setup\'s window: its zone timeframe\'s candles in chart bars')
st2 = st2.replace('   // 2. armed setup: fill (limit touch, or the next bar for market entries) or expiry', '   // 2. armed setup: fill (limit touch) or expiry')
stats = old[old.index('   // accuracy of the shown trades (shared Pine STATS block)'):]
assert stats.endswith('}\n')

NEW_PB = r'''// Port of the ENGINE block of Strong_OB_FVG_Grid_Strategy.pine (the framework of the Auction Retest strategy). Every step is in
// the same order as in Pine.
void CLeg::ProcessBar(int s)
{
   bi++;
   evArm = false; evArmL = false; evFill = false; evFillL = false; evExit = false; evWin = false; evMove = false; evTp = false; evRes = 0; evCancel = 0;
   evSalv = false; evTrig = 0;
   datetime t = iTime(_Symbol, _Period, s);
   double o = Op(s), h = Hi(s), l = Lo(s), c = Cl(s);
   gLastDone = t;

   // new day (the broker's server date)
   int key = DayKey(t);
   bool newDay = (lastDayKey == -1) || (key != lastDayKey);
   lastDayKey = key;
   gNewDay = newDay;

   // ATR (Wilder RMA, like ta.atr: the first value is the SMA of the first N true ranges); atrP = the previous bar's (atr[1])
   double atrP = atrV;
   bool   haveAtrP = atrN >= gpAtrLen;
   double pc = Cl(s + 1);
   double tr = bi == 0 ? h - l : MathMax(h - l, MathMax(MathAbs(h - pc), MathAbs(l - pc)));
   if(atrN < gpAtrLen) { atrSum += tr; atrN++; atrV = atrN == gpAtrLen ? atrSum / gpAtrLen : 0; }
   else atrV = (atrV * (gpAtrLen - 1) + tr) / gpAtrLen;
   double atr = atrV;
   bool   haveAtr = atrN >= gpAtrLen;
   bool   warm = bi >= 3 && haveAtr;

   // session counters (the leg's day)
   if(newDay) { dayFills = 0; dayW = 0; dayL = 0; dayR = 0; dayRiskR = 0; lossDirBlk = 0; }

''' + st1 + st2 + r'''   // the strong order block engine on this bar: new zones, taps, the displacement FVG, the filters
   SobBar(s, t, h, l, c, atrP, haveAtrP);
   // 3. arm the leg's setup: a limit at the FVG edge, the stop at the zone's far edge; a newer signal replaces a waiting limit;
   // never while the leg's trade is live
   bool cooled = lastExit < 0 || bi - lastExit >= MathMax(gpCooldown, 1);
   bool dayOpen = gpDayStopR <= 0 || dayRiskR > -gpDayStopR;
   datetime ut = UserTime(t);
   int dw = DowOf(ut);
   gDayOk = !gpDayOn || (dw == 1 && InpMon) || (dw == 2 && InpTue) || (dw == 3 && InpWed) || (dw == 4 && InpThu) || (dw == 5 && InpFri) || (dw == 6 && InpSat) || (dw == 0 && InpSun);
   int cur = MinOfDay(ut), a0 = gpStartH * 60 + gpStartM, b0 = gpEndH * 60 + gpEndM;
   gHourOk = !gpHoursOn || (a0 < b0 ? (cur >= a0 && cur < b0) : (cur >= a0 || cur < b0));
   datetime utcT = UtcTime(t);
   int kzM = MinOfDay(utcT + 19800);   // Indian Standard Time = UTC + 5:30
   // the times are the summer times: London / London close move 1 hour later in London winter time, New York in New York winter time
   int lonSh = gpKzAuto && !UkSummer(utcT) ? 60 : 0, nySh = gpKzAuto && !NySummer(utcT) ? 60 : 0;
   gKzOk = !gpKzOn || (gpKzAsia && InKz(kzM, 330, 570, 0)) || (gpKzLon && InKz(kzM, 690, 870, lonSh)) || (gpKzNy && InKz(kzM, 990, 1170, nySh)) || (gpKzLc && InKz(kzM, 1170, 1290, lonSh));
   bool canArm = warm && gDayOk && gHourOk && gKzOk && MathAbs(st) != 2 && cooled && dayFills < gpMaxFills && dayOpen && atr > 0;
   if(canArm && sbSig != 0)
   {
      bool zIsL = sbSig == 1; double zD = zIsL ? 1 : -1;
      double zRisk = zD * (sbEnt - sbStp);
      if(zRisk >= TickSize() && RoundTick(sbStp) != RoundTick(sbEnt))
      {
         if(MathAbs(st) == 1 && !trGhost) evCancel = 2;
         st = zIsL ? 1 : -1; armBar = bi; lim = sbEnt; stp = sbStp; stp0 = sbStp; trRisk = zRisk; trHalf = false; trGhost = false; trMkt = false; trSrc = sbZi[sbK] + 1; trWin = sbWin[sbK];
         t1 = lim + zD * gpTp1R * zRisk; t2 = lim + zD * gpTp2R * zRisk; t3 = lim + zD * gpTp3R * zRisk; t4 = lim + zD * gpTp4R * zRisk;
         tF = gpExitAt == EXIT_TP1 ? t1 : gpExitAt == EXIT_TP2 ? t2 : gpExitAt == EXIT_TP3 ? t3 : t4;
         evArm = true; evArmL = zIsL;
      }
   }

''' + stats

SOB = r'''//=== STRONG ORDER BLOCK + FVG engine (same as the TradingView file) ==================================================
//--- a zone timeframe index: 0 1m, 1 3m, 2 5m, 3 15m, 4 30m, 5 1h, 6 2h, 7 4h, 8 the chart's own
ENUM_TIMEFRAMES ZoneTf(int zi)
{
   return zi == 0 ? PERIOD_M1 : zi == 1 ? PERIOD_M3 : zi == 2 ? PERIOD_M5 : zi == 3 ? PERIOD_M15 : zi == 4 ? PERIOD_M30 :
          zi == 5 ? PERIOD_H1 : zi == 6 ? PERIOD_H2 : zi == 7 ? PERIOD_H4 : (ENUM_TIMEFRAMES)_Period;
}
string ZoneName(int zi)
{
   return zi == 0 ? "1m" : zi == 1 ? "3m" : zi == 2 ? "5m" : zi == 3 ? "15m" : zi == 4 ? "30m" : zi == 5 ? "1h" : zi == 6 ? "2h" : zi == 7 ? "4h" : "chart";
}
//--- the leg's zone timeframes (gZm), their windows and filters (from the timeframe's seconds: 1h and 4h have their own researched set,
//--- every other timeframe the 5m / 15m set; chart-timeframe zones use the set of the chart's timeframe)
void CLeg::SbSetup()
{
   sbN = 0;
   bool fRes = InpFltMode == SBF_RES, fCus = InpFltMode == SBF_CUS;
   for(int zi = 0; zi < 9; zi++)
   {
      if(((gZm >> zi) & 1) == 0) continue;
      int j = sbN;
      sbZi[j] = zi;
      sbTf[j] = ZoneTf(zi);
      sbSec[j] = PeriodSeconds(sbTf[j]);
      sbWin[j] = (int)MathMax(1, MathRound(InpWinOb * sbSec[j] / PeriodSeconds(_Period)));
      int rk = sbSec[j] == 3600 ? 2 : sbSec[j] == 14400 ? 3 : 0;
      sbFoe[j] = fRes ? rk == 2 : fCus && InpCObE;
      sbFst[j] = fRes ? rk != 2 : fCus && InpCObStk;
      sbFen[j] = fRes ? rk != 2 : fCus && InpCEnE;
      sbFc3[j] = fRes ? rk == 2 : fCus && InpCC3;
      sbFdm[j] = fRes ? (rk == 3 ? 0.0 : 1.6) : fCus ? InpCDispMx : 0.0;
      sbN++;
   }
}
//--- zone timeframe j's EMAs up to the candle opening at c3t (closed); the first call starts 1,500 candles before it (like a long
//--- TradingView history); each EMA starts from the average of its first N closes (ta.ema)
void CLeg::SbEmaTo(int j, datetime c3t)
{
   ENUM_TIMEFRAMES tf = sbTf[j];
   int sh = iBarShift(_Symbol, tf, c3t, false);
   if(sh < 0) return;
   int from = sh;
   if(sbET[j] == 0) from = (int)MathMin(sh + 1500, iBars(_Symbol, tf) - 1);
   else
   {
      int p = iBarShift(_Symbol, tf, sbET[j], false);
      if(p < 0) return;
      from = p - 1;
   }
   int len[4];
   len[0] = InpELen1; len[1] = InpELen2; len[2] = InpELen3; len[3] = InpELen4;
   for(int k = from; k >= sh; k--)
   {
      double v = iClose(_Symbol, tf, k);
      if(v <= 0) continue;
      for(int q = 0; q < 4; q++)
      {
         int e = j * 4 + q;
         if(sbEN[j] < len[q]) { sbES[e] += v; if(sbEN[j] + 1 == len[q]) sbE[e] = sbES[e] / len[q]; }
         else sbE[e] += 2.0 / (len[q] + 1) * (v - sbE[e]);
      }
      sbEN[j]++;
   }
   if(from >= sh) sbET[j] = iTime(_Symbol, tf, sh);
}
//--- the chart's slow EMA: one more close
void CLeg::SbCEFold(double v)
{
   if(sbCEN < InpELen4) { sbCES += v; if(sbCEN + 1 == InpELen4) sbCE = sbCES / InpELen4; }
   else sbCE += 2.0 / (InpELen4 + 1) * (v - sbCE);
   sbCEN++;
}
//--- zone timeframe j's EMAs stacked: 1 fast > 2 > 3 > slow, -1 the other way, 0 neither (or not ready)
int CLeg::SbStack(int j)
{
   if(sbEN[j] < MathMax(MathMax(InpELen1, InpELen2), MathMax(InpELen3, InpELen4))) return 0;
   int e = j * 4;
   if(sbE[e] > sbE[e + 1] && sbE[e + 1] > sbE[e + 2] && sbE[e + 2] > sbE[e + 3]) return 1;
   if(sbE[e] < sbE[e + 1] && sbE[e + 1] < sbE[e + 2] && sbE[e + 2] < sbE[e + 3]) return -1;
   return 0;
}
//--- a new zone of timeframe j (and its rectangle); that timeframe's oldest live zone goes when it has more than the limit
void CLeg::SbNew(int j, int d, double top, double bot, datetime t1c, datetime c3t, bool c3w, datetime tNow)
{
   int n = ArraySize(sbZ);
   ArrayResize(sbZ, n + 1);
   sbZ[n].k = j; sbZ[n].dir = d; sbZ[n].top = top; sbZ[n].bot = bot; sbZ[n].tEnd = (datetime)((long)c3t + (long)(InpMaxAge + 1) * sbSec[j]);
   sbZ[n].tap = -1; sbZ[n].winEnd = 0; sbZ[n].c3w = c3w; sbZ[n].bx = "";
   if(InpZoneShow && gCanDraw)
   {
      sbBoxSeq++;
      string nm = (gPfx + "Z") + IntegerToString(sbBoxSeq);
      datetime te = tNow + PeriodSeconds(_Period);
      if(ObjectCreate(0, nm, OBJ_RECTANGLE, 0, t1c, top, te, bot))
      {
         ObjectSetInteger(0, nm, OBJPROP_COLOR, d == 1 ? InpZoneBull : InpZoneBear);
         ObjectSetInteger(0, nm, OBJPROP_FILL, true);
         ObjectSetInteger(0, nm, OBJPROP_BACK, true);
         ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
         ObjectSetInteger(0, nm, OBJPROP_HIDDEN, true);
         ObjectSetString(0, nm, OBJPROP_TOOLTIP, (d == 1 ? "Bullish " : "Bearish ") + TfName((int)sbTf[j]) + " strong order block " + DoubleToString(bot, _Digits) + " - " + DoubleToString(top, _Digits));
         sbZ[n].bx = nm;
      }
   }
   int live = 0, first = -1;
   for(int i = 0; i <= n; i++)
      if(sbZ[i].k == j) { live++; if(first < 0) first = i; }
   if(live > InpMaxLive && first >= 0) SbEnd(first, tNow);
}
//--- a zone ends: its rectangle stops at this bar (kept) or goes
void CLeg::SbEnd(int i, datetime tNow)
{
   int n = ArraySize(sbZ);
   if(i < 0 || i >= n) return;
   if(sbZ[i].bx != "")
   {
      if(InpZoneKeep) ObjectMove(0, sbZ[i].bx, 1, tNow, sbZ[i].bot);
      else ObjectDelete(0, sbZ[i].bx);
   }
   for(int k = i; k < n - 1; k++) sbZ[k] = sbZ[k + 1];
   ArrayResize(sbZ, n - 1);
}
//--- one closed chart bar (shift s, open time t): for each zone timeframe (lowest first) a new candle makes a zone from its last three
//--- CLOSED candles (no look-ahead: the candle holding this bar is still open); then every live zone, newest first: life, tap, the close
//--- beyond it, the displacement FVG (candle 1 = 2 bars back, candle 2 = 1 bar back, candle 3 = this bar) and its timeframe's filters.
//--- The newest zone's setup that passes is this bar's signal (sbSig, sbEnt, sbStp, sbK); a zone with a setup ends (passed or not)
void CLeg::SobBar(int s, datetime t, double h, double l, double c, double atrP, bool haveAtrP)
{
   sbSig = 0; sbEnt = 0; sbStp = 0; sbK = -1;
   SbCEFold(c);
   for(int j = 0; j < sbN; j++)
   {
      ENUM_TIMEFRAMES tf = sbTf[j];
      int hs = iBarShift(_Symbol, tf, t, false);
      if(hs < 0) continue;
      datetime c3t = iTime(_Symbol, tf, hs + 1);
      if(c3t > 0 && c3t != sbC3T[j] && iTime(_Symbol, tf, hs + 3) > 0)
      {
         sbC3T[j] = c3t;
         SbEmaTo(j, c3t);
         double o1 = iOpen(_Symbol, tf, hs + 3), c1 = iClose(_Symbol, tf, hs + 3), h1 = iHigh(_Symbol, tf, hs + 3), l1 = iLow(_Symbol, tf, hs + 3);
         double h2 = iHigh(_Symbol, tf, hs + 2), l2 = iLow(_Symbol, tf, hs + 2);
         double o3 = iOpen(_Symbol, tf, hs + 1), c3 = iClose(_Symbol, tf, hs + 1), h3 = iHigh(_Symbol, tf, hs + 1), l3 = iLow(_Symbol, tf, hs + 1);
         bool bu = c1 < o1 && l2 >= l1 && h3 > h2;
         bool be = c1 > o1 && h2 <= h1 && l3 < l2;
         if(bu || be) SbNew(j, bu ? 1 : -1, h1, l1, iTime(_Symbol, tf, hs + 3), c3t, bu ? c3 > o3 : c3 < o3, t);
      }
   }
   int n = ArraySize(sbZ);
   if(n == 0) return;
   double rngB = Hi(s + 1) - Lo(s + 1);
   bool dispOk = haveAtrP && rngB > 0 && MathAbs(Cl(s + 1) - Op(s + 1)) >= InpBodyMin / 100.0 * rngB && rngB >= InpDispMin * atrP;
   bool fvgUp = dispOk && l > Hi(s + 2) && Cl(s + 1) > Op(s + 1);
   bool fvgDn = dispOk && h < Lo(s + 2) && Cl(s + 1) < Op(s + 1);
   double lo12 = MathMin(Lo(s + 2), Lo(s + 1)), hi12 = MathMax(Hi(s + 2), Hi(s + 1));
   bool cOk = sbCEN >= InpELen4;
   for(int i = n - 1; i >= 0; i--)
   {
      bool rm = false;
      int d = sbZ[i].dir, k = sbZ[i].k;
      if(sbZ[i].tap < 0)
      {
         if(t >= sbZ[i].tEnd) rm = true;
         else if(d == 1 ? l <= sbZ[i].top : h >= sbZ[i].bot) { sbZ[i].tap = bi; sbZ[i].winEnd = bi + sbWin[k]; }
      }
      if(!rm && sbZ[i].tap >= 0)
      {
         if(d == 1 ? c < sbZ[i].bot : c > sbZ[i].top) rm = true;
         else
         {
            bool setup = bi - 1 >= sbZ[i].tap && (d == 1 ? fvgUp && lo12 <= sbZ[i].top && MathMin(lo12, l) > sbZ[i].bot
                                                         : fvgDn && hi12 >= sbZ[i].bot && MathMax(hi12, h) < sbZ[i].top);
            if(setup)
            {
               bool eOk = sbEN[k] >= InpELen4;
               bool pass = (d == 1 ? InpAllowLong : InpAllowShort) && (!sbFoe[k] || (eOk && d * (c - sbE[k * 4 + 3]) > 0)) && (!sbFst[k] || SbStack(k) == d) &&
                           (!sbFen[k] || (cOk && d * (c - sbCE) > 0)) && (!sbFc3[k] || sbZ[i].c3w) && (sbFdm[k] <= 0 || rngB < sbFdm[k] * atrP);
               sbSigN++;
               if(pass)
               {
                  sbPassN++;
                  if(sbSig == 0) { sbSig = d; sbEnt = d == 1 ? l : h; sbStp = d == 1 ? sbZ[i].bot : sbZ[i].top; sbK = k; }
               }
               rm = true;
            }
            else if(bi >= sbZ[i].winEnd) rm = true;
         }
      }
      if(rm) SbEnd(i, t);
   }
   if(InpZoneShow && gCanDraw)                          // the live zones reach this bar
      for(int i = ArraySize(sbZ) - 1; i >= 0; i--)
         if(sbZ[i].bx != "") ObjectMove(0, sbZ[i].bx, 1, t + PeriodSeconds(_Period), sbZ[i].bot);
}

'''
s = s[:pi0] + SOB + NEW_PB + s[pb1:]

# ---------------------------------------------------------------- inputs copy (no presets)
func('void CLeg::PresetApply()', r'''//--- the values the engine uses (the gp* copies of the inputs, as in the Auction Retest EA)
void CLeg::InputsApply()
{
   gpCooldown = InpCooldown; gpMaxFills = InpMaxFills; gpDayStopR = InpDayStopR; gpFillBarStopR = InpFillBarStopR; gpAtrLen = InpAtrLen;
   gpAllowLong = InpAllowLong; gpAllowShort = InpAllowShort;
   gpTp1R = InpTp1R; gpTp2R = InpTp2R; gpTp3R = InpTp3R; gpTp4R = InpTp4R; gpExitAt = InpExitAt;
   gpMv1On = InpMv1On; gpMv1R = InpMv1R; gpMv2On = InpMv2On; gpMv2R = InpMv2R; gpMv3On = InpMv3On; gpMv3R = InpMv3R;
   gpDayOn = InpDayOn; gpHoursOn = InpHoursOn; gpStartH = InpStartH; gpStartM = InpStartM; gpEndH = InpEndH; gpEndM = InpEndM;
   gpKzOn = InpKzOn; gpKzAsia = InpKzAsia; gpKzLon = InpKzLon; gpKzNy = InpKzNy; gpKzLc = InpKzLc; gpKzAuto = InpKzAuto; gpKzShift = (int)InpKzShift;
   gpDNewsOn = InpDNewsOn; gpN1On = InpN1On; gpN2On = InpN2On; gpN3On = InpN3On; gpN4On = InpN4On; gpN5On = InpN5On;
   gpP1 = InpP1; gpP2 = InpP2; gpP3 = InpP3;
}
''')
func('string CLeg::PresetName()')
i = s.index('//--- v4.8: the values the EA uses: the inputs (Custom) or the preset')
s = s[:i] + s[s.index('\n', i) + 1:]
func('string CLeg::FltTxt()') if 'string CLeg::FltTxt()\n{' in s else rep(
    'string CLeg::FltTxt() { return IntegerToString(ghW + ghL) + " skipped | would have been " + IntegerToString(ghW) + "W/" + IntegerToString(ghL) + "L | " + SgnR(ghR); }\n', '')

# ---------------------------------------------------------------- the slow EMA line (the VWAP line's code)
rep('''//--- the VWAP line: the engine's VWAP of this bar (vwHist[0], same anchor, source and volume as the signals), one segment from the previous
//--- bar, for the last gVwN bars (live: the segment that falls out of the window is removed); like the TradingView indicator's VWAP plot''',
    '''//--- the chart's slow EMA line (the EMA filter's), one segment from the previous bar, for the last gVwN bars (live: the segment that
//--- falls out of the window is removed); like the TradingView strategy's EMA plot''')
rep('   double v = ArraySize(vwHist) > 0 ? vwHist[0] : 0;\n   if(InpVwapShow && gCanDraw', '   double v = sbCEN >= InpELen4 ? sbCE : 0;\n   if(InpEmaShow && gCanDraw')
rep('      ObjectSetInteger(0, nm, OBJPROP_COLOR, InpVwapColor);\n      ObjectSetInteger(0, nm, OBJPROP_WIDTH, (int)MathMax(1, MathMin(5, InpVwapWidth)));',
    '      ObjectSetInteger(0, nm, OBJPROP_COLOR, InpEmaColor);\n      ObjectSetInteger(0, nm, OBJPROP_WIDTH, (int)MathMax(1, MathMin(5, InpEmaWidth)));')
rep('"VWAP " + DoubleToString(v, _Digits)', '"EMA " + IntegerToString(InpELen4) + " " + DoubleToString(v, _Digits)')
rep('   VwDraw(bt);                                          // v4.4: the VWAP line (its own switch, also with the markings off)',
    '   VwDraw(bt);                                          // the slow EMA line (its own switch, also with the markings off)')
rep('bt + PeriodSeconds() * gpRetestBars, lim', 'bt + PeriodSeconds() * trWin, lim')

# ---------------------------------------------------------------- state text and table
rep('''   string why = trSkip == 1 ? "TOO FAR FROM VWAP" : (trSkip == 2 ? "CHOPPY VWAP SESSION" : (trSkip == 3 ? "1H EMA20 TOO FAST" : (trSkip == 4 ? "TOO CLOSE TO VWAP" :
                (trSkip == 5 ? "BEYOND MAX VWAP DISTANCE" : (trSkip == 6 ? "STOP BEYOND VWAP" : (trSkip == 7 ? "VWAP TOUCHED RECENTLY" : "ENTRY TOO CLOSE TO VWAP"))))));
   string s = st != 0 && trGhost ? "SKIPPED (" + why + ")" : st == 2''', '   string s = st == 2')
rep('   if(!gpTfOk) s = "WRONG CHART: " + TfName(gpTf) + " PRESET, NO TRADES";\n', '')
i = s.index('   TblAdd(SetupsUse() == SET_GRID ?')
j = s.index('\n', s.index('   TblAdd("STATE"', i)) + 1
s = s[:i] + r'''   string zn = "";
   for(int j = 0; j < sbN; j++) zn += (j > 0 ? " + " : "") + (sbZi[j] == 8 ? TfName((int)_Period) + " (chart)" : ZoneName(sbZi[j]));
   TblAdd(InpMode == SBM_GRID ? "GRID LEG " + IntegerToString(gLeg + 1) + ": " + zn + " ZONES" : InpMode == SBM_OTA ? "STRONG OB + FVG: ONE AT A TIME" : "STRONG ORDER BLOCK + FVG",
          "EA v1.1 | " + zn + " zones on " + TfName((int)_Period) + " | magic " + IntegerToString(gMagic), white, C'61,143,214');
   TblAdd("STATE", gStateTxt, white, act ? (st == 2 ? C'76,175,80' : C'242,54,69') : (armed ? C'255,152,0' : C'93,96,107'));
   TblAdd("ZONES | SETUPS | PASSED FILTERS", IntegerToString(ArraySize(sbZ)) + " live | " + IntegerToString(sbSigN) + " | " + IntegerToString(sbPassN) +
          (InpFltMode == SBF_OFF ? " (filters off)" : InpFltMode == SBF_CUS ? " (custom filters)" : " (researched filters)"), white, cell);
''' + s[j:]
rep('   if(gpNoChase || gpChopOn || gpEmaOn || gpMinVwOn || gpMaxVwOn || gpStopVwOn || gpTouchVwOn || gpEntVwOn) TblAdd("SKIPPED BY FILTERS", FltTxt(), ghR <= 0 ? posC : negC, cell);\n', '')
rep('   if(gLeg == 1) right = !right;                        // v6.1 true grid: the Sniper leg\'s table on the other side\n   if(gLeg == 2) bottom = !bottom;                      // v7.0: the SMC leg\'s table on the first leg\'s side, at the other end\n',
    '   if(gLeg == 1) right = !right;                        // grid: the second leg\'s table on the other side\n   if(gLeg == 2) bottom = !bottom;                      // the third leg\'s table on the first leg\'s side, at the other end\n')

# ---------------------------------------------------------------- execution: the setups never enter at market
rep('   else if((trSrc == 1 && gpEntryMode == ENTRY_MARKET) || trMkt)', '   else if(trMkt)')
rep('   if((trSrc == 1 && gpEntryMode == ENTRY_MARKET) || trMkt) return HgMarket(v);', '   if(trMkt) return HgMarket(v);')
s = s.replace('"ARM"', '"SOB"')
rep('Print("ARM entry skipped after a restart', 'Print("SOB entry skipped after a restart')
rep('Print("ARM order failed: "', 'Print("SOB order failed: "')
rep('Print("ARM entry skipped: the price', 'Print("SOB entry skipped: the price')
rep('Print("ARM entry failed: "', 'Print("SOB entry failed: "')

# ---------------------------------------------------------------- reset
rep('   bi = -1; cumPV = 0; cumPV2 = 0; cumW = 0; cumP = 0; cumP2 = 0; cumN = 0; vwBars = 0; sessN = 0; ArrayResize(vwHist, 0);\n   atrV = 0; atrN = 0; atrSum = 0; lastDayKey = -1; lastAnchorKey = -1; gLastDone = 0;\n',
    '   bi = -1;\n   atrV = 0; atrN = 0; atrSum = 0; lastDayKey = -1; gLastDone = 0;\n')
rep('   bullN = 0; bearN = 0; prevNet = 0; havePrev = false;\n   sesO = 0; sesH = 0; sesL = 0; pdH = 0; pdL = 0; haveSes = false; havePd = false;\n', '')
rep('   trSkip = 0; trMkt = false; trSrc = 0; SnReset(); smc.Reset(); smSig = 0; smEnt = 0; smStp = 0; lastRes = "-";',
    '   trMkt = false; trSrc = 0; lastRes = "-";')
rep('   vxSide = 0; vxN = 0; tchL = 1000000; tchS = 1000000; hK = -1; hC = 0; hSum = 0; hNum = 0; ArrayInitialize(hE, 0.0);\n',
    '   ArrayResize(sbZ, 0); ArrayInitialize(sbE, 0.0); ArrayInitialize(sbES, 0.0); sbCE = 0; sbCES = 0; sbCEN = 0;\n'
    '   for(int j = 0; j < 9; j++) { sbC3T[j] = 0; sbEN[j] = 0; sbET[j] = 0; }\n'
    '   sbSig = 0; sbEnt = 0; sbStp = 0; sbK = -1; trWin = 1; sbSigN = 0; sbPassN = 0;\n')

# ---------------------------------------------------------------- Init
rep('''   gMagic = InpMagic + gLeg; gPfx = gLeg == 0 ? "ARM_" : gLeg == 1 ? "ARN_" : "ARO_";   // v6.1: the leg's magic number and chart objects''',
    '''   gMagic = InpMagic + gMagOff; gPfx = "SOB" + IntegerToString(gMagOff) + "_";   // the leg's magic number and chart objects''')
rep('''   PresetApply();                                        // v4.8: the preset's values (or the inputs) before anything uses them
   gSrcV = SetupsUse() == SET_GRID ? gLeg == 0 : (SetupsUse() == SET_VWAP || SetupsUse() == SET_ONE);   // v6.1 / v7.0: the setups this engine arms
   gSrcO = SetupsUse() == SET_GRID ? gLeg == 1 : (SetupsUse() == SET_SN || SetupsUse() == SET_ONE);
   gSrcM = SetupsUse() == SET_GRID ? gLeg == 2 : (SetupsUse() == SET_SMC || SetupsUse() == SET_ONE);
   smc.Init();                                           // v7.0: the SMC settings (tick, pip, higher timeframe) before the reset and warm-up
''', '''   InputsApply();                                        // the values the engine uses, before anything uses them
   SbSetup();                                            // the leg's zone timeframes, windows and filters
   for(int j = 0; j < sbN; j++)
      if(iBars(_Symbol, sbTf[j]) < 4 || iTime(_Symbol, sbTf[j], 1) <= 0)   // the zone timeframe's candles (MT5 loads them on the first request)
         Print("The ", TfName((int)sbTf[j]), " history is not loaded yet: zones start once it is. Open a ", TfName((int)sbTf[j]), " chart of ", _Symbol, " once, or attach the EA again.");
''')
rep('''      string tpN = SvExtra("tfp");                      // v4.8: 1 = the timeframe was set by a preset
      bool fromPreset = GlobalVariableCheck(tpN) && GlobalVariableGet(tpN) > 0;
      if(gpTf > 0) gTfTrade = gpTf;                     // v4.8: a preset trades only its own timeframe
      else if(fromPreset) gTfTrade = (int)_Period;      // back to Custom after a preset: the chart's timeframe, as if attached now
      else if(gTfTrade == 0) gTfTrade = GlobalVariableCheck(tfN) ? (int)MathRound(GlobalVariableGet(tfN)) : (int)_Period;
      GlobalVariableSet(tfN, gTfTrade);
      GlobalVariableSet(tpN, gpTf > 0 ? 1 : 0);
      if(TfHold() && gpTf == 0)                         // (a preset on another chart has its own message below)
''', '''      if(gTfTrade == 0) gTfTrade = GlobalVariableCheck(tfN) ? (int)MathRound(GlobalVariableGet(tfN)) : (int)_Period;
      GlobalVariableSet(tfN, gTfTrade);
      if(TfHold())
''')
i = s.index('   if(!gpTfOk)                                          // v4.8: a preset trades only on its own chart timeframe')
j = s.index('   }\n', i) + 6
s = s[:i] + s[j:]
i = s.index('   if(InpSnAggRatio < 1 ||')
j = s.index('\n', s.index('   { Print("SMC: the minimum FVG size', i)) + 1
s = s[:i] + '''   if(InpMaxLive < 1 || InpMaxLive > 50 || InpMaxAge < 1 || InpMaxAge > 1000 || InpBodyMin < 0 || InpBodyMin > 100 || InpDispMin < 0 || InpAtrLen < 1 ||
      InpWinOb < 0.1 || InpCDispMx < 0 || InpELen1 < 1 || InpELen2 < 1 || InpELen3 < 1 || InpELen4 < 1)
   { Print("Order blocks: live zones 1 - 50, zone life 1 - 1000, body 0 - 100 %, range 0 or more, ATR length 1 or more, window 0.1 or more, max displacement 0 or more, EMA lengths 1 or more."); return INIT_PARAMETERS_INCORRECT; }
''' + s[j:]
rep('   if(gpMaxVwOn && gpMaxVwDist <= 0) { Print("Max distance from VWAP must be above 0."); return INIT_PARAMETERS_INCORRECT; }\n', '')
rep('   if(gpTouchVwOn && gpTouchVwN < 1) { Print("VWAP touched in the last N candles: N must be 1 or more."); return INIT_PARAMETERS_INCORRECT; }\n', '')
rep('   int look = (int)MathMax(MathMax(gpStructLen, gpBrkLen + 1), MathMax(gpMomLen + 1, gpStopLen)) + 2;\n', '   int look = 5;                                         // candles 1 - 3 of the gap and the previous close\n')
i = s.index('   if(gpVwapAnchor != VW_SESSION)')
j = s.index('   gVwN = (int)MathMax(50, MathMin(20000, InpVwapBars));')
s = s[:i] + '''   for(int k = (int)MathMin(start + 1500, bars - 1); k > start; k--) SbCEFold(Cl(k));   // the chart's slow EMA starts on the bars before (a long history)
''' + s[j:]
rep('   gVwN = (int)MathMax(50, MathMin(20000, InpVwapBars));   // the VWAP line: the last gVwN bars',
    '   gVwN = (int)MathMax(50, MathMin(20000, InpEmaBars));    // the slow EMA line: the last gVwN bars')
rep('   if(gCanDraw) ChartRedraw(0);                          // the VWAP line and markings show at once (also with the market closed)',
    '   if(gCanDraw) ChartRedraw(0);                          // the zones and markings show at once (also with the market closed)')

# ---------------------------------------------------------------- names (restart memory, locks, other copies)
rep('string CLeg::SvExtra(string k) { return "ARX" + StringSubstr(gSvBase, 3) + k; }', 'string CLeg::SvExtra(string k) { return "SOX" + StringSubstr(gSvBase, 3) + k; }')
rep('// ARS|symbol|magic| (a short hash', '// SOB|symbol|magic| (a short hash')
rep('   string b = "ARS|" + _Symbol', '   string b = "SOB|" + _Symbol')
rep('   return "ARS|" + StringFormat("%08X", h) + "|";', '   return "SOB|" + StringFormat("%08X", h) + "|";')
rep('if(StringFind(g, "ARX|") == 0', 'if(StringFind(g, "SOX|") == 0')
rep('StringFind(nm, "AuctionRetest") != 0', 'StringFind(nm, "StrongObFvg") != 0')
rep('''      string m = "Another chart on " + _Symbol + " runs an older AuctionRetestEA. If it uses the same magic number (" + IntegerToString(gMagic) +''',
    '''      string m = "Another chart on " + _Symbol + " runs another copy of this EA. If it uses the same magic number (" + IntegerToString(gMagic) +''')

# ---------------------------------------------------------------- the legs and the event handlers
i = s.index('//=== v6.1 the event handlers:')
j = s.index('void OnDeinit(const int reason)')
s = s[:i] + r'''//=== the legs: single timeframe = one leg (the Zone timeframe input, magic + 0); one trade at a time = one leg trading every ticked
//=== timeframe at or above the chart's (magic + 0); true grid = a leg per ticked timeframe at or above the chart's, the lowest first, at
//=== most three (magic + the timeframe index: 0 1m, 1 3m, 2 5m, 3 15m, 4 30m, 5 1h, 6 2h, 7 4h; a hedging account) ===
CLeg gEA0;
CLeg gEA1;
CLeg gEA2;
int  gLegN = 0;

int OnInit()
{
   int cs = PeriodSeconds(_Period);
   bool tick[8];
   tick[0] = InpG1; tick[1] = InpG3; tick[2] = InpG5; tick[3] = InpG15; tick[4] = InpG30; tick[5] = InpG60; tick[6] = InpG120; tick[7] = InpG240;
   int z[3];
   z[0] = -1; z[1] = -1; z[2] = -1;
   int zm = 0;
   string names = "";
   gLegN = 0;
   if(InpMode != SBM_ONE)
   {
      int n = 0;
      for(int k = 0; k < 8; k++)
      {
         if(!tick[k] || PeriodSeconds(ZoneTf(k)) < cs) continue;
         if(InpMode == SBM_OTA) { zm |= 1 << k; names += (n > 0 ? " + " : "") + ZoneName(k); n++; }
         else if(n < 3) { z[n] = k; n++; }
         else Print("Grid: at most 3 legs, so the ", ZoneName(k), " leg is not traded.");
      }
      if(n == 0)
      {
         string m = "No ticked timeframe at or above the chart's (" + gEA0.TfName((int)_Period) + "). Tick 1m, 3m, 5m, 15m, 30m, 1h, 2h or 4h at or above it, or use a lower chart.";
         Print(m); Alert(m);
         return INIT_PARAMETERS_INCORRECT;
      }
      if(InpMode == SBM_OTA) { z[0] = 9; gLegN = 1; Print("One trade at a time: the ", names, " zones."); }
      else gLegN = n;
   }
   else
   {
      int zi = (int)InpZoneTf;
      if(zi != 8 && PeriodSeconds(ZoneTf(zi)) < cs)
      {
         string m = ZoneName(zi) + " zones need a chart of " + ZoneName(zi) + " or lower (this chart is " + gEA0.TfName((int)_Period) + "). Choose another zone timeframe or a lower chart.";
         Print(m); Alert(m);
         return INIT_PARAMETERS_INCORRECT;
      }
      z[0] = zi; gLegN = 1;
   }
   if(gLegN > 1 && AccountInfoInteger(ACCOUNT_LOGIN) != 0 && (ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
   {
      string m = "Grid: this account is not a hedging account, so the legs cannot hold their own trades. Use a hedging account, one trade at a time, or a single timeframe.";
      Print(m); Alert(m);
      return INIT_PARAMETERS_INCORRECT;
   }
   gEA0.gLeg = 0; gEA1.gLeg = 1; gEA2.gLeg = 2;
   gEA0.gZi = z[0]; gEA1.gZi = z[1]; gEA2.gZi = z[2];
   gEA0.gZm = z[0] == 9 ? zm : 1 << z[0];
   gEA1.gZm = z[1] >= 0 ? 1 << z[1] : 0;
   gEA2.gZm = z[2] >= 0 ? 1 << z[2] : 0;
   gEA0.gMagOff = InpMode == SBM_GRID ? z[0] : 0; gEA1.gMagOff = z[1]; gEA2.gMagOff = z[2];
   int r = gEA0.Init();
   if(r != INIT_SUCCEEDED || gLegN == 1) return r;
   r = gEA1.Init();
   if(r != INIT_SUCCEEDED) { gEA0.Deinit(REASON_INITFAILED); return r; }
   if(gLegN > 2)
   {
      r = gEA2.Init();
      if(r != INIT_SUCCEEDED) { gEA0.Deinit(REASON_INITFAILED); gEA1.Deinit(REASON_INITFAILED); return r; }
   }
   Print("Grid: the ", ZoneName(z[0]), " leg trades with magic ", IntegerToString(gEA0.gMagic), ", the ", ZoneName(z[1]), " leg with magic ", IntegerToString(gEA1.gMagic),
         gLegN > 2 ? ", the " + ZoneName(z[2]) + " leg with magic " + IntegerToString(gEA2.gMagic) : "", ".");
   return INIT_SUCCEEDED;
}

''' + s[j:]
rep('''   gEA0.Deinit(reason);
   if(gGridOn) { gEA1.Deinit(reason); gEA2.Deinit(reason); }''', '''   gEA0.Deinit(reason);
   if(gLegN > 1) gEA1.Deinit(reason);
   if(gLegN > 2) gEA2.Deinit(reason);''')
rep('''   gEA0.ChartEvt(id, lparam, dparam, sparam);
   if(gGridOn) { gEA1.ChartEvt(id, lparam, dparam, sparam); gEA2.ChartEvt(id, lparam, dparam, sparam); }''', '''   gEA0.ChartEvt(id, lparam, dparam, sparam);
   if(gLegN > 1) gEA1.ChartEvt(id, lparam, dparam, sparam);
   if(gLegN > 2) gEA2.ChartEvt(id, lparam, dparam, sparam);''')
rep('''   gEA0.Tick();
   if(gGridOn) { gEA1.Tick(); gEA2.Tick(); }''', '''   gEA0.Tick();
   if(gLegN > 1) gEA1.Tick();
   if(gLegN > 2) gEA2.Tick();''')

# ---------------------------------------------------------------- wording, and the half stop (never used by this setup)
rep('// BE trigger: stop to the entry once the trade is up (R; works with any preset)', '// BE trigger: stop to the entry once the trade is up (R)')
rep('// Salvage trigger: target to the entry once the trade is down (R; any preset)', '// Salvage trigger: target to the entry once the trade is down (R)')
rep('(the grid runs leg 0 = VWAP retest, leg 1 = Sniper, leg 2 = SMC order block) ===', '(the grid runs one copy per zone timeframe) ===')
rep("   //--- v4.8 the values the EA uses: the inputs (Custom) or the preset's (PresetApply)", '   //--- the values the EA uses: copies of the inputs (InputsApply)')
rep('   else if(trMkt)        // v6.1: a Sniper setup at its signal close enters at market (the entry mode is the VWAP retest\'s)', '   else if(trMkt)        // a market-entry setup (none in this EA: the order block setups wait with a limit)')
rep('   bool trHalf;\n', '')
rep('   trHalf = false;\n', '')
rep(' trRisk = zRisk; trHalf = false; trGhost = false;', ' trRisk = zRisk; trGhost = false;')
rep(' + (trHalf ? " (half)" : "")', '')
rep(' + (trHalf ? " (half stop)" : "")', '')
rep(' tpHit = 0; trHalf = false; trGhost = false;', ' tpHit = 0; trGhost = false;')
