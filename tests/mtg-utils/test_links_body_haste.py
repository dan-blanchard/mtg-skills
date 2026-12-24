"""Haste, the arrival-turn attack (ADR-0070's amendment of that name; body
slice 4; the design ``drafts/design-body-slices.md`` section 4.4; the owner's
decision 1 of 2026-12-15): a creature card that prints haste is priced, beside
its presence, by the attack it can make on the turn it arrives (CR 702.10b,
302.6), in one opponent's LIFE POINTS, a record of its own that no win-chance
sum can take in. Real cards only (``mtg_utils.testkit``); every number through
the public ``arrival_attack`` on the real boards, inside a two-sided range
around a value computed by hand from the data files
(``~/mtg/tuner-work/cause-graph/impact/body-slice-4b/hand-values.txt``: the
measured arrival rates of body slice 4b, ``data/haste_arrival.json``)."""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import body_presence
from mtg_utils._analysis.links.body_presence import (
    DASH_MARK,
    KIND_SOURCE,
    LIFE_UNIT_MARK,
    MENACE_MARK,
    NO_ATTACK_DEFENDER,
    NO_ATTACK_POWER,
    NO_ATTACK_TAPPED,
    NO_LIFE_INFECT,
    OWN_TIMING_MARK,
    POOLED_MARK,
    SACRIFICED_MARK,
    SACRIFICED_ON_ATTACK_WORD,
    SACRIFICED_ON_ENTERING_WORD,
    STATED,
    TRAMPLE_MARK,
    UNREAD,
    arrival_attack,
    arrival_cell,
    presence,
)
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils.testkit import test_card

_NEAR = 1e-5

#: name -> (the hand value on limited, its kind, power, strikes); each the sum
#: over its cast turns t of arrived(t) x A(kind, t) x (1 - B(kind, t)), times
#: power and strikes (``body-slice-4b/hand-values.txt``)
_HAND = {
    # 2/2 haste, mana value 1 (0.579208 on the pooled 0.42 before)
    "Goblin Guide": (1.094931, "neither small", 2, 1),  # from the code
    # 4/4 flying haste, mana value 5: the flying large row (1.058619 before)
    "Stormbreath Dragon": (2.162420, "flying large", 4, 1),  # from the code
    # 7/2 haste, mana value 5: a five-drop (1.240421 before)
    "Zurgo Helmsmasher": (2.657124, "neither large", 7, 1),  # from the code
    # 2/2 double strike haste: both combat damage steps, CR 702.4b (0.937656)
    "Lightning Runner": (1.218593, "neither small", 2, 2),  # from the code
}


@pytest.mark.parametrize("name", sorted(_HAND))
def test_the_arrival_turn_attack_by_hand(name):
    """Each card's attack is, over the turns a copy is cast on, its arrival
    share times the measured attack share of its kind on that turn's band
    times the unblocked share, times its power, twice for double strike."""
    hand, kind, power, strikes = _HAND[name]
    attack = arrival_attack(test_card(name), LIMITED)
    assert attack is not None
    assert hand - _NEAR < attack.life < hand + _NEAR
    assert attack.blocked_row == f"arrival: {kind}"
    assert (attack.power, attack.strikes) == (power, strikes)
    assert attack.status == attack.attack_status == "measured"


def test_the_pieces_multiply_turn_by_turn():
    """The life is the sum of each cast turn's pieces, each turn reading its
    band's cell, never ``Board.attack_rate``."""
    attack = arrival_attack(test_card("Goblin Guide"), LIMITED)
    assert attack is not None
    assert attack.life == pytest.approx(
        sum(s * a * (1 - b) for _t, s, a, b in attack.by_turn) * 2
    )
    for turn, _share, a, b in attack.by_turn:
        read = arrival_cell("neither small", turn)["read"]
        assert (a, b) == (read["attack"], read["blocked"])
    assert 0.9031 < attack.arrived < 0.9032  # from the code
    assert attack.attack_rate != LIMITED.attack_rate
    first = attack.by_turn[0]
    assert first[0] == 1
    assert 0.8503 < first[2] < 0.8504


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
    assert attack.blocked_row == "arrival: neither large"
    assert 1.897946 - _NEAR < attack.life < 1.897946 + _NEAR  # from the code


