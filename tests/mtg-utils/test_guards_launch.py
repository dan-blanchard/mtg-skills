"""Guard 1: an agent starts with what it needs and where there is room for it."""

from __future__ import annotations

from pathlib import Path

import pytest

from mtg_utils._guards.selftest import HELD, World
from mtg_utils._guards.state import State


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def _launch(world: World, name: str, tree: object = "none", **given) -> tuple[str, str]:
    kind = given.pop("kind", "slice-planner")
    more = f" VERDICT: {world.temp}/v.json" if kind == "slice-reviewer" else ""
    prompt = given.pop(
        "prompt", f"SLICE: {name} TREE: {tree}{more}\nOrder: {world.order}"
    )
    return world.say("Agent", {"subagent_type": kind, "prompt": prompt, **given})


def test_a_whole_launch_goes_through_and_its_name_is_taken(world: World):
    assert _launch(world, "one", world.tree, kind="slice-builder")[0] == "pass"
    got, said = _launch(world, "one")
    assert got == "refuse"
    assert "`one` was used before" in said


def test_a_refusal_lists_all_that_is_missing(world: World):
    _, said = _launch(world, "", kind="slice-reviewer", prompt="Review.", model="opus")
    for part in ("SLICE:", "TREE:", "VERDICT:", "path of its order", "no `model`"):
        assert part in said


@pytest.mark.parametrize(
    ("given", "why"),
    [
        ({"kind": "general-purpose"}, "effort for a general-purpose is xhigh"),
        ({"effort": "low"}, "effort for a slice-planner is none or xhigh"),
        ({"kind": "claude"}, "no agent of kind `claude`"),
        ({"prompt": "SLICE: x TREE: /nowhere/at-all\n{order}"}, "is no folder"),
        ({"prompt": "SLICE: x TREE: none\n{orders}/gone.md"}, "path of its order"),
    ],
)
def test_what_a_launch_may_not_say(world: World, given: dict, why: str):
    if "prompt" in given:
        filled = given["prompt"].replace("{orders}", str(world.orders))
        given = {**given, "prompt": filled.replace("{order}", str(world.order))}
    got, said = _launch(world, "x", **given)
    assert got == "refuse"
    assert why in said


def test_nobody_is_sent_where_another_works(world: World):
    (world.temp / "gate").mkdir()
    assert "the merge gate's own" in _launch(world, "a", world.temp / "gate")[1]
    said = _launch(world, "b", world.main, kind="slice-builder")[1]
    assert "is the main checkout" in said
    assert _launch(world, "c", world.main)[0] == "pass"  # a planner reads there
    assert _launch(world, "d", world.tree)[0] == "pass"
    assert _launch(world, "e", world.tree)[0] == "pass"  # two readers
    inside = world.tree / "mtg-utils"
    said = _launch(world, "f", inside, kind="slice-builder")[1]
    assert "`d` (slice-planner) is at work in" in said


def test_an_agent_that_stopped_leaves_its_tree_and_its_place(world: World):
    world.set(most_running=1)
    call = {"subagent_type": "slice-builder", "run_in_background": True}
    call["prompt"] = f"SLICE: a TREE: {world.tree}\n{world.order}"
    assert world.say("Agent", call, tool_use_id="u")[0] == "pass"
    begun = {"status": "async_launched", "agentId": "a1"}
    world.say("Agent", call, event="PostToolUse", tool_use_id="u", tool_response=begun)
    got, said = _launch(world, "b")
    assert got == "refuse"
    assert "1 agents run (a); 1 is the most" in said
    world.say("", {}, agent="a1", event="SubagentStop")
    assert _launch(world, "b", world.tree)[0] == "pass"


def test_a_launch_that_failed_holds_nothing(world: World):
    world.set(most_running=1)
    call = {"subagent_type": "Explore", "prompt": "SLICE: a TREE: none"}
    world.say("Agent", call, tool_use_id="u")
    world.say("Agent", call, tool_use_id="u", event="PostToolUseFailure")
    assert world.say("Agent", call)[0] == "pass"


def test_a_message_starts_a_stopped_agent_only_where_there_is_room(world: World):
    world.set(most_running=1)
    for agent in ("a1", "a2"):
        world.say("", {}, agent=agent, event="SubagentStart")
    world.say("", {}, agent="a1", event="SubagentStop")
    assert world.say("SendMessage", {"to": "a2", "message": "x"})[0] == "pass"
    assert world.say("SendMessage", {"to": "main", "message": "x"}, agent="a2")[0] == (
        "pass"
    )
    got, said = world.say("SendMessage", {"to": "a1", "message": "x"})
    assert got == "refuse"
    assert "starts `a1` again, and 1 agents run" in said


def test_a_message_starts_no_agent_in_a_tree_another_took_over(world: World):
    """The one that stopped, its tree given to the next: the message would set both to
    work there."""
    kind = "slice-builder"
    for name, agent in (("one", "a1"), ("two", "a2")):
        assert _launch(world, name, world.tree, kind=kind)[0] == "pass"
        world.say("", {}, agent=agent, event="SubagentStart")
        if agent == "a1":
            world.say("", {}, agent=agent, event="SubagentStop")
    for to in ("a1", "one"):
        got, said = world.say("SendMessage", {"to": to, "message": "go on"})
        assert got == "refuse"
        assert f"starts `{to}` again, and `two` ({kind}) is at work in" in said
    world.say("", {}, agent="a2", event="SubagentStop")
    assert world.say("SendMessage", {"to": "a1", "message": "go on"})[0] == "pass"


def test_no_launch_on_a_full_disk_or_at_the_usage_line(world: World):
    world.set(least_free_gb=10**9)
    assert "GB of disk is free" in _launch(world, "a")[1]
    world.set(least_free_gb=0)
    world.quota.write_text("print('weekly 96%: STOP'); raise SystemExit(3)\n")
    assert "at his line (weekly 96%: STOP)" in _launch(world, "a")[1]
    world.quota.write_text("print('fine')\n")
    assert "at his line" in _launch(world, "a")[1]  # one reading serves ten minutes
    with State(world.home) as state:
        state.keep("usage", "0 weekly 40%")
    assert _launch(world, "a")[0] == "pass"


def test_a_usage_that_cannot_be_read_launches_nothing(world: World):
    world.quota.write_text("raise ValueError\n")
    assert "usage could not be read" in _launch(world, "a")[1]


def test_the_order_says_where_and_nothing_else_makes_a_tree(world: World):
    world.order.write_text(f"# Order\nYOUR TREE: {world.tree}, branch x.\n")
    got, said = _launch(world, "a")
    assert got == "refuse"
    assert f"its order says TREE: {world.tree}, the launch TREE: none" in said
    assert "no `isolation`" in _launch(world, "a", world.tree, isolation="worktree")[1]
    assert _launch(world, "a", world.tree)[0] == "pass"


def test_a_workflow_needs_room_as_a_launch_does(world: World):
    world.set(most_running=1)
    assert world.say("Workflow", {"script": "x"})[0] == "pass"
    _launch(world, "a")
    assert "a workflow starts agents of its own" in world.say("Workflow", {})[1]


def test_two_launches_at_once_count_each_other(world: World):
    from concurrent.futures import ThreadPoolExecutor

    world.set(most_running=2)
    with ThreadPoolExecutor(5) as pool:
        got = list(pool.map(lambda k: _launch(world, f"n{k}")[0], range(5)))
    assert sorted(got) == ["pass", "pass", "refuse", "refuse", "refuse"]
    with State(world.home) as state:
        assert len(state.running(90)) == 2
    assert (world.home / "sessions" / HELD).exists()
