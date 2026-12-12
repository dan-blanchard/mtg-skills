"""The removal row's boundary (ADR-0070's amendment "the removal row: a
planeswalker's ultimate is no removal for the template"), on real cards
(ADR-0056): the owner's ruling of 2026-12-13, "ultimates are out of the
removal row too"."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS, impact, side_share
from mtg_utils._analysis.links.labels import (
    creature_removals,
    is_removal,
    removes,
    removes_for_a_row,
    removes_for_the_row,
)
from mtg_utils.testkit import test_card


def _removal_links(name: str):
    return [
        link
        for link in card_leave_links(test_card(name), side_share("theirs"))
        if removes(link)
    ]


@pytest.mark.parametrize(
    "name",
    [
        # [-6] (loyalty 3): "Destroy up to three target creatures and/or other
        # planeswalkers. ...": counted by the number
        "Sorin, Lord of Innistrad",
        # [-11] (loyalty 5): "Destroy up to six target nonland permanents, ...":
        # counted by the label alone (a noncreature permanent taken outright)
        "Lord Windgrace",
        # [-5] (loyalty 4): "Destroy all other permanents except for lands and
        # tokens."
        "Elspeth Tirel",
    ],
)
def test_a_planeswalker_in_the_row_only_by_its_ultimate_is_out(name):
    """Every removal link is the ultimate: the card stays in the label and
    keeps its removal number, and is out of the row on every measured
    board."""
    card = test_card(name)
    links = _removal_links(name)
    assert links
    assert all(link.ultimate for link in links)
    assert not any(removes_for_the_row(link) for link in links)
    assert is_removal(card)
    for board in BOARDS.values():
        assert not removes_for_a_row(card, board)
        assert creature_removals(card, board) == 0.0
        assert impact(card, board, "theirs")[0] > 0


@pytest.mark.parametrize(
    "name",
    [
        # [-2]: "Target player sacrifices a creature." beside the [-6] piles
        "Liliana of the Veil",
        # [+3]: "Destroy target noncreature permanent." beside the [-9]
        "Nicol Bolas, Planeswalker",
    ],
)
def test_a_planeswalker_whose_other_ability_removes_stays(name):
    card = test_card(name)
    links = _removal_links(name)
    assert {link.ultimate for link in links} == {True, False}
    for board in BOARDS.values():
        assert removes_for_a_row(card, board)
