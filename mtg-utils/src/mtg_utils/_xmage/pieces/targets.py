"""Filters, what narrows them, and targets: which objects, and how many of them."""

from __future__ import annotations

from collections.abc import Sequence

from mtg_utils._xmage.java import (
    Node,
    Value,
    Wording,
    name_of,
)
from mtg_utils._xmage.pieces import (
    Filter,
    Pointer,
    Predicate,
    Target,
    Unmapped,
    need,
    node,
    only,
    piece,
    use,
)
from mtg_utils._xmage.pieces.values import (
    X,
    amount,
    card_type,
    constant,
    filter_form,
    fixed,
    keyword,
    titled,
    typed,
)

#: A filter class -> the kinds it asks for, and whose. Two kinds in a tuple: either.
FILTERS: dict[str, tuple[list | tuple, str | None]] = {
    "FilterArtifactOrEnchantmentPermanent": (("Artifact", "Enchantment"), None),
    "FilterArtifactPermanent": (["Artifact"], None),
    "FilterControlledArtifactPermanent": (["Artifact"], "You"),
    "FilterControlledCreaturePermanent": (["Creature"], "You"),
    "FilterControlledEnchantmentPermanent": (["Enchantment"], "You"),
    "FilterControlledLandPermanent": (["Land"], "You"),
    "FilterControlledPermanent": (["Permanent"], "You"),
    "FilterControlledPlaneswalkerPermanent": (["Planeswalker"], "You"),
    "FilterCreatureOrPlaneswalkerPermanent": (("Creature", "Planeswalker"), None),
    "FilterCreaturePermanent": (["Creature"], None),
    "FilterEnchantmentPermanent": (["Enchantment"], None),
    "FilterLandPermanent": (["Land"], None),
    "FilterNonlandPermanent": (["Permanent", {"Non": "Land"}], None),
    "FilterOpponentsCreaturePermanent": (["Creature"], "Opponent"),
    "FilterPermanent": (["Permanent"], None),
    "FilterPlaneswalkerPermanent": (["Planeswalker"], None),
    "FilterArtifactCard": (["Artifact"], None),
    "FilterCard": (["Card"], None),
    "FilterCreatureCard": (["Creature"], None),
    "FilterInstantOrSorceryCard": (("Instant", "Sorcery"), None),
    "FilterCreatureSpell": (["Creature"], None),
    "FilterLandCard": (["Land"], None),
    "FilterNonlandCard": (["Card", {"Non": "Land"}], None),
    "FilterPermanentCard": (["Permanent"], None),
    "FilterSpell": (["Card"], None),
}
#: Of these no card that both read shows one yet.
UNSEEN = frozenset(("FilterControlledPlaneswalkerPermanent",))
#: Who "controls" says it is (``TargetController``). "You don't control" is phase's
#: "an opponent controls", as its own records have it: the same without teammates alone
#: (CR 102.3).
CONTROLLERS = {"YOU": "You", "OPPONENT": "Opponent", "NOT_YOU": "Opponent"}
#: The zone of an object where a card names none (CR 109.2), which phase says at times:
#: "for each other Squirrel on the battlefield" (Squirrel Mob).
THERE = {"type": "InZone", "zone": "Battlefield"}
#: "As long as it's a creature", on the thing a static ability changes.
A_CREATURE = {
    "type": "RecipientMatchesFilter",
    "filter": typed(["Creature"], None, []),
}


#: "Up to one target", as the numbers of a target.
UP_TO_ONE = {"min": 0, "max": fixed(1)}


def either_of(filters: list[dict]) -> dict:
    """One kind or another, each a whole filter."""
    return {"type": "Or", "filters": filters}


# -- filters ---------------------------------------------------------------------------


def filtered(value: Value) -> dict:
    """An XMage filter as ours."""
    return filter_form(use(value, Filter))


def narrowed(x: Node, which: Filter) -> Filter:
    """A filter's class with the subtypes it is made with and what is added to it. A
    text among its arguments only names it."""
    for arg in x.args:
        if isinstance(arg, str):
            continue
        subtype = constant(arg, "SubType")
        if subtype is None:
            raise Unmapped(f"argument {name_of(node(arg))}"[:60])
        which.narrow(Predicate([{"Subtype": titled(subtype)}]))
    for _how, args in (call for call in x.calls if call[0] == "add"):
        for arg in args:
            if isinstance(arg, Node) and [how for how, _ in arg.calls] == ["or"]:
                _either(which, arg)
            else:
                which.narrow(predicate(arg))
    return which


def _of_a_class(name: str, kinds: list | tuple, controller: str | None) -> None:
    @piece(name, reads=("add",), unproven=name in UNSEEN)
    def read(x: Node) -> Filter:
        either = list(kinds) if isinstance(kinds, tuple) else []
        types = [] if either else list(kinds)
        cards = name.endswith("Card")
        return narrowed(x, Filter(types, controller, either=either, cards=cards))


