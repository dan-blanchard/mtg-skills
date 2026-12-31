"""The chance that you HAVE at least one (or N) of a kind on an own turn (batch B8,
ADR-0070's amendment "whom a boost reaches and when it holds"): the one answer to
"as long as you control another Faerie", "target Detective you control" and
"three or more creatures", read from the board and the average deck, never assumed
at the one condition value where a file answers it.

On limited a KIND is COUNTED (ruling G471): ``data/kinds_held.json`` holds the share
of own turns with at least one to four of it out, over all decks of the sets that
play it, tokens in, never derived from a share (a deck holds a kind in clumps). A
creature card that asks takes one of your creatures' places: what stands BESIDE a
creature card of yours is counted on its own (``data/kinds_beside.json``), so "another
Ally" is never likelier than another creature; the decks counted are all decks of those
sets, never the ones that hold the kind (decision 77: the rest is fit). Any creature of
yours is the board's own counted spread (``Board.spread``). Your LANDS
(``data/turn_counts.json``) are counted the same way, carried off limited, and the
lands of a one-coloured card's own basic type beside it (:func:`own_basics`).

Off limited no count was made: a creature kind is each of your creatures being one
with its share of THAT board's played creature cards (``data/kinds_played.json``;
never limited's) over the board's own spread; a noncreature kind is as many of it
as the board's decks play for each creature card, times the creatures out, as a
Poisson count (stated).

``None`` where no file answers. A deck BUILT round the kind holds more: that is fit,
not this."""

from __future__ import annotations

import functools
import json
import math
from importlib.resources import files
from itertools import pairwise
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import turn_events
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.crosswalk.core import tag_of

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Mapping

    from mtg_utils._analysis.links.impact import Board

#: ``kinds_held.json``'s word for a board its counts were made on.
MEASURED = "measured"
#: Any creature of yours: its share of your creatures is one.
CREATURE = "Creature"
#: How a kind's tokens are joined (``boost_inputs.json``'s ``names``).
AND = " & "
_SUBTYPE = "Subtype:"
TOKEN = "Token"
_LEGENDARY = "HasSupertype:Legendary"
#: The noncreature kinds both files hold.
PERMANENTS = frozenset(
    {
        "Type:Artifact",
        "Type:Enchantment",
        "Type:Planeswalker",
        "Subtype:Equipment",
        "Subtype:Vehicle",
        "Subtype:Aura",
    }
)
LANDS = "Type:Land"
#: A counted amount's key: your lands of a basic land type, this and the type.
BASIC = "basic:"
_BASIC_OF = {"W": "Plains", "U": "Island", "B": "Swamp", "R": "Mountain", "G": "Forest"}
#: The land types that are not basic (CR 205.3i).
_NONBASIC = frozenset(
    {
        "Cave",
        "Desert",
        "Gate",
        "Lair",
        "Locus",
        "Mine",
        "Planet",
        "Power-Plant",
        "Sphere",
        "Tower",
        "Town",
        "Urza's",
    }
)
#: The event row of a kind of creature entering under your control
#: (``turn_counts.json``'s ``enters``): this and the kind.
ENTERS = "enters:"
#: A counted amount's key (``BoostLink.counts``): the permanents of a kind you
#: control, all of them or the others (``Another``), as this and the kind.
YOURS = "yours:"
OTHERS = "yours:others:"
#: What a condition asks happened THIS TURN: a kind of creature entered under your
#: control (:data:`ENTERS` and the kind), you gained life.
GAINED = "gained"
#: What some sets' own cards bring, never averaged over the sets without them.
_OWN_SETS = frozenset(
    {
        GAINED,
        "enters_artifact",
        "enters_enchantment",
        "leaves_artifact",
        "leaves_enchantment",
    }
)
#: Two creature types a text joins by "or", as one kind.
EITHER = "Either:Subtype:"
#: What a condition asks of the creature a link TARGETS: this and the kind.
TARGET = "target:"
#: A counted amount's key: the creature cards in your graveyard.
BURIED = "buried:Creature"
#: What counts the cards of a graveyard at the END of an own turn
#: (``graveyard_levels.json``): this, whose (``yours``, ``theirs``) and the kind; and
#: how many graveyards hold seven or more cards.
GRAVEYARD = "graveyard:"
EVERY, _GRAVES = "every", ("yours", "theirs")
SEVEN = GRAVEYARD + "seven"
#: Your lands that are not basic, as phase's filter names them.
NONBASIC_LANDS = "NotSupertype:Basic & Type:Land"
#: What an arm of a price's "or" gives up (``choices.price_arms``) beside a permanent's
#: core types: mana alone, life, a card of the hand.
FOR_MANA = ("mana",)
LIFE, CARD = "life", "card"
#: Your attacking creatures on a turn when any attacks, all or the others.
ATTACKING = "attacking"
OTHER_ATTACKERS = "attacking:others"
#: What the card itself states: its printed power, its printed toughness, the
#: counters it enters with.
OWN_POWER = "own:power"
OWN_TOUGHNESS = "own:toughness"
OWN_COUNTERS = "own:counters"
OWN = "own:"


