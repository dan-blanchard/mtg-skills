"""The phrase that says which objects (phase: ``parser/oracle_target.rs``).

``<how many> <adjectives> <kinds> <whose, where, with what>``, or a word for an object
already named ("~", "it", "that creature", ``context``). Written as phase's
``TargetFilter``: one ``Typed`` a kind, several under an ``Or``. A target is chosen as
the spell or ability is put on the stack (CR 115.1); ``each`` and ``all`` choose none.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.oracle.context import (
    GRANTING,
    PARENT,
    SELF,
    TRIGGERING,
    UNTOLD,
    Named,
    ParseContext,
    kinds_of,
)
from mtg_utils._card_ir.oracle.oracle_nom import (
    ALL_OF,
    ANY_COUNTER_NOUN,
    ANY_OF,
    ARTICLE,
    BOUND,
    CARDS,
    COLOR,
    COLORS,
    COUNT,
    GRANTER,
    KEYWORD,
    NUMBER,
    PERMANENT_TYPES,
    SPELL_TYPES,
    SUBTYPE,
    TOKENS,
    X,
    fixed,
    lit,
    map_opt,
    one_of,
    only_behind,
    say,
    separated,
)


@dataclass(frozen=True)
class Filter:
    """One kind of object: phase's ``TypedFilter``."""

    types: tuple = ()
    controller: str | dict | None = None
    properties: tuple = ()

    def node(self) -> dict:
        return {
            "type": "Typed",
            "type_filters": list(self.types),
            "controller": self.controller,
            "properties": list(self.properties),
        }


@dataclass(frozen=True)
class Thing:
    """The object a phrase says: ``node`` as phase writes it. ``said``: "named" (it was
    named before), "target", "player" (a player chosen, alone or as one of two it may
    be), "chosen" ("a creature you control", CR 608.2d), "group" ("each", "all").
    ``multi``: how many targets, where not one."""

    node: dict
    said: str
    kinds: frozenset[str] = frozenset()
    multi: dict | None = None

    @property
    def bearer(self) -> bool:
        """ "Enchanted creature", "equipped creature": phase writes it as a filter."""
        return self.said == "named" and self.node["type"] == "Typed"

    @property
    def one(self) -> bool:
        top = (self.multi or {}).get("max", fixed(1))
        return self.said != "group" and top == fixed(1)

    def named(self) -> Named:
        """What the next instruction may call "it": of several, or of one that was not
        chosen as a target, nothing we can tell."""
        if self.said == "named":
            return Named(self.node, self.kinds)
        one_target = self.said == "target" and self.one
        return Named(PARENT, self.kinds) if one_target else UNTOLD


def _prop(kind: str, /, **held: object) -> dict:
    return {"type": kind, **held}


# ── The words before the noun ────────────────────────────────────────────────

_NON_TYPES = {f"non{t.lower()}": {"Non": t} for t in (*PERMANENT_TYPES, *SPELL_TYPES)}
_NON_COLORS = {f"non{c.lower()}": _prop("NotColor", color=c) for c in COLORS}
#: An object with its face down (CR 708.2).
FACE_DOWN = _prop("FaceDown")
#: The adjectives one object is said to be ("if it's tapped"), with the property each
#: adds, phase's ``FilterProp``.
STATES_OF_ONE = {
    "tapped": _prop("Tapped"),
    "untapped": _prop("Untapped"),
    "attacking": _prop("Attacking"),
    "legendary": _prop("HasSupertype", value="Legendary"),
    "enchanted": _prop("HasAttachment", kind="Aura"),
    "equipped": _prop("HasAttachment", kind="Equipment"),
    "renowned": _prop("Renowned"),
}
#: How many colors an object has (CR 105.2).
COLOR_COUNT = one_of(
    {
        "colorless": _prop("ColorCount", comparator="EQ", count=0),
        "multicolored": _prop("ColorCount", comparator="GE", count=2),
    }
)
#: One adjective in front of a noun: those and the rest. "Target enchanted creature" and
#: "equipped creatures you control" are any with an Aura or an Equipment on them (CR
#: 303.4b, 301.5a), while a bare "enchanted creature" is the one this card is attached
#: to (``_BEARER``).
_STATES = {
    **STATES_OF_ONE,
    "modified": _prop("Modified"),
    "blocking": _prop("Blocking"),
    "nontoken": _prop("NonToken"),
    "nonlegendary": _prop("NotSupertype", value="Legendary"),
    "basic": _prop("HasSupertype", value="Basic"),
    "nonbasic": _prop("NotSupertype", value="Basic"),
    # a slot of ours: any card with two faces, whichever is up (CR 712.1)
    "double-faced": _prop("DoubleFaced"),
    "face-down": FACE_DOWN,
    **_NON_COLORS,
}
_ADJECTIVE = comb.alt(
    one_of(_STATES),
    COLOR_COUNT,
    COLOR.map(lambda color: _prop("HasColor", color=color)),
)


def _any_one(read: tuple[list[dict], list[str]]) -> list[dict] | None:
    """The adjectives of a list of which any one is enough: a list by commas alone is
    said of the object as a whole."""
    states, joints = read
    listed = ", " in joints or ", or " in joints
    return None if listed and joints[-1] != ", or " else states


#: "tapped", "attacking or blocking", "white and/or blue", "attacking, blocking, or
#: tapped": any one of the values.
_EITHER = map_opt(separated(_ADJECTIVE, ", or ", ", ", *ANY_OF), _any_one)
#: "noncreature permanent"; "noncreature, nonland", "nonblack, nonland permanent".
_NON = separated(one_of({**_NON_TYPES, **_NON_COLORS}), ", ")
_NON_TYPE = one_of(_NON_TYPES).map(lambda one: [one])
_SEVERAL_NON = map_opt(_NON, lambda read: read[0] if read[1] else None)


# ── The noun ─────────────────────────────────────────────────────────────────


