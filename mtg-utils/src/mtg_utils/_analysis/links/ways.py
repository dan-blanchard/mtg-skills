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
  board carries (``CostLink.board_count``): generic alone (CR 118.7a);
- a {2/C} symbol (CR 107.4e): the mana its casts were counted to pay
  (``data/two_way_hybrid.json``); its mana value stays two a symbol (CR 202.3f).

On limited the counts are ``data/ways_to_cast.json``'s; elsewhere your creatures are the
board's own spread, artifacts its own mean with limited's spread at the turn of the same
mean, and graveyards limited's by own turn (carried). What tapped creatures and spent
graveyard cards would else have done is unread: HIGH. Emerge, evoke and the other costs
are no count: not read here.
"""

from __future__ import annotations

import functools
import math
import re
from dataclasses import dataclass, replace
from itertools import combinations, pairwise
from typing import TYPE_CHECKING, NamedTuple

from mtg_utils._analysis.card_reads import kept_in_hand
from mtg_utils._analysis.links import (
    card_kinds,
    cast_when,
    gates,
    having,
    how_many,
    own_casts,
    own_counts,
    own_stay,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.cost_changes import (
    GRAVEYARD_SPELLS,
    CostLink,
    card_cost_links,
)
from mtg_utils._analysis.links.impact import (
    LIMITED,
    ON_CURVE,
    Again,
    Arrival,
    AsAdventure,
    Board,
    arrival_class,
    as_permanent,
    cast_by,
    cast_turns,
    past_the_table,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.ways_inputs import (
    casualty_taken,
    emerge_given,
    gift_promised,
    given,
    given_row,
    given_up_for_mana,
    given_up_share,
    table,
    two_way,
)
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    filter_core_types,
    filter_predicates,
    fixed_count,
    since_your_last_turn,
)
from mtg_utils._card_ir.open_lines import open_cast
from mtg_utils._card_ir.paid_costs import (
    ANY_NUMBER,
    ARMS,
    EACH,
    KICKS,
    MODES,
    PAID,
    PLAIN,
    TIMES,
    WAYS,
    WORDS,
    cast_way,
    cost_count,
    on_each,
    picks_of,
    split_id,
    way_id,
    without_brackets,
)
from mtg_utils._card_ir.trees import derived_memo, phase_records_for, trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence

    from mtg_utils._analysis.links.deaths import DeathLink

#: The counts a cut reads, each a table of ``data/ways_to_cast.json``.
CREATURES = "creatures"
GRAVEYARD = "graveyard"
ARTIFACTS = "artifacts"
NONLAND_ARTIFACTS = "artifacts_nonland"
#: What may be tapped for a generic mana of a cost that says so (waterbend, CR 701.67a;
#: "tap four untapped artifacts, creatures, and/or lands"): an artifact creature is
#: counted twice (reads high).
HELPERS = "creatures and artifacts"
SPELLS = "graveyard_instants_sorceries"
#: The {2/C} symbols of the card's own cost, each paid with one mana or two.
TWO_WAY = "two-way symbols"
_TWO_WAY_SYMBOL = re.compile(r"\{2/([WUBRG])\}")
_LANDS = "lands"
#: Every creature on the battlefield (Blasphemous Act), yours and each opponent's.
EVERY_CREATURE = "every creature"
#: The total power or toughness of your creatures ("total:Power"), and of those with a
#: keyword ("total:Power:WithKeyword:Flying").
TOTAL = "total:"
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
_YOURS = "ObjectCount:You"
_OUTLAW = "Outlaw"
#: "Outlaws" are five creature types (CR 700.12), the file's one kind.
_OUTLAWS = "Subtype:Assassin|Mercenary|Pirate|Rogue|Warlock"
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
    #: The most it takes off, 0 for no bound (waterbend {5}: five).
    most: int = 0


def _of_a_kind(counts: str) -> str:
    """The kind of ``having``'s files an affinity's counted objects name ("ObjectCount:
    You:Frog"), ``""`` where nobody counted that kind."""
    mine, _, name = counts.rpartition(":")
    if mine != _YOURS:
        return ""
    # a Forest is a land first: its creature type's count is not of your lands
    if having.is_basic(name):
        return having.BASIC + name
    kind = _OUTLAWS if name == _OUTLAW else f"Subtype:{name}"
    # a noncreature kind (a Food, a Clue) is counted among your permanents, tokens in:
    # the kinds' file holds only the CREATURES of a kind
    if (
        name.lower() not in CREATURE_TYPES
        and kind in how_many.board_counts()["permanents"]
    ):
        return how_many.PERMANENT + kind
    return kind if having.counted_kind(kind) else ""


def _total(total_of: str) -> str:
    """The count of a cut by a total, ``""`` where the board holds no such property or
    nobody counted that kind of creature."""
    name, _, kind = total_of.partition(":")
    held = name in ("Power", "Toughness") and (not kind or having.counted_kind(kind))
    return TOTAL + total_of if held else ""


def _summed(total_of: str, board: Board, turn: int, card: dict) -> Spread:
    """The chances of each total of a property over your creatures: their number times
    a creature's mean printed one (counters unseen, LOW; one mean for every creature:
    a flier's own is lower, HIGH for it)."""
    name, _, kind = total_of.partition(":")
    mean = board.mean_power(None if name == "Power" else board.toughness_at_most)
    many = count_spread(CREATURES, board, turn, card)
    if kind:
        # each of them is of the kind by the counted share of your creatures that are
        each = having.creature_share(kind, turn, board) or 0.0
        some: dict[int, float] = {}
        for n, share in many:
            for k in range(n + 1):
                least = [having.tail(n, each, m) if m else 1.0 for m in (k, k + 1)]
                some[k] = some.get(k, 0.0) + share * (least[0] - least[1])
        many = tuple(some.items())
    return tuple((n * mean, share) for n, share in many)  # ty: ignore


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
    count = (
        _total(link.total_of)
        or _OBJECTS.get(link.counts)
        or link.board_count
        or _of_a_kind(link.counts or "")
    )
    return Cut(count, link.amount) if count else None


def _two_way_symbols(card: dict) -> list[str]:
    """The colours of the {2/C} symbols in the card's own cost (CR 107.4e: each paid
    with one mana of its colour or with two of any)."""
    from mtg_utils._analysis.links.cast_turn import printed_cost

    return _TWO_WAY_SYMBOL.findall(printed_cost(card))


def card_cuts(card: dict) -> tuple[Cut, ...]:
    """The cuts by a count on ``card``'s own cost."""
    found = [link_cut(link) for link in card_cost_links(card)]
    if _two_way_symbols(card):
        found.append(Cut(TWO_WAY, 1))
    return tuple(cut for cut in found if cut is not None)


def _mean(spread: Iterable[tuple[int, float]]) -> float:
    return sum(n * share for n, share in spread)


def both(a: Spread, b: Spread) -> Spread:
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


def _two_way_off(symbols: Sequence[str]) -> Spread:
    """The mana {2/C} ``symbols`` are paid with below two each: as counted for as many
    of different colours, all of it where one colour is all they ask (stated, HIGH: a
    deck of that colour)."""
    if len(set(symbols)) == 1:
        return ((len(symbols), 1.0),)
    counted = two_way().get(str(len(symbols))) or {}
    return tuple((int(n), share) for n, share in counted.items()) or ((0, 1.0),)


def count_spread(count: str, board: Board, turn: int, card: dict) -> Spread:
    """The chances of each number of ``count`` as own turn ``turn`` starts."""
    from mtg_utils._analysis.links.cost_impact import own_count

    if count == EVERY_CREATURE:
        found = count_spread(CREATURES, board, turn, card)
        for _ in range(board.players("theirs")):
            found = both(found, _creatures("theirs", board, turn))
        return found
    if count == TWO_WAY:
        return _two_way_off(_two_way_symbols(card))
    if count.startswith(TOTAL):
        return _summed(count.removeprefix(TOTAL), board, turn, card)
    if count == HELPERS:
        return both(
            *(
                count_spread(name, board, turn, card)
                for name in (CREATURES, NONLAND_ARTIFACTS)
            )
        )
    if count.startswith(having.BASIC):
        # beside a card of that one colour, the turn's land drop in (limited alone)
        colours = card.get("color_identity") or ()
        return having.own_basics(count, colours, turn, board) or ((0, 1.0),)
    if having.counted_kind(count):
        return having.spread(count, board, turn - 1, int(card.get("cmc") or 0))
    if count in (SPELLS, GRAVEYARD_SPELLS, GRAVEYARD):
        # the average deck's graveyard, limited's by own turn on every board, carried
        # (as ``cost_impact.deck_count``): the other boards hold one pooled rate a turn
        # (``Board.graveyard_per_turn``), which would fill it from the first turn
        name = GRAVEYARD if count == GRAVEYARD else SPELLS
        return tuple(enumerate(_row(name, turn)))
    if count.startswith((how_many.NEW, having.YOURS)):
        # the card is in your hand: never one of what it counts
        spread = how_many.levels_of(count, card, board, turn, out=False, itself=False)
        return spread or ((0, 1.0),)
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
    #: By own turn (index 0 unused), the chance that what every cast gives up or shows
    #: is there (CR 118.8: a cost that must be paid); ``()`` for a card that asks none.
    there: tuple[float, ...] = ()
    #: Whether a copy that could be cast is held for a turn :attr:`there` lets it be
    #: ("cast this spell only if ...", ``cast_when``); else each turn is asked anew.
    waits: bool = False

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
        """Every cast by own turn, on whichever way: the card's own where they were
        counted, whatever its cuts save or its cost asks for (``own_casts``)."""
        if isinstance(self.first_cast, own_casts.OwnCasts):
            return self.first_cast.counted(self._kinds, mana_value, reaches, cls)
        return self._kinds(mana_value, reaches, cls)

    def _kinds(
        self, mana_value: float, reaches: tuple[float, ...], cls: str
    ) -> tuple[tuple[int, float], ...]:
        """When a card of this one's kind and cost is cast."""
        row = self._row(mana_value, cls)
        if (
            not (self.off or self.there)
            or row is None
            or mana_value < self.printed
            or cls == "adventure"
        ):
            return own_casts.kinds(self.first_cast).turns(mana_value, reaches, cls)
        printed = _chances(row)
        left, held, out = 1.0, 0.0, []
        for turn in range(1, min(len(row), len(reaches))):
            chance = sum(
                share * max(printed[turn], _chances(self._row(asked, cls) or row)[turn])
                for asked, share in self.asks(mana_value, turn)
            )
            if self.there and not self.waits:
                chance *= self.there[min(turn, len(self.there) - 1)]
            ready = left * chance
            left -= ready
            if self.waits:
                # a copy that could be cast waits in the hand for a turn that lets it
                # be, while the game goes on
                held = held * reaches[turn] / (reaches[turn - 1] or 1) + ready
                ready = held * self.there[min(turn, len(self.there) - 1)]
                held -= ready
            if ready > 0 and reaches[turn] > 0:
                out.append((turn, ready / reaches[turn]))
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
    """Whether the card's cut is already in ``arrival``, a second cast's too; the spell
    half of an adventurer is cast for its own cost, which no cut of the card's is."""
    if isinstance(arrival, Again):
        return is_read(arrival.first_cast)
    return isinstance(arrival, AsCast | AsAdventure)


def is_stated(arrival: Arrival) -> bool:
    """Whether a rule of ours says when or how often the card is cast under
    ``arrival``: its cut's, a share of its casts; no count of its own casts is one."""
    if isinstance(arrival, Again):
        return is_stated(arrival.first_cast)
    if isinstance(arrival, own_casts.OwnCasts):
        return arrival.shared
    if not isinstance(arrival, AsCast) or arrival.share:
        return is_read(arrival)
    own = arrival.first_cast
    counted = isinstance(own, own_casts.OwnCasts) and own.by_turn
    return not counted or is_stated(own)


_AS_CAST: dict = derived_memo()
_CARD_WAYS: dict = derived_memo()


def least_mana(card: dict) -> float:
    """The mana every cast of ``card`` is made for at least: its printed value, and what
    its text adds to each of them (the arm of mana it is read on, its cheapest mode)."""
    if (arm := mana_arm(card)) is not None:
        more = arm.extra.mana
    elif (must := must_pay(card)) is not None:
        more = must.mana
    else:
        casts = card_casts(card)
        more = casts[0].extra.mana if casts else 0
        if casts and not card.get("cmc") and picks_of(casts[0].way)[0] == TIMES:
            more = casts[1].extra.mana  # nothing until its cost is paid (best_ways)
    return printed_value(card) + more


def _counted(card: dict, board: Board) -> Board:
    """``board`` with ``card``'s own casts, where they were counted."""
    from mtg_utils._analysis.links import face_down

    if card.get("layout") == "adventure":
        both = own_casts.halves(card, board)
        return both[0] if both else board
    if (face_up := face_down.lines_on(card, board)) is not None:
        return face_up
    return own_stay.on(card, own_casts.on(card, board, least_mana(card)))


def as_cast(card: dict, board: Board) -> Board:
    """``board`` with the arrival ``card``'s own cut gives it, and with its own casts on
    a board that reads them (``own_casts``): ``board`` itself for a card with neither,
    on a board with no arrival table (on curve), and where it is already read, so a
    number and the numbers it calls read it once. A card with an Adventure or an Omen,
    read whole, comes out as its permanent is counted to (``impact.as_permanent``). In
    the sets the card is played in (``card_kinds.at_home``).

    The same board object each time it is asked while the card is in hand, so the
    readings kept by the board are met again."""
    board = card_kinds.at_home(card, board)
    if (
        not board.arrival.rows
        or is_read(board.arrival)
        or isinstance(board.arrival, own_casts.OwnCasts)
    ):
        return board
    return kept_in_hand(
        _AS_CAST, card, (id(board),), board, lambda: _as_cast(card, board)
    )


#: phase's name for a static line it parks unread.
UNREAD_STATIC = "static_structure"
#: The layouts whose record joins the costs of two halves cast one at a time.
TWO_HALVES = ("split", "aftermath")


def _at_its_price(card: dict, board: Board) -> Board:
    """``board`` as a card dearer than the arrival table's last row comes out
    (``impact.past_the_table``): a card nothing makes cheaper, a warped one too, whose
    own figures are the cast at its full price (CR 702.185a). Any other is held by the
    table's last row, counted on just such cards; so is a card with a static line nobody
    reads, for it may be what cuts the cost ("If your life total is less than your
    starting life total, this spell costs {X} less"). A card of two halves (a Room, an
    aftermath card) is never cast for both of its costs together (CR 709.3a)."""
    from mtg_utils._analysis.links.cast_turn import WARP, cost_feature

    dear = past_the_table(printed_value(card), board)
    if dear is board or card.get("layout") in TWO_HALVES:
        return board
    feature = cost_feature(card)
    cut = bool(card_cuts(card) or feature) and not feature.endswith(f": {WARP}")
    unread = any(tree.has_residue(UNREAD_STATIC) for tree in trees_for(dict(card)))
    return board if cut or unread else dear


def _as_cast(card: dict, board: Board) -> Board:
    board = _at_its_price(card, as_permanent(card, board))
    arrival = board.arrival
    cuts = card_cuts(card)
    way = split_id(str(card.get("oracle_id") or ""))[1]
    if isinstance(arrival, Again):
        first = as_cast(card, replace(board, arrival=arrival.first_cast)).arrival
        if first is arrival.first_cast:
            return board
        return replace(board, arrival=replace(arrival, first_cast=first))
    board = _counted(card, board)
    if not cuts and not way and not cast_when.shares(card, board):
        return board
    return replace(board, arrival=_arrival(cuts, card, board))


def _arrival(cuts: tuple[Cut, ...], card: dict, board: Board) -> AsCast:
    from mtg_utils._analysis.links.cast_turn import card_pips

    off: list[Spread] = [((0, 1.0),)] if cuts else []
    for turn in range(1, len(board.reaches) if cuts else 1):
        spread: Spread = ((0, 1.0),)
        for cut in cuts:
            each = count_spread(cut.count, board, turn, card)
            spread = both(spread, tuple((n * cut.unit, share) for n, share in each))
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
        # a turn its own "cast this spell only if" lets it be cast on
        there=(only_on := cast_when.shares(card, board)),
        waits=bool(only_on),
    )


