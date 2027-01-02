"""``slice-kit`` (ADR-0074): the everyday tools of a slice, in the proof kit's test style.

No network, no real cache, no card data: tmp roots, tiny fake repos made here (``git init``
in tmp), fake values files, a fake transcript, a fake gate JSON. The probes that need real
card data and the private pool (``card``, ``values``, ``sample``, ``tune-diff``,
``measure template``) get an argument-and-refusal test only. Tests that need duckdb skip
without it (it is not this package's dependency; ``uv run --with duckdb --with pyarrow
--with polars pytest`` includes them), as the proof kit's do.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from mtg_utils import slice_kit
from mtg_utils._slice_kit import (
    card,
    census,
    declaration,
    duckrun,
    isolation,
    mergetext,
    mutate,
    pool,
    rebase,
    repin,
    roots,
    tokens,
    tune_diff,
    values,
)
from mtg_utils._slice_kit.measure import compare, lint_sql, scaffold
from mtg_utils._slice_kit.roots import KitError

REPO = Path(__file__).resolve().parents[2]
DUCKDIR = REPO / "mtg-utils/src/mtg_utils/_slice_kit/duck"
HAS_DUCKDB = importlib.util.find_spec("duckdb") is not None
needs_duckdb = pytest.mark.skipif(
    not HAS_DUCKDB,
    reason="duckdb is not this package's dependency (ADR-0072/0074); run with "
    "`uv run --with duckdb --with pyarrow --with polars pytest` to include this test",
)


@pytest.fixture(autouse=True)
def _own_pytest(monkeypatch):
    """The scratch copies' tests run under this interpreter, not under ``uv run``."""
    monkeypatch.setattr(isolation, "PYTEST_OVERRIDE", [sys.executable, "-m", "pytest"])
    monkeypatch.setattr(duckrun, "OVERRIDE", [sys.executable])
    for var in (
        roots.ROOT_ENV,
        roots.POOL_ENV,
        roots.FACTS_ENV,
        roots.TIDY_ENV,
    ):
        monkeypatch.delenv(var, raising=False)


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


def write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def make_repo(path: Path, files: dict[str, str]) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    return commit(path, files, "base")


def commit(path: Path, files: dict[str, str], msg: str) -> Path:
    write(path, files)
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", msg)
    return path


def sha(path: Path, rev: str = "HEAD") -> str:
    return git(path, "rev-parse", rev)


