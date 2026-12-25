"""Conditions, read once and written for each layer (phase: ``oracle_nom/condition.rs``,
``parse_inner_condition``, the one authority its trigger, ability and static parsers
ask).

A condition is one of the kinds below, or several joined by "and" or by "or".
``lower`` writes it as a trigger's own condition (its intervening "if", CR 603.4), as
an instruction's or as a static ability's; where a layer of phase's cannot say it, the
whole sentence stays unread.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any, Literal

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import (
    PARENT,
    SELF,
    UNTOLD,
    Named,
    ParseContext,
)
from mtg_utils._card_ir.oracle.oracle_nom import (
    ANY_COUNTER_NOUN,
    ARTICLE,
    COLOR,
    NUMBER,
    SUBTYPE,
    bag,
    fixed,
    lit,
    map_opt,
    one_of,
    say,
    separated,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    HAS_WITH,
    ON_THEM,
    STATES_OF_ONE,
    Filter,
    already_named,
    another_than_it,
    counters,
    filters,
    joined,
    on_the_battlefield,
)

Layer = Literal["trigger", "instruction", "static"]


@dataclass(frozen=True)
class CountersOn:
    """From ``least`` to ``most`` counters of ``kind`` (``None``: of any) on ``who``;
    ``left``: on an object that is gone ("had")."""

    who: Named
    left: bool
    kind: str | None
    least: int
    most: int | None


@dataclass(frozen=True)
class Compare:
    """How many of something a player has or did, against a number. ``one``: said as
    "you control a <kind>", which phase's triggers write apart."""

    qty: dict
    comparator: str
    count: int
    one: dict | None = None


@dataclass(frozen=True)
class Is:
    """``who`` is of these types and in this state."""

    who: Named
    filter: dict
    denied: bool = False


@dataclass(frozen=True)
class Paid:
    """What the cost sacrificed is one of these."""

    filter: dict


@dataclass(frozen=True)
class YourTurn:
    yours: bool = True


@dataclass(frozen=True)
class YouDid:
    """ "If you do": the choice the instruction before gave was taken. ``at_once``:
    False for "when you do", a trigger of its own."""

    at_once: bool = True


@dataclass(frozen=True)
class Joined:
    """Several, all of them ("And") or any one ("Or")."""

    how: str
    of: tuple[Condition, ...]


Condition = CountersOn | Compare | Is | Paid | YourTurn | YouDid | Joined

# ── How many ─────────────────────────────────────────────────────────────────

#: The least and the most.
_AT_LEAST = say(NUMBER, "or more").map(lambda r: (r[0], None))
_HOW_MANY = comb.alt(
    _AT_LEAST,
    say(NUMBER, "or fewer").map(lambda r: (0, r[0])),
    say("fewer than", NUMBER).map(lambda r: (0, r[0] - 1)),
    say("exactly", NUMBER).map(lambda r: (r[0], r[0])),
    comb.value((0, 0), lit("no")),
    comb.value((1, None), ARTICLE),
)


def _compared(least: int, most: int | None) -> tuple[str, int]:
    if most is None:
        return "GE", least
    return ("LE" if least < most else "EQ"), most


# ── The kinds ────────────────────────────────────────────────────────────────

#: The verb: whether it asks the past, and whether it denies.
_HAS = one_of(
    {
        "has": (False, False),
        "had": (True, False),
        "doesn't have": (False, True),
        "didn't have": (True, True),
    }
)


def _counters_on(read: list) -> CountersOn | None:
    who, (left, denied), (least, most), kind, _on = read
    if denied:
        if most is not None:  # "doesn't have exactly two": two ranges, not one
            return None
        least, most = 0, least - 1
    return CountersOn(Named(who.node, who.kinds), left, kind, least, most)


