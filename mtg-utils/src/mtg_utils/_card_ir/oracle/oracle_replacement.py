"""A line that replaces an event (phase: ``parser/oracle_replacement.rs``).

``If <source> would deal <damage> to <whom>, it deals <so much> instead`` and ``If one
or more <kind> counters would be put on <what>, <so many> are put on it instead``
(CR 614.1a). The whole line, or nothing: what is read is every node phase writes for it.
The same behind "until end of turn, " is an instruction (``oracle_effect.imperative``).

To add a line: an arm in ``ARMS``; its node is phase's by :func:`replacing`, which has
the fields every replacement holds and beside them those the arm names.
"""

from __future__ import annotations

from collections.abc import Callable

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import SELF, Named, ParseContext
from mtg_utils._card_ir.oracle.oracle_condition import (
    DAMAGE_KIND,
    condition,
    for_a_replacement,
)
from mtg_utils._card_ir.oracle.oracle_effect.body import AT_REST as AT_REST_OF_A_BODY
from mtg_utils._card_ir.oracle.oracle_nom import (
    ANY_COUNTER_NOUN,
    ARTICLE,
    COLOR,
    COUNT,
    COUNTER_NOUN,
    NUMBER,
    fixed,
    lit,
    map_opt,
    one_of,
    only_behind,
    say,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    PARITY,
    Filter,
    already_named,
    one_of_a_kind,
)

#: What a line gives: each node, and the list of the card it belongs in.
Nodes = tuple[tuple[str, dict], ...]
REPLACEMENT = "replacements"
#: A replacement with every field at rest, as phase writes one; a field that stands not
#: here phase writes only where it says something.
AT_REST = {
    "execute": None,
    "mode": {"type": "Mandatory"},
    "valid_card": None,
    "description": None,
    "condition": None,
}


def replacing(event: str, **held: object) -> dict:
    """Phase's record of a replacement of ``event``."""
    return {"event": event, **AT_REST, **{k: v for k, v in held.items() if v}}


# ── Damage that would be dealt ───────────────────────────────────────────────


def _source(read: list) -> tuple[dict | None]:
    """The filter of "another red source you control with an odd mana value": none for
    a bare "a source"."""
    other, color, whose, parity = read
    of_color = {"type": "HasColor", "color": color} if color else None
    held = [p for p in (other, of_color, parity) if p]
    whom = Filter((), whose, tuple(held))
    return (whom.node() if whose or held else None,)


_WHOSE_SOURCE = one_of(
    {
        "source you control": "You",
        "source an opponent controls": "Opponent",
        "source": None,
    }
)
_SOURCE = say(
    comb.alt(
        comb.value({"type": "Another"}, lit("another")), comb.value(None, ARTICLE)
    ),
    comb.opt(COLOR),
    _WHOSE_SOURCE,
    comb.opt(PARITY),
).map(_source)

#: Whom damage would be dealt to, phase's name of that player, and whose permanents the
#: words beside may speak of.
_PLAYER = one_of(
    {
        "a player": ("Any", None),
        "an opponent": ("Opponent", "an opponent controls"),
        "you": ("Controller", "you control"),
    }
)
_THEIR_PERMANENT = say(
    "or a permanent",
    comb.alt(lit("an opponent controls"), lit("you control")),
)
_THAT_ONE = comb.alt(
    comb.value("both", say("to that player", "or permanent")),
    comb.value("both", say("to that permanent", "or player")),
    comb.value("player", lit("to that player")),
    comb.value("you", lit("to you")),
)


def _whom(read: list) -> tuple[dict, str] | None:
    """Phase's filter of whom the damage would be dealt to, and what the words behind
    may call that one."""
    (player, whose), theirs = read
    if theirs is None:
        held = {"Player": {"player": {"type": player}}}
        return held, "you" if player == "Controller" else "player"
    held = {"PlayerOrPermanentsControlledBy": {"player": {"type": player}}}
    return (held, "both") if theirs == [whose] else None


