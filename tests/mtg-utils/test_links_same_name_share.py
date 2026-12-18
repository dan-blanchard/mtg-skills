"""A same-name rider reads the token share on singleton boards (ADR-0070's
amendment of that name; the owner's ruling of 2026-12-14), on real cards
(ADR-0056).

"and each other creature with the same name as that creature" (CR 201.2a):
in a Commander or Brawl deck no two cards but basic lands share a name (CR
903.5b, 903.12a), so on those boards the creatures that share a name are
tokens (CR 111.4) or copies, and the narrowing reads the board's own
measured token share, carried as an upper bound. Limited keeps the stated
catch-all half."""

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
from mtg_utils._card_ir.crosswalk.reads import SAME_NAME_PREDICATE
from mtg_utils.testkit import test_card

SAME_NAME = (SAME_NAME_PREDICATE,)


def _rider(name: str):
    (rider,) = [
        link
        for link in counted_links(test_card(name), share=side_share("theirs"))
        if link.narrowed and SAME_NAME_PREDICATE in link.narrowed
    ]
    return rider


@pytest.mark.parametrize("board", [COMMANDER, BRAWL])
def test_a_singleton_board_reads_the_same_name_at_its_token_share(board):
    """The share is the board's own token share, marked carried, and still no
    reading of the narrowing (the whitelist and the timed sweep keep it
    out)."""
    assert board.singleton
    assert board.names(SAME_NAME) == board.token
    assert board.names_carried(SAME_NAME)
    assert not board.reads(SAME_NAME)
    assert board.narrowing_basis(SAME_NAME) == (None, "carried")


def test_limited_keeps_the_stated_half():
    assert not LIMITED.singleton
    assert LIMITED.names(SAME_NAME) == LIMITED.other_narrowing
    assert not LIMITED.names_carried(SAME_NAME)
    assert LIMITED.names_stated(SAME_NAME)


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # cast_by(4) 0.8416 x 3 x 1.64 x 0.29 token share x 0.80 with
        # toughness 4 or less = 0.9606 (hand-recomputation.txt) (before the hold's level; repinned after slice H)
        (
            "Homing Lightning",
            COMMANDER,
            0.680,
            0.724,
        ),  # repinned: hold's level (slice H)
        # cast_by(2) 0.86717 x 4.92 x 0.29 x 0.62 with toughness 3 or less
        # = 0.7671 (before the hold's level; repinned after slice H)
        ("Bile Blight", COMMANDER, 0.585, 0.625),  # repinned: hold's level (slice H)
        # cast_by(4) 0.76671 x 1 x 1.36 x 0.26 x 0.85 = 0.2304 (9.115 turns; repinned after slice L) (before the hold's level; repinned after slice H)
        (
            "Homing Lightning",
            BRAWL,
            0.151,  # repinned: hold's level (slice H)
            0.164,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # cast_by(2) 0.81306 x 1.36 x 0.26 x 0.79 = 0.2271 (9.115 turns; repinned after slice L) (before the hold's level; repinned after slice H)
        ("Bile Blight", BRAWL, 0.164, 0.179),  # repinned: hold's level (slice H)
    ],
)
def test_the_rider_reads_the_token_share(name, board, low, high):
    """The rider link's own number, inside a range around the hand value."""
    card = test_card(name)
    assert low <= card_link_impact(card, _rider(name), board, "theirs") <= high


@pytest.mark.parametrize(
    ("name", "board", "reach", "low", "high"),
    [
        # the rider over the targeted half (0.745, 0.727)
        (
            "Homing Lightning",
            COMMANDER,
            "all",
            0.680,
            0.724,
        ),  # repinned: hold's level (slice H)
        (
            "Bile Blight",
            COMMANDER,
            "all",
            0.585,
            0.625,
        ),  # repinned: hold's level (slice H)
        # under it on Brawl: the targeted half, as before (0.651, 0.658)
        (
            "Homing Lightning",
            BRAWL,
            "one",
            0.437,  # repinned: hold's level (slice H)
            0.451,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Bile Blight",
            BRAWL,
            "one",
            0.484,  # repinned: hold's level (slice H)
            0.499,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # limited unchanged: the targeted half (0.659, 0.657)
        ("Homing Lightning", LIMITED, "one", 0.65, 0.67),
        ("Bile Blight", LIMITED, "one", 0.65, 0.67),
    ],
)
def test_the_number_is_the_better_link(name, board, reach, low, high):
    total, best = impact(test_card(name), board, "theirs")
    assert best.reach == reach
    assert low <= total <= high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # the rider at the stated half on limited, unchanged: 0.5585, 0.5038
        ("Homing Lightning", 0.55, 0.57),
        ("Bile Blight", 0.495, 0.515),
    ],
)
def test_limited_rider_is_unchanged(name, low, high):
    card = test_card(name)
    assert low <= card_link_impact(card, _rider(name), LIMITED, "theirs") <= high


def test_a_card_with_no_same_name_narrowing_is_unchanged():
    """Murder: a plain kill, 0.790 on Commander, 0.729 on Brawl."""
    assert (
        0.620 <= impact(test_card("Murder"), COMMANDER, "theirs")[0] <= 0.636
    )  # repinned: hold's level (slice H)
    assert (
        0.539
        <= impact(test_card("Murder"), BRAWL, "theirs")[0]
        <= 0.554  # repinned: hold's level (slice H)
    )  # repinned: Brawl length 8.225 (slice L)
