# Best-settings grid (v7.1) checkpoint

Status: done (2026-12-14). Output: TradingView/Auction_Retest_Sniper_SMC_Best_Strategy.pine (+ .txt copy in Research/scratchpad/).

Rebuild: `python3 -I Research/scratchpad/tpr/best_search.py vw|sn|smc 5|15|60 12` (needs the session scratchpad engines: gold/, conf/,
bese/, snr/ and snr/m1.npz) -> best_*.json (copies in results/); `python3 -I collect.py` -> best_settings.json;
`python3 -I build_best_pine.py [out]`. Combination check: tpr/dump_trades.py + tpr/combine.py -> results/combine.json.
Checks run: pinecheck parse_both / shadow_lint2 / loop_audit / strategy_lint / inline_lint, smcgrid/tools gcount (834) + tokcount,
smcgrid/run_mini.py with "OB Candle Must Be A Swing=false" (+ "Trade Every OB WITHOUT Market Structure=true"): 0 mismatches.
