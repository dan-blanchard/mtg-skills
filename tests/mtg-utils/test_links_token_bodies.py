"""A made token has a size, and what it can do (rows TK.1 to TK.3): each figure through
the public entry, inside a range round one worked by hand from the inputs' files."""

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import answers
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import token_body_impact as tb
from mtg_utils._analysis.links import trick_impact as ti
from mtg_utils._analysis.links.boost_impact import boosted
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, bodies
from mtg_utils._analysis.links.token_bodies import card_token_body_links
from mtg_utils.testkit import test_card

CLOSE = 0.02


def _family():
    (family,) = [f for f in fm.FAMILIES if f.name == "token body"]
    return family


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # tokens at their size: the curve by size, 2026-12-24
        ("Argivian Cavalier", 5.210, 4.498),  # one 1/1, with the card
        ("Hellspur Posse Boss", 8.301, 6.648),  # two 1/1s, a turn later
        # two 1/1s that can't block: less what a defender loses (G710)
        ("Redcap Gutter-Dweller", 4.111, 3.286),
    ],
)
def test_a_token_is_worth_its_body(name, limited, brawl):
    card = test_card(name)
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        got = tb.token_bodies(card, board)
        assert got.body == pytest.approx(hand, rel=CLOSE)
        assert "TK.1" in got.rows


def test_a_tokens_own_boost_is_read_as_a_cards():
    # {T}: +1/+0, used on .154 of the turns, half a round each, two of them
    pair = tb.token_bodies(test_card("Hellspur Posse Boss"), LIMITED)
    assert 0.0538 < pair.boost < 0.118  # the step on the same creature, 2026-12-25
    # a land a turn half the time, a point of power on a 2/2 for half a round
    bird = tb.token_bodies(test_card("Gysahl Greens"), LIMITED)
    assert 0.07 < bird.boost < 0.13
    assert "TK.3" in bird.rows


def test_a_copy_of_a_chosen_permanent_is_an_average_creature():
    card = test_card("Relm's Sketching")
    (link,) = card_token_body_links(card)
    assert link.source == "average"
    assert bodies(card, LIMITED) == 0  # the count the tuner reads stays
    got = tb.token_bodies(card, LIMITED)
    small = tb.token_bodies(test_card("Argivian Cavalier"), LIMITED).body
    assert got.rows == ("TK.2",)
    assert small * 0.8 < got.body < small * 1.5


def test_a_copy_with_half_the_counters_is_half_as_large():
    """Ochre Jelly, {X}{G} 0/0 trample with X +1/+1 counters: when it dies, a copy "with
    half that many +1/+1 counters on it, rounded down". Worked by hand: cast for X = 4
    on turn five it leaves a 2/2 trampler, worth a little more there than Greensleeves'
    plain 2/2 Badger, and well under the 4/4 the card itself was."""
    jelly, badger = test_card("Ochre Jelly"), test_card("Greensleeves")
    (copy,), (plain,) = card_token_body_links(jelly), card_token_body_links(badger)
    assert copy.source == "itself"
    assert copy.body.counted is not None
    assert copy.body.counted.one_for == 2
    half, two = (
        tb._body_price(card, link, LIMITED, 5)
        for card, link in ((jelly, copy), (badger, plain))
    )
    full = replace(
        copy, body=replace(copy.body, counted=replace(copy.body.counted, one_for=1))
    )
    assert 1 < half / two < 1.25
    assert half < 0.7 * tb._body_price(jelly, full, LIMITED, 5)


def test_a_treasure_is_no_body():
    # invariant: a Treasure's own family reads it, before and after
    assert bodies(test_card("Big Score"), LIMITED) == 0
    assert card_token_body_links(test_card("Big Score")) == ()


def test_a_token_that_cant_block_says_so():
    (link,) = card_token_body_links(test_card("Redcap Gutter-Dweller"))
    assert (link.body.power, link.body.toughness, link.body.cant_block) == (1, 1, True)


def test_the_tokens_pump_is_answered_for():
    family = _family()
    (pair,) = card_token_body_links(test_card("Hellspur Posse Boss"))
    (plain,) = card_token_body_links(test_card("Argivian Cavalier"))
    assert family.folds(pair) == ("Pump",)
    assert family.folds(plain) == ()


