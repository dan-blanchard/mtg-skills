"""The chance that you HAVE at least one (or N) of a kind on an own turn (batch B8,
ADR-0070's amendment "whom a boost reaches and when it holds"): the one answer to
"as long as you control another Faerie", "target Detective you control" and
"three or more creatures", read from the board and the average deck, never assumed
at the one condition value where a file answers it.

On limited a KIND is COUNTED (ruling G471): ``data/kinds_held.json`` holds the share
of own turns with at least one to four of it out, over all decks of the sets that
play it, tokens in, never derived from a share (a deck holds a kind in clumps). An
asking card that is itself of the kind reads the count without its own copies.
Any creature of yours is the board's own counted spread (``Board.spread``).

Off limited no count was made: a creature kind is each of your creatures being one
with its POOLED share (``data/boost_inputs.json``'s ``narrow`` cell, limited's 24
sets as one, carried; never a home set's) over the board's own spread; a
noncreature kind is ``data/noncreature_supply.json``'s share of turns with one, and
two or more of it has no answer (that file's mean is not carried).

``None`` where no file answers. A deck BUILT round the kind holds more: that is fit,
not this."""

from __future__ import annotations

import functools
import json
import math
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from collections.abc import Mapping

    from mtg_utils._analysis.links.impact import Board

#: ``kinds_held.json``'s word for a board its counts were made on.
MEASURED = "measured"
#: Any creature of yours: its share of your creatures is one.
CREATURE = "Creature"
#: How a kind's tokens are joined (``boost_inputs.json``'s ``names``).
AND = " & "
_SUBTYPE = "Subtype:"
#: A noncreature kind -> its key in ``noncreature_supply.json`` (nontoken permanents).
_PERMANENTS = {
    "Type:Artifact": "art_incl_cre",
    "Type:Enchantment": "ench",
    "Type:Planeswalker": "pw",
    "Subtype:Equipment": "equip",
    "Subtype:Vehicle": "vehicle",
    "Subtype:Aura": "aura",
}


@functools.cache
def kinds_held() -> Mapping[str, Any]:
    """The pinned counts by kind (``data/kinds_held.json``)."""
    path = files("mtg_utils").joinpath("data/kinds_held.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _on[T](row: Mapping[str, T], turn: int) -> T | None:
    """A by-turn row's own turn: past its last, the last (stated)."""
    return row.get(str(min(turn, max(int(t) for t in row))))


def _is_creature_type(kind: str) -> bool:
    name = kind.removeprefix(_SUBTYPE)
    return name != kind and name in kinds_held()["creature_types"]


def creature_share(kind: str, turn: int) -> float | None:
    """The share of your creatures on own turn ``turn`` that are ``kind``, over
    limited's sets as one; ``None`` where no file holds the kind. A turn too thin
    to read is a share of 0 (G256)."""
    from mtg_utils._analysis.links.boost_impact import boost_inputs

    if kind == CREATURE:
        return 1.0
    named = boost_inputs()["names"].get(kind)
    if named is None:
        if not _is_creature_type(kind):
            return None
        named = ("type", kind.removeprefix(_SUBTYPE))
    group, name = named
    row = boost_inputs()["narrow"][group].get(name)
    cell = _on(row, turn) if row else None
    return cell["share"] if cell else 0.0


def _counted(view: str, kind: str, least: int, turn: int, asker: str) -> float | None:
    """The counted share of own turns with ``least`` or more of ``kind``
    (``view``: ``held``, creatures; ``permanent``), without ``asker``'s own copies
    where the file has that count; ``None`` past the largest number counted."""
    data = kinds_held()
    if least > data["meta"]["most"]:
        return None
    mine = data["without"].get(asker, {}).get(view, {})
    cells = mine.get(kind) or data[view].get(kind)
    row = _on(cells, turn) if cells else None
    return row[least - 1] if row else 0.0


def _tail(n: int, share: float, least: int) -> float:
    """The chance that ``least`` or more of ``n`` creatures are of the kind."""
    return sum(
        math.comb(n, k) * share**k * (1 - share) ** (n - k)
        for k in range(max(least, 0), n + 1)
    )


def _supplied(key: str, turn: int) -> float:
    """The share of your turns with a noncreature permanent of a kind, as limited
    measured it (off limited: carried)."""
    from mtg_utils._analysis.links.noncreature_impact import supply

    return cast("Mapping", _on(supply()["supply"]["yours"]["end"], turn))["share"][key]


def _counts(board: Board) -> bool:
    """Whether the kinds were counted on ``board``."""
    return kinds_held()["meta"]["boards"].get(board.name) == MEASURED


def creatures(
    kind: str,
    least: int,
    board: Board,
    turn: int,
    *,
    out: bool,
    itself: bool,
    asker: str = "",
) -> float | None:
    """:func:`chance` for a kind of CREATURE of yours alone ("target artifact
    creature" is never answered by the artifacts that are none)."""
    share, needed = creature_share(kind, turn), least - itself
    if share is None:
        return None
    if needed <= 0:
        return 1.0
    if kind != CREATURE and _counts(board):
        return _counted("held", kind, needed, turn, asker)
    return sum(
        q * _tail(n - out, share, needed)
        for n, q in board.spread("yours", turn, out=out)
    )


def chance(
    kind: str,
    least: int,
    board: Board,
    turn: int,
    *,
    out: bool,
    itself: bool,
    asker: str = "",
) -> float | None:
    """The chance that you have ``least`` or more of ``kind`` at the end of own turn
    ``turn``. ``out``: the card asking is a creature that is out (one of your
    creatures is taken by it); ``itself``: it is one of the kind and counts (its
    text does not say "another"), so it asks for one fewer; ``asker``: its name,
    whose own copies the count leaves out. ``None`` where no file answers."""
    if key := _PERMANENTS.get(kind):
        needed = least - itself
        if needed <= 0:
            return 1.0
        if _counts(board):
            return _counted("permanent", kind, needed, turn, asker)
        return _supplied(key, turn) if needed == 1 else None
    named = kind.removeprefix(CREATURE + AND)
    if named == kind and kind != CREATURE and not _is_creature_type(kind):
        # "a land", "a red permanent": no share of your CREATURES answers it
        return None
    return creatures(named, least, board, turn, out=out, itself=itself, asker=asker)
