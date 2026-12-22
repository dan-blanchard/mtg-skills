"""A walker's ultimate that sweeps, and one on a face the card turns into, wait for
their turn as every other ultimate does (ADR-0070's amendment "a walker's ultimate, at
its own turn")."""

import pytest

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("board", "low", "high"), [("LIMITED", 0.15, 0.25), ("BRAWL", 0.06, 0.12)]
)
def test_a_sweeping_ultimate_is_no_wrath_on_arrival(board, low, high):
    # -7 on 5 printed, +1: two turns of plus; 0.0663 uses (Brawl 0.0368) of a sweep of
    # about three (Brawl two) creatures
    got = im.impact(test_card("Liliana, Death's Majesty"), getattr(im, board), "theirs")
    assert low < got[0] < high


def test_a_back_faces_ultimate_waits_too():
    # Chandra, Roaring Flame's -7 (6 to each opponent) on 4 printed: three turns after
    # she turns, one use in about ten of the copies, not one every copy
    card = test_card("Chandra, Fire of Kaladesh // Chandra, Roaring Flame")
    assert life_moved(card, im.LIMITED).theirs < 3


def test_an_emblems_draw_waits_for_the_ultimate():
    # Chandra, Chill of Compliance's -6 on 4 printed: its emblem's card is no card a
    # copy (0.765 read as she lands); the +1's own line is what is left
    got = cards_gained(test_card("Chandra, Chill of Compliance"), im.LIMITED)
    assert got == pytest.approx(0.577, abs=0.01)
