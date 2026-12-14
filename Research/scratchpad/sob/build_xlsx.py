#!/usr/bin/env python3
"""Workbook of the strong-OB -> LTF FVG research. Run: python3 -I build_xlsx.py OUTDIR XLSX"""
import sys, os, json, pickle, datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

out, xlsx = sys.argv[1], sys.argv[2]
R = json.load(open(os.path.join(out, 'results.json')))
T = pickle.load(open(os.path.join(out, 'trades.pkl'), 'rb'))
F = Font(name='Arial', size=10); B = Font(name='Arial', size=10, bold=True); H = Font(name='Arial', size=12, bold=True)
HDR = PatternFill('solid', start_color='DDE4EE'); GOOD = PatternFill('solid', start_color='D9EAD3'); BAD = PatternFill('solid', start_color='F4CCCC')
wb = Workbook()


def sheet(name, title, header, rows, widths=None, notes=()):
    ws = wb.create_sheet(name)
    ws['A1'] = title; ws['A1'].font = H
    r0 = 2
    for n in notes:
        ws.cell(r0, 1, n).font = F; r0 += 1
    r0 += 1
    for j, h in enumerate(header, 1):
        c = ws.cell(r0, j, h); c.font = B; c.fill = HDR; c.alignment = Alignment(wrap_text=True, vertical='top')
    for i, row in enumerate(rows, r0 + 1):
        for j, v in enumerate(row, 1):
            c = ws.cell(i, j, v); c.font = F
            if isinstance(v, float) and h_is_pct(header[j - 1]): c.number_format = '0.0%'
            elif isinstance(v, float): c.number_format = '0.00'
    for j in range(1, len(header) + 1):
        ws.column_dimensions[get_column_letter(j)].width = (widths or {}).get(j, 13)
    ws.freeze_panes = ws.cell(r0 + 1, 1)
    return ws, r0


def h_is_pct(h):
    return '%' in h or h.startswith('TP') or 'within' in h


pct = lambda x: None if x != x else float(x)
TPH = ['TP1 0.5R %', 'TP2 1R %', 'TP3 1.5R %', 'TP4 2R %']

