"""What happens: one instruction, or what a static ability holds."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Literal

from mtg_utils._xmage.declared import EMBLEMS, MadeNode, title_of
from mtg_utils._xmage.java import (
    Node,
    Value,
    name_of,
)
from mtg_utils._xmage.pieces import (
    WORDING,
    Condition,
    Effect,
    Filter,
    Head,
    Static,
    Target,
    Unmapped,
    need,
    node,
    only,
    piece,
    plain,
    said_by,
    use,
    wording,
)
from mtg_utils._xmage.pieces.costs import paid
from mtg_utils._xmage.pieces.targets import (
    ALL_THERE_ARE,
    PLAYERS,
    filtered,
    whose,
    zone_of,
)
from mtg_utils._xmage.pieces.values import (
    CARD_TYPES,
    MANA,
    amount,
    card_type,
    constant,
    counter,
    duration,
    filter_form,
    fixed,
    flag,
    keyword,
    size,
    titled,
    typed,
)

YOU = {"type": "Controller"}
#: The ability's target, as an instruction names it that has its own word for who is
#: changed.
THE_TARGET = {"type": "ParentTarget"}
#: How a power or a toughness is named in what changes it.
SIDES = {"power": "Power", "toughness": "Toughness"}
#: Changes that only add, and those that add nothing.
ADDED = frozenset(
    (
        "AddDynamicPower",
        "AddDynamicToughness",
        "AddKeyword",
        "AddPower",
        "AddToughness",
    )
)
ADDS_NOTHING = [{"type": f"Add{side}", "value": 0} for side in SIDES.values()]
WHILE_THERE = "Duration.WhileOnBattlefield"
#: And what an emblem says for as long as it is there, for nothing ends one.
AS_LONG = (WHILE_THERE, "Duration.EndOfGame")
#: "If you do", behind an instruction a player may refuse.
IF_YOU_DO = {"type": "EffectOutcome", "signal": "OptionalEffectPerformed"}


@piece("DrawCardSourceControllerEffect")
def draw(x: Node) -> Effect:
    count = only(x.args, amount, _you_say)[0]
    return Effect({"type": "Draw", "count": need(x, count), "target": YOU})


def _you_say(value: Value) -> bool:
    """A flag that only chooses between "draw" and "you draw" in the text."""
    return flag(value)


@piece("GainLifeEffect")
def gain_life(x: Node) -> Effect:
    (life,) = only(x.args, amount)
    return Effect({"type": "GainLife", "amount": need(x, life)})


@piece("DamageTargetEffect")
def damage(x: Node) -> Effect:
    (dealt,) = only(x.args, amount)
    return Effect({"type": "DealDamage", "amount": need(x, dealt)}, aims=True)


@piece("DestroyTargetEffect")
def destroy(x: Node) -> Effect:
    (no_regeneration,) = only(x.args, flag)
    effect = {"type": "Destroy", "cant_regenerate": bool(no_regeneration)}
    return Effect(effect, aims=True)


@piece("AddCountersTargetEffect")
def add_counters(x: Node) -> Effect:
    (what,) = only(x.args, counter)
    kind, count = need(x, what, "counter")
    effect = {"type": "PutCounter", "counter_type": kind, "count": count}
    return Effect(effect, aims=True)


@piece("BoostTargetEffect")
def boost(x: Node) -> Effect | Static:
    """Made without a duration it lasts until end of turn."""
    args = [a for a in x.args if not wording(a)]
    (lasts,) = only(args[2:], node)
    return _boost(x, args[:2], lasts or Node("Duration.EndOfTurn"), None)


def _boost(
    x: Node,
    sizes: Sequence[Value],
    lasts: Value,
    who: dict | None,
    *,
    each: bool = False,
) -> Effect | Static:
    """``who`` gets ``sizes``, a power and a toughness; None is the ability's target.

    For as long as the permanent is there it is a static ability, whose modifications
    hold a bare number, or a counted one under a name of its own. Any other duration
    makes it an instruction, whose sizes hold both kinds alike: ``Pump``, or ``PumpAll``
    for ``each`` of several."""
    power, toughness = only(sizes, size, size)
    both = {"power": need(x, power), "toughness": need(x, toughness)}
    if who and name_of(lasts) in AS_LONG:
        return Static(_definition(who, _grown(both)))
    effect = {"type": "PumpAll" if each else "Pump", **both, "target": who or {}}
    return Effect(effect, aims=who is None, link={"duration": duration(lasts)})


def _grown(sizes: dict) -> list[dict]:
    """A power and a toughness, as an instruction holds them, as modifications."""
    return [
        {"type": f"Add{side}", "value": sizes[key]["value"]}
        if sizes[key]["type"] == "Fixed"
        else {"type": f"AddDynamic{side}", "value": sizes[key]["value"]}
        for key, side in SIDES.items()
    ]


def _definition(who: dict, modifications: list[dict]) -> dict:
    """What holds of ``who``, as a static ability or inside an instruction."""
    return {"mode": "Continuous", "affected": who, "modifications": modifications}


def changed(who: dict | None, modifications: list[dict], lasts: str) -> Effect:
    """The instruction that changes ``who`` otherwise than by a size alone; None is the
    ability's target."""
    effect = {
        "type": "GenericEffect",
        "static_abilities": [_definition(who or THE_TARGET, modifications)],
        "duration": lasts,
    }
    aims = who is None
    return Effect(effect, aims=aims, link={"duration": lasts})


def joined(one: object, other: object) -> Effect | None:
    """Two instructions behind each other as the ONE a card prints ("gets +2/+2 and
    gains flying until end of turn"): where both change the same things, for the same
    time, and neither hangs on anything."""
    first, second = _change(one), _change(other)
    if first is None or second is None or first[2] != second[2]:
        return None
    who = one_who(first[0], second[0])
    if who is False:
        return None
    return changed(who or None, [*first[1], *second[1]], first[2])


