"""HOW SOON A CARD TURNS OVER TO A PLANESWALKER, by the condition its own front prints
(slice p4-effects-1; QUICK PASS, the row :data:`ROW`). :func:`comes` reads the front's
typed line; :meth:`Comes.by` is the chance, PER COPY STILL OUT, that it has come by the
end of own turn ``turn`` for a card cast on own turn ``cast``: each round's counted
chance, the rounds taken as independent, the cast's own round not counted. Read by
``back_face.walker``, so by ``faces.reads`` for every family.

- a creature of yours dies, "nontoken" by the counted share of them that are; of a kind
  the card's own token alone is (Ajani's Cat): that token's own stay;
- your Nth card drawn in a turn: the counted share of turns with as many, and the Clues
  the card's own attacks bring, once the mana cracks as many as it asks;
- N cards in your graveyard as its own loot looks at them: the counted share, each loot
  one card more;
- it and N others attack; you have N lands and one enters: counted by turn;
- an instant or sorcery you cast on your turn, and a coin won;
- N life gained in a turn, a creature that comes from your graveyard: a step of the
  ladder a turn (``quick_pass.step``), named in the row's ``things``.

This module holds no number but 0 and 1."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import having, how_many, nth_event, turn_events
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    filter_core_types,
    filter_predicates,
    filter_subtypes,
    iter_typed_nodes,
    list_field,
    trigger_constraint_n,
    trigger_constraint_tag,
    trigger_def_event,
)

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

#: The quick pass's row of every such turning.
ROW = "R2E.walker.e8"
DIES, OWN_TOKEN = "a creature of yours dies", "its own token dies"
DRAWN, BURIED = "your Nth card drawn in a turn", "cards in your graveyard"
ATTACKERS, LAND = "attacks with others", "a land enters beside as many"
FLIP = "an instant or sorcery cast, and a coin won"
LIFE, FROM_GRAVE = "life gained this turn", "enters from your graveyard"
#: The sides of a coin (CR 705.2).
_COIN = ("won", "lost")


@dataclass(frozen=True)
class Comes:
    """What a front waits for: the ``event``, ``least`` of it, and whether the card's
    own lines bring it (``fed``)."""

    event: str
    least: int = 1
    fed: bool = False

    def by(self, board: Board, cast_on: int, turn: int) -> float:
        """The chance that it has come by the end of own turn ``turn``."""
        return _by(self, board, cast_on, turn)


def _in_the_round(comes: Comes, board: Board, turn: int) -> float:
    """The chance that the event comes in the round of own turn ``turn``."""
    from mtg_utils._analysis.links import quick_pass as qp
    from mtg_utils._analysis.links.cost_impact import own_cast_rates_input

    least = comes.least
    if comes.event == DIES:
        tokens = turn_events.per_turn("leaves_token", turn)
        tokens += turn_events.per_turn("leaves_token", turn, after=True)
        return 1 - math.exp(-max(0, having.a_round("leaves_creature", turn) - tokens))
    if comes.event == DRAWN:
        levels = how_many.levels(how_many.DRAWN, board, turn, out=True, itself=False)
        return sum(share for n, share in levels if n >= least)
    if comes.event == ATTACKERS:
        return turn_events.at_least("attackers", least + 1, turn)
    if comes.event == LAND:
        now, before = (
            having.chance(having.LANDS, least, board, at, out=False, itself=False)
            or 0.0
            for at in (turn, max(1, turn - 1))
        )
        drops = board.on_turn(board.land_drop, turn)
        return max(0, now - before) + before * drops
    if comes.event == FLIP:
        rows = own_cast_rates_input()["yours"]["own"]["instant_sorcery"]["mean"]
        return min(1, rows[min(turn, len(rows)) - 1]) / len(_COIN)
    return qp.step(qp.row(ROW)["things"][comes.event])


@cache
def _by(comes: Comes, board: Board, cast_on: int, turn: int) -> float:
    from mtg_utils._analysis.links.body_presence import share_at_least
    from mtg_utils._analysis.links.draws import CARD_TOKENS
    from mtg_utils._analysis.links.impact import _own_stay

    rounds = range(cast_on + 1, turn + 1)
    if comes.event == OWN_TOKEN:
        return 1 - _own_stay(board, "creature", turn - cast_on, cast_on)
    if comes.event == BURIED:
        key = f"{having.GRAVEYARD}yours:all"
        return max(
            (
                1.0
                if comes.least <= at - cast_on
                else having.buried_at_least(key, comes.least - (at - cast_on), at)
                or 0.0
                for at in rounds
            ),
            default=0.0,
        )
    never = math.prod(1 - _in_the_round(comes, board, at) for at in rounds)
    if comes.fed and turn > cast_on:
        beside = comes.least - 1
        clues = nth_event.reached(
            beside, lambda _at: board.combat_rate("attacks"), cast_on, turn
        )
        asks = beside * CARD_TOKENS["Clue"].mana_in
        never *= 1 - clues * share_at_least(board.on_turn(board.your_mana, turn), asks)
    return 1 - never


def _count(cond: object) -> tuple[str, int]:
    """(the tag of what a condition counts, the least of it), of a "N or more"."""
    node: Any = cond
    if getattr(node, "comparator", None) != "GE":
        return "", 0
    least = getattr(getattr(node, "rhs", None), "value", getattr(node, "count", None))
    qty = getattr(getattr(node, "lhs", None), "qty", None)
    return str(tag_of(qty) or tag_of(node)), least if isinstance(least, int) else 0


def _own_kind(front: ConceptTree, kinds: list[str]) -> bool:
    """Whether the front makes a token of one of ``kinds`` as it enters."""
    return any(
        unit.trigger_event == "enters"
        and tag_of(c.node) == "Token"
        and bool(set(kinds) & set(list_field(c.node, "types")))
        for unit in front.units
        for c in unit.effects
    )


def _dies(front: ConceptTree, watched: object) -> Comes | None:
    """A creature of yours that dies: any other one, a nontoken one, or one of a kind
    only the card's own token is known to be of."""
    if tag_of(getattr(watched, "controller", None)) not in ("You", None):
        return None
    kinds = filter_subtypes(watched)
    if kinds:
        return Comes(OWN_TOKEN) if _own_kind(front, list(kinds)) else None
    others = set(filter_predicates(watched)) - {"Another", "NonToken"}
    creature = tuple(filter_core_types(watched)) == ("Creature",)
    return Comes(DIES) if creature and not others else None


