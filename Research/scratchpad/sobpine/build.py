#!/usr/bin/env python3
"""Build the indicator and the strategy from sob_template.pine (//@IND{ ... //@IND} and //@STR{ ... //@STR} blocks).
Writes TradingView/Strong_OB_FVG_Indicator.pine, TradingView/Strong_OB_FVG_Strategy.pine and .txt copies in Research/scratchpad/."""
import os, re
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '..', '..', '..'))
src = open(os.path.join(H, 'sob_template.pine'), encoding='utf-8').read()


def make(keep, drop, kind):
    s = re.sub(r'//@%s\{\n.*?//@%s\}\n' % (drop, drop), '', src, flags=re.S)
    s = s.replace('//@%s{\n' % keep, '').replace('//@%s}\n' % keep, '').replace('@@KIND@@', kind)
    assert '//@IND' not in s and '//@STR' not in s and '@@' not in s
    s = re.sub(r'\n{3,}', '\n\n', s)
    return s


for keep, drop, kind, name in (('IND', 'STR', 'indicator', 'Strong_OB_FVG_Indicator'), ('STR', 'IND', 'strategy', 'Strong_OB_FVG_Strategy')):
    s = make(keep, drop, kind)
    for p in (os.path.join(ROOT, 'TradingView', name + '.pine'), os.path.join(ROOT, 'Research', 'scratchpad', name + '.txt')):
        open(p, 'w', encoding='utf-8').write(s)
    print(name, len(s.split('\n')), 'lines')
