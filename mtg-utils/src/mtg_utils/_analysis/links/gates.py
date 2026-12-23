"""WHAT A WHOLE LINE WAITS FOR, at its counted chance by own turn, the one read every
family asks: that a creature DIED this turn (``board_counts.json``' ``died`` and
``died_any``, by when it is looked at), and that a CLASS STANDS at a level
(``class_levels.json``: a level is bought, one at a time, as a sorcery, CR 717.2a).

A :class:`Gate` is a fact read off the tree (:func:`unit_gates`); :func:`when` is its
chance on each own turn of a card that is out; :func:`gained` the turns a Class becomes
that level, once a copy. Limited's counts, carried elsewhere.

MANA ASKED BESIDE THE CAST is a gate too ("when this enters, you may pay {2}. When you
do ...": :data:`BESIDE`, :func:`paid_beside`): it holds on the arrivals that have the
mana of both (:func:`beside_share`). LOW for a card its player holds for that turn."""

from __future__ import annotations

import functools
import json
from dataclasses import dataclass, replace
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import having, how_many, terms
from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    cost_mana_asked,
    fixed_count,
    iter_typed_nodes,
    list_field,
    waits_on_the_named_death,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_classify import _MANA_LETTER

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
#: The kind of a gate on mana a card's own arrival asks beside its cast; the conditions
#: phase gives what that payment buys ("If you do", "When you do").
BESIDE = "mana beside the cast"
PAID_THEN = frozenset({"EffectOutcome[OptionalEffectPerformed]", "WhenYouDo"})
#: The kind of a gate on the death this turn of a creature of yours the same ability
#: pumps ("when that creature dies this turn": ``turn_counts.json``' ``pumped_dies``).
PUMPED_DIES = "the creature it pumps dies"
#: The quick pass's row of such a price in a colour its card does not ask.
OTHER_COLOUR_ROW = "R2K.G9.e7"


@dataclass(frozen=True)
class Gate:
    """One thing a line waits for: its ``kind``, how many (or which level), the ``mana``
    that level asks, and ``when`` it is looked at; the ``colours`` a price beside the
    cast asks that the card's own cost does not."""

    kind: str
    least: int = 1
    mana: int = 0
    when: str = OWN_TURN
    colours: tuple[str, ...] = ()


@functools.cache
def class_levels() -> Mapping[str, Any]:
    """The pinned curves (``data/class_levels.json``)."""
    path = files("mtg_utils").joinpath("data/class_levels.json")
    return json.loads(path.read_text(encoding="utf-8"))


def class_stay(later: int) -> float:
    """The counted share of a Class's cast copies still out ``later`` own turns after
    the cast, past the last cell falling by its last step a turn (few answers take
    one). Limited's count."""
    curve = class_levels()["stay"]["by_turns"]
    if later < len(curve):
        return float(curve[later])
    return float(curve[-1] * (curve[-1] / curve[-2]) ** (later - len(curve) + 1))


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


def paid_beside(unit: AbilityUnit, before: object = None) -> Gate | None:
    """The mana a trigger on its card's own entering asks as it resolves (an X: one at
    least), of the payments made before the instruction ``before`` where one is given;
    ``None`` for no such trigger, and for a price payable another way ("discard a card
    or pay {2}")."""
    from mtg_utils._analysis.links.deaths import ability_mana, instructions

    if unit.trigger_event != "enters" or (
        tag_of(getattr(unit.node, "valid_card", None)) != "SelfRef"
    ):
        return None
    paid = None
    for _cnode, other in instructions(unit.effects):
        if other is before:
            break
        if (
            tag_of(other) == "PayCost"
            and tag_of(getattr(other, "payer", None)) == "Controller"
        ):
            paid = cast("Any", other).cost
            if before is None:
                break
    if tag_of(paid) != "Mana":
        return None
    shards = [
        str(shard)
        for held in iter_typed_nodes(paid)
        for shard in list_field(held, "shards")
    ]
    mana = ability_mana(paid) or int("X" in shards)
    asked = {_MANA_LETTER[one] for one in shards if one in _MANA_LETTER}
    return Gate(BESIDE, mana=mana, colours=tuple(sorted(asked))) if mana else None


def beside_share(gate: Gate, mana_value: float, board: Board, turn: int) -> float:
    """The share of the cards of ``mana_value`` that come on own turn ``turn`` with the
    mana of the price as well, times the stated step for a colour the card itself does
    not ask."""
    from mtg_utils._analysis.links import quick_pass as qp

    other = mana_value + gate.mana - 1
    both = sum(share for n, share in how_many.x_paid(other, 1, board, turn) if n)
    return both * (qp.factor(qp.row(OTHER_COLOUR_ROW)) if gate.colours else 1.0)