# ------------------------------------------------------------------ roots and refusals
def test_the_work_root_has_a_default_and_is_refused_in_a_worktree_and_the_real_cache(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("HOME", str(tmp_path / "me"))
    default = tmp_path / "me" / "mtg-skills-work" / "slice-kit"
    assert roots.slice_kit_root(None) == default.resolve()
    assert not default.exists()  # not made here
    repo = make_repo(tmp_path / "repo", {"a.txt": "x"})
    with pytest.raises(KitError, match="git worktree"):
        roots.slice_kit_root(repo / "work")
    home = tmp_path / "home"
    (home / ".cache" / "mtg-skills").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    with pytest.raises(KitError, match="REFUSED"):
        roots.slice_kit_root(home / ".cache" / "mtg-skills" / "slice-kit")
    with pytest.raises(KitError, match="REFUSED"):
        roots.slice_kit_root(home)  # a root that HOLDS the real cache
    good = tmp_path / "elsewhere" / "root"
    assert roots.slice_kit_root(good) == good.resolve()
    monkeypatch.setenv(roots.ROOT_ENV, str(good))
    assert roots.slice_kit_root(None) == good.resolve()


def test_each_private_path_names_its_variable_when_missing(tmp_path, monkeypatch):
    with pytest.raises(KitError, match=roots.POOL_ENV):
        roots.played_pool(None)
    with pytest.raises(KitError, match="not a file"):
        roots.played_pool(tmp_path / "nope.parquet")
    with pytest.raises(KitError, match=roots.FACTS_ENV):
        roots.replay_facts()
    with pytest.raises(KitError, match=roots.TIDY_ENV):
        roots.replay_tidy()
    (tmp_path / "tidy").mkdir()
    monkeypatch.setenv(roots.TIDY_ENV, str(tmp_path / "tidy"))
    with pytest.raises(KitError, match=r"replay_tidy\.py"):
        roots.replay_tidy()


def test_the_command_says_which_variable_is_missing_in_one_line(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("HOME", str(tmp_path))  # the default work root
    with pytest.raises(SystemExit) as exc:
        slice_kit.main(["values", "HEAD"])
    assert exc.value.code == 2
    err = capsys.readouterr().err.strip()
    assert err.count("\n") == 0
    assert roots.POOL_ENV in err


def test_card_values_and_sample_check_their_arguments_before_any_run(
    tmp_path, monkeypatch, capsys
):
    root = tmp_path / "root"
    monkeypatch.setenv(roots.ROOT_ENV, str(root))
    # no played pool: a one-line refusal naming the variable
    for argv in (
        ["values", "HEAD"],
        ["sample", "HEAD", "--word", "partly"],
    ):
        with pytest.raises(SystemExit) as exc:
            slice_kit.main(argv)
        assert exc.value.code == 2
        assert roots.POOL_ENV in capsys.readouterr().err
    pool_csv = tmp_path / "pool.csv"
    pool_csv.write_text("name,play_weight\nFictional Card,0.5\n")
    monkeypatch.setenv(roots.POOL_ENV, str(pool_csv))
    # sample needs a word or a family, and a finished baseline
    with pytest.raises(KitError, match="--word or --family"):
        card.sample(
            root,
            REPO,
            "HEAD",
            pool_file=pool_csv,
            baseline=tmp_path,
            word=None,
            family=None,
            n=1,
            seed=1,
            board="limited",
        )
    with pytest.raises(KitError, match="no finished baseline"):
        card.newest_baseline(tmp_path / "baselines")
    done = tmp_path / "baselines" / "old"
    done.mkdir(parents=True)
    (done / "DONE").write_text("")
    with pytest.raises(KitError, match="no finished baseline"):
        card.newest_baseline(tmp_path / "baselines")  # DONE but no coverage rows
    (done / "coverage.jsonl.gz").write_bytes(b"")
    assert card.newest_baseline(tmp_path / "baselines") == done
    # a worktree with uncommitted edits in mtg-utils/src is refused by values
    wt = make_repo(tmp_path / "wt", {"mtg-utils/src/m.py": "x = 1\n"})
    (wt / "mtg-utils/src/m.py").write_text("x = 2\n")
    with pytest.raises(KitError, match="uncommitted edits"):
        values.build(root, REPO, str(wt), pool_file=pool_csv)
    assert pool.weights(pool_csv) == {"Fictional Card": 0.5}


def test_the_parser_takes_every_subcommand_it_documents():
    p = slice_kit.parser()
    for argv in (
        ["init", "n", "--base", "b", "--outputs", "o"],
        ["card", "HEAD", "A", "B", "--board", "brawl", "--family", "boost"],
        ["sample", "HEAD", "--family", "boost", "--n", "3", "--seed", "9"],
        ["values", "HEAD", "--all", "--limit", "5"],
        ["census", "A", "B", "--family", "boost", "--played"],
        ["census", "--dumps", "A", "B", "--played"],
        ["mutate", "HEAD", "--sed", "s/a/b/", "--file", "f", "--tests", "-k x"],
        ["pre-review", "HEAD", "BASE", "--slice", "s.toml", "--sample", "5"],
        ["repin", "wt", "--marker", "m", "--only", "t.py", "--dry-run"],
        ["tune-diff", "A", "B", "deck.json", "--medium", "paper", "--budget", "50"],
        ["rebase", "wt", "pat", "--no-checks"],
        ["keep-both", "f"],
        ["tokens", "dir", "--slice", "s", "--log", "t.tsv"],
        ["merge-text", "g.json", "s.toml", "--date", "2026-12-18"],
        ["merge", "H", "out", "slice/x", "--remove", "old", "--main", "m"],
        ["measure", "template", "o.py"],
        ["measure", "twice", "s.py", "--sets", "A,B"],
        ["measure", "compare", "a.json", "b.json", "--ignore", "k"],
        ["measure", "lint-sql", "s.py"],
    ):
        assert p.parse_args(argv).func is not None, argv


def test_tune_diff_refuses_without_the_scoring_cache_or_a_commit(tmp_path):
    scoring = tmp_path / "scoring"
    scoring.mkdir()
    deck = tmp_path / "deck.json"
    deck.write_text("{}")
    with pytest.raises(SystemExit, match="no private cache"):
        tune_diff.tune_diff(
            REPO,
            tmp_path / "root",
            "HEAD",
            "HEAD",
            str(deck),
            scoring_root=str(scoring),
        )


def test_measure_template_is_copied_once_and_imports_the_scaffold_from_the_checkout(
    tmp_path, capsys
):
    out = tmp_path / "m.py"
    with pytest.raises(SystemExit) as first:
        slice_kit.main(["measure", "template", str(out)])
    assert first.value.code == 0
    text = out.read_text()
    assert "from mtg_utils._slice_kit.measure import scaffold as sc" in text
    assert "sys.path.insert" not in text
    assert "/Users/" not in text
    assert text.startswith("# /// script")
    capsys.readouterr()
    with pytest.raises(SystemExit) as again:  # never overwrites
        slice_kit.main(["measure", "template", str(out)])
    assert again.value.code == 2
    assert "REFUSED" in capsys.readouterr().err


# ------------------------------------------------------------------ isolation
def test_a_probe_runs_in_a_closed_environment_on_a_scratch_copy(tmp_path):
    repo = make_repo(tmp_path / "repo", {"mtg-utils/src/m.py": "x = 1\n"})
    root = tmp_path / "root"
    with isolation.tree(repo, "HEAD", root) as t:
        assert (t / "mtg-utils/src/m.py").read_text() == "x = 1\n"
        assert t.parent == root / "scratch"
        kept = t
    assert not kept.exists()
    with isolation.empty_home(root) as home:
        e = isolation.env(home, home / "cache", source=kept, probe=True)
    assert e["HOME"] == str(home)
    assert e["MTG_SKILLS_CACHE_DIR"] == str(home / "cache")
    assert e["HTTPS_PROXY"].endswith(":9")
    assert e["http_proxy"].endswith(":9")
    assert e["PYTHONPATH"] == str(kept / "mtg-utils/src")
    assert e["MTG_SKILLS_TREE_STORE"] == "none"
    assert e["UV_CACHE_DIR"] == isolation.uv_cache()
    with pytest.raises(KitError), isolation.tree(repo, "no-such-rev", root):
        pass


# ------------------------------------------------------------------ declaration
def test_the_declaration_is_written_once_and_read_back(tmp_path):
    path = declaration.init("fictional-slice", "abc1234", tmp_path / "out")
    assert path.read_text().startswith("# The slice's declaration")
    with pytest.raises(KitError, match="written once"):
        declaration.init("fictional-slice", "abc1234", tmp_path / "out")
    d = declaration.load(path)
    assert (d.name, d.base, d.moves, d.scored) == (
        "fictional-slice",
        "abc1234",
        (),
        False,
    )
    assert d.budgets == {"plan": 35, "build": 8, "review": 15, "fix": 8, "tool": 5}
    assert not d.declares("protection", "limited")  # empty means none


def test_moves_names_are_checked_against_the_census_family_names(tmp_path):
    p = tmp_path / "s.toml"
    p.write_text('name = "s"\nbase = "b"\nmoves = ["boosst", "removal"]\n')
    with pytest.raises(KitError, match=r"valid names:.*removal") as e:
        declaration.load(p)
    assert "boosst" in str(e.value)


def _fake_head(tmp_path):
    """A head whose registry holds a family main's does not (`zzmill`)."""
    links = (
        tmp_path / "head" / "mtg-utils" / "src" / "mtg_utils" / "_analysis" / "links"
    )
    for d in (links.parent.parent, links.parent, links):
        d.mkdir(parents=True, exist_ok=True)
        (d / "__init__.py").write_text("")
    (links / "families.py").write_text(
        "class F:\n    def __init__(s, name):\n        s.name = name\n        s.label = ''\n"
        "FAMILIES = [F('zzmill'), F('removal')]\nCARD_FAMILIES = []\n"
    )
    return tmp_path / "head"


def test_a_family_only_the_head_has_is_accepted_with_the_head_and_refused_without(
    tmp_path,
):
    head = _fake_head(tmp_path)
    p = tmp_path / "s.toml"
    p.write_text('name = "s"\nbase = "b"\nmoves = ["zzmill", "removal"]\n')
    with pytest.raises(KitError, match=r"pass the head") as e:
        declaration.load(p)
    assert "zzmill" in str(e.value)
    assert declaration.load(p, head=head).moves == ("zzmill", "removal")
    p.write_text('name = "s"\nbase = "b"\nmoves = ["zzmlil"]\n')  # misspelt
    with pytest.raises(KitError, match="zzmlil"):
        declaration.load(p)
    with pytest.raises(KitError, match="zzmlil"):
        declaration.load(p, head=head)


def test_leave_is_an_alias_of_removal_with_a_note(tmp_path, capsys):
    p = tmp_path / "s.toml"
    p.write_text('name = "s"\nbase = "b"\nmoves = ["leave", "leave/brawl"]\n')
    d = declaration.load(p)
    assert d.moves == ("removal", "removal/brawl")
    assert d.declares("removal", "limited")
    assert "read as 'removal'" in capsys.readouterr().out


def test_a_declaration_names_families_and_boards_it_moves(tmp_path):
    p = tmp_path / "s.toml"
    p.write_text(
        'name = "s"\nbase = "b"\nmoves = ["boost", "protection/limited"]\n'
        "scored = true\n[budgets]\nreview = 12\n"
    )
    d = declaration.load(p)
    assert d.scored
    assert d.budgets["review"] == 12
    assert d.budgets["plan"] == 35
    assert d.declares("boosts", "commander")  # a name part, any board
    assert d.declares("protection", "limited")
    assert not d.declares("protection", "brawl")
    assert not d.declares("life", "limited")


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ('name = "s"\n', "base"),
        ('name = "s"\nbase = "b"\nbogus = 1\n', "unknown key"),
        ('name = "s"\nbase = "b"\nmoves = "x"\n', "list of strings"),
        ('name = "s"\nbase = "b"\nmoves = [""]\n', "names no family"),
        ('name = "s"\nbase = "b"\nmoves = ["boosts", "  "]\n', "names no family"),
        ('name = "s"\nbase = "b"\nmoves = ["/brawl"]\n', "names no family"),
        ('name = "s"\nbase = "b"\nscored = 1\n', "true or false"),
        ('name = "s"\nbase = "b"\n[budgets]\nreviewer = 3\n', "budgets"),
        ('name = "s"\nbase = "b"\n[budgets]\nplan = -1\n', "positive"),
        ("name = ", "not valid TOML"),
    ],
)
def test_a_bad_declaration_is_refused(tmp_path, text, why):
    p = tmp_path / "s.toml"
    p.write_text(text)
    with pytest.raises(KitError, match=why):
        declaration.load(p)


# ------------------------------------------------------------------ keep-both and rebase
def test_keep_both_keeps_every_side_of_every_block():
    text = (
        "top\n<<<<<<< HEAD\n- ours one\n=======\n- theirs one\n>>>>>>> abc (msg)\n"
        "middle\n<<<<<<< HEAD\n- ours two\n=======\n- theirs two\n>>>>>>> abc (msg)\nend\n"
    )
    new, n = rebase.keep_both(text)
    assert n == 2
    assert (
        new == "top\n- ours one\n- theirs one\nmiddle\n- ours two\n- theirs two\nend\n"
    )
    assert rebase.keep_both("no conflict\n") == ("no conflict\n", 0)


