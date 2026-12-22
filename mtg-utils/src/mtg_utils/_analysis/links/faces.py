"""Every number of a two-faced card, read a face at a time by the counted turning (the
coordinator's G522; ADR-0070's amendment "a two-faced card's lines by the counted
turning"; QUICK PASS, the rows of ``back_face.ROWS``).

A card that turns over is one permanent, one face up at a time (CR 712.2; CR 701.27c: it
becomes no new object): a line of its front holds on the turns the card is out and has
not turned, a line of its back on the turns it has. :func:`reads` gives the two faces
each as a card of its own with the board it is read on, as ``impact.cast_again`` does a
second cast, so every family reads them by its own rules and none changes: the front
arrives as the card does and stays while it has not turned (``impact.Face.turned``); the
back arrives on the turn it turns (:class:`TurnedOver`) and stays while it is up
(``impact.Face.out``). Both by ``back_face.turned``, the counted share at the end of
each own turn, so no turn is counted for both.

The conservative rule that a card which turns has no ability every turn (the owner's,
2026-11-29) is lifted on these reads alone (``deaths.turning_counted``): an upkeep cost,
"doesn't untap", levels and crew hold as before, and the tuner's own reads, which take
the card whole, see no change.

Not read here, each with its word as before: a back that is no creature, a land
in front, a card that turns only by dying (``back_face.unread_back``); a modal
double-faced card (CR 712.3: each face is its own cast). A craft is read, on the counted
chance of its material (``back_face.material_chance``). This module holds no number but
0 and 1.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cache
from typing import TYPE_CHECKING

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links.creature_body import _back_tree, _front_tree
from mtg_utils._analysis.links.deaths import turning_counted
from mtg_utils._analysis.links.impact import (
    ON_CURVE,
    Again,
    Board,
    Face,
    Stays,
    _own_stay,
    arrival_class,
    printed_value,
    stays_as,
)
from mtg_utils._card_ir.trees import (
    phase_records_for,
    seed_records,
    seed_trees,
    trees_for,
)

if TYPE_CHECKING:
    from mtg_utils._card_ir.crosswalk.core import ConceptTree

Table = tuple[tuple[float, ...], ...]
FRONT, BACK = "front", "back"


@dataclass(frozen=True)
class FaceRead:
    """One face of a card: the ``card`` that face is by itself, the ``board`` its
    numbers are read on, its ``name``, whether it is the ``back``."""

    card: dict
    board: Board
    name: str
    back: bool


@dataclass(frozen=True)
class TurnedOver(Again):
    """When a card's back face comes up: each own turn, the share of seen copies cast
    before (``first_cast``, by the front's arrival class ``cls``) that turn over on it
    (``new``: by cast turn, then own turns later)."""

    cls: str = ""
    new: Table = ()

    def first(self, mana_value: float) -> int:
        return self.first_cast.first(mana_value)

    def turns(
        self, mana_value: float, reaches: tuple[float, ...], cls: str = ""
    ) -> tuple[tuple[int, float], ...]:
        del cls  # the card arrives as its front does, whatever its back is
        out: dict[int, float] = {}
        for cast, share in self.first_cast.turns(mana_value, reaches, self.cls):
            for later, new in enumerate(self.new[cast] if cast < len(self.new) else ()):
                if new and cast + later < len(reaches):
                    out[cast + later] = out.get(cast + later, 0) + share * new
        return tuple(sorted(out.items()))


#: Each card's faces as cards, by oracle id, with the trees they were cut from.
_VIEWS: dict[str, tuple[tuple[ConceptTree, ...], tuple[dict, dict]]] = {}


def _views(card: dict) -> tuple[dict, dict]:
    """The front and the back of ``card``, each a card of one face: its own name, type
    line, text and trees (the turn-over counted), the card's mana value (CR 202.3b)."""
    oid = str(card.get("oracle_id") or "")
    trees = trees_for(dict(card))
    held = _VIEWS.get(oid)
    if held is None or held[0] is not trees:
        back = _back_tree(card)
        cut = {
            FRONT: tuple(turning_counted(t) for t in trees if t is not back),
            BACK: tuple(turning_counted(t) for t in trees if t is back),
        }
        out = []
        for face, side in zip(card["card_faces"], (FRONT, BACK), strict=False):
            key = f"{oid}|{side}"
            seed_trees(key, cut[side])
            # every record: a reading that asks how many faces the card prints, or
            # what its cast costs, answers as for the whole card
            seed_records(key, phase_records_for(oid))
            out.append(
                {**face, "oracle_id": key, "cmc": card.get("cmc"), "layout": "normal"}
            )
        held = _VIEWS[oid] = (trees, (out[0], out[1]))
    kept = {k: v for k, v in card.items() if k not in ("card_faces", *held[1][0])}
    return {**kept, **held[1][0]}, {**kept, **held[1][1]}


@cache
def _boards(
    how: bf.Turning, board: Board, value: float, stays: Stays, *, of_casts: bool
) -> tuple[Board, Board]:
    """``board`` for the front's lines and for the back's (``of_casts``: the
    counted share is of every cast, the back's own stay inside it)."""
    turns = range(len(board.reaches))
    turned: list[tuple[float, ...]] = []
    new: list[tuple[float, ...]] = []
    out: dict[int, dict[int, float]] = {}
    arrived: dict[int, float] = {}
    shares = dict(board.arrival.turns(value, board.reaches, arrival_class(stays)))
    for cast in turns:
        own = [_own_stay(board, stays, t - cast, cast, value) for t in turns[cast:]]
        up = [bf.turned(how, board, cast, t, value) for t in turns[cast:]]
        if of_casts:
            turned.append(
                tuple(min(1, u / s) if s else 1 for u, s in zip(up, own, strict=True))
            )
            own = [1.0] * len(own)
        else:
            turned.append(tuple(up))
        come = tuple(
            s * max(0, u - before)
            for s, u, before in zip(own, up, [0, *up], strict=False)
        )
        new.append(come)
        for at, share in enumerate(come):
            weight = shares.get(cast, 0) * share
            if not weight:
                continue
            arrived[cast + at] = arrived.get(cast + at, 0) + weight
            still = weight
            row = out.setdefault(cast + at, {})
            for t in range(at, len(up)):
                if t > at:
                    still *= own[t] / own[t - 1] if own[t - 1] else 0
                    still *= min(1, up[t] / up[t - 1]) if up[t - 1] else 0
                row[t - at] = row.get(t - at, 0) + still
    stay = tuple(
        tuple(share / arrived[u] for _k, share in sorted(out[u].items()))
        if u in out
        else ()
        for u in turns
    )
    turning = TurnedOver(
        name=f"turned over: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        cls=arrival_class(stays),
        new=tuple(new),
    )
    return (
        replace(board, face=Face(turned=tuple(turned))),
        replace(board, arrival=turning, face=Face(out=stay)),
    )


def reads(card: dict, board: Board) -> tuple[FaceRead, ...]:
    """The faces of ``card`` by the counted turning, front first; empty for a card the
    turning is not counted for, and on a board with no arrival table (on curve)."""
    if not board.arrival.rows or board.arrival is ON_CURVE:
        return ()
    if not (card.get("card_faces") or ())[1:] or card.get("layout") == "modal_dfc":
        return ()
    how = bf.way(whole(card))
    if how is None or _front_tree(whole(card)) is None:
        return ()
    front, back = _boards(
        how, board, printed_value(card), stays_as(card), of_casts=bf.of_every_cast(how)
    )
    views = _views(card)
    return (
        FaceRead(views[0], front, str(views[0]["name"]), back=False),
        FaceRead(views[1], back, str(views[1]["name"]), back=True),
    )
