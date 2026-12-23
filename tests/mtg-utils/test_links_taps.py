"""The taps family's links (``links/taps.py``; ADR-0070's amendment "the count of
taps", the owner's decision 67): what a card's text does to an opposing permanent's
tapped state, as facts read from the tree, on real cards."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import taps as tp
from mtg_utils.testkit import test_card


def _links(name: str) -> tuple[tp.TapLink, ...]:
    return tp.card_tap_links(test_card(name))


def _facts(link: tp.TapLink, want: dict) -> dict:
    return {field: getattr(link, field) for field in want}


@pytest.mark.parametrize(
    ("name", "index", "want"),
    [
        (
            "Dispatch",
            0,
            {
                "verb": "tap",
                "rule": "701.26a",
                "who": "one",
                "side": "either",
                "types": ("Creature",),
                "creature": True,
                "count": 1,
                "targeted": True,
                "kept": 0,
                "delivery": "spell",
                "repeatable": False,
            },
        ),
        ("Cryptic Command", 0, {"who": "group", "reach": "all", "side": "theirs"}),
        (
            "Sleep",
            0,
            {
                "who": "group",
                "side": "target_player",
                "one_player": True,
                "kept": 1,
                "kept_by": "next_untap",
            },
        ),
        (
            "Kaito, Bane of Nightmares",
            0,
            {"kept": 2, "kept_by": "stun", "delivery": "loyalty", "loyalty": -2},
        ),
        ("Floodpits Drowner", 0, {"side": "theirs", "kept": 1, "kept_by": "stun"}),
        ("Chandra, Chill of Compliance", 0, {"kept": None, "kept_by": "stun"}),
        ("Dungeon Geists", 0, {"kept": 1, "kept_by": "while_controlled"}),
        (
            "Icy Manipulator",
            0,
            {
                "types": ("Artifact", "Creature", "Land"),
                "creature": True,
                "delivery": "activated",
                "repeatable": True,
                "mana_in": 1,
            },
        ),
        (
            "Junk Winder",
            0,
            {"side": "theirs", "types": ("Permanent",), "narrowed": ("Non:Land",)},
        ),
        ("Yotia Declares War", 0, {"side": "yours", "any_number": True}),
        ("Aurelia's Fury", 0, {"who": "group", "side": "each"}),
        ("Reservoir Kraken", 0, {"side": ""}),
        # its reflexive trigger's target, put into the tree by a misread row
        ("Snaremaster Sprite", 0, {"who": "one", "kept_by": "stun"}),
        ("Charismatic Conqueror", 0, {"opponent_decides": True}),
        ("Web-Shooters", 0, {"granted": True}),
        ("Nature's Will", 0, {"types": ("Land",), "creature": False}),
        (
            "Bind the Monster",
            0,
            {"verb": "tap", "who": "bearer", "on_host": True, "stolen": False},
        ),
        (
            "Bind the Monster",
            1,
            {"verb": "keeps_down", "rule": "502.3", "kept_by": "attached"},
        ),
        ("Tractor Beam", 0, {"who": "bearer", "stolen": True}),
        ("Tractor Beam", 1, {"verb": "keeps_down", "stolen": True}),
        (
            "Authority of the Consuls",
            0,
            {
                "verb": "enters_tapped",
                "rule": "614.1d",
                "who": "entering",
                "side": "theirs",
                "types": ("Creature",),
                "delivery": "replacement",
            },
        ),
        (
            "Thalia, Heretic Cathar",
            0,
            {"verb": "enters_tapped", "types": ("Creature", "Land"), "creature": True},
        ),
        ("Phyrexian Censor", 0, {"verb": "enters_tapped", "side": "each"}),
        (
            "Archon of Emeria",
            0,
            {"verb": "enters_tapped", "types": ("Land",), "creature": False},
        ),
        (
            "Intruder Alarm",
            0,
            {"verb": "keeps_down", "kept_by": "static", "who": "group", "side": "each"},
        ),
    ],
)
def test_a_tap_link_reads_each_fact_from_the_tree(name, index, want):
    """One row a fact value: the link's facts as the tree gives them."""
    assert _facts(_links(name)[index], want) == want


@pytest.mark.parametrize(
    "name",
    [
        "Llanowar Elves",  # a tap as its own ability's cost
        "Azorius Guildgate",  # its own "enters tapped" (another slice)
        "Kiora's Follower",  # an untap
        "Pugnacious Hammerskull",  # a stun counter on itself (its own drawback)
    ],
)
def test_what_is_no_opposing_tap_builds_no_link(name):
    """A cost, the card's own tapped entry, an untap and the card's own stun
    counter are no tap of another permanent."""
    assert _links(name) == ()


def test_a_card_with_several_tap_abilities_keeps_each_its_own_unit():
    """Each link names its own ability unit and key (the coverage rows place it)."""
    units = {link.unit for link in _links("Bind the Monster")}
    assert units == {"Bind the Monster|0", "Bind the Monster|1"}
