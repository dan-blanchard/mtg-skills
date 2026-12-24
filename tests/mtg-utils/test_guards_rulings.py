"""Guard 4: a ruling names the cards and the rules it was read from."""

from __future__ import annotations

from pathlib import Path

import pytest

from mtg_utils._guards import lookups
from mtg_utils._guards.selftest import HELD, World
from mtg_utils._guards.shell import commands
from mtg_utils._guards.state import State

BARE = "Rules looked up: none, because it is about no rule"
NONE = f"Cards looked up: none, because it is about no card\n{BARE}"


@pytest.fixture
def world(tmp_path: Path) -> World:
    made = World(tmp_path)
    Path(str(made.settings["names"])).write_text(
        "Fauxlight Bat\nMock Ogre\nOgre, Mock\n"
    )
    return made


def _rule(world: World, text: str, title: str = "a title") -> tuple[str, str]:
    note = world.settings["note"]
    command = (
        f"cd /w && python3 -I {note} ruling '{title}' <<'EOF' | tail -1\n{text}\nEOF"
    )
    return world.say("Bash", {"command": command})


def _look_up(world: World, *cards: str, rules: tuple[str, ...] = ()) -> None:
    with State(world.home) as state:
        state.record_lookup(HELD, "", "card", [c.casefold() for c in cards], rules, "")


def test_the_two_lines_are_asked(world: World):
    got, said = _rule(world, "It draws.")
    assert got == "refuse"
    assert "`Cards looked up:" in said
    assert _rule(world, f"It draws.\n{NONE}")[0] == "pass"


def test_a_card_listed_was_looked_up(world: World):
    text = "Mock Ogre draws.\nCards looked up: Mock Ogre\nRules looked up: 121.1"
    said = _rule(world, text)[1]
    assert "not looked up in the last day: Mock Ogre" in said
    assert "rule not looked up in the last day: 121.1" in said
    _look_up(world, "Mock Ogre", rules=("121.1",))
    assert _rule(world, text)[0] == "pass"


def test_a_card_named_is_a_card_listed(world: World):
    _look_up(world, "Mock Ogre", "Ogre, Mock", rules=("121.1",))
    said = _rule(world, f"Fauxlight Bat draws.\n{NONE}")[1]
    assert "named in the text, not in `Cards looked up`: Fauxlight Bat" in said
    assert "Fauxlight Bat" in _rule(world, f"It draws.\n{NONE}", "Fauxlight Bat")[1]
    listed = "Cards looked up: Ogre, Mock; Mock Ogre\nRules looked up: CR 121.1"
    assert _rule(world, f"Ogre, Mock and Mock Ogre (CR 121.1).\n{listed}")[0] == "pass"


def test_a_rule_cited_is_a_rule_listed(world: World):
    assert "not in `Rules looked up`: CR 603.2" in _rule(world, f"CR 603.2.\n{NONE}")[1]
    # with its letter it is a rule's number without `CR` too, a unit's letter is none
    said = _rule(world, f"By 702.19b, for 300.5s and 125.4k.\n{NONE}")[1]
    assert "not in `Rules looked up`: CR 702.19b" in said
    assert "300.5" not in said
    assert "125.4" not in said


def test_without_the_names_only_the_lines_are_checked(world: World):
    Path(str(world.settings["names"])).unlink()
    assert _rule(world, f"Mock Ogre draws.\n{NONE}")[0] == "pass"


@pytest.mark.parametrize(
    "command",
    [
        "cat >> {digest} <<'E'\nx\nE",
        "cd {temp} && echo x >> rulings-digest.md",
        "sed -i '' s/a/b/ {digest}",
        "echo x | tee -a {digest}",
        "cp /x {digest}",
        "python3 - <<'E'\np = Path('{digest}'); s = p.read_text()\ns = 1\np.write_text(s)\nE",
        "python3 -c \"open('{digest}', 'a').write('x')\"",
    ],
)
def test_the_digest_is_written_by_its_program_alone(world: World, command: str):
    digest = str(world.settings["digest"])
    filled = command.replace("{digest}", digest).replace("{temp}", str(world.temp))
    got, said = world.say("Bash", {"command": filled})
    assert got == "refuse"
    assert "note.py ruling" in said
    assert world.say("Edit", {"file_path": digest})[0] == "refuse"


@pytest.mark.parametrize(
    "command",
    [
        "grep -n x {digest} > /tmp/found",
        "python3 - <<'E'\np = Path('{digest}'); s = p.read_text()\nprint(s)\nE",
        "python3 - <<'E'\nPath('/o.md').write_text('see `rulings-digest.md`')\nE",
        "python3 -I {note} finding x <<'E'\nMock Ogre\nE",
    ],
)
def test_reading_the_digest_and_other_notes_are_free(world: World, command: str):
    for mark in ("digest", "note"):
        command = command.replace(f"{{{mark}}}", str(world.settings[mark]))
    assert world.say("Bash", {"command": command})[0] == "pass"


@pytest.mark.parametrize(
    ("command", "answer", "cards", "rules"),
    [
        ("uv run slice-kit card 'Mock Ogre'", "Mock Ogre {1}", ["mock ogre"], []),
        ("rules-lookup --rule 702.19", "702.19b. text", [], ["702.19", "702.19b"]),
        ("rulings-lookup --card 'A // B'", "A // B", ["a", "a // b", "b"], []),
        ("echo slice-kit card 'Mock Ogre'", "Mock Ogre", None, None),
        ("slice-kit card 'Mock Ogre'", "", None, None),
        # the line that says there is none names it too
        ("slice-kit card 'Mock Ogre'", "NO SUCH CARD: Mock Ogre", [], []),
        (
            "slice-kit card 'Mock Ogre' 'Fauxlight Bat'",
            "NO SUCH CARD: Mock Ogre\nFauxlight Bat {2}",
            ["fauxlight bat"],
            [],
        ),
    ],
)
def test_what_counts_as_a_look_up(command, answer, cards, rules):
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "tool_response": {"stdout": answer},
    }
    got = lookups.read(event)
    assert bool(got) == (cards is not None)
    if got:
        assert got[0][1:3] == (cards, rules)


def test_an_answer_that_went_to_a_file_is_read_there(tmp_path: Path):
    (tmp_path / "c.txt").write_text("Mock Ogre {1}\n")
    command = "slice-kit card 'Mock Ogre' > c.txt; head -1 c.txt"
    event = {"tool_input": {"command": command}, "cwd": str(tmp_path)}
    event["_commands"] = commands(command, str(tmp_path))
    assert lookups.read(event)[0][1] == ["mock ogre"]


def test_a_look_up_made_through_the_hook_is_remembered(world: World):
    given = {"command": "uv run slice-kit card 'Mock Ogre'"}
    answer = {"stdout": "Mock Ogre {1}", "stderr": ""}
    world.say("Bash", given, event="PostToolUse", tool_response=answer)
    text = f"Mock Ogre.\nCards looked up: Mock Ogre\n{BARE}"
    assert _rule(world, text)[0] == "pass"
