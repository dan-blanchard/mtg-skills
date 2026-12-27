"""A line that is a static ability (phase: ``parser/oracle_static/``).

``<object> gets +N/+N and has <keywords>``, ``<object> can't attack or block``, and how
long: "as long as <condition>", in front or behind. The whole line, or nothing: what is
read is every node phase writes for it, in its order.

To add a line: a verb in ``_does`` (what stands behind the object), or an arm of its
own in ``ARMS`` where the line does not open with its object.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import SELF, ParseContext
from mtg_utils._card_ir.oracle.oracle_condition import (
    condition,
    lower,
    spoken_of,
)
from mtg_utils._card_ir.oracle.oracle_cost import by_paying
from mtg_utils._card_ir.oracle.oracle_effect.subject import static
from mtg_utils._card_ir.oracle.oracle_nom import lit, map_opt, one_of, say
from mtg_utils._card_ir.oracle.oracle_target import (
    Filter,
    Thing,
    already_named,
    bare_group,
    filters,
    group,
    joined,
)

#: What a line gives: each node, and the list of the card it belongs in.
Nodes = tuple[tuple[str, dict], ...]
STATIC = "static_abilities"


@dataclass(frozen=True)
class _Verb:
    """One mode of a static and what it changes; ``of``: the mode's own fields, made
    from the object where it names that again ("its activated abilities")."""

    mode: str
    changes: tuple[dict, ...] = ()
    of: Callable[[dict], dict] | None = None

    def node(self, affected: dict, asked: dict | None) -> dict:
        mode = {self.mode: self.of(affected)} if self.of else self.mode
        made = static(mode, affected, [*self.changes], None)
        return {**made, "condition": asked}


def _of_whom(ctx: ParseContext) -> comb.Parser[Thing]:
    """Whom the line is about: "~", "enchanted creature", "creatures you control"."""
    return comb.alt(already_named(ctx), group(ctx), bare_group(ctx))


# ── What an object can't do ──────────────────────────────────────────────────

_CANT = {
    "attack": (_Verb("CantAttack"),),
    "block": (_Verb("CantBlock"),),
    "attack or block": (_Verb("CantAttackOrBlock"),),
}
#: The same of what an Aura or an Equipment is attached to: phase has a node for each.
_APART = {"CantAttackOrBlock": (_Verb("CantAttack"), _Verb("CantBlock"))}
_EXEMPT = comb.alt(
    comb.value("ManaAbilities", lit(" unless they're mana abilities")),
    comb.succeed("None"),
)


def _not_activated(exempt: str) -> tuple[_Verb, ...]:
    """ "can't attack or block, and its activated abilities can't be activated"."""

    def of(affected: dict) -> dict:
        whose = {"source_filter": affected, "exemption": exempt}
        return {"who": "AllPlayers", **whose}

    return _Verb("CantAttackOrBlock"), _Verb("CantBeActivated", of=of)


_NOR_ITS_ABILITIES = comb.preceded(
    say(
        "can't attack or block,",
        "and its activated abilities",
        "can't be activated",
    ),
    _EXEMPT,
).map(_not_activated)
_CANNOT = say("can't", one_of(_CANT)).map(lambda read: read[0])
_NOT_TURNED_UP = comb.value(
    (_Verb("CantBeTurnedFaceUp"),), say("can't", "be turned face up")
)

#: What stands behind the object of a line.
_DOES = comb.alt(_NOR_ITS_ABILITIES, _NOT_TURNED_UP, _CANNOT)


# ── How long ─────────────────────────────────────────────────────────────────


def _while(ctx: ParseContext) -> comb.Parser[dict]:
    """ "as long as <condition>", "if it's black"."""
    asks = comb.seq(comb.alt(comb.tag("as long as "), comb.tag("if ")), condition(ctx))
    return map_opt(asks, lambda read: lower(read[1], "static", ctx))


def _behind(ctx: ParseContext) -> comb.Parser[dict | None]:
    return comb.alt(comb.preceded(comb.tag(" "), _while(ctx)), comb.succeed(None))


def _made(thing: Thing, verbs: tuple[_Verb, ...], asked: dict | None) -> Nodes:
    if thing.bearer and len(verbs) == 1:
        verbs = _APART.get(verbs[0].mode, verbs)
    return tuple((STATIC, verb.node(thing.node, asked)) for verb in verbs)


def _of_an_object(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "<object> <does> [as long as <condition>]"."""

    def go(s: str) -> tuple[Nodes, str] | None:
        read = say(_of_whom(ctx), _DOES).run(s)
        if read is None:
            return None
        (thing, verbs), rest = read
        about = replace(ctx, event=thing.named())
        asked = _behind(about).run(rest)
        return None if asked is None else (_made(thing, verbs, asked[0]), asked[1])

    return comb.Parser(go)


