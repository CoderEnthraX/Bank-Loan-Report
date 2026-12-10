"""TradingView warns "The function 'f' should be called on each calculation for consistency" when a function that
depends on earlier bars (history operator [], ta.* calls, var / varip state, or a call of such a function) is called
only on some bars: inside an if / for / while block, in a ternary branch, or on the right side of 'and' / 'or'
(lazy in v6). Lists every such call. request.security calls are listed too, for information."""
import sys
from pynescript import ast as A

for path in sys.argv[1:]:
    tree = A.parse(open(path, encoding="utf8").read())
    funcs = {n.name: n for n in tree.body if isinstance(n, A.FunctionDef)}

    def direct_hist(node):
        found = False
        def w(n):
            nonlocal found
            if isinstance(n, list):
                for x in n: w(x)
                return
            if isinstance(n, A.Subscript): found = True
            if isinstance(n, A.Assign) and getattr(n, "mode", None) is not None: found = True
            if isinstance(n, A.Call) and isinstance(n.func, A.Attribute) and isinstance(n.func.value, A.Name) and n.func.value.id == "ta": found = True
            if isinstance(n, A.AST):
                for f in n._fields: w(getattr(n, f, None))
        w(node.body)
        return found

    def calls(node):
        out = set()
        def w(n):
            if isinstance(n, list):
                for x in n: w(x)
                return
            if isinstance(n, A.Call) and isinstance(n.func, A.Name): out.add(n.func.id)
            if isinstance(n, A.AST):
                for f in n._fields: w(getattr(n, f, None))
        w(node.body)
        return out

    hist = {k for k, v in funcs.items() if direct_hist(v)}
    changed = True
    while changed:
        changed = False
        for k, v in funcs.items():
            if k not in hist and calls(v) & hist:
                hist.add(k); changed = True
    print(path.split("/")[-1], ": functions that depend on earlier bars:", sorted(hist))
    hits, reqs = [], []

    def walk(n, cond, where):
        if isinstance(n, list):
            for x in n: walk(x, cond, where)
            return
        if isinstance(n, A.FunctionDef):
            walk(n.body, False, n.name); return
        if isinstance(n, A.Expr) and isinstance(n.value, (A.If, A.ForTo, A.While)):
            n = n.value
        if isinstance(n, A.If):
            walk(n.test, cond, where); walk(n.body, True, where); walk(n.orelse, True, where); return
        if isinstance(n, (A.ForTo, A.While)):
            for f in n._fields:
                if f != "body": walk(getattr(n, f, None), cond, where)
            walk(n.body, True, where); return
        if isinstance(n, A.Conditional):
            walk(n.test, cond, where); walk(n.body, True, where); walk(n.orelse, True, where); return
        if isinstance(n, A.BoolOp):
            walk(n.values[0], cond, where)
            for v in n.values[1:]: walk(v, True, where)
            return
        if isinstance(n, A.Call):
            f = n.func
            if isinstance(f, A.Name) and f.id in hist and cond:
                hits.append((getattr(n, "lineno", "?"), where, f.id))
            if isinstance(f, A.Attribute) and isinstance(f.value, A.Name) and f.value.id == "request":
                reqs.append((getattr(n, "lineno", "?"), where, "conditional" if cond else "every bar"))
        if isinstance(n, A.AST):
            for f in n._fields: walk(getattr(n, f, None), cond, where)

    walk(tree.body, False, "global")
    print("   conditional calls of those functions:", hits if hits else "none")
    print("   request.security calls (line, in, executed):", reqs)
