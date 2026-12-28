"""The words of a trigger's event (phase: ``parser/oracle_trigger.rs``).

``Whenever <event> during <whose> turn, ...``: the turn is a part of the event (CR
603.2). Phase reads it beside a spell cast and some events more, and drops it from the
others without a warning ("Whenever you gain life during your turn"). It would go into
``parse_during_turn_spec``, before the event is dispatched. The event stays as phase
has it.

``EVENT`` reads an event whole, or not at all: who does what, or what happens to which
object. Whose turn it is limited to, and what "it" is behind it, are only taken from an
event that was read; and of an event of one object :func:`event_of` gives the trigger's
own fields, as phase writes them.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import doc
from mtg_utils._card_ir.oracle.context import (
    ABOUT,
    ANY_PLAYER,
    SELF,
    UNTOLD,
    Named,
    ParseContext,
    of_trigger,
)
from mtg_utils._card_ir.oracle.oracle_condition import (
    DAMAGE_KIND,
    condition,
    for_a_trigger,
    lower,
)
from mtg_utils._card_ir.oracle.oracle_nom import (
    ANY_COUNTER_NOUN,
    ARTICLE,
    COLOR,
    COUNT,
    JOINED,
    PERMANENT_TYPES,
    SPELL_TYPES,
    bag,
    lit,
    map_opt,
    one_of,
    say,
    separated,
    whole,
)
from mtg_utils._card_ir.oracle.oracle_quantity import TIMES
from mtg_utils._card_ir.oracle.oracle_target import (
    CALLED,
    NOUN,
    SPELL,
    Filter,
    Thing,
    already_named,
    another,
    so_many,
)
from mtg_utils._card_ir.oracle.walk import parked

#: What opens a trigger (CR 603.1).
EVENT_WORD = comb.alt(lit("whenever"), lit("when"), lit("at"))
#: Whose turn, by phase's ``PlayerFilter``.
_WHOSE = one_of(
    {
        "your turn": "Controller",
        "an opponent's turn": "Opponent",
        "each opponent's turn": "Opponent",
        "their turn": "TriggeringPlayer",
    }
)
#: The constraint phase writes for a turn alone.
_CONSTRAINT = {
    "Controller": "OnlyDuringYourTurn",
    "Opponent": "OnlyDuringOpponentsTurn",
}

# ── An event, read whole ─────────────────────────────────────────────────────


@dataclass(frozen=True)
class Said:
    """What an event's words name: whether an object, whether a player who does it ("an
    opponent casts a spell"), whether one it falls on ("damage to a player", "each
    player's upkeep"). ``fields``: the trigger's own fields that say the same, as phase
    writes them, where this grammar tells them all. ``second``: an object named beside
    the event's own, but for the card itself, which is called by its name."""

    of_an_object: bool = False
    by_a_player: bool = False
    on_a_player: bool = False
    fields: dict | None = None
    second: Named | None = None


_NOTHING_BEFORE = ParseContext()
_ONE = map_opt(so_many(_NOTHING_BEFORE), lambda read: read[1] if read[0] == 1 else None)


def _or_itself(thing: Thing) -> Thing:
    return replace(thing, node={"type": "Or", "filters": [SELF, thing.node]})


#: "Enchanted creature", "equipped creature", "fortified land": in an event phase names
#: what the card is attached to, and not every permanent it could be.
_HOST = {"type": "AttachedTo"}
_ITS_HOST = say(
    comb.alt(lit("enchanted"), lit("equipped"), lit("fortified")),
    comb.alt(*map(lit, CALLED)),
).map(lambda read: Thing(_HOST, "named", frozenset({read[1], "permanent"})))
#: The one object an event is of: "~", "enchanted creature", "a Goblin you control",
#: "another creature", "~ or another creature".
_OBJECT: comb.Parser[Thing] = comb.alt(
    say("~ or", another(_NOTHING_BEFORE)).map(lambda read: _or_itself(read[0])),
    _ITS_HOST,
    already_named(_NOTHING_BEFORE),
    another(_NOTHING_BEFORE),
    _ONE,
)
_WHO = comb.alt(lit("a player"), lit("an opponent"), lit("another player"))


