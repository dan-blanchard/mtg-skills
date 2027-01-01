"""A permanent that becomes a creature, and a creature that is a copy (batch BB, third
part; ADR-0070's amendment "a permanent that becomes a creature"; QUICK PASS, rows BF.1
to BF.3 of ``data/quick_pass.json``). Read by the tree's typed shape alone.

FOR GOOD, for mana (row BF.1): an activated ability whose cost holds mana alone, whose
effect makes the card itself a creature with no end; or a static that makes it one while
it holds counters that an ability of its own puts on it for mana. On each own turn it is
what it is anyway (a crewed body, or nothing) plus the share of copies that have paid
(``back_face.turned``'s paid curve, counted on double-faced cards and CARRIED) times
what the creature's rents bring over that, never below 0. The mana is its own negative
figure, each new share once, at a mana that had a use (``asked``).

ON OTHERS' TURNS (row BF.2): a static makes it a creature outside your turn. It blocks
and never attacks, so it reads defender's rents; crewed on your own turn it reads the
whole body less the crew's, where that is more.

A COPY (row BF.3): a creature with a printed toughness of 0 that enters as a copy of a
creature reads the board's mix of creatures on the turn it is cast, at your average
creature's rents, on the share of casts with a creature to copy. One with a body of its
own that MAY be a copy instead (row R2T.S3.b6) is the better of the two there, and its
own body where there is none to copy.

Unread: a cost of more than two colours, a creature for one turn that an ability makes,
and a copy of a narrower creature or of none. This module holds no number but 0 and 1.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import (
    cast_when,
    five_colours,
    having,
    how_many,
    own_casts,
    waking,
)
from mtg_utils._analysis.links import life_impact as lim
from mtg_utils._analysis.links import new_shape as ns
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.creature_body import (
    SACRIFICES_ITSELF,
    CreatureBody,
    SizeCount,
    _back_tree,
    _counts_itself,
    _front_tree,
    _quantity,
    card_body,
    own_drawbacks,
)
from mtg_utils._analysis.links.holds import asked as what_it_asks
from mtg_utils._analysis.links.impact import printed_value, stays_as
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    adds_creature_type,
    iter_typed_nodes,
    list_field,
    normalised_keyword_name,
)

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

FOR_GOOD = "for good"
OTHERS_TURNS = "on others' turns"
COPY = "a copy"
#: A creature with a body of its own that MAY enter as a copy instead.
MAY_COPY = "a copy, or itself"
WOKEN = "woken another way"
LAND = "a land for good"
#: A Vehicle woken for good at another price than mana (:mod:`waking`).
FOR_ANOTHER = "for good, for another permanent tapped"
#: A Vehicle a line of its own wakes and lays a counter on.
GROWN = "woken, with a counter"


#: Another body for good, by its own ability or trigger, or chosen as it enters
#: (``new_shape``).
SHAPED = "another body for good"
#: The ways that leave it a creature from then on (:data:`FOR_ANOTHER` is a Vehicle's).
STAYS_ONE = frozenset({LAND, FOR_GOOD})
ROWS = {
    LAND: "R8.2",
    FOR_GOOD: "BF.1",
    OTHERS_TURNS: "BF.2",
    COPY: "BF.3",
    MAY_COPY: "R2T.S3.b6",
    WOKEN: "BC.3",
    FOR_ANOTHER: waking.ANOTHER,
    GROWN: waking.GROWN,
}
#: The breakdown's keys.
SOURCES = {
    LAND: "once the land has become a creature",
    FOR_GOOD: "once it has become a creature",
    OTHERS_TURNS: "a creature on others' turns",
    COPY: "the creature it copies",
    MAY_COPY: "the creature it copies, or its own body",
    WOKEN: "a creature without its crew",
    FOR_ANOTHER: "once it has become a creature",
    GROWN: "a creature without its crew",
    SHAPED: "once its body is another",
}
#: Why a permanent that becomes a creature is still unread.
MANY_COLOURS = "its cost asks more than two colours"
X_COUNTERS = "a copy cast for X: what X adds is not in the tree"
_MANA_COSTS = frozenset({"Mana", "Waterbend"})
#: What a copy adds that no body reads any part of: names of types.
_TYPE_WORDS = frozenset({"AddType", "AddSubtype"})
_SET_STATS = {"SetPower": "power", "SetToughness": "toughness"}
_SET_DYNAMIC = {"SetDynamicPower": "power", "SetDynamicToughness": "toughness"}
_PLUS = "P1P1"
#: The mix's two kinds with a size, and the one with none (``boost_inputs``).
_SIZED = ("flying", "neither")
_REACH = "reach"
_FLYING = "flying"
#: The keywords whose own rule has the permanent sacrificed (CR 702.32a, 702.63a).
_TIMED = frozenset({"fading", "vanishing"})
#: An added modification that gives the copy an ability no family reads there.
_GRANTS = frozenset({"GrantTrigger", "GrantAbility", "GrantStaticAbility"})
#: The one a learned kind holds (``ability_classes.HANDED_TRIGGER``).
_HANDED = frozenset({"GrantTrigger"})
#: phase's instructions that make a token.
_MAKES = frozenset({"Token", "CopyTokenOf"})
#: Whose creatures a copy may choose (the target's controller): the sides read.
_ANY = ("yours", "theirs")
_WHOSE = {"You": ("yours",), "Opponent": ("theirs",)}


@dataclass(frozen=True)
class Becomes:
    """How a card is a creature it is not printed as: the ``kind``, the ``mana`` it
    asks, the ``body`` it then is (``None`` for a copy), the ``sides`` a copy may
    choose from and whether it ``flies`` whatever it copies, the ``units`` this
    reading reads whole, the ``open_units`` whose added ability nobody reads, the
    ``handed_units`` that add triggered abilities alone (a text handed to the copied
    creature, learned as one is), and why it stays ``unread``."""

    kind: str
    mana: int = 0
    body: CreatureBody | None = None
    sides: tuple[str, ...] = _ANY
    flies: bool = False
    units: tuple[int, ...] = ()
    open_units: tuple[int, ...] = ()
    handed_units: tuple[int, ...] = ()
    unread: str = ""
    #: the kinds of the one other permanent its waking taps (:data:`FOR_ANOTHER`)
    taps: tuple[str, ...] = ()
    #: the counters each waking lays on it (:data:`GROWN`)
    counters: int = 0
    #: the use kind of an ability that asks all five colours (``five_colours``)
    five: str = ""
    #: what is counted for the counters its waking lays on it (a ``how_many`` key)
    counts: str = ""


def _self(node: object) -> bool:
    return tag_of(node) == "SelfRef"


def _mods(static: object) -> list[object]:
    return list(list_field(static, "modifications"))


def _makes_creature(static: object) -> bool:
    return _self(getattr(static, "affected", None)) and adds_creature_type(static)


def _cost(unit: AbilityUnit) -> tuple[int, int] | None:
    """(mana, colours) of a cost that holds mana alone, ``None`` for any other."""
    leaves = bf._cost_leaves(unit)  # noqa: SLF001
    if not leaves or {str(tag_of(leaf)) for leaf in leaves} - _MANA_COSTS:
        return None
    colours = {
        str(shard)
        for leaf in leaves
        for shard in list_field(getattr(leaf, "cost", None), "shards")
    }
    return bf._asks(unit).mana, len(colours)  # noqa: SLF001


def _counters(node: object, kind: str) -> int | None:
    """The fixed number of ``kind`` counters a ``PutCounter`` lays on the card."""
    if (
        tag_of(node) != "PutCounter"
        or getattr(node, "counter_type", None) != kind
        or not _self(getattr(node, "target", None))
    ):
        return None
    count = getattr(node, "count", None)
    return int(getattr(count, "value", 0)) if tag_of(count) == "Fixed" else None


def _counted_counters(node: object) -> str:
    """The key of the count (``how_many``) of a counted number of +1/+1 counters laid
    on the card; ``""`` for anything else, or a count nothing answers."""
    if (
        tag_of(node) != "PutCounter"
        or getattr(node, "counter_type", None) != _PLUS
        or not _self(getattr(node, "target", None))
    ):
        return ""
    key, times = how_many.amount_key(getattr(node, "count", None), (), "")
    return key if times == 1 else ""


def _awake(
    tree: ConceptTree, static: object | None, counters: int
) -> CreatureBody | None:
    """The creature ``tree``'s card is once ``static`` makes it one: the size the
    static sets, or its own characteristic-defining static, or the printed one, plus
    ``counters`` +1/+1 counters; ``None`` where a part is not read."""
    fixed = {"power": tree.power, "toughness": tree.toughness}
    each = {"power": 0, "toughness": 0}
    keys: set[str] = set()
    keywords = {normalised_keyword_name(k) for k in tree.card_keywords}
    mods = _mods(static) if static is not None else []
    for mod in list(mods):
        if tag_of(mod) == "GrantStaticAbility":
            mods += _mods(getattr(mod, "definition", None))
    for mod in mods:
        tag = str(tag_of(mod))
        if tag in _SET_STATS:
            fixed[_SET_STATS[tag]] = int(getattr(mod, "value", 0))
        elif tag in _SET_DYNAMIC:
            read = _quantity(getattr(mod, "value", None))
            if read is None:
                return None
            per_one, part, key = read
            fixed[_SET_DYNAMIC[tag]] = part
            each[_SET_DYNAMIC[tag]] = per_one
            keys.add(key)
        elif tag == "AddKeyword":
            word = getattr(mod, "keyword", "")
            keywords.add(normalised_keyword_name(str(getattr(word, "key", word))))
        elif tag not in (
            "AddType",
            "SetCardTypes",
            "AddAllCreatureTypes",
            "AddSubtype",
            "RemoveAllSubtypes",
            "GrantStaticAbility",
            "GrantTrigger",
        ):
            return None
    keys.discard("")
    power, toughness = fixed["power"], fixed["toughness"]
    if len(keys) > 1 or power is None or toughness is None:
        return None
    counted = None
    if keys:
        (key,) = keys
        counted = SizeCount(
            key, each["power"], each["toughness"], itself=_counts_itself(key, tree)
        )
    body = CreatureBody(
        creature=True,
        power=power + counters,
        toughness=toughness + counters,
        counted=counted,
        flying="flying" in keywords,
        reach=_REACH in keywords,
        keywords=frozenset(keywords),
    )
    return body if _only_pumps(mods) else None


def _is_no_creature_yet(unit: AbilityUnit) -> bool:
    """Whether the ability's one condition is that the card is no creature ("If this
    land isn't a creature, it becomes ..."): met the one time it wakes the card."""
    condition = getattr(unit.node, "condition", None)
    inner = getattr(condition, "condition", None)
    return (
        tag_of(condition) == "Not"
        and tag_of(inner) == "SourceMatchesFilter"
        and list_field(getattr(inner, "filter", None), "type_filters") == ["Creature"]
    )


