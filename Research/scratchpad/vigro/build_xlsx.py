"""builds Research/deliverables/Gold_2026_VIGRO_PRO_EA_Backtest.xlsx from results.json (run_variants.py) and calib_out.txt (calib.py)
usage: python3 -I build_xlsx.py [OUT.xlsx]"""
import os, sys, json, re, datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.chart.series import SeriesLabel
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils import get_column_letter as CL

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, 'Research', 'deliverables', 'Gold_2026_VIGRO_PRO_EA_Backtest.xlsx')
R = json.load(open(os.path.join(HERE, 'results.json')))

FN = 'Arial'
def font(**k):
    return Font(name=FN, **k)
HFILL = PatternFill('solid', fgColor='1F4E78'); HFONT = font(bold=True, color='FFFFFF')
SUBFILL = PatternFill('solid', fgColor='D9E1F2')
GOOD = PatternFill('solid', fgColor='E2EFDA'); BAD = PatternFill('solid', fgColor='FCE4D6'); NOTE = PatternFill('solid', fgColor='FFF2CC')
INPUT = font(color='0000FF'); NOTEF = font(italic=True, color='555555', size=9); BOLD = font(bold=True); NORMAL = font()
THIN = Side(style='thin', color='BFBFBF'); BOX = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
WRAP = Alignment(wrap_text=True, vertical='top'); CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)
MONEY = '$#,##0.00;-$#,##0.00;$0.00'; MONEY0 = '$#,##0;-$#,##0;$0'; PCT = '0.0%'; DTF = 'yyyy-mm-dd hh:mm'
BLUE, ORANGE = '257DE0', 'F47230'          # categorical slots 1 and 2 (validated: dataviz validate_palette.js, light mode)
TF_ORDER = {'M15': 0, 'M30': 1, 'H1': 2, 'H4': 3}


def P(s):
    return dt.datetime.strptime(s, '%Y-%m-%d %H:%M')


def hdr(ws, row, cols, texts, height=30):
    for c, t in zip(cols, texts):
        x = ws.cell(row=row, column=c, value=t)
        x.font = HFONT; x.fill = HFILL; x.alignment = CENTER; x.border = BOX
    ws.row_dimensions[row].height = height


def put(ws, ref, v, f=NORMAL, fmt=None, fill=None, al=None, border=False):
    x = ws[ref]; x.value = v; x.font = f
    if fmt:
        x.number_format = fmt
    if fill:
        x.fill = fill
    if al:
        x.alignment = al
    if border:
        x.border = BOX
    return x


