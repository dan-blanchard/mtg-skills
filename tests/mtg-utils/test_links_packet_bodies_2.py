"""Packet bodies-2: whose a made body is, what it may block, and whose death makes it.

Each range is the hand figure a tenth either way, worked from limited's pinned figures
(the cast share of a seen copy, the stocks of ``body_presence.json``)."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import token_body_impact as tb
from mtg_utils._analysis.links.bodies import card_made_body_links
from mtg_utils._analysis.links.creature_body import card_body

LIMITED = im.LIMITED


def _around(value: float) -> tuple[float, float]:
    return min(value * 0.9, value * 1.1), max(value * 0.9, value * 1.1)


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # a 3/1 flier's 10.78 less the .79 of what a defender loses (ruling G710: no
        # longer half of its rents): 1.86 off
        ("Brazen Borrower", 8.92),
        # a 3/3 with reach, the same of 11.78: 1.93 off
        ("Gloomwidow", 9.85),
    ],
)
def test_a_body_that_blocks_only_fliers(name: str, hand: float) -> None:
    low, high = _around(hand)
    got = bp.presence(testkit.test_card(name), LIMITED)
    assert low < got.value < high
    assert any(bp.FLIERS_ROW in mark for mark in got.marks)


def test_a_token_that_blocks_only_fliers() -> None:
    # the 1/1 flier token's rents (2.78 on own turn 6) less what its blocks
    # were worth (.83) (ruling G710)
    got = tb.token_bodies(testkit.test_card("Into the Fae Court"), LIMITED)
    low, high = _around(3.03)
    assert low < got.body < high
    assert bp.FLIERS_ROW in got.rows


def test_no_other_restriction_is_read_as_that_one() -> None:
    # "can't block" keeps its whole rent (the owner's decision), a plain flier all of it
    assert not card_body(testkit.test_card("Bloodtithe Harvester")).only_fliers
    assert not card_body(testkit.test_card("Serra Angel")).only_fliers


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # .837 cast x two 1/1 tokens x 7.6, one more of theirs on turn 5 or 6
        ("Hunted Bonebrute", -12.8),
        # .789 cast x 28.2, one more large flier of theirs
        ("The Sentry, Golden Guardian", -22.3),
        # .763 cast x 13.5 x .95, a 3/3 of theirs: its controller creates it
        ("Beast Within", -9.8),
        # leaves on .44 of the copies seen x 11.3, a body of a spell's mean mana value
        ("Severance Priest", -5.0),
    ],
)
def test_a_body_an_opponent_gets(name: str, hand: float) -> None:
    card = testkit.test_card(name)
    low, high = _around(hand)
    got = mb.made_bodies(card, LIMITED)
    assert low < got.theirs < high
    assert got.value == 0
    assert mb.THEIRS_ROW in got.rows
    assert im.bodies(card, LIMITED) == 0


def test_whose_the_tokens_are() -> None:
    # "each opponent creates": none of yours; the same words on a card an opponent
    # has from its arrival on name you
    assert im.bodies(testkit.test_card("Slaughter Specialist"), LIMITED) == 0
    assert im.bodies(testkit.test_card("Akroan Horse"), LIMITED) > 0
    # a target player's token stays yours
    aimed = mb.made_bodies(testkit.test_card("Atlantis Attacks"), LIMITED)
    assert aimed.value > 0
    assert aimed.theirs == 0


def test_an_incubator_transformed_at_once() -> None:
    # .782 cast x 9.1, a 2/2 of yours on turn 4 or 5; its {2} is not asked on that mode
    card = testkit.test_card("Sunder the Gateway")
    low, high = _around(7.1)
    assert low < mb.made_bodies(card, LIMITED).value < high
    first, second = card_made_body_links(card)
    assert (first.turned, second.turned) == (False, True)
    assert mb.asked_mana(card, first, LIMITED) > 0
    assert mb.asked_mana(card, second, LIMITED) == 0


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # every death's .842, nontoken .82, one of your 2.1 creatures has its counter
        ("Rayblade Trooper", 0.329),
        # every death's .782 at the legendary share .095
        ("Ratadrabik of Urborg", 0.0743),
        # two tokens: every death's 1.565 at mana value 4 or greater (.236), and its own
        # death, .44 of the copies seen x .95
        ("Caldaia Guardian", 1.2),
    ],
)
def test_the_death_a_maker_waits_for(name: str, hand: float) -> None:
    low, high = _around(hand)
    assert low < im.bodies(testkit.test_card(name), LIMITED) < high


def test_any_creature_of_yours_keeps_every_death() -> None:
    from mtg_utils._analysis.links.bodies import card_body_links

    links = card_body_links(testkit.test_card("Rayblade Trooper"))
    assert [link.watched for link in links] == [("Counters:GE:1:P1P1", "NonToken")]
    assert links[0].puts_counters
