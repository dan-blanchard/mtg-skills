"""Conditions, read once and written for each layer (phase: ``oracle_nom/condition.rs``,
``parse_inner_condition``, the one authority its trigger, ability and static parsers
ask).

A condition is one of the kinds below, or several joined by "and" or by "or".
``lower`` writes it as a trigger's own condition (its intervening "if", CR 603.4), as
an instruction's or as a static ability's; where a layer of phase's cannot say it, the
whole sentence stays unread.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from typing import Any, Literal

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import doc
from mtg_utils._card_ir.oracle.context import (
    A_PLAYER,
    EXPLOITED,
    PARENT,
    SELF,
    TRIGGERING,
    UNTOLD,
    Named,
    ParseContext,
    kinds_of,
    whose,
)
from mtg_utils._card_ir.oracle.oracle_nom import (
    ANY_COUNTER_NOUN,
    ARTICLE,
    CARDS,
    CARDS_LIE,
    COLOR,
    MANA_SIGNS,
    NUMBER,
    PERMANENT_TYPES,
    SPELL_TYPES,
    bag,
    fixed,
    lit,
    map_opt,
    one_of,
    only_behind,
    say,
    separated,
    symbols,
    whole,
)
from mtg_utils._card_ir.oracle.oracle_quantity import (
    SPELL_KIND,
    SPELLS,
    WINDOW,
    damage_dealt,
    deeds,
    player,
    spells_cast,
    unlocked_doors,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    CARD_OF,
    COLOR_COUNT,
    FACE_DOWN,
    HAS_WITH,
    NAMES_ONE,
    ON_THEM,
    SIZE_IS,
    STATES_OF_ONE,
    Filter,
    already_named,
    another_than_it,
    counters,
    filters,
    joined,
    most_of,
    of_the_most,
    on_the_battlefield,
    one_kind,
)

Layer = Literal["trigger", "instruction", "static"]


@dataclass(frozen=True)
class CountersOn:
    """From ``least`` to ``most`` counters of ``kind`` (``None``: of any) on ``who``;
    ``left``: on an object that is gone ("had")."""

    who: Named
    left: bool
    kind: str | None
    least: int
    most: int | None


@dataclass(frozen=True)
class Compare:
    """How many of something a player has or did, against a number. ``one``: said as
    "you control a <kind>", which phase's triggers write apart."""

    qty: dict
    comparator: str
    count: int
    one: dict | None = None


@dataclass(frozen=True)
class Holds:
    """An object of ``filter`` is there, in the zone the filter names."""

    filter: dict
    denied: bool = False


@dataclass(frozen=True)
class Is:
    """``who`` is of these types and in this state."""

    who: Named
    filter: dict
    denied: bool = False


@dataclass(frozen=True)
class Stands:
    """The card itself is in a zone."""

    who: Named
    zone: str


@dataclass(frozen=True)
class CastFrom:
    """You cast the event's object from ``zone``, or (``elsewhere``) from any other;
    ``owner``: whose zone it is."""

    who: Named
    zone: str
    owner: str | None = "You"
    elsewhere: bool = False


@dataclass(frozen=True)
class CastFor:
    """The card was cast for one of its other costs: phase's ``variant`` of it."""

    who: Named
    variant: str


@dataclass(frozen=True)
class PaidMore:
    """The card's additional cost was paid as it was cast: phase's ``origin`` of it,
    where the words name the keyword that gave it one."""

    origin: str | None


@dataclass(frozen=True)
class Most:
    """More objects of ``kind`` are ``whose`` than any other player's; ``None``: a
    player's, whoever that is."""

    kind: dict
    whose: dict | None = None


@dataclass(frozen=True)
class WentThisWay:
    """The instruction before moved one of these."""

    filter: dict


@dataclass(frozen=True)
class WasA:
    """The event's own object was of the card type ``kind`` as it left."""

    who: Named
    kind: str


@dataclass(frozen=True)
class IsMonarch:
    """You are the monarch (CR 726.1)."""


@dataclass(frozen=True)
class WasHit:
    """``who``, the target the card dealt damage to, was dealt some, and is a player, or
    an object of the kind ``filter`` says."""

    who: Named
    filter: dict | None


@dataclass(frozen=True)
class Shown:
    """The one card the instruction before revealed is of one of these types, or has the
    one ``property`` beside them."""

    types: tuple[str, ...]
    property: dict | None = None


@dataclass(frozen=True)
class Paid:
    """What the cost sacrificed is one of these."""

    filter: dict


@dataclass(frozen=True)
class Spent:
    """What mana was spent to cast ``who``: these colors, so many of each. ``text``: a
    mana phase counts by no color, in the card's words."""

    who: Named
    colors: tuple[str, ...]
    text: str | None = None
    denied: bool = False


@dataclass(frozen=True)
class FirstTime:
    """The event is the first of the turn that did ``deed`` with ``who``, its object:
    phase's own condition, one a deed."""

    who: Named
    deed: str
    of: dict | None = None


@dataclass(frozen=True)
class YourTurn:
    yours: bool = True


@dataclass(frozen=True)
class YouDid:
    """ "If you do": the choice the instruction before gave was taken. ``at_once``:
    False for "when you do", a trigger of its own."""

    at_once: bool = True


@dataclass(frozen=True)
class Joined:
    """Several, all of them ("And") or any one ("Or")."""

    how: str
    of: tuple[Condition, ...]


@dataclass(frozen=True)
class Denied:
    """That another is not so, where its own words do not say that ("unless ...")."""

    of: Condition


Condition = (
    CountersOn
    | IsMonarch
    | WasA
    | Compare
    | Holds
    | Is
    | Paid
    | WentThisWay
    | WasHit
    | Shown
    | Spent
    | Stands
    | CastFrom
    | CastFor
    | PaidMore
    | Most
    | FirstTime
    | YourTurn
    | YouDid
    | Joined
    | Denied
)

# ── How many ─────────────────────────────────────────────────────────────────

#: The least and the most.
_AT_LEAST = say(NUMBER, "or more").map(lambda r: (r[0], None))
_AT_MOST = say(NUMBER, comb.alt(lit("or fewer"), lit("or less"))).map(
    lambda r: (0, r[0])
)
_HOW_MANY = comb.alt(
    _AT_LEAST,
    _AT_MOST,
    say("fewer than", NUMBER).map(lambda r: (0, r[0] - 1)),
    say("exactly", NUMBER).map(lambda r: (r[0], r[0])),
    comb.value((0, 0), lit("no")),
    comb.value((1, None), ARTICLE),
)


#: "no more", said where counters were taken off.
_LEFT_THERE = comb.alt(comb.value((0, 0), lit("no more")), _HOW_MANY)


def _compared(least: int, most: int | None) -> tuple[str, int]:
    if most is None:
        return "GE", least
    return ("LE" if least < most else "EQ"), most


# ── The kinds ────────────────────────────────────────────────────────────────

#: The verb: whether it asks the past, and whether it denies.
_HAS = one_of(
    {
        "has": (False, False),
        "had": (True, False),
        "doesn't have": (False, True),
        "didn't have": (True, True),
    }
)


def _counters_on(read: list) -> CountersOn | None:
    who, (left, denied), (least, most), kind, _on = read
    if denied:
        if most is not None:  # "doesn't have exactly two": two ranges, not one
            return None
        least, most = 0, least - 1
    return CountersOn(Named(who.node, who.kinds), left, kind, least, most)


