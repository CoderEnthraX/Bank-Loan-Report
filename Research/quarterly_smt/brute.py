"""Reference implementation written from the agreed spec (not from the Pine code): quarters from plain New York
datetimes, SMTs found with whole-array searches instead of the incremental state machine."""
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")


def spec_quarter(sch, t_ms, friJn):
    """(cycle id, quarter 0-3 or -1). Trading day = 18:00 -> 17:00 New York; the closed 17:00 hour opens the next day."""
    loc = datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).astimezone(NY)
    tdate = loc.date() + timedelta(days=1) if loc.hour >= 17 else loc.date()
    mins = loc.hour * 60 + loc.minute
    md = mins - 1080 if loc.hour >= 18 else 0 if loc.hour == 17 else mins + 360   # minutes since the 18:00 open
    blk = md // 360
    in6 = md - blk * 360
    q90 = in6 // 90
    q22 = (in6 - q90 * 90) * 2 // 45
    if sch == 0:
        return (tdate, blk, q90), q22
    if sch == 1:
        return (tdate, blk), q90
    if sch == 2:
        return tdate, blk
    if sch == 3:
        wd = tdate.weekday()
        return tdate - timedelta(days=wd), (wd if wd <= 3 else 3 if (wd == 4 and friJn) else -1)
    if sch == 4:
        fwd = tdate.replace(day=1)
        while fwd.weekday() >= 5:
            fwd += timedelta(days=1)
        mon_f = fwd - timedelta(days=fwd.weekday())
        mon_t = tdate - timedelta(days=tdate.weekday())
        return (tdate.year, tdate.month), min(3, (mon_t - mon_f).days // 7)
    return tdate.year, (tdate.month - 1) // 3


def ordinals(keys):
    """quarter / cycle ordinals: the n-th distinct (cycle, quarter) seen on non-excluded candles; excluded candles keep
    the last ones."""
    qo, co, exc = [], [], []
    seen_q, seen_c = {}, {}
    cq = cc = 0
    for ck, qi in keys:
        e = qi < 0
        if not e:
            if (ck, qi) not in seen_q:
                seen_q[(ck, qi)] = len(seen_q) + 1
            if ck not in seen_c:
                seen_c[ck] = len(seen_c) + 1
            cq, cc = seen_q[(ck, qi)], seen_c[ck]
        qo.append(cq)
        co.append(cc)
        exc.append(e)
    return qo, co, exc


def next_greater(a):
    n = len(a)
    res = [None] * n
    st = []
    for j in range(n):
        while st and a[j] > a[st[-1]]:
            res[st.pop()] = j
        st.append(j)
    return res


def first_index_at_least(vals):
    """for a non-decreasing int list: dict v -> first index with vals[i] >= v, for every v up to max+2"""
    out = {}
    for i, v in enumerate(vals):
        if v not in out:
            out[v] = i
    mx = vals[-1] if vals else 0
    res = {}
    nxt = None
    for v in range(mx + 3, -1, -1):
        if v in out:
            nxt = out[v]
        res[v] = nxt
    return res


def brute_dir(aX, bX, qo, co, exc, typeIn, lenIn, cycNext, pm1, maxC):
    N = len(aX)
    useSeq = typeIn != "Normal"
    useNor = typeIn != "Sequential"
    cycN = 1 if cycNext else 0
    rulB = lenIn in ("AB", "ABC")
    rulC = lenIn in ("AC", "ABC")
    ng = next_greater(aX)
    fco = first_index_at_least(co)
    fqo = first_index_at_least(qo)

    def expiry(from_j, S, c0, q0):
        cands = []
        x = fco.get(c0 + cycN + 1)
        if x is not None:
            cands.append(max(x, from_j))
        if rulB:
            x = fqo.get(q0 + 2)
            if x is not None:
                cands.append(max(x, from_j))
        if rulC:
            cands.append(max(S + maxC, from_j))
        cands = [x for x in cands if x < N]
        return min(cands) if cands else None

    def held(refIdx, bRef, E):
        vals = [v for v in bX[refIdx + 1:E + 1] if v is not None]
        return not vals or max(vals) <= bRef

    def pm_ref(S):
        win = [(k, bX[k]) for k in (S - 1, S, S + 1) if bX[k] is not None]
        if not win:
            return None, None
        r = max(v for _, v in win)
        return r, next(k for k, v in win if v == r)

    swing = [False] * N
    for i in range(1, N - 1):
        swing[i] = (not exc[i]) and aX[i] > aX[i - 1] and aX[i] > aX[i + 1]
    hits = {}   # E -> list of (lvl, kind, S, bRef)
    if useSeq:
        groups = {}
        for i in range(N):
            if not exc[i]:
                groups.setdefault(qo[i], []).append(i)
        for q, idx in groups.items():
            first, last = idx[0], idx[-1]
            assert idx == list(range(first, last + 1))
            if last + 1 >= N:
                continue
            sws = [i for i in idx if swing[i]]
            if not sws:
                continue
            lvl = max(aX[i] for i in sws)
            S = next(i for i in sws if aX[i] == lvl)
            if any(aX[j] > lvl for j in range(S + 1, last + 1)):
                continue
            if pm1:
                bRef, refIdx = pm_ref(S)
            else:
                bsw = [k for k in idx if 1 <= k <= N - 2 and bX[k - 1] is not None and bX[k] is not None and bX[k + 1] is not None
                       and bX[k] > bX[k - 1] and bX[k] > bX[k + 1]]
                if bsw:
                    bRef = max(bX[k] for k in bsw)
                    refIdx = next(k for k in bsw if bX[k] == bRef)
                else:
                    vals = [(k, bX[k]) for k in idx if bX[k] is not None]
                    if vals:
                        bRef = max(v for _, v in vals)
                        refIdx = next(k for k, v in vals if v == bRef)
                    else:
                        bRef = refIdx = None
            E = ng[S]
            if E is None:
                continue
            X = expiry(last + 1, S, co[first], qo[first])
            if X is not None and X <= E:
                continue
            if exc[E] or E - S < 2 or bRef is None or not held(refIdx, bRef, E):
                continue
            hits.setdefault(E, []).append((lvl, 0, S, bRef))
    if useNor:
        for S in range(N):
            if not swing[S]:
                continue
            E = ng[S]
            if E is None:
                continue
            X = expiry(S + 1, S, co[S], qo[S])
            if X is not None and X <= E:
                continue
            bRef, refIdx = pm_ref(S)
            if exc[E] or E - S < 2 or bRef is None or not held(refIdx, bRef, E):
                continue
            hits.setdefault(E, []).append((aX[S], 1, S, bRef))
    out = {}
    for E, lst in hits.items():
        # highest level; ties: sequential first, then the newest start
        lst.sort(key=lambda h: (-h[0], h[1], -h[2]))
        lvl, kind, S, bRef = lst[0]
        out[E] = (S, lvl, bRef, kind)
    return out
