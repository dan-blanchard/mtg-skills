"""The file checks (``_guards/files.py``): what may stand in a tree, whoever wrote it."""

from __future__ import annotations

import ast
import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

from mtg_utils._guards import files, methods

REPO = Path(__file__).resolve().parents[2]
TABLE = f"{files.TABLES}fictional_counts.json"
NOTE = f"{methods.FOLDER}fictional.md"
RULE = f"{files.ORACLE}fictional_rule.py"


def test_nothing_in_this_repo_breaks_a_rule():
    """How GitHub holds every contributor: write the note, or the production."""
    found = files.check_tree(REPO)
    assert not found, "\n".join(map(str, found))


def test_each_rule_refuses_its_example_and_passes_the_one_like_it():
    assert files.selftest() == []


@pytest.mark.parametrize("rule", ["_unnoted", "_words", "_structures", "_back_again"])
def test_a_rule_that_finds_nothing_fails_the_self_test(monkeypatch, rule):
    monkeypatch.setattr(files, rule, lambda *_: iter(()))
    assert files.selftest()


def test_the_list_of_files_before_the_guards_only_shrinks():
    lines = files.FROZEN.read_text(encoding="utf-8").splitlines()
    assert lines == sorted(set(lines))
    assert all(line.startswith(files.TABLES) for line in lines)
    assert len(lines) <= 550
    if len(lines) == 550:  # main's data files of that day, less those that went with
        # the tables of cards said otherwise and phase v0.148.0: no line was exchanged
        digest = hashlib.sha256(files.FROZEN.read_bytes()).hexdigest()
        assert digest.startswith("371b6dfa92f4ddc9")


# invariant: a data file is held as it was; the example was a parser file
def test_the_tables_of_cards_said_otherwise_do_not_come_back(tmp_path):
    """The owner had such tables taken out three times: not one row, not with a note."""
    names = ("misread_abilities", "parked_ledger", "reworded_clauses")
    assert [Path(path).stem for path in files.GONE] == list(names)
    for path in files.GONE:
        assert not (REPO / path).exists()
        root = tree(tmp_path / Path(path).stem, {path: '{"rows": []}'})
        assert rules(root) == [("gone", path)]
        tree(root, {NOTE: note(path, "table")})
        (found,) = files.check_tree(root)
        assert (found.rule, found.path) == ("gone", path)
        assert "Write a rule of our parser" in found.why
        assert "rebase" in found.why  # a branch begun before it went


def note(file: str, kind: str = "table", verdict: str = "allowed", **more) -> str:
    return files._example_note(file, kind, verdict, **more)


def tree(root: Path, held: dict[str, str]) -> Path:
    for path, text in {f"{files.PARSER}__init__.py": "", **held}.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)
    return root


def rules(root: Path) -> list[tuple[str, str]]:
    return [(f.rule, f.path) for f in files.check_tree(root)]


# invariant: a data file is held as it was; the example was a parser file
def test_a_table_by_hand_needs_a_note_that_names_it_and_was_allowed(tmp_path):
    root = tree(tmp_path, {TABLE: "{}"})
    assert rules(root) == [("note", TABLE)]
    tree(root, {NOTE: note(f"{files.TABLES}another.json")})
    assert rules(root) == [("note", TABLE)]
    tree(root, {NOTE: note(TABLE, verdict="pending")})
    (found,) = files.check_tree(root)
    assert 'fictional.md says "pending"' in found.why
    tree(root, {NOTE: note(TABLE)})
    assert rules(root) == []


def test_a_new_parser_file_needs_none(tmp_path):
    new = f"{files.PARSER}fictional_reader.py"
    root = tree(tmp_path, {new: "", RULE: "X = 1\n"})
    assert rules(root) == []
    # its note, ruled while one was asked for, stays; one more is not written
    tree(root, {NOTE: note(new, "parser")})
    assert rules(root) == []
    tree(root, {NOTE: note(new, "parser", "pending")})
    (found,) = files.check_tree(root)
    assert (found.rule, found.path) == ("note", NOTE)
    assert 'its kind is "parser", not one of table, measured' in found.why


# invariant: a data file is held as it was; the example was a parser file
def test_a_note_that_cannot_be_read_allows_nothing_and_is_named(tmp_path):
    said = note(TABLE).replace("kind: table", "kind: x")
    root = tree(tmp_path, {TABLE: "{}", NOTE: said})
    assert rules(root) == [("note", NOTE), ("note", TABLE)]


# invariant: a data file is held as it was; the example was a parser file
def test_a_measured_file_is_the_one_its_script_wrote(tmp_path):
    counted = '{"share": 0.5}\n'
    root = tree(
        tmp_path,
        {TABLE: counted, NOTE: note(TABLE, "measured", "", data=counted.encode())},
    )
    assert rules(root) == []
    tree(root, {TABLE: counted.replace("5", "6")})
    (found,) = files.check_tree(root)
    assert hashlib.sha256((root / TABLE).read_bytes()).hexdigest() in found.why


def git(cwd: Path, *args: str) -> str:
    who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    return subprocess.run(
        ["git", *who, "-C", str(cwd), *args], capture_output=True, text=True, check=True
    ).stdout


