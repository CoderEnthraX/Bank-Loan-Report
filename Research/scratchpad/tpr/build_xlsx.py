"""Workbook of the TP research. usage: python3 -I build_xlsx.py OUT.xlsx  (needs deep.pkl, analysis.pkl)"""
import sys, os, pickle
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import load, rates, SPLIT, SETUPS, SP
from deep import scenarios, confluence, hindsight, TFN
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

OUT = sys.argv[1]
R = pickle.load(open(SP + '/tpr/deep.pkl', 'rb')); A = pickle.load(open(SP + '/tpr/analysis.pkl', 'rb'))
NAME = dict(SETUPS, grid='Grid (all three)')
ORDER = [(a, tf) for tf in (5, 15, 60) for a in ('vw', 'sn', 'smc', 'grid') if (a, tf) in R]
F = 'Arial'; HF = Font(name=F, bold=True, color='FFFFFF'); HFILL = PatternFill('solid', fgColor='1F4E78')
GOOD = PatternFill('solid', fgColor='E2EFDA'); BAD = PatternFill('solid', fgColor='FCE4D6'); NOTE = PatternFill('solid', fgColor='FFF2CC')
NF = Font(name=F); BF = Font(name=F, bold=True); GF = Font(name=F, italic=True, color='555555'); TF_ = Font(name=F, bold=True, size=14)
P = '0.0%'


def header(ws, row, cols, widths=None):
    for i, c in enumerate(cols, 1):
        x = ws.cell(row, i, c); x.font = HF; x.fill = HFILL; x.alignment = Alignment(wrap_text=True, vertical='center')
    if widths:
        for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w


def put(ws, row, vals, fmt=None, font=NF, fill=None):
    for i, v in enumerate(vals, 1):
        x = ws.cell(row, i, v); x.font = font
        if fmt and i in fmt: x.number_format = fmt[i]
        if fill: x.fill = fill


# ---------- robust scenarios (both periods move the same way by >= 2.5 points, enough signals) and the skip-rule effect
ROB = {}
for k in ORDER:
    v = R[k]; btr = v['veto']['base_tr']['tp'][3]; bte = v['veto']['base_te']['tp'][3]; out = []
    for g, rows in v['scen'].items():
        if 'indsight' in g: continue
        for lab, al, t1, t2 in rows:
            if t1['n'] < 80 or t2['n'] < 60: continue
            d1 = t1['tp'][3] - btr; d2 = t2['tp'][3] - bte
            if d1 * d2 > 0 and min(abs(d1), abs(d2)) >= 0.025: out.append((g, lab, d1 > 0, al, t1, t2))
    ROB[k] = out
SKIP = {}
for tf in (5, 15, 60):
    data = load(tf); data['_tf'] = tf; confluence(data); hindsight(data)
    data['grid'] = {kk: (np.concatenate([data[a][kk] for a in SETUPS]) if kk != 'g' else
                         {f: np.concatenate([data[a]['g'][f] for a in SETUPS]) for f in data['vw']['g']}) for kk in ('t', 'mfe', 'd', 'g')}
    for a in ('vw', 'sn', 'smc', 'grid'):
        if (a, tf) not in R: continue
        D = data[a]; sc = scenarios(D['g'], D['t']); tr = D['t'] < SPLIT; te = ~tr; keep = np.ones(len(D['t']), bool); used = []
        for g, lab, good, *_ in ROB[(a, tf)]:
            if not good:
                keep &= ~dict(sc[g])[lab]; used.append('%s: %s' % (g, lab))
        SKIP[(a, tf)] = dict(rules=used, keep_tr=float(keep[tr].mean()), keep_te=float(keep[te].mean()),
                             tr=rates(D['mfe'], tr & keep), te=rates(D['mfe'], te & keep), btr=rates(D['mfe'], tr), bte=rates(D['mfe'], te))

