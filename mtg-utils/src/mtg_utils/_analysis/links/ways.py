"""A card's WAYS TO CAST it, the cheaper half (the owner's decision 167; G475): a card
whose own cost a count cuts comes down earlier than its mana value says.

One rule: on each own turn the card is a card of the mana it asks for THAT turn, and is
cast as often as a card of that mana value is then. With ``row(m)[t]`` the share of seen
copies of a card of mana value ``m`` cast on own turn ``t`` (``Board.arrival``) and
``h_m(t) = row(m)[t] / (1 - row(m)[1] - ... - row(m)[t - 1])`` the chance that a copy
not cast yet is cast on ``t``, a card of printed mana value ``p`` whose count takes
``k`` mana off with the chance ``P(k | t)`` is cast on ``t`` with the chance
``h(t) = sum of P(k | t) x max(h_(p - k)(t), h_p(t))``: never later than the printed
card, and with no count the printed row itself. ONE way, so nothing is split: every
family's number is read on a board whose arrival is the card's own (:class:`AsCast`).

What counts (:func:`link_cut`), read off the cost links' facts and never the text:

- convoke (CR 702.51a): your creatures at the turn's start. "Each colored mana in this
  spell's total cost" may be paid by a creature of that colour, so no floor;
- delve (CR 702.66a): the cards in your graveyard at your turn's start, "each generic
  mana" alone; improvise (CR 702.126a): your artifacts that are no lands, generic alone;
- affinity (CR 702.41a: "This spell costs {1} less to cast for each [text] you control")
  for artifacts or creatures, and a printed "costs {1} less for each ..." whose count a
  board carries (``CostLink.board_count``): generic alone (CR 118.7a).

On limited the counts are ``data/ways_to_cast.json``'s; elsewhere your creatures are the
board's own spread, artifacts its own mean with limited's spread at the turn of the same
mean, and graveyards limited's by own turn (carried). What tapped creatures and spent
graveyard cards would else have done is unread: HIGH. Emerge, evoke and the other costs
are no count: not read here.
"""

from __future__ import annotations

import functools
import math
from dataclasses import dataclass, replace
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from mtg_utils._analysis.links.cost_changes import (
    GRAVEYARD_SPELLS,
    CostLink,
    card_cost_links,
)
from mtg_utils._analysis.links.impact import (
    ON_CURVE,
    Again,
    Arrival,
    Board,
)
from mtg_utils._analysis.links.ways_inputs import table
from mtg_utils._card_ir.paid_costs import PAID, WAYS, split_id, way_id
from mtg_utils._card_ir.trees import phase_records_for

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

#: The counts a cut reads, each a table of ``data/ways_to_cast.json``.
CREATURES = "creatures"
GRAVEYARD = "graveyard"
ARTIFACTS = "artifacts"
NONLAND_ARTIFACTS = "artifacts_nonland"
SPELLS = "graveyard_instants_sorceries"
_LANDS = "lands"
#: Every creature on the battlefield (Blasphemous Act), yours and each opponent's.
EVERY_CREATURE = "every creature"
#: What a "rather than pay that mana" keyword counts.
_PAID_BY: dict[str, str] = {
    "Convoke": CREATURES,
    "Delve": GRAVEYARD,
    "Improvise": NONLAND_ARTIFACTS,
}
#: An affinity's or a printed cut's counted objects (``CostLink.counts``) with a table.
_OBJECTS: dict[str, str] = {
    "ObjectCount:You:Artifact": ARTIFACTS,
    "ObjectCount:You:Creature": CREATURES,
    "ObjectCount:any:Creature": EVERY_CREATURE,
}
_MEASURED = "measured"

#: Counts and their chances.
type Spread = tuple[tuple[int, float], ...]


class Cut(NamedTuple):
    """What takes mana off the card's own cost."""

    #: The count, one of the names above, else a board's (``CostLink.board_count``).
    count: str
    #: The mana each one takes off.
    unit: int
    #: Whether it pays coloured mana too (convoke, CR 702.51a).
    coloured: bool = False


