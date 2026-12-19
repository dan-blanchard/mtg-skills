"""The blink lanes as views over the links (ADR-0070, "the blink lanes become
labels: the maker key and the self-blink key"): ``self_blink|you|`` is emitted
by ``labels.blinks_itself`` and ``blink_flicker|you|enabler`` by
``labels.blinks_others`` (``labels.BLINK_KEY_VIEWS``), a back face read as the
card reads it, and a card whose blink the links do not read keeps the maker key
by a bridge-ledger row. Real cards only (``mtg_utils.testkit``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.bridge_ledger import bridge_fires, bridges_for
from mtg_utils._analysis.lanes.board_and_ramp import _blink_flicker
from mtg_utils._analysis.lanes.stax_and_tempo import _self_blink_lane
from mtg_utils._analysis.links.deaths import is_back_face
from mtg_utils._analysis.links.labels import (
    BLINK_KEY_VIEWS,
    blink_key_view_links,
    card_blink_key_view_links,
)
from mtg_utils._analysis.signal_base import Signal
from mtg_utils._analysis.signal_specs import spec_for
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import snapshot_records, test_card, test_signals


def _served(name: str, key: str) -> set[tuple[str, str]]:
    return {(s.scope, s.subject) for s in test_signals(name) if s.key == key}


# ── the per-tree views give the card's answer ─────────────────────────────────


def test_a_back_face_is_read_off_its_phase_record():
    """The Argent Etchings is the face Elesh Norn turns into (CR 712.2); Elesh
    Norn is no back face, nor is a card of one face."""
    faces = {
        tree.name: is_back_face(tree)
        for tree in trees_for(dict(test_card("Elesh Norn // The Argent Etchings")))
    }
    assert faces == {"Elesh Norn": False, "The Argent Etchings": True}
    assert not any(is_back_face(t) for t in trees_for(dict(test_card("Aetherling"))))


def test_a_back_face_saga_put_back_front_face_up_is_in_no_blink_key():
    """The Argent Etchings' chapter III: "Exile this Saga, then return it to the
    battlefield (front face up)." It returns as another face (CR 712.11; the
    coordinator's G122 (1)), so neither the back face's tree nor the card holds a
    blink key view."""
    card = test_card("Elesh Norn // The Argent Etchings")
    for key in BLINK_KEY_VIEWS:
        assert not card_blink_key_view_links(card, key)
        for tree in trees_for(dict(card)):
            assert not blink_key_view_links(tree, key), (key, tree.name)
    assert not _served("Elesh Norn // The Argent Etchings", "self_blink")
    assert not _served("Elesh Norn // The Argent Etchings", "blink_flicker")


def test_the_tree_form_is_the_card_form_on_every_snapshot_card():
    """The per-tree views (what the lanes emit on) hold a link exactly where the
    per-card views do, back faces included."""
    for card in snapshot_records():
        trees = trees_for(dict(card))
        for key in BLINK_KEY_VIEWS:
            per_tree = any(blink_key_view_links(tree, key) for tree in trees)
            assert per_tree == bool(card_blink_key_view_links(card, key)), (
                key,
                card["name"],
            )


# ── self_blink ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        # "Exile this creature. Return it to the battlefield under its owner's
        # control at the beginning of the next end step."
        "Aetherling",
        "Norin the Wary",
        # in by the label: a granted upkeep trigger, "exile this creature, then
        # return it to the battlefield under its owner's control" (CR 400.7)
        "Estrid's Invocation",
    ],
)
def test_a_card_that_blinks_itself_is_self_blink(name):
    assert _served(name, "self_blink") == {("you", "")}


@pytest.mark.parametrize(
    "name",
    [
        # "exile Kytheon, then return him to the battlefield transformed under
        # his owner's control": another face (G122 (1))
        "Kytheon, Hero of Akros // Gideon, Battle-Forged",
        "Elesh Norn // The Argent Etchings",
        # "Exile Sol'Kanar, then return it to the battlefield under an opponent's
        # control": not back to its controller (G124)
        "Sol'Kanar the Tainted",
        # an exile of another permanent: a maker, no self-blink
        "Flickerwisp",
    ],
)
def test_a_return_as_another_face_or_to_another_player_is_not_self_blink(name):
    assert not _served(name, "self_blink")


def test_the_self_blink_lane_and_its_view_agree_on_every_snapshot_card():
    for card in snapshot_records():
        lane = any(_self_blink_lane(tree) for tree in trees_for(card, bulk=card))
        assert lane == bool(card_blink_key_view_links(card, "self_blink")), card["name"]


# ── blink_flicker|you|enabler ─────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        # "Exile target creature you control, then return that card to the
        # battlefield under your control."
        "Cloudshift",
        "Ephemerate",
        # "exile another target permanent. Return that card to the battlefield
        # under its owner's control at the beginning of the next end step."
        "Flickerwisp",
        # "Exile each creature you control. Return those cards ..." (a mass blink)
        "Ghostway",
        # in by the label: "you may exile any number of non-Angel creatures you
        # control until this creature leaves the battlefield" (CR 610.3; the
        # owner's blink boundary (2))
        "Glorious Protector",
        # kept by ledger rows: links the leave walk does not read yet
        "Kaya, Ghost Assassin",
        "Frenetic Sliver",
        "Cosmic Intervention",
        "Gossip's Talent",
    ],
)
def test_a_blink_of_another_permanent_of_yours_is_the_maker_key(name):
    assert _served(name, "blink_flicker") >= {("you", "enabler")}


@pytest.mark.parametrize(
    "name",
    [
        # blinks only itself: no maker (the owner's boundary (1))
        "Aetherling",
        "Norin the Wary",
        # an O-Ring exile that can take either side's permanent: removal
        "Oblivion Ring",
        # another face (G122 (1)), the back-face Saga too
        "Kytheon, Hero of Akros // Gideon, Battle-Forged",
        "Elesh Norn // The Argent Etchings",
        # an opponent's permanent only (G122 (2)); returned under your control,
        # can be an opponent's (G122 (3)); under an opponent's control (G124)
        "Mystifying Maze",
        "Housemeld",
        "Sol'Kanar the Tainted",
    ],
)
def test_a_self_blink_removal_another_face_or_a_theft_is_no_maker(name):
    assert ("you", "enabler") not in _served(name, "blink_flicker")


def test_maker_key_rows_fire_on_their_pins():
    rows = bridges_for("blink_flicker")
    assert {pin for row in rows for pin in row.pins} == {
        "Kaya, Ghost Assassin",
        "Frenetic Sliver",
        "Cosmic Intervention",
        "Gossip's Talent",
    }
    for row in rows:
        assert row.subject == "enabler"
        for pin in row.pins:
            card = test_card(pin)
            assert not card_blink_key_view_links(card, "blink_flicker"), pin
            assert any(
                bridge_fires(row.bridge_id, tree) for tree in trees_for(card, bulk=card)
            ), pin


def test_the_maker_lane_and_its_view_agree_on_every_snapshot_card():
    for card in snapshot_records():
        lane = any(_blink_flicker(tree) for tree in trees_for(card, bulk=card))
        assert lane == bool(card_blink_key_view_links(card, "blink_flicker")), card[
            "name"
        ]


# ── the readers: a self-only blinker keeps its place on the entering and leaves
#    pages (the owner's boundary (1)) ─────────────────────────────────────────


@pytest.mark.parametrize("key", ["creature_etb", "permanent_etb", "ltb_matters"])
@pytest.mark.parametrize("name", ["Aetherling", "Norin the Wary"])
def test_a_self_only_blinker_stays_on_the_entering_and_leaves_pages(key, name):
    spec = spec_for(Signal(key, "you", "", "", "cmd"))
    card = test_card(name)
    test_signals(name)
    assert spec.serve.matches(card) or any(x.serve.matches(card) for x in spec.extras)


def test_a_self_only_blinker_leaves_the_blink_page():
    spec = spec_for(Signal("blink_flicker", "you", "", "", "cmd"))
    test_signals("Aetherling")
    assert not spec.serve.matches(test_card("Aetherling"))
    test_signals("Flickerwisp")
    assert spec.serve.matches(test_card("Flickerwisp"))


def test_the_permanents_entering_page_serves_a_self_blinker_by_its_own_serve():
    """``PERMANENT_ENTRY_SUBJECTS`` holds ``self_blink``: the page's own serve,
    not only its flicker extra, takes a card that blinks itself."""
    spec = spec_for(Signal("permanent_etb", "you", "", "", "cmd"))
    test_signals("Aetherling")
    assert spec.serve.matches(test_card("Aetherling"))


# ── self_blink kept by ledger rows (the coordinator's G130 (1)) ───────────────

_SELF_BLINK_PINS = (
    # "you may exile Cosima. If you do, it gains "... return Cosima to the
    # battlefield ..."": the return is in a trigger the exile grants
    "Cosima, God of the Voyage // The Omenkeel",
    # "When you cast this spell, it gains "... you may exile this creature, then
    # return it to the battlefield under its owner's control.""
    "Lae'zel, Githyanki Warrior",
    # "Whenever this creature attacks, exile it. Return it to the battlefield ..."
    "Meandering Towershell",
)


def test_self_blink_rows_fire_on_their_pins():
    rows = bridges_for("self_blink")
    assert {pin for row in rows for pin in row.pins} == set(_SELF_BLINK_PINS)
    for row in rows:
        for pin in row.pins:
            card = test_card(pin)
            assert not card_blink_key_view_links(card, "self_blink"), pin
            assert any(
                bridge_fires(row.bridge_id, tree) for tree in trees_for(card, bulk=card)
            ), pin


@pytest.mark.parametrize("name", _SELF_BLINK_PINS)
def test_a_ledger_kept_self_blinker_is_self_blink_and_no_maker(name):
    assert _served(name, "self_blink") == {("you", "")}
    assert ("you", "enabler") not in _served(name, "blink_flicker")


@pytest.mark.parametrize("key", ["creature_etb", "permanent_etb", "ltb_matters"])
@pytest.mark.parametrize("name", _SELF_BLINK_PINS)
def test_a_ledger_kept_self_blinker_is_back_on_the_entering_and_leaves_extras(
    key, name
):
    spec = spec_for(Signal(key, "you", "", "", "cmd"))
    card = test_card(name)
    test_signals(name)
    assert any(x.serve.matches(card) for x in spec.extras)


def test_the_self_blink_key_is_its_view_or_a_ledger_row_on_every_snapshot_card():
    for card in snapshot_records():
        served = any(
            s.key == "self_blink"
            for tree in trees_for(card, bulk=card)
            for s in (*_self_blink_lane(tree), *_self_blink_rows(tree))
        )
        view = bool(card_blink_key_view_links(card, "self_blink"))
        assert served == (view or card["name"] in _SELF_BLINK_PINS), card["name"]


def _self_blink_rows(tree):
    return [
        row.signal(tree)
        for row in bridges_for("self_blink")
        if bridge_fires(row.bridge_id, tree)
    ]
