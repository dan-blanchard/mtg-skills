"""What is paid for an activated ability, and what has to be so."""

from __future__ import annotations

import re

from mtg_utils._xmage.java import (
    Node,
    Value,
    Wording,
    name_of,
)
from mtg_utils._xmage.pieces import (
    Condition,
    Cost,
    Filter,
    Kind,
    Unmapped,
    need,
    only,
    piece,
    use,
    wording,
)
from mtg_utils._xmage.pieces.targets import compared
from mtg_utils._xmage.pieces.values import (
    amount,
    filter_form,
    fixed,
    flag,
    mana_symbol,
)


def paid(value: Value) -> dict:
    """A cost as ours."""
    return use(value, Cost).form


@piece("ManaCostsImpl")
def mana(x: Node) -> Cost:
    """The one text that is no wording: the symbols of a mana cost."""
    if len(x.args) != 1 or not isinstance(x.args[0], str):
        raise Unmapped(f"mana cost {', '.join(map(name_of, x.args))}"[:60])
    return Cost({"type": "Mana", "cost": symbols_of(x.args[0])})


def symbols_of(text: str) -> dict:
    """ "{2}{R}" as phase writes the mana of a cost."""
    symbols = re.findall(r"\{([^{}]*)\}", text)
    if isinstance(text, Wording) or "".join(f"{{{s}}}" for s in symbols) != text:
        raise Unmapped(f"mana cost {text!r}"[:60])
    generic, shards = 0, []
    for symbol in symbols:
        if symbol.isdigit():
            generic += int(symbol)
        else:
            shards.append(mana_symbol(symbol))
    return {"type": "Cost", "generic": generic, "shards": shards}


@piece("GenericManaCost")
def generic_mana(x: Node) -> Cost:
    if len(x.args) != 1 or not isinstance(x.args[0], int):
        raise Unmapped(f"mana cost {', '.join(map(name_of, x.args))}"[:60])
    return Cost({"type": "Mana", "cost": {"type": "Cost", "generic": x.args[0]}})


@piece("TapSourceCost")
def tap_it(x: Node) -> Cost:
    only(x.args)
    return Cost({"type": "Tap"})


@piece("SacrificeSourceCost")
def sacrifice_it(x: Node) -> Cost:
    only(x.args)
    return Cost({"type": "Sacrifice", "target": {"type": "SelfRef"}, "count": 1})


@piece("PayLifeCost")
def pay_life(x: Node) -> Cost:
    (life,) = only(x.args, amount)
    return Cost({"type": "PayLife", "amount": need(x, life)})


@piece("SacrificeTargetCost")
def sacrifice(x: Node) -> Cost:
    """``([how many, ]filter)``. Nobody sacrifices what another player controls (CR
    701.21a), so XMage says it at times, and ours never."""
    numbers = [a for a in x.args if isinstance(a, int)]
    (which,) = only([a for a in x.args if a not in numbers], _filter)
    what = need(x, which, "filter")
    if len(numbers) > 1 or what.controller not in (None, "You"):
        raise Unmapped(f"{x.name} otherwise")
    what.controller = None
    count = numbers[0] if numbers else 1
    return Cost({"type": "Sacrifice", "target": filter_form(what), "count": count})


@piece("DiscardCardCost")
def discard(x: Node) -> Cost:
    """``([filter][, at random])``: one card."""
    filters = [a for a in x.args if name_of(a).startswith("Filter")]
    (which,) = only(filters, _filter)
    (at_random,) = only([a for a in x.args if a not in filters], flag)
    form = {"type": "Discard", "count": fixed(1), "random": bool(at_random)}
    return Cost(form | ({"filter": filter_form(which)} if which else {}))


def _filter(value: Value) -> Filter:
    return use(value, Filter)


# -- conditions ------------------------------------------------------------------------


#: A condition as an INSTRUCTION says it, which is the form its piece gives -> the same
#: as the head of a trigger and a static ability say it. One that is not here is said
#: alike in every place, but for a number that is asked (:func:`_asked_at`).
#: ``heads.placed`` reads this, behind the walk.
ELSEWHERE: dict[str, dict[Kind, dict]] = {
    "IsYourTurn": {
        "triggers": {"type": "DuringPlayersTurn", "player": {"type": "Controller"}},
        "static_abilities": {"type": "DuringYourTurn"},
    },
}


def condition_at(form: dict, place: Kind) -> dict:
    """A condition in the form of its place; "not", "and" and "or" hold others."""
    if form.get("type") in ("Not", "And", "Or"):
        inner = {
            key: condition_at(part, place)
            if isinstance(part, dict)
            else [condition_at(each, place) for each in part]
            for key, part in form.items()
            if key in ("condition", "conditions")
        }
        return form | inner
    if form.get("type") == "QuantityCheck" and place not in ("spell", "abilities"):
        return _asked_at(form, place)
    return ELSEWHERE.get(form.get("type", ""), {}).get(place, form)


