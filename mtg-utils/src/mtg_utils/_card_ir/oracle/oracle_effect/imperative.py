"""Plain instructions (phase: ``oracle_effect/imperative.rs``): a verb, whom or what it
acts on, how much. Each function is one verb family and one arm of the grammar."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import doc, oracle_replacement
from mtg_utils._card_ir.oracle.context import (
    ANY_PLAYER,
    DEEDS,
    EXILED,
    GRANTING,
    LAST_CREATED,
    OF_A_GROUP,
    PARENT,
    PERMANENT_OR_PLAYER,
    SELF,
    TRIGGERING,
    UNTOLD,
    Named,
    ParseContext,
    acted_on,
)
from mtg_utils._card_ir.oracle.oracle_condition import did
from mtg_utils._card_ir.oracle.oracle_effect.body import (
    AT_REST,
    CONTROLLER,
    Arm,
    Body,
    on,
)
from mtg_utils._card_ir.oracle.oracle_effect.subject import static
from mtg_utils._card_ir.oracle.oracle_nom import (
    AMOUNT,
    ARTICLE,
    CARDS,
    COUNT,
    COUNTER_NOUN,
    DURATION,
    GENERIC_MANA,
    GRANTER,
    HAS,
    MANA_SIGNS,
    NUMBER,
    X,
    fixed,
    lit,
    map_opt,
    one_of,
    only_behind,
    say,
    symbols,
)
from mtg_utils._card_ir.oracle.oracle_quantity import OF_THE_SOURCE, amount
from mtg_utils._card_ir.oracle.oracle_target import (
    CALLED,
    FACE_DOWN,
    KINDS_OF_SPELLS,
    Filter,
    Thing,
    already_named,
    any_number_apart,
    bare_group,
    filters,
    group,
    of_the_most,
    one_kind,
    one_of_its_group,
    one_or_another,
    one_thing,
    so_many,
    target_spells,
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
#: Phase's own words for the opponents whose life moved at all.
_MOVED = {"OpponentLostLife": "LifeLost", "OpponentGainedLife": "LifeGained"}


def _each_who(read: list) -> Actor:
    """ "Each opponent who lost 3 or more life this turn": those of them of whom it is
    so, by the count phase has for the deed."""
    of, _has, done = read
    if (of, done.comparator, done.count) == (_OPPONENTS, "GE", 1):
        for opponents, moved in _MOVED.items():
            if done.qty["type"] == moved:
                return Actor(CONTROLLER, {"type": opponents})
    asked = {"comparator": done.comparator, "value": fixed(done.count)}
    who = {"type": "PlayerAttribute", "relation": of, "attr": done.qty, **asked}
    return Actor(CONTROLLER, who)


_EACH_WHO = say(
    one_of({f"{each} who": who.scope for each, who in _EACH.items()}),
    comb.opt(lit("has")),
    did("ScopedPlayer"),
).map(_each_who)


AN_OPPONENT = Filter((), "Opponent", ()).node()
#: One player chosen (CR 115.1).
A_TARGET = {
    "target player": Actor({"type": "Player"}),
    "target opponent": Actor(AN_OPPONENT),
}
_YOU = Actor(CONTROLLER, third=False)
#: Who controls, or last controlled, what the instruction before acted on.
_ITS_CONTROLLER = {"type": "ParentTargetController"}


#: "@'s controller": the one player who controls what handed the ability out.
_THE_GRANTERS = comb.value(
    Actor(
        CONTROLLER,
        {
            "type": "ControlsCount",
            "relation": {"type": "All"},
            "filter": GRANTING,
            "comparator": "GE",
            "count": fixed(1),
        },
    ),
    comb.tag(f"{GRANTER}'s controller"),
)


def _named_actor(ctx: ParseContext) -> comb.Parser[Actor]:
    """A third person the words name: "each opponent", "target player"."""
    each = comb.alt(_EACH_WHO, one_of(_EACH))
    if not ctx.chose:
        chosen = one_of(A_TARGET).map(lambda who: replace(who, chosen=ctx.group))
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


def _much(ctx: ParseContext, noun: comb.Parser | None) -> comb.Parser:
    """ "3 life", "X life", "life equal to its power"; a bare number of no noun."""
    if noun is None:
        return NUMBER
    said = say(AMOUNT, noun).map(lambda read: read[0])
    equal = say(noun, "equal to", amount(ctx)).map(lambda read: read[1])
    return comb.alt(said, equal)


#: A player's verb: the noun of what it is said of and phase's effect for it.
_BY_A_PLAYER: tuple[tuple[str, comb.Parser | None, Callable], ...] = (
    (
        "draw",
        # "an additional card": one draw, as phase has it (Kami of the Crescent Moon)
        comb.alt(CARDS, say("additional", CARDS)),
        lambda n, who: {"type": "Draw", "count": fixed(n), "target": who},
    ),
    (
        "discard",
        CARDS,
        lambda n, who: {"type": "Discard", "count": fixed(n), "target": who},
    ),
    (
        "mill",
        CARDS,
        lambda n, who: {
            "type": "Mill",
            "count": fixed(n),
            "target": who,
            "destination": "Graveyard",
        },
    ),
    (
        "lose",
        lit("life"),
        lambda n, who: {"type": "LoseLife", "amount": fixed(n), "target": who},
    ),
    (
        "gain",
        lit("life"),
        lambda n, _who: {"type": "GainLife", "amount": fixed(n)},
    ),
    (
        "scry",
        None,
        lambda n, who: {"type": "Scry", "count": fixed(n), "target": who},
    ),
    (
        "surveil",
        None,
        lambda n, who: {"type": "Surveil", "count": fixed(n), "target": who},
    ),
)


def by_a_player(ctx: ParseContext) -> comb.Parser[Body]:
    """ "draw two cards", "you gain 3 life", "each opponent loses 1 life"."""

    def arm(word: str, noun: comb.Parser | None, made: Callable) -> comb.Parser[Body]:
        def body(who: Actor, count: int | dict) -> Body | None:
            effect = made(count, who.target)
            if word == "gain" and who.target != CONTROLLER:
                effect["player"] = who.target
            if word == "lose" and (who.scope or not who.said):
                del effect["target"]  # phase names the loser where the words do
            return _done_by(who, effect)

        return _said_of(ctx, word, _much(ctx, noun), body)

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
    many = comb.alt(COUNT, _X)
    said = say("put", many, COUNTER_NOUN, "on", comb.opt(lit("each of")), where)
    return map_opt(said, body)


#: One of the permanents the instruction before chose as its targets.
_ONE_OF_THEM = {
    "type": "ChooseFromZone",
    "count": 1,
    "zone": "Battlefield",
    "zone_owner": "Controller",
    "chooser": "Controller",
    "candidate_source": "ParentTargets",
    "up_to": False,
}


def put_counters_on_one(ctx: ParseContext) -> comb.Parser[Body]:
    """ "put a stun counter on one of them", of several targets: phase chooses one of
    the objects the instruction before handed on, and that one gets it."""
    several = ctx.several
    if several is None or several.node != PARENT or "card" in several.kinds:
        return comb.alt()

    def two(read: list) -> Body:
        count, kind = read
        held = {"counter_type": kind, "count": fixed(count), "target": PARENT}
        put = Body({"type": "PutCounter", **held})
        return Body({**_ONE_OF_THEM}, also=put, acted_on=UNTOLD)

    return say("put", COUNT, COUNTER_NOUN, "on", "one of them").map(two)


#: "Either of those tokens": one of the two just made, chosen as it is done. What an
#: instruction made is phase's tracked set ("for each of those tokens": Liberated
#: Livestock).
_ONE_JUST_MADE = {**_ONE_OF_THEM, "candidate_source": "Tracked"}


def _put_that_kind(on_what: dict) -> Body:
    held = {"counter_type": "P1P1", "count": fixed(1), "target": on_what}
    return Body({"type": "PutCounter", **held}, of_that_kind=True)


def _on_which(ctx: ParseContext) -> comb.Parser[Thing | None]:
    """What a counter is put on: an object named before, or one of two tokens."""
    whom: list[comb.Parser[Thing | None]] = [comb.alt(already_named(ctx))]
    if ctx.several is not None and ctx.several.node == LAST_CREATED:
        whom.append(comb.value(None, say("either of", "those tokens")))
    return comb.alt(*whom)


def for_each_kind(ctx: ParseContext) -> comb.Parser[Body]:
    """ "for each kind of counter among <objects>, put a counter of that kind on <one
    object>": phase repeats the instruction once a kind, and has the counter be of the
    kind it is at."""
    among, them = one_of({"among": 1, "on": 1}), comb.alt(group(ctx), bare_group(ctx))
    kinds = say("for each", "kind of counter", among, them, ",")
    puts = say("put a counter", "of that kind", "on", _on_which(ctx))

    def go(s: str) -> tuple[Body, str] | None:
        counted = kinds.run(s)
        put = counted and puts.run(counted[1].removeprefix(" "))
        if not counted or not put:
            return None
        ((_among, those), _), ((thing,), rest) = counted, put
        qty = {"type": "DistinctCounterKindsAmong", "filter": those.node}
        each = {"type": "Ref", "qty": qty}
        if thing is not None:
            on_it = _put_that_kind(thing.node)
            return replace(on_it, repeat_for=each, acted_on=thing.named()), rest
        chosen = Body({**_ONE_JUST_MADE}, repeat_for=each, acted_on=UNTOLD)
        return replace(chosen, also=_put_that_kind(PARENT)), rest

    return comb.Parser(go)


def remove_counters(ctx: ParseContext) -> comb.Parser[Body]:
    """ "remove an egg counter from it", "from target creature", "from each creature you
    control"."""

    def body(read: list) -> Body | None:
        count, kind, thing = read
        if not thing.one and thing.said != "group":
            return None  # "from each of up to two", or among them: the words say which
        held = {"counter_type": kind, "count": fixed(count), "target": thing.node}
        if thing.said == "group":
            held["scope"] = {"type": "All"}
        return on(thing, {"type": "RemoveCounter", **held})

    where = comb.alt(one_thing(ctx), group(ctx))
    return map_opt(say("remove", COUNT, COUNTER_NOUN, "from", where), body)


