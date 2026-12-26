"""How many of a kind you have (ADR-0070's amendment of that title): the counts of
``data/board_counts.json`` through the public entries, on real cards, inside a range
around a figure worked by hand first (``drafts/work-order-board-counts.md``)."""

from __future__ import annotations

import dataclasses
import hashlib
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import faces, how_many, ways
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.token_body_impact import token_bodies

DIGEST = "d1c51f38e9027f20db357464ab50110ebe4186d48f8a1a4c49fd5d0dbf6b22c9"


def _counted(name: str):
    return next(k for k in card_boost_links(testkit.test_card(name)) if k.counts)


def _part(name: str, board) -> bi.Part:
    unit = _counted(name).unit
    parts = bi.boosted(testkit.test_card(name), board).parts
    return next(p for p in parts if p.unit == unit)


def _always(name: str, level: int, board) -> float:
    link = bi.at_level(_counted(name), level)
    return bi.link_boosted(link, testkit.test_card(name), board).value


def _body(name: str, board) -> float:
    return bp.presence(testkit.test_card(name), board, "yours").value


def test_the_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/board_counts.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == DIGEST


def test_one_plus_the_foods_you_have():
    # by hand: the Food of the chapter before is there nine times in ten (0.1 used by
    # then), so 0.80 x 3.2 + 0.155 x 4.1 + 0.045 x 5 = 3.4 with it, 1.89 without it:
    # 3.2 or so
    assert (
        2.00 < _part("Welcome to Sweettooth", LIMITED).value < 2.47
    )  # the step on the same creature, 2026-12-25


def test_a_kind_of_token_is_answered_on_limited_alone():
    part = _part("Welcome to Sweettooth", BRAWL)
    assert (part.value, part.word) == (0, bi.COUNT_KIND)


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # by hand 12.9: 1.5 nonland permanents on turn 2, 2.5 on turn 4, 3.5 on turn 6
        ("Regal Bunnicorn", LIMITED, 13.9, 17.0),  # the curve by size, 2026-12-24
        # by hand 10.1, limited's by a two-drop's Brawl share; the late turns count more
        ("Regal Bunnicorn", BRAWL, 11.5, 15.4),  # the curve by size, 2026-12-24
        # itself and 0.6 of another artifact: between a 2/2 for two (8.6) and Bunnicorn
        (
            "Mendicant Core, Guidelight",
            LIMITED,
            10.6,
            15.7,
        ),  # the curve by size, 2026-12-24
    ],
)
def test_a_star_creature_at_what_you_have(name, board, low, high):
    assert low < _body(name, board) < high


def test_others_with_a_counter_are_a_fifth_of_your_others():
    # by hand: 1.9 others, each with one 0.2 of the time: none 0.66 of the time, so a
    # third to two fifths of the same boost always held at one
    share = _part("High Sentinels of Arashin", LIMITED).value / _always(
        "High Sentinels of Arashin", 1, LIMITED
    )
    assert 0.25 < share < 0.45


def test_that_many_is_the_same_boost_at_one():
    one = _always("Quilled Greatwurm", 1, LIMITED)
    assert _part("Quilled Greatwurm", LIMITED).value == pytest.approx(one)


def test_the_power_of_what_enters_is_a_creatures_mean_power():
    two = _always("Railway Brawler", 2, LIMITED)
    three = _always("Railway Brawler", 3, LIMITED)
    assert two <= _part("Railway Brawler", LIMITED).value <= three


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
def test_every_answer_is_a_whole_spread(board):
    keys = [
        how_many.NONLAND,
        how_many.HAND,
        how_many.DIED,
        how_many.POWER,
        how_many.OTHERS_WITH_COUNTER,
        how_many.PLUS + "2:" + how_many.DRAWN,
    ]
    for key in keys:
        for turn in (1, 5, 30):
            for itself in (False, True):
                there = how_many.levels(key, board, turn, out=True, itself=itself)
                assert sum(share for _n, share in there) == pytest.approx(1)


def test_others_leave_the_one_that_counts_out():
    def mean(key: str) -> float:
        there = how_many.levels(key, LIMITED, 6, out=True, itself=False)
        return sum(n * share for n, share in there)

    # one creature fewer, at the stated share
    apart = mean(how_many.WITH_COUNTER) - mean(how_many.OTHERS_WITH_COUNTER)
    assert apart == pytest.approx(LIMITED.with_counter)


def test_a_body_that_is_one_of_what_it_counts_never_counts_none():
    there = how_many.levels(how_many.NONLAND, LIMITED, 2, out=True, itself=True)
    alone = how_many.levels(how_many.NONLAND, LIMITED, 2, out=False, itself=False)
    assert min(n for n, _share in there) == 1
    assert dict(alone)[0] > 0.2


# invariant: a count read before this slice keeps its key and its figure
def test_a_count_read_before_is_unmoved():
    link = dataclasses.replace(_counted("Welcome to Sweettooth"), counts="creatures")
    assert not link.counts.startswith(how_many.NEW)
    assert _body("Knight of the Reliquary", LIMITED) == pytest.approx(
        9.2120,
        abs=5e-4,  # the curve by size, 2026-12-24
    )  # from the code