def link_cut(link: CostLink) -> Cut | None:
    """The cut by a count ``link`` makes on its card's own cost, or ``None``: another
    link, a cut held for a condition or a turn, or a count nothing carries."""
    if link.what != "itself" or link.back_face or link.conditional or link.turns:
        return None
    if link.direction == "pay_instead":
        count = _PAID_BY.get(link.verb, "")
        return Cut(count, 1, link.verb == "Convoke") if count else None
    if link.direction != "reduce" or link.amount_kind != "counted" or not link.amount:
        return None
    count = _OBJECTS.get(link.counts) or link.board_count
    return Cut(count, link.amount) if count else None


def card_cuts(card: dict) -> tuple[Cut, ...]:
    """The cuts by a count on ``card``'s own cost."""
    found = (link_cut(link) for link in card_cost_links(card))
    return tuple(cut for cut in found if cut is not None)


def _mean(spread: Iterable[tuple[int, float]]) -> float:
    return sum(n * share for n, share in spread)


def _both(a: Spread, b: Spread) -> Spread:
    """The spread of the sum of two counts, read apart."""
    out: dict[int, float] = {}
    for n, share in a:
        for m, other in b:
            out[n + m] = out.get(n + m, 0.0) + share * other
    return tuple(sorted(out.items()))


def _around(mean: float) -> Spread:
    """A count known by its mean alone: the two whole numbers beside it."""
    low = math.floor(mean)
    return ((low, 1 - (mean - low)), (low + 1, mean - low))


def _row(name: str, turn: int) -> tuple[float, ...]:
    rows = table()[name]
    return tuple(rows[str(max(1, min(turn, len(rows))))])


@functools.cache
def _means(name: str) -> tuple[float, ...]:
    """The mean count by own turn (the lands' rows are the shares with AT LEAST m)."""
    rows = [_row(name, t + 1) for t in range(len(table()[name]))]
    if name == _LANDS:
        return tuple(sum(row[1:]) for row in rows)
    return tuple(_mean(enumerate(row)) for row in rows)


def _at_mean(name: str, mean: float) -> tuple[float, ...]:
    """Limited's row of ``name`` at the turn whose mean is ``mean``, two turns mixed
    where it falls between them: another board's own mean, limited's spread."""
    means = _means(name)
    for turn, (low, high) in enumerate(pairwise(means), start=1):
        if low <= mean <= high and high > low:
            part = (mean - low) / (high - low)
            here, then = _row(name, turn), _row(name, turn + 1)
            return tuple(
                (1 - part) * a + part * b for a, b in zip(here, then, strict=True)
            )
    return _row(name, len(means) if mean > means[0] else 1)


def measured(board: Board) -> bool:
    """Whether the file's counts were taken on ``board``."""
    return table()["meta"]["boards"].get(board.name) == _MEASURED


def _creatures(side: str, board: Board, turn: int) -> Spread:
    """One player's creatures as your turn ``turn`` starts, on the board's spread at
    the end of the turn before."""
    return board.spread(side, turn - 1) if turn > 1 else ((0, 1.0),)


def count_spread(count: str, board: Board, turn: int, card: dict) -> Spread:
    """The chances of each number of ``count`` as own turn ``turn`` starts."""
    from mtg_utils._analysis.links.cost_impact import own_count

    if count == EVERY_CREATURE:
        found = count_spread(CREATURES, board, turn, card)
        for _ in range(board.players("theirs")):
            found = _both(found, _creatures("theirs", board, turn))
        return found
    if count in (SPELLS, GRAVEYARD_SPELLS, GRAVEYARD):
        # the average deck's graveyard, limited's by own turn on every board, carried
        # (as ``cost_impact.deck_count``): the other boards hold one pooled rate a turn
        # (``Board.graveyard_per_turn``), which would fill it from the first turn
        name = GRAVEYARD if count == GRAVEYARD else SPELLS
        return tuple(enumerate(_row(name, turn)))
    if count not in (CREATURES, ARTIFACTS, NONLAND_ARTIFACTS):
        return _around(own_count(count, board, turn, card))
    if measured(board):
        return tuple(enumerate(_row(count, turn)))
    if count == CREATURES:
        return _creatures("yours", board, turn)
    # an average player's artifacts, read off the opponents' (creatures left out: LOW)
    theirs = board.their_permanents(frozenset({"Artifact"}), max(1, turn - 1))
    mean = theirs / board.players("theirs")
    return tuple(enumerate(_at_mean(count, mean)))