# ---------------------------------------------------------------- data
V0 = R['variants'][0]; assert V0['key'] == 'main'
seeds = R['seeds']
bn = {s: b['net'] for s, b in zip(seeds, V0['bridge'])}
med = sorted(seeds, key=lambda s: bn[s])[len(seeds) // 2]
medb = V0['bridge'][seeds.index(med)]
real = {(t['tf'], t['placed']): t for t in R['main_bridge_trades'][str(med)]}
rows = sorted(R['main_trades'], key=lambda t: (t['opened'], t['placed'], TF_ORDER[t['tf']]))
assert set(real) == {(t['tf'], t['placed']) for t in rows}, 'the two price models must have the same trades'
n = len(rows); F0, L0 = 3, 2 + n
first_day, last_day = P(R['first']).strftime('%d %b %Y').lstrip('0'), P(R['last']).strftime('%d %b %Y').lstrip('0')

wb = Workbook()
ws = wb.active; ws.title = 'Summary'
wt = wb.create_sheet('Trades'); wm = wb.create_sheet('Monthly'); wf = wb.create_sheet('By timeframe')
wv = wb.create_sheet('Variants'); wr = wb.create_sheet('Settings & rules')
START, CONTRACT, COMM = 'Summary!$B$5', 'Summary!$B$6', 'Summary!$B$7'

# ---------------------------------------------------------------- Trades
grp = [(1, 8, 'Trade (the same in both price models)'), (9, 16, "1-minute candle model (like MT5 '1 minute OHLC')"),
       (17, 24, 'Realistic price path inside each minute (run with seed %d, the median of %d runs)' % (med, len(seeds)))]
for a, b, t in grp:
    wt.merge_cells(start_row=1, start_column=a, end_row=1, end_column=b)
    x = wt.cell(row=1, column=a, value=t); x.font = BOLD; x.fill = SUBFILL; x.alignment = CENTER
wt.row_dimensions[1].height = 22
cols = ['No.', 'Timeframe', 'Side', 'Order placed (server time)', 'Opened (server time)', 'Entry price', 'Initial stop loss', 'Lots',
        'Closed', 'Exit price', 'Exit reason', 'Profit ($)', 'Balance ($)', 'Peak balance ($)', 'Drawdown ($)', 'Same minute (1 = yes)',
        'Closed', 'Exit price', 'Exit reason', 'Profit ($)', 'Balance ($)', 'Peak balance ($)', 'Drawdown ($)', 'Same minute (1 = yes)']
hdr(wt, 2, range(1, 25), cols, height=42)
for k, t in enumerate(rows):
    i = F0 + k; q = real[(t['tf'], t['placed'])]
    vals = [k + 1, t['tf'], t['side'], P(t['placed']), P(t['opened']), t['entry'], t['sl0'], t['lots'],
            P(t['closed']), t['exit'], t['reason'], None, None, None, None, None,
            P(q['closed']), q['exit'], q['reason'], None, None, None, None, None]
    for c, v in enumerate(vals, 1):
        if v is not None:
            wt.cell(row=i, column=c, value=v).font = NORMAL
    for pc, xc, bc, kc, dc, sc, cc in (('L', 'J', 'M', 'N', 'O', 'P', 'I'), ('T', 'R', 'U', 'V', 'W', 'X', 'Q')):
        wt[f'{pc}{i}'] = f'=IF($C{i}="Buy",{xc}{i}-$F{i},$F{i}-{xc}{i})*$H{i}*{CONTRACT}-$H{i}*{COMM}'
        wt[f'{bc}{i}'] = f'={START}+{pc}{i}' if k == 0 else f'={bc}{i - 1}+{pc}{i}'
        wt[f'{kc}{i}'] = f'=MAX({START},{bc}{i})' if k == 0 else f'=MAX({kc}{i - 1},{bc}{i})'
        wt[f'{dc}{i}'] = f'={kc}{i}-{bc}{i}'
        wt[f'{sc}{i}'] = f'=IF(ROUND(({cc}{i}-$E{i})*1440,0)=0,1,0)'
        for c in (pc, bc, kc, dc, sc):
            wt[f'{c}{i}'].font = NORMAL
    for c in 'DEIQ':
        wt[f'{c}{i}'].number_format = DTF
    for c in 'FGJR':
        wt[f'{c}{i}'].number_format = '0.00'
    wt[f'H{i}'].number_format = '0.00'
    for c in 'LMNOTUVW':
        wt[f'{c}{i}'].number_format = MONEY
for c in 'LT':
    rg = f'{c}{F0}:{c}{L0}'
    wt.conditional_formatting.add(rg, CellIsRule(operator='greaterThan', formula=['0'], fill=GOOD))
    wt.conditional_formatting.add(rg, CellIsRule(operator='lessThan', formula=['0'], fill=BAD))
widths = [6, 10, 7, 17, 17, 11, 11, 7, 17, 11, 13, 11, 12, 12, 11, 10, 17, 11, 13, 11, 12, 12, 11, 10]
for c, w in enumerate(widths, 1):
    wt.column_dimensions[CL(c)].width = w
wt.freeze_panes = 'D3'
nr = L0 + 2
put(wt, f'A{nr}', 'Profit = (exit - entry) x lots x contract size - lots x commission, for a sell (entry - exit). Contract size and commission are '
    'inputs on the Summary sheet. Balance runs in the order the trades opened. Times are broker server time (GMT+2 / GMT+3).', NOTEF)
put(wt, f'A{nr + 1}', 'Entries, exits and reasons come from the backtest script (vigro_bt.py); the sheet recomputes profit, balance and drawdown '
    'from them.', NOTEF)


def T(c):
    return f'Trades!${c}${F0}:${c}${L0}'


# ---------------------------------------------------------------- Variants (static, written before Summary so Summary can point at it)
put(wv, 'A1', 'How much the result depends on the reading of the inputs', font(bold=True, size=14))
put(wv, 'A2', 'Each row changes one thing from the main reading. Values computed by run_variants.py (static numbers, not formulas). '
    "'1-minute model' = price inside each minute goes open-low-high-close or open-high-low-close; 'realistic' = random walk inside each "
    'minute, %d runs with different random seeds. Zero commission.' % len(seeds), NOTEF)
wv.merge_cells('A2:N2'); wv['A2'].alignment = WRAP; wv.row_dimensions[2].height = 30
vh = ['Variant', 'What changes from the main reading', 'Orders placed', 'Trades', 'Win rate', 'Stop-loss exits', 'Net profit, 1-minute model ($)',
      'Profit factor, 1-minute model', 'Max drawdown incl. open trades, 1-minute model ($)', 'Net profit, realistic: average of runs ($)',
      'Realistic: lowest run ($)', 'Realistic: highest run ($)', 'Realistic: average win ($)', 'Realistic: max drawdown incl. open trades, worst run ($)']
hdr(wv, 3, range(1, 15), vh, height=80)
VROW = {}
names = {'main': 'Main reading', 'pip001': 'Pip = $0.01', 'exp1': 'Order lives one candle', 'market': 'Market entry', 'one': 'One at a time',
         'macd0': 'MACD vs zero', 'lots': 'H4 lot 0.02', 'spread2': 'Double spread', 'trail100': 'Wider trailing (what-if)'}
for j, v in enumerate(R['variants']):
    i = 4 + j; VROW[v['key']] = i; o = v['ohlc']; b = v['bridge']
    nets = [x['net'] for x in b]
    vals = [names[v['key']], v['label'], o['placed'], o['n'], o['win_rate'], o['sl_hits'], o['net'], o['pf'], o['max_eq_dd'],
            sum(nets) / len(nets), min(nets), max(nets), sum(x['avg_win'] for x in b) / len(b), max(x['max_eq_dd'] for x in b)]
    fm = [None, None, '#,##0', '#,##0', PCT, '#,##0', MONEY, '0.00', MONEY, MONEY, MONEY, MONEY, MONEY, MONEY]
    for c, (x, f) in enumerate(zip(vals, fm), 1):
        cell = wv.cell(row=i, column=c, value=x); cell.font = BOLD if v['key'] == 'main' else NORMAL; cell.border = BOX
        if f:
            cell.number_format = f
        cell.alignment = Alignment(wrap_text=(c == 2), vertical='center')
    wv.cell(row=i, column=10).fill = GOOD if vals[9] > 0 else BAD
    wv.row_dimensions[i].height = 30
vn = 4 + len(R['variants']) + 1
notes_v = [
    'Pip = $0.01: the trailing stop would be $0.10, smaller than the spread. Neither model can judge stops that small on 1-minute data; '
    'treat that row as a rough guide only.',
    'Order lives one candle: the stop order is deleted when the next candle of its timeframe closes, filled or not.',
    'Market entry: the order opens at once when the candle closes with a signal, without waiting for price to travel 200 pips.',
    'One at a time: the four timeframes share one slot instead of one each.',
    'Wider trailing is NOT your setting: it shows how much of the result comes from the $1 trailing stop. It is one what-if on one year, '
    'not a tested improvement.',
    'Max drawdown incl. open trades is measured on every 1-minute close; it is the deepest fall of equity from its previous high.']
for k, t in enumerate(notes_v):
    put(wv, f'A{vn + k}', t, NOTEF); wv.merge_cells(start_row=vn + k, start_column=1, end_row=vn + k, end_column=14)
for c, w in enumerate([22, 46, 9, 8, 8, 9, 13, 11, 14, 14, 12, 12, 12, 15], 1):
    wv.column_dimensions[CL(c)].width = w
wv.freeze_panes = 'C4'

# ---------------------------------------------------------------- Summary
put(ws, 'A1', 'VIGRO-PRO EA V7 (7.77): rebuilt rules backtested on gold, %s - %s' % (first_day, last_day), font(bold=True, size=14))
put(ws, 'A2', 'GOLD 1-minute candles with the real spread of each candle (%s candles). Inputs as in your photos: 0.01 lot, M15 + M30 + H1 + H4, '
    'entry 200 pips, stop loss 500 pips, trailing 10 / 10 pips, session 08-22.' % format(R['m1_bars_2026'], ','), NOTEF)
ws.merge_cells('A2:D2'); ws['A2'].alignment = WRAP; ws.row_dimensions[2].height = 26
put(ws, 'A3', 'This is NOT the real EA. Its code is not available, so its rules were rebuilt from the input names (sheet Settings & rules). '
    'The numbers show what those rules would have done; the real EA may differ. Confirm in MT5: Strategy Tester, "Every tick based on real '
    'ticks", same inputs.', font(bold=True, color='9C5700'), fill=NOTE, al=WRAP)
ws.merge_cells('A3:D3'); ws.row_dimensions[3].height = 44
put(ws, 'A5', 'Starting balance ($)', BOLD); put(ws, 'B5', 1000, INPUT, MONEY0, border=True)
put(ws, 'C5', 'assumed; the test trades a fixed 0.01 lot, so the balance does not change the trades', NOTEF)
put(ws, 'A6', 'Contract size (ounces per 1.00 lot)', BOLD); put(ws, 'B6', 100, INPUT, '#,##0', border=True)
put(ws, 'C6', 'usual for gold CFDs: 0.01 lot = 1 ounce, so a $1 move = $1', NOTEF)
put(ws, 'A7', 'Commission per 1.00 lot, round trip ($)', BOLD); put(ws, 'B7', 0, INPUT, MONEY, border=True)
put(ws, 'C7', 'set to your broker\'s; 0 = spread-only account', NOTEF)
put(ws, 'A8', 'Blue cells are inputs you can change. Everything else is calculated from the Trades sheet, except the cells marked "script".', NOTEF)
hdr(ws, 10, range(1, 5), ['Result', '1-minute candle model', 'Realistic price path', 'Note'])
pr = {'B': ('L', 'K', 'O', 'P'), 'C': ('T', 'S', 'W', 'X')}
meas = [
    ('Trades', lambda c, p: f'=COUNT({T(p[0])})', '#,##0', ''),
    ('Winning trades', lambda c, p: f'=COUNTIF({T(p[0])},">0")', '#,##0', ''),
    ('Losing trades', lambda c, p: f'=COUNTIF({T(p[0])},"<0")', '#,##0', ''),
    ('Win rate', lambda c, p: f'=IFERROR({c}12/{c}11,0)', PCT, ''),
    ('Stop-loss exits (-500 pips)', lambda c, p: f'=COUNTIF({T(p[1])},"Stop loss")', '#,##0', ''),
    ('Trailing-stop exits', lambda c, p: f'=COUNTIF({T(p[1])},"Trailing stop")', '#,##0', ''),
    ('Net profit ($)', lambda c, p: f'=SUM({T(p[0])})', MONEY, ''),
    ('Return on starting balance', lambda c, p: f'=IFERROR({c}17/$B$5,0)', PCT, ''),
    ('Ending balance ($)', lambda c, p: f'=$B$5+{c}17', MONEY, ''),
    ('Gross profit ($)', lambda c, p: f'=SUMIF({T(p[0])},">0")', MONEY, ''),
    ('Gross loss ($)', lambda c, p: f'=SUMIF({T(p[0])},"<0")', MONEY, ''),
    ('Profit factor', lambda c, p: f'=IFERROR({c}20/-{c}21,"no losses")', '0.00', 'gross profit / gross loss'),
    ('Average win ($)', lambda c, p: f'=IFERROR(AVERAGEIF({T(p[0])},">0"),0)', MONEY, ''),
    ('Average loss ($)', lambda c, p: f'=IFERROR(AVERAGEIF({T(p[0])},"<0"),0)', MONEY, ''),
    ('Largest win ($)', lambda c, p: f'=MAX({T(p[0])})', MONEY, ''),
    ('Largest loss ($)', lambda c, p: f'=MIN({T(p[0])})', MONEY, ''),
    ('Average wins needed to repay one average loss', lambda c, p: f'=IFERROR(-{c}24/{c}23,0)', '0.0', ''),
    ('Max drawdown, closed trades ($)', lambda c, p: f'=MAX({T(p[2])})', MONEY, 'from the running balance on the Trades sheet'),
    ('Max drawdown, closed trades (% of starting balance)', lambda c, p: f'=IFERROR({c}28/$B$5,0)', PCT, ''),
    ('Max drawdown incl. open trades ($)', None, MONEY, 'script: equity on every 1-minute close, zero commission'),
    ('Trades opened and closed in the same minute', lambda c, p: f'=SUM({T(p[3])})', '#,##0', ''),
    ('Profit from those same-minute trades ($)', lambda c, p: f'=SUMIF({T(p[3])},1,{T(p[0])})', MONEY,
     'a 4-point candle cannot show the wiggles inside a minute'),
]
for k, (lab, fn, fm, note) in enumerate(meas):
    i = 11 + k
    put(ws, f'A{i}', lab, BOLD if lab in ('Net profit ($)', 'Max drawdown incl. open trades ($)') else NORMAL, border=True)
    for c in 'BC':
        if fn is None:
            v = V0['ohlc']['max_eq_dd'] if c == 'B' else medb['max_eq_dd']
            put(ws, f'{c}{i}', v, NORMAL, fm, border=True)
        else:
            put(ws, f'{c}{i}', fn(c, pr[c]), BOLD if lab == 'Net profit ($)' else NORMAL, fm, border=True)
    put(ws, f'D{i}', note, NOTEF, border=True)
i = 11 + len(meas)
for k, (lab, v) in enumerate((('Realistic path, %d random runs: lowest net ($)' % len(seeds), min(bn.values())),
                              ('Realistic path, %d random runs: average net ($)' % len(seeds), sum(bn.values()) / len(bn)),
                              ('Realistic path, %d random runs: highest net ($)' % len(seeds), max(bn.values())))):
    put(ws, f'A{i + k}', lab, NORMAL, border=True); put(ws, f'B{i + k}', 'n/a', NOTEF, border=True, al=Alignment(horizontal='right'))
    put(ws, f'C{i + k}', v, NORMAL, MONEY, border=True); put(ws, f'D{i + k}', 'script: zero commission', NOTEF, border=True)
RR = {lab: 11 + k for k, (lab, _, _, _) in enumerate(meas)}
lo_r, avg_r, hi_r = i, i + 1, i + 2
ws['C17'].fill = GOOD; ws['B17'].fill = GOOD
j = hi_r + 2
put(ws, f'A{j}', 'What the results say', font(bold=True, size=12))
mk = VROW['market']; tr = VROW['trail100']
bul = [
    f'="Under the main reading the rebuilt EA made "&B11&" trades: "&B12&" winners and "&B15&" full stop losses of "&TEXT(-B24,"$0")&" each."',
    f'="1-minute candle model: net "&TEXT(B17,"$#,##0")&" ("&TEXT(B18,"0%")&" of the starting balance), average win "&TEXT(B23,"$0.00")&"."',
    f'="But "&B31&" trades opened and closed inside the same minute and made "&TEXT(B32,"$#,##0")&" of that. With a $1 trailing stop, a '
    f'4-point candle cannot show whether the stop survives the wiggles inside the minute, so this model flatters the EA."',
    f'="Realistic price path inside each minute: net "&TEXT(C17,"$#,##0")&" ("&TEXT(C18,"0%")&"), average win "&TEXT(C23,"$0.00")&". '
    f'{len(seeds)} random runs at zero commission: "&TEXT(C{lo_r},"$#,##0")&" to "&TEXT(C{hi_r},"$#,##0")&"."',
    f'="One stop loss wipes out about "&TEXT(C27,"0")&" average wins (realistic), so everything rests on how rarely the 500-pip stop is hit '
    f'(here "&C15&" times in 9 months)."',
    f'="The 200-pip wait before entry matters: with plain market orders the realistic result is "&TEXT(Variants!J{mk},"$#,##0")&" '
    f'(sheet Variants)."',
    'Use these numbers as a rough guide only: the rules are a reconstruction, and the result depends on how the inputs are read (sheet Variants).',
]
for k, b in enumerate(bul):
    put(ws, f'A{j + 1 + k}', b, NORMAL, al=WRAP); ws.merge_cells(start_row=j + 1 + k, start_column=1, end_row=j + 1 + k, end_column=4)
    ws.row_dimensions[j + 1 + k].height = 30
for c, w in zip('ABCD', (46, 22, 22, 52)):
    ws.column_dimensions[c].width = w
ch = LineChart(); ch.title = 'Balance after each trade ($), in the order the trades opened'
ch.y_axis.title = 'Balance ($)'; ch.x_axis.title = 'Trade number'; ch.height = 9.5; ch.width = 20
for col, name, color in ((13, '1-minute candle model', BLUE), (21, 'Realistic price path', ORANGE)):
    ch.add_data(Reference(wt, min_col=col, min_row=F0, max_row=L0), titles_from_data=False)
    s = ch.series[-1]; s.tx = SeriesLabel(v=name); s.smooth = False; s.marker.symbol = 'none'
    s.graphicalProperties.line.solidFill = color; s.graphicalProperties.line.width = 22000
ch.set_categories(Reference(wt, min_col=1, min_row=F0, max_row=L0))
ch.x_axis.tickLblSkip = 50; ch.x_axis.tickMarkSkip = 50; ch.legend.position = 'b'
ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill='D9D9D9'))
ch.x_axis.delete = False; ch.y_axis.delete = False
ws.add_chart(ch, 'F10')

