"""Exile and return (phase: ``oracle_effect/imperative.rs``, the zone-change family):
an object, the zone it goes to, and how it enters."""

from __future__ import annotations

from dataclasses import replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import EXILED, SELF, Named, ParseContext
from mtg_utils._card_ir.oracle.oracle_effect.body import Arm, Body, on
from mtg_utils._card_ir.oracle.oracle_nom import lit, map_opt, one_of, say
from mtg_utils._card_ir.oracle.oracle_target import Thing, group, one_thing


def _moved(thing: Thing, to: str, ctx: ParseContext, **said: object) -> dict:
    """Phase's zone change, from the graveyard where the words say "card" or where the
    event put the object there."""
    itself = ctx.event is not None and ctx.event.itself and thing.node == SELF
    yard = thing.said != "named" and "card" in thing.kinds
    yard = yard or (itself and ctx.zone == "Graveyard")
    return {
        "type": "ChangeZone",
        "origin": "Graveyard" if yard else None,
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


_HOME = one_of({"to its owner's hand": 1, "to their owners' hands": 2})
#: Whose control a card returned to the battlefield enters under. Where nothing is
#: said it is the player's the effect instructs (CR 110.2a).
_UNDER = one_of({"under your control": "You", "under its owner's control": None})


def return_to_hand(ctx: ParseContext) -> comb.Parser[Body]:
    """ "return it to its owner's hand", "return target creature card from your
    graveyard to your hand"."""

    def home(read: list) -> Body | None:
        thing, hands = read
        many = thing.said == "group" or not thing.one
        if "card" in thing.kinds or many != (hands == 2):
            return None
        if thing.said == "group":
            return on(thing, {"type": "BounceAll", "target": thing.node})
        return on(thing, {"type": "Bounce", "target": thing.node, "destination": None})

    def from_the_yard(read: list) -> Body | None:
        thing = read[0]
        if "card" not in thing.kinds or thing.said != "target":
            return None
        return on(thing, _moved(thing, "Hand", ctx))

    what = comb.alt(one_thing(ctx), group(ctx))
    return comb.alt(
        map_opt(say("return", what, _HOME), home),
        map_opt(say("return", one_thing(ctx), "to your hand"), from_the_yard),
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


ARMS: tuple[Arm, ...] = (exile, return_to_hand, return_to_battlefield)
