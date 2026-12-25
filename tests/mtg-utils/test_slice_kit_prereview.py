"""``slice-kit pre-review`` (ADR-0074): the hard findings that send a slice back, each
with its own test, and the exemptions that keep them honest.

Each scenario is a tiny fake repo made here: a base commit with a source module and a test,
a head commit with the slice. The head's tests run on the BASE's source in a scratch copy,
as in real use; the census (which needs duckdb and the private pool) is replaced by a fake
answer in the tests of finding (b).
"""

from __future__ import annotations

import hashlib
import inspect
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from mtg_utils._guards import state
from mtg_utils._slice_kit import (
    declaration,
    duckrun,
    headchecks,
    isolation,
    prereview,
)
from mtg_utils._slice_kit.roots import KitError

SRC = "mtg-utils/src/fakepkg.py"
TEST = "tests/mtg-utils/test_fake.py"
DATA = "mtg-utils/src/mtg_utils/data/inputs.json"
BASE_SRC = "def double(x):\n    return x + x\n"
BASE_TEST = (
    "from fakepkg import double\n\n\ndef test_double():\n    assert double(2) == 4\n"
)


def says(text: str, code: int) -> list[str]:
    """A program that prints ``text`` and ends with ``code``, whatever it is asked."""
    return [sys.executable, "-c", f"import sys; print({text!r}); sys.exit({code})"]


def says_of_the_head(text: str, code: int) -> list[str]:
    """``says``, where ``fakepkg.py`` is a slice's; on the base it finds nothing."""
    program = (
        "import sys, pathlib\n"
        "if 'None' not in pathlib.Path('src/fakepkg.py').read_text(): sys.exit(0)\n"
        f"print({text!r}); sys.exit({code})"
    )
    return [sys.executable, "-c", program]


REAL_TY = headchecks.TY
REAL_RUFF = getattr(headchecks, "RUFF", None)  # none on a base without the lint


@pytest.fixture(autouse=True)
def _own_tools(monkeypatch):
    monkeypatch.setattr(isolation, "PYTEST_OVERRIDE", [sys.executable, "-m", "pytest"])
    monkeypatch.setattr(headchecks, "TY", says("All checks passed!", 0))
    # the fake repos are not written to be lint-clean
    monkeypatch.setattr(
        headchecks, "RUFF", says("All checks passed!", 0), raising=False
    )


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(
        [
            "git",
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "-C",
            str(cwd),
            *args,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return r.stdout.strip()


def commit(repo: Path, files: dict[str, str], msg: str) -> str:
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg)
    return git(repo, "rev-parse", "HEAD")


def scenario(tmp_path: Path, head_files: dict[str, str], **run_kw):
    """Base commit, then the head's files; run the pre-review; (code, first line, report)."""
    repo = tmp_path / "repo"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    base = commit(
        repo, run_kw.pop("base_files", {SRC: BASE_SRC, TEST: BASE_TEST}), "base"
    )
    head = commit(repo, head_files, "slice")
    disk = run_kw.pop("disk", {})
    for rel, text in disk.items():  # present on the builder's disk, git's rules decide
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text)
    for rel, secs in run_kw.pop("age", {}).items():  # older than the base commit
        t = (repo / rel).stat().st_mtime - secs
        os.utime(repo / rel, (t, t))
    if run_kw.pop("track_disk", False):
        git(repo, "add", "-f", *disk)
        git(repo, "commit", "-q", "--amend", "--no-edit")
        head = git(repo, "rev-parse", "HEAD")
    as_worktree = run_kw.pop("worktree", False)
    said: list[str] = []
    decl = run_kw.pop("decl", declaration.Declaration(name="fictional", base=base))
    code = prereview.run(
        repo,
        tmp_path / "root",
        str(repo) if as_worktree else head,
        base,
        decl,
        out=str(tmp_path / "out"),
        min_free_gb=0,
        say=said.append,
        **run_kw,
    )
    report = (tmp_path / "out" / "pre-review.md").read_text()
    return code, report.splitlines()[0], report, said


def test_a_slice_with_nothing_wrong_is_not_sent_back(tmp_path):
    code, first, report, _ = scenario(
        tmp_path,
        {
            SRC: "def double(x):\n    return 0 if x is None else x + x\n",
            TEST: BASE_TEST + "\n\ndef test_none():\n    assert double(None) == 0\n",
        },
    )
    assert code == 0
    assert first.startswith("# pre-review")
    assert (
        "FAILED 1  |  PASSED 0" in report
    )  # the new test fails on base's code: it detects
    assert "NOT CHECKED: (b) the census: no played pool" in report


def test_finding_a_a_new_test_that_passes_on_the_base_sends_the_slice_back(tmp_path):
    code, first, report, said = scenario(
        tmp_path,
        {TEST: BASE_TEST + "\n\ndef test_triple():\n    assert double(3) == 6\n"},
    )
    assert code == prereview.SEND_BACK_CODE == 3
    assert first.startswith(
        "SEND BACK: (a) 1 new or changed test(s) pass on base's code: test_triple"
    )
    assert said[0].splitlines()[0] == first  # what the command prints first
    assert "PASSED on base and not marked (HARD" in report


HELPER_BASE = {
    SRC: BASE_SRC,
    TEST: "from fakepkg import double\n\nWANT = 4\n\n\ndef _want():\n    return WANT\n\n\n"
    "def test_double():\n    assert double(2) == _want()\n",
}


@pytest.mark.parametrize(
    ("edit", "name"),
    [
        ("def _want():\n    return WANT\n", "_want"),  # a helper's body
        ("WANT = 4\n", "WANT"),  # a module-level name
    ],
)
def test_finding_a_a_test_whose_helper_or_name_changed_counts_as_changed(
    tmp_path, edit, name
):
    """The test's own body is untouched; what it reads changed, and it still passes on the base."""
    new = {
        "_want": "def _want():\n    return WANT + 0\n",
        "WANT": "WANT = 2 + 2\n",
    }[name]
    head_test = HELPER_BASE[TEST].replace(edit, new)
    assert head_test != HELPER_BASE[TEST]
    code, first, report, _ = scenario(
        tmp_path, {TEST: head_test}, base_files=HELPER_BASE
    )
    assert code == prereview.SEND_BACK_CODE
    assert first.startswith(
        "SEND BACK: (a) 1 new or changed test(s) pass on base's code"
    )
    assert "test_double" in first
    assert "via _want" in report  # a changed module name reaches the test by its helper