# ---------------------------------------------------------------- Monthly
put(wm, 'A1', 'Results by month (month the trade opened)', font(bold=True, size=14))
hdr(wm, 3, range(1, 9), ['Month', 'Trades', 'Wins', 'Stop-loss exits', 'Net profit, 1-minute model ($)', 'Net profit, realistic ($)',
                        'Balance at month end, 1-minute model ($)', 'Balance at month end, realistic ($)'], height=44)
months = sorted({P(t['opened']).replace(day=1, hour=0, minute=0) for t in rows})
for k, m in enumerate(months):
    i = 4 + k
    put(wm, f'A{i}', m, NORMAL, 'mmm yyyy', border=True)
    rng = f'{T("E")},">="&$A{i},{T("E")},"<"&DATE(YEAR($A{i}),MONTH($A{i})+1,1)'
    put(wm, f'B{i}', f'=COUNTIFS({rng})', NORMAL, '#,##0', border=True)
    put(wm, f'C{i}', f'=COUNTIFS({rng},{T("L")},">0")', NORMAL, '#,##0', border=True)
    put(wm, f'D{i}', f'=COUNTIFS({rng},{T("K")},"Stop loss")', NORMAL, '#,##0', border=True)
    put(wm, f'E{i}', f'=SUMIFS({T("L")},{rng})', NORMAL, MONEY, border=True)
    put(wm, f'F{i}', f'=SUMIFS({T("T")},{rng})', NORMAL, MONEY, border=True)
    put(wm, f'G{i}', f'={START}+SUM($E$4:E{i})', NORMAL, MONEY, border=True)
    put(wm, f'H{i}', f'={START}+SUM($F$4:F{i})', NORMAL, MONEY, border=True)
