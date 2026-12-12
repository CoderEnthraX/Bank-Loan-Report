# SMC grid task checkpoint (read this first after a context reset)

User ask: combine uploaded SMC OB+FVG strategy (/root/.claude/uploads/21ed2550-acec-5cf1-bf01-a24cbf22fe18/0c10bdd1-SMC_OB_FVG_Strategy_v1.0_1.txt, 3005 lines)
with Auction Retest + Sniper (TradingView/Auction_Retest_Sniper_Strategy.pine v6.2, MetaTrader5/AuctionRetestSniperEA.mq5 v6.3)
into ONE new strategy with a grid of all three setups. Deliver Pine .txt + EA .mq5, 0 errors / warnings / bugs.

## Design (v6.0/v6.1 precedent)
- SMC contributes signal logic only: structure engine (main/internal/inner BOS/CHOCH, legs LG), OB detection, leg filters,
  entry/stop. Framework keeps targets TP1-4 (R), partials, BE/salvage, filters, kill zones, money mgmt, recovery, restart memory.
- trSrc = 3 for SMC. EA leg 2 = magic + 2. Pine slot 2 = entries L3/S3.
- SMC own TP/partials/risk/max trades/kill zones/webhook/TP table/MTF table/EMA/killzone boxes/style: NOT taken over.

## SMC signal logic (read fully: lines 286-1468 engine, 2568-3005 OB strategy)
- Engine runs `if not onClose or barstate.isconfirmed` (onClose default true). OB part runs every (closed) bar after it.
- Per bar order: engine -> f_lgStep -> f_obScan -> f_obNew (if _obUp/_obDn) -> f_obPick -> f_obTrades -> f_obOrders.
- OB detect (bar = candle 3): _ob3in = high<=high[1] and low>=low[1];
  _obUp = close[2]<open[2] and low>high[2] and not _ob3in and (obEq? low[1]>=low[2] : low[1]>low[2]) and
          (not obSwing or (obEq? low[3]>=low[2] : low[3]>low[2])) and low-high[2] >= f_obDist(obMinF, close)
  _obDn mirror. f_obNew(d, high[2], low[2], d==1?low:high).
- f_obNew: near = d==1?t1:l1; far = d==1?l1:t1; ent = round_to_mintick(obEnt=="OB near edge"?near : "FVG near edge"? c3 : (near+c3)/2);
  sb = obStp=="OB far edge"? far : near; sl = round_to_mintick(sb - d*f_obDist(obBuf, sb)); require d*(ent-sl)>0; uid++ ; b1=bar_index-2.
- f_obDist(v, ref) = Pips? v*pipSz : "% of price"? ref*v/100 : v. pipSz: obPip>0? obPip : XAU/GOLD 0.1, XAG 0.01, forex 0.0001 (JPY 0.01), else 10*mintick.
- f_obScan (each waiting OB, newest first): tch = d==1? low<=ent : high>=ent; gone = tch or (obExp>0 and bar_index-b1>obExp);
  touched+placed+filled -> trade; gone -> cancel + remove. cap 150 (shift oldest).
- f_obSup(o): msNone -> ok; else any k in {0 main,1 int,2 inner} switched on with lgN[k].d==0 and f_obIn(o,k)
  and (not msDisc or o.d*(g.x-(g.x-g.p)*msPct/100 - o.ent) >= 0) and (not msOld or g.o==o.uid).
- f_obIn(o,k): g=lgC[k]; g.d==o.d and o.b1>=g.s and (msAft or o.b1<=g.k).
- f_obPick (msOld): for each lgC[k] with d!=0 and o==-1: oldest (min b1) OB in obA in that leg -> g.o = uid.
- f_obOrders: slots=rkMax-open; side = position dir or (flat) dir of candidate nearest to close; pick nearest `slots` candidates of side;
  place selected (limit at ent, stop sl), cancel unselected. Kill-zone gate on next candle (not taken over).
- LG: d,s(start bar),k(break bar),t(HTF close time),o(oldest uid),p(start price),x(extreme),l(broken level).
  f_lgSet(k,d,sb,sp,lvl,strong): if sb&sp not na and (strong or not msStr): [xp,xb]=f_retExtInc(sb-1, d==1);
  set (_swOn? lgN : lgC)[k] = LG(d,sb,bar_index,_swEnd,-1,sp,nz(xp, d==1?high:low),lvl).
- f_lgStep: for k: pending g (lgN): x follows high/low; past = time>=g.t; if na(g.t) or past or time_close>=g.t:
  if na(g.t) or g.d*((past? close[1] : close) - g.l) > 0 -> lgC[k]=g; lgN[k]=new. Confirmed c (lgC): x follows high/low.
