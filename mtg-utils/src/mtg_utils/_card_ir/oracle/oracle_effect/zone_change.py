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
    group,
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
    return_to_hand,
    return_to_battlefield,
    put_the_card,
    each_returns_all,
)
