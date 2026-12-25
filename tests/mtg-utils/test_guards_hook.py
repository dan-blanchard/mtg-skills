"""The hook's one entry: whom it holds, how it answers, what it writes down, the pass."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from mtg_utils._guards import hook, launch, passes, selftest, shell
from mtg_utils._guards.selftest import HELD, HOOK, World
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
    assert {w.split(":")[0] for w in wrong} == {*selftest.MODULES, "hook"}


#: A hook that lost one thing: what the self-test must then say of it.
DEAD = [
    ("hook.GUARDS.pop('Workflow')", "Workflow is judged by nobody"),
    ("hook.GUARDS.pop('NotebookEdit')", "NotebookEdit is judged by nobody"),
    (
        "if event.get('tool_name') == 'Monitor': event['tool_name'] = 'x'",
        "Monitor is judged by nobody",
    ),
    ("hook.after = lambda *a: None", "writes nothing down"),
]


@pytest.mark.parametrize(("lost", "said"), DEAD)
def test_the_self_test_finds_what_no_example_calls(
    tmp_path, monkeypatch, lost: str, said: str
):
    broken = tmp_path / "hook.py"
    broken.write_text(
        "import json, sys\n"
        f"sys.path.insert(0, {str(HOOK.parents[2])!r})\n"
        "from mtg_utils._guards import hook\n"
        "event = json.load(sys.stdin)\n"
        f"{lost}\n"
        "sys.exit(hook.run(event))\n"
    )
    monkeypatch.setattr(selftest, "HOOK", broken)
    wrong = selftest.run()
    assert [w for w in wrong if said in w], wrong
    assert len(wrong) == 1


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
    assert said.startswith(
        "REFUSED (command guard, no. 1): `git stash`: git's stashes are"
    )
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
    got, said = world.say("Bash", {"command": "ls"})
    assert got == "refuse"
    assert f"{world.home}/config.json is no JSON of settings" in said
    assert "mend it, or move it away" in said
    # the other session was told, and went on
    got, said = world.say("Bash", STASH, session="other")
    assert (got, said) == ("pass", "")


def test_a_guard_that_breaks_holds_a_development_session_alone(world: World):
    """A module of its own is broken: any other session goes on, with a line."""
    broken = world.temp / "broken" / "mtg_utils" / "_guards"
    shutil.copytree(HOOK.parent, broken)
    (broken.parent / "__init__.py").touch()
    (broken / "state.py").write_text("raise RuntimeError('fictional')\n")
    world.hook = broken / "hook.py"
    got, said = world.say("Bash", {"command": "ls"}, session="other")
    assert got == "pass"
    told = json.loads(said)["systemMessage"]
    assert "THE GUARDS OF mtg-skills BROKE (RuntimeError: fictional" in told
    assert "The step goes on" in told
    (world.home / "sessions").mkdir()
    (world.home / "sessions" / HELD).touch()
    got, said = world.say("Bash", {"command": "ls"})
    assert got == "refuse"
    assert "no step goes through until it is mended" in said
    (broken / "hook.py").write_text("not Python at all")
    assert world.say("Bash", {"command": "ls"}, session="other")[0] == "pass"
    assert world.say("Bash", {"command": "ls"})[0] == "refuse"


def test_a_checkout_without_the_guards_holds_nobody_and_says_so(world: World):
    """The owner checks out an old commit in his own terminal: his chats go on."""
    (world.home / "sessions").mkdir()
    (world.home / "sessions" / HELD).touch()
    gone = f"{world.main}/mtg-utils/src/mtg_utils/_guards/hook.py"
    world.hook = Path(gone)
    for session in (HELD, "other"):
        got, said = world.say("Bash", STASH, session=session)
        assert got == "pass"
        told = json.loads(said)["systemMessage"]
        assert "are not in the checkout" in told
        assert f"git -C {world.main} checkout main" in told
    after = {"command": "ls"}
    assert world.say("Bash", after, event="PostToolUse") == ("pass", "")


def test_without_its_memory_the_commands_are_still_judged(world: World):
    (world.home / "state.sqlite").write_bytes(b"no database at all" * 100)
    assert world.say("Bash", {"command": "ls"})[0] == "pass"
    assert world.say("Bash", STASH, agent="a1")[0] == "refuse"
    launch = {"subagent_type": "Explore", "prompt": "SLICE: a TREE: none"}
    assert world.say("Agent", launch)[0] == "refuse"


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

    def seen(*words: str) -> int:
        world.say("Bash", {"command": allow}, agent="c", kind="method-checker")
        return passes.main(["pass", *words])

    assert seen("9", why) == 2
    assert seen("1", "no") == 2
    assert seen("1", why) == 0
    # what the hook saw lets ONE command through, not whatever comes in the next minutes
    assert passes.main(["pass", "1", why]) == 2
    assert "only a method-checker" in capsys.readouterr().err
    assert seen("1", why) == 2
    assert "passed before" in capsys.readouterr().err


@pytest.mark.parametrize("old", [False, True])
def test_an_agent_that_ran_before_the_hooks_says_who_it_is(world: World, old):
    """By its transcript, in each form Claude Code has begun one."""
    path = world.transcript("a7", f"SLICE: old-one TREE: {world.tree}\nx", old=old)
    first = json.loads(path.read_text().splitlines()[0])
    assert first["type"] == ("user" if old else "attachment")
    world.say("Bash", {"command": "ls"}, agent="a7")
    with State(world.home) as state:
        agent = state.agent("a7")
    assert (agent.name, agent.tree) == ("old-one", str(world.tree))
    assert agent.started == pytest.approx(1798020000)


def test_a_transcript_is_read_as_far_as_its_prompt(world: World):
    said = f"SLICE: old-one TREE: {world.tree} VERDICT: /v.json"
    path = world.transcript("a7", said)
    prompt = path.read_text().splitlines()[1]
    path.write_text("no JSON\n" * 19 + prompt + "\n")
    name, tree, verdict, began = launch.from_transcript(str(path))
    assert (name, tree, verdict) == ("old-one", str(world.tree), "/v.json")
    assert began == pytest.approx(1798020000)
    for none in ('{"type": "attachment"}\n', "", "x\n" * 20 + prompt, "[]\n" * 3):
        path.write_text(none)
        assert launch.from_transcript(str(path)) == ("", "", "", 0.0)
    assert launch.from_transcript("/no/such/file") == ("", "", "", 0.0)


def test_what_the_launch_said_needs_no_transcript(world: World):
    """The state keeps it as the launch goes through; the file is asked of nobody."""
    header = f"SLICE: one TREE: {world.tree} VERDICT: {world.temp}/v.json"
    launched = {
        "subagent_type": "slice-reviewer",
        "prompt": f"{header}\n{world.order}",
    }
    assert world.say("Agent", launched)[0] == "pass"
    kind = "slice-reviewer"
    world.say("", {}, agent="a7", kind=kind, event="SubagentStart")
    world.transcript("a7", "SLICE: another TREE: none")
    world.say("Bash", {"command": "ls"}, agent="a7", kind=kind)
    with State(world.home) as state:
        agent = state.agent("a7")
    assert (agent.name, agent.tree) == ("one", str(world.tree))
    assert agent.verdict == str(world.temp / "v.json")


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("a; b && c || d | e & f", [["a"], ["b"], ["c"], ["d"], ["e"], ["f"]]),
        ("cat <<'E' > /x\nrm -rf /\nE\nls", [["cat"], ["ls"]]),
        ("echo 'rm -rf /' \"git stash\"", [["echo", "rm -rf /", "git stash"]]),
        ('bash -c "git stash"', [["bash", "-c", "git stash"], ["git", "stash"]]),
        ("sh <<E\ngit gc\nE", [["sh"]]),  # no script is read, nor other code
        ("python3 -c 'git gc'", [["python3", "-c", "git gc"]]),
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


def test_of_a_script_only_its_variables_are_read_until_the_step_is_done(tmp_path: Path):
    (tmp_path / "env.sh").write_text("R=/a/b\ncd /z\ngit stash\n")
    (tmp_path / "x.sh").write_text("git stash\n")
    source, got = shell.commands(". ./env.sh; rm -r $R c", str(tmp_path))
    assert source.words == [".", "./env.sh"]
    assert (got.words, got.dir) == (["rm", "-r", "/a/b", "c"], "/z")
    for step in ("nohup sh ./x.sh &", "./x.sh"):
        (ran,) = shell.commands(step, str(tmp_path))
        # what was looked up or committed is written down with what the script did
        assert [c.words for c in shell.with_scripts([ran])] == [
            ran.words,
            ["git", "stash"],
        ]
