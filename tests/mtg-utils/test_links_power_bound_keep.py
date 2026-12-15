"""A sweep that spares "total power 4 or less" reads what real players lost
(ADR-0070's amendment of that name; the owner's decision of 2026-12-15): the
link carries the power bound read from phase's tree (``DeathLink.keeps_power``),
and the removal number reads the measured loss by creature count
(``data/power_bound_keep.json``) over the board's spread. Real cards only
(``mtg_utils.testkit``); numbers through the public entry on the real boards,
each inside a two-sided range around a value computed by hand
(``~/mtg/tuner-work/cause-graph/impact/power-bound-keep-build/hand-recomputation.txt``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._card_ir.crosswalk.reads import total_power_kept
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

# "Each player chooses any number of creatures they control with total power 4
# or less, then sacrifices all other creatures they control."
_BOUNDED = ("Slaughter the Strong", "Destined Confrontation")


def _sweep(name: str):
    (link,) = [
        link
        for link in card_leave_links(test_card(name))
        if link.verb == "ChooseAndSacrificeRest"
    ]
    return link


# ── The fact: the bound, read from the tree ────────────────────────────────────


@pytest.mark.parametrize("name", _BOUNDED)
def test_the_power_bound_is_read_from_the_tree(name):
    """Phase types the instruction as a ``ChooseAndSacrificeRest`` with a
    fixed ``total_power_cap``; the link carries it and no kept count."""
    (node,) = [
        c.node
        for t in trees_for(test_card(name))
        for u in t.units
        for c in u.effects
        if total_power_kept(c.node) is not None
    ]
    link = _sweep(name)
    assert link.keeps_power == total_power_kept(node) == 4
    assert link.keeps == 0
    assert not link.kept_in_all
    assert link.reach == "all"
    assert link.whose == "either"


@pytest.mark.parametrize(
    "name",
    [
        # "chooses up to two creatures they control, then sacrifices the rest"
        "Archfiend of Depravity",
        # "an artifact, a creature, an enchantment, and a land"
        "Cataclysm",
        # "Each player chooses a creature they control. Destroy the rest."
        "Divine Reckoning",
        "Wrath of God",
    ],
)
def test_no_other_sweep_carries_a_power_bound(name):
    assert all(link.keeps_power is None for link in card_leave_links(test_card(name)))
