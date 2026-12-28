"""A plain token (phase: ``oracle_effect/token.rs``): how many, its size, colors,
types, keywords and the quoted "can't block", or a kind the rules name whole (a
Treasure, a Monster Role and what it is attached to, CR 111.10)."""

from __future__ import annotations

from dataclasses import replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import (
    LAST_CREATED,
    PARENT,
    SELF,
    UNTOLD,
    Named,
    ParseContext,
)
from mtg_utils._card_ir.oracle.oracle_effect.body import CONTROLLER, Arm, Body
from mtg_utils._card_ir.oracle.oracle_effect.subject import _digits, static
from mtg_utils._card_ir.oracle.oracle_nom import (
    ALL_OF,
    AMOUNT,
    COLOR,
    KEYWORDS,
    SUBTYPE,
    TOKENS,
    X,
    fixed,
    lit,
    map_opt,
    one_of,
    say,
    separated,
)
from mtg_utils._card_ir.oracle.oracle_quantity import THAT_ONES
from mtg_utils._card_ir.oracle.oracle_target import one_thing

_KNOWN = one_of(
    {k: k for k in ("Blood", "Clue", "Food", "Gold", "Map", "Powerstone", "Treasure")}
)
#: "2/2", and "X/X", whose X is told behind the sentence.
_SIZE = comb.alt(
    comb.seq(comb.Parser(_digits), comb.tag("/"), comb.Parser(_digits)).map(
        lambda read: (fixed(read[0]), fixed(read[2]))
    ),
    comb.value(({"type": "Quantity", "value": X},) * 2, lit("X/X")),
)
_COLORS = comb.alt(
    separated(COLOR, *ALL_OF).map(lambda read: read[0]),
    comb.value([], lit("colorless")),
)


def _several(s: str) -> tuple[list[str], str] | None:
    """One subtype or two: "Soldier", "Elf Warrior"."""
    read = say(SUBTYPE, comb.opt(SUBTYPE), comb.opt(SUBTYPE)).run(s)
    return ([name for name in read[0] if name], read[1]) if read else None


def of_those_tokens(body: dict) -> dict:
    """ "Those tokens have ...", whose tokens phase parked: it took the set handed on
    before them for "those"."""
    effect = body["effect"]
    held = [{**one, "affected": LAST_CREATED} for one in effect["static_abilities"]]
    said = {"static_abilities": held, "duration": "Permanent", "target": LAST_CREATED}
    return {**body, "effect": {**effect, **said}}


def _token(owner: dict, count: int | dict, *, tapped: bool, **said: object) -> Body:
    effect = {
        "type": "Token",
        "tapped": tapped,
        "count": fixed(count),
        "owner": owner,
        "enters_attacking": False,
        **said,
    }
    one = Named(LAST_CREATED, frozenset({"token"}))
    if isinstance(count, dict):  # "where X is its power": of what was named before
        return Body(effect)
    return Body(effect, acted_on=one if count == 1 else UNTOLD)


def _of_no_size(name: str, types: list[str]) -> dict:
    size = {"power": fixed(0), "toughness": fixed(0)}
    return {"name": name, **size, "types": types, "colors": [], "keywords": []}


def _known(read: list) -> Body:
    owner, count, tapped, name, _word = read
    held = _of_no_size(name, ["Artifact", name])
    return _token(owner, count, tapped=tapped is not None, **held)


#: The Roles (CR 111.10j to 111.10r); ``restore_role_abilities`` gives each its text.
_ROLE = one_of(
    {
        name: name
        for name in (
            "Cursed",
            "Monster",
            "Royal",
            "Sorcerer",
            "Virtuous",
            "Wicked",
            "Young Hero",
        )
    }
)


