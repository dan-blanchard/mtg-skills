"""The read-through's tenth, bodies, bases, copies and tokens (ADR-0070's amendment of the
same title): what a line asks before it gives a body anything, read off the tree."""

from types import SimpleNamespace

import pytest

from mtg_utils._analysis.links import (
    ability_boost_impact,
    boost_impact,
    boosts,
    impact,
    opened,
    token_bodies,
    trick_impact,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

BOARDS = (impact.LIMITED, impact.BRAWL)


@pytest.mark.parametrize("board", BOARDS)
@pytest.mark.parametrize("name", ["Unassuming Sage", "Spellbook Vendor"])
def test_a_role_you_may_pay_for_is_no_free_role(name, board):
    card = {
        "Unassuming Sage": test_card("Unassuming Sage"),
        "Spellbook Vendor": test_card("Spellbook Vendor"),
    }[name]
    (role,) = [lk for lk in boosts.card_boost_links(card) if lk.token]
    assert role.price == "mana"
    got = boost_impact.boosted(card, board)
    # packet-boosts-1 reads the price: paid at the condition value, its mana charged
    assert "R2B.G9" in {row for row, _status in got.parts[0].inputs}
    assert got.asked > 0


def test_a_damage_trigger_watches_the_damage_source():
    for card, kind in (
        (test_card("Stensia Masquerade"), "Subtype:Vampire"),
        (test_card("Vraska, Swarm's Eminence"), "WithKeyword:Deathtouch"),
    ):
        (counter,) = [
            lk
            for lk in boosts.card_boost_links(card)
            if lk.delivery == "triggered:deals_damage"
        ]
        assert counter.watch_narrowed == (kind,)
        words = {p.word for p in boost_impact.boosted(card, impact.LIMITED).parts}
        assert boost_impact.SOURCE_KIND in words


def test_a_condition_on_the_static_an_effect_confers_gates_its_keyword():
    card = test_card("Expressive Firedancer")
    pump, strike = boosts.card_boost_links(card)
    assert (pump.conditional, strike.conditional) == (False, True)
    # +1/+1 at your instants and sorceries alone: about half of what the base read
    # (1.19) with double strike at every one of them
    pumped, struck = ability_boost_impact.ability_boosts(card, impact.LIMITED).parts
    assert 0.45 < pumped.value < 0.7
    # the second effect never shows the first one's figure: what double strike adds
    # where five mana was spent (.17 of the casts), row R2B.second
    assert 0.06 < struck.value < 0.13


def test_a_spells_conditional_second_effect_shows_no_figure_of_the_first():
    card = test_card("Stolen Vitality")
    pump, trample = boosts.card_boost_links(card)
    first = trick_impact.link_trick(pump, card, impact.LIMITED)
    got = trick_impact.link_trick(trample, card, impact.LIMITED)
    # the evasion row's damage less the pump's own, at .7 (row R2B.second)
    assert first.damage != got.damage
    assert 0.31 < got.damage < 0.38


@pytest.mark.parametrize("board", BOARDS)
@pytest.mark.parametrize("name", ["The Thing, Ben Grimm", "Abomination"])
# invariant: a body in the top band gains nothing whoever deals the damage
def test_a_zero_answer_stands_before_the_damage_sources_word(name, board):
    card = {
        "The Thing, Ben Grimm": test_card("The Thing, Ben Grimm"),
        "Abomination": test_card("Abomination, Irradiated Brute"),
    }[name]
    words = [p.word for p in boost_impact.boosted(card, board).parts]
    assert words == [boost_impact.TOP_BAND]


def test_a_base_size_beside_a_protective_keyword_gets_the_riders_word():
    card = test_card("Water Wings")
    (link,) = boosts.card_boost_links(card)
    got = trick_impact.link_trick(link, card, impact.LIMITED)
    assert (link.base_set, got.word) == ((4, 4), trick_impact.PROTECTIVE_RIDER)


def test_a_token_has_the_keywords_the_next_sentence_gives_it_for_good():
    card = test_card("Dragonbroods' Relic")
    (link,) = token_bodies.card_token_body_links(card)
    assert link.body.keywords == {"flying", "lifelink"}


def _nodes(card):
    return [n for u in trees_for(card)[0].units for n in u.iter_typed()]


# invariant: a sentence after two token makers gives neither its keywords
def test_a_grant_after_two_kinds_of_token_is_neither_tokens_own():
    grant = _nodes(test_card("Dragonbroods' Relic"))
    two_kinds = _nodes(test_card("Eiganjo Uprising"))
    unit = SimpleNamespace(iter_typed=lambda: [*two_kinds, *grant])
    assert token_bodies._given_for_good(unit) == ()


# invariant: a die's row that waits on a death is no "dies this turn"
def test_a_rolled_rows_death_is_not_this_turns():
    lines = opened.open_lines(test_card("The Deck of Many Things")).values()
    assert opened.DIES_THIS_TURN not in {line.word for line in lines}


@pytest.mark.parametrize(
    ("card", "word", "stands"),
    [
        (test_card("Turn Inside Out"), opened.DIES_THIS_TURN, "boost"),
        (test_card("Felonious Rage"), opened.DIES_THIS_TURN, "boost"),
        (test_card("Sita Varma, Masked Racer"), opened.COUNTED_BASE, opened.ALL),
        (test_card("Taskmaster, Mercenary Mimic"), opened.COPY_EACH_TURN, opened.ALL),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_a_line_no_family_reads_rightly_is_open_by_its_shape(card, word, stands):
    (line,) = [v for v in opened.open_lines(card).values() if v.word == word]
    assert stands in line.stands


def test_what_comes_when_the_creature_dies_this_turn_is_no_familys_number():
    card = test_card("Turn Inside Out")
    assert opened.as_read(card, "boost") is card
    assert opened.as_read(card, "made body") is not card


# invariant: a card's own counted base size is its body's reading
def test_a_cards_own_counted_base_size_is_not_opened():
    assert not opened.open_lines(test_card("PuPu UFO"))


def test_the_relics_uses_are_no_number_while_its_colours_are_unread():
    card = test_card("Dragonbroods' Relic")
    for family in ("token body", "body", "leave", "life"):
        assert opened.as_read(card, family) is not card
    assert opened.as_read(card, "mana") is card