wb = Workbook()
# ---------------- Summary
ws = wb.active; ws.title = 'Summary'
ws['A1'] = 'Gold TP research 2021-2026: VWAP retest, Sniper, SMC order block and the grid (default settings, true grid)'; ws['A1'].font = TF_
lines = [
    ('What was measured', BF, None),
    ('Every filled signal of each setup on M5, M15 and H1, Jan 2021 to 2 Oct 2026, at default settings. For each signal: the furthest target reached before the original stop, '
     'checked minute by minute (a minute that touches both counts as a stop). Targets are the EA defaults TP1-TP4 = 0.6 / 1.0 / 1.5 / 2.0 R. No costs, no break-even, no time exit.', NF, None),
    ('Rules were picked on 2021-2023 ("train") and checked on 2024 to Oct 2026 ("test"). A rule only counts if it works in both.', NF, None),
    ('', NF, None),
    ('Main findings', BF, None),
    ('1. Every setup hits TP4 about 1 time in 3 (32-34%; SMC on H1 38%). A random entry with the same 1R stop and 2R target also hits about 33% (1 / (1 + 2)). '
     'So at default settings the signals do not pick direction better than chance; they make money only when targets and stops are managed well.', NF, NOTE),
    ('2. What decides TP4 is the whole day: on days that trend in the trade direction, TP4 is hit 40-62% of the time; on trend days against the trade only 5-27%; on range days mostly 14-32%. '
     'See the sheet "Hindsight ceiling". The job of any filter is to guess the day type early, and the live measures tested here only guess it a little.', NF, NOTE),
    ('3. A combined model of all 40+ context measures (LightGBM, trained on 2021-2023) ranks the test signals no better than chance: AUC 0.48-0.53. '
     'So no context filter can lift TP4 a lot; the realistic gain is about +1 to +3 TP4 points on M5 and M15 (skipping 13-39% of signals) and +4 to +6 points on H1 (but H1 then keeps only 38-57% of its signals).', NF, NOTE),
    ('4. The contexts that held up in both periods are listed per setup in "Robust contexts" and turned into skip rules in "Skip rules" '
     '(signal count kept, TP4 before and after).', NF, None),
    ('', NF, None),
    ('Plain-language improvements per indicator', BF, None),
    ('VWAP retest: on M5 skip a signal when another setup fired the same way in the last 3 candles (late, crowded entry) and when the day has already moved > 2 ATR against the trade. '
     'On M15 the best trades come when the market is ranging now (ADX < 20, efficiency < 0.2): TP4 about 38-41%; skip trend-now signals against the H4 bias (25%) '
     'and far-from-VWAP reversals (28-29%). On H1 the opposite holds: it works in trending markets (efficiency >= 0.30: 37-39%) and with H4 and D1 bias agreeing.', NF, None),
    ('Sniper: avoid entries right after a sweep of liquidity in the trade direction (a chase: 22-24% on M15) and right after a sweep of the stop-side liquidity on M5 (26-31%). '
     'Best on M5 near VWAP in a continuation (39-42%) and in the London session; on M15 near VWAP, in choppy conditions, with 1-2R of room to the next swing.', NF, None),
    ('SMC order block: it is a mean-reversion setup. Best when the trade is against the higher-timeframe bias and price is cheap in the day range: near-VWAP reversals hit TP4 42-45% on M15, '
     'discount entries 36-37%, after a > 2 ATR day move against the trade 36-38%. Skip near-VWAP continuations (26-28%). On M5 it does better when another setup agrees (35-36%).', NF, None),
    ('Grid: the union of the three keeps their average (33%). Use each leg\'s own skip rules rather than one grid filter; on M15 skip trend-now signals against the H4 bias '
     'and far-from-VWAP reversals, and favour near-VWAP reversals and range-now signals.', NF, None),
    ('', NF, None),
    ('How to raise the number of TP4 hits without cutting signals (ideas b and c are not tested in this workbook)', BF, None),
    ('a) The hit rate of a 2R target with a 1R stop is tied to direction skill; it cannot be raised by moving the target alone. A closer final target (1.5R) is hit about 40%, 2R about 33%.', NF, None),
    ('b) Use the skip rules as a lot-size dial instead of a filter: full size in the good contexts, half size in the bad ones. You keep every signal and shift money to the better trades.', NF, None),
    ('c) Because TP4 depends on the day trending, a trail after TP2 on trend days, and taking profit at TP2-TP3 on range days, uses the day type you can see as the day develops.', NF, None),
    ('', NF, None),
    ('Caveats', BF, None),
    ('Signal-level study: the grid limit of one position per leg is ignored. No spread or commission. Many contexts were scanned (about 40 per setup), so a few of the "robust" ones can be luck; '
     'those confirmed on both periods with a gap of 3 points or more are the safest. Skip rules in "Skip rules" were chosen where both periods agree, so their test numbers are not a fully independent test. '
     'The Sniper fires only 8 times on H1 at defaults, so it has no H1 results.', GF, None),
]
r = 3
for t, f, fill in lines:
    c = ws.cell(r, 1, t); c.font = f; c.alignment = Alignment(wrap_text=True, vertical='top')
    if fill: c.fill = fill
    r += 1