def add_mana(_ctx: ParseContext) -> comb.Parser[Body]:
    """ "add {G}{G}", "add {C}", "add {C}{G}{U}": all of it one color's, none's, or some
    of each."""

    def body(read: list) -> Body | None:
        colors = [color for color in read[0] if color]
        without = len(read[0]) - len(colors)
        if not read[0]:
            return None
        made: dict = {"type": "Fixed", "colors": colors}
        if without and colors:
            made = {"type": "Mixed", "colorless_count": without, "colors": colors}
        elif without:
            made = {"type": "Colorless", "count": fixed(without)}
        return Body({"type": "Mana", "produced": made})

    return map_opt(say("add", PIPS), body)


#: The next main phase behind an attack: every one of a turn but its first is a
#: postcombat main phase (CR 505.1a).
_BEHIND_COMBAT = {
    "type": "AtNextPhaseForPlayer",
    "phase": "PostCombatMain",
    "player": 0,
}


def add_mana_later(ctx: ParseContext) -> comb.Parser[Body]:
    """ "add {R} at the beginning of your next main phase this turn", of an attack."""
    if not ctx.attacks:
        return comb.alt()

    def body(read: list) -> Body:
        mana, *_when = read
        does = {**AT_REST, "effect": mana.effect, "sub_ability": None}
        return Body(later(_BEHIND_COMBAT, does), acted_on=UNTOLD)

    when = "at", "the beginning of", "your next", "main phase", "this turn"
    return say(add_mana(ctx), *when).map(body)


