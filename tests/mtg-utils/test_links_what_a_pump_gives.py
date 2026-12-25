"""What a pump gives says what it does (ADR-0070's amendment "what a pump gives: its
toughness keeps, its power deals"): the trick run's rows split by the toughness, the power
and the keyword given (``data/trick_inputs.json``, ``rows.*.split``), on real cards, a
copy seen on limited. The hand values are the file's cells, printed by
``~/mtg/tuner-work/cause-graph/impact/judged-boosts/hand.py``."""

from __future__ import annotations

import math

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_classes, ways
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import trick_impact as tr


def _near(value: float, hand: float) -> bool:
    return abs(value - hand) <= max(0.005 * abs(hand), 1e-5)


def _got(name: str) -> tr.Tricks:
    return tr.tricks(testkit.test_card(name), im.LIMITED)


def _quick(got: tr.Tricks) -> set[str]:
    return {name for p in got.parts for name, said in p.inputs if said == qp.QUICK}


# ── the file ───────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("row", "split", "event", "of_row"),
    [
        (row, "saved_by_toughness", "saved", "saved")
        for row in ("R1", "R1|3-4", "R2", "R2|evasion", "R2|other", "R2|strike")
    ]
    + [("R2|strike", "saved_by_keyword", "saved", "saved")]
    + [
        (row, "by_power", event, event)
        for row in ("R1", "R1|3-4", "R2", "R2|other")
        for event in ("kills", "damage")
    ],
)
def test_the_cells_weighed_by_their_casts_are_the_row(row, split, event, of_row):
    held = tr.trick_inputs()["rows"][row]
    cells = held["split"][split].values()
    if split == "saved_by_keyword":
        cells = [c for by_toughness in cells for c in by_toughness.values()]
    casts = math.fsum(c["casts"] for c in cells)
    back = math.fsum(c[event] * c["casts"] for c in cells) / casts
    assert back == pytest.approx(held[of_row], abs=1e-9)


@pytest.mark.parametrize("row", ["R2|evasion", "R2|strike"])
@pytest.mark.parametrize("event", ["kills", "damage"])
def test_the_cells_by_keyword_are_the_row_too(row, event):
    held = tr.trick_inputs()["rows"][row]
    cells = [
        cell
        for by_power in held["split"]["by_keyword"].values()
        for power, cell in by_power.items()
        if power != "all"
    ]
    casts = math.fsum(c["casts"] for c in cells)
    back = math.fsum(c[event] * c["casts"] for c in cells) / casts
    assert back == pytest.approx(held[event], abs=1e-9)


def test_a_cell_is_read_from_a_thousand_casts_on():
    line = tr.trick_inputs()["meta"]["split"]["read_from_single_casts"]
    assert line == 1000
    rush = tr.trick_inputs()["rows"]["R1"]["split"]["saved_by_toughness"]["0"]
    # one card, Boulder Rush: 1,231 casts, a creature lost more often than kept
    assert (len(rush["cards"]), rush["single_casts"], rush["read"]) == (1, 1231, True)
    assert _near(rush["saved_a_cast"]["counted_casts_alone"], -0.1349)


# ── toughness keeps ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "name",
    [
        "Rimrock Knight",  # Boulder Rush, +2/+0
        "Turn Inside Out",  # +3/+0: its band has no such member, its row pooled has
        "Felonious Rage",  # +2/+0 and haste
        "Wild Ride",  # +3/+0 and haste, a sorcery
        "Fake Your Own Death",  # +2/+0; its return is counted beside it
        "Bulk Up",  # doubled power: +X/+0
    ],
)
def test_a_pump_of_power_alone_saves_nobody(name):
    """All combat damage is dealt at once (CR 510.2): a creature that hits harder dies as
    before. The one such card of the run, a copy seen: -.0768."""
    got = _got(name)
    kept = {round(p.kept, 4) for p in got.parts if p.row}
    assert kept == {-0.0768}


@pytest.mark.parametrize(
    ("name", "kept"),
    [
        ("Giant Growth", 0.223461),  # +3/+3
        ("Titanic Growth", 0.223461),  # +4/+4
        ("Killian's Confidence", 0.12592),  # +1/+1
        ("Yip Yip!", 0.21404 + 0.0130),  # +2/+2 in its own band, and its rider
        ("Uncaged Fury", 0.139375),  # +1/+1 and double strike
        ("Quick Draw", 0.340667),  # +1/+1 and first strike
        ("The Chase Is On", 0.307892),  # +3/+0, first strike keeps it (CR 702.7b)
    ],
)
def test_the_creatures_kept_go_by_the_toughness_given(name, kept):
    assert abs(_got(name).kept - kept) < 0.002