lm = 3 + len(months); tt = lm + 1
put(wm, f'A{tt}', 'Total', BOLD, border=True)
for c in 'BCDEF':
    put(wm, f'{c}{tt}', f'=SUM({c}4:{c}{lm})', BOLD, MONEY if c in 'EF' else '#,##0', border=True)
put(wm, f'A{tt + 1}', 'Check vs Summary (1 = equal)', NOTEF)
put(wm, f'E{tt + 1}', f'=IF(ABS(E{tt}-Summary!B17)<0.005,1,0)', NOTEF); put(wm, f'F{tt + 1}', f'=IF(ABS(F{tt}-Summary!C17)<0.005,1,0)', NOTEF)
put(wm, f'A{tt + 2}', 'October 2026 has only 2 trading days of data (1-2 Oct).', NOTEF)
for c in 'EF':
    rg = f'{c}4:{c}{lm}'
    wm.conditional_formatting.add(rg, CellIsRule(operator='greaterThan', formula=['0'], fill=GOOD))
    wm.conditional_formatting.add(rg, CellIsRule(operator='lessThan', formula=['0'], fill=BAD))
for c, w in zip('ABCDEFGH', (11, 8, 8, 10, 15, 15, 17, 17)):
    wm.column_dimensions[c].width = w
bc = BarChart(); bc.type = 'col'; bc.grouping = 'clustered'; bc.title = 'Net profit by month ($)'; bc.height = 8.5; bc.width = 18
bc.y_axis.title = '$'; bc.gapWidth = 60; bc.overlap = -10
for col, name, color in ((5, '1-minute candle model', BLUE), (6, 'Realistic price path', ORANGE)):
    bc.add_data(Reference(wm, min_col=col, min_row=4, max_row=lm), titles_from_data=False)
    s = bc.series[-1]; s.tx = SeriesLabel(v=name); s.graphicalProperties.solidFill = color; s.graphicalProperties.line.noFill = True
