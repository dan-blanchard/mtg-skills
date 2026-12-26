"""An opponent's creature taken, a card exiled from their hand, a swap (ADR-0070's
amendment "a creature taken"): real cards through the public entries, each range
around a value worked by hand from the tables (``impact/again-and-taken/hand.py``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes, takes_impact
from mtg_utils._analysis.links.draw_impact import cards_lost
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, impact
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.takes_impact import creatures_taken
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "board", "gone", "gained"),
    [
        ("Mind Flayer", LIMITED, 5.59, 5.12),  # from the code
        ("Mind Flayer", BRAWL, 4.16, 3.79),
        ("Control Magic", LIMITED, 5.77, 5.28),
        ("Control Magic", BRAWL, 4.11, 3.75),
    ],
)
def test_a_creature_taken_is_two_bodies(name, board, gone, gained):
    got = creatures_taken(test_card(name), board)
    assert got.gone == pytest.approx(gone, abs=0.05)
    assert got.gained == pytest.approx(gained, abs=0.05)
    assert got.status == "quick pass"
    assert not got.life


@pytest.mark.parametrize(
    ("name", "gone"), [("Tractor Beam", 5.77), ("Possession Engine", 5.59)]
)
def test_a_creature_that_cannot_fight_for_you_is_no_body_of_yours(name, gone):
    got = creatures_taken(test_card(name), LIMITED)
    assert got.gone == pytest.approx(gone, abs=0.05)
    assert got.gained == 0


def test_an_aura_that_sets_the_size_gives_that_size():
    small = creatures_taken(test_card("Coerced to Kill"), LIMITED)
    # a 1/1 on your side (4.1), the average creature gone from theirs (5.78)
    assert small.gained == pytest.approx(
        4.38, abs=0.05
    )  # the curve by size, 2026-12-24
    assert small.gone == pytest.approx(5.78, abs=0.05)


@pytest.mark.parametrize(("board", "life"), [(LIMITED, 0.576), (BRAWL, 0.43)])
def test_a_creature_taken_for_a_turn_is_one_attack(board, life):
    got = creatures_taken(test_card("Act of Treason"), board)
    assert got.life == pytest.approx(life, abs=0.02)
    assert not got.gone
    assert not got.gained


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # "Enchant permanent": the Aura takes a land or an artifact as well
        ("Confiscate", takes_impact.NO_CREATURE),
        # power at most the number of creatures you control: a count, unread
        ("Beguiler of Wills", takes_impact.A_NARROWING),
        ("Traumatic Prank", takes_impact.NO_HASTE),
    ],
)
# invariant: a Saga's take has left the list (``test_links_popular_gaps``)
def test_a_take_the_number_does_not_read_says_why(name, word):
    got = creatures_taken(test_card(name), LIMITED)
    assert not got.events
    assert word in got.left


def test_your_turn_is_the_turn_its_player_picks():
    got = creatures_taken(test_card("Jeering Instigator"), LIMITED)
    # "if it's your turn", of a card its player turns face up: every time (0.797)
    assert got.events == pytest.approx(0.797, abs=0.005)


# invariant: the tuner's removal number does not count a creature taken
def test_the_removal_number_does_not_count_a_creature_taken():
    assert impact(test_card("Mind Flayer"), LIMITED, "theirs")[0] == 0


def test_every_line_of_tractor_beam_is_covered():
    lines = ability_classes.classify(card_row(test_card("Tractor Beam"), LIMITED))
    by_unit = {line.unit: line.sub.split(" ")[0] for line in lines if line.unit >= 0}
    # the tap as it enters and the lock on it ride with the creature taken
    assert (by_unit[0], by_unit[2]) == ("N22", "N22")
    assert next(line for line in lines if line.unit == 1).families == "taken"


def test_a_card_exiled_from_their_hand_is_a_card_lost():
    snail = cards_lost(test_card("Skullcap Snail"), LIMITED)
    rats = cards_lost(test_card("Ravenous Rats"), LIMITED)
    assert snail.theirs == pytest.approx(0.828, abs=0.01)
    assert snail.theirs == pytest.approx(rats.theirs)
    assert not any("revealed" in word for word in snail.words)
    assert cards_lost(test_card("Unscrupulous Agent"), BRAWL).theirs > 0.4


def test_a_swap_is_learned_with_the_extra_effects():
    lines = learned_lines(test_card("Kitsune, Dragon's Daughter"), LIMITED)
    assert {line.group for line in lines} == {"extra"}
