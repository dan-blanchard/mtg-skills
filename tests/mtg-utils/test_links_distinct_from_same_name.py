"""A same-name rider typed with "other than the target" reads like the others
(ADR-0070's amendment of that name; the owner's decision of 2026-12-14), on
real cards (ADR-0056).

"Destroy target nonland permanent and all other permanents with the same name
as that permanent" (CR 201.2a): every same-name rider says "other", and phase
types it on some (a ``DistinctFrom`` beside ``SameNameAsParentTarget``) and not
on others. Beside the same name the ``DistinctFrom`` adds no second share: the
pair reads as the same name alone on every board, and a ``DistinctFrom`` with
no same name beside it keeps its stated half."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    card_link_impact,
    counted_links,
    impact,
    side_share,
)
from mtg_utils._card_ir.crosswalk.reads import (
    DISTINCT_FROM_PREDICATE,
    SAME_NAME_PREDICATE,
)
from mtg_utils.testkit import test_card

SAME_NAME = (SAME_NAME_PREDICATE,)
PAIR = (DISTINCT_FROM_PREDICATE, SAME_NAME_PREDICATE)


def _rider(name: str):
    (rider,) = [
        link
        for link in counted_links(test_card(name), share=side_share("theirs"))
        if link.narrowed and SAME_NAME_PREDICATE in link.narrowed
    ]
    return rider


@pytest.mark.parametrize("board", [COMMANDER, BRAWL, LIMITED])
def test_the_pair_reads_as_the_same_name_alone(board):
    """Share, mark, reading and timed basis all as the same name alone."""
    assert board.names(PAIR) == board.names(SAME_NAME)
    assert board.names_carried(PAIR) == board.names_carried(SAME_NAME)
    assert board.names_stated(PAIR) == board.names_stated(SAME_NAME)
    assert board.reads(PAIR) == board.reads(SAME_NAME)
    assert board.narrowing_basis(PAIR) == board.narrowing_basis(SAME_NAME)


@pytest.mark.parametrize("board", [COMMANDER, BRAWL])
def test_the_pair_is_still_carried_on_a_singleton_board(board):
    assert board.names(PAIR) == board.token
    assert board.names_carried(PAIR)
    assert not board.reads(PAIR)
    assert board.narrowing_basis(PAIR) == (None, "carried")


@pytest.mark.parametrize("board", [COMMANDER, BRAWL, LIMITED])
def test_a_distinct_from_alone_keeps_its_stated_half(board):
    alone = (DISTINCT_FROM_PREDICATE,)
    assert board.names(alone) == board.other_narrowing
    assert board.names_stated(alone)
    assert not board.reads(alone)


@pytest.mark.parametrize(
    ("name", "low", "high", "lasts"),
    [
        # cast_by(3), an instant or sorcery, 0.8568 x 3 opponents x 1.64
        # creatures x 0.29 token share x 1.0 (a destroy) = 1.2225 (before the hold's level; repinned after slice H)
        # (hand-recomputation.txt); the second half kept read 0.611, under
        # the targeted half 0.790
        ("Maelstrom Pulse", 0.949, 0.996, 1.0),  # repinned: hold's level (slice H)
        # cast_by(3), another permanent, 0.8691 x 3 x 1.64 x 0.29 x 1.0
        # (an exile) = 1.2400; before 0.727, its targeted half (before the hold's level; repinned after slice H)
        # the number counts the exile for the share the Sphere stays (an exile
        # until the card leaves): 1.024 x 0.947 = 0.969 by hand
        ("Detention Sphere", 0.999, 1.05, 0.947),  # repinned: hold's level (slice H)
    ],
)
def test_the_rider_is_the_number_on_commander(name, low, high, lasts):
    card = test_card(name)
    rider = card_link_impact(card, _rider(name), COMMANDER, "theirs")
    assert low <= rider <= high
    assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(
        rider * lasts, abs=1e-3
    )


def test_the_rider_reads_the_token_share_on_brawl():
    """cast_by(3) 0.79149 x 1 x 1.36 x 0.26 x 1.0 = 0.2799 (0.140 with the
    second half), under the targeted half, which stays the number."""
    card = test_card("Maelstrom Pulse")
    assert (
        0.203  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        <= card_link_impact(card, _rider("Maelstrom Pulse"), BRAWL, "theirs")
        <= 0.218  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
    )


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # a DistinctFrom with no same name beside it ("each other creature"
        # of a damage sweep): unchanged by this reading, 0.6696 and 0.7161
        # before and after (Alpha Brawl read 1.9386 until its sweep counted
        # one player's creatures: "a same-name rider that takes one player's
        # permanents counts one player")
        # phase types the chosen creature's own fight back since v0.155.0: the sweep
        # of .54 and the target itself, .55
        ("Alpha Brawl", 1.0, 1.2),
        ("Mutiny", 0.592, 0.618),  # repinned: hold's level (slice H)
    ],
)
def test_a_distinct_from_card_with_no_same_name_is_unchanged(name, low, high):
    assert low <= impact(test_card(name), COMMANDER, "theirs")[0] <= high
