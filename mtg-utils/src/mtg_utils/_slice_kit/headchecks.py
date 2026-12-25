"""What ``slice-kit pre-review`` runs on the HEAD's own code, in a checkout of that commit.

The base plays no part here: these are the checks that GitHub or the joining of two slices
would fail, asked for before the hand-back. Each returns a ``Found``; ``prereview`` writes
it as a section. A check that could not run says so in ``broken``: that is never a pass.
"""

from __future__ import annotations

import ast
import csv
import dataclasses
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Callable, Collection, Iterator, Sequence
from concurrent.futures import Executor
from pathlib import Path
from typing import Self

from mtg_utils._slice_kit import isolation
from mtg_utils._slice_kit.roots import KitError

SHOWN = 12
#: The type checker as CI calls it, from uv's own cache. A test may put another here.
TY = ["uvx", "--offline", "ty"]
#: The linter of the kit's own environment, the version CI pins. A test may put another here.
RUFF = [sys.executable, "-m", "ruff"]
MEND_LINT = (
    "mend, from mtg-utils: `uv run ruff check --fix src/ ../tests/` and "
    "`uv run ruff format src/ ../tests/`"
)
#: What holds the pages to what is there: the developers' guides, the map, the skills' own
#: pages. Any change can break a page (a module moved, a file grown shorter), and they take
#: a few seconds, so nothing here guesses which slice needs them: they run on every one.
PAGES = ("test_guides_are_true.py", "test_dev_map.py", "test_skills_are_true.py")
#: The list of what our own parser reads, and the folder its rules live in.
RULES_LIST = "docs/plans/phase-upstream-issues/our-parser-rules.tsv"
RULES_PLACE = "_card_ir/oracle/"


@dataclasses.dataclass(frozen=True)
class Found:
    """How a check ended: ``lines`` for the report, ``hard`` what sends the slice back,
    ``broken`` why it could not be asked."""

    lines: tuple[str, ...]
    hard: str = ""
    broken: str = ""
    #: why nothing was asked: said under NOT CHECKED, and the exit code is as without it
    unasked: str = ""
    #: what is red on the base as well: a finding, and not this slice's
    before: str = ""
    #: the type checker's error lines, whole
    errors: tuple[str, ...] = ()


def _some(items: list[str], n: int = 3) -> str:
    return "; ".join(items[:n]) + (" ..." if len(items) > n else "")


class Base:
    """A checkout of the base, made when the first red of the head asks for it."""

    def __init__(self, repo: Path, rev: str, root: Path) -> None:
        self._made = isolation.checkout(repo, rev, root)
        self._tree: Path | None = None
        self._lock = threading.Lock()

    def tree(self) -> Path:
        with self._lock:
            if self._tree is None:
                self._tree = self._made.__enter__()
            return self._tree

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        if self._tree is not None:
            self._made.__exit__(None, None, None)


def _on_base(names: list[str]) -> list[str]:
    return [f"red on the base as well: {n}" for n in names]


def _error(line: str) -> str:
    """A type error without its place in the file, which any edit above it moves."""
    return re.sub(r":\d+:\d+: ", ": ", line)


