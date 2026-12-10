"""Qualifier check (const < input < simple < series) of a Pine v6 script on the pynescript tree.
strict model (default): a parameter or variable with a type keyword but no qualifier keyword is 'series'; a variable
that is reassigned or declared with var is 'series'; a global read inside a function is 'series'; a parameter of a
function that is called from more than one place is 'series' inside it, even when declared simple (one request.security
line inside such a function gets a different value on each call). --no-param, --no-var, --no-glob, --no-multi turn
single rules off.
lenient model (--lenient): typed declarations and typed parameters keep the qualifier of their value / argument.
Checks every argument that must be const / input / simple."""
import sys
from pynescript import ast as A

C, I, S, R = 0, 1, 2, 3
NAMES = {0: "const", 1: "input", 2: "simple", 3: "series"}
strict = "--lenient" not in sys.argv
R_PARAM = strict and "--no-param" not in sys.argv     # typed parameter without qualifier -> series
R_VAR = strict and "--no-var" not in sys.argv         # typed declaration without qualifier -> series
R_GLOB = strict and "--no-glob" not in sys.argv       # global read inside a function -> series
# a parameter read inside a function that is called from more than one place -> series, even if declared simple:
# one request.security line inside such a function gets a different value on each call (Pine v6 dynamic requests)
R_MULTI = strict and "--no-multi" not in sys.argv
files = [a for a in sys.argv[1:] if not a.startswith("--")]
SERIES_VARS = {"time", "time_close", "high", "low", "open", "close", "bar_index", "volume"}
CONST_NS = {"color", "position", "size", "text", "xloc", "yloc", "line", "label", "format", "barmerge", "alert", "shape", "location", "extend", "display"}
SIMPLE_NS = {"syminfo", "timeframe"}
PURE_NS = {"math", "str", "ticker", "color"}
TIME_FUNCS = {"year", "month", "dayofmonth", "hour", "minute", "timestamp", "na", "int", "float", "nz"}
REQ = {  # (namespace, function): {argument name or position: max qualifier}
    ("request", "security"): {"calc_bars_count": S, "lookahead": S, "gaps": S, "ignore_invalid_symbol": I},
    ("alert", None): {"freq": I, 1: I},
    ("alertcondition", None): {"title": C, "message": C, 1: C, 2: C},
}


class Ctx:
    def __init__(self, funcs, out, calls):
        self.funcs, self.out, self.memo, self.calls = funcs, out, {}, calls


def reassigned_names(stmts):
    names = set()
    def walk(n):
        if isinstance(n, list):
            for x in n: walk(x)
            return
        if isinstance(n, (A.ReAssign, A.AugAssign)) and isinstance(n.target, A.Name):
            names.add(n.target.id)
        if isinstance(n, A.FunctionDef):
            return
        if isinstance(n, A.AST):
            for f in n._fields: walk(getattr(n, f, None))
    walk(stmts)
    return names


def q_of(e, env, ctx, where):
    if e is None: return C
    if isinstance(e, A.Constant): return C
    if isinstance(e, A.Name):
        if e.id in ("na", "true", "false"): return C
        if e.id in SERIES_VARS: return R
        for scope in reversed(env):
            if e.id in scope["vars"]:
                q = scope["vars"][e.id]
                if R_GLOB and scope["global"] and env[-1].get("infunc") and not scope is env[-1]:
                    return R   # a global read inside a function: strict model says series
                return q
        return R
    if isinstance(e, A.Attribute):
        base = e.value
        if isinstance(base, A.Name) and base.id in SIMPLE_NS:
            return R if (base.id, e.attr) == ("barstate", "islast") else S
        if isinstance(base, A.Name) and base.id == "barstate": return R
        if isinstance(base, A.Name) and base.id in CONST_NS: return C
        return R   # field of an object
    if isinstance(e, (A.BinOp,)): return max(q_of(e.left, env, ctx, where), q_of(e.right, env, ctx, where))
    if isinstance(e, A.BoolOp): return max(q_of(v, env, ctx, where) for v in e.values)
    if isinstance(e, A.UnaryOp): return q_of(e.operand, env, ctx, where)
    if isinstance(e, A.Compare): return max([q_of(e.left, env, ctx, where)] + [q_of(x, env, ctx, where) for x in e.comparators])
    if isinstance(e, A.Conditional): return max(q_of(e.test, env, ctx, where), q_of(e.body, env, ctx, where), q_of(e.orelse, env, ctx, where))
    if isinstance(e, A.Subscript): return R
    if isinstance(e, A.Tuple):
        for x in e.elts: q_of(x, env, ctx, where)
        return R
    if isinstance(e, A.Call): return q_call(e, env, ctx, where)
    return R


