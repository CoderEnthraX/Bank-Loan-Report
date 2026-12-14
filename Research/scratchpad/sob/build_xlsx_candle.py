#!/usr/bin/env python3
"""Workbook for the user's 3-candle strong order block -> LTF displacement FVG. Run: python3 -I build_xlsx_candle.py OUTDIR XLSX"""
import sys, os, json, pickle, datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

out, xlsx = sys.argv[1], sys.argv[2]
R = json.load(open(os.path.join(out, 'results_candle.json')))
CB = json.load(open(os.path.join(out, 'combos_candle.json')))
T = pickle.load(open(os.path.join(out, 'trades_candle.pkl'), 'rb'))
F = Font(name='Arial', size=10); B = Font(name='Arial', size=10, bold=True); H = Font(name='Arial', size=12, bold=True)
HDR = PatternFill('solid', start_color='DDE4EE'); GOOD = PatternFill('solid', start_color='D9EAD3'); BAD = PatternFill('solid', start_color='F4CCCC')
TPH = ['TP1 0.5R %', 'TP2 1R %', 'TP3 1.5R %', 'TP4 2R %']
wb = Workbook()
ispct = lambda h: '%' in h or h.startswith('TP') or 'within' in h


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
            if isinstance(v, float): c.number_format = '0.0%' if ispct(header[j - 1]) else '0.000'
    for j in range(1, len(header) + 1):
        ws.column_dimensions[get_column_letter(j)].width = (widths or {}).get(j, 13)
    ws.freeze_panes = ws.cell(r0 + 1, 1)
    return ws, r0


def v(tf, vn, strong, dd='all OBs'):
    return [x for x in R['variants'] if x['tf'] == tf and x['variant'] == vn and x['strong'] == strong and x['dedup'] == dd][0]


