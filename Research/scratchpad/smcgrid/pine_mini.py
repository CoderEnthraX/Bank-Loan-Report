"""A small Pine v6 interpreter for the subset used by smc_block.pine: UDTs, plain functions, var globals, if / for / for-in / while, ternaries,
lazy and / or, na rules (na arithmetic -> na, comparisons with na -> false, math.max/min with na -> na), arrays (function and method forms),
history references on the built-in OHLC series, inputs (default values or overrides). It runs a script bar by bar, so the Pine code itself
can be compared with the Python copy of the original engine (smc_twin.py)."""
import math
from pynescript import ast as A


class Brk(Exception): pass
class Cont(Exception): pass


class UDT:
    __slots__ = ('_t', '_f')

    def __init__(self, t, f):
        self._t = t; self._f = f


class Fn:
    def __init__(self, node): self.node = node


def isna(x): return x is None or (isinstance(x, float) and x != x)


def arith(op, a, b):
    if isna(a) or isna(b): return None
    if isinstance(op, A.Add):
        return a + b
    if isinstance(op, A.Sub): return a - b
    if isinstance(op, A.Mult): return a * b
    if isinstance(op, A.Div):
        if b == 0: return None
        if isinstance(a, int) and isinstance(b, int) and not isinstance(a, bool):
            raise RuntimeError('int / int division used')
        return a / b
    if isinstance(op, A.Mod): return math.fmod(a, b)
    raise NotImplementedError(op)


def cmp(op, a, b):
    if isinstance(op, A.Eq):
        if isna(a) or isna(b): return False
        return a == b
    if isinstance(op, A.NotEq):
        if isna(a) or isna(b): return False
        return a != b
    if isna(a) or isna(b): return False
    if isinstance(op, A.Lt): return a < b
    if isinstance(op, A.LtE): return a <= b
    if isinstance(op, A.Gt): return a > b
    if isinstance(op, A.GtE): return a >= b
    raise NotImplementedError(op)


TF_SEC = {'1': 60, '5': 300, '15': 900, '60': 3600, '240': 14400, 'D': 86400, 'W': 604800, 'M': 2592000}


