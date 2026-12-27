"""THE Nth EVENT OF ITS KIND (ruling G717 (2)): what waits until N of an event have
come ("when the fourth plan counter is put on this", a creature that turns over once
four spells have melted its ice) holds from the own turn by which they have, once.

:func:`reached` is the chance itself, PER COPY STILL OUT: a Poisson count whose mean is
the event's own rate a turn, added over the turns the card is out. :class:`Nth` is what
a card's text says of it: how many, and the lines of its own that count one more
(``boosts._event_facts``' counted rates; an event no file counts at the board's one
rate). Two readers: :func:`counter_line`, a trigger on the Nth counter put on its own
permanent, read by ``links.faces`` as a card of its own that arrives on that turn; and
:func:`turning`, a card that turns over at it (``back_face.NTH``). QUICK PASS, the row
:data:`ROW`: events that come in bunches reach N less evenly (either way)."""

from __future__ import annotations

import functools
import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    effect_wrapper_field,
    fixed_count,
    gating_wrappers,
    iter_typed_nodes,
)

if TYPE_CHECKING:
    from mtg_utils._analysis.links.boosts import BoostLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

#: The quick pass's row of every reading at an Nth event.
ROW = "R2E.nth.s3"


def reached(least: int, rate: Callable[[int], float], cast_on: int, turn: int) -> float:
    """PER COPY STILL OUT: the chance that ``least`` or more of an event have come by
    the end of own turn ``turn``, for a card cast on own turn ``cast_on``; ``rate``: how
    many come in the round of an own turn, the cast's own round not counted (LOW)."""
    mean = sum(rate(at) for at in range(cast_on + 1, turn + 1))
    return 1 - math.exp(-mean) * sum(mean**k / math.factorial(k) for k in range(least))


@dataclass(frozen=True)
class Nth:
    """How many of its event a card waits for, and the lines that count one:
    ``counted`` those whose event a file counts, ``uncounted`` how many it does not,
    ``steps`` how many come at a step of each round (an upkeep, each player's two).
    ``ends``: they come at your own end step alone (:func:`at_your_end_steps`)."""

    least: int
    counted: tuple[BoostLink, ...] = ()
    uncounted: int = 0
    steps: int = 0
    ends: bool = False

    @property
    def event(self) -> str:
        """The counted event, where the card counts one alone (its row's name)."""
        alone = len(self.counted) == 1 and not self.uncounted + self.steps
        return self.counted[0].event_row if alone else ""

    def rate(self, board: Board, turn: int) -> float:
        """How many come in the round of own turn ``turn``."""
        from mtg_utils._analysis.links.boost_impact import event_uses

        known = (sum(event_uses(one, board, turn, stacks=True)) for one in self.counted)
        return sum(known) + self.steps + self.uncounted * board.event_rate

    def by(self, board: Board, cast_on: int, turn: int) -> float:
        """:func:`reached` on ``board``; at your own end steps by rule, no chance: the
        cast's own turn has the first, and what waits for the Nth holds from the turn
        after it."""
        if self.ends:
            return float(turn - cast_on >= self.least)
        return _by(self, board, cast_on, turn)


@functools.cache
def _by(nth: Nth, board: Board, cast_on: int, turn: int) -> float:
    return reached(nth.least, lambda at: nth.rate(board, at), cast_on, turn)


def _own_counter(node: object, verb: str) -> str:
    """The kind of counter ``node`` puts on (or takes from) its own card, one at a
    time; ``""`` for any other instruction."""
    one = cast("Any", node)
    mine = tag_of(node) == verb and tag_of(getattr(one, "target", None)) == "SelfRef"
    return str(one.counter_type) if mine and fixed_count(one.count) == 1 else ""


def puts_its_own(unit: AbilityUnit, kind: str) -> bool:
    """Whether ``unit`` puts a counter of ``kind`` on its own permanent, one a use."""
    return any(_own_counter(c.node, "PutCounter") == kind for c in unit.effects)


def _fed(tree: ConceptTree, kind: str, verb: str, least: int) -> Nth | None:
    """The lines of ``tree`` that each count one more of ``kind``."""
    from mtg_utils._analysis.links.effect_events import plain_use
    from mtg_utils._analysis.links.faces import _counted_event

    known, unknown, steps = [], 0, 0
    for index, unit in enumerate(tree.units):
        if unit.origin != "trigger" or not any(
            _own_counter(effect.node, verb) == kind for effect in unit.effects
        ):
            continue
        if unit.trigger_event == "phase":
            use: Any = plain_use(tree, index)
            steps += 1 + (getattr(use, "turns", "") == "each")
            continue
        event = _counted_event(tree, unit)
        known += [event] if event is not None else []
        unknown += event is None
    if not known and not unknown and not steps:
        return None
    return Nth(least, tuple(known), unknown, steps)


