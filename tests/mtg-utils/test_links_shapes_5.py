"""The fifth round of shapes a judged sample found read wrongly, each mended in its
shared function.

Each range stands round a figure worked by hand from limited's pinned inputs (the casts a
seen copy makes by kind and mana value, the stay, the counted shares), about a tenth
either way.
"""

from __future__ import annotations

import hashlib
from importlib import resources

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import card_kinds, faces
from mtg_utils._analysis.links.impact import LIMITED, bodies, printed_value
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
        # THE ADVENTURE OF A LAND at three mana is cast on .347 of the copies seen (the
        # land is played from .78): x .95, two cards, .7 for the sacrifice = .46; what
        # it gives up is on the same casts
        (
            "Midgar, City of Mako // Reactor Raid",
            "card draw",
            "yours",
            0.414,
            0.509,
        ),  # from the code
        # two Rats at three mana (the creature costs two): .514 x 2
        ("Ratcatcher Trainee // Pest Problem", "tokens", "yours", 0.92, 1.13),
        # HOW MUCH OF A KIND A DECK HOLDS, in the sets that play the asking card:
        # .254 of Bloomburrow's nonland cards are what it looks for, .146 of a deck: one
        # among six on .61, the rest passed over a quarter each, .07; .355 uses of a land
        # given up for two mana (shapes-lands) x .95 x .68 = .23
        ("Lupinflower Village", "card draw", "yours", 0.20, 0.25),
        # .215 of its set's cards for .097 over all
        ("Staunch Crewmate", "card draw", "yours", 0.51, 0.63),
        # .305 for .163
        ("Master Piandao", "card draw", "yours", 0.29, 0.36),
        # .175 for .163: within a tenth, the pooled share stands
        ("Avengers Tower", "card draw", "yours", 0.18, 0.195),
        # A PRICE BUYS ONLY WHAT WAITS ON IT: .78 casts x .7 for "if you do" (the pump
        # comes either way, the smaller one without it)
        ("Pippin's Bravery", "removal", "yours: paid token", 0.49, 0.60),
        # as often as the draw it pays for, once a game (.8), never at every draw step
        # its first line skips
        ("Necrodominance", "life", "yours", -1.8, -1.4),
        # -0/-X, X ITS OWN POWER: three toughness, no kill of any size
        (
            "Herbology Instructor // Malady Invoker",
            "removal",
            "turned over: theirs",
            0.14,  # its own share of turning over: .611 turns for the pooled .513
            0.172,
        ),
        # fourteen Treasures as Smaug dies: .44 Smaugs, .78 of them gone in time; and the
        # land of chapter II, a turn after the Saga comes
        ("There and Back Again", "mana", "made", 3.8, 4.55),
        # A CREATURE WITH A DEATH TRIGGER leaves more often than its cost's others: a
        # one-drop's .184 x 1.145 (counted: .657 against .574 a cast)
        ("Shambling Ghast", "removal", "theirs", 0.20, 0.24),
        # of fourteen that come at once on turn 8 to 10, .6 to 1.8 find a use: .30 dead
        # Smaugs at about 1, and the land's .28
        ("There and Back Again", "mana", "had a use", 0.48, 0.70),
    ],
)
def test_reads_the_hand_figure(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high


def test_each_half_of_an_adventurer_has_its_own_cost_and_casts() -> None:
    """The permanent's cost holds no X of its spell's (CR 716.4, 721.4), the tuner's
    token count reads the spell's casts, and an Omen's halves add as an Adventure's do."""
    regent = testkit.test_card("Scavenger Regent // Exude Toxin")
    assert printed_value(regent) == 4
    halves = faces.reads(regent, LIMITED)
    assert [printed_value(one.card) for one in halves] == [4, 5]
    assert [one.half for one in halves] == [True, True]
    trainee = testkit.test_card("Ratcatcher Trainee // Pest Problem")
    assert [one.half for one in faces.reads(trainee, LIMITED)] == [True, True]
    assert 0.92 <= bodies(trainee, LIMITED) <= 1.13


def test_the_shares_by_set_are_the_ones_measured() -> None:
    """``impact/judged-mana/by-set/kinds_by_set.py``'s output, over the sets of
    ``card_kinds.json``: ``impact/shapes-5/kinds_by_set.py``'s, for every card, with the
    double-faced share of ``impact/own-slots-1/double_faced_by_set.py`` in each set."""
    raw = resources.files("mtg_utils.data").joinpath("kinds_by_set.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "1dbab9daf8144e704d55f2d6aa7c6e5f717d908fef0d5a11379b496c7be91f68"
    )
    raw = (
        resources.files("mtg_utils.data").joinpath("own_death_leaves.json").read_bytes()
    )
    assert hashlib.sha256(raw).hexdigest() == (
        "60d912c6807acd7e192c2b024dce7bba64df88c748450274e535a75963c7aab5"
    )
    assert set(card_kinds.by_set()["sets"]) == set(card_kinds.table()["meta"]["sets"])
