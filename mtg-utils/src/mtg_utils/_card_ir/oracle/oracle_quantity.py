"""What an amount counts: "the number of creatures you control", "its power", "twice"
(phase: ``parser/oracle_quantity.rs``; a wording new to phase goes into its
``oracle_nom/quantity.rs``).

``amount`` reads the words behind "where X is" and "equal to", ``counted`` those behind
"the number of" and "for each". Each gives phase's own node for the amount
(``QuantityExpr``), never how large it is: the card says what is counted, and a number
estimates it. Every form stands in a record of phase's in the field it is written to.
"""

from __future__ import annotations

from collections.abc import Callable

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import (
    DAMAGE_TO_MANY,
    PARENT,
    SELF,
    TRIGGERING,
    ParseContext,
)
from mtg_utils._card_ir.oracle.oracle_nom import (
    ANY_OF,
    CARDS,
    CARDS_LIE,
    COLOR,
    NUMBER,
    bag,
    lit,
    map_opt,
    one_of,
    only_behind,
    say,
    separated,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    CALLED,
    NOUN,
    SPELLS,
    Filter,
    already_named,
    counted_kinds,
    filters,
    joined,
    most_among,
)


def _ref(kind: str, /, **held: object) -> dict:
    """``Ref`` of phase's ``QuantityRef`` of that ``kind``."""
    return {"type": "Ref", "qty": {"type": kind, **held}}


# ── Cards in a zone ──────────────────────────────────────────────────────────

#: Whose cards, and in which zone.
_PLACE = one_of(
    {
        "in your graveyard": ("Graveyard", "Controller"),
        "in your hand": ("Hand", "Controller"),
        "in your library": ("Library", "Controller"),
        "in all graveyards": ("Graveyard", "All"),
        "in your opponents' graveyards": ("Graveyard", "Opponents"),
    }
)
_ZONE = one_of(CARDS_LIE)
#: "Cards you own in exile and in your graveyard": two zones, counted one by one.
_OWNED = say("you own", _ZONE, "and", _ZONE).map(tuple)


def _one_kind(noun: tuple) -> object | None:
    """The one card type or subtype a noun says."""
    types, props, _card = noun
    return types[0] if len(types) == 1 and not props else None


#: "instant and sorcery cards", "cards": the kinds, none where any card is meant.
_KINDS = comb.alt(
    comb.value([], CARDS),
    map_opt(
        separated(NOUN, " and/or ", " and "),
        lambda read: [_one_kind(n) for n in read[0]] if read[0][-1][2] else None,
    ),
)
_CARD = Filter(("Card",))


def _any_of(kinds: list[tuple | None]) -> dict:
    """ "Instant cards, are sorcery cards, and/or have an Adventure": the types as one
    filter, what has an Adventure as another."""
    said = [_one_kind(noun) for noun in kinds if noun is not None]
    adventure = Filter(("Card",), None, ({"type": "HasAdventure"},))
    of_a_type = [Filter(({"AnyOf": said},))] if said else []
    return joined([*of_a_type, *([adventure] if None in kinds else [])])


#: "that are instant cards, sorcery cards, and/or have an Adventure".
_THAT_ARE = comb.preceded(
    comb.tag("that "),
    separated(
        comb.alt(
            comb.value(None, say("have", "an Adventure")),
            comb.preceded(comb.opt(comb.tag("are ")), NOUN),
        ),
        ", and/or ",
        ", ",
        " and/or ",
    ),
).map(lambda read: _any_of(read[0]))


def _in_a_zone(read: list) -> dict | None:
    kinds, where, said = read
    if None in kinds or (kinds and said):
        return None
    zones, scope = where
    held = {"card_types": kinds, **({"filter": said} if said else {}), "scope": scope}
    each = [_ref("ZoneCardCount", zone=zone, **held) for zone in zones]
    return each[0] if len(each) == 1 else {"type": "Sum", "exprs": each}


