"""``dev-guards install`` and ``status``, on a checkout and a home of their own."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from mtg_utils._guards import config, hook, install
from mtg_utils._guards.selftest import World
from mtg_utils._guards.state import FOLDER_VAR, State


@pytest.fixture
def world(tmp_path: Path, monkeypatch) -> World:
    made = World(tmp_path)
    (made.home / "config.json").unlink()
    here = Path(hook.__file__).parent
    there = made.main / install.GUARDS
    shutil.copytree(here, there, ignore=shutil.ignore_patterns("__pycache__"))
    (there / "githooks").mkdir(exist_ok=True)
    (there / "githooks" / "pre-commit").write_text("#!/bin/sh\n")
    (there / "githooks" / "pre-commit").chmod(0o755)
    monkeypatch.setenv(FOLDER_VAR, str(made.home))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    return made


def _run(world: World, *args: str) -> int:
    return install.main([args[0], "--main", str(world.main), *args[1:]])


def _settings(world: World) -> dict:
    return json.loads((world.main / install.SETTINGS).read_text())


def test_install_keeps_what_is_there_and_can_run_again(world: World):
    path = world.main / install.SETTINGS
    theirs = {"hooks": [{"type": "command", "command": "say done"}]}
    kept = {"permissions": {"allow": ["Bash(ls:*)"]}, "hooks": {"Stop": [theirs]}}
    kept["hooks"]["PreToolUse"] = [{"matcher": "Bash", **theirs}]
    path.write_text(json.dumps(kept))
    assert install.hooks_on(world.main) is not None
    assert _run(world, "install") == 0
    got = _settings(world)
    assert got["permissions"] == kept["permissions"]
    assert got["hooks"]["Stop"] == [theirs]
    assert got["hooks"]["PreToolUse"][0] == kept["hooks"]["PreToolUse"][0]
    assert set(hook.EVENTS) <= set(got["hooks"])
    assert install.hooks_on(world.main) is None
    assert _run(world, "status") == 0
    before = path.read_text()
    assert _run(world, "install") == 0
    assert path.read_text() == before


def test_the_owners_paths_are_laid_over_what_is_installed(world, tmp_path, capsys):
    """What is kept stands in his file alone, and an older file knows no such word."""
    file, new = world.home / "config.json", tmp_path / "new.json"
    assert _run(world, "install") == 0
    assert json.loads(file.read_text())["keep"] == list(config.OURS)
    file.write_text(json.dumps({"most_running": 3, "clean": ["/old"]}))
    ours = {"clean": ["~/work"], "keep": ["~/work/kept"]}
    new.write_text(json.dumps(ours))
    assert _run(world, "install", "--settings", str(new), "--dry-run") == 0
    assert json.loads(file.read_text())["clean"] == ["/old"]
    for _ in range(2):  # the second time without it: his own stand
        assert _run(world, "install", "--settings", str(new)) == 0
        assert json.loads(file.read_text()) == {"most_running": 3, **ours}
    assert _run(world, "install") == 0
    assert config.load(world.home)["keep"] == ["~/work/kept"]
    before = file.read_text()
    for wrong in ('{"kept": []}', "no JSON"):
        new.write_text(wrong)
        assert _run(world, "install", "--settings", str(new)) == 2
        assert "REFUSED" in capsys.readouterr().err
    assert _run(world, "install", "--settings", str(tmp_path / "none")) == 2
    assert file.read_text() == before


@pytest.mark.parametrize("old", ["", "/their/own hooks"])
def test_the_undo_line_switches_them_off_in_a_plain_terminal(world, capsys, old):
    """It is printed at the end; neither `uv` nor this package has to work for it."""
    path = world.main / install.SETTINGS
    kept = {"permissions": {"allow": ["Bash(ls:*)"]}}
    path.write_text(json.dumps(kept))
    if old:
        world.git(world.main, "config", "core.hooksPath", old)
    assert _run(world, "install") == 0
    assert _run(world, "install") == 0  # again: what is kept is as before the first
    *_, head, line = capsys.readouterr().out.splitlines()
    assert head == "TO SWITCH THEM OFF, the owner alone, in a plain terminal:"
    assert install.hooks_on(world.main) is None
    shutil.rmtree(world.main / install.GUARDS)
    env = {"PATH": "/usr/bin:/bin", "HOME": str(world.temp)}
    subprocess.run(["/bin/sh", "-c", line], check=True, env=env, cwd="/")
    assert _settings(world) == kept
    ran = subprocess.run(
        ["git", "-C", str(world.main), "config", "core.hooksPath"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert ran.stdout.strip() == old


def test_every_hook_blocks_where_it_breaks_and_names_whole_paths(world: World):
    _run(world, "install")
    for event, tools in hook.EVENTS.items():
        (entry,) = _settings(world)["hooks"][event]
        assert entry.get("matcher", "") == tools
        (held,) = entry["hooks"]
        assert held["onFailure"] == "block"
        *_, program, there = held["args"]
        assert Path(program).is_absolute()
        assert ".venv" not in program
        assert there == str(world.main / install.GUARDS / "hook.py")


@pytest.mark.parametrize("what", ["timeout", "event", "off", "path", "commit", "all"])
def test_status_says_what_is_not_as_it_was(world: World, what: str):
    _run(world, "install")
    got = _settings(world)
    if what == "timeout":
        got["hooks"]["PreToolUse"][0]["hooks"][0]["timeout"] = 1
    elif what == "event":
        del got["hooks"]["SubagentStart"]
    elif what == "off":
        got["disableAllHooks"] = True
    elif what == "all":
        del got["hooks"]
    elif what == "path":
        world.git(world.main, "config", "--unset", "core.hooksPath")
    else:
        (world.main / install.GUARDS / "githooks" / "pre-commit").unlink()
    (world.main / install.SETTINGS).write_text(json.dumps(got))
    said = install.hooks_on(world.main)
    words = {"path": "core.hooksPath", "commit": "pre-commit", "event": "SubagentStart"}
    words |= {"off": "disableAllHooks", "timeout": "PreToolUse", "all": "no guard"}
    assert said is not None
    assert words[what] in said
    assert _run(world, "status") == 1


def test_a_dry_run_changes_nothing(world: World, capsys):
    assert _run(world, "install", "--dry-run") == 0
    assert "would write" in capsys.readouterr().out
    assert not (world.main / install.SETTINGS).exists()
    assert not (world.home / "config.json").exists()


def test_the_names_a_session_used_are_taken(world: World, tmp_path: Path):
    folder = tmp_path / "home" / ".claude" / "projects" / "p" / "s1" / "subagents"
    folder.mkdir(parents=True)
    said = "SLICE: old-one  ROLE: build\nBuild."
    for agent, prompt, old in (("a9", said, True), ("b9", "SLICE: new-one", False)):
        world.transcript(agent, prompt, old=old).rename(folder / f"agent-{agent}.jsonl")
    assert _run(world, "install", "--session", "s1") == 0
    with State(world.home) as state:
        assert state.name_used("old-one")
        assert state.name_used("new-one")
        assert not state.name_used("another")
        assert state.running(90) == []
    assert (world.home / "sessions" / "s1").exists()


def test_a_worktree_or_a_checkout_without_the_guards_is_refused(world: World, capsys):
    assert install.main(["install", "--main", str(world.tree)]) == 2
    shutil.rmtree(world.main / install.GUARDS)
    assert _run(world, "install") == 2
    assert "merge first" in capsys.readouterr().err


def test_a_settings_file_that_cannot_be_read_is_left_alone(world: World):
    (world.main / install.SETTINGS).write_text("{ not json")
    assert _run(world, "install") == 2
    assert (world.main / install.SETTINGS).read_text() == "{ not json"