def types(tree: Path, venv: Path, before: Base | None = None) -> Found:
    """``ty check src/`` as CI runs it. The checkout has no environment of its own, so the
    packages it imports are read from ``venv``. An error ``before`` has too is named as
    the base's."""
    env = {
        k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "VIRTUAL_ENV")
    }
    where = ["--python", str(venv)] if venv.is_dir() else []
    r = subprocess.run(
        [*TY, "check", "src/", "--output-format", "concise", *where],
        cwd=tree / "mtg-utils",
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    said = r.stdout.splitlines()
    if r.returncode == 0:
        return Found((said[-1] if said else "no type error",))
    errors = [ln for ln in said if re.search(r": error\[", ln)]
    if r.returncode != 1 or not errors:
        why = " ".join((r.stderr or r.stdout).split())[-200:]
        return Found((), broken=f"`{' '.join(TY)}` exit {r.returncode}: {why}")
    theirs: list[str] = []
    if before is not None:
        base = types(before.tree(), venv)
        held = Counter(map(_error, base.errors))
        ours = []
        for e in errors:
            if held[_error(e)]:
                held[_error(e)] -= 1
                theirs.append(e)
            else:
                ours.append(e)
    else:
        ours = errors
    more = [f"... {len(ours) - SHOWN} more"] if len(ours) > SHOWN else []
    named = [e[:110] for e in theirs]
    return Found(
        (
            *(f"- {e[:200]}" for e in ours[:SHOWN]),
            *more,
            *_on_base(named[:SHOWN]),
        ),
        hard=f"{len(ours)} type error(s): {_some([e[:110] for e in ours])}"
        if ours
        else "",
        before=_some(named),
        errors=tuple(errors),
    )


def lint(tree: Path) -> Found:
    """``ruff check`` and ``ruff format --check`` over ``src/`` and ``../tests/``, as CI
    runs them."""
    there = [d for d in ("src/", "../tests/") if (tree / "mtg-utils" / d).is_dir()]
    if not there:
        return Found(("no src/ or ../tests/ folder under mtg-utils: nothing to lint",))
    found, broken = [], []
    for args in (["check"], ["format", "--check"]):
        r = subprocess.run(
            [*RUFF, *args, "--output-format", "concise", "--no-cache", *there],
            cwd=tree / "mtg-utils",
            capture_output=True,
            text=True,
            check=False,
        )
        if not r.returncode:
            continue
        said = [ln for ln in r.stdout.splitlines() if re.search(r":\d+:\d+: ", ln)]
        if r.returncode != 1 or not said:
            why = " ".join((r.stderr or r.stdout).split())[-200:]
            broken.append(f"`ruff {args[0]}` exit {r.returncode}: {why}")
        # ruff names a file outside its folder by its whole path, in a checkout
        # that is gone when the report is read
        for root in {f"{tree}/", f"{tree.resolve()}/"}:
            said = [ln.replace(root, "") for ln in said]
        found += said
    if not found:
        ok = () if broken else ("ruff check and ruff format --check: clean",)
        return Found(ok, broken=_some(broken))
    more = [f"... {len(found) - SHOWN} more"] if len(found) > SHOWN else []
    return Found(
        (*(f"- {e[:200]}" for e in found[:SHOWN]), *more, MEND_LINT),
        hard=f"{len(found)} lint finding(s): {_some([e[:110] for e in found])}"
        f" ({MEND_LINT})",
        broken=_some(broken),
    )


# ---------------------------------------------------------------- the parser's list
def no_list() -> Found:
    """A head without the list: no card can be held to it, and the report says so."""
    why = f"{RULES_LIST} is not in this head: no card was asked about"
    return Found((), unasked=why)


def list_gone() -> Found:
    """A head that takes away the list its base has: no card is held to it any more, and
    GitHub's test of the list would be red."""
    why = f"{RULES_LIST} is in the base and not in this head"
    return Found((why,), hard=why)


def unlisted(jobs: Executor, repo: Path, tree: Path, root: Path) -> Callable[[], Found]:
    """Begin our parser over every card of the card data at hand; what comes back waits for
    it and names each card it changes that no rule's row of ``RULES_LIST`` names."""
    try:
        # made here, in one thread: the census asks for the same cache later
        isolation.private_cache(root, tree)
    except KitError as exc:
        why = str(exc)
        return lambda: Found((), broken=why)
    job = jobs.submit(
        isolation.run_probe,
        root,
        repo,
        tree,
        "parser_changes_probe.py",
        [],
        capture=True,
    )

    def ended() -> Found:
        r = job.result()
        if r.returncode:
            why = " ".join(r.stderr.split())[-200:]
            return Found((), broken=f"parser_changes_probe exit {r.returncode}: {why}")
        said = json.loads(r.stdout.splitlines()[-1])
        if not said["looked"]:
            return Found((), broken="parser_changes_probe looked at no card")
        with (tree / RULES_LIST).open(encoding="utf-8", newline="") as fh:
            named = {
                card
                for row in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)
                if row["ours"].startswith(RULES_PLACE)
                for card in row["cards"].split("; ")
            }
        missing = sorted(set(said["changed"]) - named)
        asked = (
            f"{said['looked']} card record(s) asked; our parser changes "
            f"{len(said['changed'])}; {len(missing)} stand in no row of {RULES_LIST}"
        )
        lines = [asked, *(f"- {name}" for name in missing)]
        hard = (
            f"{len(missing)} card(s) our parser changes are in no row of {RULES_LIST}: "
        )
        return Found(tuple(lines), hard + _some(missing) if missing else "")

    return ended


