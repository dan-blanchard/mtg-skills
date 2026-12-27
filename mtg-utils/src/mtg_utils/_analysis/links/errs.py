"""WHICH WAY A COUNTED READING ERRS, for the readout: a trigger's event
(``how_often``) and a condition (``gates``, ``holds``) read at a count that is known to
be a little off for some kinds. The table's rows with an ``asks`` block
(``data/quick_pass.json``) name the keys of each and the direction (``high``, ``low``,
``either``); :func:`of_link` finds the rows a family's link meets, :func:`said` says
them. No number reads this: it changes no figure and no status.

A key ends in ``*`` for every key that begins so; the first row that names a key in the
table's order is its row. ``looked``: ``cast`` for a condition looked at as the card is
cast or enters, ``out`` for one looked at later. ``amounts``: the kinds an amount
counts, said where nobody counted what the card's own player has (``own_deck``). Of a
condition's negation (``not:``) the direction turns round; of "this or that" each arm
says its own.

Seven words come otherwise: :data:`OWN_COLOUR`, :data:`HALF_OF_A_TYPE`, :data:`TO_USE`
and those of :func:`_of_what_it_does` are built here, and a draw of two to the X cards
says both directions of its own row (``how_many.TWO_TO_X_ROW``, ``says``).
"""

from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Any, NamedTuple

