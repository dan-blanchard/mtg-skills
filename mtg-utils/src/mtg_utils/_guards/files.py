"""``dev-guards check``: the files that stand in a tree, held to four rules.

(a) NOTE: a parser file (under ``_card_ir/``) or a table (under ``data/``) that did
    not stand on main on 2026-12-23 (``before-2026-12-23.txt``, beside this file) is
    named by a method note that counts: one a method checker allowed, or a ``measured``
    one whose sha256 is the file's (``docs/dev/methods/README.md``).
(b) WORDS: our own parser (``_card_ir/oracle/``) reads a card's words by the pieces of
    the grammar: no regular expression, no search in a string, no whole sentence as a
    literal, no card's name.
(c) STRUCTURE: no data file holds a typed node of phase's: a card's structure is written
    by a rule over its printed words, never kept in a table.
(d) ROWS: the three tables of cards said otherwise that main still holds (``ROWS``) may
    only shrink: no more rows than on 2026-12-23, nor than stand in the checkout this
    file is run from (main's, for the hooks, git and the merge). One that is gone there
    does not come back.

It asks what stands in the tree and nothing else: no base, no history. Git's commit hook
runs this file by its path with the main checkout's copy, so a branch cannot change the
rules it is held to; the test suite runs it on the repo itself, which holds every
contributor on GitHub. Exit 0: nothing found; 3: a line a finding, each with its mend.
Standard library only.
"""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

if not __package__:  # run by its path, isolated: nothing of ours is on the path yet
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mtg_utils._guards import methods

FOUND = 3
PACKAGE = "mtg-utils/src/mtg_utils/"
PARSER = f"{PACKAGE}_card_ir/"
TABLES = f"{PACKAGE}data/"
ORACLE = f"{PARSER}oracle/"
#: Folders no note is asked for, and why.
EXCUSED = {
    f"{PARSER}mirror/generated/": "written by the mirror's codegen from phase's schema",
    f"{TABLES}card_art/": "drawings, one a card type: nothing about what a card does",
}
FROZEN = Path(__file__).resolve().parent / "before-2026-12-23.txt"
#: The tables that say a card otherwise by hand (the owner had such tables taken out
#: three times), and how many rows each held on 2026-12-23. The numbers only go down.
ROWS = {
    f"{TABLES}misread_abilities.json": 37,
    f"{TABLES}reworded_clauses.json": 93,
    f"{TABLES}parked_ledger.json": 33,
}
#: The checkout this file stands in, and how its commands are run from anywhere.
HERE = Path(__file__).resolve().parents[4]
KIT = f"cd {HERE / 'mtg-utils'} && uv run --offline"


@dataclass(frozen=True)
class Finding:
    """One thing that may not stand, and what mends it."""

    rule: str
    path: str
    line: int
    why: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: [{self.rule}] {self.why}"


def ours(tree: Path) -> bool:
    """Whether ``tree`` is a checkout of this repo."""
    return (tree / PARSER).is_dir()


def frozen() -> frozenset[str]:
    """The files that stood in both folders on 2026-12-23."""
    return frozenset(FROZEN.read_text(encoding="utf-8").splitlines())


def check_tree(tree: Path) -> list[Finding]:
    """Everything in ``tree`` that breaks a rule, by path."""
    if not ours(tree):
        return []
    standing = _standing(tree)
    before = frozen()
    found = [
        *_unnoted(tree, standing, before),
        *(f for path in standing for f in _words(tree, path)),
        *_structures(tree, standing, before),
        *_more_rows(tree, standing),
    ]
    return sorted(found, key=lambda f: (f.path, f.line, f.why))


def _standing(tree: Path) -> list[str]:
    """The files of the folders the rules speak of: what git tracks (at a commit, what
    is being committed), or what is on disk where ``tree`` is a copy without git."""
    folders = (PARSER, TABLES, methods.FOLDER)
    if (tree / ".git").exists():
        listed = subprocess.run(
            ["git", "-C", str(tree), "ls-files", "-z", "--", *folders],
            capture_output=True,
            check=False,
        )
        if listed.returncode == 0:
            return sorted({p for p in listed.stdout.decode().split("\0") if p})
    return sorted(
        path.relative_to(tree).as_posix()
        for folder in folders
        for path in (tree / folder).rglob("*")
        if path.is_file() and path.suffix != ".pyc" and not path.name.startswith(".")
    )