# --- Summary
ws = wb.active; ws.title = 'Summary'
lines = [
    ('H1 / H4 strong order block -> M5 / M15 displacement FVG entry, gold (XAUUSD), 4 Jan 2021 - 2 Oct 2026', H),
    ('', F),
    ('Question: when a strong H1 (or H4) order block is tapped and a displacement M5 (or M15) FVG forms, how often does a limit entry at that FVG', F),
    ('reach 0.5R, 1R, 1.5R and 2R before the stop at the order block\'s far edge? Which conditions (EMA 20/50/100/200, VWAP, session, sizes) help?', F),
    ('', F),
    ('ANSWER', B),
    ('- H1 OB + M5 FVG (main rules, 115 trades): 0.5R 67.0%, 1R 50.4%, 1.5R 41.7%, 2R 36.5%.', F),
    ('- H4 OB + M15 FVG (main rules, 33 trades): 0.5R 69.7%, 1R 48.5%, 1.5R 39.4%, 2R 30.3%.', F),
    ('- A random entry with the same stop gives 66.7% / 50% / 40% / 33.3% (a target k R away before a 1R stop: 1 / (1 + k)).', F),
    ('  So the setup is about as accurate as random: no TP4 rate in any of the 16 rule variants is far from 33% (p = 0.26 - 0.97).', F),
    ('- Strong OBs (leg made by a BOS / CHOCH whose inducement was swept first) did slightly better than not-strong ones on H1', F),
    ('  (TP4 34% vs 29%, 277 vs 49 trades), too few not-strong trades to call it real.', F),
    ('- No EMA (20, 50, 100, 200 on either timeframe), EMA stack or VWAP side lifted the TP4 rate by 5 points in BOTH 2021-23 and 2024-26.', F),
    ('  Longs did better than shorts (H1 TP4 38% vs 30%), which matches gold\'s 2021-2026 uptrend, not the setup.', F),
    ('- H4 hints (small samples, ~20 trades, could be luck after testing ~60 groups): mid-size M15 FVG (0.21 - 0.49 ATR) 62% TP4,', F),
    ('  small displacement candle (< 1.13 ATR) 58% TP4, LTF EMA stack with the trade only 18% TP4. Worth watching, not proven.', F),
    ('- Costs: spread + commission ~ $0.23/oz = about 4% of R on H1 (median R $6.2) and 2% on H4 (median R $9.9). Exit at 2R: H1 about', F),
    ('  +0.05 R a trade after costs, H4 -0.12 R a trade: break-even within noise.', F),
    ('- Time: these trades take hours, not minutes. H1: 2R reached within 2 hours of the fill in 10% of trades (median time to 2R 4.4 h);', F),
    ('  H4: 3% within 2 hours (median 18.6 h). See sheet "Within hours".', F),
    ('', F),
    ('RULES (bullish; bearish mirrored). Code: Research/scratchpad/sob/ (htf_obs.py, trades.py, analyze.py, build_xlsx.py)', B),
    ('1. HTF order block = the SMC indicator\'s OB (the "SMC Order Block + FVG" script, its default settings): candle 1 bearish, candle 3\'s low', F),
    ('   above candle 1\'s high (the FVG), not an inside bar, candle 2\'s low >= candle 1\'s low, and (default) candle 1 a swing low. It counts when the', F),
    ('   indicator would trade it: inside the current main structure leg (BOS / CHOCH) of the same direction. Variant "any": candle 1 need not be a swing.', F),
    ('2. STRONG = the leg holding the OB was made by a STRONG BOS / CHOCH: the inducement (IDM) of the broken level was swept before the break', F),
    ('   (the indicator\'s "Only STRONG BOS / CHOCH" rule). 84% of tradable H1 OBs and 83% of H4 OBs are strong; both kinds are tested.', F),
    ('3. Tap: the first M5 (H1 OB) or M15 (H4 OB) candle that reaches the OB top, within 120 HTF bars of the OB becoming tradable.', F),
    ('4. Displacement FVG on the LTF after the tap: candles c1 c2 c3, low3 > high1, c2 bullish with body >= 60% of its range and range >= 1.0 ATR14', F),
    ('   (relaxed: 50% / 0.7 ATR), the move starting in the OB (min(low1, low2) <= OB top), all lows above the OB bottom; searched for 2 h (H1)', F),
    ('   or 8 h (H4) after the tap (long variants: 12 h / 2 days). An LTF close below the OB bottom first cancels the OB. First FVG only.', F),
    ('5. Entry: buy limit at low3 (the FVG edge price comes back to), valid for the same window. Stop: the OB bottom (low). R = entry - stop.', F),
    ('6. Outcome on the M1 path: TP hit before the stop; a minute that reaches both counts as the stop; no time limit (max 30 days); no costs.', F),
    ('7. Split: 2021-2023 ("train") vs 2024 - Oct 2026 ("test"). Numeric conditions in thirds set on the 2021-23 trades.', F),
    ('', F),
    ('If "0.5 hour, 1 hour, 1.5 hour, 2 hour" meant time rather than R: sheet "Within hours" gives each TP hit within 0.5 / 1 / 1.5 / 2 hours.', F),
]
for i, (t, f) in enumerate(lines, 1):
    c = ws.cell(i, 1, t); c.font = f
ws.column_dimensions['A'].width = 150
r = len(lines) + 2
ws.cell(r, 1, 'Random benchmark (formula 1 / (1 + k)):').font = B
for j, k in enumerate((0.5, 1, 1.5, 2)):
    ws.cell(r + 1 + j, 1, 'k = %g R' % k).font = F
    c = ws.cell(r + 1 + j, 2, '=1/(1+%g)' % k); c.font = F; c.number_format = '0.0%'
ws.column_dimensions['B'].width = 12

# --- Variants
rows = []
for v in R['variants']:
    rows.append([v['tf'], 'swing OB (default)' if v['swing'] else 'any OB candle', v['variant'], v['setups'], v['filled']] +
                [pct(x) for x in v['tp']] + [v['n_tr']] + [pct(x) for x in v['tp_tr']] + [v['n_te']] + [pct(x) for x in v['tp_te']] + [v['p4'], v['mfe_med']])
sheet('Variants', 'All rule variants: TP hit rates before the stop (random: 66.7% / 50% / 40% / 33.3%)',
      ['HTF', 'OB candle', 'Variant', 'Setups', 'Filled'] + TPH + ['Trades 2021-23'] + ['%s 21-23' % h for h in TPH] + ['Trades 2024-26'] +
      ['%s 24-26' % h for h in TPH] + ['p-value TP4 vs 33.3%', 'Median best move (R)'], rows,
      notes=['main: body >= 60%, range >= 1.0 ATR, 2 h / 8 h windows; relaxed: 50% / 0.7 ATR; long: windows x6. p-value: two-sided, normal approximation.'])

# --- Within hours
rows = []
for w in R['within']:
    for hi, h in enumerate((0.5, 1, 1.5, 2)):
        rows.append([w['tf'], 'swing OB (default)' if w['swing'] else 'any OB candle', w['variant'], w['n'], 'within %g h of the fill' % h] + [pct(x) for x in w['w'][hi]])
