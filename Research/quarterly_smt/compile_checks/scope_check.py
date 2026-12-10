"""Scope check of a Pine v6 script on the pynescript syntax tree.
Reports: names used but never declared (typos, use before declaration), ':='/'+=' on a variable that does not exist,
':='/'+=' on a global variable inside a function (TradingView: "Cannot modify global variable in function"),
'=' declarations that repeat a name of an enclosing scope (TradingView warning: shadowing), calls of unknown functions."""
import sys
from pynescript import ast as A

BUILTIN_VARS = {"na", "time", "time_close", "high", "low", "open", "close", "bar_index", "true", "false"}
BUILTIN_FUNCS = {"na", "year", "month", "dayofmonth", "hour", "minute", "timestamp", "indicator", "alert",
                 "alertcondition", "int", "float", "bool", "string", "color", "nz"}
NAMESPACES = {"input", "str", "math", "array", "request", "barmerge", "timeframe", "syminfo", "ticker", "color", "line",
              "label", "table", "position", "size", "text", "xloc", "yloc", "format", "alert", "barstate"}
problems = []


class Scope:
    def __init__(self, kind, parent=None):
        self.kind, self.parent, self.names = kind, parent, {}

    def find(self, n):
        s = self
        while s:
            if n in s.names:
                return s
            s = s.parent
        return None

    def in_function(self):
        s = self
        while s:
            if s.kind == "function":
                return True
            s = s.parent
        return False


def line(node):
    return getattr(node, "lineno", "?")


def loads(node, sc, funcs, types):
    """check every name read in an expression"""
    if node is None:
        return
    if isinstance(node, list):
        for x in node:
            loads(x, sc, funcs, types)
        return
    if isinstance(node, A.Name):
        if node.id not in BUILTIN_VARS and node.id not in NAMESPACES and not sc.find(node.id) and node.id not in funcs and node.id not in types:
            problems.append(("undeclared name", node.id, line(node)))
        return
    if isinstance(node, A.Call):
        f = node.func
        if isinstance(f, A.Name):
            if f.id not in funcs and f.id not in BUILTIN_FUNCS:
                problems.append(("unknown function", f.id, line(node)))
        else:
            loads(f, sc, funcs, types)
        for a in node.args:
            loads(a.value if isinstance(a, A.Arg) else a, sc, funcs, types)
        return
    if isinstance(node, A.Attribute):
        loads(node.value, sc, funcs, types)
        return
    if isinstance(node, A.Specialize):   # array.new<int>(...): the type argument is not a variable
        loads(node.value, sc, funcs, types)
        return
    if isinstance(node, A.AST):
        for fld in node._fields:
            loads(getattr(node, fld, None), sc, funcs, types)


def targets(t):
    if isinstance(t, A.Name):
        return [t]
    if isinstance(t, A.Tuple):
        return [e for e in t.elts if isinstance(e, A.Name)]
    return []


def block(stmts, sc, funcs, types):
    for st in stmts:
        stmt(st, sc, funcs, types)


def stmt(st, sc, funcs, types):
    if isinstance(st, A.FunctionDef):
        funcs.add(st.name)
        fs = Scope("function", sc)
        for p in st.args:
            if sc.find(p.name):
                problems.append(("warning: parameter repeats an outer name", p.name, line(st)))
            fs.names[p.name] = "param"
        block(st.body, fs, funcs, types)
        return
    if isinstance(st, A.TypeDef):
        types.add(st.name)
        return
    if isinstance(st, A.Assign):
        loads(st.value, sc, funcs, types)
        for n in targets(st.target):
            if n.id in sc.names:
                problems.append(("declared twice in the same scope", n.id, line(st)))
            elif sc.find(n.id):
                problems.append(("warning: shadowing", n.id, line(st)))
            sc.names[n.id] = "var"
        return
    if isinstance(st, (A.ReAssign, A.AugAssign)):
        loads(st.value, sc, funcs, types)
        tg = st.target
        if isinstance(tg, A.Name):
            owner = sc.find(tg.id)
            if not owner:
                problems.append(("':=' on undeclared", tg.id, line(st)))
            elif owner.kind == "global" and sc.in_function():
                problems.append(("ERROR: global modified in function", tg.id, line(st)))
        else:
            loads(tg, sc, funcs, types)
        return
    if isinstance(st, A.If):
        loads(st.test, sc, funcs, types)
        block(st.body, Scope("block", sc), funcs, types)
        block(st.orelse, Scope("block", sc), funcs, types)
        return
    if isinstance(st, A.ForTo):
        loads([st.start, st.end, getattr(st, "step", None)], sc, funcs, types)
        bs = Scope("block", sc)
        for n in targets(st.target):
            bs.names[n.id] = "loop"
        block(st.body, bs, funcs, types)
        return
    if isinstance(st, A.While):
        loads(st.test, sc, funcs, types)
        block(st.body, Scope("block", sc), funcs, types)
        return
    if isinstance(st, A.Expr):
        if isinstance(st.value, (A.If, A.ForTo, A.While, A.ForIn, A.Switch)):
            stmt(st.value, sc, funcs, types)
        else:
            loads(st.value, sc, funcs, types)
        return
    if isinstance(st, A.Break):
        return
    problems.append(("unhandled statement", type(st).__name__, line(st)))


for path in sys.argv[1:]:
    problems.clear()
    tree = A.parse(open(path, encoding="utf8").read())
    g = Scope("global")
    funcs, types = set(), set()
    block(tree.body, g, funcs, types)
    print(path.split("/")[-1], ":", len(problems), "findings")
    for p in problems:
        print("   ", p)
