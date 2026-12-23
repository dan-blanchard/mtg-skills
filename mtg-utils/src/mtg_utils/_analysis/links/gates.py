"""WHAT A WHOLE LINE WAITS FOR, at its counted chance by own turn, the one read every
family asks: that a creature DIED this turn (``board_counts.json``' ``died`` and
``died_any``, by when it is looked at), and that a CLASS STANDS at a level
(``class_levels.json``: a level is bought, one at a time, as a sorcery, CR 717.2a).

A :class:`Gate` is a fact read off the tree (:func:`unit_gates`); :func:`when` is its
chance on each own turn of a card that is out; :func:`gained` the turns a Class becomes
that level, once a copy. Limited's counts, carried elsewhere."""

from __future__ import annotations

import functools
import json
from dataclasses import dataclass, replace
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import having, how_many, terms
from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.reads import cost_mana_asked, fixed_count
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from mtg_utils._analysis.links.impact import Board, Stays
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit

    type When = Callable[[int], float]
    type Profile = tuple[tuple[int, float], ...]

#: The kind of a gate on a Class's level, and the condition's own leaf.
LEVEL = "class level"
LEVEL_LEAF = "ClassLevelGE"
DIED = (how_many.DIED, how_many.DIED_ANY)
#: When what died this turn is looked at: on your own turn; as the card is cast or
#: enters (its player picks the turn); on either turn of a round, for an ability that
#: may be used on any; at each player's end step.
OWN_TURN, AS_CAST, EITHER_TURN, EACH_TURN = "own", "cast", "either", "each"
_A_CONDITION = "a condition"


@dataclass(frozen=True)
class Gate:
    """One thing a line waits for: its ``kind``, how many (or which level), the ``mana``
    that level asks, and ``when`` it is looked at."""

    kind: str
    least: int = 1
    mana: int = 0
    when: str = OWN_TURN


@functools.cache
def class_levels() -> Mapping[str, Any]:
    """The pinned curves (``data/class_levels.json``)."""
    path = files("mtg_utils").joinpath("data/class_levels.json")
    return json.loads(path.read_text(encoding="utf-8"))


def moment(link: object) -> str:
    """When a link's condition is looked at (:data:`OWN_TURN` and its three kin), by
    how it is delivered."""
    delivery = str(getattr(link, "delivery", ""))
    if delivery in ("spell", "triggered:enters", "replacement"):
        return AS_CAST
    if delivery.startswith("activated"):
        return OWN_TURN if getattr(link, "sorcery_speed", False) else EITHER_TURN
    if delivery == "triggered:phase" and getattr(link, "turns", "") == "each":
        return EACH_TURN
    return OWN_TURN


def died(kind: str, least: int, turn: int, at: str = OWN_TURN) -> float:
    """The counted chance that ``least`` creatures or more died this turn, looked at
    ``at``: of either side's (:data:`how_many.DIED_ANY`), or of yours, counted on your
    own turn alone and read there whenever it is asked (LOW off your own turn)."""
    counts = how_many.board_counts()

    def share(row: str) -> float:
        rows = counts[row]
        held = rows[str(min(max(turn, 1), max(map(int, rows))))]
        return float(held[least - 1]) if 0 < least <= len(held) else 0.0

    if kind == how_many.DIED:
        return share("died")
    own, after = share("died_any"), share("died_any_after")
    if at == EITHER_TURN:
        return 1 - (1 - own) * (1 - after)
    if at == EACH_TURN:
        return (own + after) / 2
    if at != AS_CAST:
        return own
    # counted for "a creature died"; more of them in the same proportion
    one = counts["died_any"][str(min(max(turn, 1), 12))][0]
    cast_then = counts["died_any_cast"][str(min(max(turn, 1), 12))][0]
    return min(1.0, own * cast_then / one)


def _curve(level: int, turns: int) -> float:
    rows = class_levels()["levels"]
    curve = rows[str(min(level, max(map(int, rows))))]
    return float(curve[min(turns, len(curve) - 1)])


def _standing(gate: Gate, board: Board, cast_on: int, mana_value: float) -> When:
    """The share of the copies cast on ``cast_on`` and still out that stand at the level
    at the end of each own turn."""
    from mtg_utils._analysis.links.back_face import since_paid

    return lambda turn: since_paid(
        gate.mana,
        lambda turns: _curve(gate.least, turns),
        board,
        range(cast_on, turn + 1),
        lambda at: mana_value if at == cast_on else 0.0,
    )


def _levelled(
    gate: Gate, mana_value: float, board: Board, stays: Stays, *, once: bool
) -> Profile:
    """By own turn, the copies out that stand at the level (``once``: come to it)."""
    from mtg_utils._analysis.links.impact import arrival_profiles

    out: dict[int, float] = {}
    for came, turns in arrival_profiles(mana_value, board, stays):
        at, before = _standing(gate, board, came, mana_value), 0.0
        for turn, weight in turns:
            now = at(turn)
            out[turn] = out.get(turn, 0.0) + weight * (now - before if once else now)
            before = now if once else 0.0
    return tuple(sorted(out.items()))


def gained(gate: Gate, mana_value: float, board: Board, stays: Stays) -> Profile:
    """The own turns on which a Class becomes the level, once a copy."""
    return _levelled(gate, mana_value, board, stays, once=True)