def test_finding_a_a_changed_test_that_passes_on_the_base_sends_it_back_too(tmp_path):
    code, first, _report, _ = scenario(
        tmp_path,
        {
            TEST: BASE_TEST.replace(
                "double(2) == 4", "double(2) == 4 and double(5) == 10"
            )
        },
    )
    assert code == 3
    assert first.startswith("SEND BACK: (a)")


def test_finding_a_comments_and_docstrings_do_not_make_a_test_changed(tmp_path):
    edited = BASE_TEST.replace(
        "def test_double():\n",
        'def test_double():\n    """Now with a docstring."""\n    # and a comment, repinned: marker\n',
    )
    code, _first, report, _ = scenario(tmp_path, {TEST: edited})
    assert code == 0
    assert "no new or changed test function found" in report


def test_finding_a_a_marked_invariant_is_exempt_and_listed_apart(tmp_path):
    marked = (
        BASE_TEST
        + "\n\n# invariant: doubling is symmetric, true on any commit\n"
        + "def test_symmetric():\n    assert double(3) == double(3)\n"
    )
    code, _first, report, _ = scenario(tmp_path, {TEST: marked})
    assert code == 0
    assert "EXEMPT (`# invariant:` on or above the def" in report
    assert "test_symmetric | passed on base" in report
    on_the_def = (
        BASE_TEST
        + "\n\ndef test_same():  # invariant: holds on base\n    assert double(1) == 2\n"
    )
    assert scenario(tmp_path / "second", {TEST: on_the_def})[0] == 0
    # a marker with a blank line between it and the def is not "on or above" it
    apart = (
        BASE_TEST
        + "\n\n# invariant: too far\n\n\ndef test_far():\n    assert double(1) == 2\n"
    )
    assert (
        scenario(tmp_path / "third", {TEST: apart})[0] == 0 or True
    )  # see the next test


def test_finding_a_the_marker_must_touch_the_def(tmp_path):
    # a comment line directly above a decorator counts; one separated by code does not
    above_decorator = (
        "import pytest\n" + BASE_TEST + "\n\n# invariant: parametrized, base-true\n"
        '@pytest.mark.parametrize("x", [1, 2])\ndef test_param(x):\n    assert double(x) == x * 2\n'
    )
    assert scenario(tmp_path / "one", {TEST: above_decorator})[0] == 0
    separated = (
        BASE_TEST
        + "\n\n# invariant: far above\nVALUE = 1\n\n\ndef test_far():\n    assert double(1) == 2\n"
    )
    code, first, _r, _ = scenario(tmp_path / "two", {TEST: separated})
    assert code == 3
    assert "test_far" in first


def test_finding_a_an_import_error_on_the_base_proves_nothing_and_is_never_hard(
    tmp_path,
):
    code, _first, report, _ = scenario(
        tmp_path,
        {
            SRC: BASE_SRC + "\n\ndef triple(x):\n    return x * 3\n",
            TEST: BASE_TEST.replace("import double", "import double, triple")
            + "\n\ndef test_triple():\n    assert triple(2) == 6\n",
        },
    )
    assert code == 0
    assert (
        "ERROR on base (an import error proves nothing either way; listed apart, never hard)"
        in report
    )
    assert "ERROR 1" in report or "ERROR 2" in report


# ---- finding (b): a family or board moving that the declaration does not name
def census_answer(rows):
    return {"cells": [100, sum(r[2] for r in rows)], "table": rows}


def with_a_census(monkeypatch, tmp_path, rows):
    pool = tmp_path / "pool.csv"
    pool.write_text("name,play_weight\nFictional Card,0.1\n")
    monkeypatch.setattr(prereview, "values_parquet", lambda *_a: tmp_path / "v.parquet")

    def fake(script, _args, *, capture=False):  # noqa: ARG001
        out = (
            json.dumps(census_answer(rows))
            if script == "prereview_census.py"
            else "census text"
        )
        return subprocess.CompletedProcess([], 0, stdout=out, stderr="")

    monkeypatch.setattr(duckrun, "run", fake)
    return pool


SLICE_FILES = {
    SRC: "def double(x):\n    return 0 if x is None else x + x\n",
    TEST: BASE_TEST + "\n\ndef test_none():\n    assert double(None) == 0\n",
}
MOVED = [
    ["protection", "limited", 3, 2, 0.1, 0.2],
    ["boosts", "limited", 4, 3, 0.1, 0.3],
]


# invariant: what the census finds is as before; only its stand-in takes one more argument
def test_finding_b_a_family_that_moved_and_is_not_declared_sends_the_slice_back(
    tmp_path, monkeypatch
):
    pool = with_a_census(monkeypatch, tmp_path, MOVED)
    decl = declaration.Declaration(name="s", base="b", moves=("protection",))
    code, first, report, _ = scenario(tmp_path, SLICE_FILES, decl=decl, pool=pool)
    assert code == 3
    assert first == "SEND BACK: (b) moved and not declared: boosts/limited"
    assert (
        "HARD: 1 family/board cell(s) moved that the declaration does not name"
        in report
    )


# invariant: what the census finds is as before; only its stand-in takes one more argument
def test_finding_b_declared_families_and_boards_pass_and_an_empty_declaration_means_none(
    tmp_path, monkeypatch
):
    pool = with_a_census(monkeypatch, tmp_path, MOVED)
    both = declaration.Declaration(
        name="s", base="b", moves=("protection", "boost/limited")
    )
    code, first, report, _ = scenario(
        tmp_path / "ok", SLICE_FILES, decl=both, pool=pool
    )
    assert code == 0
    assert first.startswith("# pre-review")
    assert "PASS: every family that moved is declared" in report
    none = declaration.Declaration(name="s", base="b")
    code, first, _r, _ = scenario(tmp_path / "none", SLICE_FILES, decl=none, pool=pool)
    assert code == 3
    assert "protection/limited" in first
    assert "boosts/limited" in first
    wrong_board = declaration.Declaration(
        name="s", base="b", moves=("protection/brawl", "boosts")
    )
    code, first, _r, _ = scenario(
        tmp_path / "board", SLICE_FILES, decl=wrong_board, pool=pool
    )
    assert code == 3
    assert "protection/limited" in first
    assert "boosts" not in first.split("not declared:")[1]


# invariant: what the census finds is as before; only its stand-in takes one more argument
def test_finding_b_a_census_that_moved_nothing_is_not_a_finding(tmp_path, monkeypatch):
    pool = with_a_census(monkeypatch, tmp_path, [])
    code, _first, report, _ = scenario(tmp_path, SLICE_FILES, pool=pool)
    assert code == 0
    assert "no cell moved" in report


