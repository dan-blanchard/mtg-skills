"""A walker's plus and zero loyalty abilities are ALTERNATIVES, each read at its full
number (the owner's decision 122, which replaced decision 113's equal shares; ADR-0070's
amendment "a choice counts as its best option"): CR 606.3 allows one loyalty ability of a
permanent a turn, so each plus or zero ability is read on every turn the walker is out, as
if it were the one used, and its links carry the choice (``choices.Option``); a minus
ability is read once, as before. No figure is divided and no status is worsened for it.

Hand values (``impact/best-option/hand.py``): T(mv, board) is the sum over the walker's
arrival turns c (share a_c, ``Board.arrival``) of the sum over own turns t >= c of
``reaches[t] * survives_planeswalker[t - c]``; a token maker's tokens are T a token a use, a
mana ability's mana made T times the mana a use adds. The figures are the code's at
``148b8ddf3``, before the shares, to the bit."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import choices as ch
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import life_impact as li
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._card_ir.trees import trees_for


def _near(got: float, hand: float) -> bool:
    """Within 0.5% of the hand value: the neighbouring readings (half the turns, a
    third of them) are far outside."""
    return hand * 0.995 <= got <= hand * 1.005


# invariant: an option holds more fields; a walker's choice reads as it did
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        # +1, +1: the options of one choice a turn; the -3 and the -7 a choice each
        (
            "Chandra, Torch of Defiance",
            [(1, 0, 1, 2), (1, 1, 1, 2), (-3, 0, 1, 1), (-7, 0, 1, 1)],
        ),
        # a plus and a zero
        ("Elspeth, Storm Slayer", [(1, 0, 1, 2), (0, 1, 1, 2), (-3, 0, 1, 1)]),
        # one plus: a choice of one
        ("Liliana, Dreadhorde General", [(1, 0, 1, 1), (-4, 0, 1, 1), (-9, 0, 1, 1)]),
        # three: a +1, a 0 and a +0
        ("Gideon of the Trials", [(1, 0, 1, 3), (0, 1, 1, 3), (0, 2, 1, 3)]),
        # its 0 (exile Ajani under a condition) is a zero ability like any other
        ("Ajani, Strength of the Pride", [(1, 0, 1, 2), (-2, 0, 1, 1), (0, 1, 1, 2)]),
        # a face reached by transforming chooses as any walker does
        (
            "Kytheon, Hero of Akros // Gideon, Battle-Forged",
            [(2, 0, 1, 3), (1, 1, 1, 3), (0, 2, 1, 3)],
        ),
    ],
)
def test_the_choice_is_read_from_the_tree(
    name: str, expected: list[tuple[int, int, int, int]]
) -> None:
    """(the ability's loyalty cost, which option, how many a turn, how many printed)."""
    got = [
        (cost, option.option, option.chosen, option.printed)
        for tree in trees_for(dict(testkit.test_card(name)))
        for unit in tree.units
        if (cost := ch.loyalty_of(unit)) is not None
        and (option := ch.option_of(tree, unit)) is not None
    ]
    assert got == expected


#: (card, the public entry, hand value on limited, on Brawl): hand.py's T times a use.
HAND = [
    # 2 x T(5) = 2 x 1.7960 / 1.1443: the +1's Soldier, twice as she doubles your
    # tokens (CR 614.1a), whatever the 0 does
    ("Elspeth, Storm Slayer", "bodies", 3.5920, 2.2886),
    # T(7) = 1.3176 / 0.9423: +1 (a token copy); +2 (RRR)
    ("Chandra, Flameshaper", "bodies", 1.3413, 0.9423),  # from the code
    ("Chandra, Flameshaper", "mana_made", 4.0238, 2.8268),  # from the code
    # T(4) = 1.9544 / 1.3401: +1 (RR), whatever the other +1 does
    ("Chandra, Torch of Defiance", "mana_made", 3.9088, 2.6803),
    # the 0's Knight; its +1 is sized by no family
    ("Gideon, Ally of Zendikar", "bodies", 1.9544, 1.3401),
]
ENTRIES = {"bodies": im.bodies, "mana_made": mi.mana_made}


@pytest.mark.parametrize(("name", "entry", "limited", "brawl"), HAND)
def test_each_ability_reads_every_turn_by_hand(
    name: str, entry: str, limited: float, brawl: float
) -> None:
    card = testkit.test_card(name)
    for board, hand in ((im.LIMITED, limited), (im.BRAWL, brawl)):
        assert _near(ENTRIES[entry](card, board), hand), (name, entry, board.name)


#: (card, figure, its value on limited, on Brawl at ``148b8ddf3``).
BEFORE_THE_SHARES = [
    # +1 (1 damage to a player and to up to one creature) and 0 (exile, may play)
    ("Chandra, Pyromaster", "removal theirs", 0.8118102, 0.5130977),  # from the code
    ("Chandra, Pyromaster", "cards gained", 0.9298526, 0.6365647),  # from the code
    ("Chandra, Pyromaster", "life theirs", 1.8597051, 1.2731295),  # from the code
    (
        "Chandra, Torch of Defiance",
        "cards gained",
        0.5346652,
        0.3660247,
    ),  # from the code: the +1 casts the card off the top, .575 of them spells (CR 305.9)
    # the 0's +1/+1 counter on each creature you control (the boost number), before
    # the attack of the turn it is used
    ("Elspeth, Storm Slayer", "boost points", 8.7831084, 4.0829252),  # from the code
    ("Elspeth, Storm Slayer", "counters placed", 5.2307091, 2.2486816),  # from the code
]
FIGURES = {
    "removal theirs": lambda card, board: im.impact(card, board, "theirs")[0],
    "cards gained": di.cards_gained,
    "life theirs": lambda card, board: li.life_moved(card, board).theirs,
    "boost points": lambda card, board: bi.boosted(card, board).yours,
    "counters placed": lambda card, board: bi.boosted(card, board).events,
}


@pytest.mark.parametrize(("name", "figure", "limited", "brawl"), BEFORE_THE_SHARES)
def test_every_family_reads_an_option_whole(
    name: str, figure: str, limited: float, brawl: float
) -> None:
    card = testkit.test_card(name)
    for board, whole in ((im.LIMITED, limited), (im.BRAWL, brawl)):
        assert FIGURES[figure](card, board) == pytest.approx(whole, rel=1e-6)


# invariant: neither the shares nor the marks touched these: a walker with one plus
# ability, a zero ability that ends its walker and a plus held to one use, a walker with
# only a minus ability, a card with two activated abilities and no loyalty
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
            1.0031292724679026,
            0.8103122190627166,
        ),
        (
            "Ajani, Strength of the Pride",
            "removal theirs",
            1.2233794337793,  # from the code
            0.7616055377559198,
        ),
        # (its life, a sum of two counts, reads nothing: the life a card counts)
        (
            "Nahiri, Storm of Stone",
            "removal theirs",
            0.6680557314524996,  # from the code
            0.5608211714491322,
        ),
        (
            "Mind Stone",
            "mana made",
            3.7793316883978907,
            3.623948283455111,
        ),  # from the code
        (
            "Mind Stone",
            "cards gained",
            0.7884809999999999,
            0.7436232362169499,
        ),  # from the code
    ],
)
def test_what_the_shares_left_alone_to_the_bit(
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
    """Within ONE family the ability key is kept (``impact.sum_by_ability``): Chandra,
    Torch of Defiance's life on limited is her +1's 2 damage to each opponent on every
    turn (theirs, 3.7134), the better of it and her -7 emblem's (aimed, 3.2718), and not
    the two added; the options keep both (``test_links_choices``)."""
    got = li.life_moved(testkit.test_card("Chandra, Torch of Defiance"), im.LIMITED)
    assert _near(got.theirs, 3.7134)
    assert got.aimed == 0


def _figure(card: dict, label: str, part: str) -> fm.Figure:
    readout = vr.card_readout(card, im.LIMITED)
    fam = next(f for f in readout.families if f.family == label)
    return next(f for f in fam.figures if f.part == part)


def test_an_option_keeps_its_own_status() -> None:
    """No share, no stated reading: Chandra, Torch of Defiance's mana that had a use is
    measured, and so are her coverage row's inputs, as Mind Stone's."""
    chandra = testkit.test_card("Chandra, Torch of Defiance")
    assert _figure(chandra, "mana", "had a use").status == "measured"
    mana = next(f for f in fm.FAMILIES if f.name == "mana")
    inputs = {
        row["input"]
        for _link, row in fm.link_rows(mana, chandra, im.LIMITED)
        if row["state"] == "sized"
    }
    assert "stated" not in inputs
    stone = testkit.test_card("Mind Stone")
    assert _figure(stone, "mana", "had a use").status == "measured"
