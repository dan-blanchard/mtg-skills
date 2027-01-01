"""What the two reviewers of the joined line of open-top-2 found (ADR-0070's amendment of
2026-12-31, "what a boost's life is paid with"). Each range stands round a figure worked
by hand from the card's text and its own logged uses."""

from __future__ import annotations

from mtg_utils import testkit
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout

LIMITED = BOARDS["limited"]
POINTS, LIFE, PRICES = "yours", "yours, a trick's lifelink", "prices"


def _figure(card: dict, part: str, family: str = "boosts") -> float:
    return sum(
        one.value
        for read in card_readout(card, LIMITED).families
        if read.family == family
        for one in read.figures
        if one.part.startswith(part)
    )


def test_a_price_is_not_held_under_the_points_of_a_line_that_gains_life():
    """Civil Servant taps another Citizen on .37 attacks a copy seen for +1/+0 and
    lifelink: that creature's block, 1.15 points, is .42, for .05 points and .77 life
    (at the points alone the price was cut to .05)."""
    servant = testkit.test_card("Civil Servant")
    assert -0.48 < _figure(servant, "yours: creatures tapped", PRICES) < -0.36


def test_energy_is_paid_for_its_own_attack():
    """Voltstorm Angel: .69 payments a cast copy, .27 of them on the turn it comes, when
    it cannot attack: kept for the next combat on the .53 it is still out. (.42 + .14) x
    .734 cast x .7 that deal their damage x 4 = 1.15; the average creature's .42 attacks
    would be .5, every payment 1.4."""
    angel = testkit.test_card("Voltstorm Angel")
    assert 1.0 < _figure(angel, LIFE) < 1.35
