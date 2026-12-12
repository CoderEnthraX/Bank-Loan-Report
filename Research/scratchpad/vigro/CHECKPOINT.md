# VIGRO-PRO EA V7 (7.77) reconstruction backtest on gold 2026 — checkpoint

Request (Dec 12 2026): "check it on 2026 gold chart data and give me an Excel file of the result" (the EA from the two input screenshots;
no source code -> rules reconstructed from the input names).

Data: scratchpad entry/cache_M1.npz (srv = server time GMT+2/+3, O/H/L/C bid, SP spread in $), 2026-01-02 .. 2026-10-02 (267,847 M1 bars,
195 days). Warm-up from 2025-06-01.

Inputs (screenshots): lot 0.01 fixed (balance sizing off, risk 2%); session 8-22 server; M15/M30/H1/H4 on, weights 0.5/0.75/1/1.5;
entry 200 pips ("prove intent"), SL 500, TP 0; trailing on, start 10, gap 10; pause on 60 min, 3 candles; trend on, compass on,
EMA 20 / 20 / 50 / 200 exponential; momentum on, RSI 14 70/30, MACD 12/26/9; magic 94329987, deviation 3.

Main reading (A): pip $0.10; per TF at each closed bar: up = EMA20>EMA50 & close>EMA200 & close>EMA20(compass); buy needs RSI<70 &
MACD main>=signal (MT5: signal = SMA9 of main); sell mirror. Buy stop = Ask+200 pips / sell stop = Bid-200 pips, kept while the TF signal
holds (cancelled when lost or at session end); SL 500 pips from fill, no TP; trailing: profit>=10 pips -> SL = price-10 pips (ratchet).
One active order per TF; global 60-min pause between placements; 3 TF candles between placements of a TF; lots 0.01 (weights round to
0.01); spread = max(SP, 0.10); M1 path O-L-H-C (bull) / O-H-L-C (bear) like MT5 "1 minute OHLC"; no commission / swap.
Variants: pip 0.01; expiry 1 bar; market entry; one at a time; MACD vs zero; H4 lot 0.02 (rounding); spread x2; what-if trailing 100/100.

Steps: [x] vigro_bt.py  [x] test_vigro_bt.py (30 hand-made checks pass)  [x] sanity checks (indicators = pandas exactly; trades checked
       bar by bar)  [x] bridge.py + calib.py (realistic path)  [x] run_variants.py -> results.json  [x] build_xlsx.py
       [x] recalc 0 errors (3,721 formulas) + sheet values = script  [ ] commit, push, send

Finding that changed the plan: with the 4-point M1 path, 127 of 355 trades open and close inside one minute and make $495 of the $889.
A $1 trailing stop vs a $2 median M1 range: the path inside the minute decides the result. Added path='bridge': random walk through the
bar's exact O/H/L/C (high/low times from a free O->C walk), noise kappa x range / sqrt(n). calib.py (2025, 20k M5 bars, 08-22): real
sum(M1 ranges)/M5 range 2.275 -> kappa 0.88 @60 steps/min, 0.82 @240, 0.80 @600. Net (main reading): 60 steps ~$400, 240 ~$240,
600 ~$180 (5 seeds 169-191). Used 600 steps (~10 ticks/s) and kappa 0.8. Theory: driftless walk + $1 trailing -> ~$1 per activated trade.

Results (results.json): main 1-min model +$889 (PF 4.56, eq DD $61), realistic +$182 avg; pip 0.01 +$1,689 / +$71 (not judgeable: $0.10
trailing); expiry 1 bar +$260 / -$14; market +$951 / -$565; one at a time +$630 / +$81; MACD vs 0 +$1,106 / +$44; H4 0.02 +$929 / +$169;
spread x2 +$850 / +$159; trailing 100/100 what-if +$999 / +$688 (52 stop losses, eq DD $272-327).
Usage: python3 -I run_variants.py NPZ ; python3 -I build_xlsx.py ; recalc.py OUT.xlsx