def _asked_at(form: dict, place: Kind) -> dict:
    """A number that is asked, outside an instruction. Where it is only whether there IS
    such a permanent, a static ability and a trigger have each a word for that."""
    asked = form["lhs"]["qty"]
    how_many = (form["comparator"], form["rhs"])
    if asked["type"] == "ObjectCount":
        is_there = {"type": "IsPresent", "filter": asked["filter"]}
        who = asked["filter"].get("filters") or [asked["filter"]]
        yours = all(one.get("controller") == "You" for one in who)
        if place == "static_abilities" and how_many == SOME:
            return is_there
        if place == "static_abilities" and how_many == NONE:
            return {"type": "Not", "condition": is_there}
        if place == "triggers" and how_many == SOME and yours:
            return is_there | {"type": "ControlsType"}
    return form | {"type": "QuantityComparison"}


#: "One or more", and "none".
SOME = ("GE", fixed(1))
NONE = ("EQ", fixed(0))


def restriction(value: Value) -> dict:
    """A condition as the restriction on an activation that it makes. Not read: one
    that holds others, which phase writes as several."""
    form = use(value, Condition).form
    if form["type"] == "IsYourTurn":
        return {"type": "DuringYourTurn"}
    if form["type"] != "QuantityCheck":
        raise Unmapped(f"activation only: {name_of(value)}"[:60])
    asked = form | {"type": "QuantityComparison"}
    return {"type": "RequiresCondition", "data": {"condition": asked}}


NOT_YOUR_TURN = {"type": "Not", "condition": {"type": "IsYourTurn"}}


def as_it_happens(form: dict) -> dict:
    """A condition that is asked as the event happens and never again, as a field of
    the trigger: for whose turn it is phase has a word of its own. A draft's HOLE is
    passed through."""
    if "HOLE" in form:
        return {"condition": form}
    if form == NOT_YOUR_TURN:
        return {"constraint": {"type": "OnlyDuringOpponentsTurn"}}
    if form["type"] == "IsYourTurn":
        return {"constraint": {"type": "OnlyDuringYourTurn"}}
    return {"condition": {"type": "EventTime", "condition": form}}


@piece("MyTurnCondition")
def your_turn(x: Node) -> Condition:
    only(x.args)
    return Condition({"type": "IsYourTurn"})


@piece("PermanentsOnTheBattlefieldCondition")
def there_are(x: Node) -> Condition:
    """``(filter[, ComparisonType, number][, onlyControlled])``: yours, unless the last
    says no; made without a number, one or more."""
    args = [a for a in x.args if not wording(a)]
    only_yours = not args or name_of(args[-1]) != "false"
    rest = [a for a in args if name_of(a) not in ("true", "false")]
    (which,) = only(rest[:1], _filter)
    what = need(x, which, "filter")
    comparator, number = compared(x, rest[1:]) if rest[1:] else SOME
    if only_yours and what.controller not in (None, "You"):
        raise Unmapped(f"{x.name}: two controllers")
    what.controller = "You" if only_yours else what.controller
    counted = {"type": "ObjectCount", "filter": filter_form(what)}
    return Condition(
        {
            "type": "QuantityCheck",
            "lhs": {"type": "Ref", "qty": counted},
            "comparator": comparator,
            "rhs": number,
        }
    )


#: "N or more" the other way round is "N-1 or fewer".
OTHERWISE = {"GE": ("LE", -1), "LE": ("GE", 1)}


def turned(asked: dict) -> dict | None:
    """A number that is asked, asked the other way round; "one or more" is "none". None
    for what is no such thing, and for exactly a number."""
    number = (asked.get("rhs") or {}).get("value")
    if not asked.get("type", "").startswith("Quantity") or not isinstance(number, int):
        return None
    how_many = (asked["comparator"], asked["rhs"])
    if how_many in (SOME, NONE):
        comparator, rest = NONE if how_many == SOME else SOME
    elif asked["comparator"] in OTHERWISE:
        comparator, more = OTHERWISE[asked["comparator"]]
        rest = fixed(number + more)
    else:
        return None
    return asked | {"comparator": comparator, "rhs": rest}


def as_a_number(there: dict) -> dict:
    """ "There is such a permanent" as the number of them that is asked."""
    comparator, number = SOME
    count = {"type": "ObjectCount", "filter": there["filter"]}
    return {
        "type": "QuantityComparison",
        "lhs": {"type": "Ref", "qty": count},
        "comparator": comparator,
        "rhs": number,
    }


@piece("InvertCondition")
def not_so(x: Node) -> Condition:
    """``(condition[, text])``. A number that is asked is asked the other way round."""
    (asked,) = only(x.args, _condition)
    form = need(x, asked, "condition")
    if not form["type"].startswith("Quantity"):
        return Condition({"type": "Not", "condition": form})
    other = turned(form)
    if other is None:
        raise Unmapped(f"{x.name}: exactly {form['rhs'].get('value')}")
    return Condition(other)


def _condition(value: Value) -> dict:
    return use(value, Condition).form