# invariant: a data file is held as it was; the example was a parser file
def test_in_a_checkout_only_what_git_tracks_stands(tmp_path):
    """The repo ignores ``*.json`` and a builder's disk holds more than a commit."""
    root = tree(tmp_path, {TABLE: "{}", NOTE: note(TABLE)})
    git(root, "init", "-q")
    assert rules(root) == []
    git(root, "add", TABLE)
    assert rules(root) == [("note", TABLE)]  # its note is on this disk alone
    git(root, "add", NOTE)
    assert rules(root) == []


BAD = {
    "import re\n": "`re`",
    "from re import compile\n": "`re`",
    "import fnmatch as f\n": "`fnmatch`",
    "def go(s):\n    return s.startswith('draw')\n": "startswith",
    "def go(s):\n    return s.split()[0]\n": "split",
    "def go(s: str):\n    return 'draw' in s\n": "`in`",
    "def go(s: str):\n    said = s.strip()\n    return 'draw' not in said\n": "`in`",
    "def go(s: str):\n    return [lambda: 'draw' in s[3:]]\n": "`in`",
    "def go(node):\n    return 'draw' in node['description']\n": "`in`",
    "def go(node):\n    return 'draw' in (node.get('oracle_text') or '')\n": "`in`",
    "def go(s: str):\n    return ' draw ' in f' {s} '\n": "`in`",
    "SAID = 'each player draws a card'\n": "matched whole",
    "def go(rec):\n    return rec['name']\n": "name",
    "def go(rec):\n    return rec.get('name', '')\n": "name",
    "def go(:\n": "no Python",
}


@pytest.mark.parametrize(("source", "why"), BAD.items(), ids=range(len(BAD)))
def test_our_parser_searches_in_no_words(tmp_path, source, why):
    root = tree(tmp_path, {RULE: source})
    (found,) = files.check_tree(root)
    assert found.rule == "words"
    assert why in found.why
    # only the parser's own folder is held to it
    assert rules(tree(tmp_path / "b", {f"{files.PARSER}build.py": source})) == []


GOOD = [
    '"""A docstring says as many words as it likes."""\n',
    "def go(node: dict):\n    return 'effect' in node and node['type'] in KINDS\n",
    'def go(s: str):\n    return s[:1] in "\'-" or s.lower() in _SUBTYPES\n',
    "def go(s: str):\n    return one_of(('draw a card', 'draw two cards')).run(s)\n",
    "def go(s: str):\n    def inner(s: frozenset):\n        return 'creature' in s\n",
    "_NUMBERS = 'one two three four five six'\n",
]


@pytest.mark.parametrize("source", GOOD, ids=range(len(GOOD)))
def test_a_read_of_the_tree_or_of_a_closed_list_is_no_search(tmp_path, source):
    ast.parse(source)
    assert rules(tree(tmp_path, {RULE: source})) == []


# invariant: a data file is held as it was; the example was a parser file
def test_a_table_of_structures_is_found_whoever_allowed_it(tmp_path):
    typed = '{\n "a card":\n {"type": "DealDamage", "amount": 3}\n}\n'
    root = tree(tmp_path, {TABLE: typed, NOTE: note(TABLE, "table")})
    (found,) = files.check_tree(root)
    assert (found.rule, found.line) == ("structure", 3)
    tree(root, {TABLE: '{"kind": {"type": "damage", "n": 3}, "type": "Alone"}'})
    assert rules(root) == [("structure", TABLE)]
    tree(
        root, {TABLE: '{"kind": {"type": "damage", "n": 3}, "one": {"type": "Alone"}}'}
    )
    assert rules(root) == []


def test_a_table_that_stood_before_holds_no_structure_either(tmp_path):
    old = f"{files.TABLES}board_counts.json"
    assert old in files.frozen()
    assert rules(tree(tmp_path, {old: '{"type": "a count", "share": 0.5}'})) == []
    typed = '{"rows": [{"type": "DealDamage", "amount": 3}]}'
    assert rules(tree(tmp_path, {old: typed})) == [("structure", old)]


# invariant: a data file is held as it was; the example was a parser file
def test_the_command_ends_3_with_a_line_a_finding(tmp_path, capsys):
    more = f"{files.TABLES}more.json"
    root = tree(tmp_path / "ours", {TABLE: "{}", more: "{}"})
    assert files.main(["check", "--tree", str(root)]) == files.FOUND == 3
    said = capsys.readouterr().out.splitlines()
    assert [line.partition(":")[0] for line in said] == [TABLE, more]
    assert all("docs/dev/methods/README.md" in line for line in said)
    (root / more).unlink()
    (root / TABLE).unlink()
    assert files.main(["check", "--tree", str(root)]) == 0
    (tmp_path / "other").mkdir()
    assert files.main(["check", "--tree", str(tmp_path / "other")]) == 0


# invariant: a data file is held as it was; the example was a parser file
def test_it_runs_by_its_path_with_nothing_installed(tmp_path):
    root = tree(tmp_path, {TABLE: "{}"})
    ran = subprocess.run(
        [sys.executable, "-I", files.__file__, "--tree", str(root)],
        capture_output=True,
        text=True,
        check=False,
        env={},
        cwd="/",
    )
    assert (ran.returncode, ran.stderr) == (3, "")
    assert ran.stdout.startswith(f"{TABLE}:1: [note] ")
