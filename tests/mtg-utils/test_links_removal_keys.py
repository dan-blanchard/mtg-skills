"""The removal lanes as views over the links, part one (ADR-0070, "the removal
lanes become labels, part one"): the ``exile_until_leaves``, ``exile_removal``
and ``fight_makers`` keys are emitted by their views in ``labels.KEY_VIEWS``, and
a card whose clause the links do not read keeps its key by a bridge-ledger row.
Real cards only (``mtg_utils.testkit``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.bridge_ledger import bridge_fires, bridges_for
from mtg_utils._analysis.lanes.graveyard_lifeloss import _fight_makers
from mtg_utils._analysis.lanes.mana_and_wipes import _exile_removal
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


# ── exile_removal ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        "Swords to Plowshares",
        # in by the label: "If that permanent is black, exile it instead" (a
        # conditional exile)
        "Divine Smite",
        # in by the label: a granted "you may exile target creature an opponent
        # controls until this creature leaves the battlefield"
        "Constricting Sliver",
        # in by the label: "each player chooses two nontoken, non-Vehicle creatures
        # they control. Exile them" (a forced exile, out of the edict key)
        "Foreboding Steamboat",
        # kept by a ledger row: a parked "if it's enchanted, exile target permanent"
        "Krond the Dawn-Clad",
        # kept by a ledger row: a parked "For each other player, exile up to one
        # target creature that player controls"
        "Kaya, Spirits' Justice",
        # kept by a ledger row: "Metalcraft — If you control three or more
        # artifacts, exile that creature" (an ability of its own)
        "Dispatch",
        # kept by a ledger row: "6 — Exile it" (a die row of its own)
        "Six-Sided Die",
    ],
)
def test_a_single_target_exile_is_exile_removal(name):
    assert _served(name, "exile_removal") == {("you", "")}


@pytest.mark.parametrize(
    "name",
    [
        # "Exile target creature you control, then return that card to the
        # battlefield": a blink, no removal
        "Cloudshift",
        # "exile target player's graveyard": no permanent
        "Bojuka Bog",
        # "[-6]: Exile target nonland permanent." with loyalty 4: an ultimate, out
        # of the removal keys (the coordinator's G118)
        "Gideon Blackblade",
    ],
)
def test_a_blink_a_graveyard_exile_and_an_ultimate_are_not_exile_removal(name):
    assert not _served(name, "exile_removal")


def test_exile_removal_rows_fire_on_their_pins():
    assert {pin for row in bridges_for("exile_removal") for pin in row.pins} == {
        "Krond the Dawn-Clad",
        "O-Kagachi, Vengeful Kami",
        "Stalking Leonin",
        "Time to Reflect",
        "Kaya, Spirits' Justice",
        "Dispatch",
        "Six-Sided Die",
    }


def test_the_exile_removal_lane_and_its_view_agree_on_every_snapshot_card():
    for card in snapshot_records():
        lane = any(_exile_removal(tree) for tree in trees_for(card, bulk=card))
        assert lane == bool(card_key_view_links(card, "exile_removal")), card["name"]


# ── fight_makers ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        "Prey Upon",
        # the copy token's "it fights up to one target creature you don't
        # control" and two choices fighting each other, links since the link gaps
        "Aggressive Biomancy",
        "Blizzard Brawl",
        "Joust",
        # kept by a ledger row: a parked "When this ability resolves for the third
        # time this turn, Gimli fights up to one target creature you don't control"
        "Gimli, Mournful Avenger",
        # kept by a ledger row: the "instead" copy's added fight
        "Mythos of Illuna",
        # kept by a ledger row: the Aftermath half phase has no record of
        "Prepare // Fight",
    ],
)
def test_a_fight_with_another_players_creature_is_fight_makers(name):
    assert _served(name, "fight_makers") == {("you", "")}


@pytest.mark.parametrize(
    "name",
    [
        # "{2}: This creature fights another target creature you control": both
        # fighters yours, no removal
        "Golden Guardian // Gold-Forge Garrison",
        # "it fights Hans Eriksson": a creature card of yours fights Hans
        "Hans Eriksson",
        # "[-8]: You get an emblem with 'Whenever a creature you control enters, you
        # may have it fight target creature.'": an ultimate (G118)
        "Kiora, Master of the Depths",
    ],
)
def test_a_fight_between_your_creatures_and_an_ultimates_are_not(name):
    assert not _served(name, "fight_makers")


def test_a_fight_between_two_blockers_keeps_its_subject():
    # "Target blocking creature fights another target blocking creature."
    assert _served("Dissension in the Ranks", "fight_makers") == {("you", "blockers")}


def test_fight_makers_rows_fire_on_their_pins():
    assert {pin for row in bridges_for("fight_makers") for pin in row.pins} == {
        "Gimli, Mournful Avenger",
        "Mythos of Illuna",
        "Prepare // Fight",
    }


def test_the_fight_lane_and_its_view_agree_on_every_snapshot_card():
    for card in snapshot_records():
        lane = any(_fight_makers(tree) for tree in trees_for(card, bulk=card))
        assert lane == bool(card_key_view_links(card, "fight_makers")), card["name"]
