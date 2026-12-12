"""The removal lanes as views over the links, part one (ADR-0070, "the removal
lanes become labels, part one"): the ``exile_until_leaves``, ``exile_removal``
and ``fight_makers`` keys are emitted by their views in ``labels.KEY_VIEWS``, and
a card whose clause the links do not read keeps its key by a bridge-ledger row.
Real cards only (``mtg_utils.testkit``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.bridge_ledger import bridge_fires, bridges_for
from mtg_utils._analysis.lanes.stax_and_tempo import _exile_until_leaves
from mtg_utils._analysis.links.labels import card_key_view_links
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import snapshot_records, test_card, test_signals


def _served(name: str, key: str) -> set[tuple[str, str]]:
    return {(s.scope, s.subject) for s in test_signals(name) if s.key == key}


# ── exile_until_leaves ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        # "exile another target nonland permanent until this enchantment leaves
        # the battlefield"
        "Banishing Light",
        # in by the label: "exile each nonland permanent with mana value 2 or less
        # until this enchantment leaves the battlefield" (CR 610.3), every one its
        # filter names
        "Temporary Lockdown",
        "Consulate Crackdown",
        # kept by a ledger row: "Whenever a creature deals combat damage to you, if
        # Hixus entered this turn, exile that creature until Hixus leaves the
        # battlefield" (an event whose object the links do not read)
        "Hixus, Prison Warden",
        # kept by a ledger row: "exile a nonland card from their hand or the chosen
        # creature until Cloak and Dagger leave the battlefield"
        "Cloak and Dagger, Entwined",
    ],
)
def test_an_o_ring_exile_is_exile_until_leaves(name):
    assert _served(name, "exile_until_leaves") == {("you", "")}


@pytest.mark.parametrize(
    "name",
    [
        # "exile any number of non-Angel creatures you control until this creature
        # leaves the battlefield": your own creatures, a delayed blink (the owner's
        # decision of 2026-12-13), no removal
        "Glorious Protector",
        # "Exile that card until this creature leaves the battlefield": a card in
        # an opponent's hand, no permanent (CR 400.1)
        "Brain Maggot",
        # "Whenever you sacrifice another creature, exile it": the card in a
        # graveyard, no permanent
        "Prowling Geistcatcher",
    ],
)
def test_an_exile_of_no_permanent_of_another_player_is_not(name):
    assert not _served(name, "exile_until_leaves")


def test_exile_until_leaves_rows_fire_on_their_pins():
    rows = bridges_for("exile_until_leaves")
    assert {pin for row in rows for pin in row.pins} == {
        "Hixus, Prison Warden",
        "Cloak and Dagger, Entwined",
    }


def _ledger_kept(card: dict, key: str) -> bool:
    return any(
        bridge_fires(row.bridge_id, tree)
        for row in bridges_for(key)
        for tree in trees_for(card, bulk=card)
    )


def test_the_until_leaves_lane_and_its_view_agree_on_every_snapshot_card():
    """The lane emits per face exactly where the card's links hold a link in the
    key's view: the per-tree and per-card forms read one fact."""
    for card in snapshot_records():
        lane = any(_exile_until_leaves(tree) for tree in trees_for(card, bulk=card))
        assert lane == bool(card_key_view_links(card, "exile_until_leaves")), card[
            "name"
        ]


def test_the_until_leaves_key_is_its_view_or_a_ledger_row():
    for name in ("Banishing Light", "Hixus, Prison Warden", "Glorious Protector"):
        card = test_card(name)
        served = bool(_served(name, "exile_until_leaves"))
        view = bool(card_key_view_links(card, "exile_until_leaves"))
        assert served == (view or _ledger_kept(card, "exile_until_leaves")), name
