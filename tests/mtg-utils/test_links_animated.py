"""A permanent that becomes a creature, and a copy (rows BF.1 to BF.3; ADR-0070's
amendment "a permanent that becomes a creature"). The figures are the order's and the
review's, worked by hand before the code (``impact/bodies-2/hand.py``,
``review/hand3.py``), each within 0.05 of a point, through the public entry."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import animated as an
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.families import CARD_FAMILIES
from mtg_utils._proof_kit import coverage as cv
from mtg_utils.testkit import test_card

TOLERANCE = 0.05
BOARDS = (im.LIMITED, im.BRAWL)


# (card, limited, Brawl: the curve by size, a crew at a token's rents; the same creature held from the cast,
# limited, by its band)
@pytest.mark.parametrize(
    ("name", "limited", "brawl", "held"),
    [
        ("Rangers' Refueler", 10.77, 10.59, 18.39),
        ("Rocketeer Boostbuggy", 11.41, 10.99, 14.12),
        ("Invasion Submersible", 6.30, 6.08, 12.80),
        ("Ride the Shoopuf", 3.72, 6.39, 18.39),
        ("Beorn's Hospitality", 3.75, 6.72, 19.93),
        ("Haunted Screen", 4.17, 5.92, 18.17),
    ],
)
def test_it_becomes_a_creature_on_the_paid_curve(name, limited, brawl, held):
    for board, figure in zip(BOARDS, (limited, brawl), strict=True):
        got = an.presence(test_card(name), board)
        assert got.value == pytest.approx(figure, abs=TOLERANCE)
        assert got.status == "quick pass"
        assert not got.unread
    assert an.presence(test_card(name), im.LIMITED).value < held


def test_the_mana_is_its_own_negative_figure_each_share_once():
    # pinned: the paid curve times the price of a mana that had a use, never more
    # than the cost paid once
    for name, cost, used in (
        ("Rangers' Refueler", 4, 0.683),
        ("Invasion Submersible", 3, 0.481),
        ("Ride the Shoopuf", 7, 0.395),
    ):
        mana = an.asked(test_card(name), im.LIMITED)
        assert mana == pytest.approx(used, abs=0.005)
        assert 0 < mana < cost
    rows = dict(_read("Rangers' Refueler"))
    assert rows["waking's mana"] == pytest.approx(-0.683, abs=0.005)


def _read(name):
    (body,) = (f for f in CARD_FAMILIES if f.name == "body")
    for figure in body.read(test_card(name), im.LIMITED, None):
        yield figure.part, figure.value


def test_counters_that_wake_it_ask_the_mana_to_lay_them():
    # War Balloon: three fire counters at {1} each, then a 4/3 flier for good
    how = an.becomes(test_card("War Balloon"))
    assert how is not None
    assert (how.kind, how.mana) == (an.FOR_GOOD, 3)
    got = an.presence(test_card("War Balloon"), im.LIMITED)
    # by hand: crewed (a token's rent for the creature tapped), then a 4/3 flier on the
    # paid curve at 3 mana
    assert got.value == pytest.approx(12.59, abs=TOLERANCE)  # a crew at a token's rents
    assert an.presence(test_card("War Balloon"), im.BRAWL).value == pytest.approx(
        10.46,
        abs=TOLERANCE,  # a crew at a token's rents
    )


def test_a_cost_of_five_colours_has_its_own_curve():
    card = test_card("Marshals' Pathcruiser")
    how = an.becomes(card)
    assert how is not None
    assert (how.unread, how.five) == ("", "five_colours:any:5:mana")
    got = an.presence(card, im.LIMITED)
    # an 8/7 of about 7 points a round on .05 to .15 of the turns it is out, less a crew
    # paid at its own size and a token's rents
    assert 4.8 <= got.value <= 5.2
    assert 0 < an.asked(card, im.LIMITED) <= 0.3


@pytest.mark.parametrize(
    ("board", "figure"), [(0, 12.92), (1, 13.54)]
)  # the curve by size, 2026-12-24
def test_a_creature_on_others_turns_blocks_and_crews(board, figure):
    got = an.presence(test_card("Midnight Mangler"), BOARDS[board])
    assert got.value == pytest.approx(figure, abs=TOLERANCE)
    # a creature on some turns is never above one on all: a printed 3/3
    assert got.value < (14.12, 14.81)[board]
    assert an.asked(test_card("Midnight Mangler"), BOARDS[board]) == 0


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # the review's: the mix of the turn it is cast
        ("Clone", 7.03, 4.59),  # from the code
        # by hand, yours alone ("you control")
        ("Mirror Image", 7.37, 4.11),
    ],
)
def test_a_copy_reads_your_average_creature_on_its_cast_turn(name, limited, brawl):
    for board, figure in zip(BOARDS, (limited, brawl), strict=True):
        got = an.presence(test_card(name), board)
        assert got.value == pytest.approx(figure, abs=TOLERANCE)
        assert got.status == "quick pass"


def test_the_body_row_claims_the_line_that_wakes_it():
    for name in ("Rangers' Refueler", "Midnight Mangler", "Clone"):
        how = an.becomes(test_card(name))
        assert how is not None
        assert how.units == (0,)
    # "a copy of any nonland permanent": a creature, where there is one to copy
    copy = an.becomes(test_card("Clever Impersonator"))
    assert copy is not None
    assert copy.kind == an.COPY


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # by hand: an opponent's creatures alone, each one a flier
        ("Malleable Impostor", 7.08, 3.61),  # from the code
        ("Mocking Doppelganger", 5.97, 3.10),  # from the code
    ],
)
def test_a_copy_of_an_opponents_creature_asks_their_side(name, limited, brawl):
    for board, figure in zip(BOARDS, (limited, brawl), strict=True):
        got = an.presence(test_card(name), board)
        assert got.value == pytest.approx(figure, abs=TOLERANCE)


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # as a printed creature with the same text reads (Phantasmal Bear, Chronozoa)
        ("Phantasmal Image", "sacrifices itself"),
        ("Flesh Duplicate", "sacrifices itself"),
        # cast for X at three mana more, its X counters in no node
        ("Altered Ego", an.X_COUNTERS),
    ],
)
def test_a_copy_whose_added_text_is_unread_keeps_a_true_word(name, word):
    for board in BOARDS:
        got = an.presence(test_card(name), board)
        assert (got.value, got.unread) == (0, word)


@pytest.mark.parametrize(
    ("name", "open_"),
    [
        ("Phantasmal Image", True),
        # a triggered ability alone: learned as a text handed out, but one that makes
        # a token: a body a turn
        ("Progenitor Mimic", True),
        ("Copycrook", False),
        ("Pirated Copy", False),
        # nothing added, and a keyword alone: nothing left open
        # invariant: these two read the same on the base
        ("Clone", False),
        ("Malleable Impostor", False),
    ],
)
def test_a_copy_that_adds_an_unread_ability_leaves_its_line_open(name, open_):
    how = an.becomes(test_card(name))
    assert how is not None
    assert bool(how.open_units) is open_
    # the meter: an open line is filed unread, not under the family counting the copy
    lines = cv.classify(families.card_row(test_card(name)))
    assert (ac.ADDED_UNREAD in [a.sub for a in lines]) is open_
    assert not open_ or cv.card_class(lines) != "covered"
