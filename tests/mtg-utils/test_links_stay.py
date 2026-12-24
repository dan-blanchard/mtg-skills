"""The stay per copy (Dan's ruling of 2026-12-01 on E32 and its review): on
limited a creature or another permanent stays by its class, mana value and
cast turn, per COPY (``Board.stay_by_copy``, ``data/stay.json``, written by
``~/mtg/tuner-work/cause-graph/impact/e32_stay_table.py``), not by E29's id
presence pooled over mana value. Mana creatures, rocks, planeswalkers, lands
and tokens keep their own stays; Brawl and Commander, and ``on_curve`` boards,
are untouched.

The hand values: the turns a card is out, from the turn it can first be cast,
are a creature's or other permanent's ``turns_out`` on limited, which moved as
below (before the slice | with the stay per copy; own turns per seen copy):

    creature mv 1, from the turn after the cast (wait 1)   2.51747 | 2.52927
    creature mv 3, wait 1                                  1.57423 | 1.47508
    creature mv 5, from the cast (wait 0)                  1.76116 | 1.61355
    other mv 3, wait 1                                     2.03651 | 2.11802

A repeatable ability counted each turn the card is out moves by that ratio;
the stay-free part of its number (the use rate, the creatures it takes) is the
value before the slice over the old turns out. Each value before the slice is
the number on the board with the stay per copy left out (E29's stay, as
before), pinned to its pre-slice figure."""

from __future__ import annotations

import json
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import mana_impact
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_class,
    bodies,
    on_curve,
    printed_value,
    stays_as,
    turns_out,
)
from mtg_utils._analysis.links.labels import creature_removals
from mtg_utils.testkit import test_card

#: The board as it read before the slice: E29's stay by class and cast turn.
BEFORE = replace(LIMITED, stay_by_copy=())


def _between(got: float, hand: float, rel: float) -> None:
    assert hand * (1 - rel) < got < hand * (1 + rel), (got, hand)


#: E32's measured own turns in play per seen copy (column (i), the copy's own
#: cast stint, own turns 1..20 at the end; cost-feature cards and Rooms left
#: out): ``e32-presence.json``, re-derived by the review (``review-e32/out/
#: review.txt`` A1, C1).
E32_CREATURE = {
    1: 3.423,
    2: 2.794,
    3: 2.291,
    4: 1.941,
    5: 1.6470,
    6: 1.3106,
}  # from the code
E32_OTHER = {
    (0, 1): 2.993,
    (2,): 3.104,
    (3,): 2.865,
    (4,): 2.2372,
    (5,): 1.760,
}  # from the code


def test_the_package_table_reads_e32s_measured_turns_within_one_percent():
    """``turns_out`` on limited, through what real cards are read as (a
    creature, an artifact), against E32's measured turns in play per seen copy:
    within 1% for creatures of mana value 1 to 6 and other permanents of 0 to 5
    (a pooled mana value 0 / 1 weighted by its seen copies, from the table)."""
    table = json.loads(files("mtg_utils").joinpath("data/stay.json").read_text())
    cells = table["cells"]
    for cls in ("creature", "other"):
        for mv in range(8):
            rows = table["stay_by_copy"][f"{cls}|{mv}"]
            assert sorted(int(s) for s in rows) == list(range(1, 21))
            assert all(len(rows[str(s)]) == 21 - s for s in range(1, 21))
            assert all(v is None or 0 <= v <= 1 for r in rows.values() for v in r)
    assert cells["other|0"]["pooled"]
    assert cells["other|0"]["mana_values"] == [0, 1]
    assert cells["other|6"]["mana_values"] == [6, 7]
    creature = stays_as(test_card("Grizzly Bears"))
    other = stays_as(test_card("Mind Stone"))
    assert (creature, other) == ("creature", "other")
    for mv, measured in E32_CREATURE.items():
        _between(turns_out(mv, LIMITED, creature), measured, 0.01)
    for mvs, measured in E32_OTHER.items():
        seen = cells[f"other|{mvs[0]}"]["seen_by_mana_value"]
        total = sum(seen[str(mv)] for mv in mvs)
        got = sum(turns_out(mv, LIMITED, other) * seen[str(mv)] for mv in mvs) / total
        _between(got, measured, 0.01)


