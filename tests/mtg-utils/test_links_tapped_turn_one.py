"""A tapped land's own turn 1, measured (ADR-0070's amendment "a tapped land's turn
one is measured"; the owner's decision 23): the as-played price reads, on own turn 1,
the share of turn-1 tapped drops that cost a mana with a use, each kind on its own
hand mix (``data/tapped_land_price.json``'s ``price.as_played_turn1`` and each
conditional kind's turn-1 ``a``), CARRIED; a kind with no turn-1 cell reads what it
read before, and the forced ``use(1)`` is unchanged. Real cards only; numbers through
the public entry (``mana_made``) inside a two-sided range around a value computed by
hand from the file (``~/mtg/tuner-work/cause-graph/impact/tapped-turn1-measured/
hand-values.txt``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils._analysis.links.mana import TAPPED_ENTRY, card_mana_links
from mtg_utils._analysis.links.mana_impact import (
    mana_made,
    tapped_entry_status,
    tapped_price_on,
)
from mtg_utils.card_classify import tapped_land_price
from mtg_utils.testkit import test_card

BOARDS = (LIMITED, BRAWL, COMMANDER)
TOL = 0.0005


def _tapped(name: str) -> list:
    return [
        link for link in card_mana_links(test_card(name)) if link.kind == TAPPED_ENTRY
    ]


# ── the file: the run's cells and the re-derived figure ─────────────────────────


def test_the_file_holds_the_turn_one_cells_and_the_re_derived_figure():
    data = tapped_land_price()
    k1 = data["price"]["as_played_turn1"]
    assert (k1["pooled"], k1["drops"], k1["status"]) == (0.118565, 2926695, "carried")
    assert k1["parts"]["hand_mix"] == "measured"
    known = data["known_answers"]["as_played_turn1_K1"]
    assert (known["value"], known["drops"]) == (0.118171378, 2926695)
    assert round(known["numerator"] / known["drops"], 9) == known["value"]
    # the forced ceiling it replaces on turn 1 stays in the file
    assert data["price"]["use"]["1"] == 0.241617
    cells = {
        kind: row["by_turn"]["1"]
        for kind, row in data["conditional_as_played"].items()
        if "1" in row["by_turn"]
    }
    assert sorted(cells) == [
        "basic_any",
        "equip",
        "leg_cre",
        "life_le",
        "mount_vehicle",
        "other_ge",
        "reveal",
        "sub_any",
    ]
    assert all(c["status"] == "carried" and c["a"] is not None for c in cells.values())
    assert (cells["reveal"]["a"], cells["sub_any"]["a"]) == (0.215288, 0.093603)


# ── the number: own turn 1 reads the measured cell ──────────────────────────────

#: By hand from the file (hand-values.txt): AS PLAYED, ``-sum_t q(t) x
#: as_played(t)`` for a land that always enters tapped, turn 1 the K1 cell;
#: ``-T_k x sum_t r_k(t) x a_k(t)`` for a conditional kind, turn 1 its own cell; the
#: same on every board (the as-played price reads no board). BEFORE: turn 1 read
#: use(1) (``test_links_tapped_entry.py``'s hand values).
HAND = {
    "Azorius Guildgate": (-0.292460, -0.339692),
    "Glacial Fortress": (-0.047626, -0.077616),
    "Port Town": (-0.187331, -0.193847),
    "Spirebluff Canal": (-0.138541, -0.138541),
}


@pytest.mark.parametrize("name", sorted(HAND))
def test_mana_made_reads_turn_one_measured_by_hand(name):
    """``mana_made``, the public entry, inside a two-sided range around the hand
    value on each board; the turn-1 cell moved it off the old value (a fast land,
    with no turn-1 tapped drop, unchanged to the last digit)."""
    now, before = HAND[name]
    for board in BOARDS:
        got = mana_made(test_card(name), board)
        assert now - TOL < got < now + TOL, (name, board.name, got)
        if now != before:
            assert not before - TOL < got < before + TOL, (name, board.name, got)


def test_a_fast_land_is_unchanged_to_the_last_digit():
    """A fast land's row has no turn-1 cell (no tapped drop on turn 1): its
    price is the old one, digit for digit."""
    row = tapped_land_price()["conditional_as_played"]["other_le"]
    assert "1" not in row["by_turn"]
    want = -row["tapped_share"] * sum(
        cell["r"] * cell["a"] for cell in row["by_turn"].values()
    )
    for board in BOARDS:
        assert mana_made(test_card("Spirebluff Canal"), board) == want


def test_the_forced_seam_is_unchanged():
    """``tapped_price_on(turn, "use")`` (the forced price other code reads: the
    asked-mana price, a shock land's life) reads the file's ``use`` table on
    every turn, turn 1 included; only the as-played read's turn 1 moved."""
    price = tapped_land_price()["price"]
    for turn in range(1, len(price["use"]) + 1):
        assert tapped_price_on(turn, "use") == price["use"][str(turn)]
    assert tapped_price_on(1) == price["as_played_turn1"]["pooled"]
    assert tapped_price_on(1, "as_played") == price["as_played_turn1"]["pooled"]
    assert tapped_price_on(1) != price["use"]["1"]


def test_a_shock_lands_turn_one_life_still_reads_use():
    """A shock land's life (``life_impact``: 2 life on each land-drop turn,
    weighted by the forced ``use(t)``) is unchanged: its turn 1 still reads
    use(1): the shock land amendment's hand values, Brawl / Commander; limited reads
    the counted share of the plays (``test_links_tapped_entry.py``)."""
    for board, want in zip(
        BOARDS, (-0.4294, -1.029152, -0.975198), strict=True
    ):  # repinned: Brawl length 8.225 (slice L)
        got = life_moved(test_card("Hallowed Fountain"), board)
        assert want - TOL < got.yours < want + TOL, (board.name, got)


# ── the status: carried where turn 1 reads the measured cell ────────────────────


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Azorius Guildgate", "carried", "carried"),
        ("Glacial Fortress", "carried", "carried"),
        ("Port Town", "carried", "carried"),
        ("Spirebluff Canal", "measured", "carried"),
    ],
)
def test_status_is_carried_where_turn_one_reads_the_measured_cell(name, limited, brawl):
    (link,) = _tapped(name)
    card = test_card(name)
    assert tapped_entry_status(link, card, LIMITED) == limited
    assert tapped_entry_status(link, card, BRAWL) == brawl
    assert tapped_entry_status(link, card, COMMANDER) == brawl