ws.column_dimensions['A'].width = 170

# ---------------- Baseline
ws = wb.create_sheet('Baseline')
header(ws, 1, ['Setup', 'Timeframe', 'Filled signals', 'TP1 hit', 'TP2 hit', 'TP3 hit', 'TP4 hit', 'Stop before TP1', 'TP4 train 2021-23', 'TP4 test 2024-26',
               'Random-entry TP4 (1/(1+2))', 'TP4 minus random', 'TP4 2021', 'TP4 2022', 'TP4 2023', 'TP4 2024', 'TP4 2025', 'TP4 2026'],
       [20, 10, 12, 9, 9, 9, 9, 12, 12, 12, 14, 12, 9, 9, 9, 9, 9, 9])
r = 2
for a, tf in ORDER:
    v = R[(a, tf)]; al = v['all']; yr = dict((y, x['tp'][3]) for y, x in v['yearly'])
    put(ws, r, [NAME[a], TFN[tf], v['n']] + al['tp'] + [al['sl'], v['veto']['base_tr']['tp'][3], v['veto']['base_te']['tp'][3], 1 / 3, '=G%d-K%d' % (r, r)]
        + [yr.get(y) for y in range(2021, 2027)], fmt={i: P for i in range(4, 19)})
    ws.cell(r, 11).font = Font(name=F, color='0000FF'); r += 1
ws.cell(r + 1, 1, 'TP hit = the target was reached before the original stop (M1 path, stop first on a shared minute). Column K is the random-entry benchmark for a 2R target and 1R stop (input, blue).').font = GF
ws.freeze_panes = 'C2'

# ---------------- Scenarios (all named contexts, all TPs)
ws = wb.create_sheet('Scenarios')
header(ws, 1, ['Setup', 'Timeframe', 'Context', 'Case', 'Signals', 'TP1 hit', 'TP2 hit', 'TP3 hit', 'TP4 hit', 'Stop before TP1', 'TP4 train', 'TP4 test', 'Setup TP4 (all)', 'TP4 vs setup'],
       [18, 10, 48, 48, 9, 9, 9, 9, 9, 11, 10, 10, 11, 11])
r = 2
for a, tf in ORDER:
    v = R[(a, tf)]
    for g, rows in v['scen'].items():
        for lab, al, t1, t2 in rows:
            if al['n'] == 0: continue
            put(ws, r, [NAME[a], TFN[tf], g, lab, al['n']] + al['tp'] + [al['sl'], t1['tp'][3] if t1['n'] else None, t2['tp'][3] if t2['n'] else None,
                                                                 v['all']['tp'][3], '=I%d-M%d' % (r, r)], fmt={i: P for i in range(6, 15)})
            if al['n'] >= 100 and t1['n'] and t2['n']:
                dtr = t1['tp'][3] - v['veto']['base_tr']['tp'][3]; dte = t2['tp'][3] - v['veto']['base_te']['tp'][3]
                if dtr >= 0.025 and dte >= 0.025: ws.cell(r, 9).fill = GOOD
                if dtr <= -0.025 and dte <= -0.025: ws.cell(r, 9).fill = BAD
            r += 1