def one_who(one: dict | None, other: dict | None) -> dict | Literal[False] | None:
    """The one filter two changes of one sentence are for, else False. XMage's boost
    is for creatures by its class, its keyword for what the filter says, and "Goblins
    you control get +1/+0 and gain haste" is one instruction of ours, for creatures."""
    if one == other:
        return one
    for wide, narrow in ((one, other), (other, one)):
        if wide and narrow and _for_creatures(wide) == narrow:
            return narrow
    return False


def _for_creatures(who: dict) -> dict:
    """``who`` asking for a creature too, where it asks for a subtype."""
    if who.get("type") == "Or":
        return who | {"filters": [_for_creatures(x) for x in who["filters"]]}
    kinds = who.get("type_filters") or []
    subtypes = any(isinstance(k, dict) and "Subtype" in k for k in kinds)
    if not subtypes or "Creature" in kinds:
        return who
    return who | {"type_filters": ["Creature", *kinds]}


def _change(effect: object) -> tuple[dict | None, list[dict], str] | None:
    """Who is changed (None: the target), how, and for how long."""
    if not isinstance(effect, Effect) or effect.link.keys() != {"duration"}:
        return None
    said, lasts = effect.effect or {}, effect.link["duration"]
    if said.get("type") in ("Pump", "PumpAll"):
        return None if effect.aims else said["target"], _grown(said), lasts
    if said.get("type") == "GenericEffect":
        (held,) = said["static_abilities"]
        who = None if effect.aims else held["affected"]
        return who, held["modifications"], lasts
    return None


@piece("GainAbilityTargetEffect")
def gain_ability(x: Node) -> Effect:
    """``(ability[, duration][, text])``; made without a duration it lasts until end of
    turn. A bare keyword alone. Not read: one that goes to a card (an argument more)."""
    gained, lasts = only(x.args, keyword, duration)
    gains = {"type": "AddKeyword", "keyword": need(x, gained)}
    return changed(None, [gains], lasts or "UntilEndOfTurn")


# -- what is done to a target


@piece("CounterTargetEffect")
def counter_spell(x: Node) -> Effect:
    only(x.args)
    return Effect({"type": "Counter"}, aims=True)


def _moves(to: str) -> dict:
    return {"type": "ChangeZone", "destination": to}


def _search(x: Node, to: str, **more: object) -> Effect:
    """One class of XMage's and three instructions of ours: look for the cards, put them
    somewhere, shuffle. "One" and "up to one" are the same: nobody has to find a card of
    a kind (CR 701.23b)."""
    wanted = use(x.args[0], Target) if x.args else None
    asked = need(x, wanted, "target")
    multi = asked.multi or {"min": 1, "max": fixed(1)}
    exactly = multi["max"] in (fixed(multi["min"]), fixed(1))
    looks = {
        "type": "SearchLibrary",
        "filter": asked.filter,
        "count": multi["max"] if exactly else {"type": "UpTo", "max": multi["max"]},
        "reveal": bool(more.get("reveal")),
    }
    puts = {
        "type": "ChangeZone",
        "origin": "Library",
        "destination": to,
        "target": {"type": "Any"},
        "enter_tapped": bool(more.get("tapped")),
    }
    steps = [Effect(one) for one in (looks, puts, {"type": "Shuffle", "target": YOU})]
    return Effect(None, inner=steps, on_inner={"optional": bool(more.get("may"))})


@piece("SearchLibraryPutInPlayEffect")
def search_to_battlefield(x: Node) -> Effect:
    """``(target, tapped, wording, "you may")``."""
    tapped, _wording, may = only(x.args[1:], flag, flag, flag)
    return _search(x, "Battlefield", tapped=tapped, may=may)


@piece("SearchLibraryPutInHandEffect")
def search_to_hand(x: Node) -> Effect:
    """``(target, reveal, wording)``."""
    reveal, _wording = only(x.args[1:], flag, flag)
    return _search(x, "Hand", reveal=reveal)


def by_target(effect: dict) -> dict:
    """What an instruction says beside its target because of what that is: the zone a
    card comes from; whose it becomes on the battlefield, where it is not one of your
    own; and a counter that a PLAYER gets. XMage has one class for each of them."""
    target = effect.get("target") or {}
    zone = zone_of(target)
    if effect.get("type") == "Bounce" and zone:
        return {"type": "ChangeZone", "origin": zone, "destination": "Hand"} | {
            "target": target
        }
    if effect.get("type") == "ChangeZone" and zone:
        theirs = effect["destination"] == "Battlefield" and whose(target) != "You"
        return {"origin": zone, **effect} | ({"enters_under": "You"} if theirs else {})
    if effect.get("type") == "PutCounter" and target in PLAYERS:
        return {
            "type": "GivePlayerCounter",
            "counter_kind": effect["counter_type"].capitalize(),
            "count": effect["count"],
            "target": target,
        }
    return effect


@piece("ExileTargetEffect")
def exile(x: Node) -> Effect:
    only(x.args)
    return Effect(_moves("Exile"), aims=True)


@piece("ReturnFromGraveyardToHandTargetEffect")
def to_hand_from_graveyard(x: Node) -> Effect:
    only(x.args)
    return Effect(_moves("Hand"), aims=True)


@piece("ReturnFromGraveyardToBattlefieldTargetEffect")
def to_battlefield_from_graveyard(x: Node) -> Effect:
    only(x.args)
    return Effect(_moves("Battlefield"), aims=True)


@piece("DrawCardTargetEffect")
def target_draws(x: Node) -> Effect:
    (count,) = only(x.args, amount)
    return Effect({"type": "Draw", "count": need(x, count)}, aims=True)