for _name, (_kinds, _controller) in FILTERS.items():
    _of_a_class(_name, _kinds, _controller)


@piece("FilterAttackingCreature", reads=("add",))
def attacking_creature(x: Node) -> Filter:
    attacks: list[dict] = [{"type": "Attacking"}]
    return narrowed(x, Filter(["Creature"], properties=attacks))


# -- what narrows a filter -------------------------------------------------------------


def predicate(value: Value) -> Predicate:
    """What one predicate asks for: a constant of XMage's (``CardType.LAND``), "not"
    one, or a piece."""
    x = node(value)
    calls = [how for how, _args in x.calls]
    given = [arg for _how, args in x.calls for arg in args]
    who = constant(x, "TargetController")
    kind = _kind_of(x)
    above = constant(x, "SuperType")
    if kind:
        return Predicate([kind])
    if above and x.calls == [("getPredicate", [])]:
        supertype = {"type": "HasSupertype", "value": titled(above)}
        return Predicate(properties=[supertype])
    if who in CONTROLLERS and calls == ["getControllerPredicate"] and not given:
        return Predicate(controller=CONTROLLERS[who])
    if x.name == "Predicates" and calls == ["not"] and len(given) == 1:
        return _not(predicate(given[0]), name_of(given[0]))
    if calls:
        raise Unmapped(".".join([x.name, *calls]))
    return use(x, Predicate)


def _kind_of(x: Node) -> str | dict | None:
    """``CardType.X.getPredicate()`` or ``SubType.X.getPredicate()`` as phase writes
    it."""
    if x.calls != [("getPredicate", [])]:
        return None
    subtype = constant(x, "SubType")
    kind = constant(x, "CardType")
    if subtype:
        return {"Subtype": titled(subtype)}
    return card_type(kind) if kind else None


def _not(unwanted: Predicate, name: str) -> Predicate:
    """``Predicates.not(...)`` of a card type or a colour."""
    match unwanted:
        case Predicate([str(kind)], None, []):
            return Predicate([{"Non": kind}])
        case Predicate([], None, [{"type": "HasSupertype", "value": supertype}]):
            no = {"type": "NotSupertype", "value": supertype}
            return Predicate(properties=[no])
        case Predicate([], None, [{"type": "HasColor", "color": color}]):
            return Predicate(properties=[{"type": "NotColor", "color": color}])
    raise Unmapped(f"Predicates.not({name})")


def _either(which: Filter, x: Node) -> None:
    """``Predicates.or(...)`` of kinds alone, once."""
    kinds = [_kind_of(node(arg)) for arg in x.calls[0][1]]
    if x.name != "Predicates" or which.either or not all(kinds):
        raise Unmapped(f"{x.name}.or")
    which.either = [kind for kind in kinds if kind]


@piece("AnotherPredicate")
def another(x: Node) -> Predicate:
    only(x.args)
    return Predicate(properties=[{"type": "Another"}])


@piece("TappedPredicate.TAPPED")
def tapped(x: Node) -> Predicate:
    only(x.args)
    return Predicate(properties=[{"type": "Tapped"}])


@piece("TappedPredicate.UNTAPPED")
def untapped(x: Node) -> Predicate:
    only(x.args)
    return Predicate(properties=[{"type": "Untapped"}])


@piece("AttackingPredicate")
def attacking(x: Node) -> Predicate:
    only(x.args)
    return Predicate(properties=[{"type": "Attacking"}])


@piece("ColorPredicate")
def colored(x: Node) -> Predicate:
    (color,) = only(x.args, _color)
    return Predicate(properties=[{"type": "HasColor", "color": need(x, color)}])


def _color(value: Value) -> str:
    color = constant(value, "ObjectColor")
    if color is None:
        raise Unmapped(f"colour {name_of(value)}")
    return titled(color)


@piece("AbilityPredicate")
def with_keyword(x: Node) -> Predicate:
    (named,) = only(x.args, _keyword_class)
    return Predicate(properties=[{"type": "WithKeyword", "value": need(x, named)}])


#: XMage's way of comparing -> ours, and what ours adds to the number ("more than 3" is
#: printed "4 or greater").
COMPARISONS = {
    "MORE_THAN": ("GE", 1),
    "OR_GREATER": ("GE", 0),
    "FEWER_THAN": ("LE", -1),
    "OR_LESS": ("LE", 0),
    "EQUAL_TO": ("EQ", 0),
}


