"""How often a card finds its player at max speed (CR 702.179e): a counted share by the
turn the copy came and the turn that asks (``data/max_speed.json``), each card worked by
hand beside what the replay logs say of it (ADR-0070's amendment of 2026-12-26)."""

import hashlib
from importlib.resources import files

import pytest
from test_links_left_numbers import _figure

from mtg_utils._analysis.links import gates, holds
from mtg_utils._analysis.links.impact import BOARDS, LIMITED
from mtg_utils.testkit import test_card

_SHA256 = "0ae280c08a8bd418e4835730c6c1c8ca4f78ce8b2014de33ce752410c24cd3d9"


def test_the_counts_are_the_scripts():
    raw = files("mtg_utils").joinpath("data/max_speed.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == _SHA256


def _share(looked: str, turn: int, mana_value: float, stays: str, board=LIMITED):
    there = gates.when(
        gates.Gate(holds.MAX_SPEED, 3, when=looked), mana_value, board, stays
    )
    assert there is not None
    return there(turn)


def test_speed_rises_in_the_turn_and_stays():
    """A creature of two mana on turn 6, of turns 2 to 6 when it came: .54 .53 .38 .27
    .28 of them by the turn's end, a third less as it begins; none on turn 3, where no
    engine of turn 1 has seen three turns with a loss (CR 702.179d). On both turns of a
    round: half and half."""
    begins = _share(gates.AT_THE_START, 6, 2, "creature")
    ends = _share(gates.AT_THE_END, 6, 2, "creature")
    assert 0.2 < begins < 0.33
    assert 0.33 < ends < 0.5
    assert _share(gates.BOTH, 6, 2, "creature") == pytest.approx((begins + ends) / 2)
    # an attack comes before the turn's own rise, an ability may come after it
    assert _share(gates.OWN_TURN, 6, 2, "creature") == begins
    assert _share(gates.EITHER_TURN, 6, 2, "creature") == ends
    assert _share(gates.AT_THE_END, 3, 2, "creature") < 0.01
    assert _share(gates.AT_THE_END, 12, 2, "creature") > 0.6


# invariant: every board reads one count; red once one of them reads another
def test_limiteds_counts_are_carried():
    """No other board has a count of its own: the same share, by its own arrivals."""
    limited = _share(gates.AT_THE_END, 7, 3, "creature")
    for name in ("brawl", "commander"):
        there = _share(gates.AT_THE_END, 7, 3, "creature", BOARDS[name])
        assert there == pytest.approx(limited, abs=0.06)


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # "Max speed - {3}, Exile this card from your graveyard: Draw a card": .45 of the
        # seen copies lie there with the mana, and .65 of those ever find their player at
        # max speed (counted on the five Surveyors: .58 to .71): .28 cards. The logs say
        # .222, for only .67 of those who could do so do: HIGH by that
        ("Mutant Surveyor", "card draw", "yours", 0.2, 0.36),
        ("Loxodon Surveyor", "card draw", "yours", 0.2, 0.36),
        # +1/+2 on .28 of its turns, half as each begins (its attacks) and half as it ends
        # (its blocks): 2.6 points if it always had it, .72
        ("Walking Sarcophagus", "boosts", "yours", 0.6, 0.95),
        # "At the beginning of your end step": .77 casts are out for 1.65 of its turns, .41
        # of them END at max speed: .68 (the logs: .94, .55 of its own turns)
        ("Risen Necroregent", "tokens", "yours", 0.55, 0.94),
        # "At the beginning of your upkeep": as the turn BEGINS, .27 of its turns
        ("Endrider Spikespitter", "card draw", "yours", 0.13, 0.25),
    ],
)
def test_a_card_finds_the_speed_its_own_moment_has(name, family, part, low, high):
    assert low < _figure(test_card(name), family, part) < high