def of_its_own(tree: ConceptTree, kind: str, least: int) -> Nth | None:
    """What brings ``least`` counters of ``kind`` on the card's own permanent where each
    line that puts one there is a trigger on an event a file counts, under no condition
    of its own (what a LATER instruction of the line asks is none: "put a quest counter
    on this enchantment. When you do, if ..."); ``None`` where one of them is anything
    else."""
    puts = [
        (unit, effect.node)
        for unit in tree.units
        for effect in unit.effects
        if tag_of(effect.node) == "PutCounter"
        and tag_of(getattr(effect.node, "target", None)) == "SelfRef"
        and str(getattr(effect.node, "counter_type", "")) == kind
    ]
    lines = {id(unit) for unit, _put in puts}
    asks = any(
        tag_of(getattr(node, "condition", None)) is not None
        for line, put in puts
        for node in (line.node, *gating_wrappers(line.node, put).wrappers)
    )
    nth = _fed(tree, kind, "PutCounter", least)
    if nth is None or asks or nth.uncounted or len(nth.counted) != len(lines):
        return None
    return nth


def counter_line(tree: ConceptTree) -> tuple[int, Nth] | None:
    """The place of the trigger that waits for the Nth counter of a kind put on its own
    permanent, with what it waits for; ``None`` where there is none."""
    for index, unit in enumerate(tree.units):
        asked = cast("Any", getattr(unit.node, "counter_filter", None))
        least = getattr(asked, "threshold", None)
        if unit.origin != "trigger" or not isinstance(least, int) or least <= 1:
            continue
        if tag_of(getattr(unit.node, "valid_card", None)) != "SelfRef":
            continue
        nth = _fed(tree, str(asked.counter_type), "PutCounter", least)
        return None if nth is None else (index, nth)
    return None


def ends_itself(unit: AbilityUnit) -> bool:
    """Whether the line sacrifices its own permanent."""
    return any(
        tag_of(c.node) == "Sacrifice"
        and tag_of(getattr(c.node, "target", None)) == "SelfRef"
        for c in unit.effects
    )


def _entered_with(tree: ConceptTree, kind: str) -> int:
    """How many counters of ``kind`` the card enters with."""
    for unit in tree.units:
        if unit.origin != "replacement":
            continue
        for node in unit.iter_typed():
            one = cast("Any", node)
            if tag_of(node) == "PutCounter" and str(one.counter_type) == kind:
                return fixed_count(one.count) or 0
    return 0


def at_your_end_steps(tree: ConceptTree, unit: AbilityUnit) -> Nth | None:
    """What a trigger at each of your end steps waits for that puts one counter of a
    kind on its own card and turns it over once it holds N of them, where no other line
    of the card puts one there; ``None`` for any other line."""
    node = cast("Any", unit.node)
    kinds = {_own_counter(effect.node, "PutCounter") for effect in unit.effects}
    kind = next(iter(kinds - {""}), "")
    turns = [c.node for c in unit.effects if tag_of(c.node) == "Transform"]
    if unit.trigger_event != "phase" or not kind or not turns:
        return None
    yours = tag_of(getattr(node, "constraint", None)) == "OnlyDuringYourTurn"
    if getattr(node, "phase", None) != "End" or not yours:
        return None
    asked = cast("Any", effect_wrapper_field(node, turns[0], "condition"))
    held = {str(getattr(n, "counter_type", "")) for n in iter_typed_nodes(asked)}
    least = fixed_count(getattr(asked, "rhs", None))
    if kind not in held or getattr(asked, "comparator", "") != "GE" or not least:
        return None
    fed = _fed(tree, kind, "PutCounter", least)
    if fed != Nth(least, steps=1) or _entered_with(tree, kind):
        return None
    return replace(fed, ends=True)


def turning(tree: ConceptTree, unit: AbilityUnit) -> Nth | None:
    """What a trigger that takes a counter from its own card, and turns it over once
    none is left, waits for: as many of its event as the card enters with counters."""
    kinds = {_own_counter(effect.node, "RemoveCounter") for effect in unit.effects}
    kind = next(iter(kinds - {""}), "")
    turns = [c.node for c in unit.effects if tag_of(c.node) == "Transform"]
    if unit.origin != "trigger" or not kind or not turns:
        return None
    asked = effect_wrapper_field(unit.node, turns[0], "condition")
    left = {str(getattr(n, "counter_type", "")) for n in iter_typed_nodes(asked)}
    least = _entered_with(tree, kind)
    if kind not in left or getattr(asked, "comparator", "") != "EQ" or not least:
        return None
    return _fed(tree, kind, "RemoveCounter", least)


__all__ = [
    "ROW",
    "Nth",
    "at_your_end_steps",
    "counter_line",
    "ends_itself",
    "of_its_own",
    "reached",
    "turning",
]
