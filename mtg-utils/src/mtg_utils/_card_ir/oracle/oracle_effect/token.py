"""A plain token (phase: ``oracle_effect/token.rs``): how many, its size, colors,
types and keywords, or a kind the rules name whole (a Treasure, CR 111.10)."""

from __future__ import annotations

from dataclasses import replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import UNTOLD, Named, ParseContext
from mtg_utils._card_ir.oracle.oracle_effect.body import CONTROLLER, Arm, Body
from mtg_utils._card_ir.oracle.oracle_effect.subject import _digits
from mtg_utils._card_ir.oracle.oracle_nom import (
    COLOR,
    COUNT,
    KEYWORDS,
    SUBTYPE,
    TOKENS,
    fixed,
    lit,
    one_of,
    say,
    separated,
)

_KNOWN = one_of(
    {k: k for k in ("Blood", "Clue", "Food", "Gold", "Map", "Powerstone", "Treasure")}
)
_SIZE = comb.seq(comb.Parser(_digits), comb.tag("/"), comb.Parser(_digits)).map(
    lambda read: (read[0], read[2])
)
_COLORS = comb.alt(
    separated(COLOR, ", and ", ", ", " and ").map(lambda read: read[0]),
    comb.value([], lit("colorless")),
)


def _several(s: str) -> tuple[list[str], str] | None:
    """One subtype or two: "Soldier", "Elf Warrior"."""
    read = say(SUBTYPE, comb.opt(SUBTYPE), comb.opt(SUBTYPE)).run(s)
    return ([name for name in read[0] if name], read[1]) if read else None


def _token(count: int, *, tapped: bool, **said: object) -> Body:
    effect = {
        "type": "Token",
        "tapped": tapped,
        "count": fixed(count),
        "owner": CONTROLLER,
        "enters_attacking": False,
        **said,
    }
    one = Named({"type": "LastCreated"}, frozenset({"token"}))
    return Body(effect, acted_on=one if count == 1 else UNTOLD)


def _known(read: list) -> Body:
    count, tapped, name, _word = read
    none = fixed(0)
    held = {"types": ["Artifact", name], "colors": [], "keywords": []}
    said = {"name": name, "power": none, "toughness": none, **held}
    return _token(count, tapped=tapped is not None, **said)


def _creature(read: list) -> Body:
    count, tapped, size, colors, names, artifact, _token_word, keywords = read
    power, toughness = size
    kinds = [*(["Artifact"] if artifact else []), "Creature", *names]
    return _token(
        count,
        tapped=tapped is not None,
        name=" ".join(names),
        power=fixed(power),
        toughness=fixed(toughness),
        types=kinds,
        colors=colors,
        keywords=keywords or [],
    )


def create(ctx: ParseContext) -> comb.Parser[Body]:
    """ "create two 1/1 white Soldier creature tokens with flying", "that player
    creates a Treasure token"."""
    you = comb.opt(lit("you"))
    verb = comb.value(CONTROLLER, say(you, "create"))
    if ctx.player:
        who = comb.alt(lit("that player"), lit("the player"))
        verb = comb.alt(verb, comb.value(ctx.player, say(who, "creates")))

    def owned(read: tuple[dict, Body]) -> Body:
        owner, body = read
        return replace(body, effect={**body.effect, "owner": owner})

    tapped = comb.opt(lit("tapped"))
    known = say(verb, COUNT, tapped, _KNOWN, TOKENS).map(
        lambda r: owned((r[0], _known(r[1:])))
    )
    creature = say(
        verb,
        COUNT,
        tapped,
        _SIZE,
        _COLORS,
        comb.Parser(_several),
        comb.opt(lit("artifact")),
        say("creature", TOKENS),
        comb.opt(comb.preceded(comb.tag("with "), KEYWORDS)),
    )
    return comb.alt(known, creature.map(lambda r: owned((r[0], _creature(r[1:])))))


ARMS: tuple[Arm, ...] = (create,)
