"""A walker's turns are shared among its plus and zero loyalty abilities (the owner's
decision 113; ADR-0070's amendment "a walker's turns are shared"): CR 606.3 allows one
loyalty ability of a permanent a turn, so each plus or zero ability of a face is read on
T / k of the walker's turns out (k: the face's plus and zero loyalty abilities), every
family alike through ``impact.use_turns``; a minus ability is read once, as before; the
reading is stated.

Hand values (the plan's ``impact/walker-turns/hand.py``): T(mv, board) is the sum over
the walker's arrival turns c (share a_c, ``Board.arrival``) of the sum over own turns
t >= c of ``reaches[t] * survives_planeswalker[t - c]``; a token maker's tokens are
T / k a token a use, a mana ability's mana made T / k times the mana a use adds. The
base figures quoted are the code's at main ``148b8ddf3`` (k read as 1)."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import deaths
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import life_impact as li
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._card_ir.trees import trees_for

BOARDS = {"limited": im.LIMITED, "brawl": im.BRAWL}


def _near(got: float, hand: float) -> bool:
    """Within 0.5% of the hand value: the neighbouring readings (the whole turns,
    twice the value; a third of them, two thirds) are far outside."""
    return hand * 0.995 <= got <= hand * 1.005


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        # +1, +1 share; the -3 and the -7 are read once
        ("Chandra, Torch of Defiance", [(1, 2), (1, 2), (-3, 1), (-7, 1)]),
        # a plus and a zero share
        ("Elspeth, Storm Slayer", [(1, 2), (0, 2), (-3, 1)]),
        # one plus: nothing to share
        ("Liliana, Dreadhorde General", [(1, 1), (-4, 1), (-9, 1)]),
        # three: a +1, a 0 and a +0
        ("Gideon of the Trials", [(1, 3), (0, 3), (0, 3)]),
        # its 0 (exile Ajani under a condition) is a zero ability like any other
        ("Ajani, Strength of the Pride", [(1, 2), (-2, 1), (0, 2)]),
        # a face reached by transforming (no mana cost of its own) keeps 1
        ("Kytheon, Hero of Akros // Gideon, Battle-Forged", [(2, 1), (1, 1), (0, 1)]),
    ],
)
def test_the_sharers_are_read_from_the_tree(
    name: str, expected: list[tuple[int, int]]
) -> None:
    got = [
        (paid.loyalty, paid.loyalty_sharers)
        for tree in trees_for(dict(testkit.test_card(name)))
        for unit in tree.units
        if (paid := deaths.ability_cost(tree, unit)).loyalty is not None
    ]
    assert got == expected


#: (card, the public entry, hand value on limited, on Brawl): hand.py's T / k.
HAND = [
    # T(5) = 1.7960 / 1.1443; +1 Soldier and 0 counters share: T / 2
    ("Elspeth, Storm Slayer", "bodies", 0.8980, 0.5722),
    # T(7) = 1.3176 / 0.9423; +2 (RRR) and +1 (a token copy) share
    ("Chandra, Flameshaper", "bodies", 0.6588, 0.4711),
    ("Chandra, Flameshaper", "mana_made", 1.9763, 1.4134),
    # T(4) = 1.9544 / 1.3401; +1 (RR) and +1 (exile and cast) share: 2 x T / 2
    ("Chandra, Torch of Defiance", "mana_made", 1.9544, 1.3401),
    # +1 (it becomes a creature: no family sizes it) still takes its share of the
    # 0's Knight tokens: T(4) / 2
    ("Gideon, Ally of Zendikar", "bodies", 0.9772, 0.6701),
]
ENTRIES = {"bodies": im.bodies, "mana_made": mi.mana_made}


@pytest.mark.parametrize(("name", "entry", "limited", "brawl"), HAND)
def test_a_shared_ability_reads_its_share_by_hand(
    name: str, entry: str, limited: float, brawl: float
) -> None:
    card = testkit.test_card(name)
    for board, hand in ((im.LIMITED, limited), (im.BRAWL, brawl)):
        assert _near(ENTRIES[entry](card, board), hand), (name, entry, board.name)


#: (card, figure, base figure on limited, on Brawl): each family reads the shared
#: ability at half the base's whole turns (k = 2).
BASE = [
    # +1 (1 damage to a player and to up to one creature) and 0 (exile, may play)
    ("Chandra, Pyromaster", "removal theirs", 0.8105855, 0.5130977),
    ("Chandra, Pyromaster", "cards gained", 0.9283503, 0.6365647),
    ("Chandra, Pyromaster", "life theirs", 1.8567006, 1.2731295),
    ("Chandra, Torch of Defiance", "cards gained", 0.9283503, 0.6365647),
    # the 0's +1/+1 counter on each creature you control (the boost number)
    ("Elspeth, Storm Slayer", "boost points", 9.9034916, 4.5719460),
    ("Elspeth, Storm Slayer", "counters placed", 5.2206995, 2.2486816),
]
FIGURES = {
    "removal theirs": lambda card, board: im.impact(card, board, "theirs")[0],
    "cards gained": di.cards_gained,
    "life theirs": lambda card, board: li.life_moved(card, board).theirs,
    "boost points": lambda card, board: bi.boosted(card, board).yours,
    "counters placed": lambda card, board: bi.boosted(card, board).events,
}


@pytest.mark.parametrize(("name", "figure", "limited", "brawl"), BASE)
def test_every_family_reads_the_share(
    name: str, figure: str, limited: float, brawl: float
) -> None:
    card = testkit.test_card(name)
    for board, base in ((im.LIMITED, limited), (im.BRAWL, brawl)):
        assert _near(FIGURES[figure](card, board), base / 2), (name, figure, board.name)


# invariant: the share leaves these alone on the base too: a walker with one plus
# ability, a zero ability that ends its walker and a plus held to one use (read once,
# no share), and a card with two activated abilities and no loyalty
@pytest.mark.parametrize(
    ("name", "figure", "limited", "brawl"),
    [
        (
            "Liliana, Dreadhorde General",
            "bodies",
            1.3830100467063797,
            0.9966354883478081,
        ),
        (
            "Liliana, Dreadhorde General",
            "removal theirs",
            0.8877806990014263,
            0.7176871064616615,
        ),
        (
            "Ajani, Strength of the Pride",
            "removal theirs",
            1.222807333986,
            0.7616055377559198,
        ),
        (
            "Ajani, Strength of the Pride",
            "life yours",
            0.6543694999999999,
            0.5502942751301999,
        ),
        ("Mind Stone", "mana made", 3.779256682778159, 3.623948283455111),
        ("Mind Stone", "cards gained", 0.7884619999999998, 0.7436232362169499),
    ],
)
def test_what_the_share_leaves_alone_to_the_bit(
    name: str, figure: str, limited: float, brawl: float
) -> None:
    read = {
        "bodies": im.bodies,
        "removal theirs": lambda card, board: im.impact(card, board, "theirs")[0],
        "life yours": lambda card, board: li.life_moved(card, board).yours,
        "mana made": mi.mana_made,
        "cards gained": di.cards_gained,
    }[figure]
    card = testkit.test_card(name)
    assert read(card, im.LIMITED) == limited
    assert read(card, im.BRAWL) == brawl


def test_a_family_still_reads_the_best_of_a_walkers_abilities() -> None:
    """The ability key is kept (the odd offer's recommended reading): a family reads
    the best of a walker's loyalty abilities, so Chandra, Torch of Defiance's life on
    limited is now its -7 emblem's (aimed, 3.2718, unchanged by the share) and not
    its +1's 2 damage to each opponent at half its turns (theirs, 3.7134 / 2)."""
    got = li.life_moved(testkit.test_card("Chandra, Torch of Defiance"), im.LIMITED)
    assert got.theirs == 0
    assert _near(got.aimed, 3.2718475)


def _figure(card: dict, label: str, part: str) -> fm.Figure:
    readout = vr.card_readout(card, im.LIMITED)
    fam = next(f for f in readout.families if f.family == label)
    return next(f for f in fam.figures if f.part == part)


def test_a_shared_reading_is_stated() -> None:
    """The readout's figure of a family that sizes a shared ability takes the worse of
    its own status and stated (Chandra, Torch of Defiance's mana that had a use was
    measured), and so does its coverage row's input; Mind Stone's stays measured."""
    chandra = testkit.test_card("Chandra, Torch of Defiance")
    assert _figure(chandra, "mana", "had a use").status == "stated"
    mana = next(f for f in fm.FAMILIES if f.name == "mana")
    inputs = {
        row["input"]
        for _link, row in fm.link_rows(mana, chandra, im.LIMITED)
        if row["state"] == "sized"
    }
    assert inputs == {"stated"}
    stone = testkit.test_card("Mind Stone")
    assert _figure(stone, "mana", "had a use").status == "measured"