@piece("LoseLifeTargetEffect")
def target_loses_life(x: Node) -> Effect:
    (life,) = only(x.args, amount)
    return Effect({"type": "LoseLife", "amount": need(x, life)}, aims=True)


@piece("MillCardsTargetEffect")
def target_mills(x: Node) -> Effect:
    (count,) = only(x.args, amount)
    effect = {"type": "Mill", "count": need(x, count), "destination": "Graveyard"}
    return Effect(effect, aims=True)


@piece("DiscardTargetEffect")
def target_discards(x: Node) -> Effect:
    count, at_random = only(x.args, amount, flag)
    effect = {"type": "Discard", "count": need(x, count), "random": bool(at_random)}
    return Effect(effect, aims=True)


@piece("CreateTokenEffect")
def create_token(x: Node) -> Effect:
    args = [a for a in x.args if not wording(a)]
    (kind,) = only(args[:1], token_of)
    token = need(x, kind, "token")
    (count,) = only(args[1:2], amount)
    tapped, attacking = only(args[2:], flag, flag)
    token |= {
        "count": count or fixed(1),
        "owner": YOU,
        "tapped": bool(tapped),
        "enters_attacking": bool(attacking),
    }
    return Effect(token)


def token_of(value: Value) -> dict:
    """A token's class as phase writes a token."""
    x = node(value)
    if x.name == "CreatureToken":
        return _custom_token(x)
    if not isinstance(x, MadeNode) or x.folder == EMBLEMS:
        raise Unmapped(f"token {x.name}")
    plain(x)
    declared = x.declared
    if declared.left:
        raise Unmapped(f"token {x.name}: {declared.left[0]}"[:60])
    types = [card_type(t) for t in declared.types]
    form = {
        "type": "Token",
        "name": title_of(declared),
        "types": types + [titled(t) for t in declared.subtypes],
        "supertypes": [titled(t) for t in declared.supertypes],
        "colors": declared.colors,
        "keywords": [keyword(ability) for ability in declared.abilities],
    }
    for side, given in (("power", declared.power), ("toughness", declared.toughness)):
        if given is not None:
            form[side] = size(given)
    return form


def _custom_token(x: Node) -> dict:
    """``CreatureToken(power, toughness[, text[, subtype, ...]])`` and what is said
    of it: a creature token with no class of its own. Its colours are letters."""
    if len(x.args) < 2:
        raise Unmapped(f"{x.name}: no size")
    power, toughness = x.args[:2]
    form: dict = {"types": ["Creature"], "supertypes": [], "colors": []}
    form["keywords"] = []
    subtypes = [a for a in x.args[2:] if not isinstance(a, str)]
    said = [("withSubType", [a]) for a in subtypes]
    for how, args in [*said, *x.calls]:
        given = args[0] if len(args) == 1 else None
        kind = name_of(given).partition(".") if given is not None else ("", "", "")
        if how == "withColor" and isinstance(given, str):
            form["colors"] += [MANA[letter] for letter in given]
        elif how == "withType" and kind[0] == "CardType":
            form["types"].append(card_type(kind[2]))
        elif how == "withSubType" and kind[0] == "SubType":
            form["types"].append(titled(kind[2]))
        elif how == "withSuperType" and kind[0] == "SuperType":
            form["supertypes"].append(titled(kind[2]))
        elif how == "withAbility" and given is not None:
            form["keywords"].append(keyword(given))
        elif how not in WORDING:
            raise Unmapped(f"{x.name}.{how}")
    form["types"] = list(dict.fromkeys(form["types"]))
    name = " ".join(t for t in form["types"] if t not in CARD_TYPES.values())
    sizes = {"power": size(power), "toughness": size(toughness)}
    return {"type": "Token", "name": name, **form, **sizes}


# -- what is chosen as the permanent enters


@piece("ChooseColorEffect")
def choose_color(x: Node) -> Effect:
    """``(Outcome[, "Black"])``: the second is a colour that may not be chosen, and the
    first only XMage's own player reads."""
    barred = [a for a in x.args if isinstance(a, str)]
    only([a for a in x.args if a not in barred])
    what = {"Color": {"excluded": barred}} if barred else "Color"
    return Effect({"type": "Choose", "choice_type": what, "persist": True})


@piece("ChooseCreatureTypeEffect")
def choose_creature_type(x: Node) -> Effect:
    only(x.args)
    return Effect({"type": "Choose", "choice_type": "CreatureType", "persist": True})


# -- what hangs on something, and what holds others


def _added(x: Node, how: str) -> list[Value]:
    """What is added to a wrapper by the call ``how``."""
    return [arg for call, args in x.calls if call == how for arg in args]


def _unless_null(values: Sequence[Value]) -> list[Value]:
    return [one for one in values if name_of(one) != "null"]


def _when_so(x: Node, args: Sequence[Value]) -> list[Value]:
    """A wrapper's arguments without its null text. NOT where the first is null: that
    is what happens only where it is NOT so, and no card needs it turned round yet."""
    if args and name_of(args[0]) == "null":
        raise Unmapped(f"{x.name} only where it is not so")
    return _unless_null(args)


@piece("DoIfCostPaid", reads=("addEffect", "addOtherwiseEffect"))
def do_if_paid(x: Node) -> Effect:
    """``(effect[, effect where it is not paid], cost[, text][, "may"])``: one may pay,
    or has to where the flag says no; what is paid for comes behind, if they do. Not
    read: what happens only where they do not, for a card says that as "unless"."""
    flags = [a for a in x.args if name_of(a) in ("true", "false")]
    (may,) = only(flags, flag)
    args = [a for a in x.args if not wording(a) and a not in flags]
    while args and name_of(args[-1]) == "null":  # no text
        args.pop()
    if len(args) not in (2, 3) or name_of(args[0]) == "null":
        raise Unmapped(f"{x.name} only where it is not paid")
    does, *not_paid, price = args
    return Effect(
        _payment(x, paid(price)),
        link={} if may is False else {"optional": True},
        inner=[does, *_added(x, "addEffect")],
        on_inner={"condition": IF_YOU_DO},
        otherwise=_unless_null([*not_paid, *_added(x, "addOtherwiseEffect")]),
    )