#: "{C}" is colorless (CR 107.4c).
PIPS = comb.many(
    symbols({sign: color for color, sign in MANA_SIGNS.items()} | {"C": None})
)


def counter(_ctx: ParseContext) -> comb.Parser[Body]:
    """ "counter target spell", "counter up to one target spell" (CR 701.6a)."""
    chosen = say("counter", comb.Parser(target_spells))
    return chosen.map(
        lambda read: on(read[0], {"type": "Counter", "target": read[0].node})
    )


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
    """ "choose up to one other target creature that player controls", "choose a
    creature with the least toughness among creatures your opponents control": the
    object and no more; what is done to it stands behind. Phase numbers the choice by
    its place among the instructions, and has "any number of creatures with different
    powers" as a set of its own."""

    def body(read: list) -> Body | None:
        thing = read[0]
        picked = thing.said == "chosen" and "card" not in thing.kinds
        if thing.said != "target" and not picked:
            return None  # a card in a graveyard is another choice to phase
        node = one_of_its_group(thing.node) if picked else thing.node
        done = replace(
            on(thing, {"type": "TargetOnly", "target": node}), declares=ctx.at
        )
        # no target: picked as the instruction is followed (CR 608.2d)
        return done if thing.said == "target" else replace(done, resolves=True)

    def a_set(read: list) -> Body:
        chosen = {"chooser": CONTROLLER, "filter": read[0], "min": 0, "max": None}
        return Body({"type": "ChooseObjectsIntoTrackedSet", **chosen}, acted_on=UNTOLD)

    one = map_opt(so_many(ctx), lambda read: read[1] if read[0] == 1 else None)
    return comb.alt(
        map_opt(say("choose", comb.alt(one_thing(ctx), one)), body),
        say("choose", any_number_apart(ctx)).map(a_set),
    )


