"""``slice-kit pre-review``: the mechanical pre-review of a slice, a check that can send it back.

``pre-review <head> <base> --slice slice.toml`` writes ``pre-review.md`` and its raw outputs,
and ends with exit code 0, 2 (a check failed to run: NOT CHECKED), or with exit code 3 and a
first line ``SEND BACK: ...`` on the HARD findings below (the owner's decision 52); everything
else stays a LOOK pointer the reviewer reads first:

(a) a new or changed test that still passes on the BASE's code. CHANGED means its parsed
    code differs (``ast.dump`` of the function and of the module-level names it reads;
    comments, docstrings and marker comments are ignored). A test carrying the comment
    ``# invariant:`` on or above its ``def`` is exempt and listed apart. An import ERROR on
    the base proves nothing and is listed apart, never hard.
(b) a family or board moving in the census (every family's figures over the played pool,
    head against base) that the declaration's ``moves`` does not name.
(c) a changed file under ``mtg_utils/data/`` whose sha256 no test pins.
(d) the slice reads files git does not track: files of the head WORKTREE (not a bare
    commit: then the section says NOT CHECKED) that are untracked or ignored and sit under
    a directory the diff touches (directly in it, not below), or that a path string in an added
    line names (a test's ``Path("...")``, a ``SHA256SUMS`` line), build artefacts aside (a
    cache, ``*.lock``, ``*.pkl``, ``*.pyc``). One older than the base commit that no added
    line names is a LOOK pointer, not a hard finding. The repo ignores
    ``*.json`` and ``.claude/``; a test can pass on the builder's disk and fail in a clean
    checkout.
(e) a type error on the head, asked for as CI does (``ty check src/``).
(f) where a ``.py`` file of the package or of the tests changed: a failing test of those that
    read the WHOLE source (``headchecks.walkers``), which the slice need not have touched.
(g) a page that says what is not there: a guide, the map, a skill's page (their own tests, on
    every slice, one of documents alone too).
(h) a function, a class or a constant bound twice in one module or class of the package or
    the tests: the second replaces the first in silence.
(i) a lint or format finding on the head, asked for as CI does (``ruff check`` and ``ruff
    format --check`` over ``src/`` and ``tests/``).
(j) where the slice touches ``_card_ir/`` or the list of our parser's rules
    (``headchecks.RULES_LIST``): a card of the card data our parser changes that no rule's
    row of it names. The whole pool is asked, not the committed snapshot alone. A head
    without the list is told under NOT CHECKED; one that takes it away from its base is sent
    back.

(k) a red test in a test file the slice changed, run whole on the head's own code ((a)
    asks them of the base's).

Where the slice touches ``_card_ir/`` or phase's pin, a section of its own says which
abilities are newly read otherwise than the XMage engine reads them (``xmage-kit compare``).
It is SOFT: never a hard finding, and no XMage folder is a line under NOT CHECKED.

(e) to (k) run on a checkout of the head in scratch (``headchecks``): what GitHub or the
joining of two slices would find red.

It runs no tuner, no signals index and no dump, and changes nothing in any worktree. The
head's tests run on the base's source in a scratch copy (an empty HOME and cache, the
network closed, one pytest per file, 4 at a time in all).

At its end it writes the run into the guards' state (the head, the base, the exit code, and
whether the head was a worktree with no change of its own), which the hand-back guard reads.
"""

from __future__ import annotations

import ast
import concurrent.futures as cf
import copy
import functools
import hashlib
import json
import random
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from mtg_utils._guards import state as guards_state
from mtg_utils._slice_kit import card as card_mod
from mtg_utils._slice_kit import duckrun, gitutil, headchecks, isolation, roots, values
from mtg_utils._slice_kit.roots import KitError
from mtg_utils._xmage import compare as xmage

SEND_BACK_CODE = 3
NUMBER_MODS = re.compile(
    r"mtg-utils/src/mtg_utils/_analysis/links/(\w*impact\w*|mana_use|body_presence)\.py$"
)
LINKS = "mtg-utils/src/mtg_utils/_analysis/links/"
CARD_IR = "mtg-utils/src/mtg_utils/_card_ir/"
PHASE_PIN = "mtg-utils/src/mtg_utils/_phase.py"
DATA = re.compile(r"mtg-utils/src/mtg_utils/data/.+")
INVARIANT = "# invariant:"
REPO = Path(".")
T0 = 0.0
OUTD = Path(".")
HARD: list[str] = []
NOT_CHECKED: list[str] = []
BROKEN: list[str] = []  # a check ran and broke: exit 2, never a quiet 0
BROKEN_CODE = 2
#: A line said before a long wait must leave a pipe's buffer before the wait.
FLUSHED = functools.partial(print, flush=True)
WORKERS = 4  # processes at a time: the places ``kit.py`` asks for
#: Code of the package or a test: what a test that reads the whole source looks through.
SOURCE = re.compile(r"(mtg-utils/src|tests)/.+\.py$")
CHANGED_TEST = re.compile(r"tests/mtg-utils/test_[^/]*\.py$")


def git(*a, check=True):
    r = gitutil.run(REPO, *a)
    if check and r.returncode:
        raise KitError(f"git {' '.join(a)}: {r.stderr.strip()[:200]}")
    return r.stdout


def show(rev, path):
    return gitutil.show(REPO, rev, path)


# ---------------------------------------------------------------- section 1
def sec1(base, head, files, numstat):
    L = ["## 1. WHAT CHANGED"]
    L.append(
        "commits: "
        + git("log", "--oneline", f"{base}..{head}").strip().replace("\n", " | ")[:700]
    )
    areas = [
        ("_analysis/links", "_analysis/links/"),
        ("_analysis/lanes", "_analysis/lanes/"),
        ("_card_ir", "_card_ir/"),
        ("_tuner", "_tuner/"),
        ("_proof_kit", "_proof_kit/"),
        ("data/", "mtg_utils/data/"),
        ("tests", "tests/"),
        ("docs", "docs/"),
        ("CLAUDE.md", "CLAUDE.md"),
        ("AGENTS.md", "AGENTS.md"),
    ]
    agg = {}
    other = [0, 0, 0]
    for f, (a, d) in numstat.items():
        for name, key in areas:
            if key in f:
                s = agg.setdefault(name, [0, 0, 0])
                s[0] += 1
                s[1] += a
                s[2] += d
                break
        else:
            other[0] += 1
            other[1] += a
            other[2] += d
    L += ["", "| area | files | + | - |", "|---|---|---|---|"]
    for name, _ in areas:
        if name in agg:
            L.append(f"| {name} | {agg[name][0]} | {agg[name][1]} | {agg[name][2]} |")
    if other[0]:
        L.append(f"| other | {other[0]} | {other[1]} | {other[2]} |")
    L.append(
        f"| total | {len(numstat)} | {sum(v[0] for v in numstat.values())} | {sum(v[1] for v in numstat.values())} |"
    )
    tun = [f for f in files if "/_tuner/" in f or "/_analysis/lanes/" in f]
    if tun:
        return (
            L
            + [
                "",
                f"LOOK: tuner-read code changed ({len(tun)} files, e.g. {tun[0].split('mtg_utils/')[-1]})",
            ],
            "LOOK",
            f"tuner-read change ({len(tun)} files)",
        )
    return (
        L + ["", "PASS: nothing under _tuner/ or _analysis/lanes/ changed"],
        "PASS",
        "",
    )


