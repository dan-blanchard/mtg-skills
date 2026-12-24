"""Cards read wrongly, second part (ADR-0070's amendment "read wrongly, second part"):
a death exiled instead, a card taken from the cards just milled, counters on the token
just made, a replacement of life you would gain. The figures beside each card were worked
by hand from its text: casts per seen copy (0.872 at two mana, 0.836 at three on limited)
times the delivered share 0.95 times what one use gives."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import life_impact as li
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils.testkit import test_card


@pytest.mark.parametrize("name", ["Possessed Skaab", "Wildwood Escort"])
def test_a_death_exiled_instead_is_no_second_loss(name: str) -> None:
    """CR 614.6: a replaced event never happens; the card leaves once."""
    assert not [lk for lk in card_leave_links(test_card(name)) if lk.whose == "self"]


def _taken(name: str):
    return [lk for lk in card_draw_links(test_card(name)) if lk.milled != 0]


@pytest.mark.parametrize(
    ("name", "milled", "words"),
    [
        ("Ainok Wayfarer", 3, (("types:Land",),)),
        ("Fallaji Archaeologist", 3, (("noncreature", "nonland"),)),
        ("Cache Grab", 4, (("permanent",),)),
        ("Dredger's Insight", 4, (("types:Artifact|Creature|Land",),)),
    ],
)
def test_a_card_taken_from_the_milled_cards(name, milled, words) -> None:
    (link,) = _taken(name)
    assert (link.milled, link.takes) == (milled, words)
    assert (link.from_zone, link.whose, link.route) == ("Graveyard", "yours", "to_hand")


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # a land among three: 1 - 0.575 ** 3 = 0.810
        ("Ainok Wayfarer", 0.670, 0.579),
        # a land among four: 0.891
        ("Town Greeter", 0.737, 0.637),
        # neither land nor creature among three: 1 - 0.77 ** 3 = 0.54
        ("Fallaji Archaeologist", 0.452, None),
        # a permanent card among four: near one
        ("Cache Grab", 0.743, 0.582),
    ],
)
def test_the_take_is_a_card_as_often_as_one_is_there(name, limited, brawl) -> None:
    card = test_card(name)
    assert di.cards_gained(card, LIMITED) == pytest.approx(limited, abs=0.03)
    if brawl is not None:
        assert di.cards_gained(card, BRAWL) == pytest.approx(brawl, abs=0.03)


def test_a_counted_number_of_milled_cards_is_open() -> None:
    """Nashi mills as many cards as the damage dealt: no number is read."""
    card = test_card("Nashi, Searcher in the Dark")
    (link,) = _taken("Nashi, Searcher in the Dark")
    assert di.milled_word(link) == di.MILLED_X
    assert di.cards_gained(card, LIMITED) == 0


def test_a_milled_kind_is_its_share_of_the_deck() -> None:
    """Lands 0.425; a permanent card: all but the instants and sorceries, 0.575 x 0.275;
    an instant or sorcery card the rest."""
    assert di._deck_share(("types:Land",)) == pytest.approx(0.425)
    assert di._deck_share(("permanent",)) == pytest.approx(0.842, abs=0.002)
    assert di._deck_share(("types:Instant|Sorcery",)) == pytest.approx(0.158, abs=0.002)


def test_two_types_on_one_arm_are_asked_together() -> None:
    """ "An artifact creature card or Vehicle card" (Szarekh, the Silent King) takes no
    artifact and no creature of another kind: an artifact creature is one card in
    seventy, never an artifact OR a creature (0.38 of a deck)."""
    (link,) = _taken("Szarekh, the Silent King")
    assert link.takes == (("types:Artifact", "creature"), ("kinds:Vehicle",))
    assert 0.01 < di.take_share(link) < 0.08


def test_a_dig_is_no_milled_take() -> None:
    assert not _taken("Contagious Vorrac")


def _on_made(name: str):
    return [lk for lk in card_boost_links(test_card(name)) if lk.on_made is not None]


@pytest.mark.parametrize(
    ("name", "made", "count"),
    [
        ("Additive Evolution", (0, 0, 1), 3),
        ("Retrieve the Esper", (3, 3, 1), 2),
        ("Snarl Song", (0, 0, 2), None),
    ],
)
def test_counters_on_the_token_just_made(name, made, count) -> None:
    (link,) = _on_made(name)
    assert (link.on_made, link.count) == (made, count)


def test_the_token_is_as_large_as_its_counters() -> None:
    """Three counters on one Fractal: 3 x 0.669 tokens x 0.95 = 1.91 placed."""
    (link,) = _on_made("Additive Evolution")
    part = bi.link_boosted(link, test_card("Additive Evolution"), LIMITED)
    assert part.events == pytest.approx(1.91, abs=0.05)
    assert 1.5 < part.value < 3.5
    # as many as the colours of mana spent: the size of the token, no boost beside it
    (link,) = _on_made("Snarl Song")
    part = bi.link_boosted(link, test_card("Snarl Song"), LIMITED)
    assert (part.value, part.word) == (0, bi.ITS_SIZE)


@pytest.mark.parametrize("name", ["Knight of Dawn's Light", "Phial of Galadriel"])
def test_more_life_than_you_would_gain_is_no_gain(name: str) -> None:
    """CR 119.10: no life gain event, nothing to replace: it is worth what it adds to
    the gains the average deck makes (.1 a round, row R2L.G1), never a gain a turn."""
    card = test_card(name)
    (link,) = [lk for lk in card_life_links(card) if lk.replaces == "GainLife"]
    assert not li.link_status(link)
    assert 0 < li.link_moved(link, card, LIMITED).yours < 0.4


def _classed(name: str):
    return ac.classify(fm.card_row(test_card(name), LIMITED))


@pytest.mark.parametrize("name", ["Possessed Skaab", "Wildwood Escort"])
def test_its_own_death_exiled_instead_is_one_drawback(name: str) -> None:
    """G568 (b): the body does not hold where the card goes; games learn its worth."""
    (line,) = learned_lines(test_card(name), LIMITED)
    assert (line.kind, line.group, line.side, line.measure, line.amount) == (
        "replacement:ChangeZone/exiled",
        "drawback",
        "drawback",
        "a card",
        1.0,
    )


def test_an_exile_with_counters_is_no_such_drawback() -> None:  # invariant:
    """Darigaaz Reincarnated is exiled with egg counters and returns."""
    assert not learned_lines(test_card("Darigaaz Reincarnated"), LIMITED)


def test_a_take_asks_for_what_the_card_asks_for() -> None:
    """ "a card with {X} in its mana cost from among them": phase types the {X}
    since v0.148.0, so the line is not opened; the take is of a kind no count
    answers, never of any card."""
    rosheen = test_card("Rosheen, Roaring Prophet")
    (link,) = card_draw_links(rosheen)
    assert link.takes == (("unread",),)
    assert di.cards_gained(rosheen, LIMITED) == 0
    assert not [a for a in _classed("Rosheen, Roaring Prophet") if a.cls == "D"]
