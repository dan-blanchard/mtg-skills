"""The third round's packet effects (the leftovers): counters on a permanent that becomes
a creature, a copy of the card itself, a Saga's lore counters, sizes a graveyard or the
hands give, a price paid beside the cast, a lock its creature pays to leave. Ranges: the
hand figure a tenth or so either way, worked from limited's pinned figures."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import animated
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import lock_impact as lki
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.impact import LIMITED, impact
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.token_bodies import card_token_body_links
from mtg_utils.testkit import test_card

#: One of theirs without abilities for a round; a back's haste as it comes.
ROUND = "GenericEffect/RemoveAllAbilities/a-round: yours"
LOCKED = "theirs: the body locked"
ARRIVAL = "turned over: arrival attack (one opponent)"


def _figure(card: dict, family: str, part: str) -> float:
    every = (*fm.CARD_FAMILIES, *fm.FAMILIES)
    entry = next(f for f in every if f.name == family)
    assert entry.read is not None
    return sum(
        fig.value
        for side in getattr(entry, "sides", ("yours",))
        for fig in entry.read(card, LIMITED, side)
        if fig.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .05 uses of seven mana by a body two turns out, each a 7/7 of 7.1 a round over
        # 1.7 more
        (
            "Tendril of the Mycotyrant",
            "made body",
            "yours",
            0.673,
            0.854,
        ),  # the curve by size, 2026-12-24
        # .78 cast, two more artifacts beside its Clue on .30 of the turns (.13 .24 .33
        # .39 on turns 3 to 6 in the sets that ask), a 4/4 flier worth about 20
        ("Case of the Filched Falcon", "made body", "yours", 4.2, 5.2),
        # its combats at level 3 (the counted curve of a Class's levels: a tenth of the
        # copies after one own turn with the mana, two fifths after three), an artifact
        # there on .4 of them: three quarters of the 5.1 the flat .7 twice gave
        # (a Class stays as counted for a Class: mends-a, x 1.3 to 1.7)
        (
            "Does Machines",
            "made body",
            "yours",
            5.56,
            6.70,
        ),  # the curve by size, 2026-12-24
        # two 3/3 tramplers, .594 x .95 of 5.25 a round over 2.3
        (
            "Gruff Triplets",
            "token body",
            "yours",
            10.7,
            13.2,
        ),  # the curve by size, 2026-12-24
        # its copy as it dies: .59 x .95 x .5 of a 6/6 trample that comes late
        ("Vaultborn Tyrant", "token body", "yours", 3.1, 4.0),
        # .781 x .95 x a Saga on .045 to .10 of the turns, once a mode
        (
            "Clash of the Eikons",
            "effect_events",
            "PutCounter/lore: yours",
            0.034,
            0.046,
        ),
        (
            "Clash of the Eikons",
            "effect_events",
            "RemoveCounter/lore: yours",
            0.034,
            0.046,
        ),
        # .84 hits a seen copy x an Incubator on .20 of the turns
        (
            "Attentive Skywarden",
            "effect_events",
            "Transform/other: yours",
            0.135,
            0.187,
        ),
        # five mana from an artifact 2.3 turns out
        ("Improvised Arsenal", "effect_events", "CopyTokenOf/self: yours", 0.25, 0.31),
        # .83 creatures a turn over 1.94 turns, one of a kind at .7, a counter 2.4
        (
            "Torgal, A Fine Hound",
            "boost",
            "yours",
            0.649,  # the step on the same creature, 2026-12-25
            0.869,  # the step on the same creature, 2026-12-25
        ),  # event counted (worked: Dreyleader, Torgal, Wildgrowth)
        # .9 creatures after it x two counters for good
        (
            "Wildgrowth Archaic",
            "boost",
            "yours",
            1.84,
            2.33,
        ),  # the step on the same creature, 2026-12-25
        # its three triggers of 1.94 turns out, attacking .42 of them
        ("Azure Beastbinder", "effect_events", ROUND, 0.73, 0.90),
        # .594 x .95: one of three cards cast free, at the stated .75 of every free
        # cast from outside the hand (the owner's ruling 5: .564 stood without it)
        ("Crabomination", "draw", "yours", 0.38, 0.47),
        # .216 backs a seen copy, an attack .73, four power, .68 unblocked
        ("Invasion of Zendikar", "body", ARRIVAL, 0.37, 0.50),
        # a use on .6 of 2.2 turns out, half a round of a 3/3 (2.1)
        ("Mimic", "made body", "yours", 1.15, 1.70),
        # the same mana two turns later, a 2/2 flier (2.6)
        ("Iron Man Armor", "made body", "yours", 0.85, 1.35),
        # Claustrophobia's lock (6.3), less the third of its turns they pay six on; the
        # one at five mana less four in ten, and it asks a tap to land
        ("Singing Bell Strike", "locks", LOCKED, 3.9, 5.0),
        ("Ringing Strike Mastery", "locks", LOCKED, 3.6, 4.7),
        # .730 x .95: one card
        ("North Wind Avatar", "draw", "yours", 0.62, 0.76),
    ],
)
def test_a_figure_is_the_hand_figure(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(test_card(name), family, part) <= high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .795 x the fifth of its arrivals that have seven mana x a second colour's half
        ("Koya, Death from Above", 0.068, 0.095),
        # no price beside the cast: as it was
        ("Murder", 0.68, 0.77),
    ],
)
def test_creatures_removed(name: str, low: float, high: float) -> None:
    value, _link = impact(test_card(name), LIMITED, "theirs")
    assert low <= value <= high


def test_a_price_beside_the_cast_is_on_the_link() -> None:
    link = card_leave_links(test_card("Koya, Death from Above"), "you")[0]
    assert (link.pays_beside, link.other_colours) == (4, ("B",))


def test_a_removal_with_no_price_beside_has_none_on_the_link() -> None:
    assert not any(
        lk.pays_beside for lk in card_leave_links(test_card("Murder"), "you")
    )


def test_the_counters_are_the_creature_s_size() -> None:
    (link,) = bl.card_made_body_links(test_card("Tendril of the Mycotyrant"))
    assert mb.size(test_card("Tendril of the Mycotyrant"), link) == 14
    (level,) = bl.card_made_body_links(test_card("Does Machines"))
    assert (level.class_level, level.conditional) == (3, False)


def test_a_condition_the_card_always_meets_is_none() -> None:
    (own,) = card_token_body_links(test_card("Gruff Triplets"))
    assert (own.source, own.conditional) == ("itself", False)


def test_the_lock_falls_where_its_creature_pays() -> None:
    # six mana from turn 7 on, spare half the time; Claustrophobia hands it nothing
    assert 0.2 <= lki._freed(test_card("Singing Bell Strike"), LIMITED) <= 0.45
    assert lki._freed(test_card("Claustrophobia"), LIMITED) == 0
    five, six = (
        lki._freed(test_card(n), LIMITED)
        for n in ("Ringing Strike Mastery", "Singing Bell Strike")
    )
    assert five > six


def test_the_wolf_s_trample_adds_to_its_own_power() -> None:
    # +1/+0 and the team's trample, on the attacks beside a creature of power 4: .02 of
    # its turns on turn 3, .19 on turn 6 (Heir of the Wilds' +1/+1 on the same: .09)
    wolf = test_card("Wargling")
    # (.06 with both on himself, as phase has it)
    assert 0.07 <= _figure(wolf, "boost", "yours") <= 0.11


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # 1.93 rounds of a 4/4: the greatest of about two spells in the graveyard (the
        # curve by size, 2026-12-24: 10.58 for 9.53 before its line is read, the hand's
        # 11.6 times the same)
        ("Monstrous War-Leech", 11.55, 14.2),
        # 3.40 rounds of a 2/3: about two types there from turn 5 on
        ("Nethergoyf", 14.8, 16.3),  # the curve by size, 2026-12-24
    ],
)
def test_a_size_the_graveyard_gives(name: str, low: float, high: float) -> None:
    assert low <= animated.presence(test_card(name), LIMITED).value <= high


def test_a_saga_s_counters_that_are_fuel_are_a_step() -> None:
    names = {
        lk.verb
        for lk in card_effect_event_links(test_card("Garnet, Princess of Alexandria"))
    }
    assert "RemoveCounter/lore" not in names


def test_a_base_size_counted_is_no_size_on_the_link() -> None:
    # X plus one, by the X of a spell: no cost of an ability to read it from
    fractal = test_card("Fractalize")
    assert not any(lk.base_set for lk in card_boost_links(fractal))


def test_an_enduring_story_is_counted() -> None:
    # counted on HOB, where three have stood by turns 3 to 8 on .13 .46 .62 .71 .76 .80
    # and the story stays (CR 702.195a): 1.59 of Dáin's 2.77 rounds
    (line,) = learned_lines(test_card("Dáin, Lord of the Iron Hills"), LIMITED)
    assert 1.43 <= (line.amount or 0) <= 1.75


def test_a_spell_aimed_at_a_kind_hardly_any_is() -> None:
    # .52 instants and sorceries cast while it is out, the ladder's seldom (.1) of them:
    # aiming is all the event asks
    copies = _figure(test_card("Fin Fang Foom"), "effect_events", "CopySpell: yours")
    assert 0.046 <= copies <= 0.058


def test_a_vehicle_awake_beside_an_army() -> None:
    # 2.7 turns out, an Army on about .33 of them, half a round of a 5/5 trampler less
    # what it is worth crewed (about 4)
    grond = test_card("Grond, the Gatebreaker")
    how = animated.becomes(grond)
    assert how is not None
    assert 1.4 <= animated._woken(grond, how, LIMITED) <= 2.3


@pytest.mark.parametrize(
    "name",
    [
        "Chrome Mox",
        "Clash of the Eikons",
        "Evolved Sleeper",
        "Jace Reawakened",
        "Kellan Joins Up",
        "Minsc, Beloved Ranger",
        "Ringing Strike Mastery",
        "Ugin's Labyrinth",
        "Unlicensed Hearse",
        "Unravel the Aether",
    ],
)
def test_no_line_is_left_open(name: str) -> None:
    lines = ac.classify(fm.card_row(test_card(name), LIMITED))
    assert not [a.sub for a in lines if a.cls in (ac.E, ac.Z)]
