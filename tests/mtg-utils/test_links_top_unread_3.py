"""What the links and the card numbers make of lines our grammar reads
(``test_oracle_top_unread_3``): each figure worked by hand, on real cards."""

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import (
    ability_boost_impact,
    boost_impact,
    holds,
    rare_conditions,
)
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS, link_impact
from mtg_utils._analysis.signals import extract_signals
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card, test_card_ir

LIMITED = BOARDS["limited"]
KOYA = "Koya, Death from Above"


def _figure(name, family, part, unit):
    test_card_ir(name)  # the trees, from the snapshot's own records
    return sum(
        figure.value
        for of in card_readout(test_card(name), LIMITED).families
        for figure in of.figures
        if (of.family, figure.part, figure.unit) == (family, part, unit)
    )


@pytest.mark.parametrize(
    "name", ["Case of the Trampled Garden", "Case of the Shattered Pact"]
)
def test_a_solved_ability_is_weighed_once_by_what_solves_its_case(name):
    """The line says "Solved" now, and what solves the Case already weighs it: no
    second step for the same wait."""
    card = test_card(name)
    said = [k for k in card_boost_links(card) if k.condition == holds.IS_SOLVED]
    assert said
    for link in said:
        once = boost_impact.solved(link)
        assert (once.conditional, "condition" in once.gates) == (False, False)
        assert once.solved_by is None


# invariant: the same body as before the line said "Solved"
def test_the_trample_of_a_solved_case_is_no_smaller_for_the_word_solved():
    card = test_card("Case of the Trampled Garden")
    (link,) = (k for k in card_boost_links(card) if k.held == "turn")
    bare = replace(boost_impact.solved(link), solved_by=link.solved_by, condition="")
    read = ability_boost_impact.link_ability_boost
    got = read(link, card, LIMITED).value
    assert 0 < got == pytest.approx(read(bare, card, LIMITED, lifted=True).value)


def test_a_case_solved_by_what_no_row_names_keeps_its_condition():
    (link,) = card_boost_links(test_card("Case of the Gateway Express"))
    assert (link.condition, link.conditional) == (holds.IS_SOLVED, True)
    assert boost_impact.solved(link) is None


def test_what_koya_exiles_is_kept_by_a_price_asked_later():
    """You keep what it exiles by paying {3}{B} at the end step: seven mana in one turn,
    or nothing of theirs is gone. A creature of yours is back unpaid."""
    card = test_card(KOYA)
    (link,) = card_leave_links(card, "you")
    assert (link.pays_beside, link.other_colours) == (4, ("B",))
    assert (link.back, link.back_if_yours, link.conditional) == ("blink", True, False)
    free = replace(link, pays_beside=0, other_colours=())
    paid, unpaid = (
        link_impact(one, 3, LIMITED, "theirs", "creature") for one in (link, free)
    )
    # one arrival in four is on turn 7 or later, and the black mana is there in two
    # of five of those
    assert 0.07 * unpaid < paid < 0.13 * unpaid


def test_the_counter_for_an_attack_on_a_battle_asks_for_one():
    links = card_boost_links(test_card("Rampaging Geoderm"))
    (counter,) = (k for k in links if k.held == "counter")
    assert counter.asks == (rare_conditions.A_BATTLE, 1, False)
    (arm,) = counter.branch
    assert (arm.arm, arm.narrows) == ("taken", ("AttackingBattle",))


def test_a_look_that_cloaks_two_leaves_three_and_puts_none_in_hand():
    (link,) = card_draw_links(test_card("Hide in Plain Sight"))
    assert (link.route, link.looked, link.amount) == ("select", 5, 2)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # at most one for each cast that comes to seven mana (.82), at least half of them
        ("Necromantic Selection", 0.41, 0.82),
        # the same at two mana and X, on the turns X is 6 or more
        ("Zero Point Ballad", 0.20, 0.60),
    ],
)
def test_a_creature_comes_back_from_what_was_destroyed(name, low, high):
    links = card_enter_links(test_card(name))
    (back,) = (k for k in links if k.from_zone == "graveyard")
    assert (back.creature, back.types, back.named_by) == (True, ("Creature",), "chosen")
    assert (back.zone_whose, back.under) == ("any", "you")
    if name == "Necromantic Selection":  # the other's line is held by an open row
        assert low <= _figure(name, "arrivals", "yours creature", "arrivals") <= high


# invariant: a recursion before the target was the set of what was destroyed, and after
@pytest.mark.parametrize("name", ["Necromantic Selection", "Zero Point Ballad"])
def test_what_was_destroyed_and_comes_back_is_a_recursion(name):
    keys = {f"{s.key}|{s.scope}|{s.subject}" for s in extract_signals(test_card(name))}
    assert "creature_recursion|you|battlefield" in keys
    assert "permanent_recast|you|reanimate" in keys
