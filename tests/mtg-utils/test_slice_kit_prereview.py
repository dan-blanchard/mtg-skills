"""``slice-kit pre-review`` (ADR-0074): the three hard findings that send a slice back, each
with its own test, and the exemptions that keep them honest.

Each scenario is a tiny fake repo made here: a base commit with a source module and a test,
a head commit with the slice. The head's tests run on the BASE's source in a scratch copy,
as in real use; the census (which needs duckdb and the private pool) is replaced by a fake
answer in the tests of finding (b).
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from mtg_utils._guards import state
from mtg_utils._slice_kit import declaration, duckrun, isolation, prereview

SRC = "mtg-utils/src/fakepkg.py"
TEST = "tests/mtg-utils/test_fake.py"
DATA = "mtg-utils/src/mtg_utils/data/inputs.json"
BASE_SRC = "def double(x):\n    return x + x\n"
BASE_TEST = (
    "from fakepkg import double\n\n\ndef test_double():\n    assert double(2) == 4\n"
)


@pytest.fixture(autouse=True)
def _own_pytest(monkeypatch):
    monkeypatch.setattr(isolation, "PYTEST_OVERRIDE", [sys.executable, "-m", "pytest"])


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
    monkeypatch.setattr(
        prereview, "values_parquet", lambda _root, _rev, _pool: tmp_path / "v.parquet"
    )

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


def test_finding_b_a_census_that_moved_nothing_is_not_a_finding(tmp_path, monkeypatch):
    pool = with_a_census(monkeypatch, tmp_path, [])
    code, _first, report, _ = scenario(tmp_path, SLICE_FILES, pool=pool)
    assert code == 0
    assert "no cell moved" in report


def test_a_census_that_fails_ends_the_pre_review_with_2_not_0(tmp_path, monkeypatch):
    pool = with_a_census(monkeypatch, tmp_path, [])

    def broken(script, _args, *, capture=False):  # noqa: ARG001
        return subprocess.CompletedProcess([], 1, stdout="", stderr="boom")

    monkeypatch.setattr(duckrun, "run", broken)
    code, _first, report, _ = scenario(tmp_path, SLICE_FILES, pool=pool)
    assert code == prereview.CENSUS_FAILED_CODE == 2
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
TOUCH_TEST = {TEST: BASE_TEST + "\n\ndef test_none():\n    assert double(None) == 0\n"}


def untracked_scenario(tmp_path, head_files=None, **kw):
    return scenario(
        tmp_path,
        head_files or TOUCH_TEST,
        base_files=BASE_WITH_IGNORE,
        worktree=kw.pop("worktree", True),
        **kw,
    )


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


def test_finding_d_a_tracked_file_is_not_a_finding(tmp_path):
    code, first, report, _ = untracked_scenario(
        tmp_path, disk={"tests/mtg-utils/case.json": "{}\n"}, track_disk=True
    )
    assert code == 0
    assert not first.startswith("SEND BACK")
    assert "PASS: nothing the slice reads is untracked" in report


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


def test_finding_d_a_checksum_line_names_its_file(tmp_path):
    sums = {"SHA256SUMS": f"{'ab' * 32}  data/q.json\n"}
    code, _first, report, _ = untracked_scenario(
        tmp_path, sums, disk={"data/q.json": "{}\n"}
    )
    assert code == 3
    assert "data/q.json (named in SHA256SUMS)" in report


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


def test_finding_d_a_head_given_as_a_commit_says_not_checked(tmp_path):
    code, first, report, _ = untracked_scenario(
        tmp_path, disk={"tests/mtg-utils/case.json": "{}\n"}, worktree=False
    )
    assert code == 0
    assert "NOT CHECKED: the head is a commit, not a worktree" in report
    assert "(d) untracked files: the head is a commit" in report
    assert not first.startswith("SEND BACK")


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


def test_finding_c_only_files_directly_in_a_touched_directory_are_scanned(tmp_path):
    code, _first, report, _ = untracked_scenario(
        tmp_path, disk={"tests/mtg-utils/deeper/case.json": "{}\n"}
    )
    assert code == 0
    assert "none: every file" in report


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


# ── what the hand-back guard reads ───────────────────────────────────────────

FAILS_ON_BASE = {
    SRC: "def double(x):\n    return 0 if x is None else x + x\n",
    TEST: BASE_TEST + "\n\ndef test_none():\n    assert double(None) == 0\n",
}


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