_IN_A_ZONE = map_opt(
    say(
        _KINDS,
        comb.alt(
            _PLACE.map(lambda at: ((at[0],), at[1])),
            _OWNED.map(lambda zones: (zones, "Owner")),
        ),
        comb.opt(_THAT_ARE),
    ),
    _in_a_zone,
)


def _of_a_keyword(read: list) -> dict | None:
    _cards, keyword, (zone, whose) = read
    if whose != "Controller":
        return None
    kind = {"type": "HasKeywordKind", "value": keyword}
    held = Filter(("Card",), "You", (kind, {"type": "InZone", "zone": zone}))
    return _ref("ObjectCount", filter=held.node())


_KEYWORD_KIND = one_of({"cycling": "Cycling", "flashback": "Flashback"})
#: "with cycling", "with a cycling ability".
_WITH_A_KEYWORD = comb.preceded(
    comb.tag("with "),
    comb.alt(_KEYWORD_KIND, say("a", _KEYWORD_KIND, "ability").map(lambda r: r[0])),
)
#: "Cards with a cycling ability in your graveyard".
_OF_A_KEYWORD = map_opt(say(CARDS, _WITH_A_KEYWORD, _PLACE), _of_a_keyword)

# ── What is counted ──────────────────────────────────────────────────────────


def _objects(ctx: ParseContext) -> comb.Parser[dict]:
    """ "creatures you control", "other artifacts on the battlefield"."""

    def count(read: list) -> dict | None:
        (kinds, _joints), _here = read
        cards = any(_zoned(f) or _CARD.types[0] in f.types for f in kinds)
        return None if cards else _ref("ObjectCount", filter=joined(kinds))

    here = comb.opt(lit("on the battlefield"))
    return map_opt(say(counted_kinds(ctx), here), count)


def _zoned(kind: Filter) -> bool:
    return any(p["type"] == "InZone" for p in kind.properties)


def _colors(ctx: ParseContext) -> comb.Parser[dict]:
    """ "colors among permanents you control", "color among those creatures", which the
    instruction in front called by a filter."""

    def of_the_group(read: list) -> dict | None:
        said = ctx.several
        told = said is not None and said.node != PARENT and read[0] in said.kinds
        return said.node if said is not None and told else None

    whose = comb.alt(
        filters(ctx).map(lambda read: joined(read[0])),
        map_opt(say("those", _SEVERAL), of_the_group),
    )
    said = say(comb.alt(lit("colors"), lit("color")), "among", whose)
    return said.map(
        lambda read: _ref(
            "DistinctColorsAmong", source={"type": "Objects", "filter": read[1]}
        )
    )


#: Phase's ``SharedQuality`` of what objects differ in.
_QUALITIES = {"mana value": "ManaValue", "power": "Power", "color pair": "Color"}
_DIFFER_IN = one_of(_QUALITIES | {f"{said}s": q for said, q in _QUALITIES.items()})
#: "Exactly two colors": a card or permanent of one color pair (CR 105.5).
OF_TWO_COLORS = {"type": "ColorCount", "comparator": "EQ", "count": 2}


def _different(ctx: ParseContext) -> comb.Parser[dict]:
    """ "Different mana values among cards in your graveyard", "for each different power
    among creatures you control", "different color pairs among permanents you control
    that are exactly two colors": of two colors each, so those that differ in their
    colors differ in their pair (CR 105.5)."""

    def count(read: list) -> dict | None:
        differ, (kinds, _joints) = read
        if differ == "Color" and any(OF_TWO_COLORS not in f.properties for f in kinds):
            return None
        return _ref("ObjectCountDistinct", filter=joined(kinds), qualities=[differ])

    return map_opt(say("different", _DIFFER_IN, "among", filters(ctx)), count)


_SEVERAL = one_of({f"{kind}s": kind for kind in CALLED})


