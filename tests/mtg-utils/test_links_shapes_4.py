"""More shapes a judged sample found read wrongly, each mended in its shared function.

Each range stands round a figure worked by hand from limited's pinned inputs (the casts a
seen copy makes by mana value, the stay, ``event_rates`` / ``graveyard_levels``, the
counted shares), about a tenth either way.
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.value_readout import card_readout, option_readouts
from mtg_utils._proof_kit import coverage as cv

WARP = "second cast (warp): "


def figure(name: str, family: str, part: str) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), LIMITED).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # WARP: one full stay, the card's own; the warped cast's body is there one turn
        # and neither attacks nor blocks
        ("Starbreach Whale", "creature body", "yours", 12.3, 15.1),
        ("Starbreach Whale", "second cast", WARP + "creature body: yours", 0.0, 0.0),
        # its enters trigger comes twice: .56 casts, .25 of a copy cast again
        ("Starbreach Whale", "second cast", WARP + "card draw: yours", 0.11, 0.13),
        # with haste it attacks on that turn: .25 x .5 attacks, 4 damage, a flier
        (
            "Nova Hellkite",
            "second cast",
            WARP + "creature body: arrival attack (one opponent)",
            0.65,
            0.72,
        ),
        # "leaves the battlefield": its exile, once a cast again (.25), a card of .95
        ("Anticausal Vestige", "second cast", WARP + "card draw: yours", 0.22, 0.25),
        # what it exiles until it leaves is back at that end step, one block missed, and
        # a token never: .376 warped casts x .235 of a creature = .09
        ("All-Fates Stalker", "second cast", WARP + "removal: theirs", 0.07, 0.11),
        # AN AURA put back from the graveyard is no Equipment: its cast's stock (that of
        # an Embrace without vigilance), .18 returns more, .7 for "power 1 or less"
        (
            "Eagle's Rescue",
            "boosts",
            "yours",
            4.09,
            5.02,
        ),  # the step on the same creature, 2026-12-25
        # .18 returns x 4 mana x the .4 of it that had another use
        ("Eagle's Rescue", "boosts", "equips", -0.32, -0.24),
        # 2.3 the cast, .355 returns x 3.4 the stock at turn 7
        ("Gryff's Boon", "boosts", "yours", 3.2, 3.9),
        # A CARD'S OWN TOKEN under its own static: .806 made on turn 4 or so, a 2/2 as a
        # 3/2 for the turns both are out (3 to 4 of them at .07 to .34 a turn)
        (
            "Corpses of the Lost",
            "boosts",
            "yours",
            0.389,
            0.583,
        ),  # the step on the same creature, 2026-12-25
        # .806 cast x the condition value .7
        ("Corpses of the Lost", "removal", "yours: back in hand", 0.53, 0.60),
        # its 2/2 Zombie Rogues (which do not fly) as 3/3s with menace
        (
            "Gisa, the Hellraiser",
            "boosts",
            "yours",
            0.886,
            1.33,
        ),  # the step on the same creature, 2026-12-25
        # back tapped AND ATTACKING: the attack for the block, two halves of a round; a
        # 2/2's average turns from its return on, .079 of them (its own count)
        (
            "Phoenix Chick",
            "arrivals",
            "yours, the arrivals' presence",
            0.67,
            0.83,
        ),
        # A LOSS THE EFFECT FORCES: .64 casts of the {R} half x .8 one there to be bitten;
        # the creature half gives none up, and the two halves add
        (
            "Callous Sell-Sword // Burn Together",
            "removal",
            "yours",
            0.45,
            0.62,
        ),
        ("Self-Destruct", "removal", "yours", 0.65, 0.8),
        # A TRICK'S LIFELINK: .74 casts x .7 whose creature deals damage x power 2.2 + 3
        ("Grotesque Mutation", "boosts", "yours, a trick's lifelink", 2.2, 3.2),
        # the same with no raise of the turn's own, but its +1/+1 counter: x 3.2
        ("Take Up the Shield", "boosts", "yours, a trick's lifelink", 1.5, 1.85),
        # {T}: ADD ITS POWER in mana: one a turn as a one-mana creature's (Unicorn: .64)
        ("Mona Lisa, Science Geek", "mana", "had a use", 0.55, 0.72),
        # power 2: the second mana of a turn has a use less often
        ("Rainveil Rejuvenator", "mana", "had a use", 0.95, 1.35),
        # A LAND PUT FROM YOUR GRAVEYARD: surveil 1 (.4 a land) or one there before (.1)
        ("Deeproot Wayfinder", "mana", "had a use", 0.45, 0.68),
        # A 0/0 HELD UP BY ITS OWN EQUIPMENT: the whole 1/1 flier or 6/6 trampler
        ("Colossal Dreadmask", "boosts", "yours", 7.0, 9.3),
        (
            "Mandibular Kite",
            "boosts",
            "yours",
            5.96,
            7.84,
        ),  # the step on the same creature, 2026-12-25
        # A WARPED BODY has no second stay: its own body once, from its printed cast
        (
            "Haliya, Guided by Light",
            "second cast",
            "second cast (warp): creature body: yours",
            0,
            0,
        ),
    ],
)
def test_the_mended_readings(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "first", "second"),
    [
        # an Omen is shuffled away as it resolves: the land or the Dragon
        ("Sagu Wildling // Roost Seek", {"creature body", "life"}, {"card draw"}),
        # one half of a split card is cast
        ("Fuss // Bother", {"boosts"}, {"tokens", "creature tokens' bodies"}),
        # the kill or the land, whose entry has no unit of its own
        ("Stump Stomp // Burnwillow Clearing", {"removal"}, {"mana"}),
    ],
)
def test_one_half_of_a_card_is_ever_cast(
    name: str, first: set[str], second: set[str]
) -> None:
    whole, *halves = option_readouts(testkit.test_card(name), LIMITED)
    read = [
        {one.family for one in half.families if any(f.value for f in one.figures)}
        for half in halves
    ]
    assert not any(f.value for one in whole.families for f in one.figures)
    assert first <= read[0]
    assert second <= read[1]
    assert not first & read[1]
    assert {half.option.chosen for half in halves if half.option} == {1}


@pytest.mark.parametrize(
    "name",
    [
        "Rimrock Knight // Boulder Rush",  # an Adventure: both are cast
        "Glassworks // Shattered Yard",  # a Room: both doors
        "Far // Away",  # fuse: both halves
    ],
)
def test_a_card_both_halves_of_which_are_cast_is_no_choice(name: str) -> None:
    (only,) = option_readouts(testkit.test_card(name), LIMITED)
    assert only.option is None


def test_a_copy_of_no_creature_is_no_leave_of_its_own():
    """A noncreature permanent that enters as a copy of an artifact, enchantment or land,
    or becomes one until end of turn, is no copy the leave family answers for: Estrid's
    Invocation's line is opened with its word, never covered by the card's own leaving."""
    row = families.card_row(testkit.test_card("Estrid's Invocation"))
    lines = cv.classify(row)
    assert cv.card_class(lines) != "covered"
