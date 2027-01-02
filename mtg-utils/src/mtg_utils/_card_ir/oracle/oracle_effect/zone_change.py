"""Exile and return (phase: ``oracle_effect/imperative.rs``, the zone-change family):
an object, the zone it goes to, and how it enters."""

from __future__ import annotations

from dataclasses import replace
from itertools import combinations

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import (
    EXILED,
    PARENT,
    SELF,
    UNTOLD,
    Named,
    ParseContext,
    kinds_of,
)
from mtg_utils._card_ir.oracle.oracle_effect.body import Arm, Body, on
from mtg_utils._card_ir.oracle.oracle_effect.imperative import A_TARGET
from mtg_utils._card_ir.oracle.oracle_nom import (
    AMOUNT,
    ARTICLE,
    COLORS,
    COUNT,
    COUNTER_NOUN,
    NUMBER,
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


def _told_by_what_was_done(ctx: ParseContext) -> comb.Parser[Thing]:
    """ "The sacrificed card", of the cost; "the exiled card", which an ability of the
    card itself exiled before (CR 607.2a), where nothing else was named since."""
    arms = []
    if ctx.sacrificed:
        arms.append(comb.value(Thing(_PAID, "named"), lit("the sacrificed card")))
    if ctx.last is None and ctx.event is None:
        arms.append(comb.value(Thing(_EXILED_BY_IT, "named"), lit("the exiled card")))
    return comb.alt(*arms)


_PAID, _EXILED_BY_IT = {"type": "CostPaidObject"}, {"type": "ExiledBySource"}
_WHOSE = one_of({"your": "You", "their owner's": None, "their owners'": None})
_THEIR_HANDS = one_of({"their owner's hand": "Hand", "their owners' hands": "Hand"})
#: Where two objects go by one verb: the zone, and whose control they enter under.
_BOTH_GO = comb.alt(
    say("to the battlefield", "under", _WHOSE, "control").map(
        lambda read: ("Battlefield", read[0])
    ),
    say("to", _THEIR_HANDS).map(lambda read: (read[0], None)),
)


def _goes(thing: Thing, to: str, under: str | None, ctx: ParseContext) -> dict:
    """The one instruction that returns ``thing``, by phase's form for what it is: a
    card in exile, one that was sacrificed, or a permanent that goes to a hand."""
    entering = {"enters_under": under} if under else {}
    if thing.node == _EXILED_BY_IT:
        zones = {"origin": "Exile", "destination": to}
        return {"type": "ChangeZoneAll", **zones, "target": thing.node, **entering}
    if thing.node == _PAID:
        return {**_moved(thing, to, ctx, **entering), "origin": None}
    if to == "Hand":
        return {"type": "Bounce", "target": thing.node, "destination": None}
    return _moved(thing, to, ctx, **entering)


def return_it_and_the_other(ctx: ParseContext) -> comb.Parser[Body]:
    """ "Return that card and the sacrificed card to the battlefield under your
    control", "return ~ and the exiled card to their owner's hand": two objects named
    before, by what they are or by what was done to them, and one instruction for
    each."""
    named = comb.alt(_told_by_what_was_done(ctx), already_named(ctx))

    def go(s: str) -> tuple[Body, str] | None:
        first = comb.seq(comb.tag("return "), named, comb.tag(" and ")).run(s)
        second = first and say(named, _BOTH_GO).run(first[1])
        if first is None or second is None:
            return None
        (_return, one, _and), left = first
        (other, (to, under)), rest = second
        elsewhere = "card" in one.kinds or "card" in other.kinds
        if one.node == other.node or (to == "Hand" and elsewhere):
            return None  # a card that lies elsewhere goes to a hand by another form
        does = [Body(_goes(it, to, under, ctx), acted_on=UNTOLD) for it in (one, other)]
        behind = replace(does[1], left=len(left), listed=True)
        return replace(does[0], also=behind), rest

    return comb.Parser(go)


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


#: How many of the cards just milled: phase lets you take fewer of them however the
#: words are put, and says the most where it is not one.
_SO_MANY_MILLED = comb.alt(
    comb.value(None, ARTICLE),
    say("up to", NUMBER).map(lambda read: {"min": 0, "max": fixed(read[0])}),
    comb.value({"min": 0, "max": None}, lit("any number of")),
)
_THESE = ("them", "those cards", "the milled cards")
_MILLED_THIS_WAY = say("the cards", "milled this way")
_AMONG_THE_MILLED = say(
    "from among",
    comb.alt(
        comb.value({"caused_by": "Milled"}, _MILLED_THIS_WAY),
        one_of({words: {} for words in _THESE}),
    ),
)
#: Where they go: the zone, and whether they are tapped there.
_TAKEN_TO = comb.alt(
    comb.value(("Hand", False), comb.alt(lit("into your hand"), lit("to your hand"))),
    say("onto the battlefield", comb.opt(lit("tapped"))).map(
        lambda read: ("Battlefield", read[0] is not None)
    ),
)


def take_of_the_milled(ctx: ParseContext) -> comb.Parser[Body]:
    """ "put up to two land cards from among them into your hand": of the cards the
    instruction before milled."""
    if not ctx.milled:
        return comb.alt()

    def body(read: list) -> Body:
        _verb, many, kinds, (them,), (to, tapped) = read
        those = {"type": "TrackedSetFiltered", "id": 0, "filter": kinds, **them}
        moved = _moved(Thing(those, "named"), to, ctx, enter_tapped=tapped, up_to=True)
        several = many is not None
        return Body(moved, multi_target=many, acted_on=UNTOLD, resolves=several)

    verb = one_of({"put": None, "return": None})
    return say(verb, _SO_MANY_MILLED, KINDS_OF_CARD, _AMONG_THE_MILLED, _TAKEN_TO).map(
        body
    )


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


#: What a player does with a card of theirs, from where, and where it goes.
_WITH_THEIR_CARD = {
    "exile": say(
        CARD_OF, "from their", one_of({"hand": "Hand", "graveyard": "Graveyard"})
    ).map(lambda read: (read[0], read[1], "Exile")),
    "put": say(CARD_OF, "from their hand", "onto the battlefield").map(
        lambda read: (read[0], "Hand", "Battlefield")
    ),
}


_DONE_WITH_IT = say(
    one_of(A_TARGET),
    comb.alt(
        *(
            arm
            for verb, card in _WITH_THEIR_CARD.items()
            for arm in (
                say(f"may {verb}", ARTICLE, card).map(lambda read: (True, read[-1])),
                say(f"{verb}s", ARTICLE, card).map(lambda read: (False, read[-1])),
            )
        )
    ),
)


def with_a_card_of_theirs(ctx: ParseContext) -> comb.Parser[Body]:
    """ "target opponent exiles a card from their hand", "target opponent may put a
    creature card from their hand onto the battlefield": the player is chosen first, and
    picks the card as it is done (CR 608.2d)."""
    if ctx.chose:
        return comb.alt()

    def body(read: list) -> Body:
        who, (may, (kinds, lies, to)) = read
        theirs = {"type": "Owned", "controller": "ScopedPlayer"}
        card = Filter(kinds, None, (theirs, {"type": "InZone", "zone": lies})).node()
        effect = {
            **_moved(Thing(card, "named"), to, ctx),
            "actor": {"Player": {"player": PARENT}},
            "origin": lies,
        }
        asked = {"type": "DeclaredPlayer", "group": 0} if may else None
        moved = Body(
            effect, acted_on=UNTOLD, optional=may, offered_to=asked, resolves=True
        )
        return Body(
            {"type": "TargetOnly", "target": who.target}, declares=0, also=moved
        )

    return _DONE_WITH_IT.map(body)


ARMS: tuple[Arm, ...] = (
    return_it_and_the_other,
    exile,
    with_a_card_of_theirs,
    exile_the_top,
    for_each_category,
    return_to_hand,
    return_to_battlefield,
    return_the_destroyed,
    put_the_card,
    take_of_the_milled,
    bury_the_unplayed,
    each_returns_all,
)
