"""AN EVENT THE CARD'S OWN LINES FEED: a trigger that waits for you to sacrifice a kind
of token ("whenever you sacrifice a Clue"), or any artifact or token, happens as often
as the card's own makers bring such tokens and they are used, spread over the turns it
is out, and as often beside it as the average deck does it where a file counts that
(``event_rates.json``'s ``gave_artifact``: noncreature artifact tokens that left).

:func:`waits` is the fact read off the tree, :func:`rate` the figure every family's
number asks (a token maker's and an event's by :func:`rate`, any other link by
:func:`on`). ``None`` where neither the card nor a file answers: the board's one event
rate stands. The tokens OTHER cards of a deck make are counted by no file: LOW."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._card_ir.crosswalk.core import iter_cost_leaves, tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    filter_controller,
    filter_core_types,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    list_field,
    trigger_def_event,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable

    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

    type OnTurn = Callable[[int], float]

#: What a trigger waits for, as a link's word: this, then a token's subtype,
#: ``Artifact`` or ``Token``; ``theirs`` where an opponent gives it up.
GAVE = "gave:"
THEIRS = "theirs:"
#: The two kinds a file counts, and its row.
_ARTIFACT, _TOKEN = "Artifact", "Token"
_COUNTED = "gave_artifact"
#: The predefined tokens with "Sacrifice this token" in their own rule (CR 111.10).
_SPENT = frozenset(
    {"Blood", "Clue", "Food", "Gold", "Junk", "Lander", "Map", "Treasure"}
)
#: A link's word for a watched object its number's rate does not read.
_UNREAD = "a watched object the rate does not read"


def waits(unit: AbilityUnit) -> str:
    """The kind of thing a trigger waits for a player to sacrifice, as :data:`GAVE`
    says it: one subtype and nothing else, any artifact, any token; ``""`` for any
    other trigger, and for a kind another word narrows."""
    trig = cast("Any", unit.node)
    if unit.origin != "trigger" or trigger_def_event(trig) != "sacrificed":
        return ""
    watched = getattr(trig, "valid_card", None)
    side = filter_controller(watched)
    if side not in ("You", "Opponent") or set(filter_predicates(watched)) - {"Another"}:
        return ""
    kinds = (*filter_core_types(watched), *filter_subtypes(watched))
    if len(kinds) != 1 or kinds[0] in ("Permanent", "Creature", "Land"):
        return ""
    if side == "Opponent" and kinds[0] != _ARTIFACT:
        return ""
    return GAVE + (THEIRS if side == "Opponent" else "") + kinds[0]


def _spends_itself(ability: object) -> bool:
    return any(
        tag_of(leaf) == "Sacrifice"
        and tag_of(getattr(leaf, "target", None)) == "SelfRef"
        for leaf in iter_cost_leaves(getattr(ability, "cost", None))
    )


def _brings(unit: AbilityUnit, kind: str) -> int:
    """How many tokens of ``kind`` one use of ``unit`` makes for you, each with an
    ability that sacrifices it."""
    made = 0
    for effect in unit.effects:
        node = effect.node
        if tag_of(node) == "Investigate":
            named, own = {"Clue", _ARTIFACT, _TOKEN}, True
        elif tag_of(node) == "Token":
            types = set(map(str, list_field(node, "types")))
            grants = (
                getattr(mod, "definition", None)
                for static in list_field(node, "static_abilities")
                for mod in list_field(static, "modifications")
            )
            own = bool(types & _SPENT) or any(map(_spends_itself, grants))
            own = own and tag_of(getattr(node, "owner", None)) in (None, "Controller")
            named = {*types, _TOKEN}
        else:
            continue
        if own and kind in named:
            made += fixed_count(getattr(node, "count", None)) or 1
    return made


def answered(tree: ConceptTree, unit: AbilityUnit) -> str:
    """:func:`waits` where the card's own lines bring that kind or a file counts it."""
    word = waits(unit)
    kind = word.rpartition(":")[2]
    fed = kind in (_ARTIFACT, _TOKEN) or any(
        _brings(one, kind) for one in tree.units if word and not waits(one)
    )
    return word if fed else ""


def rate(card: dict, word: str, board: Board) -> OnTurn | None:
    """PER TURN OUT: how often what ``word`` waits for happens, by own turn (the module
    docstring); ``None`` where neither the card's own lines nor a file answer."""
    from mtg_utils._analysis.links.boost_impact import event_rates
    from mtg_utils._analysis.links.effect_events_impact import unit_uses
    from mtg_utils._analysis.links.impact import (
        _figure,
        printed_value,
        stays_as,
        turn_weights,
    )

    if not word.startswith(GAVE):
        return None
    kind = word.rpartition(":")[2]
    counted = kind in (_ARTIFACT, _TOKEN)
    rows = event_rates()["events"][_COUNTED] if counted else {}

    def usual(turn: int) -> float:
        by = [rows[side]["mean"] for side in ("own", "after") if side in rows]
        return sum(float(row[min(turn, len(row)) - 1]) for row in by)

    if THEIRS in word:
        return lambda turn: usual(turn) * board.opponents
    made = sum(
        each * unit_uses(card, tree.name, index, board)
        for tree in trees_for(dict(card))
        for index, unit in enumerate(tree.units)
        if not waits(unit) and (each := _brings(unit, kind))
    )
    if not made and kind not in (_ARTIFACT, _TOKEN):
        return None
    out = sum(w for _t, w in turn_weights(printed_value(card), board, stays_as(card)))
    own = made * float(_figure("token_cracked", "value")) / out if out else 0.0
    return lambda turn: own + usual(turn)


def of(link: object, card: dict, board: Board) -> OnTurn | None:
    """:func:`rate` for the trigger that delivers ``link``."""
    one = cast("Any", link)
    if not one.delivery.startswith("triggered:sacrificed"):
        return None
    if (word := getattr(one, "later_event", "")).startswith(GAVE):
        return rate(card, word, board)
    face, _, index = str(getattr(one, "unit", "")).rpartition("|")
    tree = next((t for t in trees_for(dict(card)) if t.name == face), None)
    if tree is None or not index.isdigit() or int(index) >= len(tree.units):
        return None
    return rate(card, answered(tree, tree.units[int(index)]), board)


def on[L](link: L, card: dict, board: Board) -> L:
    """``link`` with its event at :func:`rate`, for every number that reads its uses by
    ``rate_event``: the rate itself stands there."""
    one = cast("Any", link)
    often = of(link, card, board)
    if often is None or getattr(one, "rate_event", None) != "":
        return link
    unpriced = tuple(w for w in one.unpriced if w != _UNREAD)
    return replace(one, rate_event=often, unpriced=unpriced)