bc.set_categories(Reference(wm, min_col=1, min_row=4, max_row=lm)); bc.legend.position = 'b'
bc.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill='D9D9D9'))
bc.x_axis.delete = False; bc.y_axis.delete = False; bc.x_axis.tickLblPos = 'low'
wm.add_chart(bc, 'J3')

# ---------------------------------------------------------------- By timeframe
put(wf, 'A1', 'Results by timeframe and by side', font(bold=True, size=14))
hdr(wf, 3, range(1, 12), ['Timeframe', 'Orders placed (script)', 'Trades (filled orders)', 'Fill rate', 'Wins', 'Stop-loss exits',
                         'Net profit, 1-minute model ($)', 'Net profit, realistic ($)', 'Average win, 1-minute model ($)',
                         'Average win, realistic ($)', 'Lot used'], height=44)
for k, tf in enumerate(('M15', 'M30', 'H1', 'H4')):
    i = 4 + k
    put(wf, f'A{i}', tf, BOLD, border=True)
    put(wf, f'B{i}', R['orders_by_tf'][tf], NORMAL, '#,##0', border=True)
    put(wf, f'C{i}', f'=COUNTIF({T("B")},$A{i})', NORMAL, '#,##0', border=True)
    put(wf, f'D{i}', f'=IFERROR(C{i}/B{i},0)', NORMAL, PCT, border=True)
    put(wf, f'E{i}', f'=COUNTIFS({T("B")},$A{i},{T("L")},">0")', NORMAL, '#,##0', border=True)
    put(wf, f'F{i}', f'=COUNTIFS({T("B")},$A{i},{T("K")},"Stop loss")', NORMAL, '#,##0', border=True)
    put(wf, f'G{i}', f'=SUMIFS({T("L")},{T("B")},$A{i})', NORMAL, MONEY, border=True)
    put(wf, f'H{i}', f'=SUMIFS({T("T")},{T("B")},$A{i})', NORMAL, MONEY, border=True)
    put(wf, f'I{i}', f'=IFERROR(AVERAGEIFS({T("L")},{T("B")},$A{i},{T("L")},">0"),0)', NORMAL, MONEY, border=True)
    put(wf, f'J{i}', f'=IFERROR(AVERAGEIFS({T("T")},{T("B")},$A{i},{T("T")},">0"),0)', NORMAL, MONEY, border=True)
    put(wf, f'K{i}', f'=IFERROR(AVERAGEIF({T("B")},$A{i},{T("H")}),0)', NORMAL, '0.00', border=True)
