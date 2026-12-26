"""Packet effects-1: a second one-turn effect under a condition beside a first one with
none (row R2B.second), a card in a graveyard cast once more, a copy of a noncreature
permanent, a card that comes back as no creature, the stun counter only the casts that
pay put on, and a card's own leaving added to its entering."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.answers import typed
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

#: The classes of a line somebody reads: priced, learned, counted elsewhere, a zero.
READ = {"A", "W", "N", "G"}


def _figure(name: str, family: str, part: str) -> float:
    fam = next(f for f in fm.FAMILIES if f.name == family)
    got = fm.read_by_face(fam, test_card(name), LIMITED, None)
    return next((g.value for g in got if part in g.part), 0.0)


# the hand figure a tenth either way; each from the pinned rows of figures.md
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # trick rows: +2/+2 .352, with flying .360, you have an Ally .69 of its casts
        ("Yip Yip!", "boost", "damage", 0.34, 0.38),
        # kept: .214, with flying .233
        ("Yip Yip!", "boost", "kept", 0.21, 0.24),
        # "has a counter on it": .4, one of your 2.1 creatures has one (wave1-mends)
        ("Revelation of Power", "boost", "damage", 0.34, 0.38),
        # +3/+2 .662, with trample 1.242, a legendary creature .32
        ("Gimli's Fury", "boost", "damage", 0.80, 0.90),
        # +2/+0 .662 where a Treasure is there, tokens in: .073 to .080 of the games on
        # turns 6 and 7, .051 to .065 on 3 to 5 (`board_counts.json`)
        ("Price of Loyalty", "boost", "damage", 0.034, 0.056),
        # +1/+1 .569, and double strike (1.7 a round, half a round) on .58 uses, five
        # mana spent on .17 of them
        (
            "Expressive Firedancer",
            "boost",
            "yours",
            0.273,
            0.333,
        ),  # the step on the same creature, 2026-12-25
        # enters .88 (cast, delivered); leaves .69 (its own {3}{U} sacrifice) with a
        # creature to tap
        ("Sewer-veillance Cam", "taps", "tapped", 1.32, 1.61),
        ("Sewer-veillance Cam", "effect_events", "Untap", 1.41, 1.73),
        # a three-mana creature enters .837, an instant or sorcery in the graveyard on
        # .20 .38 .56 .70 of own turns 3 to 6 (wave1-mends): .54
        ("Slickshot Lockpicker", "effect_events", "graveyard", 0.41, 0.50),
        # a one-mana spell cast .781, on later turns: .62
        ("Flashback", "effect_events", "graveyard", 0.43, 0.53),
    ],
)
def test_a_figure_is_the_hand_figure(name, family, part, low, high):
    assert low <= _figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "unit"),
    [
        ("Yip Yip!", 0),
        ("Price of Loyalty", 0),
        ("Might of the Meek", 0),
        ("Faerie Fencing", 0),
        ("Hazardroot Herbalist", 0),
        ("Strider, Ranger of the North", 0),
        ("Full Bore", 0),
        ("Rush the Room", 0),
        ("Crimestopper Sprite", 1),
        ("Stall for Time", 0),
        ("Unable to Scream", 1),
        ("Adagia, Windswept Bastion", 1),
        ("Donatello, Gadget Master", 0),
        ("Tom, Bert, and William", 1),
        ("Cursecloth Wrappings", 0),
    ],
)
def test_the_line_is_read(name, unit):
    lines = ac.classify(fm.card_row(test_card(name), LIMITED))
    mine = next(a for a in lines if a.unit == unit)
    assert mine.cls in READ
    assert not mine.silent


@pytest.mark.parametrize(
    ("name", "unit"),
    [
        # "the third time this ability has resolved this turn": far below .7, uncounted
        # (a second creature entering is counted: Venom Connoisseur, test_links_p4_effects)
        ("Inner-Flame Igniter", 0),
        # a copy of ITSELF, a Vehicle: neither a creature's body nor a learned copy
        # (Gruff Triplets, a creature, is read now: test_links_p3_effects)
        ("Phoenix Fleet Airship", 0),
    ],
)
# invariant: a near miss stays open
def test_a_near_miss_stays_open(name, unit):
    lines = ac.classify(fm.card_row(test_card(name), LIMITED))
    assert next(a for a in lines if a.unit == unit).cls not in READ


@pytest.mark.parametrize(
    ("name", "kind", "side", "low", "high"),
    [
        # a creature card that dies and comes back: the copies seen that die (wave1-mends)
        ("Enduring Curiosity", "back-no-creature", "benefit", 0.36, 0.44),
    ],
)
def test_a_learned_line_has_its_amount(name, kind, side, low, high):
    got = [
        line for line in learned_lines(test_card(name), LIMITED) if line.kind == kind
    ]
    assert [line.side for line in got] == [side]
    assert low <= got[0].amount <= high


def test_a_keyword_for_a_creature_is_no_graveyard_cast():
    names = {
        name: typed(trees_for(test_card(name))[0].units[at])
        for name, at in (("Songcrafter Mage", 0), ("Yip Yip!", 0))
    }
    assert "GenericEffect/AddKeyword/graveyard" in names["Songcrafter Mage"]
    assert "GenericEffect/AddKeyword/graveyard" not in names["Yip Yip!"]
