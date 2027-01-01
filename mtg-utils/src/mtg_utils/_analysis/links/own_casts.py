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
- A card of several objects (a permanent and its Adventure or Omen, a Room's two doors,
  a creature and the 2/2 it is face down) is counted whole: where the file does not say
  which was cast, its casts are shared out turn by turn as often as each one's kind is
  cast on it (:func:`shared_out`, stated), and add up to the count. It says so of an
  Adventure (``own_counts.Own.half``, :func:`_parted`). An Adventure's
  creature cast from exile later (CR 716.3d) is no first cast from the hand: it stands
  beside them, as often after its spell as counted on its kind (:func:`halves`).
- A LAND's plays are its casts. Of a spell with a land on its other side the file counts
  the spell's casts alone, and no play of the land.
- An ability used FROM THE HAND (the card discarded for it) is none of its casts: its
  line has a count of its own (:func:`from_the_hand`).
- A cast for more mana than every cast is made for (the card held for its dearer way, an
  ability read as a card of its own price) is nobody's count: the kind's curve at that
  mana, at the card's own level, so it never comes oftener than the card.

This module holds no number but 0 and 1."""

from __future__ import annotations

import functools
import json
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from importlib.resources import files
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.links import cast_turn, gates, own_counts
from mtg_utils._analysis.links.impact import (
    NO_CLASS,
    ON_CURVE,
    Arrival,
    Board,
    after_its_spell,
    arrival_class,
    as_permanent,
    as_spell_half,
    cast_turns,
    printed_value,
    stays_as,
)
from mtg_utils._card_ir.crosswalk.boosts import named_object
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.cost_text import mana_value_of_cost
from mtg_utils._card_ir.crosswalk.reads import (
    activation_zone,
    effect_targets_optional,
    effect_wrapper_field,
    filter_core_types,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.paid_costs import KICKS, MODES, PAID, picks_of, split_id
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.deaths import DeathLink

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
    #: The casts of the same copies that come after a first one, by own turn: an
    #: Adventure's permanent from exile.
    later: tuple[float, ...] = ()
    #: Whether they are a share of a count of several objects, by a stated rule.
    shared: bool = False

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
                for turn, casts in enumerate(self.arrivals)
                if casts and turn < len(reaches) and reaches[turn]
            )
        kind = _in_all(kinds(min(mana_value, self.value), reaches, cls), reaches)
        level = sum(self.arrivals) / kind if kind else 0
        dearer = kinds(mana_value, reaches, cls)
        return tuple((turn, share * level) for turn, share in dearer)

    @property
    def arrivals(self) -> tuple[float, ...]:
        """Every cast of a seen copy by own turn, the first and :attr:`later` ones."""
        if not self.later:
            return self.casts
        return tuple(a + b for a, b in zip(self.casts, self.later, strict=True))


def _under(board: Board) -> OwnCasts | None:
    arrival: Arrival | None = board.arrival
    while arrival is not None and not isinstance(arrival, OwnCasts):
        arrival = getattr(arrival, "first_cast", None)
    return arrival


def are_read(board: Board) -> bool:
    """Whether a card's own casts are under the arrival of ``board``, whatever wraps
    them (one way to cast it, its second cast)."""
    return _under(board) is not None


def in_all(board: Board) -> float | None:
    """How often a seen copy is cast by the card's own casts under the arrival of
    ``board``, on every way to cast it; ``None`` where they are not read."""
    own = _under(board)
    return None if own is None else sum(own.casts)


def on(card: dict, board: Board, value: float) -> Board:
    """``board`` with ``card``'s own casts in the place of its kind's, every one of them
    made for ``value`` mana at least; ``board`` itself where they are not counted, or
    not read there."""
    if not board.own_counts or not board.arrival.rows:
        return board
    counted = own_counts.of(card)
    if counted is None or isinstance(board.arrival, OwnCasts):
        return board
    casts = (0, *counted.casts)
    return _with_casts(board, value, casts, by_turn=counted.by_turn)


def from_the_hand(card: dict, link: object, board: Board) -> Board:
    """``board`` for ``link`` of an ability used from the hand (a creature card's
    bloodrush, "{6}, Discard this card: ...", "when you cycle this card"), where the
    line's own uses are counted: they stand in the place of the card's casts, whatever
    they cost. A copy is cast or used so, never both, and how often it is cast says
    nothing of the other. ``board`` itself where nothing is counted."""
    if not board.own_counts or not board.arrival.rows:
        return board
    one = cast("Any", link)
    cycled = one.delivery == "triggered:cycled" and getattr(one, "own_moment", False)
    if not cycled and one.delivery != "activated":
        return board
    if (at := gates.unit_of(card, link)) is None:
        return board
    tree, index = at
    if not cycled and activation_zone(tree.units[index].node) != "Hand":
        return board
    counted, own = own_counts.use(card, f"{tree.name}|{index}"), own_counts.of(card)
    if counted is None or own is None or not counted.holds:
        return board
    uses = (0, *counted.uses)
    return _with_casts(board, math.inf, uses, by_turn=own.by_turn)


def with_share(
    board: Board,
    value: float,
    casts: tuple[float, ...],
    later: tuple[float, ...] = (),
) -> Board:
    """``board`` with ``casts``, one object's share of a card's own, in the place of its
    kind's."""
    return _with_casts(board, value, casts, later, shared=True)