def _does(
    verb: str, what: comb.Parser, *, an_object: bool = False, mode: str | None = None
) -> comb.Parser[Said]:
    """``verb`` and ``what`` of a player: "you gain life", "a player gains life".
    ``mode``: phase's event, where who does it is all it holds beside."""
    you = say("you", verb, what)
    they = say(_WHO, f"{verb}s", what)
    of_you: dict[str, object] | None = None
    if mode is not None:
        of_you = {"mode": mode, "valid_target": {"type": "Controller"}}
    return comb.alt(
        comb.value(Said(of_an_object=an_object, fields=of_you), you),
        comb.value(Said(of_an_object=an_object, by_a_player=True), they),
    )


_A_SPELL = say(comb.alt(lit("another"), lit("an"), lit("a")), SPELL)
#: Who casts it.
_CASTS = comb.alt(
    comb.value({"type": "Controller"}, lit("you cast")),
    comb.value(Filter((), "Opponent").node(), lit("an opponent casts")),
)
_SPELL_TYPES: dict[str, str] = {
    kind.lower(): kind for kind in (*PERMANENT_TYPES, *SPELL_TYPES)
}
_TYPES_OF_IT = separated(one_of(_SPELL_TYPES), " or ").map(lambda read: read[0])
_CASTS_ONE = say(_CASTS, ARTICLE, _TYPES_OF_IT, "spell")
_SO_CALLED = comb.seq(comb.tag(" "), say("with the same name", "as"), comb.tag(" "))
_IN_THEIR_YARD = say(ARTICLE, "card in", "their graveyard")


def _casts_a_namesake(s: str) -> tuple[Said, str] | None:
    """ "An opponent casts a creature or planeswalker spell with the same name as a card
    in their graveyard", as phase has it of your spell (Pyromancer Ascension)."""
    casts = _CASTS_ONE.run(s)
    alike = casts and _SO_CALLED.run(casts[1])
    there = alike and _IN_THEIR_YARD.run(alike[1])
    if not casts or not there:
        return None
    who, _a, types = casts[0]
    kinds = [Filter((kind,)).node() for kind in types]
    lies = {"type": "InZone", "zone": "Graveyard"}
    theirs = {"type": "Owned", "controller": "TriggeringPlayer"}
    card = Filter(("Card",), None, (lies, theirs)).node()
    name = {"type": "SharesQuality", "quality": "Name", "reference": card}
    of = {"type": "Or", "filters": kinds} if kinds[1:] else kinds[0]
    both = [of, Filter((), None, (name,)).node()]
    fields = {
        "mode": "SpellCast",
        "valid_card": {"type": "And", "filters": both},
        "valid_target": who,
    }
    by_another = who != {"type": "Controller"}
    said = Said(of_an_object=True, by_a_player=by_another, fields=fields)
    return said, there[1]


#: "When you cast this spell": the card itself, which is on the stack then.
_CASTS_THIS = comb.value(
    Said(
        of_an_object=True,
        fields={"mode": "SpellCast", "valid_card": SELF, "trigger_zones": ["Stack"]},
    ),
    say("you cast", "this spell"),
)
_ENERGY = say(comb.alt(lit("one or more"), COUNT), "{E}")
#: What a player does.
_BY_A_PLAYER = comb.alt(
    _does("gain", lit("life"), mode="LifeGained"),
    _does("lose", lit("life"), mode="LifeLost"),
    _does("draw", lit("a card")),
    _does("expend", COUNT),
    _does("get", _ENERGY),
    _does("sacrifice", _OBJECT, an_object=True),
    _CASTS_THIS,
    comb.Parser(_casts_a_namesake),
    _does("cast", _A_SPELL, an_object=True),
    _does("give", lit("a gift"), mode="GiveGift"),
)
#: No other creature attacks beside it (CR 506.5).
_ALONE = {"type": "Not", "condition": {"type": "MinCoAttackers", "minimum": 1}}


