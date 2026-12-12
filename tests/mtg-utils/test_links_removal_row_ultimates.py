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
from mtg_utils._analysis.roles import removals_a_game
from mtg_utils._card_ir.crosswalk.reads import entering_put, is_ultimate
from mtg_utils._card_ir.trees import trees_for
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


def test_the_events_floor_counts_no_ultimate():
    """The removal row's floor in events (``roles.removals_a_game``) reads the
    links the row counts: Sorin, Lord of Innistrad's [-6] adds no event,
    though his removal number keeps it; Liliana of the Veil's [-6] piles take
    noncreature permanents, which would count her as one removal, and her
    [-2] counts as the number reads it."""
    sorin = test_card("Sorin, Lord of Innistrad")
    liliana = test_card("Liliana of the Veil")
    for board in BOARDS.values():
        assert removals_a_game(sorin, board) == 0.0
        assert impact(sorin, board, "theirs")[0] > 0
        events = removals_a_game(liliana, board)
        assert 0 < events < 1
        assert (
            events == impact(liliana, board, "theirs", accepts=removes_for_the_row)[0]
        )


@pytest.mark.parametrize(
    "name",
    [
        # "Dakkon enters with a number of loyalty counters on him equal to the
        # number of lands you control." (printed loyalty 0)
        "Dakkon, Shadow Slayer",
        # "Ral enters with an additional loyalty counter on him for each
        # instant and sorcery spell you've cast this turn." (printed 2)
        "Ral, Monsoon Mage // Ral, Leyline Prodigy",
    ],
)
def test_a_walker_that_enters_with_counters_it_counts_has_no_ultimate(name):
    """CR 306.5b: a planeswalker enters with its printed loyalty number; a
    walker whose own replacement puts loyalty counters on it as it enters
    (CR 614.1c) starts with no fixed printed number, so no ability of it is
    an ultimate by the read."""
    trees = trees_for(test_card(name))
    loyal = [tree for tree in trees if tree.card_loyalty is not None]
    assert loyal
    for tree in loyal:
        assert entering_put(tree, "loyalty") is not None
        assert not any(is_ultimate(unit, tree) for unit in tree.units)


def test_dakkons_exile_counts_toward_the_removal_row():
    """Dakkon, Shadow Slayer's [-3] "Exile target creature." is no ultimate
    and keeps him in the row on every measured board."""
    card = test_card("Dakkon, Shadow Slayer")
    links = _removal_links("Dakkon, Shadow Slayer")
    assert links
    assert not any(link.ultimate for link in links)
    for board in BOARDS.values():
        assert removes_for_a_row(card, board)
