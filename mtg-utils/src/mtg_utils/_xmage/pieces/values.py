"""The arguments of XMage's pieces: numbers, fixed and counted, flags, and its
enumerations, one closed function each. A constant in no table is :class:`Unmapped`."""

from __future__ import annotations

import re

from mtg_utils._xmage.java import (
    Node,
    Value,
    name_of,
)
from mtg_utils._xmage.pieces import (
    ANY_KIND,
    Amount,
    Filter,
    Unmapped,
    need,
    node,
    only,
    piece,
    plain,
    use,
)

DURATIONS = {"Duration.EndOfTurn": "UntilEndOfTurn"}
CARD_TYPES = {
    "ARTIFACT": "Artifact",
    "BATTLE": "Battle",
    "CREATURE": "Creature",
    "ENCHANTMENT": "Enchantment",
    "INSTANT": "Instant",
    "LAND": "Land",
    "PLANESWALKER": "Planeswalker",
    "SORCERY": "Sorcery",
}
#: The keywords a token or a filter may name: no number and no cost goes with them.
KEYWORDS = {
    f"{name}Ability": name
    for name in (
        "Banding",
        "Deathtouch",
        "Defender",
        "DoubleStrike",
        "Fear",
        "FirstStrike",
        "Flanking",
        "Flash",
        "Flying",
        "Haste",
        "Hexproof",
        "Horsemanship",
        "Indestructible",
        "Infect",
        "Intimidate",
        "Lifelink",
        "Melee",
        "Menace",
        "Myriad",
        "Persist",
        "Prowess",
        "Reach",
        "Shadow",
        "Shroud",
        "Skulk",
        "Trample",
        "Undying",
        "Vigilance",
        "Wither",
    )
}
MANA = {"W": "White", "U": "Blue", "B": "Black", "R": "Red", "G": "Green"}
#: A symbol no colour is in.
OTHER_MANA = {"C": "Colorless", "S": "Snow", "X": "X"}
#: The two counters phase has a name of its own for; it writes the others as printed.
COUNTERS = {"P1P1": "P1P1", "M1M1": "M1M1"}


#: The X a player chose. This form is the one a piece gives; ``heads.placed`` puts in
#: another where the place asks for it.
X = {"type": "Ref", "qty": {"type": "Variable", "name": "X"}}
#: The same on the permanent that was cast for it, and in what holds of a permanent.
X_PAID = {"type": "Ref", "qty": {"type": "CostXPaid"}}


def fixed(value: int) -> dict:
    return {"type": "Fixed", "value": value}


def amount(value: Value) -> dict:
    """A number as an instruction holds it, fixed or counted."""
    return fixed(value) if isinstance(value, int) else use(value, Amount).form


def size(value: Value) -> dict:
    """The same as a power or a toughness holds it."""
    form = amount(value)
    return form if form["type"] == "Fixed" else {"type": "Quantity", "value": form}


def sized(form: dict) -> dict:
    """A counted size of an instruction: a player's X has a word of its own there."""
    if form == {"type": "Quantity", "value": X}:
        return {"type": "Variable", "value": "X"}
    if form == {"type": "Quantity", "value": times(-1, X)}:
        return {"type": "Variable", "value": "-X"}
    return form


def times(factor: int, form: dict) -> dict:
    return {"type": "Multiply", "factor": factor, "inner": form}


def typed(types: list, controller: str | None, properties: list[dict]) -> dict:
    """A filter of ours, with what it says and no more."""
    parts = {
        "type": "Typed",
        "type_filters": types,
        "controller": controller,
        "properties": properties,
    }
    return {key: part for key, part in parts.items() if part}


def filter_form(which: Filter) -> dict:
    """One kind or the other is phase's ``Or`` of whole filters."""
    if not which.either:
        return typed(which.types, which.controller, which.properties)
    types = [kind for kind in which.types if kind not in ANY_KIND]
    each = [
        typed([*types, kind], which.controller, which.properties)
        for kind in which.either
    ]
    return {"type": "Or", "filters": each}


@piece("PermanentsOnBattlefieldCount")
def permanents(x: Node) -> Amount:
    """How many there are, each counted ``each`` times over."""
    (which,) = only(x.args[:1], _filter)
    (each,) = only(x.args[1:], _times)
    form = {
        "type": "Ref",
        "qty": {"type": "ObjectCount", "filter": filter_form(need(x, which))},
    }
    return Amount(form if (each or 1) == 1 else times(each or 1, form))


def counted(quantity: dict) -> Amount:
    return Amount({"type": "Ref", "qty": quantity})


