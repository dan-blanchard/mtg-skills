"""WHEN a spell may be cast at all: the card's own "cast this spell only if ..."
(CR 601.3), read off the record phase keeps beside the lines (``casting_restrictions``)
as the share of turns it holds (row R2T.S5.b3 of ``data/quick_pass.json``). The arrival
of a held card waits for such a turn (``ways.as_cast``), so every family reads it. Read
so far: a creature died this turn. No number but 0 and 1 here."""

from __future__ import annotations

from typing import TYPE_CHECKING

from mtg_utils._analysis.links import gates, how_many
from mtg_utils._card_ir.trees import phase_records_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board

ROW = "R2T.S5.b3"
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


def shares(card: dict, board: Board) -> tuple[float, ...]:
    """The chance, by own turn, that the card's own cast condition lets it be cast in
    that round, empty for a card with none read: on your own turn, and on the
    opponent's too for a card that may be cast there (flash, an instant), as counted
    (``gates.died``; one opponent's turn, carried to a table of more: LOW)."""
    oid = str(card.get("oracle_id") or "").partition("#")[0]
    records = phase_records_for(oid)[:1] if oid else ()
    for record in records:
        asked = [
            (one.get("data") or {}).get("condition") or {}
            for one in record.get("casting_restrictions") or ()
            if one.get("type") == "RequiresCondition"
        ]
        if not any(map(_a_creature_died, asked)):
            continue
        core = (record.get("card_type") or {}).get("core_types") or ()
        any_turn = _FLASH in (record.get("keywords") or ()) or "Instant" in core
        looked = gates.EITHER_TURN if any_turn else gates.OWN_TURN
        return tuple(
            gates.died(how_many.DIED_ANY, 1, turn, looked)
            for turn in range(len(board.reaches))
        )
    return ()


__all__ = ["ROW", "shares"]
