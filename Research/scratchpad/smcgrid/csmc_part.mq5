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

