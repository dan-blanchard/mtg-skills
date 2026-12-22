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
from itertools import combinations, pairwise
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
from mtg_utils._card_ir.paid_costs import (
    EACH,
    KICKS,
    MODES,
    PAID,
    PLAIN,
    TIMES,
    WAYS,
    cast_way,
    on_each,
    picks_of,
    split_id,
    way_id,
)
from mtg_utils._card_ir.trees import phase_records_for

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence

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
    extra = _extra(card, _in_mana(costs[0]))
    return extra if extra is not None and extra.mana else None


def _in_mana(cost: object) -> dict | None:
    """The mana of an extra ``cost`` as phase writes it, ``None`` for another cost."""
    if not isinstance(cost, dict) or cost.get("type") != "Mana":
        return None
    mana = cost.get("cost") or cost.get("data")
    return mana if isinstance(mana, dict) else None


def _extra(card: dict, *manas: dict | None) -> Extra | None:
    """The mana of ``manas`` together, beyond ``card``'s own colours; ``None`` where one
    is no mana, or mana nobody counts ({C}, {X})."""
    asked, shards = 0, []
    for mana in manas:
        if mana is None:
            return None
        mine = [str(shard) for shard in mana.get("shards") or ()]
        asked += int(mana.get("generic") or 0) + len(mine)
        shards += mine
    if _UNCOUNTED & set(shards):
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
    return () if extra is None else _paid(card, extra, board)


def _paid(card: dict, extra: Extra, board: Board) -> tuple[float, ...]:
    """By own turn, the share of the casts of ``card`` that pay ``extra``."""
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


# ── a card with more ways than two ─────────────────────────────────────────────────
class Cast(NamedTuple):
    """One way to cast a card: what it takes, and its mana beyond the printed cost."""

    way: str
    extra: Extra


#: phase's names of the keywords read here.
_ESCALATE = "Escalate"
_ENTWINE = "Entwine"
_OVERLOAD = "Overload"
#: The keywords whose repeated payment copies the spell or the creature: no count of
#: the record holds what the copies do (replicate, CR 702.56a).
_COPIES = frozenset({"Replicate"})


def _keyword(front: dict, name: str) -> dict | None:
    for held in front.get("keywords") or ():
        if isinstance(held, dict) and name in held:
            return held[name]
    return None


def _sets(modes: int, most: int) -> list[tuple[int, ...]]:
    return [s for n in range(1, most + 1) for s in combinations(range(modes), n)]


def _mode_casts(card: dict, front: dict) -> list[Cast | None]:
    """Each set of modes one cast may take, at what it asks for: every mode its own
    cost (spree, CR 702.172a; tiered, CR 702.183a), a cost for each mode beyond the
    first (escalate, CR 702.120a), one for all of them (entwine, CR 702.42a)."""
    modal = front["modal"]
    modes, most = int(modal["mode_count"]), int(modal["max_choices"])
    spells = [a for a in front.get("abilities") or () if a.get("kind") == "Spell"]
    if len(spells) != modes:
        return []
    costs, all_of = modal.get("mode_costs") or (), modal.get("entwine_cost")
    each = _keyword(front, _ESCALATE)
    free: dict = {}
    asked: list[tuple[tuple[int, ...], list[dict | None]]]
    if costs:
        asked = [(s, [costs[i] for i in s]) for s in _sets(modes, most)]
    elif all_of:
        asked = [(s, [free]) for s in _sets(modes, 1)]
        asked.append((tuple(range(modes)), [_in_mana(all_of)]))
    elif each:
        asked = [
            (s, [free] + [_in_mana(each)] * len(s[1:])) for s in _sets(modes, most)
        ]
    else:
        return []
    out: list[Cast | None] = []
    for taken, manas in asked:
        extra = _extra(card, *manas)
        out.append(None if extra is None else Cast(cast_way(MODES, taken), extra))
    return out


