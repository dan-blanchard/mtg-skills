"""The mends of the honest look's second list (bodies, boosts, draws, arrivals, events):
each figure beside the hand figure of its card, a tenth either way, on limited."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import (
    aimed,
    body_presence,
    boost_impact,
    cast_when,
    gates,
    holds,
    how_many,
    learned,
)
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.creature_body import CreatureBody
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils.testkit import test_card


def _figure(name: str, family: str, part: str) -> float:
    for one in value_readout.card_readout(test_card(name), LIMITED).families:
        if one.family == family:
            for figure in one.figures:
                if figure.part == part:
                    return figure.value
    return 0.0


@pytest.mark.parametrize(
    ("name", "digest"),
    [
        (
            "aimed_casts.json",
            "13971dcffe7593732ef0e4ccd568b67364c8783ee6cd47bc101beac46f5d0cc2",
        ),
        (
            "enduring_story.json",
            "47a4abb257efbe0bd37abb30ae24ad6456747270d3012e25b958d4f4a5abb465",
        ),
    ],
)
def test_the_counts_are_the_pinned_ones(name, digest):
    held = files("mtg_utils").joinpath("data", name).read_bytes()
    assert hashlib.sha256(held).hexdigest() == digest


#: own turn 5: .254 of your instants and sorceries on your turn and .096 on theirs, x .19
#: of them and of the Auras beside them (1.093) = .073; at any creature x .682 = .239
def test_a_spell_aimed_at_a_creature_is_counted_by_turn():
    assert aimed.a_round(aimed.AT_YOURS, 5) == pytest.approx(0.073, abs=0.002)
    assert aimed.a_round(aimed.AT_ANY, 5) == pytest.approx(0.239, abs=0.004)


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # a round out's spells aimed at it, your turn's from the one after it arrives:
        # .815 instants and sorceries over a one-drop's turns x .208, x 1.14 in PIO
        ("Akroan Crusader", "tokens", "yours", 0.175, 0.215),
        # .513 over a four-drop's x .208 x .95, x 1.12 in its sets
        ("Gnarlback Rhino", "card draw", "yours", 0.103, 0.126),
        # .714 x .208 x .95 counters, x 1.15 in PIO
        ("Hero of Iroas", "boosts", "counters placed", 0.146, 0.178),
        # ... on each of its 2.1 creatures and itself
        ("Phalanx Leader", "boosts", "counters placed", 0.40, 0.55),
        # a spell at ANY creature: .714 x .717 x .95, x 1.75 in SOS
        ("Melancholic Poet", "life", "theirs", 0.73, 0.89),
        # .1 of what a use of 2 damage at will takes (.536 a cast), and its 2 life
        ("Labyrinth Champion", "removal", "theirs", 0.076, 0.092),
        # valiant: a spell or ability of yours, the spells counted
        ("Nettle Guard", "boosts", "yours", 0.037, 0.047),
        # an opponent's spell aimed at it is another event, .1 of its 1.283 rounds x .95
        ("Cactarantula", "card draw", "yours", 0.11, 0.135),
        # "a spell you control", its controller in the tree: .714 x .208 x .95 connives,
        # a card seen for a card let go at .25, x .89 in its sets
        ("Illuminator Virtuoso", "card draw", "yours", 0.028, 0.034),
        # Pacifism's lock on a creature another player controls (.83 casts held)
        ("Dog Umbra", "locks", "theirs: kept from attacking", 0.80, 0.86),
        ("Dog Umbra", "locks", "theirs: the body locked", 5.8, 7.0),
        ("Dog Umbra", "protection", "yours", 1.8, 2.2),
        # .674 cast x .95 x (.7 x 5 + .3 x 4) to a player; it had read the 4 alone
        ("Arrow Storm", "life", "aimed", 2.7, 3.3),
        ("Lightning Strike", "life", "aimed", 2.0, 2.45),
        # 2.77 rounds x .47 attacks x the .34 with a Mount or a Vehicle, .19 and .18; in
        # OTJ .14 and .02
        ("Miriam, Herd Whisperer", "boosts", "counters placed", 0.13, 0.162),
        # .871 cast x .95 x the .46 of three milled cards that hold no such card to take
        ("Fallaji Archaeologist", "boosts", "counters placed", 0.34, 0.41),
        # .871 cast x .286 others out as one is cast
        ("Hare Apparent", "tokens", "yours", 0.22, 0.28),
        # .594 cast x .95 x the .9 of eight milled cards that hold an even creature
        ("Gyruda, Doom of Depths", "arrivals", "yours creature", 0.45, 0.57),
    ],
)
def test_a_figure_is_the_hand_figure(name, family, part, low, high):
    assert low < _figure(name, family, part) < high


#: a two-drop's turns out by own turn (.28 on turn 2, .36 on turn 5, .25 on turn 8) x the
#: counted story: 1.59 rounds of the 2.77; the story was read as standing NOW (.69)
def test_an_enduring_story_stays_once_three_have_stood():
    curve = [gates.with_a_story(turn) for turn in (2, 4, 6, 9, 20)]
    assert curve == sorted(curve)
    assert curve[2] == pytest.approx(0.706, abs=0.01)
    assert (
        0.370 < _figure("Óin the Brave", "boosts", "yours") < 0.458
    )  # the step on the same creature, 2026-12-25


#: level 3 stands on .004 .09 .18 .24 of your turns 3, 5, 7, 9 (two levels bought, one a
#: turn, half of each round): double strike and haste on the bearer, .8 to 1.0 points
def test_a_class_level_on_your_own_turn_is_counted_not_guessed():
    card = test_card("Blacksmith's Talent")
    (level,) = (one for one in card_boost_links(card) if one.keywords)
    assert level.asks == (holds.OWN_LEVEL, 3, False)
    held = boost_impact.holding(level, card, LIMITED)
    assert held is not None
    assert held(3) < 0.02
    assert 0.15 < held(7) < 0.22
    # .85 at a one-drop's stay, 1.6 to 2.1 times that at a Class's own
    assert (
        1.10 < boost_impact.link_boosted(level, card, LIMITED).value < 1.47
    )  # the step on the same creature, 2026-12-25


#: "a Hero, Equipment, or Vehicle card from among them" is one card of the seven,
#: Gilgamesh's "any number" is all that fit
def test_a_look_takes_no_more_than_it_may():
    (one,) = (
        x
        for x in card_enter_links(test_card("Nick Fury, Agent of S.H.I.E.L.D."))
        if x.looks
    )
    (many,) = (
        x for x in card_enter_links(test_card("Gilgamesh, Master-at-Arms")) if x.looks
    )
    assert (one.keeps, many.keeps) == (1, 0)
    assert (
        0.07
        < _figure("Nick Fury, Agent of S.H.I.E.L.D.", "arrivals", "yours creature")
        < 0.11
    )


#: the kinds a pair names, each its own count: at most 1 - (1 - .189)(1 - .183) on turn
#: 5, fewer beside a creature that takes one of your places
def test_a_pair_of_kinds_is_either_of_them():
    card = test_card("Miriam, Herd Whisperer")
    (put,) = (one for one in card_boost_links(card) if one.held == "counter")
    held = boost_impact.holding(put, card, LIMITED)
    assert held is not None
    assert 0.189 < held(5) < 0.338


#: "cast this spell only if a creature died this turn": counted by turn, with flash
#: either turn of the round
def test_a_cast_that_waits_for_a_death_reads_the_counted_turns():
    shares = cast_when.shares(test_card("Grim Wanderer"), LIMITED)
    assert shares[3] < shares[5] < shares[7]
    died = gates.died(how_many.DIED_ANY, 1, 5, gates.OWN_TURN)
    assert died < shares[5] < 1


#: every copy a hand casts was cast: its haste is one attack of its own
def test_haste_as_long_as_it_was_cast_is_read():
    part = "theirs, its own haste's arrival attack"
    assert _figure("The Tarrasque", "boosts", part) > 1


#: "your life total can't change" binds you; "players can't gain life" the opponent too
def test_a_life_lock_asks_whom_it_binds():
    yours = learned.learned_lines(test_card("Teferi's Protection"), LIMITED)
    theirs = learned.learned_lines(test_card("Skullcrack"), LIMITED)
    assert not any(line.kind.endswith("/life") for line in yours)
    assert any(line.kind.endswith("/life") for line in theirs)


#: a "can't block" under a condition loses the blocks at the condition value alone
def test_cant_block_under_a_condition_keeps_the_rest():
    always = CreatureBody(creature=True, power=2, toughness=2, cant_block=True)
    held = replace(always, cant_block_when=True)
    lost = body_presence._blocks_lost
    assert lost(always, 0.7)[1] == 1
    assert lost(held, 0.7)[1] == pytest.approx(0.7)