def _only_pumps(mods: Sequence[object]) -> bool:
    """Whether every trigger the waking hands the card only makes it bigger until end of
    turn: the body is read without it (LOW: a boost's raise, and no number reads it)."""
    for mod in mods:
        if tag_of(mod) != "GrantTrigger":
            continue
        run = getattr(getattr(mod, "trigger", None), "execute", None)
        pump = getattr(run, "effect", None)
        sides = [
            getattr(getattr(pump, side, None), "value", None)
            for side in ("power", "toughness")
        ]
        alone = tag_of(getattr(run, "sub_ability", None)) is None
        if (
            tag_of(pump) != "Pump"
            or tag_of(getattr(pump, "target", None)) != "SelfRef"
            or not all(isinstance(n, int) for n in sides)
            or min(cast("list[int]", sides)) < 0
            or not alone
        ):
            return False
    return True


def _by_ability(tree: ConceptTree) -> Becomes | None:
    """An activated ability that makes the card a creature with no end."""
    for index, unit in enumerate(tree.units):
        if unit.origin != "ability":
            continue
        nodes = [c.node for c in unit.effects]
        static = next(
            (
                one
                for node in nodes
                if tag_of(node) == "GenericEffect"
                and getattr(node, "duration", None) == "Permanent"
                for one in list_field(node, "static_abilities")
                if _makes_creature(one)
            ),
            None,
        )
        cost = _cost(unit) if static is not None else None
        taps = waking.tapped_kinds(unit) if static is not None else ()
        if (cost is None and not taps) or (
            bf._under_a_condition(unit)  # noqa: SLF001
            and not _is_no_creature_yet(unit)
        ):
            continue
        mana, colours = cost or (0, 0)
        five = five_colours.kind(tree, unit, "mana") if colours > len(_SIZED) else ""
        if colours > len(_SIZED) and not five_colours.asks_all(unit):
            return Becomes(FOR_GOOD, unread=MANY_COLOURS)
        laid = [_counters(node, _PLUS) for node in nodes]
        body = _awake(tree, static, sum(n for n in laid if n))
        if body is None:
            return None
        whole = all(
            tag_of(node) == "GenericEffect" or n is not None or _counted_counters(node)
            for node, n in zip(nodes, laid, strict=True)
        )
        counts = next(filter(None, map(_counted_counters, nodes)), "")
        kind = FOR_ANOTHER if taps else FOR_GOOD
        units = (index,) if whole else ()
        return Becomes(
            kind, mana, body, units=units, taps=taps, five=five, counts=counts
        )
    return None


