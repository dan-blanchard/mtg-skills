"""Slice open-top-4b: cards, life, mana and protection (ADR-0070's amendment of the same
name). Each range stands round a figure worked by hand on limited's counted board, from
the card's text, its own log and the board's rows."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import (
    cost_impact,
    errs,
    fed,
    how_often,
    mana_impact,
    opened,
    own_counts,
    protection_impact,
)
from mtg_utils._analysis.links.cost_changes import FREE_CAST, card_cost_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.trees import trees_for

COUNTED = BOARDS["limited"]
CARDS, LIFE, MANA, COST = "card draw", "life", "mana", "cost changes"
PROTECTION, GRAVE, BOOSTS = "protection", "graveyard", "boosts"
HAD_A_USE = "had a use"


def _figure(name: str, family: str, part: str = "yours", board=COUNTED) -> float:
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


def _unread(name: str, board=COUNTED) -> set[str]:
    return {one.why for one in card_readout(testkit.test_card(name), board).not_read}


def test_the_second_token_of_a_turn_is_counted_as_a_token():
    """Belladonna Took is out on about .3 of turns 3 to 8, and a second token of yours
    comes on .01 to .05 of them: .085 cards; the first time of a turn is .78 of the .40
    tokens: .31 life."""
    assert 0.05 < _figure("Belladonna Took", CARDS) < 0.12
    assert 0.29 < _figure("Belladonna Took", LIFE) < 0.34


def test_a_land_among_the_cards_they_discard_is_put_under_your_control():
    """Mind Roots: .81 casts, 1.9 cards discarded, a land among them .64: .52 lands, each
    about 1.2 mana that had a use."""
    assert opened.open_lines(testkit.test_card("Mind Roots")) == {}
    (land,) = card_mana_links(testkit.test_card("Mind Roots"))
    assert land.discarded == 2
    assert 0.5 < _figure("Mind Roots", MANA, HAD_A_USE) < 0.75
    assert _unread("Mind Roots") == set()


def test_each_of_your_lands_gives_one_mana_more():
    """Resonating Lute: .8 casts, 3.2 turns out, an instant or sorcery to pay on .35 of
    them, 1.7 mana beyond the lands: 1.5, and the sheet says LOW (its own decks: 3.0)."""
    lute = testkit.test_card("Resonating Lute")
    assert 1.2 < _figure("Resonating Lute", MANA, HAD_A_USE) < 3.2
    (link,) = card_mana_links(lute)
    assert errs.MORE_OF_EACH_LAND in errs.of_link(link, lute, COUNTED)


# invariant: one mana of any colour handed to each land is no mana more, and two handed to
# one land are one land's
@pytest.mark.parametrize("name", ["Chromatic Lantern", "Spara's Adjudicators"])
def test_a_land_that_gains_a_colour_gives_no_mana_more(name):
    card = testkit.test_card(name)
    links = card_mana_links(card)
    assert not any(mana_impact.hands_your_lands_more(one, card) for one in links)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .46 found, .7 of them cast, a card of their spell's value or less: 2.2
        ("Hurl into History", 0.6, 1.1),
        # an X of 3.6: .7 cards of 2.4 mana
        ("Villainous Wealth", 1.4, 2.1),
        # its own hit, 2 damage: .42 cards of 1.7 mana, never the mean spell's 3
        ("Kotis, the Fangkeeper", 0.6, 0.85),
        # its power, 2: .11 instants or sorceries of 1.7 mana
        ("Keldon Flamesage", 0.15, 0.25),
        # the greatest power among the attackers, 2.5 to 3.5: 1.5 cards of 2.2
        ("Cosmic Cube", 2.7, 4.2),
        # another discover's own number, taken as no bound: .55 x .75 x 3
        ("Curator of Sun's Creation", 0.8, 1.4),
        # LESS than the next spell's 2.7: .54 instants or sorceries of 1.7 mana
        ("Codie, Vociferous Codex", 0.8, 1.05),
    ],
)
def test_an_amount_that_bounds_a_free_cast_is_read(name, low, high):
    assert low < _figure(name, COST) < high
    assert _unread(name) == set()


# invariant: you pay {X} for a card of mana value X: the card is its gain, no mana
def test_a_cast_paid_for_at_its_mana_value_saves_nothing():
    forager = testkit.test_card("Halo Forager")
    assert not [one for one in card_cost_links(forager) if one.what == FREE_CAST]
    assert 0.3 < _figure("Halo Forager", CARDS) < 0.5


# invariant: whoever owned the permanent discovers, and nobody reads that bound
def test_a_bound_nobody_answers_keeps_its_word():
    justice = testkit.test_card("Zoyowa's Justice")
    (link,) = card_cost_links(justice)
    assert link.bound_at == ("", 0)
    assert cost_impact.link_status(link) == cost_impact.OPEN_BOUND
    assert link in cost_impact.figured_links(justice)


def test_a_creature_is_monstrous_from_its_own_logged_use_on():
    """Fleecemane Lion's 5 mana were paid .38 times over .83 casts: it is monstrous on .32
    of the turns it is out, not on .7 of them: 4.7 points of protection are 2.2."""
    lion = testkit.test_card("Fleecemane Lion")
    assert 1.6 < _figure("Fleecemane Lion", PROTECTION) < 2.9
    words = protection_impact.tallied_words(lion, COUNTED)
    assert words == (fed.TALLIED,)


def test_what_a_hit_exiles_is_as_much_as_it_deals_and_no_more_than_lies_there():
    """Froghemoth: .77 hits of 4 damage; of .75 copies about half hit, twice each: 3.0
    cards the first time, 1.1 after: 1.55 (a card a hit is .73); .43 of them creatures."""
    cards = _figure("Froghemoth", GRAVE, "theirs")
    counters = _figure("Froghemoth", BOOSTS, "counters placed")
    life = _figure("Froghemoth", LIFE)
    assert 1.2 < cards < 2.0
    assert 0.5 < counters < 0.85
    assert counters + life == pytest.approx(cards, abs=0.01)
    assert _unread("Froghemoth") == set()


def test_life_for_each_card_exiled_this_way_is_read():
    # 3 life for each of the 1.07 creature cards of their graveyard
    assert _figure("Crypt Incursion", LIFE) == pytest.approx(
        3 * _figure("Crypt Incursion", GRAVE, "theirs"), abs=0.01
    )


def test_any_number_of_target_cards_is_all_of_them():
    # .5 third chapters, 4.4 cards in your graveyard then
    assert 1.6 < _figure("The Bath Song", GRAVE) < 2.7


# invariant: of two target cards the creature cards were read before, each at its own
def test_the_creature_cards_among_two_aimed_at_stay_as_they_were():
    assert 1.5 < _figure("Tymaret, Chosen from Death", LIFE) < 1.9


def test_what_a_card_exiled_itself_comes_back_from_exile():
    """Extraordinary Journey: .67 casts, two creatures each, three of four come back, each
    a card: .9 to 1.0 (its own copies drew .95 at least)."""
    assert 0.8 < _figure("Extraordinary Journey", CARDS) < 1.1


def test_a_counter_on_this_one_creature_comes_seldom():
    """Dusk Legion Duelist puts no counter on itself: .1 a turn of its 2.9 turns out."""
    assert 0.15 < _figure("Dusk Legion Duelist", CARDS) < 0.40


# invariant: a counter on any creature of yours, or one its own lines place, comes more
@pytest.mark.parametrize(
    ("name", "least"), [("Hollowmurk Siege", 0.4), ("Terrasymbiosis", 0.9)]
)
def test_a_counter_on_any_creature_of_yours_comes_as_often_as_before(name, least):
    assert _figure(name, CARDS) > least


def test_an_opponent_loses_life_to_each_creature_that_hits():
    """Bloodthirsty Conqueror, 1.65 turns out: .7 hits a turn of 2.2 power and its own
    .3 a copy of 5 (CR 120.3a): 4.3 life, not one for each of .42 losses."""
    assert 3.8 < _figure("Bloodthirsty Conqueror", LIFE) < 7.5


# invariant: on THEIR turn none of yours attacks ("for the first time during each of
# their turns"), and "exactly 1 life" is the damage of few creatures
@pytest.mark.parametrize(
    "name", ["Valgavoth, Harrower of Souls", "Ob Nixilis, Captive Kingpin"]
)
def test_a_loss_that_no_hit_of_yours_answers_keeps_its_row(name):
    (tree,) = trees_for(testkit.test_card(name))
    watches = next(one for one in tree.units if one.trigger_event == "life_lost")
    event = how_often.event_of(tree, watches)
    assert event is not None
    assert event.row == "their_you_lose_life"


# invariant: what YOU lose is the counted row it was: "one or more times" a turn
def test_your_own_loss_of_life_keeps_its_row():
    (tree,) = trees_for(testkit.test_card("The Master of Lake-town"))
    watches = next(one for one in tree.units if one.trigger_event == "life_lost")
    event = how_often.event_of(tree, watches)
    assert event is not None
    assert event.row == "you_lose_life"


def test_two_kickers_of_two_colours_ask_a_colour_more():
    """Archangel of Wrath: its second trigger asks {B} and {R} in a white deck, paid on
    .16 casts (the types its set's lands show), not on the .30 the mana alone is there:
    .09 creatures beside the .29 of the first, and 2 damage on .57 triggers in all."""
    assert 0.345 < _figure("Archangel of Wrath", "removal", "theirs") < 0.41
    assert 1.0 < _figure("Archangel of Wrath", LIFE, "aimed") < 1.15
    card = testkit.test_card("Archangel of Wrath")
    said = {
        link.ability: errs.TWO_COLOURS_MORE in errs.of_link(link, card, COUNTED)
        for link in card_leave_links(card)
    }
    assert said == {"Archangel of Wrath|1": False, "Archangel of Wrath|2": True}


def test_a_mode_counts_where_its_target_is_there():
    """Oltec Archaeologists, .66 arrivals: an artifact card lies in your graveyard on
    .05 to .3 of their turns (CR 700.2b), so the option "return it" is .08 to .2 cards,
    not one an arrival; the scry of three beside it is the card's figure."""
    card = testkit.test_card("Oltec Archaeologists")
    returned = next(one for one in card_draw_links(card) if one.route == "to_hand")
    read = own_counts.on(card, returned, COUNTED)
    assert read.own_use is not None
    assert not own_counts.return_was_there(card, read)
    assert 0.4 < _figure("Oltec Archaeologists", CARDS) < 0.55


# invariant: a line with one thing to do was logged for its target (G770 (4))
def test_a_return_that_is_no_mode_had_its_card():
    card = testkit.test_card("Pinnacle Monk // Mystic Peak")
    returned = next(one for one in card_draw_links(card) if one.route == "to_hand")
    assert own_counts.return_was_there(card, own_counts.on(card, returned, COUNTED))


def test_any_number_is_no_more_than_a_graveyard_holds():
    """Quintorius Kand's -6, .058 uses on turns 9 to 12: 6 to 8 cards lie there, .41
    cards a copy; what lay in the graveyards of games it has left is no part of it."""
    assert 0.3 < _figure("Quintorius Kand", GRAVE) < 0.5


# invariant: its own station puts the charge counters (CR 702.184a), at the event's rate
def test_a_charge_counter_is_put_by_the_cards_own_station():
    (tree,) = trees_for(testkit.test_card("U.S.S. Enterprise-D, Galaxy-Class"))
    watches = next(one for one in tree.units if one.trigger_event == "counter_added")
    event = how_often.event_of(tree, watches)
    assert event is not None
    assert not event.row.endswith(how_often.BESIDE_ITS_OWN)


# invariant: a card of your hand cast free has no use count: who reads the line, reads on
def test_a_free_cast_from_your_hand_leaves_its_line():
    greatness = testkit.test_card("In Search of Greatness")
    assert [one for one in card_cost_links(greatness) if one.what == FREE_CAST]
    assert not cost_impact.figured_links(greatness)
