"""A "that player" sweep after a target an opponent controls takes nothing of
yours (ADR-0070's amendment of that name), on real cards (ADR-0056).

"Target creature an opponent controls deals damage equal to its power to each
other creature that player controls" (Alpha Brawl): phase names the swept
creatures' controller ``ParentTargetController``, the controller of the object
the ability targets, and a permanent has one controller (CR 110.2). Where the
target must be a permanent an opponent controls, "that player" is an opponent
and the sweep is ``theirs``; where the target is any creature ("Exile target
creature and all other creatures its controller controls …" — Declaration in
Stone), it can be yours, and the sweep stays ``either``."""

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
from mtg_utils.testkit import test_card


def _sweeps(name: str, share=None):
    sweeps = [
        link
        for link in card_leave_links(test_card(name), share)
        if link.reach == "all" and link.one_player
    ]
    assert sweeps
    return sweeps


@pytest.mark.parametrize(
    "name",
    [
        "Alpha Brawl",
        "Deputy of Detention",
        "Legion's End",
        "Legions to Ashes",
        "Flames of the Raze-Boar",
    ],
)
def test_a_sweep_of_an_opponents_targets_controller_is_theirs(name):
    for share in (None, "you", "another"):
        for link in _sweeps(name, share):
            assert link.whose == "theirs"


@pytest.mark.parametrize(
    "name",
    [
        "Alpha Brawl",
        "Deputy of Detention",
        "Legion's End",
        "Legions to Ashes",
        "Flames of the Raze-Boar",
    ],
)
def test_it_reads_nothing_on_your_own_side(name):
    """Every counted link of the card on your own side reads 0 on Commander,
    the sweep's included, and so does the card (Alpha Brawl read 1.076 of
    your creatures a game, Legion's End's rider 0.687, before)."""
    card = test_card(name)
    for link in counted_links(card, share=side_share("yours")):
        assert card_link_impact(card, link, COMMANDER, "yours") == 0
    assert impact(card, COMMANDER, "yours")[0] == 0


@pytest.mark.parametrize("name", ["Declaration in Stone", "Fear, Fire, Foes!"])
def test_a_sweep_after_any_creature_stays_either(name):
    card = test_card(name)
    for link in _sweeps(name):
        assert link.whose == "either"
    assert impact(card, COMMANDER, "yours")[0] > 0


def test_a_second_target_of_that_player_is_theirs_too():
    """ "Target creature an opponent controls deals damage equal to its power
    to another target creature that player controls" (Mutiny): the second
    target is that opponent's, so the card reads nothing of yours on
    Commander (0.637 before) and its opposing number stands."""
    card = test_card("Mutiny")
    assert impact(card, COMMANDER, "yours")[0] == 0
    assert (
        0.592 <= impact(card, COMMANDER, "theirs")[0] <= 0.618
    )  # repinned: hold's level (slice H)
