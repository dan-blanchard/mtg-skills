"""Plain instructions (phase: ``oracle_effect/imperative.rs``): a verb, whom or what it
acts on, how much. Each function is one verb family and one arm of the grammar."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import (
    SELF,
    UNTOLD,
    ParseContext,
    acted_on,
)
from mtg_utils._card_ir.oracle.oracle_effect.body import (
    AT_REST,
    CONTROLLER,
    Arm,
    Body,
    on,
)
from mtg_utils._card_ir.oracle.oracle_nom import (
    AMOUNT,
    CARDS,
    COUNT,
    COUNTER_NOUN,
    NUMBER,
    fixed,
    lit,
    map_opt,
    one_of,
    say,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    Filter,
    Thing,
    already_named,
    group,
    of_the_most,
    one_kind,
    one_thing,
    so_many,
    with_a_group,
)

# ── What a player does ───────────────────────────────────────────────────────


@dataclass(frozen=True)
class Actor:
    """Who acts: phase's player for the effect, the scope that repeats it for each,
    whether the verb is said of a third person ("draws"), whether words name them, and
    whether they are chosen here ("target player"), by phase's number for the choice."""

    target: dict
    scope: dict | None = None
    third: bool = True
    said: bool = True
    chosen: int | None = None


_OPPONENTS = {"type": "Opponent"}
_EACH = {
    "each opponent": Actor(CONTROLLER, _OPPONENTS),
    "each player": Actor(CONTROLLER, {"type": "All"}),
}


_AN_OPPONENT = Filter((), "Opponent", ()).node()
_TARGET = {
    "target player": Actor({"type": "Player"}),
    "target opponent": Actor(_AN_OPPONENT),
}
_YOU = Actor(CONTROLLER, third=False)


def _named_actor(ctx: ParseContext) -> comb.Parser[Actor]:
    """A third person the words name: "each opponent", "target player"."""
    each = one_of(_EACH)
    if not ctx.chose:
        chosen = one_of(_TARGET).map(lambda who: replace(who, chosen=ctx.group))
        each = comb.alt(chosen, each)
    if ctx.player is None:
        return each
    return comb.alt(comb.value(Actor(ctx.player), lit("that player")), each)


def who_acts(ctx: ParseContext) -> comb.Parser[object]:
    """The words phase takes off a verb before it parks the rest."""
    return comb.alt(_named_actor(ctx), lit("you may"), lit("you"), already_named(ctx))


def _carried(who: Actor) -> Actor | None:
    """Who the next verb is said of where it names nobody."""
    if who.chosen is not None:
        return Actor({"type": "DeclaredPlayer", "group": who.chosen})
    return who if who.third else None


def _done_by(who: Actor, effect: dict) -> Body:
    """``effect`` done by ``who``. What it did to an object ("sacrifice a creature") is
    named as the same body of phase's is."""
    return Body(
        effect,
        acted_on=acted_on({"effect": effect}),
        player_scope=who.scope,
        actor=_carried(who),
        declares=who.chosen,
    )


def _said_of[T](
    ctx: ParseContext,
    verb: str,
    much: comb.Parser[T],
    made: Callable[[Actor, T], Body | None],
) -> comb.Parser[Body]:
    """``verb`` and ``much`` of whoever does it: named, "you", nobody (an instruction is
    said to its controller, CR 109.5), or the third person of the verb before."""
    first, third = comb.value(_YOU, lit(verb)), lit(f"{verb}s")
    unsaid = comb.value(replace(_YOU, said=False), lit(verb))
    they = comb.value(Actor(ctx.player or {}), lit("they")) if ctx.player else None
    arms = [
        say(say(_named_actor(ctx), comb.value(None, third)).map(lambda r: r[0]), much),
        say(say("you", first).map(lambda r: r[0]), much),
        say(unsaid, much),
    ]
    if they is not None:  # "if that player controls a Plains, they gain 1 life"
        arms.append(say(they, comb.value(None, first), much).map(lambda r: r[::2]))
    if isinstance(ctx.actor, Actor):
        arms.append(say(comb.value(ctx.actor, third), much))
    return map_opt(comb.alt(*arms), lambda read: made(*read))


def _amount(noun: comb.Parser) -> comb.Parser[int]:
    return say(AMOUNT, noun).map(lambda read: read[0])


