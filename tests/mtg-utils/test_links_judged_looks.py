"""The judged sample's looks: how many cards of a KIND a look, a permission or a return
really reaches, by what a deck of the card's own sets holds of the kind.

Each range stands round a figure worked by hand from limited's pinned inputs, about a
tenth either way.
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links.impact import LIMITED, Board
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
    ("name", "low", "high"),
    [
        # the stated half a card a turn out (1.56, .97, .97, .82, 1.14 for any card)
        # times the kind's part of the deck's spells: creatures of power 2 or less .34
        ("Assemble the Players", 0.48, 0.59),
        # Allies .31 of TLA's
        ("Hakoda, Selfless Commander", 0.27, 0.33),
        # instants and sorceries .27 of WOE's
        ("Johann, Apprentice Sorcerer", 0.24, 0.30),
        # artifacts .30
        ("Mm'menon, the Right Hand", 0.22, 0.27),
        # creatures that fly .09 (what flashes, nobody counts: low)
        ("Errant and Giada", 0.08, 0.12),
        # lands, .425 of the deck over its .575 spells
        ("Ka-Zar of the Savage Land", 0.55, 0.67),
        # lands, and Mutants, Ninjas or Turtles, one Or inside another: as good as any
        ("Mikey & Don, Party Planners", 0.88, 1.03),
        # the Dinosaurs of your own that come to your graveyard while it is out, .86
        # creature and other permanent cards x .13 of them x .75 played
        ("Intrepid Paleontologist", 0.07, 0.10),
    ],
)
def test_a_permission_for_a_kind_is_as_good_as_the_kind_is_many(
    name: str, low: float, high: float
) -> None:
    assert low <= figure(name, "card draw", "yours") <= high