# ---------------------------------------------------------------- section 2 (hard finding a)
def _dump(node):
    """The parsed code: no line numbers, no comments, and no docstring anywhere in it."""
    n = copy.deepcopy(node)
    for x in ast.walk(n):
        if (
            isinstance(x, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
            and x.body
            and _is_doc(x.body[0])
        ):
            x.body = x.body[1:] or [ast.Pass()]
    return ast.dump(n)


def _is_doc(n):
    return (
        isinstance(n, ast.Expr)
        and isinstance(getattr(n, "value", None), ast.Constant)
        and isinstance(n.value.value, str)
    )


def func_table(src):
    """(tree, test functions, helper functions, other module-level statements), each name -> dump."""
    tree = ast.parse(src)
    funcs, other, helpers, where = {}, {}, {}, {}

    def walk(body, cls):
        for n in body:
            if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef):
                (funcs if n.name.startswith("test") else helpers)[(cls, n.name)] = (
                    _dump(n)
                )
                where[(cls, n.name)] = (
                    min([n.lineno, *[d.lineno for d in n.decorator_list]]),
                    n.lineno,
                )
            elif isinstance(n, ast.ClassDef):
                walk(n.body, cls + (n.name,)) if n.name.startswith(
                    "Test"
                ) else helpers.__setitem__((cls, n.name), _dump(n))
            elif not cls and not _is_doc(n):
                names = (
                    [
                        t.id
                        for t in ast.walk(n)
                        if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store)
                    ]
                    if isinstance(n, ast.Assign | ast.AnnAssign)
                    else []
                )
                for nm in names or [f"<{type(n).__name__}:{ast.unparse(n)[:40]}>"]:
                    other[nm] = ast.dump(n)

    walk(tree.body, ())
    return tree, funcs, helpers, other, where


def refs(dump_text):
    """The names a dumped node reads (Name ids and Attribute attrs)."""
    return set(re.findall(r"Name\(id='(\w+)'", dump_text)) | set(
        re.findall(r"attr='(\w+)'", dump_text)
    )


def invariant_marked(lines, first, defline):
    """``# invariant:`` on the ``def`` or a decorator line, or in the comment lines just above."""
    if any(INVARIANT in lines[i] for i in range(first - 1, defline)):
        return True
    i = first - 2
    while i >= 0 and lines[i].strip().startswith("#"):
        if INVARIANT in lines[i]:
            return True
        i -= 1
    return False


def changed_tests(base, head, test_files):
    """-> ({test id: why}, files with unparsable source, {test ids marked ``# invariant:``})."""
    out, bad, exempt = {}, [], set()
    for f in test_files:
        hs = show(head, f)
        if hs is None:
            continue
        try:
            _, hf, hh, ho, hw = func_table(hs.decode())
        except SyntaxError:
            bad.append(f)
            continue
        bs = show(base, f)
        bf = bh = bo = {}
        if bs is not None:
            try:
                _, bf, bh, bo, _w = func_table(bs.decode())
            except SyntaxError:
                pass
        changed_names = {n for n, s in ho.items() if bo.get(n) != s} | {
            n[-1] for n, s in hh.items() if bh.get(n) != s
        }
        # a helper that reads a changed name is itself changed (closure)
        grew = True
        while grew:
            grew = False
            for n, s in hh.items():
                if n[-1] not in changed_names and refs(s) & changed_names:
                    changed_names.add(n[-1])
                    grew = True
        lines = hs.decode().splitlines()
        for key, s in hf.items():
            nid = f"{f}::" + "::".join((*key[0], key[1]))
            if bf.get(key) != s:
                out[nid] = "new" if key not in bf else "source"
            elif refs(s) & changed_names:
                out[nid] = "via " + ",".join(sorted(refs(s) & changed_names))[:40]
            if nid in out and invariant_marked(lines, *hw[key]):
                exempt.add(nid)
    return out, bad, exempt


def run_chunk(S, ids, home, tag):
    junit = f"{S}/junit-{tag}.xml"
    cmd = [
        *isolation.pytest_cmd(REPO),
        *ids,
        "-q",
        "-p",
        "no:cacheprovider",
        "--rootdir",
        str(S),
        "--continue-on-collection-errors",
        f"--junitxml={junit}",
    ]
    r = subprocess.run(
        cmd,
        cwd=S,
        env=isolation.test_env(Path(home), Path(S)),
        capture_output=True,
        text=True,
        check=False,
    )
    return junit, r.stdout[-3000:]