def compared(x: Node, args: Sequence[Value]) -> tuple[str, dict]:
    """``ComparisonType, number`` among the arguments of ``x``: ours, and the number."""
    how, number = (*args, None, None)[:2]
    comparison = constant(how, "ComparisonType") if isinstance(how, Node) else None
    if len(args) != 2 or comparison not in COMPARISONS or not isinstance(number, int):
        raise Unmapped(f"{x.name} otherwise")
    comparator, more = COMPARISONS[comparison]
    return comparator, fixed(number + more)


def _compared(x: Node, **with_what: str) -> Predicate:
    """``(ComparisonType, number)``."""
    comparator, number = compared(x, x.args)
    asked = {"comparator": comparator, "value": number}
    return Predicate(properties=[with_what | asked])


@piece("PowerPredicate")
def of_a_power(x: Node) -> Predicate:
    return _compared(x, type="PtComparison", stat="Power", scope="Current")


@piece("ManaValuePredicate")
def of_a_mana_value(x: Node) -> Predicate:
    return _compared(x, type="Cmc")


@piece("NamePredicate")
def named(x: Node) -> Predicate:
    """Its text is no wording: it is the name that is asked for."""
    name = x.args[0] if len(x.args) == 1 else None
    if not isinstance(name, str) or isinstance(name, Wording):
        raise Unmapped(f"{x.name} otherwise")
    return Predicate(properties=[{"type": "Named", "name": name}])


def _keyword_class(value: Value) -> str:
    return keyword(value, ".class")


# -- targets ---------------------------------------------------------------------------


def how_many(args: Sequence[Value]) -> dict | None:
    """The numbers of a target: none for one, one for exactly that many, two for the
    fewest and the most."""
    numbers = [a for a in args if isinstance(a, int)]
    if len(numbers) != len(args) or len(numbers) > 2:
        odd = [a for a in args if not isinstance(a, int)] or args[2:]
        raise Unmapped(f"argument {name_of(node(odd[0]))}"[:60])
    if set(numbers) <= {1}:
        return None
    return {"min": numbers[0], "max": fixed(numbers[-1])}


def _target(x: Node, default: dict) -> Target:
    """A target whose arguments are numbers and a filter in any order."""
    args = [a for a in x.args if not isinstance(a, str)]
    filters = [a for a in args if name_of(a).startswith("Filter")]
    numbers = [a for a in args if not name_of(a).startswith("Filter")]
    if len(filters) > 1:
        raise Unmapped(f"argument {name_of(filters[1])}")
    chosen = filtered(filters[0]) if filters else default
    return Target(chosen, how_many(numbers))


@piece("TargetCreaturePermanent")
def target_creature(x: Node) -> Target:
    return _target(x, typed(["Creature"], None, []))


@piece("TargetPermanent")
def target_permanent(x: Node) -> Target:
    return _target(x, typed(["Permanent"], None, []))


@piece("TargetAnyTarget")
def target_any(x: Node) -> Target:
    return Target({"type": "Any"}, how_many(x.args))


@piece("TargetControlledCreaturePermanent")
def target_own_creature(x: Node) -> Target:
    return _target(x, typed(["Creature"], "You", []))


@piece("TargetAttackingCreature")
def target_attacking(x: Node) -> Target:
    return Target(typed(["Creature"], None, [{"type": "Attacking"}]), how_many(x.args))


@piece("TargetNonlandPermanent")
def target_nonland(x: Node) -> Target:
    return Target(typed(["Permanent", {"Non": "Land"}], None, []), how_many(x.args))


@piece("TargetCreatureOrPlaneswalker")
def target_creature_or_planeswalker(x: Node) -> Target:
    either = Filter([], either=["Creature", "Planeswalker"])
    return Target(filter_form(either), how_many(x.args))


# -- players


PLAYER = {"type": "Player"}
OPPONENT = typed([], "Opponent", [])
#: A player an ability has chosen, where a later instruction of it names them again. The
#: number is phase's for the first such choice.
THAT_PLAYER = {"type": "DeclaredPlayer", "group": 2147483648}


#: "You and that player each ...".
YOU_AND_THAT_PLAYER = {
    "type": "AnyOf",
    "filters": [{"type": "Controller"}, {"type": "TargetPlayer"}],
}
#: The player an event was about ("deals combat damage to a player").
OF_THE_EVENT = {"type": "TriggeringPlayer"}
PLAYERS = (PLAYER, OPPONENT, THAT_PLAYER, OF_THE_EVENT)


@piece("TargetPlayer")
def target_player(x: Node) -> Target:
    return Target(PLAYER, how_many(x.args), again=THAT_PLAYER)


@piece("TargetOpponent")
def target_opponent(x: Node) -> Target:
    return Target(OPPONENT, how_many(x.args), again=THAT_PLAYER)


