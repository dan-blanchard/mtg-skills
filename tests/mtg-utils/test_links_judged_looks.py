"""The judged sample's looks: how many cards of a KIND a look, a permission or a return
really reaches, by what a deck of the card's own sets holds of the kind.

Each range stands round the sum its comment shows, worked from limited's pinned inputs,
about a tenth either way. The sums were written beside the code's figures, not before
them: they say what each figure is made of, and are no blind check of it. Those marked
BY HAND FIRST were written down before the code was changed or asked.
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
        # creature spells, .59 of the 1.14 a card of three mana reads for any card, and
        # .7 of those of the chosen type: .47, never above all of them (.67)
        ("Realmwalker", 0.43, 0.52),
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
        # by hand first: four milled, .036 of a deck its own set's Elves (.0617 of the
        # nonland cards): .143 at .63 to .70 uses, .09 to .10
        ("Cantankerous Keepers", "card draw", "yours", 0.08, 0.11),
        # by hand first: eight cards of which .371 are creatures, 3.0 with teamwork (at
        # three to six times in ten) and .986 without, at .66 of its casts: 1.05 to 1.45
        ("Earth's Mightiest Heroes", "arrivals", "yours creature", 1.0, 1.5),
        # by hand first: 1.75 creature cards a look, at 1.31 uses a seen copy: 2.3
        ("Garruk, Caller of Beasts", "card draw", "yours", 2.05, 2.5),
        # by hand first: one of six is a creature card at .94 of the .093 uses, and of
        # mana value 6 or less, for six lands paid it, .97 of them: .085
        ("Loot, Exuberant Explorer", "arrivals", "yours creature", 0.077, 0.094),
        # one of six cards that is a creature of mana value 3 or less, .78, and a second
        # one, .40, at .7 casts
        ("Collected Company", "arrivals", "yours creature", 0.75, 0.90),
        # by hand first: five looked at, creatures .287, lands .42: of the two it takes
        # one is the land, so .87 creature cards go to the hand; the 1.86 further cards
        # that fit and stay behind are a quarter each, once: 1.33 at .70 (.74 casts, .95
        # delivered), .94
        ("Zimone's Experiment", "card draw", "yours", 0.84, 1.03),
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
        # by hand first: small creatures die first. A creature card lies there at .739 of
        # its casts by turn, one of mana value 3 or less at .660 (the graveyard's own
        # count): .893 of the .655 for any creature card, .585
        ("Midnight Scavengers", 0.53, 0.65),
        # the same, .896 of .338: .30
        ("Savior of the Small", 0.285, 0.335),
        # by hand first: a nonland permanent card at .687, one of mana value 2 or less at
        # .485 (creature cards by the count, .45 of the others): .705 of .700, .49
        ("Wayspeaker Bodyguard", 0.44, 0.56),
        # by hand first: a permanent card of 3 or less, a land always: .92 of .563, .52
        ("Shepherd of the Clouds", 0.47, 0.60),
        # by hand first: at .71 of its casts a creature card .834, a Mount .164, a Vehicle
        # .114, one with no abilities .08 (.044 of the two that lie there): .86
        ("Rise from the Wreck", 0.77, 0.95),
        # Rats .01 of a deck, .03 of the creature cards there
        ("Ashcoat of the Shadow Swarm", 0.02, 0.06),
        # by hand first: what a card must not be is taken off the kind. A God is .003 of
        # the cards of its set's decks: .033 / .7, the figure at the condition value
        ("Heliod, the Radiant Dawn", 0.042, 0.052),
        # .94 of any cards are not legendary, of a pile that nearly always holds one
        ("Shigeki, Jukai Visionary", 1.35, 1.60),
        # any permanent card there, .74, for hardly one is a Doctor
        ('Dr. Leonard "Bones" McCoy', 0.67, 0.80),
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
        # by hand first: it is cast at a spell aimed at what is yours, .394 times a copy
        # in the logs, .95 delivered: .37, and draws where that one can't be countered
        ("Hindering Light", "card draw", "yours", 0.335, 0.41),
        ("Keep Safe", "card draw", "yours", 0.335, 0.41),
        # +2/+1 as often as a card of its set's decks is a Hero, .163 for .05: .229
        # uses, half a round of .69 points each
        ("Daredevil, Man Without Fear", "boosts", "yours", 0.072, 0.09),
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