def lands_at_least(value: float, board: Board, turn: int) -> float:
    """The share of games with the mana of ``value`` lands on own turn ``turn``."""
    if measured(board):
        row = _row(_LANDS, turn)
    else:
        row = _at_mean(_LANDS, board.on_turn(board.your_lands, turn))
    return row[max(0, min(math.ceil(value), len(row) - 1))]


@functools.cache
def _chances(row: tuple[float, ...]) -> tuple[float, ...]:
    """By own turn, the chance that a copy not cast yet is cast then."""
    left, out = 1.0, [0.0]
    for share in row[1:]:
        out.append(share / left if left > 0 else 0.0)
        left -= share
    return tuple(out)


@dataclass(frozen=True)
class AsCast(Arrival):
    """When a card whose own cost a count cuts comes out (the module docstring): the
    board's own arrival (``first_cast``) read at the mana the card asks for on each
    turn. A value asked below the printed one is another cost's (a suspend's, an
    adventure's): the board's own row."""

    first_cast: Arrival = ON_CURVE
    #: The printed mana value.
    printed: float = 0
    #: The mana no cut takes off: the coloured symbols (CR 118.7a), 0 for convoke.
    floor: float = 0
    #: By own turn (index 0 unused), the chances of each number of mana off.
    off: tuple[Spread, ...] = ()
    #: By own turn (index 0 unused), the share of that turn's casts made on this way
    #: (:func:`paid_shares`); ``()`` for a card with one way: all of them.
    share: tuple[float, ...] = ()

    def _off(self, turn: int) -> Spread:
        return self.off[min(turn, len(self.off) - 1)] if self.off else ((0, 1.0),)

    def turns(
        self, mana_value: float, reaches: tuple[float, ...], cls: str = ""
    ) -> tuple[tuple[int, float], ...]:
        cast = self._casts(mana_value, reaches, cls)
        if not self.share:
            return cast
        last = len(self.share) - 1
        return tuple(
            (turn, cast_then * self.share[min(turn, last)])
            for turn, cast_then in cast
            if self.share[min(turn, last)] > 0
        )

    def of_casts(self, by_turn: Mapping[int, float]) -> float:
        casts = sum(by_turn.values())
        if not self.share or not casts:
            return 1.0
        last = len(self.share) - 1
        return sum(n * self.share[min(t, last)] for t, n in by_turn.items()) / casts

    def asks(self, value: float, turn: int) -> tuple[tuple[float, float], ...]:
        """What a cost of ``value`` asks on ``turn``, by mana, with the chances."""
        low = min(self.floor, value)
        return tuple((max(low, value - k), share) for k, share in self._off(turn))

    def _casts(
        self, mana_value: float, reaches: tuple[float, ...], cls: str
    ) -> tuple[tuple[int, float], ...]:
        """Every cast by own turn, on whichever way."""
        row = self._row(mana_value, cls)
        if (
            not self.off
            or row is None
            or mana_value < self.printed
            or cls == "adventure"
        ):
            return self.first_cast.turns(mana_value, reaches, cls)
        printed = _chances(row)
        left, out = 1.0, []
        for turn in range(1, min(len(row), len(reaches))):
            chance = sum(
                share * max(printed[turn], _chances(self._row(asked, cls) or row)[turn])
                for asked, share in self.asks(mana_value, turn)
            )
            if chance > 0 and reaches[turn] > 0:
                out.append((turn, left * chance / reaches[turn]))
            left *= 1 - chance
        return tuple(out)

    def _payable(self, value: float) -> float:
        """The first turn whose lands and mean cut pay ``value``."""
        for turn in range(1, math.ceil(value)):
            if value >= self.printed and turn >= sum(
                asked * share for asked, share in self.asks(value, turn)
            ):
                return turn
        return value

    def first(self, mana_value: float) -> int:
        return self.first_cast.first(self._payable(mana_value))

    def read_turn(self, value: float) -> float:
        return self.first_cast.read_turn(self._payable(value))


