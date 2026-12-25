"""Exile and return (phase: ``oracle_effect/imperative.rs``, the zone-change family):
an object, the zone it goes to, and how it enters."""

from __future__ import annotations

from dataclasses import replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import (
    EXILED,
    SELF,
    UNTOLD,
    Named,
    ParseContext,
    kinds_of,
)
from mtg_utils._card_ir.oracle.oracle_effect.body import Arm, Body, on
from mtg_utils._card_ir.oracle.oracle_nom import (
    AMOUNT,
    ARTICLE,
    COUNT,
    COUNTER_NOUN,
    fixed,
    lit,
    map_opt,
    one_of,
    say,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    CARD_OF,
    Filter,
    Thing,
    already_named,
    filters,
    group,
    joined,
    one_thing,
)


def _moved(thing: Thing, to: str, ctx: ParseContext, **said: object) -> dict:
    """Phase's zone change, from the graveyard where the words say "card" or where the
    event put the object there."""
    itself = ctx.event is not None and ctx.event.itself and thing.node == SELF
    yard = thing.said != "named" and "card" in thing.kinds
    yard = yard or (itself and ctx.zone == "Graveyard")
    stands = ctx.stands if thing.node == SELF else None
    return {
        "type": "ChangeZone",
        "origin": "Graveyard" if yard else stands,
        "destination": to,
        "target": thing.node,
        "owner_library": False,
        "enter_transformed": False,
        "enter_tapped": False,
        "enters_attacking": False,
        **said,
    }


def exile(ctx: ParseContext) -> comb.Parser[Body]:
    """ "exile target creature [until ~ leaves the battlefield]"."""

    def body(read: list) -> Body | None:
        thing, until = read
        every = thing.said == "group"
        effect = _moved(thing, "Exile", ctx)
        if every:
            zones = {"origin": effect["origin"], "destination": "Exile"}
            effect = {"type": "ChangeZoneAll", **zones, "target": thing.node}
        gone = on(thing, effect, duration=until)
        if thing.said == "target" and gone.acted_on is not None:
            return replace(gone, acted_on=Named(EXILED, thing.kinds | {"card"}))
        return gone

    leaves = say("until", "~", "leaves the battlefield")
    until = comb.opt(comb.value("UntilHostLeavesPlay", leaves))
    what = comb.alt(one_thing(ctx), group(ctx))
    return map_opt(say("exile", what, until), body)


def exile_the_top(_ctx: ParseContext) -> comb.Parser[Body]:
    """ "exile the top two cards of your library"."""

    def body(read: list) -> Body:
        many = read[0]
        you = {"type": "Controller"}
        top = {"player": you, "count": fixed(many), "position": {"type": "Top"}}
        return Body({"type": "ExileTop", **top}, acted_on=UNTOLD)

    one = comb.value(1, lit("card"))
    several = say(AMOUNT, "cards").map(lambda read: read[0])
    return say("exile the top", comb.alt(one, several), "of your library").map(body)


# ── One for each color, card type or color pair ──────────────────────────────

#: Phase's ``IterationCategory``, and how a card is said to be of the one in turn (CR
#: 105.1, 205.2a, 105.5). A color pair is a slot of ours.
_CATEGORIES = {
    "color": ("Color", "of that color"),
    "card type": ("CardType", "of that type"),
    "color pair": ("ColorPair", "that's exactly those colors"),
}
#: Phase's number for the cards an instruction chooses: the first of its ability.
_THE_CHOSEN = 1


def for_each_category(ctx: ParseContext) -> comb.Parser[Body]:
    """ "for each color, you may exile a card of that color from among them", "for each
    color, put a +1/+1 counter on a Dragon you control of that color", "for each color
    pair, choose a card that's exactly those colors from among them"."""

    def each(category: str, of_it: str) -> comb.Parser[Body]:
        def body(action: dict) -> Body:
            said = {"category": category, "chooser": "Controller", "action": action}
            chosen = action["type"] == "choose_from_pool"
            effect = {"type": "ForEachCategory", **said}
            result = _THE_CHOSEN if chosen else None
            return Body(effect, acted_on=UNTOLD, result=result)

        def counters_on(read: list) -> dict | None:
            many, counter, _one, (kinds, _joints) = read
            if len(kinds) != 1 or kinds[0].controller != "You":
                return None
            held = {"target": joined(kinds), "counter_type": counter}
            return {"type": "put_counter", **held, "count": fixed(many)}

        where = one_of({"them": None, "the revealed cards": None})
        card = say(ARTICLE, "card", of_it, "from among", where)
        exiled = {"type": "exile_from_pool", "zone": "Library", "up_to": True}
        chosen = {"type": "choose_from_pool", "up_to": False}
        of_the_pool = comb.alt(
            comb.value(exiled, say("you may exile", card)),
            comb.value(chosen, say("choose", card)),
        )
        yours = say("put", COUNT, COUNTER_NOUN, "on", ARTICLE, filters(ctx), of_it)
        grown = map_opt(yours, counters_on)
        return (comb.alt(of_the_pool, grown) if ctx.revealed else grown).map(body)

    def one(word: str) -> comb.Parser[Body]:
        said = each(*_CATEGORIES[word])
        return comb.preceded(comb.seq(lit(f"for each {word}"), comb.tag(", ")), said)

    return comb.alt(*map(one, _CATEGORIES))


