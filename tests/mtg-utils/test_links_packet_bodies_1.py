"""Packet bodies-1 of the road's second round: tokens made as their maker dies, a
Mount's saddled attacks, an X/X token's size, a price a trigger asks, a token's own
counters, and the made bodies whose event, number or own death was unread. Each range is
the hand figure a tenth either way: limited's pinned arrival, stays, rents and counted
rates composed by a script that runs on the code BEFORE the slice
(``impact/packet-bodies-1/hand2.py``). An X read off the mana has its own test: the
shared reading stands above the hand figure."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import token_bodies as tb
from mtg_utils._analysis.links.bodies import card_body_links, card_made_body_links
from mtg_utils._analysis.links.impact import LIMITED, bodies
from mtg_utils._analysis.links.token_body_impact import token_bodies
from mtg_utils.testkit import test_card


def _figure(card: dict, part: str) -> float:
    if part == "count":
        return bodies(card, LIMITED)
    if part == "made":
        return mb.made_bodies(card, LIMITED).value
    got = token_bodies(card, LIMITED)
    return got.boost if part == "own" else got.body


def _tenth(value: float) -> tuple[float, float]:
    return 0.9 * value, 1.1 * value


@pytest.mark.parametrize(
    ("name", "part", "by_hand"),
    [
        # as it dies: the share of copies gone on each turn, .463 of those seen
        # x the counted ratio of a creature with a trigger on its own death: 1.145 at one
        # mana, 1.197 at two, 1.120 at three, 1.135 at four
        ("Pretending Poxbearers", "count", 0.554),
        ("Pretending Poxbearers", "body", 2.86),
        ("Harried Spearguard", "count", 0.552),
        # a Rat that can't block loses what a defender does (G710)
        ("Harried Spearguard", "body", 1.57),
        # .4927 attacks x .608 of them saddled; 2.12 points x .608
        ("Bridled Bighorn", "count", 0.2996),
        ("Bridled Bighorn", "body", 1.29),
        # X lands on the turn it is cast for {4}{G}; the greatest power among yours
        ("Dance of the Tumbleweeds", "body", 10.02),
        ("Tumbleweed Rising", "body", 7.48),
        ("Kin-Tree Invocation", "body", 7.48),
        # .400 deaths x a body of the creature cards already there and itself
        ("Seed Guardian", "body", 3.48),
        # .440 deaths x a flier token of the counted size, 7.1
        ("Unwilling Vessel", "body", 3.12),
        # 1.93 end steps x .28 that a creature died x .7 for the {1} x 4.5 a token, later
        # ones worth less (the curve by size, 2026-12-24)
        ("Death-Priest of Myrkul", "body", 1.69),
        # .744 attacks x half a round of a 2/2
        ("Kavaron Harrier", "body", 1.21),
        # a 0/0 with six counters is a 6/6: .738 x 15.9
        ("Applied Geometry", "body", 11.72),
        # Zabu's land a turn, summed turn by turn
        ("Ka-Zar of the Savage Land", "own", 2.06),
        # one amass a noncreature spell: .99 x .95 uses, the first a 1/1 token
        ("Bothersome Noisemaker", "made", 4.02),
        # counted: .777 others gone, .78 of them dead, x .143 with power four x .95: .08,
        # and its own death, .36, a 2/2 Army each at 6.6 (worked)
        ("Warbeast of Gorgoroth", "made", 2.9),
        # the attack's counter comes first: a 4/4 at its size beside its
        # counters by band: the curve by size, 2026-12-24
        ("Raging Ravine", "made", 0.843),
    ],
)
def test_the_hand_figures(name: str, part: str, by_hand: float) -> None:
    low, high = _tenth(by_hand)
    assert low <= _figure(test_card(name), part) <= high


def test_a_token_made_at_the_cast_is_not_read_at_a_death() -> None:
    """The near miss: a spell's tokens still come with it."""
    link = card_body_links(test_card("Raise the Alarm"))[0]
    assert not link.own_death
    assert 1.4 < _figure(test_card("Raise the Alarm"), "count") < 1.7


def test_the_enters_arm_beside_a_saddled_attack_keeps_its_uses() -> None:
    enters, attacks = card_body_links(test_card("Autarch Mammoth"))
    assert (enters.saddled, attacks.saddled) == (False, True)
    # .605 as it enters and .188 as it attacks while saddled: both come, both count
    low, high = _tenth(0.605 + 0.188)
    assert low < _figure(test_card("Autarch Mammoth"), "count") < high


def test_an_opponents_token_is_no_token_of_yours() -> None:
    """The exiled card's owner makes it (repinned, packet bodies-2: read on their side,
    ``test_links_packet_bodies_2``)."""
    got = token_bodies(test_card("Severance Priest"), LIMITED)
    assert (got.body, got.left) == (0.0, ())


def test_a_size_that_goes_on_counting_is_the_bodys_own() -> None:
    link = tb.card_token_body_links(
        test_card("Thousand Moons Smithy // Barracks of the Thousand")
    )[0]
    assert (link.sized_by, link.body.counted is not None) == ("", True)


@pytest.mark.parametrize(
    ("name", "number_by", "counts"),
    [
        ("Valgavoth's Onslaught", "n:x", "n:x"),
        ("Progenitor Exarch", "n:x", ""),
        ("Chrome Host Seedshark", "", "n:value:spell"),
        ("Fall of Cair Andros", "", "n:some"),
    ],
)
def test_what_a_counted_made_body_counts(
    name: str, number_by: str, counts: str
) -> None:
    link = card_made_body_links(test_card(name))[0]
    assert (link.number_by, link.counts) == (number_by, counts)
    assert mb.zero_word(test_card(name), link, LIMITED) == ""


def test_a_trigger_on_itself_or_another_reads_its_own_arrival() -> None:
    """Essence of Orthodoxy: its own arrival (.73 of the copies seen are cast), and
    another Phyrexian less often than the .5 a turn stated for an event nobody counts
    (.73 + .5 x .92 turns out)."""
    card = test_card("Essence of Orthodoxy")
    link = card_made_body_links(card)[0]
    profile, _once = mb.use_profile(card, link, LIMITED)
    assert link.itself_too
    assert 0.73 < sum(uses for _turn, uses in profile) < 1.19


@pytest.mark.parametrize(
    ("name", "by_hand"),
    [
        # 2.64 at .7; a creature died on .43 to .52 of rounds (wave1-mends)
        ("Barad-dûr", 1.9),
        ("Progenitor Exarch", 12.98),
    ],
)
def test_an_x_off_the_mana_stands_above_the_hand_figure(
    name: str, by_hand: float
) -> None:
    """HIGH, known: by hand an odd land buys no part of an {X}{X}; the one shared
    reading (``how_many.x_paid``) splits the mean mana, 17 to 24 percent more."""
    assert by_hand < _figure(test_card(name), "made") < 1.3 * by_hand