def _moves(to: str, origin: str | None = None) -> dict:
    gone = {"mode": "ChangesZone", "destination": to}
    return {**gone, "origin": origin} if origin else gone


_DIES = _moves("Graveyard", "Battlefield")
#: What happens to one object, and what phase writes for it.
_SIMPLY = one_of(
    {
        "enters or attacks": {**_moves("Battlefield"), "mode": "EntersOrAttacks"},
        "enters": _moves("Battlefield"),
        "dies": _DIES,
        "attacks alone": {"mode": "Attacks", "condition": _ALONE},
        "attacks or blocks": {"mode": "AttacksOrBlocks"},
        "attacks": {"mode": "Attacks"},
        "blocks": {"mode": "Blocks"},
        "becomes tapped": {"mode": "Taps"},
        "becomes untapped": {"mode": "Untaps"},
        "is turned face up": {"mode": "TurnFaceUp"},
    }
)


def _tapped_for(origin: str) -> dict:
    paid = {"type": "TapCreatures", "origin": origin}
    return {"mode": "Taps", "tap_cause": {"type": "CostPayment", "kind": paid}}


#: The additional costs that tap creatures (CR 702.194a, 702.78a), by phase's word.
_TAPPING_COSTS = one_of({"teamwork": "Teamwork", "conspire": "Conspire"})
_TO_PAY = say("becomes tapped", "to pay", ARTICLE, _TAPPING_COSTS, "cost").map(
    lambda read: _tapped_for(read[1])
)
_HAPPENS = comb.alt(_TO_PAY, _SIMPLY)


def _happens(read: list) -> Said:
    thing, fields = read
    return Said(of_an_object=True, fields={**fields, "valid_card": thing.node})


#: "a creature dealt damage by enchanted creature this turn dies"
_DEALT = say("dealt damage", "by", _OBJECT, "this turn").map(lambda read: read[0])


def _dies_of_it(read: list) -> Said:
    """The damage is a part of the event, and phase has it as the trigger's condition:
    one for the card's own damage, one for another's."""
    thing, source, fields = read
    dealt: dict = {"type": "DealtDamageBySourceThisTurn"}
    second = None
    if source.node != SELF:
        dealt = {"type": "DealtDamageThisTurnBySource", "source": source.node}
        second = Named(source.node, source.kinds)
    said = {**fields, "valid_card": thing.node, "condition": dealt}
    return Said(of_an_object=True, fields=said, second=second)


_TO_A_PLAYER = say(
    "to",
    one_of({"a player": ANY_PLAYER, "an opponent": Filter((), "Opponent").node()}),
).map(lambda read: read[0])
_DEALS = say("deals", comb.opt(DAMAGE_KIND), "damage", comb.opt(_TO_A_PLAYER))


def _deals(read: list) -> Said:
    thing, (kind, whom) = read
    fields = {
        "mode": "DamageDone",
        "valid_source": thing.node,
        "damage_kind": kind or "Any",
        "valid_target": whom,
    }
    return Said(of_an_object=True, on_a_player=whom is not None, fields=fields)


#: "one or more +1/+1 counters are", "a +1/+1 counter is": what the event puts.
_COUNTERS_ARE = comb.alt(
    say("one or more", ANY_COUNTER_NOUN, "are"), say(ARTICLE, ANY_COUNTER_NOUN, "is")
).map(lambda read: read[-1])


def _put_on(read: list) -> Said:
    """Of counters of any kind phase says beside it that they come in a batch, which
    this grammar does not tell."""
    kind, thing = read
    of = {"valid_card": thing.node, "counter_filter": {"counter_type": kind}}
    fields = {"mode": "CounterAdded", **of} if kind else None
    return Said(of_an_object=True, fields=fields)