#: A player's verb: how much it is said of and phase's effect for it.
_BY_A_PLAYER: tuple[tuple[str, comb.Parser[int], Callable[[int, dict], dict]], ...] = (
    (
        "draw",
        _amount(CARDS),
        lambda n, who: {"type": "Draw", "count": fixed(n), "target": who},
    ),
    (
        "discard",
        _amount(CARDS),
        lambda n, who: {"type": "Discard", "count": fixed(n), "target": who},
    ),
    (
        "mill",
        _amount(CARDS),
        lambda n, who: {
            "type": "Mill",
            "count": fixed(n),
            "target": who,
            "destination": "Graveyard",
        },
    ),
    (
        "lose",
        _amount(lit("life")),
        lambda n, who: {"type": "LoseLife", "amount": fixed(n), "target": who},
    ),
    (
        "gain",
        _amount(lit("life")),
        lambda n, _who: {"type": "GainLife", "amount": fixed(n)},
    ),
    (
        "scry",
        NUMBER,
        lambda n, who: {"type": "Scry", "count": fixed(n), "target": who},
    ),
    (
        "surveil",
        NUMBER,
        lambda n, who: {"type": "Surveil", "count": fixed(n), "target": who},
    ),
)


def by_a_player(ctx: ParseContext) -> comb.Parser[Body]:
    """ "draw two cards", "you gain 3 life", "each opponent loses 1 life"."""

    def arm(word: str, much: comb.Parser[int], made: Callable) -> comb.Parser[Body]:
        def body(who: Actor, count: int) -> Body | None:
            effect = made(count, who.target)
            if word == "gain" and who.target != CONTROLLER:
                effect["player"] = who.target
            if word == "lose" and (who.scope or not who.said):
                del effect["target"]  # phase names the loser where the words do
            return _done_by(who, effect)

        return _said_of(ctx, word, much, body)

    return comb.alt(*(arm(*row) for row in _BY_A_PLAYER))


# ── What is done to an object ────────────────────────────────────────────────


def put_counters(ctx: ParseContext) -> comb.Parser[Body]:
    """ "put two +1/+1 counters on it", "on each of up to two target creatures"."""

    def body(read: list) -> Body | None:
        count, kind, each_of, thing = read
        if (each_of is not None) != (thing.multi is not None and not thing.one):
            return None
        every = "PutCounterAll" if thing.said == "group" else "PutCounter"
        held = {"counter_type": kind, "count": fixed(count), "target": thing.node}
        return on(thing, {"type": every, **held})

    where = comb.alt(one_thing(ctx), group(ctx))
    said = say("put", COUNT, COUNTER_NOUN, "on", comb.opt(lit("each of")), where)
    return map_opt(said, body)


def remove_counters(ctx: ParseContext) -> comb.Parser[Body]:
    """ "remove an egg counter from it"."""

    def body(read: list) -> Body:
        count, kind, thing = read
        held = {"counter_type": kind, "count": fixed(count), "target": thing.node}
        return on(thing, {"type": "RemoveCounter", **held})

    return say("remove", COUNT, COUNTER_NOUN, "from", already_named(ctx)).map(body)


def tap_or_untap(ctx: ParseContext) -> comb.Parser[Body]:
    def body(read: list) -> Body:
        state, thing = read
        scope = "All" if thing.said == "group" else "Single"
        held = {"scope": {"type": scope}, "state": {"type": state}}
        return on(thing, {"type": "SetTapState", "target": thing.node, **held})

    verb = one_of({"tap": "Tap", "untap": "Untap"})
    return say(verb, comb.alt(one_thing(ctx), group(ctx))).map(body)


def given_control(ctx: ParseContext) -> comb.Parser[Body]:
    """ "that player gains control of ~", "the player who controls the most Wizards"."""

    def of_the_leaders(read: list) -> dict:
        return {"type": "PlayerMatching", "player": of_the_most(read[0].node())}

    who = say("the player who controls", "the most", one_kind(ctx)).map(of_the_leaders)
    if ctx.player:
        who = comb.alt(who, comb.value(ctx.player, lit("that player")))

    def body(read: list) -> Body:
        recipient, thing = read
        held = {"type": "GiveControl", "target": thing.node, "recipient": recipient}
        return on(thing, held)

    return say(who, "gains control of", already_named(ctx)).map(body)


def destroy(ctx: ParseContext) -> comb.Parser[Body]:
    def body(read: list) -> Body:
        thing = read[0]
        every = "DestroyAll" if thing.said == "group" else "Destroy"
        effect = {"type": every, "target": thing.node, "cant_regenerate": False}
        return on(thing, effect)

    return say("destroy", comb.alt(one_thing(ctx), group(ctx))).map(body)


