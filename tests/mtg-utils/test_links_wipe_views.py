"""The board-wipe labels (ADR-0070, "the board-wipe labels: a view per key"):
one view per board-wipe key (``labels.sweeps_away`` and its ``creature``
subject ``labels.kills_en_masse``, ``labels.bounces_en_masse``,
``labels.shrinks_en_masse``), registered in ``labels.KEY_VIEWS``, on real cards
(``mtg_utils.testkit``). Nothing reads them yet: no lane, reader or number is
tested here."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import labels
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _in_view(name: str, view) -> bool:
    return any(view(link) for link in card_leave_links(test_card(name)))


# Each view's cards in.
_IN: dict[str, list[str]] = {
    "sweeps_away": [
        "Wrath of God",  # "Destroy all creatures. They can't be regenerated."
        "Farewell",  # "• Exile all artifacts. • Exile all creatures. …"
        "Pyroclasm",  # "Pyroclasm deals 2 damage to each creature."
        # "Each player sacrifices all permanents they control that are one or
        # more colors." — every one each player controls (reach all, G152)
        "All Is Dust",
        # "… deals 2 damage to each attacking creature and each blocking
        # creature": every attacker and blocker (the owner, 2026-12-14)
        "Goblin Swine-Rider",
    ],
    "kills_en_masse": [
        "Wrath of God",
        "Pyroclasm",
        "Goblin Swine-Rider",
        "All Is Dust",
        # "… then sacrifices all creatures they control, …"
        "Living Death",
    ],
    "bounces_en_masse": [
        "Evacuation",  # "Return all creatures to their owners' hands."
        "Aetherize",  # "Return all attacking creatures to their owner's hand."
    ],
    "shrinks_en_masse": [
        "Toxic Deluge",  # "All creatures get -X/-X until end of turn."
        # "Creatures your opponents control get -2/-2." — a static's
        "Elesh Norn, Grand Cenobite",
    ],
}

# Each view's cards out, with the clause that keeps each out.
_OUT: dict[str, list[str]] = {
    "sweeps_away": [
        "Liliana, Death's Majesty",  # [-7]: "Destroy all non-Zombie creatures."
        # "Destroy target artifact and all other artifacts with the same name
        # as that artifact." — a same-name rider
        "Echoing Ruin",
        # "When this creature dies, destroy all creatures blocking or blocked
        # by it." — the card's own combat
        "Abu Ja'far",
        "Murder",  # "Destroy target creature." — a targeted kill
        # "Each player sacrifices two creatures of their choice." — an edict
        # each player makes, not reach all: edict_makers' (G152)
        "Barter in Blood",
        # "… each opponent sacrifices a creature of their choice."
        "Butcher of Malakir",
        "Evacuation",  # a return to hand: mass_bounce's
        "Armageddon",  # "Destroy all lands." — lands alone
        # "… deals 1 damage to each opponent and each battle they protect." —
        # damage to battles alone
        "Joyful Stormsculptor",
        "Elesh Norn, Grand Cenobite",  # a continuous shrink: population_shrink's
    ],
    "kills_en_masse": [
        "Liliana, Death's Majesty",
        "Echoing Ruin",
        "Abu Ja'far",
        "Murder",
        "Barter in Blood",
        "Butcher of Malakir",
        "Farewell",  # exiles: no creature dies (CR 700.4)
        # "… deals 3 damage to each creature. If a creature dealt damage this
        # way would die this turn, exile it instead."
        "Anger of the Gods",
        "Shatterstorm",  # "Destroy all artifacts." — names no creature
    ],
    "bounces_en_masse": [
        # "Return target nonland permanent and all other permanents with the
        # same name as that permanent to their owners' hands." — a rider
        "Echoing Truth",
        "Unsummon",  # "Return target creature to its owner's hand."
        # "Each player returns a creature they control to its owner's hand."
        # — each player's one, not all
        "Curfew",
        "Sunder",  # "Return all lands to their owners' hands." — lands alone
        "Wrath of God",  # no return to hand
    ],
    "shrinks_en_masse": [
        # "Target creature and all other creatures with the same name as that
        # creature get -3/-3 until end of turn." — a same-name rider
        "Bile Blight",
        # "Whenever this creature becomes blocked, each creature blocking it
        # gets -1/-1 until end of turn." — the card's own combat
        "Plague Wight",
        "Disfigure",  # "Target creature gets -2/-2 until end of turn."
        "Pyroclasm",  # damage, no shrink
    ],
}


@pytest.mark.parametrize(
    ("view", "name"), [(v, n) for v, names in _IN.items() for n in names]
)
def test_a_card_in_the_view(view, name):
    assert _in_view(name, getattr(labels, view))


@pytest.mark.parametrize(
    ("view", "name"), [(v, n) for v, names in _OUT.items() for n in names]
)
def test_a_card_out_of_the_view(view, name):
    assert not _in_view(name, getattr(labels, view))


def test_lands_alone_are_land_destruction():
    # "Return all lands to their owners' hands." is the land key's bounce
    assert any(
        labels.land_removal_kind(link) == "bounce"
        for link in card_leave_links(test_card("Sunder"))
    )


@pytest.mark.parametrize("name", ["Barter in Blood", "Butcher of Malakir"])
def test_an_each_player_edict_stays_a_sweep_for_the_row(name):
    # G152: out of the keys' views, while the board-wipe row keeps reading it
    # as a sweep by its own line (``sweeps_for_the_row``)
    links = card_leave_links(test_card(name))
    assert any(labels.sweeps_for_the_row(link) for link in links)
    assert not any(labels.sweeps_away(link) for link in links)


def test_the_creature_subject_is_the_plain_subject_where_creatures_die():
    for name in ("Wrath of God", "Pyroclasm", "Farewell", "Anger of the Gods"):
        for link in card_leave_links(test_card(name)):
            if labels.kills_en_masse(link):
                assert labels.sweeps_away(link)


@pytest.mark.parametrize(
    ("key", "view"),
    [
        ("mass_removal", labels.sweeps_away),
        ("mass_bounce", labels.bounces_en_masse),
        ("population_shrink", labels.shrinks_en_masse),
    ],
)
def test_each_key_is_registered(key, view):
    assert labels.KEY_VIEWS[key] is view


@pytest.mark.parametrize("name", ["Wrath of God", "Evacuation", "Toxic Deluge"])
def test_the_tree_form_is_the_card_form(name):
    card = test_card(name)
    for key in ("mass_removal", "mass_bounce", "population_shrink"):
        per_tree = [
            link
            for tree in trees_for(dict(card))
            for link in labels.key_view_links(tree, key)
        ]
        per_card = labels.card_key_view_links(card, key)
        assert [(link.route, link.to) for link in per_tree] == [
            (link.route, link.to) for link in per_card
        ]