_WHOM = comb.alt(
    comb.value((None, "both"), lit("a permanent or player")),
    map_opt(say(_PLAYER, comb.opt(_THEIR_PERMANENT)), _whom),
)
_SO_MUCH = comb.alt(
    one_of(
        {
            "double that damage": {"type": "Double"},
            "twice that much damage": {"type": "Double"},
            "triple that damage": {"type": "Triple"},
        }
    ),
    say("that much damage", "plus", NUMBER).map(
        lambda read: {"type": "Plus", "value": fixed(read[0])}
    ),
)
_IT = comb.alt(lit("it"), lit("that source"))


def _more_damage(s: str) -> tuple[Nodes, str] | None:
    """ "If a source you control would deal damage to a permanent or player, it deals
    double that damage to that permanent or player instead."."""
    front = say("if", _SOURCE, "would deal", comb.opt(DAMAGE_KIND), "damage to", _WHOM)
    read = comb.seq(front, comb.tag(", "), say(_IT, "deals", _SO_MUCH)).run(s)
    if read is None:
        return None
    ((source,), kind, (whom, called)), _comma, (_it, much) = read[0]
    ends = say(comb.opt(_THAT_ONE), comb.value(None, lit("instead"))).run(
        read[1].lstrip()
    )
    if ends is None or ends[0][0] not in (None, called):
        return None
    node = replacing(
        "DamageDone",
        damage_modification=much,
        damage_source_filter=source,
        damage_target_filter=whom,
        combat_scope=kind,
    )
    return ((REPLACEMENT, node),), ends[1]


#: "if it was kicked", of the card as it enters: phase's ``ReplacementCondition``.
IF_KICKED = comb.value({"type": "CastViaKicker"}, say("if it was kicked", ","))


# ── Counters that would be put ───────────────────────────────────────────────

_ONE_OR_MORE = say("one or more", ANY_COUNTER_NOUN).map(lambda read: read[0])
#: How many are put instead: phase's ``QuantityModification``.
_SO_MANY = comb.alt(
    say("that many plus", NUMBER).map(lambda read: {"type": "Plus", "value": read[0]}),
    comb.value({"type": "Times", "factor": 2}, lit("twice that many")),
)
_OF_EACH_KIND = say("of each of", "those kinds of counters")
#: Of what you do yourself: phase's names for a replacement asked of who puts them, not
#: of whom they are put on.
_OF_YOURS = {"valid_player": "You", "counter_replacement_subject": "Actor"}


def _of_kind(kind: str | None) -> dict | None:
    """Phase's ``counter_match``: which counters are replaced, none for any kind."""
    return {"type": "OfType", "data": kind} if kind else None