def look_at(ctx: ParseContext) -> comb.Parser[Body]:
    """ "Look at target face-down creature": you alone see what it is, once, as the
    instruction is followed (the leave to look at any time is phase's static). A slot of
    ours. A look at a hand or a library is another instruction."""

    def body(read: list) -> Body | None:
        thing = read[0]
        kinds = thing.node.get("filters") or (thing.node,)
        hidden = all(FACE_DOWN in kind.get("properties", ()) for kind in kinds)
        if thing.said != "target" or not hidden:
            return None
        return on(thing, {"type": "LookAtFaceDown", "target": thing.node})

    return map_opt(say("look at", one_thing(ctx)), body)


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

    def by_its_controller(read: list) -> Body | None:
        """ "@'s controller sacrifices it [and draws a card]": "it" is the one object
        named so far. Nobody controls it once it is given up, so what that player does
        next is done by who controlled what the instruction before took (CR 608.2h)."""
        if ctx.last or ctx.event or ctx.guard:
            return None
        gives = _done_by(read[0], _sacrificed(GRANTING, 1))
        return replace(gives, actor=Actor(_ITS_CONTROLLER))

    either = one_or_another(ctx).map(lambda thing: (1, thing))
    many = say(comb.alt(either, so_many(ctx)), comb.opt(lit("of their choice")))
    return comb.alt(
        say("sacrifice", already_named(ctx)).map(its_own),
        map_opt(say(_THE_GRANTERS, "sacrifices it"), by_its_controller),
        _said_of(ctx, "sacrifice", many, of_a_kind),
    )


def transform(ctx: ParseContext) -> comb.Parser[Body]:
    def body(read: list) -> Body:
        held = {"target": read[0].node, "scope": {"type": "Single"}}
        return on(read[0], {"type": "Transform", **held})

    return say("transform", already_named(ctx)).map(body)


#: An amount that is told behind the sentence, or was paid for {X}.
_X = comb.value(X, lit("X"))


def endure(ctx: ParseContext) -> comb.Parser[Body]:
    """ "~ endures 2", "it endures X" (CR 701.63a)."""

    def body(read: list) -> Body:
        thing, much = read
        effect = {"type": "Endure", "amount": fixed(much), "subject": thing.node}
        return on(thing, effect)

    return say(already_named(ctx), "endures", comb.alt(NUMBER, _X)).map(body)


_EACH_CHOOSES = say(one_of(_EACH), "chooses", ARTICLE)


def choose_and_sacrifice(ctx: ParseContext) -> comb.Parser[Body]:
    """ "each opponent chooses a permanent they control that shares a card type with the
    sacrificed permanent and sacrifices it": two instructions of one verb's player."""

    def body(read: tuple[list, list]) -> Body | None:
        (who, _a), (kind,) = read
        if kind.controller is None:
            return None
        effect = {"type": "TargetOnly", "target": kind.node()}
        gives = Body(_sacrificed(PARENT, 1), player_scope=who.scope, acted_on=UNTOLD)
        return Body(
            effect, player_scope=who.scope, declares=ctx.at, also=gives, resolves=True
        )

    def of_theirs() -> comb.Parser[list]:
        theirs = replace(ctx, they="ScopedPlayer")
        one = map_opt(filters(theirs), lambda read: None if read[1] else read[0][0])
        return say(one, "and sacrifices it")

    return map_opt(only_behind(_EACH_CHOOSES, of_theirs), body)