def argq(e, env, ctx, where):
    return [(a.name if isinstance(a, A.Arg) else None, (a.value if isinstance(a, A.Arg) else a)) for a in e.args]


def q_call(e, env, ctx, where):
    f = e.func
    args = argq(e, env, ctx, where)
    qs = [(n, v, max([C] + [q_of(x, env, ctx, where) for x in v.elts]) if isinstance(v, A.Tuple) and not (isinstance(f, A.Attribute) and getattr(f, "attr", "") == "security") else q_of(v, env, ctx, where)) for n, v in args]
    line = getattr(e, "lineno", "?")
    if isinstance(f, A.Specialize): f = f.value
    if isinstance(f, A.Attribute) and isinstance(f.value, A.Name):
        ns, fn = f.value.id, f.attr
        req = REQ.get((ns, fn))
        if req:
            for pos, (n, v, q) in enumerate(qs):
                key = n if n is not None else pos
                if key in req and q > req[key]:
                    ctx.out.append("line %s: %s.%s argument '%s' is %s, needs %s" % (line, ns, fn, key, NAMES[q], NAMES[req[key]]))
            if (ns, fn) == ("request", "security"):
                ctx.out.append("info line %s: request.security symbol %s, timeframe %s, calc_bars_count %s" % (line, NAMES[qs[0][2]], NAMES[qs[1][2]], NAMES[[q for n, v, q in qs if n == "calc_bars_count"][0]] if any(n == "calc_bars_count" for n, v, q in qs) else "-"))
        if ns == "input":
            for pos, (n, v, q) in enumerate(qs):
                if q > C: ctx.out.append("line %s: input.%s argument %s is %s, needs const" % (line, fn, n or pos, NAMES[q]))
            return I
        if ns in PURE_NS: return max([C] + [q for n, v, q in qs])
        if ns in ctx.funcs.get("__types__", set()): return R
        return R
    if isinstance(f, A.Name):
        if f.id == "indicator":
            for n, v, q in qs:
                if q > C: ctx.out.append("line %s: indicator argument %s is %s, needs const" % (line, n, NAMES[q]))
            return C
        req = REQ.get((f.id, None))
        if req:
            for pos, (n, v, q) in enumerate(qs):
                key = n if n is not None else pos
                if key in req and q > req[key]:
                    ctx.out.append("line %s: %s argument '%s' is %s, needs %s" % (line, f.id, key, NAMES[q], NAMES[req[key]]))
            return R
        if f.id in TIME_FUNCS: return max([C] + [q for n, v, q in qs])
        fd = ctx.funcs.get(f.id)
        if fd is None: return R
        pq = []
        for i, p in enumerate(fd.args):
            aq = qs[i][2] if i < len(qs) else C
            t = getattr(p, "type", None)
            if isinstance(t, A.Qualify):
                lim = {A.Simple: S, A.Series: R, A.Const: C}.get(type(t.qualifier), R)
                if aq > lim:
                    ctx.out.append("line %s: %s() parameter '%s' needs %s, got %s" % (line, f.id, p.name, NAMES[lim], NAMES[aq]))
                pq.append(lim)
            elif t is not None:
                pq.append(R if R_PARAM else aq)
            else:
                pq.append(aq)
        key = (f.id, tuple(pq))
        if key not in ctx.memo:
            ctx.memo[key] = R
            body_q = [R if (R_MULTI and ctx.calls.get(f.id, 0) > 1) else q for q in pq]
            fenv = [env[0], {"vars": {p.name: body_q[i] for i, p in enumerate(fd.args)}, "global": False, "infunc": True}]
            ctx.memo[key] = run_block(fd.body, fenv, ctx, f.id)
        return ctx.memo[key]
    return R