def _role(read: list) -> Body | None:
    """An Aura token on an object. Phase calls one named before the parent's target, the
    card itself too."""
    owner, name, on = read
    if on.said == "named" and on.node not in (SELF, PARENT):
        return None
    held = _of_no_size(f"{name} Role", ["Enchantment", "Aura", "Role"])
    to = PARENT if on.said == "named" else on.node
    made = _token(owner, 1, tapped=False, **held, attach_to=to)
    return replace(made, multi_target=on.multi)


def _its_ability(s: str) -> tuple[dict, str] | None:
    """The activated ability a token has in quotes, which end the sentence."""
    # an ability holds instructions, and this file is one of theirs
    from mtg_utils._card_ir.oracle.oracle_dispatch import of_an_ability

    opens = comb.tag('"').run(s)
    ability = of_an_ability(opens[1][:-1]) if opens and s[-1:] == '"' else None
    if ability is None:
        return None
    gives = {"type": "GrantAbility", "definition": ability}
    return static("Continuous", SELF, [gives], None), ""


#: The abilities a token quotes that are read: any other leaves the sentence unread.
_QUOTED = comb.alt(
    comb.seq(
        comb.tag('"'),
        lit("~ can't block"),
        comb.alt(comb.tag('."'), comb.tag(',"')),
    ).map(lambda read: static("CantBlock", SELF, [], f"{read[1]}.")),
    comb.Parser(_its_ability),
)


#: How it enters: "tokens that are tapped and attacking".
_ATTACKING = say(comb.alt(lit("that's"), lit("that are")), "tapped and attacking")


def _creature(read: list) -> Body:
    (owner, count, tapped, size, colors, names, artifact, *_word, held), attacks = read
    power, toughness = size
    kinds = [*(["Artifact"] if artifact else []), "Creature", *names]
    return _token(
        owner,
        count,
        tapped=tapped is not None or attacks is not None,
        enters_attacking=attacks is not None,
        name=" ".join(names),
        power=power,
        toughness=toughness,
        types=kinds,
        colors=colors,
        keywords=held if isinstance(held, list) else [],
        **({"static_abilities": [held]} if isinstance(held, dict) else {}),
    )


def _who_creates(ctx: ParseContext) -> comb.Parser[dict]:
    """ "create", "you create", "that player creates", "its controller creates": whose
    token it is."""

    def theirs(named: Named | None) -> dict | None:
        chosen = named is not None and named.node == PARENT
        return {"type": "ParentTargetController"} if chosen else None

    whose = comb.alt(
        map_opt(lit("its"), lambda _its: theirs(ctx.it())),
        map_opt(THAT_ONES, lambda kind: theirs(ctx.that(kind))),
    )
    arms = [
        comb.value(CONTROLLER, say(comb.opt(lit("you")), "create")),
        say(whose, "controller creates").map(lambda read: read[0]),
    ]
    if ctx.player:
        that_player = comb.alt(lit("that player"), lit("the player"))
        arms.append(comb.value(ctx.player, say(that_player, "creates")))
    return comb.alt(*arms)


def create(ctx: ParseContext) -> comb.Parser[Body]:
    """ "create two 1/1 white Soldier creature tokens with flying", "its controller
    creates a Treasure token", "create a Monster Role token attached to it"."""
    verb = _who_creates(ctx)
    tapped = comb.opt(lit("tapped"))
    known = say(verb, AMOUNT, tapped, _KNOWN, TOKENS).map(_known)
    role = say(verb, "a", _ROLE, "Role token", "attached to", one_thing(ctx))
    creature = say(
        verb,
        AMOUNT,
        tapped,
        _SIZE,
        _COLORS,
        comb.Parser(_several),
        comb.opt(lit("artifact")),
        say("creature", TOKENS),
        comb.opt(comb.preceded(comb.tag("with "), comb.alt(KEYWORDS, _QUOTED))),
    )
    attacking = say(creature, comb.opt(_ATTACKING))
    return comb.alt(known, map_opt(role, _role), attacking.map(_creature))


ARMS: tuple[Arm, ...] = (create,)