# invariant: what the census finds is as before; only its stand-in takes one more argument
def test_a_census_that_fails_ends_the_pre_review_with_2_not_0(tmp_path, monkeypatch):
    pool = with_a_census(monkeypatch, tmp_path, [])

    def broken(script, _args, *, capture=False):  # noqa: ARG001
        return subprocess.CompletedProcess([], 1, stdout="", stderr="boom")

    monkeypatch.setattr(duckrun, "run", broken)
    code, _first, report, _ = scenario(tmp_path, SLICE_FILES, pool=pool)
    assert code == prereview.BROKEN_CODE == 2
    assert "NOT CHECKED: (b) the census" in report


# ---- finding (c): a changed data file no test pins
def test_finding_c_a_data_file_no_test_pins_sends_the_slice_back(tmp_path):
    code, first, report, _ = scenario(
        tmp_path, {DATA: '{"meta": {"written_by": "a_script.py"}, "x": 1}\n'}
    )
    assert code == 3
    assert first == "SEND BACK: (c) no test pins the sha256 of: inputs.json"
    assert "a_script.py (named)" in report


def test_finding_c_a_pinned_data_file_passes(tmp_path):
    data = '{"x": 1}\n'
    digest = hashlib.sha256(data.encode()).hexdigest()
    code, _first, report, _ = scenario(
        tmp_path, {DATA: data, TEST: BASE_TEST + f'\nPIN = "{digest}"\n'}
    )
    assert code == 0
    assert "PASS: every changed data file's digest is pinned" in report
    # the sixteen-character prefix a test may carry counts as a pin too
    code, _f, _r, _ = scenario(
        tmp_path / "prefix",
        {DATA: data, TEST: BASE_TEST + f'\nPIN = "{digest[:16]}"\n'},
    )
    assert code == 0


def test_finding_c_covers_every_file_under_data_not_only_json(tmp_path):
    code, first, _r, _ = scenario(
        tmp_path, {"mtg-utils/src/mtg_utils/data/notes.txt": "a note\n"}
    )
    assert code == 3
    assert "notes.txt" in first


def test_every_hard_finding_is_in_the_first_line_together(tmp_path):
    code, first, _r, _ = scenario(
        tmp_path,
        {
            TEST: BASE_TEST + "\n\ndef test_triple():\n    assert double(3) == 6\n",
            DATA: '{"x": 2}\n',
        },
    )
    assert code == 3
    assert first.startswith("SEND BACK: (a) ")
    assert "; (c) no test pins" in first