# ── Damage ───────────────────────────────────────────────────────────────────

_OR_A_WALKER = Filter(("Planeswalker",)).node()
#: A player chosen for the damage, alone or as one of the two it may hit.
_A_PLAYER = comb.alt(
    one_of(
        {
            f"{words} or planeswalker": {
                "type": "Or",
                "filters": [who.target, _OR_A_WALKER],
            }
            for words, who in A_TARGET.items()
        }
    ),
    one_of({words: who.target for words, who in A_TARGET.items()}),
).map(lambda node: Thing(node, "player"))


def damage(ctx: ParseContext) -> comb.Parser[Body]:
    """ "~ deals 2 damage to <whom or what>", "it deals damage equal to <amount> to ..."
    and "... damage to ... equal to <amount>", or "[you may] have it deal ...". It names
    two, the source and what it hits, so that nothing tells what "it" is behind it, and
    "that creature" is refused there too (``context._ON_A_TARGET`` does not list
    damage)."""
    players = {"each opponent": "Opponent", "each player": "All"}
    to_each = one_of({w: {"type": f} for w, f in players.items()})
    to_one = [
        comb.value(Thing({"type": "Any"}, "target"), lit("any target")),
        comb.value(Thing(CONTROLLER, "named"), lit("you")),
    ]
    if ctx.player:
        them = [lit("that player"), *([lit("them")] if ctx.last is None else [])]
        to_one.append(comb.value(Thing(ctx.player, "named"), comb.alt(*them)))
    if (hit := ctx.that(PERMANENT_OR_PLAYER)) is not None:
        anyone = comb.value(
            Thing(hit.node, "named"), lit(f"that {PERMANENT_OR_PLAYER}")
        )
        to_one.append(anyone)
    if not ctx.chose:
        to_one.append(_A_PLAYER)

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
        chosen = ctx.group if thing.said == "player" else None
        named = acted_on({"effect": effect})
        return _dealt(source, Body(effect, acted_on=named, declares=chosen))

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
        def go(s: str) -> tuple[list, str] | None:
            found = comb.alt(
                comb.seq(already_named(ctx), comb.tag(" deals ")),
                say(HAS, already_named(ctx), comb.tag("deal ")).map(
                    lambda read: read[1:]
                ),
            ).run(s)
            if found is None:
                return None
            (source, _deals), rest = found
            # "its power" is that of what deals the damage
            its = replace(ctx, last=source.named(), guard=None)
            equal = say("equal to", amount(its, OF_THE_SOURCE)).map(
                lambda read: read[0]
            )
            much = comb.alt(
                say(comb.alt(NUMBER, _X), "damage to", whom),
                say("damage", equal, "to", whom),
                say("damage to", whom, equal).map(lambda r: [r[1], r[0]]),
            ).run(rest)
            return None if much is None else ([source, *much[0]], much[1])

        return comb.Parser(go)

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


#: "5 damage", "X damage", "X plus 1 damage".
_SO_MUCH = comb.alt(
    say("X plus", NUMBER).map(lambda r: {"type": "Offset", "inner": X, "offset": r[0]}),
    NUMBER,
    _X,
)


def damage_again(ctx: ParseContext) -> comb.Parser[Body]:
    """ "~ deals 5 damage", "it deals X plus 1 damage", and no word of whom: said of the
    target the card dealt damage to in the instruction this one takes the place of.
    "It" is what dealt that."""
    if ctx.hit is None:
        return comb.alt()

    def body(read: list) -> Body:
        effect = {"type": "DealDamage", "amount": fixed(read[1]), "target": PARENT}
        return Body(effect, acted_on=UNTOLD)

    return say(comb.alt(lit("~"), lit("it")), "deals", _SO_MUCH, "damage").map(body)


#: Phase's word for what deals the damage, by the object it is.
_DEALT_BY = {"ParentTarget": "Target", "TriggeringSource": "TriggeringSource"}


def _dealt(source: Thing, body: Body) -> Body | None:
    """``body`` with what deals the damage: nothing is named where the card itself does,
    and an object of another kind is not read."""
    if source.node == SELF:
        return body
    by = _DEALT_BY.get(source.node.get("type", ""))
    if by is None:
        return None
    # two objects were named, and "it" may be either
    told = {**body.effect, "damage_source": by}
    return replace(body, effect=told, acted_on=UNTOLD)