@piece("TargetPlayerOrPlaneswalker")
def target_player_or_planeswalker(x: Node) -> Target:
    either = [PLAYER, typed(["Planeswalker"], None, [])]
    return Target({"type": "Or", "filters": either}, how_many(x.args))


# -- cards and spells


def _in_zone(x: Node, zone: str, controller: str | None) -> Target:
    """A target that is a card in a zone: numbers, then a filter."""
    filters = [a for a in x.args if name_of(a).startswith("Filter")]
    numbers = [a for a in x.args if a not in filters]
    which = use(filters[0], Filter) if filters else Filter(["Card"])
    if len(filters) > 1 or (which.controller and controller):
        raise Unmapped(f"{x.name}: two filters")
    which.controller = controller or which.controller
    which.properties = [*which.properties, {"type": "InZone", "zone": zone}]
    return Target(filter_form(which), how_many(numbers))


def _parts(target: dict) -> list[dict]:
    """Each kind of an "or"; else the one filter."""
    return target.get("filters") or [target]


def whose(target: dict) -> str | None:
    """Whose the things are that a target may be, where it says so."""
    return _parts(target)[0].get("controller")


def zone_of(target: dict) -> str | None:
    """The zone a target's cards are in, where it names one: a card that moves from
    there says it as well."""
    asked = [one for part in _parts(target) for one in part.get("properties") or []]
    zones = [one["zone"] for one in asked if one.get("type") == "InZone"]
    return zones[0] if zones else None


@piece("FilterBasicCard", reads=("add",))
def basic_card(x: Node) -> Filter:
    """``(SubType)``: "a basic Plains card"."""
    basic = {"type": "HasSupertype", "value": "Basic"}
    return narrowed(x, Filter(["Card"], properties=[basic], cards=True))


#: XMage's "any number of".
ALL_THERE_ARE = "Integer.MAX_VALUE"


@piece("TargetCardInLibrary")
def card_in_library(x: Node) -> Target:
    """What is looked for. Nothing is targeted so: only a search reads this."""
    args = [2**31 - 1 if name_of(a) == ALL_THERE_ARE else a for a in x.args]
    return _target(Node(x.name, args), typed(["Card"], None, []))


@piece("TargetCardInYourGraveyard")
def target_in_your_graveyard(x: Node) -> Target:
    return _in_zone(x, "Graveyard", "You")


@piece("TargetCardInGraveyard")
def target_in_a_graveyard(x: Node) -> Target:
    return _in_zone(x, "Graveyard", None)


A_SPELL = {"type": "StackSpell"}


@piece("TargetSpell")
def target_spell(x: Node) -> Target:
    filters = [a for a in x.args if name_of(a).startswith("Filter")]
    which = use(filters[0], Filter) if filters else Filter(["Card"])
    which.types = [kind for kind in which.types if kind != "Card"]
    asked = filter_form(which)
    each = [
        {"type": "And", "filters": [A_SPELL, one]} if len(one) > 1 else A_SPELL
        for one in (asked["filters"] if which.either else [asked])
    ]
    spell = {"type": "Or", "filters": each} if which.either else each[0]
    return Target(spell, how_many([a for a in x.args if a not in filters]))


@piece("SecondTargetPointer")
def second_target(x: Node) -> Pointer:
    only(x.args)
    return Pointer(1)


# -- a number divided among targets


def _divided(x: Node, chosen: dict, numbers: list[Value]) -> Target:
    """``(amount)`` or ``(amount, fewest, most)``. Made with a number alone one of
    the targets has to be chosen where it is 3 or less, XMage's own default. A counted
    number is read only where it is the player's X: phase writes another one as fixed
    when the spell is cast."""
    counts = [n for n in numbers if isinstance(n, int)]
    if len(numbers) == len(counts) == 3:
        dealt, least, most = counts
        return Target(chosen, {"min": least, "max": fixed(most)}, dealt=fixed(dealt))
    if len(numbers) != 1:
        raise Unmapped(f"{x.name}: {len(numbers)} numbers")
    dealt = amount(numbers[0])
    if dealt["type"] == "Fixed":
        least = 0 if dealt["value"] > 3 else 1
    elif dealt == X:
        least = 0
    else:
        raise Unmapped(f"{x.name}: a counted number")
    return Target(chosen, {"min": least, "max": dealt}, dealt=dealt)


@piece("TargetAnyTargetAmount")
def any_divided(x: Node) -> Target:
    return _divided(x, {"type": "Any"}, x.args)


@piece("TargetCreaturePermanentAmount")
def creatures_divided(x: Node) -> Target:
    filters = [a for a in x.args if name_of(a).startswith("Filter")]
    (which,) = only(filters, filtered)
    chosen = which or typed(["Creature"], None, [])
    return _divided(x, chosen, [a for a in x.args if a not in filters])
