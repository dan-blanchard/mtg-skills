"""The judged sample's looks: how many cards of a KIND a look, a permission or a return
really reaches, by what a deck of the card's own sets holds of the kind.

Each range stands round the sum its comment shows, worked from limited's pinned inputs,
about a tenth either way. The sums were written beside the code's figures, not before
them: they say what each figure is made of, and are no blind check of it.
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links.impact import LIMITED, Board
from mtg_utils._analysis.links.learned import learned_lines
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
    ("name", "low", "high"),
    [
        # the stated half a card a turn out (1.56, .97, .97, .82, 1.14 for any card)
        # times the kind's part of the deck's spells: creatures of power 2 or less .34
        ("Assemble the Players", 0.48, 0.59),
        # Allies .31 of TLA's
        ("Hakoda, Selfless Commander", 0.27, 0.33),
        # instants and sorceries .27 of WOE's
        ("Johann, Apprentice Sorcerer", 0.24, 0.30),
        # artifacts .30
        ("Mm'menon, the Right Hand", 0.22, 0.27),
        # creatures that fly .09 (what flashes, nobody counts: low)
        ("Errant and Giada", 0.08, 0.12),
        # lands, .425 of the deck over its .575 spells
        ("Ka-Zar of the Savage Land", 0.55, 0.67),
        # lands, and Mutants, Ninjas or Turtles, one Or inside another: as good as any
        ("Mikey & Don, Party Planners", 0.88, 1.03),
        # the Dinosaurs of your own that come to your graveyard while it is out, .86
        # creature and other permanent cards x .13 of them x .75 played
        ("Intrepid Paleontologist", 0.07, 0.10),
    ],
)
def test_a_permission_for_a_kind_is_as_good_as_the_kind_is_many(
    name: str, low: float, high: float
) -> None:
    assert low <= figure(name, "card draw", "yours") <= high


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # five cards, creatures .343 of a deck, at its .50 casts a seen copy: 1.7 x .50
        ("Genesis Ultimatum", "arrivals", "yours creature", 0.77, 0.95),
        # what is no permanent goes to the hand: 5 x .158 x .50
        ("Genesis Ultimatum", "card draw", "yours", 0.36, 0.44),
        # four milled, .027 of a deck its set's Elves: .11 at .6 uses
        ("Cantankerous Keepers", "card draw", "yours", 0.055, 0.075),
        # one of six cards that is a creature of mana value 3 or less, .78, and a second
        # one, .40, at .7 casts
        ("Collected Company", "arrivals", "yours creature", 0.75, 0.90),
        # five looked at, creatures .285, lands .48: up to two creatures go to the hand,
        # 1.25; the 1.86 further cards that fit and stay behind are a quarter each, once:
        # 1.72 at .70 (.74 casts, .95 delivered)
        ("Zimone's Experiment", "card draw", "yours", 1.08, 1.32),
    ],
)
def test_a_look_that_takes_every_card_of_a_kind_takes_as_many_as_are_there(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # as many as your lands, 5.1 at its casts, less the one or two taken (1.4): 3.7
        # left, a quarter each, .69 at .74, beside the 1.02 it takes
        ("Consult the Star Charts", 1.55, 1.88),
        # one card an upkeep, 2.1 of them: taken .345, or left (.655), a quarter of one
        ("Cabaretti Ascendancy", 0.93, 1.13),
        # twice your lands, about ten, less one: 9.2 x .25 = 2.3 beside the one, at .74
        ("Pillage the Bog", 2.2, 2.7),
    ],
)
def test_the_cards_a_look_leaves_are_those_it_does_not_take(
    name: str, low: float, high: float
) -> None:
    assert low <= figure(name, "card draw", "yours") <= high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # a creature card is there at .926 of such casts, so 2.6 of them: of mana value
        # 3 or less two in three, .81 of the casts, at .71 of them made
        ("Midnight Scavengers", 0.52, 0.63),
        # Rats .01 of a deck, .03 of the creature cards there
        ("Ashcoat of the Shadow Swarm", 0.02, 0.06),
        # a term nobody counts ("that has an Adventure"): .7 of any card's
        ("Edgewall Inn", 0.14, 0.17),
    ],
)
def test_a_return_reads_the_whole_kind_it_names(
    name: str, low: float, high: float
) -> None:
    assert low <= figure(name, "card draw", "yours") <= high


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # behind on lands as counted by turn, .19, and a second search at three in ten
        ("Claim Jumper", "mana", "had a use", 0.22, 0.28),
        # drawn as often as it counters, .136 of the .74 casts of a spell of its cost
        ("Hindering Light", "card draw", "yours", 0.09, 0.12),
        # +2/+1 as often as a card of its set's decks is a Hero, .163 for .05
        ("Daredevil, Man Without Fear", "boosts", "yours", 0.17, 0.26),
    ],
)
def test_a_line_reads_the_chance_its_own_condition_has(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high


# invariant: what a counter's own share must not touch, and a look the kinds do not read
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # its counter has no figure (the spell is cast again), the draw is made: .74
        ("Remand", "card draw", "yours", 0.67, 0.82),
        # the conjured card is the other mode's: .71 at its casts, .04 the drafted one
        ("Bind to Secrecy", "card draw", "yours", 0.65, 0.82),
        # one of the six is put, each time it attacks beside another creature
        ("Arthur, Marigold Knight", "arrivals", "yours creature", 0.41, 0.51),
        # a total mana value of 4 is read as one card, .977 of its .41 deaths, .82 of the
        # nonland permanents creatures
        ("Ao, the Dawn Sky", "arrivals", "yours creature", 0.30, 0.38),
    ],
)
def test_a_line_whose_chance_nobody_counts_is_read_as_it_was(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "arrives", "never"),
    [
        # FINAL FANTASY's Sagas are creatures as well
        ("Rydia, Summoner of Mist", "yours creature", "yours noncreature"),
        # the creature that died comes back as a Forest
        ("Yedora, Grave Gardener", "yours noncreature", "yours creature"),
    ],
)
def test_an_arrival_is_of_the_kind_the_object_is_as_it_stands_there(
    name: str, arrives: str, never: str
) -> None:
    assert figure(name, "arrivals", arrives) > 0
    assert figure(name, "arrivals", never) == 0


@pytest.mark.parametrize("name", ["Oltec Matterweaver"])
def test_a_copy_of_the_creature_token_a_card_makes_is_a_body(name: str) -> None:
    assert figure(name, "effect events", "CopyTokenOf/noncreature: yours") == 0
    assert figure(name, "creature tokens' bodies", "yours") > 0


@pytest.mark.parametrize("name", ["Quicksilver, Brash Blur"])
def test_a_creature_that_begins_in_play_is_no_other_card_put_there(name: str) -> None:
    lines = {line.kind for line in learned_lines(testkit.test_card(name), LIMITED)}
    assert "begins in play" in lines
    assert "put into play" not in lines
