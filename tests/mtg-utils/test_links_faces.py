"""A two-faced card's lines by the counted turning (``links.faces``; ADR-0070's amendment
"a two-faced card's lines by the counted turning"). Hand figures:
``impact/back-lines/hand.txt`` (raw tables, no repo code)."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import deaths, faces, learned
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card as snapshot_card

FIORA = "Invasion of Fiora // Marchesa, Resolute Monarch"
KYOSHI = "The Legend of Kyoshi // Avatar Kyoshi"
FRAGMENT = "Cryptolith Fragment // Aurora of Emrakul"
CATHAR = "Brutal Cathar // Moonrage Brute"
HELIOD = "Heliod, the Radiant Dawn // Heliod, the Warped Eclipse"
DELVER = "Delver of Secrets // Insectile Aberration"

#: By hand: 0.623 of the card's 1.925 turns on limited, 0.656 of 1.757 on Brawl.
LEARNED_TURNS = [(im.LIMITED, 0.78, 0.83), (im.BRAWL, 0.81, 0.86)]


def _figures(name: str, board: im.Board, family: str) -> dict[str, float]:
    fam = next(f for f in fm.FAMILIES if f.name == family)
    got = fm.read_by_face(fam, snapshot_card(name), board, None)
    return {f"{f.part}|{f.unit}": f.value for f in got if f.value}


def _turns(read: faces.FaceRead, card: dict) -> float:
    return im.turns_out(im.printed_value(card), read.board, im.stays_as(card))


@pytest.mark.parametrize(
    ("name", "board", "back"),
    [
        # its own share: .785 of the Sieges' turns up, 1.215 of the five Legends'
        (FIORA, im.LIMITED, 0.422),
        (FIORA, im.BRAWL, 0.392),
        (KYOSHI, im.LIMITED, 0.577),
        (KYOSHI, im.BRAWL, 0.536),
    ],
)
def test_a_back_holds_on_the_counted_turns(name, board, back):
    """The back's turns by hand: each cast turn's share x the reach x the counted share
    of every cast with the back up."""
    card = snapshot_card(name)
    row = fm.card_row(card, board)
    got = row["in_force_by_face"][name.partition(" // ")[2]]
    assert got == pytest.approx(back, abs=0.002)


@pytest.mark.parametrize("name", [CATHAR, DELVER])
@pytest.mark.parametrize("board", [im.LIMITED, im.BRAWL])
def test_no_turn_is_counted_for_both_faces(name, board):
    """The front's turns and the back's add up to the card's own, whatever turned."""
    card = snapshot_card(name)
    front, back = faces.reads(card, board)
    whole = im.turns_out(im.printed_value(card), board, im.stays_as(card))
    # a stay table's noise (a later cell above an earlier 0) is lost: under 1e-4
    assert _turns(front, card) + _turns(back, card) == pytest.approx(whole, abs=1e-4)
    assert 0 < _turns(back, card) < _turns(front, card)


def test_a_front_that_turns_at_once_holds_nothing_and_one_that_never_does_holds_all():
    board = im.LIMITED
    whole = im.turns_out(2, board, "creature")
    ends = {
        share: replace(
            board, face=im.Face(turned=((share,) * len(board.reaches),) * 30)
        )
        for share in (0.0, 1.0)
    }
    assert im.turns_out(2, ends[1.0], "creature") == 0
    assert im.turns_out(2, ends[0.0], "creature") == whole


def test_the_use_that_turns_a_card_and_a_death_before_it_are_the_fronts():
    """A card turned over by its first turn out: a one-shot of the front on that turn is
    used, one a turn later is not; it leaves with its front up on that turn alone."""
    board = im.LIMITED
    turned = ((0.0, *(1.0,) * len(board.reaches)),) * 30
    front = replace(board, face=im.Face(turned=turned))
    assert im.once_after(2, front, "creature", 1) == im.once_after(
        2, board, "creature", 1
    )
    assert im.once_after(2, front, "creature", 2) == ()
    left = sum(share for _turn, share in im.leave_turns(2, front, "creature"))
    every = sum(share for _turn, share in im.leave_turns(2, board, "creature"))
    assert 0 < left < every