ws.cell(r + 1, 1, 'Green TP4 = at least 2.5 points better than the setup in BOTH train and test (100+ signals); red = at least 2.5 points worse in both. '
                  '"Hindsight" contexts use the whole day and are not known at entry: they show where TP4 hits come from, not a rule.').font = GF
ws.freeze_panes = 'E2'; ws.auto_filter.ref = 'A1:N%d' % (r - 1)

# ---------------- Robust contexts
ws = wb.create_sheet('Robust contexts')
header(ws, 1, ['Setup', 'Timeframe', 'Verdict', 'Context', 'Case', 'Signals', 'TP1 hit', 'TP2 hit', 'TP3 hit', 'TP4 hit', 'TP4 train', 'Setup TP4 train', 'TP4 test', 'Setup TP4 test',
               'Train gain', 'Test gain'], [18, 10, 9, 44, 46, 9, 9, 9, 9, 9, 10, 11, 10, 11, 10, 10])
r = 2
for k in ORDER:
    v = R[k]
    for g, lab, good, al, t1, t2 in sorted(ROB[k], key=lambda x: (not x[2], -(x[5]['tp'][3]))):
        put(ws, r, [NAME[k[0]], TFN[k[1]], 'favour' if good else 'skip', g, lab, al['n']] + al['tp'] +
            [t1['tp'][3], v['veto']['base_tr']['tp'][3], t2['tp'][3], v['veto']['base_te']['tp'][3], '=K%d-L%d' % (r, r), '=M%d-N%d' % (r, r)],
            fmt={i: P for i in range(7, 17)}, fill=GOOD if good else BAD)
        r += 1
ws.cell(r + 1, 1, 'Kept only if the case is at least 2.5 TP4 points away from the setup average in the same direction in both periods, with 80+ train and 60+ test signals.').font = GF
ws.freeze_panes = 'D2'

# ---------------- Skip rules
ws = wb.create_sheet('Skip rules')
header(ws, 1, ['Setup', 'Timeframe', 'Skip when (any of)', 'Signals kept train', 'Signals kept test', 'TP1 test before', 'TP1 test after', 'TP2 test before', 'TP2 test after',
               'TP3 test before', 'TP3 test after', 'TP4 train before', 'TP4 train after', 'TP4 test before', 'TP4 test after', 'TP4 test gain', 'Stop test before', 'Stop test after'],
       [18, 10, 80, 11, 11, 10, 10, 10, 10, 10, 10, 11, 11, 11, 11, 10, 10, 10])
r = 2
for k in ORDER:
    s = SKIP[k]
    if not s['rules']: continue
    put(ws, r, [NAME[k[0]], TFN[k[1]], '\n'.join(s['rules']), s['keep_tr'], s['keep_te'], s['bte']['tp'][0], s['te']['tp'][0], s['bte']['tp'][1], s['te']['tp'][1],
                s['bte']['tp'][2], s['te']['tp'][2], s['btr']['tp'][3], s['tr']['tp'][3], s['bte']['tp'][3], s['te']['tp'][3], '=O%d-N%d' % (r, r), s['bte']['sl'], s['te']['sl']],
        fmt={i: P for i in range(4, 19)})
    ws.cell(r, 3).alignment = Alignment(wrap_text=True, vertical='top'); ws.cell(r, 16).fill = GOOD if s['te']['tp'][3] > s['bte']['tp'][3] else BAD
    r += 1
ws.cell(r + 1, 1, 'The skip lists are the "skip" rows of "Robust contexts". Because those were chosen where both periods agree, the test numbers here are optimistic (not a fully independent test).').font = GF