def when(gate: Gate, mana_value: float, board: Board, stays: Stays) -> When:
    """The chance of ``gate`` on each own turn of a card that is out."""
    if gate.kind == PUMPED_DIES:
        share = float(having.turn_counts()["pumped_dies"][gate.when])
        return lambda _turn: share
    if gate.kind == BESIDE:
        return lambda turn: beside_share(gate, mana_value, board, turn)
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


def unit_named(card: dict, name: str) -> AbilityUnit | None:
    """The ability unit a family's link names (``<face>|<index>``)."""
    face, _, index = name.rpartition("|")
    tree = next((t for t in trees_for(dict(card)) if t.name == face), None)
    if tree is None or not index.isdigit() or int(index) >= len(tree.units):
        return None
    return tree.units[int(index)]


def _line(link: object) -> str:
    """The ability unit a link names, a token maker's by its own field."""
    return str(getattr(link, "unit", "") or getattr(link, "line", ""))


def beside_the_cast(
    link: Any,  # noqa: ANN401 - any family's link
    card: dict,
) -> Gate | None:
    """The price beside the cast that ``link``'s own condition waits for, the colours
    the card's cost asks left out; none for an amount of the X paid (its levels hold
    the turns nothing is left)."""
    if not link.conditional or link.delivery != "triggered:enters":
        return None
    if getattr(link, "condition", "") not in ("", *PAID_THEN):
        return None
    unit = unit_named(card, _line(link))
    if unit is None:
        return None
    if "x" in (getattr(link, "amount_kind", ""), getattr(link, "amount", "")):
        return None
    gate = paid_beside(unit)
    own = set(str(card.get("mana_cost") or ""))
    return gate and replace(
        gate, colours=tuple(one for one in gate.colours if one not in own)
    )


def pumped_dies(
    link: Any,  # noqa: ANN401 - any family's link
    card: dict,
) -> Gate | None:
    """The death this turn that ``link``'s own condition waits for, of a creature the
    same ability pumps (its player's own, then: Felonious Rage), looked at on your own
    turn alone for an attack's trigger and a sorcery."""
    from mtg_utils._analysis.links.boosts import card_boost_links
    from mtg_utils._analysis.links.deaths import instructions

    unit = unit_named(card, _line(link)) if link.conditional else None
    if unit is None or not any(
        waits_on_the_named_death(unit.node, node)
        for _cnode, node in instructions(unit.effects)
    ):
        return None
    pumps = [
        one
        for one in card_boost_links(card)
        if one.unit == _line(link) and one.held == "turn" and (one.power or 0) > 0
    ]
    if not pumps or not all(one.side in ("yours", "either") for one in pumps):
        return None
    slow = "Sorcery" in str(card.get("type_line"))
    own = slow or pumps[0].delivery == "triggered:attacks"
    return Gate(PUMPED_DIES, when=OWN_TURN if own else EITHER_TURN)


def counted_condition(link: object, card: dict) -> Gate | None:
    """The gate that answers ``link``'s own condition past its line's, if one does."""
    return beside_the_cast(link, card) or pumped_dies(link, card)


def beside[L](link: L, card: dict) -> L:
    """``link`` read past the condition a price beside its card's cast answers
    (:func:`beside_the_cast`), that gate on it: for a family whose own number reads what
    a whole line waits for."""
    gate = beside_the_cast(link, card)
    if gate is None:
        return link
    one = cast("Any", link)
    unpriced = tuple(w for w in one.unpriced if w != _A_CONDITION)
    return replace(one, beside_cast=(gate,), conditional=False, unpriced=unpriced)


def on[L](link: L, card: dict) -> L:
    """``link`` read past the condition its gates (its family's ``waits_for`` field)
    answer, the gates on it: what else the line asks stays the link's condition. A
    trigger on a Class becoming a level waits for that level once."""
    one = cast("Any", link)
    if getattr(one, "waits_for", None) != ():
        return link
    unit = unit_named(card, str(one.unit))
    if unit is None:
        return link
    if one.delivery == "triggered:classlevelgained":
        level = getattr(getattr(unit.node, "constraint", None), "level", None)
        return replace(one, waits_for=(level_gate(card, level),)) if level else link
    if not one.conditional:
        return link
    found, whole = unit_gates(card, unit, moment(link))
    paid = counted_condition(one, card)
    if paid is not None:
        whole = whole if found else getattr(unit.node, "condition", None) is None
        found = (*found, paid)
    if not found:
        return link
    left = () if whole else (_A_CONDITION,)
    unpriced = tuple(w for w in one.unpriced if w != _A_CONDITION) + left
    return replace(one, waits_for=found, conditional=not whole, unpriced=unpriced)


def _asked_of(link: object) -> tuple[Gate, ...]:
    return (*getattr(link, "waits_for", ()), *getattr(link, "beside_cast", ()))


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
    for gate in _asked_of(link):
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
            if not _asked_of(link):
                return profile
            once = not link.repeatable or bool(held_back(link, board))
            return cut(link, profile, mana_value, board, stays, once=once)

        return read

    return of