def sec2(base, head, files, out, args):
    L = [
        "## 2. DO THE NEW TESTS DETECT THE CHANGE (head's tests on BASE's src)  [hard finding a]"
    ]
    tfiles = [f for f in files if CHANGED_TEST.match(f)]
    changed, bad, exempt = changed_tests(base, head, tfiles)
    infra = [f for f in files if f.startswith("tests/") and f not in tfiles]
    seed = args["seed"]
    note = ""
    if args["sample"] and len(changed) > args["sample"]:
        random.seed(seed)
        keep = random.sample(sorted(changed), args["sample"])
        note = f"SAMPLED {args['sample']} of {len(changed)} changed tests, seed {seed}"
        changed = {k: changed[k] for k in keep}
    if not changed:
        return (
            L + ["no new or changed test function found", "", "LOOK: no test changed"],
            "LOOK",
            "no test changed",
        )
    S = Path(tempfile.mkdtemp(prefix="pre.", dir=isolation.scratch_dir(args["root"])))
    try:
        tests = ["tests/mtg-utils", "tests/fixtures", "tests/conftest.py"]
        isolation.extract(REPO, head, [*tests, *isolation.PAGE_PATHS], S)
        isolation.extract(REPO, base, ["mtg-utils/src"], S)
        home = tempfile.mkdtemp(dir=S)
        byfile = {}
        for nid in changed:
            byfile.setdefault(nid.split("::")[0], []).append(nid)
        # one pytest process per test file (a file that fails to import must not stop the others), 4 at a time
        jobs = [byfile[f] for f in sorted(byfile, key=lambda f: -len(byfile[f]))]
        t = time.time()
        res = list(
            args["jobs"].map(
                lambda ij: run_chunk(S, ij[1], home, ij[0]), enumerate(jobs)
            )
        )
        wall = time.time() - t
        rows: dict[str, list] = {}  # nodeid -> [n_fail, n_pass, n_err, first line]
        collect_err = {}
        for k, (junit, _tail) in enumerate(res):
            with (out / "pytest-tails.txt").open("a" if k else "w") as fh:
                fh.write(f"### {jobs[k][0].split(chr(58))[0]}\n{_tail[-600:]}\n")
            if not Path(junit).exists():
                continue
            for tc in ET.parse(junit).getroot().iter("testcase"):
                cls, name = tc.get("classname", ""), tc.get("name", "")
                bad_el = (
                    tc.find("failure")
                    if tc.find("failure") is not None
                    else tc.find("error")
                )
                sk = tc.find("skipped")
                if not cls and name.startswith(
                    "tests."
                ):  # a collection error: the module is the name
                    f = "tests/mtg-utils/" + name.split(".")[-1] + ".py"
                    if f in byfile:
                        txt = (
                            (bad_el.text or bad_el.get("message") or "")
                            if bad_el is not None
                            else ""
                        )
                        ls = [
                            x.strip()
                            for x in txt.splitlines()
                            if re.search(r"\w(Error|Exception): ", x)
                        ]
                        collect_err[f] = (
                            re.sub(r"^E\s+", "", ls[-1]) if ls else "collection failure"
                        )[:150]
                    continue
                mod = cls.split(".")
                fname = None
                for i in range(len(mod)):
                    cand = "tests/mtg-utils/" + mod[i] + ".py"
                    if mod[i].startswith("test_") and cand in byfile:
                        fname, rest = cand, mod[i + 1 :]
                        break
                if fname is None:
                    continue
                base_name = name.split("[")[0]
                if not base_name:  # collection error entry: name is the module
                    collect_err[fname] = (
                        (bad_el.get("message") or "")[:150]
                        if bad_el is not None
                        else ""
                    )
                    continue
                nid = f"{fname}::" + "::".join([*rest, base_name])
                r = rows.setdefault(nid, [0, 0, 0, ""])
                if bad_el is not None:
                    r[0 if bad_el.tag == "failure" else 2] += 1
                    r[3] = (
                        r[3]
                        or (
                            (bad_el.get("message") or bad_el.text or "")
                            .strip()
                            .splitlines()
                            or [""]
                        )[0][:110]
                    )
                elif sk is None:
                    r[1] += 1
        for f, msg in collect_err.items():
            for nid in byfile[f]:
                rows.setdefault(nid, [0, 0, 1, msg])
        (out / "tests-base-src.json").write_text(
            json.dumps(
                {
                    "changed": changed,
                    "exempt": sorted(exempt),
                    "rows": rows,
                    "collect_errors": collect_err,
                },
                indent=1,
            )
        )
    finally:
        shutil.rmtree(S, ignore_errors=True)
    nf = [n for n in changed if rows.get(n, [0, 0, 0])[0]]
    ne = [n for n in changed if n not in nf and rows.get(n, [0, 0, 0])[2]]
    npass = [
        n
        for n in changed
        if n not in nf and n not in ne and rows.get(n, [0, 0, 0, ""])[1]
    ]
    nrun = [n for n in changed if n not in nf and n not in ne and n not in npass]
    ex = [n for n in changed if n in exempt]
    hard = [n for n in npass if n not in exempt]
    L.append(
        f"changed or new test functions: {len(changed)} in {len(byfile)} files (by source: "
        f"{sum(v == 'new' for v in changed.values())} new, {sum(v == 'source' for v in changed.values())} edited, "
        f"{sum(v.startswith('via') for v in changed.values())} via a changed module name/helper); wall {wall:.0f}s"
        + (f"; {note}" if note else "")
    )
    L.append(
        f"on BASE's code: FAILED {len(nf)}  |  PASSED {len(npass)}  |  ERROR {len(ne)}  |  not run/skipped {len(nrun)}  |  marked `{INVARIANT}` {len(ex)}"
    )
    if infra:
        L.append(
            f"note: test infra changed too ({len(infra)} files, e.g. {infra[0]}); not run as tests"
        )
    if bad:
        L.append(f"note: unparsable test files skipped: {bad[:3]}")
    if nrun:
        L.append(
            "not run / skipped (every parameter skipped, or no result): "
            + ", ".join(n.split("::", 1)[1][:40] for n in nrun[:6])
        )
    if ex:
        L += [
            "",
            f"EXEMPT (`{INVARIANT}` on or above the def; they hold on the base too, by design):",
        ]
        L += [
            f"| {n.replace('tests/mtg-utils/', '')[:70]} | {'passed' if n in npass else 'failed' if n in nf else 'error' if n in ne else 'not run'} on base |"
            for n in ex[:25]
        ]
    if hard:
        L += [
            "",
            "PASSED on base and not marked (HARD: these do not detect the slice):",
            "| test | why listed | passed params |",
            "|---|---|---|",
        ]
        L += [
            f"| {n.replace('tests/mtg-utils/', '')[:70]} | {changed[n]} | {rows[n][1]} |"
            for n in hard[:25]
        ]
        if len(hard) > 25:
            L.append(f"... {len(hard) - 25} more in tests-base-src.json")
    if ne:
        L += [
            "",
            "ERROR on base (an import error proves nothing either way; listed apart, never hard):",
            "| test | first line |",
            "|---|---|",
        ]
        L += [
            f"| {n.replace('tests/mtg-utils/', '')[:60]} | {rows[n][3][:90]} |"
            for n in ne[:12]
        ]
        if len(ne) > 12:
            L.append(f"... {len(ne) - 12} more")
    if nf:
        L += [
            "",
            "FAILED on base (detects the slice), first 6:",
            "| test | first line |",
            "|---|---|",
        ]
        L += [
            f"| {n.replace('tests/mtg-utils/', '')[:50]} | {rows[n][3][:90]} |"
            for n in nf[:6]
        ]
    if hard:
        names = ", ".join(n.split("::", 1)[1][:50] for n in hard[:4]) + (
            " ..." if len(hard) > 4 else ""
        )
        HARD.append(
            f"(a) {len(hard)} new or changed test(s) pass on base's code: {names}"
        )
        v, msg = "HARD", f"{len(hard)} test(s) pass on base"
    else:
        v = "LOOK" if nrun or ne else "PASS"
        msg = f"{len(ne)} errors, {len(nrun)} not run" if v == "LOOK" else ""
    L += [
        "",
        f"{v}: {len(nf)} of {len(changed)} fail on base; {len(hard)} pass unmarked; {len(ex)} marked invariant; {len(ne)} errors (an error proves nothing)"
        + ("; SAMPLED" if note else ""),
    ]
    return L, v, msg