BACKLOG = "# Backlog\n\n## Open\n\n- **first** entry\n"


def test_a_backlog_only_conflict_keeps_both_entries_and_other_conflicts_stop(tmp_path):
    repo = make_repo(
        tmp_path / "repo",
        {"docs/plans/backlog.md": BACKLOG, "other.txt": "one\n"},
    )
    git(repo, "checkout", "-q", "-b", "slice")
    commit(repo, {"docs/plans/backlog.md": BACKLOG + "- **slice** entry\n"}, "slice")
    git(repo, "checkout", "-q", "main")
    commit(
        repo, {"docs/plans/backlog.md": BACKLOG + "- **main** entry\n"}, "main moved"
    )
    git(repo, "checkout", "-q", "slice")
    said: list[str] = []
    assert rebase.rebase(str(repo), checks=False, say=said.append) == 0
    text = (repo / "docs/plans/backlog.md").read_text()
    assert "- **slice** entry" in text
    assert "- **main** entry" in text
    assert "<<<<" not in text
    assert any("backlog conflict" in s for s in said)
    assert any(s.startswith("on main's tip") for s in said)
    assert sha(repo, "main") == git(repo, "merge-base", "HEAD", "main")

    # a conflict in another file stops with the list
    repo2 = make_repo(tmp_path / "repo2", {"other.txt": "one\n"})
    git(repo2, "checkout", "-q", "-b", "slice")
    commit(repo2, {"other.txt": "slice\n"}, "slice")
    git(repo2, "checkout", "-q", "main")
    commit(repo2, {"other.txt": "main\n"}, "main moved")
    git(repo2, "checkout", "-q", "slice")
    said = []
    assert rebase.rebase(str(repo2), checks=False, say=said.append) == 3
    assert any("conflicts beyond the backlog" in s for s in said)
    assert any("other.txt" in s for s in said)
    git(repo2, "rebase", "--abort")


def test_after_a_rebase_the_census_is_written_and_the_base_moved(tmp_path):
    decl = tmp_path / "slice.toml"
    decl.write_text('name = "s"\nbase = "old"\nmoves = ["boost"]\n')
    calls = []

    def fake(main, wt):
        calls.append((main, wt))
        return 0, "A x\nB y\ncells compared 3, differ 1\n\nfamily  n\nboost   1\n"

    said: list[str] = []
    assert (
        rebase.after_rebase("abc123def456789", tmp_path, decl, said.append, fake) == 0
    )
    assert calls == [("abc123def456789", tmp_path)]
    assert (tmp_path / "census-rebased.txt").read_text().startswith("A x")
    assert "boost   1" in said
    assert (
        decl.read_text() == 'name = "s"\nbase = "abc123def456789"\nmoves = ["boost"]\n'
    )


def test_a_failed_census_leaves_the_base_alone(tmp_path):
    decl = tmp_path / "slice.toml"
    decl.write_text('base = "old"\n')
    said: list[str] = []
    rc = rebase.after_rebase("new", tmp_path, decl, said.append, lambda _m, _w: (2, ""))
    assert rc == 5
    assert decl.read_text() == 'base = "old"\n'
    assert not (tmp_path / "census-rebased.txt").exists()


def test_rebase_without_checks_runs_no_census(tmp_path):
    repo = make_repo(tmp_path / "repo", {"other.txt": "one\n"})
    git(repo, "checkout", "-q", "-b", "slice")
    commit(repo, {"s.txt": "x\n"}, "slice")
    decl = tmp_path / "slice.toml"
    decl.write_text('base = "old"\n')

    def boom(_m, _w):
        raise AssertionError("no census without checks")

    assert (
        rebase.rebase(
            str(repo),
            checks=False,
            say=lambda _s: None,
            slice_toml=str(decl),
            run_census=boom,
        )
        == 0
    )
    assert decl.read_text() == 'base = "old"\n'


def test_a_dirty_worktree_is_not_rebased(tmp_path):
    repo = make_repo(tmp_path / "repo", {"a.txt": "a\n"})
    (repo / "a.txt").write_text("changed\n")
    said: list[str] = []
    assert rebase.rebase(str(repo), checks=False, say=said.append) == 2
    assert said == ["worktree not clean: stop"]


# ------------------------------------------------------------------ mutate
TINY_SRC = "def f():\n    return 1\n\n\ndef unused():\n    return 5\n"
TINY_TEST = (
    "from tiny import f\n\n\ndef test_f():\n    assert f() == 1\n\n\n"
    "def test_other():\n    assert True\n"
)
TINY = {
    "mtg-utils/src/tiny.py": TINY_SRC,
    "tests/mtg-utils/test_tiny.py": TINY_TEST,
    "tests/conftest.py": "",
    "tests/fixtures/x.json": "{}",
}


def test_a_mutation_a_test_catches_fails_and_one_it_misses_survives(tmp_path):
    repo = make_repo(tmp_path / "repo", TINY)
    root = tmp_path / "root"
    said: list[str] = []
    kw = {"say": said.append}
    rc = mutate.mutate(
        root,
        REPO,
        str(repo),
        tests="test_tiny.py",
        sed="s/return 1/return 2/",
        file="mtg-utils/src/tiny.py",
        **kw,
    )
    assert rc == 0
    assert "FAILED: tests/mtg-utils/test_tiny.py::test_f" in said
    assert not any("SURVIVED" in s for s in said)
    said.clear()
    mutate.mutate(
        root,
        REPO,
        str(repo),
        tests="test_tiny.py",
        sed="s/return 5/return 6/",
        file="mtg-utils/src/tiny.py",
        **kw,
    )
    assert "SURVIVED: no test failed" in said
    assert not any(s.startswith("FAILED") for s in said)
    assert not (root / "scratch").exists() or not list((root / "scratch").iterdir())


def test_a_test_failing_unmutated_is_marked_and_a_bad_request_is_refused(tmp_path):
    broken = dict(TINY)
    broken["tests/mtg-utils/test_tiny.py"] = TINY_TEST.replace("f() == 1", "f() == 99")
    repo = make_repo(tmp_path / "repo", broken)
    root = tmp_path / "root"
    said: list[str] = []
    mutate.mutate(
        root,
        REPO,
        str(repo),
        tests="-k test_f",
        sed="s/return 1/return 2/",
        file="mtg-utils/src/tiny.py",
        say=said.append,
    )
    assert any(s.startswith("FAILED (also fails unmutated)") for s in said)
    for kwargs in (
        {"tests": ""},
        {"tests": "test_tiny.py"},  # no change given
        {"tests": "test_tiny.py", "sed": "s/zzz/y/", "file": "mtg-utils/src/tiny.py"},
        {"tests": "test_tiny.py", "sed": "s/a/b/", "file": "mtg-utils/src/missing.py"},
    ):
        said.clear()
        assert mutate.mutate(root, REPO, str(repo), say=said.append, **kwargs) == 2
        assert said


def test_mutate_refuses_a_file_outside_the_scratch_copy_and_leaves_it_alone(tmp_path):
    repo = make_repo(tmp_path / "repo", TINY)
    outside = tmp_path / "escape" / "x.txt"
    outside.parent.mkdir()
    outside.write_text("ORIGINAL\n")
    before = outside.read_bytes()
    real = repo / "mtg-utils/src/tiny.py"
    real_before = real.read_bytes()
    for bad in (str(outside), "../../escape/x.txt", "mtg-utils/../../../escape/x.txt"):
        said: list[str] = []
        rc = mutate.mutate(
            tmp_path / "root",
            REPO,
            str(repo),
            tests="test_tiny.py",
            sed="s/ORIGINAL/MUTATED/",
            file=bad,
            say=said.append,
        )
        assert rc == 2
        assert len(said) == 1
        assert "REFUSED" in said[0]
        assert outside.read_bytes() == before
        assert real.read_bytes() == real_before