# ── (a) a new file has a note ────────────────────────────────────────────────


def _unnoted(
    tree: Path, standing: Iterable[str], before: frozenset[str]
) -> Iterator[Finding]:
    named: dict[str, list[methods.Note]] = {}
    for path in standing:
        if not methods.is_note(path) or not (tree / path).is_file():
            continue
        try:
            note = methods.read(tree / path)
        except ValueError as fault:
            yield Finding("note", path, 1, str(fault))
            continue
        for file in note.files:
            named.setdefault(file, []).append(note)
    for path in standing:
        if path.startswith(methods.FOLDER) or path in before:
            continue
        if path.startswith(tuple(EXCUSED)):
            continue
        whys = [_uncounted(tree, path, note) for note in named.get(path, ())]
        if not whys:
            yield Finding("note", path, 1, NO_NOTE)
        elif None not in whys:
            yield Finding("note", path, 1, "; ".join(why for why in whys if why))


NO_NOTE = f"new, and no method note names it: write one ({methods.FOLDER}README.md)"


def _uncounted(tree: Path, path: str, note: methods.Note) -> str | None:
    """Why ``note`` does not let ``path`` stand; ``None`` where it does."""
    if note.kind != "measured":
        if note.verdict == "allowed":
            return None
        return (
            f'its note {note.path.name} says "{note.verdict}", not "allowed": a method '
            f"checker rules by `{KIT} dev-guards verdict {note.path}`"
        )
    if not path.startswith(TABLES):
        return f"{note.path.name} calls it measured: only a data file is measured"
    if not (tree / path).is_file():
        return None  # tracked and not on disk: gone with this commit or the next
    holds = methods.sha256_of(tree / path)
    if note.sha256[note.files.index(path)] == holds:
        return None
    return (
        f"it is not the file {note.path.name} measured (sha256 {holds}): a measured "
        "file is what its script wrote; run it, then write the sha256 in the note"
    )


# ── (b) our parser reads words by the grammar ────────────────────────────────

_READERS_OF_TEXT = frozenset({"re", "regex", "fnmatch", "difflib"})
_SEARCHES = frozenset(
    [
        "startswith",
        "endswith",
        "find",
        "rfind",
        "index",
        "rindex",
        "split",
        "rsplit",
        "splitlines",
        "partition",
        "rpartition",
        "count",
        "__contains__",
    ]
)
#: String methods that give a string back: words, where they were asked of words.
_STRING_BACK = frozenset(
    [
        "lower",
        "upper",
        "casefold",
        "strip",
        "lstrip",
        "rstrip",
        "removeprefix",
        "removesuffix",
        "join",
    ]
)
#: Where phase and the bulk keep a card's words.
_WORD_FIELDS = frozenset({"description", "oracle_text"})
#: The only long literals of the parser: closed lists of single words, and what a shape
#: is in phase's source. A new closed list is a tuple of its words, not one string.
_LONG = frozenset({"_NUMBERS", "_COUNTER_NAMES", "_LAND_TYPES"})
_WORDS_IN_A_LITERAL = 4

GRAMMAR = "read it by a production of the grammar (oracle_nom.py, _combinators.py)"
ONE_CARD = (
    "reads a record's name: a rule is for a sentence's pattern, never for one card"
)


def _words(tree: Path, path: str) -> Iterator[Finding]:
    if not (path.startswith(ORACLE) and path.endswith(".py")):
        return
    if not (tree / path).is_file():
        return
    try:
        source = ast.parse((tree / path).read_bytes())
    except SyntaxError as fault:
        yield Finding("words", path, fault.lineno or 1, f"no Python: {fault.msg}")
        return
    for line, why in sorted(set(_word_faults(source, Path(path).name))):
        yield Finding("words", path, line, why)