def _plural(words: tuple[str, ...]) -> dict[str, str]:
    said = {w.lower(): w for w in words}
    more = {f"{w.lower()}s": w for w in words if w != "Sorcery"}
    return {**said, **more, "sorceries": "Sorcery"}


_TYPE = one_of(_plural((*PERMANENT_TYPES, *SPELL_TYPES, "Permanent")))
_OUTLAWS = ("Assassin", "Mercenary", "Pirate", "Rogue", "Warlock")
#: A subtype, or a word of the rules for any of several (CR 700.12).
_SUBTYPED = comb.alt(
    SUBTYPE.map(lambda name: {"Subtype": name}),
    comb.value(
        {"AnyOf": [{"Subtype": name} for name in _OUTLAWS]},
        comb.alt(lit("outlaws"), lit("outlaw")),
    ),
)


def _noun(read: list) -> tuple[tuple, tuple, bool] | None:
    """The types, the properties and whether a card is meant, of "Goblin creature
    token", "artifact creature", "creature card", "Goblin", "card"."""
    subtype, first, second, token, card = read
    held = tuple(kind for kind in (first, second, subtype) if kind)
    if not held and not card and not token:
        return None
    bare = ("Card",) if card else ()  # "a token" says no type
    return held or bare, (_prop("Token"),) if token else (), bool(card)


#: A designation a permanent can have (CR 701.54b): a slot of ours, phase asks it of the
#: source of an ability alone.
RING_BEARER = _prop("IsRingBearer")
_RING_BEARER = comb.value(
    (("Permanent",), (RING_BEARER,), False),
    comb.alt(lit("Ring-bearers"), lit("Ring-bearer")),
)
NOUN = comb.alt(
    _RING_BEARER,
    map_opt(
        say(*map(comb.opt, (_SUBTYPED, _TYPE, _TYPE, TOKENS, CARDS))),
        _noun,
    ),
)


def _card(read: tuple[tuple, tuple, bool]) -> tuple | None:
    types, props, card = read
    return types if card and not props else None


#: The types of a noun that says "card" and nothing else of it.
CARD_OF = map_opt(NOUN, _card)
_NOUNS = separated(NOUN, ", and/or ", ", or ", ", ", " and/or ", " or ", " and ")


def _cards(read: tuple[list[list], list[str]]) -> dict | None:
    """The kinds of a card taken out of others, any one of them. An adjective in front
    of the first of several does not tell whether it is said of the others too."""
    said, _joints = read
    states = [state for state, _noun_said in said]
    nouns = [noun for _state, noun in said]
    held = [card or token for _types, token, card in nouns]
    if any(states[:-1]) or any(held[:-1]) or not nouns[-1][2] or nouns[-1][1]:
        return None
    kinds = [types for types, _token, _card in _of_the_last(nouns) or ()]
    props = [(state,) if state else () for state in states]
    found = [Filter(k, None, p) for k, p in zip(kinds, props, strict=False)]
    return joined(found) if found else None


#: "creature card", "land or double-faced card": the kinds a card is one of, in front of
#: "from among them".
KINDS_OF_CARD = map_opt(
    separated(say(comb.opt(_ADJECTIVE), NOUN), ", and/or ", ", or ", ", ", *ANY_OF),
    _cards,
)

# ── The words after the noun ─────────────────────────────────────────────────

#: Whose, by phase's ``ControllerRef``. "You don't control" is an opponent's, as phase
#: writes it.
_WHOSE: comb.Parser[str | dict] = one_of(
    {
        "you control": "You",
        "an opponent controls": "Opponent",
        "your opponents control": "Opponent",
        "you don't control": "Opponent",
    }
)


def _controller(ctx: ParseContext) -> comb.Parser[str | dict]:
    """Whose, "that player controls" among them where one player was named before."""
    if ctx.they is not None:
        return comb.value(ctx.they, lit("they control"))
    owner = ctx.that_players()
    if owner is None:
        return _WHOSE
    return comb.alt(_WHOSE, comb.value(owner, lit("that player controls")))


def _sized(read: list) -> dict:
    stat, (comparator, bound) = read
    if stat == "Cmc":
        return _prop("Cmc", comparator=comparator, value=fixed(bound))
    held = {"stat": stat, "scope": "Current", "comparator": comparator}
    return _prop("PtComparison", **held, value=fixed(bound))


#: "with power 4 or greater", "with flying", "with a +1/+1 counter on it".
_SIZES = {"power": "Power", "toughness": "Toughness", "mana value": "Cmc"}
_SIZE = say(one_of(_SIZES), BOUND).map(_sized)
#: "power is 4 or greater".
SIZE_IS = say(one_of(_SIZES), "is", BOUND).map(_sized)
ON_THEM = comb.alt(*(say("on", w) for w in ("it", "them", "him", "her")))


def counters(least: int, comparator: str, kind: str | None) -> dict:
    """The property of an object with so many counters of ``kind`` on it."""
    held = {"type": "OfType", "data": kind} if kind else {"type": "Any"}
    return _prop("Counters", counters=held, comparator=comparator, count=fixed(least))


_COUNTED = say(
    comb.alt(say(NUMBER, "or more").map(lambda r: r[0]), ARTICLE, comb.succeed(1)),
    ANY_COUNTER_NOUN,
    ON_THEM,
).map(lambda read: counters(read[0], "GE", read[1]))
#: What an object has: a size, a keyword.
HAS_WITH = comb.alt(_SIZE, KEYWORD.map(lambda name: _prop("WithKeyword", value=name)))
WITH = comb.alt(
    comb.preceded(comb.tag("with "), comb.alt(HAS_WITH, _COUNTED)),
    comb.preceded(comb.tag("without "), KEYWORD).map(
        lambda name: _prop("WithoutKeyword", value=name)
    ),
)