# ── Cards of a look, turned face down ───────────────────────────────────────────

#: How many of the cards looked at are cloaked (CR 701.58a).
CLOAKED_OF_THEM = say("cloak", NUMBER, "of them").map(lambda read: read[0])


def cloaked(many: int) -> dict:
    """The ``many`` cards a look kept, cloaked: phase's set of them is the one that
    holds what is exiled too."""
    return {
        "type": "Cloak",
        "target": {"type": "Controller"},
        "count": fixed(many),
        "object_source": EXILED,
        "enters_under": "You",
    }


# ── When it leaves, one instruction ──────────────────────────────────────────


def later(when: dict, does: dict, *, of_a_set: bool = False) -> dict:
    """``does`` done once, when ``when`` comes; ``of_a_set``: with the objects the
    instructions before handed on."""
    waits = {"type": "CreateDelayedTrigger", "condition": when, "effect": does}
    return {**waits, "uses_tracked_set": of_a_set}


def leaves_this_turn(thing: Thing, how: str) -> dict:
    """ "When that creature dies this turn": phase's condition ``how`` for ``thing``."""
    return {"type": how, "filter": thing.node, "lifetime": "ThisTurn"}


def delayed(waits: dict, then: Body) -> Body | None:
    """``then`` done when what phase's condition ``waits`` for happens this turn (CR
    603.7a)."""
    if then.also is not None:
        return None
    body = {**AT_REST, "effect": then.effect, "sub_ability": None, **then.fields()}
    return Body(later(waits, body), acted_on=UNTOLD)


# ── A copy of a spell or an ability ──────────────────────────────────────────

_THAT_CAST = say("that", one_of({"spell": "spell", "ability": "ability"}))
_NEW_TARGETS = comb.seq(comb.tag(". "), doc.OF_THE_COPY)
#: Phase's word on a copy that enters with the loyalty of what was given up for it.
_OF_CASUALTY = "starting_loyalty_from_casualty_sacrifice"


def copy_it(ctx: ParseContext) -> comb.Parser[Body]:
    """ "Copy it.", "copy that spell. You may choose new targets for the copy.": of the
    spell cast or the ability activated in the event (CR 707.10), whose targets the copy
    has unless new ones are chosen (CR 707.10c)."""

    def of(named: Named | None) -> dict | None:
        cast = named is not None and named.node == TRIGGERING
        return named.node if cast and named.kinds & {"spell", "ability"} else None

    it = map_opt(lit("it"), lambda _w: of(ctx.it()))
    that = map_opt(_THAT_CAST, lambda read: of(ctx.that(read[0])))

    def body(read: list) -> Body:
        (_copy, target), chosen = read
        new = "MayChooseNewTargets" if chosen else "KeepOriginalTargets"
        effect = {"type": "CopySpell", "target": target, "retarget": {"type": new}}
        return Body({**effect, _OF_CASUALTY: False}, acted_on=UNTOLD)

    copies = comb.seq(comb.tag("copy "), comb.alt(it, that))
    return comb.seq(copies, comb.opt(_NEW_TARGETS)).map(body)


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


def for_each_who_kept(body: Body, told: tuple[str, int], card: dict) -> Body | None:
    """``body``, an instruction of yours, once for each of the players chosen before who
    did not do as ``told`` with such a ``card``. They all do it at once, so that phase's
    "this way" of an instruction would be any player's: each is asked for their own."""
    if body.effect.get("target") != CONTROLLER or body.fields() or body.also:
        return None  # a second "for each", or a choice of yours, beside it
    (deed, group), axis = told, "Owner" if told[0] == "Discard" else "Controller"
    whose = {"relation": {"type": "All"}, "possession": axis}
    of = {"filter": card, "caused_by": DEEDS[deed]}
    did = {"type": "TrackedSetPossessor", **whose, **of}
    asked = {"type": "ScopedPlayerMatches", "filter": did}
    return replace(
        body,
        effect={**body.effect, "target": {"type": "OriginalController"}},
        player_scope={"type": "DeclaredPlayers", "group": group},
        condition={"type": "Not", "condition": asked},
    )


# ── Unless a player does something else ──────────────────────────────────────