def _payment(x: Node, cost: dict) -> dict:
    """What is paid as an ability resolves: to sacrifice and to discard are the
    instructions they are, and any other is a payment."""
    if cost["type"] == "Sacrifice":
        who = cost["target"]
        what = who if who["type"] == "SelfRef" else _yours(who)
        return cost | {"target": what, "count": fixed(cost["count"])}
    if cost["type"] == "Discard":
        return cost | {"target": YOU}
    if cost["type"] == "Tap":
        raise Unmapped(f"{x.name}: a tap")
    return {"type": "PayCost", "cost": cost, "payer": YOU}


def _yours(who: dict) -> dict:
    if who["type"] == "Or":
        return who | {"filters": [_yours(one) for one in who["filters"]]}
    return who | {"controller": "You"}


@piece("ConditionalOneShotEffect", reads=("addEffect", "addOtherwiseEffect"))
def if_so(x: Node) -> Effect:
    """``(effect[, effect where it is not so], condition[, text])``. XMage has one class
    for "X. If ..., Y instead" and for "if ..., Y. Otherwise, X", and only its text
    tells them apart: given is the first, which most cards print."""
    args = _when_so(x, [a for a in x.args if not wording(a)])
    if len(args) not in (2, 3):
        raise Unmapped(f"{x.name} otherwise")
    does, *not_so, asked = args
    condition = use(asked, Condition).form
    then = [does, *_added(x, "addEffect")]
    usual = [*not_so, *_added(x, "addOtherwiseEffect")]
    if not usual:
        return Effect(None, inner=then, on_inner={"condition": condition})
    instead = {"condition": {"type": INSTEAD, "inner": condition}}
    return Effect(None, inner=[*usual, Effect(None, inner=then, on_inner=instead)])


INSTEAD = "ConditionInstead"


def _while_so(x: Node, effect: Value, asked: Value) -> Effect | Static:
    """What holds as long as something is so; on a change that is made for a time, the
    condition of its instruction."""
    condition = use(asked, Condition).form
    said = said_by(effect)
    if isinstance(said, Static):
        if "condition" in said.definition:
            raise Unmapped(f"{x.name}: two conditions")
        return Static(said.definition | {"condition": condition})
    return Effect(None, inner=[effect], on_inner={"condition": condition})


@piece("ConditionalContinuousEffect")
def while_so(x: Node) -> Effect | Static:
    """``(effect, condition, text)``. Not read: what holds otherwise."""
    args = _when_so(x, [a for a in x.args if not wording(a)])
    if len(args) != 2:
        raise Unmapped(f"{x.name} with an otherwise")
    return _while_so(x, *args)


@piece("ConditionalRestrictionEffect")
def restricted_while_so(x: Node) -> Effect | Static:
    """``([duration, ]effect, condition[, text])``. Not read: what holds otherwise, and
    one for a time."""
    args = [a for a in x.args if not wording(a) and name_of(a) != WHILE_THERE]
    args = _when_so(x, args)
    if len(args) != 2:
        raise Unmapped(f"{x.name} otherwise")
    return _while_so(x, *args)


def _restricted(mode: str) -> Callable[[Node], Static]:
    def holds(x: Node) -> Static:
        """``([duration])``: the permanent itself, as long as it is there."""
        (lasts,) = only(x.args, node)
        if lasts is not None and name_of(lasts) != WHILE_THERE:
            raise Unmapped(f"{x.name} for {name_of(lasts)}"[:60])
        return Static({"mode": mode, "affected": {"type": "SelfRef"}})

    return holds


for _class, _mode in (
    ("CantBeBlockedSourceEffect", "CantBeBlocked"),
    ("CantAttackSourceEffect", "CantAttack"),
    ("CantBlockSourceEffect", "CantBlock"),
):
    piece(_class)(_restricted(_mode))


@piece("AddContinuousEffectToGame")
def each_of_them(x: Node) -> Effect:
    """Its effects in order: a wrapper of XMage's own, which no card says."""
    if not x.args:
        raise Unmapped(f"{x.name} of nothing")
    return Effect(None, inner=x.args)


@piece("CreateDelayedTriggeredAbilityEffect")
def later(x: Node) -> Effect:
    """``(delayed trigger[, copyTargets[, text]])``. Made with "false" the trigger is
    not handed this ability's target: one that aims then is not read."""
    (when, hands_on) = only([a for a in x.args if not wording(a)], _kept, flag)
    trigger = use(need(x, when, "trigger"), Head)
    makes = {"type": "CreateDelayedTrigger", "condition": trigger.fields["condition"]}
    if hands_on is False and any(_aims(one) for one in trigger.effects):
        raise Unmapped(f"{x.name}: no target")
    return Effect(makes, inner=trigger.effects, within="effect")


def _aims(value: Value | Effect) -> bool:
    said = value if isinstance(value, Effect) else said_by(value)
    return isinstance(said, Effect) and (said.aims or any(map(_aims, said.inner)))


@piece("GetEmblemEffect")
def emblem(x: Node) -> Effect:
    """Its class is read like a token's: the abilities it has, in the command zone."""
    made = node(x.args[0]) if len(x.args) == 1 else x
    if not isinstance(made, MadeNode) or made.folder != EMBLEMS:
        raise Unmapped(f"emblem {made.name}")
    if made.declared.left or not made.declared.abilities:
        raise Unmapped(f"emblem {made.name}: {made.declared.left[:1]}"[:60])
    return Effect({"type": "CreateEmblem"}, holds=made.declared.abilities)