put(wf, 'A8', 'Total', BOLD, border=True)
for c in 'BCEFGH':
    put(wf, f'{c}8', f'=SUM({c}4:{c}7)', BOLD, MONEY if c in 'GH' else '#,##0', border=True)
put(wf, 'D8', '=IFERROR(C8/B8,0)', BOLD, PCT, border=True)
put(wf, 'A9', 'Orders placed comes from the script (unfilled orders are not on the Trades sheet). An order fills only if price travels 200 pips '
    '($20) while its signal holds; the rest were cancelled.', NOTEF)
hdr(wf, 11, range(1, 7), ['Side', 'Trades', 'Wins', 'Stop-loss exits', 'Net profit, 1-minute model ($)', 'Net profit, realistic ($)'], height=44)
for k, sd in enumerate(('Buy', 'Sell')):
    i = 12 + k
    put(wf, f'A{i}', sd, BOLD, border=True)
    put(wf, f'B{i}', f'=COUNTIF({T("C")},$A{i})', NORMAL, '#,##0', border=True)
    put(wf, f'C{i}', f'=COUNTIFS({T("C")},$A{i},{T("L")},">0")', NORMAL, '#,##0', border=True)
    put(wf, f'D{i}', f'=COUNTIFS({T("C")},$A{i},{T("K")},"Stop loss")', NORMAL, '#,##0', border=True)
    put(wf, f'E{i}', f'=SUMIFS({T("L")},{T("C")},$A{i})', NORMAL, MONEY, border=True)
    put(wf, f'F{i}', f'=SUMIFS({T("T")},{T("C")},$A{i})', NORMAL, MONEY, border=True)
for c, w in zip('ABCDEFGHIJK', (11, 12, 12, 9, 8, 10, 15, 15, 15, 15, 9)):
    wf.column_dimensions[c].width = w

