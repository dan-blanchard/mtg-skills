"""What a tap's stay, a copy's wait and a picky target ask (slice misread-effects): each
range is a hand figure, a tenth either way, through the public entries."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.effect_events_impact import events
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.tap_impact import permanents_tapped
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # tapped .837 x .363: a creature with a counter on it, counted (.2 of the
        # creatures have one, one among those you hold as it enters)
        ("Celestial Regulator", 0.304),
        # tapped .837 x .55, the rows 10 to 20 of a d20
        ("Scion of Stygia", 0.460),
        # tapped .782 x .52: "if it's your turn", the part of an instant's casts its
        # player makes there (.46 .55 .55 .54 on turns 3, 5, 7 and 9)
        ("Rapier Wit", 0.409),
        # tapped .789 x about .12, the counted chance of another Knight
        ("Protocol Knight", 0.095),
        # tapped .434 x .7: "if you do" after a sacrifice
        ("Vengeful Villagers", 0.304),
        # near miss: two counters on each, no condition: 1.191 x 2
        ("Involuntary Cooldown", 2.382),
    ],
)
def test_a_stay_asks_its_own_condition(name: str, hand: float) -> None:
    got = permanents_tapped(test_card(name), LIMITED).kept
    assert 0.9 * hand <= got <= 1.1 * hand


@pytest.mark.parametrize(
    ("name", "verb", "hand"),
    [
        # .782 casts x about .25 instants or sorceries cast a turn
        ("Twinferno", "CopySpell", 0.195),
        # .837 arrivals x .7: an instant or sorcery on the stack
        ("Dualcaster Mage", "CopySpell", 0.586),
        # .73 arrivals x a Room of yours in play (.45 on own turns 5 to 9) x .7: a door
        # of it still locked
        ("Ghostly Dancers", "SetRoomDoorLock", 0.23),
        # 1.724 uses x .7: a Wall
        ("Fifty Feet of Rope", "GenericEffect/AddStaticMode", 1.207),
        # near miss: a spell sent back is held for its target
        ("Reprieve", "Bounce/spell", 0.782),
    ],
)
def test_an_event_asks_its_target_and_its_wait(
    name: str, verb: str, hand: float
) -> None:
    parts = dict(events(test_card(name), LIMITED).parts)
    got = sum(value for (what, _side), value in parts.items() if what == verb)
    assert 0.9 * hand <= got <= 1.1 * hand