# ---------------------------------------------------------------- tests of the head
#: A look through source files, whatever folder stands in front (``ast.unparse`` writes
#: every string in single quotes, and no comment).
WALK = re.compile(
    r"\.r?glob\('[^']*\*\.py'"
    # the same walk through the package: its modules, or the guards' own look at the tree
    r"|pkgutil\.(iter_modules|walk_packages)\(|\.check_tree\("
)
#: A file with none of these words holds no such walk.
WALK_WORDS = ("*.py", "pkgutil", "check_tree")
COUNT = re.compile(r"\b(\d+) (passed|failed|errors?|skipped|xfailed|xpassed)\b")


def _functions(
    body: Sequence[ast.stmt], front: str = ""
) -> Iterator[tuple[str, ast.AST]]:
    for n in body:
        if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef):
            yield front + n.name, n
        elif isinstance(n, ast.ClassDef):
            yield from _functions(n.body, f"{front}{n.name}::")


def walkers(folder: Path) -> list[str]:
    """The tests, ``<file>::<test>``, that read the WHOLE source: their body, or a helper of
    their file that they call, looks through ``*.py``, on disk or through the package. Such a test changes its answer with a
    file it never names (who imports a module, which names stand where), so no slice's own
    tests show it. Found by what they do, never by a list of names; a file that cannot be
    read is asked for whole, and fails."""
    out = []
    for f in sorted(folder.glob("test_*.py")):
        text = f.read_text()
        try:
            tree = ast.parse(text)
        except SyntaxError:
            out.append(f.name)
            continue
        if not any(w in text for w in WALK_WORDS):
            continue
        held = dict(_functions(tree.body))
        walks = {k for k, n in held.items() if WALK.search(ast.unparse(n))}
        called = {
            k: {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
            for k, n in held.items()
        }
        while more := {k for k in held if k not in walks and called[k] & walks}:
            walks |= more
        out += [
            f"{f.name}::{k}"
            for k in held
            if k in walks and k.rpartition("::")[2].startswith("test")
        ]
    return out


def page_tests(folder: Path) -> list[str]:
    return [f for f in PAGES if (folder / f).is_file()]


#: A red test: its message's first line, and what it says (``_words``).
Red = dict[str, tuple[str, tuple[str, ...]]]


def _words(text: str, folders: Sequence[Path]) -> tuple[str, ...]:
    """What a red test says: its ``E`` lines, and the lines of the test's own file that
    raised them (a test that asks more may list the same). Taken out is what differs from
    one run to the next with no fault more or less: the checkout's and the run's folder,
    line numbers, an object's address."""
    lines, inside = [], False
    for ln in text.splitlines():
        if frame := re.match(r"(\S+\.py):\d+: in ", ln):
            inside = Path(frame[1]).name.startswith("test_")
        elif ln.startswith("E ") or (inside and ln.startswith("    ")):
            lines.append(ln)
    lines = lines or [text]
    names = {str(p) for f in folders for p in (f, f.resolve())}
    return tuple(_alike(ln, names) for ln in lines)


def _alike(line: str, names: set[str]) -> str:
    for name in sorted(names, key=len, reverse=True):
        line = line.replace(name, "")
    line = re.sub(r"(\.[A-Za-z]\w*)(?::\d+)+", r"\1", line)
    line = re.sub(r"\bline \d+", "line", line)
    return re.sub(r"\bpytest-\d+|\b0x[0-9a-f]+", "N", line).rstrip()


def _red(junit: Path, file: str, folders: Sequence[Path]) -> Red:
    """The red tests of ``file`` in pytest's own report, each under its whole name, a
    parameter's words and all."""
    found: Red = {}
    if not junit.is_file():
        return found
    stem = file.removesuffix(".py")
    for case in ET.parse(junit).getroot().iter("testcase"):
        for bad in (*case.findall("failure"), *case.findall("error")):
            parts = case.get("classname", "").split(".")
            name = file
            if stem in parts:  # else the file as a whole could not be read
                classes = parts[parts.index(stem) + 1 :]
                name = "::".join([file, *classes, case.get("name", "")])
            message = (bad.get("message") or "").strip().partition("\n")[0]
            words = _words(bad.text or bad.get("message") or "", folders)
            first, before = found.get(name, (message, ()))
            found[name] = first, before + words
    return found


def _run_file(repo: Path, tree: Path, ids: list[str]) -> tuple[int, str, Red]:
    """One pytest over ``ids`` of one test file, on the code of ``tree``."""
    with tempfile.TemporaryDirectory(dir=tree.parent) as home:
        junit = Path(home) / "junit.xml"
        r = subprocess.run(
            [
                *isolation.pytest_cmd(repo),
                *(f"../tests/mtg-utils/{i}" for i in ids),
                # -vv: pytest shortens the lists a red test says otherwise
                *("-vv", "-p", "no:cacheprovider", "--tb=short"),
                *(f"--junitxml={junit}", "-o", "junit_family=xunit1"),
            ],
            cwd=tree / "mtg-utils",
            env=isolation.test_env(Path(home), tree)
            | {"COLUMNS": "300", "PYTHONHASHSEED": "0"},
            capture_output=True,
            text=True,
            check=False,
        )
        red = _red(junit, ids[0].partition("::")[0], [tree, Path(home)])
    return r.returncode, r.stdout + r.stderr, red


def _held(file: Path, name: str) -> bool:
    """Whether the test ``name`` (``<file>[::<test>]``) is in ``file``: pytest asked for
    one that is not there runs none of those asked for with it."""
    if not file.is_file():
        return False
    test = name.partition("::")[2]
    try:
        return not test or test in dict(_functions(ast.parse(file.read_text()).body))
    except SyntaxError:
        return True


def _red_on_base(repo: Path, before: Base, names: list[str], out: Path) -> Red:
    """What the base's own tests on its own code are red on, of the tests that are red on
    the head under ``names``."""
    tree = before.tree()
    by_file: dict[str, list[str]] = {}
    for name in names:
        test = name.partition("[")[0]
        file = test.partition("::")[0]
        if _held(tree / "tests/mtg-utils" / file, test):
            by_file.setdefault(file, []).append(test)
    red: Red = {}
    for f, ids in by_file.items():
        code, said, found = _run_file(repo, tree, list(dict.fromkeys(ids)))
        with out.open("a") as fh:
            fh.write(f"### on the base: {f}, exit {code}\n{said[-6000:]}\n")
        red.update(found)
    return red


OTHERWISE = "red on the base too, but it says something else there"


def tests(
    jobs: Executor,
    repo: Path,
    tree: Path,
    ids: Sequence[str],
    out: Path,
    before: Base | None,
    elsewhere: Collection[str] = (),  # noqa: PT028
) -> Callable[[], Found]:
    """Begin ``ids`` (``<file>`` or ``<file>::<test>``), a pytest for each file; what comes
    back waits for them. ``out`` takes what they said. A red test of ``elsewhere`` is
    another check's to tell."""
    out.write_text("")
    by_file: dict[str, list[str]] = {}
    for i in ids:
        by_file.setdefault(i.partition("::")[0], []).append(i)
    size = {f: (tree / "tests/mtg-utils" / f).stat().st_size for f in by_file}
    first = sorted(by_file, key=lambda f: -size[f])
    begun = {f: jobs.submit(_run_file, repo, tree, by_file[f]) for f in first}

    def ended() -> Found:
        ran, broke = 0, []
        bad: Red = {}
        for f, job in begun.items():
            code, said, red = job.result()
            with out.open("a") as fh:
                fh.write(f"### {f}, exit {code}\n{said[-6000:]}\n")
            last = (said.strip().splitlines() or [""])[-1]
            count = sum(int(n) for n, _ in COUNT.findall(last))
            bad |= {
                n: r for n, r in red.items() if n.partition("[")[0] not in elsewhere
            }
            ran += count
            if not red and (code or not count):
                broke.append(f"{f}: exit {code}, {last[:120]}")
        lines = [f"{ran} test(s) ran in {len(by_file)} file(s) ({out.name})"]
        theirs: list[str] = []
        held: Red = {}
        if bad and before is not None:
            held = _red_on_base(repo, before, list(bad), out)
            theirs = [n for n in bad if n in held and held[n][1] == bad[n][1]]
        ours = [n for n in bad if n not in theirs]
        other = {n: f" ({OTHERWISE})" for n in ours if n in held}
        lines += [f"- {n} - {bad[n][0][:150]}{other.get(n, '')}" for n in ours[:SHOWN]]
        if len(ours) > SHOWN:
            lines.append(f"... {len(ours) - SHOWN} more")
        lines += _on_base(theirs[:SHOWN])
        names = [n + other.get(n, "") for n in ours]
        hard = f"{len(ours)} test(s) fail on the head: {_some(names)}"
        return Found(
            tuple(lines), hard if ours else "", _some(broke), before=_some(theirs)
        )

    return ended


# ---------------------------------------------------------------- one name, bound twice
_BY_DESIGN = re.compile(
    r"(\.(setter|getter|deleter|register)|\boverload)$|\.register\("
)


def _bindings(body: Sequence[ast.stmt]) -> Iterator[tuple[str, int, str | None]]:
    """Each name a body binds at its own level, its line, and the text of a constant's
    value. Not told: an overload, a property's setter, a registration, a constant that is
    made from itself, what stands inside an ``if`` or a ``try``."""
    for n in body:
        if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            if not any(_BY_DESIGN.search(ast.unparse(d)) for d in n.decorator_list):
                yield n.name, n.lineno, None
        elif isinstance(n, ast.Assign | ast.AnnAssign) and n.value is not None:
            read = {x.id for x in ast.walk(n.value) if isinstance(x, ast.Name)}
            for t in n.targets if isinstance(n, ast.Assign) else [n.target]:
                if isinstance(t, ast.Name) and t.id.isupper() and t.id not in read:
                    yield t.id, n.lineno, ast.unparse(n.value)


def bound_twice(text: str) -> list[str]:
    """The functions, classes and constants a module or a class of it binds a second time:
    the second replaces the first in silence. (Bound to the very same value: no harm.)"""
    tree = ast.parse(text)
    classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    out = []
    for body, front in [(tree.body, ""), *((c.body, f"{c.name}.") for c in classes)]:
        seen: dict[str, tuple[int, str | None]] = {}
        for name, line, value in _bindings(body):
            if name in seen and (value is None or value != seen[name][1]):
                out.append(f"{front}{name} (lines {seen[name][0]} and {line})")
            seen[name] = line, value
    return out


def twice(tree: Path) -> Found:
    """Two joined slices that each bring a helper of one name meet no conflict, and ruff is
    silent where the first is used in between: the first one's callers get the second."""
    files = [*tree.glob("mtg-utils/src/**/*.py"), *tree.glob("tests/**/*.py")]
    bad = []
    for f in sorted(files):
        name = f.name
        try:
            bad += [f"{name}: {said}" for said in bound_twice(f.read_text())]
        except SyntaxError as fault:
            bad.append(f"{name}: line {fault.lineno} cannot be read as Python")
    lines = [f"{len(files)} files read", *(f"- {b}" for b in bad[:SHOWN])]
    hard = f"{len(bad)} name(s) bound twice in one module: {_some(bad)}"
    return Found(tuple(lines), hard if bad else "", "" if files else "no file to read")
