"""What the links and the card numbers make of lines our grammar reads
(``test_oracle_top_unread_3``): each figure worked by hand, on real cards."""

import hashlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import (
    ability_boost_impact,
    boost_impact,
    holds,
    how_often,
    rare_conditions,
)
from mtg_utils._analysis.links.boosts import (
    card_boost_links,
    of_a_solved_case,
    solves,
)
from mtg_utils._analysis.links.card_kinds import at_home
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS, link_impact
from mtg_utils._analysis.signals import extract_signals
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.trees import trees_for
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
    ours = replace(LIMITED, own_counts=False)
    got = read(link, card, ours).value
    assert 0 < got == pytest.approx(read(bare, card, ours, lifted=True).value)
    # and its own .91 logged uses lift the line that is read at fewer
    assert got < read(link, card, LIMITED).value < 1.6 * got


#: sha256 of data/solved_cases.json, written by
#: ``impact/mend-unread-top-parser-3/make_solved.py``
SOLVED_CASES = "461e9a70578cf05c4634f4981c4ef8d0a3f1708f0e13d2704e9419e8f0d3b1e2"
GATEWAY = "Case of the Gateway Express"


def test_the_counts_of_solved_cases_are_the_ones_written():
    raw = files("mtg_utils").joinpath("data/solved_cases.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SOLVED_CASES


def test_a_case_solved_by_three_attackers_is_solved_as_often_as_counted():
    """Solved for .350 of the attackers its players made while it was out (39,810 games
    of MKM), and never on the turn it comes; the condition value would be .7."""
    card = test_card(GATEWAY)
    (link,) = card_boost_links(card)
    assert (link.condition, link.solved_by) == (
        holds.IS_SOLVED,
        ("AttackedThisTurn", 3),
    )
    home = at_home(card, LIMITED)
    now, always = (
        boost_impact.link_boosted(one, card, home).value
        for one in (link, boost_impact.solved(link))  # as if solved from the start
    )
    assert 0.28 * always < now < 0.42 * always
    # by its own cast turns, most of them turns 4 to 6: 1.33 of 3.32 attackers a copy
    assert 0.9 < _figure(GATEWAY, "boosts", "yours", "points of win chance") < 1.4


def test_a_case_is_never_solved_on_the_turn_it_comes():
    (link,) = card_boost_links(test_card(GATEWAY))
    out = boost_impact.once_solved(test_card(GATEWAY), LIMITED, link)
    # cast on turn 2 or 3: the share by turn 5 is .13 to .29, by turn 8 about .55 to .6
    assert out(2) == 0
    assert 0 < out(4) < out(5) < 0.2 < out(6) < out(8) < 0.6


def test_a_case_nobody_counted_is_read_as_before():
    """Solved by a total power of eight: the condition value once, by its row."""
    (link,) = (
        k
        for k in card_boost_links(test_card("Case of the Trampled Garden"))
        if k.held == "turn"
    )
    assert link.solved_by == ("PropertyAggregate", 8)
    out = boost_impact.once_solved(
        test_card("Case of the Trampled Garden"), LIMITED, link
    )
    assert out(3) < out(5) < 0.85 < out(12)  # on every turn but the one it comes


@pytest.mark.parametrize(
    ("name", "origin", "by"),
    [
        # a static, a trigger, and the body the Case itself is
        (GATEWAY, "static", ("AttackedThisTurn", 3)),
        ("Case of the Crimson Pulse", "trigger", ("HandSize", 0)),
        ("Case of the Gorgon's Kiss", "static", ("ZoneChangeCountThisTurn", 3)),
    ],
)
def test_one_answer_says_which_line_waits_for_the_case(name, origin, by):
    (tree,) = trees_for(test_card(name))
    # (its enters trigger, which works at once, is none of them)
    assert [u.origin for u in tree.units if of_a_solved_case(u)] == [origin]
    assert solves(tree) == by


def test_a_gift_given_is_a_deed_nobody_counted():
    """Jolly Gerbils: .33 uses a copy counted on limited; elsewhere the step of a crime
    or of evidence collected, an event of phase's own as they are."""
    card = test_card("Jolly Gerbils")
    (drawn,) = [k for k in card_draw_links(card) if k.delivery.startswith("triggered")]
    assert drawn.delivery == "triggered:givegift"
    assert how_often.placed_row("givegift") == "givegift"
    steps = how_often._steps()
    assert steps["givegift"] == steps["commitcrime"] == steps["collectevidence"]
    assert 0.30 < _figure("Jolly Gerbils", "card draw", "yours", "cards") < 0.33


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
