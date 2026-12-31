"""A trigger on your casts reads them in the asking card's own sets (ruling G770 (7)),
and the readers the judged sample's review found without a test have one.

Each range stands round a figure worked by hand from limited's pinned inputs, about a
tenth either way.
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, Board
from mtg_utils._analysis.value_readout import card_readout


def figure(name: str, family: str, part: str, board: Board = LIMITED) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # repartee, aimed spells of yours: SOS casts instants and sorceries 1.75 times
        # as often as the average set, over .41 and .46 as joined
        (
            "Rehearsed Debater",
            "boosts",
            "yours",
            0.163,
            0.195,
        ),  # the step on the same creature, 2026-12-25
        ("Melancholic Poet", "life", "yours", 0.74, 0.89),
        ("Informed Inkwright", "creature tokens' bodies", "yours", 5.0, 6.0),
        # prowess: KTK casts fewer noncreature spells, 1.16 joined x .8; its lifelink is
        # life beside the points (ruling G808 (3))
        (
            "Seeker of the Way",
            "boosts",
            "yours",
            0.26,
            0.32,
        ),  # the step on the same creature, 2026-12-25
        # "if four or more mana was spent": FIN's casts of 4 or more are .37 to .42 of
        # its casts on turns 4 to 8 for .32 to .37 joined, over .43 counters
        ("Blazing Bomb", "boosts", "counters placed", 0.46, 0.53),
        # it waits for your next instant or sorcery: .175 joined x 1.29 in FIN
        ("Ether", "effect events", "CopySpell: yours", 0.205, 0.25),
    ],
)
def test_a_cast_trigger_reads_the_casts_of_its_own_sets(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # "Whenever this creature attacks while you control a creature with power 4 or
        # greater": the life it gains waits for that creature, .24 and not the 1.09 of
        # every attack
        ("Ravening Warg", LIMITED, 0.21, 0.27),
        ("Ravening Warg", BRAWL, 0.35, 0.45),
        # "attacks alone": .90 and not 1.58
        ("Reaper's Talisman", LIMITED, 0.81, 0.99),
        ("Reaper's Talisman", BRAWL, 0.63, 0.78),
    ],
)
# invariant: the branch did this; no test of it did
def test_life_reads_the_condition_beside_the_triggers_event(
    name: str, board: Board, low: float, high: float
) -> None:
    assert low <= figure(name, "life", "yours", board) <= high


# invariant: the branch did this; no test of it did
def test_a_counter_reads_the_opposing_casts_of_its_own_sets() -> None:
    # EOE's opponents cast twice the artifacts and enchantments of the average set
    # (.36 of their casts for .18): .183, and .10 as joined
    assert 0.165 <= figure("Annul", "counterspells", "measured") <= 0.20


@pytest.mark.parametrize(
    ("name", "family", "low", "high"),
    [
        # exactly one creature attacks on .31 to .36 of your turns 3 to 9, each turn
        # over its 2.2 turns out, not one attack at .70 of the card's own
        ("HYDRA Infiltration", "life", 0.60, 0.74),
        ("Agent 13, Sharon Carter", "card draw", 0.43, 0.55),
        # five attackers on .004 to .03 of turns, either player's: not .70 of an attack
        ("Aurelia, the Law Above", "life", 0.11, 0.15),
        # three on .07 to .11
        ("Aurelia, the Law Above", "card draw", 0.26, 0.34),
    ],
)
def test_an_attack_of_so_many_is_read_each_turn_at_its_count(
    name: str, family: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, "yours") <= high