# ── a card cast for more ───────────────────────────────────────────────────────────
class Extra(NamedTuple):
    """The one optional extra cost of a card that is mana alone."""

    mana: int
    #: Its coloured symbols the card's own cost does not hold, by letter.
    colours: tuple[tuple[str, int], ...]
    #: Whether creatures and artifacts may be tapped for it (waterbend, CR 701.67a).
    helped: bool = False


#: phase's names of the coloured symbols.
_LETTERS = {
    "White": "W",
    "Blue": "U",
    "Black": "B",
    "Red": "R",
    "Green": "G",
    # {C} (CR 107.4c): no colour of the card's. A {C} kicker reads its own count on a
    # measured board (:func:`paid_shares`); elsewhere the lands alone
    "Colorless": "C",
}
#: The shard that is no fixed amount: such a cost is owed.
_UNCOUNTED = frozenset({"X"})
_WATERBEND = "Waterbend"
_AWAKEN = "Awaken"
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
    if not root and (whole := _keyword(front, _AWAKEN)) is not None:
        # paid in place of the card's own cost (CR 702.113a): what it asks beyond it
        dearer = _extra(card, whole.get("cost"))
        more = dearer.mana - int(card.get("cmc") or 0) if dearer else 0
        return dearer._replace(mana=more) if dearer and more > 0 else None
    if not isinstance(data, dict) or data.get("repeatable"):
        return None
    if _names(front.get("keywords") or ()) & _NO_WAY:
        return None
    costs = data.get("costs") if root.get("type") == "Kicker" else [data.get("cost")]
    if root.get("type") not in ("Kicker", "Optional") or not costs or len(costs) > 1:
        return None
    extra = _extra(card, _in_mana(costs[0]))
    if extra is None or not extra.mana:
        return None
    return extra._replace(helped=costs[0].get("type") == _WATERBEND)