def _mana(read: list) -> dict | None:
    generic, pips = read
    if None in pips or not (generic or pips):
        return None
    cost = {"type": "Cost", "shards": pips, "generic": generic or 0}
    return {"type": "Mana", "cost": cost}


#: "{3}", "{2}{U}", "{W}{W}".
MANA_COST = map_opt(comb.seq(comb.opt(GENERIC_MANA), PIPS), _mana)


def _who_pays(ctx: ParseContext) -> comb.Parser[tuple[dict, bool]]:
    """Who may do something else, as phase names a player, and whether the verb is said
    of a third person ("pays"): the one the words name."""
    arms = [comb.value((CONTROLLER, False), lit("you"))]
    if ctx.player is not None and ctx.actor is None:
        arms.append(comb.value((ctx.player, False), lit("they")))
        arms.append(comb.value((ctx.player, True), lit("that player")))
    arms.append(comb.value((AN_OPPONENT, True), lit("target opponent")))
    chosen = {"its": ctx.it(), **{f"that {kind}'s": ctx.that(kind) for kind in CALLED}}
    theirs = [f"{whose} controller" for whose, one in chosen.items() if _is_target(one)]
    arms += [comb.value((_ITS_CONTROLLER, True), lit(words)) for words in theirs]
    return comb.alt(*arms)


def _is_target(named: Named | None) -> bool:
    return named is not None and named.node == PARENT


#: The card itself, given up.
_SACRIFICED = {"type": "Sacrifice", "target": SELF, "count": 1}


def _done_else(ctx: ParseContext, *, third: bool) -> comb.Parser[dict]:
    """What a player does so that the instruction is not followed, as phase's
    ``AbilityCost``: "pay {3}", "pay mana equal to <amount>", "sacrifice ~", "have ~
    deal 3 damage to them"."""
    pay, sacrifice = ("pays", "sacrifices") if third else ("pay", "sacrifice")
    # "its power" would be of what: the target, or what the player pays for
    counted_ = amount(replace(ctx, last=UNTOLD))
    much = say(pay, "mana equal to", counted_).map(
        lambda read: {"type": "ManaDynamic", "quantity": read[0]}
    )
    itself = map_opt(
        say(sacrifice, already_named(ctx)),
        lambda read: _SACRIFICED if read[0].node == SELF else None,
    )
    them = replace(ctx, player=ANY_PLAYER, last=None, hit=None, chose=True)

    def dealt(body: Body) -> dict | None:
        alone = body.effect.get("target") == ANY_PLAYER and not body.fields()
        return {"type": "EffectCost", "effect": body.effect} if alone else None

    return comb.alt(
        say(pay, MANA_COST).map(lambda read: read[0]),
        much,
        itself,
        map_opt(damage(them), dealt),
    )


def unless_paid(ctx: ParseContext, rest: str) -> tuple[dict, str] | None:
    """The "unless <player> <does something>" behind an instruction (CR 118.12a), as
    phase's ``unless_pay``."""
    who = comb.seq(comb.tag(" unless "), _who_pays(ctx), comb.tag(" ")).run(rest)
    if who is None:
        return None
    (_word, (payer, third), _space), act = who
    cost = _done_else(ctx, third=third).run(act)
    return None if cost is None else ({"cost": cost[0], "payer": payer}, cost[1])


# ── One instruction or another ───────────────────────────────────────────────


