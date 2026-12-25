"""repin_plugin.py: a pytest plugin (loaded by ``slice-kit repin`` with `-p repin_plugin`). For each test
that fails on an assertion in a tests/ file, reads the failing `assert` statement's AST and
the frame's real values, and writes one JSON line to $REPIN_OUT: either a rewrite plan (the
literal sites and their new text) or a reason it cannot rewrite (the form it does not know).
Forms: `x == pytest.approx(lit, rel=/abs=)`, `lo <= x <= hi` (two literals), `x == lit`
(exact), `E * a < x < E * b` (E a literal, a parameter or a zip element), `helper(x, expected)` where the module-level helper is a pure comparison of its
two arguments (the expected side, told from the helper's body: the argument its range is built around or `approx` is given; first or second: a literal, a parameter, `hand[0]`, `3 * p`; or a helper
that checks a tuple of such pairs). A literal may sit in the assert, or in the test's @pytest.mark.parametrize rows.
A literal shared with a case that passes (or fails differently), or in a parametrize list another
test also reads, or whose parameter another assert of the test reads without being checked in the
same round (`_unchecked`), is LISTED, never rewritten."""

import ast
import collections
import json
import os

import pytest

OUT = os.environ["REPIN_OUT"]
_src = {}
_counts = collections.Counter()  # (file, func, argname|'*', index) -> items sharing it


def _tree(path):
    if path not in _src:
        s = open(path, encoding="utf-8").read()
        _src[path] = (s, ast.parse(s), s.split("\n"))
    return _src[path]


def _is_num(n):
    return (
        isinstance(n, ast.Constant)
        and isinstance(n.value, (int, float))
        and not isinstance(n.value, bool)
    )


def _lit(n):
    """(node holding the digits, signed value) of a numeric literal, else None."""
    if _is_num(n):
        return n, float(n.value)
    if (
        isinstance(n, ast.UnaryOp)
        and isinstance(n.op, (ast.USub, ast.UAdd))
        and _is_num(n.operand)
    ):
        return n, float(n.operand.value) * (-1 if isinstance(n.op, ast.USub) else 1)
    return None


def _seg(lines, n):
    if n.lineno != n.end_lineno:
        return None
    return lines[n.lineno - 1].encode()[n.col_offset : n.end_col_offset].decode()


def _fname(call):
    f = call.func
    return f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")


def _r(v):
    return repr(v)[:200]


def pytest_collection_modifyitems(items):
    for it in items:
        cs = getattr(it, "callspec", None)
        f = str(it.path)
        fn = it.originalname
        _counts[(f, fn, "*", "")] += 1
        if cs:
            for a, v in cs.params.items():
                _counts[(f, fn, a, _r(v))] += 1
                for b, w in cs.params.items():
                    if b != a:
                        _counts[(f, fn, a, _r(v), b, _r(w))] += 1


def _decimals(txt):
    return (
        len(txt.split(".")[1].split("e")[0])
        if "." in txt and "e" not in txt.lower()
        else None
    )


def _fmt(new, old_txt, tol=None, sig_min=3):
    """New literal text: the old text's decimals at least, more until the rounding costs
    less than a tenth of the tolerance; an old text with no decimals or an exact pin: repr."""
    if isinstance(new, int) or float(new).is_integer() and "." not in old_txt:
        return str(int(new))
    d = _decimals(old_txt)
    if d is None or "e" in old_txt.lower():
        return repr(float(new))
    if tol is None:
        return repr(float(new))
    for k in range(d, 13):
        s = f"{new:.{k}f}"
        if abs(float(s) - new) <= 0.1 * tol or k == 12:
            return s
    return repr(new)


#: How the reason of a test marked ``xfail`` begins (``repin`` names these apart).
EXPECTED = "expected to fail"


class Unread(Exception):
    pass


