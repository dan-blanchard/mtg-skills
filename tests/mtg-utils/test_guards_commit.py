"""Git's commit hook (``_guards/githooks/pre-commit``), through real commits."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from mtg_utils._guards import files, methods

HOOKS = Path(files.__file__).parent / "githooks"
REPO = Path(__file__).resolve().parents[2]
NEW = f"{files.TABLES}fictional_facts.txt"
NOTE = f"{methods.FOLDER}fictional.md"


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    return subprocess.run(
        ["git", *who, "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def write(root: Path, held: dict[str, str]) -> None:
    for path, text in held.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)


def commit(root: Path, held: dict[str, str]) -> subprocess.CompletedProcess[str]:
    write(root, held)
    git(root, "add", "-f", *held)
    return git(root, "commit", "-q", "-m", "a change")


@pytest.fixture
def repo(tmp_path) -> Path:
    root = tmp_path / "a repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    first = {f"{files.PARSER}__init__.py": "", "README.md": "x\n"}
    assert commit(root, first).returncode == 0
    git(root, "config", "core.hooksPath", str(HOOKS))
    return root


def head(root: Path) -> str:
    return git(root, "rev-parse", "HEAD").stdout


# invariant: the hook holds a data file as it did; the example was a parser file
def test_a_new_data_file_without_a_note_cannot_be_committed(repo):
    before = head(repo)
    ran = commit(repo, {NEW: ""})
    assert ran.returncode
    assert head(repo) == before
    assert ran.stderr.startswith("REFUSED: ")
    assert f"{NEW}:1: [note]" in ran.stderr
    allowed = {NOTE: files._example_note(NEW, "table", "allowed")}
    assert commit(repo, allowed).returncode == 0
    assert head(repo) != before
    assert git(repo, "show", "--stat").stdout.count(NEW.rpartition("/")[2]) == 1


def test_a_table_of_cards_said_otherwise_cannot_be_committed_again(repo):
    path = f"{files.TABLES}reworded_clauses.json"
    before = head(repo)
    noted = {NOTE: files._example_note(path, "table", "allowed")}
    ran = commit(repo, {path: '{"rows": []}', **noted})
    assert ran.returncode != 0
    assert f"{path}:1: [gone]" in ran.stderr
    assert head(repo) == before


# invariant: the hook holds a data file as it did; the example was a parser file
def test_a_linked_worktree_is_held_by_the_same_hook(repo, tmp_path):
    linked = tmp_path / "linked"
    assert git(repo, "worktree", "add", "-q", "-b", "side", str(linked)).returncode == 0
    before = head(linked)
    ran = commit(linked, {NEW: ""})
    assert (bool(ran.returncode), head(linked)) == (True, before)
    git(linked, "reset", "-q")
    # the note is asked of what is committed, not of what lies on the disk
    assert commit(linked, {"README.md": "y\n"}).returncode == 0
    assert head(linked) != before


# invariant: the hook holds a data file as it did; the example was a parser file
def test_a_note_that_is_not_staged_does_not_count(repo):
    write(repo, {NOTE: files._example_note(NEW, "table", "allowed")})
    assert commit(repo, {NEW: ""}).returncode


# invariant: the hook holds a data file as it did; the example was a parser file
def test_a_commit_of_named_paths_is_judged_by_those_paths(repo):
    """``git commit <path>`` commits from an index of its own."""
    before = head(repo)
    write(repo, {NEW: "", "README.md": "y\n"})
    git(repo, "add", "-N", NEW)
    assert git(repo, "commit", "-q", "-m", "m", NEW).returncode
    assert head(repo) == before


def test_a_tree_that_is_not_ours_commits_as_ever(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "core.hooksPath", str(HOOKS))
    assert commit(tmp_path, {"a.py": "import re\n"}).returncode == 0


def test_the_repos_own_hook_still_runs_after_ours(repo):
    own = repo / ".git" / "hooks" / "pre-commit"
    own.parent.mkdir(exist_ok=True)
    own.write_text("#!/bin/sh\necho the own hook >&2\nexit 1\n")
    own.chmod(0o755)
    ran = commit(repo, {"README.md": "z\n"})
    assert ran.returncode
    assert "the own hook" in ran.stderr
    own.write_text("#!/bin/sh\nexit 0\n")
    assert commit(repo, {"README.md": "z\n"}).returncode == 0


def test_without_a_python_that_can_run_it_nothing_is_committed(repo, tmp_path):
    """Git skips a hook that is not there; one that cannot run must refuse."""
    script = (HOOKS / "pre-commit").read_text()
    for name in ("/opt/homebrew/bin/python3", "/usr/local/bin/python3"):
        script = script.replace(name, "/no/such/python3")
    for name in ("python3.15", "python3.14", "python3.13", "python3.12", "python3"):
        script = script.replace(f"{name} ", f"no-such-{name} ")
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    (hooks / "pre-commit").write_text(script)
    (hooks / "pre-commit").chmod(0o755)
    git(repo, "config", "core.hooksPath", str(hooks))
    ran = commit(repo, {"README.md": "y\n"})
    assert ran.returncode
    assert "3.12 or later" in ran.stderr


def test_the_hook_can_be_run():
    """Git passes over a hook without its x bit, and says so only as a hint."""
    path = f"{files.PACKAGE}_guards/githooks/pre-commit"
    assert (HOOKS / "pre-commit").stat().st_mode & 0o111
    if (REPO / ".git").exists():
        assert git(REPO, "ls-files", "-s", path).stdout.startswith("100755 ")