def _counters(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<object> has <how many> <kind> counters on it``. The bare plural is one or
    more."""
    many = comb.alt(_HOW_MANY, comb.succeed((1, None)))
    said = say(already_named(ctx), _HAS, many, ANY_COUNTER_NOUN, ON_THEM)
    return map_opt(said, _counters_on)


#: Who cast, and whether the sentence denies it.
_WHO_CAST = one_of(
    {
        "you've cast": ("Controller", False),
        "you cast": ("Controller", False),
        "you haven't cast": ("Controller", True),
        "you didn't cast": ("Controller", True),
        "an opponent cast": ("Opponents", False),
        "an opponent has cast": ("Opponents", False),
    }
)
_SPELL_KIND = one_of(
    {
        **{t.lower(): (t,) for t in ("Creature", "Artifact", "Enchantment")},
        **{f"non{t.lower()}": ({"Non": t},) for t in ("Creature", "Artifact")},
        "instant or sorcery": ("Instant", "Sorcery"),
    }
)
_SPELL = comb.alt(lit("spells"), lit("spell"))
_HAND = {"type": "InZone", "zone": "Hand"}


def _cast(read: list) -> Compare | None:
    (scope, denied), (least, most), kinds, _spell, hand = read
    if most is not None or (denied and least != 1):
        return None
    if scope == "Opponents" and least != 1:
        return None  # one opponent's two spells, not two opponents' one each
    qty: dict = {"type": "SpellsCast", "scope": scope}
    props = [_HAND] if hand else []
    nodes = [
        {
            "type": "Typed",
            "type_filters": [kind] if kind else [],
            "controller": None,
            "properties": props,
        }
        for kind in kinds or (None,)
    ]
    if kinds or hand:
        one = len(nodes) == 1
        qty["filter"] = nodes[0] if one else {"type": "Or", "filters": nodes}
    return Compare(qty, "EQ" if denied else "GE", 0 if denied else least)


#: ``<player> cast <how many> <kind> spells [from your hand] this turn``.
_SPELLS_CAST = map_opt(
    say(
        _WHO_CAST,
        _HOW_MANY,
        comb.opt(_SPELL_KIND),
        _SPELL,
        comb.opt(lit("from your hand")),
        "this turn",
    ),
    _cast,
)


def _controls(ctx: ParseContext) -> comb.Parser[Condition]:
    """``you control <how many> <kind>``."""
    how = comb.alt(_HOW_MANY, comb.value("another", lit("another")))

    def go(s: str) -> tuple[Condition, str] | None:
        read = say("you control", how).run(s)
        if read is None or read[1][:1] != " ":
            return None
        (many,), rest = read
        other = another_than_it(ctx) if many == "another" else ()
        if other is None:
            return None
        found = filters(ctx, other=other).run(rest[1:])
        if found is None:
            return None
        (kinds, joints), rest = found
        if " and " in joints or any(f.controller for f in kinds):
            return None
        yours = [replace(f, controller="You") for f in kinds]
        here = on_the_battlefield(yours)
        single = many in ("another", (1, None))
        comparator, count = ("GE", 1) if single else _compared(*many)
        qty = {"type": "ObjectCount", "filter": here}
        return Compare(qty, comparator, count, here if single else None), rest

    return comb.Parser(go)


#: ``you have <how many> cards in hand``, ``you have N or more life``.
_HOLDING = say(
    "you have", _HOW_MANY, one_of(bag(("cards in hand", "card in hand"), "HandSize"))
).map(lambda r: Compare(_of_yours(r[1]), *_compared(*r[0])))
_LIFE = say("you have", say(NUMBER, "or more").map(lambda r: r[0]), lit("life")).map(
    lambda r: Compare(_of_yours("LifeTotal"), "GE", r[0])
)


def _of_yours(kind: str) -> dict:
    return {"type": kind, "player": {"type": "Controller"}}


_STATE = one_of(STATES_OF_ONE)


def _is(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<object> is <state>``, ``has flying``, ``has power 4 or greater``."""

    def made(read: list) -> Condition:
        who, denied, state = read
        node = {
            "type": "Typed",
            "type_filters": [],
            "controller": None,
            "properties": [state],
        }
        return Is(Named(who.node, who.kinds), node, denied)

    def with_it(read: list) -> Condition:
        who, prop = read
        return made([who, False, prop])

    has = say(already_named(ctx), "has", HAS_WITH).map(with_it)
    be = one_of({"is": False, "isn't": True})
    it_is = map_opt(
        say(one_of({"it's": False, "it isn't": True}), _STATE),
        lambda r: _of_it(ctx, r),
    )
    return comb.alt(it_is.map(made), say(already_named(ctx), be, _STATE).map(made), has)


def _of_a_kind(ctx: ParseContext) -> comb.Parser[Condition]:
    """ "enchanted creature is a Wolf or Werewolf", "enchanted creature is red"."""
    a_kind = say(ARTICLE, separated(SUBTYPE, " or ")).map(
        lambda read: [Filter(({"Subtype": name},)) for name in read[1][0]]
    )
    a_color = COLOR.map(
        lambda color: [Filter((), None, ({"type": "HasColor", "color": color},))]
    )

    def made(read: list) -> Condition | None:
        who, found = read
        if not who.bearer:
            return None
        each = [Is(Named(who.node, who.kinds), one.node()) for one in found]
        return each[0] if len(each) == 1 else Joined("Or", tuple(each))

    return map_opt(say(already_named(ctx), "is", comb.alt(a_kind, a_color)), made)


def _of_it(ctx: ParseContext, read: list) -> list | None:
    named = ctx.it()
    return [named, *read] if named else None


def _paid(ctx: ParseContext) -> comb.Parser[Condition]:
    """``a <kind> was sacrificed [this way]``: said of what the cost gave up, so only
    where the cost did ("this turn" is another question, and is left over)."""

    def go(s: str) -> tuple[Condition, str] | None:
        said = comb.alt(ARTICLE, lit("the")).run(s)
        if not ctx.sacrificed or said is None or said[1][:1] != " ":
            return None
        found = filters(ctx).run(said[1][1:])
        if found is None:
            return None
        (kinds, _joints), rest = found
        behind = say("was sacrificed", comb.opt(lit("this way"))).run(rest[1:])
        return (Paid(joined(kinds)), behind[1]) if behind else None

    return comb.Parser(go)


_TURN = one_of(
    {"it's your turn": YourTurn(), "it's not your turn": YourTurn(yours=False)}
)
_DID = comb.value(YouDid(), lit("you do"))

#: One condition: a new one is an arm here.
KINDS: tuple[Callable[[ParseContext], comb.Parser[Any]], ...] = (
    _counters,
    lambda _ctx: _SPELLS_CAST,
    _controls,
    lambda _ctx: _HOLDING,
    lambda _ctx: _LIFE,
    lambda _ctx: _TURN,
    lambda _ctx: _DID,
    _paid,
    _is,
    _of_a_kind,
)


def condition(ctx: ParseContext) -> comb.Parser[Condition]:
    """One condition, or several joined by one word."""
    one = comb.alt(*(kind(ctx) for kind in KINDS))

    def join(read: tuple[list[Condition], list[str]]) -> Condition | None:
        of, said = read
        if not said:
            return of[0]
        if len(set(said)) > 1:
            return None  # "A and B or C": which binds first is not said
        return Joined("And" if said[0] == " and " else "Or", tuple(of))

    return map_opt(separated(one, " and ", " or "), join)


def spoken_of(read: Condition) -> Named | None:
    """The object a condition spoke of, which "it" may name behind it. One it asks for
    and does not name ("if you control a creature") is ``UNTOLD``: "it" may be that one,
    and phase has no node for it."""
    match read:
        case Joined(_how, of):
            named = [n for c in of if (n := spoken_of(c)) is not None]
            alike = all(n == named[0] for n in named)
            return (named[0] if alike else UNTOLD) if named else None
        case CountersOn() | Is():
            return read.who
        case Compare(count=1) | Paid():
            return UNTOLD
    return None


# ── A condition as each layer of phase's tree writes it ──────────────────────


def _held(kind: str | None) -> dict:
    return {"type": "OfType", "data": kind} if kind else {"type": "Any"}


def _not(node: dict, *, denied: bool) -> dict:
    return {"type": "Not", "condition": node} if denied else node


def _compare(read: Compare, layer: Layer) -> dict:
    if read.one and layer == "trigger":
        return {"type": "ControlsType", "filter": read.one}
    return {
        "type": "QuantityCheck" if layer == "instruction" else "QuantityComparison",
        "lhs": {"type": "Ref", "qty": read.qty},
        "comparator": read.comparator,
        "rhs": fixed(read.count),
    }


def _on_the_card(read: CountersOn) -> dict | None:
    """Counters on the card itself, asked by its trigger or its static ability."""
    if read.who.node != SELF or read.left:
        return None
    bounds = {"minimum": read.least, "maximum": read.most}
    if read.most is None:
        del bounds["maximum"]
    return {"type": "HasCounters", "counters": _held(read.kind), **bounds}


def _had(read: CountersOn, ctx: ParseContext) -> dict | None:
    """Counters the event's own object had as it left (phase holds no NUMBER of them,
    so "had two or more" is not said)."""
    if read.who != ctx.event or (read.least, read.most) not in ((1, None), (0, 0)):
        return None
    had = {"type": "HadCounters", "counter_type": read.kind}
    return _not(had, denied=read.most == 0)


def _by_an_instruction(read: CountersOn) -> dict | None:
    """Counters on the card, or on the object chosen before."""
    if read.left:
        return None
    comparator, bound = _compared(read.least, read.most)
    if read.who.node == PARENT and "creature" in read.who.kinds:
        chosen = {
            "type": "Typed",
            "type_filters": ["Creature"],
            "controller": None,
            "properties": [counters(bound, comparator, read.kind)],
        }
        return {"type": "TargetMatchesFilter", "filter": chosen, "use_lki": False}
    if read.who.node != SELF:
        return None
    qty: dict = {"type": "CountersOn", "scope": {"type": "Source"}}
    if read.kind:
        qty["counter_type"] = read.kind
    return _compare(Compare(qty, comparator, bound), "instruction")


def _state(read: Is, layer: Layer) -> dict | None:
    if read.who.node == PARENT and layer == "instruction":
        matched = {"type": "TargetMatchesFilter", "filter": read.filter}
        return _not({**matched, "use_lki": False}, denied=read.denied)
    if read.who.bearer and layer == "trigger" and not read.denied:
        both = ("type_filters", "properties")
        held = {name: [*read.who.node[name], *read.filter[name]] for name in both}
        return {"type": "ControlsType", "filter": {**read.who.node, **held}}
    if read.who.node != SELF:
        return None
    state = read.filter["properties"][0]["type"]
    if state in ("Tapped", "Untapped"):
        return _not(
            {"type": "SourceIsTapped"}, denied=read.denied != (state == "Untapped")
        )
    return _not(
        {"type": "SourceMatchesFilter", "filter": read.filter}, denied=read.denied
    )


def _turn(read: YourTurn, layer: Layer) -> dict:
    node = {
        "trigger": {"type": "DuringPlayersTurn", "player": {"type": "Controller"}},
        "instruction": {"type": "IsYourTurn"},
        "static": {"type": "DuringYourTurn"},
    }[layer]
    return _not(node, denied=not read.yours)


def lower(read: Condition, layer: Layer, ctx: ParseContext) -> dict | None:
    """``read`` as ``layer`` of phase's tree writes it, ``None`` where it cannot."""
    match read:
        case Joined(how, of):
            nodes = [lower(c, layer, ctx) for c in of]
            return None if None in nodes else {"type": how, "conditions": nodes}
        case Compare():
            return _compare(read, layer)
        case YourTurn():
            return _turn(read, layer)
        case YouDid():
            signal = {"type": "EffectOutcome", "signal": "OptionalEffectPerformed"}
            signal = signal if read.at_once else {"type": "WhenYouDo"}
            return signal if layer == "instruction" else None
        case Is():
            return _state(read, layer)
        case Paid():
            paid = {"type": "CostPaidObjectMatchesFilter", "filter": read.filter}
            return paid if layer == "instruction" else None
        case CountersOn(left=True) if layer == "trigger":
            return _had(read, ctx)
        case CountersOn() if layer == "instruction":
            return _by_an_instruction(read)
        case CountersOn():
            return _on_the_card(read)
