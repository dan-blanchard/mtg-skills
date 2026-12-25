"""Guard 3: an agent hands back what is committed, checked and looked up, or says NOT
DONE. The file checks and the verdict reader are another module's: stood in for here."""

from __future__ import annotations

import os
import re
import shlex
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from mtg_utils import slice_kit
from mtg_utils._guards import config, handback
from mtg_utils._guards.selftest import HELD, World
from mtg_utils._guards.state import State

AGENT, KIND = "a1", "slice-builder"


def _read(path: Path, **_: object) -> SimpleNamespace:
    word = path.read_text().strip()
    if word != "MERGE":
        raise ValueError(f"`{word}` is no verdict")
    return SimpleNamespace(head="h" * 40, verdict=word)


@pytest.fixture
def world(tmp_path: Path, monkeypatch) -> World:
    made = World(tmp_path)
    Path(str(made.settings["names"])).write_text("Fauxlight Bat\nMock Ogre\n")
    monkeypatch.setitem(
        sys.modules,
        "mtg_utils._guards.files",
        SimpleNamespace(check_tree=lambda _: []),
    )
    monkeypatch.setitem(
        sys.modules, "mtg_utils._guards.verdicts", SimpleNamespace(read=_read)
    )
    with State(made.home) as state:
        state.started(AGENT, HELD, KIND, "")
        state.adopt(AGENT, "x", "", "", time.time())
        state.record_commit(AGENT, str(made.tree))
    return made


def _hand(world: World, message: str = "Done.", kind: str = KIND) -> str:
    """What is missing; "" where the hand-back goes through (and is written down)."""
    event = {
        "tool_name": "SubagentHandback",
        "tool_input": {"message": message},
        "session_id": HELD,
        "agent_id": AGENT,
        "agent_type": kind,
    }
    with State(world.home) as state:
        settings = config.load(world.home)
        said = handback.guard(event, state, settings)
        if said is None:
            handback.note(event, state, settings)
    return said.why if said else ""


def _placed(world: World, name: str = "", tree: str = "", verdict: str = "") -> None:
    """What the hooks know of the agent: nothing where no launch, no prompt was seen."""
    with State(world.home) as state:
        state.db.execute(
            "update agents set name = ?, tree = ?, verdict = ?", (name, tree, verdict)
        )


def _look_up(world: World, cards=(), rules=(), agent: str = AGENT) -> None:
    with State(world.home) as state:
        state.record_lookup(HELD, agent, "card", list(cards), list(rules), "")


