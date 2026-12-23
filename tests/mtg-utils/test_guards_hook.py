"""The hook's one entry: whom it holds, how it answers, what it writes down, the pass."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mtg_utils._guards import hook, passes, selftest, shell
from mtg_utils._guards.selftest import HELD, World
from mtg_utils._guards.state import FOLDER_VAR, State

STASH = {"command": "git stash"}


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def _refusals(world: World) -> list[tuple]:
    with State(world.home) as state:
        return state.db.execute("select guard, agent, step from refusals").fetchall()


def test_the_self_test_passes_and_names_a_guard_that_stopped_refusing(monkeypatch):
    assert selftest.run() == []
    monkeypatch.setattr(selftest, "HOOK", Path("/usr/bin/true"))
    wrong = selftest.run()
    assert {w.split(":")[0] for w in wrong} == set(selftest.MODULES)


def test_a_session_that_does_no_work_on_the_repo_is_never_held(world: World):
    assert world.say("Bash", STASH, session="other") == ("pass", "")
    assert not (world.home / "sessions" / "other").exists()
    assert not (world.home / "state.sqlite").exists()


@pytest.mark.parametrize(
    ("tool", "given"),
    [
        ("Bash", {"command": "cd x && uv run slice-kit card 'Opt'"}),
        ("Bash", {"command": "python3 -I /w/tools/box/quota.py"}),
        ("Bash", {"command": "nice -n 10 uv run proof-kit gate a b c"}),
        ("Agent", {"subagent_type": "slice-builder", "prompt": "Build."}),
        ("Agent", {"subagent_type": "method-checker", "prompt": "Check."}),
    ],
)
def test_a_session_becomes_one_by_a_kit_or_a_slice_agent(world: World, tool, given):
    world.say(tool, given, session="new")
    assert world.say("Bash", STASH, session="new")[0] == "refuse"


@pytest.mark.parametrize(
    "command",
    ["cat docs/slice-kit.md", "echo 'uv run slice-kit card'", "ls tools/box/"],
)
def test_only_running_a_kit_makes_it_one(world: World, command: str):
    world.say("Bash", {"command": command}, session="new")
    assert world.say("Bash", STASH, session="new")[0] == "pass"


def test_a_refusal_has_a_number_a_reason_and_a_row(world: World):
    got, said = world.say("Bash", STASH, agent="a1")
    assert got == "refuse"
    assert said.startswith("REFUSED (command guard, no. 1): git's stashes are shared")
    assert "tell the owner" in said
    assert _refusals(world) == [("command", "a1", "Bash: git stash")]


def test_what_only_the_owner_allows_is_asked(world: World):
    path = f"{world.main}/.claude/settings.local.json"
    got, said = world.say("Edit", {"file_path": path})
    assert got == "ask"
    decision = json.loads(said)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "ask"
    assert "Claude Code's settings" in decision["permissionDecisionReason"]


def test_a_monitor_is_read_as_the_command_it_runs(world: World):
    assert world.say("Monitor", STASH)[0] == "refuse"


def test_a_broken_guard_lets_nothing_through_in_a_held_session(world: World):
    (world.home / "config.json").write_text("{")
    world.say("Bash", {"command": "ls"}, session="other")
    assert world.say("Bash", STASH, session="other")[0] == "pass"
    (world.home / "sessions").mkdir(exist_ok=True)
    (world.home / "sessions" / HELD).touch()
    assert world.say("Bash", {"command": "ls"})[0] == "crash"


def test_without_its_memory_the_commands_are_still_judged(world: World):
    (world.home / "state.sqlite").write_bytes(b"no database at all" * 100)
    assert world.say("Bash", {"command": "ls"})[0] == "pass"
    assert world.say("Bash", STASH, agent="a1")[0] == "refuse"
    launch = {"subagent_type": "Explore", "prompt": "SLICE: a TREE: none"}
    assert world.say("Agent", launch)[0] == "crash"


def test_a_checker_passes_one_step_once(world: World):
    launch = {"subagent_type": "slice-reviewer", "prompt": "SLICE: a TREE: none"}
    assert "no. 1)" in world.say("Agent", launch)[1]
    allow = f'{hook.__name__} && dev-guards pass 1 "the order is on another disk"'
    got, said = world.say("Bash", {"command": allow}, agent="b", kind="slice-builder")
    assert got == "refuse"
    assert "method checker's word" in said
    assert world.say("Bash", {"command": allow}, agent="c", kind="method-checker")[
        0
    ] == ("pass")
    with State(world.home) as state:
        assert state.record_pass(1, "c", "the order is on another disk")
    assert (
        world.say("Agent", {**launch, "prompt": "SLICE: b TREE: none"})[0] == "refuse"
    )
    assert world.say("Agent", launch)[0] == "pass"
    assert world.say("Agent", launch)[0] == "refuse"


def test_a_pass_the_hook_did_not_see_passes_nothing(world: World, monkeypatch, capsys):
    monkeypatch.setenv(FOLDER_VAR, str(world.home))
    world.say("Agent", {"subagent_type": "slice-builder", "prompt": "Build."})
    world.say("Bash", STASH)
    why = "the guard is wrong here, truly"
    assert passes.main(["pass", "1", why]) == 2
    assert "only a method-checker" in capsys.readouterr().err
    allow = f"dev-guards pass 1 '{why}'"
    world.say("Bash", {"command": allow}, agent="c", kind="method-checker")
    assert passes.main(["pass", "2", why]) == 2
    assert "waits for the owner" in capsys.readouterr().err
    assert passes.main(["pass", "9", why]) == 2
    assert passes.main(["pass", "1", "no"]) == 2
    assert passes.main(["pass", "1", why]) == 0
    assert passes.main(["pass", "1", why]) == 2


def test_an_agent_that_ran_before_the_hooks_says_who_it_is(world: World):
    folder = world.temp / "transcripts" / HELD / "subagents"
    folder.mkdir(parents=True)
    first = {
        "timestamp": "2026-12-23T10:00:00Z",
        "message": {"content": f"SLICE: old-one TREE: {world.tree}\nOrder: x"},
    }
    (folder / "agent-a7.jsonl").write_text(json.dumps(first) + "\n")
    world.say("Bash", {"command": "ls"}, agent="a7")
    with State(world.home) as state:
        agent = state.agent("a7")
    assert (agent.name, agent.tree) == ("old-one", str(world.tree))
    assert agent.started == pytest.approx(1798020000)


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("a; b && c || d | e & f", [["a"], ["b"], ["c"], ["d"], ["e"], ["f"]]),
        ("cat <<'E' > /x\nrm -rf /\nE\nls", [["cat"], ["ls"]]),
        ("echo 'rm -rf /' \"git stash\"", [["echo", "rm -rf /", "git stash"]]),
        ('bash -c "git stash"', [["bash", "-c", "git stash"], ["git", "stash"]]),
        ("sh <<E\ngit gc\nE", [["sh"], ["git", "gc"]]),
        ("X=1 nice -n 10 env A=b git gc", [["git", "gc"]]),
        ("perl -e 'alarm 9; exec @ARGV' git gc", [["git", "gc"]]),
        ("D=/a; for x in b c; do rm $D/$x; done", [["rm", "/a/b"]]),
        ("find /a -exec rm -r {} +", None),
        ("case $x in a) git gc;; esac", [["git", "gc"]]),
        ('echo "$(git gc)"', [["git", "gc"], ["echo", "$(git gc)"]]),
        ("# git gc\nls", [["ls"]]),
    ],
)
def test_the_shell_is_read_as_the_shell_reads_it(text, words):
    got = [c.words for c in shell.commands(text, "/w")]
    if words is None:
        assert ["rm", "-r", "/a"] in got
    else:
        assert got == words


def test_a_small_script_is_read_where_it_is_run(tmp_path: Path):
    (tmp_path / "env.sh").write_text("R=/a/b\ncd /z\n")
    (tmp_path / "x.sh").write_text("git stash\n")
    (tmp_path / "p.txt").write_text("/q/w\n")
    got = shell.commands(". ./env.sh; rm -r $R c", str(tmp_path))[-1]
    assert (got.words, got.dir) == (["rm", "-r", "/a/b", "c"], "/z")
    ran = shell.commands("nohup sh ./x.sh &", str(tmp_path))[-1]
    assert (ran.words, ran.file) == (
        ["git", "stash"],
        f"{tmp_path}/./x.sh".replace("/./", "/"),
    )
    got = shell.commands("rm -r $(cat p.txt)", str(tmp_path))[-1]
    assert got.words == ["rm", "-r", "/q/w"]