def those(ctx: ParseContext) -> comb.Parser[dict]:
    """ "of those creatures": as many as the instruction before acted on, by a kind that
    all of them are."""

    def told(read: list) -> dict | None:
        several = ctx.several.kinds if ctx.several else ()
        return _ref("TrackedSetSize") if read[0] in several else None

    return map_opt(say("of those", _SEVERAL), told)


def _buried(ctx: ParseContext) -> comb.Parser[dict]:
    """ "Creature card put into your graveyard this way": of the cards the instruction
    before moved there."""
    if ctx.this_way != "put into a graveyard":
        return comb.alt()

    def count(read: list) -> dict | None:
        kinds, _joints = read[0]
        one = kinds[0]
        if len(kinds) != 1 or one.controller or one.properties:
            return None
        into = {"filter": one.node(), "destination": "Graveyard"}
        return _ref("FilteredTrackedSetSize", **into)

    whose = one_of(dict.fromkeys(("a", "your", "their"), True))
    where = say("put into", whose, "graveyard this way")
    return map_opt(say(filters(ctx, moved=True), where), count)


def _devoured(ctx: ParseContext) -> comb.Parser[dict]:
    """ "Creature it devoured", "Goblins it devoured": what this permanent sacrificed to
    its devour ability as it entered (CR 702.82b), a slot of ours. Without a filter it
    is every creature; what another object devoured has no form."""

    def count(read: list) -> dict | None:
        (types, props, card), _it = read
        kind = Filter(types, None, props)
        if card:
            return None
        whole = kind == Filter(("Creature",))
        return _ref("DevouredCount", **({} if whole else {"filter": kind.node()}))

    return map_opt(say(NOUN, _itself(ctx), "devoured"), count)


_DOORS_AMONG = say("unlocked", comb.alt(lit("doors"), lit("door")), "among")


def unlocked_doors(ctx: ParseContext) -> comb.Parser[dict]:
    """ "Unlocked doors among Rooms you control": the halves of those that are
    unlocked (CR 709.5c), a slot of ours. A Room may have two."""

    def count(read: tuple) -> dict | None:
        _door, (kinds, _joints) = read
        rooms = all(f.types == ({"Subtype": "Room"},) and not _zoned(f) for f in kinds)
        return _ref("UnlockedDoorCount", filter=joined(kinds)) if rooms else None

    return map_opt(only_behind(_DOORS_AMONG, lambda: filters(ctx)), count)


# ── What happened in a turn ──────────────────────────────────────────────────

#: Phase's ``TurnWindow`` of a count: this turn (it leaves that out), the turn before,
#: whoever's, and two of ours, that begin as your own last turn did, or as it ended.
WINDOW = comb.alt(
    one_of(
        {
            "this turn": None,
            "last turn": "LastTurn",
            "since your last turn": "SinceYourLastTurnEnded",
        }
    ),
    say(
        "since",
        one_of(
            {
                "the beginning of": "SinceYourLastTurnBegan",
                "the end of": "SinceYourLastTurnEnded",
            }
        ),
        "your last turn",
    ).map(lambda read: read[0]),
)


def _in(window: str | None, qty: dict) -> dict:
    return qty if window is None else {**qty, "window": window}


_SPELL_TYPE = one_of(
    {
        **{t.lower(): (t,) for t in ("Creature", "Artifact", "Enchantment")},
        **{f"non{t.lower()}": ({"Non": t},) for t in ("Creature", "Artifact")},
        "instant or sorcery": ("Instant", "Sorcery"),
    }
)


def _of_a_color(read: tuple[list[str], list[str]]) -> tuple[tuple, ...] | None:
    colors, said = read
    if len(set(said)) > 1 or len(set(colors)) != len(colors):
        return None
    return tuple(("Card", {"type": "HasColor", "color": c}) for c in colors)