def test_no_toughness_beside_a_keyword_nobody_cast_reads_the_pump_of_all():
    """Venomous Words, +2/+0 and deathtouch: no such pump in the run (those of no
    toughness with a keyword all give first strike): the pump of all's, -.1273."""
    got = _got("Scathing Shadelock")
    assert _near(got.kept, -0.1273)
    assert "PG.1" in _quick(got)


def test_double_strike_keeps_what_its_own_card_keeps():
    """Uncaged Fury, the one double strike pump counted (1,469 casts): .139 a copy
    seen. Twice the Rage, double strike with no toughness, reads it too (its share of
    the casts, .76), never first strike's .308; a stand-in that says it reads HIGH."""
    cells = tr.trick_inputs()["rows"]["R2|strike"]["split"]["saved_by_keyword"]
    (counted,) = cells["doublestrike"].values()
    assert (counted["single_casts"], counted["read"]) == (1469, True)
    name = "Two-Headed Hunter // Twice the Rage"
    got = _got(name)
    assert _near(got.kept, 0.139375)
    assert "PG.2" in _quick(got)
    assert abs(_by_ways(name, im.LIMITED, "yours, kept by a trick") - 0.106) < 0.002


def test_a_roles_toughness_saves_the_creature_that_turn():
    """Monstrous Rage, "+2/+0 ... create a Monster Role token attached to it": the
    Role's +1/+1 is on that creature before damage, so it keeps as one toughness does."""
    assert _near(_got("Monstrous Rage").kept, 0.12592)


# ── power deals ────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("name", ["Shield Wall", "Rookie Mistake"])
def test_a_pump_of_toughness_alone_deals_and_kills_nothing(name):
    """+0/+2: a creature deals damage equal to its power (CR 510.1a)."""
    got = _got(name)
    assert (got.kills, got.damage) == (0, 0)
    assert _near(got.kept, 0.223461)


def test_toughness_beside_hexproof_is_the_saves_alone():
    """Chase Inspiration, +0/+3 and hexproof: nothing dealt, nobody killed, and the
    creature kept is the protection number's: an answered zero with its word."""
    got = _got("Chase Inspiration")
    assert (got.kills, got.kept, got.damage) == (0, 0, 0)
    assert tr.NO_POWER in got.words
    assert tr.NO_POWER in ability_classes.ZERO_ANSWERS


def test_two_creatures_that_each_get_their_own_both_happen():
    """Martial Glory, "+3/+0 ... target creature gets +0/+3": both raises happen, on one
    creature or on two, and add (never a +2/+2, never the mean): kept -.0768 + .2140,
    killed .0878 + 0, dealt .3523 + 0; on every board."""
    got = _got("Martial Glory")
    assert _near(got.kept, -0.076833 + 0.21404)
    assert _near(got.kills, 0.087841)
    assert _near(got.damage, 0.352259)
    brawl = tr.tricks(testkit.test_card("Martial Glory"), im.BRAWL)
    (part, _other) = brawl.parts
    assert _near(brawl.damage, 0.352259 * part.times)


@pytest.mark.parametrize("name", ["Octopus Form", "Killian's Confidence"])
def test_a_pump_of_one_power_reads_halfway_to_the_counted_two(name):
    """+1/+1: nothing was counted at one power alone. Half of the +2/+2 pumps' .0878
    killed and .3523 life, not the pooled .093 and .66."""
    got = _got(name)
    assert _near(got.kills, 0.087841 / 2)
    assert _near(got.damage, 0.352259 / 2)


def test_first_strike_and_one_power_deals_as_the_counted_one_did():
    """Coordinated Assault, +1/+0 and first strike: .133 life, the counted +1/+1's."""
    got = _got("Coordinated Assault")
    assert _near(got.damage, 0.133408)
    assert "PG.6" in _quick(got)


# ── by keyword and power ───────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "kills", "damage"),
    [
        ("Jump Scare", 0.082552, 0.359689),  # +2/+2 and flying
        ("Mordenkainen's Polymorph", 0.082552, 0.359689),  # a rise to 4/4, flying
        ("Awaken the Bear", 0.1105, 1.242392),  # +3/+3 and trample
        ("Bestow Greatness", 0.086744, 1.885536),  # +4/+4 and trample
        ("Quick Draw", 0.108313, 0.133408),  # +1/+1 and first strike
        ("Uncaged Fury", 0.088564, 1.49246),  # +1/+1 and double strike
        ("Pillar Launch", 0.134248, 0.228239),  # +2/+2 and reach
        ("High Stride", 0.132289, 0.047127),  # +1/+3 and reach
        ("Ancestral Anger", 0.107597, 1.348858),  # +X/+0 and trample: every power
    ],
)
def test_what_a_pump_deals_goes_by_its_keyword_and_its_power(name, kills, damage):
    got = _got(name)
    assert _near(got.kills, kills)
    assert _near(got.damage, damage)


