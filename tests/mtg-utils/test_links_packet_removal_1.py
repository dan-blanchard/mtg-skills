"""Mends of the removal, countering and copied-token readings (the road's second round,
packet removal-1). A range is a hand figure worked from limited's pinned figures, a
tenth either way; a part that must not be there reads none."""

import pytest

from mtg_utils._analysis.links import families as fam
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
from mtg_utils._analysis.links.impact import LIMITED, impact, side_share
from mtg_utils._analysis.links.token_body_impact import token_bodies
from mtg_utils._analysis.links.ways import colourless_share
from mtg_utils.testkit import test_card, test_card_ir

assert test_card_ir  # the snapshot keeps each card's phase records

PLAIN_KILL, BITE = 0.722, 0.96


# (the kinds' reading; a card's own count is ``test_links_own_door.py``'s)
KINDS = {**BOARDS, "limited": LIMITED}


def _parts(card: dict, family: str, board: str = "limited") -> dict[str, float]:
    figures = fam.figures_of(fam.by_name(family), card, KINDS[board], None)
    return {figure.part: figure.value for figure in figures if figure.value}


@pytest.mark.parametrize(
    ("name", "family", "part", "hand"),
    [
        # a bite of twice the power is a plain kill of its cast: .693 / .96
        ("Chocobo Kick", "leave", "theirs", 0.722),
        ("Bite Down", "leave", "theirs", 0.722 * 0.96),
        # .782 cast x one creature of yours returned with theirs, a loss but for the .49
        # of it you cast again
        ("Run Away Together", "leave", "yours", 0.782 * 0.514),
        # the exile's .737 x the counted {C} kicks from turn 3 on (.565)
        ("Utter Insignificance", "leave", "theirs", 0.737 * 0.565),
        # a planeswalker is about .01 of a game's targets
        (
            "Imprisoned in the Moon",
            "leave",
            "theirs: planeswalker, alternative to its creature",
            0.0106,
        ),
        # an artifact held for a target .27 x .7 (mana value X) x .312 cycled
        ("Webstrike Elite", "leave", "theirs: artifact", 0.27 * 0.7 * 0.312),
        # a counter of its cast and use (two mana): .153 instants and sorceries x .7
        ("Fugitive Droid", "countering", "inferred", 0.153 * 0.7),
        ("Keep Safe", "countering", "inferred", 0.153 * 0.7),
        # 2.3 of its turns out x .0165 spells of mana value 0 a turn
        ("Boromir, Warden of the Tower", "countering", "measured", 2.3 * 0.0165),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_hand_figures(name: str, family: str, part: str, hand: float):
    got = _parts(test_card(name), family)[part]
    assert 0.9 * hand <= got <= 1.1 * hand


@pytest.mark.parametrize(
    ("name", "gone"),
    [
        # the creature it met, or "that player's", is an opponent's (CR 509.1a)
        ("East-Mark Cavalier", "yours"),
        ("Order of the Mirror // Order of the Alabaster Host", "turned over: yours"),
        ("Fear of Burning Alive", fam.AIMED_AT_YOUR_OWN),
        ("Run Away Together", fam.AIMED_AT_YOUR_OWN),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_no_loss_of_yours_that_the_card_cannot_make(name: str, gone: str):
    parts = _parts(test_card(name), "leave")
    assert gone not in parts
    assert any("theirs" in part for part in parts)


@pytest.mark.parametrize(
    ("name", "least", "most", "row"),
    [
        # .837 x .95 of a level-up x .33 with a token x a 1/1's 7.1 points
        (
            "Caretaker's Talent",
            1.03,  # (BLB's own tokens: a tenth fewer early than the average deck's)
            1.26,
            "R2T.G6.k1",
        ),  # the curve by size, 2026-12-24
        # .594 with its attacks x .7 with a card in the graveyard, an average body
        (
            "Sin, Spira's Punishment",
            3.08,
            4.76,
            "R2T.G2.k1",
        ),  # event counted (worked: Sin, Warbeast, Valkyrie's Call)
        # one average creature, cast .658 and .674 of the copies seen
        ("Echocasting Symposium", 5.0, 6.2, "TK.2"),
        ("Fractured Identity", 5.4, 6.6, "TK.2"),
        # an attacker for one turn a round, never a body that stays
        ("Mardu Siegebreaker", 1.2, 1.8, "TK.2"),
    ],
)
def test_copied_tokens(name: str, least: float, most: float, row: str):
    got = token_bodies(test_card(name), LIMITED)
    assert least <= got.body + got.boost <= most
    assert row in got.rows


# invariant: the kinds' reading, which no card's own count moves
def test_an_attacking_copy_of_the_turned_card():
    parts = _parts(
        test_card("Sun-Blessed Guardian // Furnace-Blessed Conqueror"), "token body"
    )
    assert 0 < parts["turned over: yours"] < 1


def test_one_use_of_an_ability_that_spends_its_equipment():
    links = card_leave_links(test_card("Citizen's Crowbar"), side_share("theirs"))
    assert [link.repeatable for link in links if link.verb == "Destroy"] == [False]


def test_a_planeswalker_chosen_before_the_damage():
    links = card_leave_links(test_card("Galvanic Discharge"), side_share("theirs"))
    assert {link.route for link in links} == {"damage", "loyalty"}
    # three energy, so three damage: .0103 of the copies seen x .2324
    got = fam.nc.permanents_removed(test_card("Galvanic Discharge"), LIMITED)
    assert 0.0023 < got.theirs.alternative.planeswalker < 0.0025
    assert got.left == ()


def test_a_colourless_price_is_counted_on_limited_alone():
    assert colourless_share(3, LIMITED) < colourless_share(5, LIMITED) < 1
    assert colourless_share(3, BOARDS["commander"]) == 1
    # a card that makes its own Eldrazi Spawn brings the {C}
    links = card_leave_links(test_card("Spawn-Gang Commander"), side_share("theirs"))
    assert not any(link.colourless for link in links)


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
def test_the_tuners_number_moves_by_the_bite_alone(board: str):
    kick = impact(test_card("Chocobo Kick"), BOARDS[board], "theirs")[0]
    bite = impact(test_card("Bite Down"), BOARDS[board], "theirs")[0]
    assert kick > bite


# invariant: the kinds' reading, which no card's own count moves
def test_a_paid_few_of_the_tapped_kept_down():
    # .674 cast x .95 x ONE of them x .7 that there is energy to pay
    parts = _parts(test_card("Suppression Ray // Orderly Plaza"), "taps")
    hand = 0.674 * 0.95 * 0.7
    kept = next(value for part, value in parts.items() if "kept down" in part)
    assert 0.9 * hand <= kept <= 1.1 * hand
    tapped = next(value for part, value in parts.items() if part.endswith("tapped"))
    assert tapped > 3 * kept


def _own_losses(name: str) -> dict[tuple[str, ...], float]:
    card, leave = test_card(name), fam.by_name("leave")
    links = card_leave_links(card, side_share("yours"))
    return {
        link.narrowed: leave.value(card, link, "yours", LIMITED, lambda _status: None)
        for link in links
        if link.verb == "Sacrifice" and link.creature
    }


def test_a_token_you_may_not_have_is_no_certain_loss():
    # cast .83 x .95; the counted share of own turns 5 on with a creature token, .33
    gaius = _own_losses("Gaius van Baelsar")
    assert 0.9 * 0.27 <= gaius[("Token",)] <= 1.1 * 0.27
    assert gaius[("NonToken",)] > 0.7
    # any token: a creature's (.10 .19 .27 .31 on turns 2 to 5) or one counted
    # noncreature kind's beside it (0 .12 .14 .15): .34 of the turns a two-drop comes,
    # x .87 cast; the exile it buys is bought as often
    shirriff = _own_losses("Shire Shirriff")
    assert 0.9 * 0.295 <= shirriff[("Token",)] <= 1.1 * 0.295
    theirs = impact(test_card("Shire Shirriff"), LIMITED, "theirs")[0]
    # (read in its own set, LTR: tokens on .45 to .55 of the turns from turn 4)
    assert 0.9 * 0.237 <= theirs <= 1.1 * 0.237


# invariant: the kinds' reading, which no card's own count moves
def test_what_a_price_paid_as_it_resolves_buys_is_read_beside_it():
    # .91 casts while she is out in SOS (.35 to .57 instants and sorceries a turn, 1.8
    # times the pooled .513) x an artifact to give on .7 of their turns
    parts = _parts(test_card("Mica, Reader of Ruins"), fam.EFFECT_EVENTS)
    assert [0.9 * 0.64 <= value <= 1.1 * 0.64 for value in parts.values()] == [True]


# invariant: the kinds' reading, which no card's own count moves
def test_a_trick_beside_a_food_given_up_is_the_plain_trick():
    parts = _parts(test_card("Pippin's Bravery"), "boost")
    assert 0 < parts["theirs, killed by a trick"] < 0.12
    # a pump beside a bite is the removal number's
    assert not _parts(test_card("Punishing Punch"), "boost")