h1, h4, h1s, h4s = v('H1', 'main', True), v('H4', 'main', True), v('H1', 'main', False), v('H4', 'main', False)
cb = {(x['tf'], x['filt']): x for x in CB}
P = lambda x: '%.1f%%' % (100 * x)
TP = lambda x: ' / '.join(P(y) for y in x['tp'])
c1 = cb[('H1', 'candle 3 with + H1 EMA200 side + displacement < 1.6 ATR')]; c4 = cb[('H4', 'M15 EMA200 side + H4 EMA stack')]
c4b = cb[('H4', 'M15 EMA200 side + H4 EMA200 side')]
ws = wb.active; ws.title = 'Summary'
lines = [
    ('Strong order block (3-candle rule) on H1 / H4 -> M5 / M15 displacement FVG entry, gold (XAUUSD), 4 Jan 2021 - 2 Oct 2026', H), ('', F),
    ('STRONG ORDER BLOCK (your definition). Bullish: candle 1 red = the order block; candle 2 does not sweep candle 1 (low2 >= low1); candle 3\'s high', F),
    ('above candle 2\'s high, wherever candle 3 closes. Bearish mirrored (candle 1 green, high2 <= high1, low3 < low2). Comparison: "swept" = same', F),
    ('pattern but candle 2 sweeps candle 1. H1: 6,930 strong + 9,781 swept patterns; H4: 1,776 strong + 2,519 swept.', F), ('', F),
    ('TRADE. Price taps the order block (candle 1 high for longs) after candle 3 closes -> a displacement FVG on M5 (H1 OB) or M15 (H4 OB) leaving', F),
    ('the OB -> buy limit at the FVG edge -> stop at candle 1\'s low (high for shorts) -> TPs at 0.5R / 1R / 1.5R / 2R, checked on M1 data.', F), ('', F),
    ('ACCURACY (TP hit before the stop). Random entry with the same stop: 66.7% / 50% / 40% / 33.3%.', B),
    ('- H1 strong OB + M5 FVG: %s (%d trades).  Swept OB: %s (%d).' % (TP(h1), h1['filled'], TP(h1s), h1s['filled']), F),
    ('- H4 strong OB + M15 FVG: %s (%d trades).  Swept OB: %s (%d).' % (TP(h4), h4['filled'], TP(h4s), h4s['filled']), F),
    ('- On H1 the strong OB is about 2 points better than random and than the swept OB at every TP, in both 2021-23 and 2024-26 (TP4 34.1% / 36.8%', F),
    ('  vs swept 33.0%% / 32.9%%), p = %.3f. On H4 the strong rule does not help (swept 37.4%% vs strong 35.2%%).' % h1['p4'], F),
    ('- After costs ($0.23/oz: about 4%% of R on H1, 2%% on H4), exiting at 2R: H1 %+.3f R a trade, H4 %+.3f R: break-even on their own.' % (h1['net2'], h4['net2']), F),
    ('', F), ('WHICH ORDER BLOCKS WORKED (the same direction in 2021-23 AND 2024-26; sheet "Filters")', B),
    ('- H4: the trend filters work best. Price on the trade side of the M15 EMA200 + H4 EMA 20>50>100>200 stacked with the trade:', F),
    ('  %s (%d trades; TP4 %s in 2021-23, %s in 2024-26), about +%.2f R a trade at 2R after costs.' % (TP(c4), c4['n'], P(c4['tp_tr'][3]), P(c4['tp_te'][3]), c4['net']), F),
    ('  M15 EMA200 side + H4 EMA200 side: %s (%d trades, +%.2f R).' % (TP(c4b), c4b['n'], c4b['net']), F),
    ('- H1: candle 3 closing in the trade direction + price on the trade side of the H1 EMA200 + an M5 displacement candle under 1.6 ATR:', F),
    ('  %s (%d trades; TP4 %s / %s), about +%.2f R a trade.' % (TP(c1), c1['n'], P(c1['tp_tr'][3]), P(c1['tp_te'][3]), c1['net']), F),
    ('- Worked worse: against the EMA200 (H4: M15 EMA200 against 30.8% TP4), very large M5 displacement candles (H1, >= 1.6 ATR: 32.0%),', F),
    ('  candle 3 closing against the trade (H1 32.1%). Day VWAP side, EMA20 / 50 / 100 alone, session and FVG size made little difference.', F),
    ('- Caution: these filters were picked after looking at about 60 groups over the whole period; they held in both halves, but expect less live.', F),
    ('  Several overlapping OBs can give the same entry; counting one trade per entry changes nothing (sheet "Variants", "one per signal").', F),
    ('', F), ('TIME. H1: 2R within 2 h of the fill in %s of trades; H4: %s (sheet "Within hours", if you meant hours instead of R).' % (
        P([w for w in R['within'] if w['tf'] == 'H1' and w['variant'] == 'main' and w['strong']][0]['w'][3][3]),
        P([w for w in R['within'] if w['tf'] == 'H4' and w['variant'] == 'main' and w['strong']][0]['w'][3][3])), F),
    ('', F), ('RULES IN DETAIL. Code: Research/scratchpad/sob/ (candle_obs.py, trades.py ... candle, analyze_candle.py, combos.py)', B),
    ('1. The OB is live from the close of candle 3. Tap: the first M5 / M15 candle reaching candle 1\'s high (longs) within 120 H1 / H4 bars.', F),
    ('2. After the tap (2 h on M5, 8 h on M15; "long" variants x6): candles c1 c2 c3 with low3 > high1 (FVG), c2 bullish, body >= 60% of its range,', F),
    ('   range >= 1.0 ATR14 ("relaxed": 50% / 0.7 ATR), starting in the OB (min(low1, low2) <= OB high), all lows above the OB low. First FVG only.', F),
    ('   An M5 / M15 close below the OB low first cancels the OB.', F),
    ('3. Buy limit at low3, valid for the same window; stop = OB low; R = entry - stop. M1 path: a minute reaching both stop and target = stop;', F),
    ('   targets do not count in the fill minute; no time limit (max 30 days); no costs except where "net" is shown.', F),
    ('4. Conditions measured at the FVG signal; EMA = the last closed bar of that timeframe; VWAP = server-day VWAP of the M5 / M15 bars.', F),
    ('', F), ('Earlier version (SMC script structure-based "strong"): Gold_Strong_OB_FVG_Research_2021_2026.xlsx.', F)]
for i, (t, f) in enumerate(lines, 1):
    ws.cell(i, 1, t).font = f
ws.column_dimensions['A'].width = 150
r = len(lines) + 2
ws.cell(r, 1, 'Random benchmark, formula 1 / (1 + k):').font = B
for j, k in enumerate((0.5, 1, 1.5, 2)):
    ws.cell(r + 1 + j, 1, 'k = %g R' % k).font = F
    c = ws.cell(r + 1 + j, 2, '=1/(1+%g)' % k); c.font = F; c.number_format = '0.0%'
ws.column_dimensions['B'].width = 12

rows = [[x['tf'], 'strong' if x['strong'] else 'swept', x['variant'], x['dedup'], x['filled']] + x['tp'] + [x['n_tr']] + x['tp_tr'] + [x['n_te']] + x['tp_te'] +
        [x['p4'], x['net2'], x['R_med'], x['mfe_med']] for x in R['variants']]
sheet('Variants', 'Strong vs swept OB, all rule variants (random: 66.7% / 50% / 40% / 33.3%)',
      ['HTF', 'OB', 'Variant', 'Count'] + ['Filled'] + TPH + ['Trades 2021-23'] + ['%s 21-23' % h for h in TPH] + ['Trades 2024-26'] + ['%s 24-26' % h for h in TPH] +
      ['p-value TP4 vs 33.3%', 'Net R a trade, exit 2R, after costs', 'Median R ($)', 'Median best move (R)'], rows,
      notes=['main: body >= 60%, range >= 1.0 ATR, 2 h / 8 h windows; relaxed: 50% / 0.7 ATR; long: windows x6. "one per signal": overlapping OBs with the same entry counted once.'])