def _resolve(node, fnode, item, tree, env, cell_only=False):
    """The editable site of a numeric expression: ('lit', value, site) or raises Unread."""
    lt = _lit(node)
    if lt:
        n, v = lt
        if n.lineno != n.end_lineno:
            raise Unread("literal spans lines")
        return dict(
            value=v,
            text=None,
            node=n,
            key=(str(item.path), "body", n.lineno, n.col_offset),
            shared=("*", ""),
        )
    if (
        isinstance(node, ast.Name)
        and getattr(item, "callspec", None)
        and node.id in item.callspec.params
    ):
        a = node.id
        for dec in fnode.decorator_list:
            if not (isinstance(dec, ast.Call) and _fname(dec) == "parametrize"):
                continue
            names = dec.args[0] if dec.args else None
            vals = (
                dec.args[1]
                if len(dec.args) > 1
                else next((k.value for k in dec.keywords if k.arg == "argvalues"), None)
            )
            if isinstance(names, ast.Constant) and isinstance(names.value, str):
                nl = [x.strip() for x in names.value.split(",")]
            elif isinstance(names, (ast.Tuple, ast.List)):
                nl = [e.value for e in names.elts if isinstance(e, ast.Constant)]
            else:
                continue
            if a not in nl:
                continue
            if isinstance(vals, ast.Name):
                tgt = [
                    s
                    for s in tree.body
                    if isinstance(s, ast.Assign)
                    and any(
                        isinstance(t, ast.Name) and t.id == vals.id for t in s.targets
                    )
                ]
                if not tgt:
                    raise Unread(
                        f"parametrize values {vals.id} not assigned in this file"
                    )
                if (
                    sum(
                        isinstance(x, ast.Name)
                        and x.id == vals.id
                        and isinstance(x.ctx, ast.Load)
                        for x in ast.walk(tree)
                    )
                    > 1
                ):
                    raise Unread("parametrize list shared with another test")
                vals = tgt[-1].value
            if not isinstance(vals, (ast.List, ast.Tuple)):
                raise Unread("parametrize values not a literal list")
            want = [item.callspec.params[n] for n in nl]
            hits = []
            for i, rw in enumerate(vals.elts):
                cells = (
                    rw.args
                    if isinstance(rw, ast.Call) and _fname(rw) == "param"
                    else (
                        rw.elts
                        if isinstance(rw, (ast.Tuple, ast.List)) and len(nl) > 1
                        else [rw]
                    )
                )
                if len(cells) != len(nl):
                    continue
                try:
                    got = [
                        eval(compile(ast.Expression(c), "<repin>", "eval"), env)
                        for c in cells
                    ]
                except Exception:
                    continue
                if all(g is w or g == w for g, w in zip(got, want)):
                    hits.append(i)
            if len(hits) != 1:
                raise Unread(
                    f"parametrize row not found by value ({len(hits)} matches)"
                )
            idx = hits[0]
            row = vals.elts[idx]
            if isinstance(row, ast.Call) and _fname(row) == "param":
                row = (
                    ast.Tuple(elts=row.args, ctx=ast.Load())
                    if len(nl) > 1
                    else (row.args[0] if row.args else None)
                )
            cell = (
                row.elts[nl.index(a)]
                if len(nl) > 1
                and isinstance(row, (ast.Tuple, ast.List))
                and len(row.elts) == len(nl)
                else (row if len(nl) == 1 else None)
            )
            if cell_only:
                return dict(cell=cell, shared=(a, _r(item.callspec.params[a])))
            lt = _lit(cell) if cell is not None else None
            if not lt:
                raise Unread(f"parametrized {a} is not a numeric literal in its row")
            n, v = lt
            return dict(
                value=v,
                text=None,
                node=n,
                key=(str(item.path), "param", n.lineno, n.col_offset),
                shared=(a, _r(item.callspec.params[a])),
            )
        raise Unread(f"{a} is a parameter not set by a parametrize in this function")
    if (
        isinstance(node, ast.Subscript)
        and isinstance(node.value, ast.Name)
        and isinstance(node.slice, ast.Constant)
        and isinstance(node.slice.value, int)
        and not isinstance(node.slice.value, bool)
        and getattr(item, "callspec", None)
        and node.value.id in item.callspec.params
    ):
        # hand[0]: one element of a tuple cell of a parametrize row, by a constant index
        site = _resolve(node.value, fnode, item, tree, env, cell_only=True)
        row_cell, a = site["cell"], site["shared"][0]
        k = node.slice.value
        if not isinstance(row_cell, (ast.Tuple, ast.List)) or not (
            0 <= k < len(row_cell.elts)
        ):
            raise Unread("subscript is not an index into a literal tuple")
        lt = _lit(row_cell.elts[k])
        if not lt:
            raise Unread("tuple element is not a numeric literal")
        n, v = lt
        return dict(
            value=v,
            text=None,
            node=n,
            key=(str(item.path), "param", n.lineno, n.col_offset),
            shared=(a, _r(item.callspec.params[a])),
        )
    if (
        isinstance(node, ast.Subscript)
        and isinstance(node.value, ast.Name)
        and isinstance(node.slice, ast.Name)
        and getattr(item, "callspec", None)
        and node.value.id in item.callspec.params
        and node.slice.id in item.callspec.params
    ):
        # hand[board]: one element of a tuple cell of a parametrize row, picked by another parameter
        site = _resolve(node.value, fnode, item, tree, env, cell_only=True)
        row_cell, a = site["cell"], site["shared"][0]
        k = item.callspec.params[node.slice.id]
        if (
            not isinstance(k, int)
            or isinstance(k, bool)
            or not isinstance(row_cell, (ast.Tuple, ast.List))
            or k >= len(row_cell.elts)
        ):
            raise Unread("subscript key is not an index into a literal tuple")
        lt = _lit(row_cell.elts[k])
        if not lt:
            raise Unread("tuple element is not a numeric literal")
        n, v = lt
        b = node.slice.id
        return dict(
            value=v,
            text=None,
            node=n,
            key=(str(item.path), "param", n.lineno, n.col_offset),
            shared=(a, _r(item.callspec.params[a]), b, _r(item.callspec.params[b])),
        )
    if isinstance(node, (ast.BinOp, ast.Call)):
        raise Unread(
            f"expected value is an expression ({ast.unparse(node)[:50]}): hand arithmetic keeps its form"
        )
    raise Unread(f"expected value is not a literal ({ast.unparse(node)[:50]})")


