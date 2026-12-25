"""The judged sample's mana cards: a card reads its OWN sets' decks, a Saga's mana comes
at its chapter, a line's condition holds for each of its effects, a copy that keeps its
own name meets no legend rule, and a bar on attacking is counted once.

Each range stands round a figure worked by hand from limited's pinned inputs, about a
tenth either way.
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import card_kinds, mana_use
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
    ("name", "family", "part", "low", "high"),
    [
        # ITS OWN SETS' DECKS. Mana for instants and sorceries alone: .458 of SOS's
        # nonland cards for .275 over all, 1.7 times the pooled .38
        ("Abstract Paintmage", "mana", "had a use", 0.61, 0.75),
        # .417 of LTR's: 1.5 times the pooled .19
        ("Pelargir Survivor", "mana", "had a use", 0.27, 0.33),
        # artifacts alone: .286 of DFT's for .104
        ("Guidelight Optimizer", "mana", "had a use", 0.23, 0.29),
        # a Dragon shown from the hand, .038 of AFR's nonland cards: tapped most of the time
        ("Temple of the Dragon Queen", "mana", "tapped entry", -0.31, -0.23),
        # A SAGA'S MANA AT ITS CHAPTER, not on the turn the Saga comes
        ("Summon: G.F. Ifrit", "mana", "had a use", 1.01, 1.24),
    ],
)
def test_reads_the_hand_figure(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high


def test_only_limited_reads_a_cards_own_sets() -> None:
    card = testkit.test_card("Abstract Paintmage")
    home = card_kinds.at_home(card, LIMITED)
    assert dict(home.sets) == {"SOS": 1.0}
    for board in (BRAWL, COMMANDER):
        assert card_kinds.at_home(card, board) is board


# invariant: every card's sets are in the file by set now, and a reader that asked them by
# the card's name alone moved its Brawl figure
def test_a_name_in_a_set_moves_nothing_on_brawl() -> None:
    assert (
        0.043
        < figure("Kastral, the Windcrested", "arrivals", "yours creature", BRAWL)
        < 0.053
    )
    assert card_kinds.asker("Kastral, the Windcrested", LIMITED)
    assert not card_kinds.asker("Kastral, the Windcrested", BRAWL)


def test_the_share_of_spells_is_the_sets_own() -> None:
    home = card_kinds.at_home(testkit.test_card("Abstract Paintmage"), LIMITED)
    kinds = ("instant_sorcery",)
    assert mana_use.kind_share(kinds, 5, home) > mana_use.kind_share(kinds, 5, LIMITED)