@pytest.mark.parametrize("name", ["Voice of Victory", "Dalkovan Packbeasts"])
def test_a_token_gone_as_the_turn_ends_is_worth_one_attack(name):
    # mobilize (CR 702.181a): half a round of a 1/1, never the rest of the game
    card = test_card(name)
    (link,) = card_token_body_links(card)
    assert link.one_turn
    for board in (LIMITED, BRAWL):
        assert 0.9 < tb.token_bodies(card, board).body / bodies(card, board) < 1.2


def test_a_token_that_enters_tapped_loses_its_first_block():
    # two 1/1 fliers for two mana, less half their first turn's rent (by hand)
    card = test_card("Shadow Summoning")
    (link,) = card_token_body_links(card)
    assert (link.tapped, link.one_turn) == (True, False)
    for board, hand in ((LIMITED, 9.356), (BRAWL, 7.765)):
        assert tb.token_bodies(card, board).body == pytest.approx(hand, rel=CLOSE)


def test_a_zero_zero_its_maker_puts_counters_on_lives():
    # a 0/0 Fractal with three counters (CR 704.5f): the lowest band's body here, the
    # counters the boost number's
    card = test_card("Additive Evolution")
    (link,) = card_token_body_links(card)
    assert (link.body.toughness, link.countered) == (0, True)
    assert tb.token_bodies(card, LIMITED).body > 0


def test_a_tokens_body_is_no_second_effect_beside_a_pump():
    # the count and the body are one effect: a pump beside a token counts it once
    name = "Shadow Summoning"
    assert ti.other_families(test_card(name), frozenset({name})) == {"body"}


@pytest.mark.parametrize(
    ("name", "open_"),
    [
        # repinned (packet bodies-1): X as the board counts it on the turn it is made
        ("Dance of the Tumbleweeds", False),
        # an opponent's token, read on their side (packet bodies-2)
        ("Severance Priest", False),
        ("Resolute Reinforcements", False),
    ],
)
def test_a_token_of_an_unread_size_leaves_its_line_open(name, open_):
    # the count of tokens alone answers for no creature token nobody sizes
    card = test_card(name)
    abilities = ac.classify(fm.card_row(card, LIMITED))
    assert any(answers.NO_SIZE in one.silent for one in abilities) is open_
    assert (ac.card_class(abilities) == "covered") is not open_


@pytest.mark.parametrize(
    # the Germ's whole body, no small body's rent taken off a 0/0 (shapes-4)
    ("name", "limited"),
    [
        ("Mandibular Kite", 6.898),
        ("Colossal Dreadmask", 7.662),
    ],  # the step on the same creature, 2026-12-25
)
def test_a_living_weapons_germ_is_held_by_its_equipment(name, limited):
    # a 0/0 its maker attaches itself to (CR 702.92a): read, its body the boost's
    card = test_card(name)
    (link,) = card_token_body_links(card)
    assert tb.zero_word(card, link, LIMITED) == tb.ON_BEARER
    abilities = ac.classify(fm.card_row(card, LIMITED))
    assert ac.card_class(abilities) == "covered"
    assert boosted(card, LIMITED).yours == pytest.approx(limited, rel=CLOSE)


@pytest.mark.parametrize(
    ("board", "damage", "body"), [(LIMITED, 0.620, 9.56), (BRAWL, 0.440, 7.18)]
)
def test_tokens_a_sneaked_spell_makes_attacking_deal_their_damage(board, damage, body):
    """The Last Ronin's Technique: three 1/1s, attacking after blocks where its sneak
    cost was paid (CR 702.190a, 508.4d). By hand: its own .518 of casts sneaked x the
    share of copies cast (.738 on limited, .523 on Brawl) x (3 power less the 1.38 of
    the attacker given back), one opponent's life; as many lose their first block,
    half a round, of the three bodies' 10.67 and 7.98 points."""
    card = test_card("The Last Ronin's Technique")
    read = _family().read
    assert read is not None
    got = {f.part: f for f in read(card, board, None)}
    attack = got[fm.ARRIVAL_ATTACK]
    assert (attack.unit, attack.status) == (fm.LIFE_POINTS, fm.QUICK)
    assert attack.value == pytest.approx(damage, abs=0.02)
    assert got["yours"].value == pytest.approx(body, rel=0.02)
    # two Humans put in as attackers are declared may be blocked, and come each attack
    garrison = test_card("Hanweir Garrison")
    came = {f.part: f.value for f in read(garrison, board, None)}
    assert 0 < came[fm.ARRIVAL_ATTACK] < came["yours"]
