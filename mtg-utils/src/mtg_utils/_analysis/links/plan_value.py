"""PLAN VALUE, the casts and the deaths (ADR-0073's amendments "the payoff waits: casts"
and "the payoff waits: deaths"; the owner's decisions 103 to 106 of 2026-12-20).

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

A DEATH or LEAVE wait (``waits.WaitLink.death``) that the deaths slice sizes (yours,
a battlefield trigger of a permanent, no limit, a creature of no narrower kind, a
unit some family sizes) reads the same formula with its own supply:

    A(t)   the average deck's events a round, the count the own number of such a
           trigger reads: your creatures dying or leaving
           (``Board.your_creatures_leaving``), any other event by its row
           (``how_often``), a sacrifice too
    E(t)   the deaths anyway, A(t) scaled by the deck's creature casts through t
           over the average deck's (``cost_impact.own_casts`` ``creature``), for a
           death or leave wait (none for a sacrifice wait); plus the deaths of
           yours the deck's other cards cause that ``waits.feeds_death`` admits,
           seen(s) x K_s x the share of s's supply on t, in the games that reach
           it, K_s the removal number on your side (``impact.impact(s, board,
           "yours", accepts=...)``, per seen copy)
    F_D    sum_t P(t) x E(t), plus, where its own number does not count them
           (``fed``), the payoff's OWN supply K_p (its own links that
           feed its own wait happen while it is out: counted once, not weighted
           by P again)

A PART CARRIES ITS SIDE (the amendment "a plan part carries its side"): a unit's
figure per firing is read from each sized link's own parts (``families.Family.parts``:
the life number's yours, theirs, everyone's and aimed; a discard's cards lost and
given up; the mill, graveyard, cost and effect-event numbers' sides), one plan part
per family, part and unit, never added across them (the owner's decision 11).

An ``any`` WAIT (any player's casts, any player's creatures dying or leaving) is read
on YOUR side: its own number counts both sides' firings, so a firing is worth
V_f over the average firings of both, F_A' over the whole row of its event; F_D
and F_A are your side's alone, so an average deck nets 0 (decision 104). The
opponents' side is left with its word: the deck does not choose their casts or
deaths.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import deaths as dt
from mtg_utils._analysis.links import fed, gates, how_often
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import waits as wt
from mtg_utils._analysis.links.how_often import Event
from mtg_utils._analysis.links.ways import as_cast

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping, Sequence

    from mtg_utils._analysis.links.impact import Board, Stays

#: The reading's own status: the netting and the worth per firing are the planner's.
STATED = "stated"

#: The words of a wait plan value leaves at 0.
THEIRS_CAST = "not fed: the opponents cast it"
#: an ``any`` wait's opponents' side (its own side is read)
ANY_CAST = "unread: the opponents' side of a wait on any player's casts"
CARRIER_CAST = "unsized: a wait on the casts of the player it is attached to"
KIND_UNREAD = "unsized: the spell's kind is unread"
LIMIT_UNREAD = "unsized: the trigger's limit is unread"
CONDITION_UNREAD = "unsized: the trigger's condition is unread"
ZONE_UNREAD = "unsized: the wait works from outside the battlefield"
PAYOFF_UNREAD = "unsized: the payoff is unread"
#: The words of a death or leave wait plan value leaves at 0 (the deaths slice).
OWN_DEATH = "unsized: the card's own death"
THEIRS_DEATH = "unsized: a wait on the opponents' creatures"
#: an ``any`` death or leave wait's opponents' side (its own side is read)
ANY_DEATH = "unread: the opponents' side of a wait on any player's creatures"
DYING_UNREAD = "unsized: the kind that dies is unread"
CARRIER_DEATH = "unsized: a wait on the creature it is attached to"
BATCHED_DEATH = "unsized: a 'one or more' wait"
ANY_SACRIFICE = "unsized: a wait any player's sacrifices set off"
WORDS: tuple[str, ...] = (
    THEIRS_CAST,
    ANY_CAST,
    CARRIER_CAST,
    KIND_UNREAD,
    LIMIT_UNREAD,
    CONDITION_UNREAD,
    ZONE_UNREAD,
    PAYOFF_UNREAD,
    OWN_DEATH,
    THEIRS_DEATH,
    ANY_DEATH,
    DYING_UNREAD,
    CARRIER_DEATH,
    BATCHED_DEATH,
    ANY_SACRIFICE,
)
#: The cast family's events and the deaths family's (``families.PLAN_FAMILIES``).
CAST_EVENTS: tuple[str, ...] = (wt.CAST,)
DEATH_EVENTS: tuple[str, ...] = wt.DEATH_EVENTS
#: The kind of spell whose casts scale the deaths anyway (``cost_impact.own_casts``).
CREATURE_KIND = "creature"


@dataclass(frozen=True)
class PlanPart:
    """One part of a card's plan value: the payoff family, its side (the part's name
    in the family's own reading, ``families.Family.parts``: ``yours``, ``theirs``,
    ``everyone``, ``aimed``, ...; ``""`` for a family with none) and its unit, the
    value per seen copy, its status."""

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
    """A sized wait: the payoff's turns out, the family figures of its unit per firing
    ``(family, side, unit, value, status)``, and the average deck's firings on your side
    while it is out (``came``, by own turn: ``P(t) x A(t)``) with its events a turn
    (``rate``: ``A(t)``)."""

    link: wt.WaitLink
    out: tuple[tuple[int, float], ...]
    worths: tuple[tuple[str, str, str, float, str], ...]
    came: tuple[tuple[int, float], ...]
    rate: Mapping[int, float]
    #: its own number counts what its own lines bring (``fed``)
    itself: bool = False

    @property
    def average(self) -> float:
        return sum(n for _turn, n in self.came)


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
    #: the share of its leave links' supply on each own turn, in the games that
    #: reach it (its turns out, or a spell's casts, as a share of the game's)
    spread: dict[int, float] = field(default_factory=dict)
    #: the deaths of yours it causes per seen copy for each death wait of the deck
    #: (``waits.feeds_death``), filled by :func:`_copies`
    caused: dict[wt.WaitLink, float] = field(default_factory=dict)
    #: the card (for :func:`_caused`) and whether it is a commander
    card: dict = field(default_factory=dict)
    commander: bool = False


def _word(card: dict, link: wt.WaitLink) -> str:
    """The word a wait is left at 0 with by its own facts, ``""`` where it is read: a
    wait that works from another zone than the battlefield, or on a card that is no
    permanent (CR 113.6), has no turns out to read. An ``any`` wait is read on your
    side (:func:`_any`; its opponents' side keeps its word in :func:`_copy`), unless
    its trigger carries an intervening "if" (CR 603.4) no figure can answer; a cast
    wait that names the spell's owner (CR 108.3) reads no kind of cast."""
    death = link.death
    if link.carrier:
        return CARRIER_CAST if death is None else CARRIER_DEATH
    if death is None and link.whose == "theirs":
        return THEIRS_CAST
    if death is not None and (death.whose == "self" or death.by_self):
        return OWN_DEATH
    if death is not None and death.whose == "theirs":
        return THEIRS_DEATH
    if death is not None and _any(link) and death.event in dt.SACRIFICE_EVENTS:
        return ANY_SACRIFICE
    if link.conditional and _any(link):
        return CONDITION_UNREAD
    if death is None and link.owner:
        return KIND_UNREAD
    elsewhere = bool(link.zones) and wt.BATTLEFIELD not in link.zones
    if elsewhere or im.stays_as(card) == "spell":
        return ZONE_UNREAD
    if link.batched:
        return BATCHED_DEATH
    if link.limit:
        return LIMIT_UNREAD
    if death is not None:
        return "" if _reads_dying(death) else DYING_UNREAD
    if not wt.reads_kind(link) or not _kind(link):
        return KIND_UNREAD
    return ""


def _event(card: dict, link: wt.WaitLink, board: Board) -> how_often.Event | str | None:
    """What the wait's own number is read by: the event of its trigger, what the card's
    own lines bring of it beside; the name of the event for a creature of yours dying
    or leaving (:func:`_came`); a printed keyword's casts by their kind."""
    at = gates.unit_of(card, link)
    if at is None:
        return Event(f"cast:{_kind(link)}") if link.death is None else None
    tree, index = at
    event = cast("Any", dt.event_facts(tree, tree.units[index]).get("rate_event"))
    if not isinstance(event, Event) or not event.fed:
        return event or None
    return replace(event, beside=fed.beside(card, tree, tree.units[index], board))


def _came(
    event: how_often.Event | str, value: float, on: Board, board: Board, stays: Stays
) -> tuple[tuple[int, float], ...]:
    """How often ``event`` comes on each own turn a card of ``value`` is out, arriving
    as on ``on``: as its own number counts it (``impact.use_turns``)."""
    if isinstance(event, Event):
        return how_often.over(event, board, im.arrival_profiles(value, on, stays))
    return tuple(
        (turn, weight * board.your_creatures_leaving(event, turn))
        for turn, weight in im.turn_weights(value, on, stays)
    )


def _a_turn(event: how_often.Event | str, board: Board, turn: int) -> float:
    """The average deck's events in the round of own turn ``turn``."""
    if isinstance(event, Event):
        return sum(how_often.sides(event.row, board, turn, colours=event.colours))
    return board.your_creatures_leaving(event, turn)


def _any(link: wt.WaitLink) -> bool:
    """Whether any player's casts or creatures set ``link`` off."""
    whose = link.whose if link.death is None else link.death.whose
    return whose == "any"


def _reads_dying(death: dt.DeathWait) -> bool:
    """Whether the deaths slice reads what ``death`` watches: no subtype, no other
    narrowing, not tokens alone, and a creature (or nothing named) for a death or
    leave (the deaths anyway are creatures'); a sacrifice of any type named."""
    plain = not death.subtypes and not death.narrowed and death.tokens is not True
    creature = set(death.types) <= {"Creature"}
    return plain and (creature or death.event in dt.SACRIFICE_EVENTS)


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
    links of the unit, each by its own parts (``families.Family.parts``), summed by
    family, part and unit, the worst of their input statuses and :data:`STATED`."""
    from mtg_utils._analysis.links import families as fm

    row = fm.card_row(card, board, families=fm.FAMILIES, parts=True)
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
    out: dict[tuple[str, str, str], tuple[float, str]] = {}
    for lk in rows:
        if lk["state"] != "sized":
            continue
        for part, unit, value in lk["parts"]:
            key = (lk["family"], part, unit)
            held, status = out.get(key, (0.0, STATED))
            worst = fm.worst_status((status, lk["input"] or STATED))
            out[key] = (held + value, worst or STATED)
    return [
        (family, side, unit, value, status)
        for (family, side, unit), (value, status) in out.items()
    ]


def _spread(card: dict, own: Board, board: Board) -> dict[int, float]:
    """The share of a card's supply on each own turn, in the games that reach it:
    a permanent's turns out (``impact.turn_weights``), a spell's casts
    (``impact.cast_turns``), each as a share of the game's."""
    value, stays = im.printed_value(card), im.stays_as(card)
    weights = (
        im.cast_turns(value, own, stays)
        if stays == "spell"
        else im.turn_weights(value, own, stays)
    )
    total = sum(w for _turn, w in weights)
    return {
        turn: w / total / board.reaches[turn]
        for turn, w in weights
        if total and turn < len(board.reaches) and board.reaches[turn]
    }


def _caused(card: dict, own: Board, link: wt.WaitLink) -> float:
    """The deaths (or leaves) of yours ``card`` causes per seen copy that ``link``
    waits for: the removal number on your side, counting the links
    ``waits.feeds_death`` admits."""
    leaves = link.event == "leaves"
    return im.impact(
        card,
        own,
        "yours",
        dies=not leaves,
        blinks=leaves,
        accepts=lambda lk: wt.feeds_death(lk, link),
    )[0]


def _copy(
    card: dict,
    board: Board,
    seen: float,
    *,
    commander: bool,
    events: Collection[str] | None = None,
) -> _Copy:
    """One copy of ``card`` in a deck on ``board`` (its waits of ``events`` alone
    where given)."""
    own = im.on_curve(board) if commander else as_cast(card, board)
    supply = wt.card_cast_supply(card)
    casts: dict[int, float] = {}
    if supply is not None:
        for turn, share in im.cast_turns(supply.mana_value, own, im.stays_as(card)):
            if board.reaches[turn]:
                casts[turn] = share / board.reaches[turn]
    copy = _Copy(
        str(card.get("name") or ""),
        seen,
        supply,
        casts,
        spread=_spread(card, own, board),
        card=card,
        commander=commander,
    )
    for link in wt.card_wait_links(card):
        if events is not None and link.event not in events:
            continue
        word = _word(card, link)
        if word:
            copy.left.append(word)
            continue
        if _any(link):
            copy.left.append(ANY_CAST if link.death is None else ANY_DEATH)
        value, stays = im.printed_value(card), im.stays_as(card)
        event = _event(card, link, board)
        worths = _worths(card, link, board)
        if not worths or event is None:
            copy.left.append(PAYOFF_UNREAD if not worths else KIND_UNREAD)
            continue
        # a firing's worth: the own number over the firings it was read at, both sides'
        firings = sum(n for _turn, n in _came(event, value, board, board, stays))
        if not firings:
            copy.left.append(KIND_UNREAD)
            continue
        # what the card brings itself is in its own number already
        yours, itself = event, False
        if isinstance(event, Event):
            itself = event.beside > 0
            yours = replace(how_often.on_your_side(event), beside=0.0)
        came = _came(yours, value, own, board, stays)
        rate = {turn: _a_turn(yours, board, turn) for turn, _n in came}
        copy.waits.append(
            _Wait(
                link,
                im.turn_weights(value, own, stays),
                tuple((f, s, u, worth / firings, st) for f, s, u, worth, st in worths),
                came,
                rate,
                itself,
            )
        )
    return copy


def _copies(
    deck: Sequence[dict],
    board: Board,
    commanders: Sequence[str],
    events: Collection[str] | None = None,
) -> list[_Copy]:
    """Every copy of ``deck`` (one record a copy), each with its seen share and the
    deaths it causes for each death wait of the deck."""
    size = sum(1 for card in deck if card.get("name") not in commanders)
    share = board.cards_seen / size if size else 0.0
    copies = [
        _copy(
            card,
            board,
            1.0 if card.get("name") in commanders else share,
            commander=card.get("name") in commanders,
            events=events,
        )
        for card in deck
    ]
    links = list(
        dict.fromkeys(
            w.link for c in copies for w in c.waits if w.link.death is not None
        )
    )
    held: dict[tuple[str, bool, wt.WaitLink], float] = {}
    for copy in copies:
        own = im.on_curve(board) if copy.commander else board
        for link in links:
            key = (copy.name, copy.commander, link)
            if key not in held:
                held[key] = _caused(copy.card, own, link)
            copy.caused[link] = held[key]
    return copies


def _creature_casts(
    copies: Sequence[_Copy], drop: int | None, turns: Collection[int]
) -> dict[int, float]:
    """The deck's creature casts through each own turn over the average deck's
    (``cost_impact.own_casts`` ``creature``), in the games that reach it: how much
    of the deaths anyway this deck's creatures meet (the copy at ``drop`` out)."""
    out: dict[int, float] = {}
    deck = average = 0.0
    for turn in range(1, max(turns, default=0) + 1):
        deck += sum(
            c.seen * c.casts.get(turn, 0.0)
            for j, c in enumerate(copies)
            if j != drop and c.supply is not None and "Creature" in c.supply.types
        )
        average += ci.own_casts(CREATURE_KIND, turn)
        out[turn] = deck / average if average else 0.0
    return out


def _fed(
    copies: Sequence[_Copy], i: int, drop: int | None, wait: _Wait, scale: dict
) -> float:
    """F_D: the deck's events that set the wait of the copy at ``i`` off, weighted
    by its turns out (the copy at ``drop`` out)."""
    if wait.link.death is None:
        feeds = [
            s
            for j, s in enumerate(copies)
            if j not in (drop, i)  # CR 113.6: only a copy's own cast skips it
            and s.supply is not None
            and wt.feeds_cast(s.supply, wait.link)
        ]
        # the average deck's firings, as many times over as this deck casts of the kind
        return sum(
            n / wait.rate[turn] * sum(s.seen * s.casts.get(turn, 0.0) for s in feeds)
            for turn, n in wait.came
            if wait.rate[turn]
        )
    anyway = wait.came if wait.link.event not in dt.SACRIFICE_EVENTS else ()
    others = [
        s
        for j, s in enumerate(copies)
        if j not in (drop, i) and s.caused.get(wait.link)
    ]
    deck = sum(n * scale.get(turn, 0.0) for turn, n in anyway) + sum(
        w * sum(s.seen * s.caused[wait.link] * s.spread.get(turn, 0.0) for s in others)
        for turn, w in wait.out
    )
    return deck + (0.0 if wait.itself else copies[i].caused.get(wait.link, 0.0))


def _total(copies: Sequence[_Copy], drop: int | None) -> dict[tuple, tuple]:
    """V(D) with the copy at ``drop`` taken out: by (family, side, unit), the sum
    over the waits of seen(p) x plan_w, with the worst status."""
    from mtg_utils._analysis.links import families as fm

    out: dict[tuple, tuple[float, str]] = {}
    turns = {turn for c in copies for w in c.waits for turn, _w in w.out}
    scale = _creature_casts(copies, drop, turns)
    for i, payoff in enumerate(copies):
        if i == drop:
            continue
        for wait in payoff.waits:
            more = _fed(copies, i, drop, wait, scale) - wait.average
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
    events: Collection[str] | None = None,
) -> Planned:
    """``card``'s plan value in ``deck`` (one record a copy, commanders included;
    ``card`` added where the deck has no copy of it) on ``board``. ``commanders``:
    the names of the deck's commanders (a deck fact: seen in every game, out on
    curve); ``events``: the wait family's events alone (every wait where
    ``None``)."""
    name = card.get("name")
    held = list(deck)
    index = max((i for i, c in enumerate(held) if c.get("name") == name), default=-1)
    if index < 0:
        held.append(card)
        index = len(held) - 1
    return _planned(_copies(held, board, commanders, events), index)


def deck_plan(
    deck: Sequence[dict],
    board: Board,
    *,
    commanders: Sequence[str] = (),
    events: Collection[str] | None = None,
) -> dict[str, Planned]:
    """:func:`plan_value` of every distinct card of ``deck``, the deck read once
    (its waits of ``events`` alone where given)."""
    copies = _copies(deck, board, commanders, events)
    last = {copy.name: i for i, copy in enumerate(copies)}
    whole = _total(copies, None)
    return {name: _planned(copies, i, whole) for name, i in last.items()}