def _more_counters(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "If one or more +1/+1 counters would be put on a creature you control, that many
    plus one +1/+1 counters are put on it instead.", and the same of those you would
    put."""
    what = one_of_a_kind(ctx)

    def go(s: str) -> tuple[Nodes, str] | None:
        put = say("if", _ONE_OR_MORE, "would be put on", what).run(s)
        read = put or say("if you would put", _ONE_OR_MORE, "on", what).run(s)
        if read is None:
            return None
        (kind, thing), rest = read
        so_many = say(_SO_MANY, ANY_COUNTER_NOUN if kind else _OF_EACH_KIND)
        it = already_named(ctx.after(Named(thing.node, thing.kinds)))
        put_on_it = say("are put on", it) if put else say("on", it)
        first = comb.tag(", ") if put else comb.tag(", put ")
        ends = comb.seq(first, say(so_many, put_on_it, "instead")).run(rest)
        if ends is None:
            return None
        (_comma, ((many, again), (called,))), left = ends
        if called.node != thing.node or (kind and again != kind):
            return None
        node = replacing(
            "AddCounter",
            valid_card=thing.node,
            quantity_modification=many,
            counter_match=_of_kind(kind),
            **({} if put else _OF_YOURS),
        )
        return ((REPLACEMENT, node),), left

    return comb.Parser(go)


#: {E} is one energy counter (CR 107.14): the kind in ``counter_match``, as phase's own
#: ``parse_counter_type`` names it.
_ENERGY = "energy"
#: What a player gets more of: its kind, none for any, and how the words behind call it
#: again. Phase leaves the space in front of a note it takes out: "{E} , you get".
_GETS = comb.alt(
    comb.value((_ENERGY, lit("{E}")), comb.seq(lit("{E}"), comb.opt(comb.tag(" ")))),
    comb.value((None, _OF_EACH_KIND), lit("counters")),
)


def _you_get_more(s: str) -> tuple[Nodes, str] | None:
    """ "If you would get one or more {E}, you get that many plus one {E} instead.",
    "If you would get one or more counters, you get that many plus one of each of those
    kinds of counters instead.". Which counters stands in ``counter_match``: {E} alone,
    and nothing there for counters of any kind (CR 122.1)."""
    get = say("if you would get", "one or more", _GETS, ",").run(s)
    if get is None:
        return None
    (((kind, again),), rest) = get
    more = comb.preceded(comb.tag(" "), say("you get", _SO_MANY, again, "instead"))
    read = more.run(rest)
    if read is None:
        return None
    (many, _again), left = read
    node = replacing(
        "AddCounter",
        valid_player="You",
        quantity_modification=many,
        counter_match=_of_kind(kind),
    )
    return ((REPLACEMENT, node),), left


#: Whose untap step it is, as what would untap says it: its controller's (CR 502.3).
_IN_ITS_STEP = comb.alt(lit("your untap step"), lit("its controller's untap step"))


def would_untap(ctx: ParseContext) -> comb.Parser[dict]:
    """ "If ~ would untap during your untap step,": the card itself, and when (CR
    614.1a). "If a creature you control would untap ..." is phase's."""

    def asked(read: list) -> dict | None:
        step = {"type": "RecipientController"}
        during = {"type": "DuringUntapStep", "step_owner": step}
        itself = read[0].node == SELF
        return {"valid_card": SELF, "condition": during} if itself else None

    said = say("if", already_named(ctx), "would untap during", _IN_ITS_STEP, ",")
    return map_opt(said, asked)


# ── Under a condition ────────────────────────────────────────────────────────


def _as_long_as(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "As long as a permanent left the battlefield under your control this turn, if a
    source you control would deal noncombat damage ..., it deals ... instead.": the
    event is replaced while that is so, and not at all times."""

    def asks() -> comb.Parser[list]:
        replaces = comb.alt(*(arm(ctx) for arm in _OF_AN_EVENT))
        return comb.seq(condition(ctx), comb.tag(", "), replaces)

    def under(read: tuple[str, list]) -> Nodes | None:
        _as, (asked, _comma, nodes) = read
        node = for_a_replacement(asked, ctx)
        if node is None:
            return None
        return tuple((at, {**held, "condition": node}) for at, held in nodes)

    return map_opt(only_behind(comb.tag("as long as"), asks), under)


def _enters_with(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "~ enters with two +1/+1 counters on it if a permanent left the battlefield
    under your control this turn." (CR 614.1c)."""
    counters = say("~", "enters with", COUNT, COUNTER_NOUN, "on it")

    def node(read: tuple[list, list]) -> Nodes | None:
        (many, kind), (_if, asked) = read
        held = for_a_replacement(asked, ctx)
        if held is None:
            return None
        put = {"type": "PutCounter", "counter_type": kind, "count": fixed(many)}
        does = {**AT_REST_OF_A_BODY, "effect": {**put, "target": SELF}}
        enters = {"valid_card": SELF, "condition": held}
        enters["destination_zone"] = "Battlefield"
        return ((REPLACEMENT, replacing("Moved", execute=does, **enters)),)

    def asks() -> comb.Parser[list]:
        return comb.seq(comb.tag("if "), condition(ctx))

    return map_opt(only_behind(counters, asks), node)


#: A line that says itself when it replaces: "if <event> would ..., ... instead".
_OF_AN_EVENT: tuple[Callable[[ParseContext], comb.Parser[Nodes]], ...] = (
    lambda _ctx: comb.Parser(_more_damage),
    _more_counters,
    lambda _ctx: comb.Parser(_you_get_more),
)
#: An arm reads a whole line, but for its full stop.
ARMS: tuple[Callable[[ParseContext], comb.Parser[Nodes]], ...] = (
    *_OF_AN_EVENT,
    _as_long_as,
    _enters_with,
)