- _swTf auto: chart <300s->"5", <900->"15", <3600->"60", <14400->"240", <86400->"D", <604800->"W", else "M"; _swOn = msSwp and tf secs > chart secs;
  _swEnd = time_close(_swOn? _swTf : chart).

## Status
- [x] read SMC file (structure engine + OB strategy)
- [ ] map framework Pine (Slot type, slot loop, arming, execution) and EA (CLeg, SetupsUse, TakeSetup, rearm)
- [x] write Pine, EA; verify; README; commit; push; send

## Framework map (done)
- Pine: Auction_Retest_Sniper_Strategy.pine 2636 lines, 881 explicit globals (limit 1000 incl. implicit!), ~24.5k source tokens
  (SMC original 27.6k compiles; IL limit 100,256 tokens). Presets block 277-373 + names 55-84 = ~4.7k tokens, ~117 globals.
- Pine slot loop line 1482: for slot / for ph 0..2; ph 0/2 swap globals<->sb (Slot UDT, line 1357) when slot==1; ph 1 = engine
  (sec 1 manage live, sec 2 fill/expiry `bar_index - armBar >= retestBars`, sec 3 arm: srcV/srcO, VWAP then Sniper `trSrc:=2`)
  then execution (cancel on evCancel != "", take on evArm). f_eid/f_xid per curSlot; cpA/cpB, posA/posB, avgA/avgB by entry id.
  oppSkip line 2472 uses other slot pos + sb.exState/sb.exL. Table row "SNIPER SLOT" line 2633.
- `(trSrc != 2 and entryMode == E_MARKET) or trMkt` appears in sec 2 touched + execution entry -> must become trSrc == 1.
- EA: class CLeg (gEA0/gEA1), gSrcV/gSrcO set in Init line ~3828, gLeg, gMagic = InpMagic + gLeg, gPfx ARM_/ARN_.
  ProcessBar: sec 2 fill/expiry (`bi - armBar >= gpRetestBars`), SnBar call, sec 3 arming. OnNewBar cancels pending when
  !(abs(st)==1 && exMine); TakeSetup on evArm (limit/market/virtual). Restart: BrokerStart CancelPending + gRearm.
  TakeSetup market branch `(trSrc != 2 && gpEntryMode == ENTRY_MARKET) || trMkt`.
- Simulator harness: scratchpad/obt (build_sr2.sh, sim_driver.cpp, sim_impl.h, runall.sh), data sim/m1_2026q3.csv,
  obt/m1_full.csv, entry/cache_M1.npz (srv,O,H,L,C,TV), vol files obt/vol_m5*.txt. mq5check: Research/scratchpad/mq5check.

## Decisions
- New files: TradingView/Auction_Retest_Sniper_SMC_Strategy.pine (+ .txt), MetaTrader5/AuctionRetestSniperSmcEA.mq5.
- Setups dropdown: VWAP retest only / Sniper only / SMC order block only / All three: one trade at a time / All three: true grid
  (default true grid). EA legs: 0 VWAP magic, 1 Sniper magic+1, 2 SMC magic+2. Pine slots 0/1/2, ids L/S, L2/S2, L3/S3, exits X/Y/Z.
- Presets REMOVED from the new Pine (token + variable limits); EA: preset inputs removed (Custom hardwired).
- SMC arming (trSrc 3): smSig/smEnt/smStp/smUid = nearest tradable OB to close (any dir) computed once per bar.
  Per slot pass: if SMC armed (abs(st)==1, trSrc==3): cancel (st=0, evCancel) when !canArm or smSig==0; re-arm (REPLACED) if uid changed;
  else keep. If st==0 and canArm and smSig!=0 -> arm. Never replaces a VWAP/Sniper armed setup (one-at-a-time: they come first and
  replace SMC). (Changed while building:) the normal Retest Window expiry applies to trSrc==3 too; the OB is armed again on the
  same bar while it is still the choice. keepArm gets `&& trSrc != 3`. trMkt=false; trGhost=false.
- Pine SMC engine as functions on UDT state (no plain globals; inputs in a cfg UDT where possible), called unconditionally.
- Verification: smc_twin.py = literal Python port of the ORIGINAL Pine engine; compare with EA SMSEL prints in the simulator.

## Progress log
- [x] smc_twin.py written + re-checked line by line against the uploaded Pine (helpers 432-626, engine 773-1468, OB part 2568-3005).
  Run: python3 -I smc_twin.py ../entry/cache_M1.npz T0 T1 [key=val] -> "SM t d ent sl uid nOB legs" per M5 bar (server time).
  twin_q3.txt = June-Oct 2026 run (24,675 bars, 350 distinct selected OBs, ~29% of bars have a selection).
