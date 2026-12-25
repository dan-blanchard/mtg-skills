"""Guard 6, what the owner himself is asked: a typed delete of old things and a clean of
named packages, from the main session alone. Everything else stays refused."""

from __future__ import annotations

import json
import time

import pytest

from mtg_utils._guards import commands, config
from mtg_utils._guards.selftest import HELD, World
from mtg_utils._guards.state import FOLDER_VAR, State


@pytest.fixture(scope="module")
def world(tmp_path_factory) -> World:
    made = World(tmp_path_factory.mktemp("w"), temporary=["/private/tmp/nowhere"])
    home = made.temp / "home"
    for folder in (
        "old/deep",
        "old2",
        "repo-holder/inner/.git",
        "bare-holder/x.git/objects",
        "bare-holder/x.git/refs",
        "home/Documents/photos",
        "home/.claude/projects/p",
        "scratch-root/kept",
        "many",
    ):
        (made.temp / folder).mkdir(parents=True)
    (made.temp / "bare-holder" / "x.git" / "HEAD").write_text("ref: x\n")
    (made.temp / "old" / "deep" / "a.bin").write_bytes(b"x" * 2_000_000)
    (made.temp / "old2" / "b.bin").write_bytes(b"x" * 10)
    (home / "Documents" / "photos" / "p.jpg").write_text("x\n")
    for n in range(commands._MOST_NAMED + 1):
        (made.temp / "many" / f"d{n}").mkdir()
    (made.temp / "the-list").write_text(f"{made.temp}/old\n")
    (made.temp / "link-to-main").symlink_to(made.main / "mtg-utils")
    with State(made.home) as state:  # the guards' folder is as old as the rest
        state.started("a0", HELD, "slice-builder", "")
    time.sleep(0.2)
    made.set(
        own_hours=0.1 / 3600
    )  # "older than a day" is older than a tenth of a second
    return made


@pytest.fixture(autouse=True)
def _its_own_folder(world, monkeypatch):
    monkeypatch.setenv(FOLDER_VAR, str(world.home))
    monkeypatch.setenv("HOME", str(world.temp / "home"))


def _say(
    world: World, command: str, *, agent: str = "", mode: str | None = "default"
) -> str:
    words = {"{main}": world.main, "{temp}": world.temp, "{tree}": world.tree}
    for mark, real in words.items():
        command = command.replace(mark, str(real))
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "session_id": HELD,
        "cwd": str(world.tree),
        **({"permission_mode": mode} if mode else {}),
        **({"agent_id": agent, "agent_type": "slice-builder"} if agent else {}),
    }
    with State(world.home) as state:
        said = commands.guard(event, state, config.load(world.home))
    if said is None:
        return ""
    return f"ASK: {said.why}" if isinstance(said, config.Ask) else said.why


@pytest.mark.parametrize("mode", ["default", "acceptEdits", "plan", "auto"])
def test_an_old_folder_is_asked_for_with_its_path_size_and_age(world, mode):
    said = _say(world, "rm -rf {temp}/old", mode=mode)
    assert said.startswith("ASK: a recursive delete")
    assert f"{world.temp}/old (" in said
    assert "2.0 MB" in said
    assert "hours ago" in said


def test_every_folder_of_a_pattern_is_named(world):
    said = _say(world, "rm -rf {temp}/ol*")
    assert f"{world.temp}/old (" in said
    assert f"{world.temp}/old2 (" in said


