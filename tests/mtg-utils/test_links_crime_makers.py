"""The crimes page reads targeting, by the rule (ADR-0070's amendment "the crimes
page reads targeting, by the rule"): ``crime_makers|you|`` is emitted by the
``links.labels.commits_a_crime`` view (CR 700.13: a spell or ability that targets
an opponent or a permanent an opponent controls), and the ``crimes_matter`` serve
reads it in place of the removal keys. Real cards only (``mtg_utils.testkit``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis import signal_keys
from mtg_utils._analysis.bridge_ledger import bridge_fires, bridges_for
from mtg_utils._analysis.signal_specs import SPECS
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card, test_signals


def _crime(name: str) -> set[tuple[str, str]]:
    return {
        (s.scope, s.subject)
        for s in test_signals(name)
        if s.key == signal_keys.CRIME_MAKERS
    }


@pytest.mark.parametrize(
    "name",
    [
        # "Destroy target creature.": the permanent is a target
        "Murder",
        # "Exile target creature"
        "Swords to Plowshares",
        # "Target creature gains trample and gets +X/+0 ... At the beginning of the
        # next end step, destroy that creature if it attacked this turn": a delayed
        # kill of a creature the spell targeted (the coordinator's G119 (1))
        "Berserk",
        # "deals 5 damage to target player or planeswalker": damage that can only
        # remove a planeswalker, out of the removal key, aimed by a target
        "Lava Axe",
    ],
)
def test_a_targeted_removal_is_a_crime(name):
    assert _crime(name) == {("you", "")}


@pytest.mark.parametrize(
    "name",
    [
        # "Target opponent exiles a creature they control": the player is a target
        "Strategic Betrayal",
        # "Choose one — Target opponent exiles a creature they control ...; or
        # Target opponent reveals their hand ..."
        "Doomfall",
        # "Target player sacrifices a creature of their choice."
        "Diabolic Edict",
    ],
)
def test_a_target_opponent_giving_up_a_permanent_is_a_crime(name):
    assert _crime(name) == {("you", "")}


def test_the_removal_of_what_its_own_aura_spell_targets_is_a_crime():
    """Paroxysm destroys the creature it enchants: the Aura permanent targets
    nothing, but the Aura spell targeted that creature as it was cast (CR
    115.1b), an opponent's when it is aimed at one."""
    assert _crime("Paroxysm") == {("you", "")}


@pytest.mark.parametrize(
    "name",
    [
        # "Whenever this creature deals combat damage to a creature, destroy that
        # creature at end of combat": a kill aimed by no target
        "Ohran Viper",
        # "Destroy all creatures. They can't be regenerated."
        "Wrath of God",
        # untargeted kills the page held by the removal keys (the owner's
        # decision of 2026-12-14, "By the rule")
        "Foreboding Steamboat",
        "Grasping Giant",
        # "Each opponent sacrifices a creature of their choice.": no player is a
        # target
        "Liliana's Triumph",
        # "fights another target creature you control": the only target is yours
        "Golden Guardian",
    ],
)
def test_a_removal_aimed_by_no_target_an_opponent_can_hold_is_not(name):
    assert not _crime(name)


@pytest.mark.parametrize(
    ("name", "on_the_page"),
    [
        ("Murder", True),
        ("Berserk", True),
        ("Lava Axe", True),
        ("Strategic Betrayal", True),
        ("Paroxysm", True),
        ("Ohran Viper", False),
        ("Foreboding Steamboat", False),
        ("Grasping Giant", False),
        ("Wrath of God", False),
    ],
)
def test_the_crimes_page_reads_the_key(name, on_the_page):
    serve = SPECS[("crimes_matter", "you")].serve
    assert serve.matches(test_card(name)) is on_the_page


# ── kept by a bridge-ledger row ────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        # the removal key's rows' twins: "destroy target nonland permanent an
        # opponent controls" parked in a reflexive trigger
        "Argentum Masticore",
        # a fight row's twin: "Target creature you control fights target creature
        # an opponent controls." on an aftermath face phase does not emit
        "Prepare // Fight",
        # the crimes rows: "Destroy two target nonblack creatures unless ...",
        # parked; "If that creature is black or red, destroy it" after a target
        "Dead Ringers",
        "Inquisitor's Snare",
    ],
)
def test_a_targeted_removal_the_links_cannot_read_keeps_the_key_by_a_row(name):
    assert _crime(name) == {("you", "")}
    assert any(
        bridge_fires(row.bridge_id, tree)
        for row in bridges_for(signal_keys.CRIME_MAKERS)
        for tree in trees_for(test_card(name), bulk=test_card(name))
    )


@pytest.mark.parametrize(
    "name",
    [
        # typed since phase v0.148.0: "exile target permanent" as it attacks;
        # "target opponent may sacrifice ..."
        "Krond the Dawn-Clad",
        "Braids's Frightful Return",
        "Rakdos, Patron of Chaos",
    ],
)
def test_a_targeted_removal_the_links_read_needs_no_row(name):
    assert _crime(name) == {("you", "")}
    assert not any(
        bridge_fires(row.bridge_id, tree)
        for row in bridges_for(signal_keys.CRIME_MAKERS)
        for tree in trees_for(test_card(name), bulk=test_card(name))
    )


def test_a_row_whose_card_targets_nothing_has_no_twin():
    """Hixus, Prison Warden's "exile that creature until Hixus leaves the
    battlefield" takes a creature that dealt combat damage to you: no target."""
    assert not _crime("Hixus, Prison Warden")


def test_every_crimes_row_pins_a_card_it_fires_on():
    for row in bridges_for(signal_keys.CRIME_MAKERS):
        for pin in row.pins:
            assert any(
                row.fires(tree)
                for tree in trees_for(test_card(pin), bulk=test_card(pin))
            ), (
                row.bridge_id,
                pin,
            )
