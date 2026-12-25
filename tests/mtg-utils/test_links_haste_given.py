"""Haste given to a creature as it arrives is that turn's attack (CR 302.6, 702.10b;
ADR-0070, the amendment "saves, and keywords for a turn"): to each creature whose
arrival sets an ability off, to one an Equipment is moved to, once by an exhaust
ability, and to the card itself for another creature given up.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import families as fa
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]
GIVEN = "theirs, attacks of your creatures it gives haste"


def _boosts(name: str) -> dict[str, float]:
    read = card_readout(test_card(name), LIMITED)
    assert not read.errors
    return {
        figure.part: figure.value
        for family in read.families
        if family.family == "boosts"
        for figure in family.figures
        if figure.value
    }


def _open(name: str) -> dict[str, str]:
    rows = ac.classify(fa.card_row(test_card(name), LIMITED))
    return {
        effect: word
        for row in rows
        for effect, word in zip(row.silent, row.silent_words, strict=True)
    }


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # an attack of the average arriving creature is .78 life (2.6 power, .43 of them
        # attack, .7 unblocked). By hand: 1.9 turns out x .5 Allies a turn
        ("Wartime Protestors", 0.55, 0.95),
        # 2.3 turns out x .8 creatures a turn x .7 (a card to discard)
        ("Olivia, Mobilized for War", 0.75, 1.20),
        # used once: .75 of the copies x .7 creatures that turn
        ("Draconautics Engineer", 0.25, 0.60),
        # 3.1 turns out x .6 of them with an arrival
        ("Swiftfoot Boots", 1.10, 1.70),
        # a 5/4 flier's own: .6 cast x 5 x .7 x .9 unblocked x .9 (another to give up)
        ("Butcher of the Horde", 1.10, 2.40),
    ],
)
def test_haste_on_arrival_is_that_turn_s_attack(name, low, high):
    assert low < _boosts(name)[GIVEN] < high
    assert _open(name) == {}


def test_the_equip_line_says_the_static_s_attack_and_counts_it_once():
    got = bi.boosted(test_card("Swiftfoot Boots"), LIMITED)
    each = [round(part.life, 9) for part in got.parts if part.life]
    assert len(each) == 2
    assert len(set(each)) == 1
    assert got.life == pytest.approx(each[0])


def test_an_equip_that_asks_more_is_moved_to_fewer_arrivals():
    """Lightning Greaves asks nothing, Swiftfoot Boots one mana, for the same haste."""
    asks = {
        name: bi.boosted(test_card(name), LIMITED).life
        for name in ("Lightning Greaves", "Swiftfoot Boots")
    }
    assert asks["Lightning Greaves"] >= asks["Swiftfoot Boots"] > 0


# invariant: a token's own haste, and a creature taken for the turn, are read elsewhere
def test_what_the_other_readers_hold_stands():
    assert _boosts("Krenko, Baron of Tin Street")[GIVEN] == pytest.approx(
        0.103, abs=0.01
    )
    assert GIVEN not in _boosts("Molten Primordial")


def test_an_exhaust_gives_haste_once():
    """Audacious Knuckleblade, "Exhaust - {R}: Creatures you control gain haste until
    end of turn": Draconautics Engineer's line, on a creature a mana dearer (its range
    is the Engineer's, whose hand figure is above; no hand figure of its own)."""
    knuckleblade, engineer = (
        ab.ability_boosts(test_card(name), LIMITED).life
        for name in ("Audacious Knuckleblade", "Draconautics Engineer")
    )
    assert 0.15 < knuckleblade < 0.55
    assert 0.7 * engineer < knuckleblade < 1.4 * engineer


def test_a_creature_is_given_up_as_often_as_it_buys_something():
    """Butcher of the Horde gives a creature up for one of three keywords: haste on the
    turn it comes, on .5 to .7 of its copies' games, beside the .49 of the other two."""
    read = card_readout(test_card("Butcher of the Horde"), LIMITED)
    (paid,) = (
        figure.value
        for family in read.families
        if family.family == "removal"
        for figure in family.figures
        if figure.part == "yours: paid"
    )
    assert 0.55 < paid < 0.65


def test_an_equip_s_haste_waits_for_its_condition_and_its_mana():
    """Multiclass Baldric ("haste if you control a Warrior", equip {2}): by hand 1.4 life
    were it always on, a Warrior out on about a sixth of the turns: .2; and the mana to
    equip beside the cast is not there on the first turns."""
    baldric = test_card("Multiclass Baldric")
    life = bi.boosted(baldric, LIMITED).life
    assert 0.10 < life < 0.40
    dear = replace(LIMITED, spare_mana=LIMITED.spare_mana / 4)
    assert bi.boosted(baldric, dear).life < 0.9 * life


def test_a_price_is_charged_on_the_turns_its_ability_can_be_used():
    """Reaper of Flight Moonsilver: "Activate only if there are four or more card types
    among cards in your graveyard": by hand .36 uses a game, on under half of the turns."""
    read = card_readout(test_card("Reaper of Flight Moonsilver"), LIMITED)
    (paid,) = (
        figure.value
        for family in read.families
        if family.family == "removal"
        for figure in family.figures
        if figure.part == "yours: paid"
    )
    assert 0.08 < paid < 0.20


# invariant: a trigger that aims at any creature of yours is no haste on what arrives
def test_a_haste_aimed_at_another_creature_is_not_the_arriving_one_s():
    links = card_boost_links(test_card("Dowsing Device // Geode Grotto"))
    assert links
    assert not any(map(bi._as_it_enters, links))


# invariant: another creature is asked for only where a creature is the price
def test_an_artifact_given_up_asks_for_no_creature():
    """Hungering Puppetbeast: "{1}, Sacrifice another artifact: ... It gains your choice
    of trample, hexproof, or haste": read on its mana, as it was."""
    life = bi.boosted(test_card("Hungering Puppetbeast"), LIMITED).life
    assert life == 0
    got = ab.ability_boosts(test_card("Hungering Puppetbeast"), LIMITED).life
    assert 1.05 < got < 1.20