#: The kinds of a spell, any one of them: its type, or its color.
SPELL_KIND = comb.alt(
    _SPELL_TYPE.map(lambda types: tuple((t, None) for t in types)),
    map_opt(separated(COLOR, *ANY_OF), _of_a_color),
)
_HAND = {"type": "InZone", "zone": "Hand"}


def spells_cast(
    scope: str,
    kinds: tuple[tuple, ...] | None,
    *,
    from_hand: bool = False,
    window: str | None = None,
) -> dict:
    """How many spells of any of ``kinds`` were cast: phase's ``SpellsCast``."""
    hand = (_HAND,) if from_hand else ()
    nodes = [
        Filter((kind,) if kind else (), None, (*hand, *((of,) if of else ()))).node()
        for kind, of in kinds or ((None, None),)
    ]
    qty: dict = {"type": "SpellsCast", "scope": scope}
    if kinds or from_hand:
        one = len(nodes) == 1
        qty["filter"] = nodes[0] if one else {"type": "Or", "filters": nodes}
    return _in(window, qty)


#: "Noncreature spells you've cast this turn".
_SPELLS_CAST = say(comb.opt(SPELL_KIND), SPELLS, "you've cast", WINDOW).map(
    lambda read: {
        "type": "Ref",
        "qty": spells_cast("Controller", read[0], window=read[2]),
    }
)
_ALL_BUT_ONE = comb.tag(" other than the first")


def _spells_you_cast(s: str) -> tuple[dict, str] | None:
    """Those spells, all of them or "other than the first": one fewer, in phase's form
    of "each creature blocking it beyond the first" (Balduvian War-Makers)."""
    cast = _SPELLS_CAST.run(s)
    first = _ALL_BUT_ONE.run(cast[1]) if cast else None
    if cast is None or first is None:
        return cast
    fewer = {"type": "Offset", "inner": cast[0], "offset": -1}
    return {"type": "ClampMin", "inner": fewer, "minimum": 0}, first[1]


def player(controller: str | None) -> dict:
    """A player as phase's records of damage name them."""
    anyone = {"type": "Player"}
    if controller is None:
        return anyone
    return {"type": "And", "filters": [anyone, Filter((), controller).node()]}


def damage_dealt(to: dict, kind: str | None = None, window: str | None = None) -> dict:
    """The damage dealt to an object or a player: phase's ``DamageDealtThisTurn``."""
    only = {"damage_kind": kind} if kind else {}
    anybodys = {"type": "Any"}
    qty = {"type": "DamageDealtThisTurn", "source": anybodys, "target": to, **only}
    return _in(window, qty)


def deeds(kind: str, who: str = "Controller") -> dict:
    """How often a player did something this turn, by phase's count of it."""
    return {"type": "PlayerActionsThisTurn", "player": {"type": who}, "action": kind}


#: A visit is a deed of ours. Phase's count is of what was done: an Attraction visited
#: twice in a turn counts twice there, and is one Attraction by the words.
_DEEDS = comb.value(
    {"type": "Ref", "qty": deeds("VisitAttraction")},
    say(
        comb.alt(lit("Attractions"), lit("Attraction")),
        "you've visited",
        "this turn",
    ),
)


def counted(ctx: ParseContext) -> comb.Parser[dict]:
    """What "the number of" or "for each" counts."""

    def go(s: str) -> tuple[dict, str] | None:  # built where the words come to it
        zones = comb.alt(_IN_A_ZONE, _OF_A_KEYWORD)
        kinds = (
            _buried(ctx),
            _devoured(ctx),
            unlocked_doors(ctx),
            _DEEDS,
            comb.Parser(_spells_you_cast),
            _objects(ctx),
            those(ctx),
        )
        there = comb.alt(_colors(ctx), _different(ctx), *kinds)
        what = comb.alt(zones, there)
        return what.run(s)

    return comb.Parser(go)


# ── The size of an object ────────────────────────────────────────────────────

