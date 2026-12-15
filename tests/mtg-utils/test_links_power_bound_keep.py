"""A sweep that spares "total power 4 or less" reads what real players lost
(ADR-0070's amendment of that name; the owner's decision of 2026-12-15): the
link carries the power bound read from phase's tree (``DeathLink.keeps_power``),
and the removal number reads the measured loss by creature count
(``data/power_bound_keep.json``) over the board's spread. Real cards only
(``mtg_utils.testkit``); numbers through the public entry on the real boards,
each inside a two-sided range around a value computed by hand
(``~/mtg/tuner-work/cause-graph/impact/power-bound-keep-build/hand-recomputation.txt``)."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import impact as impact_module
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


# ── The input: the measurement's own output, byte for byte ─────────────────────


def test_the_data_file_is_the_scripts_byte_for_byte():
    """``data/power_bound_keep.json`` is the output of
    ``impact/power-bound-keep/power_bound_inputs.py`` over that folder's
    ``baseline.json`` and ``real_kept.json``, copied unchanged: its digest is
    pinned."""
    raw = files("mtg_utils").joinpath("data/power_bound_keep.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "703c88a51920a981aaa5044d29c82c5263fef1352e7c545d132fe63460cb221f"
    )


def test_the_input_says_what_it_is():
    data = impact_module.power_kept_input()
    for field in ("per", "population", "source", "status", "boards", "bound"):
        assert data[field] or data[field] == 0, field
    assert data["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    for side in ("noncaster", "caster"):
        rows = data["sides"][side]["rows"]
        assert rows[-1]["creatures"].endswith("+")
        for row in rows:
            low, high = row["interval"]
            assert low <= row["value"] <= high
            assert row["thin"] == (row["casts"] < 30)
