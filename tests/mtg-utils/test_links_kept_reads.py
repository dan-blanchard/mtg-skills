"""The answers the number code keeps in memory: each is read anew where what it was
read from has changed."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace

import pytest

from mtg_utils._analysis import card_reads
from mtg_utils._analysis.card_reads import part_of
from mtg_utils._analysis.links import faces, how_often, ways
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import opened as op
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._card_ir import trees
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _counting(monkeypatch, module, name: str) -> list:
    """The calls of ``module.name`` from here on."""
    real, calls = getattr(module, name), []

    def counted(*args, **kwargs):
        calls.append(args)
        return real(*args, **kwargs)

    monkeypatch.setattr(module, name, counted)
    return calls


def test_opened_lines_are_read_once_and_anew_for_replaced_trees(monkeypatch) -> None:
    card = test_card("Standstill")
    oid = card["oracle_id"]
    held = trees.trees_for(card)
    op._OPEN_LINES.clear()
    calls = _counting(monkeypatch, op, "_as_printed")
    first = op.open_lines(card)
    assert {line.word for line in first.values()} == {op.WHO_CASTS}
    assert op.open_lines(dict(card)) == first
    assert len(calls) == 1
    trees.seed_trees(oid, ())
    assert op.open_lines(card) == {}
    trees.seed_trees(oid, held)
    assert op.open_lines(card) == first


# invariant: a caller's own dict, as on the base
def test_opened_lines_asked_twice_hand_out_their_own_dict() -> None:
    card = test_card("Standstill")
    op.open_lines(card).clear()
    assert op.open_lines(card)


def _slower(table: tuple[float, ...]) -> tuple[float, ...]:
    return tuple(share * share for share in table)


def test_turns_out_are_kept_on_each_board_apart(monkeypatch) -> None:
    board = replace(LIMITED)
    calls = _counting(monkeypatch, im, "_still_out")
    first = im.from_turn(3, board, "land")
    asked = len(calls)
    assert asked
    assert im.from_turn(3, board, "land") == first
    assert len(calls) == asked
    # one table differs: a board made by ``replace`` holds none of the other's answers
    other = replace(board, survives_land=_slower(board.survives_land))
    assert im.from_turn(3, other, "land") != first
    # the face is part of the board
    face = im.Face(out=((0.5,) * 20,) * 20)
    held = im.from_turn(3, replace(board, face=face), "creature", mana_value=2)
    assert {weight / board.reaches[turn] for turn, weight in held} == {0.5}
    assert im.from_turn(3, board, "creature", mana_value=2) != held
    assert im.from_turn(3, board, "land") == first


def test_link_records_are_read_once_a_card_way_part_and_board(monkeypatch) -> None:
    fm.forget_rows()
    calls = _counting(monkeypatch, fm, "_link_rows")
    fam = fm.by_name("leave")
    card = test_card("Murder")
    first = fm.link_rows(fam, card, LIMITED)
    assert first
    assert fm.link_rows(fam, dict(card), LIMITED) == first
    assert len(calls) == 1
    # another card record of the same card, another board, the parts: each anew
    others = (
        (part_of(card, None), LIMITED, False),
        ({**card, "cmc": 7.0}, LIMITED, False),
        (card, replace(LIMITED), False),
        (card, LIMITED, True),
    )
    for asked, (other, board, parts) in enumerate(others, 2):
        fm.link_rows(fam, other, board, parts=parts)
        assert len(calls) == asked
    assert "parts" in fm.link_rows(fam, card, LIMITED, parts=True)[0][1]
    assert "parts" not in fm.link_rows(fam, card, LIMITED)[0][1]
    held = trees.trees_for(card)
    trees.seed_trees(card["oracle_id"], ())
    assert fm.link_rows(fam, card, LIMITED) == []
    trees.seed_trees(card["oracle_id"], held)
    assert fm.link_rows(fam, card, LIMITED) == first


# invariant: the base hands out a new record every time
def test_a_callers_mark_stays_off_the_kept_record() -> None:
    fam = fm.by_name("leave")
    card = test_card("Murder")
    row = fm.link_rows(fam, card, LIMITED, parts=True)[0][1]
    was = row["state"]
    row["state"], row["mark"] = "marked", True
    again = fm.link_rows(fam, card, LIMITED, parts=True)[0][1]
    assert again["state"] == was
    assert "mark" not in again


def test_a_learned_part_renamed_on_the_row_stays_off_the_kept_record() -> None:
    card, fam = test_card("Resplendent Marshal"), fm.by_name("graveyard")
    fm.forget_rows()
    first = deepcopy([row for _link, row in fm.link_rows(fam, card)])
    assert any(part[0] == fm.EXILED for row in first for part in row["learned"])
    fm.card_row(card)  # its graveyard step renames the part on the records it holds
    assert [row for _link, row in fm.link_rows(fam, card)] == first


# invariant: the base lets go of the last card too; only its letting-go passes this
def test_only_the_card_in_hand_is_held() -> None:
    fam = fm.by_name("leave")
    fm.forget_rows()
    for name in ("Murder", "Standstill", "Raise the Alarm"):
        fm.link_rows(fam, test_card(name), LIMITED)
    assert len(fm._LINK_ROWS) == len(("card in hand", "one asking"))


def test_a_card_that_turns_over_is_read_once_a_face(monkeypatch) -> None:
    fam, card = (
        fm.by_name("leave"),
        test_card("Delver of Secrets // Insectile Aberration"),
    )
    front, back = (face.card for face in faces.reads(card, LIMITED))
    fm.forget_rows()
    calls = _counting(monkeypatch, fm, "_link_rows")
    for face in (front, back, front, back):
        fm.link_rows(fam, face, LIMITED)
    assert len(calls) == 2


# invariant: the base is bounded too; a memo with no bound passes none of these
def test_a_memo_starts_over_at_its_bound(monkeypatch) -> None:
    for module in (card_reads, im, how_often):
        monkeypatch.setattr(module, "KEPT_MOST", 2)
    fam, card = fm.by_name("leave"), test_card("Murder")
    fm.forget_rows()
    for board in (replace(LIMITED), replace(LIMITED), replace(LIMITED)):
        fm.link_rows(fam, card, board)
    assert len(fm._LINK_ROWS) == len(("card in hand", "one asking"))
    board = replace(LIMITED)
    for arrived in (1, 2, 3):
        im.from_turn(arrived, board, "land")
        how_often.sides("no such row", board, arrived)
    assert len(card_reads.kept_on(im._TURNS_KEPT, board)) <= 2
    assert len(card_reads.kept_on(how_often._SIDES_KEPT, board)) <= 2


def test_a_boards_answers_go_with_the_board() -> None:
    board = replace(LIMITED)
    im.from_turn(3, board, "land")
    held = len(im._TURNS_KEPT)
    del board
    assert len(im._TURNS_KEPT) == held - 1


def test_a_cards_board_is_one_object_while_the_card_is_in_hand() -> None:
    board = replace(LIMITED)
    card = test_card("Burst Lightning")
    first = ways.card_ways(card, board)
    assert len(first) == 2
    assert ways.card_ways(card, board) is first
    assert ways.as_cast(card, board) is ways.as_cast(dict(card), board)
    # the ways hold the very record asked about: another record gets its own
    one = test_card("Murder")
    assert ways.card_ways(one, board)[0][0] is one
    other = dict(one)
    assert ways.card_ways(other, board)[0][0] is other
    assert ways.card_ways(card, replace(board)) is not first
    held = trees.trees_for(card)
    again = ways.card_ways(card, board)
    trees.seed_trees(card["oracle_id"], ())
    assert ways.card_ways(card, board) is not again
    trees.seed_trees(card["oracle_id"], held)


def test_how_often_is_counted_once_a_board_row_and_turn(monkeypatch) -> None:
    board = replace(LIMITED)
    calls = _counting(monkeypatch, how_often, "_sides")
    row = "no such row"
    first = how_often.sides(row, board, 3)
    assert how_often.sides(row, board, 3) == first
    assert len(calls) == 1
    other = replace(board, event_rate=board.event_rate + 1)
    assert how_often.sides(row, other, 3) != first
    how_often.sides(row, board, 4)
    how_often.sides(row, board, 3, once=True)
    assert len(calls) == 4


@pytest.mark.parametrize("name", ["Slaughter Games", "Combust", "Lumaret's Favor"])
def test_a_card_read_after_another_board_reads_as_alone(name: str) -> None:
    card, brawl = test_card(name), BOARDS["brawl"]
    fm.forget_rows()
    fm.card_row(card, LIMITED)
    after = fm.card_row(card, brawl)
    fm.forget_rows()
    assert after == fm.card_row(card, brawl)
    if name == "Slaughter Games":
        # by hand: 0.5232 searches, times the 0.00504 of instants and sorceries of
        # mana value 3-4 that meet a counter (countered_share.json): 0.0026 events
        kept = [
            link["value"]
            for unit in after["units"]
            for link in unit["links"]
            if link["verb"] == "cant_be_countered"
        ]
        assert len(kept) == 1
        assert 0.0025 < kept[0] < 0.0028