def _with_casts(
    board: Board,
    value: float,
    casts: tuple[float, ...],
    later: tuple[float, ...] = (),
    *,
    by_turn: bool = True,
    shared: bool = False,
) -> Board:
    arrival = OwnCasts(
        name=f"its own casts: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        value=value,
        casts=casts,
        by_turn=by_turn,
        later=later,
        shared=shared,
    )
    return replace(board, arrival=arrival)


def plays(card: dict, board: Board) -> Turns | None:
    """``(own turn, share)``: the turns a seen copy of ``card``, a land, is played on,
    by its own copies' plays; ``None`` where they are not read. (Of a spell with a land
    on its other side only the casts are counted, never the land's plays.)"""
    if arrival_class(stays_as(card)) != "land":
        return None
    return enters(card, board)


def enters(card: dict, board: Board) -> Turns | None:
    """``(own turn, share)``: the turns a seen copy of ``card`` comes on by its own
    casts; ``None`` where they are not read."""
    if not isinstance(board.arrival, OwnCasts):
        return None
    return cast_turns(printed_value(card), board, stays_as(card))


def of_its_kind(board: Board, value: float, cls: str) -> tuple[float, ...]:
    """By own turn (index 0 unused), the casts of a seen copy of a card of ``value`` and
    ``cls`` on ``board``."""
    out = [0.0] * len(board.reaches)
    for turn, share in board.arrival.turns(value, board.reaches, cls):
        if turn < len(out):
            out[turn] = share * board.reaches[turn]
    return tuple(out)


def shared_out(
    counted: own_counts.Own, kinds_casts: Sequence[tuple[float, ...]], early: int = 0
) -> tuple[tuple[float, ...], ...]:
    """The own casts of a card of several objects, each object's by own turn: a turn's
    are shared as often as each one's kind is cast on it (``kinds_casts``); on a turn no
    kind is cast on they are the ``early`` one's. Where the file says how often and not
    when (``Own.by_turn``), the kinds' own turns at the card's level."""
    if counted.half:
        return _parted(counted, kinds_casts)
    turns = [sum(at) for at in zip(*kinds_casts, strict=True)]
    whole = sum(counted.casts)
    if counted.by_turn:
        casts = [0.0, *counted.casts, *([0.0] * len(turns))][: len(turns)]
    else:
        casts = [whole * n / sum(turns) for n in turns]
    return tuple(
        tuple(
            n * (mine[t] / turns[t] if turns[t] else float(which == early))
            for t, n in enumerate(casts)
        )
        for which, mine in enumerate(kinds_casts)
    )


def _parted(
    counted: own_counts.Own, kinds_casts: Sequence[tuple[float, ...]]
) -> tuple[tuple[float, ...], ...]:
    """:func:`shared_out` of a permanent and its Adventure that the logs tell apart
    (``Own.half``), each at its own count: by its own turns, or, where the file says how
    often and not when, by its kind's turns at that level."""
    first = tuple(n - s for n, s in zip(counted.casts, counted.half, strict=True))
    out = []
    for mine, kind in zip((first, counted.half), kinds_casts, strict=True):
        if counted.by_turn or not sum(kind):
            casts = (0.0, *mine, *([0.0] * len(kind)))[: len(kind)]
        else:
            casts = tuple(sum(mine) * n / sum(kind) for n in kind)
        out.append(tuple(casts))
    return tuple(out)


