"""Lines a number found and gave no size, mended by the reason it gave: how large one
use of a line is (``own_counts.size_of_a_use``), a Vehicle's or a Spacecraft's own body, a
copy that may take more than a creature, what a cost gave up. Each range is worked by
hand: a copy's uses in the logs times the size of one."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import boost_impact, draw_impact, families
from mtg_utils._analysis.links.impact import BOARDS, COMMANDER
from mtg_utils._analysis.value_readout import card_readout

#: Limited as the sheet reads it: with the cards' own counts.
LIMITED = BOARDS["limited"]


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
        # HOW LARGE ONE USE IS. .72 arrivals a copy x 1.73 cards
        ("Keruga, the Macrosage", "card draw", "yours", 1.0, 1.4),
        # .40 third chapters x 3.8 creature cards buried
        ("One Ring to Rule Them All", "life", "theirs", 1.2, 1.8),
        # "discard any number, then draw that many": .51 x 1.32 cards changed, a quarter
        # of a card each
        ("The Elder Dragon War", "card draw", "yours", 0.12, 0.2),
        # 1.97 upkeeps x 1.62 life
        ("The One Ring", "life", "yours", -3.6, -2.7),
        # 2.21 uses x .46 cards, "if you do" in the .46 already
        ("Tymna the Weaver", "card draw", "yours", 0.85, 1.1),
        # "you lose that much life": 1.67 uses x its own power of 2
        ("Cecil, Dark Knight // Cecil, Redeemed Paladin", "life", "yours", -3.6, -2.8),
        # .68 casts x .31 to .46 that drew in the logs; the one condition value said .45
        ("Lethal Throwdown", "card draw", "yours", 0.2, 0.32),
        # "{T}: Add {U}{U}. Spend this mana only on an instant or sorcery spell or a
        # kicked spell": a use where Vodalian Arcanist's has one, .19
        ("Volshe Tideturner", "mana", "had a use", 0.16, 0.22),
        # "+2/+0" of a Spacecraft, on the turns it is a creature alone
        ("Debris Field Crusher", "boosts", "yours", 0.03, 0.3),
        # a copy of any nonland permanent: a creature where there is one
        ("Clever Impersonator", "creature body", "yours", 4.5, 7.2),
        # "Artifacts your opponents control enter tapped": .03 to .09 a turn come, over
        # the two to five turns it is out
        ("Dauntless Dismantler", "taps", "theirs: entered tapped", 0.08, 0.22),
        # "If the sacrificed permanent was a Vehicle, draw a card": .759 casts x the
        # .24 cards a cast that its own log drew, x .95
        ("Hellish Sideswipe", "card draw", "yours", 0.16, 0.19),
        # "draw three cards instead" if the creature given up was legendary, asked of
        # the board: its log draws 1.55 to 1.60
        ("Nasty End", "card draw", "yours", 1.45, 1.62),
        # the creature is given up on every cast, whichever arm it buys: the two arms
        # share the price (.782 casts x the creature given)
        ("Nasty End", "removal", "yours: paid", 0.6, 0.75),
        # .481 casts x 3.45 cards, the casts on the opponent's turn among them
        ("New Way Forward", "card draw", "yours", 1.45, 1.75),
        # a copy of "an artifact or creature": both arms of the "or"
        ("Waxen Shapethief", "creature body", "yours", 3.2, 4.0),
        # its counters move on by their own line: the line that places them holds none
        ("Explorer's Cache", "effect events", "MoveCounters: yours", 2.5, 3.2),
        # a Vehicle's counter on itself counts only on the turns it is crewed
        ("Boommobile", "boosts", "yours", 0.92, 1.04),
        # "Draw seven cards" never happens while it is out (CR 614.6): the return's
        # .56 uses x 3.41 cards alone
        ("Asmodeus the Archfiend", "card draw", "yours", 1.7, 1.95),
        # "you may pay X life ... If you do": 2.21 uses x .47 life x .95, asked once
        ("Tymna the Weaver", "life", "yours", -1.1, -0.9),
        # "draw a number of cards equal to the amount of {E} paid this way": phase's own
        # words for "that many" since v0.155.0 (it was X), which nobody here reads as X
        ("Wheel of Potential", "card draw", "yours", 0, 0),
        # "Then if your life total is ...": on .195 of 1.67 uses a copy
        (
            "Cecil, Dark Knight // Cecil, Redeemed Paladin",
            "effect events",
            "SetTapState/Untap: yours",
            0.28,
            0.38,
        ),
        # "If a creature you controlled was destroyed this way, put two counters": on
        # .168 of its arrivals
        ("Demonic Junker", "boosts", "yours", 0.15, 0.3),
        # ... of its .65 to .7 arrivals, two counters each time
        ("Demonic Junker", "boosts", "counters placed", 0.17, 0.27),
    ],
)
# invariant: the Junker's counters stood right before their row was asked for
def test_an_unsized_line_has_its_size(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high


def test_a_counted_size_is_limiteds_own() -> None:
    """The logs are of limited games: on another board the line keeps its word."""
    card = testkit.test_card("Keruga, the Macrosage")
    (family,) = [one for one in families.FAMILIES if one.name == "draw"]
    (link,) = family.built(card, "yours")
    assert not family.why(card, link, LIMITED)
    assert family.why(card, link, COMMANDER) == draw_impact.MAY_BE_NONE


# invariant: the line was closed with its word before this slice
def test_counters_that_move_on_are_closed_on_the_line_that_places_them() -> None:
    """Explorer's Cache is no creature: its counters are worth what the line that moves
    them hands on, so the line that places them holds none, with that word."""
    read = card_readout(testkit.test_card("Explorer's Cache"), LIMITED)
    (boosts,) = [one for one in read.families if one.family == "boosts"]
    assert boosts.left == (boost_impact.HANDED_ON,)
