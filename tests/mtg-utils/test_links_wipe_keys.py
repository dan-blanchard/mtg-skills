"""The board-wipe lanes as views over the links (ADR-0070, "the board-wipe lanes
become labels", parts one and two): the ``mass_bounce``, ``population_shrink`` and
``mass_removal`` keys (and ``mass_removal``'s ``creature`` subject) are emitted by
their views in ``labels``, and a card whose clause the links do not read keeps its
key by a bridge-ledger row. Real cards only (``mtg_utils.testkit``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.bridge_ledger import bridge_fires, bridges_for
from mtg_utils._analysis.lanes.mana_and_wipes import (
    _mass_bounce,
    _mass_removal,
    _population_shrink,
)
from mtg_utils._analysis.links.labels import key_view_links, kills_en_masse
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


# ── mass_removal ───────────────────────────────────────────────────────────────

_MASS_REMOVAL_LEDGER_PINS = (
    "Avatar's Wrath",
    "Sculpted Sunburst",
    "Selective Obliteration",
)


@pytest.mark.parametrize(
    "name",
    [
        "Wrath of God",  # "Destroy all creatures. They can't be regenerated."
        # in by the label, each player sacrifices all of a kind (G152): "Each
        # player sacrifices all permanents they control that are one or more
        # colors"; "… then sacrifices all creatures they control, …"
        "All Is Dust",
        "Living Death",
        "Living End",
        # in by the label, one creature type (the owner's ruling (4)): "Destroy
        # all Goblins."
        "Tivadar's Crusade",
        # in by the label: "Each creature with mana value X or less loses all
        # abilities until end of turn. Destroy those creatures."; "For each
        # creature, its controller sacrifices it unless they pay X life."
        "Day of Black Sun",
        "Killing Wave",
    ],
)
def test_a_sweep_whose_creatures_die_is_mass_removal_and_its_creature_subject(name):
    assert _served(name, "mass_removal") == {("you", ""), ("you", "creature")}


@pytest.mark.parametrize(
    "name",
    [
        # a mass tuck: "For each attacking creature, its owner puts it on their
        # choice of the top or bottom of their library."
        "Aetherspouts",
        # no creature: "Each player sacrifices all artifacts, enchantments, and
        # nonbasic lands they control."
        "Wave of Vitriol",
        # exiled, so no creature dies (CR 700.4): "… deals 3 damage to each
        # creature. If a creature dealt damage this way would die this turn,
        # exile it instead."
        "Anger of the Gods",
        # kept by the ledger: mass exiles the links cannot read
        *_MASS_REMOVAL_LEDGER_PINS,
    ],
)
def test_a_sweep_that_kills_no_creature_is_mass_removal_alone(name):
    assert _served(name, "mass_removal") == {("you", "")}


@pytest.mark.parametrize("name", ["Barter in Blood", "Butcher of Malakir"])
def test_an_each_player_edict_is_no_mass_removal_and_stays_an_edict(name):
    # "Each player sacrifices two creatures of their choice."; "… each opponent
    # sacrifices a creature of their choice.": the coordinator's G152
    assert not _served(name, "mass_removal")
    assert _served(name, "edict_makers")


@pytest.mark.parametrize(
    "name",
    [
        # a same-name rider (the owner's ruling (2)): "Destroy target nonland
        # permanent and all other permanents with the same name as that permanent."
        "Maelstrom Pulse",
        # the card's own combat (ruling (3)): "When this creature dies, destroy all
        # creatures blocking or blocked by it."; "At end of combat, exile all
        # creatures blocked by this creature."
        "Abu Ja'far",
        "Wall of Nets",
        # one other creature's combat (G149, G156): "destroy all creatures that
        # were blocked by that creature this turn"
        "Glyph of Doom",
        # the permanents come back: "Return them to the battlefield tapped under
        # their owner's control at the beginning of the next end step"; "each
        # player chooses one of the exiled cards and puts it onto the battlefield"
        "Golden Argosy",
        "Thieves' Auction",
        # your own side only: "Shuffle all permanents you own into your library"
        "Glimpse of Tomorrow",
        # the tokens it made itself (the owner's ruling (4)): "destroy all tokens
        # created with this enchantment"
        "Saproling Burst",
    ],
)
def test_no_board_wipe_by_a_ruling_or_the_label_is_mass_removal(name):
    assert not _served(name, "mass_removal")


@pytest.mark.parametrize("name", _MASS_REMOVAL_LEDGER_PINS)
def test_the_ledger_keeps_mass_removal_where_the_links_cannot_read_it(name):
    trees = trees_for(test_card(name), bulk=test_card(name))
    assert not any(_mass_removal(tree) for tree in trees)
    assert any(
        bridge_fires(row.bridge_id, tree)
        for row in bridges_for("mass_removal")
        for tree in trees
    ), name


def test_the_mass_removal_rows_pin_their_cards():
    # the two older rows (Path of Mettle's damage half, Catastrophe's creature
    # branch) and this slice's two mass-exile rows
    assert {pin for row in bridges_for("mass_removal") for pin in row.pins} == {
        "Path of Mettle // Metzali, Tower of Triumph",
        "Catastrophe",
        *_MASS_REMOVAL_LEDGER_PINS,
    }


def test_the_mass_removal_lane_is_its_view_on_every_snapshot_card():
    """The lane fires on a face exactly where the face has a link in the view,
    and its ``creature`` subject exactly where one of those links kills."""
    for card in snapshot_records():
        for tree in trees_for(card, bulk=card):
            links = key_view_links(tree, "mass_removal")
            subjects = {s.subject for s in _mass_removal(tree)}
            assert ("" in subjects) == bool(links), card["name"]
            assert ("creature" in subjects) == any(
                kills_en_masse(link) for link in links
            ), card["name"]
