"""The file checks (``_guards/files.py``): what may stand in a tree, whoever wrote it."""

from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from mtg_utils._guards import files, methods

REPO = Path(__file__).resolve().parents[2]
NEW = f"{files.PARSER}fictional_reader.py"
TABLE = f"{files.TABLES}fictional_counts.json"
NOTE = f"{methods.FOLDER}fictional.md"
RULE = f"{files.ORACLE}fictional_rule.py"


def test_nothing_in_this_repo_breaks_a_rule():
    """How GitHub holds every contributor: write the note, or the production."""
    found = files.check_tree(REPO)
    assert not found, "\n".join(map(str, found))


def test_each_rule_refuses_its_example_and_passes_the_one_like_it():
    assert files.selftest() == []


@pytest.mark.parametrize("rule", ["_unnoted", "_words", "_structures", "_more_rows"])
def test_a_rule_that_finds_nothing_fails_the_self_test(monkeypatch, rule):
    monkeypatch.setattr(files, rule, lambda *_: iter(()))
    assert files.selftest()


def test_the_list_of_files_before_the_guards_only_shrinks():
    lines = files.FROZEN.read_text(encoding="utf-8").splitlines()
    assert lines == sorted(set(lines))
    assert all(line.startswith((files.PARSER, files.TABLES)) for line in lines)
    assert len(lines) <= 618
    if len(lines) == 618:  # as it stood on main 7fb342c92: no line was exchanged
        digest = hashlib.sha256(files.FROZEN.read_bytes()).hexdigest()
        assert digest.startswith("ca97a55b8de90c95")


def test_the_tables_of_cards_said_otherwise_only_shrink(tmp_path, monkeypatch):
    """The owner had such tables taken out three times. These numbers only go down."""
    then = {"misread_abilities": 37, "reworded_clauses": 93, "parked_ledger": 33}
    assert set(files.ROWS) == {f"{files.TABLES}{name}.json" for name in then}
    for name, most in then.items():
        path = f"{files.TABLES}{name}.json"
        assert files.ROWS[path] <= most
        assert files.rows_allowed(path) <= files.ROWS[path]
        held = {path: json.dumps({"rows": [{}] * (files.rows_allowed(path) + 1)})}
        root = tree(tmp_path / name, held)
        (found,) = files.check_tree(root)
        assert (found.rule, found.path) == ("rows", path)
        assert "Write a rule of our parser" in found.why
        assert "rebase" in found.why  # a branch begun before main's own shrank
        tree(root, {path: '{"rows": 3}'})
        assert rules(root) == [("rows", path)]
        # one that is gone from main does not come back, not with a single row
        monkeypatch.setattr(files, "HERE", tmp_path / "elsewhere")
        tree(root, {path: '{"rows": [{}]}'})
        assert rules(root) == [("rows", path)]
        monkeypatch.undo()


def note(file: str, kind: str = "parser", verdict: str = "allowed", **more) -> str:
    return files._example_note(file, kind, verdict, **more)


def tree(root: Path, held: dict[str, str]) -> Path:
    for path, text in {f"{files.PARSER}__init__.py": "", **held}.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)
    return root


def rules(root: Path) -> list[tuple[str, str]]:
    return [(f.rule, f.path) for f in files.check_tree(root)]


def test_a_new_file_needs_a_note_that_names_it_and_was_allowed(tmp_path):
    root = tree(tmp_path, {NEW: ""})
    assert rules(root) == [("note", NEW)]
    tree(root, {NOTE: note(f"{files.PARSER}another.py")})
    assert rules(root) == [("note", NEW)]
    tree(root, {NOTE: note(NEW, verdict="pending")})
    (found,) = files.check_tree(root)
    assert 'fictional.md says "pending"' in found.why
    tree(root, {NOTE: note(NEW)})
    assert rules(root) == []


def test_a_note_that_cannot_be_read_allows_nothing_and_is_named(tmp_path):
    root = tree(tmp_path, {NEW: "", NOTE: note(NEW).replace("kind: parser", "kind: x")})
    assert rules(root) == [("note", NOTE), ("note", NEW)]


def test_a_measured_file_is_the_one_its_script_wrote_and_only_a_data_file(tmp_path):
    counted = '{"share": 0.5}\n'
    root = tree(
        tmp_path,
        {TABLE: counted, NOTE: note(TABLE, "measured", "", data=counted.encode())},
    )
    assert rules(root) == []
    tree(root, {TABLE: counted.replace("5", "6")})
    (found,) = files.check_tree(root)
    assert hashlib.sha256((root / TABLE).read_bytes()).hexdigest() in found.why
    tree(root, {TABLE: counted, NEW: "", NOTE: note(NEW, "measured", "")})
    assert rules(root) == [("note", NEW), ("note", TABLE)]


def git(cwd: Path, *args: str) -> str:
    who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    return subprocess.run(
        ["git", *who, "-C", str(cwd), *args], capture_output=True, text=True, check=True
    ).stdout


def test_in_a_checkout_only_what_git_tracks_stands(tmp_path):
    """The repo ignores ``*.json`` and a builder's disk holds more than a commit."""
    root = tree(tmp_path, {NEW: "", NOTE: note(NEW)})
    git(root, "init", "-q")
    assert rules(root) == []
    git(root, "add", NEW)
    assert rules(root) == [("note", NEW)]  # its note is on this disk alone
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
    root = tree(tmp_path, {RULE: source, NOTE: note(RULE)})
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
    assert rules(tree(tmp_path, {RULE: source, NOTE: note(RULE)})) == []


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


def test_the_old_tables_of_structures_stand_until_our_parser_does(tmp_path):
    old = f"{files.TABLES}misread_abilities.json"
    assert old in files.frozen()
    typed = '{"rows": [{"type": "DealDamage", "amount": 3}]}'
    root = tree(tmp_path, {old: typed})
    assert rules(root) == []
    tree(root, {RULE: "", NOTE: note(RULE)})
    assert rules(root) == [("structure", old)]


def test_the_command_ends_3_with_a_line_a_finding(tmp_path, capsys):
    root = tree(tmp_path / "ours", {NEW: "", TABLE: "{}"})
    assert files.main(["check", "--tree", str(root)]) == files.FOUND == 3
    said = capsys.readouterr().out.splitlines()
    assert [line.partition(":")[0] for line in said] == [NEW, TABLE]
    assert all("docs/dev/methods/README.md" in line for line in said)
    (root / NEW).unlink()
    (root / TABLE).unlink()
    assert files.main(["check", "--tree", str(root)]) == 0
    (tmp_path / "other").mkdir()
    assert files.main(["check", "--tree", str(tmp_path / "other")]) == 0


def test_it_runs_by_its_path_with_nothing_installed(tmp_path):
    root = tree(tmp_path, {NEW: ""})
    ran = subprocess.run(
        [sys.executable, "-I", files.__file__, "--tree", str(root)],
        capture_output=True,
        text=True,
        check=False,
        env={},
        cwd="/",
    )
    assert (ran.returncode, ran.stderr) == (3, "")
    assert ran.stdout.startswith(f"{NEW}:1: [note] ")
