"""The cards an answer gives the player it is aimed at (ADR-0070's amendment "figures
where a card had only a word"): the public entry on real cards, each beside a value worked
by hand: the share of a seen copy that is cast (.837 at three mana on a creature, .789 at
four, .782 on a two-mana spell, .674 at five) x .95 that works x the cards."""

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS, LIMITED
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card


def _between(got, by_hand):
    low, high = sorted((by_hand * 0.96, by_hand * 1.04))
    return low <= got <= high


@pytest.mark.parametrize(
    ("name", "by_hand"),
    [
        # one card for each permanent, and {P}{P} twice for five {P}
        ("Season of the Burrow", 2 * 0.674 * 0.95),
        # two modes, each with a card for them: one is chosen, never both added
        ("Ertai Resurrected", 0.789 * 0.95),
    ],
)
# invariant: the rows that print their number stay as they were
def test_the_controller_of_what_it_takes_draws(name, by_hand):
    card = test_card(name)
    assert _between(di.theirs_gained(card, LIMITED), by_hand)
    # never netted: nothing of it is yours
    assert di.cards_gained(card, LIMITED) == 0


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # "for each nontoken creature exiled this way": a token's owner investigates not
        # at all (G795 (4))
        ("Declaration in Stone", di.MAY_BE_NONE),
        # "for each card exiled from their hand this way": however many, as many come
        # back as went, and their hand is as large as it was
        ("The End", di.GIVEN_BACK),
    ],
)
def test_as_many_as_left_can_be_none_and_has_no_number(name, word):
    card = test_card(name)
    (theirs,) = [one for one in card_draw_links(card) if di.theirs_alone(one)]
    assert di.unread_word(theirs, card, LIMITED) == word
    assert di.theirs_gained(card, LIMITED) == 0


def test_two_maps_for_them_are_less_than_a_card():
    # .782 x .95 x two Maps, each a card about .3 of the time
    got = di.theirs_gained(test_card("Get Lost"), LIMITED)
    assert 0.3 <= got <= 0.6


def test_a_promised_card_is_no_draw_of_theirs():  # invariant: pins the gift's clause
    """Consumed by Greed: its three-mana edict promises the opponent a card. How often
    it is promised is the ways to cast's to say, whose event the gift is: read here as a
    draw of theirs it would be .72 of a card more."""
    card = test_card("Consumed by Greed")
    (gift,) = [one for one in card_draw_links(card) if one.verb == "GiftDelivery"]
    assert di.theirs_alone(replace(gift, verb="Draw"))
    assert not di.theirs_alone(gift)
    assert di.theirs_gained(card, LIMITED) == 0
    (cards,) = [
        f for f in card_readout(card, LIMITED).families if f.family == "card draw"
    ]
    assert not [one for one in cards.figures if "theirs" in one.part and one.value]


@pytest.mark.parametrize("board", list(BOARDS.values()), ids=list(BOARDS))
def test_one_opponent_draws_on_every_board(board):
    # one permanent's controller, however many opponents there are, for each of the two
    # the mode takes at most
    got = di.theirs_gained(test_card("Season of the Burrow"), board)
    assert 2 * 0.3 <= got <= 2 * 0.95


# invariant: a reader's own choice of lines holds with a printed number
def test_only_the_lines_a_reader_asks_for_are_theirs():
    name = test_card("Season of the Burrow")
    assert di.theirs_gained(name, LIMITED, accepts=lambda _link: True) > 0.4
    assert di.theirs_gained(name, LIMITED, accepts=lambda _link: False) == 0


# invariant: a printed number of theirs stays read, and says whose it is
def test_the_readout_says_whose_cards_they_are():
    read = card_readout(test_card("Season of the Burrow"), LIMITED)
    cards = next(f for f in read.families if f.family == "card draw")
    (theirs,) = [g for g in cards.figures if g.value]
    assert theirs.part != "yours"
    assert theirs.status == di.QUICK


def test_only_an_object_that_may_be_theirs():
    links = [
        link
        for link in card_draw_links(test_card("Season of the Burrow"))
        if link.whose == "controller_of"
    ]
    assert links
    assert all(di.theirs_alone(link) for link in links)
    assert not any(di.theirs_alone(replace(one, target_side="yours")) for one in links)