def _in_mana(cost: object) -> dict | None:
    """The mana of an extra ``cost`` as phase writes it, ``None`` for another cost."""
    if not isinstance(cost, dict) or cost.get("type") not in ("Mana", _WATERBEND):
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


#: The counted rows of evidence, its total after the colon.
_EVIDENCE = "CollectEvidence:"


def evidence_on(turn: int) -> dict[int, float]:
    """By each total of evidence a card was counted at, the share of own turns ``turn``
    on which it can be paid."""
    return {
        int(row.removeprefix(_EVIDENCE)): _on_turn(cell["by_turn"], turn)
        for row, cell in given().items()
        if row.startswith(_EVIDENCE)
    }


#: How often a deck has one colour more than its own and a kicker's, in a set whose
#: basic land types nobody counted: a step of the ladder.
_COLOUR_MORE = "sometimes"


def _all_of_them(card: dict, turn: int, colours: int) -> float:
    """Of the turns the rarer of ``colours`` kicker colours is there, those all of them
    are: by the basic land types counted in the card's own sets, equally likely which
    (``how_many.named_types``: LOW), else the stated :data:`_COLOUR_MORE` for each one
    more (HIGH in a set of two-colour decks)."""
    one = how_many.named_types(card, turn, 1)
    every = how_many.named_types(card, turn, colours)
    if one is None or every is None:
        return qp.step(_COLOUR_MORE) ** (colours - 1)
    return every / one if one else 0.0


def _joint(card: dict, extra: Extra, turn: int, by_lands: float) -> float:
    """Of limited's turns with the card's own lands, those with the extra mana and the
    kicker's colour too: the counted cell of this colour, mana value and kicker, else
    ``by_lands`` times what the colour leaves of it over the counted cells. Two colours
    at once (two kickers paid, CR 702.33b) are there on a share of the turns the lesser
    of the two is (:func:`_all_of_them`)."""
    if len(extra.colours) > 1:
        each = (
            _joint(card, extra._replace(colours=(one,)), turn, by_lands)
            for one in extra.colours
        )
        return min(each) * _all_of_them(card, turn, len(extra.colours))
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
    mana: its own copies', where a line of its own tells (``own_casts.paid``)."""
    whole = {**card, "oracle_id": split_id(str(card.get("oracle_id") or ""))[0]}
    return own_casts.paid(whole, board, _kinds_paid(card, board))


def _kinds_paid(card: dict, board: Board) -> tuple[float, ...]:
    """:func:`paid_shares` of any card of its cost: the turns whose lands pay both."""
    extra = extra_cost(card)
    if extra is None:
        return ()
    if "C" in dict(extra.colours) and measured(board):
        # a {C} kicker's own count (G617): the casts that were kicked, no other colour's
        cell = table()["colourless_kicker"]["by_turn"]
        return (0.0, *(_on_turn(cell, turn) for turn in range(1, len(board.reaches))))
    return _paid(card, extra, board)


def colourless_share(mana: int, board: Board) -> float:
    """How often a cost that asks {C} (CR 107.4c) can be paid of an ability on a card in
    its colours' decks: limited's {C} kickers' own count (G617: the casts that were
    kicked, by turn), pooled over the casts from the turn the ability's own ``mana`` is
    there (carried from a kicker to an ability; LOW: a kicker asks its mana beside the
    card's). 1 on a board nobody has counted (HIGH)."""
    if not measured(board):
        return 1.0
    cell = table()["colourless_kicker"]
    counted = list(zip(cell["by_turn"], cell["turn_casts"], strict=True))[mana:]
    casts = sum(many for _share, many in counted)
    return sum(share * many for share, many in counted) / casts if casts else 1.0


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
        helped = (
            count_spread(HELPERS, board, turn, card) if extra.helped else ((0, 1.0),)
        )
        full = sum(
            part * lands_at_least(value + max(0, extra.mana - n), board, turn)
            for n, part in helped
        )
        share = full / own if own > 0 else 0.0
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
    cast once. Kept for this card record and board object while the card is in hand."""
    board = card_kinds.at_home(card, board)
    return kept_in_hand(
        _CARD_WAYS,
        card,
        (id(card), id(board)),
        (card, board),
        lambda: _counted_once(_card_ways(card, board)),
    )


def _counted_once(
    ways: tuple[tuple[dict, Board], ...],
) -> tuple[tuple[dict, Board], ...]:
    """``ways`` of one card, whose figures are added: a line's own count is the whole
    copy's, so the first way that has the line takes it (``own_counts.once``)."""
    out: list[tuple[dict, Board]] = []
    for way, board in ways:
        on = board
        for before, _on in out:
            on = own_counts.once(before, on)
        out.append((way, on))
    return tuple(out)


