"""Haste given to a creature as it arrives is that turn's attack (CR 302.6, 702.10b;
ADR-0070, the amendment "saves, and keywords for a turn"): to each creature whose
arrival sets an ability off, to one an Equipment is moved to, once by an exhaust
ability, and to the card itself for another creature given up.
"""

from __future__ import annotations

import hashlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import families as fa
from mtg_utils._analysis.links import paid as paid_for
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BOARDS, BY_KIND
from mtg_utils._analysis.links.protection_impact import ONE_CONDITION
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]
#: The same board without the cards' own logged counts.
KINDS = BY_KIND["limited"]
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
        # a card discarded for it .81 times a copy (1.736 creatures came, .465 of the
        # offers taken, as logged) x .78: .63
        ("Olivia, Mobilized for War", 0.57, 0.70),
        # used once: .75 of the copies x .7 creatures that turn
        ("Draconautics Engineer", 0.25, 0.60),
        # 1.85 creatures that come while it is out x .78, on the turns with a creature
        # cast that leave a land for the equip (counted: .21 on turn 3, .57 on turn 7):
        # .84. Its own copies stay 4.45 turns for its kind's 3.35, the later ones with
        # more lands: over 1.12; were the equip always paid 1.91
        ("Swiftfoot Boots", 1.12, 1.40),
        # (Butcher of the Horde's .97 is the lesser option of a choice with lifelink:
        # ``test_links_open_top_2_mended.py``)
    ],
)
# invariant: a row is taken out here (Butcher of the Horde's), none is added
def test_haste_on_arrival_is_that_turn_s_attack(name, low, high):
    assert low < _boosts(name)[GIVEN] < high
    assert _open(name) == {}


# invariant: what an arrival's trigger asks for is in its figure once
def test_an_arrival_of_a_narrower_kind_is_at_the_one_condition_value():
    """Rapid Augmenter, "another creature you control with base power 1": by hand 1.82
    creatures while it is out x .7 x .78 = 1.00. Each that comes sets it off: at most
    one a turn it was .75."""
    card = test_card("Rapid Augmenter")
    assert 0.90 < _boosts("Rapid Augmenter")[GIVEN] < 1.10
    (narrowed,) = filter(bi._as_it_enters, card_boost_links(card))
    assert narrowed.event_narrowed
    asked, free = (
        bi.given_haste(link, card, LIMITED)[0]
        for link in (narrowed, replace(narrowed, event_narrowed=False))
    )
    assert asked == pytest.approx(ONE_CONDITION * free)


@pytest.mark.parametrize(
    ("name", "read"),
    [
        ("Cori-Steel Cutter", bi.boosted),
        ("Lavaspur Boots", bi.boosted),
        ("Enduring Courage", ab.ability_boosts),
    ],
)
def test_a_haste_beside_a_raise_says_that_it_is_low(name, read):
    """The raise has a figure; the arrival attack the haste gives has none."""
    got = read(test_card(name), LIMITED)
    marks = {mark for part in got.parts if part.value for mark in part.marks}
    assert bi.UNREAD_HASTE in marks
    assert "LOW" in bi.UNREAD_HASTE
    assert GIVEN not in _boosts(name)


def test_the_equip_line_says_the_static_s_attack_and_counts_it_once():
    got = bi.boosted(test_card("Swiftfoot Boots"), LIMITED)
    each = [round(part.life, 9) for part in got.parts if part.life]
    assert len(each) == 2
    assert len(set(each)) == 1
    assert got.life == pytest.approx(each[0])


def test_an_equip_that_asks_more_is_moved_to_fewer_arrivals():
    """Lightning Greaves asks nothing, Swiftfoot Boots one mana, for the same haste: by
    hand 1.44 and .84."""
    asks = {
        name: bi.boosted(test_card(name), LIMITED).life
        for name in ("Lightning Greaves", "Swiftfoot Boots")
    }
    assert 1.30 < asks["Lightning Greaves"] < 1.58
    assert 0.50 < asks["Swiftfoot Boots"] / asks["Lightning Greaves"] < 0.66


