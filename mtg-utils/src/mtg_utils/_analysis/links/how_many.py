"""HOW MANY of a kind a player has on an own turn: the one answer every family asks
(ADR-0070's amendment "how many of a kind you have"): :func:`key_of` names what a
quantity of the tree counts, :func:`levels` gives its spread, (number, share of own
turns), or ``()`` where no file answers. A count another module already reads
(``boosts._count_key``: your creatures, lands, a basic type, devotion, a graveyard, a
kind of permanent) keeps its key and its reading; this module holds the rest.

Counted (``data/board_counts.json``): nonland permanents, cards in hand, names among
your lands, cards drawn this turn, the life the opponent lost this turn, your creatures
that died this turn, noncreature permanents of a subtype (Food, Shrine), tokens in.
Stated: a creature "with a +1/+1 counter" at ``Board.with_counter``; "that many" of
anything is ONE, a floor (the least the text can mean; QUICK PASS); another
creature's power is a creature's mean power (``Board.mean_power``)."""

from __future__ import annotations

import functools
import json
import math
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import having
from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    filter_controller,
    filter_core_types,
    filter_predicates,
    list_field,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from mtg_utils._analysis.links.impact import Board

    type Spread = tuple[tuple[int, float], ...]

#: What every key of this module opens with.
NEW = "n:"
NONLAND = NEW + "nonland"
HAND = NEW + "hand"
LAND_NAMES = NEW + "land_names"
DRAWN = NEW + "drawn"
THEIR_LOSS = NEW + "their_loss"
DIED = NEW + "died"
#: Noncreature permanents of a subtype: this and ``Subtype:Food``.
PERMANENT = NEW + "permanent:"
WITH_COUNTER = NEW + "with_counter"
OTHERS_WITH_COUNTER = WITH_COUNTER + ":others"
#: Another creature's power: the creature an event or a target names.
POWER = NEW + "power"
#: "That many" of what happened: events, life gained, damage dealt or prevented.
SOME = NEW + "some"
#: What a part read at :data:`SOME` says: one is the least the text can mean.
SOME_IS_ONE = "'that many' read as ONE, a floor (the amount is not read)"
#: The X you pay: the mana you have that turn less the cost's other mana, over its
#: ``{X}`` (the coordinator's G258).
PAID_X = NEW + "x"
#: A fixed number beside a count ("one plus the number of Foods"): this, the number,
#: a colon and the count's own key.
PLUS = NEW + "plus:"

#: The keys that answer a count ``boosts._kind_held`` would name a kind no file holds.
BEFORE_A_KIND = (NONLAND, WITH_COUNTER, OTHERS_WITH_COUNTER)

_POOLED = {
    NONLAND: "nonland",
    HAND: "hand",
    LAND_NAMES: "land_names",
    DRAWN: "drawn",
    THEIR_LOSS: "their_loss",
    DIED: "died",
}
_SUBTYPE = "Subtype:"
_COUNTER = "Counters"
#: phase's own word for a creature counted as it left, where it was.
_ON_THE_BATTLEFIELD = "InZone"


@functools.cache
def board_counts() -> Mapping[str, Any]:
    """The pinned counts (``data/board_counts.json``)."""
    path = files("mtg_utils").joinpath("data/board_counts.json")
    return json.loads(path.read_text(encoding="utf-8"))


def key_of(qty: object) -> str:
    """The key of what a bare quantity counts, ``""`` where nothing answers."""
    q = cast("Any", qty)
    tag = tag_of(q)
    whose = tag_of(getattr(q, "player", None)) or tag_of(getattr(q, "scope", None))
    if tag == "HandSize":
        return HAND if whose == "Controller" else ""
    if tag == "CardsDrawnThisTurn":
        return DRAWN if whose == "Controller" else ""
    if tag == "EventContextAmount":
        return SOME
    if tag == "Power":
        return "" if whose in ("Source", None) else POWER
    if tag == "ZoneChangeCountThisTurn":
        return DIED if _dies(qty) else ""
    if tag == "ObjectCount":
        return _permanents(getattr(q, "filter", None))
    if tag == "ObjectCountDistinct":
        return LAND_NAMES if _named_lands(q) else ""
    if tag == "LifeLost":
        return THEIR_LOSS if whose == "Opponent" else ""
    return ""


def _named_lands(qty: object) -> bool:
    """The differently named lands you control."""
    q = cast("Any", qty)
    filt = q.filter
    return (
        list(q.qualities) == ["Name"]
        and filter_core_types(filt) == ("Land",)
        and filter_controller(filt) == "You"
        and not filter_predicates(filt)
    )


def _dies(qty: object) -> bool:
    """A count of your creatures that died this turn (CR 700.4)."""
    q = cast("Any", qty)
    moved = (str(getattr(q, "from_", "")), str(getattr(q, "to", "")))
    return (
        moved == ("Battlefield", "Graveyard")
        and filter_core_types(q.filter) == ("Creature",)
        and filter_controller(q.filter) == "You"
        and not set(filter_predicates(q.filter)) - {_ON_THE_BATTLEFIELD}
    )


def _permanents(filt: object) -> str:
    """The key of a count of permanents you control."""
    if tag_of(filt) != "Typed" or filter_controller(filt) != "You":
        return ""
    said = set(filter_predicates(filt))
    words = list_field(filt, "type_filters")
    plain = [w for w in words if isinstance(w, str)]
    named = [(getattr(w, "key", ""), str(getattr(w, "inner", ""))) for w in words]
    named = [n for n in named if n[0]]
    if plain == ["Permanent"] and named == [("Non", "Land")] and not said:
        return NONLAND
    if not plain and len(named) == 1 and named[0][0] == "Subtype" and not said:
        kind = _SUBTYPE + named[0][1]
        return PERMANENT + kind if kind in board_counts()["permanents"] else ""
    if plain != ["Creature"] or named:
        return ""
    others = "Another" in said
    rest = said - {"Another"}
    if rest and all(p.startswith(_COUNTER) for p in rest):
        return OTHERS_WITH_COUNTER if others else WITH_COUNTER
    return ""