def _card_ways(card: dict, board: Board) -> tuple[tuple[dict, Board], ...]:
    oid = str(card.get("oracle_id") or "")
    if board.arrival.rows and not split_id(oid)[1] and not is_read(board.arrival):
        if (arm := mana_arm(card)) is not None:
            return (cast_on(card, board, arm, arm),)
        if (price := other_payment(card)) is not None:
            return _two_ways(card, board, price)
        if (must := must_pay(card)) is not None:
            return (_must_way(card, board, must),)
    if not board.arrival.rows or split_id(oid)[1] or extra_cost(card) is None:
        return ((card, as_cast(card, board)),)
    ways = ({**card, "oracle_id": way_id(oid, way)} for way in WAYS)
    return tuple((way, as_cast(way, board)) for way in ways)


# ── a cost every cast pays (CR 118.8) ───────────────────────────────────────────────
#: phase's cost that returns permanents to hand.
_RETURNED = "ReturnToHand"


class Must(NamedTuple):
    """What a card's own text adds to every cast of it."""

    #: Generic mana, each of which :attr:`by` may pay instead.
    mana: int = 0
    by: str = ""
    #: The row of ``data/ways_given.json`` of what must be there to give up, ``""`` for
    #: what never lacks (a permanent, a card in hand, life).
    row: str = ""
    #: The cards of your graveyard it exiles.
    graveyard: int = 0
    #: phase's type of a cost that takes a permanent of yours, of any kind, back to your
    #: hand: what is cheapest to replay, a land (``families.price_paid``).
    returns: str = ""


def _creature_row(filt: dict) -> str:
    """The counted row of a permanent to give up: its own, else a creature's where a
    creature serves (reads low by the other type), ``""`` for none."""
    own = f"Sacrifice:{_asked_types(filt)}"
    if own in given():
        return own
    named = _asked_types(filt).split("+")
    return "Sacrifice:Creature" if "Creature" in named else ""


def _must(cost: dict) -> Must | None:
    """One cost that every cast pays, ``None`` for one nobody can read."""
    kind = cost.get("type")
    if kind == _WATERBEND:
        mana = cost.get("cost") or {}
        # {X} is 0 but on the stack (CR 202.3e), as in every other card's own cost
        return Must(int(mana.get("generic") or 0), HELPERS)
    filt = cost.get("target") or cost.get("filter") or {}
    if kind == "TapCreatures":
        # a land tapped for the cost is a mana not had: N more, that a creature (or an
        # artifact) may pay
        arms = filt.get("filters") or ()
        named = {str(k) for arm in arms for k in arm.get("type_filters") or ()}
        if "Land" not in named or "Creature" not in named:
            return None
        many = (cost.get("requirement") or {}).get("count")
        by = HELPERS if "Artifact" in named else CREATURES
        return Must(int(many), by) if many else None
    if kind == "Exile" and cost.get("zone") == "Graveyard" and not filt:
        many = cost_count(cost)
        # "exile X cards from your graveyard": X may be 0, so nothing lacks
        return Must(graveyard=0 if many == ANY_NUMBER else many)
    if kind in ("Discard", "PayLife"):
        return Must()
    if kind == "OneOf":
        # forage (CR 701.61a): the arm of your graveyard; the Food it may take instead
        # is not counted (low)
        arms = [must for arm in cost.get("costs") or () if (must := _must(arm))]
        return next((must for must in arms if must.graveyard), None)
    if kind in ("Sacrifice", "Exile", "ReturnToHand") and cost_count(cost) == 1:
        if _asked_types(filt) == "Permanent":
            return Must()
        row = _creature_row(filt)
        return Must(row=row) if row else None
    return None


def must_pay(card: dict) -> Must | None:
    """What every cast of ``card`` pays beside its mana, off its front face's typed
    record: a ``Required`` cost, or a ``Choice`` one of whose arms is mana (that arm,
    less where the graveyard pays) or never lacks. ``None``: none, or one unread, and
    for a card with two faces (the cost of an adventure is not the permanent's)."""
    records = phase_records_for(split_id(str(card.get("oracle_id") or ""))[0])
    if len(records) != 1:
        return None
    root = records[0].get("additional_cost") or {}
    if root.get("type") == "Required":
        cost = root.get("data") or {}
        must = _must(cost)
        # "return a permanent you control to its owner's hand" (Fear of Isolation)
        back = cost.get("type") == _RETURNED and must == Must()
        return Must(returns=_RETURNED) if back else must
    if root.get("type") != "Choice":
        return None
    arms = [arm for arm in root.get("data") or () if isinstance(arm, dict)]
    mana = [extra for arm in arms if (extra := _extra(card, _in_mana(arm)))]
    found = [must for arm in arms if (must := _must(arm))]
    if len(mana) == 1 and len(found) == 1 and found[0].graveyard:
        return Must(mana[0].mana, GRAVEYARD, graveyard=found[0].graveyard)
    return Must() if len(found) == len(arms) and Must() in found else None


def _must_way(card: dict, board: Board, must: Must) -> tuple[dict, Board]:
    """``card`` as a card of the mana it asks for with ``must`` paid, cast on the turns
    what it gives up is there: read by turn, each turn asked anew (reads high where a
    turn without a creature is followed by another)."""
    from mtg_utils._analysis.links.cast_turn import card_pips

    # the way that keeps the record as printed: what it promises is still asked
    whole = Cast(cast_way(ARMS, (0,)), Extra(must.mana, ()))
    way, on = cast_on(card, board, whole, whole)
    turns = range(1, len(board.reaches))
    off: list[Spread] = [((0, 1.0),)]
    there: list[float] = [1.0]
    for turn in turns:
        spread: Spread = ((0, 1.0),)
        chance = 1.0
        if must.graveyard:
            held = count_spread(GRAVEYARD, board, turn, card)
            enough = sum(part for n, part in held if n >= must.graveyard)
            if must.mana:  # "exile two cards from your graveyard or pay {1}{W}"
                spread = ((0, 1 - enough), (must.mana, enough))
            else:
                chance = enough
        elif must.mana:
            each = count_spread(must.by, board, turn, card)
            spread = tuple((min(n, must.mana), part) for n, part in each)
        elif must.row:
            chance = _on_turn(given()[must.row]["by_turn"], turn)
        off.append(spread)
        there.append(chance)
    # a cost that must be there; one that mana may pay instead only comes later
    gated = bool(must.row) or (must.graveyard > 0 and not must.mana)
    return way, replace(
        on,
        arrival=AsCast(
            name=on.arrival.name,
            rows=on.arrival.rows,
            first_cast=_counted(card, board).arrival,
            printed=float(way["cmc"]),
            floor=card_pips(card),
            off=tuple(off) if must.mana else (),
            there=tuple(there) if gated else (),
        ),
    )


# ── a card with more ways than two ─────────────────────────────────────────────────
class Cast(NamedTuple):
    """One way to cast a card: what it takes, and its mana beyond the printed cost."""

    way: str
    extra: Extra


#: phase's names of the keywords read here.
_ESCALATE = "Escalate"
_ENTWINE = "Entwine"
_OVERLOAD = "Overload"
_CLEAVE = "Cleave"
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


def _other_text(card: dict, kind: str, cost: dict) -> list[Cast | None]:
    """The two casts of a card with a cost paid in place of its own that changes its
    text (overload, CR 702.96a; cleave, CR 702.148a)."""
    whole = _extra(card, cost)
    if whole is None:
        return []
    beyond = max(0, whole.mana - int(card.get("cmc") or 0))
    return [
        Cast(cast_way(kind, (0,)), Extra(0, ())),
        Cast(cast_way(kind, (1,)), Extra(beyond, whole.colours)),
    ]