class Interp:
    def __init__(self, src, inputs=None, chart_tf='5', mintick=0.01, ticker='XAUUSD'):
        self.tree = A.parse(src)
        self.inputs = inputs or {}
        self.tf = chart_tf; self.mintick = mintick; self.ticker = ticker
        self.types = {}; self.funcs = {}
        self.g = {}                # globals of the current bar (var globals persist)
        self.varnames = set()
        self.H = {'open': [], 'high': [], 'low': [], 'close': [], 'time': []}
        self.bi = -1
        self.steps = 0

    # ---------- per bar ----------
    def bar(self, t_ms, o, h, l, c):
        self.bi += 1
        for k, v in (('open', o), ('high', h), ('low', l), ('close', c), ('time', t_ms)):
            self.H[k].append(v)
        keep = {k: self.g[k] for k in self.varnames}
        self.g = keep
        self.exec_block(self.tree.body, [self.g], top=True)

    def series(self, name, back):
        arr = self.H[name]
        i = len(arr) - 1 - back
        return arr[i] if 0 <= i < len(arr) else None

    # ---------- statements ----------
    def exec_block(self, body, scopes, top=False):
        val = None
        for st in body:
            val = self.exec_stmt(st, scopes, top)
        return val

    def exec_stmt(self, st, scopes, top=False):
        self.steps += 1
        if isinstance(st, A.Expr):
            return self.eval(st.value, scopes)
        if isinstance(st, A.Assign):
            if top and isinstance(st.mode, A.Var):
                name = st.target.id
                if name in self.varnames:
                    return None
                self.varnames.add(name)
            if st.value is None:            # a UDT field declaration is handled in TypeDef
                raise RuntimeError('assign without value')
            v = self.eval(st.value, scopes)
            self.bind(st.target, v, scopes[-1], st.type)
            return v
        if isinstance(st, A.ReAssign):
            v = self.eval(st.value, scopes)
            self.store(st.target, v, scopes)
            return v
        if isinstance(st, A.AugAssign):
            cur = self.eval(st.target, scopes)
            v = arith(st.op, cur, self.eval(st.value, scopes))
            self.store(st.target, v, scopes)
            return v
        if isinstance(st, A.TypeDef):
            fields = []
            for f in st.body:
                fields.append((f.target.id, f.value))
            self.types[st.name] = fields
            return None
        if isinstance(st, A.FunctionDef):
            self.funcs[st.name] = Fn(st)
            return None
        if isinstance(st, A.Break): raise Brk()
        if isinstance(st, A.Continue): raise Cont()
        raise NotImplementedError(type(st).__name__)

    def bind(self, target, v, scope, typ=None):
        if isinstance(target, A.Name):
            if typ is not None and isinstance(typ, A.Name) and typ.id == 'float' and isinstance(v, int) and not isinstance(v, bool):
                v = float(v)
            scope[target.id] = v
        elif isinstance(target, A.Tuple):
            for t, x in zip(target.elts, v):
                scope[t.id] = x
        else:
            raise NotImplementedError('bind ' + type(target).__name__)

    def store(self, target, v, scopes):
        if isinstance(target, A.Name):
            for sc in reversed(scopes):
                if target.id in sc:
                    old = sc[target.id]
                    if isinstance(old, float) and isinstance(v, int) and not isinstance(v, bool):
                        v = float(v)
                    sc[target.id] = v
                    return
            raise NameError('reassign of undeclared ' + target.id)
        if isinstance(target, A.Attribute):
            obj = self.eval(target.value, scopes)
            if obj is None: raise RuntimeError('field store on na object: ' + target.attr)
            obj._f[target.attr] = v
            return
        raise NotImplementedError('store ' + type(target).__name__)

    # ---------- expressions ----------
    def lookup(self, name, scopes):
        for sc in reversed(scopes):
            if name in sc:
                return sc[name]
        if name in ('open', 'high', 'low', 'close', 'time'):
            return self.series(name, 0)
        if name == 'bar_index': return self.bi
        if name == 'time_close': return self.series('time', 0) + TF_SEC[self.tf] * 1000
        if name == 'na': return None
        if name in ('true', 'false'): return name == 'true'
        raise NameError(name)

    def eval(self, e, scopes):
        self.steps += 1
        if isinstance(e, A.Constant):
            return e.value
        if isinstance(e, A.Name):
            return self.lookup(e.id, scopes)
        if isinstance(e, A.BinOp):
            a = self.eval(e.left, scopes); b = self.eval(e.right, scopes)
            if isinstance(e.op, A.Add) and (isinstance(a, str) or isinstance(b, str)):
                return a + b
            return arith(e.op, a, b)
        if isinstance(e, A.BoolOp):
            if isinstance(e.op, A.And):
                for x in e.values:
                    if not self.truth(self.eval(x, scopes)): return False
                return True
            for x in e.values:
                if self.truth(self.eval(x, scopes)): return True
            return False
        if isinstance(e, A.UnaryOp):
            v = self.eval(e.operand, scopes)
            if isinstance(e.op, A.Not): return not self.truth(v)
            if isinstance(e.op, A.USub): return None if isna(v) else -v
            if isinstance(e.op, A.UAdd): return v
            raise NotImplementedError(e.op)
        if isinstance(e, A.Compare):
            left = self.eval(e.left, scopes)
            for op, r in zip(e.ops, e.comparators):
                right = self.eval(r, scopes)
                if not cmp(op, left, right): return False
                left = right
            return True
        if isinstance(e, A.Conditional):
            return self.eval(e.body, scopes) if self.truth(self.eval(e.test, scopes)) else self.eval(e.orelse, scopes)
        if isinstance(e, A.Tuple):
            return [self.eval(x, scopes) for x in e.elts]
        if isinstance(e, A.Subscript):
            if isinstance(e.value, A.Name) and e.value.id in ('open', 'high', 'low', 'close', 'time'):
                return self.series(e.value.id, self.eval(e.slice, scopes))
            raise NotImplementedError('history of ' + A.unparse(e))
        if isinstance(e, A.Attribute):
            return self.attr(e, scopes)
        if isinstance(e, A.Call):
            return self.call(e, scopes)
        if isinstance(e, A.If):
            if self.truth(self.eval(e.test, scopes)):
                return self.exec_block(e.body, scopes + [{}])
            if e.orelse:
                return self.exec_block(e.orelse, scopes + [{}])
            return None
        if isinstance(e, A.ForTo):
            a = self.eval(e.start, scopes); b = self.eval(e.end, scopes)
            if isna(a) or isna(b): raise RuntimeError('for with na bound')
            step = 1 if a <= b else -1
            if e.step is not None:
                step = abs(self.eval(e.step, scopes)) * step
            i = a
            while (i <= b) if step > 0 else (i >= b):
                sc = {e.target.id: i}
                try:
                    self.exec_block(e.body, scopes + [sc])
                except Brk:
                    break
                except Cont:
                    pass
                i += step
                b = self.eval(e.end, scopes)       # v6: the end bound is evaluated on every iteration
            return None
        if isinstance(e, A.ForIn):
            arr = self.eval(e.iter, scopes)
            for x in list(arr):
                sc = {}
                if isinstance(e.target, A.Tuple):
                    raise NotImplementedError('for [i, x] in')
                sc[e.target.id] = x
                try:
                    self.exec_block(e.body, scopes + [sc])
                except Brk:
                    break
                except Cont:
                    pass
            return None
        if isinstance(e, A.While):
            n = 0
            while self.truth(self.eval(e.test, scopes)):
                n += 1
                if n > 1000000: raise RuntimeError('while runaway')
                try:
                    self.exec_block(e.body, scopes + [{}])
                except Brk:
                    break
                except Cont:
                    pass
            return None
        raise NotImplementedError(type(e).__name__ + ' ' + A.unparse(e)[:80])

    def truth(self, v):
        if isna(v): return False
        if isinstance(v, bool): return v
        raise RuntimeError('non-bool condition: %r' % (v,))

    def attr(self, e, scopes):
        if isinstance(e.value, A.Name):
            ns = e.value.id
            if ns == 'syminfo':
                return {'ticker': self.ticker, 'type': 'cfd', 'currency': 'USD', 'mintick': self.mintick}[e.attr]
            if ns == 'timeframe':
                return {'period': self.tf}[e.attr]
            if ns == 'barstate':
                return {'isconfirmed': True}[e.attr]
            if ns == 'math' and e.attr == 'pi': return math.pi
        obj = self.eval(e.value, scopes)
        if isinstance(obj, UDT):
            return obj._f[e.attr]
        if obj is None:
            raise RuntimeError('field read on na object: ' + A.unparse(e))
        raise NotImplementedError('attr ' + A.unparse(e))

    def args(self, call, scopes):
        pos, kw = [], {}
        for a in call.args:
            v = self.eval(a.value, scopes)
            if a.name: kw[a.name] = v
            else: pos.append(v)
        return pos, kw

    def call(self, e, scopes):
        f = e.func
        if isinstance(f, A.Specialize):        # array.new<T>()
            base = A.unparse(f.value)
            if base == 'array.new':
                return []
            raise NotImplementedError(base)
        if isinstance(f, A.Name):
            name = f.id
            if name in self.funcs:
                pos, kw = self.args(e, scopes)
                return self.user(self.funcs[name].node, pos, kw)
            pos, kw = self.args(e, scopes)
            if name == 'na': return isna(pos[0])
            if name == 'nz': return (pos[1] if len(pos) > 1 else 0) if isna(pos[0]) else pos[0]
            if name == 'time_close':
                tf = pos[0]; sec = TF_SEC[tf]
                t = self.series('time', 0)
                if tf == self.tf: return t + sec * 1000
                return (t // (sec * 1000) + 1) * sec * 1000
            if name in ('indicator', 'strategy', 'plot', 'plotshape'):
                return None
            if name in ('int', 'float'):
                return None if isna(pos[0]) else (int(pos[0]) if name == 'int' else float(pos[0]))
            raise NameError('function ' + name)
        if isinstance(f, A.Attribute):
            # namespace functions
            if isinstance(f.value, A.Name) and f.value.id in ('math', 'array', 'input', 'str', 'timeframe') and f.value.id not in self.flat_names(scopes):
                pos, kw = self.args(e, scopes)
                return self.builtin(f.value.id, f.attr, pos, kw)
            # UDT constructor
            if isinstance(f.value, A.Name) and f.value.id in self.types and f.attr == 'new':
                pos, kw = self.args(e, scopes)
                return self.new_udt(f.value.id, pos, kw)
            # method call on an object (arrays)
            obj = self.eval(f.value, scopes)
            pos, kw = self.args(e, scopes)
            if isinstance(obj, list):
                return self.builtin('array', f.attr, [obj] + pos, kw)
            if obj is None:
                raise RuntimeError('method call on na: ' + A.unparse(e)[:80])
            raise NotImplementedError('method ' + A.unparse(e)[:80])
        raise NotImplementedError('call ' + A.unparse(e)[:80])

    def flat_names(self, scopes):
        return ()

    def new_udt(self, tname, pos, kw):
        fields = self.types[tname]
        d = {}
        for i, (fn, dflt) in enumerate(fields):
            if i < len(pos): d[fn] = pos[i]
            elif fn in kw: d[fn] = kw[fn]
            else: d[fn] = None if dflt is None else self.eval(dflt, [{}])
        return UDT(tname, d)

    def user(self, node, pos, kw):
        sc = {}
        for i, p in enumerate(node.args):
            if i < len(pos): sc[p.name] = pos[i]
            elif p.name in kw: sc[p.name] = kw[p.name]
            elif p.default is not None: sc[p.name] = self.eval(p.default, [self.g])
            else: raise TypeError('missing argument ' + p.name)
        return self.exec_block(node.body, [self.g, sc])

    def builtin(self, ns, name, pos, kw):
        if ns == 'math':
            if name in ('max', 'min'):
                if any(isna(x) for x in pos): return None
                return max(pos) if name == 'max' else min(pos)
            if name == 'abs': return None if isna(pos[0]) else abs(pos[0])
            if name == 'round_to_mintick':
                return None if isna(pos[0]) else math.floor(pos[0] / self.mintick + 0.5) * self.mintick
            if name == 'floor': return None if isna(pos[0]) else int(math.floor(pos[0]))
            if name == 'ceil': return None if isna(pos[0]) else int(math.ceil(pos[0]))
            raise NotImplementedError('math.' + name)
        if ns == 'input':
            title = pos[1] if len(pos) > 1 else kw.get('title')
            dv = pos[0] if pos else kw.get('defval')
            return self.inputs.get(title, dv)
        if ns == 'str':
            if name == 'contains': return pos[1] in pos[0]
            raise NotImplementedError('str.' + name)
        if ns == 'timeframe':
            if name == 'in_seconds': return TF_SEC[pos[0]]
            raise NotImplementedError('timeframe.' + name)
        if ns == 'array':
            if name in ('new_float', 'new_int', 'new_bool'):
                n = pos[0] if pos else kw.get('size', 0)
                iv = pos[1] if len(pos) > 1 else kw.get('initial_value')
                return [iv] * n
            if name == 'from': return list(pos)
            a = pos[0]
            if name == 'push': a.append(pos[1]); return None
            if name == 'size': return len(a)
            if name == 'get':
                i = pos[1]
                if isna(i) or not (0 <= i < len(a)): raise IndexError('array.get index %r size %d' % (i, len(a)))
                return a[i]
            if name == 'set':
                i = pos[1]
                if isna(i) or not (0 <= i < len(a)): raise IndexError('array.set index %r size %d' % (i, len(a)))
                a[i] = pos[2]; return None
            if name == 'shift':
                if not a: raise IndexError('shift of empty array')
                return a.pop(0)
            if name == 'remove':
                i = pos[1]
                if isna(i) or not (0 <= i < len(a)): raise IndexError('array.remove index %r size %d' % (i, len(a)))
                return a.pop(i)
            if name == 'slice':
                s0, s1 = pos[1], pos[2]
                if not (0 <= s0 <= s1 <= len(a)): raise IndexError('slice')
                return a[s0:s1]            # a copy here; the script copies it at once
            if name == 'copy': return list(a)
            raise NotImplementedError('array.' + name)
        raise NotImplementedError(ns + '.' + name)