#: Where a card lies and whose that place is.
_LIES = comb.alt(
    comb.preceded(
        comb.alt(comb.tag("from "), comb.tag("in ")),
        one_of(
            {
                "your graveyard": ("Graveyard", "You"),
                "a graveyard": ("Graveyard", None),
                "an opponent's graveyard": ("Graveyard", "Opponent"),
                "all graveyards": ("Graveyard", None),
                "your opponents' graveyards": ("Graveyard", "Opponent"),
            }
        ),
    ),
    comb.value(("Exile", None), lit("in exile")),
)
#: Where it was put there from, and whose that place was: nothing of either where the
#: words name none.
_FROM = comb.preceded(
    comb.tag("from "),
    one_of(
        {
            "anywhere": (None, None),
            "the battlefield": ("Battlefield", None),
            "a library": ("Library", None),
            "your library": ("Library", "You"),
            "their library": ("Library", "Opponent"),
            "a graveyard": ("Graveyard", None),
            "your graveyard": ("Graveyard", "You"),
        }
    ),
)
_PUT_THERE = say(
    "that",
    comb.alt(lit("was"), lit("were")),
    "put there",
    comb.opt(_FROM),
    "this turn",
).map(lambda read: read[1] or (None, None))


def _lying_there(s: str) -> tuple[tuple[str | None, list[dict]], str] | None:
    """ "in your graveyard", "from an opponent's graveyard that was put there from their
    library this turn": whose the card is where it is yours, and what is said of it. A
    card lies in its owner's graveyard and was in its owner's hand or library (CR
    400.3): of another place it is said by its owner."""
    read = _LIES.run(s)
    if read is None:
        return None
    (zone, whose), rest = read
    here = _prop("InZone", zone=zone)
    owned = [_prop("Owned", controller="Opponent")] if whose == "Opponent" else []
    put = comb.preceded(comb.tag(" "), _PUT_THERE).run(rest)
    yours = whose if whose == "You" else None
    if put is None:
        return (yours, [*owned, here]), rest
    (origin, of), rest = put
    if origin == zone or (of == "Opponent" and whose != of):
        return None  # "their library": of a player nobody named
    if of == "You" and whose != "You":
        if whose is not None:
            return None
        owned = [_prop("Owned", controller="You")]
    came = {"from": origin, "to": zone} if origin else {"to": zone}
    return (yours, [*owned, here, _prop("ZoneChangedThisTurn", **came)]), rest


def _lying_there_apart(s: str) -> tuple[list[dict], str] | None:
    """The place of cards no two of which are alike: whose they are phase says behind
    such a limit by their owner ("from your graveyard" - Agadeem's Awakening)."""
    read = _lying_there(s)
    if read is None:
        return None
    (owner, there), rest = read
    owned = [_prop("Owned", controller=owner)] if owner is not None else []
    return [*there, *owned], rest


#: What no two objects of a choice may have in common.
_NO_TWO_ALIKE = say(
    "with different",
    one_of(
        {
            "powers": "Power",
            "names": "Name",
            "mana values": "ManaValue",
        }
    ),
).map(
    lambda read: _prop(
        "SharesQuality", quality=read[0], reference=None, relation="DoesNotShare"
    )
)

#: What two objects may have in common, by phase's ``SharesQuality``.
_QUALITY = one_of(
    {"a color": "Color", "a creature type": "CreatureType", "a card type": "CardType"}
)


_THAT_SHARES = say("that shares", _QUALITY, "with")


def _sharing(ctx: ParseContext) -> comb.Parser[dict]:
    """ "that shares a color with it": with the target chosen just before, or with the
    object of the trigger's event; "with the sacrificed creature": of the cost."""

    def whom() -> comb.Parser[object]:
        named, arms = ctx.it(), []
        if named is not None and named.node in (PARENT, TRIGGERING):
            arms.append(comb.value(named.node, lit("it")))
        if ctx.sacrificed:
            given_up = say("the sacrificed", comb.alt(*map(lit, CALLED)))
            arms.append(comb.value({"type": "CostPaidObject"}, given_up))
        return comb.alt(*arms)

    return only_behind(_THAT_SHARES, whom).map(
        lambda read: _prop("SharesQuality", quality=read[0][0], reference=read[1])
    )


def _attached(ctx: ParseContext) -> comb.Parser[dict]:
    """ "attached to it", "attached to that creature", "attached to a creature": what
    holds the Aura or the Equipment is this card, the object chosen before, or any of a
    kind."""

    def held_by(read: list) -> dict | None:
        if read[0].node == SELF:
            return _prop("AttachedTo", to={"type": "Source"})
        if read[0].node != PARENT:
            return None
        if ctx.hit is not None:  # a target of the instruction before, not of this one
            return _prop("AttachedTo", to={"type": "DeclaredTarget", "slot": 0})
        return _prop("AttachedTo", to={"type": "Host", "filter": PARENT})

    def of_a_kind(s: str) -> tuple[dict, str] | None:
        read = say("attached to", so_many(ctx)).run(s)
        if read is None:
            return None
        ((count, thing),), rest = read
        if count != 1 or thing.node["type"] != "Typed":
            return None  # "a creature or land": phase has no such holder
        return _prop("AttachedTo", to={"type": "Host", "filter": thing.node}), rest

    before = map_opt(say("attached to", already_named(ctx)), held_by)
    return comb.alt(before, comb.Parser(of_a_kind))


#: A size one object has beside another's, by phase's ``Comparator``.
_BESIDE = say(
    one_of({"less": "L", "greater": "G"}), "than", comb.opt(lit("or equal to"))
).map(lambda read: read[0] + ("T" if read[1] is None else "E"))
_STAT = one_of({word: size for word, size in _SIZES.items() if size != "Cmc"})


def _than_its_own(read: list) -> dict:
    stat, comparator, measure = read
    own: dict = {"type": "Ref", "qty": {"type": measure, "scope": {"type": "Source"}}}
    if comparator == "LT":  # phase has "less than" as one less, or fewer
        comparator, own = "LE", {"type": "Offset", "inner": own, "offset": -1}
    held = {"stat": stat, "scope": "Current", "comparator": comparator}
    return _prop("PtComparison", **held, value=own)