def halves(card: dict, board: Board) -> tuple[Board, Board] | None:
    """``board`` as the permanent and as the spell of ``card``, a card with an Adventure
    or an Omen, are cast by its own copies: the first casts of both add up to the
    count; the permanent's :attr:`OwnCasts.later` follow its spell, on the turn after it
    or on the first its own mana is there. How often it follows
    (:func:`after_its_spell`): the card's own counted share (:attr:`Own.half_followed`);
    else so often that the permanent comes as often as its own copies did
    (``own_counts.arrivals``), else as its kind's does over the kind's mean spell.
    ``None`` where nobody counted the card."""
    counted = own_counts.of(card) if board.own_counts and board.arrival.rows else None
    if counted is None:
        return None
    board = replace(board, arrival=kinds(board.arrival))
    permanent, spell = as_permanent(card, board), as_spell_half(card, board)
    cost = str(card["card_faces"][1].get("mana_cost") or "")
    asked = printed_value({"cmc": mana_value_of_cost(cost), "mana_cost": cost})
    value = printed_value(card)
    came = of_its_kind(permanent, value, arrival_class(stays_as(card)))
    said = of_its_kind(spell, asked, "adventure")
    follows = after_its_spell(card, sum(came))
    earliest = permanent.arrival.first(value)
    first = tuple(
        max(0, n - after)
        for n, after in zip(came, _followed(said, follows, earliest), strict=True)
    )
    mine, theirs = shared_out(counted, (first, said), int(asked < value))
    arrived = own_counts.arrivals(card)
    if counted.half_followed is None and arrived is not None and any(theirs):
        # its own arrivals: what the first casts leave of them followed the spell
        follows = min(1, max(0, arrived - sum(mine)) / sum(theirs))
    again = _followed(theirs, follows, earliest)
    return (
        with_share(permanent, value, mine, again),
        with_share(spell, asked, theirs),
    )


def for_its_stay(card: dict, board: Board) -> Board:
    """``board`` as the copy of ``card`` that STAYS is cast. A copy cast for its warp
    cost is exiled as the turn ends and cast from exile on a later turn (CR 702.185a):
    of the card's own casts those made so begin no stay (``Own.warped``, seen in the
    logs), and its casts from exile do (``Own.again``). Where nobody told them apart,
    those on the turns before its printed mana is there are the warped ones, and the
    stay begins on the first turn it is, in the games that reach it. Any other card's
    stay, and a kind's, begins with its cast."""
    arrival = board.arrival
    if not isinstance(arrival, OwnCasts):
        return board
    again = cast_turn.second_cast(card, printed_value(card))
    if again is None or again.kind != cast_turn.WARP:
        return board
    casts = list(arrival.casts)
    counted = own_counts.of(card)
    if counted is not None and counted.warped:
        casts += [0.0] * (len(board.reaches) - len(casts))
        for turn, warped in enumerate(counted.warped, start=1):
            casts[turn] -= warped
        for turn, later in enumerate(counted.again, start=1):
            casts[turn] += later
    elif not arrival.by_turn:
        return board
    else:
        paid = math.ceil(printed_value(card))
        for turn in range(min(paid, len(casts))):
            goes_on = board.reaches[paid] / board.reaches[turn] if casts[turn] else 0
            casts[paid] += casts[turn] * goes_on
            casts[turn] = 0
    return replace(board, arrival=replace(arrival, casts=tuple(casts)))


def _followed(
    said: tuple[float, ...], follows: float, earliest: int
) -> tuple[float, ...]:
    """The casts that come after those of ``said``, ``follows`` of each: on the next own
    turn, never before ``earliest``; none after the last turn read."""
    out = [0.0] * len(said)
    for turn, casts in enumerate(said):
        if (at := max(turn + 1, earliest)) < len(out):
            out[at] += casts * follows
    return tuple(out)


class _Paid(NamedTuple):
    """The line a card's optional payment sets off, as ``own_counts.level`` asks it."""

    own_use: own_counts.Use
    #: Its ability unit (``<face>|<index>``).
    unit: str = ""


