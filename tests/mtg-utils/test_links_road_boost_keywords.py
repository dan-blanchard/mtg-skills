"""Keywords given and lands that fight (the road to an honest 95, slice 8): hand figures
by ``impact/road-boost-keywords/hand.py`` and ``hand2.py`` (the pinned mix, rents and
stocks; the uses by the shared machinery), on real cards through the public entries."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import animated as an
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.ability_boost_impact import ability_boosts
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.opened import open_lines
from mtg_utils.testkit import test_card

LIMITED, BRAWL = BOARDS["limited"], BOARDS["brawl"]
#: limited with no card's own counts, where a hand figure is the kind's
KINDS = replace(LIMITED, own_counts=False)


def _near(value: float, hand: float) -> bool:
    return hand * 0.9 < value < hand * 1.1


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # {4} once: each new share that has paid is a 3/3 from that turn on
        # (4.585, 5.723), its vigilance's rents 1.14 times the plain body's
        ("Soulstone Sanctuary", 5.227, 6.524),  # the 1.14: from the code
    ],
)
# invariant: the kind's hand figure, on the board without a card's own counts
def test_a_land_that_becomes_a_creature_for_good(name, limited, brawl):
    card = test_card(name)
    for board, hand in ((KINDS, limited), (BRAWL, brawl)):
        got = an.presence(card, board)
        assert _near(got.value, hand), (name, got.value)
        assert got.status == qp.QUICK
    # its {4} is asked once, and its vigilance is the body's, no boost of its own
    assert 0 < an.asked(card, LIMITED) < 4
    (link,) = bo.card_boost_links(card)
    assert bi.unsized_word(link, card) == bi.ITS_BODY


# invariant: a land that is a creature for a turn alone is not one for good
def test_a_land_that_fights_for_a_turn_has_no_body_for_good():
    assert an.becomes(test_card("Mutavault")) is None


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # one +1/+1 a turn after the Role, times the share an effect is delivered
        (
            "Protective Parents",
            0.511,
            0.270,  # the step on the same creature, 2026-12-25
        ),  # by hand; the step on the same creature, 2026-12-25
        # the same once {1} and the Veteran are paid, on ANOTHER creature
        (
            "Embereth Veteran",
            0.753,
            0.657,  # the step on the same creature, 2026-12-25
        ),  # from the code; the step on the same creature, 2026-12-25
    ],
)
def test_a_young_hero_role_is_its_first_counter(name, limited, brawl):
    card = test_card(name)
    for board, hand in ((KINDS, limited), (BRAWL, brawl)):
        got = bi.boosted(card, board)
        assert _near(got.yours, hand), (name, got.yours)
        assert got.status == qp.QUICK


# invariant: a Cursed Role (its bearer a 1/1) is still read by nothing
def test_a_cursed_role_on_its_own_card_is_a_loss():
    # a 3/3 made a 1/1 (row R2B.cursed.p1): 1.9 a round x 1.5 to 2.3 rounds
    assert -4.4 < bi.boosted(test_card("Cursed Courtier"), LIMITED).yours < -2.6


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # .16 such turns a seen copy (hand2.py), half a round each: about 2.6 of your
        # creatures +1/+1 (1.35 a use), or one attacker +2/+0
        # (the three ranges: from the code)
        ("Restless Prairie", 0.113, 0.156),  # the step on the same creature, 2026-12-25
        (
            "Restless Ridgeline",
            0.0273,
            0.0492,
        ),  # the step on the same creature, 2026-12-25
        (
            "Restless Vinestalk",
            0.0170,
            0.0396,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_the_attack_trigger_of_a_land_that_fights(name, least, most):
    got = ability_boosts(test_card(name), KINDS)
    assert least < got.yours < most, (name, got.yours)


def test_the_creatures_that_attack_with_yours_are_yours():
    for name in ("Targ Nar, Demon-Fang Gnoll", "Wingnut, Bat on the Belfry"):
        links = bo.card_boost_links(test_card(name))
        sides = {lk.side for lk in links if lk.delivery == "triggered:attacks"}
        assert sides == {"yours"}, name


def test_a_choice_among_keywords_reads_the_best_alone():
    # menace or lifelink on a crime (.3 of 1.475 later turns): one of the two, the life
    # of .445 uses x .51 turns with an attack x .7 x 2.2 power (ruling G808 (3))
    got = ability_boosts(test_card("Rattleback Apothecary"), LIMITED)
    assert got.yours == 0
    assert 0.31 < got.drained < 0.39


def test_a_single_attacking_creature_of_your_attack_trigger_is_yours():
    # only the active player's creatures attack (CR 508.1a)
    (link,) = bo.card_boost_links(test_card("Restless Ridgeline"))
    assert (link.side, link.who) == ("yours", "one")


# invariant: an instant may be cast while either player attacks
def test_an_instants_attacking_creature_may_be_either_players():
    sides = {lk.side for lk in bo.card_boost_links(test_card("Run Amok"))}
    assert sides == {"either"}


def test_the_kind_a_chosen_target_is_named_by_stays_with_its_keyword():
    card = test_card("Manifold Mouse")
    links = bo.card_boost_links(card)
    assert {lk.narrowed for lk in links} == {("Subtype:Mouse",)}
    # double strike, the best alone, unmoved by the narrowing: the review's 2.078 of 2.70
    # combats, .77 each; a Mouse itself, it always has its target: 4.66 as counted
    assert _near(ability_boosts(card, LIMITED).yours, 3.55)


def test_a_counter_a_use_is_paid_no_more_often_than_it_entered_with():
    card = test_card("Atraxa's Skitterfang")
    assert {lk.counter_uses for lk in bo.card_boost_links(card)} == {3}
    # the first three turns of each copy: 1.67 of 2.27 uses, 1.3 life of 1.8 as lifelink
    got = ability_boosts(card, LIMITED).drained
    assert 1.2 < got < 1.45, got


def test_a_line_of_two_boosts_holds_both():
    """Phase reads both halves since v0.155.0: red attackers +2/+0, white ones +0/+2."""
    card = test_card("Agrus Kos, Wojek Veteran")
    assert not open_lines(card)
    got = {
        link.narrowed: (link.power, link.toughness, link.side)
        for link in bo.card_boost_links(card)
    }
    assert got == {
        ("Attacking", "HasColor:Red"): (2, 0, "yours"),
        ("Attacking", "HasColor:White"): (0, 2, "yours"),
    }


def test_a_grant_to_tokens_just_made_is_their_own():
    card = test_card("Mardu Charm")
    assert not open_lines(card)
    (link,) = bo.card_boost_links(card)
    assert link.to_made
