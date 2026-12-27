"""The mends of p4-bodies-1: a spell cast only beside another, a creature that goes
home each turn. Every range is a hand
figure a tenth either way, worked from limited's pinned figures."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import (
    animated,
    card_kinds,
    cast_when,
    counter_impact,
    quick_pass,
)
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.ways import as_cast


def _around(hand: float) -> tuple[float, float]:
    return hand * 0.9, hand * 1.1


def _figure(name: str, family: str, part: str) -> float:
    for one in value_readout.card_readout(testkit.test_card(name), LIMITED).families:
        if one.family == family:
            for figure in one.figures:
                if figure.part == part:
                    return figure.value
    return 0.0


def test_a_spell_cast_only_beside_another_waits_for_a_turn_with_two() -> None:
    card = testkit.test_card("Illusory Angel")
    there = cast_when.shares(card, LIMITED)
    # a mana over its own three at the least: never on turns 1 to 3
    assert not any(there[:4])
    # the counted share of turns with a creature cast that hold a second spell
    assert there[4] == pytest.approx(0.226, abs=0.01)
    assert there[7] == pytest.approx(0.443, abs=0.01)
    # held copies .37 .39 .34 .26 .18 .12 ... on turns 4 to 9 at those shares: .08 .13
    # .14 .11 .08 .05 .03 .02 .01, of .837 on its own curve
    low, high = _around(0.67)
    assert low < bp.arrived(card, as_cast(card, LIMITED)) < high
    # 1.6 turns out at a large flier's 8.2 to 9.2, the first one half: 13.3
    got = animated.presence(card, as_cast(card, LIMITED))
    assert 12.0 < got.value < 14.6
    assert cast_when.BESIDE_ROW in got.marks
    assert quick_pass.row(cast_when.BESIDE_ROW)["example"] == "Illusory Angel"


def test_a_creature_with_no_cast_condition_waits_for_nothing() -> None:
    card = testkit.test_card("Serra Angel")
    assert cast_when.row_of(card) == ""
    assert as_cast(card, LIMITED) is card_kinds.at_home(card, LIMITED)


@pytest.mark.parametrize("name", ["Fleeting Effigy"])
def test_a_creature_that_goes_home_each_turn_attacks_and_never_blocks(
    name: str,
) -> None:
    # a 2/2's rents on turns out .38 .41 .41 .38 .33 .26 .19 .13 (turns 3 to 10) less what
    # a defender's blocks bring there (the curve by size, 2026-12-24): 10.6
    low, high = _around(10.6)
    assert low < _figure(name, "creature body", "yours") < high
    # cast again for {R} on .42 of its 3.4 later turns, .5 of a mana that had a use
    low, high = _around(-0.71)
    assert high < _figure(name, "creature body", "cast again, its mana") < low
    # nothing of yours is removed: the return is the body's
    assert _figure(name, "removal", "yours") == 0
    # Dust Stalker goes home only with no other colourless creature: read as before
    assert not bp.card_body(testkit.test_card("Dust Stalker")).goes_home


def test_a_creature_that_may_be_a_copy_is_the_better_of_the_two() -> None:
    # {3}{U}, a 2/2: the better of itself on the curve and your average creature's
    # 7.1 of a Clone's on the .92 of its casts with one of yours to copy, turn by turn
    low, high = 7.4, 8.1
    assert low < _figure("Visage Bandit", "creature body", "yours") < high
    # one cast for X copies what cost no more than was spent on it: the same, its X paid
    bird = animated.becomes(testkit.test_card("Mockingbird"))
    assert bird is not None
    assert bird.kind == animated.MAY_COPY


def test_a_token_without_an_ability_of_its_own_is_a_body_for_good() -> None:
    assert counter_impact.token_given_up(testkit.test_card("Serra Angel"), LIMITED) == 0


def test_a_modified_creatures_death_is_a_share_of_the_deaths() -> None:
    # .908 creatures of yours leave while it is out (event_rates), .79 of them dying
    # (Board.your_deaths over your_leaves), .2 with a counter, a 2/2 for what is left of
    # the game each (7.0), x .95: .986
    got = _figure("Guardian of the Forgotten", "bodies made (no token)", "yours")
    assert 1.28 < got < 1.55  # the curve by size, 2026-12-24


def test_two_halves_of_one_card_are_options() -> None:
    # one copy is cast as either: the land beside the trick, the sorcery beside the body
    card = testkit.test_card("Legion Leadership // Legion Stronghold")
    read = value_readout.option_readouts(card, LIMITED)
    assert [one.option.option for one in read if one.option is not None] == [0, 1]
    # doubling the average creature's power and first strike is Sure Strike's +3/+0 and
    # first strike at the same mana, one read as the other
    part = "yours, kept by a trick"
    doubled = _figure("Legion Leadership // Legion Stronghold", "boosts", part)
    assert doubled == pytest.approx(_figure("Sure Strike", "boosts", part), rel=0.1)
