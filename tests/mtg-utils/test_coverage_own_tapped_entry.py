"""A card's own tapped entry is read where the mana number reads it (slice TS1).

The mana number holds a card's activated mana abilities a turn when the card itself
enters tapped (``mana_impact._wait``: ``ManaLink.enters_tapped`` and delivery
``activated``; CR 614.1d and 603.6d: "[This permanent] enters tapped" is a static
ability whose effect is a replacement; CR 107.5: an already tapped permanent can't pay
{T}). The coverage row (``families.card_row``) places that link's row on the {T} unit;
this slice places a copy on the face's own unconditional tapped-entry replacement too,
so that unit is read by the number that already prices it. Nothing else moves: a land
face (the land drop's own tapped entry), a conditional entry, a unit that does more than
the tap, a creature or another {T} ability's card with no mana link, a replacement that
taps other permanents. Real cards from the testkit's snapshot.
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links.impact import BOARDS, on_curve
from mtg_utils._card_ir.trees import trees_for
from mtg_utils._proof_kit import coverage as cv

CRYPTOLITH = "Cryptolith Fragment // Aurora of Emrakul"


def _row(name: str) -> dict:
    return families.card_row(testkit.test_card(name))


def _unit(row: dict, face: str, unit: int) -> dict:
    (got,) = [u for u in row["units"] if u["face"] == face and u["unit"] == unit]
    return got


def _mana(u: dict) -> list[dict]:
    return [lk for lk in u["links"] if lk["family"] == "mana"]


def _ability(name: str, face: str, unit: int) -> cv.Ability:
    (got,) = [
        a
        for a in cv.classify(_row(name))
        if a.face == face and a.unit == unit and not a.keyword
    ]
    return got


# ── (i) a rock: its entry reads the mana number (each fails on the base: there the
# replacement held no link and was E, the card partly) ─────────────────────────────
@pytest.mark.parametrize(
    ("name", "tap", "entry"),
    [
        ("Worn Powerstone", 0, 1),
        ("Coldsteel Heart", 0, 1),
        ("Firemind Vessel", 0, 1),
        ("Five Hundred Year Diary", 0, 2),
    ],
)
def test_a_rock_s_own_tapped_entry_is_read_by_its_mana_number(name, tap, entry):
    row = _row(name)
    (placed,) = _mana(_unit(row, name, tap))
    (mirrored,) = _mana(_unit(row, name, entry))
    assert placed["state"] == "sized"
    assert mirrored == {**placed, "why": families.OWN_ENTRY_WAIT}
    assert _ability(name, name, entry).cls == cv.A
    assert cv.card_class(cv.classify(row)) == "covered"


def test_every_mana_row_of_the_face_is_read_on_the_entry_once():
    """Obsidian Obelisk: two mana links on two {T} units, each once on the entry."""
    name = "Obsidian Obelisk"
    row = _row(name)
    placed = [lk for i in (0, 1) for lk in _mana(_unit(row, name, i))]
    mirrored = _mana(_unit(row, name, 2))
    assert len(placed) == 2
    assert mirrored == [{**lk, "why": families.OWN_ENTRY_WAIT} for lk in placed]


def test_an_unsized_rock_s_entry_takes_the_mana_number_s_word():
    """Cryptolith Fragment on a board with no arrival table, where no turning is counted:
    its mana link is unsized with its own word; the entry is Z with that word (never
    "covered", never the slice's word), the card stays partly."""
    row = families.card_row(testkit.test_card(CRYPTOLITH), on_curve(BOARDS["limited"]))
    (placed,) = _mana(_unit(row, "Cryptolith Fragment", 0))
    assert placed["state"] == "unsized"
    assert placed["why"]
    abilities = cv.classify(row)
    (got,) = [a for a in abilities if (a.face, a.unit) == ("Cryptolith Fragment", 2)]
    assert got.cls == cv.Z
    assert got.reasons == (f"mana: {placed['why']}",)
    assert cv.card_class(abilities) == "partly"


def test_a_rock_that_turns_over_is_sized_on_the_turns_before_it_does():
    """Cryptolith Fragment on limited, read a face at a time (``links.faces``): its mana
    is sized, and its tapped entry is read where that number waits."""
    row = _row(CRYPTOLITH)
    placed = _mana(_unit(row, "Cryptolith Fragment", 0))
    assert placed
    assert {lk["state"] for lk in placed} == {"sized"}
    assert _mana(_unit(row, "Cryptolith Fragment", 2)) == [
        {**lk, "why": families.OWN_ENTRY_WAIT} for lk in placed
    ]


def test_the_readout_no_longer_lists_the_entry_as_unread():
    """The value readout reads the same rows: Worn Powerstone's entry leaves its
    "not read" list on every board, and the card reads covered."""
    rec = testkit.test_card("Worn Powerstone")
    for board in BOARDS.values():
        r = vr.card_readout(rec, board)
        assert r.coverage == "covered"
        assert not [x for x in r.not_read if x.ability == "unit 1"]


# ── (ii) what stays open (each holds on the base on purpose; a mutation fails it) ──
# invariant: a land face's own tapped entry keeps the land drop's one row
def test_a_land_s_own_tapped_entry_keeps_the_land_drop_s_row():
    """Gateway Plaza: its entry holds its own TAPPED_ENTRY row only, no copy of the {T}
    unit's land-drop row; the card stays covered (the land drop)."""
    name = "Gateway Plaza"
    row = _row(name)
    assert [(lk["state"], lk["why"]) for lk in _mana(_unit(row, name, 2))] == [
        ("sized", "")
    ]
    assert cv.card_class(cv.classify(row)) == "covered (the land drop)"


# invariant: an entry that also puts counters on the card types more than the wait
def test_an_entry_with_counters_stays_open():
    """Arixmethes, Slumbering Isle: "enters tapped with five slumber counters" holds
    the counters the mana number does not read: the unit stays E with no mana row."""
    name = "Arixmethes, Slumbering Isle"
    row = _row(name)
    assert _mana(_unit(row, name, 0))  # the {T} unit's sized mana row
    assert not _mana(_unit(row, name, 3))
    assert _ability(name, name, 3).cls == cv.E


# invariant: a card entering tapped with no mana link is not the mana number's; nor is
# an entry that is not what holds the mana link's wait
@pytest.mark.parametrize(
    ("name", "entry"),
    [
        ("Alley Assailant", 1),  # a creature: its body reads the entry (batch B5)
        ("Karn's Sylex", 2),  # another {T} ability (P1 T/O)
        ("Authority of the Consuls", 1),  # opponents' creatures enter tapped (P2)
        # "{2}, {T}, Sacrifice: Add two mana": a mana ability that asks mana waits a
        # turn whatever the entry (``mana_impact.waits_for_its_entry``)
        ("Terrarion", 2),
    ],
)
def test_a_tapped_entry_no_mana_number_reads_stays_open(name, entry):
    u = _unit(_row(name), name, entry)
    assert not _mana(u)
    if name == "Authority of the Consuls":
        # it holds the taps family's link (opposing creatures enter tapped), no mana
        # link: the unit is covered by that number, not the mana number's
        assert {lk["family"] for lk in u["links"]} == {"taps"}
        assert _ability(name, name, entry).cls == cv.A
        return
    assert not u["links"]
    if name in ("Karn's Sylex", "Terrarion"):
        # a card that is no creature and enters tapped: a drawback the refit learns
        assert _ability(name, name, entry).cls == cv.W
        return
    if name == "Alley Assailant":
        # covered by the creature body's number (half its first turn's rent, as it
        # cannot block on the next turn), still not the mana number's
        assert _ability(name, name, entry).cls == cv.A
        return
    assert _ability(name, name, entry).group == "replacement:SetTapState"


@pytest.mark.parametrize(
    ("name", "units"),
    [
        ("Worn Powerstone", [1]),
        ("Gateway Plaza", [2]),  # the read itself takes a land; card_row leaves it
        ("Canopy Vista", []),  # "unless you control two or more basic lands"
        ("Authority of the Consuls", []),  # it taps other permanents
        ("Arixmethes, Slumbering Isle", []),  # the tap and counters
    ],
)
def test_own_tapped_entries_is_the_unconditional_tap_alone(name, units):
    (tree,) = [t for t in trees_for(dict(testkit.test_card(name))) if t.name == name]
    assert families._own_tapped_entries(tree) == units