@piece("BoostSourceEffect")
def boost_source(x: Node) -> Effect | Static:
    """``(power, toughness, duration[, text])``: the permanent itself."""
    (lasts,) = only(x.args[2:], node)
    return _boost(x, x.args[:2], need(x, lasts, "duration"), {"type": "SelfRef"})


@piece("BoostControlledEffect")
def boost_controlled(x: Node) -> Effect | Static:
    """``(power, toughness, duration[, filter][, excludeSource])``: creatures you
    control; ``excludeSource`` is "other"."""
    args = [a for a in x.args if not wording(a)]
    (lasts,) = only(args[2:3], node)
    filters = [a for a in args[3:] if name_of(a).startswith("Filter")]
    (others,) = only([a for a in args[3:] if a not in filters], flag)
    who = filtered(filters[0]) if filters else typed(["Creature"], "You", [])
    if who["type"] != "Typed" or len(filters) > 1:
        raise Unmapped(f"{x.name}: two kinds")
    types, properties = who["type_filters"], who.get("properties", [])
    if "Creature" not in types:
        types = ["Creature", *types]
    if others:
        properties = [*properties, {"type": "Another"}]
    who = typed(types, "You", properties)
    return _boost(x, args[:2], need(x, lasts, "duration"), who, each=True)


# -- a keyword that is given


def _gains(
    x: Node, gained: str | None, lasts: Value | None, who: dict
) -> Effect | Static:
    """``who`` gets the bare keyword: a static ability for as long as the permanent is
    there, which is XMage's default, else an instruction."""
    gives = [{"type": "AddKeyword", "keyword": need(x, gained)}]
    if lasts is None or name_of(lasts) in AS_LONG:
        return Static(_definition(who, gives))
    return changed(who, gives, duration(lasts))


ATTACHED_BY = {"AURA": "EnchantedBy", "EQUIPMENT": "EquippedBy"}


#: The word XMage's text has for what a thing is on, and the kind it says.
ON_WHAT = {"creature": "Creature", "permanent": "Permanent"}


def _attached(x: Node, value: Value | None, on_what: str = "Creature") -> dict:
    """What an Aura or an Equipment is on."""
    kind = constant(need(x, value, "attachment"), "AttachmentType")
    if kind not in ATTACHED_BY:
        raise Unmapped(f"{x.name}: attachment {kind}"[:60])
    return typed([on_what], None, [{"type": ATTACHED_BY[kind]}])


@piece("GainAbilityAttachedEffect")
def gain_attached(x: Node) -> Effect | Static:
    """``(ability, attachmentType[, duration[, rule[, what it is on]]])``. What it is
    on is a word for the text, "creature" where none is given: it is read by its PLACE,
    and one that names neither that nor "permanent" is not read."""
    word = x.args[4] if len(x.args) > 4 else None
    word = word if isinstance(word, str) else "creature"
    if word not in ON_WHAT:
        raise Unmapped(f"{x.name} on {word}"[:60])
    args = [a for a in x.args if not wording(a) and name_of(a) != "null"]
    (gained,) = only(args[:1], keyword)
    (on,) = only(args[1:2], _kept)
    (lasts,) = only(args[2:], node)
    return _gains(x, gained, lasts, _attached(x, on, ON_WHAT[word]))


def _kept(value: Value) -> Value:
    return value


def _named(
    x: Node, which: Value | None, controller: str | None, *, others: bool | None
) -> dict:
    """The filter's permanents, of ``controller``; ``others``: "other" ones."""
    found = use(need(x, which, "filter"), Filter)
    if controller and found.controller not in (None, controller):
        raise Unmapped(f"{x.name}: two controllers")
    found.controller = controller or found.controller
    if others:
        found.properties = [*found.properties, {"type": "Another"}]
    return filter_form(found)


def _gain_filtered(x: Node, controller: str | None) -> Effect | Static:
    """``(ability, duration, filter[, excludeSource])``."""
    args = [a for a in x.args if not wording(a)]
    (gained,) = only(args[:1], keyword)
    (lasts,) = only(args[1:2], node)
    (which,) = only(args[2:3], _kept)
    (others,) = only(args[3:], flag)
    who = _named(x, which, controller, others=others)
    return _gains(x, gained, need(x, lasts, "duration"), who)


@piece("GainAbilityControlledEffect")
def gain_controlled(x: Node) -> Effect | Static:
    return _gain_filtered(x, "You")


@piece("GainAbilityAllEffect")
def gain_all(x: Node) -> Effect | Static:
    return _gain_filtered(x, None)


@piece("GainAbilitySourceEffect")
def gain_source(x: Node) -> Effect | Static:
    """``(ability[, duration[, onCard]])``. Not read: one that goes to the card."""
    (gained,) = only(x.args[:1], keyword)
    (lasts,) = only(x.args[1:], node)
    return _gains(x, gained, lasts, {"type": "SelfRef"})


# -- the permanent, and what is on it


def _on(x: Node) -> Effect | Static:
    """A boost of the enchanted or equipped creature, ``(power, toughness[,
    duration])``: for as long as the permanent is there where no duration is given."""
    (lasts,) = only(x.args[2:], node)
    how = "AURA" if x.name == "BoostEnchantedEffect" else "EQUIPMENT"
    who = typed(["Creature"], None, [{"type": ATTACHED_BY[how]}])
    lasts = lasts or Node(WHILE_THERE)
    return _boost(x, x.args[:2], lasts, who, each=True)


for _boosted in ("BoostEnchantedEffect", "BoostEquippedEffect"):
    piece(_boosted)(_on)


@piece("AttachEffect")
def attach(x: Node) -> Effect:
    only(x.args)
    return Effect({"type": "Attach"}, aims=True)