_TO_AN_OBJECT = comb.alt(
    say(_COUNTERS_ARE, "put on", _OBJECT).map(_put_on),
    say(_OBJECT, _HAPPENS).map(_happens),
    say(_OBJECT, _DEALT, comb.value(_DIES, lit("dies"))).map(_dies_of_it),
    say(_OBJECT, _DEALS).map(_deals),
)
#: "your upkeep", "each player's end step": whose step, and whether that names a player.
_WHOSE_STEP = one_of(
    {
        **bag(("your", "each", "the"), value=False),
        **bag(("each player's", "each opponent's"), value=True),
    }
)
_STEP = comb.alt(
    lit("upkeep"),
    lit("draw step"),
    lit("end step"),
    lit("combat"),
    say(comb.alt(lit("first"), lit("second")), "main phase"),
    say(comb.alt(lit("precombat"), lit("postcombat")), "main phase"),
)
_BEGINS = comb.alt(
    comb.value(Said(), say("combat", "on your turn")),
    say(_WHOSE_STEP, _STEP).map(lambda read: Said(on_a_player=read[0])),
)
_AT = say("at", "the beginning of", _BEGINS).map(lambda read: read[0])
_WHEN = comb.alt(lit("whenever"), lit("when"))
_HAPPENING = say(_WHEN, comb.alt(_BY_A_PLAYER, _TO_AN_OBJECT)).map(lambda read: read[1])
#: An event: its opening word and all that happens in it.
EVENT = comb.alt(_AT, _HAPPENING)
#: The same up to its comma, with the turn it is limited to.
_WHOLE = comb.seq(say(EVENT, comb.opt(say("during", _WHOSE))), comb.tag(","))
_ON_YOURS = {"type": "DuringPlayersTurn", "player": {"type": "Controller"}}
#: In which turns an event is counted, with what phase asks beside.
_IN_TURNS = comb.alt(
    comb.value({}, lit("each turn")),
    comb.value({"condition": _ON_YOURS}, say("during each", "of your turns")),
)


#: "This ability triggers only twice each turn", as phase limits a trigger; once a turn
#: is a limit of another name there.
TIMES_A_TURN = say("this ability triggers only", TIMES, "each turn").map(
    lambda read: {"type": "MaxTimesPerTurn", "max": read[0]}
)


def _first_time(words: str) -> tuple[dict | None, str] | None:
    """ "whenever you gain life for the first time each turn,", "... during each of your
    turns,": the fields of the event. Phase says "the first time" of a turn as an
    ability that triggers once in it."""
    first = say(_HAPPENING, "for the first time").run(words)
    turns = first and comb.seq(comb.tag(" "), _IN_TURNS, comb.tag(",")).run(first[1])
    if first is None or turns is None:
        return None
    ((said,), _), ((_space, beside, _comma), rest) = first, turns
    once = {"constraint": {"type": "OncePerTurn"}, **beside}
    return said.fields and {**said.fields, **once}, rest


# ── The next time it happens this turn ───────────────────────────────────────

#: What a trigger holds beside its event, as phase writes one that waits.
_HOLDS_NOTHING = (
    "execute",
    "origin",
    "destination",
    "phase",
    "description",
    "constraint",
    "condition",
)
_AT_REST: dict = {
    **dict.fromkeys((*ABOUT, *_HOLDS_NOTHING)),
    **dict.fromkeys(("optional", "secondary", "batched"), False),
    "trigger_zones": [],
    "damage_kind": "Any",
}
_BY_YOU = {"valid_target": {"type": "Controller"}}
#: An ability by its keyword, as phase tells an activation of one apart from any other
#: (its ``AbilityTag``: CR 702.142a, 702.177a, 702.107a).
_TAGGED = say(
    one_of({"a boast": "Boast", "an exhaust": "Exhaust", "an outlast": "Outlast"}),
    "ability",
).map(lambda read: {"mode": {"KeywordAbilityActivated": {"type": read[0]}}})
_AN_ABILITY = comb.alt(
    _TAGGED,
    comb.value(
        {"mode": "LoyaltyAbilityActivated", **_BY_YOU}, say("a loyalty", "ability")
    ),
    comb.value({"mode": "AbilityActivated", **_BY_YOU}, lit("an ability")),
)
_NOT_FOR_MANA = comb.value(
    {"condition": {"type": "ActivatedAbilityIsNonMana"}},
    comb.seq(comb.tag(" "), say("that isn't", "a mana ability")),
)


