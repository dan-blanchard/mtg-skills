"""The words of a trigger's event (phase: ``parser/oracle_trigger.rs``).

``Whenever <event> during <whose> turn, ...``: the turn is a part of the event (CR
603.2). Phase reads it beside a spell cast and some events more, and drops it from the
others without a warning ("Whenever you gain life during your turn"). It would go into
``parse_during_turn_spec``, before the event is dispatched. The event stays as phase
has it.

``event`` reads an event whole, or not at all: who does what, or what happens to which
object. Whose turn it is limited to, and what "it" is behind it, are only taken from an
event that was read.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import doc
from mtg_utils._card_ir.oracle.context import UNTOLD, ParseContext, of_trigger
from mtg_utils._card_ir.oracle.oracle_condition import condition, for_a_trigger, lower
from mtg_utils._card_ir.oracle.oracle_nom import (
    COLOR,
    COUNT,
    bag,
    lit,
    map_opt,
    one_of,
    say,
    whole,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    NOUN,
    SPELL,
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
    player's upkeep")."""

    of_an_object: bool = False
    by_a_player: bool = False
    on_a_player: bool = False


_NOTHING_BEFORE = ParseContext()
_ONE = map_opt(so_many(_NOTHING_BEFORE), lambda read: read[1] if read[0] == 1 else None)
#: The one object an event is of: "~", "enchanted creature", "a Goblin you control",
#: "another creature", "~ or another creature".
_OBJECT: comb.Parser[Thing] = comb.alt(
    say("~ or", another(_NOTHING_BEFORE)).map(lambda read: read[0]),
    already_named(_NOTHING_BEFORE),
    another(_NOTHING_BEFORE),
    _ONE,
)
_WHO = comb.alt(lit("a player"), lit("an opponent"), lit("another player"))


def _does(
    verb: str, what: comb.Parser, *, an_object: bool = False
) -> comb.Parser[Said]:
    """``verb`` and ``what`` of a player: "you gain life", "a player gains life"."""
    you = say("you", verb, what)
    they = say(_WHO, f"{verb}s", what)
    return comb.alt(
        comb.value(Said(of_an_object=an_object), you),
        comb.value(Said(of_an_object=an_object, by_a_player=True), they),
    )


_A_SPELL = say(comb.alt(lit("another"), lit("an"), lit("a")), SPELL)
_ENERGY = say(comb.alt(lit("one or more"), COUNT), "{E}")
#: What a player does.
_BY_A_PLAYER = comb.alt(
    _does("gain", lit("life")),
    _does("lose", lit("life")),
    _does("draw", lit("a card")),
    _does("expend", COUNT),
    _does("get", _ENERGY),
    _does("sacrifice", _OBJECT, an_object=True),
    _does("cast", _A_SPELL, an_object=True),
)
#: What happens to one object.
_HAPPENS = comb.alt(
    lit("enters or attacks"),
    lit("enters"),
    lit("dies"),
    lit("attacks alone"),
    lit("attacks"),
    lit("blocks"),
    lit("becomes tapped"),
    lit("becomes untapped"),
    lit("is turned face up"),
)
_KIND_OF_DAMAGE = comb.alt(lit("combat"), lit("noncombat"))
_TO_A_PLAYER = say("to", comb.alt(lit("a player"), lit("an opponent")))
_DEALS = say("deals", comb.opt(_KIND_OF_DAMAGE), "damage", comb.opt(_TO_A_PLAYER))
_TO_AN_OBJECT = comb.alt(
    comb.value(Said(of_an_object=True), say(_OBJECT, _HAPPENS)),
    say(_OBJECT, _DEALS).map(
        lambda read: Said(of_an_object=True, on_a_player=read[1][1] is not None)
    ),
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


def named_by(trig: dict | None) -> ParseContext:
    """What the event of ``trig`` named: by the closed table of ``context.EVENTS``, and
    only where its words are read whole and name an object where phase's fields do."""
    told = of_trigger(trig)
    if trig is None:
        return told
    read = _WHOLE.run(str(trig.get("description") or ""))
    said = read[0][0][0] if read else None
    if said is None or said.of_an_object != (told.event is not None):
        return ParseContext(event=UNTOLD)
    return told if said.on_a_player else replace(told, player=None)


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


def _triggers(node: object) -> list[dict]:
    """Every trigger under ``node``, a granted one and a token's own among them."""
    if isinstance(node, list):
        return [trig for held in node for trig in _triggers(held)]
    if not isinstance(node, dict):
        return []
    own = [node] if "execute" in node and "mode" in node else []
    return [*own, *(trig for held in node.values() for trig in _triggers(held))]


def says_a_turn(trig: dict) -> bool:
    """Whether the event of ``trig`` is limited to somebody's turn by its words."""
    return _whose_turn(str(trig.get("description") or "")) is not None


def type_whose_turn(rec: dict) -> bool:
    """The turn each trigger of ``rec`` says and does not hold, put on it: as its
    ``constraint``, or as a condition where another limit stands there."""
    done = [_put_turn(trig) for trig in _triggers(rec.get("triggers"))]
    return any(done)


# ── The "if" right behind the event (CR 603.4) ───────────────────────────────

#: Two conditions joined, by phase's word for both; and what stands behind the same word
#: inside one: "three or more", "white and black".
_JOINED = {"and": "And", "or": "Or"}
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
    while (joint := comb.find_word(_JOINED).run(rest)) is not None:
        word, behind = joint
        rest = behind.lstrip()
        if _INSIDE_ONE.run(rest) is None and held["type"] != _JOINED[word]:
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
    for trig in _triggers(rec.get("triggers")):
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
RULES = (type_the_if_behind_the_event, type_whose_turn)
