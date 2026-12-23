"""A creature its own text ends or holds back, turn by turn.

ITS END (:func:`rounds_out`; row :data:`ENDS_ROW`): how many ends of your own turns the
body sees before its own text sacrifices it: none where that comes as it enters (Phlage,
unless it escaped) or at the end of the turn it came; one where its first attack or
block ends it (decayed, CR 702.147a; it is in play until the attack of its next turn);
N with vanishing N (CR 702.63a: a counter at each of your upkeeps, gone with the last).

WHAT LIFTS A RESTRICTION OF ITS OWN (:func:`lifts`, :func:`met`; rows
:data:`LIFTS_ROW`, :data:`STEP_ROW`): "can't attack (or block) unless ...", at the
counted chance of what it asks on the turn it would attack: a kind you control
(:mod:`having`, what the card itself brings beside it), cards in hand or in a graveyard,
an even number of its own counters where it puts one on itself each turn. What no file
counts and its game seldom reaches (its own power grown to six, seven cards in exile)
is a step of the ladder.

A restriction on attacking takes defender's rent for the share of turns it holds; one
on attacking and blocking is asked twice a round, by the attack and by the block. This
module holds no number but 0, 1 and 2."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import having, how_many
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.supplies import entering_counters
from mtg_utils._card_ir.crosswalk.reads import (
    ENTERS_EVENTS,
    MISSING,
    iter_typed_nodes,
    list_field,
    present,
    tag_of,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import ConceptTree

ENDS_ROW = "R2T.G10.w3"
LIFTS_ROW = "R2T.S1.w3"
STEP_ROW = "R2T.G3.w3"
#: The words those rows read.
ENDS = "its own text ends it: out for the turns it stays"
#: One it ends on the turn it comes: a body of 0, its answer.
NO_TURN = "its own text ends it on the turn it comes: no turn out"
LIFTED = "its own restriction, lifted on a counted share of turns"
SELDOM = "its own restriction, seldom lifted"

#: What a restriction can ask beside a kind you have (``having``'s keys): an even
#: number of its own counters, at most or at least so many cards in your hand, no cards
#: in either player's, and what no file counts.
EVEN = "even counters on itself"
HAND_AT_MOST = "hand at most"
HAND_AT_LEAST = "hand at least"
A_HAND_EMPTY = "a player's hand empty"
UNCOUNTED = "uncounted"
#: A restriction that holds only while something no file counts does ("during extra
#: turns"): what lifts it is that it seldom holds.
ONLY_WHILE = "only while"

_TIME = "time"


@dataclass(frozen=True)
class Lifts:
    """What lifts the card's own combat restriction."""

    asks: str
    least: int = 1
    #: The card is itself one of what it asks.
    itself: bool = False
    #: Of what it asks, what its own enters trigger brings and stays.
    brings: int = 0
    #: Of what it asks, the creature tokens it makes at each of your upkeeps.
    each_upkeep: int = 0


def rounds_out(
    tree: ConceptTree, forced: Iterable[DeathLink]
) -> tuple[int, bool] | None:
    """(The ends of your own turns the body sees before a sacrifice of itself its own
    text forces, whether a cast from elsewhere escapes it), ``None`` where the tree does
    not say when that comes (an echo unpaid, the target of a spell)."""
    found = [_rounds(tree, link) for link in forced if link.route == "sacrifice"]
    if not found or any(one is None for one in found):
        return None
    return min(one for one in found if one is not None)


def _rounds(tree: ConceptTree, link: DeathLink) -> tuple[int, bool] | None:
    unit = tree.units[link.unit_index] if link.unit_index >= 0 else None
    node = getattr(unit, "node", None)
    if link.verb == "Decayed":
        return 1, False
    if link.avoidable or link.conditional or unit is None:
        return None
    condition = getattr(node, "condition", None)
    if unit.trigger_event in ENTERS_EVENTS:
        escaped = tag_of(condition) == "Not" and tag_of(
            getattr(condition, "condition", None)
        ) == ("CastVariantPaid")
        return (0, True) if escaped else None
    if link.step == "End" and tag_of(condition) is None:
        return 0, False
    if getattr(node, "mode", None) in ("AttacksOrBlocks", "Attacks"):
        return 1, False
    if unit.trigger_event == "counterremoved" and (
        getattr(getattr(node, "counter_filter", None), "counter_type", None) == _TIME
    ):
        counters = entering_counters(tree, _TIME)
        return (counters, False) if counters else None
    return None


