"""A card cast for less is read on its earlier casts (``links/ways.py``; ADR-0070's
amendment "a card cast for less comes down earlier"). Each range stands around a figure
worked by hand before the code (``impact/ways-less/hand.py``, on ``ways_to_cast.json`` as
it then stood): the casts by turn of the rule times the figure of a cast on that turn."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import ambush_impact as am
from mtg_utils._analysis.links import card_kinds, learned, plan_value, ways
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card


def _figure(card: dict, board: im.Board, family: str, part: str) -> float:
    got = [
        f.value
        for fam in card_readout(card, board).families
        if fam.family == family
        for f in fam.figures
        if f.part == part
    ]
    assert len(got) == 1
    return got[0]


# invariant: the base's figure lies within the tolerance too, the pin follows the code
@pytest.mark.parametrize(
    ("name", "board", "family", "part", "low", "high"),
    [
        # delve: 0.642 casts x 2.85 cards (the printed row alone: 1.500, 1.297)
        ("Treasure Cruise", im.LIMITED, "card draw", "yours", 1.74, 1.85),
        ("Treasure Cruise", im.BRAWL, "card draw", "yours", 1.32, 1.42),
        # affinity for artifacts, an average deck's few (5.387, 4.247)
        (
            "Frogmite",
            im.LIMITED,
            "creature body",
            "yours",
            7.96,
            8.15,
        ),  # the curve by size, 2026-12-24
        (
            "Frogmite",
            im.BRAWL,
            "creature body",
            "yours",
            6.16,
            6.36,
        ),  # the curve by size, 2026-12-24
        # a cut by the instants and sorceries in your graveyard (8.437, 4.631)
        (
            "Tolarian Terror",
            im.LIMITED,
            "creature body",
            "yours",
            10.24,  # the curve by size, 2026-12-24
            10.61,  # the curve by size, 2026-12-24
        ),  # from the code
        (
            "Tolarian Terror",
            im.BRAWL,
            "creature body",
            "yours",
            6.42,
            6.73,
        ),  # the curve by size, 2026-12-24
    ],
)
def test_a_card_cast_for_less_is_read_on_its_earlier_casts(
    name, board, family, part, low, high
):
    card = {
        "Treasure Cruise": test_card("Treasure Cruise"),
        "Frogmite": test_card("Frogmite"),
        "Tolarian Terror": test_card("Tolarian Terror"),
    }[name]
    assert low < _figure(card, board, family, part) < high


def test_convoke_pays_coloured_mana_too():
    """Stoke the Flames ({2}{R}{R}): a red creature pays {R} (CR 702.51a), so no floor;
    delve pays generic mana alone (CR 702.66a)."""
    stoke = ways.as_cast(test_card("Stoke the Flames"), im.LIMITED).arrival
    cut = ways.as_cast(test_card("Murderous Cut"), im.LIMITED).arrival
    late = len(im.LIMITED.reaches) - 1
    assert min(asked for asked, _ in stoke.asks(4, late)) == 0
    assert min(asked for asked, _ in cut.asks(5, late)) == 1


def test_the_removal_number_reads_the_earlier_cast():
    """Murderous Cut, 0.683 creatures at its printed row, 0.702 by hand; and the
    registry's figure is the removal number's own: the cut is read once."""
    cut = test_card("Murderous Cut")
    removed = im.impact(cut, im.LIMITED, "theirs")[0]
    assert 0.695 < removed < 0.712
    assert _figure(cut, im.LIMITED, "removal", "theirs") == pytest.approx(removed)


@pytest.mark.parametrize(
    ("board", "low", "high"), [(im.LIMITED, 1.70, 1.90), (im.BRAWL, 0.99, 1.09)]
)
def test_a_sweep_cut_by_the_creatures_is_cut_once(board, low, high):
    """Blasphemous Act: 1.797 and 1.042 by hand; the sweep's own cast turn (asked at 6,
    printed 9) read 1.992 and 1.004, and both together would cut it twice."""
    act = test_card("Blasphemous Act")
    assert low < im.impact(act, board, "theirs")[0] < high


# invariant: an unread count moves nothing (a sum of mana values)
def test_a_sum_nothing_carries_stays_at_the_printed_row():
    assert not ways.card_cuts(test_card("Earthquake Dragon"))


def test_the_saving_counts_on_the_casts_with_the_printed_mana():
    """Tolarian Terror saves mana only on the casts it did not need the cut for
    (change 10): well under the 1.006 mana the whole saving read."""
    saved = ci.mana_saved(test_card("Tolarian Terror"), im.LIMITED)
    assert 0.35 < saved.own_arrival.value < 0.80
    assert ci.OWN_CUT_LEFT in saved.own_arrival.why


def test_never_later_than_the_printed_card():
    for name, cls in (
        ("Treasure Cruise", "instant or sorcery"),
        ("Frogmite", "creature"),
    ):
        card = {"Treasure Cruise": test_card("Treasure Cruise")}.get(
            name, test_card("Frogmite")
        )
        for board in im.BY_KIND.values():
            cut = ways.as_cast(card, board).arrival
            assert isinstance(cut, ways.AsCast)
            mine = dict(cut.turns(card["cmc"], board.reaches, cls))
            plain = dict(board.arrival.turns(card["cmc"], board.reaches, cls))
            ahead = 0.0
            for turn in range(1, len(board.reaches)):
                gone = mine.get(turn, 0.0) - plain.get(turn, 0.0)
                ahead += gone * board.reaches[turn]
                assert ahead > -1e-6


def test_a_count_of_none_is_the_printed_row():
    card = test_card("Treasure Cruise")
    cut = ways.as_cast(card, im.LIMITED).arrival
    none = ways.replace(cut, off=(((0, 1.0),),))
    want = im.LIMITED.arrival.turns(8, im.LIMITED.reaches, "instant or sorcery")
    got = none.turns(8, im.LIMITED.reaches, "instant or sorcery")
    assert dict(got) == pytest.approx(dict(want))
    assert none.first(8) == im.LIMITED.arrival.first(8)


def test_a_plain_card_keeps_its_board_and_a_read_one_is_not_read_again():
    for board in im.BY_KIND.values():
        # in the sets the card is played in, where the board's kinds were counted
        plain = test_card("Lightning Strike")
        assert ways.as_cast(plain, board) is card_kinds.at_home(plain, board)
        once = ways.as_cast(test_card("Treasure Cruise"), board)
        assert once is not board
        assert ways.as_cast(test_card("Treasure Cruise"), once) is once
        again = im.cast_again(once, 3)
        assert ways.as_cast(test_card("Treasure Cruise"), again) is again


def test_the_cut_is_no_longer_owed():
    row = fm.card_row(test_card("Treasure Cruise"), im.LIMITED)
    assert "N8e" in str(ac.classify(row))
    assert not ac.COUNTED_ELSEWHERE["N8e"].missing


def test_the_code_holds_no_input_number_of_its_own():
    # invariant: a new module, held to the family's rule
    tree = ast.parse(Path(ways.__file__).read_text(encoding="utf-8"))
    numbers = {
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float)
    }
    assert numbers <= {0, 1}


def test_a_trick_cast_for_less_scales_on_limited_too():
    """Become Immense (delve): by hand, M-T's row (0.0930, 0.2235, 0.6624) times its
    casts 0.706 over the printed card's 0.659."""
    card = test_card("Become Immense")
    got = tr.tricks(card, ways.as_cast(card, im.LIMITED))
    assert 0.0992 < got.kills < 0.1002
    assert 0.2383 < got.kept < 0.2408
    assert 0.7065 < got.damage < 0.7135


