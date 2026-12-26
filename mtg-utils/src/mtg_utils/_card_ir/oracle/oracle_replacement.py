"""A line that replaces an event (phase: ``parser/oracle_replacement.rs``).

``If <source> would deal <damage> to <whom>, it deals <so much> instead`` (CR 614.1a).
The whole line, or nothing: what is read is every node phase writes for it.

To add a line: an arm in ``ARMS``; its node is phase's by :func:`replacing`, which has
the fields every replacement holds and beside them those the arm names.
"""

from __future__ import annotations

from collections.abc import Callable

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import ParseContext
from mtg_utils._card_ir.oracle.oracle_condition import DAMAGE_KIND
from mtg_utils._card_ir.oracle.oracle_nom import (
    ARTICLE,
    COLOR,
    NUMBER,
    fixed,
    lit,
    map_opt,
    one_of,
    say,
)
from mtg_utils._card_ir.oracle.oracle_target import PARITY, Filter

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


#: An arm reads a whole line, but for its full stop.
ARMS: tuple[Callable[[ParseContext], comb.Parser[Nodes]], ...] = (
    lambda _ctx: comb.Parser(_more_damage),
)