# ------------------------------------------------------------------ repin
REPIN_TESTS = """
import pytest


def value():
    return 3.14159265


def count():
    return 7


def scale(k):
    return {1: 1.0, 2: 4.0}[k]


def test_approx():
    assert value() == pytest.approx(3.1, rel=1e-3)


def test_exact():
    assert count() == 5


def test_range():
    assert 1.0 <= value() <= 2.0


def test_centred():
    assert 1.0 - 0.25 <= value() <= 1.0 + 0.25


@pytest.mark.parametrize(("n", "want"), [(1, 10.0), (2, 20.0)])
def test_rows(n, want):
    assert value() * n == pytest.approx(want, rel=1e-6)


@pytest.mark.parametrize(("want", "k"), [(1.0, 1), (1.0, 2)])
def test_shared_with_a_passing_case(want, k):
    assert scale(k) == pytest.approx(want)


def test_computed():
    assert value() == pytest.approx(2.0 * 1.5, rel=1e-6)


def _check():
    assert value() == 99.0


def test_helper():
    _check()


def test_passes():
    assert count() == 7
"""


def test_repin_rewrites_each_form_it_knows_and_lists_the_rest(tmp_path):
    wt = tmp_path / "wt"
    write(wt, {"mtg-utils/README": "", "tests/mtg-utils/test_vals.py": REPIN_TESTS})
    table = tmp_path / "t.tsv"
    said: list[str] = []
    rc = repin.repin(
        REPO,
        str(wt),
        "repinned: board input moved",
        only=("test_vals.py",),
        table=str(table),
        say=said.append,
    )
    assert rc == 0
    new = (wt / "tests/mtg-utils/test_vals.py").read_text()
    # approx keeps its tolerance and gets enough digits
    assert "pytest.approx(3.1416, rel=1e-3)  # repinned: board input moved" in new
    # an exact pin stays exact
    assert "assert count() == 7  # repinned: board input moved" in new
    # a two-sided range keeps its relative width (here 2x) around the new value
    m = re.search(r"assert ([\d.]+) <= value\(\) <= ([\d.]+)  # repinned", new)
    assert m
    lo, hi = float(m.group(1)), float(m.group(2))
    assert lo <= 3.14159265 <= hi
    assert hi / lo == pytest.approx(2.0, rel=1e-2)
    # a centred range keeps its width
    m = re.search(r"assert ([\d.]+) - 0\.25 <= value\(\) <= ([\d.]+) \+ 0\.25", new)
    assert m
    assert float(m.group(1)) == pytest.approx(3.14, abs=0.01)
    # parametrize rows: each row's own literal, in place
    assert re.search(r"\[\(1, 3\.14[\d]*\), \(2, 6\.28[\d]*\)\]", new)
    rows = table.read_text().splitlines()
    assert rows[0].split("\t")[:4] == ["file", "test", "line", "form"]
    forms = {r.split("\t")[3] for r in rows[1:] if not r.startswith("LISTED")}
    assert forms == {"approx", "exact", "range", "centred"}
    listed = {
        r.split("\t")[1]: r.split("\t")[-1] for r in rows if r.startswith("LISTED")
    }
    assert set(listed) == {
        "test_shared_with_a_passing_case[1.0-2]",
        "test_computed",
        "test_helper",
    }
    assert "shared" in listed["test_shared_with_a_passing_case[1.0-2]"]
    assert "expression" in listed["test_computed"]
    assert "helper" in listed["test_helper"]
    # the listed tests and the passing one are untouched
    assert "(1.0, 1), (1.0, 2)" in new
    assert "== 99.0" in new
    assert "2.0 * 1.5" in new


REPIN_XFAIL = """
import pytest


def count():
    return 7


@pytest.mark.xfail(reason="the row is a known fault")
def test_waits():
    assert count() == 5


def test_waits_inside():
    if count() != 5:
        pytest.xfail("said in the test")


@pytest.mark.parametrize(
    ("n", "want"), [(1, 6), pytest.param(2, 15, marks=pytest.mark.xfail)]
)
def test_rows(n, want):
    assert count() * n == pytest.approx(want)


@pytest.mark.xfail(raises=ValueError)
def test_fails_another_way():
    assert count() == 4
"""


def test_repin_leaves_a_pin_on_an_expected_failure_alone(tmp_path):
    """Today's value there is a known fault: written in, it would be called right."""
    wt = tmp_path / "wt"
    write(wt, {"mtg-utils/README": "", "tests/mtg-utils/test_vals.py": REPIN_XFAIL})
    table, said = tmp_path / "t.tsv", []
    repin.repin(
        REPO,
        str(wt),
        "m",
        only=("test_vals.py",),
        table=str(table),
        say=said.append,
    )
    new = (wt / "tests/mtg-utils/test_vals.py").read_text()
    assert "assert count() == 5\n" in new
    assert "[(1, 7), pytest.param(2, 15, marks=pytest.mark.xfail)]  # m" in new
    assert "assert count() == 7  # m" in new  # fails, and not as it was expected to
    (line,) = [ln for ln in said if ln.startswith("expected to fail (xfail)")]
    assert line.endswith("alone: test_rows[2-15], test_waits, test_waits_inside")
    assert "expected to fail: the row is a known fault" in table.read_text()


def test_repin_dry_run_writes_no_test_file(tmp_path):
    wt = tmp_path / "wt"
    write(wt, {"mtg-utils/README": "", "tests/mtg-utils/test_vals.py": REPIN_TESTS})
    repin.repin(
        REPO,
        str(wt),
        "m",
        only=("test_vals.py",),
        dry_run=True,
        table=str(tmp_path / "t.tsv"),
        say=lambda _m: None,
    )
    assert (wt / "tests/mtg-utils/test_vals.py").read_text() == REPIN_TESTS


def test_repin_runs_the_worktrees_own_code_not_the_kits(tmp_path):
    """Two tiny fake repos whose code returns different values: the repinned value is the
    worktree's, whichever checkout the kit runs from."""
    vals = """
from mtg_utils.fake_probe_value import V


def test_v():
    assert V == 1
"""
    table = tmp_path / "t.tsv"
    for tag, v in (("a", 7), ("b", 9)):
        wt = tmp_path / tag
        write(
            wt,
            {
                "mtg-utils/src/mtg_utils/__init__.py": "",
                "mtg-utils/src/mtg_utils/fake_probe_value.py": f"V = {v}\n",
                "tests/mtg-utils/test_own.py": vals,
            },
        )
        repin.repin(
            REPO,
            str(wt),
            "m",
            only=("test_own.py",),
            table=str(table),
            say=lambda _m: None,
        )
        assert f"assert V == {v}" in (wt / "tests/mtg-utils/test_own.py").read_text()


# ------------------------------------------------------------------ tokens
def transcript(
    path: Path, first: str, usages: list[tuple[str, int, int, int, int]]
) -> None:
    lines = [{"type": "user", "message": {"content": first}}]
    for i, (model, inp, cread, cwrite, out) in enumerate(usages):
        lines.append(
            {
                "type": "assistant",
                "message": {
                    "id": f"m{i}",
                    "model": model,
                    "usage": {
                        "input_tokens": inp,
                        "cache_read_input_tokens": cread,
                        "cache_creation_input_tokens": cwrite,
                        "output_tokens": out,
                    },
                },
            }
        )
        lines.append(lines[-1])  # a streamed message repeated: counted once
    path.write_text("\n".join(json.dumps(x) for x in lines) + "\n")


def fake_tasks(tmp_path: Path) -> Path:
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    transcript(
        tasks / "a111111111.output",
        "SLICE: demo  ROLE: build\nBuild it.",
        [
            ("claude-sonnet-5-5", 10, 0, 5_000_000, 100),
            ("claude-sonnet-5-5", 10, 4_000_000, 0, 200),
        ],
    )
    transcript(
        tasks / "a222222222.output",
        "SLICE: demo  ROLE: review\nReview it.",
        [("claude-opus-4-7", 5, 1_000_000, 0, 50)],
    )
    transcript(
        tasks / "a333333333.output",
        "SLICE: other  ROLE: build\nElse.",
        [("claude-sonnet-5-5", 1, 1, 1, 1)],
    )
    transcript(
        tasks / "a444444444.output",
        "Old style prompt mentioning demo work",
        [("claude-haiku-4", 3, 0, 0, 7)],
    )
    return tasks


