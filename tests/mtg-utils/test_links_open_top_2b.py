"""Slice open-top-2b: cards, mana and what a card's own lines feed (ADR-0070's amendment
of the same name). Each range stands round a figure worked by hand from the card's text
and its own logged uses."""

from __future__ import annotations

from dataclasses import replace

from mtg_utils import testkit
from mtg_utils._analysis.links import (
    draw_impact,
    draws,
    errs,
    fed,
    mana,
    mana_impact,
)
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.trees import trees_for

LIMITED = BOARDS["limited"]
UNCOUNTED = replace(LIMITED, own_counts=False)
DRAWS, LIFE, MANA = "card draw", "life", "mana"
HAD_A_USE = "had a use"


def _figure(card: dict, family: str, part: str = "yours", board=LIMITED) -> float:
    return sum(
        one.value
        for read in card_readout(card, board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


def test_the_choice_of_a_ring_bearer_is_its_event_and_no_condition():
    """Call of the Ring tempts at each upkeep, 3.25 choices a copy logged: a card for .7
    of them at .95, 2.2, and two life for each card (CR 701.54a)."""
    call = testkit.test_card("Call of the Ring")
    cards, life = _figure(call, DRAWS), _figure(call, LIFE)
    assert 1.9 < cards < 2.5
    assert -2.1 * cards < life < -1.9 * cards


def test_a_creature_taken_back_to_hand_leaves_without_dying():
    """Dour Port-Mage draws for each creature its own second line returns, .73 logged a
    copy, beside the .25 of other cards: .98 at .95."""
    mage = testkit.test_card("Dour Port-Mage")
    assert 0.85 < _figure(mage, DRAWS) < 1.15


def test_a_sacrifice_is_no_leaving_without_dying():
    """What a sacrifice brings is a death (CR 700.4, 701.21a): Dour Port-Mage waits for
    none, and its feeder is its own return alone."""
    (tree,) = trees_for(testkit.test_card("Dour Port-Mage"))
    trigger = next(unit for unit in tree.units if unit.origin == "trigger")
    assert fed.waits(trigger) == ()
    (line,) = fed.leaves_alive(tree, trigger)
    assert tree.units[line].origin == "ability"
    # what keeps a line from feeding itself knows it as one that does
    assert line in fed._feeders(tree, trigger)


def test_a_card_that_waits_for_its_own_leaving_is_fed_by_no_other():
    """Cryogen Relic draws as it leaves itself: no line of its own is counted as
    another creature's leaving."""
    (tree,) = trees_for(testkit.test_card("Cryogen Relic"))
    assert not any(fed.leaves_alive(tree, unit) for unit in tree.units)


def test_a_spell_whose_every_mode_needs_a_card_had_one_when_it_was_cast():
    """Decoy Ploy was cast .523 times a copy, each with a Villain or a Hero to return
    (CR 700.2a), and brought 1.60 cards a cast: .84, .80 delivered. Read at the average
    deck's casts the chance stays the graveyard's."""
    ploy = testkit.test_card("Decoy Ploy")
    assert 0.72 < _figure(ploy, DRAWS) < 0.88
    assert _figure(ploy, DRAWS, board=UNCOUNTED) < 0.52


# invariant: a mode that searches a library is there with no card in a graveyard
def test_a_mode_that_asks_no_graveyard_leaves_the_other_its_own_chance():
    """Scour for Scrap may search instead: its return is no part of every cast."""
    scour = testkit.test_card("Scour for Scrap")
    (_search, back) = draws.card_draw_links(scour)
    assert draw_impact._one_target_there(back, scour, LIMITED, 5) == 1


# invariant: the one card the rule was made for stays where it was
def test_one_mana_that_comes_unasked_has_the_use_of_any_extra_mana():
    """Outcaster Trailblazer's one mana comes on turns 3 to 8 whether it is wanted or
    not, one extra mana's .42 to .26 of .915 arrivals (.36 logged)."""
    outcaster = testkit.test_card("Outcaster Trailblazer")
    assert 0.3 < _figure(outcaster, MANA, HAD_A_USE) < 0.5


def test_more_than_one_mana_is_what_the_card_is_played_for():
    """Iridescent Tiger's five mana, "if you cast it" asking nothing: its player waits
    for the turn that spends them, .86 arrivals x 2 (a ritual's share goes no further)
    x .94 = 1.6, and the sheet says its own log spends about twice that (3.74 of the
    five on 12,941 turns); one mana comes as it may and says nothing of the kind."""
    tiger = testkit.test_card("Iridescent Tiger")
    assert 1.4 < _figure(tiger, MANA, HAD_A_USE) < 1.8
    (five,) = mana.card_mana_links(tiger)
    assert errs.MANA_AT_ONCE in errs.of_link(five, tiger, LIMITED)
    outcaster = testkit.test_card("Outcaster Trailblazer")
    (one,) = mana.card_mana_links(outcaster)
    assert errs.MANA_AT_ONCE not in errs.of_link(one, outcaster, LIMITED)


# invariant: a player who waits for a line's condition waits with a use for its mana
def test_mana_that_asks_something_first_keeps_a_rituals_use():
    """Mardu Warshrieker: .70 logged raids, 1.9 of its three mana a time; Realm-Scorcher
    Hellkite is bargained for its mana, also on the cast that paid the bargain."""
    raider = testkit.test_card("Mardu Warshrieker")
    assert 1.2 < _figure(raider, MANA, HAD_A_USE) < 1.45
    hellkite = testkit.test_card("Realm-Scorcher Hellkite")
    assert 0.85 < _figure(hellkite, MANA, HAD_A_USE) < 1.1


def test_a_mana_ability_handed_to_its_own_kind_is_its_own():
    """Great Divide Guide is an Ally itself (its ruling): one tap a turn from the turn
    after it comes, as Twitching Doll's .86 at as many casts."""
    guide = testkit.test_card("Great Divide Guide")
    assert 0.6 < _figure(guide, MANA, HAD_A_USE) < 0.95


def test_two_mana_from_each_of_your_lands_is_there_every_turn():
    """Resonating Lute: .8 casts, three turns out, .35 of them with an instant or sorcery,
    1.7 mana beyond the lands: 1.5; its own decks spend 3.0."""
    lute = testkit.test_card("Resonating Lute")
    assert 1.2 < _figure(lute, MANA, HAD_A_USE) < 3.2


# invariant: an ability handed to a permanent that is not the card's own kind
def test_a_mana_ability_handed_to_one_other_permanent_stays_as_it_was():
    """A landcycler's and an Aura's own grants are one permanent's, no card's kind; and a
    creature that hands to artifacts alone taps none of its own."""
    for card in (
        testkit.test_card("Spara's Adjudicators"),
        testkit.test_card("Imprisoned in the Moon"),
        testkit.test_card("Mm'menon, the Right Hand"),  # hands to artifacts, is none
    ):
        (handed,) = (
            link
            for link in mana.card_mana_links(card)
            if link.delivery == "granted:activated"
        )
        assert mana_impact._tapped_by_its_own(handed, card) is handed


def test_half_of_what_another_line_exiles_is_played():
    """Tinybones: .62 cards exiled over a game, half of them played: .31."""
    tinybones = testkit.test_card("Tinybones, Bauble Burglar")
    assert 0.22 < _figure(tinybones, DRAWS, "yours") < 0.45


# invariant: fewer plays than half of the cards exiled
def test_fewer_plays_than_half_of_the_cards_exiled_stand():
    """Valgavoth: .39 cards exiled over a game, half of them .2; the .15 plays it lives
    for stay."""
    valgavoth = testkit.test_card("Valgavoth, Terror Eater")
    assert 0.12 < _figure(valgavoth, DRAWS, "yours") < 0.18


# invariant: a permission whose exiled cards outnumber its plays by two
def test_a_play_of_two_cards_exiled_stands_as_it_was():
    """Azula exiles a creature and a nonland card as she comes: half of the two is
    more than the .52 plays she lives for."""
    azula = testkit.test_card("Azula, Cunning Usurper")
    assert 0.45 < _figure(azula, DRAWS, "yours") < 0.6


def test_a_play_held_by_its_own_attack_comes_each_turn_it_attacks():
    """The Lunar Whale: two own turns out after the one it comes (a seen copy), an attack
    on .42 of them, .5 plays on each: .42; as one use at the condition value it was .29."""
    whale = testkit.test_card("The Lunar Whale")
    assert 0.36 < _figure(whale, DRAWS, "yours") < 0.7


def test_a_draw_that_waits_for_an_attack_asks_who_attacks():
    """Summon: Leviathan: chapter II (.68 a copy) finds the Saga itself there to attack
    (.7) and few others of its kinds; at chapter III it is given up: .5 to .6 in all."""
    leviathan = testkit.test_card("Summon: Leviathan")
    assert 0.45 < _figure(leviathan, DRAWS, "yours") < 0.75
    second, third = (
        draw_impact.link_draws(link, leviathan, LIMITED).gained
        for link in draws.card_draw_links(leviathan)
    )
    assert 0 < third < second / 4  # the others of its kinds alone


# invariant: a mode that adds mana is picked when the mana is wanted
def test_a_mode_that_adds_mana_is_wanted_when_it_is_picked():
    """Culber and Stamets enter with a counter or two mana: .79 arrivals x 2 at the
    ritual's .94 = 1.49; two extra mana nobody waited for would be .63."""
    culber = testkit.test_card("Culber and Stamets, Star-Crossed")
    assert 1.3 < _figure(culber, MANA, HAD_A_USE) < 1.6


def test_a_card_you_aim_at_to_exile_is_your_pick():
    """Dawnhand Dissident aims at each card it exiles, .36 over a game: each may be cast
    once, none is halved (HIGH: three counters a cast), beside .16 of its surveil."""
    dissident = testkit.test_card("Dawnhand Dissident")
    assert 0.45 < _figure(dissident, DRAWS, "yours") < 0.6


def test_a_creature_of_the_kind_it_names_taps_itself():
    """Katilda, Dawnhart Prime is a Human: one mana a turn from the turn after she
    comes, as Twitching Doll's .86."""
    katilda = testkit.test_card("Katilda, Dawnhart Prime")
    assert 0.6 < _figure(katilda, MANA, HAD_A_USE) < 0.95
