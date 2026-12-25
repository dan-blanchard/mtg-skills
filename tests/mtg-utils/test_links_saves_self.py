"""Damage prevented to the card itself or to your other creatures, and an Aura's umbra
armor (batch B9b, the fix round's second part): real cards through ``protected``. The
two self figures are the review's hand figures; the others are the code's."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # all combat damage to itself: the combat cause alone
        ("Fog Bank", 1.4820, 1.3275),  # the curve by size, 2026-12-24
        ("Diamond Weapon", 2.1751, 1.1756),  # the curve by size, 2026-12-24
        # all noncombat damage to your other creatures
        ("Crystal Barricade", 1.0149, 0.949),  # from the code
        # the first destruction of the enchanted creature, once
        ("Lion Umbra", 1.982, 1.252),
    ],
)
def test_a_shield_or_an_armor_is_read(name, limited, brawl):
    for board, want in ((LIMITED, limited), (BRAWL, brawl)):
        got = pi.protected(test_card(name), board)
        assert got.yours == pytest.approx(want, rel=0.002)


@pytest.mark.parametrize(
    ("name", "stops", "others"),
    [
        ("Fog Bank", (pr.COMBAT,), False),
        ("Crystal Barricade", (pr.AIMED_DAMAGE, pr.SWEEP_DAMAGE), True),
    ],
)
def test_a_shield_stops_what_it_prevents(name, stops, others):
    (link,) = (
        x
        for x in pr.card_protection_links(test_card(name))
        if x.verb == "prevent_damage"
    )
    assert link.stops == stops
    assert link.others is others


def test_armor_an_aura_has_on_your_creature_alone_is_an_option_beside_its_lock():
    # "Otherwise, this Aura has umbra armor" (typed since the packet p3-worth)
    got = pi.protected(test_card("Dog Umbra"), LIMITED)
    assert got.yours > 0
    (link,) = pr.card_protection_links(test_card("Dog Umbra"))
    assert link.option is not None