def test_tokens_reads_each_agent_once_per_message_and_matches_by_first_line_or_regex(
    tmp_path,
):
    tasks = fake_tasks(tmp_path)
    rows = tokens.select(tokens.agents(tasks), slice_name="demo")
    assert [a.file[:10] for a in rows] == ["a111111111", "a222222222"]
    build = rows[0]
    assert (build.turns, build.largest, build.reads, build.out) == (
        2,
        5_000_010,
        9_000_020,
        300,
    )
    assert build.tag == ("demo", "build")
    by_regex = tokens.select(tokens.agents(tasks), match="old style")
    assert [a.file[:10] for a in by_regex] == ["a444444444"]
    both = tokens.select(tokens.agents(tasks), slice_name="demo", match="old style")
    assert len(both) == 3
    with pytest.raises(KitError, match="--slice"):
        tokens.select(tokens.agents(tasks))
    said: list[str] = []
    tokens.run(
        tasks, match=None, slice_name="demo", log=None, decl=None, say=said.append
    )
    assert said[0].startswith("agent     model")
    assert said[1].startswith("a11111111 sonnet-5-5")
    assert "9.0M" in said[1]
    assert "5000k" in said[1]
    assert said[3].startswith("reads by model:")


def test_tokens_logs_a_row_an_agent_and_a_line_a_role_against_the_budget(tmp_path):
    tasks = fake_tasks(tmp_path)
    decl_file = tmp_path / "slice.toml"
    decl_file.write_text(
        'name = "demo"\nbase = "b"\n[budgets]\nbuild = 8\nreview = 15\n'
    )
    decl = declaration.load(decl_file)
    log = tmp_path / "tokens.tsv"
    said: list[str] = []
    tokens.run(
        tasks, match=None, slice_name="demo", log=log, decl=decl, say=said.append
    )
    tokens.run(
        tasks, match=None, slice_name=None, log=log, decl=decl, say=said.append
    )  # slice from the declaration
    lines = log.read_text().splitlines()
    assert lines[0].split("\t") == list(tokens.LOG_COLUMNS)
    assert lines[1].split("\t") == [
        "demo",
        "build",
        "sonnet-5-5",
        "2",
        "5000010",
        "9000020",
        "300",
    ]
    assert len(lines) == 1 + 2 + 2  # a header once, then each run's two agents
    assert "build 9.0M of 8M: OVER" in said
    assert "review 1.0M of 15M" in said
    assert not any("TWICE OVER" in s for s in said)


def test_an_agent_past_twice_its_budget_is_named(tmp_path):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    transcript(
        tasks / "a555555555.output",
        "SLICE: s  ROLE: tool\nx",
        [("claude-sonnet-5-5", 11_000_000, 0, 0, 1)],
    )
    said: list[str] = []
    tokens.run(tasks, match=None, slice_name="s", log=None, decl=None, say=said.append)
    assert "tool 11.0M of 5M: OVER" in said
    assert any(s.strip().startswith("TWICE OVER: a55555555") for s in said)


# ------------------------------------------------------------------ merge-text
def fake_gate(**over) -> dict:
    gate = {
        "head": "abc123456",
        "ok": True,
        "exit": 0,
        "failed_step": None,
        "main": "def789012",
        "verdict": {
            "numbers": [
                "NUMBERS: 35447 cards, 850728 cells; cards moved per value: none"
            ],
            "lanes": ["LANES: 35447 cards; changed 0 []"],
            "verdict": [
                "VERDICT: nothing the tuner reads moved (no scoring run needed)"
            ],
            "verdict_line": "VERDICT: nothing the tuner reads moved (no scoring run needed)",
            "proof_valid": True,
            "tuner_read_moved": False,
        },
        "source_stamp": {"tree": "c33b210ceff57fea", "same": True},
        "coverage": {
            "columns": ["covered", "partly"],
            "headline": {
                "nonland, play-weighted": {"covered": "45.0%", "partly": "42.8%"}
            },
            "against": [
                "## Against the other dump",
                "- nonland: 3 cards changed class (0.10% of play weight); covered +3 (0.10%), -0 (0.00%)",
            ],
        },
        "ci": {
            "passed": [17819, 10],
            "failed": [],
            "tests_failed": [],
            "suites_done": 9,
            "bad_lines": [],
        },
    }
    gate.update(over)
    return gate


def test_merge_text_prints_the_section_and_the_index_line_and_writes_nothing(tmp_path):
    gate = tmp_path / "gate-abc123456.json"
    gate.write_text(json.dumps(fake_gate()))
    decl_file = tmp_path / "slice.toml"
    decl_file.write_text(
        'name = "s"\nbase = "b"\namendment = "docs/adr/0070/2026-12-18-the-fictional-links.md"\n'
        'adr_title = "the fictional links"\n'
    )
    before = sorted(tmp_path.iterdir())
    text = mergetext.render(gate, declaration.load(decl_file), date="2026-12-18")
    assert sorted(tmp_path.iterdir()) == before
    assert "### Merged (2026-12-18)" in text
    assert (
        "merge gate on `abc123456` (on main `def789012`) passed: VERDICT: nothing the tuner reads moved"
        in text
    )
    assert "  - NUMBERS: 35447 cards" in text
    assert "  - LANES: 35447 cards" in text
    assert "9 suites done, 17829 tests passed (17819, 10); none failed." in text
    assert "nonland, play-weighted: covered 45.0%, partly 42.8%" in text
    assert "covered +3 (0.10%)" in text
    assert "Unscored: nothing the tuner reads moved" in text
    assert text.rstrip().endswith(
        "- 2026-12-18: [the fictional links](0070/2026-12-18-the-fictional-links.md)"
    )
    # through the command, which prints
    assert slice_kit.parser().parse_args(["merge-text", str(gate), str(decl_file)])


def test_merge_text_flags_a_failed_gate_a_scored_slice_and_an_unscored_move(tmp_path):
    decl_file = tmp_path / "slice.toml"
    decl_file.write_text(
        'name = "s"\nbase = "b"\nscored = true\namendment = "docs/adr/0070/x.md"\nadr_title = "t"\n'
    )
    scored = declaration.load(decl_file)
    gate = tmp_path / "g.json"
    gate.write_text(
        json.dumps(
            fake_gate(
                ok=False,
                exit=1,
                failed_step="ci",
                ci={
                    "passed": [5],
                    "failed": ["uv run pytest FAILED (exit 1)"],
                    "tests_failed": [2],
                    "suites_done": 3,
                    "bad_lines": [],
                },
            )
        )
    )
    text = mergetext.render(gate, scored, date="2026-12-18")
    assert "did NOT pass (exit 1, step ci)" in text
    assert "FAILED: uv run pytest FAILED (exit 1); 2 test(s) failed" in text
    assert "The slice is SCORED" in text
    moved = fake_gate()
    moved["verdict"]["tuner_read_moved"] = True
    gate.write_text(json.dumps(moved))
    decl_file.write_text(
        decl_file.read_text().replace("scored = true", "scored = false")
    )
    unscored = declaration.load(decl_file)
    assert "WARNING: the slice is declared unscored" in mergetext.render(
        gate, unscored, date="2026-12-18"
    )
    gate.write_text("{}")
    with pytest.raises(KitError, match="no gate JSON"):
        mergetext.render(gate, unscored)
    with pytest.raises(KitError, match="amendment"):
        mergetext.index_line(
            declaration.Declaration(name="s", base="b"), date="2026-12-18"
        )