# ---------------- Best rules (train-picked, test-checked)
ws = wb.create_sheet('Best rules')
header(ws, 1, ['Setup', 'Timeframe', 'Rule (trade only when)', 'Kept train', 'Kept test', 'TP4 train', 'Setup TP4 train', 'TP4 test', 'Setup TP4 test', 'TP1 test', 'TP2 test', 'TP3 test', 'Test gain'],
       [18, 10, 100, 10, 10, 10, 11, 10, 11, 10, 10, 10, 10])
r = 2
for k in ORDER:
    if k not in A: continue
    se = A[k]['search']
    for x in se['rules']:
        put(ws, r, [NAME[k[0]], TFN[k[1]], x['rule'], x['keep_tr'], x['keep_te'], x['tr']['tp'][3], se['base_tr']['tp'][3], x['te']['tp'][3], se['base_te']['tp'][3],
                    x['te']['tp'][0], x['te']['tp'][1], x['te']['tp'][2], '=H%d-I%d' % (r, r)], fmt={i: P for i in range(4, 14)})
        ws.cell(r, 13).fill = GOOD if x['te']['tp'][3] - se['base_te']['tp'][3] >= 0.02 else (BAD if x['te']['tp'][3] < se['base_te']['tp'][3] else PatternFill())
        r += 1
ws.cell(r + 1, 1, 'Single thresholds and pairs that keep at least half of the train signals, ranked by train TP4; the test column shows how many survive on new data.').font = GF
ws.freeze_panes = 'D2'

# ---------------- Model check
ws = wb.create_sheet('Model check')
header(ws, 1, ['Setup', 'Timeframe', 'Test AUC (0.5 = chance)', 'TP4 test, lowest 20% score', '2nd', '3rd', '4th', 'TP4 test, highest 20% score', 'Most used context measures',
               'Greedy skip rules (train)', 'Kept test', 'TP4 test before', 'TP4 test after'], [18, 10, 12, 12, 9, 9, 9, 12, 70, 70, 10, 11, 11])
r = 2
for k in ORDER:
    m = R[k]['model']; vt = R[k]['veto']
    put(ws, r, [NAME[k[0]], TFN[k[1]], m['auc'] if m else None] + (m['quint'] if m else [None] * 5) + [', '.join(m['imp'][:5]) if m else 'too few signals',
                '; '.join(vt['rules']) or 'none found', vt['keep_te'], vt['base_te']['tp'][3], vt['te']['tp'][3]], fmt={3: '0.000', 4: P, 5: P, 6: P, 7: P, 8: P, 11: P, 12: P, 13: P})
    r += 1
ws.cell(r + 1, 1, 'LightGBM on all context measures, trained on 2021-2023 to predict TP4, scored on 2024-2026. AUC near 0.5 means the context cannot rank the signals.').font = GF

# ---------------- Hindsight ceiling
ws = wb.create_sheet('Hindsight ceiling')
header(ws, 1, ['Setup', 'Timeframe', 'Whole-day case (not known at entry)', 'Signals', 'TP1 hit', 'TP2 hit', 'TP3 hit', 'TP4 hit', 'Stop before TP1'], [18, 10, 46, 9, 9, 9, 9, 9, 11])
r = 2
for k in ORDER:
    for g in ('Day type (hindsight, whole day)', 'Hindsight: day closes in the trade direction'):
        for lab, al, t1, t2 in R[k]['scen'][g]:
            if not al['n']: continue
            put(ws, r, [NAME[k[0]], TFN[k[1]], lab, al['n']] + al['tp'] + [al['sl']], fmt={i: P for i in range(5, 10)},
                fill=GOOD if al['tp'][3] >= 0.4 else (BAD if al['tp'][3] <= 0.25 else None))
            r += 1
ws.cell(r + 1, 1, 'Trend day = day body >= 55% of its range and range >= 0.8 x the 10-day average range; range day = body <= 25% of range or range < 0.7 x average. '
                  'Server days. This shows the ceiling: TP4 needs the day to run in the trade direction.').font = GF
ws.freeze_panes = 'D2'
wb.save(OUT)
print('saved', OUT)