# ---------------------------------------------------------------- section 3 (hard finding b)


def values_parquet(root, rev, pool_file, tell):
    limited = roots.limited_pool()

    def starting():
        more = f" --limited {limited}" if limited else ""
        tell(
            f"the census table of {rev[:9]} is not built: about five minutes now "
            f"(beforehand: slice-kit values {rev[:12]} --root {root} "
            f"--pool {pool_file}{more})"
        )

    return values.build(
        root,
        REPO,
        rev,
        kind="played",
        pool_file=pool_file,
        limited_file=limited,
        starting=starting,
        say=lambda m: (OUTD / f"values-{rev[:9]}.log").open("a").write(m + "\n"),
    )


def fmt(v):
    if v in (None, "None", ""):
        return "-"
    try:
        return f"{float(v):.4g}"
    except ValueError:
        return str(v)[:24]


def sec3(base, head, files, out, args):
    L = ["## 3. WHAT MOVED (every family, --played)  [hard finding b]"]
    decl = args["decl"]
    if not any("mtg-utils/src/" in f for f in files):
        return (
            L
            + [
                "no change under mtg-utils/src: nothing can move",
                "",
                "PASS: no source change",
            ],
            "PASS",
            "",
        )
    if args["pool"] is None:
        NOT_CHECKED.append(
            "(b) the census: no played pool (--pool / $MTG_SKILLS_PLAYED_POOL)"
        )
        return (
            L
            + [
                "no played pool given: the census was not run",
                "",
                "LOOK: NOT CHECKED, census not run",
            ],
            "LOOK",
            "census not run",
        )
    try:
        pa = values_parquet(args["root"], base, args["pool"], args["say"])
        pb = values_parquet(args["root"], head, args["pool"], args["say"])
    except KitError as exc:
        NOT_CHECKED.append(f"(b) the census: {exc}")
        BROKEN.append(str(exc))
        return (
            L
            + [
                f"values could not be built: {exc}",
                "",
                "LOOK: NOT CHECKED, census not run",
            ],
            "LOOK",
            "census not run",
        )
    r = duckrun.run("census_values.py", [pa, pb], capture=True)
    (out / "census_any.txt").write_text(r.stdout + r.stderr)
    if r.returncode:
        BROKEN.append("census_values.py")
        NOT_CHECKED.append("(b) the census table failed (census_any.txt)")
    r = duckrun.run(
        "prereview_census.py",
        [pa, pb, args["family"] or "", str(args["seed"])],
        capture=True,
    )
    if r.returncode:
        NOT_CHECKED.append("(b) the census failed")
        BROKEN.append("prereview_census.py")
        return (
            L
            + [
                f"census failed: {r.stderr[-200:]}",
                "",
                "LOOK: NOT CHECKED, census failed",
            ],
            "LOOK",
            "census failed",
        )
    d = json.loads(r.stdout)
    (out / "census.json").write_text(json.dumps(d, indent=1))
    return _census_lines(L, d, decl, args, out, head)


def _census_lines(L, d, decl, args, out, head):
    L.append(
        f"cells compared {d['cells'][0]}, differ {d['cells'][1]} (full table: census_any.txt)"
    )
    boards, fams, undeclared = {}, {}, []
    if d["table"]:
        L += [
            "",
            "| family | board | cells differ | cards | median rel | max rel |",
            "|---|---|---|---|---|---|",
        ]
        for f, b, n, c, med, mx in d["table"]:
            L.append(f"| {f} | {b} | {n} | {c} | {fmt(med)} | {fmt(mx)} |")
            boards[b] = boards.get(b, 0) + n
            fams[f] = fams.get(f, 0) + n
            if not decl.declares(f, b):
                undeclared.append(f"{f}/{b}")
    L += [
        "",
        "differing cells per board: "
        + (", ".join(f"{b} {n}" for b, n in sorted(boards.items())) or "none"),
    ]
    L.append(
        "the declaration's `moves`: "
        + (", ".join(decl.moves) or "none (nothing declared)")
    )
    L.append("families that moved: " + (", ".join(sorted(fams)) or "none"))
    if args["board"]:
        off = {b: n for b, n in boards.items() if b != args["board"]}
        L.append(
            f"expected board '{args['board']}' only; cells moved on other boards: "
            + (", ".join(f"{b} {n}" for b, n in off.items()) or "none")
        )
    fam = (args["family"] or "").lower()
    if fam and d.get("top") is not None:
        for title, key in (
            ("top 10 movers by play weight", "top"),
            (f"random 10 (seed {args['seed']})", "rand"),
        ):
            L += [
                "",
                title,
                "| card | board | part | before | after | words before -> after | w |",
                "|---|---|---|---|---|---|---|",
            ]
            for n, b, p, av, bv, ast_, bst, aw, bw, w in d[key]:
                ww = f"{aw[:18]} -> {bw[:18]}" if aw != bw else ""
                L.append(
                    f"| {n[:30]} | {b} | {p[:14]} | {fmt(av)}{ast_} | {fmt(bv)}{bst} | {ww} | {w} |"
                )
        names = {}
        for key in ("top", "rand"):
            for row in d[key]:
                names.setdefault(row[1], []).append(row[0])
        with open(out / "sample.txt", "w") as fh:
            for b, ns in names.items():
                uniq = list(dict.fromkeys(ns))
                try:
                    r = card_mod.card_text(
                        args["root"], REPO, head, uniq, b, args["family"]
                    )
                    fh.write(f"### board {b}\n{r}\n")
                except KitError as exc:
                    fh.write(f"### board {b}\n{exc}\n")
    if not d["cells"][1]:
        L.append("no cell moved")
    if undeclared:
        HARD.append(
            "(b) moved and not declared: "
            + ", ".join(sorted(undeclared)[:8])
            + (" ..." if len(undeclared) > 8 else "")
        )
        L += [
            "",
            f"HARD: {len(undeclared)} family/board cell(s) moved that the declaration does not name",
        ]
        return L, "HARD", f"undeclared: {', '.join(sorted(undeclared)[:4])}"
    L += [
        "",
        "PASS: every family that moved is declared" if fams else "PASS: no cell moved",
    ]
    return L, "PASS", ""