@piece("SourcePermanentPowerValue.NOT_NEGATIVE")
def its_power(x: Node) -> Amount:
    only(x.args)
    return counted({"type": "Power", "scope": {"type": "Source"}})


#: The number of cards in your hand, and how phase says "for each card in your hand".
HAND = {"type": "HandSize", "player": {"type": "Controller"}}
EACH_IN_HAND = {"type": "ZoneCardCount", "zone": "Hand", "scope": "Controller"}


def _hand(x: Node) -> Amount:
    only(x.args)
    return counted(HAND)


for _all_cards in ("ANY", "ANY_SINGULAR"):
    piece(f"CardsInControllerHandCount.{_all_cards}")(_hand)


@piece("ControllerGainedLifeCount")
def life_gained(x: Node) -> Amount:
    only(x.args)
    return counted({"type": "LifeGained", "basis": {"type": "Controller"}})


@piece("SignInversionDynamicValue")
def less(x: Node) -> Amount:
    (form,) = only(x.args, amount)
    return Amount(times(-1, need(x, form)))


@piece("MultipliedValue")
def multiplied(x: Node) -> Amount:
    (form,) = only(x.args[:1], amount)
    (factor,) = only(x.args[1:], _times)
    return Amount(times(need(x, factor), need(x, form)))


@piece("GetXValue")
def the_x(x: Node) -> Amount:
    only(x.args)
    return Amount(X)


def _filter(value: Value) -> Filter:
    return use(value, Filter)


def _times(value: Value) -> int:
    if name_of(value) == "null":
        return 1
    if isinstance(value, int):
        return value
    raise Unmapped(f"argument {name_of(value)}"[:60])


def flag(value: Value) -> bool:
    if name_of(value) in ("true", "false"):
        return name_of(value) == "true"
    raise Unmapped(f"flag {name_of(node(value))}"[:60])


def duration(value: Value) -> str:
    if name_of(value) in DURATIONS:
        return DURATIONS[name_of(value)]
    raise Unmapped(name_of(node(value)))


def constant(value: Value, enum: str) -> str | None:
    """``SubType.DWARF`` -> ``DWARF`` for the enumeration ``SubType``, else None."""
    owner, _, name = name_of(value).partition(".")
    return name if owner == enum and name and "." not in name else None


def titled(name: str) -> str:
    """``ASSEMBLY_WORKER`` -> ``Assembly Worker``."""
    return " ".join(word.capitalize() for word in name.split("_"))


def mana_symbol(symbol: str) -> str:
    """``W/U`` is ``WhiteBlue``, ``2/R`` ``TwoRed``, ``G/P`` ``PhyrexianGreen``."""
    first, _, second = symbol.partition("/")
    names = MANA | {"2": "Two"}
    if symbol in MANA | OTHER_MANA:
        return (MANA | OTHER_MANA)[symbol]
    if first in MANA and second == "P":
        return f"Phyrexian{MANA[first]}"
    if first in names and second in MANA:
        return names[first] + MANA[second]
    raise Unmapped(f"mana symbol {{{symbol}}}")


def card_type(name: str) -> str:
    if name not in CARD_TYPES:
        raise Unmapped(f"CardType.{name}")
    return CARD_TYPES[name]


def counter(value: Value) -> tuple[str, dict]:
    """``CounterType.P1P1.createInstance(2)``: the kind, and how many."""
    x = node(value)
    kind = constant(x, "CounterType")
    if not kind or [name for name, _args in x.calls] != ["createInstance"]:
        raise Unmapped(f"counter {x.name}"[:60])
    args = x.calls[0][1]
    if len(args) > 1:
        raise Unmapped(f"argument {name_of(args[1])}"[:60])
    return counter_name(kind), amount(args[0]) if args else fixed(1)


def counter_name(kind: str) -> str:
    size = re.fullmatch(r"([PM])(\d)([PM])(\d)", kind)
    if kind in COUNTERS:
        return COUNTERS[kind]
    if size:
        signs = {"P": "+", "M": "-"}
        return f"{signs[size[1]]}{size[2]}/{signs[size[3]]}{size[4]}"
    return kind.lower().replace("_", " ")


def keyword(value: Value, suffix: str = "") -> str:
    """The name of a bare keyword ability (``FlyingAbility``,
    ``FlyingAbility.class``)."""
    x = node(value)
    plain(x)
    name = x.name.removesuffix(suffix)
    if name not in KEYWORDS or x.args:
        raise Unmapped(x.name)
    return KEYWORDS[name]