def when(gate: Gate, mana_value: float, board: Board, stays: Stays) -> When:
    """The chance of ``gate`` on each own turn of a card that is out."""
    if gate.kind in DIED:
        return lambda turn: died(gate.kind, gate.least, turn, gate.when)
    if gate.kind != LEVEL:
        # one of a kind of yours
        return lambda turn: (
            having.chance(gate.kind, gate.least, board, turn, out=False, itself=False)
            or 0.0
        )
    from mtg_utils._analysis.links.impact import turn_weights

    out = dict(turn_weights(mana_value, board, stays))
    held = dict(_levelled(gate, mana_value, board, stays, once=False))
    return lambda turn: held.get(turn, 0.0) / out[turn] if out.get(turn) else 0.0


def price(card: dict, level: int) -> int:
    """The mana ``card``'s own text asks for the Class level ``level``."""
    for tree in trees_for(dict(card)):
        for unit in tree.units:
            node = cast("Any", unit.node)
            effect = getattr(node, "effect", None)
            if tag_of(effect) == "SetClassLevel" and cast("Any", effect).level == level:
                return cost_mana_asked(getattr(node, "cost", None)) or 0
    return 0


def level_gate(card: dict, level: int) -> Gate:
    """The gate of a Class's level ``level``."""
    return Gate(LEVEL, level, price(card, level))


def _gate(leaf: object, card: dict, at: str) -> Gate | None:
    node = cast("Any", leaf)
    if tag_of(node) == LEVEL_LEAF:
        return level_gate(card, int(node.level))
    qty = getattr(getattr(node, "lhs", None), "qty", None)
    least = fixed_count(getattr(node, "rhs", None))
    if tag_of(qty) != "ZoneChangeCountThisTurn" or not least:
        return None
    kind = how_many.key_of(qty)
    if kind not in DIED or getattr(node, "comparator", "") != "GE":
        return None
    return Gate(kind, least, when=at)


def unit_gates(card: dict, unit: AbilityUnit, at: str) -> tuple[tuple[Gate, ...], bool]:
    """(the gates in the condition a whole line stands under, whether they are all it
    asks): a trigger's or a static's own condition, its parts all asked together."""
    cond = getattr(unit.node, "condition", None)
    leaves = list(terms.condition_leaves(cond)) if cond is not None else []
    if not leaves or tag_of(cond) not in ("And", tag_of(leaves[0])):
        return (), False
    found = [_gate(leaf, card, at) for leaf in leaves]
    return tuple(g for g in found if g is not None), None not in found


def on[L](link: L, card: dict) -> L:
    """``link`` read past the condition its gates (its family's ``waits_for`` field)
    answer, the gates on it: what else the line asks stays the link's condition. A
    trigger on a Class becoming a level waits for that level once."""
    one = cast("Any", link)
    if getattr(one, "waits_for", None) != () or "|" not in str(one.unit):
        return link
    face, _, index = str(one.unit).rpartition("|")
    tree = next((t for t in trees_for(dict(card)) if t.name == face), None)
    if tree is None or not index.isdigit() or int(index) >= len(tree.units):
        return link
    unit = tree.units[int(index)]
    if one.delivery == "triggered:classlevelgained":
        level = getattr(getattr(unit.node, "constraint", None), "level", None)
        return replace(one, waits_for=(level_gate(card, level),)) if level else link
    if not one.conditional:
        return link
    found, whole = unit_gates(card, unit, moment(link))
    if not found:
        return link
    left = () if whole else (_A_CONDITION,)
    unpriced = tuple(w for w in one.unpriced if w != _A_CONDITION) + left
    return replace(one, waits_for=found, conditional=not whole, unpriced=unpriced)


def cut(
    link: object,
    profile: Profile,
    mana_value: float,
    board: Board,
    stays: Stays,
    *,
    once: bool,
) -> Profile:
    """``profile`` at the chance of the link's gates on each of its turns; what a level
    brings ``once`` comes on the turn the Class becomes it."""
    for gate in getattr(link, "waits_for", ()):
        if gate.kind == LEVEL and once:
            profile = gained(gate, mana_value, board, stays)
            continue
        there = when(gate, mana_value, board, stays)
        profile = tuple((turn, n * there(turn)) for turn, n in profile)
    return profile


def gated(
    held_back: Callable[[Any, Board], tuple[str, ...]],
) -> Callable[[Callable[..., Profile]], Callable[..., Profile]]:
    """A family's ``uses(link, mana_value, board, stays, note=)``, cut to the turns its
    link's gates hold (:func:`cut`); ``held_back``: why a link counts once."""

    def of(uses: Callable[..., Profile]) -> Callable[..., Profile]:
        @functools.wraps(uses)
        def read(
            link: Any,  # noqa: ANN401 - any family's link
            mana_value: float,
            board: Board,
            stays: Stays = "",
            **kw: Any,  # noqa: ANN401 - the family's own
        ) -> Profile:
            profile = uses(link, mana_value, board, stays, **kw)
            if not getattr(link, "waits_for", ()):
                return profile
            once = not link.repeatable or bool(held_back(link, board))
            return cut(link, profile, mana_value, board, stays, once=once)

        return read

    return of
