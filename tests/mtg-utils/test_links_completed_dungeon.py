"""How often you have completed a dungeon (CR 309.7), counted by own turn in the games of
the one limited set that has them (``data/turn_counts.json``, ``dungeon``; ADR-0070's
amendment "the counts of batch 3: land types, dungeons, doors, copies and backs")."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import gates, holds
from mtg_utils._analysis.links.boost_impact import boosted
from mtg_utils._analysis.links.impact import LIMITED, impact
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("kind", "looked", "turn", "share"),
    [
        (holds.OWN_DUNGEON, gates.AT_THE_START, 8, 0.065),
        (holds.OWN_DUNGEON, gates.AT_THE_END, 8, 0.122),
        # .065 and six tenths of the turn's rise
        (holds.OWN_DUNGEON, gates.IN_COMBAT, 8, 0.099),
        (holds.DUNGEON, gates.AT_THE_START, 12, 0.170),
        (holds.OWN_DUNGEON, gates.AT_THE_END, 20, 0.398),  # turn 12's, from then on
        (holds.OWN_DUNGEON, gates.AT_THE_END, 0, 0),
    ],
)
def test_the_share_by_turn_and_step(kind, looked, turn, share):
    got = gates.dungeon_completed(kind, looked, turn)
    assert got == pytest.approx(share, abs=0.001)


def test_a_card_that_ventures_itself_reads_its_own_row():
    asked = {
        name: gates.asked_by(holds.DUNGEON, test_card(name))
        for name in ("Gloom Stalker", "Nadaar, Selfless Paladin", "Avenging Hunter")
    }
    assert asked == {
        "Gloom Stalker": holds.DUNGEON,
        "Nadaar, Selfless Paladin": holds.OWN_DUNGEON,
        # the initiative ventures each upkeep: no counted set has it
        "Avenging Hunter": "",
    }


def test_a_static_that_asks_it_holds_late_and_seldom():
    """By hand: double strike 3.935 if it always held, on .0416 of the turns the Stalker
    is out: .164 (.945 at the four rooms' step)."""
    parts = boosted(test_card("Gloom Stalker"), LIMITED).parts
    assert 0.14 < sum(part.value for part in parts) < 0.18


def test_an_auras_larger_shrink_waits_for_it():
    """Precipitous Drop is a -2/-2 with a -5/-5 now and then: by hand .5691 (.676 with
    the condition at seven tenths)."""
    got = impact(test_card("Precipitous Drop"), LIMITED, "theirs")[0]
    assert 0.55 < got < 0.59