@pytest.mark.parametrize(
    ("board", "low", "high"), [(im.LIMITED, 0.55, 0.67), (im.BRAWL, 0.38, 0.6)]
)
def test_a_front_mana_ability_is_used_on_the_turns_before_it_turns(board, low, high):
    """Cryptolith Fragment's "{T}: Add one mana of any color": a rock of three that
    turns over one game in ten; before this slice one-shot mana, unsized."""
    got = _figures(FRAGMENT, board, "mana")
    used = [v for k, v in got.items() if "had a use" in k and "turned" not in k]
    assert used
    assert low < used[0] < high


def test_a_front_enters_trigger_reads_as_the_whole_card():
    """The turning takes nothing from what happens as the card arrives."""
    fam = next(f for f in fm.FAMILIES if f.name == "leave")
    card = snapshot_card(FIORA)
    front = faces.reads(card, im.LIMITED)[0]
    whole = [r["value"] for _l, r in fm.link_rows(fam, card, im.LIMITED)]
    assert [r["value"] for _l, r in fm.link_rows(fam, front.card, front.board)] == whole


@pytest.mark.parametrize(("board", "low", "high"), LEARNED_TURNS)
def test_a_back_learned_line_reads_its_own_turns(board, low, high):
    """Heliod, the Warped Eclipse's "You may cast spells as though they had flash": the
    turns after {3}{U/P} has turned him, by hand, not all the turns of the card."""
    lines = learned.learned_lines(snapshot_card(HELIOD), board)
    turns = [line.amount for line in lines if line.kind == "static:CastWithFlash"]
    assert len(turns) == 1
    assert low < turns[0] < high


def test_the_readout_names_the_back_apart_and_quick():
    got = vr.card_readout(snapshot_card(FRAGMENT), im.LIMITED)
    life = next(f for f in got.families if "life" in f.family)
    back = [f for f in life.figures if f.part.startswith(fm.TURNED_PART)]
    assert back
    assert all(f.status == fm.QUICK for f in back)
    fam = next(f for f in fm.FAMILIES if f.name == "life")
    read = fm.read_by_face(fam, snapshot_card(FRAGMENT), im.LIMITED, None)
    assert {f.status for f in read if f.part.startswith(fm.TURNED_PART)} == {fm.QUICK}


@pytest.mark.parametrize(
    ("board", "yours"),
    [(im.LIMITED, 1.0618), (im.BRAWL, 0.8226)],  # the curve by size, 2026-12-24
)  # from the code
def test_no_protection_stops_a_turn_over(board, yours):
    """Hexproof stops the answers aimed at the front (CR 702.11b), never its own
    turning (CR 701.27c: it leaves nothing). By hand: the whole card's kept turns
    beyond its own, each times the share not turned (1.686 and 1.342 whole)."""
    got = _figures("Avabruck Caretaker // Hollowhenge Huntmaster", board, "protection")
    assert got["yours|points of win chance"] == pytest.approx(yours, abs=0.002)


@pytest.mark.parametrize(("board", "events"), [(im.LIMITED, 0.052), (im.BRAWL, 0.031)])
def test_a_back_arrives_as_its_front_was_cast(board, events):
    """Marchesa comes from a Siege, cast as another permanent, not as a creature: her
    attacks by hand, the turns up after the turn it turns (0.290, 0.279) x 0.42, and a
    permanent with a counter to take on .42 and .26 of them (``board.with_counter``)."""
    fam = next(f for f in fm.FAMILIES if f.label == "effect events")
    got = fm.read_by_face(fam, snapshot_card(FIORA), board, None)
    assert [f.value for f in got if f.value] == [pytest.approx(events, abs=0.002)]


def test_the_whole_card_reads_as_before():  # invariant: the tuner reads the card whole
    card = snapshot_card(FRAGMENT)
    assert not any(link.repeatable for link in card_mana_links(card))
    assert "it transforms" in deaths.card_blockers(trees_for(dict(card))[0])


def test_the_code_holds_no_input_number_of_its_own():
    tree = ast.parse(Path(faces.__file__).read_text(encoding="utf-8"))
    numbers = {
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant)
        and isinstance(n.value, (int, float))
        and not isinstance(n.value, bool)
    }
    assert numbers <= {0, 1}
