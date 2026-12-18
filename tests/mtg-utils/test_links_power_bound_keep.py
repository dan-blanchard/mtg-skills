"""A sweep that spares "total power 4 or less" reads what real players lost
(ADR-0070's amendment of that name; the owner's decision of 2026-12-15): the
link carries the power bound read from phase's tree (``DeathLink.keeps_power``),
and the removal number reads the measured loss (``data/power_bound_keep.json``):
on limited the measured loss a cast, on Brawl and Commander the table at the
board a timed sweep is cast into (carried). Real cards only
(``mtg_utils.testkit``); numbers through the public entry on the real boards,
each inside a two-sided range around a value computed by hand
(``~/mtg/tuner-work/cause-graph/impact/power-bound-keep-build/hand-recomputation-r1.txt``)."""

from __future__ import annotations

import dataclasses
import hashlib
import json
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import impact as impact_module
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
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


def test_the_table_reads_as_measured_and_past_it_by_the_stated_rule():
    data = impact_module.power_kept_input()
    rows = {
        side: {r["creatures"]: r for r in data["sides"][side]["rows"]}
        for side in ("noncaster", "caster")
    }
    for side, table in (("theirs", "noncaster"), ("yours", "caster")):
        assert impact_module.power_kept_at(side, 0) == 0
        for count in range(1, 6):
            assert impact_module.power_kept_at(side, count) == pytest.approx(
                rows[table][str(count)]["value"]
            )
        top = rows[table]["6+"]
        kept = top["mean_creatures"] - top["value"]
        for count in (6, 7, 10):
            assert impact_module.power_kept_at(side, count) == pytest.approx(
                count - kept
            )
        # a mean count between two rows reads the line between them
        low, high = (impact_module.power_kept_at(side, n) for n in (2, 3))
        assert impact_module.power_kept_at(side, 2.25) == pytest.approx(
            0.75 * low + 0.25 * high
        )


def test_the_reading_is_carried_off_limited():
    """Measured on limited; carried to Brawl and Commander and to another
    bound; a count past the table's floor by the stated rule."""
    assert LIMITED.power_kept_status(4) == "measured"
    assert BRAWL.power_kept_status(4) == "carried"
    assert COMMANDER.power_kept_status(4) == "carried"
    assert LIMITED.power_kept_status(5) == "carried"
    assert LIMITED.power_kept_status(4, 6) == "stated"
    assert LIMITED.power_kept_status(4, 5) == "measured"


# ── The number, through the public entry ───────────────────────────────────────


def _pooled(side: str) -> float:
    """The data file's pooled loss a cast, read from the file itself."""
    raw = files("mtg_utils").joinpath("data/power_bound_keep.json").read_text()
    return float(json.loads(raw)["sides"][side]["pooled"]["value"])


@pytest.mark.parametrize("name", _BOUNDED)
def test_on_limited_a_use_is_the_measured_loss_a_cast(name):
    """The binding check (the coordinator's G164): on the board the card was
    measured on, one use takes the measured loss a cast, the non-casting
    player's for each opponent and the caster's for your own side, and a
    game reads it at the timed sweep's uses (Wrath of God's own cast
    turns)."""
    card = test_card(name)
    for side, table in (("theirs", "noncaster"), ("yours", "caster")):
        (link,) = impact_module.counted_links(
            card, share=impact_module.side_share(side)
        )
        assert impact_module.card_per_use(card, link, LIMITED, side) == pytest.approx(
            _pooled(table)
        )
        stays = impact_module.spell_class(link, LIMITED, impact_module.stays_as(card))
        assert stays == "sweep_spell"
        uses, _ = impact_module.uses_by_turn(
            link, impact_module.cast_value(card, link), LIMITED, side, stays
        )
        assert impact(card, LIMITED, side)[0] == pytest.approx(uses * _pooled(table))


@pytest.mark.parametrize(
    ("name", "board", "theirs", "yours"),
    [
        # carried: the timed sweep's cast turns (uses 0.77329 and 0.73114), 3
        # opponents, the table read between its rows at timed_sweep x each
        # turn's mean; your side uses x the table at 2.73 (0.70073)
        (
            "Slaughter the Strong",
            COMMANDER,
            2.5110,
            0.4310,
        ),  # repinned: hold's level (slice H)
        (
            "Destined Confrontation",
            COMMANDER,
            2.4378,
            0.3746,
        ),  # repinned: hold's level (slice H)
        # carried: uses 0.69846 and 0.64393; your side the table at 1.92
        (
            "Slaughter the Strong",
            BRAWL,
            0.5075,  # repinned: hold's level (slice H)
            0.1535,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Destined Confrontation",
            BRAWL,
            0.4534,  # repinned: hold's level (slice H)
            0.1268,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_off_limited_the_table_reads_the_board_a_timed_sweep_is_cast_into(
    name, board, theirs, yours
):
    """Before (a full sweep), on Commander 5.8173 / 2.1111 and 6.1879 / 1.9960;
    on Brawl 1.3754 / 1.3410 and 1.3831 / 1.2363."""
    card = test_card(name)
    assert impact(card, board, "theirs")[0] == pytest.approx(theirs, rel=0.01)
    assert impact(card, board, "yours")[0] == pytest.approx(yours, rel=0.01)


@pytest.mark.parametrize(
    ("name", "board", "theirs", "yours"),
    [
        ("Wrath of God", COMMANDER, 4.5241, 1.4593),  # repinned: hold's level (slice H)
        (
            "Divine Reckoning",
            COMMANDER,
            1.7090,
            0.9019,
        ),  # repinned: hold's level (slice H)
        ("Wrath of God", LIMITED, 1.9251, 1.4113),
        ("Divine Reckoning", LIMITED, 0.6648, 0.9411),
    ],
)
def test_the_other_sweeps_read_as_before(name, board, theirs, yours):
    card = test_card(name)
    assert impact(card, board, "theirs")[0] == pytest.approx(theirs, abs=0.002)
    assert impact(card, board, "yours")[0] == pytest.approx(yours, abs=0.002)


@pytest.mark.parametrize("name", _BOUNDED)
def test_the_number_counts_the_links_the_builder_built(name):
    """Every link the number counts, on each side's share, is one the card's
    builder built, and it carries the bound."""
    card = test_card(name)
    for side in ("theirs", "yours", "any"):
        share = impact_module.side_share(side)
        built = card_leave_links(card, share)
        counted = impact_module.counted_links(card, share=share)
        assert counted
        for link in counted:
            assert any(
                one == link or dataclasses.replace(one, branch=link.branch) == link
                for one in built
            )
            assert link.keeps_power == 4