#: "with power less than ~'s power".
_THAN_ITS_OWN = say("with", _STAT, _BESIDE, "~'s", _STAT).map(_than_its_own)
#: "with an odd mana value".
_ODD_OR_EVEN = comb.alt(
    say(one_of({"an odd": "Odd", "an even": "Even"}), "mana value"),
    say(one_of({"odd": "Odd", "even": "Even"}), "mana values"),
)
PARITY = say("with", _ODD_OR_EVEN).map(
    lambda read: _prop("ManaValueParity", parity={"type": "Fixed", "value": read[0][0]})
)
_MOST = say(
    "the",
    one_of({"greatest": "Max", "least": "Min"}),
    one_of(_SIZES),
    comb.opt(say("and/or", one_of(_SIZES))),
    "among",
)


def most_among(ctx: ParseContext) -> comb.Parser[tuple[str | None, dict]]:
    """ "the greatest power among creatures you control": which size, and as much of it
    as the one of the group that has the most, or the least. "The greatest power and/or
    toughness" is of no one size: it is the greater of the two."""

    def go(s: str) -> tuple[tuple[str | None, dict], str] | None:
        read = _MOST.run(s)
        found = read and read[1][:1] == " " and counted_kinds(ctx).run(read[1][1:])
        if not read or not found:
            return None
        (function, measure, beside), ((kinds, _joints), rest) = read[0], found
        source = {"type": "Objects", "filter": joined(kinds)}

        def of(size: str) -> dict:
            counted = "ManaValue" if size == "Cmc" else size
            aggregate = {"function": function, "property": counted, "source": source}
            return {"type": "Ref", "qty": {"type": "PropertyAggregate", **aggregate}}

        if beside is None:
            return (measure, of(measure)), rest
        if function != "Max" or beside == [measure]:
            return None
        return (None, {"type": "Max", "exprs": [of(measure), of(*beside)]}), rest

    return comb.Parser(go)


def counted_kinds(
    ctx: ParseContext,
) -> comb.Parser[tuple[list[Filter], list[str]]]:
    """ "creatures you control", "other creatures you control": what is counted, or the
    group whose most is asked. "Other" is than the card itself, or it is not read."""

    def go(s: str) -> tuple[tuple[list[Filter], list[str]], str] | None:
        said = lit("other").run(s)
        if said is None:
            return filters(ctx).run(s)
        if ctx.other_than() != SELF:
            return None
        return filters(ctx, other=(_prop("Another"),)).run(said[1][1:])

    return comb.Parser(go)


def _of_the_group(ctx: ParseContext, s: str) -> tuple[dict, str] | None:
    """ "with the greatest power among creatures you control"."""
    read = comb.seq(comb.tag("with "), most_among(ctx)).run(s)
    if read is None:
        return None
    (_with, (measure, value)), rest = read
    if measure is None:
        return None
    if measure == "Cmc":
        return _prop("Cmc", comparator="EQ", value=value), rest
    held = {"stat": measure, "scope": "Current", "comparator": "EQ"}
    return _prop("PtComparison", **held, value=value), rest


#: Which of the two blocked: phase's direction, from the creature spoken of.
_WAS = comb.alt(lit("was"), lit("were"))
_BLOCKED = comb.alt(
    comb.value("Either", say("that blocked or", _WAS, "blocked by")),
    comb.value("SubjectIsBlocker", say("that", _WAS, "blocked by")),
    comb.value("CandidateIsBlocker", lit("that blocked")),
)
_IN_WHICH = one_of({"this turn": "ThisTurn", "this combat": "ThisCombat"})


def _in_a_block(ctx: ParseContext) -> comb.Parser[dict]:
    """ "that blocked or was blocked by a Zombie this turn": a creature by its partner
    in a block: this card, or any creature of a kind, a slot of ours. The partner is
    asked as it was when it blocked, whatever became of it since."""
    kind = comb.Parser(lambda s: one_kind(ctx).run(s))  # a kind holds this parser
    any_of = say(ARTICLE, kind).map(lambda read: {"AnyMatching": read[1].node()})
    whom = comb.alt(comb.value("Source", lit("~")), any_of)

    def paired(read: list) -> dict:
        direction, subject, scope = read
        pairing = {"direction": direction, "scope": scope}
        relation = {"BlockPairing": pairing}
        return _prop("CombatRelation", relation=relation, subject=subject)

    return say(_BLOCKED, whom, _IN_WHICH).map(paired)


#: "Permanents that are exactly two colors" (CR 105.2).
_OF_SO_MANY_COLORS = say(
    comb.alt(lit("that's"), lit("that are")), "exactly", NUMBER, "colors"
).map(lambda read: _prop("ColorCount", comparator="EQ", count=read[1]))


#: "Target planeswalker that was activated this turn": an ability of that object was, of
#: whatever kind (CR 602.2a), a slot of ours.
_ACTIVATED = comb.value(
    _prop("ActivatedThisTurn"), say("that", _WAS, "activated", "this turn")
)


def _beside_the_noun(ctx: ParseContext) -> comb.Parser[dict]:
    """What a kind of object is said to have, or to be to another object."""
    among = comb.Parser(lambda s: _of_the_group(ctx, s))
    itself = comb.alt(_THAN_ITS_OWN, PARITY, _OF_SO_MANY_COLORS, among)
    told = lit("of that color").map(lambda _: _prop("HasColor", color=ctx.color))
    in_turn = told if ctx.color else comb.alt()
    return comb.alt(
        WITH,
        itself,
        _sharing(ctx),
        _attached(ctx),
        _in_a_block(ctx),
        _ACTIVATED,
        in_turn,
    )