#: The keywords that copy the spell as it is cast (storm, CR 702.40a, with replicate).
_COPIED = _COPIES | {"Storm"}


def cast_for_its_mana_alone(card: dict) -> bool:
    """Whether ``card`` is cast one way, once, for a mana cost that is one amount: no
    additional cost, optional or not (kicker, gift, casualty, a sacrifice), no X, no
    mode or overload that is a way of its own, no copy of itself, and not itself read as
    one way of such a card."""
    oid = str(card.get("oracle_id") or "")
    if split_id(oid)[1] or "{X}" in str(card.get("mana_cost") or ""):
        return False
    front = next(iter(phase_records_for(oid)), {})
    copied = _names(front.get("keywords") or ()) & _COPIED
    return not (front.get("additional_cost") or copied or card_casts(card))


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
        found = _other_text(card, EACH, cost)
    elif (cost := _keyword(front, _CLEAVE)) and without_brackets(front):
        found = _other_text(card, WORDS, cost)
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
        first_cast=_counted(card, board).arrival,
        printed=value,
        share=share,
    )
    return way, replace(board, arrival=arrival)


def alone(
    card: dict, board: Board, casts: Sequence[Cast], cast: Cast
) -> tuple[dict, Board]:
    """``card`` with every cast of its on the one way ``cast``: as often as a card of
    that way's mana is cast, and never more often than one of a cheaper way of
    ``casts``: who can pay the dearer can pay the cheaper. (The rows hold other cards:
    those of seven mana and more are cast oftener on Commander than those of four.)"""

    def often(one: Cast) -> float:
        value = float(card.get("cmc") or 0) + one.extra.mana
        return cast_by(value, board, stays_as(card))

    here = often(cast)
    most = min(
        often(one) for one in (cast, *casts) if one.extra.mana <= cast.extra.mana
    )
    if not here or most >= here:
        return cast_on(card, board, cast, cast)
    return cast_on(card, board, cast, cast, (most / here,) * len(board.reaches))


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
    return _counted_once(
        tuple(
            cast_on(
                card,
                board,
                first,
                cast,
                tuple(here - then for here, then in zip(share, end, strict=True)),
            )
            for (cast, share), end in zip(chain, ends, strict=True)
        )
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
    price = None if casts else other_payment(card)
    if price is not None and (price.gives or not price.cut):
        casts = (Cast(PLAIN, Extra(0, ())),)
    oid = str(card.get("oracle_id") or "")
    if not casts or split_id(oid)[1] or not board.arrival.rows:
        return None
    if is_read(board.arrival):
        return None
    each = [
        alone(card, board, casts, cast)
        for cast in casts
        if not (cast.extra.colours and measured(board))
    ]
    got = [(read(*way), way) for way in each]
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
    return (alone(card, board, casts, taken),)


# ── a card paid for in something that is no mana ───────────────────────────────────
class Price(NamedTuple):
    """What a way is paid with that is no mana."""

    #: phase's cost type and what it asks for, a row of ``data/ways_given.json``; one of
    #: :data:`_ALWAYS` where nothing can be missing.
    row: str
    #: Whether something is GIVEN UP (a permanent, a gift to an opponent): whether to
    #: is then a matter of worth, so both policies are handed out (:func:`given_ways`).
    #: Creatures tapped, a graveyard's cards and a card shown are in no figure.
    gives: bool
    #: How many of it one cast gives up.
    count: int = 1
    #: The mana the payment takes off the card's own cost ("costs {2} less").
    cut: int = 0
    #: Whether the payment copies the spell (casualty, CR 702.153a).
    copies: bool = False
    #: Of the casts that can pay it, the share that do (casualty's and gift's are
    #: counted).
    taken: float = 1.0
    #: Whether the registry reads the plain card and this way is handed out beside it
    #: (emerge, G611 (e)): ``card_ways`` never reads it and nothing is paid there.
    beside: bool = False
    #: What another cost asks to be there (:func:`ask`), ``None`` for nothing.
    asks: tuple[str, int] | None = None
    #: The mana another cost asks for, whatever the card's own symbols are; ``None``
    #: for a payment that takes mana off the card's own cost.
    whole: float | None = None

    def chance(self, turn: int) -> float:
        """The share of own turns ``turn`` on which it can be paid."""
        if self.row in _ALWAYS:
            return 1.0
        return _on_turn(given()[self.row]["by_turn"], turn)


#: A land of yours is there on every turn a spell is cast; a gift costs you nothing on
#: the board (CR 702.174a).
_GIFT = "Gift"
_A_LAND = "ReturnToHand:Land"
_FOR_MANA = "Mana"
_ALWAYS = frozenset({_GIFT, _A_LAND, _FOR_MANA})
_CASUALTY, _EMERGE = "Casualty", "Emerge"
_GIVES = frozenset({"Sacrifice", "ReturnToHand"})


def gift_kind(front: dict) -> str:
    """phase's type of the gift a card's front record may promise (CR 702.174a), ""
    for none."""
    kinds = (
        str(held[_GIFT].get("type"))
        for held in front.get("keywords") or ()
        if isinstance(held, dict) and held.get(_GIFT)
    )
    return next(kinds, "")


def gift_price(oid: str, front: dict) -> Price | None:
    """A promised gift, on the counted share of the card's casts. ``None``: no gift."""
    kind = gift_kind(front)
    taken = gift_promised(oid, kind)
    return Price(_GIFT, gives=True, taken=taken) if kind else None


def _asked_types(filt: dict) -> str:
    """The types a cost's filter names, "" for a narrowing no count holds."""
    arms = filt.get("filters") if filt.get("type") == "Or" else [filt]
    types, least = set(), ""
    for arm in arms or ():
        for kind in arm.get("type_filters") or ():
            types.add(kind if isinstance(kind, str) else str(kind.get("Subtype")))
        for prop in arm.get("properties") or ():
            value = prop.get("value") or {}
            if prop.get("type") == "Token":
                continue
            if prop.get("stat") != "Power" or value.get("type") != "Fixed":
                return ""
            least = f":{value['value']}"
    return "+".join(sorted(types)) + least


def _price_row(cost: dict) -> str:
    kind = str(cost.get("type"))
    if kind == "CollectEvidence":
        return f"{kind}:{cost.get('amount')}"
    if kind == "TapCreatures":
        return f"{kind}:{(cost.get('requirement') or {}).get('value')}"
    return f"{kind}:{_asked_types(cost.get('target') or cost.get('filter') or {})}"


def _price(cost: object, oracle_id: str = "") -> Price | None:
    """A cost of a card that is no mana, ``None`` for one whose chance nobody has
    counted."""
    if not isinstance(cost, dict):
        return None
    row = given_row(_price_row(cost), oracle_id)
    if row not in _ALWAYS and row not in given():
        return None
    many = cost_count(cost)
    if many == ANY_NUMBER:  # "sacrifice any number of creatures": nobody counts it
        return None
    gives = cost.get("type") in _GIVES
    return Price(row, gives, many if gives and many else 1)


def emerge_price(card: dict) -> Price | None:
    """``card``'s emerge cost (CR 702.119a) as a price: a creature (an artifact or a
    creature for "emerge from artifact": reads high) of the STATED mana value given up,
    which takes that much generic mana off the emerge cost; ``cut`` what the whole
    takes off the card's own mana value. ``None``: no emerge, or no cheaper."""
    from mtg_utils._analysis.links.cast_turn import card_pips

    oid = split_id(str(card.get("oracle_id") or ""))[0]
    front = next(iter(phase_records_for(oid)), {})
    found = next(
        (
            held["Emerge"]
            for held in front.get("keywords") or ()
            if isinstance(held, dict) and "Emerge" in held
        ),
        None,
    )
    if found is None:
        return None
    mana = found.get("mana_cost") or {}
    shards = mana.get("shards") or ()
    asked = int(mana.get("generic") or 0) + len(shards)
    less = asked - emerge_given()
    cut = int(float(card.get("cmc") or 0) - max(len(shards), less, card_pips(card)))
    if cut <= 0:
        return None
    filt = found.get("sacrifice_filter") or {}
    row = (
        "Sacrifice:Creature"
        if filt.get("type_filters") == ["Creature"]
        else "Sacrifice:Artifact+Creature"
    )
    return Price(row, gives=True, cut=cut, beside=True)


def any_number_price(card: dict) -> Price | None:
    """An optional sacrifice of ANY NUMBER of permanents, each of which takes mana off
    the card's own cost, as ONE of them given up (STATED, LOW: a turn with more to
    spare gives more), handed out beside the plain card as emerge is: how many are
    given nobody has counted. ``None``: no such cost."""
    oid = split_id(str(card.get("oracle_id") or ""))[0]
    # the front face's record: a back face's cost is no cost of the front's price
    front = next((r for r in phase_records_for(oid) if not r.get("face_index")), {})
    root = front.get("additional_cost") or {}
    cost = (root.get("data") or {}).get("cost") if root.get("type") == "Optional" else 0
    if not cost or (cost.get("type"), cost_count(cost)) != ("Sacrifice", ANY_NUMBER):
        return None
    cut = sum(
        link.amount or 0
        for link in card_cost_links(card)
        if (link.what, link.direction) == ("itself", "reduce")
        and link.condition == "AdditionalCostPaid"
    )
    # a creature serves for "nonland permanent" and "creature" alike: its counted row
    return (
        Price("Sacrifice:Creature", gives=True, cut=cut, beside=True) if cut else None
    )


#: The word of a cost paid in place of the card's own (CR 118.9).
OTHER_COST = "another cost in place of the card's own, on the casts that can pay it"
#: What another player did this turn, which no file counts by turn: a step of the
#: ladder (the row ``R2W.other.s3``).
_SELDOM = "seldom"


def ask(cond: object) -> tuple[str, int] | None:
    """What another cost asks to be there, a key :func:`_holds` answers and how many:
    a kind you control, the creatures on the whole battlefield, or something an
    opponent did this turn. ``None`` where nothing answers."""
    from mtg_utils._analysis.links.holds import asked

    qty = getattr(getattr(cond, "lhs", None), "qty", None)
    least = fixed_count(getattr(cond, "rhs", None))
    if since_your_last_turn(qty):
        return None
    if getattr(cond, "comparator", "") == "GE" and least:
        player, scope = getattr(qty, "player", None), getattr(qty, "scope", None)
        if tag_of(qty) in ("PlayerActionsThisTurn", "SpellsCast"):
            theirs = tag_of(player) == "Opponent" or scope == "Opponents"
            return (_SELDOM, least) if theirs else None
        filt = getattr(qty, "filter", None)
        if (
            tag_of(qty) == "ObjectCount"
            and getattr(filt, "controller", None) is None
            and filter_core_types(filt) == ("Creature",)
            and set(filter_predicates(filt)) <= {"InZone"}
        ):
            return EVERY_CREATURE, least
        if key := how_many.key_of(qty):
            return key, least
    if (got := asked(cond)) is None:
        many = tag_of(qty) == "ZoneCardCount" and scope_is_yours(qty)
        # three cards of a kind in your graveyard: no file counts the kind there
        return (_SELDOM, least) if many and least and least > 1 else None
    kind, number, _others = got
    return (kind, number) if counted_ask(kind, number) else None


def scope_is_yours(qty: object) -> bool:
    """Whether a count of a zone's cards is of its controller's own graveyard."""
    return (getattr(qty, "scope", None), getattr(qty, "zone", None)) == (
        "Controller",
        "Graveyard",
    )


def counted_ask(kind: str, least: int) -> bool:
    """Whether a file counts how often you have ``least`` of ``kind``."""
    gate = gates.Gate(kind, least, when=gates.AS_CAST)
    return gates.when(gate, 0.0, LIMITED, "") is not None


def at_its_casts(asks: tuple[str, int], card: dict, board: Board) -> float:
    """PER CAST: the chance that what a line of ``card``'s own cast asks to be there
    ("you may cast this as though it had flash if you control a Human") is there on the
    turn it is cast, over its casts by turn."""
    casts = cast_turns(float(card.get("cmc") or 0), board, stays_as(card))
    whole = sum(n for _turn, n in casts)
    held = sum(n * _holds(asks, card, board, turn) for turn, n in casts)
    return held / whole if whole else 0.0


def _holds(asks: tuple[str, int] | None, card: dict, board: Board, turn: int) -> float:
    """The chance, on own turn ``turn``, that what another cost asks is there."""
    if asks is None:
        return 1.0
    key, least = asks
    if key == _SELDOM:
        return qp.step(_SELDOM)
    if key == EVERY_CREATURE or key.startswith(how_many.NEW):
        spread = count_spread(key, board, turn, card)
        return sum(share for many, share in spread if many >= least)
    # the one reader of a condition, as the card is cast
    gate = gates.Gate(key, least, when=gates.AS_CAST)
    there = gates.when(gate, float(card.get("cmc") or 0), board, stays_as(card))
    return there(turn) if there else 0.0


def alternative_price(card: dict) -> Price | None:
    """The cost ``card`` may be cast for in place of its own (CR 118.9), off its front
    face's one typed casting option: LESS MANA where what it asks is there (one cast,
    for less on those turns), or a creature sacrificed or a land returned for no mana,
    handed out beside the plain card as emerge is (any creature's count for one of a
    colour: HIGH). ``None``: no such option or no cheaper, a card of the hand given up
    or a condition nobody counts."""
    oid = split_id(str(card.get("oracle_id") or ""))[0]
    front = next(iter(phase_records_for(oid)), {})
    options = [
        option
        for option in front.get("casting_options") or ()
        if option.get("kind") == "AlternativeCost" and not open_cast(front, option)
    ]
    if len(options) != 1 or front.get("additional_cost") or front.get("modal"):
        return None
    tree = next(iter(trees_for({**card, "oracle_id": oid})), None)
    conditions = tree.card_alt_cost_conditions if tree else ()
    asks = ask(conditions[0]) if conditions else None
    if options[0].get("condition") and asks is None:
        return None
    cost = options[0].get("cost") or {}
    mana, row = _extra(card, _in_mana(cost)), _FOR_MANA
    if mana is None:
        filt = cost.get("target") or cost.get("filter") or {}
        named = {
            kind if isinstance(kind, str) else str(kind.get("Subtype"))
            for kind in filt.get("type_filters") or ()
        }
        if cost.get("type") == "ReturnToHand" and all(map(having.is_basic, named)):
            row = _A_LAND
        else:
            row = f"{cost.get('type')}:{'+'.join(sorted(named))}"
        if cost.get("type") not in _GIVES or cost_count(cost) != 1:
            return None
        if row not in _ALWAYS and row not in given():
            return None
    asked = float(mana.mana) if mana else 0.0
    cut = int(float(card.get("cmc") or 0) - asked)
    if cut <= 0:
        return None
    gives = mana is None
    return Price(row, gives=gives, cut=cut, beside=gives, asks=asks, whole=asked)


def casualty_paid(row: str) -> float:
    """Of the casts that can pay a casualty the row names (``Sacrifice:Creature:1``),
    the counted share that do, every card's together: a casualty handed to spells."""
    return casualty_taken("", row)


def beside_price(card: dict) -> Price | None:
    """The price of a way handed out beside the plain card (:attr:`Price.beside`)."""
    other = alternative_price(card)
    return (
        emerge_price(card)
        or any_number_price(card)
        or (other if other and other.beside else None)
    )


def other_payment(card: dict) -> Price | None:
    """The one optional payment of ``card`` that is no mana, off its front face's typed
    record: a permanent (bargain, CR 702.166a; casualty, CR 702.153a; a kicker), a gift
    (CR 702.174a), creatures tapped (teamwork, CR 702.194a), evidence (CR 701.59a) or a
    card shown. ``None``: none, one nobody has counted, or a modal card's."""
    oid = split_id(str(card.get("oracle_id") or ""))[0]
    front = next(iter(phase_records_for(oid)), {})
    root = front.get("additional_cost") or {}
    data, names = root.get("data"), front.get("keywords") or ()
    if not root:
        other = alternative_price(card)
        return other if other and not other.beside else None
    gift = gift_price(oid, front)
    if root.get("type") == "Required" and gift is not None:
        # a card in hand to discard is never missing: the gift is the one choice left
        return gift if _must(data or {}) == Must() else None
    if root.get("type") not in ("Kicker", "Optional") or not isinstance(data, dict):
        return None
    if front.get("modal") or data.get("repeatable"):
        return None
    costs = data.get("costs") or [data.get("cost")]
    price = gift or (_price(costs[0], oid) if len(costs) == 1 else None)
    if price is None:
        return None
    cut = sum(
        link.amount or 0
        for link in card_cost_links(card)
        if link.what == "itself"
        and link.direction == "reduce"
        and link.amount_kind == "fixed"
        and link.condition == "AdditionalCostPaid"
    )
    copies = _CASUALTY in _names(names)
    taken = casualty_taken(oid, price.row) if copies else price.taken
    # a permanent's copy is a token with terms of its own ("starting loyalty X", X the
    # creature's power): the copy stays the paid way's own event, learned, and that way
    # is read once
    copies = copies and arrival_class(stays_as(card)) == "instant or sorcery"
    return price._replace(cut=cut, copies=copies, taken=taken)


def _arms(card: dict) -> list[dict]:
    oid = split_id(str(card.get("oracle_id") or ""))[0]
    front = next(iter(phase_records_for(oid)), {})
    root = front.get("additional_cost") or {}
    return list(root.get("data") or ()) if root.get("type") == "Choice" else []


def mana_arm(card: dict) -> Cast | None:
    """The way that pays mana alone of a card with "sacrifice a creature or pay {4}": it
    has no plain way, and this one gives nothing up. ``None``: no such arm, or one of a
    colour outside the card's own."""
    arms = _arms(card)
    # "reveal a Kithkin card or pay {3}", "discard a card or pay {5}": how often it is
    # shown or discarded is not counted, and the arm of mana alone reads far too low: as
    # the card stands
    if not all(arm.get("type") in ("Mana", *_GIVES) for arm in arms):
        return None
    for i, cost in enumerate(arms):
        extra = _extra(card, _in_mana(cost))
        if extra is not None and not extra.colours:
            return Cast(cast_way(ARMS, (i,)), extra)
    return None


#: The words of a price paid for a larger removal (:func:`asked_for_its_size`), on a
#: card nobody counted.
FOR_ITS_SIZE = (
    "stated: given up only for a target the smaller effect does not kill, and on "
    "every cast that has one (by the counted ones HIGH for a kicker, LOW for a bargain)"
)
SIZE_UNCOUNTED = "stated: how often the smaller effect kills is even odds"
#: The routes that remove a creature by its size, and those that take one of any size.
_BY_SIZE = frozenset({"damage", "shrink"})
_WHATEVER_ITS_SIZE = frozenset({"destroy", "exile"})


def _does_more(given: Given) -> bool:
    """Whether the way that pays holds an instruction more than the way that does not
    ("it deals 3 damage instead and you scry 1")."""
    plain, paid = (
        sum(len(unit.effects) for tree in trees_for(way) for unit in tree.units)
        for way in (given.never[0][0], given.paying()[0])
    )
    return paid > plain


def asked_for_its_size(given: Given, board: Board) -> tuple[float, tuple[str, ...]]:
    """Of the casts that can pay an optional price for a LARGER removal ("-2/-2; if this
    spell was kicked, -6/-6 instead"), the share that do, with its word: to pay is its
    player's choice (CR 702.33a, 702.166a), and where the smaller effect kills its
    target nothing is given up for the larger. A smaller effect of a size nobody counts
    is the ladder's ``even``. 1 for a payment that buys anything else, or anything
    more: that is had at every cast that pays, and its price is read there too."""
    from mtg_utils._analysis.links.deaths import card_leave_links

    if given.price.beside or given.price.cut or given.price.copies:
        return 1.0, ()
    plain, paid = (
        [
            link
            for link in card_leave_links(way)
            if link.role == "effect" and link.route in _BY_SIZE | _WHATEVER_ITS_SIZE
        ]
        for way in (given.never[0][0], given.paying()[0])
    )
    if len(plain) != 1 or len(paid) != 1 or _does_more(given):
        return 1.0, ()
    (small,), (large,) = plain, paid
    if small.route not in _BY_SIZE or small.reach != "one" or large.reach != "one":
        return 1.0, ()
    if small.amount is None:
        return qp.step("even"), (FOR_ITS_SIZE, SIZE_UNCOUNTED)
    if large.route in _BY_SIZE and (large.amount or small.amount) <= small.amount:
        return 1.0, ()
    return 1 - board.killable(small.amount), (FOR_ITS_SIZE,)


def given_up_at(card: dict, board: Board) -> float | None:
    """The counted share of ``card``'s casts that gave a permanent of yours up, on a
    board that reads the cards' own counts (limited). ``None``: not counted."""
    oid = split_id(str(card.get("oracle_id") or ""))[0]
    return given_up_share(oid) if board.own_counts else None


def _as_often_as_given(
    card: dict, board: Board, price: Price, could: tuple[float, ...]
) -> tuple[float, ...]:
    """By own turn, of the casts of a card with an optional payment, the share that make
    it, where a board reads the cards' own counts: to give a permanent up is its
    player's choice (CR 702.33a, 702.166a), so what it costs and what it buys stand both
    at the share that did (G793). The card's own count (how often, not when); for one
    nobody counted the counted mean where the payment takes mana off, and for a larger
    removal the casts it is needed for; else, and off limited, ``could``: whenever it
    can be paid. Not a gift nor casualty's copy, which have counts of their own."""
    if not board.own_counts or not price.gives or price.copies or price.row == _GIFT:
        return could
    share = given_up_at(card, board)
    if share is None and price.cut and not price.beside:
        share = given_up_for_mana()
    if share is not None:
        return (0.0, *(share for _turn in could[1:]))
    if price.beside:
        return could
    oid = str(card["oracle_id"])
    plain, paid = ({**card, "oracle_id": way_id(oid, way)} for way in (PLAIN, PAID))
    both = Given(((plain, board),), ((plain, board), (paid, board)), price)
    needed, _said = asked_for_its_size(both, board)
    return tuple(one * needed for one in could)


def _took_the_cut(
    card: dict, board: Board, value: float, low: float, there: tuple[float, ...]
) -> tuple[float, ...]:
    """By own turn, of the casts of a card whose payment takes mana off, the share made
    with the thing there: it is cast on more of those turns than on the others."""
    cls = arrival_class(stays_as(card))
    full = board.arrival._row(value, cls)  # noqa: SLF001
    if full is None:
        return there
    cut = board.arrival._row(low, cls) or full  # noqa: SLF001
    out = [0.0]
    for turn, share in enumerate(there[1:], 1):
        plain, sooner = (_chances(row)[min(turn, len(row) - 1)] for row in (full, cut))
        early = share * max(plain, sooner)
        casts = early + (1 - share) * plain
        out.append(early / casts if casts > 0 else share)
    return tuple(out)


def _two_ways(
    card: dict, board: Board, price: Price
) -> tuple[tuple[dict, Board], tuple[dict, Board]]:
    """``card`` plain and with ``price`` paid, sharing out one cast as kicker's ways do
    (the owner's digest G548, G550): the paid way on the casts that can pay it, the
    plain way on the rest of that turn's casts. A cut the payment brings is ONE cast
    for less mana on the turns it can be paid, so never later than the printed card
    (``as_cast``'s rule). A payment that copies the spell (casualty, CR 702.153a) has
    the paid way's casts read twice."""
    from mtg_utils._analysis.links.cast_turn import card_pips

    oid = str(card["oracle_id"])
    value = float(card.get("cmc") or 0)
    turns = range(1, len(board.reaches))
    paid = (
        0.0,
        *(
            price.chance(turn) * price.taken * _holds(price.asks, card, board, turn)
            for turn in turns
        ),
    )
    floor = card_pips(card) if price.whole is None else price.whole
    off: tuple[Spread, ...] = ()
    less = max(0.0, value - price.cut)
    if price.cut:
        off = tuple(((0, 1 - s), (price.cut, s)) for s in paid)
        less = value
        paid = _took_the_cut(card, board, value, max(floor, less - price.cut), paid)
    paid = own_casts.paid(card, board, paid)
    paid = _as_often_as_given(card, board, price, paid)
    twice = 1 + int(price.copies)
    plain = tuple(1 - s for s in paid)
    out = []
    for way, share in ((PLAIN, plain), (PAID, tuple(twice * s for s in paid))):
        asked = value if way == PLAIN else less
        arrival = AsCast(
            name=f"cast {way} {price.row}: {board.arrival.name}",
            rows=board.arrival.rows,
            first_cast=_counted(card, board).arrival,
            printed=asked,
            floor=floor,
            off=off,
            share=share,
        )
        mine = {**card, "oracle_id": way_id(oid, way), "cmc": asked}
        out.append((mine, replace(board, arrival=arrival)))
    return out[0], out[1]


def copy_share(card: dict) -> float:
    """Of the uses a way of ``card`` is read on, the share that are a copy's: half on
    the way that pays a price which copies the spell (casualty, CR 702.153a: the
    original and its copy, :func:`_two_ways`), none on any other."""
    own, way = split_id(str(card.get("oracle_id") or ""))
    if way != PAID:
        return 0.0
    price = other_payment({**card, "oracle_id": own})
    return 0.0 if price is None else 1 - 1 / (1 + int(price.copies))


def _price_taken(card: dict, link: DeathLink) -> tuple[bool, float]:
    """``(is the price, share of the way's casts that make it)`` for ``link``."""
    own, way = split_id(str(card.get("oracle_id") or ""))
    # a cost of the spell itself, off its additional cost ("|spell")
    if (link.route, link.role, link.whose) != ("sacrifice", "cost", "yours"):
        return False, 1.0
    if not (link.ability.endswith("|spell") or link.verb == _EMERGE):
        return False, 1.0
    printed = {**card, "oracle_id": own}
    beside = beside_price(printed)
    if beside is not None and beside.gives:
        # given IN PLACE of mana (a Flare, emerge): the plain cast pays its mana, and
        # the way that gives it is handed out beside, with what it gives and saves. A
        # reader that wants the creature gone still reads it
        return True, 1.0
    if not way:
        return False, 1.0
    kind, picks = picks_of(way)
    if way in (PLAIN, PAID):
        price = other_payment(printed)
        if price is None or not price.gives:
            return False, 1.0
        # a paid way's casts are read twice for its copy, which is not cast (CR
        # 707.10) and so pays nothing
        return True, 1 / (1 + int(price.copies)) if way == PAID else 0.0
    if kind != ARMS or mana_arm(printed) is None:
        return False, 1.0
    arm = _arms(printed)[picks[0]]
    return True, 1.0 if arm.get("type") in _GIVES else 0.0


def is_price(card: dict, link: DeathLink) -> bool:
    """Whether ``link`` is the sacrifice a way of ``card`` gives up as its optional
    price or as the arm of "sacrifice a creature or pay {4}", off the link's typed
    shape: a sacrifice of yours that is a cost of the spell."""
    return _price_taken(card, link)[0]


def price_share(card: dict, link: DeathLink) -> float:
    """Of the casts a way of ``card`` is read on, the share that make ``link``: all
    but for a price (:func:`is_price`), which the way that gives nothing never pays
    and a copied spell pays once."""
    return _price_taken(card, link)[1]


class Given(NamedTuple):
    """The two policies on a card one of whose ways gives something up."""

    #: The card on the way that gives nothing, on every cast.
    never: tuple[tuple[dict, Board], ...]
    #: The giving way on the casts that can pay it, the other on the rest.
    always: tuple[tuple[dict, Board], ...]
    #: What the giving way is paid with.
    price: Price

    def paying(self) -> tuple[dict, Board]:
        """Of :attr:`always`, the way that pays."""
        return self.always[-1]


def given_ways(card: dict, board: Board) -> Given | None:
    """The two policies on a card one of whose ways GIVES SOMETHING UP, "never give"
    and "give whenever you can", for a reader that has points to weigh them by
    (G472 (a), G489): ALTERNATIVES, never added. ``None`` for any other card."""
    oid = str(card.get("oracle_id") or "")
    if not board.arrival.rows or split_id(oid)[1] or is_read(board.arrival):
        return None
    price = other_payment(card) or beside_price(card)
    if price is not None:
        if not price.gives:
            return None
        plain = Cast(PLAIN, Extra(0, ()))
        return Given(
            (cast_on(card, board, plain, plain),),
            _counted_once(_two_ways(card, board, price)),
            price,
        )
    arm = mana_arm(card)
    if arm is None:
        return None
    for i, cost in enumerate(_arms(card)):
        price = _price(cost, oid)
        if price is None or not price.gives:
            continue
        turns = range(1, len(board.reaches))
        counted = given_up_at(card, board)
        share = (
            0.0,
            *(price.chance(turn) if counted is None else counted for turn in turns),
        )
        free = Cast(cast_way(ARMS, (i,)), Extra(0, ()))
        rest = tuple(1 - s for s in share)
        return Given(
            (cast_on(card, board, arm, arm),),
            _counted_once(
                (
                    cast_on(card, board, arm, arm, rest),
                    cast_on(card, board, free, free, share),
                )
            ),
            price,
        )
    return None


__all__ = [
    "AsCast",
    "Cast",
    "Cut",
    "Extra",
    "Given",
    "Price",
    "alone_above",
    "as_cast",
    "asked_for_its_size",
    "beside_price",
    "best_ways",
    "card_casts",
    "card_cuts",
    "card_ways",
    "cast_on",
    "copy_share",
    "count_spread",
    "extra_cost",
    "gift_kind",
    "gift_price",
    "given_up_at",
    "given_ways",
    "is_price",
    "is_read",
    "is_stated",
    "lands_at_least",
    "least_mana",
    "link_cut",
    "mana_arm",
    "must_pay",
    "option_ways",
    "other_payment",
    "paid_shares",
    "price_share",
    "printed_mana",
]
