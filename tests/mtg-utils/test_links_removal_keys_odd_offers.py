"""The removal keys' part two: its odd offers fixed at their cause (ADR-0070's
amendment "the removal keys' part two: its odd offers fixed at their cause";
the owner's rulings of 2026-12-14). Real cards only (``mtg_utils.testkit``);
each mover's number through the public entry (``impact``) on the three real
boards, inside a two-sided range narrower than its move, around a value worked
by hand in the comment from the card's oracle text and the number's own pieces
(``uses_by_turn`` and ``per_use``, printed by
``~/mtg/tuner-work/cause-graph/impact/removal-keys-2-fixes/hand.py``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.labels import card_key_view_links
from mtg_utils.testkit import test_card, test_signals

#: The half-width of the range around a hand value, well inside every move.
WITHIN = 0.002


def _id(value: object) -> str:
    """A parametrized case's id: a board by its name, anything else as is."""
    return getattr(value, "name", None) or str(value)


def _keys(name: str) -> set[str]:
    return {s.key for s in test_signals(name)}


# ── 1. A granted activated ability on its holder itself ────────────────────────


def _granted(name: str) -> list[tuple[str, bool, str]]:
    """Each leave link an ability the card hands out makes: its route, whether
    it targets, and whose."""
    return [
        (link.route, link.targeted, link.whose)
        for link in card_leave_links(test_card(name))
        if link.delivery == "granted:activated"
    ]


def test_a_granted_activated_ability_on_its_holder_is_its_controllers_own():
    # Hibernation Sliver: 'All Slivers have "Pay 2 life: Return this permanent
    # to its owner's hand."' Only a Sliver's controller can activate it (CR
    # 602.2), so an opponent's Sliver leaves only by that opponent's choice:
    # read as the card's controller's own act on their own permanent (the
    # owner's ruling of 2026-12-14, "Out"). It was read as either side's.
    assert _granted("Hibernation Sliver") == [("move", False, "yours")]
    assert not card_key_view_links(test_card("Hibernation Sliver"), "bounce_tempo")
    assert "bounce_tempo" not in _keys("Hibernation Sliver")
    # Psionic Sliver: 'All Sliver creatures have "{T}: This creature deals 2
    # damage to any target and 3 damage to itself."' The self-damage is the
    # holder's own (yours); the "any target" damage hits another object and
    # stays either side's.
    assert sorted(_granted("Psionic Sliver")) == [
        ("damage", False, "yours"),
        ("damage", True, "either"),
        ("defense", True, "either"),
        ("loyalty", True, "either"),
    ]
    # Predatory Urge: 'Enchanted creature has "{T}: This creature deals damage
    # equal to its power to target creature. That creature deals damage equal
    # to its power to this creature."' (its ruling: "The controller of the
    # enchanted creature may activate the ability, not the controller of
    # Predatory Urge"): the damage back to the holder is yours, the bite on the
    # target either side's.
    assert sorted(_granted("Predatory Urge")) == [
        ("damage", False, "yours"),
        ("damage", True, "either"),
    ]


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Hibernation Sliver: its one removal link is now yours; theirs was
        # 0.0617 / 0.0543 / 0.1834.
        ("Hibernation Sliver", LIMITED, 0.0),
        ("Hibernation Sliver", BRAWL, 0.0),
        ("Hibernation Sliver", COMMANDER, 0.0),
        # Predatory Urge ({3}{G} Aura): the bite alone, its uses on the board
        # (0.5101 / 0.5643 / 0.6240) times the timed kill level 0.915; the
        # holder's own damage no longer adds as much again. Was 0.9334 /
        # 1.0327 / 1.1419.
        ("Predatory Urge", LIMITED, 0.5101 * 0.915),
        ("Predatory Urge", BRAWL, 0.5643 * 0.915),
        ("Predatory Urge", COMMANDER, 0.6240 * 0.915),
    ],
    ids=_id,
)
def test_fix_1_movers_theirs(name, board, hand):
    assert impact(test_card(name), board, "theirs")[0] == pytest.approx(
        hand, abs=WITHIN
    )
