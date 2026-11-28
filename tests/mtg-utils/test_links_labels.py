"""The labels over the derived links (``_analysis.links.labels``), on real
cards (ADR-0056). A label is membership by the rules alone; how much a card
does is asked elsewhere."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.labels import (
    is_removal,
    is_sweep,
    removal_links,
)
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    "name",
    [
        "Doom Blade",  # destroy
        "Swords to Plowshares",  # exile
        "Unsummon",  # a return to hand
        "Excommunicate",  # a tuck
        "Naturalize",  # a permanent that is no creature
        "Lightning Bolt",  # damage
        "Disfigure",  # toughness
        "Cruel Edict",  # a forced sacrifice
        "Oblivion Ring",  # exile for as long as the card stays
        "Lava Axe",  # a planeswalker only
        "Sylvan Basilisk",  # the creature that blocks it
        "Prodigal Sorcerer",  # 1 damage: membership asks only whether it can
    ],
)
def test_a_card_that_can_take_an_opponents_permanent_is_removal(name):
    assert is_removal(test_card(name))


@pytest.mark.parametrize(
    "name",
    [
        "Cloudshift",  # your own creature, and it comes back
        "Viscera Seer",  # your own creature, as a cost
        "Krark-Clan Ironworks",
        "Counterspell",  # a spell is no permanent (hand-written until a stack read)
        "Pacifism",  # the creature stays on the battlefield
        "Llanowar Elves",
        "Regrowth",
        "Giant Growth",
    ],
)
def test_a_card_that_takes_nothing_of_an_opponents_is_not(name):
    assert not is_removal(test_card(name))


def test_a_blink_that_can_be_aimed_at_an_opponent_is_no_removal():
    """Flickerwisp exiles "another target permanent" and returns it at the next
    end step: it leaves the battlefield and comes back by the same ability."""
    assert not removal_links(test_card("Flickerwisp"))


@pytest.mark.parametrize(
    "name",
    [
        "Wrath of God",
        "Evacuation",
        "Massacre Wurm",  # one side only
        "Living Death",  # every player sacrifices all
        "Acid Rain",  # lands
    ],
)
def test_a_removal_link_that_reaches_all_is_a_sweep(name):
    assert is_sweep(test_card(name))


@pytest.mark.parametrize("name", ["Doom Blade", "Lightning Bolt", "Cruel Edict"])
def test_removal_of_one_permanent_is_no_sweep(name):
    assert not is_sweep(test_card(name))
