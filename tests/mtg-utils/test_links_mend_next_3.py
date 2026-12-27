"""The mends an independent review found in the next line: a count a card feeds itself,
a sacrifice that asks a second thing, a back face nobody's turning reads.

Each range stands round a figure worked by hand from the printed words and limited's
pinned inputs.
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.value_readout import card_readout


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
        # A COUNT ITS OWN CARD FEEDS IS ONE AT LEAST. One damage kills the .27 of
        # creatures of toughness 1; a two-drop is cast .7 to .9 and pings about once
        ("Falkenrath Exterminator", "removal", "theirs", 0.15, 0.25),
        # devour: one damage as it attacks, a six-drop seldom out to do it
        ("Preyseizer Dragon", "removal", "theirs", 0.09, 0.18),
        # amplify: one damage, a tap ability of a seven-drop and a four-drop
        ("Kilnmouth Dragon", "removal", "theirs", 0.09, 0.18),
        ("Daru Stinger", "removal", "theirs", 0.10, 0.20),
        # his counter, then that much damage: .2 fights while he is out, 1.2 damage each
        # (LOW: a spell's damage to him; .44 with it)
        ("Red Hulk", "life", "aimed", 0.21, 0.45),
        # his own mill fills the graveyards he counts: one card as he dies, .74 casts
        # x about .7 that die
        ("The Master of Lake-town", "card draw", "yours", 0.42, 0.57),
        # near miss: +2/+0 for each graveyard of seven, and three cards milled a
        # trigger: 2.6 cards in all fill no graveyard. The average deck's count is
        # .27 over his turns, .44 with his own cards in it: two more power a turn .3 to .4 points
        # in all
        ("Master's Councillors", "boosts", "yours", 0.28, 0.38),
        # near miss: names instant and sorcery cards in your graveyard and mills
        # nothing: the average deck's count, as before
        ("Gandalf's Sanction", "removal", "theirs", 0.65, 0.80),
    ],
)
def test_a_count_a_card_feeds_itself(name, family, part, low, high):
    assert low <= figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # "Sacrifice Mount Doom and a legendary artifact": 94 uses of 2,964 copies seen
        # (.032), each leaving two of theirs: about .05 kills, land and artifact .032
        ("Mount Doom", "removal", "theirs", 0.04, 0.065),
        ("Mount Doom", "removal", "yours: paid land", 0.028, 0.036),
        ("Mount Doom", "removal", "yours: paid artifact", 0.028, 0.036),
        # near miss: its second permanent is a creature, which the price finds; the
        # cell of its mana, 5 and more: .352 of the copies seen, under .7 of them
        ("Great Hall of Starnheim", "removal", "yours: paid land", 0.2, 0.36),
    ],
)
def test_a_second_thing_given_up_with_the_land(name, family, part, low, high):
    assert low <= figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # A BACK WHOSE TURNING NOBODY READS TAKES NO COUNT: "{3}{U}, only with seven
        # cards in hand". The front's draw alone, .7 casts x about .55 cards
        # (MOM casts .73 of the average deck's noncreature spells)
        ("Jin-Gitaxias // The Great Synthesis", "card draw", "yours", 0.295, 0.36),
        # her back draws nothing and mills nothing; the front's own edict stays
        ("Sheoldred // The True Scriptures", "card draw", "yours", 0.0, 0.0),
        ("Sheoldred // The True Scriptures", "mill", "theirs", 0.0, 0.0),
        ("Sheoldred // The True Scriptures", "removal", "theirs", 0.55, 0.75),
        # near misses: a turning that is counted keeps its back's lines
        ("Fable of the Mirror-Breaker // Reflection of Kiki-Jiki", "tokens",
         "turned over: yours", 0.14, 0.2),
        ("Invasion of Tolvada // The Broken Sky", "boosts", "turned over: yours",
         2.4, 2.8),
    ],
)  # fmt: skip
def test_a_back_nobody_turns_takes_no_count(name, family, part, low, high):
    assert low <= figure(name, family, part) <= high


# invariant: a mutation survived these two lines of the base's code
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # threshold: "Activate only if there are seven or more cards in your graveyard".
        # The .355 the land's curve gives up, at the counted share of its turns with
        # seven cards there (the general .7 until 2026-12-26)
        ("Barbarian Ring", "removal", "yours: paid land", 0.14, 0.19),
        # the .92 of its casts with a creature to copy at your average creature's 7.1,
        # and its own 2/2's 5.4 on the .08 with none (without that share: 6.6)
        (
            "Visage Bandit",
            "creature body",
            "yours",
            7.57,
            7.96,
        ),  # the curve by size, 2026-12-24
    ],
)
def test_what_two_mutations_left_unheld(name, family, part, low, high):
    assert low <= figure(name, family, part) <= high