@piece("AddCountersSourceEffect")
def add_counters_itself(x: Node) -> Effect:
    """``(counter[, how many])``: a counted number stands in place of the counter's
    own. Not read: one put on a card."""
    what, count = only(x.args, counter, amount)
    kind, own = need(x, what, "counter")
    if count and own != fixed(1):
        raise Unmapped(f"{x.name}: two numbers")
    effect = {"type": "PutCounter", "counter_type": kind, "count": count or own}
    return Effect(effect | {"target": {"type": "SelfRef"}})


@piece("LoseLifeSourceControllerEffect")
def you_lose_life(x: Node) -> Effect:
    """The flag chooses between "lose" and "you lose" in the text."""
    life, _says = only(x.args, amount, flag)
    return Effect({"type": "LoseLife", "amount": need(x, life), "target": YOU})


@piece("MillCardsControllerEffect")
def you_mill(x: Node) -> Effect:
    (count,) = only(x.args, amount)
    effect = {"type": "Mill", "count": need(x, count), "destination": "Graveyard"}
    return Effect(effect | {"target": YOU})


@piece("InvestigateEffect")
def investigate(x: Node) -> Effect:
    """``([how often][, whether XMage shows a hint])``."""
    args = [a for a in x.args if name_of(a) not in ("true", "false")]
    (times_over,) = only(args, amount)
    link = {}
    if times_over and times_over != fixed(1):
        link = {"repeat_for": times_over}
    return Effect({"type": "Investigate"}, link=link)


# -- more that is done to a target


@piece("TapTargetEffect")
def tap_target(x: Node) -> Effect:
    only(x.args)
    effect = {
        "type": "SetTapState",
        "scope": {"type": "Single"},
        "state": {"type": "Tap"},
    }
    return Effect(effect, aims=True)


@piece("ReturnToHandTargetEffect")
def bounce(x: Node) -> Effect:
    only(x.args)
    return Effect({"type": "Bounce"}, aims=True)


@piece("DamageMultiEffect")
def divided_damage(x: Node) -> Effect:
    """The number and "divided" are the target's (``record.aimed``)."""
    only(x.args)
    return Effect({"type": "DealDamage"}, aims=True)


@piece("GainControlTargetEffect")
def gain_control(x: Node) -> Effect:
    """``(duration[, whether the player stays the same])``. Not read: another player,
    and a condition on it."""
    (lasts,) = only(x.args[:1], node)
    only(x.args[1:], flag)
    said = need(x, lasts, "duration")
    how = name_of(said)
    link = {}
    if how not in ("Duration.Custom", "Duration.EndOfGame"):
        link = {"duration": duration(said)}
    return Effect({"type": "GainControl"}, aims=True, link=link)


UNTIL_NEXT_UNTAP = {"UntilNextStepOf": {"step": "Untap", "player": YOU}}


def _held(mode: object, who: dict, lasts: object, **more: object) -> dict:
    """A rule that holds of ``who`` for a while, as an instruction."""
    return {
        "type": "GenericEffect",
        "static_abilities": [
            {
                "mode": mode,
                "affected": who,
                "modifications": [{"type": "AddStaticMode", "mode": mode}],
            }
        ],
        "duration": lasts,
        **more,
    }


@piece("DontUntapInControllersNextUntapStepTargetEffect")
def stays_tapped(x: Node) -> Effect:
    """The text says what stays tapped."""
    only(x.args)
    effect = _held("CantUntap", THE_TARGET, UNTIL_NEXT_UNTAP)
    return Effect(effect, aims=True, link={"duration": UNTIL_NEXT_UNTAP})


@piece("CounterUnlessPaysEffect")
def counter_unless(x: Node) -> Effect:
    """``(cost)`` or ``(a counted number of generic mana)``. Not read: one that exiles,
    and a cost that is no mana."""
    (price,) = only(x.args[:1], _price)
    (exiles,) = only(x.args[1:], flag)
    if exiles:
        raise Unmapped(f"{x.name}: exile")
    unless = {"cost": need(x, price), "payer": {"type": "ParentTargetController"}}
    return Effect({"type": "Counter"}, aims=True, link={"unless_pay": unless})


def _price(value: Value) -> dict:
    if name_of(value) in ("ManaCostsImpl", "GenericManaCost"):
        return paid(value)
    return {"type": "ManaDynamic", "quantity": amount(value)}


@piece("CopyTargetStackObjectEffect")
def copy_spell(x: Node) -> Effect:
    """``([last known])``, ``(controller, last known, new targets)``: new targets may
    be chosen but where the flag says not. Not read: more copies, another player."""
    if len(x.args) > 3:
        raise Unmapped(f"{x.name}: {len(x.args)} arguments")
    flags = only(x.args, flag, flag, flag)
    effect: dict = {"type": "CopySpell"}
    if len(x.args) == 3 and flags[0]:
        raise Unmapped(f"{x.name}: another controls the copy")
    kept = len(x.args) == 3 and not flags[2]
    retarget = "KeepOriginalTargets" if kept else "MayChooseNewTargets"
    effect["retarget"] = {"type": retarget}
    return Effect(effect, aims=True)


# -- all of something


@piece("DamageAllEffect")
def damage_all(x: Node) -> Effect:
    """``(amount[, what deals it, a text], filter)``."""
    args = [a for a in x.args if not wording(a)]
    dealt, which = only(args, amount, filtered)
    effect = {"type": "DamageAll", "amount": need(x, dealt)}
    return Effect(effect | {"target": need(x, which, "filter")})


# -- the library


#: Where a card goes (``PutCards``), and in what order the rest.
PLACES = {
    "HAND": ("Hand", None),
    "GRAVEYARD": ("Graveyard", None),
    "BATTLEFIELD": ("Battlefield", None),
    "BOTTOM_ANY": ("Library", "player_choice"),
    "BOTTOM_RANDOM": ("Library", "random"),
}


def _place(value: Value) -> tuple[str, str | None]:
    name = constant(value, "PutCards")
    if name not in PLACES:
        raise Unmapped(f"PutCards.{name}")
    return PLACES[name]