def printed_mana(arrival: Arrival, board: Board, turn: int) -> float:
    """Of the casts on ``turn``, the share made with the printed mana there, given that
    the mana asked for was: on those the cut SAVES mana, the others it made possible
    (G475, the check's change 10). 1 where no cut is read."""
    if not isinstance(arrival, AsCast):
        return 1.0
    asked = sum(
        share * lands_at_least(value, board, turn)
        for value, share in arrival.asks(arrival.printed, turn)
    )
    full = lands_at_least(arrival.printed, board, turn)
    return min(1.0, full / asked) if asked > 0 else 1.0


def is_read(arrival: Arrival) -> bool:
    """Whether the card's cut is already in ``arrival``, a second cast's too."""
    if isinstance(arrival, Again):
        return is_read(arrival.first_cast)
    return isinstance(arrival, AsCast)


def as_cast(card: dict, board: Board) -> Board:
    """``board`` with the arrival ``card``'s own cut gives it: ``board`` itself for a
    card with none, on a board with no arrival table (on curve), and where it is
    already read, so a number and the numbers it calls read it once."""
    arrival = board.arrival
    if not arrival.rows or is_read(arrival):
        return board
    cuts = card_cuts(card)
    if not cuts and not split_id(str(card.get("oracle_id") or ""))[1]:
        return board
    if isinstance(arrival, Again):
        first = as_cast(card, replace(board, arrival=arrival.first_cast)).arrival
        return replace(board, arrival=replace(arrival, first_cast=first))
    return replace(board, arrival=_arrival(cuts, card, board))


def _arrival(cuts: tuple[Cut, ...], card: dict, board: Board) -> AsCast:
    from mtg_utils._analysis.links.cast_turn import card_pips

    off: list[Spread] = [((0, 1.0),)] if cuts else []
    for turn in range(1, len(board.reaches) if cuts else 1):
        spread: Spread = ((0, 1.0),)
        for cut in cuts:
            each = count_spread(cut.count, board, turn, card)
            spread = _both(spread, tuple((n * cut.unit, share) for n, share in each))
        off.append(spread)
    way = split_id(str(card.get("oracle_id") or ""))[1]
    paid = paid_shares(card, board) if way else ()
    return AsCast(
        name=f"cast {way or 'for less'}: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        printed=float(card.get("cmc") or 0),
        floor=0 if any(cut.coloured for cut in cuts) else card_pips(card),
        off=tuple(off),
        share=paid if way == PAID else tuple(1 - share for share in paid),
    )


# ── a card cast for more ───────────────────────────────────────────────────────────
class Extra(NamedTuple):
    """The one optional extra cost of a card that is mana alone."""

    mana: int
    #: Its coloured symbols the card's own cost does not hold, by letter.
    colours: tuple[tuple[str, int], ...]


#: phase's names of the coloured symbols.
_LETTERS = {"White": "W", "Blue": "U", "Black": "B", "Red": "R", "Green": "G"}
#: The shards whose payment nobody has counted: {C} takes colourless mana alone (CR
#: 107.4c) and no deck's colourless sources are counted; {X} is no fixed amount. Such
#: a cost is owed, never read at another kind's figures.
_UNCOUNTED = frozenset({"Colorless", "X"})
#: The costs that buy a second cast (``cast_turn.SECOND_CAST_COSTS``'s own family) or a
#: gift to an opponent: no bigger way of this cast (the check's changes 6 and 7).
_NO_WAY = frozenset({"Buyback", "Gift"})


def _names(keywords: Iterable[object]) -> set[str]:
    return {next(iter(k)) if isinstance(k, dict) else str(k) for k in keywords}