# ------------------------------------------------------------------ the measurement scaffold
def test_measure_compare_counts_numeric_leaves_and_lists_the_rest(tmp_path):
    old, new = tmp_path / "o.json", tmp_path / "n.json"
    old.write_text(
        json.dumps(
            {
                "a": {"rate": 1.0, "n": 10, "skip": 5},
                "tag": "x",
                "gone": 1,
                "xs": [1.0, 2.0],
            }
        )
    )
    new.write_text(
        json.dumps(
            {
                "a": {"rate": 1.5, "n": 10, "skip": 99},
                "tag": "y",
                "new": 1,
                "xs": [1.0, 2.0000000001],
            }
        )
    )
    out: list[str] = []
    compare.compare(old, new, 1e-9, ["skip"], say=out.append)
    assert out[0] == "numeric leaves compared: 4; differing beyond rtol 1e-09: 1"
    assert out[1].startswith("  rel 0.333  a/rate: 1.0 -> 1.5")
    assert "non-numeric leaves that differ: 1" in out
    assert "  tag: 'x' -> 'y'" in out
    assert "leaves on one side only: 2" in out
    assert "  old only: gone" in out
    assert "  new only: new" in out


def test_measure_lint_sql_flags_arithmetic_on_a_narrow_integer(tmp_path):
    script = tmp_path / "m.py"
    script.write_text(
        'idx = (pl.col("a").cast(pl.Int8) * pl.col("b").cast(pl.Int8)).cast(pl.Int64)\n'
        "q = 'SELECT a::TINYINT + b::TINYINT AS i FROM t'\n"
        'flag = pl.col("a").cast(pl.Int16)\n'
        "q2 = 'SELECT a::SMALLINT AS i FROM t'\n"
        'ok = (pl.col("a").cast(pl.Int64) * pl.col("b").cast(pl.Int64))\n'
        "q3 = 'SELECT a::BIGINT + b::INTEGER AS i FROM t'\n"
    )
    out: list[str] = []
    lint_sql.lint(str(script), say=out.append)
    hits = {int(x.split(":")[1]): x for x in out if "narrow" in x}
    assert set(hits) == {1, 2, 3, 4}
    assert "overflows" in hits[1]
    assert "overflows" in hits[2]
    assert "LOOK" in hits[3]
    assert "LOOK" in hits[4]
    assert "PATTERN" in hits[1]


def test_measure_lint_sql_points_at_unordered_picks_and_float_sums(tmp_path):
    script = tmp_path / "m.py"
    script.write_text(
        "q1 = 'SELECT any_value(x) FROM t'\n"
        "q2 = 'SELECT first(x) FROM t'\n"
        "q3 = 'SELECT * FROM t LIMIT 3'\n"
        "q4 = 'SELECT * FROM t ORDER BY x LIMIT 3'\n"
        "q5 = 'SELECT sum(w) FROM t'\n"
        "q6 = 'SELECT sum(w::DECIMAL(38,18)) FROM t'\n"
        "q7 = 'SELECT row_number() OVER (ORDER BY a) FROM t'\n"
        "q8 = 'SELECT DISTINCT ON (a) a FROM t'\n"
    )
    out: list[str] = []
    n = lint_sql.lint(str(script), say=out.append)
    flagged = {int(ln.split(":")[1]) for ln in out if ln.startswith(str(script))}
    assert flagged == {1, 2, 3, 5, 7, 8}
    assert n == 6
    assert out[-1] == "6 pointer(s)"


def test_the_scaffold_sums_exactly_stops_on_a_missing_variable_and_checks_the_known_answer():
    assert scaffold.exact_sum("x * 2") == "sum((x * 2)::DECIMAL(38,18))::DOUBLE"
    with pytest.raises(SystemExit, match=roots.FACTS_ENV):
        scaffold.facts_dir()
    with pytest.raises(SystemExit, match=roots.FACTS_ENV):
        scaffold.ka_groups()
    ok = {"A": {"casts": 100, "removed": 94.0}, "B": {"casts": 100, "removed": 94.0}}
    assert scaffold.known_answer_pool(ok, 26)["rate"] == pytest.approx(0.94)
    with pytest.raises(RuntimeError, match="KNOWN ANSWER FAIL"):
        scaffold.known_answer_pool({"A": {"casts": 10, "removed": 5.0}}, 26)
    # fewer than 20 sets: only the wide sanity range is asserted
    assert scaffold.known_answer_pool({"A": {"casts": 10, "removed": 10.02}}, 1)[
        "range"
    ] == [0.85, 1.05]
    with pytest.raises(RuntimeError, match="answered nothing"):
        scaffold.known_answer_pool({"A": {"casts": 0, "removed": 0.0}}, 3)


def test_write_outputs_is_written_once_and_a_rerun_keeps_the_old_pair(tmp_path):
    src = tmp_path / "source.txt"
    src.write_text("data")
    out = tmp_path / "out"
    scaffold.write_outputs(out, ["line"], {"a": 1}, [str(src)], name="r", rerun=False)
    first = (out / "report.txt").read_text()
    assert first.startswith("PROVISIONAL UNTIL RE-DERIVED")
    assert (out / "SHA256SUMS").read_text().count("\n") == 2
    with pytest.raises(FileExistsError, match="written once"):
        scaffold.write_outputs(
            out, ["line"], {"a": 2}, [str(src)], name="r", rerun=False
        )
    scaffold.write_outputs(out, ["line"], {"a": 2}, [str(src)], name="r", rerun=True)
    assert (out / "prev" / "1" / "report.txt").read_text() == first
    assert json.loads((out / "r.json").read_text())["result"] == {"a": 2}