@piece("LookLibraryAndPickControllerEffect")
def look_and_pick(x: Node) -> Effect:
    """``(how many, how many to take[, filter], where they go, where the rest goes[,
    a flag])``. With a filter the flag is "you may", which is its default; without one
    it is "up to"."""
    args = [a for a in x.args if not wording(a)]
    (count,) = only(args[:1], amount)
    (keep,) = only(args[1:2], _count)
    rest = args[2:]
    which = None
    if rest and not name_of(rest[0]).startswith("PutCards."):
        which = use(rest[0], Filter)
        rest = rest[1:]
    (takes, leaves) = only(rest[:2], _place, _place)
    (may,) = only(rest[2:], flag)
    destination = need(x, takes, "place")[0]
    bottom, order = need(x, leaves, "place")
    if which is None:
        up_to = bool(may)
        wanted: dict = {"type": "Any"}
    else:
        up_to = may is not False or need(x, keep) > 1
        plain_card = which.types == ["Card"] and not (
            which.properties or which.either or which.controller
        )
        wanted = {"type": "Any"} if plain_card else filter_form(which)
    effect = {
        "type": "Dig",
        "player": YOU,
        "count": need(x, count),
        "destination": destination,
        "keep_count": need(x, keep),
        "up_to": up_to,
        "filter": wanted,
        "rest_destination": bottom,
        "rest_order": order,
        "reveal": which is not None and destination == "Hand",
    }
    return Effect(effect)


def _count(value: Value) -> int:
    if isinstance(value, int):
        return value
    raise Unmapped(f"argument {name_of(value)}"[:60])


@piece("ExileTopXMayPlayUntilEffect", reads=("withTextOptions",))
def exile_to_play(x: Node) -> Effect:
    """``(how many[, "choose one"], duration)``; the two instructions ours has. Not
    read: one to be chosen among them."""
    args = [a for a in x.args if not wording(a)]
    (count,) = only(args[:1], amount)
    if len(args) == 3 and flag(args[1]):
        raise Unmapped(f"{x.name}: choose one")
    lasts = _until(args[-1])
    top = {
        "type": "ExileTop",
        "player": YOU,
        "count": need(x, count),
        "position": {"type": "Top"},
    }
    grant = {
        "type": "GrantCastingPermission",
        "permission": {"type": "PlayFromExile", "duration": lasts, "granted_to": 0},
        "target": {"type": "TrackedSet", "id": 0},
    }
    steps = [Effect(top), Effect(grant, link={"duration": lasts})]
    return Effect(None, inner=steps)


def _until(value: Value) -> object:
    if name_of(value) == "Duration.UntilEndOfYourNextTurn":
        return {"UntilEndOfNextTurnOf": {"player": YOU}}
    return duration(value)


# -- what the permanent itself is


@piece("SetBasePowerToughnessSourceEffect")
def set_size(x: Node) -> Effect | Static:
    """``(amount)`` says what its power and toughness are, wherever it is
    (characteristic-defining); ``(amount, duration)``, ``(power, toughness,
    duration)`` set them."""
    args = [a for a in x.args if not wording(a)]
    if len(args) == 1:
        args = [args[0], args[0], Node("Duration.EndOfGame")]
    elif len(args) == 2:
        args = [args[0], args[0], args[1]]
    (power, toughness) = only(args[:2], amount, amount)
    (lasts,) = only(args[2:], node)
    said = need(x, lasts, "duration")
    how = name_of(said)
    changes = [
        {"type": f"Set{side}", "value": value["value"]}
        if value["type"] == "Fixed"
        else {"type": f"SetDynamic{side}", "value": value}
        for side, value in (
            ("Power", need(x, power)),
            ("Toughness", need(x, toughness)),
        )
    ]
    who = {"type": "SelfRef"}
    if how == "Duration.EndOfGame":
        return Static(_definition(who, changes) | {"characteristic_defining": True})
    if how == WHILE_THERE:
        return Static(_definition(who, changes))
    return changed(who, changes, duration(said))


@piece("BecomesCreatureSourceEffect", reads=())
def becomes_creature(x: Node) -> Effect:
    """``(token, the type it stays, duration)``: what the token is, on the permanent
    itself. Not read: one that lasts for as long as the permanent is there."""
    args = [a for a in x.args if not wording(a)]
    (kind,) = only(args[:1], token_of)
    token = need(x, kind, "token")
    if len(args) != 3:
        raise Unmapped(f"{x.name} otherwise")
    stays = name_of(args[1])
    kinds = [t for t in token["types"] if t in CARD_TYPES.values()]
    kinds.sort(key=lambda kind: kind == "Creature")  # "artifact creature"
    subtypes = [t for t in token["types"] if t not in CARD_TYPES.values()]
    changes = [
        {"type": f"Set{side}", "value": token[side.lower()]["value"]}
        for side in SIDES.values()
        if token.get(side.lower(), {}).get("type") == "Fixed"
    ]
    if token.get("colors"):
        changes.append({"type": "SetColor", "colors": token["colors"]})
    changes += [{"type": "AddKeyword", "keyword": k} for k in token["keywords"]]
    changes += [{"type": "AddSupertype", "supertype": s} for s in token["supertypes"]]
    changes += [{"type": "AddType", "core_type": t} for t in kinds]
    if subtypes and stays != "CardType.ENCHANTMENT":  # XMage's own default there
        changes.append({"type": "RemoveAllSubtypes", "set": "Creature"})
    if subtypes:
        changes += [{"type": "AddSubtype", "subtype": t} for t in subtypes]
    if stays.startswith("CardType."):
        left = card_type(stays.removeprefix("CardType."))
        if left == "Land":  # ours says it of a land alone
            changes.append({"type": "AddType", "core_type": left})
    elif stays != "null":
        raise Unmapped(f"{x.name}: stays {stays}"[:60])
    return changed({"type": "SelfRef"}, changes, duration(args[2]))