def _word_faults(source: ast.Module, name: str) -> Iterator[tuple[int, str]]:
    excused = _prose(source, name)
    for node in ast.walk(source):
        match node:
            case ast.Import(names=names, lineno=line):
                for module in _top({alias.name for alias in names}):
                    yield line, f"imports `{module}`: {GRAMMAR}"
            case ast.ImportFrom(module=str(module), level=0, lineno=line):
                for top in _top({module}):
                    yield line, f"imports `{top}`: {GRAMMAR}"
            case ast.Call(func=ast.Attribute(attr=attr), lineno=line) if (
                attr in _SEARCHES
            ):
                yield line, f"`.{attr}()` searches in a string: {GRAMMAR}"
            case (
                ast.Subscript(
                    slice=ast.Constant(value="name"), ctx=ast.Load(), lineno=line
                )
                | ast.Call(
                    func=ast.Attribute(attr="get"),
                    args=[ast.Constant(value="name"), *_],
                    lineno=line,
                )
            ):
                yield line, ONE_CARD
            case ast.Constant(value=str(said), lineno=line) if (
                id(node) not in excused and len(said.split()) > _WORDS_IN_A_LITERAL
            ):
                whole = (
                    f'"{" ".join(said.split()[:5])} ..." is a sentence matched whole'
                )
                yield line, f"{whole}: {GRAMMAR}; a closed list is a tuple of its words"
    yield from _asked_of_words(source, frozenset())


def _top(modules: set[str]) -> list[str]:
    """The packages among ``modules`` that read text by search."""
    return sorted({m.partition(".")[0] for m in modules} & _READERS_OF_TEXT)


def _prose(source: ast.Module, name: str) -> set[int]:
    """The literals that are no reading: docstrings, and the short pinned list."""
    prose = {id(n.value) for n in ast.walk(source) if isinstance(n, ast.Expr)}
    for node in ast.walk(source):
        match node:
            case ast.Assign(
                targets=[ast.Name(id=target)], value=ast.Constant() as held
            ):
                if target in _LONG:
                    prose.add(id(held))
            case ast.keyword(arg="phase", value=held) if name == "shapes.py":
                prose.add(id(held))
    return prose


type _Scope = ast.Module | ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda


def _asked_of_words(scope: _Scope, outer: frozenset[str]) -> Iterator[tuple[int, str]]:
    """Each ``in`` that asks a card's words. Words are told by the syntax tree: a name
    annotated ``str`` or given a string's part, a field phase keeps words in, and what a
    string method makes of them; ``in`` on a list, a set or a record is no search."""
    own = set(outer)
    if not isinstance(scope, ast.Module):
        args = scope.args
        for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs):
            own.discard(arg.arg)
            if _annotated_str(arg.annotation):
                own.add(arg.arg)
    inside, scopes = _own_nodes(scope)
    for _ in range(2):  # a name given words that were given words further down
        for node in inside:
            match node:
                case ast.AnnAssign(target=ast.Name(id=name), annotation=said):
                    if _annotated_str(said):
                        own.add(name)
                case (
                    ast.Assign(targets=[ast.Name(id=name)], value=value)
                    | ast.NamedExpr(target=ast.Name(id=name), value=value)
                ):
                    if _is_words(value, own):
                        own.add(name)
    for node in inside:
        if isinstance(node, ast.Compare):
            for op, held in zip(node.ops, node.comparators, strict=True):
                if isinstance(op, ast.In | ast.NotIn) and _is_words(held, own):
                    yield node.lineno, f"`in` searches in a card's words: {GRAMMAR}"
    for inner in scopes:
        yield from _asked_of_words(inner, frozenset(own))


def _own_nodes(scope: _Scope) -> tuple[list[ast.AST], list[_Scope]]:
    """The nodes of ``scope`` itself, and the functions that stand in it."""
    nodes: list[ast.AST] = []
    scopes: list[_Scope] = []
    queue: list[ast.AST] = list(ast.iter_child_nodes(scope))
    while queue:
        node = queue.pop()
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda):
            scopes.append(node)
            continue
        nodes.append(node)
        queue += ast.iter_child_nodes(node)
    return nodes, scopes


def _annotated_str(said: ast.expr | None) -> bool:
    return said is not None and ast.unparse(said).strip("'\"") in ("str", "str | None")