- [ ] next: build the new Pine from Auction_Retest_Sniper_Strategy.pine (remove presets, add SMC engine as UDT state + slot 2)
- [x] smc_block.pine written (Pine SMC block, state in UDT `sm`; inputs + derived first, `type SmTr` starts the engine part).
- [x] pine_mini.py (Pine subset interpreter) + run_mini.py: Pine block == twin on 24,675 bars (7,231 picks, 0 mismatches, default inputs).
  Option mixes run: see run_mini.py calls in the log (altMode/int/inner, strong/oldest, disc/aft off, pb rules, swp off/FVG entry/buffer/expiry, none, 1h HTF/pips).
- [ ] build_pine.py: Sniper strategy -> Auction_Retest_Sniper_SMC_Strategy.pine (edits A-T in my notes: presets out, 5 setups, slot 2 sc, trSrc 3 arm)
- [x] build_pine.py run: TradingView/Auction_Retest_Sniper_SMC_Strategy.pine (3267 lines). Lints: parse ok, shadow 80 (= old file, all Slot
  field false positives; fixed l1/l2 params -> lo1.., posC global -> posM), inline 0, loop ok, strategy ok, globals 798 (<881), tokens ~28.7k.
  f_smSup chained get(k).d -> local _n. SMC limit line extended while kept (mSame). Interpreter mixes: 9 runs 0 mismatches (+5 in mixes2.txt).
- [ ] NEXT: EA build_ea.py -> MetaTrader5/AuctionRetestSniperSmcEA.mq5 (plan in summary: SET_SMC, SMC inputs, CLeg gSrcM + SmEngine port,
  arm after Sniper, trSrc==1 market, no expiry trSrc 3, keepArm trSrc!=3, gEA2 magic+2, warm 5000, HTF close time)
- [x] build_ea.py + csmc_part.mq5 (class CSmc = line-by-line port of smc_block.pine): MetaTrader5/AuctionRetestSniperSmcEA.mq5 v7.0, 4,948 lines.
- [x] Verification (all pass):
  - mq5check: 0 errors, 0 warnings (shadowing defect injected into a copy was flagged, so the checker covers CSmc).
  - EA SMC choice == smc_twin.py on every M5 bar (simulator, June-Oct 2026, 24,685 bars): defaults 7,230 picks 0 mismatches;
    11 mixes in t/mixlist.txt, 0 mismatches each (t/mixes_out.txt). Sim build: ../obt/build_sr3.sh (gEA2 in restart memory).
  - Regression vs v6.3 (t/cmp_legs.py): VWAP only 364, Sniper only 50, grid legs 1/2 364/50 deals identical; SMC only == grid leg 3 (102).
  - One at a time (InpSetups=3): 452 deals, max 1 open; SMC replaced only by SMC / VWAP / Sniper; 28 "no OB" cancels all on SMC.
  - Restarts (22), new-input starts (22), one-at-a-time restarts: identical deals. Offline start, manual closes, copy lock: 0 rejects.
  - Pine lints: parse ok, 0 tabs / trailing spaces, inline 0, loop + strategy lint clean, shadow list = old file, globals 798, ~28.7k tokens.
- [x] README v7.0 section; files committed. Build scripts use repo-relative paths: python3 -I build_ea.py [out], python3 -I build_pine.py [out]
  (both rebuild the committed files byte-for-byte). Copy of the strategy: Research/scratchpad/Auction_Retest_Sniper_SMC_Strategy.txt.
- [x] v7.0.1 (user compiled on TradingView: "Warning at 1773:9 Shadowing variable "sm" which exists in parent scope"):
  - cause: f_mmMA (base framework) has a local `float sm`; v7.0 added the global `var SmSt sm`. shadow_lint.py missed UDT-typed globals.
  - new pinecheck/shadow_lint2.py (scope-aware, UDT / generic types, for vars, params; self-test 9/9): v7.0 = exactly line 1773 (+ info:
    param sb of f_smLgSet vs later global Slot sb); v6.2 and the other 9 Pine files 0.
  - fix in build_pine.py (f_mmMA sm -> mmSum) and smc_block.pine (f_smLgSet sb -> lgBar); header note v7.0.1. run_mini: defaults + 4 mixes
    0 mismatches, same counts (mixes3.txt).
  - EA audit (no change): strict clang flags (precedence, empty body, long->double, enum, unreachable, shadow-all) nothing new; AST checks
    (params / locals vs members, names vs top-level, uninitialised locals, index types, new CLeg fields) clean; trap-mode bounds / zero-divide
    / cast simulator (obt/build_sr3s.sh, audit/run_checked.sh) 12 scenarios clean, deals identical, negative control traps.