def _of_these(kinds: list[str]) -> dict:
    """The filter of "an instant or sorcery": one kind, or any of them."""
    (one, *more) = nodes = [Filter((kind,)).node() for kind in kinds]
    return {"type": "Or", "filters": nodes} if more else one


def _next_activated(s: str) -> tuple[tuple[dict, str], str] | None:
    """ "activate an exhaust ability that isn't a mana ability"."""
    read = comb.preceded(comb.tag("activate "), _AN_ABILITY).run(s)
    if read is None:
        return None
    fields, rest = read
    beside = _NOT_FOR_MANA.run(rest)
    fields, rest = ({**fields, **beside[0]}, beside[1]) if beside else (fields, rest)
    return (fields, "ability"), rest


def _next_cast(read: list) -> tuple[dict, str]:
    cast = {"mode": "SpellCast", "valid_card": _of_these(read[1]), **_BY_YOU}
    return cast, "spell"


def _waits_for(trigger: dict) -> dict:
    return {"type": "WhenNextEvent", "trigger": trigger, "or_trigger": None}


#: "when you next activate an exhaust ability that isn't a mana ability this turn,",
#: "when you next cast an instant or sorcery spell this turn,": phase's condition that
#: waits for it, and what the event is of.
WHEN_YOU_NEXT = say(
    "when you next",
    comb.alt(
        comb.Parser(_next_activated),
        say("cast", ARTICLE, _TYPES_OF_IT, "spell").map(
            lambda read: _next_cast(read[-2:])
        ),
    ),
    "this turn,",
).map(lambda read: (_waits_for({**_AT_REST, **read[0][0]}), read[0][1]))


#: When what waits is done: phase's ``DelayedTriggerCondition``.
_END_STEP = {"type": "AtNextPhase", "phase": "End"}
_UPKEEP = {"type": "AtNextPhaseForPlayer", "phase": "Upkeep", "player": 0}
AT_THE_NEXT = say(
    "at",
    "the beginning of",
    comb.alt(
        comb.value(_END_STEP, say("the next", "end step")),
        comb.value(_UPKEEP, say("your next", "upkeep")),
    ),
).map(lambda read: read[0])


def named_by(trig: dict | None) -> ParseContext:
    """What the event of ``trig`` named: by the closed table of ``context.EVENTS``, and
    only where its words are read whole and name an object where phase's fields do."""
    told = of_trigger(trig)
    if trig is None:
        return told
    read = _WHOLE.run(str(trig.get("description") or ""))
    said = read[0][0][0] if read else None
    if said is None or said.of_an_object != (told.event is not None):
        return ParseContext(event=UNTOLD, exploits=told.exploits)
    told = replace(told, second=said.second)
    return told if said.on_a_player else replace(told, player=None)


def event_of(words: str) -> dict | None:
    """The fields phase writes for the event of ``words``, where it is read whole up to
    its comma and this grammar tells them all."""
    first, read = _first_time(words), _WHOLE.run(words)
    told = first or read
    if told is None or event_end(words, (0, len(words))) != _behind(words, told[1]):
        return None
    if first is not None or read is None:
        return first and first[0]
    (said, whose), _comma = read[0]
    return said.fields if whose is None else None


def _behind(words: str, rest: str) -> int:
    """Where what follows an event and its comma begins in ``words``."""
    return len(words) - len(rest.lstrip(" "))


def _in_a_list(words: str) -> bool:
    """Whether what follows a comma goes on with a list ("an artifact, creature, or
    land enters"), and so stands inside the event."""
    more = comb.alt(lit("or"), lit("and/or"), comb.seq(NOUN, comb.tag(",")))
    return more.run(words) is not None


def event_end(words: str, span: doc.Span) -> int | None:
    """Where the words behind a trigger's event begin: after its comma (CR 603.1), the
    first that stands in no list."""
    ends = (i for i in doc.commas(words, span) if not _in_a_list(words[i:]))
    return next(ends, None)


#: An event and the turn it is limited to, said last in it, right before its comma.
_LIMITED = comb.seq(say(_HAPPENING, "during", _WHOSE), comb.tag(", "))