_SAFE_CALLS = {
    "abs",
    "min",
    "max",
    "sorted",
    "float",
    "approx",
    "isclose",
    "all",
    "zip",
}
_SAFE_MODULES = {"math", "pytest"}


def _pure_names(fd):
    """The names a helper's pure body may read, or None when it is not pure: only its
    parameters and plain local assignments, constants, arithmetic, comparisons and the
    calls of `_SAFE_CALLS` (and `math.isclose`, `pytest.approx`)."""
    if len(fd.args.args) != 2 or fd.args.vararg or fd.args.kwarg or fd.args.kwonlyargs:
        return None
    params = [a.arg for a in fd.args.args]
    body = list(fd.body)
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
    ):
        body = body[1:]
    if not body or not isinstance(body[-1], ast.Return) or body[-1].value is None:
        return None
    local = set(params)
    for stmt in body[:-1]:
        if not isinstance(stmt, ast.Assign):
            return None
        for t in stmt.targets:
            for x in ast.walk(t):
                if isinstance(x, ast.Name):
                    local.add(x.id)
    for stmt in body:
        for x in ast.walk(stmt):
            if isinstance(x, ast.Name):
                if x.id not in local | _SAFE_CALLS | _SAFE_MODULES:
                    return None
            elif isinstance(x, ast.Call):
                f = x.func
                ok = (isinstance(f, ast.Name) and f.id in _SAFE_CALLS) or (
                    isinstance(f, ast.Attribute)
                    and isinstance(f.value, ast.Name)
                    and f.value.id in _SAFE_MODULES
                )
                if not ok:
                    return None
            elif isinstance(x, ast.Attribute):
                if not (isinstance(x.value, ast.Name) and x.value.id in _SAFE_MODULES):
                    return None
            elif isinstance(
                x,
                (
                    ast.Subscript,
                    ast.Lambda,
                    ast.GeneratorExp,
                    ast.ListComp,
                    ast.NamedExpr,
                    ast.Await,
                    ast.Yield,
                ),
            ):
                return None
    used = {x.id for x in ast.walk(body[-1]) if isinstance(x, ast.Name)}
    used |= {x.id for st in body[:-1] for x in ast.walk(st) if isinstance(x, ast.Name)}
    return params if all(p in used for p in params) else None


def _expected_index(fd):
    """Which argument (0 or 1) of a pure two-argument comparison is the EXPECTED one, read
    from its body: the one a range is built around (it meets a numeric literal in `*`, `/`,
    `+` or `-`) or the one `approx` is given. ``None`` when the body does not say (neither
    or both, a symmetric test like ``abs(a - b) < tol``)."""
    params = [a.arg for a in fd.args.args]
    found = set()
    for x in ast.walk(fd):
        if isinstance(x, ast.BinOp) and isinstance(
            x.op, (ast.Mult, ast.Div, ast.Add, ast.Sub)
        ):
            for side, other in ((x.left, x.right), (x.right, x.left)):
                if isinstance(side, ast.Name) and side.id in params and _lit(other):
                    found.add(params.index(side.id))
        elif (
            isinstance(x, ast.Call)
            and _fname(x) == "approx"
            and x.args
            and isinstance(x.args[0], ast.Name)
            and x.args[0].id in params
        ):
            found.add(params.index(x.args[0].id))
    return found.pop() if len(found) == 1 else None