def either_of(ctx: ParseContext, first: Body, second: Body) -> Body | None:
    """The one of the two you choose as it is done, "you may" in front of both (CR
    608.2d). Nothing where either has a target, a second "may" or a player who acts:
    whose choice it is, or when, is then another question. Nor "you may <a> or <b>"
    behind an event, which phase types as a cost to pay."""
    may, first = first.optional, replace(first, optional=False)
    plain = all(
        alone == body and chooses_no_target(body)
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
    """The effect of a branch, or of what "you may" do, where phase says that what you
    sacrifice is yours."""
    effect = body.effect
    if effect["type"] != "Sacrifice":
        return effect
    target = effect["target"]
    if kinds := target.get("filters"):
        yours = {**target, "filters": [{**k, "controller": "You"} for k in kinds]}
    elif target["type"] == "Typed":
        yours = {**target, "controller": "You"}
    else:
        return effect  # an object named before is yours already
    return {**effect, "target": yours}


def if_you_may(body: Body) -> Body:
    """``body`` where "you may" stands in front of it (CR 608.2d). Cards taken from
    among those just milled are "up to" so many at phase, which may be none."""
    if body.effect.get("up_to") and body.effect["type"] == "ChangeZone":
        return body
    return replace(body, effect=_yours(body), optional=True)


def chooses_no_target(body: Body) -> bool:
    """Whether ``body`` acts on you, on the card itself, on a group or on what you
    choose as it is done."""
    kind, target = body.effect["type"], body.effect.get("target")
    of_a_group = kind in OF_A_GROUP or body.effect.get("scope") == {"type": "All"}
    return of_a_group or kind == "Sacrifice" or target in (None, CONTROLLER, SELF)


# ── What holds for the rest of the turn ──────────────────────────────────────

#: Phase's restriction on every source, and how long it stands.
_NO_PREVENTION = {
    "type": "DamagePreventionDisabled",
    "source": 0,
    "expiry": {"type": "EndOfTurn"},
}


def no_prevention(ctx: ParseContext) -> comb.Parser[Body]:
    """ "damage can't be prevented this turn" (CR 615.12), and "the damage can't be
    prevented" of what the instruction before dealt, which no "this turn" is behind."""

    def held(of: dict, how_long: str | None) -> comb.Parser[Body]:
        effect = {"type": "AddRestriction", "restriction": {**_NO_PREVENTION, **of}}
        body = Body(effect, duration=how_long)
        return lit("can't be prevented").map(lambda _said: body)

    for_the_turn = held({}, "UntilEndOfTurn")
    any_damage = say("damage", for_the_turn, "this turn")
    dealt = comb.alt()
    if ctx.hit is not None:
        of_this = {"scope": {"type": "SpecificSource", "data": 0}}
        dealt = say("the damage", held(of_this, None))
    return comb.alt(any_damage, dealt).map(lambda read: read[0])


def spells_cost_less(_ctx: ParseContext) -> comb.Parser[Body]:
    """ "instant and sorcery spells you cast this turn cost {1} less to cast": the line
    of a card that says so for good, granted to this one for the turn (CR 611.2a)."""

    def body(read: list) -> Body:
        kinds, less = read
        amount = {"type": "Cost", "shards": [], "generic": less}
        cost = {"mode": "Reduce", "amount": amount, "spell_filter": kinds}
        yours = Filter(("Card",), "You").node()
        line = static({"ModifyCost": cost}, yours, [], None)
        given = {"type": "GrantStaticAbility", "definition": line}
        line["origin"] = "Resolution"
        held = {"static_abilities": [static("Continuous", SELF, [given], None)]}
        lasts = "UntilEndOfTurn"
        effect = {"type": "GenericEffect", **held, "duration": lasts, "target": SELF}
        return Body(effect, duration=lasts)

    cost = say("spells you cast", "this turn", "cost", GENERIC_MANA, "less to cast")
    return say(KINDS_OF_SPELLS, cost).map(lambda read: body([read[0], *read[1]]))


def replaces_for_a_while(ctx: ParseContext) -> comb.Parser[Body]:
    """ "until end of turn, if you would put one or more +1/+1 counters on a creature
    you control, put that many plus one +1/+1 counters on it instead": a line that
    replaces an event, there for a while (CR 611.2a)."""

    def body(read: list) -> Body | None:
        lasts, ((_list, node), *more) = read
        if more:
            return None
        held = {"replacement": node, "target": {"type": "None"}}
        return Body({"type": "AddTargetReplacement", **held}, duration=lasts)

    line = comb.alt(*(arm(ctx) for arm in oracle_replacement.ARMS))
    return map_opt(say(DURATION, ",", line), body)


ARMS: tuple[Arm, ...] = (
    by_a_player,
    put_counters,
    put_counters_on_one,
    for_each_kind,
    remove_counters,
    add_mana_later,
    add_mana,
    counter,
    given_control,
    tap_or_untap,
    destroy,
    choose,
    choose_and_sacrifice,
    look_at,
    copy_it,
    sacrifice,
    transform,
    endure,
    damage,
    no_prevention,
    replaces_for_a_while,
    spells_cost_less,
)
