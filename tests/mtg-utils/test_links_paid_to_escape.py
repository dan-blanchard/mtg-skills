"""A line bought by paying an "unless" ("Counter target spell unless its controller
pays {2}. If they do, surveil 2"): one choice of theirs, read once, as what it leaves
(CR 118.12a), never a condition and their option apart."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import made_body_impact as mbi
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links.bodies import card_made_body_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils.testkit import test_card


def test_an_incubator_bought_by_their_payment_is_what_their_choice_leaves():
    # "If they do, you incubate 2": .3 of the casts they are asked in, not .7 x .7
    # = .49 of them (2.54 points read so: 2.54 x .3 / .49 = 1.56)
    card = test_card("Assimilate Essence")
    assert (
        1.57 < mbi.made_bodies(card, LIMITED).value < 1.78
    )  # the curve by size, 2026-12-24
    (link,) = card_made_body_links(card)
    assert link.in_place
    assert not link.conditional


def test_a_surveil_bought_by_their_payment_is_what_their_choice_leaves():
    # surveil 2 at .25 a card filtered, .95 delivered, .3 of the casts: .14 a cast,
    # .11 a copy seen
    card = test_card("Don't Make a Sound")
    assert 0.10 < di.cards_gained(card, LIMITED) < 0.125
    (link,) = card_draw_links(card)
    assert link.in_place


def test_a_token_of_mana_bought_by_their_payment_is_what_their_choice_leaves():
    # Divert Disaster's Lander: .95 mana made a copy at .7, so .95 x .3 / .7 = .41
    card = test_card("Divert Disaster")
    assert 0.38 < mi.mana_made(card, LIMITED) < 0.44
    (link,) = card_mana_links(card)
    assert link.in_place


# invariant: an opponent's option that no "unless" offers is read as it was
def test_an_option_of_theirs_without_an_unless_stays_their_taking_it_up():
    (link, *_more) = card_mana_links(test_card("Tempting Contract"))
    assert link.opponent_pays
    assert not link.in_place


@pytest.mark.parametrize("name", ["Mana Leak", "Quench"])
def test_a_plain_counter_buys_nothing(name):
    # invariant: no line waits on the payment
    assert not card_draw_links(test_card(name))