def the_chosen_and_the_rest(ctx: ParseContext) -> comb.Parser[Body]:
    """ "put the chosen cards into your hand and the rest on the bottom of your library
    in a random order": both sides of the choice made before."""

    def side(which: str, **to: object) -> Body:
        target = {"type": "ChoiceResult"}
        effect = {"type": "ChangeZoneAll", "origin": "Library", **to, "target": target}
        takes = None if ctx.result is None else (ctx.result, which)
        return Body(effect, acted_on=UNTOLD, takes=takes)

    def body(read: list) -> Body | None:
        order = read[-1][0]
        down = {"library_position": {"type": "Bottom"}, "random_order": order}
        rest = side("Unchosen", destination="Library", **down)
        both = replace(side("Chosen", destination="Hand"), also=rest)
        return None if ctx.result is None else both

    which = one_of({"the chosen cards": None, "those cards": None})
    order = say("in", one_of({"a random": True, "any": False}), "order")
    to_hand = say("put", which, "into your hand", "and the rest")
    return map_opt(say(to_hand, "on the bottom", "of your library", order), body)


_HOME = one_of({"to its owner's hand": 1, "to their owners' hands": 2})
#: Whose control a card returned to the battlefield enters under. Where nothing is
#: said it is the player's the effect instructs (CR 110.2a).
_UNDER = one_of({"under your control": "You", "under its owner's control": None})


def return_to_hand(ctx: ParseContext) -> comb.Parser[Body]:
    """ "return it to its owner's hand", "return target creature card from your
    graveyard to your hand", "... from a graveyard to its owner's hand"."""

    def home(read: list) -> Body | None:
        thing, hands = read
        many = thing.said == "group" or not thing.one
        kinds = thing.node.get("filters") or [thing.node]
        lies_elsewhere = all(kinds_of(kind) >= {"card"} for kind in kinds)
        if lies_elsewhere or many != (hands == 2):
            return None
        if thing.said == "group":
            return on(thing, {"type": "BounceAll", "target": thing.node})
        return on(thing, {"type": "Bounce", "target": thing.node, "destination": None})

    def from_the_yard(read: list) -> Body | None:
        thing, yours = read
        if "card" not in thing.kinds or thing.said != "target":
            return None
        if not (yours or thing.one):
            return None
        return on(thing, _moved(thing, "Hand", ctx))

    what = comb.alt(one_thing(ctx), group(ctx))
    to_hand = one_of({"to your hand": True, "to its owner's hand": False})
    return comb.alt(
        map_opt(say("return", what, _HOME), home),
        map_opt(say("return", one_thing(ctx), to_hand), from_the_yard),
    )


def return_to_battlefield(ctx: ParseContext) -> comb.Parser[Body]:
    """ "return it to the battlefield [tapped] [under your control]"."""

    def body(read: list) -> Body | None:
        thing, tapped, under = read
        said: dict = {"enter_tapped": tapped is not None}
        if under:
            said["enters_under"] = under
        return on(thing, _moved(thing, "Battlefield", ctx, **said))

    said = say(
        "return",
        one_thing(ctx),
        "to the battlefield",
        comb.opt(lit("tapped")),
        comb.opt(_UNDER),
    )
    return map_opt(said, body)


def put_the_card(ctx: ParseContext) -> comb.Parser[Body]:
    """ "put it onto the battlefield", "into your graveyard": the card itself, in the
    zone an "if" said it is in."""

    def body(read: list) -> Body | None:
        thing, to = read
        if thing.node != SELF or ctx.stands is None:
            return None
        return on(thing, _moved(thing, to, ctx))

    where = {"onto the battlefield": "Battlefield", "into your graveyard": "Graveyard"}
    return map_opt(say("put", already_named(ctx), one_of(where)), body)


def each_returns_all(_ctx: ParseContext) -> comb.Parser[Body]:
    """ "each player returns all creature cards from their graveyard to the
    battlefield"."""

    def body(read: list) -> Body:
        whose = {"type": "Owned", "controller": "ScopedPlayer"}
        there = (whose, {"type": "InZone", "zone": "Graveyard"})
        zones = {"origin": "Graveyard", "destination": "Battlefield"}
        target = Filter(read[0], None, there).node()
        effect = {"type": "ChangeZoneAll", **zones, "target": target}
        return Body(effect, player_scope={"type": "All"})

    returns = say("each player returns all", CARD_OF)
    return say(returns, "from their graveyard", "to the battlefield").map(
        lambda read: body(read[0])
    )


ARMS: tuple[Arm, ...] = (
    exile,
    exile_the_top,
    for_each_category,
    the_chosen_and_the_rest,
    return_to_hand,
    return_to_battlefield,
    put_the_card,
    each_returns_all,
)
