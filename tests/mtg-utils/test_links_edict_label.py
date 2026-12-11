"""The edict lane as a label over the links (ADR-0070, "the edict lane is a
label"): the fact ``DeathLink.giver`` (``reads.edict_giver``), the views
``labels.gives_up`` / ``labels.edicts`` and the ``edict_makers`` key they emit,
on real cards (``mtg_utils.testkit``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.bridge_ledger import bridge_fires, bridges_for
from mtg_utils._analysis.lanes.graveyard_lifeloss import _edict_makers
from mtg_utils._analysis.lanes.removal_tutors import removal_edict_answers
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.labels import (
    card_edict_links,
    card_given_up_links,
    edict_idents,
    edicts,
    gives_up,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import snapshot_records, test_card, test_signals


def _givers(name: str) -> set[str]:
    return {link.giver for link in card_leave_links(test_card(name)) if link.giver}


@pytest.mark.parametrize(
    ("name", "giver"),
    [
        # "Target player sacrifices a creature."
        ("Diabolic Edict", "target"),
        # "Whenever a creature you control dies, each opponent sacrifices a creature."
        ("Grave Pact", "opponents"),
        # "You and that player each sacrifice a creature."
        ("Infernal Offering", "each"),
        # "Destroy target land. Its controller sacrifices a land" — the
        # controller of the land the spell targeted
        ("Feast of Worms", "chosen"),
        # "Choose two target creatures controlled by the same player. That
        # player sacrifices one of them of their choice."
        ("Incriminate", "chosen"),
        # "For each creature, its controller sacrifices it unless they pay X life."
        ("Killing Wave", "each"),
        # "Each opponent separates the creatures they control into two piles.
        # For each opponent, you choose one of their piles. Each opponent
        # sacrifices the creatures in their chosen pile."
        ("Make an Example", "opponents"),
        # "Enchanted creature has 'At the beginning of your upkeep, sacrifice
        # a creature.'": the enchanted creature's controller, a permanent the
        # Aura's controller targeted (CR 303.4a)
        ("Inevitable End", "chosen"),
        # "Target opponent exiles a creature they control" — a forced move
        ("Strategic Betrayal", "target"),
        # "Each player returns a creature they control to its owner's hand."
        ("Curfew", "each"),
    ],
)
def test_who_gives_the_permanent_up(name, giver):
    assert _givers(name) == {giver}


@pytest.mark.parametrize(
    "name",
    [
        "Viscera Seer",  # "Sacrifice a creature: Scry 1." — a cost of yours
        "Cataclysm",  # a keep-N: the player picks what stays
    ],
)
def test_no_giver(name):
    assert not _givers(name)


def test_a_forced_move_gives_up_and_is_no_edict():
    """The owner's decision of 2026-12-11: the key is a forced sacrifice
    only; a forced exile stays in ``gives_up``."""
    card = test_card("Strategic Betrayal")
    assert card_given_up_links(card)
    assert not card_edict_links(card)
    assert all(
        gives_up(link) and not edicts(link) for link in card_given_up_links(card)
    )


@pytest.mark.parametrize(
    ("name", "idents"),
    [
        ("Diabolic Edict", {("opponents", ""), ("opponents", "target")}),
        ("Grave Pact", {("opponents", "")}),
        ("Infernal Offering", {("each", "")}),
        # "Whenever an opponent searches their library, that player sacrifices
        # a creature of their choice" — that opponent
        ("Ob Nixilis, Unshackled", {("opponents", "")}),
        ("Spelltithe Enforcer", {("opponents", "")}),
        # the owner's decision of 2026-12-11: a punisher and an offer are in
        ("Braids, Arisen Nightmare", {("opponents", "")}),
        ("Brain Gorgers", {("each", "")}),
        ("Prowling Pangolin", {("each", "")}),
        ("Make an Example", {("opponents", "")}),
        ("Killing Wave", {("each", "")}),
    ],
)
def test_the_key_the_label_emits(name, idents):
    assert edict_idents(card_edict_links(test_card(name))) == idents
    served = {
        (s.scope, s.subject) for s in test_signals(name) if s.key == "edict_makers"
    }
    assert served == idents


def test_the_lane_and_the_label_agree_on_every_snapshot_card():
    """The lane emits per face exactly what the label gives over the card's
    faces: the per-tree and per-card forms read one fact."""
    for card in snapshot_records():
        lane = {
            (s.scope, s.subject)
            for tree in trees_for(card, bulk=card)
            for s in _edict_makers(tree)
        }
        assert lane == edict_idents(card_edict_links(card)), card["name"]


def test_the_edict_walk_and_the_key_agree_on_every_snapshot_card():
    """The edict walk behind the ``*-edict`` presets, the removal job read and
    ``twohg_scan`` (``removal_tutors._tree_edict_answers``) reads the giver the
    key reads (ADR-0070, "the edict walk reads the links"): on every snapshot
    card it gives an answer exactly where the key is served, by the label or by
    a ledger row. The walk promotes the sacrifice a ledger row names where phase
    typed one (Variable Solutions, Choice of Damnations, Malik, Grim
    Manipulator); it reads none where phase parked the clause, Desolation's
    ledger-kept key alone."""
    ledger = [bridge.bridge_id for bridge in bridges_for("edict_makers")]
    differ = set()
    for card in snapshot_records():
        kept = any(
            bridge_fires(bridge, tree)
            for bridge in ledger
            for tree in trees_for(card, bulk=card)
        )
        key = kept or bool(card_edict_links(card))
        if bool(removal_edict_answers(card, "edict")) != key:
            differ.add(card["name"])
    assert differ == {"Desolation"}