def _paid_line(card: dict) -> _Paid | None:
    """The count of the line of ``card`` that waits for its one optional cost and for
    nothing else ("When this creature enters, if it was kicked"): never put on the stack
    of a cast that did not pay (CR 603.4)."""
    for tree in trees_for(card):
        for index, unit in enumerate(tree.units):
            asked = gates.conditions_of_the_line(unit)
            if unit.origin != "trigger" or not asked or not all(map(_is_paid, asked)):
                continue
            named = f"{tree.name}|{index}"
            if (use := own_counts.use(card, named)) is not None:
                return _Paid(use, named)
    return None


def _is_paid(condition: object) -> bool:
    """ "If it was kicked", not how often or with which of two costs."""
    return tag_of(condition) == "AdditionalCostPaid" and all(
        getattr(condition, name, MISSING) in (MISSING, None)
        for name in ("variant", "min_count")
    )


@functools.cache
def _kicked() -> Mapping[str, Any]:
    """The instants and sorceries whose kicked casts were counted, by the mana spent on
    their turn, and two programs agree (``data/kicked_spells.json``)."""
    path = files("mtg_utils").joinpath("data/kicked_spells.json")
    return json.loads(path.read_text(encoding="utf-8"))["cards"]


def kicks_counted(card: dict, board: Board) -> tuple[float, ...]:
    """By own turn from the first, the share of ``card``'s casts that were kicked;
    nothing where nobody counted them (:func:`_kicked`)."""
    oid = split_id(str(card.get("oracle_id") or ""))[0]
    cell = _kicked().get(oid) if board.own_counts else None
    return tuple(cell["by_turn"]) if cell is not None else ()


def paid(card: dict, board: Board, shares: tuple[float, ...]) -> tuple[float, ...]:
    """``shares``, by own turn (index 0 unused) how many of ``card``'s casts pay its one
    optional cost, as its own copies paid it: a kicked spell's by the mana spent
    (:func:`kicks_counted`), else by the line that waits for it (:func:`_paid_line`, by
    the arms of ``own_counts.level``): in the place of ours where the cost asks nothing
    else of its player, no more than counted where it does (a creature given up).
    ``shares`` where neither was counted, and on a board that reads no counts."""
    if shares and (kicked := kicks_counted(card, board)):
        turns = range(1, len(shares))
        return (0, *(kicked[min(turn, len(kicked)) - 1] for turn in turns))
    counted = own_counts.of(card) if board.own_counts and shares else None
    line = _paid_line(card) if counted is not None else None
    if counted is None or line is None:
        return shares
    casts = {turn: n for turn, n in enumerate(counted.casts, start=1) if n}
    ours = tuple((t, n * shares[min(t, len(shares) - 1)]) for t, n in casts.items())
    held = own_counts.level(line, ours)
    if not counted.by_turn:  # how often, not when
        all_of_them = sum(n for _turn, n in held) / sum(casts.values())
        return (0, *(min(1, all_of_them) for _share in shares[1:]))
    by_turn = dict(held)
    return (
        0,
        *(
            min(1, by_turn.get(t, 0) / casts[t]) if t in casts else share
            for t, share in enumerate(shares[1:], start=1)
        ),
    )


def _kicker_line(card: dict, link: DeathLink) -> _Paid | None:
    """The count of the line of ``link`` where it waits for one of ``card``'s two
    kickers and for nothing else ("if it was kicked with its {G} kicker")."""
    if (at := gates.unit_of(card, link)) is None:
        return None
    asked = gates.conditions_of_the_line(at[0].units[at[1]])
    if not asked or any(tag_of(one) != "AdditionalCostPaid" for one in asked):
        return None
    named = f"{at[0].name}|{at[1]}"
    use = own_counts.use(card, named)
    return _Paid(use, named) if use is not None else None


