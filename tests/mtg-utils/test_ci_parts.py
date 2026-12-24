"""CI's parts (``tests/ci_parts.py``): no test file is left out, no failure is lost."""

import ast
import importlib.util
import inspect
from pathlib import Path
from types import SimpleNamespace

import ci_parts
import pytest

from mtg_utils import testkit
from mtg_utils._card_ir import trees


@pytest.mark.parametrize("parts", [1, 2, 4, 50])
def test_every_test_file_is_in_exactly_one_part(parts):
    split = ci_parts.split(ci_parts.find(ci_parts.ROOT), parts)
    assert len(split) == parts
    tests = ci_parts.ROOT / "tests"
    held = [
        (suite, f) for part in split for suite, files in part.items() for f in files
    ]
    assert all(f.is_relative_to(tests / suite) for suite, f in held)
    there = {*tests.rglob("test_*.py"), *tests.rglob("*_test.py")}
    assert sorted(f for _, f in held) == sorted(there)


def test_a_test_file_no_environment_would_run_stops_the_build(tmp_path):
    folder = tmp_path / "tests" / "new-skill"
    folder.mkdir(parents=True)
    (folder / "test_it.py").touch()
    with pytest.raises(SystemExit, match="new-skill"):
        ci_parts.find(tmp_path)


def test_a_subfolder_and_both_of_pytests_names_are_found(tmp_path):
    (tmp_path / "skill").mkdir()
    (tmp_path / "skill" / "pyproject.toml").touch()
    deep = tmp_path / "tests" / "skill" / "deep"
    deep.mkdir(parents=True)
    files = [deep / "it_test.py", deep / "test_it.py"]
    for f in (*files, deep / "helper.py"):
        f.touch()
    assert ci_parts.find(tmp_path) == {"skill": files}


def test_a_part_with_nothing_to_run_is_no_success(monkeypatch, tmp_path):
    monkeypatch.setattr(ci_parts, "ROOT", tmp_path)
    with pytest.raises(SystemExit, match="no test files"):
        ci_parts.main(0, 4)


@pytest.mark.parametrize("failing", ["cube-wizard", "twohg-guide", None])
def test_the_parts_run_every_file_once_and_only_the_failing_one_fails(
    monkeypatch, failing
):
    ran = []

    def run(cmd, cwd, check):
        assert cmd[:4] == ["uv", "run", "pytest", "-v"]
        assert not check
        ran.extend((cwd / path).resolve() for path in cmd[4:])
        return SimpleNamespace(returncode=int(cwd.name == failing))

    monkeypatch.setattr(ci_parts.subprocess, "run", run)
    suites = ci_parts.find(ci_parts.ROOT)
    ended = [ci_parts.main(number, 4) for number in range(4)]
    assert sorted(ended) == [0, 0, 0, 1 if failing else 0]
    assert sorted(ran) == sorted(f for files in suites.values() for f in files)


def test_a_file_that_empties_the_trees_memos_puts_them_back():
    """The testkit seeds a card's trees when a test file is imported, and which files
    share a process changes with the parts: a file that empties those memos runs under
    the fixture ``no_trees``, which hands them back as they were."""
    tests = ci_parts.ROOT / "tests"
    clears = "clear_caches" + "()"  # this file makes no such call
    bare = [
        f.name
        for f in ci_parts.ROOT.glob("tests/*/*.py")
        if clears in f.read_text().replace(f"signal_trees.{clears}", "")
        and 'usefixtures("no_trees")' not in f.read_text()
    ]
    assert bare == []
    assert "def no_trees" in (tests / "conftest.py").read_text()


def test_every_memo_of_the_trees_module_is_named_by_memos():
    """Found by reading the module, not by a list of names: a module-level ``{}`` is a
    memo, and one ``memos()`` leaves out is neither emptied nor handed back."""
    tree = ast.parse(Path(trees.__file__).read_text())
    empty = [
        node.target.id
        for node in tree.body
        if isinstance(node, ast.AnnAssign)
        and isinstance(node.value, ast.Dict)
        and not node.value.keys
    ]
    assert len(empty) > 1
    held = {id(memo) for memo in trees.memos()}
    assert [name for name in empty if id(getattr(trees, name)) not in held] == []


def test_no_trees_empties_the_memos_and_hands_them_back():
    spec = importlib.util.spec_from_file_location(
        "root_conftest", ci_parts.ROOT / "tests" / "conftest.py"
    )
    conftest = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(conftest)
    testkit.test_signals("Geth's Verdict")
    seeded = dict(trees._TREES_MEMO)  # noqa: SLF001
    assert seeded
    run = inspect.unwrap(conftest.no_trees)()
    next(run)
    assert not any(trees.memos())
    assert next(run, "done") == "done"
    assert all(trees._TREES_MEMO.get(k) is v for k, v in seeded.items())  # noqa: SLF001
