"""How long a card players were logged with stays in play: as its own copies did
(``own_counts.stay``; ADR-0070's amendment "a counted line's boosts, and the stay of
what is no body"). On a board whose ``own_counts`` is on, :func:`on` puts the card's own
stay beside its own casts (``Board.own_stay``), and every number that asks how long the
card is out (``impact._own_stay``, under ``turn_weights``, ``arrival_profiles`` and
``once_after``) reads it in the place of its kind's; on any other board, and for a card
nobody counted, it changes nothing.

- Only of WHAT IS NO BODY (an artifact, an enchantment, an Equipment, an Aura). How long
  a creature lives is part of what winning looks like, so it keeps its kind's; so do the
  tokens a card makes, which are asked for with no mana value.
- The file counts a copy whose game is over as gone; a board's stay is of the games that
  go on, whose length it holds itself (``Board.reaches``): each share is divided by the
  share of games that get from the turn it came to the turn it is asked for, so a
  copy's turns out come to the file's own.
- A turn of arrival with fewer than ``least_copies`` copies says too little by itself:
  it reads its kind's stay, times how much longer (or shorter) than its kind's the
  card's copies of every turn stayed that many turns on.
- A copy that comes again is out again (``own_counts.turns_again``).
- Whatever took the card is in its count: its own sacrifice, and of an Aura the end of
  the creature it was on (CR 704.5m). So neither is taken off again.
- NOT a card that turns over, whose count ends as it turns while its face's share is
  taken off here (``impact.Face``); nor a Saga, which ends on the turn of its last
  chapter (CR 715.4) and does what that chapter says first.

This module holds no number but 0 and 1."""

from __future__ import annotations

import math
from dataclasses import replace
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import own_counts
from mtg_utils._analysis.links.impact import (
    NO_BODY,
    _own_stay,
    printed_value,
    stays_as,
)

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board, StayRows

_TURNED_LAYOUTS = frozenset({"transform", "flip", "meld"})
_SAGA = "Saga"


def on(card: dict, board: Board) -> Board:
    """``board`` with ``card``'s own stay in the place of its kind's; ``board`` itself
    where it is not counted, or not read there (the module docstring)."""
    if not board.own_counts or board.own_stay:
        return board
    if stays_as(card) not in NO_BODY or card.get("layout") in _TURNED_LAYOUTS:
        return board
    counted = own_counts.stay(card)
    if counted is None or _SAGA in str(card.get("type_line") or ""):
        return board
    return replace(board, own_stay=_rows(card, board, counted))


def _rows(card: dict, board: Board, counted: tuple[own_counts.Curve, ...]) -> StayRows:
    """By the own turn a copy came on (index 0 unused), the share of the copies still
    out at the end of that turn and of each later one, among the games that go on.

    A number lays these on the copy's first casts, and a copy that comes again (back
    to hand and cast once more) has that arrival in the count too: so each share is
    times ``own_counts.turns_again``, and the turns out a copy are the file's."""
    reaches, stays, value = board.reaches, stays_as(card), printed_value(card)
    # the count's last place holds that own turn and every later one
    last = len(counted)
    past = math.fsum(reaches[last:])

    def own(cast: int, turn: int) -> float | None:
        if cast > last:
            return None
        row, at = counted[cast - 1], min(turn, last) - cast
        out = row[at] if at < len(row) else 0.0  # (a row stops where none is left)
        reached = past if turn >= last else reaches[turn]
        return out * reaches[cast] / reached if reached else None

    def kinds(cast: int, turn: int) -> float:
        return _own_stay(board, stays, turn - cast, cast, value)

    came = own_counts.came_on(card)
    least = own_counts.least_copies()
    turns = range(1, len(reaches))
    longer = [1.0] * len(reaches)
    for later in range(len(reaches)):
        told = [
            (n, share, kinds(cast, cast + later))
            for cast, n in enumerate(came, start=1)
            if cast + later < len(reaches)
            and (share := own(cast, cast + later)) is not None
        ]
        usual = math.fsum(n * kind for n, _share, kind in told)
        if usual:
            longer[later] = math.fsum(n * share for n, share, _kind in told) / usual

    again = own_counts.turns_again(card)

    def share(cast: int, turn: int) -> float:
        enough = cast <= len(came) and came[cast - 1] >= least
        mine = own(cast, turn) if enough else None
        if mine is None:
            mine = kinds(cast, turn) * longer[turn - cast]
        return min(1.0, mine) * again

    return ((), *(tuple(share(a, t) for t in range(a, len(reaches))) for a in turns))
