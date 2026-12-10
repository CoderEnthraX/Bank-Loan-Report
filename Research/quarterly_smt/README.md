# Quarterly SMT: checks

Checks for [`TradingView/Quarterly_SMT.pine`](../../TradingView/Quarterly_SMT.pine). TradingView cannot run here, so the indicator's logic
is copied line by line into Python and compared with a second, independent version written straight from the rules.

| File | What it does |
|---|---|
| `twin.py` | Line-by-line Python copy of the indicator's engine: quarters (`f_qk`), the other market around a swing (`f_pm`), the 1-hour fallback (`f_brun`, `f_agg6`), the SMT engine (`f_dir`) and one timeframe (`f_tf`). |
| `brute.py` | The reference: quarters from plain New York dates, and SMTs found by searching whole arrays (slow, but simple). |
| `run_checks.py` | `python3 -I run_checks.py qk` checks the quarters. `python3 -I run_checks.py engine 0,1,2,3,4,5,6,7,8,9,10,11 full` checks the engine (`quick` = fewer setting combinations). |
| `chart_sim.py` | The chart side: drawing, fading / hiding repeats, Max SMTs, alerts. `python3 -I chart_sim.py CHART_SLOT fade\|hide\|keep all\|chart\|htf [Sequential\|Normal\|Both] [same\|next] [allon] [keep150]` (slots: 0 = 1m ... 11 = Monthly). |
| `checks.log` | The results of the final runs. |

**Data.** Gold = `Research/inputs/GOLD_M1_2021_01_04_to_2026_10_02.zip` (MetaTrader 5 export; its clock is the broker's server time,
UTC+2 / UTC+3 with the European summer-time change, read as Europe/Athens). Set `QSMT_DATA` to use another file. There is no silver or
dollar index 1-minute data in the repository, so the other market is synthetic: gold times a slowly drifting random factor (silver-like),
or one over gold times that factor (DXY-like), with about 0.3% of its minutes and two whole days missing.

**What is compared.**
- **Quarters:** every data minute and every minute around summer-time changes and month ends, 2023-2027.
- **Engine:** for each timeframe and each combination of SMT type, length rule (C = 18 and 5 candles), cycle boundary, reference and
  Friday (4H): the SMTs of `twin.py` and `brute.py`, also with the 20-start cap removed.
- **The other market's candle:** what the engine saw vs its true high and low over gold's candle. Daily, Weekly and Monthly are run
  twice: with the other market's candles lined up with gold's, and opening 2 hours later (the 1-hour fallback).
- **Chart side:** every SMT appears once, on the first chart candle after its end candle closed (never earlier), its line ends sit on the
  chart candles holding the start and end extremes, repeats are faded / hidden / kept as set, alerts follow the alert settings, and
  Max SMTs removes the oldest SMT of the busiest timeframe.

## Compile checks (`compile_checks/`)

TradingView stopped the first version, and the two fixes after it, with `Cannot call "request.security" with argument
"calc_bars_count"="need". An argument of "series int" type was used but a "simple int" is expected.` (CE10123).

- **First version:** the candle count was worked out inside a function, with a typed local variable and helpers with typed parameters.
- **Second fix (version 1.2):** the candle counts (`nd0`-`nd11`) were worked out at the top level and passed to `f_slot` as a `simple int`
  parameter. TradingView still gave the same error.
- **What they had in common:** the `request.security` call sat inside one function (`f_slot`) that was called 12 times, once per
  timeframe, with a different candle count each time. The explanation that fits all three failures: Pine v6 runs such a call as one
  dynamic request, so a value that differs from call to call counts as "series" there, even when it arrives through a `simple`
  parameter. TradingView's documentation does not say this in so many words, so version 1.3 does not depend on it.
- **Version 1.3:** the 12 `request.security` calls are made at the top level, one line per timeframe, each with its own candle count, in
  the same way as TradingView's own example on its [Type system](https://www.tradingview.com/pine-script-docs/language/type-system/) page.
  `f_slot` became `f_use`, which only draws what its line's request returned. Nothing else changed: the rest of the script has the same
  syntax tree as version 1.2 (155 parts unchanged), and the candle counts are the same numbers as in the first version (checked for all
  12 timeframes on 32 chart timeframes).

These checks run on the pynescript syntax tree (`pip install pynescript`). Results on version 1.3 are in `results.log`.

| File | What it does |
|---|---|
| `qual_check.py` | Works out the qualifier (const, input, simple, series) of every value and checks every argument that must be const, input or simple (`calc_bars_count`, `lookahead`, `simple` parameters, `input.*()`, `alertcondition()` titles, ...). By default it uses the strictest reading of the rules: a typed variable or parameter without `simple`, a reassigned or `var` variable, and a global read inside a function all count as "series". A fourth rule covers the cause above: a parameter of a function that is called more than once counts as "series" inside it, even when declared `simple`. `--no-param`, `--no-var`, `--no-glob`, `--no-multi` turn single rules off, `--lenient` turns all off. The first version fails under every strict rule; version 1.2 fails only under the fourth rule, with exactly TradingView's error (`calc_bars_count` is series); version 1.3 passes under every rule. |
| `scope_check.py` | Names used but never declared, `:=` on a global inside a function, the same name declared twice, shadowing (a TradingView warning), unknown functions. |
| `consistency_check.py` | Functions that depend on earlier candles (`[]`, `ta.*`, `var`) called only on some candles (inside `if` / loops, a ternary branch, or the right side of `and` / `or`): TradingView warns about these. Also lists the `request.security` calls. |
| `request_check.py` | Requested expressions that read a variable from outside them which is reassigned or declared with `var` (TradingView error "Cannot use a mutable variable as an argument of the request.security function"), and the number of requests the script makes, a request inside a function counting once per call (TradingView allows 40; version 1.3 makes 36, the same as before). |