def test_menace_reads_the_smaller_blocked_share():
    """The arrival run does not split menace: a menace attacker's B is the
    smaller of its kind's arrival cell and the body file's measured menace row
    (0.137), a stated rule: Broadside Bombardiers reads its own cell on turns
    1 to 3 (0.049) and the menace row from turn 4 (its cell 0.179)."""
    attack = arrival_attack(test_card("Broadside Bombardiers"), LIMITED)
    assert attack is not None
    assert MENACE_MARK in attack.marks
    assert attack.status == STATED
    assert 0.938237 - _NEAR < attack.life < 0.938237 + _NEAR  # from the code
    blocked = {turn: b for turn, _s, _a, b in attack.by_turn}
    assert 0.0487 < blocked[3] < 0.0488
    assert 0.1372 < blocked[4] < 0.1373


def test_a_flier_with_menace_reads_the_same_rule():
    """Two-Headed Hellkite (5/5 flying, menace, haste, mana value 6): the
    smaller of its flying large cell and the menace row on each turn."""
    attack = arrival_attack(test_card("Two-Headed Hellkite"), LIMITED)
    assert attack is not None
    assert MENACE_MARK in attack.marks
    assert 2.146052 - _NEAR < attack.life < 2.146052 + _NEAR  # from the code


def test_a_defender_does_not_attack():
    """CR 702.3b: a creature with defender can't attack."""
    attack = arrival_attack(test_card("Bonded Fetch"), LIMITED)
    assert attack is not None
    assert (attack.life, attack.status, attack.reason) == (
        0,
        STATED,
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
        ("Halam Djinn", "shrinks itself"),
        ("Magnivore", "star or X size"),
    ],
)
# invariant: a body still unread has no priced attack
def test_an_unread_body_leaves_its_attack_unread(name, reason):
    """A body the family leaves unread has no priced attack, with its word."""
    attack = arrival_attack(test_card(name), LIMITED)
    assert attack is not None
    assert (attack.life, attack.status, attack.reason) == (0, UNREAD, reason)


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # 6/1 trample haste, mana value 3 (1.428748 on the pooled 0.42 before)
        ("Ball Lightning", 2.688775),  # from the code
        # 6/1 haste, sacrificed at the end step unless kicked
        ("Spark Trooper", None),
        ("Hellspark Elemental", None),
    ],
)
def test_a_body_that_sacrifices_itself_still_attacks(name, hand):
    """The coordinator's G190: a body whose only drawback is that it sacrifices
    itself makes its arrival-turn attack before the end step (CR 500.1, 512.1,
    603.2b); its presence is no turn out (the packet p3-worth)."""
    card = test_card(name)
    assert card_body(card).drawbacks == ("sacrifices itself",)
    attack = arrival_attack(card, LIMITED)
    assert attack is not None
    assert attack.status == "measured"
    assert attack.life > 0
    assert SACRIFICED_MARK in attack.marks
    if hand is not None:
        assert hand - _NEAR < attack.life < hand + _NEAR
    reading = presence(card, LIMITED)
    assert (reading.unread, reading.value) == ("", 0)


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


