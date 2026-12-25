"""The fourth lot of shapes the readers of cards found, each mended in its shared function.

Each range stands round a figure worked by hand from limited's pinned inputs (the casts a
seen copy makes by mana value, the stay, the counted shares by turn), about a tenth
either way.
"""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import impact
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.value_readout import card_readout

COMBAT_SHA256 = "3b183ead376aa7e82c87a178719452c4143339c8b616e0cd4dee2d0a46a9d796"


def test_the_share_of_a_removal_that_waits_for_combat_is_pinned() -> None:
    path = files("mtg_utils").joinpath("data/combat_targets.json")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == COMBAT_SHA256
    apart = impact.combat_targets()["apart"].values()
    counted = sum(kind["share"] * kind["copies"] for kind in apart)
    copies = sum(kind["copies"] for kind in apart)
    assert impact.combat_targets()["share"] == pytest.approx(counted / copies, abs=0.01)


def figure(name: str, family: str, part: str) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), LIMITED).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # ONE PRICE, TWO ARMS. "Equip—Pay {3} or discard a card": the uses are read on the
        # turns three mana are there, so three mana is what they cost (.50 of use each)
        ("Bloodthorn Flail", "card draw", "yours: cards given up", 0.0, 0.0),
        # "Sacrifice an artifact or discard a nonland card": a card while one is in hand
        # (all but .001 to .11 of turns 4 to 8), so .31 uses x .93; else an artifact:
        # .52 x .06 x .47 there
        ("Bullseye, Death Dealer", "removal", "yours: paid artifact", 0.005, 0.03),
        ("Bullseye, Death Dealer", "card draw", "yours: cards given up", 0.25, 0.31),
        # "Discard a card or pay 3 life", "sacrifice a creature, discard a card, or pay 4
        # life": you always have life, and it costs less than a card
        ("Bitter Triumph", "life", "yours", -2.5, -2.2),
        ("Bitter Triumph", "card draw", "yours: cards given up", 0.0, 0.0),
        ("Dusk Mangler", "card draw", "yours: cards given up", 0.0, 0.0),
        # "Sacrifice an artifact or discard a card", "discard a card or sacrifice a
        # permanent": a card while one is in hand. .78 casts x .95 x (2 drawn - .96 of a
        # discard, which costs three quarters of a card)
        ("Demand Answers", "card draw", "yours", 0.91, 1.0),
        ("Demand Answers", "removal", "yours: paid artifact", 0.005, 0.04),
        ("Bone Shards", "card draw", "yours: cards given up", 0.66, 0.74),
        ("Souls of the Lost", "card draw", "yours: cards given up", 0.75, 0.83),
        # a price every cast of a creature pays, with no other way
        ("Mardu Outrider", "card draw", "yours: cards given up", 0.75, 0.84),
        # the same words as the spell resolves: "you may discard a card or sacrifice a
        # land. If you do, draw two cards"; with an artifact the payment is still the
        # condition, asked once
        ("Highway Robbery", "card draw", "yours", 0.91, 1.0),
        ("Vision of Love", "card draw", "yours", 0.91, 1.0),
        # one card drawn: .87 casts x (1 - three quarters x .99)
        ("K'un-Lun Warrior", "card draw", "yours", 0.20, 0.26),
        # "IF YOU CONTROLLED IT, DRAW A CARD": where you have one of the kind to aim at.
        # Azog: .84 casts x .95, another creature of yours there on .70 of them
        ("Azog, Moria's Ruin", "card draw", "yours", 0.50, 0.62),
        # .47 of an attack, an artifact of yours there on half of them, .24; and its
        # spell's Clue: .56 casts of a two-mana Adventure x .95 x .70 cracked, .37
        (
            "Kellan, Inquisitive Prodigy // Tail the Suspect",
            "card draw",
            "yours",
            0.55,
            0.67,
        ),
        # a near miss: "one target creature" may be the card itself, always there
        ("Dreamdew Entrancer", "card draw", "yours", 1.40, 1.60),
        # "TARGET ATTACKING (OR BLOCKING) CREATURE": .76 of the same spell with no limit
        # (ruling G728): a plain kill of three mana is .72 a copy seen, four damage .70
        ("Kill Shot", "removal", "theirs", 0.52, 0.58),
        ("Razor Rings", "removal", "theirs", 0.50, 0.56),
        # a near miss: a plain kill keeps the whole
        ("Murder", "removal", "theirs", 0.69, 0.76),
        # "X PLUS 2 DAMAGE": X read as three, and two more on the turns a creature of
        # power four is there, .14 on turn 4 to .38 on turn 8 (kinds_held): .738 casts x
        # .95 x (3 + 2 x .3); x .44 in KTK, .46 to .49 from turn 6
        ("Crater's Claws", "life", "aimed", 2.6, 2.84),
        # AN ADVENTURE'S SPELL on the counted casts of such spells: of three mana .56 a
        # copy seen, two Rats a cast x .95; of seven mana .20, seven cards milled
        (
            "Ratcatcher Trainee // Pest Problem",
            "tokens",
            "yours",
            0.96,
            1.17,
        ),
        # (.20 x 7 x .95; 6.1 on its permanent's casts)
        ("Bramble Familiar // Fetch Quest", "mill", "yours", 1.28, 1.57),
        # A PREPARED SPELL OF MORE MANA: five for a three-drop's (.84 casts), from the
        # next turn with five lands on, its creature still there on about .7 of them
        (
            "Vastlands Scavenger // Bind to Life",
            "mill",
            "the prepared spell: yours",
            3.6,
            4.4,
        ),
    ],
)
def test_the_mended_readings(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    got = figure(name, family, part)
    assert low <= got <= high, (name, family, part, got)