def choose(ctx: ParseContext) -> comb.Parser[Body]:
    """ "choose up to one other target creature that player controls": the target and
    no more; what is done to it stands behind. Phase numbers the choice by its place
    among the instructions."""

    def body(read: list) -> Body | None:
        thing = read[0]
        if thing.said != "target":
            return None  # "a creature": picked as the spell resolves (CR 608.2d)
        effect = {"type": "TargetOnly", "target": thing.node}
        return replace(on(thing, effect), declares=ctx.at)

    return map_opt(say("choose", one_thing(ctx)), body)


def _sacrificed(target: dict, count: int) -> dict:
    return {"type": "Sacrifice", "target": target, "count": fixed(count)}


def sacrifice(ctx: ParseContext) -> comb.Parser[Body]:
    """ "sacrifice it", "sacrifice two creatures", "each opponent sacrifices a creature
    of their choice": a player sacrifices what they control (CR 701.21a)."""

    def its_own(read: list) -> Body:
        return on(read[0], _sacrificed(read[0].node, 1))

    def of_a_kind(who: Actor, read: list) -> Body | None:
        (count, thing), choice = read
        if (choice is not None) != who.third or who.target != CONTROLLER:
            return None
        for node in (thing.node, *(thing.node.get("filters") or ())):
            if node.get("type") == "Typed":
                if node["controller"] is not None:
                    return None
                node["controller"] = "You" if who.scope == _OPPONENTS else None
        effect = _sacrificed(thing.node, count)
        return _done_by(who, effect)

    many = say(so_many(ctx), comb.opt(lit("of their choice")))
    return comb.alt(
        say("sacrifice", already_named(ctx)).map(its_own),
        _said_of(ctx, "sacrifice", many, of_a_kind),
    )


def transform(ctx: ParseContext) -> comb.Parser[Body]:
    def body(read: list) -> Body:
        held = {"target": read[0].node, "scope": {"type": "Single"}}
        return on(read[0], {"type": "Transform", **held})

    return say("transform", already_named(ctx)).map(body)


# ── Damage ───────────────────────────────────────────────────────────────────


def damage(ctx: ParseContext) -> comb.Parser[Body]:
    """ "~ deals 2 damage to <whom or what>": the source is the card itself, as phase
    writes it with no source named. It names two, the source and what it hits, so that
    nothing tells what "it" is behind it, and "that creature" is refused there too
    (``context._ON_A_TARGET`` does not list damage)."""
    players = {"each opponent": "Opponent", "each player": "All"}
    to_each = one_of({w: {"type": f} for w, f in players.items()})
    to_one = [
        comb.value(Thing({"type": "Any"}, "target"), lit("any target")),
        comb.value(Thing(CONTROLLER, "named"), lit("you")),
    ]
    if ctx.player:
        them = [lit("that player"), *([lit("them")] if ctx.last is None else [])]
        to_one.append(comb.value(Thing(ctx.player, "named"), comb.alt(*them)))

    def each(read: list) -> Body | None:
        source, amount, who = read
        effect = {"type": "DamageEachPlayer", "amount": fixed(amount)}
        return _dealt(source, Body({**effect, "player_filter": who}))

    def one(read: list) -> Body | None:
        source, amount, thing = read
        kind = "DamageAll" if thing.said == "group" else "DealDamage"
        effect = {"type": kind, "amount": fixed(amount), "target": thing.node}
        if thing.multi:
            return None  # to each of several, or divided: the words say which
        return _dealt(source, Body(effect, acted_on=acted_on({"effect": effect})))

    def theirs(read: list) -> Body | None:
        source, amount, (who, _and, again, creatures) = read
        if who.chosen is None:
            return None
        dealt = one([source, amount, Thing(who.target, "target")])
        also = one([source, again or amount, creatures])
        return dealt and also and replace(dealt, declares=who.chosen, also=also)

    def both(read: list) -> Body | None:
        source, amount, (thing, others) = read
        dealt, also = (one([source, amount, whom]) for whom in (thing, others))
        return dealt and also and replace(dealt, also=also, acted_on=UNTOLD)

    def said(whom: comb.Parser) -> comb.Parser[list]:
        return say(already_named(ctx), "deals", AMOUNT, "damage to", whom)

    whom = comb.alt(*to_one, one_thing(ctx), group(ctx))
    # "to target player and [1 damage to] each creature that player controls"
    again = comb.opt(say(NUMBER, "damage to").map(lambda read: read[0]))
    behind = group(ctx.of_the_player_it_chooses())
    pair = say(_named_actor(ctx), lit("and"), again, behind)
    return comb.alt(
        map_opt(said(to_each), each),
        map_opt(said(pair), theirs),
        map_opt(said(with_a_group(ctx)), both),
        map_opt(said(whom), one),
    )


