"""The removal floor's guard: the tuner's own swaps never make a deck's removal
worse (the owner's ruling of 2026-12-13, "never make it worse").

On a format whose interaction row is a floor in events (``budgets.events_row``:
a board with a measured ``removal_floor``), the swap loop keeps the deck's
expected removals as each swap lands, read exactly as the row reads them: it
starts at the row's own unrounded sum (``events_exact``) and moves by each card
the swaps add or cut, at :func:`~mtg_utils._analysis.budgets.removal_worth`
times the row's ``seen`` share. A swap is refused when, after it, the deck would
expect fewer removals than before AND either it would fall under the floor from
at or over it, or, for a deck that started under the floor, it would end lower
than it started. A swap that raises or keeps the count is never refused, and
nothing here adds removal to a deck that is short (the owner refused that).
The cut of a refused swap takes the next add its search finds that the guard
allows (``swaps.past_refused``; the owner's decision of 2026-12-22).

Every other format, and a deck whose rows were read with no board, has no guard
(:meth:`RemovalGuard.of` returns ``None``): its swaps are made as before.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from mtg_utils._analysis.budgets import REMOVAL_ROLES, events_row, removal_worth

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.roles import DeckMana


@dataclass
class RemovalGuard:
    """The deck's expected removals as the swaps land, and the guard on them
    (the module docstring). ``start`` and ``now`` are in the row's units (the
    removals a game the row's ``events`` reports, unrounded); ``floor`` is the
    board's."""

    board: Board
    seen: float
    floor: float
    start: float
    now: float
    _worths: dict[str, float] = field(default_factory=dict)

    @classmethod
    def of(cls, budgets: Mapping, deck_mana: DeckMana | None) -> RemovalGuard | None:
        """The guard for a deck whose interaction row is in events, from that
        row; ``None`` for any other row (the format has no measured board)."""
        row = budgets.get("interaction") or {}
        board = deck_mana.board if deck_mana is not None else None
        if not events_row(row) or board is None or "events_exact" not in row:
            return None
        return cls(
            board=board,
            seen=row["seen"],
            floor=row["events_floor"],
            start=row["events_exact"],
            now=row["events_exact"],
        )

    def worth(self, record: dict, roles: Collection[str]) -> float:
        """One copy's share of the deck's expected removals, in the row's units
        (``removal_worth`` times ``seen``); read once per card."""
        if not REMOVAL_ROLES & set(roles):
            return 0.0
        key = record.get("oracle_id") or record.get("name", "")
        worth = self._worths.get(key)
        if worth is None:
            worth = removal_worth(record, roles, self.board) * self.seen
            self._worths[key] = worth
        return worth

    def book(self, record: dict, roles: Collection[str], step: int) -> None:
        """A copy of the card enters the deck (``step`` 1) or leaves it (-1)."""
        self.now += step * self.worth(record, roles)

    def refuses(self, lost: float, gained: float) -> bool:
        """Whether a swap that cuts ``lost`` of the deck's expected removals and
        adds ``gained`` is refused (the module docstring)."""
        if gained >= lost:
            return False
        after = self.now - lost + gained
        return after < self.floor <= self.now or after < self.start < self.floor
