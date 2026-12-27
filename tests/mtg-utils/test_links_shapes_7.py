"""Shapes a judged sample found read wrongly, the third list, each mended in its shared
function.

Each range stands round a figure worked by hand from limited's pinned inputs (the casts a
seen copy makes by mana value, the stay, the counted shares), about a tenth either way.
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
        # HOW MUCH IS NO WORD ON HOW OFTEN: a counted amount comes at every use.
        # .73 casts of a five-drop, a counter more each turn out: 1 + 2 x .52 + 3 x .30
        # + ... = 4.9 cards a cast, .95 delivered; the life lost beside is the same count
        ("Savanti Romero, Time's Exile", "card draw", "yours", 3.0, 3.75),
        ("Savanti Romero, Time's Exile", "life", "yours", -3.75, -3.0),
        # ... the card types among the spells cast this turn: a creature on .65 of the
        # turns, another type on .4 to .7: 1.1 to 1.4 at each of 1.9 end steps x .95
        ("April O'Neil, Hacktivist", "card draw", "yours", 1.6, 3.0),
        # 1.48 upkeeps x .42 (their hand the larger of two) x .95 x .70 Clues cracked
        ("Wojek Investigator", "card draw", "yours", 0.35, 0.45),
        # 2.27 end steps x about .45 (an opponent has lost life) x .95 x .70
        ("Teysa, Opulent Oligarch", "card draw", "yours", 0.60, 0.78),
        # a count that is nearly always none: .05 to .09 permanents sacrificed a turn,
        # .05 Goblins arrived, never a kill of any size once a game
        ("Pyre-Sledge Arsonist", "removal", "theirs", 0.0, 0.03),
        ("Pyre-Sledge Arsonist", "life", "aimed", 0.02, 0.06),
        ("Hobgoblin Bandit Lord", "removal", "theirs", 0.0, 0.03),
        # "THAT MUCH" of its own combat damage is its power, 5: .72 turns x .315 hits x a
        # creature there of toughness 5 or less, .87 of turns 7 to 10 (ONE read .10)
        ("Mordant Dragon", "removal", "theirs", 0.18, 0.22),
        # THE LOYALTY COUNTERS ON ITSELF are its printed five: .69 casts and 1.27 turns
        # out, a third of them, x .87 (ONE read .27)
        ("Comet, Stellar Pup", "removal", "theirs", 0.51, 0.62),
        # near misses. A kill made ONCE stays one of any size (G727) ...
        ("Galvanic Bombardment", "removal", "theirs", 0.65, 0.79),
        # ... "that many plus one" is one past what was put away: .763 x .95, and the 1.6
        # cards put away and drawn again are a look, a quarter each: .3 more ...
        ("Valakut Awakening // Valakut Stoneforge", "card draw", "yours", 0.93, 1.13),
        # ... a count of deaths another mode of the card feeds has no size, for that mode
        # is a choice (G795 (4)); a creature destroyed just before is ONE: .653 x .95 ...
        ("Season of Loss", "card draw", "yours", 0, 0),
        ("Deadly Embrace", "card draw", "yours", 0.56, 0.68),
        # THE KIND A RETURN WAITS FOR: a two-drop is out about three turns from turn 5
        # on, a Dragon comes on .05 to .085 of them, the first alone: .15 and .125 Dragons
        # over their stay, .13 and .105 of them a first one; twice as many in TDM
        ("Roiling Dragonstorm", "removal", "yours: back in hand", 0.21, 0.265),
        ("Teeming Dragonstorm", "removal", "yours: back in hand", 0.17, 0.215),
        # A TAKE OF SO SMALL A ONE asks that it is there: .128 of theirs, one on .23 of
        # boards, over .89 with any: a plain take's .725 x .26
        ("Archmage's Charm", "creatures taken", "theirs: taken", 0.16, 0.21),
        # power 1 or less: .22 of theirs, .766 x .49
        ("Vodalian Mindsinger", "creatures taken", "theirs: taken", 0.33, 0.42),
        # near miss: mana value 3 or less is nearly always there
        ("Rangers of Ithilien", "creatures taken", "theirs: taken", 0.54, 0.66),
        # A LIFELINK GIVEN TO ONE KIND: .52 casts of a sorcery that pumps all (its own
        # counted row since G751; .72 of a trick before) x 4.2 power, the 2 it gives
        # beside the creature's own 2.2 (ruling G794; 2.2 alone before), x the .1 of the
        # creatures that are Warriors where Warriors are printed, x .7 that hit, x the
        # 1.7 creatures that attack together
        ("Rush of Battle", "boosts", "yours, a trick's lifelink", 0.25, 0.29),
    ],
)
def test_the_mended_readings(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high