def test_the_counted_shares_stand_as_they_were_counted():
    """``haste_given.json``, byte for byte: 910 of 3,824 casts; a turn that leaves more
    lands is rarer, and a later turn leaves one more often."""
    raw = files("mtg_utils").joinpath("data/haste_given.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "9d13052f9f44f02a4c1bfef0f5db7d37b0040c12ea84c47077f06b9fa20b9e0e"
    )
    counted = bi.haste_given_input()
    bought = counted["given_up"]
    assert bought["share"] == pytest.approx(bought["attacked"] / bought["casts"], 1e-5)
    left = counted["left"]["share"]
    one, two = (list(left[lands].values()) for lands in ("1", "2"))
    assert all(a > b for a, b in zip(one[1:], two[1:], strict=True))
    assert one[1:] == sorted(one[1:])
    assert 0.20 < left["1"]["3"] < 0.24  # by hand off one set's table: .231


# invariant: a token's own haste, and a creature taken for the turn, are read elsewhere
def test_what_the_other_readers_hold_stands():
    assert _boosts("Krenko, Baron of Tin Street")[GIVEN] == pytest.approx(
        0.103, abs=0.01
    )
    assert GIVEN not in _boosts("Molten Primordial")


# invariant: the kinds' reading, no card's own counts
def test_an_exhaust_gives_haste_once():
    """Audacious Knuckleblade, "Exhaust - {R}: Creatures you control gain haste until
    end of turn": Draconautics Engineer's line, on a creature a mana dearer (its range
    is the Engineer's, whose hand figure is above; no hand figure of its own). On the
    kinds' board: the Engineer's own copies used it .49 times."""
    knuckleblade, engineer = (
        ab.ability_boosts(test_card(name), KINDS).life
        for name in ("Audacious Knuckleblade", "Draconautics Engineer")
    )
    assert 0.15 < knuckleblade < 0.55
    assert 0.7 * engineer < knuckleblade < 1.4 * engineer


def test_a_creature_is_given_up_as_often_as_it_buys_something():
    """Butcher of the Horde gives a creature up for one of three keywords, one choice
    each time: .632 a copy counted for all three, and its holders have no more creatures
    to give than the average deck (3.03 for 3.15), so the count stands."""
    read = card_readout(test_card("Butcher of the Horde"), LIMITED)
    (paid,) = (
        figure.value
        for family in read.families
        if family.family == "removal"
        for figure in family.figures
        if figure.part == "yours: paid"
    )
    assert 0.61 < paid < 0.65


def test_an_equip_s_haste_waits_for_its_condition_and_its_mana():
    """Multiclass Baldric ("haste if you control a Warrior", equip {2}): by hand 1.38
    life were it always on and paid, .50 on the turns with a creature cast that leave two
    lands (counted: .12 on turn 4, .34 on turn 7), a Warrior out on about a sixth of
    them: .08."""
    life = bi.boosted(test_card("Multiclass Baldric"), LIMITED).life
    assert 0.05 < life < 0.12


def test_a_price_is_charged_on_the_turns_its_ability_can_be_used(monkeypatch):
    """Reaper of Flight Moonsilver: "Activate only if there are four or more card types
    among cards in your graveyard": by hand .36 uses a game, on under half of the turns,
    were a creature worth nothing: for +2/+1 until end of turn it is not given up. (Its
    own copies did, .17 times at the most: the kinds' board has no such count.)"""
    card = test_card("Reaper of Flight Moonsilver")
    assert ab.ability_boosts(card, KINDS).words == (ab.ABOVE_ITS_WORTH,)
    assert ab.ability_boosts(card, LIMITED).words == ()
    monkeypatch.setattr(paid_for, "_least_price", lambda _card, _unit: None)
    read = card_readout(card, KINDS)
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