def _call(fn, ei, actual, expected):
    """``fn`` called with its arguments in the helper's own order."""
    return fn(actual, expected) if ei == 1 else fn(expected, actual)


def _module_func(tree, name):
    found = [s for s in tree.body if isinstance(s, ast.FunctionDef) and s.name == name]
    return found[-1] if found else None


def _composite(fd, tree):
    """`return all(H(x, y) for x, y in zip(E, <2nd param>))` with H a pure helper:
    -> (first param, E, H) or None."""
    params = [a.arg for a in fd.args.args]
    if len(params) != 2 or fd.args.vararg or fd.args.kwarg:
        return None
    body = [
        s
        for s in fd.body
        if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))
    ]
    if len(body) != 1 or not isinstance(body[0], ast.Return):
        return None
    r = body[0].value
    if not (
        isinstance(r, ast.Call)
        and isinstance(r.func, ast.Name)
        and r.func.id == "all"
        and len(r.args) == 1
        and isinstance(r.args[0], ast.GeneratorExp)
    ):
        return None
    g = r.args[0]
    if len(g.generators) != 1:
        return None
    comp = g.generators[0]
    if not (
        isinstance(comp.target, ast.Tuple)
        and len(comp.target.elts) == 2
        and all(isinstance(e, ast.Name) for e in comp.target.elts)
        and isinstance(comp.iter, ast.Call)
        and isinstance(comp.iter.func, ast.Name)
        and comp.iter.func.id == "zip"
        and len(comp.iter.args) == 2
        and isinstance(comp.iter.args[1], ast.Name)
        and comp.iter.args[1].id == params[1]
    ):
        return None
    x, y = (e.id for e in comp.target.elts)
    el = g.elt
    if not (
        isinstance(el, ast.Call)
        and isinstance(el.func, ast.Name)
        and not el.keywords
        and [a.id for a in el.args if isinstance(a, ast.Name)] == [x, y]
        and len(el.args) == 2
    ):
        return None
    h = _module_func(tree, el.func.id)
    if h is None or _pure_names(h) is None:
        return None
    return params[0], comp.iter.args[0], el.func.id