_SIZE = one_of(
    {"power": "Power", "toughness": "Toughness", "mana value": "ObjectManaValue"}
)
#: "~'s", told apart from the bare "~" by what stands behind it.
_ITS_NAME = comb.value(SELF, comb.tag("~'s"))
_KIND = (*CALLED, "spell")
THAT_ONES = one_of({f"that {kind}'s": kind for kind in _KIND})


#: Phase's ``ObjectScope`` of "its" by the object it stands for, where phase says it by
#: that: of what deals the damage, and behind "where X is". Else it writes "Anaphoric".
OF_THE_SOURCE = {"SelfRef": "Source", "TriggeringSource": "EventSource"}
OF_X = {**OF_THE_SOURCE, "ParentTarget": "Target"}
#: Behind "where X is" phase says "Target" of these, "Demonstrative" of "that card's".
_CALLED_TARGETS = frozenset(CALLED[:2])


def _whose(ctx: ParseContext, its: dict[str, str]) -> comb.Parser[str]:
    """ "its", "~'s", "that creature's", "the sacrificed creature's"."""

    def pronoun(_word: object) -> str | None:
        named = ctx.it()
        return its.get(named.node["type"], "Anaphoric") if named else None

    def that_ones(kind: str) -> str | None:
        named = ctx.that(kind)
        if named is None or named.node not in (PARENT, TRIGGERING):
            return None
        if named.node == TRIGGERING and (its is OF_X or kind == "spell"):
            return "EventSource"
        chosen = named.node == PARENT and its is OF_X
        return "Target" if chosen and kind in _CALLED_TARGETS else "Demonstrative"

    arms = [
        map_opt(one_of(bag(("its", "his", "her"), "")), pronoun),
        _ITS_NAME.map(lambda _self: "Source"),
        map_opt(THAT_ONES, that_ones),
    ]
    if ctx.paid:
        paid = one_of({f"the {ctx.paid} {kind}'s": kind for kind in _KIND})
        arms.append(comb.value("CostPaidObject", paid))
    return comb.alt(*arms)


def _size_of(ctx: ParseContext, its: dict[str, str]) -> comb.Parser[dict]:
    """ "its power", "that card's mana value"."""
    return say(_whose(ctx, its), _SIZE).map(
        lambda read: _ref(read[1], scope={"type": read[0]})
    )


def _size_this_way(ctx: ParseContext) -> comb.Parser[dict]:
    """ "the toughness of the card returned this way", "the power of the creature tapped
    this way": of the one object the instruction before moved, or the cost took."""
    of = comb.seq(comb.tag("the "), _SIZE, comb.tag(" of the "), one_of(bag(_KIND, "")))

    def behind(verb: str | None, made: Callable[[str], dict]) -> comb.Parser[dict]:
        if verb is None:
            return comb.Parser(lambda _s: None)
        said = comb.seq(of, lit(f" {verb} this way"))
        return said.map(lambda read: made(read[0][1]))

    def moved(size: str) -> dict:
        held = {"function": "Sum", "property": _PROPERTY[size]}
        return _ref("PropertyAggregate", **held, source={"type": "TrackedSet"})

    def paid(size: str) -> dict:
        return _ref(size, scope={"type": "CostPaidObject"})

    return comb.alt(behind(ctx.moved_as, moved), behind(ctx.paid, paid))


#: Phase's ``ObjectProperty`` of each size.
_PROPERTY = {"Power": "Power", "Toughness": "Toughness", "ObjectManaValue": "ManaValue"}


# ── The whole amount ─────────────────────────────────────────────────────────

TIMES = one_of({"twice": 2, "three times": 3})


def times(factor: int, counted_: dict) -> dict:
    """``factor`` for each thing counted."""
    if factor == 1:
        return counted_
    return {"type": "Multiply", "factor": factor, "inner": counted_}