def _is_words(node: ast.expr, names: set[str]) -> bool:
    match node:
        case ast.Name(id=name):
            return name in names
        case ast.Attribute(attr=attr):
            return attr in _WORD_FIELDS
        case ast.Subscript(slice=ast.Constant(value=str(key))):
            return key in _WORD_FIELDS
        case ast.Subscript(value=held):
            return _is_words(held, names)
        case ast.Call(func=ast.Name(id="str")):
            return True
        case ast.Call(
            func=ast.Attribute(attr="get"), args=[ast.Constant(value=key), *_]
        ):
            return key in _WORD_FIELDS
        case ast.Call(func=ast.Attribute(attr=attr)):
            return attr in _STRING_BACK
        case ast.JoinedStr():
            return True
        case ast.BinOp(op=ast.Add(), left=left, right=right):
            return _is_words(left, names) or _is_words(right, names)
        case ast.BoolOp(values=values):
            return any(_is_words(value, names) for value in values)
        case ast.IfExp(body=body, orelse=orelse):
            return _is_words(body, names) or _is_words(orelse, names)
        case ast.NamedExpr(value=value):
            return _is_words(value, names)
    return False


# ── (c) no card's structure in a table ───────────────────────────────────────


def _structures(
    tree: Path, standing: Iterable[str], before: frozenset[str]
) -> Iterator[Finding]:
    """Data files that hold typed nodes. The two tables of re-worded cards stand on main
    until our own parser does: a frozen file is asked only where the parser is there."""
    parser = (tree / ORACLE).is_dir()
    readers = {".json": json.loads, ".toml": tomllib.loads}
    for path in standing:
        read = readers.get(Path(path).suffix)
        if read is None or not path.startswith(TABLES) or not (tree / path).is_file():
            continue
        if path in before and not parser:
            continue
        text = (tree / path).read_text(encoding="utf-8")
        try:
            typed = [node["type"] for node in _nodes(read(text)) if _is_typed(node)]
        except ValueError as fault:
            yield Finding("structure", path, 1, f"it cannot be read: {fault}")
            continue
        if typed:
            line = text[: text.find(f'"{typed[0]}"')].count("\n") + 1
            yield Finding(
                "structure",
                path,
                line,
                f"{len(typed)} typed node(s) of phase's, `{typed[0]}` first: a card's "
                "structure is written by a rule of our parser over its printed words, "
                "never kept in a table",
            )


def _nodes(value: object) -> Iterator[dict]:
    if isinstance(value, dict):
        yield value
    held = value.values() if isinstance(value, dict) else value
    if isinstance(value, dict | list):
        for inner in held:  # ty: ignore[not-iterable]
            yield from _nodes(inner)


def _is_typed(node: dict) -> bool:
    """Whether ``node`` is written as phase writes a node of a card: a ``type`` in its
    spelling (``DealDamage``) beside what the node holds."""
    tag = node.get("type")
    return isinstance(tag, str) and tag[:1].isupper() and len(node) > 1


# ── (d) the tables of cards said otherwise only shrink ───────────────────────


def rows_of(path: Path) -> int | None:
    """The rows of one of the tables; ``None`` where they cannot be counted."""
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))["rows"]
    except (ValueError, KeyError, TypeError):
        return None
    return len(rows) if isinstance(rows, list | dict) else None


def rows_allowed(path: str) -> int:
    """How many rows a table may hold: the pinned number, and what main holds now."""
    main = HERE / path
    held = rows_of(main) if main.is_file() else 0
    return min(ROWS[path], ROWS[path] if held is None else held)


def _more_rows(tree: Path, standing: Iterable[str]) -> Iterator[Finding]:
    for path in standing:
        if path not in ROWS or not (tree / path).is_file():
            continue
        held, most = rows_of(tree / path), rows_allowed(path)
        if held is None:
            yield Finding("rows", path, 1, "its `rows` cannot be counted")
        elif held > most:
            why = (
                f"{held} rows, and it may hold {most}: no card is said otherwise in a "
                "table any more. Write a rule of our parser over the card's printed "
                "words (the guide `parser-rules`); these tables only shrink. (A branch "
                "begun before main's own shrank: rebase it, and take main's table)"
            )
            yield Finding("rows", path, 1, why)