def test_an_ambush_cast_for_less_scales_on_limited_too():
    # (Eddymurk Crab enters tapped there and ambushes nothing: packet effects-2)
    card = test_card("Angel of Salvation")
    cut = ways.as_cast(card, im.LIMITED)
    plain = am.ambush(card, im.LIMITED)
    got = am.ambush(card, cut)
    more = im.cast_by(card["cmc"], cut, im.stays_as(card)) / im.cast_by(
        card["cmc"], im.LIMITED, im.stays_as(card)
    )
    assert more > 1
    assert got.kills + got.life > 0
    assert got.kills == pytest.approx(plain.kills * more)
    assert got.life == pytest.approx(plain.life * more)


def test_a_learned_line_is_read_on_the_cards_own_arrival():
    # invariant: no cut card's learned amount differs today
    card = test_card("Junk Winder")
    cut = ways.as_cast(card, im.LIMITED)
    lines = learned.learned_lines(card, im.LIMITED)
    assert lines
    assert lines == learned.learned_lines(card, cut)


def test_plan_value_casts_a_cut_card_on_its_own_arrival():
    card = test_card("Treasure Cruise")
    copy = plan_value._copy(card, im.LIMITED, 1.0, commander=False)
    cut = ways.as_cast(card, im.LIMITED)
    casts = sum(q * im.LIMITED.reaches[t] for t, q in copy.casts.items())
    assert casts == pytest.approx(im.cast_by(card["cmc"], cut, im.stays_as(card)))


@pytest.mark.parametrize(
    ("name", "status"), [("Frogmite", "stated"), ("Grizzly Bears", "measured")]
)
def test_a_figure_read_on_the_cards_own_arrival_is_no_better_than_stated(name, status):
    card = {"Frogmite": test_card("Frogmite")}.get(name, test_card("Grizzly Bears"))
    (got,) = [
        f.status
        for fam in card_readout(card, im.LIMITED).families
        if fam.family == "creature body"
        for f in fam.figures
        if f.part == "yours"
    ]
    assert got == status


def test_a_second_casts_trick_scales_by_the_second_casts_own_casts():
    """Bulk Up's flashback comes later and less often than its first cast: a doubled
    power keeps nobody, and loses fewer than the first cast's .0768 (limited as Brawl
    reads it): .357 casts for .782."""
    got = _figure(
        test_card("Bulk Up"),
        im.LIMITED,
        "second cast",
        "second cast (flashback): boosts: yours, kept by a trick",
    )
    assert -0.0368 < got < -0.0333
