"""A made body's counted N (ADR-0070's amendment "how many of a kind you have"): an
incubate's or an earthbend's counters at the levels of what they count, on real
cards, inside a range around a figure worked by hand first."""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links.bodies import card_made_body_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED


def _made(name: str, board) -> mb.Made:
    return mb.made_bodies(testkit.test_card(name), board)


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # by hand 18 and 12.5: two bodies of 4 to 6 counters a turn after the cast
        ("Glistening Dawn", LIMITED, 16.9, 18.7),
        ("Glistening Dawn", BRAWL, 12.0, 13.6),
        # by hand 3.15 and 3.45: a land of one counter (itself) or two, each attack
        (
            "The Boulder, Ready to Rumble",
            LIMITED,
            3.72,
            4.19,
        ),  # the curve by size, 2026-12-24
        (
            "The Boulder, Ready to Rumble",
            BRAWL,
            3.93,
            4.39,
        ),  # the curve by size, 2026-12-24
    ],
)
def test_a_counted_body_is_read_at_its_levels(name, board, low, high):
    assert low < _made(name, board).value < high


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_count_that_is_always_two_is_the_printed_two(board, monkeypatch):
    card = testkit.test_card("Glistening Dawn")
    (link,) = card_made_body_links(card)
    printed = dataclasses.replace(link, counts="", counters=2)
    fixed = mb._bodies_worth(card, printed, board)
    monkeypatch.setattr(mb, "levels", lambda *_: ((2, 1.0),))
    assert mb._bodies_worth(card, link, board) == pytest.approx(fixed)


# invariant: no key reads a spell's mana value, so its X stays unread
def test_a_spells_mana_value_is_the_mean_of_the_spells_played():
    """Packet bodies-1: a noncreature spell cast .4 to .5 of a round, each a body of
    its mean mana value (2 to 3) a turn later: about .8 uses x .95 x 9."""
    made = _made("Chrome Host Seedshark", LIMITED)
    assert made.left == ()
    assert 6.1 < made.value < 7.6