@pytest.mark.parametrize(
    ("name", "number", "before", "ratio"),
    [
        # "{R}, {T}, Exile two cards from your graveyard: 2 damage to any
        # target": mana value 1; a {T} ability waits out summoning sickness
        # (CR 302.6): 0.47776 x 2.52927 / 2.51747 = 0.48000
        ("Grim Lavamancer", "removal", 0.47877, 2.52927 / 2.51747),  # from the code
        # "{T}: This creature deals 1 damage to any target.": mana value 3,
        # wait 1: 0.26256 x 1.47508 / 1.57423 = 0.24603 (the review's
        # independent run-time swap: 0.263 -> 0.246, -6.4%)
        ("Prodigal Pyromancer", "removal", 0.26381, 1.47508 / 1.57423),  # from the code
        # "Haste / {T}: Create a token that's a copy of target nonlegendary
        # creature you control": mana value 5, haste lets its {T} ability be
        # used the turn it comes out (CR 702.10c), wait 0:
        # 0.71785 x 1.61355 / 1.76116 = 0.65768
        (
            "Kiki-Jiki, Mirror Breaker",
            "bodies",
            0.73281,
            1.61355 / 1.76116,
        ),  # from the code
        # "At the beginning of your upkeep, you may create a 0/1 colorless
        # Eldrazi Spawn creature token": an enchantment of mana value 3 whose
        # upkeep (CR 500.1, 501.1: before the main phase it is cast in) comes
        # the turn after: one body each turn out from then, 2.03651 -> 2.11802
        ("Awakening Zone", "bodies", 2.03651, 2.11802 / 2.03651),
    ],
)
def test_a_repeatable_ability_moves_with_its_class_and_mana_value(
    name, number, before, ratio
):
    card = test_card(name)
    read = creature_removals if number == "removal" else bodies
    _between(read(card, BEFORE), before, 0.0005)
    _between(read(card, LIMITED), before * ratio, 0.005)
    # Brawl and Commander have no such measure: unchanged
    assert BRAWL.stay_by_copy == COMMANDER.stay_by_copy == ()


@pytest.mark.parametrize(
    ("name", "number", "board", "hand"),
    [
        # "{T}: Add {G}.": a mana creature, on its own curve
        ("Llanowar Elves", "mana", LIMITED, 2.951581909522512),  # from the code
        (
            "Llanowar Elves",
            "mana",
            COMMANDER,
            3.1893440744160686,
        ),  # repinned: hold's level (slice H)
        # "{T}: Add {C}.": a rock, on its own curve
        ("Mind Stone", "mana", LIMITED, 3.7793316883978907),  # from the code
        (
            "Mind Stone",
            "mana",
            COMMANDER,
            4.5097253019284,
        ),  # repinned: hold's level (slice H)
        # "Destroy target creature.": a one-shot kill spell
        ("Murder", "removal", LIMITED, 0.7246708499999998),
        # "When this creature enters, destroy target creature an opponent
        # controls.": a one-shot enters trigger
        (
            "Ravenous Chupacabra",
            "removal",
            LIMITED,
            0.7276811999999997,
        ),  # from the code
        # a land's own ability ("{1}{R}, {T}: Create a 0/1 red Kobold"): lands
        # keep their stay
        ("Kher Keep", "bodies", LIMITED, 0.7251104123100961),
        # "When this creature enters, you and target opponent each create a
        # tapped Powerstone token.": the token's mana keeps the token's stay
        # (1.8905 before the slice; 2.2941 since the token is read in play
        # from the turn it is made: ADR-0070's amendment "a one-off use is
        # counted where its card is still out", part 3)
        ("Thran Spider", "mana", LIMITED, 2.3064255000012350),  # from the code
        # the Commander board: no stay per copy
        (
            "Prodigal Pyromancer",
            "removal",
            COMMANDER,
            0.4041515571044344,
        ),  # repinned: hold's level (slice H)
        (
            "Kiki-Jiki, Mirror Breaker",
            "bodies",
            COMMANDER,
            0.665811266489749,
        ),  # repinned: hold's level (slice H)
    ],
)
def test_what_keeps_its_own_stay_is_unchanged(name, number, board, hand):
    """Each hand value is the card's number before the slice (Thran Spider's
    as moved since by its token's lasting mana)."""
    card = test_card(name)
    read = {
        "mana": mana_impact.mana_made,
        "removal": creature_removals,
        "bodies": bodies,
    }[number]
    assert hand - 1e-9 < read(card, board) < hand + 1e-9


def test_a_land_reads_its_own_land_rows_outside_limited():
    land = test_card("Kher Keep")
    assert stays_as(land) == "other_land"
    # LOGIC CHANGED: hold's level (slice H): a land is its own arrival class now
    # ("land", the level's cell with factor 1), no longer the other permanent's
    assert arrival_class("other_land") == "land"
    assert printed_value(land) == 0
    # a land of mana value 0 reads E29's stay, not the per-copy table's
    # "other|0" row (whose cards are artifacts and enchantments)
    assert turns_out(0, LIMITED, "other_land") == turns_out(0, BEFORE, "other")
    assert turns_out(0, LIMITED, "other_land") != turns_out(0, LIMITED, "other")


def test_an_on_curve_board_keeps_the_composed_stay():
    board = on_curve(LIMITED)
    assert board.stay_by_copy == board.stay_by_cast_turn == ()
    assert turns_out(5, board, "creature") == turns_out(5, on_curve(BEFORE), "creature")