def _all_must_block(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "all creatures able to block enchanted creature do so" (CR 509.1c)."""
    whom = comb.alt(already_named(ctx), group(ctx), bare_group(ctx))
    said = say("all creatures", "able to block", whom, "do so")
    must = _Verb("MustBeBlockedByAll", of=lambda _affected: {})
    return said.map(lambda read: _made(read[0], (must,), None))


def _as_long_as(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "As long as <condition>, <the rest of the line>": the condition is of each of
    its nodes, and what it speaks of is what "it" is behind it."""

    def go(s: str) -> tuple[Nodes, str] | None:
        asks = comb.seq(comb.tag("as long as "), condition(ctx), comb.tag(", ")).run(s)
        if asks is None:
            return None
        (_as, asked, _comma), rest = asks
        node = lower(asked, "static", ctx)
        about = replace(ctx, event=spoken_of(asked) or ctx.event)
        read = comb.alt(*(arm(about) for arm in _BEHIND_A_CONDITION)).run(rest)
        if node is None or read is None:
            return None
        nodes, rest = read
        if any(held["condition"] for _list, held in nodes):
            return None
        return tuple((at, {**held, "condition": node}) for at, held in nodes), rest

    return comb.Parser(go)


# ── What a player can't do with an object ────────────────────────────────────


def _theirs(read: tuple[list[Filter], list[str]]) -> Thing | None:
    """A group whose owner the words before said, and not these."""
    kinds, _joints = read
    if any(kind.controller for kind in kinds):
        return None
    return Thing(joined([replace(k, controller="Opponent") for k in kinds]), "group")


def _opponents_cannot(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "Your opponents can't block with creatures with even mana values": it is of
    those creatures (phase: ``CantBlock`` on the filter of a group's line)."""
    with_what = map_opt(filters(ctx), _theirs)
    said = say("your opponents", _CANNOT, "with", with_what)
    return said.map(lambda read: _made(read[1], read[0], None))


# ── The card itself, cast from the graveyard ─────────────────────────────────

_FROM_THE_YARD = say(
    "you may cast",
    one_of({"this card": SELF, "~": SELF}),
    "from your graveyard",
    comb.Parser(by_paying),
    "rather than paying",
    "its mana cost",
)


def _cast_for_another_cost(_ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "You may cast ~ from your graveyard by paying {B}{B} and sacrificing two
    creatures rather than paying its mana cost." (CR 118.9)."""

    def node(read: list) -> Nodes:
        cost = {"cost": read[1], "mode": "Alternative"}
        may = {"frequency": "Unlimited", "play_mode": "Cast", "extra_cost": cost}
        made = static({"GraveyardCastPermission": may}, SELF, [], None)
        return ((STATIC, {**made, "active_zones": ["Graveyard"]}),)

    return _FROM_THE_YARD.map(node)


_BEHIND_A_CONDITION = (_all_must_block, _of_an_object)
#: An arm reads a whole line, but for its full stop.
ARMS: tuple[Callable[[ParseContext], comb.Parser[Nodes]], ...] = (
    _opponents_cannot,
    _all_must_block,
    _of_an_object,
    _as_long_as,
    _cast_for_another_cost,
)
