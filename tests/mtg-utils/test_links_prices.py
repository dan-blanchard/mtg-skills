"""Prices no effect's number holds (``links/prices.py``; ADR-0070's amendment "every
price is charged by somebody"). Each range stands round a figure worked by hand: how
often the line is used, times the rent (or the counter's step) read off
``data/body_presence.json``'s curve by a script that calls nothing of the module."""

from __future__ import annotations

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import prices as asked
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]
#: The cards by name (a literal each, for the snapshot's builder).
CARDS = {
    one["name"]: one
    for one in (
        test_card("Fortune, Loyal Steed"),
        test_card("Gloryheath Lynx"),
        test_card("Raff, Weatherlight Stalwart"),
        test_card("Balduvian Berserker"),
        test_card("Mister Hyde, Monster Within"),
        test_card("Mystic Remora"),
        test_card("Giant Beaver"),
        test_card("The Shire"),
        test_card("Secluded Starforge"),
        test_card("Scene of the Crime"),
        test_card("Murdock's Crusade"),
        test_card("Grizzly Bears"),
        test_card("Wickerfolk Indomitable"),
        test_card("Plaza of Heroes"),
        test_card("Mount Doom"),
        test_card("Treasure Dredger"),
        test_card("Ravenous Bloodseeker"),
        test_card("Noose Constrictor"),
        test_card("Treasure Vault"),
        test_card("Capenna Express"),
        test_card("Deep Analysis"),
        test_card("Silverquill, the Disputant"),
        test_card("Flare of Malice"),
        test_card("Flare of Duplication"),
        test_card("Goblin Glasswright"),
        test_card("My Precious"),
        test_card("Nexus of Becoming"),
        test_card("Gastal Thrillroller"),
        test_card("Caves of Koilos"),
    )
}


def card(name: str) -> dict:
    """The card whose name, or whose front half's, is ``name``."""
    return next(
        one for full, one in CARDS.items() if name in (full, full.partition(" // ")[0])
    )


def _parts(name: str) -> dict[str, fm.Figure]:
    """The figures of ``name``'s prices, by part, as the readout hands them out."""
    read = vr.card_readout(card(name), LIMITED)
    assert not read.errors
    return {
        f.part: f
        for one in read.families
        for f in one.figures
        if one.family == fm.PRICES
    }


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # saddle 1 (CR 702.171a): .52 saddled attacks x 1.96, the rent of a 1/1
        ("Fortune, Loyal Steed", fm.CREATURES_TAPPED, -1.07, -0.97),
        # saddle 2: .594 x 3.51, the cheapest creatures of power 2
        ("Gloryheath Lynx", fm.CREATURES_TAPPED, -2.19, -1.98),
        # "tap two untapped creatures": Raff and one other, .565 cards drawn x 2.15
        ("Raff, Weatherlight Stalwart", fm.CREATURES_TAPPED, -1.28, -1.15),
        # enlist (CR 702.154a): one that did not attack, its block: half of it
        ("Balduvian Berserker", fm.CREATURES_TAPPED, -0.42, -0.37),
        # the counter his second mode takes: .364 draws x 2.61, a 3/3 less a 2/2
        ("Mister Hyde, Monster Within", fm.COUNTERS_TAKEN, -1.0, -0.9),
        # {1}, {2}, {3} ... on the turns it is still out (CR 702.24a)
        ("Mystic Remora", fm.KEPT_BY_MANA, -3.2, -2.7),
    ],
)
def test_a_price_nobody_charged_is_charged(name, part, low, high):
    """Each at its own hand's figure, below 0, never netted."""
    got = _parts(name)
    assert set(got) == {part}
    assert low < got[part].value < high
    assert got[part].status == fm.QUICK


def test_nobody_pays_more_points_than_the_line_brings():
    """Saddle 3 would cost Giant Beaver 2.1 points for a counter worth .56: it is
    saddled only where it pays, so never at more than the counter brings."""
    read = vr.card_readout(card("Giant Beaver"), LIMITED)
    points = {(o.family, f.part): f for o in read.families for f in o.figures}
    paid = points[fm.PRICES, fm.CREATURES_TAPPED]
    assert paid.value == pytest.approx(-points["boosts", "yours"].value)
    assert asked.CAPPED in paid.words[0]


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # a Food at the opponent's end of turn, by a creature that did not have to block
        ("The Shire", asked.AT_THEIR_END),
        # X artifacts: they do not fight
        ("Secluded Starforge", asked.IDLE_PAYS),
        # one mana of another colour, no net mana: nothing is counted for it
        ("Scene of the Crime", asked.NOTHING_BOUGHT),
        # teamwork (CR 702.194a): which creatures would have fought is not read
        ("Murdock's Crusade", asked.FOR_A_CAST),
    ],
)
def test_a_price_without_a_figure_says_why(name, word):
    read = vr.card_readout(card(name), LIMITED)
    assert not any(one.family == fm.PRICES for one in read.families)
    (said,) = read.prices
    assert said.endswith(f"({word})")


def test_a_card_that_asks_nothing_has_no_such_row():  # invariant: no price, no row
    assert "prices" not in {
        f.name for f in fm.CARD_FAMILIES if f.row(card("Grizzly Bears"), LIMITED)
    }
