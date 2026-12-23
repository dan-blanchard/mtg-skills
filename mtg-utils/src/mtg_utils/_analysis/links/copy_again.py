"""A token that is a COPY OF THE CARD ITSELF has the card's own lines (CR 707.2; an
offspring's, CR 702.175a, and an embalmed or eternalized one's, CR 702.128a, 702.129a):
what enters does its "when this creature enters" once more, and its other triggers and
statics stand beside the card's (rows R2T.S4.b3 and S5.b3 of ``data/quick_pass.json``).
The token's body and its count are read elsewhere; here is only how often each line is
had again, a share of the card's own figure. No number but 0 and 1 here."""

from __future__ import annotations

from typing import TYPE_CHECKING

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import token_bodies as tb
from mtg_utils._analysis.links.creature_body import _front_tree
from mtg_utils._analysis.links.ways import card_ways
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.paid_costs import HIDDEN, split_id

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit

ROW = "R2T.S4.b3"
#: The head of each figure's part.
HEAD = "a copy's own lines"
#: Where a line of the card works for a copy of it on the battlefield.
_ORIGINS = frozenset({"trigger", "static"})
#: What happens to the card before it is on the battlefield: no copy of it is cast.
_BEFORE = frozenset({"cast_spell", "cast_self", "cycled", "discarded"})
_PRICE = "PayCost"


def _had_again(unit: AbilityUnit) -> bool:
    return unit.origin in _ORIGINS and not (
        unit.trigger_event in _BEFORE and _of_itself(unit)
    )


def _of_itself(unit: AbilityUnit) -> bool:
    return tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"


def _asks_a_price(unit: AbilityUnit) -> bool:
    return any(tag_of(c.node) == _PRICE for c in unit.effects)


def lines(card: dict, board: Board) -> tuple[tuple[dict, Board, float], ...]:
    """Each line of ``card`` a copy of it has again, as the card with that line alone,
    the board of the casts that make the copy, and the share of the card's own figure
    the copies bring: the copies a cast of the card makes. A line that asks a price as
    it resolves asks it a second time where the copy comes in with the card: the
    condition value once more."""
    oid = str(card.get("oracle_id") or "")
    tree = _front_tree(card)
    if not oid or HIDDEN in oid or tree is None:
        return ()
    links = [one for one in tb.card_token_body_links(card) if one.source == tb.ITSELF]
    if not links:
        return ()
    makers = {int(one.unit.rpartition("|")[2]) for one in links}
    again = [
        (index, unit)
        for index, unit in enumerate(tree.units)
        if index not in makers and _had_again(unit)
    ]
    beside = any(one.delivery == "triggered:enters" for one in links)
    out = []
    ways = ((card, board),) if split_id(oid)[1] else card_ways(card, board)
    for way, on in ways:
        casts = bp.arrived(way, on)
        made = sum(
            im.body_worth(way, one, on, lambda _turn: 1.0)
            for one in tb.card_token_body_links(way)
            if one.source == tb.ITSELF
        )
        if not casts or not made:
            continue
        for index, unit in again:
            gone = ",".join(f"0.{at}" for at in range(len(tree.units)) if at != index)
            twice = on.conditional if beside and _asks_a_price(unit) else 1
            alone = {**way, "oracle_id": f"{way.get('oracle_id')}{HIDDEN}{gone}"}
            out.append((alone, on, made / casts * twice))
    return tuple(out)


__all__ = ["HEAD", "ROW", "lines"]