@pytest.mark.parametrize(
    ("command", "why"),
    [
        ("rm -rf {main}/mtg-utils", "main's checkout"),
        ("rm -rf {main}", "checkout"),
        ("rm -rf {tree}", "it is a checkout"),
        ("rm -rf {main}/.git", "git's own folder"),
        ("rm -rf {temp}/repo-holder", "a repository lies in it"),
        ("rm -rf {temp}/bare-holder", "a repository lies in it"),
        ("rm -rf {temp}/guards", "the guards' own folder"),
        ("rm -rf {temp}/home", "a home folder or above one"),
        ("rm -rf {temp}", "a home folder or above one"),
        ("rm -rf ~", "a home folder or above one"),
        ("rm -rf /Users", "top of the disk"),
        ("rm -rf {temp}/home/.claude/projects", "settings and sessions"),
        ("rm -rf $UNKNOWN", "does not settle"),
        ("rm -rf {temp}/old/$UNKNOWN", "does not settle"),
        ("rm -rf {temp}/$UNKNOWN", "does not settle"),
        ("rm -rf /private/tmp/claude-501/-a-project/another", "other sessions' work"),
        ("rm -rf {temp}/many/*", "name 20 at most"),
        # a list that is not the whole of what goes is no list to say yes to
        ("rm -rf {temp}/old{2..3}", "asked only about a plain"),
        ("rm -rf {temp}/**/deep", "there before you began"),
        ("find {temp}/old -delete", "there before you began"),
        ("find {temp}/old -exec rm -rf {} +", "there before you began"),
        ("echo {temp}/old | xargs rm -rf", "there before you began"),
        ("sudo -A rm -rf {temp}/old", "there before you began"),
        ("D={temp}/old; rm -rf $D", "asked only about a plain"),
        ("rm -rf $(cat {temp}/the-list)", "asked only about a plain"),
        ("rm -rf {temp}/old `true`", "asked only about a plain"),
        ("python3 -c \"shutil.rmtree('{temp}/old')\"", "there before you began"),
        ("cat > x.sh <<'E'\nrm -rf {temp}/old\nE\nsh x.sh", "there before you began"),
        # one refusal in the step wins over the ask
        ("rm -rf {temp}/old; git stash", "shared by every worktree"),
        ("rm -rf {temp}/old {temp}/repo-holder", "a repository lies in it"),
    ],
)
def test_what_stays_refused_in_the_main_session(world, command, why):
    said = _say(world, command)
    assert not said.startswith("ASK"), said
    assert why in said


def test_a_subagent_is_refused_as_before(world):
    with State(world.home) as state:
        state.started("a1", HELD, "slice-builder", "")
    (world.temp / "old-for-agent").mkdir()
    time.sleep(0.05)
    with State(world.home) as state:
        state.started("a2", HELD, "slice-builder", "")
    said = _say(world, "rm -rf {temp}/old", agent="a2")
    assert "there before you began" in said
    assert not said.startswith("ASK")
    assert "asked only" not in said


@pytest.mark.parametrize("mode", ["bypassPermissions", "dontAsk", None])
def test_where_no_prompt_is_promised_it_stays_refused(world, mode):
    said = _say(world, "rm -rf {temp}/old", mode=mode)
    assert not said.startswith("ASK"), said
    assert "there before you began" in said


@pytest.mark.parametrize(
    "command",
    [
        "uv cache clean ruff",
        "uv cache clean ruff polars --force",
    ],
)
def test_a_clean_of_named_packages_is_asked_for(world, command):
    said = _say(world, command)
    assert said.startswith("ASK: this clears")
    assert "ruff" in said
    assert not _say(world, command, agent="a1").startswith("ASK")
    assert "package cache" in _say(world, command, agent="a1")
    assert "package cache" in _say(world, command, mode="bypassPermissions")


@pytest.mark.parametrize(
    "command",
    [
        "uv cache clean",
        "uv cache clean --force",
        "uv cache prune",
        "uv cache prune --ci",
        "uv cache clean --cache-dir /x",
        "uv cache clean $PACKAGES",
        "uv cache clean '*'",
        "echo ruff | xargs uv cache clean",
        "cat > x.sh <<'E'\nuv cache clean ruff\nE\nsh x.sh",
        "uv cache clean ruff && uv cache prune",
    ],
)
def test_every_other_clean_stays_refused(world, command):
    said = _say(world, command)
    assert "package cache" in said
    assert not said.startswith("ASK")


# invariant: what the hook writes for an ask is an ask and nothing else, on the base too
def test_the_hooks_answer_is_an_ask_and_never_an_allow(world):
    got, said = world.say(
        "Bash",
        {"command": f"cp /dev/null {world.temp}/guards/config.json.new"},
        session=HELD,
    )
    assert got == "ask"
    answer = json.loads(said)["hookSpecificOutput"]
    assert answer["permissionDecision"] == "ask"
    assert set(answer) == {
        "hookEventName",
        "permissionDecision",
        "permissionDecisionReason",
    }


def test_the_hook_asks_the_owner_for_an_old_delete(world):
    got, said = world.say(
        "Bash",
        {"command": f"rm -rf {world.temp}/old2"},
        session=HELD,
        permission_mode="default",
    )
    assert got == "ask", said
    assert json.loads(said)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_a_path_spelled_with_home_is_asked_for(world):
    said = _say(world, 'rm -rf "$HOME"/Documents')
    assert said.startswith("ASK: a recursive delete")
    assert f"{world.temp}/home/Documents (" in said