from mtg_utils._analysis.links import (
    gates,
    growing,
    having,
    holds,
    how_many,
    how_often,
    own_deck,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.bodies import ENDURE
from mtg_utils._analysis.links.effect_events import THEIR_GIFT
from mtg_utils._card_ir.crosswalk.core import tag_of

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from mtg_utils._analysis.links.gates import Gate
    from mtg_utils._analysis.links.impact import Board

#: The word the table's rows of this module are filed under.
ERRS = "a counted reading, and which way it errs"
HIGH, LOW, EITHER = "high", "low", "either"
#: The readout's words for a row's direction that a table's cell shows.
WAYS = (HIGH.upper(), LOW.upper())
_TURNED = {HIGH: LOW, LOW: HIGH}
#: The key of an event narrowed by what no file counts, beside its row's own.
_NARROWED = "narrowed"
#: The key of an "or" one permanent may answer twice: a kind beside a card type.
_BOTH_ARMS = "both arms"
_CARD_TYPES = frozenset({"enters_artifact", "enters_creature", "enters_enchantment"})
_CAST, _OUT = "cast", "out"
#: A tap read at how often its creature attacks: not of a line read at its own count.
_TAP_BY_ATTACK = "R2E.tapped.j2"
#: An Equipment is worn on every turn it is out, and its price is paid as often as
#: counted: where that is under this share of the equips our own reading pays for, the
#: worn worth is said to be high.
_WORN_UNDER = 0.7


class Err(NamedTuple):
    """One row a link meets, and which way it errs there."""

    row: str
    way: str
    why: str


#: The word on an Equipment's equip where its count is far under our reading of it.
WORN = Err(
    "own.worn",
    HIGH,
    "worn on every turn it is out, though its equip is paid for far less often than the"
    " boost's own reading pays for it",
)


@functools.cache
def _rows() -> tuple[Mapping[str, Any], ...]:
    return tuple(row for row in qp.table()["rows"] if "asks" in row)


def _names(keys: Iterable[str], key: str) -> bool:
    return any(
        key.startswith(one[:-1]) if one.endswith("*") else key == one for one in keys
    )


def _err(row: Mapping[str, Any], *, turned: bool = False) -> Err:
    way = str(row["direction"])
    return Err(
        str(row["id"]), _TURNED.get(way, way) if turned else way, str(row["formula"])
    )


def of_event(row: str, board: Board, *, narrowed: bool = False) -> tuple[Err, ...]:
    """The rows of what a trigger waits for (``how_often.Event``'s ``row``), read on
    ``board``."""
    if not row:
        return ()
    parts = how_often.parts(row)
    placed = any(how_often.is_placed_on(one, board) for one in parts)
    ladder = (_err(qp.row(how_often.LADDER_ROW)),) if placed else ()
    keys = [row] if _met("events", [row]) else parts
    if any(map(having.enters, parts)) and _CARD_TYPES.intersection(parts):
        keys = [*keys, _BOTH_ARMS]
    return ladder + _met("events", [*keys, *([_NARROWED] if narrowed else [])])


def of_gate(gate: Gate) -> tuple[Err, ...]:
    """The rows of what a line waits for (``gates.Gate``)."""
    turned = gate.kind.startswith(holds.NOT)
    key = gate.kind.removeprefix(holds.NOT)
    keys = [k for k, _ in holds.arms_of(key)] if key.startswith(holds.ANY_OF) else [key]
    looked = _CAST if gate.when == gates.AS_CAST else _OUT
    return _met("conditions", keys, looked=looked, turned=turned)


def _met(
    block: str, keys: Iterable[str], *, looked: str = "", turned: bool = False
) -> tuple[Err, ...]:
    out: dict[str, Err] = {}
    for key in keys:
        for row in _rows():
            asks = row["asks"]
            if asks["looked"] in ("", looked) and _names(asks.get(block, ()), key):
                out[str(row["id"])] = _err(row, turned=turned)
                break
    return tuple(out.values())


#: An event asked of a colour the card itself is: the file counts the colour among
#: every deck's creatures, a deck that casts the card holds more of it.
OWN_COLOUR = Err(
    "CR 202.2",
    HIGH,
    "an event narrowed by the card's own colour, at the one condition value: a deck"
    " that casts the card plays that colour, so every deck's share of it is not this"
    " deck's",
)


#: "Activate only if" something no file counts: the one condition value was measured on
#: conditions a card's own deck is built to meet.
TO_USE = Err(
    "CR 602.1b",
    HIGH,
    "an ability that may be activated only if something is so that no file counts, at"
    " the one condition value",
)


def _asks_its_colour(link: object, card: dict) -> bool:
    """Whether the trigger ``link`` reads is asked of a colour its card is."""
    from mtg_utils._analysis.links.boosts import event_read

    at = gates.unit_of(card, link)
    if not at or at[0].units[at[1]].origin != "trigger":
        return False
    return event_read(at[0], at[0].units[at[1]])[1]


#: An event that waits for a creature type of yours on a board that counts none
#: (``how_often.half_of``; the coordinator's G800).
HALF_OF_A_TYPE = Err("G800", EITHER, "half your creatures, stated")
#: What the average deck's own count of a kind says, where that count is not read.
_AVERAGE_DECKS = frozenset({"R2E.kind.j2", "R2E.kind_cast.j2"})
#: What is counted on the very decks that ask it, so stated only where it is carried.
_COUNTED_ON_LIMITED = frozenset({"R2E.speed.j2"})


#: phase's word for "if that's another creature" (the target is not the card itself).
_ANOTHER = "Not(TargetMatchesFilter)"
#: What backup hands on ("if that's another creature, it also gains ..."), counted as an
#: event at each time the card comes. With no other creature of its player's: .37 of
#: Enduring Bondwarden's casts, .39 of Streetwise Negotiator's, .15 of Chomping Kavu's.
NO_OTHER_THERE = Err(
    "CR 702.165a",
    HIGH,
    "handed on every time the card comes, though its player often has no other creature"
    " to put the counter on",
)
#: "It endures X, where X is the number of counters on this creature".
ONE_COUNTER = Err(
    "CR 701.63a",
    LOW,
    "a body as large as the counters on the card, read as one counter: it grows by each"
    " more",
)
#: A counter put on an opponent's creature, among what an opponent gets of you.
A_COUNTER_GIVEN = Err(
    "CR 122.1a",
    EITHER,
    "in events, no points: each a +1/+1 counter for good on a creature of theirs, which"
    " on an average creature of yours is worth 1.3 to 2 points of win chance",
)


def _of_what_it_does(link: object, card: dict) -> tuple[Err, ...]:
    """The rows of what ``link`` does that its number reads flat: a text backup hands
    on, a body sized by the card's own counters, a counter given to an opponent."""
    verb = getattr(link, "verb", "")
    if getattr(link, "condition", "") == _ANOTHER and verb.startswith("GenericEffect/"):
        return (NO_OTHER_THERE,)
    sized = (getattr(link, "kind", ""), getattr(link, "counts", ""))
    if sized == (ENDURE, having.OWN_COUNTERS):
        return (ONE_COUNTER,)
    if verb == THEIR_GIFT and (at := gates.unit_of(card, link)):
        promised = map(tag_of, at[0].units[at[1]].iter_typed())
        return () if THEIR_GIFT in promised else (A_COUNTER_GIVEN,)
    return ()


def _counted_by(link: object) -> how_often.Event | None:
    """The event a number reads ``link`` by; ``None`` for a boost of one turn on an
    attack, read by the uses of its delivery alone."""
    from mtg_utils._analysis.links.ability_boost_impact import EVENT_RULE, use_rule
    from mtg_utils._analysis.links.boosts import COUNTER, BoostLink

    if not isinstance(link, BoostLink):
        event = getattr(link, "rate_event", None)
        return event if isinstance(event, how_often.Event) else None
    counted = link.held == COUNTER or use_rule(link) == EVENT_RULE
    return how_often.event_on(link) if counted else None


def _asked_of_the_board(link: object) -> tuple[str, ...]:
    """The keys of what ``link``'s amount counts (``how_many``): a life amount's, a
    boost's or a draw's, and those of the untap steps a tap's riders count."""
    riders = tuple(rider.key for rider in getattr(link, "riders", ()))
    at = getattr(link, "amount_at", None)
    keys = (getattr(link, "amount_key", ""), at[0] if at else "", *riders)
    return tuple(key for key in keys if key)


def of_link(link: object, card: dict, board: Board) -> tuple[Err, ...]:
    """Every row a link of ``card`` meets on ``board``: its event's, and that of each
    part of its condition the reader answers, beside a part nobody counts too."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.impact import LIMITED

    event = getattr(link, "rate_event", None)
    if isinstance(event, how_often.Event):
        row, narrowed = event.row, event.narrowed
    else:  # a boost's own fields
        row = getattr(link, "event_row", "")
        narrowed = bool(getattr(link, "event_narrowed", False))
    own = bool(row) and narrowed and _asks_its_colour(link, card)
    found = [*of_event(row, board, narrowed=narrowed and not own)]
    by = _counted_by(link)
    if by is not None and how_often.reads_half(by, board):
        found = [HALF_OF_A_TYPE, *(e for e in found if e.row not in _AVERAGE_DECKS)]
    found += [OWN_COLOUR] if own else []
    if getattr(link, "conditional", False) or gates.in_an_arm(link):
        at = gates.unit_of(card, link)
        held, whole = gates.unit_gates(card, *at, link) if at else ((), False)
        found += [err for gate in held for err in of_gate(gate)]
        found += [TO_USE] if not whole and gates.uncounted_to_use(link, card) else []
    unread = getattr(link, "amount", None) is None and not getattr(link, "count", 0)
    if unread and growing.of_line(card, gates.line_of(link)):
        found += _met("conditions", [gates.GROWING], looked=_OUT)
    amount_at = getattr(link, "amount_at", None)
    if amount_at and amount_at[0] == how_many.TWO_TO_X:
        row = qp.row(how_many.TWO_TO_X_ROW)
        found += [Err(str(row["id"]), *one) for one in row["says"].items()]
    for key in _asked_of_the_board(link):
        if not own_deck.levels(key, card, board, 1):
            kind = key.removeprefix(having.YOURS)
            found += _met("amounts", [kind])
    found += _of_what_it_does(link, card)
    if board.name == LIMITED.name:
        found = [one for one in found if one.row not in _COUNTED_ON_LIMITED]
    counted = getattr(own_counts.where_read(card, link, board), "own_use", None)
    if counted is not None and counted.holds:
        found = [one for one in found if one.row != _TAP_BY_ATTACK]
    if counted is not None and _worn_past_its_price(link, card, board):
        found.append(WORN)
    return tuple(dict.fromkeys(found))


def _worn_past_its_price(link: object, card: dict, board: Board) -> bool:
    """Whether ``link`` is an equip (CR 702.6a) paid for under :data:`_WORN_UNDER` of
    the times our own reading pays for it, by the card's own count."""
    from mtg_utils._analysis.links import boost_impact as bi

    if not isinstance(link, bi.BoostLink) or not link.delivery.startswith("activated"):
        return False
    share = bi.equips_share(card, link.unit, board)
    return share is not None and share < _WORN_UNDER


def said(errs: Iterable[Err]) -> tuple[str, ...]:
    """The readout's words, the direction first; ``STATED`` for one that may err
    either way."""
    return tuple(
        f"{'STATED' if one.way == EITHER else one.way.upper()} ({one.row}): {one.why}"
        for one in errs
    )


__all__ = [
    "ERRS",
    "HALF_OF_A_TYPE",
    "TO_USE",
    "WAYS",
    "Err",
    "of_event",
    "of_gate",
    "of_link",
    "said",
]