# ------------------------------------------------------------------ DuckDB scripts
def values_file(path: Path, rows: list[tuple]) -> Path:
    import duckdb

    con = duckdb.connect()
    con.execute(
        "CREATE TABLE v (name VARCHAR, oracle_id VARCHAR, board VARCHAR, family VARCHAR, part VARCHAR, "
        "unit VARCHAR, side VARCHAR, value DOUBLE, status VARCHAR, words VARCHAR, play_weight DOUBLE)"
    )
    con.executemany("INSERT INTO v VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    con.execute(f"COPY v TO '{path}' (FORMAT PARQUET)")
    return path


def row(name, value, status="", words="", family="fictional family", board="limited"):
    return (
        name,
        name.lower(),
        board,
        family,
        "yours",
        "points",
        "",
        value,
        status,
        words,
        0.01,
    )


@needs_duckdb
def test_census_counts_what_a_figure_gained_lost_changed_status_and_word(
    tmp_path, capfd
):
    a = values_file(
        tmp_path / "a.parquet",
        [
            row("Card Moved", 1.0),
            row("Card Same", 2.0),
            row("Card Lost", 3.0),
            row("Card Status", 4.0, status="stated"),
            row("Card Word", None, words="unsized: x"),
            row("Card Gained", None, words="unread"),
        ],
    )
    b = values_file(
        tmp_path / "b.parquet",
        [
            row("Card Moved", 1.5),
            row("Card Same", 2.0),
            row("Card Lost", None, words="now unsized"),
            row("Card Status", 4.0, status="carried"),
            row("Card Word", None, words="unsized: y"),
            row("Card Gained", 0.7),
            row("Card Other Family", 9.0, family="another family"),
        ],
    )
    assert census.values_census(a, b, family="fictional") == 0
    out = capfd.readouterr().out
    # --family narrowed the compared cells to the six of "fictional family"; five differ:
    # moved (value), lost, status, word (three words changed: that one, lost's, gained's)
    assert "cells compared 6, differ 5" in out
    line = next(ln for ln in out.splitlines() if ln.startswith("fictional family"))
    # board cells differ cards median-rel max-rel gained lost status words
    assert line.split()[2:] == [
        "limited",
        "6",
        "5",
        "5",
        "0.25",
        "0.5",
        "1",
        "1",
        "1",
        "3",
    ]
    assert "another family" not in out  # --family narrowed the table
    assert "top 15 movers by play weight" in out
    assert "Card Moved" in out
    census.values_census(a, a)
    assert "no cell differs" in capfd.readouterr().out


@needs_duckdb
def test_top_movers_with_tied_weights_print_in_one_total_order(tmp_path, capfd):
    boards = [
        "limited",
        "commander",
        "brawl",
    ]  # not alphabetical: a stable sort keeps this
    a = values_file(
        tmp_path / "a.parquet",
        [row("Card Tie", 1.0, board=b) for b in boards]
        + [row("Card Tie Two", 1.0, board=b) for b in boards],
    )
    b = values_file(
        tmp_path / "b.parquet",
        [row("Card Tie", 2.0, board=bd) for bd in boards]
        + [row("Card Tie Two", 2.0, board=bd) for bd in boards],
    )
    outs = []
    for _ in range(2):
        assert census.values_census(a, b, family="fictional") == 0
        outs.append(capfd.readouterr().out)
    assert outs[0] == outs[1]
    movers = outs[0].split("top 15 movers by play weight")[1].split("random 10")[0]
    order = re.findall(r"(Card Tie(?: Two)?)\W+(brawl|commander|limited)\b", movers)
    assert len(order) == 6
    assert order == sorted(order)


def test_census_exits_2_when_it_fails(tmp_path, monkeypatch):
    """A failed census is never a quiet 0: a values build that raises, and a script that exits non-zero."""
    pool = tmp_path / "pool.csv"
    pool.write_text("name,play_weight\nFictional Card,0.1\n")
    root = tmp_path / "root"
    a = tmp_path / "a.parquet"
    a.write_bytes(b"x")

    def refuse(*_a, **_k):
        raise KitError("REFUSED: fictional build failure")

    monkeypatch.setattr(census.values, "build", refuse)
    monkeypatch.setattr(slice_kit.gitutil, "checkout", lambda: REPO)
    argv = ["census", "rev-a", "rev-b", "--root", str(root), "--pool", str(pool)]
    with pytest.raises(SystemExit) as e:
        slice_kit.main(argv)
    assert e.value.code == 2
    monkeypatch.setattr(
        census.duckrun, "run", lambda *_a, **_k: subprocess.CompletedProcess([], 1)
    )
    monkeypatch.setattr(census, "side", lambda *_a, **_k: a)
    with pytest.raises(SystemExit) as e:
        slice_kit.main(argv)
    assert e.value.code == 2


@needs_duckdb
def test_a_values_file_with_a_duplicate_key_is_refused_not_guessed(tmp_path):
    dup = values_file(
        tmp_path / "dup.parquet", [row("Card Dup", 1.0), row("Card Dup", 2.0)]
    )
    ok = values_file(tmp_path / "ok.parquet", [row("Card Dup", 1.0)])
    for pair in ((dup, ok), (ok, dup)):
        r = subprocess.run(
            [sys.executable, str(DUCKDIR / "census_values.py"), *map(str, pair)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert r.returncode != 0
        assert "broken values file" in r.stderr


@needs_duckdb
def test_the_played_pool_is_read_from_parquet_or_csv(tmp_path):
    import duckdb

    pq = tmp_path / "pool.parquet"
    duckdb.execute(
        f"COPY (SELECT 'Fictional Card' AS name, 0.25 AS play_weight) TO '{pq}' (FORMAT PARQUET)"
    )
    assert pool.weights(pq) == {"Fictional Card": 0.25}


@needs_duckdb
def test_twice_calls_a_script_deterministic_or_not(tmp_path, capsys):
    from mtg_utils._slice_kit.measure import twice

    good = tmp_path / "good.py"
    good.write_text(
        "import argparse, duckdb, pathlib\n"
        "p = argparse.ArgumentParser(); p.add_argument('--sets'); p.add_argument('--memory'); p.add_argument('--out')\n"
        "a = p.parse_args(); out = pathlib.Path(a.out)\n"
        "duckdb.execute(f\"COPY (SELECT 1 AS a, 'x' AS b) TO '{out}/part.AAA.parquet' (FORMAT PARQUET)\")\n"
        "(out / 'report.txt').write_text('same\\n')\n"
    )
    assert (
        twice.twice(
            str(good), "AAA", "1GB", tmp_path / "scratch", python=sys.executable
        )
        == 0
    )
    assert "DETERMINISTIC" in capsys.readouterr().out
    bad = tmp_path / "bad.py"
    bad.write_text(good.read_text().replace("SELECT 1 AS a", "SELECT random() AS a"))
    assert (
        twice.twice(str(bad), "AAA", "1GB", tmp_path / "scratch", python=sys.executable)
        == 1
    )
    assert "NOT DETERMINISTIC" in capsys.readouterr().out
    assert not list((tmp_path / "scratch").iterdir())


def test_twice_passes_script_arguments_so_each_part_is_checked(tmp_path):
    from mtg_utils._slice_kit.measure import twice

    toy = tmp_path / "toy.py"
    toy.write_text(
        "import argparse, pathlib\n"
        "p = argparse.ArgumentParser(); p.add_argument('--sets'); p.add_argument('--memory'); p.add_argument('--out')\n"
        "p.add_argument('--part', default='a')\n"
        "a = p.parse_args(); out = pathlib.Path(a.out)\n"
        "(out / 'report.txt').write_text(f'part {a.part}\\n')\n"
        "raise SystemExit(0 if a.part != 'c' else 5)\n"
    )
    ran = lambda args: twice.twice(  # noqa: E731
        str(toy),
        "AAA",
        "1GB",
        tmp_path / "scratch",
        python=sys.executable,
        script_args=args,
    )
    assert ran(["--part", "b"]) == 0
    assert ran(["--part", "c"]) == 2  # the argument reached the script: it failed
    ns = slice_kit.parser().parse_args(
        ["measure", "twice", "t.py", "--sets", "A", "--script-arg=--part=b"]
    )
    assert ns.script_arg == ["--part=b"]


@needs_duckdb
def test_twice_compares_parquets_with_columns_named_x_i_and_a_keyword(tmp_path, capsys):
    from mtg_utils._slice_kit.measure import twice

    script = tmp_path / "m.py"
    script.write_text(
        "import argparse, duckdb, pathlib\n"
        "p = argparse.ArgumentParser(); p.add_argument('--sets'); p.add_argument('--memory'); p.add_argument('--out')\n"
        "a = p.parse_args(); out = pathlib.Path(a.out)\n"
        'duckdb.execute(f"COPY (SELECT 1 AS x, 2 AS \\"order\\", 3 AS i, 4 AS y UNION ALL SELECT 5, 6, 7, 8) TO \'{out}/part.AAA.parquet\' (FORMAT PARQUET)")\n'
    )
    assert (
        twice.twice(
            str(script), "AAA", "1GB", tmp_path / "scratch", python=sys.executable
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "2 rows; differing rows 0+0; position mismatches 0" in out
    assert "DETERMINISTIC" in out


@needs_duckdb
def test_twice_cmp_counts_a_differing_row_in_a_column_named_x(tmp_path):
    import subprocess

    import duckdb

    for name, v in (("a", 2), ("b", 3)):
        duckdb.execute(
            f"COPY (SELECT 1 AS x, {v} AS \"order\") TO '{tmp_path / (name + '.parquet')}' (FORMAT PARQUET)"
        )
    r = subprocess.run(
        [
            sys.executable,
            str(DUCKDIR / "twice_cmp.py"),
            str(tmp_path / "a.parquet"),
            str(tmp_path / "b.parquet"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert r.stdout.split() == ["1", "1", "1", "-1"]


FAKE_MEASURE = (
    "import argparse, pathlib, random\n"
    "p = argparse.ArgumentParser()\n"
    "p.add_argument('--sets'); p.add_argument('--memory'); p.add_argument('--out')\n"
    "a = p.parse_args()\n"
    "(pathlib.Path(a.out) / 'report.txt').write_text(WHAT)\n"
)


def test_twice_runs_the_script_with_the_named_interpreter_and_needs_no_duckdb(
    tmp_path, capsys, monkeypatch
):
    from mtg_utils._slice_kit.measure import twice

    good = tmp_path / "good.py"
    good.write_text(FAKE_MEASURE.replace("WHAT", "'same\\n'"))
    bad = tmp_path / "bad.py"
    bad.write_text(FAKE_MEASURE.replace("WHAT", "str(random.random())"))
    kw = {"python": sys.executable}
    assert twice.twice(str(good), "AAA", "1GB", tmp_path / "s", **kw) == 0
    assert "DETERMINISTIC" in capsys.readouterr().out
    assert twice.twice(str(bad), "AAA", "1GB", tmp_path / "s", **kw) == 1
    assert "NOT DETERMINISTIC" in capsys.readouterr().out
    monkeypatch.setenv(twice.PYTHON_ENV, sys.executable)
    assert twice.twice(str(good), "AAA", "1GB", tmp_path / "s") == 0


def test_twice_without_an_interpreter_is_refused_naming_the_variable(
    tmp_path, monkeypatch
):
    from mtg_utils._slice_kit.measure import twice

    monkeypatch.delenv(twice.PYTHON_ENV, raising=False)
    with pytest.raises(KitError, match=r"MTG_SKILLS_MEASURE_PYTHON") as e:
        twice.twice("s.py", "AAA", "1GB", tmp_path / "s")
    assert "\n" not in str(e.value)


# ------------------------------------------------------------------ what the kit never does
SRC = REPO / "mtg-utils" / "src" / "mtg_utils"


def test_the_proof_kit_does_not_import_the_slice_kit_nor_stamp_its_files():
    from mtg_utils._proof_kit import dump

    for p in [
        *(SRC / "_proof_kit").rglob("*.py"),
        SRC / "proof_kit.py",
        SRC / "precon_score.py",
    ]:
        assert "slice_kit" not in p.read_text(), p
    stamped = {str(p) for p in dump.STAMPED}
    assert not [p for p in stamped if "slice_kit" in p]
    assert (
        "slice_kit" not in dump.kithash.__doc__.lower()
        if dump.kithash.__doc__
        else True
    )


# invariant: no production code imports the kit; `xmage-kit` is a developer command too
def test_nothing_in_production_imports_the_slice_kit():
    users = [
        p.relative_to(SRC).as_posix()
        for p in SRC.rglob("*.py")
        if "_slice_kit" not in p.parts and "slice_kit" in p.read_text(errors="replace")
    ]
    assert sorted(users) == ["_xmage/ours.py", "slice_kit.py", "xmage_kit.py"]


def test_only_mtg_utils_declares_the_command_and_probes_import_only_the_target():
    declared = [
        p.parent.name
        for p in REPO.glob("*/pyproject.toml")
        if "slice-kit" in p.read_text()
    ]
    assert declared == ["mtg-utils"]
    for p in (SRC / "_slice_kit" / "probes").glob("*.py"):
        assert "_slice_kit" not in p.read_text().replace("slice-kit", ""), p
    for p in (SRC / "_slice_kit" / "duck").glob("*.py"):
        assert p.read_text().startswith("# /// script")  # run by `uv run --script`
    deps = (
        (REPO / "mtg-utils" / "pyproject.toml")
        .read_text()
        .split("[project.scripts]")[0]
    )
    assert "duckdb" not in deps


# invariant: no pool, facts or tuner path is typed into the kit; the work root alone defaults
def test_the_kit_defaults_no_private_path():
    for p in [SRC / "slice_kit.py", *(SRC / "_slice_kit").rglob("*.py")]:
        text = p.read_text()
        assert "/Users/" not in text, p
        assert "tuner-work" not in text, p
        if p.name not in ("roots.py", "slice_kit.py"):  # the one default: the work root
            assert "mtg-skills-work" not in text, p


def test_a_values_table_is_another_table_under_another_probe(tmp_path, monkeypatch):
    """The rows are the KIT's probe's: main's kit once wrote a stack's table without
    its ``silent`` rows, and every later reader took it as the stack's."""
    from mtg_utils._slice_kit import isolation, values

    paths = []
    for text in ("one", "two"):
        probes = tmp_path / text
        probes.mkdir()
        (probes / "values_probe.py").write_text(text)
        monkeypatch.setattr(isolation, "PROBES", probes)
        paths.append(values.cached_path(tmp_path, "abc", "played", "p", "d"))
    assert paths[0] != paths[1]


def _real_cache(home: Path) -> Path:
    real = home / ".cache" / "mtg-skills"
    write(
        real,
        {
            "mtgjson/AllPrintings.json": "{}",
            "phase/card-data/card-data-v1.json": "{}",
            "phase/known-tokens/known-tokens-v1.toml": "",
        },
    )
    return real


def test_an_index_the_shared_cache_holds_is_linked_not_built_again(
    tmp_path, monkeypatch
):
    from mtg_utils._sidecar import atomic_write_bytes, write_pickle_sidecar

    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    _real_cache(tmp_path / "home")
    source = tmp_path / "src"
    write(source, {"mtg-utils/src/mtg_utils/_phase.py": 'PHASE_TAG = "v1"\n'})
    mine, names = (
        tmp_path / "mine",
        (
            "mtgjson/AllPrintings.json.idx.pkl",
            "mtgjson/AllPrintings.json.rulings.pkl",
            "phase/card-data/card-data-v1.json.records.pkl",
        ),
    )
    # no default root yet: nothing happens
    assert not list(isolation.private_cache(mine, source).rglob("*.pkl"))
    shared = isolation.private_cache(roots.default_root(), source)
    for name in names:
        (shared / name).write_bytes(b"built once")
    cache = isolation.private_cache(mine, source)
    for name in names:
        assert (cache / name).samefile(shared / name)
    # written anew in one cache: the other's bytes stay
    atomic_write_bytes(cache / names[0], b"new")
    write_pickle_sidecar(cache / names[1], version_tag=2, value_key="v", value=1)
    assert [(shared / n).read_bytes() for n in names[:2]] == [b"built once"] * 2
    # a data file that is not the same file takes no index
    other = tmp_path / "other"
    isolation.private_cache(other, source)
    for name in names:
        (other / "cache" / name).unlink()
    data = shared / "mtgjson" / "AllPrintings.json"
    data.unlink()
    data.write_text("{}")
    isolation.share_indexes(other / "cache", shared)
    assert not (other / "cache" / names[0]).exists()
    assert (other / "cache" / names[2]).samefile(shared / names[2])


def test_a_mutated_copy_holds_the_pages_a_test_reads(tmp_path):
    reads = (
        "from pathlib import Path\n\n\ndef test_page():\n"
        "    assert (Path(__file__).parents[2] / 'docs/a.md').read_text() == 'x\\n'\n"
    )
    files = TINY | {"docs/a.md": "x\n", "tests/mtg-utils/test_page.py": reads}
    repo = make_repo(tmp_path / "repo", files)
    said: list[str] = []
    mutate.mutate(
        tmp_path / "root",
        REPO,
        str(repo),
        tests="test_page.py",
        sed="s/return 1/return 2/",
        file="mtg-utils/src/tiny.py",
        say=said.append,
    )
    assert "SURVIVED: no test failed" in said
    assert not any("also fails unmutated" in s for s in said)


@pytest.mark.parametrize("page", ["AGENTS.md", "CLAUDE.md", ".claude/skills/a.md"])
def test_a_mutated_copy_holds_the_other_pages_too(tmp_path, page):
    reads = (
        "from pathlib import Path\n\n\ndef test_page():\n"
        f"    assert (Path(__file__).parents[2] / '{page}').read_text() == 'x\\n'\n"
    )
    files = TINY | {page: "x\n", "tests/mtg-utils/test_page.py": reads}
    repo = make_repo(tmp_path / "repo", files)
    said: list[str] = []
    mutate.mutate(
        tmp_path / "root",
        REPO,
        str(repo),
        tests="test_page.py",
        sed="s/return 1/return 2/",
        file="mtg-utils/src/tiny.py",
        say=said.append,
    )
    assert "SURVIVED: no test failed" in said
    assert not any("also fails unmutated" in s for s in said)