def _factor(node):
    """(base, factor) of `3 * p`, `p * 3`, `p / 2`; else (node, 1.0)."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Div)):
        left, right = _lit(node.left), _lit(node.right)
        if isinstance(node.op, ast.Mult):
            if left is not None and right is None:
                return node.right, left[1]
            if right is not None and left is None:
                return node.left, right[1]
        elif right is not None and left is None and right[1]:
            return node.left, 1.0 / right[1]
    return node, 1.0


def _text_for(target, old_core, ok):
    """The literal text for `target` keeping the old text's decimals, more only until
    `ok(value)` holds (the helper accepts every actual it must)."""
    sign = -1.0 if target < 0 else 1.0
    v = abs(target)
    if "e" in old_core.lower():
        cands = [repr(v)]
    else:
        d = _decimals(old_core)
        cands = (
            [str(round(v))] + [f"{v:.{k}f}" for k in range(1, 13)]
            if d is None
            else [f"{v:.{k}f}" for k in range(d, 13)]
        )
    for c in cands:
        if ok(sign * float(c)):
            return c
    raise Unread(
        "no rounding of the actual value satisfies every assert on the literal"
    )


def _num(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise Unread("actual is not a number")
    return float(x)


def _analyse_helper(st, call, fnode, item, tree, env, path, lines, ev):
    """`assert helper(actual, expected)` where the helper is a module-level pure
    comparison of its two arguments, or a composite over a tuple of such pairs."""
    name = call.func.id
    fd = _module_func(tree, name)
    if fd is None or call.keywords or len(call.args) != 2 or name not in env:
        raise Unread(
            f"assert is a call of {name}, not a module-level helper of two arguments"
        )
    fn = env[name]
    if _pure_names(fd) is not None:
        ei = _expected_index(fd)
        if ei is None:
            raise Unread(
                f"which argument of {name} is the expected one cannot be read from its body"
            )
        ai = 1 - ei
        base, factor = _factor(call.args[ei])
        site = _resolve(base, fnode, item, tree, env)
        actual = _num(ev(call.args[ai]))
        cons = [(actual, factor)]
        for other in ast.walk(fnode):
            if (
                isinstance(other, ast.Assert)
                and other is not st
                and isinstance(other.test, ast.Call)
                and isinstance(other.test.func, ast.Name)
                and other.test.func.id == name
                and len(other.test.args) == 2
                and not other.test.keywords
            ):
                try:
                    b2, f2 = _factor(other.test.args[ei])
                    if _resolve(b2, fnode, item, tree, env)["key"] != site["key"]:
                        continue
                    cons.append((_num(ev(other.test.args[ai])), f2))
                except Exception:
                    continue
        n = site["node"]
        core = _seg(lines, n)
        if core is None:
            raise Unread("literal spans lines")
        core = core.lstrip("+-")
        target = actual / factor if factor else None
        if not target and target != 0:
            raise Unread("zero factor")
        try:
            text = _text_for(
                target, core, lambda x: all(_call(fn, ei, a, f * x) for a, f in cons)
            )
        except Unread:
            if len(cons) > 1:
                raise Unread(
                    f"the literal also feeds {len(cons) - 1} other assert(s) of {name} that "
                    "cannot agree with this one within the helper's range"
                ) from None
            raise
        return "helper", st, [(site, target, text)], path, lines, fnode, actual
    comp = _composite(fd, tree)
    if comp is None:
        raise Unread(
            f"assert is a call of {name}, a helper that is not a pure comparison of its two arguments"
        )
    p0, e_expr, hname = comp
    hfn = env[hname]
    hei = _expected_index(_module_func(tree, hname))
    if hei is None:
        raise Unread(
            f"which argument of {hname} is the expected one cannot be read from its body"
        )
    env2 = dict(env)
    env2[p0] = ev(call.args[0])
    actuals = list(eval(compile(ast.Expression(e_expr), "<repin>", "eval"), env2))
    a1 = call.args[1]
    if isinstance(a1, (ast.Tuple, ast.List)):
        cells, kind, shared = a1.elts, "body", ("*", "")
    elif isinstance(a1, ast.Name):
        got = _resolve(a1, fnode, item, tree, env, cell_only=True)
        if not isinstance(got["cell"], (ast.Tuple, ast.List)):
            raise Unread("expected tuple is not a literal tuple in its row")
        cells, kind, shared = got["cell"].elts, "param", got["shared"]
    else:
        raise Unread(f"expected tuple is an expression ({ast.unparse(a1)[:50]})")
    if len(cells) != len(actuals):
        raise Unread("expected tuple and the actual values differ in length")
    edits = []
    for cell, raw in zip(cells, actuals, strict=True):
        act = _num(raw)
        if _call(hfn, hei, act, ev(cell)):
            continue
        lt = _lit(cell)
        if lt is None or cell.lineno != cell.end_lineno:
            raise Unread("tuple element is not a numeric literal")
        n, _ = lt
        site = dict(
            node=n,
            key=(str(item.path), kind, n.lineno, n.col_offset),
            shared=shared,
        )
        core = _seg(lines, n).lstrip("+-")
        text = _text_for(act, core, lambda x, act=act: _call(hfn, hei, act, x))
        edits.append((site, act, text))
    if not edits:
        raise Unread("no element of the expected tuple fails")
    return "helper", st, edits, path, lines, fnode, edits[0][1]


def _loop_element(st, fnode, env, tree, item, name):
    """`for ..., name, ... in zip(A, B, ...)`: the tuple-cell element of the iteration the
    failing assert sits in, when that argument is a parameter's tuple (or a tuple
    literal): the site dict, else raises Unread."""
    for loop in ast.walk(fnode):
        if not (
            isinstance(loop, ast.For)
            and loop.lineno <= st.lineno <= loop.end_lineno
            and isinstance(loop.target, ast.Tuple)
            and all(isinstance(e, ast.Name) for e in loop.target.elts)
            and name in [e.id for e in loop.target.elts]
            and isinstance(loop.iter, ast.Call)
            and isinstance(loop.iter.func, ast.Name)
            and loop.iter.func.id == "zip"
            and len(loop.iter.args) == len(loop.target.elts)
        ):
            continue
        names = [e.id for e in loop.target.elts]
        lists = [
            list(eval(compile(ast.Expression(a), "<repin>", "eval"), env))
            for a in loop.iter.args
        ]
        now = [env[n] for n in names]
        idx = next(
            (i for i, row in enumerate(zip(*lists, strict=False)) if list(row) == now),
            None,
        )
        if idx is None:
            raise Unread("the loop's current pair is not in its zip")
        arg = loop.iter.args[names.index(name)]
        if isinstance(arg, (ast.Tuple, ast.List)):
            cells, kind, shared = arg.elts, "body", ("*", "")
        elif isinstance(arg, ast.Name):
            got = _resolve(arg, fnode, item, tree, env, cell_only=True)
            if not isinstance(got["cell"], (ast.Tuple, ast.List)):
                raise Unread("loop values are not a literal tuple in their row")
            cells, kind, shared = got["cell"].elts, "param", got["shared"]
        else:
            raise Unread("loop values are not a parameter or a tuple literal")
        lt = _lit(cells[idx]) if idx < len(cells) else None
        if lt is None:
            raise Unread("loop element is not a numeric literal")
        n, _ = lt
        return dict(
            node=n, key=(str(item.path), kind, n.lineno, n.col_offset), shared=shared
        )
    raise Unread(f"{name} is not a name this form can place")


def _scaled(n):
    """(base, factor) of `base * 0.99` / `0.99 * base`, else None."""
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mult):
        left, right = _lit(n.left), _lit(n.right)
        if left is not None and right is None:
            return n.right, left[1]
        if right is not None and left is None:
            return n.left, right[1]
    return None


def _scaled_pair(lo_n, hi_n):
    """((lo_base, lo_factor), (hi_base, hi_factor)) of `E * a` and `E * b` with the same
    E; when both sides are two literals (`2.31 * 0.99 < x < 2.31 * 1.01`) E is the one
    value they share."""
    a, b = _scaled(lo_n), _scaled(hi_n)
    if a and b and ast.dump(a[0]) == ast.dump(b[0]):
        return a, b
    if all(
        isinstance(n, ast.BinOp)
        and isinstance(n.op, ast.Mult)
        and _lit(n.left)
        and _lit(n.right)
        for n in (lo_n, hi_n)
    ):
        lo_sides = [(lo_n.left, lo_n.right), (lo_n.right, lo_n.left)]
        hi_sides = [(hi_n.left, hi_n.right), (hi_n.right, hi_n.left)]
        found = [
            ((lb, _lit(lf)[1]), (hb, _lit(hf)[1]))
            for lb, lf in lo_sides
            for hb, hf in hi_sides
            if _lit(lb)[1] == _lit(hb)[1]
        ]
        if len(found) == 1:
            return found[0]
    return None


def _analyse_scaled(st, lo_n, v_n, hi_n, fnode, item, tree, env, path, lines, ev):
    """`E * a < v < E * b` with the same E on both sides: E is a literal (both
    occurrences rewritten), a parameter, or the loop element of a zip."""
    (lo_b, lo_f), (hi_b, hi_f) = _scaled_pair(lo_n, hi_n)
    new = _num(ev(v_n))

    def ok(x):
        return min(lo_f * x, hi_f * x) < new < max(lo_f * x, hi_f * x)

    if _lit(lo_b) is not None:
        sites = []
        for b in (lo_b, hi_b):
            n, _ = _lit(b)
            if n.lineno != n.end_lineno:
                raise Unread("literal spans lines")
            sites.append(
                dict(
                    node=n,
                    key=(str(item.path), "body", n.lineno, n.col_offset),
                    shared=("*", ""),
                )
            )
    elif isinstance(lo_b, ast.Name) and not (
        getattr(item, "callspec", None) and lo_b.id in item.callspec.params
    ):
        sites = [_loop_element(st, fnode, env, tree, item, lo_b.id)]
    else:
        sites = [_resolve(lo_b, fnode, item, tree, env)]
    edits = []
    for site in sites:
        n = site["node"]
        core = _seg(lines, n)
        if core is None:
            raise Unread("literal spans lines")
        core = core.lstrip("+-")
        edits.append((site, new, _text_for(new, core, ok)))
    return "scaled", st, edits, path, lines, fnode, new


def call_tb(call):
    ent = None
    for e in call.excinfo.traceback:
        p = str(e.path)
        if "/tests/" in p and p.endswith(".py") and "/site-packages/" not in p:
            ent = e
    return ent


def _unchecked(st, fnode, item, tree, env, ev, edits):
    """Raises Unread when a parametrized literal about to be rewritten is also read by
    another assert of the test that this round did not check against the new value: one
    that names the same literal but is not a call of the failing assert's own helper whose
    actual evaluated here (the test stopped at the first failure, or the form is not read).
    Asserts reading a different element of the same parameter are not readers."""
    for site, _new, _tol in edits:
        if site["key"][1] != "param":
            continue
        a = site["shared"][0]
        for o in ast.walk(fnode):
            if not isinstance(o, ast.Assert) or o is st:
                continue
            parent = {c: p for p in ast.walk(o.test) for c in ast.iter_child_nodes(p)}
            for nm in ast.walk(o.test):
                if not (isinstance(nm, ast.Name) and nm.id == a):
                    continue
                up = parent.get(nm)
                expr = up if isinstance(up, ast.Subscript) and up.value is nm else nm
                try:
                    same = _resolve(expr, fnode, item, tree, env)["key"] == site["key"]
                except Exception:
                    same = True  # not placed: it may read this literal
                if not same:
                    continue
                t, h = o.test, st.test
                try:
                    if not (
                        isinstance(t, ast.Call)
                        and isinstance(h, ast.Call)
                        and isinstance(t.func, ast.Name)
                        and isinstance(h.func, ast.Name)
                        and t.func.id == h.func.id
                        and len(t.args) == 2
                        and not t.keywords
                    ):
                        raise Unread("other form")
                    fd = _module_func(tree, t.func.id)
                    ei = _expected_index(fd) if fd is not None else None
                    _num(ev(t.args[0 if ei is None else 1 - ei]))
                except Exception:
                    raise Unread(
                        "another assert on this value was not checked "
                        f"(line {o.lineno}: it could not be evaluated or is a form not read)"
                    ) from None


def _analyse(item, call):
    form = _analyse_form(item, call)
    ent = call_tb(call)
    _s, tree, _lines = _tree(str(ent.path))
    st, fnode, edits = form[1], form[5], form[2]
    env = dict(ent.frame.f_globals)
    env.update(ent.frame.f_locals)

    def ev(x):
        return eval(compile(ast.Expression(x), "<repin>", "eval"), env)

    _unchecked(st, fnode, item, tree, env, ev, edits)
    return form


def _analyse_form(item, call):
    ent = call_tb(call)
    if ent is None:
        raise Unread("no frame in tests/")
    path = str(ent.path)
    s, tree, lines = _tree(path)
    ln = ent.lineno + 1
    st = None
    for n in ast.walk(tree):
        if isinstance(n, ast.Assert) and n.lineno <= ln <= n.end_lineno:
            st = n
    if st is None:
        raise Unread(f"line {ln} is not an assert in the test file")
    fnode = None
    for n in ast.walk(tree):
        if (
            isinstance(n, ast.FunctionDef)
            and n.name == item.originalname
            and n.lineno <= ln <= n.end_lineno
        ):
            fnode = n
    if fnode is None:
        raise Unread("assert is in a helper, not the test function")
    env = dict(ent.frame.f_globals)
    env.update(ent.frame.f_locals)

    def ev(x):
        return eval(compile(ast.Expression(x), "<repin>", "eval"), env)

    t = st.test
    if isinstance(t, ast.Call) and isinstance(t.func, ast.Name):
        return _analyse_helper(st, t, fnode, item, tree, env, path, lines, ev)
    if not isinstance(t, ast.Compare):
        raise Unread("assert is not a comparison: " + ast.unparse(t)[:70])
    ops = t.ops
    if len(ops) == 1 and isinstance(ops[0], ast.Eq):
        a, b = t.left, t.comparators[0]
        for act, exp in ((a, b), (b, a)):
            if isinstance(exp, ast.Call) and _fname(exp) == "approx" and exp.args:
                kw = {
                    k.arg: ev(k.value) for k in exp.keywords if k.arg in ("rel", "abs")
                }
                site = _resolve(exp.args[0], fnode, item, tree, env)
                new = ev(act)
                if isinstance(new, bool) or not isinstance(new, (int, float)):
                    raise Unread("actual is not a number")
                tol = max(
                    (
                        kw.get("rel")
                        if kw.get("rel") is not None
                        else (1e-6 if "abs" not in kw else 0)
                    )
                    * abs(new),
                    kw.get("abs", 1e-12),
                )
                return "approx", st, [(site, float(new), tol)], path, lines, fnode, new
        for act, exp in ((a, b), (b, a)):
            if _lit(exp) is not None and not isinstance(ev(act), (str, bool)):
                new = ev(act)
                if not isinstance(new, (int, float)):
                    raise Unread("actual is not a number")
                site = _resolve(exp, fnode, item, tree, env)
                return (
                    "exact",
                    st,
                    [(site, float(new) if not isinstance(new, int) else new, None)],
                    path,
                    lines,
                    fnode,
                    new,
                )
        raise Unread("== with no numeric literal or approx: " + ast.unparse(t)[:70])
    if len(ops) == 2 and all(isinstance(o, (ast.Lt, ast.LtE)) for o in ops):
        lo_n, v_n, hi_n = t.left, t.comparators[0], t.comparators[1]
        if (
            isinstance(lo_n, ast.BinOp)
            and isinstance(hi_n, ast.BinOp)
            and isinstance(lo_n.op, ast.Sub)
            and isinstance(hi_n.op, ast.Add)
            and ast.dump(lo_n.left) == ast.dump(hi_n.left)
        ):
            site = _resolve(lo_n.left, fnode, item, tree, env)
            new = ev(v_n)
            if isinstance(new, bool) or not isinstance(new, (int, float)):
                raise Unread("actual is not a number")
            width = min(abs(ev(lo_n.right)), abs(ev(hi_n.right)))
            return "centred", st, [(site, float(new), width)], path, lines, fnode, new
        if _scaled_pair(lo_n, hi_n) is not None:
            return _analyse_scaled(
                st, lo_n, v_n, hi_n, fnode, item, tree, env, path, lines, ev
            )
        lo = _resolve(lo_n, fnode, item, tree, env)
        hi = _resolve(hi_n, fnode, item, tree, env)
        new = ev(v_n)
        if isinstance(new, bool) or not isinstance(new, (int, float)):
            raise Unread("actual is not a number")
        c = (lo["value"] + hi["value"]) / 2
        if not c or lo["value"] * hi["value"] <= 0:
            raise Unread("range includes 0: no relative width")
        k = new / c
        return (
            "range",
            st,
            [(lo, lo["value"] * k, None), (hi, hi["value"] * k, None)],
            path,
            lines,
            fnode,
            new,
        )
    raise Unread("comparison form not read: " + ast.unparse(t)[:70])


@pytest.hookimpl(
    hookwrapper=True, tryfirst=True
)  # outside pytest's own, which reads xfail
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    if call.when != "call" or call.excinfo is None:
        return
    rec = dict(nodeid=item.nodeid)
    try:
        if hasattr(
            report, "wasxfail"
        ):  # a known fault: today's value is not the right one
            raise Unread(f"{EXPECTED}: {report.wasxfail or 'no reason given'}")
        if not call.excinfo.errisinstance(AssertionError):
            raise Unread(f"not an assertion: {call.excinfo.typename}")
        form, st, edits, path, lines, fnode, actual = _analyse(item, call)
        edits_actual = (actual,)
        rec.update(form=form, file=path, line=st.lineno, status="plan", edits=[])
        for site, new, tol in edits:
            n = site["node"]
            txt = _seg(lines, n)
            if txt is None:
                raise Unread("literal spans lines")
            core = txt.lstrip("+-")
            if form in ("helper", "scaled"):
                text = tol
            else:
                text = _fmt(abs(new), core, tol) if form != "range" else None
            rec["edits"].append(
                dict(
                    line=n.lineno,
                    col=n.col_offset,
                    end=n.end_col_offset,
                    old=txt,
                    core=core,
                    new=text,
                    key=list(site["key"]),
                    shared=list(site["shared"]),
                    func=item.originalname,
                    val=new,
                )
            )
        if form == "range":
            lo_e, hi_e = rec["edits"]
            for extra in range(0, 10):
                tx = []
                for e in (lo_e, hi_e):
                    d = _decimals(e["core"]) or 0
                    x = abs(e["val"])
                    mag = (
                        max(
                            0,
                            2
                            - int(
                                __import__("math").floor(__import__("math").log10(x))
                            ),
                        )
                        if x
                        else 0
                    )
                    dec = max(d, mag) + extra
                    tx.append(("-" if e["val"] < 0 else "") + f"{x:.{dec}f}")
                lo_r, hi_r = sorted((float(tx[0]), float(tx[1])))
                if lo_r <= edits_actual[0] <= hi_r:
                    break
            lo_e["new"], hi_e["new"] = tx
        for e in rec["edits"]:
            if form != "range":
                e["new"] = ("-" if e["val"] < 0 else "") + e["new"]
    except Unread as exc:
        rec.update(status="list", why=str(exc))
    except Exception as exc:
        rec.update(status="list", why=f"{type(exc).__name__}: {str(exc)[:80]}")
    with open(OUT, "a") as fh:
        fh.write(json.dumps(rec) + "\n")


def pytest_sessionfinish(session):
    with open(OUT + ".counts", "w") as fh:
        json.dump([[*k, v] for k, v in _counts.items()], fh)