rows = [[w['tf'], 'strong' if w['strong'] else 'swept', w['variant'], w['n'], 'within %g h of the fill' % h] + w['w'][i]
        for w in R['within'] for i, h in enumerate((0.5, 1, 1.5, 2))]
sheet('Within hours', 'Share of trades whose TP was hit within 0.5 / 1 / 1.5 / 2 hours of the fill (before the stop)', ['HTF', 'OB', 'Variant', 'Filled', 'Time'] + TPH, rows, widths={5: 22})
rows = [[x['tf'], x['filt'], x['n']] + x['tp'] + [x['n_tr'], x['tp_tr'][3], x['n_te'], x['tp_te'][3], x['p4'], x['net'], x['net_tr'], x['net_te']] for x in CB]
sheet('Filters', 'Strong OB, main rules: the filters that held in both periods, alone and combined',
      ['HTF', 'Filter', 'Trades'] + TPH + ['Trades 21-23', 'TP4 % 21-23', 'Trades 24-26', 'TP4 % 24-26', 'p-value TP4 vs 33.3%', 'Net R a trade (2R, costs)',
                                          'Net R 21-23', 'Net R 24-26'], rows, widths={2: 58},
      notes=['Net R: +2 R at TP4, -1 R at the stop, minus $0.23/oz costs in R. Filters chosen after seeing the condition tables (whole period).'])
for tf in ('H1', 'H4'):
    c = R['cond'][tf]
    allv = v(tf, 'main', True)
    rows = [[x['feature'], x['group'], x['n']] + x['tp'] + [x['lift4'], x['n_tr'], x['tp4_tr'], x['n_te'], x['tp4_te'], x['p_rand4']] for x in c['rows']]
    ws, r0 = sheet('Conditions %s' % tf, 'Conditions, strong %s OB -> %s FVG, main rules (%d trades; all: %s)' % (tf, 'M5' if tf == 'H1' else 'M15', c['n'], TP(c)),
                   ['Condition', 'Group', 'Trades'] + TPH + ['TP4 vs all (points)', 'Trades 21-23', 'TP4 % 21-23', 'Trades 24-26', 'TP4 % 24-26', 'p-value TP4 vs 33.3%'],
                   rows, widths={1: 40, 2: 46},
                   notes=['"on the trade side" = above for longs, below for shorts. LTF = M5 (H1) / M15 (H4); HTF = H1 / H4. Green / red: TP4 >= 3 points above / below',
                          'all trades in BOTH 2021-23 and 2024-26. About 60 groups tested: single p-values near 0.01-0.05 can be chance.'])
    for i, x in enumerate(c['rows']):
        up = x['tp4_tr'] - allv['tp_tr'][3] >= 0.03 and x['tp4_te'] - allv['tp_te'][3] >= 0.03
        dn = x['tp4_tr'] - allv['tp_tr'][3] <= -0.03 and x['tp4_te'] - allv['tp_te'][3] <= -0.03
        if up or dn:
            for j in range(1, 14): ws.cell(r0 + 1 + i, j).fill = GOOD if up else BAD
fmt = lambda t: dt.datetime.fromtimestamp(t, dt.UTC).strftime('%Y-%m-%d %H:%M') if t else None
cols = ['tf', 'variant', 'strong', 'd', 'top', 'bot', 't_ob', 't_tap', 't_sig', 'entry', 'stop', 'R', 'filled', 'fill_t', 'tp1', 'tp2', 'tp3', 'tp4', 'stop_t', 'mfe',
        'x_c3_close_beyond_c2', 'x_c2_with', 'x_c3_with', 'ob_size_atr', 'R_atr_ltf', 'fvg_atr', 'disp_atr', 'disp_body', 'ltf_ob', 'age_htf', 'tap_depth',
        'ltf_ema20', 'ltf_ema50', 'ltf_ema100', 'ltf_ema200', 'htf_ema20', 'htf_ema50', 'htf_ema100', 'htf_ema200', 'ltf_stack', 'htf_stack', 'vwap_side', 'vwap_dist_atr']
rows = []
for x in T:
    if x['variant'] != 'main': continue
    row = []
    for k in cols:
        val = x.get(k)
        if k.startswith('t_') or k in ('fill_t', 'stop_t'): val = fmt(val)
        elif hasattr(val, 'item'): val = val.item()
        if isinstance(val, float) and val != val: val = None
        row.append(val)
    rows.append(row)
ws, _ = sheet('Trades', 'Every setup, main rules, strong and swept (times: server time, UTC+2/+3)', cols, rows)
for j in range(1, len(cols) + 1): ws.column_dimensions[get_column_letter(j)].width = 11
wb.save(xlsx)
print('saved', xlsx, len(rows), 'trade rows')