def _off(name: str, board, turn: int) -> float:
    arrival = ways.as_cast(testkit.test_card(name), board).arrival
    return sum(n * share for n, share in arrival.off[turn])


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # by hand: 2.6 names among your lands on turn 5 (2.48 on 4, 2.77 on 6)
        ("Fungal Colossus", 2.4, 2.8),
        # by hand 1.7: the opponent has lost 1.38 life on turn 4, 2.03 on 6
        ("Bloodsoaked Insight // Sanguine Morass", 1.4, 2.1),
    ],
)
def test_a_card_cut_by_what_you_have_is_cast_earlier(name, low, high, board):
    assert low < _off(name, board, 5) < high


def test_creatures_with_power_four_cut_a_card():
    # by hand: a third of one by turn 7, a player's creatures being mostly smaller
    assert 0.2 < _off("Spectral Denial", LIMITED, 7) < 0.55


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_the_cut_is_a_sized_part_of_the_mana_saved(board):
    saved = ci.mana_saved(testkit.test_card("Fungal Colossus"), board)
    assert saved.own_arrival.value > 0


def test_a_card_no_count_cuts_keeps_its_board():
    card = testkit.test_card("Grizzly Bears")
    assert ways.as_cast(card, LIMITED) is LIMITED


def _x_part(name: str, board) -> bi.Part:
    return max(bi.boosted(testkit.test_card(name), board).parts, key=lambda p: p.value)


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # by hand 4.6 and 3.9 (X about 2.9 and 3.5); never above three counters' 5.78
        # and 4.17 on every turn, the ability used once
        (
            "Stature, Size Shifter",
            LIMITED,
            3.65,
            4.79,
        ),  # the step on the same creature, 2026-12-25
        (
            "Stature, Size Shifter",
            BRAWL,
            3.18,
            3.78,
        ),  # the step on the same creature, 2026-12-25
        # by hand between 1.5 and 3.5: the mana less the {G}{G}{U} beside the X
        ("Sita Varma, Masked Racer", LIMITED, 1.5, 3.5),
    ],
)
def test_x_counters_are_read_at_the_x_your_mana_pays(name, board, low, high):
    assert low < _x_part(name, board).value < high


def test_an_adventures_x_is_its_own_costs_on_its_own_casts():
    """Grove's Bounty ({X}{G}), as every reader takes the card, half by half: an
    Adventure of four mana is cast on .39 of the copies seen (the Omens, cast less, left
    out of its row), X the mana of its turns less the {G}, 4.2, a counter 1.5 points:
    2.5."""
    halves = faces.reads(testkit.test_card("Elusive Otter // Grove's Bounty"), LIMITED)
    spell = halves[1]
    got = [p for p in bi.boosted(spell.card, spell.board).parts if p.value]
    assert (
        2.55 < sum(p.value for p in got) < 2.99
    )  # the step on the same creature, 2026-12-25


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_an_x_that_is_always_three_is_the_printed_three(board, monkeypatch):
    card = testkit.test_card("Stature, Size Shifter")
    link = next(k for k in card_boost_links(card) if k.amount == "x")
    printed = dataclasses.replace(link, amount="fixed", count=3)
    fixed = bi.link_boosted(printed, card, board).value
    monkeypatch.setattr(how_many, "x_paid", lambda *_: ((3, 1.0),))
    assert bi.link_boosted(link, card, board).value == pytest.approx(fixed)


@pytest.mark.parametrize(
    ("board", "low", "high"),
    [
        (LIMITED, 4.61, 4.78),  # the step on the same creature, 2026-12-25
        (BRAWL, 0.374, 0.412),  # the step on the same creature, 2026-12-25
    ],  # own set's artifacts (worked: Ingenious Smith, Simulacrum)
)
def test_a_shrine_that_counts_shrines_counts_itself(board, low, high):
    assert low < _x_part("Southern Air Temple", board).value < high


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # by hand: one and the artifacts beside (the counted chances of N or more),
        # each level at its body's rents
        ("Karn, Scion of Urza", LIMITED, 6.122),  # the curve by size, 2026-12-24
        ("Karn, Scion of Urza", BRAWL, 5.635),  # the curve by size, 2026-12-24
        (
            "Simulacrum Synthesizer",
            LIMITED,
            3.394,  # the curve by size; OTJ's artifacts at .68, MSH's at .32
        ),  # own set's artifacts (worked: Ingenious Smith, Simulacrum)
        (
            "Simulacrum Synthesizer",
            BRAWL,
            3.479,  # the curve by size, 2026-12-24
        ),  # own set's artifacts (worked: Ingenious Smith, Simulacrum)
        (
            "Urza, Lord High Artificer",
            LIMITED,
            6.414,  # FIN's artifacts
        ),  # from the code  ; the curve by size, 2026-12-24
        ("Urza, Lord High Artificer", BRAWL, 4.802),  # the curve by size, 2026-12-24
    ],
)
def test_a_construct_that_counts_artifacts_counts_itself(name, board, hand):
    got = token_bodies(testkit.test_card(name), board)
    assert got.body == pytest.approx(hand, abs=0.05)


def test_that_many_says_it_is_read_as_one():
    part = _part("Nykthos Paragon", LIMITED)
    assert part.status == qp.QUICK
    assert how_many.SOME_IS_ONE in part.marks
