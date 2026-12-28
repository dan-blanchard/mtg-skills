"""Exile and return (phase: ``oracle_effect/imperative.rs``, the zone-change family):
an object, the zone it goes to, and how it enters."""

from __future__ import annotations

from dataclasses import replace
from itertools import combinations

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
    COLORS,
    COUNT,
    COUNTER_NOUN,
    fixed,
    lit,
    map_opt,
    one_of,
    say,
)
from mtg_utils._card_ir.oracle.oracle_quantity import OF_TWO_COLORS
from mtg_utils._card_ir.oracle.oracle_target import (
    CARD_OF,
    KINDS_OF_CARD,
    Filter,
    Thing,
    already_named,
    filters,
    group,
    joined,
    lies_in,
    one_thing,
)


def _moved(thing: Thing, to: str, ctx: ParseContext, **said: object) -> dict:
    """Phase's zone change, from the zone the words say the card lies in or where the
    event put the object."""
    itself = ctx.event is not None and ctx.event.itself and thing.node == SELF
    lies = lies_in(thing.node) if thing.said != "named" else None
    if itself and ctx.zone == "Graveyard":
        lies = ctx.zone
    stands = ctx.stands if thing.node == SELF else None
    return {
        "type": "ChangeZone",
        "origin": lies or stands,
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

#: How a card is said to be of the color, the type or the pair in turn (CR 105.1,
#: 205.2a, 105.5), and phase's ``IterationCategory``, which has no color pair.
_CATEGORIES = {
    "color": ("of that color", "Color"),
    "card type": ("of that type", "CardType"),
    "color pair": ("that's exactly those colors", None),
}
_ANY_CARD = Filter(("Card",), None, ()).node()


def _of_each(word: str, act: comb.Parser) -> comb.Parser:
    return comb.preceded(comb.seq(lit(f"for each {word}"), comb.tag(", ")), act)


def _one_of_it(word: str) -> comb.Parser[dict]:
    """ "A card of that color from among them": the kind of card, of the cards shown."""
    where = one_of({"them": None, "the revealed cards": None})
    of_it, _category = _CATEGORIES[word]
    said = say(ARTICLE, KINDS_OF_CARD, of_it, "from among", where)
    return said.map(lambda read: read[1])


def for_each_category(ctx: ParseContext) -> comb.Parser[Body]:
    """ "for each color, you may exile a card of that color from among them", "for each
    color, put a +1/+1 counter on a Dragon you control of that color"."""

    def one(word: str) -> comb.Parser[Body]:
        of_it, category = _CATEGORIES[word]

        def body(action: dict) -> Body | None:
            said = {"category": category, "chooser": "Controller", "action": action}
            effect = {"type": "ForEachCategory", **said}
            return Body(effect, acted_on=UNTOLD) if category else None

        def exiled(kinds: dict) -> dict | None:
            pool = {"type": "exile_from_pool", "zone": "Library", "up_to": True}
            return pool if ctx.revealed and kinds == _ANY_CARD else None

        def counters_on(read: list) -> dict | None:
            many, counter, _one, (kinds, _joints) = read
            if len(kinds) != 1 or kinds[0].controller != "You":
                return None
            held = {"target": joined(kinds), "counter_type": counter}
            return {"type": "put_counter", **held, "count": fixed(many)}

        yours = say("put", COUNT, COUNTER_NOUN, "on", ARTICLE, filters(ctx), of_it)
        gone = say("you may exile", _one_of_it(word)).map(lambda read: read[0])
        act = comb.alt(map_opt(gone, exiled), map_opt(yours, counters_on))
        return map_opt(_of_each(word, act), body)

    return comb.alt(*map(one, _CATEGORIES))


_CHOSEN = {"type": "TrackedSetFiltered", "id": 0, "filter": {"type": "Any"}}
#: What was chosen last: the cards shown are a set too, that nobody chose.
_TO_HAND = {"destination": "Hand", "target": {**_CHOSEN, "caused_by": "Chosen"}}


def _one_a_pair(kinds: dict) -> list[dict] | None:
    """A card of exactly two colors is of one pair (CR 105.5), so a choice for each of
    the ten, whose card is taken before the next is made, ends as the text does."""
    if kinds["type"] != "Typed":
        return None
    out: list[dict] = []
    for pair in combinations(COLORS, 2):
        colors = [OF_TWO_COLORS, *({"type": "HasColor", "color": c} for c in pair)]
        of_it = {**kinds, "properties": [*kinds["properties"], *colors]}
        shown = {"type": "And", "filters": [{"type": "LastRevealed"}, of_it]}
        yours = {"zone": "Library", "zone_owner": "Controller", "filter": shown}
        who = {"chooser": "Controller", "candidate_source": "Direct", "up_to": False}
        out.append({"type": "ChooseFromZone", "count": 1, **yours, **who})
        out.append({"type": "ChangeZoneAll", "origin": "Library", **_TO_HAND})
    return out


def _chosen_of_each(word: str) -> comb.Parser[list[dict]]:
    """ "For each color pair, choose a card that's exactly those colors from among
    them". A card may be of several colors or types: ten choices would not end as the
    text does for those, and "choose" is not read of them."""
    kinds = say("choose", _one_of_it(word)).map(lambda read: read[0])
    pairs = _CATEGORIES[word][1] is None
    return _of_each(word, map_opt(kinds, lambda of: _one_a_pair(of) if pairs else None))


ONE_A_PAIR = comb.alt(*map(_chosen_of_each, _CATEGORIES))
#: What is left of the cards shown: phase's own words for it (Amplifire).
CHOSEN_AND_THE_REST = say(
    say("put", one_of({"the chosen cards": None, "those cards": None})),
    say("into your hand", "and the rest", "on the bottom", "of your library"),
    say("in", one_of({"a random": True, "any": False}), "order"),
).map(
    lambda read: {
        "type": "ChangeZoneAll",
        "origin": "Library",
        "destination": "Library",
        "target": {"type": "LastRevealed"},
        "library_position": {"type": "Bottom"},
        "random_order": read[-1][0],
    }
)


_TAPPED_THERE = {"primary_destination": "Battlefield", "primary_enter_tapped": True}
#: The count of a search for two cards, as phase has it.
TWO_AT_MOST = (fixed(2), {"type": "UpTo", "max": fixed(2)})
_PUT_ONE = say("put one", comb.opt(say("of", one_of({"them": 1, "those cards": 1}))))
#: "onto the battlefield tapped and the other into your hand, then shuffle".
_HERE_AND_THERE = say(
    one_of(
        {
            "onto the battlefield tapped": _TAPPED_THERE,
            "into your hand": {"primary_destination": "Hand"},
        }
    ),
    "and the other",
    one_of({"into your hand": "Hand", "into your graveyard": "Graveyard"}),
    ", then shuffle",
).map(lambda read: {**read[0], "primary_count": 1, "rest_destination": read[1]})


def one_and_the_other(s: str) -> tuple[dict, str] | None:
    """ "Put one of them onto the battlefield tapped and the other into your hand, then
    shuffle", of the two cards a search found: phase's ``SearchDestinationSplit``."""
    one = _PUT_ONE.run(s)
    return comb.preceded(comb.tag(" "), _HERE_AND_THERE).run(one[1]) if one else None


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


#: "a creature card put into a graveyard this way", "each card ...": whether it is all
#: of them, and of which kind.
_BURIED_THIS_WAY = say(
    one_of({"each": True, "a": False, "an": False}),
    KINDS_OF_CARD,
    "put into a graveyard",
    "this way",
)


def return_the_destroyed(ctx: ParseContext) -> comb.Parser[Body]:
    """ "return a creature card put into a graveyard this way to the battlefield under
    your control", "return each card ...": of the cards an instruction before
    destroyed, and picked as this one is followed (CR 608.2d)."""
    if not ctx.destroyed:
        return comb.alt()

    def body(read: list) -> Body | None:
        (each, kinds), tapped, under = read
        lies = {"type": "InZone", "zone": "Graveyard"}
        if kinds["type"] != "Typed" or kinds["properties"] or kinds["controller"]:
            return None
        there = {**kinds, "properties": [lies]}
        of = {"type": "TrackedSetFiltered", "id": 0, "filter": there}
        target = {**of, "caused_by": "Destroyed"}
        said: dict = {"origin": "Graveyard", "destination": "Battlefield"}
        said |= {"enters_under": under} if under else {}
        if each:
            tap = {"enter_tapped": True} if tapped else {}
            return Body({"type": "ChangeZoneAll", "target": target, **said, **tap})
        one = _moved(Thing(target, "named", frozenset({"card"})), "Battlefield", ctx)
        moved = {**one, **said, "enter_tapped": tapped is not None}
        return Body(moved, acted_on=UNTOLD, resolves=True)

    said = say(
        "return",
        _BURIED_THIS_WAY,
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


def bury_the_unplayed(ctx: ParseContext) -> comb.Parser[Body]:
    """ "put them into your graveyard", of the cards exiled to be played that still are
    in exile: a card goes to its owner's graveyard whoever puts it there (CR 400.3)."""
    if ctx.unplayed is None:
        return comb.alt()
    them = Thing(ctx.unplayed, "named", frozenset({"card"}))
    body = Body({**_moved(them, "Graveyard", ctx), "origin": "Exile"})
    it = one_of({"it": "one", "them": "many"})
    whose = one_of({"your": "you", "its owner's": "one", "their owners'": "many"})
    yard = one_of({"graveyard": "one", "graveyards": "many"})
    return say("put", it, "into", whose, yard).map(lambda _read: body)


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
    return_to_hand,
    return_to_battlefield,
    return_the_destroyed,
    put_the_card,
    bury_the_unplayed,
    each_returns_all,
)
