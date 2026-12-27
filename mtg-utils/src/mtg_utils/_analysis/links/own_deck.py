"""How many of a thing a card counts its OWN player has as the card counts them
(``data/own_deck.json``): a deck that plays a card that asks for nonbasic lands, for
Rats, for its own other copies or for spells of several types is built to hold them, so
the average deck's count says too few.

Counted from the games players logged, at the card's own casts or at the uses of the
line that asks (each entry's ``at``), the card and what its line has just made among
them. It is a count of the card's own, so it is read where those are
(``Board.own_counts``, G769) and nowhere else; for a card nobody counted the average
deck's stays, with a word (``errs``)."""

from __future__ import annotations

import json
from functools import cache
from importlib.resources import files
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.links import having

if TYPE_CHECKING:
    from collections.abc import Mapping

    from mtg_utils._analysis.links.impact import Board


@cache
def table() -> Mapping[str, Any]:
    """The file (``impact/mend-unread-top-numbers/own_deck.py`` writes it)."""
    path = files("mtg_utils").joinpath("data/own_deck.json")
    return json.loads(path.read_text(encoding="utf-8"))


def levels(
    key: str, card: dict, board: Board, turn: int
) -> tuple[tuple[int, float], ...]:
    """How many of ``key`` (a count's key, or a kind of permanent of yours) the player
    of ``card`` has as it counts them on own turn ``turn``, as (number, share); ``()``
    where nobody counted, and on a board that reads no card's own counts."""
    if not board.own_counts:
        return ()
    counts = table()["cards"].get(str(card.get("name") or ""), {}).get("counts", {})
    row = counts.get(key.removeprefix(having.YOURS))
    return having.or_more(row["or_more"], turn) if row else ()


__all__ = ["levels", "table"]
