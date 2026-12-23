"""A second one-turn effect under a condition, beside a first one with none (row R2B.G2)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils.testkit import test_card

@pytest.mark.parametrize(
    "name",
    [
        "Yip Yip!",
        "Revelation of Power",
        "Might of the Meek",
        "Faerie Fencing",
        "Venom Connoisseur",
        "Hazardroot Herbalist",
        "Gimli's Fury",
        "Strider, Ranger of the North",
        "Full Bore",
        "Rush the Room",
        "Expressive Firedancer",
        "Price of Loyalty",
        "Turn Inside Out",
        "Felonious Rage",
        "Grim Javelineer",
        "Burn Away",
        "Desperate Measures",
        "Fatal Fissure",
        "Searing Blood",
        "Wumpus Aberration",
        "Ghostfire Blade",
        "Bewitching Leechcraft",
        "Axebane Ferox",
        "Weftwalking",
        "Sewer-veillance Cam",
        "Unable to Scream",
        "Crimestopper Sprite",
        "Stall for Time",
        "Town Greeter",
        "Spelunking",
        "Rubble Rouser",
        "Political Triumph",
        "Claim the Kingdom",
        "Robot Domination",
        "Doom Reigns Supreme",
        "Slickshot Lockpicker",
        "Cursecloth Wrappings",
        "Songcrafter Mage",
        "Flashback",
        "Snapcaster Mage",
        "Enduring Curiosity",
        "Tom, Bert, and William",
        "Adagia, Windswept Bastion",
        "Donatello, Gadget Master",
        "Improvised Arsenal",
        "Gruff Triplets",
        "Invasion of Belenon // Belenon War Anthem",
        "Invasion of Vryn // Overloaded Mage-Ring",
        "Tendril of the Mycotyrant",
        "Case of the Filched Falcon",
        "Does Machines",
        "Clash of the Eikons",
    ],
)
def test_placeholder(name):
    assert tr.tricks(test_card(name), LIMITED)
