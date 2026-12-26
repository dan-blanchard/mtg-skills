"""The last owed numbers, the review's own checks: the same figure on every path that
prints it, and a figure for each reading the first tests left open."""

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import having, ways
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
from mtg_utils.testkit import test_card

POINTS = "points of win chance"


def _figure(name, family, part, unit, board="limited"):
    return next(
        f.value
        for fam in (*fm.FAMILIES, *fm.CARD_FAMILIES)
        if fam.name == family and fam.read is not None
        for f in fm.figures_of(fam, test_card(name), BOARDS[board], None)
        if (f.part, f.unit) == (part, unit)
    )


# invariant: the readout, the coverage rows and the registry print one figure
@pytest.mark.parametrize("board", ["limited", "brawl"])
@pytest.mark.parametrize(
    "name", ["Benevolent River Spirit", "Warlord's Elite", "Abhorrent Oculus"]
)
def test_the_readout_and_the_rows_read_the_cost_every_cast_pays(name, board):
    card, on = test_card(name), BOARDS[board]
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


def test_an_unearthed_body_attacks_once():
    # by hand: .092 returns x half of a 5/4 flyer's rent of one turn, 7 to 8.5: it has
    # haste and is gone before it could block (CR 702.84a)
    got = _figure("Tomb Blade", "enters", "yours, the arrivals' presence", POINTS)
    assert 0.3 < got < 0.425


# by hand: the casts of each own turn on the arrival curve, X the counted mana of that
# turn less the cost's other mana, once
@pytest.mark.parametrize(
    ("card", "family", "part", "unit", "hand"),
    [
        # two stun counters an X: 7.28 of them, of which 2.18 replace an untap step
        # that is still played (CR 122.1d); 2.87 with an X three too low
        (
            test_card("Procrastinate"),
            "taps",
            "theirs: kept down",
            "untap steps an opposing permanent skipped",
            2.18,
        ),
        # two to the X, X half of what {U}{U} leaves: 1.4 on turn 5, 2.3 on turn 8, and
        # no card from an X of four on (G798): 3.35 with those
        (test_card("Mathemagics"), "draw", "yours", "cards", 2.91),
        # .495 deaths, and the X of the turn it CAME, 2.4 on average: at the X of the
        # turn it died on, 1.50
        (test_card("Marketback Walker"), "draw", "yours", "cards", 1.185),
        # its own arrival: the mana of that turn less {B}{B}{B}
        (test_card("Maga, Traitor to Mortals"), "life", "theirs", "life points", 1.96),
    ],
    ids=lambda c: c["name"] if isinstance(c, dict) else "",
)
def test_the_x_paid_is_the_mana_of_the_cast_less_the_rest_once(
    card, family, part, unit, hand
):
    got = _figure(card["name"], family, part, unit)
    assert got == pytest.approx(hand, rel=0.08)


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
    held = dict(ways.count_spread(cut.count, BOARDS["limited"], 7, card))
    assert 2 < sum(n * share for n, share in held.items()) < 4
    assert _figure("Sapling Nursery", "body", "yours", "creature tokens") > 0.42


def test_an_adventures_cost_is_not_the_permanents():
    assert ways.must_pay(test_card("My Precious // Allure of Power")) is None
