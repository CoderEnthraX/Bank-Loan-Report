"""Count global (top-level) variable declarations in a Pine file: plain / var / typed declarations and tuple elements at indent 0."""
import re, sys
TYPES = r'(?:float|int|bool|string|color|table|line|label|box|linefill|polyline|chart\.point|map<[^>]+>|array<[^>]+>|matrix<[^>]+>|[A-Z]\w*)'
DECL = re.compile(r'^(?:var\s+|varip\s+)?(?:' + TYPES + r'\s+)?([A-Za-z_]\w*)\s*=(?!=)')
TUP = re.compile(r'^\[([^\]]+)\]\s*=(?!=)')
for p in sys.argv[1:]:
    names = {}
    for n, l in enumerate(open(p, encoding='utf8'), 1):
        l = re.sub(r'//.*', '', l.rstrip('\n'))
        if not l or l[0] == ' ': continue
        if re.match(r'^[A-Za-z_]\w*\s*\([^)]*\)\s*=>', l) or l.startswith('method ') or l.startswith('type '): continue
        m = DECL.match(l)
        if m: names.setdefault(m.group(1), n); continue
        m = TUP.match(l)
        if m:
            for v in m.group(1).split(','): names.setdefault(v.strip(), n)
    print(p.split('/')[-1], 'globals:', len(names))
