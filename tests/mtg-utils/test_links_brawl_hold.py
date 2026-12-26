"""The hold's level fitted to real play (ADR-0070's amendment "The hold's level
fitted to real play", slice H): ``data/arrival.json``'s Brawl and Commander rows
are slice L's modelled rows times one factor per (kind, mana value) cell, the
output of ``~/mtg/tuner-work/cause-graph/impact/brawl-hold/brawl_hold.py``
(digest pinned), so that each row's end-of-game cast share on BRAWL equals
Untapped's Historic Brawl share of seen copies cast (measured); COMMANDER takes
the same factors on its own rows (carried, the owner's decision 33). The shape by
turn is limited's model's, kept. Every hand value below is the arithmetic of
``impact/brawl-hold/hand_values.py`` over the data files (``hand_values.txt``),
never the package's output; each range excludes the value before the slice
(slice L's) except the shape's, which must not move."""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.graveyard_impact import graveyard_cards_moved
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    cast_by,
    impact,
)
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils.testkit import test_card


def _level() -> dict:
    data = json.loads(files("mtg_utils").joinpath("data/arrival.json").read_text())
    return data["level"]["cells"]


def test_the_arrival_file_is_the_scripts_byte_for_byte():
    """The hold's script wrote all but the block of the cards past the table's last row,
    which ``impact/judged-single-2/past_seven.py`` added, its rows of
    eight mana counted anew by ``impact/mend-last-look-b/eight.py``."""
    raw = files("mtg_utils").joinpath("data/arrival.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == "25035eded6f33c19c1894243135160f03c96eef1dc4348e4f1ba018daf784c0b"
    held = json.loads(raw)
    assert held.pop("past_seven")
    rest = json.dumps(held, indent=1, ensure_ascii=False) + "\n"
    digest = hashlib.sha256(rest.encode()).hexdigest()
    assert digest == "41defcef5bc8b79696f9a39691671414ff24fd62a913ccfe03a4562115d2ea2d"


def test_the_level_says_what_it_is():
    """The measured cells say so; removal, sweep and adventure rows take the
    instant-or-sorcery cell's factor, stated (the owner's decision 44)."""
    data = json.loads(files("mtg_utils").joinpath("data/arrival.json").read_text())
    assert data["inputs_brawl_hold"]["brawl-seen-cast/brawl_seen_cast.json"] == (
        "ff65052e8463e34dc0158cac2e496159a98fd4875c3aa01cd0dc368078bfb3a6"
    )
    cells = data["level"]["cells"]
    assert cells["creature|3"]["status"].startswith("measured")
    for key in ("removal|3", "sweep|3", "adventure|3"):
        assert cells[key]["status"].startswith("stated")
        assert cells[key]["from_cell"] == "instant or sorcery|3"
        assert cells[key]["c"] == cells["instant or sorcery|3"]["c"]
    assert BRAWL.arrival.name.startswith("fitted: end share measured on Historic")
    assert "decision 33" in COMMANDER.arrival.name


def test_creature_threes_factor():
    """c = 1718559 / 2628345 = 0.653856 over slice L's row sum 0.86009:
    0.760218."""
    assert 0.7597 <= _level()["creature|3"]["c"] <= 0.7607


_STAYS = {
    "creature": "creature",
    "other permanent": "other",
    "instant or sorcery": "spell",
}

#: Untapped's Historic Brawl share of seen copies cast by the game's end, cast
#: over seen (``brawl_seen_cast.json``, ``cells.Play_Brawl_Historic``); slice
#: L's model read 0.79 to 0.55 creature, 0.86 to 0.57 other, 0.77 to 0.56 spell.
_MEASURED = {
    "creature": (
        *(0.725941, 0.842848, 0.752951, 0.653856),
        *(0.578538, 0.511701, 0.425093, 0.334348),
    ),
    "other permanent": (
        *(0.909927, 0.821674, 0.782761, 0.672445),
        *(0.579257, 0.512132, 0.461575, 0.448322),
    ),
    "instant or sorcery": (
        *(0.511066, 0.648422, 0.613204, 0.594956),
        *(0.523242, 0.451600, 0.433305, 0.454960),
    ),
}


@pytest.mark.parametrize("cls", sorted(_MEASURED))
def test_brawls_end_share_is_the_measured_one(cls):
    for mv, measured in enumerate(_MEASURED[cls]):
        assert cast_by(mv, BRAWL, _STAYS[cls]) == pytest.approx(measured, abs=0.0005), (
            cls,
            mv,
        )


def test_commanders_creature_three_carries_the_factor():
    """Slice L's Commander row sum 0.90126 x 0.760218 = 0.685154."""
    assert cast_by(3, COMMANDER, "creature") == pytest.approx(0.6852, abs=0.001)


@pytest.mark.parametrize(
    ("name", "read", "board", "low", "high"),
    [
        # 3 mana a turn x the other|5 row's turns out from the cast turn, the
        # rock's stay: 8.0357 x 0.710949 = 5.7130
        ("Gilded Lotus", "mana", BRAWL, 5.65, 5.77),
        # 11.4446 x 0.710949 = 8.1365
        ("Gilded Lotus", "mana", COMMANDER, 8.05, 8.22),
        # 0.95 x the other|3 row's turns out from the next turn: 2.0504 x
        # 0.825654 = 1.6929
        ("Phyrexian Arena", "draw", BRAWL, 1.67, 1.71),
        # 2.7852 x 0.825654 = 2.2996
        ("Phyrexian Arena", "draw", COMMANDER, 2.27, 2.33),
        # the kill level 0.915 x the removal|3 cast share: 0.686982 x 0.795470
        # (the instant-or-sorcery factor) = 0.546474
        ("Murder", "kill", BRAWL, 0.54, 0.55),
        # 0.789709 x 0.795470 = 0.628190
        ("Murder", "kill", COMMANDER, 0.62, 0.64),
    ],
    ids=lambda x: getattr(x, "name", x),
)
def test_the_real_cards(name, read, board, low, high):
    card = test_card(name)
    if read == "mana":
        value = mana_made(card, board)
    elif read == "draw":
        value = cards_gained(card, board)
    else:
        value = impact(card, board, "theirs")[0]
    assert low <= value <= high


def test_the_removal_lines():
    """The plain kill reads the instant-or-sorcery|2 row: Brawl 0.2 x
    0.613204 = 0.1226 (0.16 before); Commander 0.5 x 0.68420 = 0.3421 (0.43
    before). The wipe lines are fixed counts and do not move."""
    assert BRAWL.removal_line == 0.12
    assert COMMANDER.removal_line == 0.34


#: The mean own turn a copy is cast on among the games it is cast in, and the
#: share of its casts by own turn 3: slice L's rows (``hand_values.txt``). The
#: level moves, the shape must not.
_SHAPE = [
    (BRAWL, "creature", 3, 5.049599, 0.378472),
    (BRAWL, "other permanent", 5, 6.441285, 0.011300),
    (BRAWL, "instant or sorcery", 1, 5.766676, 0.200245),
    (BRAWL, "removal", 3, 6.245405, 0.113839),
    (COMMANDER, "creature", 3, 5.763354, 0.327042),
    (COMMANDER, "other permanent", 5, 7.074643, 0.010963),
    (COMMANDER, "instant or sorcery", 1, 6.585857, 0.152446),
    (COMMANDER, "removal", 3, 6.975471, 0.085335),
]


# invariant: holds before and after the hold's level (a mutation proves it, not the old code)
# (mutation m2-shape-swapped fails it: impact/brawl-hold/mutations.txt)
@pytest.mark.parametrize(("board", "cls", "mv", "mean", "by_three"), _SHAPE)
def test_the_shape_is_slice_ls(board, cls, mv, mean, by_three):
    arrival = board.arrival
    assert arrival.mean_turn(mv, board.reaches, cls) == pytest.approx(mean, abs=1e-6)
    turns = arrival.turns(mv, board.reaches, cls)
    cast = [(t, share * board.reaches[t]) for t, share in turns]
    early = sum(w for t, w in cast if t <= 3) / sum(w for _t, w in cast)
    assert early == pytest.approx(by_three, abs=1e-6)


# invariant: holds before and after the hold's level (a mutation proves it, not the old code)
# (mutation m5-above-one fails it: impact/brawl-hold/mutations.txt)
@pytest.mark.parametrize("board", [BRAWL, COMMANDER], ids=["brawl", "commander"])
def test_no_turns_share_is_above_one(board):
    """Among the games reaching a turn, no more than all seen copies are cast
    on it (the largest is 0.2885, Brawl's creature|1 on turn 1)."""
    for key, _row in board.arrival.rows:
        cls, mv = key.split("|")
        for _turn, share in board.arrival.turns(int(mv), board.reaches, cls):
            assert 0 < share <= 1, key


@pytest.mark.parametrize(
    ("board", "before"),
    [(BRAWL, 3.73627039), (COMMANDER, 4.488276519999999)],
    ids=["brawl", "commander"],
)
def test_a_played_land_keeps_slice_ls_level(board, before):
    """A land is played, not cast (G214): its own ``land`` rows are slice L's
    other-permanent rows at factor 1, never the other-permanent 0 factor 1.052
    measured on nonland cards. Bojuka Bog's cards moved from a graveyard equal
    slice L's (the same entry at ``cde526c20``: 3.73627039 and 4.48827652)."""
    got = graveyard_cards_moved(test_card("Bojuka Bog"), board).theirs
    assert got == pytest.approx(before, abs=1e-9)
    cells = _level()
    assert cells["land|0"]["c"] == 1
    assert cells["land|0"]["status"].startswith("not fitted: a land is played")