# ---------------------------------------------------------------- section 4 (hard finding c)
def sec4(base, head, files, out):
    L = ["## 4. INPUT FILES (files under mtg_utils/data/ changed)  [hard finding c]"]
    djs = [f for f in files if DATA.match(f) and show(head, f) is not None]
    if not djs:
        return L + ["no data file changed", "", "PASS: none"], "PASS", ""
    L += [
        "",
        "| file | sha256 (16) | pinned by | provenance keys | writer script |",
        "|---|---|---|---|---|",
    ]
    unpinned = []
    for f in djs:
        raw = show(head, f)
        dig = hashlib.sha256(raw).hexdigest()
        g = gitutil.run(REPO, "grep", "-l", dig, head, "--", "tests").stdout
        pin = (
            ", ".join(sorted({Path(x.split(":", 1)[1]).name for x in g.splitlines()}))
            or "NONE"
        )
        if pin == "NONE":
            g = gitutil.run(REPO, "grep", "-l", dig[:16], head, "--", "tests").stdout
            pin = (
                (
                    "prefix: "
                    + ", ".join(
                        sorted({Path(x.split(":", 1)[1]).name for x in g.splitlines()})
                    )
                )
                if g
                else "NONE"
            )
        if pin == "NONE":
            unpinned.append(Path(f).name)
        prov, scripts = [], []
        if f.endswith(".json"):
            try:
                j = json.loads(raw)

                def scan(o, path, depth):
                    if isinstance(o, dict):
                        for k, v in o.items():
                            if (
                                re.search(
                                    r"source|writer|script|provenance|meta|derived|measur|made|from|readme|info",
                                    str(k),
                                    re.I,
                                )
                                and depth < 2
                            ):
                                prov.append(f"{path}{k}")
                            if depth < 3:
                                scan(v, f"{path}{k}.", depth + 1)
                    elif isinstance(o, list) and depth < 3:
                        for v in o[:40]:
                            scan(v, path, depth + 1)
                    elif isinstance(o, str):
                        scripts.extend(re.findall(r"[~/\w.\-]+\.(?:py|sh)\b", o))

                scan(j, "", 0)
            except json.JSONDecodeError:
                prov = ["(not JSON)"]
        ex = [f"{Path(s).name} (named)" for s in dict.fromkeys(scripts)]
        L.append(
            f"| {Path(f).name} | {dig[:16]} | {pin[:40]} | {', '.join(dict.fromkeys(prov))[:60] or 'NONE'} | {'; '.join(ex[:3])[:80] or 'none named'} |"
        )
    if unpinned:
        HARD.append(
            f"(c) no test pins the sha256 of: {', '.join(unpinned[:6])}"
            + (" ..." if len(unpinned) > 6 else "")
        )
        L += ["", f"HARD: no pinned digest for {', '.join(unpinned)}"]
        return L, "HARD", f"no pinned digest: {', '.join(unpinned)}"
    L += [
        "",
        "PASS: every changed data file's digest is pinned (the writer script is a pointer; not run)",
    ]
    return L, "PASS", ""


# ---------------------------------------------------------------- section 5
def added_lines(base, head, path):
    d = git("diff", "-U0", base, head, "--", path)
    out, ln = [], 0
    for line in d.splitlines():
        m = re.match(r"@@ -\S+ \+(\d+)", line)
        if m:
            ln = int(m.group(1))
            continue
        if line.startswith("+") and not line.startswith("+++"):
            out.append((ln, line[1:]))
            ln += 1
    return out


def sec5(base, head, files, out):
    L = [
        "## 5. HOUSE RULES (grep on the diff's added lines; a pointer, not a proof: the guard tests are the proof)"
    ]
    hits = []
    names = None
    for f in [f for f in files if f.startswith(LINKS) and f.endswith(".py")]:
        add = added_lines(base, head, f)
        if not add:
            continue
        al = dict(add)
        src = show(head, f)
        if src is None:
            continue
        try:
            tree = ast.parse(src.decode())
        except SyntaxError:
            continue
        doc_lines = set()
        for n in ast.walk(tree):
            if (
                isinstance(
                    n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
                )
                and n.body
                and isinstance(n.body[0], ast.Expr)
                and isinstance(n.body[0].value, ast.Constant)
                and isinstance(n.body[0].value.value, str)
            ):
                last = n.body[0].end_lineno or n.body[0].lineno
                doc_lines.update(range(n.body[0].lineno, last + 1))
        short = f.split("_analysis/")[-1]
        if NUMBER_MODS.search(f):
            for n in ast.walk(tree):
                if (
                    isinstance(n, ast.Constant)
                    and isinstance(n.value, (int, float))
                    and not isinstance(n.value, bool)
                    and n.value not in (0, 1)
                    and n.lineno in al
                ):
                    hits.append(("number", short, n.lineno, al[n.lineno].strip()))
        if names is None:
            snap = show(head, "tests/fixtures/card_snapshot.json")
            names = set(json.loads(snap)["cards"]) if snap else set()
        for n in ast.walk(tree):
            if (
                isinstance(n, ast.Constant)
                and isinstance(n.value, str)
                and n.lineno in al
                and n.lineno not in doc_lines
                and n.value in names
                and len(n.value) > 3
            ):
                hits.append(("card name", short, n.lineno, al[n.lineno].strip()))
        for ln, text in add:
            code = text.split("#")[0]
            if (
                re.search(r"\.raw\b|\.description\b|oracle_text", code)
                and ln not in doc_lines
            ):
                hits.append((".raw/.description/oracle_text", short, ln, text.strip()))
            if re.match(r"\s*(from|import)\s", text) and re.search(
                r"clause_grammar|recovery", text
            ):
                hits.append(("import clause_grammar/recovery", short, ln, text.strip()))
    if not hits:
        return (
            L + ["no hit", "", "PASS: no added line hits a house-rule grep"],
            "PASS",
            "",
        )
    L += ["", "| rule | file | line | text |", "|---|---|---|---|"]
    L += [
        f"| {r} | {f[:40]} | {ln} | {t[:70].replace('|', '/')} |"
        for r, f, ln, t in hits[:25]
    ]
    if len(hits) > 25:
        L.append(f"... {len(hits) - 25} more (house-rules.json)")
    (out / "house-rules.json").write_text(json.dumps(hits, indent=1))
    L += [
        "",
        f"LOOK: {len(hits)} hit(s) on added lines (card names checked against the test snapshot's names only)",
    ]
    return L, "LOOK", f"{len(hits)} house-rule hit(s)"