def _dealt(source: Thing, body: Body) -> Body | None:
    """``body`` where the card itself deals the damage."""
    return replace(body) if source.node == SELF else None


# ── When it leaves, one instruction ──────────────────────────────────────────


def delayed(thing: Thing, waits: str, then: Body) -> Body | None:
    """``then`` done when ``thing`` dies or leaves this turn (CR 603.7a), phase's
    condition ``waits``."""
    if then.also is not None:
        return None
    body = {**AT_REST, "effect": then.effect, "sub_ability": None, **then.fields()}
    condition = {"type": waits, "filter": thing.node, "lifetime": "ThisTurn"}
    effect = {"type": "CreateDelayedTrigger", "condition": condition, "effect": body}
    return Body({**effect, "uses_tracked_set": False}, acted_on=UNTOLD)


# ── For each opponent, one instruction ───────────────────────────────────────

#: "That player" of such a head, as whose the target is.
OF_EACH = {"type": "TargetPlayer"}


def for_each(body: Body, players: str, least: int) -> Body | None:
    """``body`` for each of ``players``: one target "that player controls", as many of
    them as there are players (phase: ``multi_target``), ``least`` where the target is
    not "up to one". Nothing where it chooses no target, or more than one of a player,
    or says more than its target ("you may")."""
    up_to_one = {"min": 0, "max": fixed(1)}
    its_own = {"duration", "multi_target", "declares_chosen_group"}
    if body.multi_target not in (None, up_to_one) or body.fields().keys() - its_own:
        return None
    if body.also is not None:
        return None
    target = body.effect.get("target") or {}
    whose = {kind.get("controller") for kind in target.get("filters") or (target,)}
    if body.acted_on in (None, UNTOLD) or whose != {OF_EACH["type"]}:
        return None
    count = {"type": "PlayerCount", "filter": {"type": players}}
    fewest = 0 if body.multi_target else least
    many = {"min": fewest, "max": {"type": "Ref", "qty": count}}
    return replace(body, multi_target=many, acted_on=UNTOLD)


# ── One instruction or another ───────────────────────────────────────────────


def either_of(ctx: ParseContext, first: Body, second: Body) -> Body | None:
    """The one of the two you choose as it is done, "you may" in front of both (CR
    608.2d). Nothing where either has a target, a second "may" or a player who acts:
    whose choice it is, or when, is then another question. Nor "you may <a> or <b>"
    behind an event, which phase types as a cost to pay."""
    may, first = first.optional, replace(first, optional=False)
    plain = all(
        alone == body and _chooses_no_target(body)
        for body in (first, second)
        for alone in [Body(body.effect, body.duration, acted_on=body.acted_on)]
    )
    if not plain or (may and ctx.event is not None):
        return None
    branches = [
        {**AT_REST, "effect": _yours(body), "sub_ability": None, **body.fields()}
        for body in (first, second)
    ]
    effect = {"type": "ChooseOneOf", "chooser": CONTROLLER, "branches": branches}
    return Body(effect, optional=may, acted_on=UNTOLD)


def _yours(body: Body) -> dict:
    """The effect of a branch, where phase says that what you sacrifice is yours."""
    effect = body.effect
    if effect["type"] != "Sacrifice":
        return effect
    return {**effect, "target": {**effect["target"], "controller": "You"}}


#: The effects of ours that act on each of a group.
_OF_A_GROUP = frozenset(
    {
        "BounceAll",
        "ChangeZoneAll",
        "DamageAll",
        "DestroyAll",
        "PumpAll",
        "PutCounterAll",
    }
)


def _chooses_no_target(body: Body) -> bool:
    """Whether ``body`` acts on you, on the card itself, on a group or on what you
    choose as it is done."""
    kind, target = body.effect["type"], body.effect.get("target")
    of_a_group = kind in _OF_A_GROUP or body.effect.get("scope") == {"type": "All"}
    return of_a_group or kind == "Sacrifice" or target in (None, CONTROLLER, SELF)


ARMS: tuple[Arm, ...] = (
    by_a_player,
    put_counters,
    remove_counters,
    given_control,
    tap_or_untap,
    destroy,
    choose,
    sacrifice,
    transform,
    damage,
)
