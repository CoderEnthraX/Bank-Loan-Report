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

The first version stopped in TradingView with `Cannot call "request.security" with argument "calc_bars_count"="need". An argument of
"series int" type was used but a "simple int" is expected.` The candle count was worked out inside a function, with a typed local
variable and a helper with a typed parameter (`f_lb(int sl)`), and the `sh0`-`sh11` flags came from another helper (`f_sh(bool on, int
sec)`) that reads a global. Under each strict rule of `qual_check.py` below these come out as "series", which is the error TradingView
gave; under the lenient reading they would not, so TradingView applies at least one of the strict rules (which one is not known from here).
The fix works both out at the top level, without a type keyword and without a user function, from
the inputs, the chart's timeframe and fixed numbers only, and passes them to `f_slot` as `simple` parameters. The numbers are the same
as before (checked for all 12 timeframes on 32 chart timeframes). These checks run on the pynescript syntax tree
(`pip install pynescript`):

| File | What it does |
|---|---|
| `qual_check.py` | Works out the qualifier (const, input, simple, series) of every value and checks every argument that must be const, input or simple (`calc_bars_count`, `lookahead`, `simple` parameters, `input.*()`, `alertcondition()` titles, ...). By default it uses the strictest reading of the rules: a typed variable or parameter without `simple`, a reassigned or `var` variable, and a global read inside a function all count as "series". `--no-param`, `--no-var`, `--no-glob` turn single rules off, `--lenient` turns all off. The first version fails under each strict rule (the error TradingView gave); the fixed one passes under all of them. |
| `scope_check.py` | Names used but never declared, `:=` on a global inside a function, the same name declared twice, shadowing (a TradingView warning), unknown functions. |
| `consistency_check.py` | Functions that depend on earlier candles (`[]`, `ta.*`, `var`) called only on some candles (inside `if` / loops, a ternary branch, or the right side of `and` / `or`): TradingView warns about these. Also lists the `request.security` calls. |
