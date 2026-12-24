"""Brawl's game length from the data (ADR-0070's amendment "Brawl's game length
from the data", slice L): ``data/board_length.json`` and the re-modelled Brawl
rows of ``data/arrival.json`` are the output of
``~/mtg/tuner-work/cause-graph/impact/brawl-length/brawl_length.py`` (digests
pinned). The BRAWL board reads Untapped's Historic Brawl cards seen a game
(14.725031, measured) and the own turns they allow with no extra draws, 8.225,
an UPPER BOUND (stated). Every hand value below is the arithmetic of
``impact/brawl-length/hand_values.py`` over the data files (``hand_values.txt``),
never the package's output; limited and Commander do not move."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    board_length,
    cast_by,
    impact,
)
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils.testkit import test_card


def _digest(name: str) -> str:
    return hashlib.sha256(files("mtg_utils").joinpath(name).read_bytes()).hexdigest()


def test_the_length_file_is_the_scripts_byte_for_byte():
    assert _digest("data/board_length.json") == (
        "e72184248ecb81dc787be83a61d0e6ce3221d44b2226f3115159b8bcfd3c9177"
    )


# ``data/arrival.json`` is slice H's output since the hold's level was fitted
# (``brawl_hold.py`` over this slice's file, 07e0d681...): its digest is pinned
# in ``test_links_brawl_hold.py``.


def test_brawls_length_is_the_bound():
    """T = 14.725031 - 6.5 = 8.225031 own turns (a game over T turns shows
    7 + T - 0.5 cards with no extra draw); the stored curve sums to 8.225030."""
    assert BRAWL.turns == pytest.approx(8.225, abs=0.001)
    assert BRAWL.cards_seen == pytest.approx(14.725, abs=0.0005)
    assert BRAWL.reaches == tuple(board_length("brawl")["reaches"])


def test_the_curve_is_todays_squeezed_in_time():
    """reaches[7] = R(7 / k), k = 0.908206: 7 / k = 7.7075, between the old
    curve's 0.751 (turn 7) and 0.605 (turn 8): 0.751 + 0.7075 x (0.605 -
    0.751) = 0.6477. Turn 3 now ends a few games (1 - 0.303 x 0.005 =
    0.9985); none reaches turn 20 (20 / k is past 21)."""
    assert BRAWL.reaches[7] == pytest.approx(0.6477, abs=0.0001)
    assert BRAWL.reaches[3] == pytest.approx(0.9985, abs=0.0001)
    assert BRAWL.reaches[20] == 0
    assert all(b <= a for a, b in zip(BRAWL.reaches, BRAWL.reaches[1:], strict=False))


def test_each_part_says_what_it_is():
    status = board_length("brawl")["status"]
    assert status["cards_seen"].startswith("measured")
    assert status["reaches"].startswith("stated")
    assert "upper bound" in status["reaches"]
    # the rows' level is slice H's since (``test_links_brawl_hold.py``)
    assert BRAWL.arrival.name.startswith("fitted:")
    assert board_length("commander") == {}


def test_a_two_drop_creatures_cast_share():
    """The new creature|2 row summed over the turns the board keeps:
    0.89531 (it was 0.90342)."""
    assert (
        0.751 <= cast_by(2, BRAWL, "creature") <= 0.755
    )  # repinned: hold's level (slice H)


@pytest.mark.parametrize(
    ("name", "read", "low", "high"),
    [
        # 3 mana a turn x the other|5 row's turns out from the cast turn, the
        # rock's stay: 3 x 2.6786 = 8.0357 (it was 9.4203) (before the hold's level; repinned after slice H)
        ("Gilded Lotus", "mana", 5.65, 5.77),  # repinned: hold's level (slice H)
        # 0.95 x the other|3 row's turns out from the next turn: 2.0504 (2.3270)
        ("Phyrexian Arena", "draw", 1.67, 1.72),  # repinned: hold's level (slice H)
        # 0.95 x the creature|2 cast share 0.89531: 0.8505 (0.8582)
        ("Elvish Visionary", "draw", 0.712, 0.719),  # repinned: hold's level (slice H)
        # the kill level 0.915 x the removal|3 cast share 0.75080: 0.686982
        # (0.729054)
        ("Murder", "kill", 0.539, 0.554),  # repinned: hold's level (slice H)
    ],
)
def test_the_real_cards_on_brawl(name, read, low, high):
    card = test_card(name)
    if read == "mana":
        value = mana_made(card, BRAWL)
    elif read == "draw":
        value = cards_gained(card, BRAWL)
    else:
        value = impact(card, BRAWL, "theirs")[0]
    assert low <= value <= high


_STAYS = {
    "creature": "creature",
    "other permanent": "other",
    "instant or sorcery": "spell",
}

#: Each row of ``arrival.json`` summed over the turns the board's reaches keep
#: (``hand_grid.json``), mana values 0 to 7; the slice moves none of them.
_GRID = {
    "limited": {
        "creature": (
            0.8547,
            0.9032,
            0.8735,
            0.8398,
            0.7953,
            0.7441,
            0.6050,
            0.6187,
        ),  # from the code
        "other permanent": (
            0.7955,
            0.8806,
            0.83,
            0.8058,  # from the code
            0.6896,  # from the code
            0.6699,  # from the code
            0.5503,
            0.5576,  # from the code
        ),
        "instant or sorcery": (
            0.5959,
            0.7808,
            0.7823,
            0.7628,
            0.738,
            0.6744,
            0.6578,
            0.5264,
        ),
    },
    "commander": {
        "creature": (
            0.7647,
            0.8551,
            0.7728,
            0.6852,
            0.6269,
            0.5825,
            0.5208,
            0.4548,
        ),
        "other permanent": (
            0.937,
            0.8461,
            0.8171,
            0.7176,
            0.6453,
            0.5927,
            0.5766,
            0.6177,
        ),
        "instant or sorcery": (
            0.5729,
            0.7269,
            0.6842,
            0.6816,
            0.6153,
            0.5534,
            0.5666,
            0.6446,
        ),
    },  # repinned: hold's level (slice H)
}


@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_limited_does_not_move_and_commanders_grid_is_pinned(board):
    for cls, cells in _GRID[board.name].items():
        for mv, hand in enumerate(cells):
            assert cast_by(mv, board, _STAYS[cls]) == pytest.approx(
                hand, abs=0.00006
            ), (
                cls,
                mv,
            )