def _attacked(cond: object) -> int:
    """How many others must attack beside the card, 0 for no such condition."""
    parts = list_field(cond, "conditions")
    tags = {str(tag_of(one)): one for one in parts}
    if set(tags) != {"SourceAttackedThisCombat", "AttackersDeclaredCount"}:
        return 0
    return _count(tags["AttackersDeclaredCount"])[1]


def comes(front: ConceptTree, unit: AbilityUnit) -> Comes | None:
    """What the line ``unit`` of ``front``, which turns it over, waits for; ``None``
    for a wait not read."""
    trig = cast("Any", unit.node)
    event = trigger_def_event(trig) if unit.origin == "trigger" else ""
    cond = getattr(trig, "condition", None)
    asked, least = _count(cond)
    if unit.origin == "ability":
        held = [getattr(n, "condition", None) for n in iter_typed_nodes(trig)]
        looks = next((c for c in map(_count, held) if c[0] == "GraveyardSize"), None)
        return Comes(BURIED, looks[1]) if looks else None
    if event == "dies" and cond is None:
        return _dies(front, getattr(trig, "valid_card", None))
    if event == "drawn" and str(trigger_constraint_tag(trig)).startswith("Nth"):
        clues = any(
            one.trigger_event == "attacks"
            and any(tag_of(c.node) == "Investigate" for c in one.effects)
            for one in front.units
        )
        return Comes(DRAWN, trigger_constraint_n(trig) or 0, fed=clues)
    if event == "cast_spell" and cond is None:
        flips = any(tag_of(c.node) == "FlipCoins" for c in unit.effects)
        return Comes(FLIP) if flips else None
    if event == "enters" and asked == "ObjectCount":
        kinds = filter_core_types(getattr(trig, "valid_card", None))
        return Comes(LAND, least) if tuple(kinds) == ("Land",) else None
    if event == "enters" and tag_of(cond) == "Or":
        zones = {
            getattr(one, "origin", getattr(one, "zone", None))
            for one in list_field(cond, "conditions")
        }
        return Comes(FROM_GRAVE) if zones == {"Graveyard"} else None
    if event == "phase" and asked == "LifeGained":
        return Comes(LIFE, least)
    if event == "phase" and (others := _attacked(cond)):
        return Comes(ATTACKERS, others)
    return None


__all__ = ["ROW", "Comes", "comes"]