# ---------------------------------------------------------------- Settings & rules
cal = open(os.path.join(HERE, 'calib_out.txt')).read()
cal_real = re.search(r'mean ([\d.]+) median [\d.]+ \| share of 1-min ranges >= \$1: ([\d.]+)', cal)
cal_rows = re.findall(r'kappa ([\d.]+): mean ([\d.]+) median [\d.]+ \| share >= \$1: ([\d.]+)', cal)
cfg = R['cfg']
put(wr, 'A1', 'Settings as read from your photos, and how the test uses them', font(bold=True, size=14))
r0 = 3
hdr(wr, r0, range(1, 5), ['Group', 'Input (as read)', 'Value', 'How this test uses it'])
inputs = [
    ('Capital & risk', 'Fixed lot', '0.01', 'Base lot of every order.'),
    ('Capital & risk', '"Let account balance determine the volume"', 'false', 'Off, so the 2% risk input is not used: every order uses the fixed lot.'),
    ('Capital & risk', 'Risk per trade', '2.0%', 'Not used (balance sizing is off).'),
    ('Session', 'Session filter / opens / closes', 'on / 8 / 22', 'New orders only from 08:00 to 21:59 server time. Unfilled orders are deleted '
     'outside it; open trades stay open.'),
    ('Timeframes', 'M15 / M30 / H1 / H4', 'all on', 'Each timeframe makes its own signals and orders.'),
    ('Timeframes', 'Weights ("Greater trust, greater stake")', '0.5 / 0.75 / 1.0 / 1.5', 'Lot = 0.01 x weight, rounded down to 0.01, so every '
     'order is 0.01 lot (variant: H4 rounds up to 0.02).'),
    ('Orders', '"Let price travel this far to prove intent"', '200 pips', 'Buy stop 200 pips ($20) above the ask, sell stop 200 pips below the bid, '
     'placed when a candle closes with a signal.'),
    ('Orders', 'Stop loss ("Define the Exit Before the Entrance")', '500 pips', '$50 from the fill price, set with the order.'),
    ('Orders', 'Take profit', '0', 'None: a trade ends at the stop loss or the trailing stop.'),
    ('Trailing stop', 'Trailing / start / gap', 'on / 10 / 10 pips', 'Once a trade is 10 pips ($1) in profit, the stop goes 10 pips behind the best '
     'price reached and only moves forward. At +10 pips that is breakeven.'),
    ('Pause (TEMPERANCE)', 'Pause / minutes / candles', 'on / 60 (never under 30) / 3', 'A new order needs 60 minutes since the last new order on '
     'any timeframe, and 3 candles of its own timeframe since its last order.'),
    ('Trend', '"Honour the prevailing trend" / compass', 'on / on', 'Buy only if EMA 20 > EMA 50, close > EMA 200 and close > compass EMA 20. '
     'Sell: the mirror image.'),
    ('Trend', 'Compass / fast / slow / grand-trend EMA, method', '20 / 20 / 50 / 200, Exponential', 'Exponential moving averages of candle closes.'),
    ('Momentum', 'Momentum "must not oppose" / RSI period / ceiling / floor', 'on / 14 / 70 / 30', 'No buy when RSI(14) >= 70, no sell when RSI(14) <= 30.'),
    ('Momentum', 'MACD fast / slow / signal', '12 / 26 / 9', 'No buy when the MACD line is below its signal line, no sell when above '
     '(variant: MACD line vs zero).'),
    ('Identity', 'Magic number / tolerated price deviation', '94329987 / 3 points', 'Not needed in a backtest.'),
    ('Dashboard, NEURAL FX', 'Size, frame rate, crosshair, VWAP, swing zones, volume profile, animations ...', 'visual', 'Visual only; nothing in the '
     'inputs suggests they change the trades. Not modelled.'),
]
for k, row in enumerate(inputs):
    i = r0 + 1 + k
    for c, v in enumerate(row, 1):
        x = wr.cell(row=i, column=c, value=v); x.font = NORMAL; x.alignment = WRAP; x.border = BOX
r1 = r0 + len(inputs) + 2
put(wr, f'A{r1}', 'Choices the inputs do not settle (each is a row on the Variants sheet)', font(bold=True, size=12))
hdr(wr, r1 + 1, range(1, 5), ['Question', 'Main reading', 'Variant tested', 'Why'])
choices = [
    ('Size of one pip', '$0.10 (10 points)', '$0.01', 'Most gold EAs count a pip as 10 points. With $0.01 the stop loss would be only $5.'),
    ('Entry', 'stop order 200 pips away', 'market order at the signal', '"Let price travel ... to prove intent" reads as a stop order.'),
    ('How long an unfilled order lives', 'while its signal holds', 'one candle', 'Deleted when a candle of its timeframe closes without the signal, '
     'or outside the session.'),
    ('Orders per timeframe', 'one each (up to 4 open)', 'one at a time in total', 'Each timeframe is switched on separately.'),
    ('MACD "must not oppose"', 'MACD line vs signal line', 'MACD line vs zero', 'Both are common.'),
    ('Lot rounding', 'down (all 0.01)', 'H4 = 0.02', '0.01 x 1.5 = 0.015 is not a valid lot; brokers round it either way.'),
]
for k, row in enumerate(choices):
    i = r1 + 2 + k
    for c, v in enumerate(row, 1):
        x = wr.cell(row=i, column=c, value=v); x.font = NORMAL; x.alignment = WRAP; x.border = BOX
