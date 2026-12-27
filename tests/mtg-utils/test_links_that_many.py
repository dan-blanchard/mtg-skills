"""What a card's own line gives and takes, read on one player and in one number:
"that many" of a counted discard, a replacement that does the replaced event again, a
target player's two halves, a discard paid beside a target player's draw (ADR-0070's
amendment "that many, the event again, and one target's two halves"). Hand values:
uses of today's readings times what one use moves."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import draws, life, life_impact
from mtg_utils._analysis.links import labels as lb
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card as real_card

LIMITED, BRAWL = BOARDS["limited"], BOARDS["brawl"]


def _drawn(name: str, board) -> float:
    return di.cards_gained(real_card(name), board)


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # two for two is a loot of two: 2 - 2 + 2 x a quarter = half a card a use
        ("Fable of the Mirror-Breaker // Reflection of Kiki-Jiki", 0.235, 0.197),
        # "draw two cards instead": one of the two was coming anyway, and only with no
        # card in hand: .01 .03 .07 .11 .14 after own turns 5 to 9. Its holders' own hands
        # are empty on .194 of the turns begun with it out, about 2.7 of them a copy
        ("Phial of Galadriel", 0.532, 0.130),
        # "it explores, then it explores again": one explore, beside its Map token
        ("Topography Tracker", 0.769, 0.601),
        # the discard paid is yours whoever is aimed at: 2 - 1 + a quarter
        ("Sazacap's Brew", 0.929, 0.728),
    ],
)
def test_a_use_counts_what_it_adds(name: str, limited: float, brawl: float) -> None:
    assert _drawn(name, LIMITED) == pytest.approx(limited, abs=0.004)
    assert _drawn(name, BRAWL) == pytest.approx(brawl, abs=0.004)


# invariant: plain sisters, which no reading here touches
@pytest.mark.parametrize(
    ("name", "limited"),
    [
        ("Thrill of Possibility", 0.929),
        # replaces an OPPONENT's draw: the whole card is a gain of yours
        ("Notion Thief", 0.529),  # from the code
        # a whole hand for a whole hand
        ("Collective Defiance", 0.0),
    ],
)
def test_the_plain_sisters_stay(name: str, limited: float) -> None:
    assert _drawn(name, LIMITED) == pytest.approx(limited, abs=0.004)


def test_only_a_stated_number_repeats_the_event() -> None:
    """Phial of Galadriel: "draw two cards instead" repeats your draw; the same
    link with an uncounted number (Quantum Riddler's "that many plus one") does
    not."""
    (link,) = [
        link
        for link in draws.card_draw_links(real_card("Phial of Galadriel"))
        if link.delivery == "replacement" and link.verb == "Draw"
    ]
    assert draws._repeats_event(link)
    assert not draws._repeats_event(replace(link, amount=None))


def test_a_connive_done_again_counts_only_the_draw_before_it() -> None:
    """Leader, Super-Genius: "instead you draw a card, then that creature connives":
    the connive was coming anyway and keeps nothing; the draw stands."""
    links = [
        link
        for link in draws.card_draw_links(real_card("Leader, Super-Genius"))
        if link.delivery == "replacement"
    ]
    assert [(link.verb, link.repeats_event) for link in links] == [
        ("Draw", False),
        ("Connive", True),
    ]
    assert di.link_cards(links[0]).worth == 1
    assert di.link_cards(links[1]) == di.Cards()


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [("Sign in Blood", 1.486, 1.165), ("Insatiable Avarice", 2.225, 1.848)],
)
def test_one_target_takes_both_halves(name: str, limited: float, brawl: float) -> None:
    """ "Target player draws two cards and loses 2 life": the cards are read yours, so
    the life is yours too, and no opponent loses any."""
    card = real_card(name)
    for board, lost in ((LIMITED, limited), (BRAWL, brawl)):
        got = life_impact.life_moved(card, board)
        assert got.yours == pytest.approx(-lost, abs=0.004)
        assert got.theirs == 0
    # it can still be aimed at an opponent: the label that finds it does not move
    assert any(lb.drains(link) for link in life.card_life_links(card))


def test_a_target_declared_at_the_mill_takes_both_halves() -> None:
    """Atrocious Experiment: "target player mills two cards, draws two cards, and
    loses 2 life": the draw names the player the mill declared, and the life is
    still yours."""
    card = testkit.test_card("Atrocious Experiment")
    for board, lost in ((LIMITED, 1.449), (BRAWL, 1.130)):
        got = life_impact.life_moved(card, board)
        assert got.yours == pytest.approx(-lost, abs=0.004)
        assert got.theirs == 0


def test_each_of_the_players_you_pick_is_an_opponent() -> None:
    """Tinybones Joins Up: "any number of target players each mill a card and lose 1
    life": you pick them, so the life is theirs, as its mill is. A legendary creature
    enters .395 times while it is out."""
    got = life_impact.life_moved(real_card("Tinybones Joins Up"), LIMITED)
    assert got.theirs == pytest.approx(0.37, rel=0.1)
    assert (got.yours, got.everyone) == (0, 0)
