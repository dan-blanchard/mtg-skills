"""Haste, the arrival-turn attack (ADR-0070's amendment of that name; body
slice 4; the design ``drafts/design-body-slices.md`` section 4.4; the owner's
decision 1 of 2026-12-15): a creature card that prints haste is priced, beside
its presence, by the attack it can make on the turn it arrives (CR 702.10b,
302.6), in one opponent's LIFE POINTS, a record of its own that no win-chance
sum can take in. Real cards only (``mtg_utils.testkit``); every number through
the public ``arrival_attack`` on the real boards, inside a two-sided range
around a value computed by hand from the data files
(``~/mtg/tuner-work/cause-graph/impact/body-slice-4/hand-values.txt``)."""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import body_presence
from mtg_utils._analysis.links.body_presence import (
    DASH_MARK,
    FLYING_MENACE_MARK,
    KIND_SOURCE,
    LIFE_UNIT_MARK,
    MENACE_MARK,
    NO_ATTACK_DEFENDER,
    NO_ATTACK_POWER,
    NO_ATTACK_TAPPED,
    NO_LIFE_INFECT,
    SACRIFICED_MARK,
    STATED_FROM_MEASURED,
    TRAMPLE_MARK,
    UNREAD,
    arrival_attack,
    presence,
)
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils.testkit import test_card

_NEAR = 1e-5

#: name -> (the hand value on limited, its blocked row, power, strikes)
_HAND = {
    # 2/2 haste, mana value 1: 0.90166 x 0.42 x (1 - 0.23526) x 2
    "Goblin Guide": (0.579208, "plain small", 2, 1),
    # 4/4 flying haste, mana value 5: its kind's (flying large) share
    "Stormbreath Dragon": (1.058619, "flying large", 4, 1),
    # 7/2 haste, mana value 5: a five-drop
    "Zurgo Helmsmasher": (1.240421, "plain large", 7, 1),
    # 2/2 double strike haste: both combat damage steps (CR 702.4b)
    "Lightning Runner": (0.937656, "plain small", 2, 2),
}


@pytest.mark.parametrize("name", sorted(_HAND))
def test_the_arrival_turn_attack_by_hand(name):
    """Each card's attack is its arrival share times the board's attack rate
    times the unblocked share of its printed kind times its power, twice for
    double strike."""
    hand, row, power, strikes = _HAND[name]
    attack = arrival_attack(test_card(name), LIMITED)
    assert attack is not None
    assert hand - _NEAR < attack.life < hand + _NEAR
    assert (attack.blocked_row, attack.power, attack.strikes) == (row, power, strikes)
    assert attack.status == STATED_FROM_MEASURED
    assert attack.attack_rate == LIMITED.attack_rate
    assert attack.attack_status == "measured"


def test_the_pieces_multiply():
    """The life is the product of the pieces the record names."""
    attack = arrival_attack(test_card("Goblin Guide"), LIMITED)
    assert attack is not None
    product = attack.arrived * attack.attack_rate * (1 - attack.blocked) * 2
    assert attack.life == pytest.approx(product)
    assert 0.9016 < attack.arrived < 0.9017


def test_the_unit_is_kept_apart():
    """The attack is in life points: never a key of ``sources`` or ``parts``
    and never in ``value``, which stays the kind's rent alone."""
    reading = presence(test_card("Goblin Guide"), LIMITED)
    assert set(reading.sources) == {KIND_SOURCE}
    assert reading.value == pytest.approx(reading.sources[KIND_SOURCE])
    assert reading.value == pytest.approx(sum(reading.parts.values()))
    assert reading.arrival_attack == arrival_attack(test_card("Goblin Guide"), LIMITED)
    assert LIFE_UNIT_MARK in reading.arrival_attack.marks


def test_their_side_has_no_attack():
    """The attack is the card's controller's, read on your own side only."""
    assert presence(test_card("Goblin Guide"), LIMITED, "theirs").arrival_attack is None


def test_a_body_without_haste_has_none():
    """A card that prints no haste has no attack; dash's haste is the grants
    family's, marked on its presence."""
    assert arrival_attack(test_card("Grizzly Bears"), LIMITED) is None
    heelcutter = test_card("Goblin Heelcutter")
    assert arrival_attack(heelcutter, LIMITED) is None
    assert DASH_MARK in presence(heelcutter, LIMITED).marks


def test_trample_is_marked_not_raised():
    """A trampler's blocked attack reads no damage (stated), marked."""
    attack = arrival_attack(test_card("Charging Monstrosaur"), LIMITED)
    assert attack is not None
    assert TRAMPLE_MARK in attack.marks
    assert attack.blocked_row == "plain large"
    assert 0.886015 - _NEAR < attack.life < 0.886015 + _NEAR


def test_menace_reads_its_own_measured_row():
    """A menace attacker reads the file's measured menace row (0.137), not its
    kind's (plain small 0.235): 0.83723 x 0.42 x (1 - 0.13723) x 2."""
    attack = arrival_attack(test_card("Broadside Bombardiers"), LIMITED)
    assert attack is not None
    assert MENACE_MARK in attack.marks
    assert attack.blocked_row == "menace"
    assert 0.606763 - _NEAR < attack.life < 0.606763 + _NEAR


