"""WHEN a spell may be cast at all: the card's own "cast this spell only if ..."
(CR 601.3), read off the record phase keeps beside the lines (``casting_restrictions``)
as the share of turns it holds (row R2T.S5.b3 of ``data/quick_pass.json``). The arrival
of a held card waits for such a turn (``ways.as_cast``), so every family reads it. Read
so far: a creature died this turn; you've cast another spell this turn (row
R2T.S1.b6), on a turn with mana for both. No number but 0 and 1 here."""

from __future__ import annotations

from typing import TYPE_CHECKING

from mtg_utils._analysis.links import gates, how_many, turn_events
from mtg_utils._card_ir.trees import phase_records_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board

ROW = "R2T.S5.b3"
#: "Cast this spell only if you've cast another spell this turn".
BESIDE_ROW = "R2T.S1.b6"
_GRAVEYARD, _BATTLEFIELD = "Graveyard", "Battlefield"
_FLASH = "Flash"


def _a_creature_died(condition: dict) -> bool:
    """ "... if a creature died this turn": one or more, whoever's."""
    counted = (condition.get("lhs") or {}).get("qty") or {}
    filt = counted.get("filter") or {}
    return (
        condition.get("type") == "QuantityComparison"
        and condition.get("comparator") == "GE"
        and (condition.get("rhs") or {}).get("value") == 1
        and counted.get("type") == "ZoneChangeCountThisTurn"
        and (counted.get("from"), counted.get("to")) == (_BATTLEFIELD, _GRAVEYARD)
        and filt.get("type_filters") == ["Creature"]
        and not filt.get("controller")
        and not filt.get("properties")
    )


def _another_spell(condition: dict) -> bool:
    """ "... if you've cast another spell this turn": one or more of yours, any kind."""
    counted = (condition.get("lhs") or {}).get("qty") or {}
    filt = counted.get("filter") or {}
    return (
        condition.get("type") == "QuantityComparison"
        and condition.get("comparator") == "GE"
        and (condition.get("rhs") or {}).get("value") == 1
        and counted.get("type") == "SpellsCast"
        and not counted.get("window")
        and counted.get("scope") == "Controller"
        and filt.get("type_filters") == ["Card"]
        and [one.get("type") for one in filt.get("properties") or ()] == ["Another"]
    )


def _asked(card: dict) -> tuple[str, dict]:
    """(the row that reads the card's own cast condition, the front face's record)."""
    oid = str(card.get("oracle_id") or "").partition("#")[0]
    for record in phase_records_for(oid)[:1] if oid else ():
        for one in record.get("casting_restrictions") or ():
            if one.get("type") != "RequiresCondition":
                continue
            condition = (one.get("data") or {}).get("condition") or {}
            if _a_creature_died(condition):
                return ROW, record
            if _another_spell(condition):
                return BESIDE_ROW, record
    return "", {}


def row_of(card: dict) -> str:
    """The row that reads the card's own cast condition, ``""`` for a card with none."""
    return _asked(card)[0]


def _with_another(card: dict, turn: int) -> float:
    """The chance that you cast another spell on own turn ``turn`` beside the card: the
    counted share of your turns with a creature cast that hold a second spell, on a turn
    with a mana over the card's own (the other spell asks one at least)."""
    if turn <= float(card.get("cmc") or 0):
        return 0.0
    return turn_events.beside_a_creature("spells", 1 + 1, turn)


def shares(card: dict, board: Board) -> tuple[float, ...]:
    """The chance, by own turn, that the card's own cast condition lets it be cast in
    that round, empty for a card with none read. A creature that died: on your own turn,
    and on the opponent's too for a card that may be cast there (flash, an instant), as
    counted (``gates.died``; one opponent's turn, carried to a table of more: LOW).
    Another spell of yours: :func:`_with_another`, your own turns alone (LOW with
    flash)."""
    row, record = _asked(card)
    if row == BESIDE_ROW:
        return tuple(_with_another(card, turn) for turn in range(len(board.reaches)))
    if row:
        core = (record.get("card_type") or {}).get("core_types") or ()
        any_turn = _FLASH in (record.get("keywords") or ()) or "Instant" in core
        looked = gates.EITHER_TURN if any_turn else gates.OWN_TURN
        return tuple(
            gates.died(how_many.DIED_ANY, 1, turn, looked)
            for turn in range(len(board.reaches))
        )
    return ()


__all__ = ["BESIDE_ROW", "ROW", "row_of", "shares"]