def _after_noun(
    ctx: ParseContext, s: str, *, several: bool = False
) -> tuple[str | dict | None, list[dict], bool, str]:
    """Whose, the properties, whether a zone was said, and what is left."""
    owner, props, zoned = None, [], False
    beside = _beside_the_noun(ctx)
    if several and (read := comb.preceded(comb.tag(" "), _NO_TWO_ALIKE).run(s)):
        limit, s = read
        lies = comb.preceded(comb.tag(" "), comb.Parser(_lying_there_apart)).run(s)
        if lies is None:
            return None, [limit], False, s
        there, s = lies
        return None, [limit, *there], True, s
    while s[:1] == " ":
        if owner is None and (read := _controller(ctx).run(s[1:])) is not None:
            owner, s = read
        elif not zoned and (read := beside.run(s[1:])) is not None:
            props, s = [*props, read[0]], read[1]
        elif owner is None and not zoned and (read := _lying_there(s[1:])) is not None:
            ((owner, there), s), zoned = read, True
            props = [*props, *there]
        else:
            break
    return owner, props, zoned, s


#: "Suspended card", "suspended card you own": in exile, with suspend and a time counter
#: on it (CR 702.62b).
_IS_SUSPENDED = (
    _prop("InZone", zone="Exile"),
    _prop("HasKeywordKind", value="Suspend"),
    counters(1, "GE", "time"),
)
_OWNED = _prop("Owned", controller="You")
_SUSPENDED = say("suspended card", comb.opt(lit("you own"))).map(
    lambda read: Filter(
        ("Card",), None, (*_IS_SUSPENDED, *([_OWNED] if read[0] else ()))
    )
)


#: Between two groups of which one thing is done.
_AND_EACH = " and each "


def _or_suspended(
    found: list[Filter], s: str
) -> tuple[tuple[list[Filter], list[str]], str] | None:
    """ "permanent with a time counter on it or suspended card", "each permanent and
    each suspended card": a permanent where it is, or a card in exile."""

    joint = comb.alt(comb.tag(" or "), comb.tag(_AND_EACH))
    read = comb.seq(joint, _SUSPENDED).run(s)
    if read is None:
        return None
    here = [
        replace(f, properties=(*f.properties, _prop("InZone", zone="Battlefield")))
        for f in found
    ]
    (said, suspended), rest = read
    return ([*here, suspended], [said]), rest


# ── The whole filter ─────────────────────────────────────────────────────────


def _creature_type(noun: tuple) -> bool:
    """Whether ``noun`` is said by one creature type alone ("Vampire")."""
    held = noun[0]
    subtypes = [t.get("Subtype", "").lower() for t in held if isinstance(t, dict)]
    return len(held) == 1 and subtypes != [] and subtypes[0] in CREATURE_TYPES


def _of_the_last(nouns: list[tuple]) -> list[tuple] | None:
    """ "Vampire or Wizard creature card": the last type is said of each creature type.
    ``None`` where a subtype of another card type is joined to it ("Equipment or Vampire
    creature": CR 205.3g, 205.3m), of which the words do not say it."""
    types, _props, card = nouns[-1]
    kinds = tuple(t for t in types if isinstance(t, str))
    bare = all(isinstance(t, dict) for held, _p, _c in nouns[:-1] for t in held)
    if len(nouns) == 1 or not bare or not kinds or len(kinds) == len(types):
        return nouns
    if kinds != ("Creature",) or not all(map(_creature_type, nouns[:-1])):
        return None
    more = [((*kinds, *held), props, card) for held, props, _c in nouns[:-1]]
    return [*more, nouns[-1]]


def _says_its_type_again(nouns: list[tuple]) -> bool:
    """ "Enchanted creature or enchantment creature": a card type said twice makes two
    phrases, and what stands in front of the first is said of that one alone. Of
    "tapped artifact or creature" it is said of both."""
    first, *more = ({t for t in held if isinstance(t, str)} for held, _p, _c in nouns)
    return any(first & other for other in more)


def another_than_it(
    ctx: ParseContext, *, group: bool = False
) -> tuple[dict, ...] | None:
    """What "another" or "other" says of an object: not the card itself, and of a group
    behind a target not that target. ``None`` where the words name some other object, of
    which "other" may be said as well."""
    than = ctx.other_than()
    if than == SELF:
        return (_prop("Another"),)
    return (_prop("DistinctFrom", reference=than),) if than and group else None


def filters(
    ctx: ParseContext,
    *,
    other: tuple[dict, ...] = (),
    several: bool = False,
    moved: bool = False,
) -> comb.Parser[tuple[list[Filter], list[str]]]:
    """``<adjectives> <kinds> <whose, where, with what>``: a filter a kind. ``other``:
    what an "other" in front adds to each. ``several``: more than one is chosen, so that
    no two of them may be alike. ``moved``: they are cards something moved, and where to
    is said behind."""

    def go(s: str) -> tuple[tuple[list[Filter], list[str]], str] | None:
        states = say(comb.opt(_EITHER), comb.opt(_EITHER), comb.opt(_NON_TYPE))
        read = say(comb.opt(_SEVERAL_NON), states, _NOUNS).run(s)
        if read is None:
            return None
        (listed, (first, second, one), (nouns, joints)), rest = read
        denied = [n for n in (*(listed or ()), *(one or ())) if n.get("Non")]
        colors = [n for n in listed or () if not n.get("Non")]
        whose, after, zoned, rest = _after_noun(ctx, rest, several=several)
        nouns = _of_the_last(nouns)
        if nouns is None or ((first or colors) and " and " in joints):
            return None  # "equipped creature and Equipment": said of which of the two?
        a_card = any(card for _types, _props, card in nouns)
        placed = a_card and not zoned if moved else a_card == zoned
        if not placed or (len(nouns) > 1 and after and not zoned):
            return None  # "artifact or creature with flying": of which of the two?
        out = []
        for a, b in itertools.product(first or [None], second or [None]):
            for n, (types, token, _card) in enumerate(nouns):
                its_own = n == 0 or not _says_its_type_again(nouns)
                said = [p for p in (*colors, a, b) if p is not None and its_own]
                props = (*other, *said, *token, *after)
                held = (*types, *(denied if its_own else ()))
                one = Filter(held, whose, props)
                out += [one] if one not in out else []
        beside = None if zoned else _or_suspended(out, rest)
        if beside is not None:
            (both, joint), rest = beside
            return (both, [*joints, *joint]), rest
        apart = None if other or zoned else _or_another_phrase(ctx, out, rest)
        if apart is not None:
            more, rest = apart
            return ([*out, *more], [*joints, " or "]), rest
        return (out, joints), rest

    return comb.Parser(go)


