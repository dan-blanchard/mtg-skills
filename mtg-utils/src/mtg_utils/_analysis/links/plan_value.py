"""PLAN VALUE, the casts (ADR-0073's amendment "the payoff waits: casts"; the owner's
decisions 103 to 106 of 2026-12-20).

A card's PLAN VALUE in a deck: what the deck's cards add to the payoffs' waits
(``links.waits``) beyond the average deck, per seen copy of the card, one part per
payoff family, side and unit, never added across them. Its own number stays the
average deck's worth; plan value is this deck's supply minus that average, and can be
negative (decision 104). Nothing the tuner decides reads it (decision 106): the value
readout (``value_readout.deck_values``) and the value tests do.

For a cast wait ``w`` of a payoff ``p`` that slice 1 sizes (yours, a battlefield
trigger, no limit, a kind :func:`waits.reads_kind` reads and the own-cast file
measures, a unit some family sizes):

    P(t)   the share of seen copies of ``p`` out on own turn t
           (``impact.turn_weights``; a commander's on ``impact.on_curve``)
    E(t)   the deck's casts that set ``w`` off on own turn t, in the games that reach
           it: the sum over the deck's cards ``s`` other than ``p`` that
           ``waits.feeds_cast`` of seen(s) x c_s(t) / reach(t), with c_s
           ``impact.cast_turns`` (a commander's on ``on_curve``) and seen(s)
           ``Board.cards_seen`` over the deck's size less its commanders (1 for a
           commander)
    A(t)   the average deck's casts of ``w``'s kind on own turn t, in the games that
           reach it (``cost_impact.own_casts``: measured on limited, carried on Brawl
           and Commander)
    F_D = sum_t P(t) x E(t);  F_A = sum_t P(t) x A(t)
    plan_w = V_f / F_A' x (F_D - F_A), for each family ``f`` sizing the unit's
           links, V_f its number of them on the board (the coverage row's
           ``value``), F_A' the average deck's firings on the board's own timing
           (a commander's own number is read as drawn: F_A' is not on curve)

The own number is read as the average deck's ``F_A'`` firings of the wait, so a
firing is worth ``V_f / F_A'`` (the planner's reading, stated). V(D) is the sum over
the waits of the deck's cards of seen(p) x plan_w; the plan value of card ``x`` is
(V(D with x) - V(D without x)) / seen(x): its own waits' ``plan_w`` and what its
cast adds to the deck's other waits.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import waits as wt

if TYPE_CHECKING:
    from collections.abc import Sequence

    from mtg_utils._analysis.links.impact import Board

#: The reading's own status: the netting and the worth per firing are the planner's.
STATED = "stated"

#: The words of a wait plan value leaves at 0.
THEIRS_CAST = "not fed: the opponents cast it"
ANY_CAST = "unsized: a wait any player's casts set off"
KIND_UNREAD = "unsized: the spell's kind is unread"
LIMIT_UNREAD = "unsized: the trigger's limit is unread"
ZONE_UNREAD = "unsized: the wait works from outside the battlefield"
PAYOFF_UNREAD = "unsized: the payoff is unread"
WORDS: tuple[str, ...] = (
    THEIRS_CAST,
    ANY_CAST,
    KIND_UNREAD,
    LIMIT_UNREAD,
    ZONE_UNREAD,
    PAYOFF_UNREAD,
)


@dataclass(frozen=True)
class PlanPart:
    """One part of a card's plan value: the payoff family, its side (``""`` for a
    family with none) and its unit, the value per seen copy, its status."""

    family: str
    side: str
    unit: str
    value: float
    status: str


@dataclass(frozen=True)
class Planned:
    """A card's plan value: its parts (one a family, side and unit, never added) and
    the words of its own waits counted 0."""

    parts: tuple[PlanPart, ...] = ()
    left: tuple[str, ...] = ()


@dataclass(frozen=True)
class _Wait:
    """A sized wait: the payoff's turns out, the average deck's firings on them, and
    the family figures of its unit per firing ``(family, side, unit, value,
    status)``."""

    link: wt.WaitLink
    out: tuple[tuple[int, float], ...]
    average: float
    worths: tuple[tuple[str, str, str, float, str], ...]


@dataclass
class _Copy:
    """One copy of a deck card: its seen share, its casts by own turn in the games
    that reach it, its sized waits and the words of the others."""

    name: str
    seen: float
    supply: wt.CastSupply | None
    casts: dict[int, float]
    waits: list[_Wait] = field(default_factory=list)
    left: list[str] = field(default_factory=list)


def _word(card: dict, link: wt.WaitLink) -> str:
    """The word a wait is left at 0 with by its own facts, ``""`` where it is read: a
    wait that works from another zone than the battlefield, or on a card that is no
    permanent (CR 113.6), has no turns out to read."""
    if link.whose == "theirs":
        return THEIRS_CAST
    if link.whose != "yours":
        return ANY_CAST
    elsewhere = bool(link.zones) and wt.BATTLEFIELD not in link.zones
    if elsewhere or im.stays_as(card) == "spell":
        return ZONE_UNREAD
    if link.limit:
        return LIMIT_UNREAD
    if not wt.reads_kind(link) or not _kind(link):
        return KIND_UNREAD
    return ""


def _kind(link: wt.WaitLink) -> str:
    """The own-cast file's kind of the spells ``link`` watches
    (``cost_impact.kind_of``), ``""`` where the file has no row for it."""
    if link.subtypes:
        return ""
    which = ci.kind_of(link.types, link.narrowed)
    rows = ci.own_cast_rates_input()["meta"]["kinds"]
    held = which.removeprefix("non:")
    return which if held in rows else ""


def _worths(card: dict, link: wt.WaitLink, board: Board) -> list[tuple]:
    """The family figures of the wait's unit on ``board``: the coverage row's sized
    links of the unit, summed by family and side, each in its family's first unit,
    the worst of their input statuses and :data:`STATED`."""
    from mtg_utils._analysis.links import families as fm

    row = fm.card_row(card, board, families=fm.FAMILIES)
    rows = [
        lk
        for u in row.get("units") or ()
        if f"{u['face']}|{u['unit']}" == link.unit
        for lk in u["links"]
    ] + [
        lk
        for k in row.get("keywords") or ()
        if f"{k['face']}|kw:{k['keyword']}" == link.unit
        for lk in k["links"]
    ]
    units = {fam.name: fam.units[0] for fam in fm.FAMILIES}
    out: dict[tuple[str, str], tuple[float, str]] = {}
    for lk in rows:
        if lk["state"] != "sized":
            continue
        key = (lk["family"], lk["side"] or "")
        value, status = out.get(key, (0.0, STATED))
        worst = fm.worst_status((status, lk["input"] or STATED))
        out[key] = (value + lk["value"], worst or STATED)
    return [
        (family, side, units[family], value, status)
        for (family, side), (value, status) in out.items()
    ]


def _copy(card: dict, board: Board, seen: float, *, commander: bool) -> _Copy:
    """One copy of ``card`` in a deck on ``board``."""
    own = im.on_curve(board) if commander else board
    supply = wt.card_cast_supply(card)
    casts: dict[int, float] = {}
    if supply is not None:
        for turn, share in im.cast_turns(supply.mana_value, own, im.stays_as(card)):
            if board.reaches[turn]:
                casts[turn] = share / board.reaches[turn]
    copy = _Copy(str(card.get("name") or ""), seen, supply, casts)
    for link in wt.card_wait_links(card):
        word = _word(card, link)
        if word:
            copy.left.append(word)
            continue
        kind = _kind(link)
        out = im.turn_weights(im.printed_value(card), own, im.stays_as(card))
        drawn = im.turn_weights(im.printed_value(card), board, im.stays_as(card))
        average = sum(w * ci.own_casts(kind, turn) for turn, w in out)
        firings = sum(w * ci.own_casts(kind, turn) for turn, w in drawn)
        worths = _worths(card, link, board)
        if not worths or not firings:
            copy.left.append(PAYOFF_UNREAD if not worths else KIND_UNREAD)
            continue
        per = tuple((f, s, u, value / firings, st) for f, s, u, value, st in worths)
        copy.waits.append(_Wait(link, out, average, per))
    return copy


def _copies(
    deck: Sequence[dict], board: Board, commanders: Sequence[str]
) -> list[_Copy]:
    """Every copy of ``deck`` (one record a copy), each with its seen share."""
    size = sum(1 for card in deck if card.get("name") not in commanders)
    share = board.cards_seen / size if size else 0.0
    return [
        _copy(
            card,
            board,
            1.0 if card.get("name") in commanders else share,
            commander=card.get("name") in commanders,
        )
        for card in deck
    ]


def _total(copies: Sequence[_Copy], drop: int | None) -> dict[tuple, tuple]:
    """V(D) with the copy at ``drop`` taken out: by (family, side, unit), the sum
    over the waits of seen(p) x plan_w, with the worst status."""
    from mtg_utils._analysis.links import families as fm

    out: dict[tuple, tuple[float, str]] = {}
    for i, payoff in enumerate(copies):
        if i == drop:
            continue
        for wait in payoff.waits:
            fed = [
                s
                for j, s in enumerate(copies)
                if j not in (drop, i)  # CR 113.6: only a copy's own cast skips it
                and s.supply is not None
                and wt.feeds_cast(s.supply, wait.link)
            ]
            deck = sum(
                w * sum(s.seen * s.casts.get(turn, 0.0) for s in fed)
                for turn, w in wait.out
            )
            more = deck - wait.average
            for family, side, unit, value, status in wait.worths:
                key = (family, side, unit)
                held, was = out.get(key, (0.0, STATED))
                worst = fm.worst_status((was, status)) or STATED
                out[key] = (held + payoff.seen * value * more, worst)
    return out


def _planned(
    copies: Sequence[_Copy], index: int, whole: dict[tuple, tuple] | None = None
) -> Planned:
    """The plan value of the copy at ``index``: V(D) (``whole``, read here where
    ``None``) less V(D without it), per its seen copy."""
    copy = copies[index]
    whole = _total(copies, None) if whole is None else whole
    without = _total(copies, index)
    parts = []
    for key in sorted(set(whole) | set(without)):
        value = whole.get(key, (0.0, STATED))[0] - without.get(key, (0.0, STATED))[0]
        if value and copy.seen:
            status = (whole.get(key) or without[key])[1]
            parts.append(PlanPart(*key, value=value / copy.seen, status=status))
    return Planned(tuple(parts), tuple(dict.fromkeys(copy.left)))


def plan_value(
    card: dict,
    deck: Sequence[dict],
    board: Board,
    *,
    commanders: Sequence[str] = (),
) -> Planned:
    """``card``'s plan value in ``deck`` (one record a copy, commanders included;
    ``card`` added where the deck has no copy of it) on ``board``. ``commanders``:
    the names of the deck's commanders (a deck fact: seen in every game, out on
    curve)."""
    name = card.get("name")
    held = list(deck)
    index = max((i for i, c in enumerate(held) if c.get("name") == name), default=-1)
    if index < 0:
        held.append(card)
        index = len(held) - 1
    return _planned(_copies(held, board, commanders), index)


def deck_plan(
    deck: Sequence[dict], board: Board, *, commanders: Sequence[str] = ()
) -> dict[str, Planned]:
    """:func:`plan_value` of every distinct card of ``deck``, the deck read once."""
    copies = _copies(deck, board, commanders)
    last = {copy.name: i for i, copy in enumerate(copies)}
    whole = _total(copies, None)
    return {name: _planned(copies, i, whole) for name, i in last.items()}
