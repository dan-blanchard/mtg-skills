"""Lands, tokens, artifacts and life given up as a price (``links/paid.py``), on real
cards through the readout, limited and Brawl."""

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import paid
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, impact
from mtg_utils.testkit import test_card

CREATURES = "creatures removed"
NONCREATURE = "permanents removed (noncreature)"
LIFE = "life points"
LAND = f"{paid.PAID} land"
TOKEN = f"{paid.PAID} token"
ARTIFACT = f"{paid.PAID} artifact"
ENCHANTMENT = f"{paid.PAID} enchantment"
KINDS = (LAND, TOKEN, ARTIFACT, ENCHANTMENT)


def _figures(name, board, unit):
    read = vr.card_readout(test_card(name), board)
    assert not read.errors
    return {f.part: f for fr in read.families for f in fr.figures if f.unit == unit}


def _kinds(name, board):
    got = _figures(name, board, NONCREATURE)
    return {p: got[p].value for p in KINDS if p in got}


@pytest.mark.parametrize(
    ("name", "part", "limited", "brawl"),
    [
        ("Zuran Orb", LAND, 0.796, 1.299),
        # as often as the Food's mana is made; its own token maker pays nothing
        ("Gilded Goose", TOKEN, 0.672, 0.645),
        ("Fountainport", TOKEN, 0.065, 0.063),
    ],
)
def test_a_price_that_is_no_creature_has_its_kind(name, part, limited, brawl):
    for board, want in ((LIMITED, limited), (BRAWL, brawl)):
        assert _kinds(name, board)[part] == pytest.approx(want, abs=0.005)


# by hand none: "sacrifice two artifacts" is paid by the Saucer's own Treasures, and
# that supply is unread, so no use is paid and no artifact is given up
def test_a_price_the_card_makes_itself_is_given_up_as_often_as_it_buys():
    # two artifacts for each card its draw counts (row R2D.G9.c3): .1 / .95 x 2
    assert _kinds("The Gold Saucer", LIMITED)[ARTIFACT] == pytest.approx(0.21, abs=0.02)


# invariant: the mana number already takes the land off what the Druid brings
def test_a_land_netted_in_the_mana_is_not_charged_twice():
    assert LAND not in _kinds("Springbloom Druid", LIMITED)
    mana = _figures("Springbloom Druid", LIMITED, "mana that had a use")
    assert mana["had a use"].value == pytest.approx(0.923, abs=0.005)  # from the code


# invariant: the Treasure given up for its own mana is in the maker's number
def test_a_token_given_up_for_its_own_ability_is_not_given_up_twice():
    for board in (LIMITED, BRAWL):
        assert not _kinds("Goldspan Dragon", board)


def test_a_price_of_creatures_alone_is_paid_where_a_creature_can_be_put():
    # by hand .184 (Brawl .141) uses a seen copy, .96 of them with a creature card in
    # hand to put, three creatures a use
    for board, want in ((LIMITED, 0.529), (BRAWL, 0.406)):
        got = _figures("Akul the Unrepentant", board, CREATURES)[paid.PAID].value
        assert got == pytest.approx(want, abs=0.005)


@pytest.mark.parametrize(
    ("board", "creature", "artifact", "total"),
    [(LIMITED, 0.717, 0.155, 0.871), (BRAWL, 0.633, 0.120, 0.753)],
)
def test_a_creature_or_an_artifact_is_split(board, creature, artifact, total):
    name = "Umbral Collar Zealot"
    paid_creature = _figures(name, board, CREATURES)[paid.PAID].value
    paid_artifact = _kinds(name, board)[ARTIFACT]
    assert paid_creature == pytest.approx(creature, abs=0.005)
    assert paid_artifact == pytest.approx(artifact, abs=0.005)
    assert paid_creature + paid_artifact == pytest.approx(total, abs=0.005)


def test_a_price_any_permanent_can_pay_takes_no_creature():
    name = "Braids, Arisen Nightmare"
    creature = _figures(name, LIMITED, CREATURES).get(paid.PAID)
    assert creature is None or creature.value == 0
    got = _kinds(name, LIMITED)
    # what the creature paid before, now over the three kinds, at the condition value
    # what "if you do" buys is read at (0.7)
    assert sum(got.values()) == pytest.approx(0.7 * 0.837, abs=0.005)
    for part, want in ((LAND, 0.354), (ARTIFACT, 0.155), (ENCHANTMENT, 0.078)):
        assert got[part] == pytest.approx(want, abs=0.005)


def test_life_paid_is_paid_as_often_as_what_it_buys():
    for board, want in ((LIMITED, -0.806), (BRAWL, -0.672)):
        got = _figures("Necropotence", board, LIFE)["yours"].value
        assert got == pytest.approx(want, abs=0.005)


# invariant: a page that wants the sacrifice reads the ability's own rate
def test_the_pages_own_rate_does_not_move():
    card = test_card("Umbral Collar Zealot")
    got = impact(card, LIMITED, "yours", accepts=paid.is_payment)[0]
    assert got == pytest.approx(0.871, abs=0.005)


@pytest.mark.parametrize(
    ("board", "creature", "token"),
    # as often as its -2/-2 kills (.1665, .1177), .868 of it a creature
    [(LIMITED, 0.1444, 0.0220), (BRAWL, 0.1024, 0.0153)],
)
def test_another_creature_or_a_token_is_split(board, creature, token):
    name = "Old Man Willow"
    paid_creature = _figures(name, board, CREATURES)[paid.PAID].value
    paid_token = _kinds(name, board)
    assert paid_creature == pytest.approx(creature, abs=0.002)
    assert paid_token == {TOKEN: pytest.approx(token, abs=0.001)}


@pytest.mark.parametrize(
    ("board", "token", "land"),
    [(LIMITED, 0.058, 0.3754), (BRAWL, 0.032, 0.202)],  # from the code
)
def test_the_arm_of_a_choice_keeps_its_own_narrowing(board, token, land):
    # "a token or a land": no nontoken artifact or enchantment pays
    got = _kinds("West Wind Avatar", board)
    assert got == {
        TOKEN: pytest.approx(token, abs=0.002),
        LAND: pytest.approx(land, abs=0.002),
    }


@pytest.mark.parametrize(("board", "land"), [(LIMITED, 0.628), (BRAWL, 0.571)])
def test_a_land_beside_an_extra_land_play_is_charged(board, land):
    got = _kinds("Hearthhull, the Worldseed", board)
    assert got[LAND] == pytest.approx(land, abs=0.002)


# a spell's own cost, "sacrifice an artifact or creature", gives up the cheapest there
@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_spells_own_cost_is_paid_as_an_abilitys_is(board):
    # an artifact where one is there on its cast's turn, else a creature
    assert set(_kinds("Deadly Dispute", board)) == {ARTIFACT}