def _or_another_phrase(
    ctx: ParseContext, first: list[Filter], s: str
) -> tuple[list[Filter], str] | None:
    """ "planeswalker that was activated this turn or tapped creature": two phrases, of
    which each says what is in front of its own noun, and the first what is behind it.
    What stands behind the second might be said of both, and is not read."""
    begun = comb.tag(" or ").run(s)
    read = begun and filters(ctx).run(begun[1])
    if read is None or any(one.controller or not one.properties for one in first):
        return None
    (kinds, joints), rest = read
    told_in_front = all(one.properties and one.controller is None for one in kinds)
    states = [*STATES_OF_ONE.values()]
    bare = all(prop in states for one in kinds for prop in one.properties)
    return (kinds, rest) if told_in_front and bare and not joints else None


def joined(found: list[Filter]) -> dict:
    """``found`` as one ``TargetFilter``: any one of them."""
    nodes = [f.node() for f in found]
    return nodes[0] if len(nodes) == 1 else {"type": "Or", "filters": nodes}


def one_of_its_group(node: dict) -> dict:
    """What is picked as the most or the least "among creatures your opponents control"
    is one of that group: whose the group is, it is."""
    for held in node.get("properties") or ():
        match held:
            case {"value": {"qty": {"source": {"filter": {"controller": whose}}}}}:
                return {**node, "controller": node["controller"] or whose}
    return node


def lies_in(node: dict) -> str | None:
    """The zone the words say a card is in, the same for every kind of ``node``. Not of
    a card of an opponent's ("from an opponent's graveyard"): phase then has the zone on
    the filter alone."""

    zones: set[str | None] = set()
    for kind in node.get("filters") or [node]:
        props = kind.get("properties") or ()
        owners = {prop["controller"] for prop in props if prop["type"] == "Owned"}
        there = [prop["zone"] for prop in props if prop["type"] == "InZone"]
        zones.add(there[0] if there and owners <= {"You"} else None)
    return zones.pop() if len(zones) == 1 else None


def _kinds(found: list[Filter]) -> frozenset[str]:
    return kinds_of(joined(found))


# ── How many, and the words for an object already named ──────────────────────


def _up_to(count: int | dict) -> dict | None:
    return {"min": 0, "max": fixed(count)}


def _exactly(count: int) -> dict | None:
    return None if count == 1 else {"min": count, "max": fixed(count)}


_X = comb.value(X, lit("X"))
#: "target", "another target", "up to two target", "up to X other target", "two other
#: target", "X target".
_TARGETS = comb.alt(
    comb.value((None, False), lit("target")),
    comb.value((None, True), say("another", "target")),
    comb.value(({"min": X, "max": X}, False), say("X", "target")),
    comb.value(({"min": 0, "max": None}, False), say("any number of", "target")),
    say("up to", comb.alt(NUMBER, _X), comb.opt(lit("other")), "target").map(
        lambda r: (_up_to(r[0]), r[1] is not None)
    ),
    say(NUMBER, comb.opt(lit("other")), "target").map(
        lambda r: (_exactly(r[0]), r[1] is not None)
    ),
)
#: "each", "all other".
_GROUP = say(comb.alt(lit("each"), lit("all")), comb.opt(lit("other"))).map(
    lambda r: (None, r[1] is not None)
)


def _said(
    ctx: ParseContext, how: str, than: tuple[dict, ...] | None = None
) -> comb.Parser[Thing]:
    """``target ...``, ``each ...`` or ``a ...`` with the filter behind it. ``than``:
    what "other" says here, where the caller knows."""

    def go(s: str) -> tuple[Thing, str] | None:
        read = (_TARGETS if how == "target" else _GROUP).run(s)
        if read is None or read[1][:1] != " ":
            return None
        multi, said_other = read[0]
        others = than or another_than_it(ctx, group=how == "group")
        other = others if said_other else ()
        if other is None:
            return None
        found = filters(ctx, other=other, several=multi is not None).run(read[1][1:])
        if found is None:
            return None
        (kinds, joints), rest = found
        if how != "group" and any(j in (" and ", _AND_EACH) for j in joints):
            return None  # "target artifact and enchantment": two phrases, not one
        return Thing(joined(kinds), how, _kinds(kinds), multi), rest

    return comb.Parser(go)


#: What a card calls an object it named before: "that creature", "those lands"; the two
#: phase tells apart from the rest behind "where X is" (``oracle_quantity``) first.
CALLED = ("creature", "permanent", "card", "artifact", "land", "enchantment")
_THAT = one_of({kind: kind for kind in (*CALLED, "token")})
_BEARER = one_of(
    {
        "enchanted creature": ("Creature", "EnchantedBy"),
        "equipped creature": ("Creature", "EquippedBy"),
        "enchanted permanent": ("Permanent", "EnchantedBy"),
        "enchanted artifact": ("Artifact", "EnchantedBy"),
    }
)


def one_kind(ctx: ParseContext, *, other: tuple[dict, ...] = ()) -> comb.Parser[Filter]:
    """One kind of object, whose is not said: what a player has the most of."""

    def alone(read: tuple[list[Filter], list[str]]) -> Filter | None:
        (one, *more), _joints = read
        return None if more or one.controller else one

    return map_opt(filters(ctx, other=other), alone)