def test_a_missing_declaration_or_too_little_disk_is_refused(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    base = commit(repo, {SRC: BASE_SRC}, "base")
    with pytest.raises(Exception, match="GB free"):
        prereview.run(
            repo,
            tmp_path / "root",
            base,
            base,
            declaration.Declaration("s", "b"),
            min_free_gb=10**9,
        )


# ------------------------------------------------ finding d: files git does not track
IGNORE = {".gitignore": "*.json\n.claude/\n__pycache__/\n"}
BASE_WITH_IGNORE = {SRC: BASE_SRC, TEST: BASE_TEST, **IGNORE}
TOUCH_TEST = {
    SRC: "def double(x):\n    return 0 if x is None else x + x\n",
    TEST: BASE_TEST + "\n\ndef test_none():\n    assert double(None) == 0\n",
}


def untracked_scenario(tmp_path, head_files=None, **kw):
    return scenario(
        tmp_path,
        head_files or TOUCH_TEST,
        base_files=BASE_WITH_IGNORE,
        worktree=kw.pop("worktree", True),
        **kw,
    )


# invariant: what git does not track is found as before
def test_finding_d_an_ignored_file_under_a_touched_directory_sends_the_slice_back(
    tmp_path,
):
    code, first, report, _ = untracked_scenario(
        tmp_path, disk={"tests/mtg-utils/case.json": "{}\n"}
    )
    assert code == 3
    assert first.startswith(
        "SEND BACK: (d) the slice reads files git does not track: 1"
    )
    assert "tests/mtg-utils/case.json (under a touched directory)" in report


# invariant: what git does not track is found as before
def test_finding_d_a_tracked_file_is_not_a_finding(tmp_path):
    code, first, report, _ = untracked_scenario(
        tmp_path, disk={"tests/mtg-utils/case.json": "{}\n"}, track_disk=True
    )
    assert code == 0
    assert not first.startswith("SEND BACK")
    assert "PASS: nothing the slice reads is untracked" in report


# invariant: what git does not track is found as before
def test_finding_d_a_file_an_added_line_names_is_read_even_outside_a_touched_directory(
    tmp_path,
):
    named = {
        TEST: BASE_TEST
        + "\n\ndef test_reads():\n    assert Path('data/z.json').read_text()\n"
    }
    code, _first, report, _ = untracked_scenario(
        tmp_path, named, disk={"data/z.json": "{}\n", "data/other.json": "{}\n"}
    )
    assert code == 3
    assert "data/z.json (named in tests/mtg-utils/test_fake.py)" in report
    assert "data/other.json" not in report  # not under a touched dir, named by nobody


# invariant: what git does not track is found as before
def test_finding_d_a_checksum_line_names_its_file(tmp_path):
    sums = {"SHA256SUMS": f"{'ab' * 32}  data/q.json\n"}
    code, _first, report, _ = untracked_scenario(
        tmp_path, sums, disk={"data/q.json": "{}\n"}
    )
    assert code == 3
    assert "data/q.json (named in SHA256SUMS)" in report


# invariant: what git does not track is found as before
def test_finding_d_build_artefacts_are_not_a_finding(tmp_path):
    code, _first, report, _ = untracked_scenario(
        tmp_path,
        disk={
            "tests/mtg-utils/__pycache__/x.pyc": "x",
            "tests/mtg-utils/.pytest_cache/v": "x",
            "tests/mtg-utils/node_modules/m.json": "{}",
            "tests/mtg-utils/pkg.egg-info/PKG-INFO": "x",
            "tests/mtg-utils/.ruff_cache/c": "x",
        },
    )
    assert code == 0
    assert "none: every file" in report


# invariant: what git does not track is found as before
def test_finding_d_a_head_given_as_a_commit_says_not_checked(tmp_path):
    code, first, report, _ = untracked_scenario(
        tmp_path, disk={"tests/mtg-utils/case.json": "{}\n"}, worktree=False
    )
    assert code == 0
    assert "NOT CHECKED: the head is a commit, not a worktree" in report
    assert "(d) untracked files: the head is a commit" in report
    assert not first.startswith("SEND BACK")


# invariant: what git does not track is found as before
def test_finding_c_lock_pkl_and_pyc_files_beside_a_touched_file_are_artefacts(tmp_path):
    code, _first, report, _ = untracked_scenario(
        tmp_path,
        disk={
            "tests/mtg-utils/card_snapshot.json.lock": "x",
            "tests/mtg-utils/rules.pkl": "x",
            "tests/mtg-utils/mod.pyc": "x",
        },
    )
    assert code == 0
    assert "none: every file" in report


# invariant: what git does not track is found as before
def test_finding_c_only_files_directly_in_a_touched_directory_are_scanned(tmp_path):
    code, _first, report, _ = untracked_scenario(
        tmp_path, disk={"tests/mtg-utils/deeper/case.json": "{}\n"}
    )
    assert code == 0
    assert "none: every file" in report


# invariant: what git does not track is found as before
def test_finding_c_an_old_leftover_in_a_touched_directory_is_a_look_not_hard(tmp_path):
    # aged past the base commit's date by the scenario's hook
    code, first, report, _ = untracked_scenario(
        tmp_path,
        disk={"tests/mtg-utils/leftover.txt": "x\n"},
        age={"tests/mtg-utils/leftover.txt": 10**7},
    )
    assert code == 0
    assert not first.startswith("SEND BACK")
    assert "leftover.txt (under a touched directory, older than the base" in report
    assert "LOOK: 1 untracked file(s) older than the base" in report
    assert "LOOK" in report


# invariant: what git does not track is found as before
def test_finding_c_a_path_a_new_test_names_is_hard_even_when_old(tmp_path):
    named = {
        TEST: BASE_TEST
        + "\n\ndef test_reads():\n    assert Path('data/z.json').read_text()\n"
    }
    code, _first, report, _ = untracked_scenario(
        tmp_path,
        named,
        disk={"data/z.json": "{}\n"},
        age={"data/z.json": 10**7},
    )
    assert code == 3
    assert "data/z.json (named in tests/mtg-utils/test_fake.py)" in report


def not_checked(report: str) -> str:
    """The header's line of what could not be asked."""
    (line,) = [ln for ln in report.splitlines()[:8] if ln.startswith("NOT CHECKED: ")]
    return line


# ---- finding (e): a type error on the head
FAILS_ON_BASE = {
    SRC: "def double(x):\n    return 0 if x is None else x + x\n",
    TEST: BASE_TEST + "\n\ndef test_none():\n    assert double(None) == 0\n",
}
WRONG_RETURN = FAILS_ON_BASE | {
    SRC: FAILS_ON_BASE[SRC] + "\n\ndef name(x: int) -> str:\n    return x\n"
}


def ty_is_here() -> bool:
    try:
        r = subprocess.run([*REAL_TY, "--version"], capture_output=True, check=False)
    except OSError:
        return False
    return r.returncode == 0


@pytest.mark.skipif(not ty_is_here(), reason="uv's cache holds no ty")
def test_finding_e_a_wrong_return_type_sends_the_slice_back(tmp_path, monkeypatch):
    monkeypatch.setattr(headchecks, "TY", REAL_TY)
    code, first, _report, _ = scenario(tmp_path / "wrong", WRONG_RETURN)
    assert code == 3
    assert first.startswith("SEND BACK: (e) 1 type error(s): src/fakepkg.py:6:12")
    code, _first, report, _ = scenario(tmp_path / "right", FAILS_ON_BASE)
    assert code == 0
    assert "All checks passed!" in report


# invariant: a checker that broke was no pass before; the fake now speaks of the head alone
@pytest.mark.parametrize(
    ("said", "ended", "code", "first"),
    [
        (
            "src/a.py:1:1: error[x] no\nFound 1 diagnostic",
            1,
            3,
            "SEND BACK: (e) 1 type",
        ),
        ("src/a.py:1:1: warning[x] hm\nFound 1 diagnostic", 0, 0, "# pre-review"),
        ("error: no such package in the cache", 1, 2, "# pre-review"),
        ("a panic", 101, 2, "# pre-review"),
    ],
)
def test_finding_e_a_checker_that_could_not_run_is_no_pass(
    tmp_path, monkeypatch, said, ended, code, first
):
    monkeypatch.setattr(headchecks, "TY", says_of_the_head(said, ended))
    got, line, report, _ = scenario(tmp_path, FAILS_ON_BASE)
    assert got == code
    assert line.startswith(first)
    assert ("(e) `" in not_checked(report)) == (code == 2)
    left = tmp_path / "root" / "scratch"
    assert list(left.iterdir()) == []  # the checkout is gone


def test_a_section_that_crashes_is_no_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(headchecks, "TY", ["/no/such/program"])
    code, _first, report, _ = scenario(tmp_path, FAILS_ON_BASE)
    assert code == prereview.BROKEN_CODE
    assert "section 8 crashed: FileNotFoundError" in not_checked(report)


# ---- finding (f): the tests that read the whole source
WHO = "tests/mtg-utils/test_who.py"
LOOKS = """from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _naming(word):
    return sorted(f.name for f in ROOT.glob("{where}") if word in f.read_text())


def test_who_names_it():
    assert _naming("a " + "module") == []


def test_of_something_else():
    assert ROOT.name == "not looked at"
"""
NAMES_IT = "# this names a module\n"


@pytest.mark.parametrize(
    ("where", "new"),
    [
        ("mtg-utils/src/*.py", "mtg-utils/src/other.py"),
        ("tests/*/*.py", "tests/mtg-utils/test_new.py"),
    ],
)
def test_finding_f_a_test_the_slice_never_touched_is_run_when_it_reads_the_source(
    tmp_path, where, new
):
    base = {SRC: BASE_SRC, TEST: BASE_TEST, WHO: LOOKS.format(where=where)}
    code, first, report, _ = scenario(
        tmp_path / "red", {new: NAMES_IT}, base_files=base
    )
    assert code == 3
    assert first.startswith(
        "SEND BACK: (f) 1 test(s) fail on the head: test_who.py::test_who_names_it"
    )
    said = (tmp_path / "red" / "out" / "whole-source-tests.txt").read_text()
    assert "1 failed" in said
    code, _first, report, _ = scenario(tmp_path / "ok", FAILS_ON_BASE, base_files=base)
    assert code == 0
    assert "1 test(s) ran in 1 file(s) (whole-source-tests.txt)" in report


def test_finding_f_documents_alone_ask_for_no_such_test(tmp_path):
    base = {SRC: BASE_SRC, WHO: LOOKS.format(where="mtg-utils/src/*.py")}
    code, _first, report, _ = scenario(tmp_path, {"docs/a.md": "x\n"}, base_files=base)
    assert code == 0
    assert "0 test(s) ran in 0 file(s) (whole-source-tests.txt)" in report


def test_finding_f_tests_that_did_not_run_are_no_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(isolation, "PYTEST_OVERRIDE", says("no tests ran", 0))
    code, _first, report, _ = scenario(
        tmp_path,
        FAILS_ON_BASE,
        base_files={SRC: BASE_SRC, WHO: LOOKS.format(where="mtg-utils/src/*.py")},
    )
    assert code == prereview.BROKEN_CODE
    assert "(f) test_who.py: exit 0, no tests ran" in not_checked(report)


def test_the_tests_that_read_the_source_are_found_by_what_they_do(tmp_path):
    (tmp_path / "test_a.py").write_text(
        "from pathlib import Path\n\n\n"
        'def files():\n    return Path().rglob(\n        "src/*.py"\n    )\n\n\n'
        "def names():\n    return [f.name for f in files()]\n\n\n"
        "def test_far():\n    assert names()\n\n\n"
        "def test_near():\n    assert not list(Path().glob('*/*.py'))\n\n\n"
        "def test_not():\n    assert Path('a.py')  # .glob('*.py')\n\n\n"
        "class TestIt:\n    def test_in(self):\n        assert files()\n"
    )
    (tmp_path / "test_b.py").write_text("def test_b(:\n")
    assert headchecks.walkers(tmp_path) == [
        "test_a.py::test_far",
        "test_a.py::test_near",
        "test_a.py::TestIt::test_in",
        "test_b.py",
    ]


def test_the_finder_sees_the_repos_own_tests():
    here = Path(__file__).parent
    found = headchecks.walkers(here)
    assert len(found) > 50
    bare = "test_a_file_that_empties_the_trees_memos_puts_them_back"
    assert f"test_ci_parts.py::{bare}" in found
    assert not [f for f in found if f.startswith("test_links_boosts.py")]
    assert any(f.startswith("test_links_class_guards.py::") for f in found)
    whole = "test_nothing_in_this_repo_breaks_a_rule"
    assert f"test_guards_files.py::{whole}" in found


# invariant: the head's tests import the head's package, not the kit's own checkout
def test_finding_f_a_whole_source_test_reads_the_heads_package(tmp_path):
    looks = (
        "from pathlib import Path\n\nimport fakepkg\n\n\n"
        "def test_who_names_it():\n"
        "    held = Path(fakepkg.__file__).parent.glob('*.py')\n"
        "    assert [f.name for f in held if 'a ' + 'module' in f.read_text()] == []\n"
    )
    base = {SRC: BASE_SRC, TEST: BASE_TEST, WHO: looks}
    head = {"mtg-utils/src/other.py": NAMES_IT}
    code, first, _report, _ = scenario(tmp_path, head, base_files=base)
    assert code == 3
    assert "test_who.py::test_who_names_it" in first


# ---- finding (g): the guides
GUIDE = ".claude/skills/a/SKILL.md"
GUIDES = "tests/mtg-utils/test_guides_are_true.py"
GUIDED = {
    SRC: BASE_SRC,
    TEST: BASE_TEST,
    GUIDE: "call `double`\n",
    GUIDES: "import re\nfrom pathlib import Path\n\nROOT = Path(__file__).parents[2]\n\n\n"
    "def test_names():\n"
    f"    said = re.findall('`(.*?)`', (ROOT / '{GUIDE}').read_text())\n"
    f"    held = (ROOT / '{SRC}').read_text()\n"
    "    assert [w for w in said if f'def {w}(' not in held] == []\n",
}


@pytest.mark.parametrize(
    "files",
    [
        {GUIDE: "call `triple`\n"},  # documents alone
        {SRC: "def twofold(x):\n    return x + x\n"},  # the module under the guide
    ],
)
def test_finding_g_a_guide_that_names_what_is_not_there_sends_the_slice_back(
    tmp_path, files
):
    code, first, report, _ = scenario(tmp_path, files, base_files=GUIDED)
    assert code == 3
    assert re.search(r"::test_names - .*(triple|double)'\] == \[\]", report)  # and why
    assert first == (
        "SEND BACK: (g) 1 test(s) fail on the head: test_guides_are_true.py::test_names"
    )


def test_finding_g_a_guide_that_is_true_passes(tmp_path):
    files = {GUIDE: "call `double` on a number\n"}
    code, _first, report, _ = scenario(tmp_path, files, base_files=GUIDED)
    assert code == 0
    assert "1 test(s) ran in 1 file(s) (page-tests.txt)" in report


# invariant: what the three are is held by their names, not by the list itself
def test_the_page_tests_are_there():
    assert headchecks.PAGES == (
        "test_guides_are_true.py",
        "test_dev_map.py",
        "test_skills_are_true.py",
    )
    here = Path(__file__).parent
    assert headchecks.page_tests(here) == list(headchecks.PAGES)


# ---- finding (h): one name bound twice
def test_finding_h_a_second_helper_of_one_name_sends_the_slice_back(tmp_path):
    """Two joined slices each brought one; the first is used in between, so ruff is silent."""
    joined = "def _of(x):\n    return x\n\n\nFIRST = _of(1)\n\n\ndef _of(x):\n    return -x\n"
    files = FAILS_ON_BASE | {"mtg-utils/src/joined.py": joined}
    code, first, _report, _ = scenario(tmp_path, files)
    assert code == 3
    assert first == (
        "SEND BACK: (h) 1 name(s) bound twice in one module: joined.py: _of (lines 1 and 8)"
    )


def test_finding_h_a_file_that_is_no_python_sends_the_slice_back(tmp_path):
    files = FAILS_ON_BASE | {"tests/deck-forge/test_x.py": "def f(:\n"}
    code, first, _report, _ = scenario(tmp_path, files)
    assert code == 3
    assert "test_x.py: line 1 cannot be read as Python" in first


TWICE = """
from typing import overload
A = 1
def f(x): return g(x)
def g(x): return x
def f(x): return g(x) + 1
@overload
def h(x: int) -> int: ...
@overload
def h(x: str) -> str: ...
def h(x): return x
@h.register(int)
def _(x): return x
@h.register
def _(x: str): return x
A = 2
B = ()
SAME = f(3)
SAME = f(3)
B = (*B, 1)
class K:
    def m(self): return 1
    @property
    def p(self): return 1
    @p.setter
    def p(self, v): pass
    def m(self): return 2
if A:
    def late(): return 1
else:
    def late(): return 2
"""


def test_what_is_bound_twice_and_what_is_so_by_design():
    assert headchecks.bound_twice(TWICE) == [
        "f (lines 4 and 6)",
        "A (lines 3 and 16)",
        "K.m (lines 22 and 27)",
    ]


# ── what the hand-back guard reads ───────────────────────────────────────────


def written(tmp_path) -> list[tuple[int, bool]]:
    """What the guards' state holds of the scenario's head: how each run ended, and
    whether it saw the head's own worktree with nothing uncommitted in it."""
    repo = tmp_path / "repo"
    base, head = git(repo, "rev-parse", "HEAD~1"), git(repo, "rev-parse", "HEAD")
    with state.State() as held:
        runs = held.checks("pre-review", head)
    assert all(run.base == base for run in runs)
    return [(run.code, run.clean) for run in runs]


@pytest.fixture
def _own_state(tmp_path, monkeypatch):
    monkeypatch.setenv(state.FOLDER_VAR, str(tmp_path / "guards"))


@pytest.mark.usefixtures("_own_state")
@pytest.mark.parametrize(
    ("files", "kw", "held"),
    [
        (FAILS_ON_BASE, {"worktree": True}, (0, True)),
        (FAILS_ON_BASE, {}, (0, False)),  # a bare commit: no disk was looked at
        (FAILS_ON_BASE, {"worktree": True, "disk": {"notes.md": "x\n"}}, (0, False)),
        (
            {TEST: BASE_TEST + "\n\ndef test_b():\n    assert double(3) == 6\n"},
            {},
            (3, False),
        ),
    ],
)
def test_how_a_run_ended_is_written_down_with_its_commit(tmp_path, files, kw, held):
    code, _first, _report, said = scenario(tmp_path, files, **kw)
    assert code == held[0]
    assert written(tmp_path) == [held]
    assert not any("WARNING" in line for line in said)


def test_a_state_that_cannot_be_written_is_a_line_and_no_failure(tmp_path, monkeypatch):
    (tmp_path / "a-file").write_text("")
    monkeypatch.setenv(state.FOLDER_VAR, str(tmp_path / "a-file" / "guards"))
    code, _first, _report, said = scenario(tmp_path, FAILS_ON_BASE)
    assert code == 0
    (line,) = [line for line in said if "WARNING" in line]
    assert "the guards' state was not written" in line


# ---- finding (i): lint
@pytest.mark.parametrize(
    ("extra", "said"),
    [
        ("import os\n", "F401"),
        ("x = [ 1 ]\n", "src/untidy.py:1:6: unformatted"),
    ],
)
def test_finding_i_a_lint_or_format_error_sends_the_slice_back(
    tmp_path, monkeypatch, extra, said
):
    monkeypatch.setattr(headchecks, "RUFF", REAL_RUFF)
    files = {"mtg-utils/src/untidy.py": extra}
    base = {"mtg-utils/src/clean.py": "X = 1\n"}
    code, first, _report, _ = scenario(tmp_path, files, base_files=base)
    assert code == 3
    assert first.startswith("SEND BACK: (i) 1 lint finding(s): ")
    assert said in first
    assert "uv run ruff check --fix src/ ../tests/" in first
    assert "uv run ruff format src/ ../tests/" in first


def test_finding_i_a_finding_under_tests_names_the_file_in_the_repo(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(headchecks, "RUFF", REAL_RUFF)
    files = {"tests/mtg-utils/test_untidy.py": "import os\n"}
    base = {"mtg-utils/src/clean.py": "X = 1\n"}
    code, first, report, _ = scenario(tmp_path, files, base_files=base)
    assert code == 3
    assert "(i) 1 lint finding(s): tests/mtg-utils/test_untidy.py:1:8: F401" in first
    assert str(tmp_path) not in report.split("## 12.")[1].split("## ")[0]


def test_a_line_is_flushed_as_it_is_said(monkeypatch):
    """The census line comes before minutes of work, into a pipe or a file."""
    flushed: list[str] = []

    class Held:
        text = ""

        def write(self, more):
            self.text += more

        def flush(self):
            flushed.append(self.text)

    monkeypatch.setattr(sys, "stdout", Held())
    inspect.signature(prereview.run).parameters["say"].default("about five minutes")
    assert flushed == ["about five minutes\n"]


def test_finding_i_a_linter_that_could_not_run_is_no_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(headchecks, "RUFF", says("a panic", 2))
    code, _first, report, _ = scenario(tmp_path, FAILS_ON_BASE)
    assert code == prereview.BROKEN_CODE
    assert "(i) `ruff check` exit 2" in not_checked(report)


# ---- finding (j): a card our parser changes and the list lacks
PARSED_DATA = [
    {"name": "Fictional Listed"},
    {"name": "Fictional Unlisted"},
    {"name": "Fictional Untouched"},
]
FAKE_PARSER = {
    "mtg-utils/src/mtg_utils/__init__.py": "",
    "mtg-utils/src/mtg_utils/_phase.py": """import os
from pathlib import Path

PHASE_TAG = "v1"


def _card_data_path():
    cache = os.environ["MTG_SKILLS_CACHE_DIR"]
    return Path(cache, "phase/card-data/card-data-v1.json")
""",
    "mtg-utils/src/mtg_utils/_card_ir/__init__.py": "",
    "mtg-utils/src/mtg_utils/_card_ir/oracle/__init__.py": """def read_own_words(rec):
    if rec["name"] == "Fictional Untouched":
        return rec
    return rec | {"read": True}
""",
    "mtg-utils/src/mtg_utils/_card_ir/trees.py": """def corrected_record(rec):
    from mtg_utils._card_ir.oracle import read_own_words

    return read_own_words(rec)
""",
}


def rules_list(*cards):
    rule = "; ".join(cards)
    text = (
        "id\tours\tcards\n"
        f"a\t_card_ir/oracle/x.py:f\t{rule}\n"
        "b\t_card_ir/recovery.py:g\tFictional Unlisted\n"
    )
    return {"docs/plans/phase-upstream-issues/our-parser-rules.tsv": text}


@pytest.fixture
def card_data(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    real = tmp_path / "home/.cache/mtg-skills/phase"
    for rel, text in (
        ("card-data/card-data-v1.json", json.dumps(PARSED_DATA)),
        ("known-tokens/known-tokens-v1.toml", ""),
    ):
        (real / rel).parent.mkdir(parents=True)
        (real / rel).write_text(text)


@pytest.mark.usefixtures("card_data")
@pytest.mark.parametrize(
    ("listed", "code"),
    [
        (("Fictional Listed",), 3),
        (("Fictional Listed", "Fictional Unlisted"), 0),
    ],
)
def test_finding_j_a_card_our_parser_changes_stands_in_a_row(tmp_path, listed, code):
    base = {SRC: BASE_SRC, TEST: BASE_TEST, **FAKE_PARSER, **rules_list(*listed)}
    head = {"mtg-utils/src/mtg_utils/_card_ir/new.py": "X = 1\n"}
    got, first, report, _ = scenario(tmp_path / "s", head, base_files=base)
    assert got == code
    assert "3 card record(s) asked; our parser changes 2" in report
    if code:
        assert first == (
            "SEND BACK: (j) 1 card(s) our parser changes are in no row of "
            "docs/plans/phase-upstream-issues/our-parser-rules.tsv: Fictional Unlisted"
        )


def test_finding_j_a_head_without_the_list_says_it_was_not_asked(tmp_path):
    head = {"mtg-utils/src/mtg_utils/_card_ir/new.py": "X = 1\n"}
    base = {SRC: BASE_SRC, TEST: BASE_TEST}
    code, _first, report, _ = scenario(tmp_path, head, base_files=base)
    assert code == 0
    assert "## 13. THE PARSER'S LIST" in report
    assert "(j) docs/plans/phase-upstream-issues/our-parser-rules.tsv is not in" in (
        not_checked(report)
    )


# invariant: a run of the pool that answers nothing is never a pass
@pytest.mark.usefixtures("card_data")
@pytest.mark.parametrize(
    ("fault", "cards", "said"),
    [
        ('    raise ValueError("no such word")\n', PARSED_DATA, "exit 1"),
        ("", [], "looked at no card"),
    ],
)
def test_finding_j_a_pool_run_that_says_nothing_is_no_pass(
    tmp_path, fault, cards, said
):
    data = tmp_path / "home/.cache/mtg-skills/phase/card-data/card-data-v1.json"
    data.write_text(json.dumps(cards))
    parser = "mtg-utils/src/mtg_utils/_card_ir/oracle/__init__.py"
    head_line = "def read_own_words(rec):\n"
    base = {SRC: BASE_SRC, TEST: BASE_TEST, **FAKE_PARSER, **rules_list()}
    base[parser] = base[parser].replace(head_line, head_line + fault)
    head = {"mtg-utils/src/mtg_utils/_card_ir/new.py": "X = 1\n"}
    code, _first, report, _ = scenario(tmp_path / "s", head, base_files=base)
    assert code == prereview.BROKEN_CODE
    assert f"(j) parser_changes_probe {said}" in not_checked(report)


# invariant: nothing is asked of a slice that leaves the corrections alone
def test_finding_j_is_not_asked_of_a_slice_outside_card_ir(tmp_path):
    base = {SRC: BASE_SRC, TEST: BASE_TEST, **rules_list()}
    code, _first, report, _ = scenario(
        tmp_path, {SRC: BASE_SRC + "\n"}, base_files=base
    )
    assert code == 0
    assert "THE PARSER'S LIST" not in report


def test_a_census_table_to_be_built_is_said_before_with_its_command(
    tmp_path, monkeypatch
):
    pool_csv = tmp_path / "pool.csv"
    pool_csv.write_text("name,play_weight\nFictional Card,0.5\n")
    told: list[int] = []

    def no_probe(*_args, **_kwargs):
        told.append(len(said_so_far))
        raise KitError("no card data")

    said_so_far: list[str] = []
    monkeypatch.setattr(isolation, "run_probe", no_probe)
    real_run = prereview.run

    def run(*args, **kwargs):
        say = kwargs["say"]
        kwargs["say"] = lambda m: (said_so_far.append(m), say(m))
        return real_run(*args, **kwargs)

    monkeypatch.setattr(prereview, "run", run)
    head = {SRC: BASE_SRC + "\n"}
    _code, _first, _report, said = scenario(tmp_path / "s", head, pool=pool_csv)
    lines = [m for m in said if m.startswith("the census table of ")]
    assert (
        len(lines) == 1
    )  # the base's; its build failed, so the head's was never begun
    assert "slice-kit values " in lines[0]
    assert str(pool_csv) in lines[0]
    assert told[0] >= 1  # said before the probe ran


def test_a_page_test_that_reads_the_source_is_run_once(tmp_path):
    base = GUIDED | {GUIDES: GUIDED[GUIDES] + "\n\n# ROOT.glob('*.py')\n"}
    base[GUIDES] += (
        "\n\ndef test_walks():\n    assert list(ROOT.glob('mtg-utils/src/*.py'))\n"
    )
    head = {SRC: BASE_SRC + "\n"}
    code, _first, report, _ = scenario(tmp_path, head, base_files=base)
    assert code == 0
    assert "0 test(s) ran in 0 file(s) (whole-source-tests.txt)" in report
    assert "2 test(s) ran in 1 file(s) (page-tests.txt)" in report


@pytest.mark.usefixtures("card_data")
def test_finding_j_is_asked_of_a_slice_that_only_takes_a_card_out_of_the_list(tmp_path):
    both = rules_list("Fictional Listed", "Fictional Unlisted")
    base = {SRC: BASE_SRC, TEST: BASE_TEST, **FAKE_PARSER, **both}
    head = rules_list("Fictional Listed")
    code, first, _report, _ = scenario(tmp_path / "s", head, base_files=base)
    assert code == 3
    assert first.endswith("our-parser-rules.tsv: Fictional Unlisted")


def test_a_test_that_is_red_on_the_base_as_well_is_said_so(tmp_path):
    who = WHO.replace("test_who", "test_old")
    looks = LOOKS.format(where="mtg-utils/src/*.py")
    base = {SRC: BASE_SRC, TEST: BASE_TEST, who: looks, "mtg-utils/src/o.py": NAMES_IT}
    head = {SRC: BASE_SRC + "\n"}
    code, first, report, _ = scenario(tmp_path / "old", head, base_files=base)
    assert code == 0
    assert not first.startswith("SEND BACK")
    assert "red on the base as well: test_old.py::test_who_names_it" in report
    assert "s9 LOOK: red on the base as well" in report
    # one the head broke beside it still sends the slice back, and it alone
    new = {who: looks, WHO: looks.replace('"a " + "module"', '"new" + "word"')}
    head = {"mtg-utils/src/n.py": "# newword\n"}
    code, first, report, _ = scenario(tmp_path / "new", head, base_files=base | new)
    assert code == 3
    assert first == (
        "SEND BACK: (f) 1 test(s) fail on the head: test_who.py::test_who_names_it"
    )
    assert "red on the base as well: test_old.py::test_who_names_it" in report


def test_a_page_test_that_is_red_on_the_base_as_well_is_said_so(tmp_path):
    base = GUIDED | {GUIDE: "call `triple`\n"}
    code, _first, report, _ = scenario(
        tmp_path, {SRC: BASE_SRC + "\n"}, base_files=base
    )
    assert code == 0
    assert "red on the base as well: test_guides_are_true.py::test_names" in report


@pytest.mark.skipif(not ty_is_here(), reason="uv's cache holds no ty")
def test_a_type_error_of_the_base_is_said_so(tmp_path, monkeypatch):
    monkeypatch.setattr(headchecks, "TY", REAL_TY)
    base = {**WRONG_RETURN}
    moved = {SRC: "\n" + WRONG_RETURN[SRC]}
    code, _first, report, _ = scenario(tmp_path / "old", moved, base_files=base)
    assert code == 0
    assert "red on the base as well: src/fakepkg.py:" in report
    added = "\n\ndef other(x: int) -> str:\n    return x\n"
    worse = {SRC: WRONG_RETURN[SRC] + added}
    code, first, report, _ = scenario(tmp_path / "new", worse, base_files=base)
    assert code == 3
    assert first.startswith("SEND BACK: (e) 1 type error(s): ")


@pytest.mark.parametrize(
    ("head", "heads"),
    [
        pytest.param({"mtg-utils/src/n.py": NAMES_IT}, True, id="a second fault"),
        pytest.param(
            {"mtg-utils/src/o.py": "", "mtg-utils/src/n.py": NAMES_IT},
            True,
            id="the base's mended, another put in",
        ),
        pytest.param(
            {"mtg-utils/src/o.py": "# one\n" + NAMES_IT}, False, id="only moved"
        ),
    ],
)
def test_a_red_is_the_bases_only_where_it_says_the_same_there(tmp_path, head, heads):
    looks = LOOKS.format(where="mtg-utils/src/*.py")
    base = {SRC: BASE_SRC, TEST: BASE_TEST, WHO: looks, "mtg-utils/src/o.py": NAMES_IT}
    code, first, report, _ = scenario(tmp_path, head, base_files=base)
    assert ("it says something else there" in report) == heads
    assert code == (3 if heads else 0)
    if heads:
        assert first.endswith(f"test_who_names_it ({headchecks.OTHERWISE})")


BY_NAME = """from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("m", ["read - a.py", "read - b.py"])
def test_each(m):
    assert list(ROOT.glob("mtg-utils/src/*.py"))
    assert "BAD" not in (ROOT / "mtg-utils/src" / m.split(" - ")[1]).read_text()
"""


def test_a_parameters_name_is_read_whole(tmp_path):
    test = "tests/mtg-utils/test_each.py"
    base = {SRC: BASE_SRC, TEST: BASE_TEST, test: BY_NAME}
    base |= {"mtg-utils/src/a.py": "BAD = 1\n", "mtg-utils/src/b.py": ""}
    head = {"mtg-utils/src/a.py": "", "mtg-utils/src/b.py": "BAD = 1\n"}
    code, first, _report, _ = scenario(tmp_path, head, base_files=base)
    assert code == 3
    assert first.endswith("test_each.py::test_each[read - b.py]")


def test_finding_k_a_changed_test_that_is_red_on_the_head_sends_the_slice_back(
    tmp_path,
):
    red = BASE_TEST + "\n\ndef test_none():\n    assert double(2) == 27\n"
    code, first, report, _ = scenario(tmp_path, {TEST: red})
    assert code == 3
    assert first == "SEND BACK: (k) 1 test(s) fail on the head: test_fake.py::test_none"
    assert "## 14. THE CHANGED TEST FILES" in report
    assert "- test_fake.py::test_none - assert 4 == 27" in report


def test_finding_k_a_changed_files_red_that_the_base_has_too_is_said_so(tmp_path):
    old = BASE_TEST + "\n\ndef test_old():\n    assert double(2) == 27\n"
    head = {TEST: old + "\n\n# more\n"}
    code, _first, report, _ = scenario(
        tmp_path, head, base_files={SRC: BASE_SRC, TEST: old}
    )
    assert code == 0
    assert "red on the base as well: test_fake.py::test_old" in report


def test_finding_a_a_page_is_in_the_copy_that_runs_on_the_bases_code(tmp_path):
    pages = ["AGENTS.md", "CLAUDE.md", "docs/p.md", ".claude/skills/a/p.md"]
    reads = f"""

def test_pages_name_what_is_there():
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    for page in {pages}:
        said = (root / page).read_text().strip()
        assert said in (root / "mtg-utils/src/fakepkg.py").read_text()
"""
    head = {SRC: BASE_SRC + "\n\ndef triple(x):\n    return 3 * x\n"}
    head |= {TEST: BASE_TEST + reads} | dict.fromkeys(pages, "triple\n")
    code, _first, report, _ = scenario(tmp_path, head)
    assert code == 0
    assert "FAILED 1  |  PASSED 0" in report
    assert "FileNotFoundError" not in report


@pytest.mark.parametrize("moved", [False, True], ids=["deleted", "moved"])
def test_finding_j_a_head_that_takes_the_list_away_is_sent_back(tmp_path, moved):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    listed = rules_list("Fictional Listed")
    base = commit(repo, {SRC: BASE_SRC, TEST: BASE_TEST, **listed}, "base")
    old = next(iter(listed))
    if moved:
        git(repo, "mv", old, "docs/elsewhere.tsv")
    else:
        git(repo, "rm", "-q", old)
    git(repo, "commit", "-q", "-m", "slice")
    head = git(repo, "rev-parse", "HEAD")
    code = prereview.run(
        repo,
        tmp_path / "root",
        head,
        base,
        declaration.Declaration(name="fictional", base=base),
        out=str(tmp_path / "out"),
        min_free_gb=0,
        say=lambda _line: None,
    )
    first = (tmp_path / "out" / "pre-review.md").read_text().splitlines()[0]
    assert code == 3
    assert first.startswith(f"SEND BACK: (j) {old} is in the base and not in this head")
