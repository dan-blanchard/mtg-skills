"""Mends of the third review of the next line.

Each range stands round a figure worked by hand from the pinned inputs, about a tenth
either way.
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, Board
from mtg_utils._analysis.value_readout import card_readout


def figure(name: str, family: str, part: str, board: Board = LIMITED) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # .76 was counted on an instant HELD until its attacker comes. Desert is used
        # turn after turn and needs an attacker each turn: the line's base reading
        ("Desert", LIMITED, 0.72, 0.82),
        ("Desert", BRAWL, 1.13, 1.38),
        ("Desert", COMMANDER, 0.89, 1.08),
        # near misses, the card given up for one use: .76 of the plain ability
        ("Eiganjo, Seat of the Empire", LIMITED, 0.50, 0.60),
        ("Gideon's Memorial", LIMITED, 0.51, 0.62),
    ],
)
def test_an_attacker_is_waited_for_once(
    name: str, board: Board, low: float, high: float
) -> None:
    assert low <= figure(name, "removal", "theirs", board) <= high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # "destroy target attacking or blocking creature with power 3 or less": the
        # plain kill's share of that power (.722) times .76
        ("Puncturing Light", 0.52, 0.58),
        # a near miss with the one limit: unmoved
        ("Kill Shot", 0.52, 0.58),
    ],
)
def test_a_combat_limit_stands_beside_another(
    name: str, low: float, high: float
) -> None:
    assert low <= figure(name, "removal", "theirs") <= high


def test_a_trigger_waits_for_nobody() -> None:  # invariant: an edge of the combat share
    # "Whenever combat damage is dealt to you ..., destroy target attacking creature":
    # the attacker is there; with the share it would read .76 of this (.27)
    assert 0.32 <= figure("Vengeful Pharaoh", "removal", "theirs") <= 0.38


def test_a_noncreature_keeps_its_stay() -> None:  # invariant: an edge of as_it_ends
    # "enters or is put into a graveyard from the battlefield, draw a card": only a
    # creature with a trigger on its own death is counted leaving more often
    assert 0.99 <= figure("Ichor Wellspring", "card draw", "yours") <= 1.08


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # "You may sacrifice an artifact or discard a card. If you do, ...": the
        # payment is the condition. Two cards, .78 casts x .95 x (2 - .75 x .97)
        ("Vision of Love", 0.91, 1.0),
        # one card: .87 casts x (1 - .75 x .99)
        ("K'un-Lun Warrior", 0.20, 0.26),
        # an attack each: .81 uses a copy x (.95 - three quarters of a card x .9)
        ("Reckless Detective", 0.20, 0.26),
        # a near miss, both arms priced already: unmoved
        ("Highway Robbery", 0.91, 1.0),
    ],
)
def test_a_price_of_two_arms_is_asked_once(name: str, low: float, high: float) -> None:
    assert low <= figure(name, "card draw", "yours") <= high