def sec6(base, head, files, numstat):
    L = ["## 6. DOCS"]
    look = []
    new = [
        f
        for f in git(
            "diff", "--name-only", "--diff-filter=A", base, head, "--", "docs/adr/0070"
        ).split()
    ]
    for f in new:
        t = (show(head, f) or b"").decode()
        hs = [
            h
            for h in re.findall(r"^#+ .*$", t, re.M)
            if re.search(r"BEFORE ANYTHING READS", h, re.I)
        ]
        L.append(
            f"new ADR-0070 amendment: {Path(f).name}; heading 'BEFORE ANYTHING READS': {'yes' if hs else 'NO'}"
        )
        if not hs:
            look.append(f"{Path(f).name} lacks a BEFORE ANYTHING READS heading")
    if not new:
        L.append("no new file under docs/adr/0070/")
    bl = numstat.get("docs/plans/backlog.md")
    L.append(
        f"docs/plans/backlog.md: " + (f"+{bl[0]} / -{bl[1]}" if bl else "unchanged")
    )
    cl = [
        f
        for f in files
        if f in ("AGENTS.md", "CLAUDE.md") or re.match(r"docs/adr/0070-[^/]*\.md$", f)
    ]
    L.append(
        "AGENTS.md, CLAUDE.md and the ADR index: "
        + (", ".join(cl) + " TOUCHED" if cl else "untouched")
    )
    if cl:
        look.append("AGENTS.md, CLAUDE.md or the ADR index touched: " + ", ".join(cl))
    nm = [f for f in files if NUMBER_MODS.search(f)]
    fam = any(f.endswith("_analysis/links/families.py") for f in files)
    L.append(
        f"number modules changed: {len(nm)}"
        + (f" ({', '.join(Path(f).name for f in nm[:4])})" if nm else "")
        + f"; links/families.py changed: {'yes' if fam else 'no'}"
    )
    if nm and not fam:
        look.append("a number module changed but links/families.py did not")
    v = "LOOK" if look else "PASS"
    L += ["", f"{v}: " + ("; ".join(look) if look else "docs as the house rules ask")]
    return L, v, "; ".join(look)


# ---------------------------------------------------------------- section 7
ARTEFACTS = re.compile(
    r"(^|/)(__pycache__|\.venv|[^/]*\.egg-info|\.ruff_cache|\.pytest_cache|node_modules|\.DS_Store|\.mypy_cache|\.coverage)(/|$)"
)
# build leftovers of a touched directory's own files (a lock, a pickle, bytecode); a path an
# added line names is still read whatever its suffix
ARTEFACT_FILES = re.compile(r"\.(lock|pkl|pyc)$")
READ_SUFFIXES = (".py", ".sh", ".toml", ".txt", ".md", ".yml", ".yaml", ".cfg")
QUOTED_PATH = re.compile(r"""["']([^"'\s{}]+\.[A-Za-z0-9]{1,8})["']""")
SUMS_LINE = re.compile(r"^[0-9a-fA-F]{32,}\s+\*?(\S+)\s*$")
UNTRACKED_SHOWN = 30


def _wt_git(wt, *a):
    r = gitutil.run(wt, *a)
    return r.stdout


def _glob_escape(d):
    return "".join("\\" + c if c in "*?[\\" else c for c in d)


def untracked_files(wt, base, head, files):
    """Files of the head WORKTREE that git does not track and the slice reads: those
    directly in a directory the diff touches (not below it), and those a path string in an
    added line names. -> path -> (why, hard): a file in a touched directory that is older
    than the base commit and that no added line names is a leftover, a LOOK pointer."""
    wt = Path(wt)
    dirs = sorted({str(Path(f).parent) for f in files if str(Path(f).parent) != "."})
    found = {}
    base_date = int(_wt_git(wt, "log", "-1", "--format=%ct", base).strip() or 0)
    if dirs:
        for flag in ("--others", "--others --ignored"):
            out = _wt_git(
                wt,
                "ls-files",
                "-z",
                "--exclude-standard",
                *flag.split(),
                "--",
                *(f":(glob){_glob_escape(d)}/*" for d in dirs),
            )
            for e in out.split("\0"):
                if not e or ARTEFACTS.search(e) or ARTEFACT_FILES.search(e):
                    continue
                try:
                    old = (wt / e).stat().st_mtime < base_date
                except OSError:
                    continue
                found.setdefault(
                    e,
                    (
                        "under a touched directory, older than the base commit"
                        if old
                        else "under a touched directory",
                        not old,
                    ),
                )
    named = {}
    for f in files:
        if not f.endswith(READ_SUFFIXES) and "SUMS" not in Path(f).name:
            continue
        for _ln, text in added_lines(base, head, f):
            strings = QUOTED_PATH.findall(text)
            m = SUMS_LINE.match(text.strip())
            if m:
                strings.append(m.group(1))
            for sname in strings:
                if sname.startswith(("/", "http")) or ".." in sname:
                    continue
                here = Path(f).parent
                for anc in (here, *here.parents):
                    cand = (anc / sname).as_posix()
                    if (wt / cand).is_file():
                        named.setdefault(cand, f"named in {f}")
    if named:
        tracked = set(
            _wt_git(wt, "ls-files", "-z", "--cached", "--", *named).split("\0")
        )
        for cand, why in named.items():
            if cand not in tracked and not ARTEFACTS.search(cand):
                found[cand] = (why, True)
    tracked_now = (
        set(_wt_git(wt, "ls-files", "-z", "--cached", "--", *found).split("\0"))
        if found
        else set()
    )
    return {k: v for k, v in sorted(found.items()) if k not in tracked_now}