def test_a_flier_with_menace_reads_the_smaller_row():
    """Two-Headed Hellkite (5/5 flying, menace, haste): the smaller of its
    kind's flying large share (0.1366) and the menace row's (0.1372)."""
    attack = arrival_attack(test_card("Two-Headed Hellkite"), LIMITED)
    assert attack is not None
    assert FLYING_MENACE_MARK in attack.marks
    assert attack.blocked_row == "flying large"


def test_a_defender_does_not_attack():
    """CR 702.3b: a creature with defender can't attack."""
    attack = arrival_attack(test_card("Bonded Fetch"), LIMITED)
    assert attack is not None
    assert (attack.life, attack.status, attack.reason) == (
        0,
        STATED_FROM_MEASURED,
        NO_ATTACK_DEFENDER,
    )


def test_power_zero_deals_nothing():
    """CR 510.1a: a creature that would assign 0 damage assigns none."""
    attack = arrival_attack(test_card("Cunning Sparkmage"), LIMITED)
    assert attack is not None
    assert (attack.life, attack.reason) == (0, NO_ATTACK_POWER)


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("Hazoret the Fervent", "can't attack"),
        ("Halam Djinn", "shrinks itself"),
        ("Magnivore", "star or X size"),
    ],
)
def test_an_unread_body_leaves_its_attack_unread(name, reason):
    """A body the family leaves unread has no priced attack, with its word."""
    attack = arrival_attack(test_card(name), LIMITED)
    assert attack is not None
    assert (attack.life, attack.status, attack.reason) == (0, UNREAD, reason)


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # 6/1 trample haste, mana value 3: 0.83723 x 0.42 x (1 - 0.32281) x 6
        ("Ball Lightning", 1.428748),
        # 6/1 haste, sacrificed at the end step unless kicked
        ("Spark Trooper", None),
        ("Hellspark Elemental", None),
    ],
)
def test_a_body_that_sacrifices_itself_still_attacks(name, hand):
    """The coordinator's G190: a body whose only drawback is that it sacrifices
    itself makes its arrival-turn attack before the end step (CR 500.1, 512.1,
    603.2b); its presence stays unread."""
    card = test_card(name)
    assert card_body(card).drawbacks == ("sacrifices itself",)
    attack = arrival_attack(card, LIMITED)
    assert attack is not None
    assert attack.status == STATED_FROM_MEASURED
    assert attack.life > 0
    assert SACRIFICED_MARK in attack.marks
    if hand is not None:
        assert hand - _NEAR < attack.life < hand + _NEAR
    reading = presence(card, LIMITED)
    assert (reading.unread, reading.value) == ("sacrifices itself", 0)


def test_infect_is_no_life():
    """CR 702.90b: infect's damage to a player is poison counters."""
    attack = arrival_attack(test_card("Blackcleave Goblin"), LIMITED)
    assert attack is not None
    assert (attack.life, attack.status, attack.reason) == (0, UNREAD, NO_LIFE_INFECT)


def test_entering_tapped_does_not_attack(monkeypatch):
    """CR 508.1a: attackers must be untapped. No card of the bulk prints haste
    and enters tapped itself (the census), so this is the mechanics alone, on
    Goblin Guide's real body with the fact set."""
    body = dataclasses.replace(card_body(test_card("Goblin Guide")), enters_tapped=True)
    monkeypatch.setattr(body_presence, "card_body", lambda _card: body)
    attack = arrival_attack(test_card("Goblin Guide"), LIMITED)
    assert attack is not None
    assert (attack.life, attack.reason) == (0, NO_ATTACK_TAPPED)


@pytest.mark.parametrize(("board", "scale"), [(BRAWL, 0.8), (COMMANDER, 0.5)])
def test_the_carried_boards(board, scale):
    """On Brawl and Commander the body's limited total, carried (the owner's
    "Carry each body's total", as the presence beside it; the coordinator's
    G190), with the starting-life scale the value layer applies offered beside
    it: 20/25 on Brawl (CR 103.4d), 20/40 on Commander (CR 903.7)."""
    hand = 0.579208
    attack = arrival_attack(test_card("Goblin Guide"), board)
    assert attack is not None
    assert hand - _NEAR < attack.life < hand + _NEAR
    assert attack.arrived == arrival_attack(test_card("Goblin Guide"), LIMITED).arrived
    assert attack.life_scale == pytest.approx(scale)
    assert attack.in_limited_life == pytest.approx(hand * scale, abs=_NEAR)
    assert attack.attack_status == "carried"
    assert "carried" in attack.marks


@pytest.mark.parametrize(
    ("name", "tapped"),
    [("Dread Wanderer", True), ("Geralf's Messenger", True), ("Goblin Guide", False)],
)
def test_the_fact_it_enters_tapped(name, tapped):
    """The body's fact, read off its tree: "This creature enters tapped."
    (``reads.enters_tapped_itself``) is set; a body with no such line is not."""
    assert card_body(test_card(name)).enters_tapped is tapped


@pytest.mark.parametrize("name", ["Dandân", "Sea Serpent"])
def test_the_fact_every_drawback_is_listed(name):
    """A body keeps every drawback its text puts on it, in the family's order
    (``creature_body.DRAWBACKS``), so "sacrifices itself" alone is told from
    "sacrifices itself" beside "can't attack": these can't attack unless the
    defending player controls an Island, and are sacrificed when you control
    none."""
    body = card_body(test_card(name))
    assert body.drawbacks == ("sacrifices itself", "can't attack")
    assert body.unread == "sacrifices itself"
