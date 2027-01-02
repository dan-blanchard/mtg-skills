"""What makes an ability happen: a trigger's event, an activation, or nothing."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from mtg_utils._xmage.java import (
    Node,
    Value,
    name_of,
)
from mtg_utils._xmage.ours import ROMAN
from mtg_utils._xmage.pieces import (
    Condition,
    Effect,
    Filter,
    Head,
    Kind,
    Target,
    Unmapped,
    node,
    only,
    piece,
    use,
)
from mtg_utils._xmage.pieces.costs import condition_at, paid, restriction, symbols_of
from mtg_utils._xmage.pieces.effects import THE_TARGET as IT
from mtg_utils._xmage.pieces.effects import by_target
from mtg_utils._xmage.pieces.targets import PLAYER, filtered
from mtg_utils._xmage.pieces.values import (
    MANA,
    X_PAID,
    X,
    constant,
    filter_form,
    fixed,
    flag,
    sized,
    typed,
)

#: The calls on an ability that the walk over it takes up (``record.py``).
ADDS = (
    "addEffect",
    "addMode",
    "addTarget",
    "getModes",
    "setMaxModes",
    "setMinModes",
)
#: And on a trigger: what has to be so when it happens, and again when it resolves.
ON_A_TRIGGER = (
    *ADDS,
    "withInterveningIf",
    "withTriggerCondition",
    "setTriggersLimitEachTurn",
)
#: What one trigger of an "or" may not say for itself: only its event is read.
NOT_INSIDE = (*ADDS, "withInterveningIf", "withTriggerCondition")
ITSELF = {"type": "SelfRef"}
PUMPS = ("Pump", "PumpAll")
#: XMage's list of several effects in one argument.
ALL = "Effects"


# -- the form by the place -------------------------------------------------------------


def placed(kind: Kind, head: dict, links: list[dict]) -> tuple[dict, list[dict]]:
    """An ability with what phase says otherwise by the PLACE in that place's form. This
    is the one step that knows where a thing stands: a piece gives the form an
    instruction of a spell has, and is not told (``docs/xmage-kit.md``, "The form by the
    place")."""
    about = head.get("valid_card")
    enters = head.get("destination") == "Battlefield" and about == ITSELF
    was_cast_for = kind == "replacements" or (enters and not any(map(_pays_x, links)))
    x = X_PAID if was_cast_for else X
    return _placed(head, kind, x), [_placed(link, "spell", x) for link in links]


def _pays_x(link: dict) -> bool:
    """Whether an instruction asks for a payment with an X of its own."""
    cost = link["effect"].get("cost") if link["effect"].get("type") == "PayCost" else {}
    return "X" in (cost or {}).get("cost", {}).get("shards", [])


def _placed(form: dict, place: Kind, x: dict) -> dict:
    """``place``: the list whose way of saying a condition is asked for, "spell" in
    every instruction. ``x``: how the X of the card's cost is said here. What a filter
    compares with it is said in one way everywhere."""
    if form == X:
        return x
    out = {}
    for key, part in form.items():
        where, how = place, x
        if key in ("static_abilities", "statics", "modifications"):
            where, how = "static_abilities", X_PAID
        elif key == "triggers":
            where = "triggers"
        elif key == "execute":
            where = "spell"
        elif key == "properties":
            how = X
        said = part
        if isinstance(part, dict):
            said = _placed(part, where, how)
            if key == "condition":
                said = condition_at(said, place)
            elif key in ("power", "toughness") and form.get("type") in PUMPS:
                said = sized(said)
        elif isinstance(part, list):
            said = [
                _placed(one, where, how) if isinstance(one, dict) else one
                for one in part
            ]
        out[key] = said
    return by_target(out)


def effect_first(x: Node, *others: Callable[[Value], Any]) -> tuple[Value, list]:
    """An ability's arguments: its effect, then the rest by their kinds."""
    given = [a for a in x.args if not isinstance(a, str)]
    if not given:
        raise Unmapped(f"{x.name} without an effect")
    return given[0], only(given[1:], *others)


def _trigger(
    x: Node,
    effect: Value | Effect,
    event: dict,
    *,
    may: bool | None = None,
    zone: str = "Battlefield",
    handed: str = "",
) -> Head:
    """A trigger: its ``event``, "you may", the zone it is looked for in, and by
    ``handed`` what the event hands to its effects as their target. With it the one
    limit that is a call on it."""
    fields = event | {"trigger_zones": [zone], "optional": may}
    _limited(x, fields)
    given = Target({"type": handed}, again={"type": handed}) if handed else None
    return Head("triggers", [effect], fields, handed=given)


def _limited(x: Node, fields: dict) -> None:
    """The one limit that is a call on a trigger."""
    for how, args in x.calls:
        if how == "setTriggersLimitEachTurn":
            if args != [1]:
                raise Unmapped(f"{x.name}.{how} otherwise")
            _once(x, fields)


def _once(x: Node, fields: dict) -> None:
    """ "This ability triggers only once each turn"."""
    if fields.get("constraint"):
        raise Unmapped(f"{x.name}: two constraints")
    fields["constraint"] = {"type": "OncePerTurn"}


#: The zones a trigger is looked for in, where XMage's head says one.
ZONES = {
    "BATTLEFIELD": "Battlefield",
    "COMMAND": "Command",
    "GRAVEYARD": "Graveyard",
}


def _in_a_zone(x: Node) -> tuple[str, Node]:
    """The zone a trigger is made with, and the trigger without it."""
    zones = [a for a in x.args if name_of(a).startswith("Zone.")]
    if not zones:
        return "Battlefield", x
    zone = constant(zones[0], "Zone")
    if len(zones) > 1 or zone not in ZONES:
        raise Unmapped(f"{x.name} in {name_of(zones[-1])}")
    return ZONES[zone], _but(x, zones)


def _but(x: Node, read: list[Value]) -> Node:
    """An ability without the arguments that were read already."""
    rest = x.copy()
    rest.args = [a for a in x.args if not any(a is one for one in read)]
    return rest


#: What XMage's event hands over -> phase's word for it, where it is an object.
POINTERS = {
    "NONE": "",
    "CARD": "TriggeringSource",
    "PERMANENT": "TriggeringSource",
    "SPELL": "TriggeringSource",
}


def _hands_over(value: Value) -> str:
    """``SetTargetPointer.SPELL``, or a flag: the one thing the event is about."""
    if name_of(value) in ("true", "false"):
        return "TriggeringSource" if flag(value) else ""
    name = constant(value, "SetTargetPointer")
    if name == "PLAYER":
        return "TriggeringPlayer"
    if name not in POINTERS:
        raise Unmapped(f"argument {name_of(value)}"[:60])
    return POINTERS[name]


def _its_own_event(x: Node, **event: str) -> Head:
    """A trigger about the permanent itself; the flag is "you may"."""
    first, (may,) = effect_first(x, flag)
    return _trigger(x, first, event | {"valid_card": ITSELF}, may=may)


@piece("EntersBattlefieldTriggeredAbility", reads=ON_A_TRIGGER)
def enters(x: Node) -> Head:
    return _its_own_event(x, mode="ChangesZone", destination="Battlefield")


@piece("AttacksTriggeredAbility", reads=ON_A_TRIGGER)
def attacks(x: Node) -> Head:
    return _its_own_event(x, mode="Attacks")


#: Whose step -> the constraint on a trigger at its beginning. "Each player's" has none.
WHOSE_STEP = {
    "YOU": {"type": "OnlyDuringYourTurn"},
    "OPPONENT": {"type": "OnlyDuringOpponentsTurn"},
    "ANY": None,
    "EACH_PLAYER": None,
    "NEXT": None,
}


def _whose_step(value: Value) -> str:
    who = constant(value, "TargetController")
    if who not in WHOSE_STEP:
        raise Unmapped(f"the step of {name_of(value)}"[:60])
    return who


def _at_a_step(x: Node, phase: str) -> Head:
    """``([zone, ][whose, ]effect[, "you may"[, condition]])``: yours where nobody is
    named."""
    zone, x = _in_a_zone(x)
    named = [a for a in x.args if name_of(a).startswith("TargetController.")]
    (who,) = only(named, _whose_step)
    bare = _but(x, named)
    first, (may, condition) = effect_first(bare, flag, _condition_or_none)
    event = {"mode": "Phase", "phase": phase, "constraint": WHOSE_STEP[who or "YOU"]}
    return _trigger(x, first, event | {"condition": condition}, may=may, zone=zone)


def _condition_or_none(value: Value) -> dict | None:
    return None if name_of(value) == "null" else use(value, Condition).form


@piece("BeginningOfEndStepTriggeredAbility", reads=ON_A_TRIGGER)
def at_end(x: Node) -> Head:
    return _at_a_step(x, "End")


@piece("BeginningOfCombatTriggeredAbility", reads=ON_A_TRIGGER)
def at_combat(x: Node) -> Head:
    return _at_a_step(x, "BeginCombat")


@piece("DealsCombatDamageToAPlayerTriggeredAbility", reads=ON_A_TRIGGER)
def hits_a_player(x: Node) -> Head:
    """``(effect[, "you may"[, whether that player is handed over]])``."""
    first, (may, that_player) = effect_first(x, flag, flag)
    event = {
        "mode": "DamageDone",
        "damage_kind": "CombatOnly",
        "valid_source": ITSELF,
        "valid_target": PLAYER,
    }
    handed = "TriggeringPlayer" if that_player else ""
    return _trigger(x, first, event, may=may, handed=handed)


def _unsaid(which: dict) -> dict:
    """A filter without "card" and "permanent", which phase does not say of what an
    event is about; of any spell at all nothing is left."""
    if which["type"] == "Or":
        return which | {"filters": [_unsaid(one) for one in which["filters"]]}
    kinds = [kind for kind in which.get("type_filters", []) if kind != "Card"]
    left = typed(kinds, which.get("controller"), which.get("properties", []))
    return left if len(left) > 1 else {}


@piece("SpellCastControllerTriggeredAbility", reads=ON_A_TRIGGER)
def you_cast(x: Node) -> Head:
    """``([zone, ]effect[, filter], "you may"[, what is handed over])``."""
    zone, x = _in_a_zone(x)
    filters = [a for a in x.args[1:] if name_of(a).startswith("Filter")]
    bare = _but(x, filters)
    first, (may, handed) = effect_first(bare, flag, _hands_over)
    (spell,) = only(filters, filtered)
    event = {
        "mode": "SpellCast",
        "valid_card": _unsaid(spell) if spell else None,
        "valid_target": {"type": "Controller"},
    }
    return _trigger(x, first, event, may=may, zone=zone, handed=handed or "")


@piece("DiesCreatureTriggeredAbility", reads=ON_A_TRIGGER)
def a_creature_dies(x: Node) -> Head:
    """``([zone, ]effect[, "you may"][, "another" or a filter][, what is handed
    over])``: any creature where no filter is given."""
    zone, x = _in_a_zone(x)
    filters = [a for a in x.args[1:] if name_of(a).startswith("Filter")]
    bare = _but(x, filters)
    if len(bare.args) == 2 and constant(bare.args[1], "SetTargetPointer"):
        first, (handed,) = effect_first(bare, _hands_over)
        may = another = None
    elif filters:
        first, (may, handed) = effect_first(bare, flag, _hands_over)
        another = None
    else:
        first, (may, another, handed) = effect_first(bare, flag, flag, _hands_over)
    (who,) = only(filters, filtered)
    others = [{"type": "Another"}] if another else []
    event = {
        "mode": "ChangesZone",
        "valid_card": who or typed(["Creature"], None, others),
        "origin": "Battlefield",
        "destination": "Graveyard",
    }
    return _trigger(x, first, event, may=may, zone=zone, handed=handed or "")


@piece("EntersBattlefieldControlledTriggeredAbility", reads=ON_A_TRIGGER)
def yours_enters(x: Node) -> Head:
    """``([zone, ]effect, filter[, "you may"[, what is handed over]])``: one you
    control, whatever the filter says."""
    zone, x = _in_a_zone(x)
    first, (which, may, handed) = effect_first(x, _which, flag, _hands_over)
    if which is None or which.controller not in (None, "You"):
        raise Unmapped(f"{x.name} otherwise")
    which.controller = "You"
    event = {
        "mode": "ChangesZone",
        "valid_card": filter_form(which),
        "destination": "Battlefield",
    }
    return _trigger(x, first, event, may=may, zone=zone, handed=handed or "")


def _which(value: Value) -> Filter:
    return use(value, Filter)


#: Whose draw -> who it is in the event.
WHO_DRAWS = {
    "YOU": typed([], "You", []),
    "OPPONENT": typed([], "Opponent", []),
    "ANY": None,
    "EACH_PLAYER": None,
}


@piece("DrawNthCardTriggeredAbility", reads=ON_A_TRIGGER)
def nth_draw(x: Node) -> Head:
    """``([zone, ]effect[, "you may"[, whose], number[, whether that player is handed
    over]])``: your second card where nothing is said."""
    zone, x = _in_a_zone(x)
    named = [a for a in x.args if name_of(a).startswith("TargetController.")]
    whose = constant(named[0], "TargetController") if named else "YOU"
    if len(named) > 1 or whose not in WHO_DRAWS:
        raise Unmapped(f"{x.name} of {name_of(named[0])}"[:60])
    bare = _but(x, named)
    first, (may, number, that_player) = effect_first(bare, flag, _number, flag)
    event = {
        "mode": "Drawn",
        "valid_target": WHO_DRAWS[whose],
        "constraint": {"type": "NthDrawThisTurn", "n": number or 2},
    }
    handed = "TriggeringPlayer" if that_player else ""
    return _trigger(x, first, event, may=may, zone=zone, handed=handed)


def _number(value: Value) -> int:
    if isinstance(value, int):
        return value
    raise Unmapped(f"argument {name_of(value)}"[:60])


@piece("CastSourceTriggeredAbility", reads=ON_A_TRIGGER)
def you_cast_this(x: Node) -> Head:
    """It is looked for on the stack, where the spell is."""
    first, (may,) = effect_first(x, flag)
    event = {"mode": "SpellCast", "valid_card": ITSELF}
    return _trigger(x, first, event, may=may, zone="Stack")


@piece("EntersBattlefieldAttachToTarget", reads=ON_A_TRIGGER)
def enters_attached(x: Node) -> Head:
    """``([filter])``: a creature you control where none is given. In a trigger phase
    writes "attach IT to ..." with its word for a target before."""
    (who,) = only(x.args, filtered)
    attached = Effect({"type": "Attach", "attachment": IT}, aims=True)
    event = {
        "mode": "ChangesZone",
        "valid_card": ITSELF,
        "destination": "Battlefield",
    }
    head = _trigger(x, attached, event)
    default = Node("FilterControlledCreaturePermanent")
    head.targets = [Node("TargetPermanent", list(x.args) if who else [default])]
    return head


@piece("OrTriggeredAbility", reads=ON_A_TRIGGER)
def either_event(x: Node) -> Head:
    """``(zone, effect[, "you may", text], trigger, ...)``: each of the triggers in
    it has the one effect. Where each is looked for its own event says. What one of
    them says beside its event is refused (:func:`_event_of`); a limit on the "or"
    is each one's."""
    zones = [a for a in x.args if name_of(a) in ("Zone.BATTLEFIELD", "Zone.ALL")]
    given = [a for a in x.args if not isinstance(a, str) and a not in zones]
    given = [a for a in given if name_of(a) != "null"]
    flags = [a for a in given if name_of(a) in ("true", "false")]
    (may,) = only(flags, flag)
    first, *events = [a for a in given if a not in flags]
    heads = [_event_of(x, event) for event in events]
    if len(zones) != 1 or len(heads) < 2:
        raise Unmapped(f"{x.name} otherwise")
    for head in heads:
        head.effects = [first]
        head.fields["optional"] = may
        _limited(x, head.fields)
    return replace(heads[0], also=heads[1:], alike=True)


def _event_of(x: Node, value: Value) -> Head:
    """One of the triggers in an "or", made with no effect of its own. A "may" of its
    own says nothing: XMage asks it for its event and its condition alone, and the
    "or" holds the "may"."""
    event = use(value, Head)
    said = [how for how, _args in node(value).calls if how in NOT_INSIDE]
    if said:
        raise Unmapped(f"{x.name}: {said[0]} of {name_of(value)}"[:60])
    if event.kind != "triggers" or event.also or event.handed or event.targets:
        raise Unmapped(f"{x.name} with {name_of(value)}"[:60])
    if [name_of(one) for one in event.effects if not isinstance(one, Effect)] != [
        "null"
    ]:
        raise Unmapped(f"{x.name}: an effect of {name_of(value)}"[:60])
    return event


@piece("SimpleActivatedAbility", reads=(*ADDS, "addCost"))
def activated(x: Node) -> Head:
    """Its costs in the order they were added; only one that works on the
    battlefield."""
    first, (cost,) = effect_first(_battlefield_alone(x), paid)
    return Head("abilities", [first], {"cost": _whole_cost(x, cost)})


def _battlefield_alone(x: Node) -> Node:
    """An activated ability without its zone, which has to be the battlefield."""
    on_the_battlefield(x)
    return Node(x.name, [a for a in x.args if name_of(a) != "Zone.BATTLEFIELD"])


def _whole_cost(x: Node, cost: dict | None) -> dict:
    """The cost an ability is made with, and those added to it."""
    costs = [cost] if cost else []
    for how, args in x.calls:
        costs += [paid(a) for a in args if how == "addCost"]
    if not costs:
        raise Unmapped(f"{x.name}: no cost")
    return costs[0] if len(costs) == 1 else {"type": "Composite", "costs": costs}


@piece("ActivateIfConditionActivatedAbility", reads=(*ADDS, "addCost"))
def activated_if(x: Node) -> Head:
    """``([zone, ]effect, cost, condition)``."""
    bare = _battlefield_alone(x)
    first, (cost, only_if) = effect_first(bare, paid, restriction)
    if only_if is None:
        raise Unmapped(f"{x.name} without its condition")
    fields = {"cost": _whole_cost(x, cost), "activation_restrictions": [only_if]}
    return Head("abilities", [first], fields)


@piece("LimitedTimesPerTurnActivatedAbility", reads=(*ADDS, "addCost"))
def activated_at_most(x: Node) -> Head:
    """``([zone, ]effect, cost[, how often[, condition]])``: once where nothing is
    said."""
    bare = _battlefield_alone(x)
    first, (cost, often, only_if) = effect_first(bare, paid, _number, restriction)
    limit: dict = {"type": "OnlyOnceEachTurn"}
    if (often or 1) != 1:
        limit = {"type": "MaxTimesEachTurn", "data": {"count": often}}
    fields = {
        "cost": _whole_cost(x, cost),
        "activation_restrictions": [limit, *([only_if] if only_if else [])],
    }
    return Head("abilities", [first], fields)


@piece("AnyColorManaAbility", reads=("addCost",))
def any_color(x: Node) -> Head:
    """``([cost][, a flag for XMage's own undo])``: {T} where no cost is given."""
    flags = [a for a in x.args if name_of(a) in ("true", "false")]
    (_undo,) = only(flags, flag)
    (cost,) = only([a for a in x.args if a not in flags], paid)
    one = {
        "type": "AnyOneColor",
        "count": fixed(1),
        "color_options": list(MANA.values()),
    }
    adds = Effect({"type": "Mana", "produced": one})
    fields = {"cost": _whole_cost(x, cost or {"type": "Tap"}), "is_mana_ability": True}
    return Head("abilities", [adds], fields)


@piece("AttacksEachCombatStaticAbility")
def must_attack(x: Node) -> Head:
    only(x.args)
    return Head("static_abilities", [], {"mode": "MustAttack", "affected": ITSELF})


@piece("LoyaltyAbility", reads=ADDS)
def loyalty(x: Node) -> Head:
    """Made without a number it is "-X", which no cost here says."""
    first, (change,) = effect_first(x, _loyalty)
    if change is None:
        raise Unmapped(f"{x.name} of X")
    fields = {
        "cost": {"type": "Loyalty", "amount": change},
        "activation_restrictions": [{"type": "AsSorcery"}],
    }
    return Head("abilities", [first], fields)


def _loyalty(value: Value) -> int:
    if isinstance(value, int):
        return value
    raise Unmapped(f"loyalty {name_of(value)}")


#: What holds of a card in every zone: what defines it (CR 604.3), and what it costs.
ANYWHERE = (
    "SetBasePowerToughnessSourceEffect",
    "SpellCostReductionSourceEffect",
    "SpellCostReductionForEachSourceEffect",
)


@piece("Mode", reads=("addEffect", "addTarget"))
def mode(x: Node) -> Head:
    """One of the things a player chooses among, with the targets it has itself."""
    first, _none = effect_first(x)
    targets = [a for how, args in x.calls if how == "addTarget" for a in args]
    return Head("spell", [first, *_also(x)], targets=targets)


def choice(modes: list[dict], least: int, most: int) -> dict:
    """An instruction that is a choice among others, each a body of its own."""
    how_many = {"min_choices": least, "max_choices": most, "mode_count": len(modes)}
    modal = how_many | {"chooser": {"type": "Controller"}}
    nothing = {"type": "GenericEffect"}
    return {"effect": nothing, "modal": modal, "mode_abilities": modes}


# -- delayed triggers: what makes one happen, for the effect that creates it


#: XMage's delayed trigger -> the step it waits for.
NEXT = {
    "AtTheBeginOfNextEndStepDelayedTriggeredAbility": "End",
    "AtTheBeginOfNextUpkeepDelayedTriggeredAbility": "Upkeep",
    "AtTheEndOfCombatDelayedTriggeredAbility": "EndCombat",
}


def _at_the_next(x: Node) -> Head:
    """``(effect[, whose])``: the next such step of anybody, or of its controller, whom
    phase writes as player 0 until the trigger is made."""
    first, (who,) = effect_first(x, _whose_step)
    if who not in (None, "ANY", "YOU"):
        raise Unmapped(f"{x.name} of {who}"[:60])
    when: dict = {"type": "AtNextPhase", "phase": NEXT[x.name]}
    if who == "YOU":
        when |= {"type": "AtNextPhaseForPlayer", "player": 0}
    return Head("triggers", [first, *_also(x)], {"condition": when})


def _also(x: Node) -> list[Value]:
    return [a for how, args in x.calls if how == "addEffect" for a in args]


for _step in NEXT:
    piece(_step, reads=("addEffect",))(_at_the_next)


@piece("WhenTargetDiesDelayedTriggeredAbility", reads=("addEffect",))
def when_it_dies(x: Node) -> Head:
    """``(effect)``: the target before, this turn."""
    first, _none = effect_first(x)
    when = {"type": "WhenDies", "filter": IT, "lifetime": "ThisTurn"}
    return Head("triggers", [first, *_also(x)], {"condition": when})


@piece("SimpleStaticAbility", reads=("addEffect",))
def static(x: Node) -> Head:
    zones = ["Zone.BATTLEFIELD", "Zone.COMMAND"]
    if any(name_of(a) in ANYWHERE for a in x.args):
        zones.append("Zone.ALL")  # what a card is, it is everywhere (CR 604.3)
    elif not any(name_of(a) == "Zone.COMMAND" for a in x.args):  # an emblem's
        on_the_battlefield(x)
    bare = Node(x.name, [a for a in x.args if name_of(a) not in zones])
    first, _none = effect_first(bare)
    there = any(name_of(a) == "Zone.COMMAND" for a in x.args)
    return Head(
        "static_abilities", [first], {"active_zones": ["Command"]} if there else {}
    )


#: How this permanent comes onto the battlefield, as an event something changes.
AS_IT_ENTERS = {
    "event": "Moved",
    "mode": {"type": "Mandatory"},
    "valid_card": ITSELF,
    "destination_zone": "Battlefield",
}


@piece("AsEntersBattlefieldAbility", reads=("addEffect",))
def as_it_enters(x: Node) -> Head:
    """``(effect[, text])``. "You may pay 2 life. If you don't, it enters tapped" is no
    instruction of ours but how the event itself is changed."""
    first, _none = effect_first(x)
    if name_of(first) != "TapSourceUnlessPaysEffect":
        return Head("replacements", [first], dict(AS_IT_ENTERS))
    (cost,) = only(first.args if isinstance(first, Node) else [], paid)
    if cost is None or cost["type"] != "PayLife":
        raise Unmapped(f"{name_of(first)} for {(cost or {}).get('type')}"[:60])
    tap = {
        "type": "SetTapState",
        "target": ITSELF,
        "scope": {"type": "Single"},
        "state": {"type": "Tap"},
    }
    may = {"type": "MayCost", "cost": cost, "decline": {"kind": "Spell", "effect": tap}}
    return Head("replacements", [], AS_IT_ENTERS | {"mode": may})


@piece("SagaAbility", reads=("addChapterEffect",))
def saga(x: Node) -> Head:
    """A Saga enters with a lore counter (CR 715.3a), and each chapter is a trigger of
    its own (CR 715.2b). XMage is told the last one where it is not the third."""
    (last,) = only(x.args[1:], _chapter)
    chapters = [
        trigger
        for how, args in x.calls
        if how == "addChapterEffect"
        for trigger in _chapters(args)
    ]
    told = {t.fields["saga_chapter"] for t in chapters}
    if (last or 3) != max(told, default=0):
        raise Unmapped(f"{x.name}: last chapter")
    if len(told) != (last or 3):
        raise Unmapped(f"{x.name}: chapter gap")
    counter = {
        "type": "PutCounter",
        "counter_type": "lore",
        "count": fixed(1),
        "target": ITSELF,
    }
    return Head("replacements", [Effect(counter)], dict(AS_IT_ENTERS), also=chapters)


def _chapters(args: list[Value]) -> list[Head]:
    """``(card, first chapter[, last chapter], effects[, target][, "you may"])``."""
    span = [_chapter(a) for a in args if name_of(a).startswith("SagaChapter.")]
    rest = args[1 + len(span) :]
    targets = [a for a in rest if name_of(a).startswith("Target")]
    flags = [a for a in rest if name_of(a) in ("true", "false")]
    effects = [a for a in rest if a not in (*targets, *flags)]
    if len(effects) == 1 and isinstance(effects[0], Node) and effects[0].name == ALL:
        effects = effects[0].args
    if not effects or len(span) not in (1, 2) or len(targets) > 1 or len(flags) > 1:
        raise Unmapped("SagaAbility.addChapterEffect")
    return [
        Head(
            "triggers",
            effects,
            {
                "mode": "CounterAdded",
                "valid_card": ITSELF,
                "trigger_zones": ["Battlefield"],
                "counter_filter": {"counter_type": "lore", "threshold": number},
                "saga_chapter": number,
                "optional": any(map(flag, flags)),
            },
            targets,
        )
        for number in range(span[0], span[-1] + 1)
    ]


def _chapter(value: Value) -> int:
    """``SagaChapter.CHAPTER_II`` is 2."""
    name = (constant(value, "SagaChapter") or "").removeprefix("CHAPTER_")
    if name not in ROMAN[1:]:
        raise Unmapped(f"argument {name_of(value)}"[:60])
    return ROMAN.index(name)


# -- keywords with a cost, which stand in a list of their own

EXILE = "Exile"


def _keyword_costs(x: Node) -> list[Value]:
    """The arguments of a keyword that is made with the card itself first."""
    if not x.args or name_of(x.args[0]) != "this":
        raise Unmapped(f"{x.name} without its card")
    return x.args[1:]


def _for_more(name: str, mana: dict, *more: dict) -> Head:
    """A keyword whose cost is mana and something else."""
    costs = [{"type": "Mana", "cost": mana}, *more]
    whole = {"type": "NonMana", "data": {"type": "Composite", "costs": costs}}
    return Head("keywords", [], {name: whole})


@piece("EscapeAbility")
def escape(x: Node) -> Head:
    """``(card, mana, how many)``: other cards exiled from your graveyard (CR
    702.138a). Not read: another cost beside them."""
    rest = _keyword_costs(x)
    if len(rest) != 2 or not isinstance(rest[0], str):
        raise Unmapped(f"{x.name} for more")
    elsewhere = [{"type": "Another"}, {"type": "InZone", "zone": "Graveyard"}]
    exiled = {
        "type": EXILE,
        "count": _number(rest[1]),
        "zone": "Graveyard",
        "filter": typed(["Card"], "You", elsewhere),
    }
    return _for_more("Escape", symbols_of(rest[0]), exiled)


@piece("BeamMeUpAbility", unproven=True)
def beam_me_up(x: Node) -> Head:
    """``(card, mana)``: cast out of the graveyard for that and a creature you control
    returned to its owner's hand (CR 702.196a). Phase has no keyword of this name yet:
    the form is that of its others whose cost is not mana alone.
    LEFT OUT by the form: cast only as an instant or sorcery, and exiled on leaving the
    stack if that cost was paid (CR 702.196a): Flashback's kind, never Escape's."""
    (mana,) = _keyword_costs(x)[:1] or [None]
    if len(x.args) != 2 or not isinstance(mana, str):
        raise Unmapped(f"{x.name} for more")
    who = typed(["Creature"], "You", [])
    returned = {"type": "ReturnToHand", "count": 1, "filter": who}
    return _for_more("BeamMeUp", symbols_of(mana), returned)


@piece("EntwineAbility")
def entwine(x: Node) -> Head:
    """``(cost)``: all the modes instead of the number given (CR 702.42a)."""
    (cost,) = [symbols_of(a) if isinstance(a, str) else paid(a) for a in x.args]
    if cost["type"] in ("Cost", "Mana"):
        return Head(
            "keywords",
            [],
            {"Entwine": {"type": "Mana", "data": cost.get("cost", cost)}},
        )
    return Head("keywords", [], {"Entwine": {"type": "NonMana", "data": cost}})


@piece("MadnessAbility")
def madness(x: Node) -> Head:
    """``(mana)``: the keyword, and the two abilities it stands for (CR 702.35a), which
    phase writes out. Not read: one that costs life too."""
    (cost,) = only(x.args, paid)
    if cost is None or cost["type"] != "Mana":
        raise Unmapped(f"{x.name} otherwise")
    mana = cost["cost"]
    event = {"mode": "Discarded", "valid_card": ITSELF, "trigger_zones": [EXILE]}
    casts = Head("triggers", [Effect({"type": "MadnessCast", "cost": mana})], event)
    exiles = Effect(
        {
            "type": "ChangeZone",
            "origin": "Hand",
            "destination": EXILE,
            "target": ITSELF,
        }
    )
    discards = {
        "event": "Discard",
        "mode": {"type": "Mandatory"},
        "valid_card": ITSELF,
    }
    instead = Head("replacements", [exiles], discards)
    return Head("keywords", [], {"Madness": mana}, also=[casts, instead])


def on_the_battlefield(x: Node) -> None:
    for arg in x.args:
        zone = name_of(arg)
        if zone.startswith("Zone.") and zone != "Zone.BATTLEFIELD":
            raise Unmapped(f"{x.name} in {zone}")


@piece("SimpleEvasionAbility")
def evasion(x: Node) -> Head:
    """A static ability of the permanent about who may block it."""
    first, _none = effect_first(x)
    return Head("static_abilities", [first])