@piece("CantBeBlockedByCreaturesSourceEffect")
def cant_be_blocked_by(x: Node) -> Effect | Static:
    """``(filter, duration)``."""
    args = [a for a in x.args if not wording(a)]
    (which,) = only(args[:1], filtered)
    (lasts,) = only(args[1:], node)
    if _all_but(need(x, which, "filter")):
        # "except by" and "by all but" are one to XMage and two to phase
        raise Unmapped(f"{x.name}: by all but one kind")
    mode = {"CantBeBlockedBy": {"filter": which}}
    who = {"type": "SelfRef"}
    said = need(x, lasts, "duration")
    if name_of(said) == WHILE_THERE:
        return Static({"mode": mode, "affected": who})
    how = duration(said)
    return Effect(_held(mode, who, how), link={"duration": how})


def _all_but(who: dict) -> bool:
    asked = [*who.get("type_filters", []), *who.get("properties", [])]
    return any(
        isinstance(one, dict)
        and ("Non" in one or str(one.get("type", "")).startswith("Not"))
        for one in asked
    )


# -- what a spell costs


def _mana_less(value: Value) -> tuple[dict, dict | None]:
    """By how much: so many generic mana, mana symbols, or one for each of a counted
    number."""
    if isinstance(value, int):
        return {"type": "Cost", "generic": value}, None
    if name_of(value) == "ManaCostsImpl":
        return paid(value)["cost"], None
    form = amount(value)
    if form["type"] != "Ref":
        raise Unmapped(f"cost by {name_of(value)}"[:60])
    return {"type": "Cost", "generic": 1}, form["qty"]


def _cheaper(
    x: Node, less: tuple[dict, dict | None] | None, who: dict, **more: object
) -> Static:
    (mana, each) = need(x, less, "amount")
    mode = {"mode": "Reduce", "amount": mana, "dynamic_count": each, **more}
    return Static({"mode": {"ModifyCost": mode}, "affected": who})


#: The zones a spell's own reduction says it works in.
ANYWHERE_CAST = ["Hand", "Stack", "Command", "Graveyard", "Exile", "Library"]


def _own_cheaper(
    x: Node, less: tuple[dict, dict | None], condition: dict | None
) -> Static:
    made = _cheaper(x, less, {"type": "SelfRef"})
    made.definition["active_zones"] = ANYWHERE_CAST
    if condition:
        made.definition["condition"] = condition
    return made


@piece("SpellCostReductionSourceEffect", reads=("setCanWorksOnStackOnly",))
def costs_less(x: Node) -> Static:
    """``(by how much[, condition])``."""
    (less,) = only(x.args[:1], _mana_less)
    (condition,) = only(x.args[1:], _holds)
    return _own_cheaper(x, need(x, less, "amount"), condition)


def _holds(value: Value) -> dict:
    return use(value, Condition).form


@piece("SpellCostReductionForEachSourceEffect")
def costs_less_for_each(x: Node) -> Static:
    """``(how much for each, of what)``."""
    (less,) = only(x.args[:1], _mana_less)
    (each,) = only(x.args[1:], amount)
    (mana, counted) = need(x, less, "amount")
    form = need(x, each, "count")
    if counted or form["type"] != "Ref":
        raise Unmapped(f"{x.name} otherwise")
    return _own_cheaper(x, (mana, form["qty"]), None)


@piece("SpellsCostReductionControllerEffect")
def your_spells_cost_less(x: Node) -> Static:
    """``(filter, by how much)``. Not read: more arguments."""
    args = [a for a in x.args if not wording(a)]
    (which,) = only(args[:1], _filter_of)
    (less,) = only(args[1:], _mana_less)
    found = need(x, which, "filter")
    found.types = [kind for kind in found.types if kind != "Card"]
    asks = found.types or found.properties or found.either or found.controller
    more = {"spell_filter": filter_form(found)} if asks else {}
    return _cheaper(x, less, typed(["Card"], "You", []), **more)


def _filter_of(value: Value) -> Filter:
    return use(value, Filter)


# -- the hand


HAND_SIZES = {"SET": ("SetTo", 1), "INCREASE": ("AdjustedBy", 1)} | {
    "REDUCE": ("AdjustedBy", -1)
}
HOLDERS = {
    "YOU": typed([], "You", []),
    "OPPONENT": typed([], "Opponent", []),
    "ANY": {"type": "Player"},
}


@piece("MaximumHandSizeControllerEffect")
def maximum_hand(x: Node) -> Static:
    """``(size, duration, how it changes[, whose])``. Only while the permanent is
    there."""
    args = [a for a in x.args if not wording(a)]
    (size_given,) = only(args[:1], _hand_size)
    (lasts, how, who) = only(args[1:], node, node, node)
    if name_of(need(x, lasts, "duration")) != WHILE_THERE:
        raise Unmapped(name_of(lasts))
    kind = name_of(need(x, how, "modification")).rpartition(".")[2]
    holder = constant(who, "TargetController") if who else "YOU"
    if kind not in HAND_SIZES or holder not in HOLDERS:
        raise Unmapped(f"{x.name}: {kind} {holder}"[:60])
    field_name, sign = HAND_SIZES[kind]
    size_to = need(x, size_given, "size")
    mode: object = "NoMaximumHandSize"
    if size_to != NO_MAXIMUM:
        mode = {"MaximumHandSize": {"modification": {field_name: sign * size_to}}}
    return Static({"mode": mode, "affected": HOLDERS[holder]})


NO_MAXIMUM = -1


def _hand_size(value: Value) -> int:
    if name_of(value) == ALL_THERE_ARE:
        return NO_MAXIMUM
    return _count(value)