def _by_counters(tree: ConceptTree) -> Becomes | None:
    """A static that makes the card a creature while it holds enough counters, which
    an ability of its own lays for mana."""
    for index, unit in enumerate(tree.units):
        node = unit.node
        condition = getattr(node, "condition", None)
        if (
            unit.origin != "static"
            or tag_of(condition) != "HasCounters"
            or not _makes_creature(node)
        ):
            continue
        kind = getattr(getattr(condition, "counters", None), "data", None)
        needed = getattr(condition, "minimum", None)
        for at, other in enumerate(tree.units):
            cost = _cost(other) if other.origin == "ability" else None
            effects = [c.node for c in other.effects]
            if cost is None or len(effects) != 1 or bf._under_a_condition(other):  # noqa: SLF001
                continue
            laid = _counters(effects[0], str(kind))
            body = _awake(tree, node, 0) if laid else None
            if body is None or not isinstance(needed, int) or not laid:
                continue
            times = -(-needed // laid)
            return Becomes(FOR_GOOD, cost[0] * times, body, units=(at, index))
    return None


def _on_others_turns(tree: ConceptTree) -> Becomes | None:
    for index, unit in enumerate(tree.units):
        node = unit.node
        condition = getattr(node, "condition", None)
        if (
            unit.origin == "static"
            and tag_of(condition) == "Not"
            and tag_of(getattr(condition, "condition", None)) == "DuringYourTurn"
            and _makes_creature(node)
            and all(tag_of(mod) == "AddType" for mod in _mods(node))
        ):
            return Becomes(OTHERS_TURNS, units=(index,))
    return None


def _woken_units(tree: ConceptTree) -> tuple[int, ...]:
    """The units that only make a Vehicle a creature until end of turn: another way
    to what its crew does (CR 702.122a)."""
    return tuple(
        index
        for index, unit in enumerate(tree.units)
        if _kind_that_wakes(unit)
        or (
            unit.origin in ("ability", "trigger")
            and len(unit.effects) == 1
            and tag_of(node := unit.effects[0].node) == "GenericEffect"
            and getattr(node, "duration", None) == "UntilEndOfTurn"
            and (statics := list_field(node, "static_abilities"))
            and all(
                _makes_creature(static)
                and all(tag_of(mod) == "AddType" for mod in _mods(static))
                for static in statics
            )
        )
    )


def _grown(tree: ConceptTree) -> Becomes | None:
    """A Vehicle's ability that makes it a creature until end of turn and lays a fixed
    number of +1/+1 counters on it, whether or not it has a crew."""
    for index, unit in enumerate(tree.units):
        nodes = [c.node for c in unit.effects]
        laid = [n for node in nodes if (n := _counters(node, _PLUS))]
        wakes = [
            static
            for node in nodes
            if tag_of(node) == "GenericEffect"
            and getattr(node, "duration", None) == "UntilEndOfTurn"
            for static in list_field(node, "static_abilities")
            if _makes_creature(static)
        ]
        if (
            unit.origin == "ability"
            and len(laid) == len(wakes) == 1
            and len(nodes) == len(laid) + len(wakes)
            and (body := _awake(tree, wakes[0], 0)) is not None
        ):
            return Becomes(GROWN, body=body, units=(index,), counters=laid[0])
    return None


def _kind_that_wakes(unit: AbilityUnit) -> str:
    """The kind of creature you must have for a static to make the Vehicle a creature on
    your own turns ("as long as it's your turn and you control an Army, this is an
    artifact creature"), ``""`` for any other static."""
    node = unit.node
    held = getattr(node, "condition", None)
    if unit.origin != "static" or tag_of(held) != "And" or not _makes_creature(node):
        return ""
    if any(tag_of(mod) != "AddType" for mod in _mods(node)):
        return ""
    parts = list_field(held, "conditions")
    there = [p for p in parts if tag_of(p) != "DuringYourTurn"]
    if len(there) != 1 or there == parts or tag_of(there[0]) != "IsPresent":
        return ""
    asks = what_it_asks(there[0])
    return asks[0] if asks is not None and asks[1] == 1 else ""


def woken_behind(card: dict) -> tuple[int, ...]:
    """The same units of a Vehicle on the card's back: its crewed body reads them."""
    tree = _back_tree(card)
    return () if tree is None else _woken_units(tree)


def _added_keywords(extra: list[object]) -> frozenset[str]:
    """The keywords a copy has whatever it copies."""
    words = (
        getattr(mod, "keyword", "") for mod in extra if tag_of(mod) == "AddKeyword"
    )
    return frozenset(
        normalised_keyword_name(str(getattr(word, "key", word))) for word in words
    )


def _sacrifices(mod: object) -> bool:
    """Whether an added trigger has the copy sacrifice itself."""
    execute = getattr(getattr(mod, "trigger", None), "execute", None)
    effect = getattr(execute, "effect", None)
    return tag_of(effect) == "Sacrifice" and _self(getattr(effect, "target", None))


def _makes_a_token(mod: object) -> bool:
    """Whether an added trigger makes a token: "at the beginning of your upkeep, create
    a token that's a copy of this creature" (Progenitor Mimic), a body a turn and no
    text of the copy's own."""
    trigger = getattr(mod, "trigger", None)
    return any(tag_of(n) in _MAKES for n in iter_typed_nodes(trigger))


def _creature_copied(target: object) -> object | None:
    """The filter of the plain creatures a copy's ``target`` names: they alone, or among
    more ("an artifact or creature you control", "any nonland permanent"), of which its
    player takes the creature where there is one (LOW: with none to copy it may be the
    artifact); ``None`` for a narrower creature, or none."""
    arms = list_field(target, "filters") if tag_of(target) == "Or" else (target,)
    for arm in arms:
        if tag_of(arm) != "Typed" or list_field(arm, "properties"):
            continue
        kinds = list_field(arm, "type_filters")
        whole = "Permanent" in kinds and all(
            kind == "Permanent" or getattr(kind, "inner", None) == "Land"
            for kind in kinds
        )
        if kinds == ["Creature"] or whole:
            return arm
    return None


def _a_copy(tree: ConceptTree) -> Becomes | None:
    """A replacement that has a creature enter as a copy of a creature: one of printed
    toughness 0, or one with a body of its own that may, whenever it is cast."""
    if not tree.is_type("Creature"):
        return None
    own = tree.toughness != 0
    for index, unit in enumerate(tree.units):
        if unit.origin != "replacement":
            continue
        if getattr(unit.node, "destination_zone", None) != "Battlefield":
            continue
        if own and (
            tag_of(getattr(unit.node, "mode", None)) != "Optional"
            or getattr(unit.node, "condition", None) is not None
        ):
            continue
        for node in (c.node for c in unit.effects):
            target = _creature_copied(getattr(node, "target", None))
            if tag_of(node) != "BecomeCopy" or target is None:
                continue
            extra = list_field(node, "additional_modifications")
            added = _added_keywords(extra)
            sizes = [*extra]
            for mod in extra:
                sizes += _mods(getattr(mod, "definition", None))
            if "defender" in added or any(
                tag_of(mod) in (*_SET_STATS, *_SET_DYNAMIC) for mod in sizes
            ):
                continue
            grants = {tag_of(m) for m in extra} & _GRANTS
            open_units = (index,) if grants else ()
            handed = grants == _HANDED and not any(map(_makes_a_token, extra))
            if added & _TIMED or any(_sacrifices(mod) for mod in extra):
                return Becomes(COPY, open_units=open_units, unread=SACRIFICES_ITSELF)
            return Becomes(
                MAY_COPY if own else COPY,
                sides=_WHOSE.get(str(getattr(target, "controller", None)), _ANY),
                flies=_FLYING in added,
                units=(index,)
                if all(tag_of(mod) in _TYPE_WORDS for mod in extra)
                else (),
                open_units=() if handed else open_units,
                handed_units=open_units if handed else (),
            )
    return None


def _copies_for_its_mana(tree: ConceptTree) -> bool:
    """Whether the creature it may copy costs no more than was spent on the card."""
    return any(
        getattr(c.node, "mana_value_limit", None) == "AmountSpentToCastSource"
        for unit in tree.units
        for c in unit.effects
    )


def _shaped(card: dict, tree: ConceptTree) -> Becomes | None:
    """Another body for good (``new_shape``), with the units it reads whole."""
    chain = ns.bodies(card, tree)
    if not chain:
        return None
    return Becomes(SHAPED, units=ns.whole(chain))


@card_read("becomes_creature")
def becomes(card: dict) -> Becomes | None:
    """How ``card``, a card of one face, is a creature it is not printed as,
    ``None`` where no shape of this module reads."""
    if card.get("card_faces"):
        return None
    tree = _front_tree(card)
    if tree is None:
        return None
    if tree.is_type("Land"):
        lone = not tree.is_type("Creature") and not own_drawbacks(tree)
        how = _by_ability(tree) if lone else None
        return None if how is None or how.unread else replace(how, kind=LAND)
    if (shaped := _shaped(card, tree)) is not None:
        return shaped
    if tree.is_type("Creature"):
        copy = _a_copy(tree)
        if copy is not None and "{X}" in (card.get("mana_cost") or ""):
            if copy.kind == MAY_COPY:
                # Mockingbird's X buys the creature it copies ("with mana value less
                # than or equal to the amount of mana spent to cast this creature"):
                # one of what a turn's mana pays for, as the board's are (stated)
                return copy if _copies_for_its_mana(tree) else None
            return Becomes(
                COPY,
                open_units=(*copy.open_units, *copy.handed_units),
                unread=X_COUNTERS,
            )
        return copy
    if own_drawbacks(tree):
        return None
    body = card_body(card)
    if "Vehicle" in tree.card_subtypes and body.crew is not None:
        other = _on_others_turns(tree)
        if other is not None:
            return other
        woken = _woken_units(tree)
        if woken:
            return Becomes(WOKEN, units=woken)
    if "Vehicle" in tree.card_subtypes and (grown := _grown(tree)) is not None:
        return grown
    return _by_ability(tree) or _by_counters(tree)


def _crewed(body: CreatureBody, board: Board, turn: int) -> float:
    """What the card is worth on own turn ``turn`` before it becomes a creature."""
    if body.crew is None or not body.size:
        return 0
    rows = bp._crewed("yours", body, body.crew, board, turn, 0.0)  # noqa: SLF001
    return sum(points for _source, _part, points in rows)


def _turning(card: dict, how: Becomes) -> bf.Turning:
    """The paid turning ``how`` is, with the counted uses of its own line."""
    tree = _front_tree(card)
    uses = () if tree is None else bf.times_paid(card, tree, how.units)
    return bf.Turning(bf.PAID, how.mana, chosen=True, uses=uses, stays=stays_as(card))


def _standing(card: dict, how: Becomes, board: Board, cast_on: int, turn: int) -> float:
    """The share of the copies cast on ``cast_on`` that have become the creature by the
    end of own turn ``turn``: by the uses of its own line, else the paid curve, or the
    five colours' own (a copy that left is one that did not: LOW beside the stay), or
    another of a kind there to tap."""
    value, turning = printed_value(card), _turning(card, how)
    if board.own_counts and turning.uses:
        return bf.turned(turning, board, cast_on, turn, value)
    if how.taps:
        return waking.another_share(how.taps, board, turn)
    if five_colours.counted(how.five, board):
        return five_colours.used_by(how.five, cast_on, turn, value)
    return bf.turned(turning, board, cast_on, turn, value)


def _laid(
    card: dict, how: Becomes, body: CreatureBody, board: Board, turn: int
) -> float:
    """What the counted +1/+1 counters its waking lays on it add on own turn ``turn``
    (``body_presence.step_of``), one for each other permanent of the count: with none
    there is nothing to tap and no waking."""
    if not how.counts:
        return 0
    held = how_many.levels_of(how.counts, card, board, turn, out=False, itself=False)
    some = [(n, share) for n, share in held if n]
    there = sum(share for _n, share in some)
    return sum(
        share / there * bp.step_of("yours", body, n, n, turn) for n, share in some
    )


def _for_good(card: dict, how: Becomes, body: CreatureBody, board: Board) -> float:
    """What the creature's rents bring over the card's as it stands, with the counters
    its waking lays on it (:func:`_laid`). By the counted uses of its line, whatever
    became of the copy, no more than one more creature from each of them on: it stays as
    one from then on, not as the card did (it may die)."""
    base = card_body(card)
    total = 0.0
    for cast_on, profile in bp.profiles(card, board):
        for turn, weight in profile:
            awake = bf._points(body, board, turn)  # noqa: SLF001
            awake += _laid(card, how, body, board, turn)
            gain = awake - _crewed(base, board, turn)
            share = _standing(card, how, board, cast_on, turn)
            total += weight * share * max(0.0, gain)
    turning = _turning(card, how)
    if board.own_counts and turning.uses:
        return min(total, bf.from_then_on(card, turning, body, board))
    return total


def _others(card: dict, board: Board) -> float:
    base = card_body(card)
    needed = base.crew or 0
    total = 0.0
    for turn, weight in bp.weights(card, board):
        whole, blocks = (
            sum(
                points
                for _s, _p, points in bp._rents(  # noqa: SLF001
                    "yours", base, turn, held, board.conditional
                )
            )
            for held in (0.0, 1.0)
        )
        over = max(0.0, whole - bp.crew_rent("yours", needed, turn) - blocks)
        total += weight * (blocks + bp.crewable(needed, board, turn) * over)
    return total


def _woken(card: dict, how: Becomes, board: Board) -> float:
    """What a Vehicle's other ways to wake bring over its crew: each use half a round
    (it attacks, or it blocks) of its body's rents, less what it is worth crewed."""
    base, tree = card_body(card), _front_tree(card)
    if tree is None:
        return 0
    used: dict[int, float] = {}
    for index in how.units:
        unit = tree.units[index]
        if kind := _kind_that_wakes(unit):
            for turn, weight in bp.weights(card, board):
                there = having.chance(kind, 1, board, turn, out=False, itself=False)
                used[turn] = used.get(turn, 0.0) + weight * (there or 0.0)
            continue
        link = cast("LifeLink", bl.unit_use(tree, index, unit, unit.effects[0].node))
        read = lim.reading(link, card, board)
        for turn, q in lim.counted_uses(read, card, board):
            used[turn] = used.get(turn, 0.0) + q * lim.chance(link)
    if how.body is not None:
        unit, weights = tree.units[how.units[0]], bp.weights(card, board)

        def crewed(turn: int, grown: int) -> float:
            size = (base.power or 0) + grown, (base.toughness or 0) + grown
            body = replace(base, power=size[0], toughness=size[1])
            return _crewed(body, board, turn)

        return waking.brought(
            how.body, unit, used, weights, crewed, how.counters, board
        )
    total = 0.0
    for turn, weight in bp.weights(card, board):
        whole = sum(
            points
            for _s, _p, points in bp._rents(  # noqa: SLF001
                "yours", base, turn, 0.0, board.conditional
            )
        )
        over = max(0.0, whole - _crewed(base, board, turn))
        total += min(weight, used.get(turn, 0.0)) * over
    return qp.factor(qp.row(ROWS[WOKEN])) * total


def _average(mix: dict, turn: int, *, flies: bool = False) -> float:
    """The rent at ``turn`` of the average creature of ``mix``, with ``flies`` each
    one with a size a flier (a reach creature's size is not in the mix)."""
    sized = sum(
        share
        * bp.rent(
            "yours",
            f"{_FLYING if flies else kind} {bp.band(int(size.rstrip('+')))}",
            turn,
        )
        for kind in _SIZED
        for size, share in mix[kind].items()
    )
    return sized + mix[_REACH] * bp.rent("yours", _REACH, turn)


def _copied(card: dict, how: Becomes, board: Board) -> float:
    mixes = bi.boost_inputs()["mix"]["board"]
    total = 0.0
    for cast_on, profile in bp.profiles(card, board):
        none = 1.0
        for side in how.sides:
            players = 1 if side == "yours" else board.opponents
            none *= (1 - board.at_least(side, 1, cast_on)) ** players
        mix = mixes[bi._turn_key(cast_on)]  # noqa: SLF001
        for turn, weight in profile:
            itself = 0.0
            if how.kind == MAY_COPY:
                rows = bp.rents_on(bp.card_body(card), board, turn)
                itself = sum(points for _source, _part, points in rows)
            copied = max(itself, _average(mix, turn, flies=how.flies))
            total += weight * ((1 - none) * copied + none * itself)
    return total


def paid_said(card: dict, board: Board) -> tuple[str, ...]:
    """What a readout says of the counted payments that wake ``card``
    (``back_face.paid_said``), each step's of a card with several."""
    how, tree = becomes(card), _front_tree(card)
    if how is None or tree is None:
        return ()
    if how.kind != SHAPED:
        return bf.paid_said(card, _turning(card, how), board)
    paid = [s for s, _body in ns.bodies(card, tree) if s.kind == ns.PAID]
    return tuple(
        word
        for step in paid
        for word in bf.paid_said(card, ns.turning(card, step), board)
    )


def asked(card: dict, board: Board) -> float:
    """The mana becoming a creature asks over a game: each new share paid, once."""
    how = becomes(card)
    if how is not None and how.kind == SHAPED:
        return ns.asked(card, cast("ConceptTree", _front_tree(card)), board)
    if how is None or not how.mana:
        return 0
    if (spent := bf.payments(_turning(card, how), board)) is not None:
        return how.mana * spent
    used = 0.0
    for cast_on, profile in bp.profiles(card, board):
        before = 0.0
        for turn, weight in profile:
            now = _standing(card, how, board, cast_on, turn)
            used += weight * max(0.0, now - before) * tapped_price_on(turn, "use")
            before = now
    return how.mana * used


def paid_again(card: dict, board: Board) -> float:
    """The mana a creature that goes back to its owner's hand each end step
    (``CreatureBody.goes_home``) asks after its first cast: its mana value on each later
    turn it attacks (``Board.attack_rate``; cast for nothing else, it is not there to
    block), at the price of a mana that had a use."""
    if not bp.card_body(card).goes_home:
        return 0
    return printed_value(card) * sum(
        weight * board.attack_rate * tapped_price_on(turn + 1, "use")
        for turn, weight in bp.weights(card, board)
    )


def _in_its_shape(card: dict, board: Board, got: bp.Presence) -> bp.Presence:
    """The card's body with what its other bodies bring (``new_shape``): added to the
    one it is printed with, or all of it where the card has none till then."""
    tree = cast("ConceptTree", _front_tree(card))
    points, chain = ns.points(card, tree, board), ns.bodies(card, tree)
    row = qp.row(ns.ROWS[chain[0][0].kind])
    marks = [
        *got.marks,
        str(row["mark"]),
        str(bp.body_presence_input()["meta"]["label"]),
    ]
    if bp.read_on(board) is not board:
        marks.append(bp.CARRIED_WORTH_MARK)
    return bp.Presence(
        value=got.value + points,
        status=str(row["status"]),
        kind=got.kind or bp.kind_of(chain[-1][1]),
        parts={
            **(got.parts or {}),
            bp.STATED: (got.parts or {}).get(bp.STATED, 0) + points,
        },
        sources={**(got.sources or {}), SOURCES[SHAPED]: points},
        marks=tuple(dict.fromkeys(marks)),
    )


def presence(card: dict, board: Board) -> bp.Presence:
    """The body of ``card``: what it becomes where this module reads it, else as
    ``back_face.presence`` reads it."""
    board = own_casts.for_its_stay(card, board)
    got = bf.presence(card, board)
    if got.value and (waited := cast_when.row_of(card)):
        # its cast waits for a turn its own text allows (``ways.as_cast``)
        status = str(qp.row(waited)["status"])
        got = replace(got, status=status, marks=(*got.marks, waited))
    how = becomes(card)
    if how is None:
        return got
    if how.unread and how.kind == COPY:
        return replace(got, unread=how.unread)
    if how.unread:
        return replace(got, marks=(*got.marks, how.unread))
    if how.kind == SHAPED:
        return _in_its_shape(card, board, got)
    row = qp.row(ROWS[how.kind])
    kind = got.kind
    if how.kind in (WOKEN, GROWN) or how.body is not None:
        points = (
            _woken(card, how, board)
            if how.kind in (WOKEN, GROWN) or how.body is None
            else bf.from_then_on(card, _turning(card, how), how.body, board)
            if how.kind == LAND
            else _for_good(card, how, how.body, board)
        )
        whole = got.value + points
        parts, sources = dict(got.parts or {}), dict(got.sources or {})
        kind = kind if how.body is None else bp.kind_of(how.body)
    else:
        whole = points = (
            _others(card, board)
            if how.kind == OTHERS_TURNS
            else _copied(card, how, board)
        )
        parts, sources = {}, {}
    parts[bp.STATED] = parts.get(bp.STATED, 0) + points
    sources[SOURCES[how.kind]] = points
    marks = [
        *got.marks,
        str(row["mark"]),
        str(bp.body_presence_input()["meta"]["label"]),
    ]
    if bp.read_on(board) is not board:
        marks.append(bp.CARRIED_WORTH_MARK)
    return bp.Presence(
        value=whole,
        status=str(row["status"]),
        kind=kind,
        parts=parts,
        sources=sources,
        marks=tuple(dict.fromkeys(marks)),
    )
