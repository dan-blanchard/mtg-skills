"""A trigger a card hands to the creature it is on goes off as often as its event comes
to that creature while the card is on one (ADR-0070's amendment of 2026-12-25 of that
name): one test a shape, on the public figures of real cards."""

import pytest

from mtg_utils._analysis.links.families import (
    CARD_FAMILIES,
    FAMILIES,
    figures_of,
)
from mtg_utils._analysis.links.impact import COMMANDER, LIMITED
from mtg_utils.testkit import test_card

#: Limited read by the kinds' rates alone.
KINDS = LIMITED


def _figure(name: str, family: str, part: str, board=KINDS) -> float:
    fam = next(f for f in (*FAMILIES, *CARD_FAMILIES) if family in (f.label, f.name))
    found = figures_of(fam, test_card(name), board, None)
    return sum(f.value or 0 for f in found if f.part == part)


# ── how often the bearer's event comes ───────────────────────────────────────────
def test_the_bearers_attack():
    """A Treasure at every attack of the equipped creature: a creature of yours attacks
    .42 of its turns; the Pick-Axe is on one 2.05 own turns after the one it came on, and
    on that one where the mana pays the equip too (a creature there before it may attack,
    CR 302.6): 1.1 Treasures, not one a cast (.77)."""
    assert 1.0 < _figure("Diamond Pick-Axe", "mana", "made") < 1.2


def test_the_creature_it_brings_cannot_attack_at_once():
    """The Staff's Hero came this turn (CR 302.6), and the Staff stays on a creature 2.3
    own turns after it: .42 of those, .96 life. A hit is an attack nobody blocks (.75 of
    them): the Knife's .65 cards, under one a cast (.70)."""
    assert 0.88 < _figure("White Mage's Staff", "life", "yours") < 1.02
    assert 0.55 < _figure("Thief's Knife", "card draw", "yours") < 0.66


def test_every_combat_damage_of_the_bearer():
    """ "Whenever this creature deals combat damage": to a player or, blocked or
    blocking, to a creature (CR 510.1b, 510.1c): 1.3 times, 2 life each."""
    assert 2.4 < _figure("Quintessential Katana", "life", "yours") < 2.95


def test_your_spells_while_it_is_on_a_creature():
    """1 damage a noncreature spell: 1.2 of them in the turns the Rod is on a creature in
    the average set, 1.4 at the rate of its own (.88 at once a cast); and +2/+0 for the
    turn, each time, for the Rapier."""
    assert 1.2 < _figure("Black Mage's Rod", "life", "theirs") < 1.6
    assert 0.35 < _figure("Red Mage's Rapier", "boosts", "yours") < 0.75


def test_a_counter_at_each_of_the_bearers_hits():
    """A connive's counter where the card discarded is no land: Security Bypass read
    none."""
    assert 0.3 < _figure("Security Bypass", "boosts", "counters placed") < 0.55


def test_a_step_of_the_player_who_has_the_bearer():
    """ "At the beginning of your upkeep, you lose 1 life" on an opponent's creature:
    each of their upkeeps while the Aura is there, from the one right after the cast
    (CR 113.8, 500.1); one player's, on a board of three opponents too."""
    assert 1.6 < _figure("Pillory of the Sleepless", "life", "theirs") < 2.6
    ours = _figure("Pillory of the Sleepless", "life", "theirs", COMMANDER)
    assert 1.6 < ours < 5


# invariant: what gives the thing or its bearer up goes off once
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        ("Sunfire Torch", "life", "aimed", 1.0, 1.4),
        ("Morgul-Knife Wound", "removal", "theirs", 0.4, 0.6),
    ],
)
def test_a_use_that_ends_it_is_one(name, family, part, low, high):
    assert low < _figure(name, family, part) < high