#: The fields of an effect that hold how much of it is done, which "for each" behind it
#: multiplies.
_HOW_MUCH = {
    **dict.fromkeys(DAMAGE_TO_MANY, ("amount",)),
    "DealDamage": ("amount",),
    "Discard": ("count",),
    "Draw": ("count",),
    "GainLife": ("amount",),
    "LoseLife": ("amount",),
    "Mill": ("count",),
    "Pump": ("power", "toughness"),
    "PumpAll": ("power", "toughness"),
    "PutCounter": ("count",),
    "PutCounterAll": ("count",),
    "Token": ("count",),
}


def multiplied(effect: dict, counts: dict) -> dict | None:
    """``effect`` once for each thing counted: "+0" stays, and an amount that is no
    printed number is not multiplied."""
    out = dict(effect)
    for name in _HOW_MUCH.get(effect["type"], ()):
        if effect[name].get("type") != "Fixed":
            return None
        number = effect[name]["value"]
        many = times(number, counts)
        a_size = {"type": "Quantity", "value": many}
        if number:
            out[name] = a_size if name in ("power", "toughness") else many
    return out if out != effect else None


def _itself(ctx: ParseContext) -> comb.Parser[dict]:
    return map_opt(already_named(ctx), lambda t: t.node if t.node == SELF else None)


def _times_kicked(ctx: ParseContext) -> comb.Parser[dict]:
    """ "The number of times it was kicked" (CR 702.33d), of the card itself: phase has
    no form for the kicks of another spell."""
    kicked = say("the number of times", _itself(ctx), "was kicked")
    return kicked.map(lambda _read: _ref("KickerCount"))


def _damage_dealt(ctx: ParseContext) -> comb.Parser[dict]:
    """ "The damage dealt to you this turn", "the amount of damage dealt to it this
    turn", of the card itself: no record holds that of another object."""
    to = comb.alt(
        one_of({"you": player("You"), "your opponents": player("Opponent")}),
        _itself(ctx),
    )
    dealt = say("the", comb.opt(lit("amount of")), "damage dealt to", to, "this turn")
    return dealt.map(lambda read: {"type": "Ref", "qty": damage_dealt(read[1])})


#: All the cards of one zone of yours: phase has a word for each.
_ALL_OF = one_of(
    {"cards in your hand": "HandSize", "cards in your graveyard": "GraveyardSize"}
).map(lambda kind: _ref(kind, player={"type": "Controller"}))


def amount(ctx: ParseContext, its: dict[str, str] | None = None) -> comb.Parser[dict]:
    """What stands behind "where X is" and "equal to". ``its``: how phase says "its"
    there (``OF_X``, ``OF_THE_SOURCE``)."""
    return comb.Parser(lambda s: _amount(ctx, its or {}).run(s))


def _amount(ctx: ParseContext, its: dict[str, str]) -> comb.Parser[dict]:
    what = comb.alt(_ALL_OF, counted(ctx))
    many = say("the", comb.opt(lit("total")), "number of", what)
    one = comb.alt(
        many.map(lambda read: read[1]),
        _size_of(ctx, its),
        most_among(ctx).map(lambda read: read[1]),
        _size_this_way(ctx),
        _damage_dealt(ctx),
        _times_kicked(ctx),
    )
    more = say(NUMBER, "plus", one).map(
        lambda read: {"type": "Offset", "inner": read[1], "offset": read[0]}
    )
    return comb.alt(say(TIMES, one).map(lambda read: times(*read)), more, one)


#: Which way a half is rounded, said at its sentence's end (CR 107.1a).
ROUNDED = say(",", "rounded", one_of({"down": "Down", "up": "Up"})).map(
    lambda read: read[0]
)


def half(amount: dict, rounding: str) -> dict:
    """ "Half that many, rounded down" (CR 107.1a)."""
    divided = {"type": "DivideRounded", "inner": amount, "divisor": 2}
    return {**divided, "rounding": rounding}
