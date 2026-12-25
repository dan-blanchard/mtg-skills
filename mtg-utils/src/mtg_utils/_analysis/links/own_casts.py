"""When a card players were logged with is cast: as often, and when, as its own copies
were (``own_counts.of``; ADR-0070's amendment "a counted card is cast as its own copies
were"). On a board whose ``own_counts`` is on, :func:`on` puts the card's own casts in
the place of its kind's (``Board.arrival``: a card of its class and mana value), so
every number that asks when the card comes out reads them (:class:`OwnCasts`); on any
other board, and for a card nobody counted, it changes nothing.

- A card of ``own_curve_copies`` copies and more has its OWN CURVE by own turn; one of
  fewer (never under ``least_copies``, ``own_counts.of``) its KIND'S curve at the
  card's own level: how often is known of it, when is not.
- The count is of all the copy's casts, however they were paid. So a cost that a count
  cuts takes nothing more off the turn (``ways.AsCast``), and each way to cast the card
  is a share of these same casts.
- A cast for more mana than every cast is made for (the card held for its dearer way, an
  ability read as a card of its own price) is nobody's count: the kind's curve at that
  mana, at the card's own level, so it never comes oftener than the card.

This module holds no number but 0 and 1."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from mtg_utils._analysis.links import own_counts
from mtg_utils._analysis.links.impact import NO_CLASS, ON_CURVE, Arrival, Board

#: ``(own turn, share)`` of each turn a seen copy comes on, among the games reaching it.
Turns = tuple[tuple[int, float], ...]
#: When a card of a kind is cast: ``Arrival.turns``' own signature.
Kinds = Callable[[float, tuple[float, ...], str], Turns]


def _in_all(turns: Turns, reaches: tuple[float, ...]) -> float:
    """The share of seen copies ``turns`` cast in all."""
    return sum(share * reaches[turn] for turn, share in turns if turn < len(reaches))


@dataclass(frozen=True)
class OwnCasts(Arrival):
    """When a seen copy of one counted card is cast (the module docstring)."""

    #: The board's own arrival: when a card of this one's kind is cast.
    first_cast: Arrival = ON_CURVE
    #: The mana every cast of the card is made for, at least.
    value: float = 0
    #: One average seen copy's casts by own turn (index 0 unused).
    casts: tuple[float, ...] = ()
    #: Whether enough copies were seen to say when, not only how often.
    by_turn: bool = True

    def first(self, mana_value: float) -> int:
        return self.first_cast.first(mana_value)

    def turns(
        self, mana_value: float, reaches: tuple[float, ...], cls: str = ""
    ) -> Turns:
        return self.counted(self.first_cast.turns, mana_value, reaches, cls)

    def counted(
        self, kinds: Kinds, mana_value: float, reaches: tuple[float, ...], cls: str
    ) -> Turns:
        """:meth:`turns` where a card of this one's kind is cast as ``kinds`` says."""
        if cls == NO_CLASS:
            return kinds(mana_value, reaches, cls)
        if self.by_turn and mana_value <= self.value:
            return tuple(
                (turn, casts / reaches[turn])
                for turn, casts in enumerate(self.casts)
                if casts and turn < len(reaches) and reaches[turn]
            )
        kind = _in_all(kinds(min(mana_value, self.value), reaches, cls), reaches)
        level = sum(self.casts) / kind if kind else 0
        dearer = kinds(mana_value, reaches, cls)
        return tuple((turn, share * level) for turn, share in dearer)


def on(card: dict, board: Board, value: float) -> Board:
    """``board`` with ``card``'s own casts in the place of its kind's, every one of them
    made for ``value`` mana at least; ``board`` itself where they are not counted, or
    not read there."""
    if not board.own_counts or not board.arrival.rows:
        return board
    counted = own_counts.of(card)
    if counted is None or isinstance(board.arrival, OwnCasts):
        return board
    arrival = OwnCasts(
        name=f"its own casts: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        value=value,
        casts=(0, *counted.casts),
        by_turn=counted.by_turn,
    )
    return replace(board, arrival=arrival)


def no_oftener(share: float, arrival: Arrival) -> float:
    """``share`` of the seen copies of a card that comes out by ``arrival``, no more of
    them than its own casts where those were counted: for a reading that asks the games
    reaching a turn and no cast (:data:`~impact.NO_CLASS`)."""
    while not isinstance(arrival, OwnCasts):
        under = getattr(arrival, "first_cast", None)
        if under is None:
            return share
        arrival = under
    return min(share, sum(arrival.casts))


def kinds(arrival: Arrival) -> Arrival:
    """``arrival`` without the own casts :func:`on` put on it: any card of its kind."""
    return arrival.first_cast if isinstance(arrival, OwnCasts) else arrival
