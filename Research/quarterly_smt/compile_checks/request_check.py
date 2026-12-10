"""Checks every request.*() call for two TradingView compile errors that the other checks do not cover:

  1. "Cannot use a mutable variable as an argument of the request.security function": the requested expression (and
     every user function it calls, followed all the way down) may not read a variable from outside that expression
     which is reassigned (:=, +=, ...) anywhere, or declared with var / varip.
  2. Too many requests: counts the request instances the script makes. A request inside a function counts once for
     every call of that function (each call is its own instance), and a request nested inside a requested
     expression counts once for each instance of the outer request. TradingView allows 40.

Usage: python3 request_check.py file.pine [...]"""
import sys
from pynescript import ast as A


def walk(n, fn):
    if isinstance(n, list):
        for x in n:
            walk(x, fn)
        return
    if isinstance(n, A.AST):
        fn(n)
        for f in n._fields:
            walk(getattr(n, f, None), fn)


def targets(t):
    if isinstance(t, A.Name):
        return [t.id]
    if isinstance(t, A.Tuple):
        return [x.id for x in t.elts if isinstance(x, A.Name)]
    return []


def is_request(n):
    return isinstance(n, A.Call) and isinstance(n.func, A.Attribute) and isinstance(n.func.value, A.Name) \
        and n.func.value.id == "request"


def expr_arg(call):
    for a in call.args:
        if getattr(a, "name", None) == "expression":
            return a.value
    pos = [a for a in call.args if getattr(a, "name", None) is None]
    return pos[2].value if len(pos) > 2 else None


for path in sys.argv[1:]:
    tree = A.parse(open(path, encoding="utf8").read())
    funcs = {n.name: n for n in tree.body if isinstance(n, A.FunctionDef)}

    # mutable names, per scope: reassigned anywhere in the scope, or declared with var / varip
    def scope_info(body, params=()):
        declared, reassigned, varred = set(params), set(), set()

        def fn(n):
            if isinstance(n, A.FunctionDef):
                return
            if isinstance(n, A.Assign):
                for t in targets(n.target):
                    declared.add(t)
                    if n.mode is not None:
                        varred.add(t)
            if isinstance(n, (A.ReAssign, A.AugAssign)):
                reassigned.update(targets(n.target))
            if isinstance(n, (A.ForTo, A.ForIn)):
                tg = getattr(n, "target", None)
                declared.update(targets(tg) if tg is not None else [])
                reassigned.update(targets(tg) if tg is not None else [])
        for st in body:
            if isinstance(st, A.FunctionDef):
                continue
            walk(st, fn)
        return declared, reassigned, varred

    g_decl, g_reas, g_var = scope_info(tree.body)
    f_info = {k: scope_info(v.body, [p.name for p in v.args]) for k, v in funcs.items()}

    # names a function reads from outside itself (free names), following the user functions it calls
    def loads(n):
        out, called = set(), set()

        def fn(x):
            if isinstance(x, A.Name):
                out.add(x.id)
            if isinstance(x, A.Call) and isinstance(x.func, A.Name) and x.func.id in funcs:
                called.add(x.func.id)
        walk(n, fn)
        return out, called

    free_memo = {}

    def free(name, stack=()):
        if name in free_memo:
            return free_memo[name]
        if name in stack:
            return set()
        decl = f_info[name][0]
        names, called = loads(funcs[name].body)
        out = {x for x in names if x not in decl and x not in funcs}
        for c in called:
            out |= free(c, stack + (name,))
        free_memo[name] = out
        return out

    problems, instances = [], []

    # requests: where they are, and what their expression reads
    def scan(body, owner):
        def fn(n):
            if not is_request(n):
                return
            e = expr_arg(n)
            names, called = loads(e) if e is not None else (set(), set())
            reads = {x for x in names if x not in funcs}
            for c in called:
                reads |= free(c)
            if owner is None:
                outside_reas, outside_var = g_reas, g_var
                local_reas, local_var = set(), set()
            else:
                d, r, v = f_info[owner]
                outside_reas = {x for x in g_reas if x not in d}
                outside_var = {x for x in g_var if x not in d}
                local_reas, local_var = r, v
            for x in sorted(reads):
                if x in outside_reas or x in local_reas:
                    problems.append((n.lineno, x, "reassigned"))
                elif x in outside_var or x in local_var:
                    problems.append((n.lineno, x, "declared with var"))
            instances.append((n.lineno, owner, called))
        for st in body:
            if isinstance(st, A.FunctionDef):
                if owner is None:
                    continue
            walk(st, fn)

    scan(tree.body, None)
    for k, v in funcs.items():
        scan(v.body, k)

    # instance count: calls of each function, and requests nested in requested expressions
    call_sites = {}

    def count_calls(n):
        if isinstance(n, A.Call) and isinstance(n.func, A.Name) and n.func.id in funcs:
            call_sites[n.func.id] = call_sites.get(n.func.id, 0) + 1
    walk(tree.body, count_calls)

    def times_run(fname, stack=()):
        # how many instances of function fname exist (global calls count once each, calls inside another
        # function count once per instance of that function)
        if fname in stack:
            return 0
        total = 0

        def fn_global(n):
            nonlocal total
            if isinstance(n, A.Call) and isinstance(n.func, A.Name) and n.func.id == fname:
                total += 1
        for st in tree.body:
            if not isinstance(st, A.FunctionDef):
                walk(st, fn_global)
        for k, v in funcs.items():
            if k == fname:
                continue
            c = 0

            def fn_in(n):
                nonlocal c
                if isinstance(n, A.Call) and isinstance(n.func, A.Name) and n.func.id == fname:
                    c += 1
            walk(v.body, fn_in)
            if c:
                total += c * times_run(k, stack + (fname,))
        return total

    total = 0
    for line, owner, _ in instances:
        total += 1 if owner is None else times_run(owner)
    print(path.split("/")[-1], ":", len(problems), "request expression problems;",
          total, "request instances (limit 40);", len(instances), "request lines")
    for p in problems:
        print("    line %s: request expression reads '%s', which is %s" % p)
