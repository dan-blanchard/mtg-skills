"""A parked same-name rider is narrowed and sized as the typed one is
(ADR-0070's amendment of that name; the coordinator's G147), on real cards
(ADR-0056).

"deals N damage to target creature and each other creature with the same
name as that creature" (Homing Lightning, Izzet Staticaster): phase parks the
clause, and the link recovered from it carries what the link of phase's typed
form carries (Bile Blight's ``SameNameAsParentTarget``): the same-name
narrowing on the swept creatures (CR 201.2a) and the amount the clause
states."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import (
    COMMANDER,
    card_link_impact,
    counted_links,
    impact,
    side_share,
)
from mtg_utils._card_ir.crosswalk.reads import RIDER_SAME_NAME, SAME_NAME_PREDICATE
from mtg_utils.testkit import test_card


def _links(name: str, route: str):
    return [
        link
        for link in card_leave_links(test_card(name), side_share("theirs"))
        if link.route == route
    ]


def _halves(name: str, route: str):
    links = _links(name, route)
    (swept,) = [link for link in links if link.reach == "all"]
    (one,) = [link for link in links if link.reach == "one"]
    return swept, one


@pytest.mark.parametrize(
    ("name", "amount"), [("Homing Lightning", 4), ("Izzet Staticaster", 1)]
)
def test_a_parked_same_name_rider_carries_the_narrowing_and_the_amount(name, amount):
    """The "each other creature with the same name" link: narrowed to the
    creatures with the target's name, of the amount the clause states; the
    targeted creature's own link carries neither the rider nor the
    narrowing."""
    swept, one = _halves(name, "damage")
    assert swept.narrowed == (SAME_NAME_PREDICATE,)
    assert swept.rider == RIDER_SAME_NAME
    assert swept.amount == amount
    assert not swept.targeted
    assert one.amount == amount
    assert one.targeted
    assert not one.narrowed
    assert not one.rider


@pytest.mark.parametrize("name", ["Homing Lightning", "Izzet Staticaster"])
def test_the_recovered_rider_reads_as_the_typed_one(name):
    """The parked rider's swept link and Bile Blight's typed one agree on
    every fact the rider is: its reach, rider, narrowing and target."""
    parked, _ = _halves(name, "damage")
    typed, _ = _halves("Bile Blight", "shrink")
    fields = ("reach", "rider", "narrowed", "targeted", "whose", "types")
    assert {f: getattr(parked, f) for f in fields} == {
        f: getattr(typed, f) for f in fields
    }


def test_bile_blight_is_unchanged():
    """The typed form: "Target creature and all other creatures with the same
    name as that creature get -3/-3": a targeted -3/-3 and a same-name rider
    of -3/-3, as before."""
    swept, one = _halves("Bile Blight", "shrink")
    assert (swept.amount, swept.narrowed, swept.rider) == (
        3,
        (SAME_NAME_PREDICATE,),
        RIDER_SAME_NAME,
    )
    assert (one.amount, one.narrowed, one.rider, one.targeted) == (3, (), "", True)


def test_a_parked_damage_sweep_with_no_same_name_is_unchanged():
    """Incite Rebellion's "deals damage to that player and each creature that
    player controls equal to the number of creatures they control": a sweep
    phase parks with no same name keeps no narrowing and no amount (main's
    older recovered damage links read none: the backlog)."""
    swept = [
        link for link in _links("Incite Rebellion", "damage") if link.reach == "all"
    ]
    assert swept
    assert all(not link.narrowed and link.amount is None for link in swept)
    assert not any(link.rider for link in swept)


@pytest.mark.parametrize(
    ("name", "reach", "low", "high"),
    [
        # the same-name sweep: 0.8416 cast x 3 x 1.64 creatures x 0.29 named
        # (the token share, carried: test_links_same_name_share.py) x 0.80
        # with toughness 4 or less = 0.9606 (before the hold's level; repinned after slice H)
        ("Homing Lightning", "all", 0.680, 0.724),  # repinned: hold's level (slice H)
        # Bile Blight by the same arithmetic: 0.86717 x 4.92 x 0.29 x 0.62
        ("Bile Blight", "all", 0.585, 0.625),  # repinned: hold's level (slice H)
        # Izzet Staticaster: its 1-damage rider (0.296) is under its targeted
        # half (0.522), which the number takes
        ("Izzet Staticaster", "one", 0.378, 0.416),  # repinned: hold's level (slice H)
    ],
)
def test_the_number_counts_the_built_links(name, reach, low, high):
    """The Commander removal number of opposing creatures is the better of the
    card's own built links within its one ability (the targeted creature
    counted once, as Bile Blight's is), inside a range around the hand
    value."""
    card = test_card(name)
    total, best = impact(card, COMMANDER, "theirs")
    built = counted_links(card, share=side_share("theirs"))
    assert best in built
    assert best.reach == reach
    assert total == max(
        card_link_impact(card, link, COMMANDER, "theirs") for link in built
    )
    assert low <= total <= high
