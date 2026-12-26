"""Slice p4-effects-1: a planeswalker behind comes by what its front waits for, and a
creature that comes back with a counter gets it (row R2E.walker.e8). Each range is a
hand figure a tenth either way: the turn the wait comes from the counted files, the
walker's own stay after it."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import back_face, faces, families, opened, walker_turns
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.walker_turns import Comes


@pytest.mark.parametrize(
    ("name", "cast", "turn", "low", "high"),
    [
        # its own Cat gone, a token's stay: .52 of them by the fourth turn after
        ("Ajani, Nacatl Pariah // Ajani, Nacatl Avenger", 2, 6, 0.46, 0.58),
        # two Clues of four attacks at .42 (Poisson 1.68: .50), four mana there on turn 5,
        # or a third card anyway (.02 to .04 a turn)
        ("Tamiyo, Inquisitive Student // Tamiyo, Seasoned Scholar", 1, 5, 0.49, 0.61),
        # five cards buried, three of them its own loots by turn 5: two or more others
        ("Jace, Vryn's Prodigy // Jace, Telepath Unbound", 2, 5, 0.5, 0.61),
        # three attackers on .07 of turns 5, .10 of 6
        ("Kytheon, Hero of Akros // Gideon, Battle-Forged", 1, 5, 0.08, 0.12),
        # .34 to .5 nontoken creatures of yours a round: 1 - e^-1.15 after three
        ("Liliana, Heretical Healer // Liliana, Defiant Necromancer", 3, 6, 0.61, 0.75),
        # three steps of .1
        ("Sorin of House Markov // Sorin, Ravenous Neonate", 2, 5, 0.24, 0.3),
        # seven lands on turn 7: .32
        ("Nissa, Vastwood Seer // Nissa, Sage Animist", 3, 7, 0.3, 0.38),
        # a spell on .11 to .25 of turns 3 to 5, and a coin
        ("Ral, Monsoon Mage // Ral, Leyline Prodigy", 2, 5, 0.23, 0.29),
        # .33 of the Sieges' backs cast two turns after, .43
        ("Invasion of New Phyrexia // Teferi Akosa of Zhalfir", 4, 6, 0.39, 0.47),
    ],
)
def test_the_walker_comes_as_its_front_waits(name, cast, turn, low, high):
    card = testkit.test_card(name)
    how = back_face.walker(whole(card))
    assert how is not None
    assert low <= back_face.turned(how, LIMITED, cast, turn, float(cast)) <= high
    assert not any(
        o.word == opened.NO_TURNING for o in opened.open_lines(card).values()
    )


def test_a_clue_of_its_own_brings_the_third_card():
    alone = Comes(walker_turns.DRAWN, 3)
    fed = replace(alone, fed=True)
    assert alone.by(LIMITED, 1, 6) < 0.2
    assert fed.by(LIMITED, 1, 6) > 0.5


def test_a_back_that_is_no_walker_or_waits_for_nothing_read_is_left():
    assert (
        back_face.walker(
            whole(testkit.test_card("Arlinn Kord // Arlinn, Embraced by the Moon"))
        )
        is None
    )
    assert (
        back_face.walker(
            whole(testkit.test_card("Invasion of Vryn // Overloaded Mage-Ring"))
        )
        is None
    )


def _figures(name, family):
    card = testkit.test_card(name)
    fam = next(
        f
        for f in (*families.FAMILIES, *families.CARD_FAMILIES)
        if family in (f.name, f.label)
    )
    return {f.part: f for f in families.read_by_face(fam, card, LIMITED, None)}


def test_the_back_reads_on_its_own_turns_and_the_front_body_goes():
    ajani = "Ajani, Nacatl Pariah // Ajani, Nacatl Avenger"
    turned = faces.reads(testkit.test_card(ajani), LIMITED)
    assert [f.back for f in turned] == [False, True]
    # .30 of the copies turn over, .88 turns each its 0 ability makes a Cat (.95)
    back = _figures(ajani, "tokens")["turned over: yours"]
    assert 0.75 <= back.value <= 0.95
    assert back.status == families.QUICK
    # a 1/2 for two: 8.85 points were it never turned, about 2.5 fewer
    body = back_face.presence(testkit.test_card(ajani), LIMITED)
    assert 6.58 <= body.value <= 8.08  # the curve by size, 2026-12-24


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # its body's use of three mana on a four-drop (.27 a copy) at 2.4 points a counter
        (
            "Lilysplash Mentor",
            0.379,
            0.517,
        ),  # the step on the same creature, 2026-12-25
        # a one-mana spell, .78 cast, .95 delivered, at 2.3 to 2.5
        ("Daydream", 1.09, 1.38),  # the step on the same creature, 2026-12-25
        # flying on a creature without it, as it arrives (.75) and at another Bird (.05)
        ("Salvation Swan", 1.2, 1.5),
    ],
)
def test_a_creature_returned_with_a_counter_has_it(name, low, high):
    assert low <= _figures(name, "boost")["yours"].value <= high


def test_a_counter_on_what_an_opponent_may_own_is_not_yours():
    # "exile target nontoken creature ... return it": the exile takes either side's
    assert not _figures("Parting Gust", "boost")["yours"].value


def test_a_walker_behind_a_creature_stays_as_a_walker():
    # Ajani turns over in .30 of casts and is out .88 turns as a planeswalker, a Cat by
    # its 0 each (.95 delivered): .878 tokens. Read on a creature's stay it is .889
    ajani = "Ajani, Nacatl Pariah // Ajani, Nacatl Avenger"
    assert 0.870 <= _figures(ajani, "tokens")["turned over: yours"].value <= 0.883


def test_a_wait_for_lands_counts_the_land_drop_of_the_turn():
    # Nissa turns over as a land enters beside six: the lands that came since last
    # turn, and on those already there the drop made this turn. .22 Ashayas a copy;
    # without the drop .13
    nissa = "Nissa, Vastwood Seer // Nissa, Sage Animist"
    assert 0.19 <= _figures(nissa, "tokens")["turned over: yours"].value <= 0.25