def _whose_turn(words: str) -> str | None:
    """The turn the event of ``words`` is limited to. Every word in front of the turn is
    read: "other than during your turn" is no event, and nor is a second one joined by
    "or", of which nothing says whether the turn is its own or both's."""
    read = _LIMITED.run(words)
    if read is None or len(words) - len(read[1]) != event_end(words, (0, len(words))):
        return None  # said after the event, or not last in it
    (event, whose), _comma = read[0]
    if whose == "TriggeringPlayer" and not event.by_a_player:
        return None  # "their" is no player the event names
    return whose


def _names_a_turn(node: object) -> bool:
    """Whether phase has the turn on the trigger already, limit or condition."""
    if isinstance(node, dict):
        turn = node.get("type") in {
            "DuringPlayersTurn",
            "OnlyDuringYourTurn",
            "OnlyDuringOpponentsTurn",
            "OnlyDuringYourMainPhase",
        }
        return turn or any(map(_names_a_turn, node.values()))
    return isinstance(node, list) and any(map(_names_a_turn, node))


def _put_turn(trig: dict) -> bool:
    limit, held = trig.get("constraint"), trig.get("condition")
    known = isinstance(trig.get("mode"), str)  # else phase read no event to keep
    if not known or _names_a_turn([limit, held]):
        return False
    whose = _whose_turn(str(trig.get("description") or ""))
    if whose is None:
        return False
    if limit is None and whose in _CONSTRAINT:
        trig["constraint"] = {"type": _CONSTRAINT[whose]}
        return True
    falls = {"type": "DuringPlayersTurn", "player": {"type": whose}}
    trig["condition"] = {"type": "And", "conditions": [held, falls]} if held else falls
    return True


def triggers(node: object) -> list[dict]:
    """Every trigger under ``node``, a granted one and a token's own among them."""
    if isinstance(node, list):
        return [trig for held in node for trig in triggers(held)]
    if not isinstance(node, dict):
        return []
    own = [node] if "execute" in node and "mode" in node else []
    return [*own, *(trig for held in node.values() for trig in triggers(held))]


def says_a_turn(trig: dict) -> bool:
    """Whether the event of ``trig`` is limited to somebody's turn by its words."""
    return _whose_turn(str(trig.get("description") or "")) is not None


def type_whose_turn(rec: dict) -> bool:
    """The turn each trigger of ``rec`` says and does not hold, put on it: as its
    ``constraint``, or as a condition where another limit stands there."""
    done = [_put_turn(trig) for trig in triggers(rec.get("triggers"))]
    return any(done)


# ── A part of the event phase left out ───────────────────────────────────────


def _only_adds(name: str, said: object, typed: object) -> bool:
    """Whether ``said`` is what phase has in the field ``name`` and a part beside it."""
    if name == "tap_cause":
        return typed is None
    if not isinstance(said, dict) or said.get("type") != "And":
        return False
    return said["filters"][0] == typed


def _left_out(trig: dict) -> dict:
    """The fields of the event of ``trig`` of which phase has the rest: the cost a
    permanent is tapped for (OUR slot, ``slots.SLOTS``), the name a spell shares."""
    told = event_of(str(trig.get("description") or "")) or {}
    more = {name: said for name, said in told.items() if trig.get(name) != said}
    adds = all(_only_adds(name, said, trig.get(name)) for name, said in more.items())
    return more if adds else {}


def leaves_a_part(trig: dict) -> bool:
    return bool(_left_out(trig))


def type_the_part_left_out(rec: dict) -> bool:
    """Each such part put on its trigger."""
    done = False
    for trig in triggers(rec.get("triggers")):
        more = _left_out(trig)
        trig.update(more)
        done = done or bool(more)
    return done


# ── The "if" right behind the event (CR 603.4) ───────────────────────────────

#: What stands behind a joining word inside one condition: "three or more", "white and
#: black".
_INSIDE_ONE = comb.alt(
    COLOR, *(lit(word) for word in ("more", "greater", "fewer", "less"))
)