def _commit(world: World, name: str, text: str, code: int | None = 0) -> str:
    path = world.tree / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    head = world.commit(world.tree, name)
    if code is not None:
        with State(world.home) as state:
            state.record_check("pre-review", head, head, code, clean=True)
    return head


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_an_agent_without_a_commit_may_hand_back(world: World):
    (world.tree / "left.py").write_text("another agent's\n")
    assert _hand(world) == ""


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_a_writer_that_forgot_to_commit_is_told(world: World):
    (world.tree / "old.py").write_text("left by the one before\n")
    os.utime(world.tree / "old.py", (1, 1))
    _placed(world, "x", str(world.tree))
    assert _hand(world) == ""
    (world.tree / "new.py").write_text("B = 1\n")
    assert f"{world.tree} holds uncommitted changes: new.py" in _hand(world)


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_what_was_brought_over_is_its_writers_to_look_up(world: World):
    date = "2026-12-01T00:00:00Z"
    (world.tree / "docs").mkdir()
    (world.tree / "docs" / "a.md").write_text("It reads Mock Ogre.\n")
    world.git(world.tree, "add", "-A")
    world.git(world.tree, "commit", "-qm", "another's", f"--date={date}")
    assert _hand(world) == ""
    _commit(world, "docs/b.md", "It reads Fauxlight Bat.\n", code=None)
    said = _hand(world)
    assert "Fauxlight Bat" in said
    assert "Mock Ogre" not in said


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_the_tree_is_clean_and_the_pre_review_ran_on_this_very_commit(world: World):
    head = _commit(world, "mtg-utils/b.py", "B = 1\n", code=None)
    said = _hand(world)
    assert f"no pre-review of {head[:9]} is written down" in said
    # main's kit, whole: a branch's own may be too old to write it down
    kit = f"cd {world.main}/mtg-utils && uv run --offline slice-kit pre-review"
    assert f"`{kit} {world.tree} " in said
    _commit(world, "mtg-utils/b.py", "B = 2\n", code=0)
    assert _hand(world) == ""
    (world.tree / "left.py").write_text("C = 1\n")
    assert "1 uncommitted change(s): left.py" in _hand(world)


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
@pytest.mark.parametrize("declared", [True, False])
def test_the_command_it_gives_is_whole(world: World, monkeypatch, *, declared: bool):
    """The kit's own parser takes the printed line apart: nothing it needs is missing."""
    orders = world.temp / "work" / "drafts" / "orders"
    impact = world.temp / "work" / "impact" / "x"
    world.set(orders=str(orders), kit_root=str(world.temp / "kit root"))
    monkeypatch.setenv("MTG_SKILLS_PLAYED_POOL", str(world.temp / "pool.parquet"))
    if declared:
        impact.mkdir(parents=True)
        (impact / "slice.toml").write_text('name = "x"\n')
    head = _commit(world, "mtg-utils/b.py", "B = 1\n", code=None)
    said = _hand(world)
    lines = [
        shlex.split(found.split("uv run --offline ")[1])
        for found in re.findall(r"`(cd [^`]*)`", said)
    ]
    asked = slice_kit.parser().parse_args(lines[0][1:])
    assert asked.func is slice_kit.cmd_pre_review
    assert (asked.head, head.startswith(asked.base)) == (str(world.tree), False)
    assert asked.root == str(world.temp / "kit root")
    assert asked.pool == str(world.temp / "pool.parquet")
    assert asked.slice == str(impact / "slice.toml")
    assert ("no slice.toml?" in said) is not declared
    if not declared:
        first = slice_kit.parser().parse_args(lines[1][1:])
        assert first.func is slice_kit.cmd_init
        assert (first.name, first.outputs, first.base) == ("x", str(impact), asked.base)


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
@pytest.mark.parametrize("code", [3, 1])
def test_a_pre_review_that_sends_back_is_none(world: World, code: int):
    head = _commit(world, "mtg-utils/b.py", "B = 1\n", code=code)
    assert f"ended {code} on {head[:9]}" in _hand(world)


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_a_pre_review_of_a_tree_with_changes_does_not_count(world: World):
    head = _commit(world, "mtg-utils/b.py", "B = 1\n", code=None)
    with State(world.home) as state:
        state.record_check("pre-review", head, head, 0, clean=False)
    assert "no pre-review of" in _hand(world)


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_documents_alone_need_no_pre_review(world: World):
    _commit(world, "docs/a.md", "Plain words.\n", code=None)
    assert _hand(world) == ""


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_the_file_checks_speak_too(world: World, monkeypatch):
    bad = SimpleNamespace(path="a.py", line=3, why="a list of names", rule="r")
    files = SimpleNamespace(check_tree=lambda _: [bad, bad])
    monkeypatch.setitem(sys.modules, "mtg_utils._guards.files", files)
    _commit(world, "mtg-utils/b.py", "B = 1\n")
    every = f"uv run --offline dev-guards check --tree {world.tree}`)"
    said = _hand(world)
    assert "a.py: a list of names (and 1 more: `cd " in said
    assert every in said


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
@pytest.mark.parametrize(
    ("file", "text"),
    [
        ("tests/t.py", 'CARD = test_card("Mock Ogre")\n'),
        ("tests/t.py", 'NAMES = ("Mock Ogre",)\n'),
        ("docs/a.md", "It reads Mock Ogre wrongly.\n"),
        ("mtg-utils/b.toml", 'why = "as Mock Ogre does"\n'),
    ],
)
def test_a_card_new_to_the_repo_was_looked_up_by_this_agent(world: World, file, text):
    _commit(world, file, text)
    assert 'never looked up: read_cards.py "Mock Ogre"' in _hand(world)
    _look_up(world, ["mock ogre"], agent="another")
    assert "Mock Ogre" in _hand(world)
    _look_up(world, ["mock ogre"])
    assert _hand(world) == ""


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_a_card_the_repo_held_before_is_no_new_one(world: World):
    (world.main / "old.py").write_text('OLD = "Mock Ogre"\n')
    world.commit(world.main, "old")
    world.git(world.tree, "merge", "-q", "--ff-only", "main")
    _commit(world, "tests/t.py", 'CARD = test_card("Mock Ogre")\n')
    assert _hand(world) == ""


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_a_rule_number_new_to_the_repo_was_looked_up(world: World):
    _commit(world, "mtg-utils/b.py", "B = 1  # CR 702.19b, 603.2\n")
    assert "--rule 603.2 --rule 702.19b" in _hand(world)
    _look_up(world, rules=["702.19", "603.2"])
    assert _hand(world) == ""


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_not_done_goes_through_and_is_written_down(world: World):
    head = _commit(world, "mtg-utils/b.py", "B = 1\n", code=None)
    assert _hand(world, "NOT DONE: the tests are left.") == ""
    with State(world.home) as state:
        assert [c.code for c in state.checks("hand-back", head)] == [1]
    with State(world.home) as state:
        state.record_check("pre-review", head, head, 0, clean=True)
    assert _hand(world) == ""
    with State(world.home) as state:
        assert state.checks("hand-back", head)[0].code == 0


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_an_agent_nobody_can_place_says_whose_work_it_is(world: World):
    """Not let through unasked, and not locked out: its own first line, then checked."""
    _placed(world)
    path = world.temp / "v.json"
    kind = "slice-reviewer"
    said = _hand(world, "It stands.", kind=kind)
    assert "do not know whose work this is" in said
    assert "Begin the message with the first line of your launch" in said
    assert "do not know" in _hand(world, "SLICE: r\nIt stands.", kind=kind)
    assert _hand(world, "NOT DONE: half of it.", kind=kind) == ""
    line = f"SLICE: r TREE: none VERDICT: {path}\nIt stands."
    assert f"write your verdict to {path}" in _hand(world, line, kind=kind)
    path.write_text("MERGE")
    assert _hand(world, "It stands.", kind=kind) == ""  # it was told once


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_a_builder_nobody_can_place_is_held_to_the_tree_it_names(world: World):
    _placed(world)
    (world.tree / "left.py").write_text("B = 1\n")
    said = _hand(world, f"SLICE: b TREE: {world.tree}\nIt is built.")
    assert "holds uncommitted changes: left.py" in said
    _placed(world)
    assert _hand(world, "Found it.", kind="Explore") == ""  # nothing to ask of it


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_a_reviewer_leaves_a_verdict_of_its_own(world: World):
    path = world.temp / "v.json"
    _placed(world, "r", verdict=str(path))
    assert f"write your verdict to {path}" in _hand(world, kind="slice-reviewer")
    path.write_text("FINE")
    assert "`FINE` is no verdict" in _hand(world, kind="slice-reviewer")
    path.write_text("MERGE")
    assert _hand(world, kind="slice-reviewer") == ""
    with State(world.home) as state:
        got = state.verdicts("h" * 40)
    assert [(v.verdict, v.kind) for v in got] == [("MERGE", "slice-reviewer")]


# invariant: the hand-back stays as it was; the reviewer's stand-in reader takes a word more
def test_the_hook_asks_every_agent_and_says_how_to_stop(world: World):
    (world.tree / "b.py").write_text("B = 1\n")
    world.commit(world.tree, "b")
    got, said = world.say("SubagentHandback", {"message": "Done."}, agent=AGENT)
    assert got == "refuse"
    assert "slice-kit pre-review" in said
    assert "NOT DONE:" in said
    left = {"message": "NOT DONE: all of it."}
    assert world.say("SubagentHandback", left, agent=AGENT)[0] == "pass"
