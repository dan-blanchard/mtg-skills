"""The kits' DuckDB scripts run from one folder for every working copy."""

from pathlib import Path

import pytest

from mtg_utils._proof_kit import duckrun
from mtg_utils._slice_kit import duckrun as slice_duckrun


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path / "cache"))
    return tmp_path / "cache"


def _copy(at: Path, body: str = "print(1)\n") -> Path:
    at.mkdir(parents=True)
    (at / "a.py").write_text("from sister import x\n")
    (at / "sister.py").write_text(body)
    return at


@pytest.mark.usefixtures("cache")
def test_two_working_copies_share_one_folder(tmp_path):
    one = duckrun.shared(_copy(tmp_path / "tree-1/duck"))
    two = duckrun.shared(_copy(tmp_path / "tree-2/duck"))
    assert one == two
    # a script finds the sister it imports beside it
    assert {p.name for p in one.iterdir()} == {"a.py", "sister.py"}


@pytest.mark.usefixtures("cache")
def test_other_contents_are_another_folder(tmp_path):
    one = duckrun.shared(_copy(tmp_path / "tree-1/duck"))
    two = duckrun.shared(_copy(tmp_path / "tree-2/duck", "print(2)\n"))
    assert one != two
    assert (one / "sister.py").read_text() == "print(1)\n"


def test_both_kits_start_their_scripts_there(cache, monkeypatch):
    monkeypatch.setattr(duckrun.shutil, "which", lambda _name: "/bin/uv")
    monkeypatch.setattr(slice_duckrun, "OVERRIDE", None)
    for argv in (
        duckrun.command("pool_rows.py"),
        slice_duckrun.command("one_row.py"),
    ):
        assert argv is not None
        assert argv[:3] == ["/bin/uv", "run", "--script"]
        assert Path(argv[3]).is_file()
        assert Path(argv[3]).is_relative_to(cache)