def most_of(kind: dict) -> dict:
    """The most objects of ``kind`` any one player controls."""
    qty = {"type": "ControlledByEachPlayer", "filter": kind, "aggregate": "Max"}
    return {"type": "Ref", "qty": qty}


def of_the_most(kind: dict) -> dict:
    """Phase's players that control the most of ``kind``, or as many."""
    everyone = {"type": "All"}
    counted = {"type": "ControlsCount", "relation": everyone, "filter": kind}
    return {**counted, "comparator": "GE", "count": most_of(kind)}


_ITSELF = comb.alt(
    comb.value(Thing(SELF, "named"), comb.alt(lit("~"), lit("this card"))),
    comb.value(Thing(GRANTING, "named"), lit(GRANTER)),
)
_PRONOUN = comb.alt(*(lit(word) for word in ("it", "him", "her")))


#: How :func:`already_named` can begin, for a rule that builds it only then.
NAMES_ONE = comb.alt(_ITSELF, _PRONOUN, lit("that"), _BEARER)


def already_named(ctx: ParseContext) -> comb.Parser[Thing]:
    """ "~", "it", "that creature", "enchanted creature": no choice is made."""

    def of(named: Named | None) -> Thing | None:
        return Thing(named.node, "named", named.kinds) if named else None

    def bearer(read: tuple[str, str]) -> Thing:
        kind, held_by = read
        node = Filter((kind,), None, (_prop(held_by),)).node()
        return Thing(node, "named", frozenset({kind.lower()}))

    several = ctx.they_are and ctx.it() == Named(SELF)
    them = [comb.value(Thing(SELF, "named"), lit("them"))] if several else []
    return comb.alt(
        _ITSELF,
        *them,
        map_opt(_PRONOUN, lambda _w: of(ctx.it())),
        map_opt(lit("that target"), lambda _w: of(ctx.that_target())),
        map_opt(say("that", _THAT), lambda read: of(ctx.that(read[0]))),
        _BEARER.map(bearer),
    )


def one_thing(ctx: ParseContext) -> comb.Parser[Thing]:
    """An object named before, or targets."""
    return comb.alt(already_named(ctx), _said(ctx, "target"))


#: What an instruction before did to them: phase's ``ThisWayCause``.
_DONE_TO_THEM = one_of(
    {
        "tapped": "Tapped",
        "destroyed": "Destroyed",
        "exiled": "Exiled",
        "sacrificed": "Sacrificed",
        "discarded": "Discarded",
        "milled": "Milled",
    }
)


def done_this_way(ctx: ParseContext) -> comb.Parser[dict]:
    """ "creatures tapped this way", "a Gate sacrificed this way": those of a kind to
    which an instruction of the same spell or ability did it."""

    def those(read: list) -> dict:
        kind, cause = read
        kept = {"type": "TrackedSetFiltered", "id": 0, "filter": kind.node()}
        return {**kept, "caused_by": cause}

    return say(one_kind(ctx), _DONE_TO_THEM, "this way").map(those)


def target_spells(s: str) -> tuple[Thing, str] | None:
    """ "target spell", "up to one target spell", "target noncreature spell": of no
    kind, or of one."""
    read = say(_TARGETS, _SPELL_OF_A_KIND).run(s)
    if read is None or read[0][0][1]:
        return None
    (multi, _other), kind = read[0]
    node: dict = {"type": "StackSpell"}
    if kind is not None:
        node = {"type": "And", "filters": [node, Filter((kind,)).node()]}
    return Thing(node, "target", frozenset({"spell"}), multi), read[1]


_KIND_OF_SPELL = one_of(
    {**{t.lower(): t for t in (*PERMANENT_TYPES, *SPELL_TYPES)}, **_NON_TYPES}
)
SPELLS = comb.alt(lit("spells"), lit("spell"))
_SPELL_OF_A_KIND = say(comb.opt(_KIND_OF_SPELL), SPELLS).map(lambda read: read[0])


#: "Your Ring-bearer": one permanent of yours at most (CR 701.54a), and no target.
YOUR_RING_BEARER = comb.value(
    Thing(Filter(("Permanent",), "You", (RING_BEARER,)).node(), "named"),
    say("your", _RING_BEARER),
)


def a_second_target(ctx: ParseContext) -> comb.Parser[Thing]:
    """ "Another target creature", "up to one target land" said right behind a first
    target, of the same verb: "other" is what phase says of any object there."""
    return _said(ctx, "target", (_prop("Another"),))


def _beside_it(others: Thing) -> bool:
    """Whether the words leave the target out of its group ("each other creature")."""
    than = _prop("DistinctFrom", reference=PARENT)
    kinds = others.node.get("filters") or (others.node,)
    return all(than in kind["properties"] for kind in kinds)


def _of_the_events(node: object) -> object:
    """``node``, said of a target, as phase says it of the object of the event: other
    than that one (its ``OtherThanTriggerObject``), and what it shares with it."""
    if isinstance(node, list):
        return [_of_the_events(held) for held in node]
    if not isinstance(node, dict):
        return node
    if node == _prop("DistinctFrom", reference=PARENT):
        return _prop("OtherThanTriggerObject")
    if node == PARENT:
        return TRIGGERING
    return {name: _of_the_events(held) for name, held in node.items()}


def named_with_a_group(ctx: ParseContext) -> comb.Parser[tuple[Thing, Thing, int]]:
    """ "that creature and each other creature you control that shares a creature type
    with it", of the object the event is of; and how much of the words is left where the
    others begin."""

    def go(s: str) -> tuple[tuple[Thing, Thing, int], str] | None:
        named = already_named(ctx).run(s)
        joint = named and comb.tag(" and ").run(named[1])
        if named is None or joint is None or named[0].node != TRIGGERING:
            return None
        rest = group(ctx.after(Named(PARENT, named[0].kinds))).run(joint[1])
        if rest is None or not _beside_it(rest[0]):
            return None
        others = replace(rest[0], node=_of_the_events(rest[0].node))
        return (named[0], others, len(joint[1])), rest[1]

    return comb.Parser(go)