def sec7(base, head, files, out, wt):
    L = ["## 7. FILES GIT DOES NOT TRACK (the repo ignores *.json and .claude/)"]
    if wt is None:
        NOT_CHECKED.append("(d) untracked files: the head is a commit, not a worktree")
        L += [
            "NOT CHECKED: the head is a commit, not a worktree, so there is no disk to compare",
            "",
            "NOT CHECKED: files git does not track",
        ]
        return L, "NOT CHECKED", "the head is a commit"
    found = untracked_files(wt, base, head, files)
    miss = {k: why for k, (why, hard) in found.items() if hard}
    old = {k: why for k, (why, hard) in found.items() if not hard}
    if not found:
        L += [
            "none: every file directly in a touched directory or named by an added line is tracked",
            "",
            "PASS: nothing the slice reads is untracked",
        ]
        return L, "PASS", ""
    (out / "untracked.txt").write_text(
        "\n".join(f"{k}\t{why}" for k, (why, _hard) in found.items()) + "\n"
    )
    L += [
        f"{len(found)} file(s) present in the worktree, not tracked by git (untracked.txt):"
    ]
    shown = [(k, v) for k, v in {**miss, **old}.items()]
    L += [f"- {k} ({v})" for k, v in shown[:UNTRACKED_SHOWN]]
    if len(shown) > UNTRACKED_SHOWN:
        L.append(f"- ... and {len(shown) - UNTRACKED_SHOWN} more")
    if not miss:
        msg = f"{len(old)} untracked file(s) older than the base commit sit in a touched directory (leftovers?)"
        L += ["", f"LOOK: {msg}"]
        return L, "LOOK", msg
    HARD.append(
        f"(d) the slice reads files git does not track: {len(miss)} ("
        + ", ".join(list(miss)[:3])
        + (" ..." if len(miss) > 3 else "")
        + "); `git add -f` them and check `git ls-files`"
    )
    L += [
        "",
        f"HARD: {len(miss)} untracked or ignored file(s) a clean checkout would lack"
        + (f"; {len(old)} older leftover(s) listed too" if old else ""),
    ]
    return L, "HARD", f"{len(miss)} untracked files"


# ---------------------------------------------------------------- section 15
def sec15(base, head, root):
    """XMage's reading of the cards beside ours, before and after. SOFT: XMage is wrong as
    often as we are, so a difference is the reviewer's to read and sends nothing back."""
    L = [
        "## 15. XMAGE'S READING (`xmage-kit compare`; soft, it sends nothing back)",
        "",
    ]
    try:
        found, lines = xmage.report(root, REPO, [base, head])
    except Exception as e:  # soft: whatever goes wrong here is said and no more
        NOT_CHECKED.append(f"XMage's reading: {e}")
        return [*L, f"NOT LOOKED AT: {e}"], "NOT CHECKED", str(e)
    L += lines
    if not found:
        return [*L, "", "PASS: nothing newly read otherwise than XMage"], "PASS", ""
    said = (
        f"{found} abilities newly read otherwise than XMage: the printed card decides"
    )
    return [*L, "", f"LOOK: {said}"], "LOOK", said


# ---------------------------------------------------------------- the head's own checks
def head_section(n, title, letter, ask):
    """What a check of ``headchecks`` found, as section ``n``; ``letter`` names its finding."""
    found = ask()
    L = [f"## {n}. {title}, on the head  [hard finding {letter}]", *found.lines, ""]
    if found.broken:
        BROKEN.append(found.broken)
        NOT_CHECKED.append(f"({letter}) {found.broken}")
        L.append(f"NOT CHECKED: {found.broken}")
    if found.hard:
        HARD.append(f"({letter}) {found.hard}")
        return [*L, f"HARD: {found.hard}"], "HARD", found.hard
    if found.broken:
        return L, "NOT CHECKED", found.broken
    if found.before:
        said = f"red on the base as well: {found.before}"
        return [*L, f"LOOK: {said} (not this slice's)"], "LOOK", said
    if found.unasked:
        NOT_CHECKED.append(f"({letter}) {found.unasked}")
        return [*L, f"NOT CHECKED: {found.unasked}"], "NOT CHECKED", found.unasked
    return [*L, "PASS"], "PASS", ""


# ---------------------------------------------------------------- main
def written_down(head, base, code, *, clean, say):
    """Tell the guards' state how the run ended; a state that cannot be written is a line."""
    try:
        with guards_state.State() as state:
            state.record_check("pre-review", head, base, code, clean=clean)
    except (OSError, sqlite3.Error) as e:
        say(f"WARNING: the guards' state was not written ({e}): a hand-back is refused")