def _around(mean: float) -> Spread:
    low = math.floor(mean)
    return ((low, 1 - (mean - low)), (low + 1, mean - low))


def counts_itself(key: str, is_a: Callable[[str], bool]) -> bool:
    """Whether a permanent that is out is itself one of what ``key`` counts: the one
    rule a body's size (``creature_body``) and a token's number (``token_counts``)
    ask. ``is_a``: whether it is of the kind named (``Subtype:Shrine``,
    ``Type:Artifact``). A key that says "other" never counts it."""
    if key.startswith(PLUS):
        return counts_itself(key.removeprefix(PLUS).partition(":")[2], is_a)
    if key == NONLAND:
        return not is_a("Type:Land")
    if key.startswith(having.OTHERS) or not key.startswith((having.YOURS, PERMANENT)):
        return False
    return is_a(key.removeprefix(having.YOURS).removeprefix(PERMANENT))


def answered(key: str, board: Board) -> bool:
    """Whether a key of this module has an answer on ``board``: a subtype of
    permanent was counted on limited's own sets and is carried nowhere (as a land
    type, G471 (2)); every other count is carried (stated)."""
    if key.startswith(PLUS):
        return answered(key.removeprefix(PLUS).partition(":")[2], board)
    if key.startswith(PERMANENT):
        return board_counts()["meta"]["boards"].get(board.name) == having.MEASURED
    return key.startswith(NEW)


def levels(key: str, board: Board, turn: int, *, out: bool, itself: bool) -> Spread:
    """How many ``key`` counts at the end of own turn ``turn``, as (number, share).
    ``out``: the card asking is a creature of yours that is out, ``itself``: and one of
    what is counted, so no turn has none of it."""
    if key.startswith(PLUS):
        more, _, rest = key.removeprefix(PLUS).partition(":")
        inner = levels(rest, board, turn, out=out, itself=itself)
        return tuple((n + int(more), share) for n, share in inner)
    if not answered(key, board):
        return ()
    if key == SOME:
        return ((1, 1.0),)
    if key == POWER:
        return _around(board.mean_power())
    if key in (WITH_COUNTER, OTHERS_WITH_COUNTER):
        return _some_of(board, turn, out=out, less=int(key != WITH_COUNTER))
    row = (
        board_counts()["permanents"][key.removeprefix(PERMANENT)]
        if key.startswith(PERMANENT)
        else board_counts()[_POOLED[key]]
    )
    held = having.or_more(row, turn)
    if itself:
        held = tuple((n, share) for n, share in held if n)
        whole = sum(share for _n, share in held)
        return tuple((n, share / whole) for n, share in held) if whole else ((1, 1.0),)
    return held


def x_paid(other_mana: float, symbols: int, board: Board, turn: int) -> Spread:
    """How large an X you pay on own turn ``turn``: your mana that turn less the
    cost's other mana, over its ``{X}`` (HIGH for a turn whose mana other spells
    want). The one reading, for a body's size and for counters."""
    from mtg_utils._analysis.links.body_presence import split_levels

    spare = board.on_turn(board.your_mana, turn) - other_mana
    return split_levels(max(0.0, spare) / symbols)


def levels_of(
    key: str, card: dict, board: Board, turn: int, *, out: bool, itself: bool
) -> Spread:
    """How many ``key`` counts on own turn ``turn``, for any key a link carries (this
    module's, or one another module reads): a kind of permanent of yours and the
    creature cards in your graveyard at their counted shares (``having``); the basic
    land types and colours of the average deck's two colours at least (the row's
    stated two: a card's own are too few); any other by ``body_presence.levels_on``.
    ``out``: the card asking is a creature of yours that is out; ``itself``: and it is
    of the kind the key names (read only where the key does not say "other"). The one
    place every family takes a count's levels from."""
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links import quick_pass as qp
    from mtg_utils._analysis.links.impact import LIMITED
    from mtg_utils._analysis.links.mana_impact import count_on

    if key == having.BURIED:
        return having.buried(turn)
    if key.startswith((having.GRAVEYARD, having.ATTACKING)):
        return having.counted(key, turn)
    if key.startswith(NEW):
        return levels(key, board, turn, out=out, itself=itself)
    if key == "colours":
        two = qp.factor(qp.row(bp.COUNTED_ROW))
        return bp.split_levels(max(two, count_on(key, board, turn, card)))
    if key == "lands" and board.name == LIMITED.name:
        return having.levels(having.LANDS, board, turn, out=False, itself=False)
    if not key.startswith(having.YOURS):
        return bp.levels_on(key, card, board, turn)
    others = key.startswith(having.OTHERS)
    kind = key.removeprefix(having.OTHERS if others else having.YOURS)
    itself = itself and not others and (out or kind in having.PERMANENTS)
    return having.levels(kind, board, turn, out=out, itself=itself)


def _some_of(board: Board, turn: int, *, out: bool, less: int) -> Spread:
    """Your creatures with a +1/+1 counter, each at the board's stated share, apart
    from each other; ``less``: the others than the one that is out."""
    share, found = board.with_counter, dict[int, float]()
    for n, p in board.spread("yours", turn, out=out):
        there = max(0, n - less)
        for k in range(there + 1):
            one = math.comb(there, k) * share**k * (1 - share) ** (there - k)
            found[k] = found.get(k, 0.0) + p * one
    return tuple(sorted(found.items()))