def chosen_sacrifice(node: object, event: str) -> bool:
    """Whether every sacrifice of the card itself an ability orders comes only by its
    controller's own choice as it resolves ("you may sacrifice it") or by what they
    chose to do before it: the fourth use of its own ability this turn, the mana they
    spent on the spell they cast."""
    found: list[bool] = []

    def walk(step: object, *, chosen: bool) -> None:
        if step is None:
            return
        condition = getattr(step, "condition", None)
        tags = {tag_of(n) for n in iter_typed_nodes(condition)} if condition else set()
        chosen = (
            chosen
            or getattr(step, "optional", None) is True
            or "AbilityUseCountThisTurn" in tags
            or (event == "cast_spell" and "ManaSpentToCast" in tags)
        )
        effect = getattr(step, "effect", None)
        if tag_of(effect) == "Sacrifice" and (
            tag_of(getattr(effect, "target", None)) == "SelfRef"
        ):
            found.append(chosen)
        if tag_of(effect) == "CreateDelayedTrigger":
            walk(getattr(effect, "effect", None), chosen=chosen)
        walk(getattr(step, "execute", None), chosen=chosen)
        walk(getattr(step, "sub_ability", None), chosen=chosen)

    walk(node, chosen=False)
    return bool(found) and all(found)


def lifts(tree: ConceptTree, condition: object) -> Lifts | None:
    """What a restriction's "unless" asks (:class:`Lifts`), ``None`` where nothing
    answers it here."""
    from mtg_utils._analysis.links.boosts import asked

    got = asked(condition)
    if got is not None:
        kind, least, others = got
        return Lifts(
            kind,
            least,
            itself=not others and _is_a(tree, kind),
            brings=_brings(tree, kind),
            each_upkeep=_makes(tree, kind),
        )
    if _even(condition):
        return Lifts(EVEN)
    ref = getattr(getattr(condition, "lhs", None), "qty", None)
    asks = getattr(getattr(condition, "rhs", None), "value", None)
    comparator = getattr(condition, "comparator", None)
    if not isinstance(asks, int):
        return None
    if tag_of(ref) == "HandSize" and comparator in ("LE", "GE"):
        return Lifts(HAND_AT_MOST if comparator == "LE" else HAND_AT_LEAST, asks)
    filt = getattr(ref, "filter", None)
    if tag_of(ref) == "PlayerCount" and tag_of(getattr(filt, "attr", None)) == (
        "HandSize"
    ):
        return Lifts(A_HAND_EMPTY)
    own_power = tag_of(ref) == "Power" and tag_of(getattr(ref, "scope", None)) == (
        "Source"
    )
    exiled = tag_of(ref) == "ZoneCardCount" and getattr(ref, "zone", None) == "Exile"
    if comparator == "GE" and (own_power or exiled):
        return Lifts(UNCOUNTED, asks)
    return None


def _even(condition: object) -> bool:
    """Whether a condition asks an even number of counters on the card itself: as many
    as twice the half of them rounded down, the form our parser's rule for "an even
    number of" is to write (Sab-Sunen, Luxa Embodied: phase has none, so no line reads
    so today: ``waits_for_a_rule.tsv``)."""
    parts = list_field(getattr(condition, "lhs", None), "exprs")
    twice = parts[0] if len(parts) == 1 else None
    half = getattr(twice, "inner", None)
    counted = (getattr(half, "inner", None), getattr(condition, "rhs", None))
    return (
        getattr(condition, "comparator", None) == "EQ"
        and tag_of(twice) == "Multiply"
        and tag_of(half) == "DivideRounded"
        and getattr(twice, "factor", None) == getattr(half, "divisor", None)
        and all(tag_of(getattr(c, "qty", None)) == "CountersOn" for c in counted)
    )


def seldom(condition: object) -> str:
    """What a condition few games meet asks, ``""`` for any other: the card attacked a
    battle this turn or lore counters stand among your Sagas (:data:`UNCOUNTED`),
    an opponent controls a planeswalker (the kind as ``having`` counts yours:
    theirs are the same decks)."""
    for node in iter_typed_nodes(condition):
        tag = tag_of(node)
        fought = getattr(node, "defender", None)
        battle = tag == "AttackedThisTurn" and fought == "Battle"
        lore = getattr(node, "counter_type", None) == "lore"
        if battle or (tag == "CountersOnObjects" and lore):
            return UNCOUNTED
        if (
            tag == "Typed"
            and getattr(node, "controller", None) == "Opponent"
            and "Planeswalker" in list_field(node, "type_filters")
        ):
            return "Type:Planeswalker"
    return ""


def _is_a(tree: ConceptTree, kind: str) -> bool:
    """Whether the card is one of the ``having`` kind ``kind``."""
    named, _, value = kind.rpartition(":")
    if named == "Subtype":
        return value in tree.card_subtypes
    return named in ("", "Type") and tree.is_type(value)