def _asked_first(words: str) -> str | None:
    """What a triggered ability's first sentence asks right behind its event, from its
    "if" to its comma: without it the ability does not trigger. An "if" anywhere else
    has "only its normal English meaning"."""
    span = next(iter(doc.sentences(words)), None)
    begins = event_end(words, span) if span else None
    opens = lit("if ").run(words[begins:]) if begins is not None else None
    if span is None or opens is None:
        return None
    begins = len(words) - len(opens[1])
    ends = event_end(words, (begins, span[1]))
    return None if ends is None else words[begins : ends - len(", ")]


def _says_more(asked: str, held: dict) -> bool:
    """Whether the words join two conditions where phase's ``held`` is one."""
    rest = asked
    while (joint := comb.find_word(JOINED).run(rest)) is not None:
        word, behind = joint
        rest = behind.lstrip()
        if _INSIDE_ONE.run(rest) is None and held["type"] != JOINED[word]:
            return True
    return False


def _asked_of_the_event(trig: dict) -> dict | None:
    """The "if" behind the event of ``trig`` as its own condition, where phase wrote it
    on the instruction and left the trigger's empty: the clause as our grammar reads it
    whole, phase's reading or that one among several; else phase's own reading, where
    the words are one condition too. An instruction phase parked says not where the
    conditions end."""
    does = trig.get("execute") or {}
    held = does.get("condition")
    if trig.get("condition") or not held or parked(does) is not None:
        return None
    asked = _asked_first(str(trig.get("description") or ""))
    theirs = for_a_trigger(held)
    if asked is None or theirs is None:
        return None
    told = named_by(trig)
    read = whole(condition(told), asked)
    ours = lower(read, "trigger", told) if read else None
    if ours is None:
        return None if _says_more(asked, held) else theirs
    return ours if theirs in (ours, *ours.get("conditions", ())) else None


def asks_first(trig: dict) -> bool:
    """Whether the "if" behind the event of ``trig`` stands on its instruction alone and
    can stand on the trigger."""
    return _asked_of_the_event(trig) is not None


def type_the_if_behind_the_event(rec: dict) -> bool:
    """Each such "if" of ``rec`` put where phase's trigger has its place, and taken off
    the instruction: the ability "checks whether the stated condition is true" before it
    triggers."""
    done = False
    for trig in triggers(rec.get("triggers")):
        asked = _asked_of_the_event(trig)
        if asked is not None:
            trig["condition"], trig["execute"]["condition"] = asked, None
            done = True
    return done


# ── The spell a player casts, where phase's fields name none ─────────────────

#: What the words ask of the spell: a colour chosen as the card entered, or more than
#: this grammar reads ("with {H} in its mana cost", "that's both red and white").
CHOSEN_COLOUR, UNREAD = "IsChosenColor", "unread"
_CASTER = comb.alt(lit("enchanted player"), lit("the chosen player"))
_CAST = say(_WHEN, comb.alt(_does("cast", _A_SPELL), say(_CASTER, "casts", _A_SPELL)))
_ANY_SPELL = comb.alt(_WHOLE, comb.seq(_CAST, comb.tag(",")))
_OF_A_COLOUR = comb.seq(say(_CAST, "of the chosen color"), comb.tag(","))
#: How phase opens its own words for a keyword ("CR 702.101a: Extort"): no printed line.
_A_KEYWORD = lit("CR")


def asked_of_the_spell(words: str) -> str:
    """What the event ``words`` of a cast trigger ask of the spell beside being one, for
    a trigger on which phase wrote no spell (its ``valid_card`` is empty both for any
    spell and where it dropped the rest): ``""`` where every word up to the comma says
    any spell, else :data:`CHOSEN_COLOUR` or :data:`UNREAD`."""
    if _ANY_SPELL.run(words) or _A_KEYWORD.run(words) or whole(_CAST, words):
        return ""
    return CHOSEN_COLOUR if _OF_A_COLOUR.run(words) else UNREAD


#: The turn last: it is laid beside the condition that stands there.
RULES = (type_the_if_behind_the_event, type_whose_turn, type_the_part_left_out)
