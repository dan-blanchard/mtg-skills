"""Tokens, made bodies, arrivals, mana and costs read a card's own counts in limited
(ADR-0070's amendment "a counted maker makes as often as it did"). Real cards against
``data/own_counts.json``; each figure is worked by hand from the card's uses a copy
there."""

import math

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import cast_turn as ct
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links import token_counts as tc
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.impact import BOARDS, LIMITED

COUNTED = BOARDS["limited"]


def _figure(name, *key, board=COUNTED):
    """A readout's figure by (family, part), the units of a part added."""
    readout = value_readout.card_readout(testkit.test_card(name), board)
    return math.fsum(
        one.value
        for family in readout.families
        for one in family.figures
        if (family.family, one.part) == key
    )


def _makes(name, unit, board=COUNTED):
    """How often a card's line at ``unit`` makes its tokens."""
    card = testkit.test_card(name)
    made = [b for b in card_body_links(card) if b.made_in.endswith(f"|{unit}")]
    return math.fsum(n for _turn, n in im.body_use_turns(card, made[0], board))


# ── Tokens ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "unit", "uses"),
    [
        ("Krenko, Mob Boss", 0, 1.015),  # a tap with no price
        ("Secluded Starforge", 2, 0.831),  # {5} and a tap of a land
        ("Uneasy Alliance", 0, 0.318),  # it ends the card, dearly
        (
            "Bridled Bighorn",
            0,
            0.478,
        ),  # attacks while saddled: no share of attacks on top
        ("Mardu Hordechief", 0, 0.791),  # "if you attacked this turn" (CR 603.4)
        ("Kavaron Harrier", 0, 0.814),  # 1.162 attacks, "you may pay {2}" at .7
        ("Iroh, Tea Master", 1, 1.928),  # 2.754 combats, "when you do" at .7
    ],
)
def test_a_line_makes_its_tokens_as_often_as_it_was_logged(name, unit, uses):
    assert _makes(name, unit) == pytest.approx(uses, abs=0.01)


def test_each_token_is_worth_what_it_is_on_the_turn_it_was_made():
    """Krenko's taps fall on the count's own turns, the most of them on the sixth."""
    card = testkit.test_card("Krenko, Mob Boss")
    used = dict(im.body_use_turns(card, card_body_links(card)[0], COUNTED))
    assert max(used, key=used.get) == 6
    assert used[6] == pytest.approx(0.175, abs=0.001)


def test_a_token_for_each_counter_its_own_line_puts_there_grows_by_the_counted_uses():
    """Assemble the Legion's n-th upkeep makes n Soldiers. 2.007 upkeeps on .739 copies
    cast are 2.7 of one that came: were every stay as long, 1 + 2 + .7 x 3 = 5.1, 3.8 a
    card; were each upkeep the last by the same chance, 7.4, 5.5 a card. Stays are more
    uneven still, for a copy that comes early has the more turns ahead."""
    assert _makes("Assemble the Legion", 0) == pytest.approx(6.2, abs=0.7)


def test_two_arms_of_one_paragraph_are_shares_of_the_same_copies():
    """Ponyback Brigade enters face up or is turned up (.514 a copy, both), three
    Goblins each time; Autarch Mammoth enters or attacks (1.171), one Elephant."""
    assert _figure("Ponyback Brigade", "tokens", "yours") == pytest.approx(
        1.54, abs=0.02
    )
    assert _figure("Autarch Mammoth", "tokens", "yours") == pytest.approx(
        1.171, abs=0.01
    )


def test_a_maker_other_cards_set_off_is_not_raised():
    """Crawling Sensation's Insects come with a land milled: 1.989 a copy where its deck
    is built for it, and no average deck does more; Akroan Crusader's heroic stays at
    what the average deck aims at it."""
    assert _makes("Crawling Sensation", 1) <= 1.99
    card = testkit.test_card("Mischievous Mystic")
    (made,) = card_body_links(card)
    assert oc.on(card, made, COUNTED).own_use.mark == oc.PRINTED_ONLY
    assert im.body_worth(card, made, COUNTED) == im.body_worth(card, made, LIMITED)


def test_a_second_cast_makes_no_token_its_count_holds_already():
    """Eusocial Engineering's landfalls, 2.719 a copy over both its casts (warp): the
    second cast answers 0, and says why."""
    name = "Eusocial Engineering"
    assert _figure(name, "tokens", "yours") == pytest.approx(2.719, abs=0.01)
    readout = value_readout.card_readout(testkit.test_card(name), COUNTED)
    assert not readout.not_read
    assert (
        ct.IN_ITS_OWN_COUNT == "its lines' own counts hold what the second cast brings"
    )


def test_a_price_is_paid_as_often_as_its_tokens_are_made():
    """Westvale Abbey: "{5}, {T}, Pay 1 life: Create a 1/1", .530 a copy (G793 (2))."""
    name = "Westvale Abbey // Ormendahl, Profane Prince"
    assert _figure(name, "tokens", "yours") == pytest.approx(0.530, abs=0.01)
    assert _figure(name, "life", "yours") == pytest.approx(-0.530, abs=0.01)


def test_the_kinds_board_reads_no_count_of_a_maker():
    for name in ("Krenko, Mob Boss", "Uneasy Alliance", "Assemble the Legion"):
        card = testkit.test_card(name)
        for made in card_body_links(card):
            off = tc.at_its_count(card, made, LIMITED, ((3, 0.5),))
            assert off == ((3, 0.5),)
            assert oc.on(card, made, LIMITED).own_use is None