def payment_had_its_target(card: dict, link: DeathLink, board: Board) -> bool:
    """Whether each cast of ``card`` that paid its optional cost had what ``link``, the
    removal of the line that waits for it, is aimed at: how many casts paid is that
    line's own count (:func:`paid`), and without a target it is never put on the stack
    and logged (CR 603.3d: Scrapshooter's gift). Of a card of two kickers (CR 702.33b),
    the line that waits for the one this way pays (Wastescape Battlemage): each of its
    logged uses had a target."""
    oid, way = split_id(str(card.get("oracle_id") or ""))
    paid_by_one = way == PAID or (picks_of(way)[0] == KICKS and picks_of(way)[1])
    if not board.own_counts or not paid_by_one or own_counts.of(card) is None:
        return False
    # (the paid card's own record asks for no payment any more)
    whole, at = {**card, "oracle_id": oid}, gates.unit_of(card, link)
    # (and its line's condition is read off the whole card's tree)
    line = _paid_line(whole) if way == PAID else _kicker_line(whole, link)
    if line is None or not line.own_use.holds or kicks_counted(card, board):
        return False
    its_own = at is not None and f"{at[0].name}|{at[1]}" == line.unit
    counted = replace(link, own_use=line.own_use)
    return its_own and own_counts.had_its_object(card, counted)


def had_its_target(card: dict, link: DeathLink, board: Board) -> bool:
    """Whether each cast of ``card``'s own copies had what ``link``, the removal of a
    spell, is aimed at: a spell with no legal target cannot be cast (CR 601.2c), so the
    counted casts hold that one was there. Not where a cast may have been made for
    something else, or without it: a mode of several, creatures beside other kinds of
    target ("artifact, enchantment, or creature with flying") and "any target", "up to
    one", the second of two targets, one chosen after the cast ("when you do"); nor
    where the count does not say how many of the casts are these: a card of several
    objects (:func:`shared_out`), one read by the modes it was cast for, or by a cost
    paid beside that changes what it may take (``ways``)."""
    if not board.own_counts or not board.arrival.rows or own_counts.of(card) is None:
        return False
    way = split_id(str(card.get("oracle_id") or ""))[1]
    shared = (own := _under(board)) is not None and own.shared
    if shared or link.route in _A_PLAYER_TOO or picks_of(way)[0] == MODES:
        return False
    spell = link.delivery == "spell" and link.role == "effect" and link.targeted
    several = link.option is not None or link.modal or link.divided or link.any_number
    if not spell or several or link.targets != 1 or link.mode_times != 1:
        return False
    if _ANOTHER in link.narrowed:
        return False
    if len(trees_for(dict(card))) != 1 or (at := gates.unit_of(card, link)) is None:
        return False
    unit = at[0].units[at[1]]
    aims: list[set[str]] = []
    for one in unit.effects:
        if not gates.does(link, one.node):
            continue
        later = effect_wrapper_field(unit.node, one.node, "condition")
        if effect_targets_optional(unit.node, one.node) or tag_of(later) == _LATER:
            return False
        if kinds_of := set(filter_core_types(named_object(unit, one.node))):
            aims.append(kinds_of)
    if link.creature:
        return bool(aims) and all(kinds_of == {_CREATURE} for kinds_of in aims)
    return bool(aims) and not way and not any(k & _MAY_BE_ONE for k in aims)


#: The target of a "when you do" is chosen as that trigger goes on the stack
#: (CR 603.12), after the cast.
_LATER = "WhenYouDo"
_CREATURE = "Creature"
#: "Another target creature": the second one a spell is aimed at.
_ANOTHER = "DistinctFrom"
#: The kinds of a target that a creature may answer.
_MAY_BE_ONE = frozenset({_CREATURE, "Permanent", "Card", "Any"})
#: The routes of a damage a player may be the target of as well.
_A_PLAYER_TOO = frozenset({"loyalty", "defense"})


def no_oftener(share: float, arrival: Arrival) -> float:
    """``share`` of the seen copies of a card that comes out by ``arrival``, no more of
    them than its own casts where those were counted: for a reading that asks the games
    reaching a turn and no cast (:data:`~impact.NO_CLASS`)."""
    while not isinstance(arrival, OwnCasts):
        under = getattr(arrival, "first_cast", None)
        if under is None:
            return share
        arrival = under
    return min(share, sum(arrival.arrivals))


def kinds(arrival: Arrival) -> Arrival:
    """``arrival`` without the own casts put on it: any card of its kind."""
    if isinstance(arrival, OwnCasts):
        return arrival.first_cast
    first = getattr(arrival, "first_cast", None)
    if first is None or (under := kinds(first)) is first:
        return arrival
    return replace(cast("Any", arrival), first_cast=under)