@pytest.mark.parametrize(
    ("name", "row"),
    [
        ("Assault Strobe", "PG.2"),  # double strike alone: +1/+1 and it was counted
        ("Killian's Confidence", "PG.5"),  # +1/+1: half the counted two
        ("Angelic Blessing", "PG.3"),  # +3/+3 and flying: +2/+2 and it was
        ("Storm the Seedcore", "PG.2"),  # trample alone
    ],
)
def test_a_stand_in_says_which_way_it_errs(name, row):
    got = _got(name)
    assert row in _quick(got)
    ways_it_errs = {"PG.2": "high", "PG.3": "low", "PG.5": "high"}
    assert qp.row(row)["direction"] == ways_it_errs[row]


# invariant: the base has no stand-in at all; it fails when a counted cell is marked as one
def test_a_cell_the_run_counted_has_no_stand_in():
    for name in ("Jump Scare", "Giant Growth", "Bestow Greatness", "Quick Draw"):
        assert not _quick(_got(name)) & {"PG.1", "PG.2", "PG.3"}


# ── a keyword beside the pump that is read without it ──────────────────────────────
def _by_ways(name: str, board: im.Board, part: str) -> float:
    figures = fm.figures_of(fm.by_name("boost"), testkit.test_card(name), board, None)
    return next(f.value for f in figures if f.part == part)


def _paid(name: str, board: im.Board) -> tuple[tr.Tricks, float]:
    """The trick number of the way that pays, and its share of the casts by the damage
    of the row counted on a pump of all (or of the pump itself)."""
    card = testkit.test_card(name)
    given = ways.given_ways(card, board)
    paying = given.paying() if given else ways.card_ways(card, board)[-1]
    got = tr.tricks(*paying)
    whole = tr.tricks(card, board).parts
    first, mine = (
        next(p for p in parts if tr.KEYWORD_BESIDE not in p.marks)
        for parts in (whole, got.parts)
    )
    return got, mine.damage / first.damage


def test_first_strike_for_one_creature_of_a_pump_of_all_is_read_where_it_is_paid():
    """Valley Rally: all get +2/+0, and "if the gift was promised, target creature you
    control gains first strike": one creature kept as a +2/+0 with first strike keeps
    (.3079) and no longer as one without (-.0768), on the promised casts alone."""
    got, share = _paid("Valley Rally", im.LIMITED)
    assert 0.3 < share < 0.7
    (beside,) = [p for p in got.parts if tr.KEYWORD_BESIDE in p.marks]
    assert _near(beside.kept, (0.307892 + 0.076833) * share)
    assert (beside.kills, beside.damage) == (0, 0)
    assert "PG.4" in {name for name, _said in beside.inputs}
    kept = _by_ways("Valley Rally", im.LIMITED, "yours, kept by a trick")
    assert _near(kept, -0.1273 + (0.307892 + 0.076833) * share)


def test_trample_beside_double_strike_deals_what_trample_adds():
    """Team Tactics: double strike, "and if this spell was cast using teamwork, that
    creature also gains trample": a +2/+2 with trample dealt .8621, one without .3523."""
    got, share = _paid("Team Tactics", im.LIMITED)
    assert 0.6 < share < 1
    (beside,) = [p for p in got.parts if tr.KEYWORD_BESIDE in p.marks]
    assert _near(beside.damage, (0.862068 - 0.352259) * share)
    assert (beside.kills, beside.kept) == (0, 0)
    whole = _by_ways("Team Tactics", im.LIMITED, "theirs, a trick's damage")
    assert _near(whole, 1.49246 + (0.862068 - 0.352259) * share)


def test_a_keyword_for_one_beside_a_pump_of_all_needs_no_price():
    """How to Start a Riot, menace for one and +2/+0 for all: menace's pumps were too
    few, so evasion's row (.8459) less a plain +2/+0's (.6624)."""
    got = _got("How to Start a Riot")
    assert _near(got.damage, 1.6718 + 0.845866 - 0.662425)


# invariant: a keyword of the group its unit's row is read by stays in that row
@pytest.mark.parametrize(
    "name", ["Jump Scare", "Uncaged Fury", "Full Bore", "Yip Yip!"]
)
def test_a_keyword_its_row_holds_is_added_by_nothing(name):
    assert not any(tr.KEYWORD_BESIDE in p.marks for p in _got(name).parts)