#: name -> (Brawl, Commander): the board's own arrival, limited's A and B by the
#: band of each cast turn (``body-slice-4c/hand-values.txt``); limited unchanged
_OWN_TIMING = {
    "Goblin Guide": (
        1.077322,
        1.014353,
    ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
    "Stormbreath Dragon": (
        1.530783,  # repinned: hold's level (slice H)
        1.698343,  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    "Ball Lightning": (
        2.209196,
        2.18445,
    ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
    "Broadside Bombardiers": (
        0.768911,  # repinned: hold's level (slice H)
        0.769503,  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
}


@pytest.mark.parametrize("name", sorted(_OWN_TIMING))
@pytest.mark.parametrize(
    ("index", "board", "scale"), [(0, BRAWL, 0.8), (1, COMMANDER, 0.5)]
)
def test_own_timing_carried_worth(name, index, board, scale):
    """The owner's decision 14 of 2026-12-16 ("own timing, carried worth"), which
    overturns the coordinator's G190 (2): on Brawl and Commander the board's own
    arrival (how often a copy is cast each turn) times limited's measured A and B
    for the kind and the band of each cast turn (the worth of each event,
    carried), with the starting-life scale offered beside it: 20/25 on Brawl (CR
    103.4d), 20/40 on Commander (CR 903.7)."""
    hand = _OWN_TIMING[name][index]
    card = test_card(name)
    attack = arrival_attack(card, board)
    assert attack is not None
    assert hand - _NEAR < attack.life < hand + _NEAR
    assert attack.arrived != arrival_attack(card, LIMITED).arrived
    assert attack.life_scale == pytest.approx(scale)
    assert attack.in_limited_life == pytest.approx(hand * scale, abs=_NEAR)
    assert attack.attack_status == "carried"
    assert attack.status == ("stated" if name == "Broadside Bombardiers" else "carried")
    assert OWN_TIMING_MARK in attack.marks


def test_a_late_turn_reads_the_last_band():
    """The bands are limited's own turns: a Commander turn past 9 reads ``10+``."""
    attack = arrival_attack(test_card("Goblin Guide"), COMMANDER)
    assert attack is not None
    late = [(t, a, b) for t, _s, a, b in attack.by_turn if t >= 10]
    cell = arrival_cell("neither small", 10)["read"]
    assert late
    assert all((a, b) == (cell["attack"], cell["blocked"]) for _t, a, b in late)


def test_limited_has_no_carried_mark():
    attack = arrival_attack(test_card("Goblin Guide"), LIMITED)
    assert attack is not None
    assert OWN_TIMING_MARK not in attack.marks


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


def test_a_thin_band_reads_its_kind_pooled():
    """The run calls flying medium on turns 1 to 3 thin (1,911 casts): a flying
    medium haste body cast then reads its kind's arrival row pooled over the
    bands (A 0.772), marked."""
    cell = arrival_cell("flying medium", 2)
    assert cell["read"]["from_A"] == "kind pooled: flying medium"
    assert 0.7723 < cell["read"]["attack"] < 0.7724
    attack = arrival_attack(test_card("Mantis Rider"), LIMITED)
    assert attack is not None
    assert attack.blocked_row == "arrival: flying medium"
    assert POOLED_MARK in attack.marks
    assert attack.by_turn[0][2] == cell["read"]["attack"]


@pytest.mark.parametrize(
    ("name", "when", "word"),
    [
        # champion's own trigger as it enters (CR 702.72a): kept only by a choice
        ("Changeling Berserker", ("enters",), SACRIFICED_ON_ENTERING_WORD),
        # a sacrifice on its own attack or block
        ("Liberty Prime, Recharged", ("attack",), SACRIFICED_ON_ATTACK_WORD),
    ],
)
def test_a_sacrifice_before_or_with_the_attack_leaves_it_unread(name, when, word):
    """Body slice 4b: a body that sacrifices itself as it enters or on its own
    attack is no "attack first, then the sacrifice": its attack stays unread
    with its word (the conservative reading of the coordinator's brief)."""
    card = test_card(name)
    body = card_body(card)
    assert body.drawbacks == ("sacrifices itself",)
    assert body.sacrificed_when == when
    attack = arrival_attack(card, LIMITED)
    assert attack is not None
    assert (attack.life, attack.status, attack.reason) == (0, UNREAD, word)


def test_an_end_step_sacrifice_comes_later():
    """Ball Lightning's sacrifice is its end step's trigger: ``later``."""
    assert card_body(test_card("Ball Lightning")).sacrificed_when == ("later",)
