"""A same-name rider that takes one player's permanents counts one player
(ADR-0070's amendment of that name), on real cards (ADR-0056).

"Exile target creature and all other creatures its controller controls with
the same name as that creature" (Declaration in Stone) and "… all other
nonland permanents that player controls with the same name as that
permanent" (Deputy of Detention; Legion's End): phase names the swept
permanents' controller ``ParentTargetController``, the controller of the
object the ability targeted, and a permanent has one controller (CR 110.2),
so the rider takes one player's permanents (``DeathLink.one_player``). A
rider of every player's ("all other permanents with the same name" —
Maelstrom Pulse, Sever the Bloodline) or of every opponent's ("… your
opponents control …" — Banishment) does not."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import (
    COMMANDER,
    card_link_impact,
    counted_links,
    impact,
    side_share,
)
from mtg_utils._card_ir.crosswalk.reads import RIDER_SAME_NAME, SAME_NAME_PREDICATE
from mtg_utils.testkit import test_card


def _rider_links(name: str):
    riders = [
        link
        for link in card_leave_links(test_card(name))
        if SAME_NAME_PREDICATE in link.narrowed
    ]
    assert riders
    return riders


@pytest.mark.parametrize(
    "name", ["Declaration in Stone", "Deputy of Detention", "Legion's End"]
)
def test_a_rider_of_the_targets_controller_takes_one_players(name):
    for link in _rider_links(name):
        assert link.reach == "all"
        assert link.rider == RIDER_SAME_NAME
        assert link.one_player


@pytest.mark.parametrize(
    "name", ["Maelstrom Pulse", "Sever the Bloodline", "Banishment"]
)
def test_a_rider_of_every_players_or_every_opponents_does_not(name):
    for link in _rider_links(name):
        assert link.reach == "all"
        assert not link.one_player


def test_declaration_in_stones_rider_reads_one_opponent_on_commander():
    """The rider link's own number on Commander, inside a range around the
    hand value (hand-recomputation.txt): cast_by(2) 0.86717 x 1 opponent x
    1.64 creatures x 0.29 token share (carried) = 0.4124 (0.2062 while the
    second token, ``DistinctFrom``, still read a stated half); every
    opponent's would read three times that."""
    card = test_card("Declaration in Stone")
    (rider,) = [
        link
        for link in counted_links(card, share=side_share("theirs"))
        if SAME_NAME_PREDICATE in link.narrowed
    ]
    assert (
        0.310 <= card_link_impact(card, rider, COMMANDER, "theirs") <= 0.341
    )  # repinned: hold's level (slice H)


def test_declaration_in_stones_number_is_its_targeted_half():
    """The card's number on Commander stays its targeted exile (0.791)."""
    total, best = impact(test_card("Declaration in Stone"), COMMANDER, "theirs")
    assert best.reach == "one"
    assert 0.617 <= total <= 0.632  # repinned: hold's level (slice H)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_alpha_brawl_sweeps_one_opponents_creatures_on_commander():
    """ "Target creature an opponent controls deals damage ... to each other
    creature that player controls": one player's creatures, so the sweep takes
    .54 creatures a game on Commander (every opponent's read 1.94) and its link
    carries ``one_player``; "then each of those creatures deals damage equal to
    its power to that creature": the target too, .55 at the spell's casts (phase
    names it since v0.155.0)."""
    card = test_card("Alpha Brawl")
    assert any(
        link.reach == "all" and link.one_player for link in card_leave_links(card)
    )
    total, _best = impact(card, COMMANDER, "theirs")
    assert 1.0 <= total <= 1.2