def run_block(stmts, env, ctx, where):
    re_names = reassigned_names(stmts)
    last = R
    for st in stmts:
        if isinstance(st, A.Expr) and isinstance(st.value, (A.If, A.ForTo, A.While, A.ForIn, A.Switch)):
            st = st.value
        if isinstance(st, A.FunctionDef):
            ctx.funcs[st.name] = st; last = R; continue
        if isinstance(st, A.TypeDef):
            ctx.funcs.setdefault("__types__", set()).add(st.name); continue
        if isinstance(st, A.Assign):
            q = q_of(st.value, env, ctx, where)
            t = getattr(st, "type", None)
            mode = getattr(st, "mode", None)
            names = [st.target.id] if isinstance(st.target, A.Name) else [x.id for x in st.target.elts]
            for n in names:
                v = q
                if isinstance(st.target, A.Tuple): v = R
                if mode is not None: v = R
                if isinstance(t, A.Qualify):
                    lim = {A.Simple: S, A.Series: R, A.Const: C}.get(type(t.qualifier), R)
                    if q > lim: ctx.out.append("line %s: '%s' declared %s but its value is %s" % (getattr(st, "lineno", "?"), n, NAMES[lim], NAMES[q]))
                    v = lim
                elif t is not None and R_VAR:
                    v = R
                if n in re_names: v = R
                env[-1]["vars"][n] = v
            last = q
            continue
        if isinstance(st, (A.ReAssign, A.AugAssign)):
            q_of(st.value, env, ctx, where); continue
        if isinstance(st, A.If):
            q_of(st.test, env, ctx, where)
            run_block(st.body, env + [{"vars": {}, "global": False, "infunc": env[-1].get("infunc")}], ctx, where)
            run_block(st.orelse, env + [{"vars": {}, "global": False, "infunc": env[-1].get("infunc")}], ctx, where)
            last = R; continue
        if isinstance(st, A.ForTo):
            q_of(st.start, env, ctx, where); q_of(st.end, env, ctx, where)
            run_block(st.body, env + [{"vars": {st.target.id: R}, "global": False, "infunc": env[-1].get("infunc")}], ctx, where)
            last = R; continue
        if isinstance(st, A.While):
            q_of(st.test, env, ctx, where)
            run_block(st.body, env + [{"vars": {}, "global": False, "infunc": env[-1].get("infunc")}], ctx, where)
            last = R; continue
        if isinstance(st, A.Expr):
            last = q_of(st.value, env, ctx, where); continue
        if isinstance(st, A.Break): continue
        ctx.out.append("unhandled %s" % type(st).__name__)
    return last


for path in files:
    tree = A.parse(open(path, encoding="utf8").read())
    out = []
    calls = {}
    def count(n):
        if isinstance(n, list):
            for x in n: count(x)
            return
        if isinstance(n, A.Call) and isinstance(n.func, A.Name):
            calls[n.func.id] = calls.get(n.func.id, 0) + 1
        if isinstance(n, A.AST):
            for f in n._fields: count(getattr(n, f, None))
    count(tree.body)
    ctx = Ctx({}, out, calls)
    genv = [{"vars": {}, "global": True, "infunc": False}]
    run_block(tree.body, genv, ctx, "global")
    errs = [o for o in out if not o.startswith("info")]
    print("%s [%s]: %d qualifier errors" % (path.split("/")[-1], " ".join(a for a in sys.argv[1:] if a.startswith("--")) or "strict", len(errs)))
    seen = set()
    for o in out:
        if o not in seen:
            seen.add(o); print("   ", o)
    g = genv[0]["vars"]
    print("    globals:", ", ".join("%s=%s" % (k, NAMES[g[k]]) for k in ["chSec", "sh0", "sh11", "nd0", "nd11", "symA", "symB"] if k in g))
