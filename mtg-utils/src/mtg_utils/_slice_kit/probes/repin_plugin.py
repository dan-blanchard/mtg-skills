"""repin_plugin.py: a pytest plugin (loaded by ``slice-kit repin`` with `-p repin_plugin`). For each test
that fails on an assertion in a tests/ file, reads the failing `assert` statement's AST and
the frame's real values, and writes one JSON line to $REPIN_OUT: either a rewrite plan (the
literal sites and their new text) or a reason it cannot rewrite (the form it does not know).
Forms: `x == pytest.approx(lit, rel=/abs=)`, `lo <= x <= hi` (two literals), `x == lit`
(exact). A literal may sit in the assert, or in the test's @pytest.mark.parametrize rows.
A literal shared with a case that passes (or fails differently) is LISTED, never rewritten."""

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


def call_tb(call):
    ent = None
    for e in call.excinfo.traceback:
        p = str(e.path)
        if "/tests/" in p and p.endswith(".py") and "/site-packages/" not in p:
            ent = e
    return ent


def _analyse(item, call):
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


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    yield
    if call.when != "call" or call.excinfo is None:
        return
    rec = dict(nodeid=item.nodeid)
    try:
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
