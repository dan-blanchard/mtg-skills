"""Bodies that are not the creature printed (ADR-0070's amendment "bodies with no
number", rows B1.1 to B1.5 of ``data/quick_pass.json``): each reading through the
public ``presence`` on real cards, inside a two-sided range around a value computed
by hand from the pinned files before the code
(``~/mtg/tuner-work/cause-graph/impact/bodies-unread/planner/hand.py``, ``hand3.py``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.creature_body import (
    CANT_ATTACK,
    SIZE,
    STAR_SIZE,
    TOUGHNESS_ZERO,
    card_body,
)
from mtg_utils._analysis.links.impact import BOARDS, BRAWL, LIMITED
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "board", "hand", "row"),
    [
        # a 0/0 that enters with three +1/+1 counters: a 3/3 with vigilance for two
        (
            "Faithful Watchdog",
            "limited",
            15.724451,
            "B1.1",
        ),  # from the code  ; the curve by size, 2026-12-24
        (
            "Faithful Watchdog",
            "brawl",
            13.820493,
            "B1.1",
        ),  # the curve by size, 2026-12-24
        # */* the lands you control: large from the turn it is cast (a 5/5 on turn 5)
        (
            "Harmonious Grovestrider",
            "limited",
            13.664755,
            "B1.2",
        ),  # from the code  ; the curve by size, 2026-12-24
        (
            "Harmonious Grovestrider",
            "brawl",
            10.525599,
            "B1.2",
        ),  # the curve by size, 2026-12-24
        # a 4/2 with crew 2, less a small creature (gross it would read above 10)
        # crewed on no turn it is tapped for its own mana (CR 107.5, 508.1f): out 2.88
        # turns, crewed on .91 of the later ones, its mana used on .53 of them falling
        # to .1; 4.84 points less the .25 of its crewed turns
        ("Veloheart Bike", "limited", 3.614504, "B1.3"),
        # crewed on .46 to .73: most of its taps fall on turns nobody crews it
        ("Veloheart Bike", "brawl", 2.991496, "B1.3"),
        # 3+: a 6/5 flier once charged, less the creature tapped
        (
            "Galvanizing Sawship",
            "limited",
            10.0766,
            "B1.4",
        ),  # the curve by size, 2026-12-24
        (
            "Galvanizing Sawship",
            "brawl",
            7.0171,
            "B1.4",
        ),  # the curve by size, 2026-12-24
        # a 2/3 that can't attack without another artifact (the counted chance
        # by turn since the packet p3-worth, .7 before)
        (
            "Mouser Mark III",
            "limited",
            12.3889,  # another artifact in TMT: .41 .57 .66 .71 of turns 3 to 6
            "R2T.S1.w3",
        ),  # from the code  ; the curve by size, 2026-12-24
        (
            "Mouser Mark III",
            "brawl",
            10.5314,
            "R2T.S1.w3",
        ),  # the curve by size, 2026-12-24
        # "can't attack or block unless": the whole 3/6 double striker on the turns
        # three other creatures are there (counted by turn; .7 before)
        (
            "Oketra the True",
            "limited",
            5.6136,
            "R2T.S1.w3",
        ),  # from the code  ; the curve by size, 2026-12-24
        (
            "Oketra the True",
            "brawl",
            3.5766,
            "R2T.S1.w3",
        ),  # the curve by size, 2026-12-24
        # a counter a colour of mana spent: a 2/2, not the five of its identity
        (
            "Chamber Sentry",
            "limited",
            9.2120,
            "B1.1",
        ),  # from the code  ; the curve by size, 2026-12-24
        ("Chamber Sentry", "brawl", 7.6310, "B1.1"),  # the curve by size, 2026-12-24
    ],
)
def test_a_body_that_is_not_the_creature_printed_by_hand(name, board, hand, row):
    card = test_card(name)
    got = bp.presence(card, BOARDS[board])
    assert hand * 0.999 < got.value < hand * 1.001
    assert got.status == qp.QUICK
    assert bp.quick_rows(card_body(card)) == (row,)
    assert qp.row(row)["mark"] in got.marks


# invariant: a printed creature reads what it read before
def test_a_printed_creature_does_not_move():
    card = test_card("Grizzly Bears")
    assert (
        11.744723 < bp.presence(card, LIMITED).value < 11.744743
    )  # from the code  ; the curve by size, 2026-12-24
    assert (
        10.328496 < bp.presence(card, BRAWL).value < 10.328498
    )  # the curve by size, 2026-12-24
    assert bp.presence(card, LIMITED).status == "measured"


def test_a_vehicle_with_haste_attacks_only_when_crewed():
    """The Regalia's arrival attack: the cast share, the attack rate, the share
    of turns its crew is there and the unblocked share, times its power."""
    card = test_card("The Regalia")
    for board, hand in ((LIMITED, 1.343416), (BRAWL, 0.822577)):  # from the code
        got = bp.arrival_attack(card, board)
        assert hand * 0.999 < got.life < hand * 1.001
        assert got.status == qp.QUICK


# invariant: the creatures tapped for it leave it nothing on the base too
def test_a_vehicle_no_better_than_its_crew_answers_0():
    """Lumen-Class Frigate on Brawl, station 12+: the creatures tapped for it are worth
    as much (CR 702.184a)."""
    card = test_card("Lumen-Class Frigate")
    got = bp.presence(card, BRAWL)
    assert (got.value, got.status) == (0, qp.QUICK)
    row = fm.card_row(card, BRAWL)
    body = [a for a in ac.classify(row) if a.keyword == ac.BODY]
    assert [(a.cls, a.sub) for a in body] == [(ac.A, f"{ac.ZERO}: {bp.NO_BETTER}")]


@pytest.mark.parametrize("needed", [1, 2, 3, 4])
def test_more_power_is_crewed_less_often(needed):
    on = [bp.crewable(needed, LIMITED, turn) for turn in (2, 5)]
    assert 0 < on[0] < on[1] < LIMITED.at_least("yours", 1, 5)
    assert bp.crewable(needed + 1, LIMITED, 5) < on[1]


def test_the_counters_that_are_its_size_are_read_once():
    """Its own counters are the body's: the boost number reads them 0, and the ability
    is the body family's on the meter."""
    card = test_card("Faithful Watchdog")
    parts = bi.boosted(card, LIMITED).parts
    assert [(p.value, p.word) for p in parts] == [(0.0, bi.ITS_BODY)]
    units = [a for a in ac.classify(fm.card_row(card, LIMITED)) if a.unit >= 0]
    assert [(a.cls, a.families) for a in units] == [(ac.A, ac.PRESENCE)]


def test_an_x_paid_is_its_size():
    card = test_card("Hydroid Krasis")
    body = card_body(card)
    assert body.counted is not None
    assert (body.counted.key, body.counted.x_symbols) == ("x", 1)
    assert bp.kind_of(body) == "flying large"
    # its mean cast turn's mana less {G}{U}: a 4/4 flier
    assert bp.usual(body).size == 4 + 4


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Clone", TOUGHNESS_ZERO),
        ("Serra Avatar", STAR_SIZE),
        # a printed -1/-1: the sunburst counters do not make it a body to read
        ("Spinal Parasite", SIZE),
        # "unless it has five or more +1/+1 counters": the body's own growth
        ("Slumbering Dragon", CANT_ATTACK),
    ],
)
# invariant: a body no row reads keeps its unread word and reads nothing
def test_what_no_row_reads_keeps_its_word(name, word):
    got = bp.presence(test_card(name), LIMITED)
    assert (got.value, got.status, got.unread) == (0, bp.UNREAD, word)