sheet('Within hours', 'Share of trades whose TP was hit within 0.5 / 1 / 1.5 / 2 hours of the fill (and before the stop)',
      ['HTF', 'OB candle', 'Variant', 'Filled', 'Time'] + TPH, rows, widths={5: 22})

# --- Strong vs not
rows = [[s['tf'], 'swing OB (default)' if s['swing'] else 'any OB candle', s['variant'], 'strong' if s['strong'] else 'not strong', s['n']] + [pct(x) for x in s['tp']]
        for s in R['strong']]
sheet('Strong vs not', 'Strong OB (IDM swept before the BOS / CHOCH of its leg) vs not strong', ['HTF', 'OB candle', 'Variant', 'OB', 'Filled'] + TPH, rows)

# --- Conditions
for tf in ('H1', 'H4'):
    c = R['cond'][tf]
    rows = [[x['feature'], x['group'], x['n']] + [pct(y) for y in x['tp']] + [pct(x['lift4']), x['n_tr'], pct(x['tp4_tr']), x['n_te'], pct(x['tp4_te']),
            x['p_rand4'], 'yes' if x['holds'] else ''] for x in c['rows']]
    ws, r0 = sheet('Conditions %s' % tf, 'Conditions, %s OB -> %s FVG (any OB candle, relaxed rules, longer windows: the largest sample, %d trades; all: %s)' % (
        tf, 'M5' if tf == 'H1' else 'M15', c['n'], ' / '.join('%.1f%%' % (100 * y) for y in c['tp'])),
        ['Condition', 'Group', 'Trades'] + TPH + ['TP4 vs all (points)', 'Trades 21-23', 'TP4 % 21-23', 'Trades 24-26', 'TP4 % 24-26',
                                                  'p-value TP4 vs 33.3%', 'Holds in both periods (+5 pts, >= 20 trades each)'],
        rows, widths={1: 40, 2: 42, 14: 22},
        notes=['"on the trade side" = above the EMA / VWAP for longs, below for shorts. LTF = M5 (H1) or M15 (H4); HTF EMA = last closed H1 / H4 bar.',
               'Green: TP4 at least 5 points above all trades in 2021-23 AND 2024-26. Red: at least 5 points below in both. About 60 groups are tested,',
               'so a p-value near 0.01 can appear by chance (expect ~1 in 100 groups at 0.01).'])
    for i in range(len(rows)):
        x = c['rows'][i]; rr = r0 + 1 + i
        tr_all = [y for y in R['variants'] if y['tf'] == tf and not y['swing'] and y['variant'] == 'relaxed_long'][0]
        up = x['tp4_tr'] - tr_all['tp_tr'][3] >= 0.05 and x['tp4_te'] - tr_all['tp_te'][3] >= 0.05
        dn = x['tp4_tr'] - tr_all['tp_tr'][3] <= -0.05 and x['tp4_te'] - tr_all['tp_te'][3] <= -0.05
        if up or dn:
            for j in range(1, 16): ws.cell(rr, j).fill = GOOD if up else BAD

# --- Trades
fmt = lambda t: dt.datetime.fromtimestamp(t, dt.UTC).strftime('%Y-%m-%d %H:%M') if t else None
cols = ['tf', 'variant', 'ob_swing', 'strong', 'd', 'top', 'bot', 't_ob', 't_tap', 't_sig', 'entry', 'stop', 'R', 'filled', 'fill_t', 'tp1', 'tp2', 'tp3', 'tp4',
        'stop_t', 'mfe', 'ob_size_atr', 'R_atr_ltf', 'fvg_atr', 'disp_atr', 'disp_body', 'ltf_ob', 'age_htf', 'tap_depth', 'leg_pos',
        'ltf_ema20', 'ltf_ema50', 'ltf_ema100', 'ltf_ema200', 'htf_ema20', 'htf_ema50', 'htf_ema100', 'htf_ema200', 'ltf_stack', 'htf_stack', 'vwap_side', 'vwap_dist_atr']
rows = []
for x in T:
    row = []
    for k in cols:
        v = x.get(k)
        if k.startswith('t_') or k in ('fill_t', 'stop_t'): v = fmt(v)
        elif hasattr(v, 'item'): v = v.item()
        if isinstance(v, float) and v != v: v = None
        row.append(v)
    rows.append(row)
ws, _ = sheet('Trades', 'Every setup of every variant (times: server time, UTC+2/+3)', cols, rows)
for j in range(1, len(cols) + 1):
    ws.column_dimensions[get_column_letter(j)].width = 11
wb.save(xlsx)
print('saved', xlsx, len(rows), 'trade rows')