def _paid_casts(card: dict, front: dict) -> list[Cast | None]:
    """The payments of two kickers, one, the other or both (CR 702.33b), or of a cost
    paid any number of times (multikicker, CR 702.33c; squad, CR 702.157a), as often as
    the lands counted pay it."""
    root = front.get("additional_cost") or {}
    data = root.get("data")
    if root.get("type") not in ("Kicker", "Optional") or not isinstance(data, dict):
        return []
    if _names(front.get("keywords") or ()) & (_NO_WAY | _COPIES):
        return []
    costs = [_in_mana(c) for c in data.get("costs") or [data.get("cost")]]
    kind, asked = KICKS, [(), *_sets(len(costs), len(costs))]
    if data.get("repeatable"):
        once = _extra(card, *costs)
        if once is None or not once.mana:
            return [None]
        most = len(_row(_LANDS, 1)) - 1 - int(card.get("cmc") or 0)
        kind, asked = TIMES, [(n,) for n in range(most // once.mana + 1)]
    elif len(costs) == 1:
        return []
    out: list[Cast | None] = []
    for taken in asked:
        manas = [costs[i] for i in taken] if kind == KICKS else costs * sum(taken)
        extra = _extra(card, *manas)
        out.append(None if extra is None else Cast(cast_way(kind, taken), extra))
    return out


def card_casts(card: dict) -> tuple[Cast, ...]:
    """Every way to cast ``card``, the cheapest first: ``()`` for a card with one way,
    with one optional payment (:func:`card_ways`), or with a way whose mana nobody
    counts or that is paid by giving something up."""
    oid = str(card.get("oracle_id") or "")
    records = phase_records_for(oid)
    if split_id(oid)[1] or not records:
        return ()
    front = records[0]
    found: list[Cast | None] = []
    if front.get("modal"):
        found = _mode_casts(card, front)
    elif front.get("additional_cost"):
        found = _paid_casts(card, front)
    elif (cost := _keyword(front, _OVERLOAD)) and on_each(front):
        # overload's cost is paid in place of the card's own (CR 702.96a)
        whole = _extra(card, cost)
        if whole is not None:
            beyond = max(0, whole.mana - int(card.get("cmc") or 0))
            found = [
                Cast(cast_way(EACH, (0,)), Extra(0, ())),
                Cast(cast_way(EACH, (1,)), Extra(beyond, whole.colours)),
            ]
    casts = [cast for cast in found if cast is not None]
    if len(casts) < len(found):
        return ()
    return tuple(sorted(casts, key=lambda c: c.extra.mana))


def cast_on(
    card: dict, board: Board, first: Cast, cast: Cast, share: tuple[float, ...] = ()
) -> tuple[dict, Board]:
    """``card`` on ``cast``, cast when a card of ``first``'s mana is, on ``share`` of
    those casts (all of them where ``()``)."""
    value = float(card.get("cmc") or 0) + first.extra.mana
    way = {**card, "oracle_id": way_id(str(card["oracle_id"]), cast.way), "cmc": value}
    arrival = AsCast(
        name=f"cast {cast.way}: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        printed=value,
        share=share,
    )
    return way, replace(board, arrival=arrival)


def _pays_too(card: dict, board: Board, first: Cast, cast: Cast) -> tuple[float, ...]:
    """By own turn, the share of ``first``'s casts on which ``cast``'s mana is paid."""
    more = cast.extra.mana - first.extra.mana
    if not more:
        return (1.0,) * len(board.reaches)
    dearer = {**card, "cmc": float(card.get("cmc") or 0) + first.extra.mana}
    return _paid(dearer, Extra(more, cast.extra.colours), board)


def best_ways(
    card: dict, board: Board, read: Callable[[dict, Board], float]
) -> tuple[tuple[dict, Board], ...]:
    """``card``'s ways to cast it as ``read`` (one figure of one family) takes them,
    each with the board it is read on: their figures add, for they share out one cast.

    A card with one way or two: :func:`card_ways`. With more, each turn's casts go to
    the best way their mana pays. A modal spell is first cast with the cheapest modes
    that hold the figure (a mode is a card of its mana: an option keeps its full
    number, the owner's decisions 122 and 125), any other card on its plain way (one of
    no mana that is nothing until its cost is paid, once paid); a dearer way takes the
    casts that pay it where its figure on them is the greater, so none is worth less
    than the plain card. No figure of the card's: its first way."""
    casts = card_casts(card)
    if not casts or not board.arrival.rows or is_read(board.arrival):
        return card_ways(card, board)
    kind = picks_of(casts[0].way)[0]
    if kind == MODES:
        held = (c for c in casts if read(*cast_on(card, board, c, c)))
        first = next(held, casts[0])
    else:
        first = casts[1 if kind == TIMES and not card.get("cmc") else 0]
    chain = [(first, (1.0,) * len(board.reaches))]
    for cast in casts:
        if cast.extra.mana < first.extra.mana or cast is first:
            continue
        paid = _pays_too(card, board, first, cast)
        paid = tuple(map(min, paid, chain[-1][1]))
        got, was = (
            abs(read(*cast_on(card, board, first, c, paid)))
            for c in (cast, chain[-1][0])
        )
        if got > was and not math.isclose(got, was):
            chain.append((cast, paid))
    if len(chain) == 1:
        return (cast_on(card, board, first, first),)
    ends = [*(share for _, share in chain[1:]), (0.0,) * len(board.reaches)]
    return tuple(
        cast_on(
            card,
            board,
            first,
            cast,
            tuple(here - then for here, then in zip(share, end, strict=True)),
        )
        for (cast, share), end in zip(chain, ends, strict=True)
    )


def alone_above(
    card: dict,
    board: Board,
    shared: Sequence[tuple[dict, Board]],
    read: Callable[[dict, Board], float],
) -> tuple[dict, Board] | None:
    """THE FLOOR: a card is never read below any ONE of its ways read alone, every cast
    on it at that way's mana. The way whose ``read`` is the greatest, where that is
    above the sum over ``shared``, the ways as they share out the casts; else
    ``None``. The counted share says what players did, the floor what the card can
    always do: a sweep with a cheap option is not worth half the sweep. On limited
    only a way that asks no colour outside the card's own."""
    casts = card_casts(card)
    if not casts and (extra := extra_cost(card)) is not None:
        casts = (Cast(PLAIN, Extra(0, ())), Cast(PAID, extra))
    oid = str(card.get("oracle_id") or "")
    if not casts or split_id(oid)[1] or not board.arrival.rows:
        return None
    if is_read(board.arrival):
        return None
    alone = [
        cast_on(card, board, cast, cast)
        for cast in casts
        if not (cast.extra.colours and measured(board))
    ]
    got = [(read(*way), way) for way in alone]
    if not got:
        return None
    most, best = max(got, key=lambda pair: pair[0])
    was = sum(read(*way) for way in shared)
    return best if most > was and not math.isclose(most, was) else None


def option_ways(
    card: dict, option: int | None, board: Board
) -> tuple[tuple[dict, Board], ...]:
    """The way that takes the one mode ``option`` of a card whose modes each have a
    cost, at that mode's mana (an option's figures are its own, full); ``None``: what
    happens whatever is chosen, at the cheapest. ``()`` for any other card."""
    casts = [c for c in card_casts(card) if picks_of(c.way)[0] == MODES]
    if not casts or not board.arrival.rows or is_read(board.arrival):
        return ()
    if option is None:
        way, on = cast_on(card, board, casts[0], casts[0])
        return (({**card, "cmc": way["cmc"]}, on),)
    taken = next(c for c in casts if picks_of(c.way)[1] == (option,))
    return (cast_on(card, board, taken, taken),)


__all__ = [
    "AsCast",
    "Cast",
    "Cut",
    "Extra",
    "alone_above",
    "as_cast",
    "best_ways",
    "card_casts",
    "card_cuts",
    "card_ways",
    "cast_on",
    "count_spread",
    "extra_cost",
    "is_read",
    "lands_at_least",
    "link_cut",
    "option_ways",
    "paid_shares",
    "printed_mana",
]