def _brings(tree: ConceptTree, kind: str) -> int:
    """One land where the card's own enters trigger puts one onto the battlefield."""
    return int(
        kind == having.LANDS
        and any(
            tag_of(node) == "ChangeZone"
            and getattr(node, "destination", None) == "Battlefield"
            and any(
                "Land" in list_field(getattr(search, "filter", None), "type_filters")
                for search in iter_typed_nodes(unit.node)
                if tag_of(search) == "SearchLibrary"
            )
            for unit in tree.units
            if unit.trigger_event in ENTERS_EVENTS
            for node in iter_typed_nodes(unit.node)
        )
    )


def _makes(tree: ConceptTree, kind: str) -> int:
    """The tokens of the creature type ``kind`` names that the card makes at each of
    your upkeeps."""
    named = kind.removeprefix("Subtype:")
    return sum(
        int(getattr(getattr(node, "count", None), "value", 0) or 0)
        for unit in tree.units
        if getattr(unit.node, "phase", None) == "Upkeep"
        and not present(getattr(unit.node, "condition", MISSING))
        for node in iter_typed_nodes(unit.node)
        if tag_of(node) == "Token" and named in list_field(node, "types")
    )


def row_of(ask: Lifts) -> str:
    """The quick pass's row that reads ``ask``."""
    return STEP_ROW if ask.asks in (UNCOUNTED, ONLY_WHILE) else LIFTS_ROW


def met(ask: Lifts, board: Board, turn: int, age: int) -> float:
    """The chance that what ``ask`` names holds on own turn ``turn``, ``age`` of your
    turns after the card came."""
    if ask.asks in (UNCOUNTED, ONLY_WHILE):
        seldom = qp.factor(qp.row(STEP_ROW))
        return seldom if ask.asks == UNCOUNTED else 1 - seldom
    if ask.asks == EVEN:
        # none as it enters, one more at each of your next turns (CR 122.6)
        return float(age % 2 == 0)
    if ask.asks in (HAND_AT_MOST, HAND_AT_LEAST, A_HAND_EMPTY):
        hand = how_many.levels(how_many.HAND, board, turn, out=False, itself=False)
        empty = sum(share for n, share in hand if not n)
        if ask.asks == A_HAND_EMPTY:
            return 1 - (1 - empty) ** (1 + board.opponents)
        most = ask.asks == HAND_AT_MOST
        return sum(
            share for n, share in hand if (n <= ask.least if most else n >= ask.least)
        )
    made = _alive(ask.each_upkeep, board, turn, age)
    return sum(
        share * _have(ask, ask.least - ask.brings - n, board, turn)
        for n, share in enumerate(made)
    )


def _have(ask: Lifts, least: int, board: Board, turn: int) -> float:
    """The chance of ``least`` more of the kind, none asked: certain."""
    if least <= 0:
        return 1.0
    if ask.asks.startswith(having.GRAVEYARD):
        return having.buried_at_least(ask.asks, least, turn) or 0.0
    got = having.chance(ask.asks, least, board, turn, out=True, itself=ask.itself)
    return got or 0.0


def _alive(each: int, board: Board, turn: int, age: int) -> list[float]:
    """The chance that 0, 1, 2 ... of the tokens it made at its last ``age`` upkeeps are
    still there on ``turn``, each at a made token's own stay."""
    from mtg_utils._analysis.links.impact import from_turn

    chances = [1.0]
    for made in range(turn - age + 1, turn + 1):
        there = dict(from_turn(made, board)).get(turn, 0.0)
        reach = board.reaches[turn] if turn < len(board.reaches) else 0.0
        stays = there / reach if reach else 0.0
        for _one in range(each):
            chances = [
                (chances[n] if n < len(chances) else 0) * (1 - stays)
                + (chances[n - 1] * stays if n else 0)
                for n in range(len(chances) + 1)
            ]
    return chances


def free(
    ask: Lifts, board: Board, ages: Callable[[int], Iterable[tuple[int, float]]]
) -> Callable[[int], tuple[float, float]]:
    """On an own turn, the share of its next attacks and of its next blocks the card's
    restriction lets it make: the block on the opponent's turn after it, the attack on
    your own next one. ``ages``: how long the copies out on a turn have been there."""

    def on(turn: int) -> tuple[float, float]:
        rows = tuple(ages(turn))
        return (
            math.fsum(
                share * met(ask, board, turn + 1, age + 1) for age, share in rows
            ),
            math.fsum(share * met(ask, board, turn, age) for age, share in rows),
        )

    return on
