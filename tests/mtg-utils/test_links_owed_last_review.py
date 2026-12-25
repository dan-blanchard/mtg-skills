"""The last owed numbers, the review's own checks: the same figure on every path that
prints it, and a figure for each reading the first tests left open."""

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import having, ways
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
)
from mtg_utils.testkit import test_card

#: The boards without a card's own counts: these are worked by hand from its kind's.
KINDS = {"limited": LIMITED, "brawl": BRAWL, "commander": COMMANDER}

POINTS = "points of win chance"


def _figure(name, family, part, unit, board="limited"):
    return next(
        f.value
        for fam in (*fm.FAMILIES, *fm.CARD_FAMILIES)
        if fam.name == family and fam.read is not None
        for f in fm.figures_of(fam, test_card(name), KINDS[board], None)
        if (f.part, f.unit) == (part, unit)
    )


# invariant: the readout, the coverage rows and the registry print one figure
@pytest.mark.parametrize("board", ["limited", "brawl"])
@pytest.mark.parametrize(
    "name", ["Benevolent River Spirit", "Warlord's Elite", "Abhorrent Oculus"]
)
def test_the_readout_and_the_rows_read_the_cost_every_cast_pays(name, board):
    card, on = test_card(name), KINDS[board]
    figure = _figure(name, "body", "yours", POINTS, board)
    shown = next(
        f.value
        for fam in vr.card_readout(card, on).families
        if fam.family == "creature body"
        for f in fam.figures
    )
    line = next(a for a in ac.classify(fm.card_row(card, on)) if a.keyword == "body")
    assert shown == pytest.approx(figure)
    assert line.number == pytest.approx(figure)


# invariant: the base's figure lies within the tolerance too, the pin follows the code
@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # by hand: a five-drop's figure and (just under) a six-drop's; seven mana less
        # the creatures and artifacts. Real copies (TLA, 30,153 seen) give 14.3
        (
            "Benevolent River Spirit",
            "limited",
            13.6,
            15.5,
        ),  # the curve by size, 2026-12-24
        ("Benevolent River Spirit", "brawl", 8.1, 10.1),
        # by hand: five mana, two at most from creatures: a five-drop's 10.61 / 7.92,
        # a four-drop's 12.62 / 9.63
        ("Warlord's Elite", "limited", 12.0, 12.8),  # from the code
        ("Warlord's Elite", "brawl", 8.6, 9.6),
    ],
)
def test_creatures_tapped_for_the_cost_bring_the_cast_forward(name, board, low, high):
    assert low < _figure(name, "body", "yours", POINTS, board) < high


def test_seven_cards_as_often_as_lands_and_creatures_pay_six_more():
    # by hand: of a three-mana sorcery's .763 casts .235 hold nine lands and creatures:
    # 2.70 cards at the most (a turn's creature drop is not there yet), 1.57 by lands
    assert 1.9 < _figure("Spirit Water Revival", "draw", "yours", "cards") < 2.7


def test_an_unearthed_body_stays_one_turn():
    # by hand: .092 returns x a 5/4 flyer's rent of one turn, 7 to 8.5
    got = _figure("Tomb Blade", "enters", "yours, the arrivals' presence", POINTS)
    assert 0.6 < got < 0.85


def test_a_return_as_the_other_face_brings_that_face():
    # the returns are counted on the card since the slice counts3-e, .43 a seen copy:
    # their body stands on the body's line, on the .81 own turns before it goes home as
    # it hits (by hand 2.364 points), and on no second one
    name = "Startled Awake // Persistent Nightmare"
    assert _figure(name, "enters", "yours, the arrivals' presence", POINTS) == 0
    assert (
        2.39 < _figure(name, "body", "yours", POINTS) < 2.65
    )  # the curve by size, 2026-12-24


def test_any_number_of_cards_from_your_graveyard_never_lacks():
    for many in (0, 0xFFFF_FFFF):
        cost = {"type": "Exile", "count": many, "zone": "Graveyard"}
        assert ways._must(cost) == ways.Must()


def test_affinity_for_a_basic_land_type_counts_your_lands():
    card = test_card("Sapling Nursery")
    (cut,) = ways.card_cuts(card)
    assert cut.count == having.BASIC + "Forest"
    held = dict(ways.count_spread(cut.count, LIMITED, 7, card))
    assert 2 < sum(n * share for n, share in held.items()) < 4
    assert _figure("Sapling Nursery", "body", "yours", "creature tokens") > 0.42


def test_an_adventures_cost_is_not_the_permanents():
    assert ways.must_pay(test_card("My Precious // Allure of Power")) is None
