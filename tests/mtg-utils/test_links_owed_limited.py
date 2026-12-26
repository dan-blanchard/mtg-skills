"""What limited still owed (ADR-0070's amendment
"limited's owed lines are read"): each value a
range around a figure worked by hand on the base (``impact/owed-limited/hand.py``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import ways as wy
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
from mtg_utils._analysis.value_readout import way_readouts
from mtg_utils.testkit import test_card

LIMITED, BRAWL = BOARDS["limited"], BOARDS["brawl"]


def _figure(name, family, part, unit, board=LIMITED):
    figures = [
        f
        for fam in (*fm.FAMILIES, *fm.CARD_FAMILIES)
        if fam.name == family and fam.read is not None
        for f in fm.figures_of(fam, test_card(name), board, None)
    ]
    return sum(f.value for f in figures if (f.part, f.unit) == (part, unit))


@pytest.mark.parametrize(
    "name",
    [
        "Waterbending Lesson",
        "Depth Defiler",
        "Hama, the Bloodbender",
        "Sazacap's Brew",
        "The Unagi of Kyoshi Island",
        "Mizzium Skin",
        "Rottenmouth Viper",
        "Ob Nixilis, the Adversary",
        "Extraction Specialist",
        "Ashcloud Phoenix",
        "Ghalta, Primal Hunger",
        "The Lord of the Eagles",
        "The Pride of Hull Clade",
    ],
)
def test_the_line_is_no_longer_owed(name):
    for board in (LIMITED, BRAWL):
        assert not _owed(test_card(name), board)


def _owed(card, board=LIMITED):
    return [a.owed for a in ac.classify(fm.card_row(card, board)) if a.owed]


# invariant: the base hands out no such way; the slice's first build did
def test_a_cost_a_back_face_asks_is_not_taken_off_the_front():
    extus = test_card("Extus, Oriq Overlord // Awaken the Blood Avatar")
    for board in (LIMITED, BRAWL):
        assert way_readouts(extus, board) == ()
        assert _owed(extus, board)


@pytest.mark.parametrize("name", ["Torgaar, Famine Incarnate", "Rottenmouth Viper"])
def test_a_cost_the_front_asks_keeps_its_way(name):
    assert wy.beside_price(test_card(name)) is not None
    assert way_readouts(test_card(name), LIMITED)
    assert not _owed(test_card(name))


# invariant: owed at the base and still owed (ruling G663)
def test_what_tune_up_returns_is_still_owed():
    for board in (LIMITED, BRAWL):
        assert _owed(test_card("Tune Up"), board)


def test_a_total_of_your_creatures_takes_mana_off():
    points = "points of win chance"
    ghalta = [
        _figure("Ghalta, Primal Hunger", "body", "yours", points, b)
        for b in (LIMITED, BRAWL)
    ]
    assert (
        15.6 < ghalta[0] < 16.5
    )  # by hand 9.84; 9.27 with no cut  ; the curve by size, 2026-12-24
    assert (
        9.25 < ghalta[1] < 9.90
    )  # by hand 5.92; 5.11 with no cut  ; the curve by size, 2026-12-24


def test_a_casualty_copy_happens_as_often_as_it_is_paid():
    name = "Ob Nixilis, the Adversary"
    copied = _figure(name, "effect_events", "CopySpell: yours", "events")
    given = _figure(name, "leave", "yours: paid", "permanents of yours")
    assert 0.2 < copied < 0.35  # before: .806 casts times the condition value .7
    assert given == pytest.approx(copied)  # one creature a copy


def test_a_returned_creature_barred_from_the_fight_is_worth_the_turns_after():
    part, points = "yours, the arrivals' presence", "points of win chance"
    after = _figure("Extraction Specialist", "enters", part, points)
    assert 1.3 < after < 1.9  # by hand 1.54; 4.55 free from the start


def test_a_return_face_down_is_a_two_two_until_it_turns():
    part, points = "yours, the arrivals' presence", "points of win chance"
    back = _figure("Ashcloud Phoenix", "enters", part, points)
    assert 2.4 < back < 5.0  # by hand 2.37 never turned, 5.06 face up at once


# invariant: a plain body and a spell with no such cost read as before
def test_the_plain_sisters_do_not_move():
    points = "points of win chance"
    assert _figure("Serra Angel", "body", "yours", points) == pytest.approx(
        13.899857,  # the curve by size, 2026-12-24
        1e-3,  # from the code
    )
    assert _figure("Divination", "draw", "yours", "cards") == pytest.approx(1.449, 1e-3)