@functools.cache
def kinds_held() -> Mapping[str, Any]:
    """The pinned counts by kind (``data/kinds_held.json``)."""
    path = files("mtg_utils").joinpath("data/kinds_held.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def kinds_beside() -> Mapping[str, Any]:
    """The pinned counts of what stands beside a card of yours that is out
    (``data/kinds_beside.json``)."""
    path = files("mtg_utils").joinpath("data/kinds_beside.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def in_play_by_set() -> Mapping[str, Any]:
    """The same counts, and how often a kind enters, in each limited set's average deck,
    for the kinds a card of that set asks for (``data/kinds_in_play_by_set.json``)."""
    path = files("mtg_utils").joinpath("data/kinds_in_play_by_set.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _own[T](view: str, kind: str, board: Board | None) -> list[tuple[float, T]]:
    """The rows of ``kind`` in the sets the asking card is played in (``Board.sets``),
    each with the share of its copies there: the count ``view`` names, where a set holds
    enough of the kind. What the shares lack of 1 is the joined file's."""
    sets = in_play_by_set()["sets"]
    rows = (
        (part, sets.get(at, {}).get(view, {}).get(kind))
        for at, part in (board.sets if board is not None else ())
    )
    return [(part, row) for part, row in rows if row is not None]


def _at_home(rows: Iterable[tuple[float, float]], joined: float) -> float:
    """A figure in the asking card's own sets, each by its share: the ``joined`` one for
    a set that holds too few of the kind to say."""
    said = tuple(rows)
    return math.fsum(part * value for part, value in said) + joined * (
        1 - math.fsum(part for part, _value in said)
    )


@functools.cache
def kinds_played() -> Mapping[str, Any]:
    """The pinned composition of Brawl's and Commander's decks
    (``data/kinds_played.json``)."""
    path = files("mtg_utils").joinpath("data/kinds_played.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def graveyard_levels() -> Mapping[str, Any]:
    """The pinned counts of the cards in a graveyard (``graveyard_levels.json``)."""
    path = files("mtg_utils").joinpath("data/graveyard_levels.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def kinds_of_land() -> Mapping[str, Any]:
    """The pinned counts of your lands of a nonbasic type, and of the creature type a
    player chooses (``data/kinds_of_land.json``)."""
    path = files("mtg_utils").joinpath("data/kinds_of_land.json")
    return json.loads(path.read_text(encoding="utf-8"))


def land_kind(kind: str) -> bool:
    """Whether the lands of the subtype ``kind`` (a Town, a Cave) were counted."""
    return f"{_SUBTYPE}{kind}" in kinds_of_land()["lands"]


def of_your_lands(kind: str, turn: int) -> float:
    """PER LAND of yours: the share that are of the nonbasic subtype ``kind`` in the
    decks of the sets that play it, by own turn: how many you control over how many
    lands you control (``data/kinds_of_land.json`` over ``data/turn_counts.json``)."""
    held = cast("list[float]", _on(kinds_of_land()["lands"][f"{_SUBTYPE}{kind}"], turn))
    return sum(held) / sum(n * share for n, share in lands_out(turn))


def lands_of_a_kind(kind: str, turn: int, most: int) -> tuple[tuple[int, float], ...]:
    """How many lands of the counted subtype ``kind`` you control on own turn ``turn``,
    no more than ``most``, as (number, share): the decks of the sets that play it."""
    held = cast("list[float]", _on(kinds_of_land()["lands"][f"{_SUBTYPE}{kind}"], turn))
    at = [1.0, *held[:most], *[0.0] * (most - len(held)), 0.0]
    return tuple((n, at[n] - at[n + 1]) for n in range(most + 1))


def lands_counted(kind: str) -> bool:
    """Whether a file counts how many of your lands have the land type ``kind``: every
    basic one, and of the others (CR 205.3i) those some set's decks play."""
    return is_basic(kind) or (kind in _NONBASIC and land_kind(kind))


def of_a_land_type(kind: str, colours: str, turn: int, board: Board) -> float | None:
    """The share of your lands on own turn ``turn`` that have the land type ``kind``, in
    the decks that play a card of ``colours`` (their letters). A basic type: the lands
    counted beside a card of that one colour (:func:`own_basics`) over the lands you
    control; for a card of other or more colours, and off limited, the stated part of a
    deck's lands (``mana_impact.BASIC_LAND_SHARE``), one over the card's colours. Any
    other type as its own sets play it, ``None`` off limited (G471 (2)) and for a type
    no file counts."""
    from mtg_utils._analysis.links.mana_impact import BASIC_LAND_SHARE

    if not is_basic(kind):
        counted = counted_on(board) and lands_counted(kind)
        return of_your_lands(kind, turn) if counted else None
    held = own_basics(BASIC + kind, colours, turn, board)
    if not held:
        return BASIC_LAND_SHARE / max(1, len(colours))
    return sum(n * p for n, p in held) / sum(n * p for n, p in lands_out(turn))


def moved_is(kind: str, looks: int, turn: int) -> float:
    """PER USE: how often the land a card just moved is of ``kind`` ("if you put a Town
    card into your hand this way"): its player picks one where the ``looks`` cards of
    the library hold one; with no look (0), the one land put from the hand is one."""
    from mtg_utils._analysis.links.card_kinds import LAND, off_the_top

    share = of_your_lands(kind, turn)
    if not looks:
        return share
    return 1 - (1 - off_the_top((LAND,)) * share) ** looks


#: A land, and those that enter on a turn of yours (``turn_events.json``).
A_LAND, _LAND_ENTERS = "Land", "land_enters"


def second_counted(kind: str) -> bool:
    """Whether a file says how often a turn brings a second permanent of ``kind``."""
    return kind == A_LAND or kind in turn_counts()["enters"]


def second_enters(kind: str, turn: int) -> float:
    """How often your own turn ``turn`` brings the second permanent of ``kind`` that
    enters under your control on it: what enters beyond the first (HIGH by a third); of
    lands, the turns with two or more (``turn_events.json``)."""
    if kind == A_LAND:
        return turn_events.at_least(_LAND_ENTERS, 2, turn)
    own = turn_counts()["enters"][kind]["own"]
    at = min(turn, len(own["mean"])) - 1
    return float(own["mean"][at]) - float(own["share"][at])


def second_share(kind: str, turn: int) -> float:
    """The share of the permanents of ``kind`` entering on your own turn ``turn`` that
    are not the first of it: how often a trigger on them goes off again. HIGH where the
    log could be asked (Elrond, Lord of Rivendell; Sizzling Soloist)."""
    if kind == A_LAND:
        return second_enters(kind, turn) / turn_events.per_turn(_LAND_ENTERS, turn)
    own = turn_counts()["enters"][kind]["own"]["mean"]
    return second_enters(kind, turn) / float(own[min(turn, len(own)) - 1])


def _or_more(kind: str, turn: int, board: Board | None = None) -> list[float] | None:
    """The share of own turns ``turn`` with one, two, ... or more of what a graveyard
    or your lands of a nonbasic type hold; ``None`` for any other kind, and for a land
    type off limited: the share is its own sets', never Brawl's (G471 (2))."""
    if kind == SEVEN:
        return cast("list[float]", _on(graveyard_levels()["seven"], turn))
    if kind.startswith(GRAVEYARD):
        whose, _, cards = kind.removeprefix(GRAVEYARD).partition(":")
        if whose == EVERY:
            return _in_both(cards, turn)
        rows = graveyard_levels()[whose].get(cards)
    elif board is not None and not counted_on(board):
        return None
    elif kind == NONBASIC_LANDS:
        return _nonbasic(turn)
    else:
        rows = kinds_of_land()["lands"].get(kind)
    return _on(rows, turn) if rows else None


def _nonbasic(turn: int) -> list[float]:
    """The share of own turns ``turn`` with one nonbasic land of yours or more, and with
    a second: what the counted mean holds past the first (``noncreature_supply.json``;
    a third counts among the second)."""
    from mtg_utils._analysis.links.noncreature_impact import supply

    row = supply()["supply"]["yours"]["end"]
    held = row[str(min(max(turn, 1), len(row)))]
    share, mean = (float(held[key]["land_nonbasic"]) for key in ("share", "mean"))
    return [share, min(mean - share, share)]


def _in_both(cards: str, turn: int) -> list[float] | None:
    """The share of own turns ``turn`` with one, two, ... or more cards of a kind in
    both players' graveyards together: each one's own counted share, taken apart from
    the other's."""
    each = [_or_more(f"{GRAVEYARD}{whose}:{cards}", turn) for whose in _GRAVES]
    if None in each:
        return None
    mine, theirs = (_apart(cast("list[float]", held)) for held in each)
    top = max(n for n, _p in mine) + max(n for n, _p in theirs)
    return [
        sum(p * q for n, p in mine for m, q in theirs if n + m >= least)
        for least in range(1, top + 1)
    ]


def buried_at_least(key: str, least: int, turn: int) -> float | None:
    """The counted chance that the graveyard ``key`` names (:data:`GRAVEYARD`) holds
    ``least`` or more at the end of own turn ``turn``; ``None`` for a level the file
    does not hold."""
    held = _or_more(key, turn) if key.startswith(GRAVEYARD) else None
    return held[least - 1] if held and 0 < least <= len(held) else None


def chosen_share(turn: int) -> float:
    """The share of your creatures on own turn ``turn`` that are of the creature type
    most of the deck's creature cards have: what "the chosen type" reaches."""
    return cast("float", _on(kinds_of_land()["chosen"], turn))


def _apart(held: list[float]) -> tuple[tuple[int, float], ...]:
    """A row of "N or more" as (number, share): the last number takes every larger."""
    row = [1.0, *held]
    return tuple((n, p - more) for n, (p, more) in enumerate(pairwise([*row, 0.0])))


def or_more(rows: Mapping[str, Any], turn: int) -> tuple[tuple[int, float], ...]:
    """A by-turn table of "N or more" on own turn ``turn``, as (number, share)."""
    return _apart(cast("list[float]", _on(rows, turn)))


def is_basic(name: str) -> bool:
    """Whether ``name`` is a basic land type."""
    return name in _BASIC_OF.values()


def counted_kind(kind: str) -> bool:
    """Whether a file counts how many of ``kind`` (a land type, a creature type, a
    named set of them) you have out."""
    return kind in kinds_of_land()["lands"] or kind in kinds_held()["held"]


def spread(
    kind: str, board: Board, turn: int, most: int
) -> tuple[tuple[int, float], ...]:
    """The chances of each number of ``kind`` you have out at the end of own turn
    ``turn``, up to ``most``: none before your first turn, or where no file answers."""
    held: list[float] = []
    for least in range(1, most + 1) if turn > 0 else ():
        share = chance(kind, least, board, turn, out=False, itself=False)
        if share is None:
            break
        held.append(share)
    return _apart(held)


def counted(key: str, turn: int) -> tuple[tuple[int, float], ...]:
    """The levels of a graveyard's count, and of your attackers where any attacks (one
    fewer for the others), on own turn ``turn``; ``()`` for any other count."""
    if key in (ATTACKING, OTHER_ATTACKERS):
        row = cast("list[float]", _on(turn_counts()["attackers"], turn))
        less = int(key == OTHER_ATTACKERS)
        some = _apart([p / row[0] for p in row])
        return tuple((n - less, share) for n, share in some if n)
    held = _or_more(key, turn)
    return () if held is None else _apart(held)


def lands_out(turn: int) -> tuple[tuple[int, float], ...]:
    """How many lands you control on own turn ``turn``, as (number, share)."""
    return _apart(list(cast("list[float]", _on(turn_counts()["lands"], turn))))


@functools.cache
def turn_counts() -> Mapping[str, Any]:
    """The pinned counts of your lands, your attackers, the kinds that enter and a
    Mount's saddled attacks by own turn (``data/turn_counts.json``)."""
    path = files("mtg_utils").joinpath("data/turn_counts.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def _lives() -> Mapping[str, Any]:
    path = files("mtg_utils").joinpath("data/life_at_most.json")
    return json.loads(path.read_text(encoding="utf-8"))


def life_at_most(most: int, board: Board, turn: int) -> float | None:
    """The counted chance that your life is ``most`` or less as your own turn ``turn``
    starts (``data/life_at_most.json``, the coordinator's G709.6); ``None`` off limited,
    whose starting life is another, and past the table."""
    row = cast("list[float]", _on(_lives()["at_most"], turn))
    return row[most - 1] if counted_on(board) and 0 < most <= len(row) else None


def life_above_the_start(board: Board, turn: int) -> float | None:
    """The counted chance that your life is above its starting total as your own turn
    ``turn`` starts: the rest of :func:`life_at_most` at the table's last life, the one
    limited starts with."""
    row = cast("list[float]", _on(_lives()["at_most"], turn))
    held = life_at_most(len(row), board, turn)
    return None if held is None else 1 - held


def enters(row: str) -> Mapping[str, Any] | None:
    """How often a round a creature of the kind an event row names enters under your
    control (:data:`ENTERS`); ``None`` for any other row or a kind not counted."""
    kind = row.removeprefix(ENTERS)
    return turn_counts()["enters"].get(kind) if kind != row else None


def event_curves(
    event: str, board: Board | None = None
) -> Mapping[str, Mapping[str, Any]] | None:
    """An event's counted curves by own turn: ``own`` on your turn, ``after`` on the
    opponent's after it, each the ``mean`` number of times and the ``share`` of turns
    with one or more; ``None`` for an event no file counts. An event only some sets
    bring is the average deck's of the sets that print cards asking for it (G723.4); a
    kind of permanent that enters, of the sets the asking card is played in
    (``Board.sets``)."""
    from mtg_utils._analysis.links.boost_impact import event_rates

    kind_enters = enters(event)
    if kind_enters is not None:
        rows = _own("enters", event.removeprefix(ENTERS), board)
        return _joined_curves(kind_enters, rows) if rows else kind_enters
    counted = event_rates()["events"].get(event)
    if counted is not None and event not in _OWN_SETS:
        return counted
    return turn_events.curves(event)


def _joined_curves(
    joined: Mapping[str, Mapping[str, list[float]]],
    rows: Iterable[tuple[float, Mapping[str, Mapping[str, list[float]]]]],
) -> Mapping[str, Mapping[str, list[float]]]:
    """An event's curves in the asking card's own sets (:func:`_at_home`)."""
    rows = tuple(rows)
    return {
        side: {
            field: [
                _at_home(((part, row[side][field][t]) for part, row in rows), one)
                for t, one in enumerate(series)
            ]
            for field, series in fields.items()
        }
        for side, fields in joined.items()
    }


def this_turn(
    event: str, turn: int, *, own: bool = False, board: Board | None = None
) -> float | None:
    """The share of the round of own turn ``turn`` on which ``event`` has happened
    this turn: the mean of your own turn's counted share and the opponent's turn's
    after it; ``None`` for an event no file counts. Read as if it had happened
    before what asks for it (high). ``own``: your own turn's share alone, for what
    asks it as you attack. Limited's counts, carried elsewhere."""
    row = event_curves(event, board)
    if row is None:
        return None
    sides = [row[side]["share"] for side in (("own",) if own else ("own", "after"))]
    return sum(s[min(turn, len(s)) - 1] for s in sides) / len(sides)


def a_round(event: str, turn: int, board: Board | None = None) -> float:
    """How many times ``event`` happens to you in the round of own turn ``turn``: the
    counted means of your own turn and of the opponent's after it, where the file has
    that one (limited's counts, carried elsewhere)."""
    row = event_curves(event, board) or {}
    sides = [row[side]["mean"] for side in ("own", "after") if side in row]
    return sum(side[min(turn, len(side)) - 1] for side in sides)


def attackers(turn: int) -> float:
    """How many of your creatures attack on own turn ``turn`` where any does."""
    row = cast("list[float]", _on(turn_counts()["attackers"], turn))
    return sum(row) / row[0]


def any_attacks(turn: int) -> float:
    """The share of own turns ``turn`` on which a creature of yours attacks."""
    return cast("list[float]", _on(turn_counts()["attackers"], turn))[0]


def attacks_alone(turn: int) -> float:
    """The share of own turns ``turn`` on which exactly ONE creature of yours attacks
    (it attacks alone: CR 506.5)."""
    row = cast("list[float]", _on(turn_counts()["attackers"], turn))
    return row[0] - row[1]


def waits_on_a_lone_attack(trigger: object) -> bool:
    """Whether a trigger, printed or delayed, waits for "a creature you control attacks
    alone" (CR 506.5): phase's "not beside one more attacker"."""
    asks = cast("Any", getattr(trigger, "condition", None))
    alone = cast("Any", getattr(asks, "condition", None))
    yours = getattr(getattr(trigger, "valid_card", None), "controller", None) == "You"
    lone = tag_of(asks) == "Not" and tag_of(alone) == "MinCoAttackers"
    return yours and lone and alone.minimum == 1


def attackers_a_turn(turn: int) -> float:
    """How many of your creatures attack on own turn ``turn``, the turns with no attack
    counted: how many of them are tapped by one."""
    return sum(cast("list[float]", _on(turn_counts()["attackers"], turn)))


def tapped_by_your_attack(
    turn: int, most: int | None = None, *, itself: bool = False
) -> float:
    """How many of your creatures an attack of yours on own turn ``turn`` has tapped (CR
    508.1f), as it goes off or later that turn: its attackers, no more than ``most``;
    ``itself``: as one of them sees them, an attack of three three times. LOW for a card
    its holders attack with more than the average deck does."""
    row = cast("list[float]", _on(turn_counts()["attackers"], turn))
    seen = [(n, p * (n if itself else 1)) for n, p in _apart(row) if n]
    every = sum(weight for _n, weight in seen)
    return sum(w * min(n, most or n) for n, w in seen) / every if every else 0.0


def beside(kind: str, turn: int) -> float | None:
    """The chance that, where one of your creatures attacks on own turn ``turn``,
    another that attacks beside it is ``kind``: each other counted attacker one with
    the kind's share of your creatures entering that turn; ``None`` where that share
    is not counted."""
    rows = turn_counts()["enters"]
    if kind not in rows:
        return None
    fits, every = (
        rows[k]["own"]["mean"][min(turn, len(rows[k]["own"]["mean"])) - 1]
        for k in (kind, CREATURE)
    )
    row = cast("list[float]", _on(turn_counts()["attackers"], turn))
    return sum(
        (p - more) / row[0] * (1 - (1 - fits / every) ** others)
        for others, (p, more) in enumerate(zip(row, [*row[1:], 0.0], strict=True))
    )


def one_attacks(share: float, turn: int) -> float:
    """The chance that an attack of yours on own turn ``turn`` has a creature of a kind
    in it that is ``share`` of your creatures: each counted attacker one with that
    share."""
    row = cast("list[float]", _on(turn_counts()["attackers"], turn))
    return sum(p / row[0] * share * (1 - share) ** n for n, p in enumerate(row))


def _on[T](row: Mapping[str, T], turn: int) -> T | None:
    """A by-turn row's own turn: past its last, the last (stated)."""
    return row.get(str(min(turn, max(int(t) for t in row))))


#: What joins the types of a kind that is several.
_OR = "|"


def is_creature_type(kind: str) -> bool:
    """Whether ``kind`` ("Subtype:Rat") names a creature type a file counts."""
    name = kind.removeprefix(_SUBTYPE)
    return name != kind and name in kinds_held()["creature_types"]


def creature_share(kind: str, turn: int, board: Board | None = None) -> float | None:
    """The share of your creatures on own turn ``turn`` that are ``kind``: over
    limited's sets as one, or of ``board``'s played creature cards where it is one
    the kinds were not counted on; ``None`` where no file holds the kind. A turn
    too thin to read is a share of 0 (G256)."""
    from mtg_utils._analysis.links.boost_impact import boost_inputs

    if kind == CREATURE:
        return 1.0
    named = boost_inputs()["names"].get(kind)
    if named is None:
        if arms := type_arms(kind):
            each = [creature_share(arm, turn, board) or 0.0 for arm in arms]
            return min(1.0, sum(each))
        if not is_creature_type(kind):
            return None
        named = ("type", kind.removeprefix(_SUBTYPE))
    if board is not None and not counted_on(board):
        return kinds_played()[board.name]["share"].get(kind, 0.0)
    group, name = named
    row = boost_inputs()["narrow"][group].get(name)
    cell = _on(row, turn) if row else None
    return cell["share"] if cell else 0.0


def type_arms(kind: str) -> tuple[str, ...]:
    """The creature types of a choice of types no file counts as one kind ("a Bear,
    Spider, or Wolf"), each a kind of its own; ``()`` for any other kind."""
    if _OR not in kind or AND in kind or kind in kinds_held()["held"]:
        return ()
    names = kind.removeprefix(EITHER).split(_OR)
    arms = tuple(_SUBTYPE + name.removeprefix(_SUBTYPE) for name in names)
    # "Food" and "Equipment" are kinds of permanent, no kind of creature
    names = [arm.removeprefix(_SUBTYPE).lower() for arm in arms]
    return arms if all(name in CREATURE_TYPES for name in names) else ()


def names_a_type(kind: str) -> bool:
    """Whether a narrowing names a creature type among its tokens, alone or as a
    choice of types ("a Goblin or Orc"; an outlaw, CR 700.12, is one token of five)."""
    return any(
        all(
            is_creature_type(_SUBTYPE + arm.removeprefix(_SUBTYPE))
            for arm in token.removeprefix("Either:").split("|")
        )
        for token in kind.split(AND)
    )


def share_counted(kind: str) -> bool:
    """Whether a file counts what share of your creatures are ``kind``."""
    return kind in kinds_beside()["share"] or creature_share(kind, 1) is not None


def hitter_share(kind: str, turn: int, board: Board) -> float | None:
    """The share of your creatures on own turn ``turn`` that are ``kind``, in the
    average deck of the sets that play it, whatever sort of kind it is (G764): on a
    board it was not counted on as :func:`group_share` reads it; either of two types no
    file counts as one, each type's own added (HIGH by a creature of both); ``None``
    where no file counts the kind."""
    row = kinds_beside()["share"].get(kind)
    if row and counted_on(board):
        return _share_at_home(kind, _on(row, turn) or 0.0, turn, board)
    if arms := type_arms(kind):
        return min(1.0, sum(hitter_share(arm, turn, board) or 0.0 for arm in arms))
    pooled = creature_share(kind, turn)
    return None if pooled is None else group_share(kind, pooled, turn, board)


def _share_at_home(kind: str, joined: float, turn: int, board: Board) -> float:
    """What share of your creatures on own turn ``turn`` are ``kind`` in the sets the
    asking card is played in, ``joined`` for what those do not hold."""
    rows: list[tuple[float, list[float]]] = _own("share", kind, board)
    return _at_home(
        ((part, row[min(turn, len(row)) - 1]) for part, row in rows), joined
    )


def group_share(kind: str, pooled: float, turn: int, board: Board) -> float:
    """The share of your creatures a group narrowed to ``kind`` reaches on own turn
    ``turn``, where ``pooled`` is its share over limited's 24 sets as one. A creature
    type is read where its cards are played (G466 (2), G471 (2)): on limited in the
    sets that play it, elsewhere among that board's played creature cards. Any other
    kind (a colour, a token, a power band) keeps ``pooled``: every set prints it;
    but "legendary" is read on Brawl and Commander among that board's played creature
    cards, like a type. On limited every kind is read in the asking card's own sets
    where the file by set holds it (:func:`_share_at_home`)."""
    if not counted_on(board) and _LEGENDARY in kind.split(AND):
        return kinds_played()[board.name]["share"].get(kind, pooled)
    if not names_a_type(kind):
        return _share_at_home(kind, pooled, turn, board)
    if not counted_on(board):
        if TOKEN in kind.split(AND):
            return pooled  # that file reads the cards played, no tokens
        return kinds_played()[board.name]["share"].get(kind, pooled)
    here = kinds_beside()["share"].get(kind)
    joined = (_on(here, turn) or 0.0) if here else pooled
    return _share_at_home(kind, joined, turn, board)


def line_part(kind: str, line: str, pooled: float, turn: int, board: Board) -> float:
    """``kind``'s share on a line that names several kinds (``line``,
    ``Either:...``): where the kinds are counted, the line's own count as ONE kind,
    split between its arms as their own shares stand, so the arms add to a creature
    of any of them, once. Elsewhere one composition is read and the arms add as they
    are."""
    share = group_share(kind, pooled, turn, board)
    if not counted_on(board):
        return share
    arms = line.removeprefix("Either:").split("|")
    apart = sum(group_share(a, pooled if a == kind else 0.0, turn, board) for a in arms)
    return group_share(line, apart, turn, board) * share / apart if apart else share


def own_basics(
    key: str, identity: Collection[str], turn: int, board: Board
) -> tuple[tuple[int, float], ...]:
    """How many lands of the basic type ``key`` names (:data:`BASIC`) you have on own
    turn ``turn`` beside a one-coloured card of that type's colour, as (number,
    share): counted on limited, where a deck plays two colours; a colourless card
    reads the same count, in a deck that plays the type (stated); ``()`` for a card of
    other or more colours, or a board it was not counted on."""
    own = [_BASIC_OF[colour] for colour in identity if colour in _BASIC_OF]
    named = key.removeprefix(BASIC)
    typed = key.startswith(BASIC) and named in _BASIC_OF.values()
    if not counted_on(board) or not typed or own not in ([], [named]):
        return ()
    row = cast("list[float]", _on(kinds_beside()["basics"], turn))
    held = [1.0, *row]
    return tuple((n, p - more) for n, (p, more) in enumerate(pairwise([*held, 0.0])))


def _counted(
    view: str, kind: str, least: int, turn: int, board: Board | None = None
) -> float | None:
    """The counted share of own turns with ``least`` or more of ``kind``
    (``view``: ``held``, creatures; ``permanent``; ``beside`` and
    ``beside_permanent``, others than a creature card of yours that is out, of the
    turns with one), with a ``board`` in the sets the asking card is played in;
    ``None`` past the largest number counted."""
    data = kinds_beside() if view.startswith("beside") else kinds_held()
    if least > kinds_held()["meta"]["most"]:
        return None
    cells = data[view].get(kind)
    row = _on(cells, turn) if cells else None
    joined = row[least - 1] if row else 0.0
    own: list[tuple[float, list[list[float]]]] = _own(view, kind, board)
    at = ((part, by_turn[min(turn, len(by_turn)) - 1]) for part, by_turn in own)
    return _at_home(((part, cell[least - 1]) for part, cell in at), joined)


def out_at_home(
    kind: str, joined: tuple[tuple[int, float], ...], turn: int, board: Board
) -> tuple[tuple[int, float], ...]:
    """How many of a noncreature ``kind`` you have out at the end of own turn ``turn``
    in the sets the asking card is played in, as (number, share): the ``joined`` count
    over all sets for a set the file by set holds none of (:func:`_own`). A set's last
    number is "so many or more", read as just so many (LOW)."""
    own: list[tuple[float, list[list[float]]]] = _own("permanent", kind, board)
    at = [(part, _apart(by_turn[min(turn, len(by_turn)) - 1])) for part, by_turn in own]
    return tuple(
        (n, _at_home(((part, dict(row).get(n, 0.0)) for part, row in at), share))
        for n, share in joined
    )


def tail(n: int, share: float, least: int) -> float:
    """The chance that ``least`` or more of ``n`` creatures are of the kind."""
    return sum(
        math.comb(n, k) * share**k * (1 - share) ** (n - k)
        for k in range(max(least, 0), n + 1)
    )


def _supplied(kind: str, least: int, board: Board, turn: int) -> float:
    """The chance of ``least`` or more of a noncreature ``kind`` on a board it was
    not counted on: a Poisson count whose mean is the creatures out times the cards
    of the kind its decks play for each creature card."""
    each = kinds_played()[board.name]["permanent"].get(kind, 0.0)
    mean = board.mean_on("yours", turn) * each
    fewer = sum(mean**k / math.factorial(k) for k in range(least))
    return 1.0 - math.exp(-mean) * fewer


def counted_on(board: Board) -> bool:
    """Whether the kinds were counted on ``board``."""
    return kinds_held()["meta"]["boards"].get(board.name) == MEASURED


def creatures(
    kind: str,
    least: int,
    board: Board,
    turn: int,
    *,
    out: bool,
    itself: bool,
) -> float | None:
    """:func:`chance` for a kind of CREATURE of yours alone ("target artifact
    creature" is never answered by the artifacts that are none). A counted share
    is of all own turns, or of the turns beside a creature card of yours where the asker
    is ``out``; never above the chance of that many creatures of any kind (G503)."""
    share, needed = creature_share(kind, turn, board), least - itself
    if share is None:
        return None
    if needed <= 0:
        return 1.0
    if kind != CREATURE and counted_on(board):
        view = "beside" if out else "held"
        if arms := type_arms(kind):
            # the types apart from each other; two or more of one type (LOW)
            none = 1.0
            for arm in arms:
                none *= 1.0 - (_counted(view, arm, needed, turn, board) or 0.0)
            there = 1.0 - none if needed <= kinds_held()["meta"]["most"] else None
        else:
            there = _counted(view, kind, needed, turn, board)
        some = board.at_least("yours", needed, turn)
        any_kind = board.untapped_others(needed, turn) if out else some
        return None if there is None else min(there, any_kind)
    return sum(
        q * tail(n - out, share, needed)
        for n, q in board.spread("yours", turn, out=out)
    )


def levels(
    kind: str, board: Board, turn: int, *, out: bool, itself: bool
) -> tuple[tuple[int, float], ...]:
    """How many of ``kind`` you have on own turn ``turn``, as (number, share): the
    differences of :func:`chance`'s "N or more", the largest number the limited
    counts hold taking every larger one (LOW), on every board; ``()`` where no file
    answers."""
    held = [1.0]
    most = kinds_held()["meta"]["most"] + itself
    if kind == LANDS:
        most = len(cast("list[float]", _on(turn_counts()["lands"], turn)))
    elif (row := _or_more(kind, turn, board)) is not None:
        return _apart(row)
    for least in range(1, most + 1):
        p = chance(kind, least, board, turn, out=out, itself=itself)
        if p is None:
            break
        held.append(p)
    if len(held) == 1:
        return ()
    return tuple(
        (n, p - more)
        for n, (p, more) in enumerate(zip(held, [*held[1:], 0.0], strict=True))
    )


def buried(turn: int) -> tuple[tuple[int, float], ...]:
    """The creature cards in your graveyard as own turn ``turn`` starts, as (number,
    share) (``data/graveyard_supply.json``: counted on limited, carried elsewhere;
    five stands for five or more)."""
    from mtg_utils._analysis.links.impact import graveyard_supply_input

    row = _on(graveyard_supply_input()["supply"]["yours"]["start"], turn)
    return tuple(enumerate(cast("Any", row)["count_dist"]))


def chance(
    kind: str,
    least: int,
    board: Board,
    turn: int,
    *,
    out: bool,
    itself: bool,
) -> float | None:
    """The chance that you have ``least`` or more of ``kind`` at the end of own turn
    ``turn``. ``out``: the card asking is a creature that is out (one of your
    creatures is taken by it, and what is counted stands beside it); ``itself``: it is
    one of the kind and counts (its text does not say "another"), so it asks for one
    fewer. ``None`` where no file answers."""
    if kind == GAINED or kind.startswith(ENTERS):
        return this_turn(kind, turn, board=board) if least == 1 else None
    if kind == LANDS:
        row = cast("list[float]", _on(turn_counts()["lands"], turn))
        return row[least - 1] if 0 < least <= len(row) else None
    if (held := _or_more(kind, turn, board)) is not None:
        return held[least - 1] if 0 < least <= len(held) else None
    if kind in PERMANENTS:
        needed = least - itself
        if needed <= 0:
            return 1.0
        if counted_on(board):
            view = "beside_permanent" if out else "permanent"
            return _counted(view, kind, needed, turn, board)
        return _supplied(kind, needed, board, turn)
    named = kind.removeprefix(CREATURE + AND)
    # "a Goblin or Orc" is counted as one kind of creature
    # (outlaws, CR 700.12: five types under one key)
    several = kind.startswith(EITHER) or _OR in kind
    either = several and (kind in kinds_held()["held"] or bool(type_arms(kind)))
    if named == kind and not (kind == CREATURE or either or is_creature_type(kind)):
        # "a Gate", "a red permanent": no share of your CREATURES answers it
        return None
    return creatures(named, least, board, turn, out=out, itself=itself)


def other_arm(or_pays: tuple[str, ...], turn: int) -> float:
    """How often a price with a discard for one of its ways is paid ANOTHER way on own
    turn ``turn`` (``or_pays``, what those give up: ``DrawLink.or_pays``): one price,
    paid once, the way that costs least. Mana (an ability is read on the turns its mana
    is there) and life, which you always have, cost less than a card; a card costs less
    than a permanent, given up only with no card in hand (``board_counts``' ``hand``).
    STATED: of the players who cast such a card, about half paid three life, and with an
    artifact to give three in five discarded."""
    from mtg_utils._analysis.links.how_many import board_counts

    if not or_pays:
        return 0.0
    if {*FOR_MANA, LIFE} & {*or_pays}:
        return 1.0
    return dict(or_more(board_counts()["hand"], turn)).get(0, 0.0)


def permanent_arm(kinds: Iterable[str], turn: int, board: Board) -> float:
    """How often a price "discard a card or sacrifice an artifact" takes the permanent
    of core type ``kinds``: with no card in hand (:func:`other_arm`) and one of the kind
    there to give (the counted share, beside a card of yours that is out)."""
    none = 1.0
    for kind in kinds:
        key = kind if kind == CREATURE else f"Type:{kind}"
        there = chance(key, 1, board, turn, out=True, itself=False) or 0.0
        none *= 0.0 if kind == "Permanent" else 1.0 - there
    return other_arm(tuple(kinds), turn) * (1.0 - none)