def extra_cost(card: dict) -> Extra | None:
    """The extra mana ``card`` may be cast for, off its front face's typed record:
    ``Kicker`` with one cost, or an ``Optional`` one (offspring), paid once at most.
    ``None``: another cost, more than one, nothing to pay ({0}: certain already), or
    mana nobody counts ({C}, {X})."""
    oid = split_id(str(card.get("oracle_id") or ""))[0]
    front = next(iter(phase_records_for(oid)), {})
    root = front.get("additional_cost") or {}
    data = root.get("data")
    if not isinstance(data, dict) or data.get("repeatable"):
        return None
    if _names(front.get("keywords") or ()) & _NO_WAY:
        return None
    costs = data.get("costs") if root.get("type") == "Kicker" else [data.get("cost")]
    if root.get("type") not in ("Kicker", "Optional") or not costs or len(costs) > 1:
        return None
    mana = (costs[0] or {}).get("cost")
    if (costs[0] or {}).get("type") != "Mana" or not isinstance(mana, dict):
        return None
    shards = [str(shard) for shard in mana.get("shards") or ()]
    asked = int(mana.get("generic") or 0) + len(shards)
    if not asked or _UNCOUNTED & set(shards):
        return None
    printed = str(card.get("mana_cost") or "")
    beyond = [
        _LETTERS[s] for s in shards if s in _LETTERS and _LETTERS[s] not in printed
    ]
    return Extra(asked, tuple(sorted((c, beyond.count(c)) for c in set(beyond))))


def _on_turn(rows: Iterable[float], turn: int) -> float:
    held = tuple(rows)
    return held[min(turn, len(held)) - 1]


def _joint(card: dict, extra: Extra, turn: int, by_lands: float) -> float:
    """Of limited's turns with the card's own lands, those with the extra mana and the
    kicker's colour too: the counted cell of this colour, mana value and kicker, else
    ``by_lands`` times what the colour leaves of it over the counted cells."""
    value = int(card.get("cmc") or 0)
    colour = "".join(c for c in "WUBRG" if c in str(card.get("mana_cost") or ""))
    cells = [cell for rows in table()["off_colour"].values() for cell in rows]
    for cell in cells:
        mine = (cell["colour"], cell["mana_value"], cell["extra"])
        if mine == (colour, value, extra.mana) and cell["kicker"] == dict(
            extra.colours
        ):
            return _on_turn(cell["by_turn"], turn)
    left = []
    for cell in cells:
        lands = _row(_LANDS, turn)
        full = lands[min(cell["mana_value"] + cell["extra"], len(lands) - 1)]
        own = lands[min(cell["mana_value"], len(lands) - 1)]
        if full > 0 and own > 0:
            left.append(min(1.0, _on_turn(cell["by_turn"], turn) * own / full))
    return by_lands * (sum(left) / len(left) if left else 0.0)


def paid_shares(card: dict, board: Board) -> tuple[float, ...]:
    """By own turn (index 0 unused), the share of ``card``'s casts that pay its extra
    mana (the module docstring)."""
    extra = extra_cost(card)
    if extra is None:
        return ()
    value = float(card.get("cmc") or 0)
    spell = {"Instant", "Sorcery"} & set(
        str(card.get("type_line") or "").partition(" // ")[0].split()
    )
    rates = table()["use_rate"]["instants_sorceries"]["all"]["by_turn"]
    out = [0.0]
    for turn in range(1, len(board.reaches)):
        own = lands_at_least(value, board, turn)
        share = (
            lands_at_least(value + extra.mana, board, turn) / own if own > 0 else 0.0
        )
        share = min(1.0, share)
        if extra.colours and measured(board):
            share = _joint(card, extra, turn, share)
        if spell:
            share *= rates[str(min(turn, len(rates)))]["rate"]
        out.append(share)
    return tuple(out)


def card_ways(card: dict, board: Board) -> tuple[tuple[dict, Board], ...]:
    """``card`` on each way to cast it, with the board that way is read on: itself and
    :func:`as_cast`'s board for a card with one way, on a board with no arrival table
    and for a card already read on one, so a number and the numbers it calls split a
    cast once."""
    oid = str(card.get("oracle_id") or "")
    if not board.arrival.rows or split_id(oid)[1] or extra_cost(card) is None:
        return ((card, as_cast(card, board)),)
    ways = ({**card, "oracle_id": way_id(oid, way)} for way in WAYS)
    return tuple((way, as_cast(way, board)) for way in ways)


__all__ = [
    "AsCast",
    "Cut",
    "Extra",
    "as_cast",
    "card_cuts",
    "card_ways",
    "count_spread",
    "extra_cost",
    "is_read",
    "lands_at_least",
    "link_cut",
    "paid_shares",
    "printed_mana",
]