def _counters(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<object> has <how many> <kind> counters on it``. The bare plural is one or
    more."""
    many = comb.alt(_HOW_MANY, comb.succeed((1, None)))
    said = say(already_named(ctx), _HAS, many, ANY_COUNTER_NOUN, ON_THEM)

    def there(read: list) -> CountersOn:
        _are, (least, most), kind, who = read
        it = Named(who.node, who.kinds)
        return CountersOn(it, left=False, kind=kind, least=least, most=most)

    are = comb.alt(lit("there are"), lit("there is"))
    counted = say(are, _LEFT_THERE, ANY_COUNTER_NOUN, "on", already_named(ctx))
    return comb.alt(map_opt(said, _counters_on), counted.map(there))


#: The zone a card is in.
_IS_IN = one_of({**CARDS_LIE, "exiled": "Exile", "on the battlefield": "Battlefield"})


#: Where a spell was cast from, and whose zone that is.
_CAST_FROM = comb.alt(
    say(
        "from",
        one_of(
            {
                "your hand": ("Hand", "You", False),
                "your graveyard": ("Graveyard", "You", False),
                "a graveyard": ("Graveyard", None, False),
            }
        ),
    ),
    say(
        comb.value(("Hand", "You", True), lit("from anywhere other than")), "your hand"
    ),
).map(lambda read: read[0])


def _cast_from(ctx: ParseContext) -> comb.Parser[Condition]:
    """``you cast it from your hand``: the object the event names."""

    def of_the_event(read: list) -> CastFrom | None:
        thing, (zone, owner, elsewhere) = read
        if ctx.event is None or thing.node != ctx.event.node:
            return None
        return CastFrom(ctx.event, zone, owner, elsewhere)

    return map_opt(say("you cast", already_named(ctx), _CAST_FROM), of_the_event)


#: The other costs phase says a card was cast for, and madness, a slot of ours. The
#: first five have a word of their own at phase where the card does another thing
#: "instead" as one was paid.
_COSTS_WITH_AN_INSTEAD = {
    "ninjutsu": "Ninjutsu",
    "prowl": "Prowl",
    "sneak": "Sneak",
    "spectacle": "Spectacle",
    "surge": "Surge",
}
_OTHER_COST = one_of(
    {
        **_COSTS_WITH_AN_INSTEAD,
        "emerge": "Emerge",
        "madness": "Madness",
        "mayhem": "Mayhem",
    }
)


def _own(ctx: ParseContext) -> comb.Parser[Named]:
    """ "Its", "her", "~'s", "this spell's": the card's own, said of nothing else. "His"
    and "her" are said of a card that is a person, never of one the words call by its
    kind: that is "it"."""
    its = map_opt(lit("its"), lambda _its: ctx.it())
    by_name = one_of(bag(("his", "her", "~'s", "this spell's"), Named(SELF)))
    return map_opt(
        comb.alt(its, by_name), lambda who: who if who.node == SELF else None
    )


def _cast_for(ctx: ParseContext) -> comb.Parser[Condition]:
    """``its madness cost was paid``: the card's own."""
    paid = say(_own(ctx), _OTHER_COST, "cost was paid")
    return paid.map(lambda read: CastFor(*read))


def _paid_more(ctx: ParseContext) -> comb.Parser[Condition]:
    """``her additional cost was paid``, ``this spell was cast using teamwork``."""
    spell = comb.alt(lit("this spell"), lit("~"))
    using = say(spell, "was cast using", one_of({"teamwork": "Teamwork"}))
    return comb.alt(
        comb.value(PaidMore(None), say(_own(ctx), "additional cost was paid")),
        using.map(lambda read: PaidMore(read[1])),
    )


def _stands(ctx: ParseContext) -> comb.Parser[Condition]:
    """``this card is exiled [with <how many> <kind> counters on it]``."""
    who = say(already_named(ctx), "is").map(lambda r: r[0])
    it_is = map_opt(lit("it's"), lambda _said: ctx.it())
    held = comb.opt(say("with", _HOW_MANY, ANY_COUNTER_NOUN, ON_THEM))

    def there(read: list) -> Condition | None:
        it, zone, counted = read
        if it.node != SELF:
            return None
        card = Named(SELF, it.kinds)
        if counted is None:
            return Stands(card, zone)
        (least, most), kind, _on = counted
        its = CountersOn(card, left=False, kind=kind, least=least, most=most)
        return Joined("And", (Stands(card, zone), its))

    return map_opt(say(comb.alt(who, it_is), _IS_IN, held), there)


#: Who cast, and whether the sentence denies it.
_WHO_CAST = one_of(
    {
        "you've cast": ("Controller", False),
        "you cast": ("Controller", False),
        "you haven't cast": ("Controller", True),
        "you didn't cast": ("Controller", True),
        "an opponent cast": ("Opponents", False),
        "an opponent has cast": ("Opponents", False),
    }
)
_THEY_CAST = {
    "that player cast": ("ScopedPlayer", False),
    "that player didn't cast": ("ScopedPlayer", True),
}


def _cast(read: list) -> Compare | None:
    (scope, denied), (least, most), kinds, _spell, hand = read
    if most is not None or (denied and least != 1):
        return None
    if scope == "Opponents" and least != 1:
        return None  # one opponent's two spells, not two opponents' one each
    qty = spells_cast(scope, kinds, from_hand=bool(hand))
    return Compare(qty, "EQ" if denied else "GE", 0 if denied else least)


def _spells_cast(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<player> cast <how many> <kind> spells [from your hand] this turn``."""
    who = _WHO_CAST
    if ctx.player == {"type": "ScopedPlayer"}:
        who = comb.alt(who, one_of(_THEY_CAST))
    many = _HOW_MANY
    if ctx.uncast:
        many = comb.alt(many, comb.value((1, None), lit("another")))
    hand = comb.opt(lit("from your hand"))
    kind = comb.opt(SPELL_KIND)
    return map_opt(say(who, many, kind, SPELLS, hand, "this turn"), _cast)


#: Whom damage was dealt to, and whether the sentence denies it.
_WHO_WAS_DEALT = one_of(
    {
        **{f"you {was}": ("You", False) for was in ("were", "have been")},
        **{f"you {was}": ("You", True) for was in ("weren't", "haven't been")},
        **{f"an opponent {was}": ("Opponent", False) for was in ("was", "has been")},
        **{f"a player {was}": (None, False) for was in ("was", "has been")},
        "you've been": ("You", False),
    }
)
DAMAGE_KIND = one_of({"combat": "CombatOnly", "noncombat": "NoncombatOnly"})


def _was_dealt(read: list) -> Compare | None:
    (who, denied), many, kind, window = read
    least, most = many or (1, None)
    if most is not None or (many and (denied or who != "You")):
        return None  # "a player was dealt 4 or more": one of them, not all together
    qty = damage_dealt(player(who), kind, window)
    return Compare(qty, "EQ" if denied else "GE", 0 if denied else least)


#: "You haven't been dealt combat damage since your last turn".
_DAMAGE_DEALT = map_opt(
    say(
        _WHO_WAS_DEALT,
        "dealt",
        comb.opt(_AT_LEAST),
        comb.opt(DAMAGE_KIND),
        "damage",
        WINDOW,
    ),
    _was_dealt,
)


def _lands_played(read: list) -> Compare | None:
    denied, (least, most), *_said = read
    if most is not None or (denied and least != 1):
        return None
    qty = {"type": "LandsPlayedThisTurn", "player": {"type": "Controller"}}
    return Compare(qty, "EQ" if denied else "GE", 0 if denied else least)


#: You attacked this turn, with whatever (phase counts your attacks).
YOU_ATTACKED = Compare({"type": "AttackedThisTurn", "scope": "Controller"}, "GE", 1)


def _attacked(ctx: ParseContext) -> comb.Parser[Condition]:
    """``you attacked this turn``, ``you attacked with <how many> <kind> this turn``. Of
    any creature phase names no kind. ``<how many> <kind> attacked this turn``: whoever
    controls them, and there phase names it."""

    def so_many(read: list) -> Compare:
        _you, many, of, _turn = read
        qty: dict = {"type": "AttackedThisTurn", "scope": "Controller"}
        if of != Filter(("Creature",)):
            qty["filter"] = of.node()
        return Compare(qty, *_compared(*many))

    def whoevers(read: list) -> Compare:
        many, of, _attacked = read
        qty = {"type": "AttackedThisTurn", "scope": "All", "filter": of.node()}
        return Compare(qty, *_compared(*many))

    said = say(lit("you attacked with"), _HOW_MANY, one_kind(ctx), lit("this turn"))
    theirs_too = say(_HOW_MANY, one_kind(ctx), lit("attacked this turn"))
    return comb.alt(
        said.map(so_many),
        theirs_too.map(whoevers),
        comb.value(YOU_ATTACKED, lit("you attacked this turn")),
    )


def _done_to_it(ctx: ParseContext) -> comb.Parser[FirstTime]:
    """What was done to an object, a deed an arm: ``+1/+1 counters have been put on that
    permanent``, ``that creature has become tapped``."""

    def counters(read: list) -> FirstTime:
        kind, who = read
        of = {"counters": _held(kind)} if kind else {}  # of one kind: a slot of ours
        named = Named(who.node, who.kinds)
        return FirstTime(named, "FirstTimeObjectCountersAddedThisTurn", of)

    def tapped(read: list) -> FirstTime:
        return FirstTime(
            Named(read[0].node, read[0].kinds), "FirstTimeObjectTappedThisTurn"
        )

    one = already_named(ctx)
    return comb.alt(
        say(ANY_COUNTER_NOUN, "have been put on", one).map(counters),
        say(one, "has become tapped").map(tapped),
    )


_FIRST_TIME = lit("it's the first time")


def _first_time(ctx: ParseContext) -> comb.Parser[Condition]:
    """``it's the first time <deed> this turn``, asked of the event's own object."""

    def there() -> comb.Parser[list]:
        return say(_done_to_it(ctx), "this turn")

    def of_the_event(read: tuple[str, list]) -> FirstTime | None:
        (first,) = read[1]
        return first if first.who == ctx.event else None

    return map_opt(only_behind(_FIRST_TIME, there), of_the_event)


#: What was attacked, where it is no player (CR 508.1b).
_A_BATTLE = {"attacked": "Battle"}


def _went_to_attack(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<object> attacked this turn``, ``<object> attacked a battle this turn``."""

    def attacked(read: list) -> Is:
        one, a_battle, _turn = read
        deed = {"type": "AttackedThisTurn", **(_A_BATTLE if a_battle else {})}
        return Is(Named(one.node, one.kinds), _typed((), deed))

    def go(s: str) -> tuple[Is, str] | None:
        if NAMES_ONE.run(s) is None:
            return None
        who = comb.alt(map_opt(lit("it"), lambda _said: ctx.it()), already_named(ctx))
        one = say(who, "attacked").map(lambda read: read[0])
        there = say(one, comb.opt(lit("a battle")), lit("this turn"))
        return there.map(attacked).run(s)

    return comb.Parser(go)


_THERE_ARE = say("there are", _HOW_MANY)


def _there_are(ctx: ParseContext) -> comb.Parser[Condition]:
    """``there are <how many> unlocked doors among Rooms you control``."""
    counted = only_behind(_THERE_ARE, lambda: unlocked_doors(ctx))
    return counted.map(lambda read: Compare(read[1]["qty"], *_compared(*read[0][0])))


#: ``you played <how many> lands this turn``.
_LANDS_PLAYED = map_opt(
    say(
        one_of({"you played": False, "you've played": False, "you didn't play": True}),
        _HOW_MANY,
        comb.alt(lit("lands"), lit("land")),
        "this turn",
    ),
    _lands_played,
)


def _who_controls(ctx: ParseContext) -> comb.Parser[tuple[str | dict | None, bool]]:
    """Whose permanents are counted, by phase's ``ControllerRef`` (``None``: a player's,
    whoever that is), and whether the sentence denies it."""
    said: dict[str, tuple[str | dict | None, bool]] = {
        "a player controls": (None, False),
        "you control": ("You", False),
        "you don't control": ("You", True),
        "an opponent controls": ("Opponent", False),
    }
    if ctx.player is not None:
        theirs = whose(ctx.player)
        said["that player controls"] = (theirs, False)
        said["that player doesn't control"] = (theirs, True)
    return one_of(said)


# ── What happened this turn ──────────────────────────────────────────────────


def _went(origin: str | None, to: str | None, of: Filter) -> dict:
    zones = {"from": origin, "to": to}
    said = {name: zone for name, zone in zones.items() if zone}
    return {"type": "ZoneChangeCountThisTurn", **said, "filter": of.node()}


#: Whose count of them phase asks. "An opponent's": one of them alone, not what all of
#: them have together.
_THEIRS = {
    "You": {"type": "Controller"},
    "Opponent": {"type": "Opponent", "aggregate": "Max"},
}


def _entered(of: Filter, whose: str | None) -> dict | None:
    if whose is None:
        return None  # whose is not said, and phase counts them a player
    who = _THEIRS[whose]
    return {"type": "BattlefieldEntriesThisTurn", "player": who, "filter": of.node()}


def _died(of: Filter, whose: str | None) -> dict:
    if whose:
        here = (*of.properties, {"type": "InZone", "zone": "Battlefield"})
        of = replace(of, controller=whose, properties=here)
    return _went("Battlefield", "Graveyard", of)


def _left(of: Filter, whose: str | None) -> dict:
    return _went("Battlefield", None, replace(of, controller=whose) if whose else of)


#: What happened to permanents, and phase's count of it for the turn.
_BEFELL = one_of(
    {
        "entered the battlefield": _entered,
        "entered": _entered,
        "died": _died,
        "left the battlefield": _left,
    }
)
#: "You had ... enter the battlefield".
_BEFELL_YOU = one_of({"enter the battlefield": _entered})
_UNDER = one_of(
    {"under your control": "You", "under an opponent's control": "Opponent"}
)
#: The turn it happened in. The last one is a slot of ours, on what entered alone.
_WHICH_TURN = one_of({"this turn": None, "last turn": "LastTurn"})
_YOU_OWN_IT = {"type": "Owned", "controller": "You"}
#: Where cards went: from which zone, to which, and whose they are.
_CARDS_WENT = comb.alt(
    comb.value(
        (None, "Exile", ()), say(comb.alt(lit("was"), lit("were")), "put into exile")
    ),
    comb.value(("Graveyard", None, (_YOU_OWN_IT,)), lit("left your graveyard")),
)


def _cards_went(read: list) -> dict:
    """A token is no card (phase: ``NonToken``)."""
    types, (origin, to, whose) = read
    kinds = tuple(t for t in types if t != "Card")
    return _went(origin, to, Filter(kinds, None, (*whose, {"type": "NonToken"})))


def _entered_so(read: list) -> dict | None:
    """What befell permanents, and how they came: "entered ... face down"."""
    what, befell, hidden, whose = read
    if hidden is not None:
        if befell is not _entered:
            return None
        what = replace(what, properties=(*what.properties, FACE_DOWN))
    return befell(what, whose)


def _happened(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<how many> <kind> entered under your control this turn``, ``died this turn``,
    ``you had <how many> <kind> enter the battlefield under your control last turn``,
    ``<how many> <kind> cards were put into exile this turn``."""

    def so_many(read: list) -> Condition | None:
        many, qty, turn = read
        if turn is not None:
            if qty["type"] != "BattlefieldEntriesThisTurn":
                return None
            qty = {**qty, "window": turn}
        return Compare(qty, *_compared(*many))

    another = another_than_it(ctx) or None
    other = map_opt(lit("another"), lambda _said: another and ((1, None), another))
    how = comb.alt(_HOW_MANY.map(lambda many: (many, ())), other)

    def permanents(s: str) -> tuple[Condition, str] | None:
        had = comb.tag("you had ").run(s)
        befell = _BEFELL_YOU if had else _BEFELL
        read = how.run(had[1] if had else s)
        if read is None or read[1][:1] != " ":
            return None
        (many, than), rest = read
        what = one_kind(ctx, other=than)
        down = comb.opt(lit("face down"))
        counted = map_opt(say(what, befell, down, comb.opt(_UNDER)), _entered_so)
        return map_opt(say(comb.succeed(many), counted, _WHICH_TURN), so_many).run(
            rest[1:]
        )

    went = say(CARD_OF, _CARDS_WENT).map(_cards_went)
    cards = say(_HOW_MANY, went, comb.value(None, lit("this turn"))).map(so_many)
    return comb.alt(comb.Parser(permanents), cards)


_ONCE = comb.succeed((1, None))
_OF_LIFE = comb.alt(
    comb.value((1, None), lit("life")), say(_AT_LEAST, "life").map(lambda r: r[0])
)
_OF_CARDS = say(_HOW_MANY, CARDS).map(lambda read: read[0])
_OF_LANDS = say(_HOW_MANY, comb.alt(lit("lands"), lit("land"))).map(lambda r: r[0])


#: The tag of an exhaust ability (CR 702.177a).
EXHAUST = {"type": "Exhaust"}


def _exhausts(player: dict) -> dict:
    return {"type": "AbilitiesActivatedThisTurn", "player": player, "tag": EXHAUST}


def did(who: str) -> comb.Parser[Compare]:
    """What a player did this turn, by phase's count of it: "attacked", "lost 3 or more
    life", "cast a noncreature spell". ``who`` is you (``Controller``) or, for "each
    player who ...", the one of them (``ScopedPlayer``); the words are the same. The
    last three are slots of ours."""
    player = {"type": who}
    counts = (
        ("attacked", _ONCE, {"type": "AttackedThisTurn", "scope": who}),
        ("lost", _OF_LIFE, {"type": "LifeLost", "player": player}),
        ("gained", _OF_LIFE, {"type": "LifeGained", "basis": player}),
        ("drew", _OF_CARDS, {"type": "CardsDrawnThisTurn", "player": player}),
        ("drawn", _OF_CARDS, {"type": "CardsDrawnThisTurn", "player": player}),
        ("discarded", _OF_CARDS, {"type": "CardsDiscardedThisTurn", "player": player}),
        ("played", _OF_LANDS, {"type": "LandsPlayedThisTurn", "player": player}),
        ("scried", _ONCE, deeds("Scry", who)),
        ("surveilled", _ONCE, deeds("Surveil", who)),
        ("tapped", say(ARTICLE, "land for mana"), deeds("TapLandForMana", who)),
        ("turned", say(ARTICLE, "permanent face up"), deeds("TurnFaceUp", who)),
        ("activated", say(ARTICLE, "exhaust ability"), _exhausts(player)),
    )

    def of(verb: str, many: comb.Parser, qty: dict) -> comb.Parser[Compare]:
        return say(verb, many).map(lambda read: _so_often(qty, read[0]))

    cast = say("cast", _HOW_MANY, comb.opt(SPELL_KIND), SPELLS).map(
        lambda read: _so_often(spells_cast(who, read[1]), read[0])
    )
    return say(comb.alt(cast, *(of(*row) for row in counts)), "this turn").map(
        lambda read: read[0]
    )


def _so_often(qty: dict, many: tuple | list) -> Compare:
    return Compare(qty, *_compared(*(many if isinstance(many, tuple) else (1, None))))


def _never(read: Compare) -> Compare | None:
    """``read`` denied, where it asks for the deed done once at the least."""
    once = (read.comparator, read.count) == ("GE", 1)
    return replace(read, comparator="EQ", count=0) if once else None


#: "You've surveilled this turn", "you attacked this turn", "you haven't activated an
#: exhaust ability this turn".
_YOU_DEED = comb.alt(
    say(one_of({"you've": None, "you": None}), did("Controller")).map(
        lambda read: read[1]
    ),
    map_opt(say("you haven't", did("Controller")), lambda read: _never(read[0])),
)


# ── What a player controls, and what lies in a graveyard ─────────────────────


def _controls(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<player> controls <how many> <kind>``."""
    how = comb.alt(_HOW_MANY, comb.value("another", lit("another")))

    def go(s: str) -> tuple[Condition, str] | None:
        read = say(_who_controls(ctx), how).run(s)
        if read is None or read[1][:1] != " ":
            return None
        ((whose, denied), many), rest = read
        if whose is None:
            return None  # no node of phase's counts them a player for "a player"
        single = many in ("another", (1, None))
        if not single and (denied or whose == "Opponent"):
            return None  # an opponent's two, not two opponents' one each
        other = another_than_it(ctx) if many == "another" else ()
        if other is None or (other and whose != "You"):
            return None
        found = filters(ctx, other=other).run(rest[1:])
        if found is None:
            return None
        (kinds, joints), rest = found
        if " and " in joints or any(f.controller for f in kinds):
            return None
        here = on_the_battlefield([replace(f, controller=whose) for f in kinds])
        comparator, count = ("GE", 1) if single else _compared(*many)
        qty = {"type": "ObjectCount", "filter": here}
        if denied:
            return Compare(qty, "EQ", 0), rest
        return Compare(qty, comparator, count, here if single else None), rest

    return comb.Parser(go)


def _most(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<player> controls more <kind> than each other player``."""

    def ahead(read: list) -> Condition | None:
        (whose, denied), kind = read
        if denied or whose == "Opponent":
            return None  # "an opponent controls more": which of them is not said
        return Most(kind.node(), whose and replace(kind, controller=whose).node())

    more = say("more", one_kind(ctx), "than each other player").map(lambda r: r[0])
    return map_opt(say(_who_controls(ctx), more), ahead)


#: ``<player> controls enchanted creature``: the one this card is attached to. That
#: another player does is that you don't.
_ENCHANTED = Filter(("Creature",), "You", ({"type": "EnchantedBy"},))
_BEARER_IS_YOURS = say(
    one_of({"you control": False, "another player controls": True}),
    comb.value(on_the_battlefield([_ENCHANTED]), lit("enchanted creature")),
).map(lambda r: Holds(r[1], denied=r[0]))


def _yard(types: tuple, least: int, most: int | None) -> Compare:
    """So many cards of a kind in your graveyard."""
    kind = {"card_types": list(types), "scope": "Controller"}
    qty = {"type": "ZoneCardCount", "zone": "Graveyard", **kind}
    if types == ("Card",):
        qty = _of_yours("GraveyardSize")
    return Compare(qty, *_compared(least, most))


def _yard_of(kind: Filter) -> Compare:
    """One card of a kind in your graveyard that its types alone do not say."""
    where = {"zone": "Graveyard", "card_types": [], "scope": "Controller"}
    return Compare({"type": "ZoneCardCount", **where, "filter": kind.node()}, "GE", 1)


_A_CARD = say(ARTICLE, CARD_OF).map(lambda r: _yard(r[1], 1, None))
_HERE = lit("in your graveyard")
_IN_YOUR_YARD = comb.alt(
    say(_A_CARD, "is", _HERE).map(lambda r: r[0]),
    say(separated(_A_CARD, " and "), "are", _HERE).map(
        lambda r: Joined("And", tuple(r[0][0]))
    ),
    map_opt(
        say(
            comb.alt(lit("there are"), lit("there is")),
            _HOW_MANY,
            CARD_OF,
            _HERE,
        ),
        lambda r: _yard(r[2], *r[1]),
    ),
    # "a colorless creature card": phase counts it by a filter, for its table of kinds
    # holds card types alone
    say("there is", ARTICLE, COLOR_COUNT, CARD_OF, _HERE).map(
        lambda r: _yard_of(Filter(r[2], None, (r[1],)))
    ),
)

#: What a card has that its types do not say.
_THAT_HAS = say(
    "that has", ARTICLE, one_of({"Adventure": {"type": "HasAdventure"}})
).map(lambda r: r[1])
_OWNED_IN = one_of(CARDS_LIE)


def _owned(read: list) -> Holds:
    types, zone, has = read
    where = (_YOU_OWN_IT, {"type": "InZone", "zone": zone})
    return Holds(Filter(types, None, (*where, *([has] if has else ()))).node())


#: ``you own a <kind> card in <zone> [that has an Adventure]``.
_YOU_OWN = say(
    say("you own", ARTICLE, CARD_OF).map(lambda r: r[1]),
    _OWNED_IN,
    comb.opt(_THAT_HAS),
).map(_owned)


_IN_HAND = one_of(bag(("cards in hand", "card in hand"), "HandSize"))


def _holding(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<player> has <how many> cards in hand``."""
    has = {"you have": {"type": "Controller"}}
    if ctx.player == {"type": "ScopedPlayer"}:
        has["that player has"] = ctx.player
    return say(one_of(has), _HOW_MANY, _IN_HAND).map(
        lambda r: Compare({"type": r[2], "player": r[0]}, *_compared(*r[1]))
    )


#: ``you have N or more life``.
_LIFE = say("you have", say(NUMBER, "or more").map(lambda r: r[0]), lit("life")).map(
    lambda r: Compare(_of_yours("LifeTotal"), "GE", r[0])
)


def _of_yours(kind: str) -> dict:
    return {"type": kind, "player": {"type": "Controller"}}


_STATE = one_of(
    {
        **STATES_OF_ONE,
        "face down": FACE_DOWN,
        "attacking a battle": {**STATES_OF_ONE["attacking"], **_A_BATTLE},
    }
)
#: Whether the sentence denies it: with the object in front, and with "it" in the verb.
_BE = one_of({"is": False, "isn't": True, "are": False, "aren't": True})
_IT_IS = one_of({"it's": False, "it isn't": True, "it's not": True})


def _typed(types: tuple = (), *properties: dict) -> dict:
    return {
        "type": "Typed",
        "type_filters": list(types),
        "controller": None,
        "properties": list(properties),
    }


def _of_a_kind(ctx: ParseContext) -> comb.Parser[dict]:
    """``a <kind>``: of what kind, and nothing of whose it is or where."""

    def bare(read: list) -> dict | None:
        _one, (kinds, joints) = read
        more = " and " in joints or any(f.controller or f.properties for f in kinds)
        return None if more else joined(kinds)

    return map_opt(say(ARTICLE, filters(ctx)), bare)


def _being(ctx: ParseContext) -> comb.Parser[tuple[list[dict], bool]]:
    """``enchanted or equipped``, ``a creature``, ``a Wolf or Werewolf``, ``red``: what
    an object is, and whether any one of the several is enough."""
    states = map_opt(
        separated(_STATE, " or ", " and "),
        lambda r: (r[0], r[1]) if len(set(r[1])) <= 1 else None,
    ).map(
        lambda r: ([_typed((), state) for state in r[0]], r[1] == [" or "] * len(r[1]))
    )
    kind = _of_a_kind(ctx).map(lambda node: ([node], False))
    color = separated(COLOR, " and/or ", " or ").map(_colored)
    return comb.alt(states, kind, color)


def _colored(read: tuple[list[str], list[str]]) -> tuple[list[dict], bool]:
    """``red``, ``white and/or blue``: one filter, of any one of the colors."""
    each = [_typed((), {"type": "HasColor", "color": name}) for name in read[0]]
    return [{"type": "Or", "filters": each} if each[1:] else each[0]], False


def _is(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<object> is <state>``, ``is <state> or <state>``, ``is a <kind>``, ``has
    flying``, ``has power 4 or greater``."""

    def made(read: list) -> Condition:
        who, denied, (said, any_one) = read
        if who.bearer and said[0]["type"] == "Or":
            # phase asks of what holds this card one kind at a time
            said, any_one = said[0]["filters"], True
        of = tuple(Is(Named(who.node, who.kinds), node, denied) for node in said)
        if len(of) == 1:
            return of[0]
        # neither: "isn't enchanted or equipped" denies both
        return Joined("Or" if any_one != denied else "And", of)

    has = say(already_named(ctx), "has", HAS_WITH).map(
        lambda r: Is(Named(r[0].node, r[0].kinds), _typed((), r[1]))
    )
    it_is = map_opt(say(_IT_IS, _being(ctx)), lambda r: _of_it(ctx, r))
    return comb.alt(
        it_is.map(made), say(already_named(ctx), _BE, _being(ctx)).map(made), has
    )


#: What a condition calls "that <kind>".
_SPOKEN_OF = ("card", "creature", "permanent", "spell")
_ITS_OR_THAT_ONES = one_of(
    {
        "its": "its",
        **{f"{word} {kind}'s": kind for kind in _SPOKEN_OF for word in ("that", "the")},
    }
)


def _of_a_size(ctx: ParseContext) -> comb.Parser[Condition]:
    """``its power is 4 or greater``, ``that card's mana value is 1 or less``: of what
    was named before. Of the card itself phase compares a number (Deathknell
    Berserker), which is left to it."""

    def named(whose: str) -> Named | None:
        one = ctx.it() if whose == "its" else ctx.that(whose)
        return None if one is None or one.node == SELF else one

    whose = map_opt(_ITS_OR_THAT_ONES, named)
    return say(whose, SIZE_IS).map(lambda read: Is(read[0], _typed((), read[1])))


def _is_and_has(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<object> is <state>, <state>, and has <how many> counters on it``."""
    states = separated(_STATE, ", ").map(lambda read: read[0])
    has = say(comb.opt(_HOW_MANY), ANY_COUNTER_NOUN, ON_THEM)
    also = comb.alt(comb.tag(", and has "), comb.tag(" and has "))
    joined_to = comb.preceded(also, has)

    def made(read: tuple[list, list]) -> Condition:
        (who, _is_it, held), (many, kind, _on) = read
        named = Named(who.node, who.kinds)
        least, most = many or (1, None)
        of = [Is(named, _typed((), state)) for state in held]
        return Joined(
            "And",
            (*of, CountersOn(named, left=False, kind=kind, least=least, most=most)),
        )

    return comb.seq2(say(already_named(ctx), "is", states), joined_to).map(
        lambda r: made(([r[0][0], None, r[0][1]], r[1]))
    )


def _protected(ctx: ParseContext) -> comb.Parser[Condition]:
    """``an opponent protects it``, ``you protect that battle`` (CR 310.9)."""
    who = one_of({"an opponent protects": "Opponent", "you protect": "You"})

    def made(read: list) -> Condition:
        by, battle = read
        protector = {"type": "ProtectorMatches", "controller": by}
        return Is(Named(battle.node, battle.kinds), _typed((), protector))

    return say(who, already_named(ctx)).map(made)


#: ``no counters``, ``three or more charge counters``: the total the removing told of,
#: in the form phase's own change for these words has (its request #12774, open in
#: December 2026).
_SO_MANY_COUNTERS = say(
    comb.alt(comb.value(("EQ", 0), lit("no")), _AT_LEAST.map(lambda n: ("GE", n[0]))),
    ANY_COUNTER_NOUN,
)
_WAS = comb.alt(lit("was"), lit("were"), lit("is"), lit("are"))


def _went_this_way(ctx: ParseContext) -> comb.Parser[Condition]:
    """``an instant card or a card with flash is exiled this way``, ``no counters were
    removed this way``: what the instruction before did, and to what."""

    def of_kinds(read: tuple[list, list[str]]) -> Condition | None:
        found = [kind for _one, (several, _joints) in read[0] for kind in several]
        theirs = any(kind.controller for kind in found)
        return None if theirs else WentThisWay(joined(found))

    def as_many(read: list) -> Condition | None:
        many, kind = read
        total = Compare({"type": "PreviousEffectAmount"}, *many)
        return total if kind in (None, ctx.removed) else None

    card = say(ARTICLE, filters(ctx, moved=True))
    of = {
        "exiled": map_opt(separated(card, " or "), of_kinds),
        "removed": map_opt(_SO_MANY_COUNTERS, as_many),
    }
    if ctx.this_way not in of:
        return comb.alt()
    said = say(of[ctx.this_way], _WAS, ctx.this_way, "this way")
    return said.map(lambda read: read[0])


def _was_hit(ctx: ParseContext) -> comb.Parser[Condition]:
    """``a player is dealt damage this way``, ``a nonred permanent is ...``: said of the
    one target the card dealt damage to."""
    if ctx.dealt is None:
        return comb.alt()
    one = ctx.dealt.node

    def of_a_kind(read: dict) -> Condition:
        return WasHit(Named(one, kinds_of(read)), read)

    whom = comb.alt(
        comb.value(WasHit(Named(one, A_PLAYER), None), lit("a player")),
        _of_a_kind(ctx).map(of_a_kind),
    )
    return say(whom, "is dealt damage", "this way").map(lambda read: read[0])


_A_TYPE = one_of({kind.lower(): kind for kind in (*PERMANENT_TYPES, *SPELL_TYPES)})
_FACES = comb.value({"type": "DoubleFaced"}, lit("double-faced"))


def _was_a(ctx: ParseContext) -> comb.Parser[Condition]:
    """ "it was a creature", "they were a creature", of the card that died."""
    if ctx.it() != Named(SELF):
        return comb.alt()
    was = lit("they were") if ctx.they_are else lit("it was")
    said = say(comb.value(None, was), ARTICLE, _A_TYPE)
    return said.map(lambda read: WasA(Named(SELF), read[2]))


def _shown(ctx: ParseContext) -> comb.Parser[Condition]:
    """ "it's a creature or land card", "it's a land or double-faced card", of the one
    card that was just revealed."""
    if not ctx.shown:
        return comb.alt()
    kinds = separated(_A_TYPE, ", or ", ", ", " or ").map(lambda read: tuple(read[0]))
    either = say(kinds, "or", _FACES).map(lambda read: Shown(*read))
    said = say("it's", ARTICLE, comb.alt(either, kinds.map(Shown)), "card")
    return said.map(lambda read: read[1])


def _namesake(ctx: ParseContext) -> comb.Parser[Condition]:
    """``another permanent with the same name is on the battlefield``: of the target the
    instruction in front names (CR 201.2a)."""
    if not ctx.last or ctx.last.node != PARENT:
        return comb.alt()
    alike = _so_called(ctx)

    def there(s: str) -> tuple[Condition, str] | None:
        read = alike.run(s)
        rest = _IS_THERE.run(read[1]) if read else None
        if read is None or rest is None:
            return None
        return Compare({"type": "ObjectCount", "filter": read[0]}, "GE", 1), rest[1]

    return comb.Parser(there)


_IS_THERE = comb.tag(" is on the battlefield")


def _so_called(ctx: ParseContext) -> comb.Parser[dict]:
    """ "another permanent with the same name": as the target has."""
    apart = {"type": "DistinctFrom", "reference": PARENT}
    of = ({"type": "SameNameAsParentTarget"}, apart)

    def alike(read: list) -> dict | None:
        kind = read[0]
        if kind.controller or kind.properties:
            return None
        return replace(kind, properties=of).node()

    return map_opt(say("another", one_kind(ctx), "with the same name"), alike)


def _exploited(ctx: ParseContext) -> comb.Parser[Condition]:
    """``the exploited creature had power 3 or greater``: as it last was (CR 608.2h),
    asked where the event is of a creature that exploits."""
    if not ctx.exploits:
        return comb.alt()
    had = say("the exploited creature", "had", HAS_WITH)
    return had.map(lambda read: Is(Named(EXPLOITED), _typed((), read[0])))


def _of_it(ctx: ParseContext, read: list) -> list | None:
    named = ctx.it()
    return [named, *read] if named else None


def _paid(ctx: ParseContext) -> comb.Parser[Condition]:
    """``a <kind> was sacrificed [this way]``: said of what the cost gave up, so only
    where the cost did ("this turn" is another question, and is left over)."""

    def go(s: str) -> tuple[Condition, str] | None:
        said = comb.alt(ARTICLE, lit("the")).run(s)
        if not ctx.sacrificed or said is None or said[1][:1] != " ":
            return None
        found = filters(ctx).run(said[1][1:])
        if found is None:
            return None
        (kinds, _joints), rest = found
        behind = say("was sacrificed", comb.opt(lit("this way"))).run(rest[1:])
        return (Paid(joined(kinds)), behind[1]) if behind else None

    return comb.Parser(go)


#: ``X is <n>``, ``X is <n> or more``, ``X was <n> or greater``: the X that was paid, so
#: not where the words tell another ("..., where X is ...": CR 107.3a).
_X_IS = say(
    comb.alt(lit("X is"), lit("X was")),
    comb.alt(
        _AT_LEAST,
        say(NUMBER, "or greater").map(lambda read: (read[0], None)),
        _AT_MOST,
        NUMBER.map(lambda n: (n, n)),
    ),
).map(lambda read: Compare({"type": "CostXPaid"}, *_compared(*read[1])))

_PIPS = comb.many(symbols({sign: color for color, sign in MANA_SIGNS.items()}))
_WAS_SPENT = one_of({"was spent": False, "wasn't spent": True})
_ON_THE_CAST = ("was spent", "to cast it")


def _spent(ctx: ParseContext) -> comb.Parser[Condition]:
    """``<mana> was / wasn't spent to cast <it>``, ``no mana was spent to cast it``."""
    this = one_of({"~": SELF, "this spell": SELF})
    cast = comb.alt(this.map(Named), map_opt(lit("it"), lambda _it: ctx.it()))
    pips = map_opt(_PIPS, lambda colors: tuple(colors) or None)

    def of_a_color(read: list) -> Condition | None:
        colors, denied, who = read
        return Spent(Named(who.node), colors, None, denied) if who.itself else None

    def of_none(read: list) -> Condition | None:
        said, denied, who = read
        text = " ".join((said, *_ON_THE_CAST))
        return Spent(Named(who.node), (), text, denied)

    none = comb.alt(lit("no mana"), lit("{C}"))
    return comb.alt(
        map_opt(say(pips, _WAS_SPENT, "to cast", cast), of_a_color),
        map_opt(say(none, _WAS_SPENT, "to cast", cast), of_none),
    )


_TURN = one_of(
    {"it's your turn": YourTurn(), "it's not your turn": YourTurn(yours=False)}
)
_DID = comb.alt(
    comb.value(YouDid(), lit("you do")), comb.value(Denied(YouDid()), lit("you don't"))
)

#: One condition: a new one is an arm here.
KINDS: tuple[Callable[[ParseContext], comb.Parser[Any]], ...] = (
    _counters,
    _stands,
    _cast_from,
    _cast_for,
    _paid_more,
    _spells_cast,
    lambda _ctx: _LANDS_PLAYED,
    _attacked,
    _went_to_attack,
    _first_time,
    _there_are,
    _happened,
    lambda _ctx: _YOU_DEED,
    lambda _ctx: _DAMAGE_DEALT,
    _controls,
    _most,
    lambda _ctx: _BEARER_IS_YOURS,
    lambda _ctx: _IN_YOUR_YARD,
    lambda _ctx: _YOU_OWN,
    _holding,
    lambda _ctx: _LIFE,
    lambda _ctx: _TURN,
    lambda _ctx: _DID,
    lambda ctx: comb.alt() if ctx.tells_x else _X_IS,
    _paid,
    _spent,
    _protected,
    _went_this_way,
    _was_hit,
    _was_a,
    lambda _ctx: comb.value(IsMonarch(), say("you're", "the monarch")),
    _shown,
    _is_and_has,
    _of_a_size,
    _is,
    _namesake,
    _exploited,
)


def condition(ctx: ParseContext) -> comb.Parser[Condition]:
    """One condition, or several joined by one word."""
    one = comb.alt(*(kind(ctx) for kind in KINDS))

    def join(read: tuple[list[Condition], list[str]]) -> Condition | None:
        of, said = read
        if not said:
            return of[0]
        if len(set(said)) > 1:
            return None  # "A and B or C": which binds first is not said
        return Joined("And" if said[0] == " and " else "Or", tuple(of))

    return map_opt(separated(one, " and ", " or "), join)


def spoken_of(read: Condition) -> Named | None:
    """The object a condition spoke of, which "it" may name behind it. One it asks for
    and does not name ("if you control a creature") is ``UNTOLD``: "it" may be that one,
    and phase has no node for it."""
    match read:
        case Joined(_how, of):
            named = [n for c in of if (n := spoken_of(c)) is not None]
            alike = all(n == named[0] for n in named)
            return (named[0] if alike else UNTOLD) if named else None
        case (
            CountersOn()
            | Is()
            | Spent()
            | Stands()
            | CastFrom()
            | CastFor()
            | FirstTime()
            | WasHit()
        ):
            return read.who
        case Compare(qty={"type": "AttackedThisTurn"}) if (
            read.qty.get("filter") is None
        ):
            return None  # "you attacked this turn": with what is not asked
        case Compare(count=1) | Holds() | Paid() | WentThisWay():
            return UNTOLD
    return None


def zone_asked(read: Condition | None) -> str | None:
    """The zone a condition asks its card to be in, alone or beside another thing."""
    match read:
        case Stands():
            return read.zone
        case Joined("And", of):
            return next((zone for c in of if (zone := zone_asked(c))), None)
    return None


def instead(node: dict) -> dict:
    """The condition ``node`` of an instruction done in the place of the one before
    it (CR 614.1a), as phase writes it."""
    paid = node.get("variant") if node["type"] == "CastVariantPaid" else None
    if paid in _COSTS_WITH_AN_INSTEAD.values():
        return {"type": "CastVariantPaidInstead", "variant": paid}
    if node == {"type": "AdditionalCostPaid"}:
        return {"type": "AdditionalCostPaidInstead"}
    return {"type": "ConditionInstead", "inner": node}


#: Every word phase has for a condition of that sort.
INSTEAD = frozenset(
    {
        "AdditionalCostPaidInstead",
        "CastVariantPaidInstead",
        "ConditionInstead",
        "TargetHasKeywordInstead",
    }
)


# ── A condition as each layer of phase's tree writes it ──────────────────────


#: The other way round, comparator by comparator.
_ELSE = {"GE": "LT", "LT": "GE", "GT": "LE", "LE": "GT", "EQ": "NE", "NE": "EQ"}


def denied(read: Condition) -> Condition:
    """What an "unless" asks: that ``read`` is not so. Of one count phase turns the
    comparison round, of several joined by "or" it denies the whole."""
    if isinstance(read, Compare):
        return replace(read, comparator=_ELSE[read.comparator], one=None)
    return Denied(read)


def of_class_level(level: int) -> dict:
    """ "As long as this Class is level N or greater" (CR 717.2a)."""
    return {"type": "ClassLevelGE", "level": level}


def both(front: dict | None, behind: dict | None) -> dict | None:
    """What the "if" in front of an instruction and the "unless" behind it ask, as they
    are written."""
    if front is None or behind is None:
        return front or behind
    more = behind["conditions"] if behind["type"] == "And" else [behind]
    return {"type": "And", "conditions": [front, *more]}


def _held(kind: str | None) -> dict:
    return {"type": "OfType", "data": kind} if kind else {"type": "Any"}


def _not(node: dict, *, denied: bool) -> dict:
    return {"type": "Not", "condition": node} if denied else node


def _holds(read: Holds, layer: Layer) -> dict:
    """That one is there: a node of its own in a static ability, a count elsewhere."""
    if layer == "static":
        return _not({"type": "IsPresent", "filter": read.filter}, denied=read.denied)
    bound = ("EQ", 0) if read.denied else ("GE", 1)
    qty = {"type": "ObjectCount", "filter": read.filter}
    return _compare(Compare(qty, *bound), layer)


def _compare(read: Compare, layer: Layer) -> dict:
    if read.one and layer == "static":
        return {"type": "IsPresent", "filter": read.one}
    none = (read.qty["type"], read.comparator, read.count) == ("ObjectCount", "EQ", 0)
    if none and layer == "static":
        there = {"type": "IsPresent", "filter": read.qty["filter"]}
        return {"type": "Not", "condition": there}
    if read.one and layer == "trigger" and read.qty["type"] == "ObjectCount":
        return {"type": "ControlsType", "filter": read.one}
    return {
        "type": "QuantityCheck" if layer == "instruction" else "QuantityComparison",
        "lhs": {"type": "Ref", "qty": read.qty},
        "comparator": read.comparator,
        "rhs": fixed(read.count),
    }


def _on_the_card(read: CountersOn) -> dict | None:
    """Counters on the card itself, asked by its trigger or its static ability."""
    if read.who.node != SELF or read.left:
        return None
    bounds = {"minimum": read.least, "maximum": read.most}
    if read.most is None:
        del bounds["maximum"]
    return {"type": "HasCounters", "counters": _held(read.kind), **bounds}


def _had(read: CountersOn, ctx: ParseContext) -> dict | None:
    """Counters the event's own object had as it left: one at least, none, or a number
    of them, which phase compares as it counts them."""
    if read.who != ctx.event:
        return None
    if read.kind is not None and read.least > 1 and read.most is None:
        its = {"type": "CountersOn", "scope": {"type": "EventSource"}}
        counted = {"type": "Ref", "qty": {**its, "counter_type": read.kind}}
        asked = {"type": "QuantityComparison", "lhs": counted, "comparator": "GE"}
        return {**asked, "rhs": fixed(read.least)}
    if (read.least, read.most) not in ((1, None), (0, 0)):
        return None
    had = {"type": "HadCounters", "counter_type": read.kind}
    return _not(had, denied=read.most == 0)


def had_of(read: Condition | None, ctx: ParseContext) -> str | None:
    """The kind of the counters a condition asks of the event's object that is gone."""
    asked = isinstance(read, CountersOn) and read.left and read.who == ctx.event
    return read.kind if asked else None


def _by_an_instruction(read: CountersOn) -> dict | None:
    """Counters on the card, or on the object chosen before."""
    if read.left:
        return None
    comparator, bound = _compared(read.least, read.most)
    if read.who.node == PARENT and "creature" in read.who.kinds:
        chosen = {
            "type": "Typed",
            "type_filters": ["Creature"],
            "controller": None,
            "properties": [counters(bound, comparator, read.kind)],
        }
        return {"type": "TargetMatchesFilter", "filter": chosen, "use_lki": False}
    if read.who.node != SELF:
        return None
    qty: dict = {"type": "CountersOn", "scope": {"type": "Source"}}
    if read.kind:
        qty["counter_type"] = read.kind
    return _compare(Compare(qty, comparator, bound), "instruction")


#: A static ability's own words for what is attached to the card.
_HELD_BY = {"Aura": "SourceIsEnchanted", "Equipment": "SourceIsEquipped"}


def _state(read: Is, layer: Layer, ctx: ParseContext) -> dict | None:
    if read.who.node == PARENT and layer == "instruction":
        matched = {"type": "TargetMatchesFilter", "filter": read.filter}
        return _not({**matched, "use_lki": False}, denied=read.denied)
    if read.who.node == EXPLOITED:
        was = {"type": "TargetMatchesFilter", "filter": read.filter, "use_lki": True}
        return (
            {**was, "subject": {"type": "EventTarget"}}
            if layer == "instruction"
            else None
        )
    if read.who.bearer and layer == "trigger" and not read.denied:
        both = ("type_filters", "properties")
        held = {name: [*read.who.node[name], *read.filter[name]] for name in both}
        return {"type": "ControlsType", "filter": {**read.who.node, **held}}
    if layer != "static" and read.who == ctx.event and ctx.moved is not None:
        origin, destination = ctx.moved
        went = {"origin": origin, "destination": destination, "filter": read.filter}
        node = {"type": "ZoneChangeObjectMatchesFilter", **went}
        return _not(node, denied=read.denied)
    if layer == "trigger" and read.who.node == TRIGGERING:
        about = {"type": "EventObjectMatchesFilter", "filter": read.filter}
        return _not(about, denied=read.denied)
    if layer == "static" and read.who.bearer and read.filter == _typed((), FACE_DOWN):
        return _not({"type": "EnchantedIsFaceDown"}, denied=read.denied)
    if layer == "static" and read.who == ctx.event and read.who.bearer:
        of = {"type": "RecipientMatchesFilter", "filter": read.filter}
        return _not(of, denied=read.denied)
    if read.who.node != SELF:
        return None
    state = (read.filter.get("properties") or [{}])[0]
    if state.get("type") == "Renowned":
        return None  # phase asks it of the card itself in a form of its own
    if state.get("type") in ("Tapped", "Untapped"):
        untapped = state["type"] == "Untapped"
        return _not({"type": "SourceIsTapped"}, denied=read.denied != untapped)
    if state.get("type") == "AttackedThisTurn" and layer != "static":
        return None  # phase asks it of the card itself in a form of its own
    if state == STATES_OF_ONE["attacking"] and layer != "trigger":
        return _not({"type": "SourceIsAttacking"}, denied=read.denied)
    if state.get("type") == "HasAttachment" and layer == "static":
        return _not({"type": _HELD_BY[state["kind"]]}, denied=read.denied)
    return _not(
        {"type": "SourceMatchesFilter", "filter": read.filter}, denied=read.denied
    )


def _mana_spent(read: Spent, layer: Layer) -> dict | None:
    if read.text is not None:
        named = {"type": "ManaSpentCondition", "text": read.text}
        return _not(named, denied=read.denied) if layer == "trigger" else None
    if layer == "static":
        return None
    nodes = [
        {
            "type": "ManaColorSpent",
            "color": {"type": "ManaSymbol", "color": color},
            "minimum": sum(1 for each in read.colors if each == color),
        }
        for color in dict.fromkeys(read.colors)
    ]
    several = {"type": "And", "conditions": nodes}
    return _not(several if nodes[1:] else nodes[0], denied=read.denied)


def _was_cast(read: CastFrom) -> dict:
    """ "From anywhere other than your hand": you cast it, and not from there."""
    whose = {"owner": read.owner} if read.owner else {}
    there = {"type": "WasCast", "zone": read.zone, "controller": "You", **whose}
    if not read.elsewhere:
        return there
    return {
        "type": "And",
        "conditions": [{"type": "WasCast"}, _not(there, denied=True)],
    }


def _harmed(read: WasHit) -> dict:
    """Phase asks that some damage was dealt, and then what the target is: an object
    of the kind, or no permanent at all, which is a player."""
    some = {"type": "PreviousEffectAmount", "comparator": "GT", "rhs": fixed(0)}
    of = {"type": "TargetMatchesFilter", "use_lki": read.filter is None}
    if read.filter is None:
        of = _not({**of, "filter": _typed(("Permanent",))}, denied=True)
        return {"type": "And", "conditions": [some, of]}
    is_one = [{"type": "HasObjectTarget"}, {**of, "filter": read.filter}]
    return {"type": "And", "conditions": [some, *is_one]}


def _of_the_shown(read: Shown) -> dict:
    """Phase asks for any of several types at once, and for a property beside them: one
    or the other is two questions."""
    of_types = {"type": "RevealedHasCardType", "card_types": [*read.types]}
    if read.property is None:
        return of_types
    beside = {**of_types, "card_types": [], "additional_filter": read.property}
    return {"type": "Or", "conditions": [of_types, beside]}


def _the_most(read: Most, layer: Layer) -> dict:
    """One player alone has the most; and where the words name a player, it is that one.
    The most of all players counts that player too, so that no "more than" fits it."""
    alone = {"type": "PlayerCount", "filter": of_the_most(read.kind)}
    one = _compare(Compare(alone, "EQ", 1), layer)
    if read.whose is None:
        return one
    theirs = {"type": "ObjectCount", "filter": read.whose}
    has_it = {
        "type": one["type"],
        "lhs": {"type": "Ref", "qty": theirs},
        "comparator": "GE",
        "rhs": most_of(read.kind),
    }
    return {"type": "And", "conditions": [has_it, one]}


def _turn(read: YourTurn, layer: Layer) -> dict:
    node = {
        "trigger": {"type": "DuringPlayersTurn", "player": {"type": "Controller"}},
        "instruction": {"type": "IsYourTurn"},
        "static": {"type": "DuringYourTurn"},
    }[layer]
    return _not(node, denied=not read.yours)


def lower(read: Condition, layer: Layer, ctx: ParseContext) -> dict | None:
    """``read`` as ``layer`` of phase's tree writes it, ``None`` where it cannot."""
    match read:
        case Joined(how, of):
            nodes = [lower(c, layer, ctx) for c in of]
            return None if None in nodes else {"type": how, "conditions": nodes}
        case Denied(of):
            node = lower(of, layer, ctx)
            return node and _not(node, denied=True)
        case Compare():
            return _compare(read, layer)
        case Holds():
            return _holds(read, layer)
        case YourTurn():
            return _turn(read, layer)
        case YouDid():
            signal = {"type": "EffectOutcome", "signal": "OptionalEffectPerformed"}
            signal = signal if read.at_once else {"type": "WhenYouDo"}
            return signal if layer == "instruction" else None
        case Is():
            return _state(read, layer, ctx)
        case Paid():
            paid = {"type": "CostPaidObjectMatchesFilter", "filter": read.filter}
            return paid if layer == "instruction" else None
        case WentThisWay():
            went = {"type": "ZoneChangedThisWay", "filter": read.filter}
            return went if layer == "instruction" else None
        case WasA(who=who, kind=kind):
            asked = {"type": "WasType", "card_type": kind}
            return asked if layer == "trigger" and who == ctx.event else None
        case IsMonarch():
            return {"type": "IsMonarch"}
        case WasHit():
            return _harmed(read) if layer == "instruction" else None
        case Shown():
            return _of_the_shown(read) if layer == "instruction" else None
        case Spent():
            return _mana_spent(read, layer)
        case Stands():
            return {"type": "SourceInZone", "zone": read.zone}
        case CastFrom():
            return _was_cast(read) if layer == "trigger" else None
        case CastFor(variant=variant):
            paid = {"type": "CastVariantPaid", "variant": variant}
            return paid if layer != "static" else None
        case PaidMore(origin=origin):
            paid = {"type": "AdditionalCostPaid"} | (
                {"origin": origin} if origin else {}
            )
            return paid if layer == "instruction" else None
        case Most():
            return _the_most(read, layer)
        case FirstTime(deed=deed, of=of):
            return {"type": deed, **(of or {})} if layer == "trigger" else None
        case CountersOn(left=True) if layer == "trigger":
            return _had(read, ctx)
        case CountersOn() if layer == "instruction":
            return _by_an_instruction(read)
        case CountersOn():
            return _on_the_card(read)


# ── An instruction's condition as a trigger's own ────────────────────────────

#: Phase's name of one condition on an instruction, and on a trigger, with the very same
#: fields.
_ON_A_TRIGGER = {
    "QuantityCheck": "QuantityComparison",
    "AdditionalCostPaid": "AdditionalCostPaid",
    "CurrentPhaseIs": "CurrentPhaseIs",
    "SourceMatchesFilter": "SourceMatchesFilter",
}


def _of_the_resolution(node: object) -> bool:
    """Whether ``node`` asks of an object only a resolving ability has (its target, what
    it does something to): phase's ``ObjectScope``, but for the ability's own card."""
    if isinstance(node, list):
        return any(map(_of_the_resolution, node))
    if not isinstance(node, dict):
        return False
    asked = (node.get(name) for name in ("scope", "subject"))
    theirs = any(isinstance(o, dict) and o.get("type") != "Source" for o in asked)
    return theirs or any(map(_of_the_resolution, node.values()))


def _than_the_events(node: object) -> object:
    """``node`` with "other" said of the event's object, as phase's trigger says it (its
    ``substitute_another_in_filter``): on an instruction it is other than the card."""
    if isinstance(node, list):
        return [_than_the_events(held) for held in node]
    if not isinstance(node, dict):
        return node
    if node.get("type") == "Another":
        return {"type": "OtherThanTriggerObject"}
    return {name: _than_the_events(held) for name, held in node.items()}


def _with_each(asked: dict, one: Callable[[dict], dict | None]) -> dict | None:
    """``asked`` with ``one`` said of each condition it joins or denies."""
    if asked["type"] in ("And", "Or"):
        parts = [_with_each(held, one) for held in asked["conditions"]]
        return None if None in parts else {**asked, "conditions": parts}
    if asked["type"] == "Not":
        denied = _with_each(asked["condition"], one)
        return denied and {**asked, "condition": denied}
    return one(asked)


def for_a_trigger(asked: dict) -> dict | None:
    """``asked``, the condition phase wrote on an instruction, as its trigger's own slot
    says the same one (phase: ``AbilityCondition``, ``TriggerCondition``; its bridge
    ``static_condition_to_trigger_condition``); ``None`` where that slot has no form
    with the same fields."""
    return _with_each(asked, _one_for_a_trigger)


def _one_for_a_trigger(asked: dict) -> dict | None:
    kind = asked["type"]
    if kind == "IsYourTurn":
        return _turn(YourTurn(), "trigger")
    if kind not in _ON_A_TRIGGER or _of_the_resolution(asked):
        return None
    held = {name: _than_the_events(node) for name, node in asked.items()}
    return {**held, "type": _ON_A_TRIGGER[kind]}


# ── "Activate only if" ───────────────────────────────────────────────────────

#: Phase's name of one condition on an instruction, and on who activates an ability
#: (its ``ParsedCondition``), with the very same fields.
_ON_AN_ACTIVATION = {
    "QuantityCheck": "QuantityComparison",
    "SourceMatchesFilter": "SourceMatchesFilter",
    "SourceIsAttacking": "SourceIsAttacking",
    "SourceInZone": "SourceInZone",
    "IsYourTurn": "IsYourTurn",
}


def for_an_activation(read: Condition, ctx: ParseContext) -> dict | None:
    """``read`` as the limit phase sets on who activates an ability (CR 602.1b);
    ``None`` where that slot has no form for it."""
    match read:
        case Is(who=who, filter={"type_filters": [], "properties": [state]}):
            untapped = state.get("type") == "Untapped" and not read.denied
            if who.bearer and untapped:
                (kind,) = who.node["type_filters"]
                state = {"type": "SourceUntappedAttachedTo", "required_type": kind}
                return _requires(state)
    asked = lower(read, "instruction", ctx)
    limit = asked and _with_each(asked, _one_for_an_activation)
    return _requires(limit) if limit else None


def for_a_replacement(read: Condition, ctx: ParseContext) -> dict | None:
    """``read`` as a replacement asks it (phase: ``ReplacementCondition``), which has a
    form for how many of something there are and one of its own for your attack this
    turn; ``None`` for what it has none for."""
    if read == YOU_ATTACKED:
        return {"type": "YouAttackedThisTurn"}
    asked = lower(read, "instruction", ctx)
    if asked is None or asked["type"] != "QuantityCheck":
        return None
    return {**asked, "type": "OnlyIfQuantity", "active_player_req": None}


def _requires(asked: dict) -> dict:
    return {"type": "RequiresCondition", "data": {"condition": asked}}


def _one_for_an_activation(asked: dict) -> dict | None:
    kind = asked["type"]
    if kind not in _ON_AN_ACTIVATION or _of_the_resolution(asked):
        return None
    return {**asked, "type": _ON_AN_ACTIVATION[kind]}


# ── A static ability's condition that phase left as text ─────────────────────

ITSELF = Named(SELF)

#: The words in front of a static ability's condition, and whether phase denies what
#: stands behind them.
_WHILE = {"as long as ": False, "if ": False, "unless ": True}


def _unread(node: object) -> Iterator[tuple[dict, dict]]:
    """Each static ability of ``node`` with a condition phase left as text, and the node
    that holds the text's place: the ability, or its "not"."""
    if isinstance(node, list):
        for held in node:
            yield from _unread(held)
    elif isinstance(node, dict):
        if "modifications" in node:
            asked = node.get("condition") or {}
            holds = asked if asked.get("type") == "Not" else node
            if (holds.get("condition") or {}).get("type") == "Unrecognized":
                yield node, holds
        for held in node.values():
            yield from _unread(held)


def _stands_alone(text: str, words: str, *, denied: bool) -> bool:
    """Whether ``text`` is all of a condition of ``words``: behind the word that opens
    one, up to the comma or the full stop. Phase denies it for what an "Otherwise"
    behind that sentence says."""
    at = doc.standing_at(text, words)
    if at is None or not (words[at[1] :] in ("", ".") or words[at[1]] in ",."):
        return False
    begins = [span[0] for span in doc.sentences(words) if span[0] > at[0]]
    other = denied and any(comb.tag("otherwise, ").run(words[i:]) for i in begins)
    opens = [w for w, no in _WHILE.items() if no == (denied and not other)]
    return any(comb.tag(w).run(words[max(0, at[0] - len(w)) : at[0]]) for w in opens)


def type_unread_conditions(rec: dict) -> bool:
    """Every condition of a static ability that phase left as text and that is read
    whole. All else of the ability phase has typed."""
    done = False
    for static, holds in _unread([rec.get("static_abilities"), rec.get("abilities")]):
        text = str(holds["condition"].get("text") or "")
        words = str(static.get("description") or "")
        # "~ has reach as long as it ...": the one object its line is about
        about = ParseContext(event=ITSELF if static.get("affected") == SELF else None)
        read = whole(condition(about), text)
        node = lower(read, "static", about) if read else None
        denied = holds is not static
        if node and _stands_alone(text, words, denied=denied):
            if denied and node["type"] == "Not":  # denied twice is not denied
                static["condition"] = node["condition"]
            else:
                holds["condition"] = node
            done = True
    return done


# ── What solves a Case ───────────────────────────────────────────────────────

#: In front of what a Case asks at your end step to be solved (CR 720.3a).
_TO_SOLVE = comb.tag("To solve — ")


def _unsolved(rec: dict) -> bool:
    """Whether phase left what solves the Case ``rec`` as text."""
    return (rec.get("solve_condition") or {}).get("type") == "Text"


def type_what_solves_it(rec: dict) -> bool:
    """ "To solve — <condition>." where phase left the condition as text and it is read
    whole: in the form phase gives every other one, a static ability's condition."""
    printed = str(rec.get("oracle_text") or "")
    lines = [printed[slice(*span)] for span in doc.lines(printed)]
    asked = [read[1] for line in lines if (read := _TO_SOLVE.run(line))]
    if not _unsolved(rec) or len(asked) != 1:
        return False
    first, *behind = doc.sentences(asked[0])
    if not all(doc.is_a_reminder(asked[0][slice(*span)]) for span in behind):
        return False
    about = ParseContext()
    read = whole(condition(about), asked[0][slice(*first)].removesuffix("."))
    node = lower(read, "static", about) if read else None
    if node:
        rec["solve_condition"] = {"type": "Condition", "condition": node}
    return bool(node)


def leaves_a_condition(rec: dict) -> bool:
    """Whether phase left as text a static ability's condition of ``rec``, or what
    solves it."""
    held = [rec.get("static_abilities"), rec.get("abilities")]
    return _unsolved(rec) or any(_unread(held))


RULES = (type_unread_conditions, type_what_solves_it)