r2 = r1 + 2 + len(choices) + 1
put(wr, f'A{r2}', 'How the test was run', font(bold=True, size=12))
how = [
    ('Data', 'GOLD 1-minute bid candles with the spread of each candle, %s to %s (%s candles), broker server time (GMT+2 / GMT+3). '
     'Indicators warmed up from 1 June 2025.' % (first_day, last_day, format(R['m1_bars_2026'], ','))),
    ('Timeframe candles', 'Built from the 1-minute candles in server time (H4 candles start at midnight). A signal is read when a candle closes '
     'and acted on at the open of the next minute.'),
    ('Prices', 'Buys fill at the ask (bid + spread) and close at the bid; sells the reverse. Spread = the candle\'s own spread, at least $0.10 '
     '(median $0.15).'),
    ('Money', '0.01 lot = 1 ounce, so a $1 move = $1. No swap. Commission: input on the Summary sheet (default 0).'),
    ('Fills', 'A stop order or a stop loss fills at its price; if a minute opens beyond it (a gap), at that open.'),
    ('Price inside a minute, model 1', '1-minute candle model: open -> low -> high -> close for an up candle, open -> high -> low -> close for a down '
     'candle, like MT5\'s "1 minute OHLC" tester mode. Only 4 prices a minute.'),
    ('Price inside a minute, model 2', 'Realistic: a random walk of %d steps a minute (about %d price changes a second) that starts at the open, '
     'ends at the close and touches exactly the high and the low. The times of the high and the low come from a free random walk from open '
     'to close, so up candles tend to make their low first. Noise per step = %.1f x candle range / square root of %d.'
     % (cfg['path_n'], cfg['path_n'] // 60, cfg['kappa'], cfg['path_n'])),
    ('Why model 2 matters', 'The trailing stop is $1, about half of a typical 1-minute gold candle ($2). Whether it survives the wiggles inside a '
     'minute decides most of the result, and a 4-point candle has no wiggles.'),
    ('Noise level (calibration)', 'Chosen on 2025 data, not the test year: 20,000 five-minute candles (08-22 server time) were rebuilt with the '
     'random walk and cut into 1-minute candles. At %.1f the simulated 1-minute candles are as rough as the real ones (table below).'
     % cfg['kappa']),
    ('Repeats', '%d runs with different random seeds; the Trades sheet shows the median run (seed %d).' % (len(seeds), med)),
    ('Not modelled', 'Broker minimum stop distance, delays in moving the stop, requotes (3-point deviation), extra slippage in fast markets, swaps. '
     'All of these would make real results somewhat worse.'),
]
for k, (a, b) in enumerate(how):
    i = r2 + 1 + k
    x = wr.cell(row=i, column=1, value=a); x.font = BOLD; x.alignment = WRAP; x.border = BOX
    wr.merge_cells(start_row=i, start_column=2, end_row=i, end_column=4)
    x = wr.cell(row=i, column=2, value=b); x.font = NORMAL; x.alignment = WRAP; x.border = BOX
    wr.row_dimensions[i].height = 44 if len(b) > 150 else 30
r3 = r2 + 1 + len(how) + 1
put(wr, f'A{r3}', 'Calibration of the random-walk noise on 2025 data (%d steps a minute)' % cfg['path_n'], font(bold=True, size=12))
hdr(wr, r3 + 1, range(1, 4), ['Noise level', 'Sum of 1-minute ranges / 5-minute range (average)', 'Share of 1-minute candles with a range of $1 or more'],
    height=44)
put(wr, f'A{r3 + 2}', 'Real 2025 data', BOLD, border=True)
put(wr, f'B{r3 + 2}', float(cal_real.group(1)), BOLD, '0.000', border=True); put(wr, f'C{r3 + 2}', float(cal_real.group(2)), BOLD, '0.000', border=True)
for k, (kp, mn, sh) in enumerate(cal_rows):
    i = r3 + 3 + k
    used = abs(float(kp) - cfg['kappa']) < 1e-9
    put(wr, f'A{i}', float(kp), BOLD if used else NORMAL, '0.00', border=True, fill=GOOD if used else None)
    put(wr, f'B{i}', float(mn), BOLD if used else NORMAL, '0.000', border=True, fill=GOOD if used else None)
    put(wr, f'C{i}', float(sh), BOLD if used else NORMAL, '0.000', border=True, fill=GOOD if used else None)
r4 = r3 + 3 + len(cal_rows) + 1
put(wr, f'A{r4}', 'Scripts (repository folder Research/scratchpad/vigro): vigro_bt.py (backtest), bridge.py (random-walk path), test_vigro_bt.py '
    '(hand-made checks), calib.py (noise calibration), run_variants.py (all runs), build_xlsx.py (this workbook).', NOTEF)
for c, w in zip('ABCD', (26, 40, 26, 80)):
    wr.column_dimensions[c].width = w

for sh in (ws, wt, wm, wf, wv, wr):                    # print: landscape, one page wide
    sh.page_setup.orientation = 'landscape'; sh.page_setup.paperSize = sh.PAPERSIZE_A4
    sh.sheet_properties.pageSetUpPr.fitToPage = True; sh.page_setup.fitToWidth = 1; sh.page_setup.fitToHeight = 0
wt.print_title_rows = '1:2'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
wb.save(OUT)
print('wrote', OUT, ' trades', n, ' median seed', med)
