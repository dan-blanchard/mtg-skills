"""The board-wipe lanes as views over the links (ADR-0070, "the board-wipe lanes
become labels, part one"): the ``mass_bounce`` and ``population_shrink`` keys are
emitted by their views in ``labels.KEY_VIEWS``, and a card whose clause the links
do not read keeps its key by a bridge-ledger row. Real cards only
(``mtg_utils.testkit``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.bridge_ledger import bridge_fires, bridges_for
from mtg_utils._analysis.lanes.mana_and_wipes import _mass_bounce, _population_shrink
from mtg_utils._analysis.links.labels import key_view_links
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import snapshot_records, test_card, test_signals
from mtg_utils.theme_presets import get_preset


def _served(name: str, key: str) -> set[tuple[str, str]]:
    return {(s.scope, s.subject) for s in test_signals(name) if s.key == key}


# ── mass_bounce ────────────────────────────────────────────────────────────────

_MASS_BOUNCE_LEDGER_PINS = ("Raise the Palisade", "Consuming Tide")


@pytest.mark.parametrize(
    "name",
    [
        # "Return all creatures to their owners' hands"
        "Evacuation",
        # in by the label, a type the old lane did not name: "Return all artifacts
        # to their owners' hands"; "Return all artifacts and enchantments to their
        # owners' hands"
        "Rebuild",
        "Reduce to Dreams",
        # in by the label, one creature type: "For each Spirit, return it to its
        # owner's hand unless that player pays {3}"
        "Cut the Tethers",
        # kept by ledger rows: "Return all creatures that aren't of the chosen type
        # to their owners' hands"; "Return all nonland permanents not chosen this
        # way to their owners' hands"
        *_MASS_BOUNCE_LEDGER_PINS,
    ],
)
def test_a_return_of_every_permanent_named_is_mass_bounce(name):
    assert _served(name, "mass_bounce") == {("any", "")}


def test_a_same_name_rider_is_no_mass_bounce_and_stays_tempo():
    # "Return target nonland permanent and all other permanents with the same name
    # as that permanent to their owners' hands": the owner's ruling (2) of
    # 2026-12-13 takes a same-name rider out of the wipe keys
    assert not _served("Echoing Truth", "mass_bounce")
    assert _served("Echoing Truth", "bounce_tempo") == {("you", "")}


def test_a_parked_return_of_one_permanent_takes_no_mass_bounce_twin():
    # "When it connives this way, return up to one target nonland permanent to its
    # owner's hand": the bounce_tempo row keeps it, no sweep
    assert not _served("Psychic Pickpocket", "mass_bounce")
    assert _served("Psychic Pickpocket", "bounce_tempo") == {("you", "")}


@pytest.mark.parametrize("name", _MASS_BOUNCE_LEDGER_PINS)
def test_the_ledger_keeps_mass_bounce_where_the_links_cannot_read_it(name):
    trees = trees_for(test_card(name), bulk=test_card(name))
    assert not any(_mass_bounce(tree) for tree in trees)
    assert any(
        bridge_fires(row.bridge_id, tree)
        for row in bridges_for("mass_bounce")
        for tree in trees
    ), name


def test_the_mass_bounce_rows_pin_exactly_the_two_cards():
    assert {pin for row in bridges_for("mass_bounce") for pin in row.pins} == set(
        _MASS_BOUNCE_LEDGER_PINS
    )


def test_the_mass_bounce_lane_is_its_view_on_every_snapshot_card():
    """The lane fires on a face exactly where the face has a link in the view."""
    for card in snapshot_records():
        for tree in trees_for(card, bulk=card):
            assert bool(_mass_bounce(tree)) == bool(
                key_view_links(tree, "mass_bounce")
            ), card["name"]


# ── population_shrink ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", ["Bile Blight", "Echoing Decay"])
def test_a_same_name_shrink_stays_targeted_removal(name):
    # "Target creature and all other creatures with the same name as that creature
    # get -3/-3 (-2/-2) until end of turn": counted as targeted removal by the
    # ``removal`` preset's toughness arm, a crime and a debuff, whatever the wipe
    # keys say of its rider
    assert get_preset("removal").matches(test_card(name))
    assert _served(name, "crime_makers") == {("you", "")}
    assert _served(name, "debuff_makers") == {("any", "")}


@pytest.mark.parametrize(
    "name",
    [
        # one-shot: "All creatures get -4/-4 until end of turn"; "creatures your
        # opponents control get -2/-2 until end of turn"
        "Languish",
        "Massacre Wurm",
        # continuous (CR 613.4c): "Creatures your opponents control get -2/-2";
        # "All creatures get -1/-1"
        "Elesh Norn, Grand Cenobite",
        "Night of Souls' Betrayal",
        # in by the label, a granted trigger: "this creature has 'When this
        # creature enters, nonblack creatures get -2/-2 until end of turn.'"
        "Gloomdrifter",
    ],
)
def test_a_shrink_of_every_creature_named_is_population_shrink(name):
    assert _served(name, "population_shrink") == {("any", "")}


@pytest.mark.parametrize("name", ["Bile Blight", "Echoing Decay"])
def test_a_same_name_shrink_is_no_population_shrink(name):
    # the owner's ruling (2) of 2026-12-13 takes a same-name rider out of the wipe
    # keys
    assert not _served(name, "population_shrink")


def test_the_population_shrink_lane_is_its_view_on_every_snapshot_card():
    """The lane fires on a face exactly where the face has a link in the view."""
    for card in snapshot_records():
        for tree in trees_for(card, bulk=card):
            assert bool(_population_shrink(tree)) == bool(
                key_view_links(tree, "population_shrink")
            ), card["name"]