# ── the examples each rule is tried on ───────────────────────────────────────

_NOTE = """---
title: A fictional file
files:
  - {file}
kind: {kind}
verdict: {verdict}
script: tools/count_a_thing.py
sha256: {sha256}
---
{parts}
"""


def _example_note(file: str, kind: str, verdict: str, data: bytes = b"") -> str:
    parts = "\n".join(f"## {part}\nSaid.\n" for part in methods.PARTS)
    digest = methods.sha256(data)
    return _NOTE.format(
        file=file, kind=kind, verdict=verdict, sha256=digest, parts=parts
    )


def _examples() -> Iterator[tuple[str, dict[str, str], str | None]]:
    """What is tried, the files that stand, and the rule that must find it (``None``:
    nothing may be found)."""
    file, note = f"{PARSER}fictional_reader.py", f"{methods.FOLDER}fictional.md"
    table, counted = f"{TABLES}fictional_counts.json", '{"share": 0.5}\n'
    rule = f"{ORACLE}__init__.py"
    allowed = {note: _example_note(rule, "parser", "allowed")}
    measured = _example_note(table, "measured", "", counted.encode())
    typed = '{"a card": {"type": "DealDamage", "amount": 3}}\n'
    yield "a new parser file with no note", {file: ""}, "note"
    for verdict in ("pending", "refused", "ask the owner"):
        said = _example_note(file, "parser", verdict)
        yield f"a note that says {verdict}", {file: "", note: said}, "note"
    said = _example_note(file, "parser", "allowed")
    yield "an allowed parser file", {file: "", note: said}, None
    yield "a new table with no note", {table: counted}, "note"
    yield "a measured table", {table: counted, note: measured}, None
    yield "a measured table edited by hand", {table: "{}", note: measured}, "note"
    yield "a drawing", {f"{TABLES}card_art/fictional.txt": "o"}, None
    for old in ROWS:
        rows = [{"card": "Fictional"}] * (rows_allowed(old) + 1)
        yield f"a row more in {old}", {old: json.dumps({"rows": rows})}, "rows"
        yield f"a row less in {old}", {old: json.dumps({"rows": rows[2:]})}, None
    said = _example_note(table, "table", "allowed")
    yield "a table of structures", {table: typed, note: said}, "structure"
    for source in (
        "import re\n",
        "def go(s: str):\n    return s.startswith('draw')\n",
        "def go(s: str):\n    return 'draw' in s.lower()\n",
        "SAID = 'draw two cards, then discard a card'\n",
        "def go(record):\n    return record['name']\n",
    ):
        yield f"a rule that says {source!r}", {rule: source, **allowed}, "words"
    good = (
        "def go(s: str, held: dict):\n    return LIT.run(s) if 'mode' in held else s\n"
    )
    yield "a rule of the grammar", {rule: good, **allowed}, None


def selftest() -> list[str]:
    """Each rule fed a tree it must refuse and one like it that must pass: a line for
    each it got wrong, so none is right."""
    wrong = []
    for what, files, rule in _examples():
        with tempfile.TemporaryDirectory() as folder:
            tree = Path(folder)
            for path, text in {f"{PARSER}__init__.py": "", **files}.items():
                (tree / path).parent.mkdir(parents=True, exist_ok=True)
                (tree / path).write_text(text, encoding="utf-8")
            rules = {f.rule for f in check_tree(tree)}
        if rules != ({rule} if rule else set()):
            wrong.append(f"files: {what}: {sorted(rules) or 'nothing'} found")
    return wrong


def main(argv: Sequence[str] | None = None) -> int:
    """``check [--tree T]``: the tree's findings, a line each."""
    args = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(prog="dev-guards check", description=__doc__)
    parser.add_argument("--tree", type=Path, help="default: the checkout you stand in")
    tree = parser.parse_args(args[1:] if args[:1] == ["check"] else args).tree
    if tree is None:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=False,
        )
        tree = Path(top.stdout.strip() or ".")
    found = check_tree(tree.resolve())
    for finding in found:
        sys.stdout.write(f"{finding}\n")
    return FOUND if found else 0


if __name__ == "__main__":
    sys.exit(main())