def with_a_group(ctx: ParseContext) -> comb.Parser[tuple[Thing, Thing]]:
    """ "target creature and each other creature that shares a color with it": one
    target, and the group its words are said of."""

    def go(s: str) -> tuple[tuple[Thing, Thing], str] | None:
        chosen = _said(ctx, "target").run(s)
        joint = chosen and comb.tag(" and ").run(chosen[1])
        if chosen is None or joint is None or not chosen[0].one:
            return None
        rest = group(ctx.after(chosen[0].named())).run(joint[1])
        if rest is None or not _beside_it(rest[0]):
            return None
        return (chosen[0], rest[0]), rest[1]

    return comb.Parser(go)


def group(ctx: ParseContext) -> comb.Parser[Thing]:
    return _said(ctx, how="group")


def bare_group(ctx: ParseContext) -> comb.Parser[Thing]:
    """ "Creatures you control", "Other creatures you control": a group said by a bare
    plural."""

    def go(s: str) -> tuple[Thing, str] | None:
        said = lit("other").run(s)
        other = another_than_it(ctx, group=True) if said else ()
        if other is None:
            return None
        found = filters(ctx, other=other).run(said[1][1:] if said else s)
        if found is None:
            return None
        (kinds, _joints), left = found
        if any(f.controller is None for f in kinds):
            return None
        return Thing(joined(kinds), "group", _kinds(kinds)), left

    return comb.Parser(go)


def on_the_battlefield(found: list[Filter]) -> dict:
    """``found`` as phase counts them: with the zone they are counted in."""
    here = _prop("InZone", zone="Battlefield")
    return joined([replace(f, properties=(*f.properties, here)) for f in found])


#: "a creature", "two creatures": how many of what kind (``COUNT`` then the filter).
def so_many(ctx: ParseContext) -> comb.Parser[tuple[int, Thing]]:
    def go(s: str) -> tuple[tuple[int, Thing], str] | None:
        read = COUNT.run(s)
        if read is None or read[1][:1] != " ":
            return None
        found = filters(ctx).run(read[1][1:])
        if found is None:
            return None
        (kinds, _joints), rest = found
        return (read[0], Thing(joined(kinds), "chosen", _kinds(kinds))), rest

    return comb.Parser(go)


def one_of_a_kind(ctx: ParseContext) -> comb.Parser[Thing]:
    """ "a creature you control", "another creature you control"."""
    a_kind = map_opt(so_many(ctx), lambda read: read[1] if read[0] == 1 else None)
    return comb.alt(another(ctx), a_kind)


def any_number_apart(ctx: ParseContext) -> comb.Parser[dict]:
    """ "any number of creatures with different powers": the filter each of them is of,
    with the limit on the choice as a whole."""

    def apart(read: list) -> dict | None:
        ((kinds, _joints),) = read
        if len(kinds) != 1 or not is_apart(kinds[0]):
            return None  # "artifacts and creatures with different names": of which?
        return kinds[0].node()

    return map_opt(say("any number of", filters(ctx, several=True)), apart)


def is_apart(kind: Filter) -> bool:
    """Whether no two of what is chosen may be alike."""
    return any(prop.get("relation") == "DoesNotShare" for prop in kind.properties)


def another(ctx: ParseContext) -> comb.Parser[Thing]:
    """ "another creature you control": one, not the card itself."""

    def go(s: str) -> tuple[Thing, str] | None:
        read, other = comb.tag("another ").run(s), another_than_it(ctx)
        if read is None or other is None:
            return None
        found = filters(ctx, other=other).run(read[1])
        if found is None:
            return None
        (kinds, _joints), rest = found
        return Thing(joined(kinds), "chosen", _kinds(kinds)), rest

    return comb.Parser(go)


def one_or_another(ctx: ParseContext) -> comb.Parser[Thing]:
    """ "another creature or a token", "an artifact or another creature": one object,
    of either kind, each said with a word of its own."""
    one = one_of_a_kind(ctx)

    def either(read: list) -> Thing:
        both = [n for one in read for n in one.node.get("filters", [one.node])]
        node = {"type": "Or", "filters": both}
        return Thing(node, "chosen", kinds_of(node))

    return say(one, "or", one).map(lambda read: either([read[0], read[1]]))


_A_KIND_OF_SPELL = comb.alt(
    say(comb.opt(comb.value(FACE_DOWN, lit("face-down"))), _TYPE).map(
        lambda read: Filter((read[1],), None, (read[0],) if read[0] else ())
    ),
    comb.value(Filter(("Card",), None, (_prop("Historic"),)), lit("historic")),
    comb.value(Filter(("Card",), None, (FACE_DOWN,)), lit("face-down")),
    SUBTYPE.map(lambda name: Filter(({"Subtype": name},))),
    one_of(_NON_TYPES).map(lambda kind: Filter((kind,))),
    COLOR.map(lambda c: Filter(("Card",), None, (_prop("HasColor", color=c),))),
)
#: "instant and sorcery", "artifact, instant, and sorcery", "Mutant, Ninja, or Turtle",
#: "historic", "face-down": of any of which "spells" are.
KINDS_OF_SPELLS = separated(_A_KIND_OF_SPELL, ", or ", *ALL_OF, *ANY_OF).map(
    lambda read: joined(read[0])
)

#: The words behind "a" for a spell: "creature spell", "blue or black spell", "spell
#: with mana value 3 or less", "spell from your hand".
SPELL = say(
    comb.opt(_EITHER),
    comb.opt(_NON),
    comb.opt(separated(NOUN, " or ")),
    "spell",
    comb.opt(WITH),
    comb.opt(lit("from your hand")),
)
