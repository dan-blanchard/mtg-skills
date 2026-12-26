"""An event that waits for a creature type of yours, on Brawl and Commander: half of
your creatures' (ADR-0070's amendment of the same name). The hand figures: the turns a
copy is out times what all your creatures bring on each (``how_often.sides``) times
one half, "nontoken" at its own share beside it."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import errs, how_often
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, bodies

HALF = "STATED (G800): half your creatures, stated"


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # an Angel dies: .391 (.021 at the average deck's share, .55 at .7)
        ("Bishop of Wings", 0.37, 0.41),
        # another nontoken Elf goes to your graveyard: .560 (.71 with its tokens)
        ("Prowess of the Fair", 0.53, 0.59),
        # itself .306, another nontoken Zombie .294
        ("Headless Rider", 0.58, 0.62),
        # a turn with a Goblin or Orc among the attackers: .482
        ("Mordor Trebuchet", 0.46, 0.50),
        # another nontoken Dragon enters: .298 (.37 with its tokens)
        ("Lathliss, Dragon Queen", 0.28, 0.32),
        # an Elf spell cast: .385
        ("Lys Alana Huntmaster", 0.37, 0.43),
    ],
)
def test_a_type_of_yours_is_half_of_your_creatures(name, low, high):
    assert low <= bodies(testkit.test_card(name), COMMANDER) <= high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # yours .365, its own death .255, three opponents' Clerics .14
        ("Rotlung Reanimator", 0.72, 0.80),
        # your nontoken Elves .519, theirs 4.47 creature spells at .077: .343
        ("Wirewood Hivemaster", 0.82, 0.91),
    ],
)
def test_an_opponents_creature_of_the_type_keeps_the_average_share(name, low, high):
    assert low <= bodies(testkit.test_card(name), COMMANDER) <= high


def test_an_opponents_event_alone_is_no_half():
    theirs = how_often.Event("dying:their_creature_leaves", of="Subtype:Zombie")
    yours = replace(theirs, row="dying:leaves_creature")
    assert how_often.half_of(theirs, 5, COMMANDER) is None
    assert how_often.half_of(yours, 5, COMMANDER) == pytest.approx(0.5)
    assert how_often.narrow_share(theirs, 5, COMMANDER) < 0.1


def test_where_the_average_deck_has_more_of_the_types_that_stands():
    """A spell of one of an outlaw's five types: .824 over Double Down's stay in the
    average deck of the sets that ask for them; half of your creature spells is .618."""
    row = "+".join(f"enters:Subtype:{one}" for one in OUTLAWS)
    counted = how_often.sides(row, COMMANDER, 5)
    of_one = how_often.on_turn(how_often.Event(ELF, nontoken=True), COMMANDER, 5)
    cast = how_often.on_turn(how_often.Event(row, nontoken=True), COMMANDER, 5)
    assert sum(cast) == pytest.approx(sum(counted))
    assert sum(how_often.sides(ELF, COMMANDER, 5)) < sum(of_one) < sum(counted)


OUTLAWS = ("Assassin", "Mercenary", "Pirate", "Rogue", "Warlock")
ELF = "enters:Subtype:Elf"


# invariant: limited counts each type, and its figures stand
def test_limited_reads_the_counted_share():
    asked = how_often.Event("dying:leaves_creature", of="Subtype:Zombie", nontoken=True)
    assert how_often.half_of(asked, 5, LIMITED) is None
    assert 0.03 <= bodies(testkit.test_card("Bishop of Wings"), LIMITED) <= 0.06


# invariant: "artifact creature" is no creature type: the average deck's share, LOW for
# a deck of them
@pytest.mark.parametrize("board", [BRAWL, COMMANDER])
def test_an_artifact_creature_is_no_type(board):
    assert 0.03 <= bodies(testkit.test_card("The Master, Gallifrey's End"), board) < 0.1


def _words(name, board, family):
    read = vr.card_readout(testkit.test_card(name), board)
    assert not read.errors
    [fam] = [one for one in read.families if one.family == family]
    return {word for figure in fam.figures for word in figure.words}


def test_the_sheet_says_half_your_creatures():
    assert errs.said([errs.HALF_OF_A_TYPE]) == (HALF,)
    assert HALF in _words("Bishop of Wings", COMMANDER, "tokens")
    assert HALF not in _words("Bishop of Wings", LIMITED, "tokens")
    # the average deck's word gives way to it
    low = {w for w in _words("Bishop of Wings", COMMANDER, "life") if "R2E.kind" in w}
    assert not low
    # a boost of one turn on an attack is read by its delivery, never by the type
    assert HALF not in _words("Atarka, World Render", COMMANDER, "boosts")


def test_a_cheaper_spell_of_a_type_says_it_too():
    said = _words("Goblin Warchief", COMMANDER, "cost changes")
    assert any("half your creatures" in word for word in said)
