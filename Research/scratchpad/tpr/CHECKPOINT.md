# TP research checkpoint (gold, 2021 - 2 Oct 2026)

Status: done. Deliverable `Research/deliverables/Gold_TP_Research_2021_2026.xlsx`.

Run order (all with `python3 -I`, outputs in `$SP/tpr/`, `$SP` = the session scratchpad; needs `$SP/snr/m1.npz` and the snr/gold engines):
1. `build_signals.py 5|15|60` -> `sig_TF.npz` (VWAP retest via gold confirm.engine at greedy defaults, Sniper via snr engine, SMC via smc_twin).
2. `features.py 5|15|60` -> `feat_TF.npz` (context at the signal candle close, no look-ahead).
3. `analyze.py` -> `analysis.pkl/.txt` (bucket tables, rule search: train 2021-23, test 2024-26).
4. `deep.py` -> `deep.pkl/.txt` (scenarios, confluence, hindsight day type, greedy skip, LightGBM).
5. `build_xlsx.py OUT.xlsx`, then recalc.py.

Outcome measure: furthest of TP 0.6/1.0/1.5/2.0 R reached before the original stop on M1, stop first on a shared minute, no costs.
Sniper fires 8 times on H1 at defaults (skipped). Gotcha: snr/engine.py and gold/engine.py share a module name; build_signals.py drops snr from sys.modules/sys.path before importing confirm.
