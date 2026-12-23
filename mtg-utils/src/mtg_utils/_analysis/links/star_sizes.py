"""Sizes no file counts straight, worked from ones that are (ADR-0070, the quick
pass; the road's second round): the cards in every hand, and the power a craft exiled.
``creature_body._quantity`` names one by :func:`key_of`; ``body_presence`` reads its
mean on an own turn by :func:`mean`. (The greatest mana value and the card types in
your graveyard: ``own_sizes``.) Facts of the board's own counts; no number of its own
but 0 and 1.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from mtg_utils._analysis.links import how_many
from mtg_utils._card_ir.crosswalk.reads import list_field, tag_of

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board

STAR = "star:"
#: "The total number of cards in all players' hands".
HANDS = STAR + "cards in all hands"


def key_of(value: object) -> str:
    """The key of a counted size this module answers, ``""`` for any other."""
    qty = getattr(value, "qty", None)
    if tag_of(qty) == "HandSize":
        player = getattr(qty, "player", None)
        every = tag_of(player) == "AllPlayers"
        return HANDS if every and getattr(player, "aggregate", "") == "Sum" else ""
    what = getattr(qty, "property", ""), getattr(qty, "function", "")
    if tag_of(qty) != "PropertyAggregate" or what != ("Power", "Sum"):
        return ""
    filt = getattr(getattr(qty, "source", None), "filter", None)
    exiled = {tag_of(arm) for arm in list_field(filt, "filters")}
    # what a craft exiled: one creature of yours at least, a mean one's power
    return how_many.POWER if "ExiledBySource" in exiled else ""


def mean(key: str, board: Board, turn: int) -> float:
    """What ``key`` (:data:`HANDS`) counts at the end of own turn ``turn``, on
    average."""
    yours = how_many.levels(how_many.HAND, board, turn, out=True, itself=False)
    theirs = board.opponents * board.on_turn(board.their_hand, turn)
    return sum(n * share for n, share in yours) + theirs if key == HANDS else 0.0