def run(
    repo,
    root,
    head,
    base,
    decl,
    *,
    family=None,
    board=None,
    pool=None,
    sample=0,
    seed=1,
    out=None,
    min_free_gb=8.0,
    say=FLUSHED,
):
    """Write the pre-review and return its exit code: 0; 3 on a hard finding; 2 when a
    check itself failed to run (and no hard finding)."""
    global REPO, T0, OUTD
    REPO, T0 = Path(repo), time.time()
    HARD.clear()
    NOT_CHECKED.clear()
    BROKEN.clear()
    root.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(root).free / 2**30
    if free < min_free_gb:
        raise KitError(f"only {free:.1f} GB free: stop")
    dirty = ""
    wt = Path(head).resolve() if Path(head).is_dir() else None
    clean = wt is not None and not gitutil.dirty(wt)
    if Path(head).is_dir():
        h = gitutil.out(Path(head), "rev-parse", "HEAD").strip()
        if gitutil.dirty(head, "mtg-utils/src", "tests"):
            dirty = "worktree has uncommitted edits in mtg-utils/src or tests: only its HEAD commit is reviewed"
    else:
        h = git("rev-parse", head).strip()
    head, base = h, git("rev-parse", base).strip()
    OUTD = Path(out).expanduser() if out else root / "pre-review" / head[:9]
    OUTD.mkdir(parents=True, exist_ok=True)
    numstat = {}
    for line in git("diff", "--numstat", base, head).splitlines():
        a, d, f = line.split("\t", 2)
        numstat[f] = (int(a) if a != "-" else 0, int(d) if d != "-" else 0)
    files = list(numstat)
    args = {
        "root": root,
        "family": family,
        "board": board,
        "pool": pool,
        "sample": sample,
        "seed": seed,
        "decl": decl,
        "say": say,
    }
    secs = {}
    with (
        isolation.checkout(REPO, head, root) as tree,
        headchecks.Base(REPO, base, root) as before,
        cf.ThreadPoolExecutor(WORKERS) as jobs,
    ):
        args["jobs"] = jobs
        # the head's own checks begin here and run beside section 2's tests; they are
        # asked for before section 3, whose census starts ``WORKERS`` processes of its own
        venv = REPO / "mtg-utils" / ".venv"
        types = jobs.submit(headchecks.types, tree, venv, before)
        twice = jobs.submit(headchecks.twice, tree)
        lint = jobs.submit(headchecks.lint, tree)
        listed = None
        # a slice that only takes a card out of the list is asked too
        there_now = (tree / headchecks.RULES_LIST).is_file()
        # asked of the base itself: a list moved away is not among the changed names
        if not there_now and isolation.existing_paths(
            REPO, base, [headchecks.RULES_LIST]
        ):
            listed = headchecks.list_gone
        elif any(f.startswith(CARD_IR) or f == headchecks.RULES_LIST for f in files):
            listed = (
                headchecks.unlisted(jobs, REPO, tree, root)
                if there_now
                else headchecks.no_list
            )
        there = tree / "tests/mtg-utils"
        code = any(SOURCE.match(f) for f in files)
        walk = headchecks.walkers(there) if code else []
        # the pages' own tests are (g)'s: run here too, one fault was told twice
        walk = [i for i in walk if i.partition("::")[0] not in headchecks.PAGES]
        log = OUTD / "whole-source-tests.txt"
        wide = headchecks.tests(jobs, REPO, tree, walk, log, before)
        # section 2 asks the changed tests of the base's code; this, of the head's
        changed = [
            f.rpartition("/")[2]
            for f in files
            if CHANGED_TEST.match(f) and (tree / f).is_file()
        ]
        changed = [f for f in changed if f not in headchecks.PAGES]
        own = None
        if changed:
            log = OUTD / "changed-tests.txt"
            own = headchecks.tests(jobs, REPO, tree, changed, log, before, walk)
        ids, log = headchecks.page_tests(there), OUTD / "page-tests.txt"
        pages = headchecks.tests(jobs, REPO, tree, ids, log, before)
        for n, fn in (
            (1, lambda: sec1(base, head, files, numstat)),
            (2, lambda: sec2(base, head, files, OUTD, args)),
            (8, lambda: head_section(8, "TYPES (`ty check src/`)", "e", types.result)),
            (9, lambda: head_section(9, "TESTS THAT READ THE WHOLE SOURCE", "f", wide)),
            (10, lambda: head_section(10, "THE GUIDES AND THE MAP", "g", pages)),
            (11, lambda: head_section(11, "NAMES BOUND TWICE", "h", twice.result)),
            (
                12,
                lambda: head_section(
                    12, "LINT (`ruff`, src/ and tests/)", "i", lint.result
                ),
            ),
            *(
                [(13, lambda: head_section(13, "THE PARSER'S LIST", "j", listed))]
                if listed
                else []
            ),
            *(
                [(14, lambda: head_section(14, "THE CHANGED TEST FILES", "k", own))]
                if own
                else []
            ),
            *(
                [(15, lambda: sec15(base, head, root))]
                if any(f.startswith(CARD_IR) or f == PHASE_PIN for f in files)
                else []
            ),
            (3, lambda: sec3(base, head, files, OUTD, args)),
            (4, lambda: sec4(base, head, files, OUTD)),
            (5, lambda: sec5(base, head, files, OUTD)),
            (6, lambda: sec6(base, head, files, numstat)),
            (7, lambda: sec7(base, head, files, OUTD, wt)),
        ):
            try:
                secs[n] = fn()
            except Exception as e:  # a failed section must not hide the rest
                why = f"{type(e).__name__}: {str(e)[:200]}"
                BROKEN.append(why)
                NOT_CHECKED.append(f"section {n} crashed: {why}")
                L = [f"## (section {n} crashed)", why, ""]
                secs[n] = [*L, "FAIL: section crashed"], "FAIL", f"crashed: {e}"
    secs = dict(sorted(secs.items()))
    HARD.sort()
    hdr = [
        "# pre-review (mechanical; the reviewer reads this FIRST and does not redo what it shows)",
        f"head {head[:12]}  tree {git('rev-parse', head + '^{tree}').strip()[:12]}  src {git('rev-parse', head + ':mtg-utils/src').strip()[:12]}",
        f"base {base[:12]}  tree {git('rev-parse', base + '^{tree}').strip()[:12]}  src {git('rev-parse', base + ':mtg-utils/src').strip()[:12]}",
        f"slice {decl.name}  family {family or '-'}  board {board or '-'}  wall {time.time() - T0:.0f}s  free {free:.0f} GB"
        + (f"  WARNING {dirty}" if dirty else ""),
    ]
    flags = [f"s{n} {s[1]}: {s[2]}" for n, s in secs.items() if s[1] != "PASS"]
    hdr.append("LOOK / HARD / FAIL: " + ("; ".join(flags) if flags else "none"))
    if NOT_CHECKED:
        hdr.append("NOT CHECKED: " + "; ".join(NOT_CHECKED))
    if HARD:
        hdr.insert(0, "SEND BACK: " + "; ".join(HARD))
    body = [x for s in secs.values() for x in (*s[0], "")]
    txt = "\n".join(hdr + [""] + body).rstrip() + "\n"
    (OUTD / "pre-review.md").write_text(txt)
    wrote = f"wrote {OUTD / 'pre-review.md'} ({txt.count(chr(10))} lines, {time.time() - T0:.0f}s)"
    say("\n".join(hdr) + "\n" + wrote if HARD else wrote + "\n" + "\n".join(hdr[1:]))
    code = SEND_BACK_CODE if HARD else BROKEN_CODE if BROKEN else 0
    written_down(head, base, code, clean=clean, say=say)
    return code
