"""A plain token (phase: ``oracle_effect/token.rs``): how many, its size, colors,
types, keywords and the quoted "can't block", or a kind the rules name whole (a
Treasure, a Monster Role and what it is attached to, CR 111.10)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import doc
from mtg_utils._card_ir.oracle.context import (
    LAST_CREATED,
    PARENT,
    SELF,
    TRIGGERING,
    UNTOLD,
    Named,
    ParseContext,
)
from mtg_utils._card_ir.oracle.oracle_effect.body import CONTROLLER, Arm, Body
from mtg_utils._card_ir.oracle.oracle_effect.imperative import PIPS
from mtg_utils._card_ir.oracle.oracle_effect.subject import _digits, static
from mtg_utils._card_ir.oracle.oracle_nom import (
    ALL_OF,
    AMOUNT,
    ARTICLE,
    COLOR,
    COUNTER_NOUN,
    GENERIC_MANA,
    KEYWORDS,
    MANA_SIGNS,
    PERMANENT_TYPES,
    SUBTYPE,
    TOKENS,
    X,
    fixed,
    lit,
    map_opt,
    one_of,
    say,
    separated,
    whole,
)
from mtg_utils._card_ir.oracle.oracle_quantity import ROUNDED, THAT_ONES, half
from mtg_utils._card_ir.oracle.oracle_target import Thing, already_named, one_thing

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


#: The one token an instruction just made.
_THE_TOKEN = Named(LAST_CREATED, frozenset({"token"}))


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
    if isinstance(count, dict):  # "where X is its power": of what was named before
        return Body(effect)
    return Body(effect, acted_on=_THE_TOKEN if count == 1 else UNTOLD)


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


# ── A token made by a card's name ─────────────────────────────────────────────


def _named_at_the_end(front: str) -> str:
    """The name a printed line ends in: what stands behind its last "create a"."""
    makes = say(_MAKES, AMOUNT, comb.opt(lit("tapped")))
    begins = [0, *(i + 1 for i, c in enumerate(front) if c == " " or c in _QUOTES)]
    read = [makes.run(front[i:]) for i in begins]
    return next((end[1].strip() for end in reversed(read) if end), "")


_QUOTES = '"“'
_MAKES = comb.value(None, comb.alt(lit("creates"), lit("create")))
#: "1/1", or none of it, and the colors: those said, or those of its mana cost (CR
#: 105.2).
_LOOKS = (
    comb.seq(comb.opt(GENERIC_MANA), PIPS).map(lambda read: read[1]),
    comb.opt(_SIZE),
    comb.opt(_COLORS),
)
_KIND_OF_TOKEN = separated(
    one_of({kind.lower(): kind for kind in PERMANENT_TYPES}), " "
).map(lambda read: read[0])


def _quotes(s: str) -> tuple[list[str], str] | None:
    """ "A," and "B": each ability in its quotes, without the comma of the list."""
    out: list[str] = []
    while (opens := comb.tag('"').run(s)) is not None:
        end = next((i for i, c in enumerate(opens[1]) if c == '"'), None)
        if end is None:
            return None
        said, s = opens[1][:end], opens[1][end + 1 :]
        out.append(f"{said.rstrip('.,')}.")
        joint = comb.alt(comb.tag(" and "), comb.tag(", and "), comb.tag(" ")).run(s)
        s = joint[1] if joint else s
    return (out, s) if out else None


def _as_noted(name: str, note: str) -> dict | None:
    """What a note says of the token that is called ``name``: "It's a {2}{R} 2/2 Weird
    creature with "..."", every word of it. A token made by a card's name alone has what
    that card has (CR 111.11), and the note tells it. One without a quoted ability is a
    rule's own reminder, and stays unread; so does that of a token called after its own
    type, a Mutagen, which the rules define (CR 111.10v)."""
    from mtg_utils._card_ir.oracle.oracle_dispatch import held_by_a_token

    if whole(SUBTYPE, name) is not None:
        return None
    itself = comb.alt(lit("this token"), comb.tag(name))
    is_a = comb.alt(say("It's", ARTICLE), say("It's"))
    keywords = comb.opt(comb.seq(KEYWORDS, comb.opt(comb.tag(",")), comb.tag(" ")))
    said = say(
        comb.value(None, is_a),
        *_LOOKS,
        comb.opt(comb.Parser(_several)),
        _KIND_OF_TOKEN,
        comb.preceded(comb.tag("with "), comb.seq(keywords, comb.Parser(_quotes))),
    ).run(note)
    if said is None or said[1]:
        return None
    (_its, pips, size, colors, names, kinds, (held, quoted)), _rest = said
    gives = held_by_a_token([doc.of_itself(words, itself) for words in quoted])
    if gives is None or ("Creature" in kinds) != (size is not None):
        return None
    of_cost = [color for color in MANA_SIGNS if color in pips]
    power, toughness = size or (fixed(0), fixed(0))
    both = [kind for kind in ("Artifact", "Creature") if kind in kinds]
    return {
        "name": name,
        "power": power,
        "toughness": toughness,
        "types": [*both, *(k for k in kinds if k not in both), *(names or ())],
        "colors": colors or of_cost,
        "keywords": held[0] if held else [],
        "static_abilities": gives,
    }


def _by_a_name(ctx: ParseContext) -> comb.Parser[Body]:
    """ "create a tapped Mutavault token", whose note says what that is."""

    def go(s: str) -> tuple[Body, str] | None:
        front = say(_who_creates(ctx), AMOUNT, comb.opt(lit("tapped"))).run(s)
        if front is None:
            return None
        (owner, count, tapped), rest = front
        for before, note in doc.notes_of_tokens(ctx.printed):
            name = _named_at_the_end(before)
            read = say(comb.tag(name), TOKENS).run(rest.lstrip()) if name else None
            held = _as_noted(name, note) if read is not None else None
            if read is not None and held is not None:
                made = _token(owner, count, tapped=tapped is not None, **held)
                return made, read[1]
        return None

    return comb.Parser(go)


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
    named = _by_a_name(ctx)
    return comb.alt(known, map_opt(role, _role), attacking.map(_creature), named)


# ── A token that is a copy ───────────────────────────────────────────────────


def _copied(ctx: ParseContext) -> comb.Parser[dict]:
    """Phase's node for what is copied: the card itself by its own name, the event's
    object where that is the card itself ("when ~ dies, ... a copy of it"), or what was
    named before."""

    def of(thing: Thing) -> dict:
        its_own = thing.node == SELF and ctx.event == Named(SELF)
        return TRIGGERING if its_own else thing.node

    return comb.alt(comb.value(SELF, lit("~")), already_named(ctx).map(of))


def a_copy(ctx: ParseContext) -> comb.Parser[Body]:
    """ "create a token that's a copy of it", "create a tapped token that's a copy of
    ~" (CR 707.2)."""

    def made(read: list) -> Body:
        owner, tapped, copied = read
        enters = {"enters_attacking": False, "tapped": tapped is not None}
        effect = {"type": "CopyTokenOf", "target": copied, "owner": owner, **enters}
        return Body({**effect, "count": fixed(1)}, acted_on=_THE_TOKEN)

    tapped = comb.opt(lit("tapped"))
    that_is = ("token that's", "a copy of")
    return say(_who_creates(ctx), "a", tapped, *that_is, _copied(ctx)).map(made)


def _so_many(ctx: ParseContext) -> comb.Parser[tuple[str, dict]]:
    """ "two +1/+1 counters on it", "X +1/+1 counters on it", "half that many +1/+1
    counters on it, rounded down": the kind, and how many; "that many" are those the
    condition in front counted of the same kind."""

    def told(read: list) -> tuple[str, dict]:
        count, kind = read
        return kind, fixed(count)

    def as_it_had(read: Sequence[str]) -> tuple[str, dict] | None:
        kind, rounding = read
        its = {"type": "CountersOn", "scope": {"type": "EventSource"}}
        had = {"type": "Ref", "qty": {**its, "counter_type": kind}}
        return (kind, half(had, rounding)) if kind == ctx.had else None

    many = say(AMOUNT, COUNTER_NOUN, "on it").map(told)
    half_of = say("half that many", COUNTER_NOUN, "on it").map(lambda read: read[0])
    return comb.alt(many, map_opt(comb.seq(half_of, ROUNDED), as_it_had))


def entering_with(ctx: ParseContext, made: Body) -> comb.Parser[Body]:
    """ "The token enters with X +1/+1 counters on it", behind the sentence that makes
    it: of the one token ``made``, by phase's field for a token and for a copy."""

    def body(read: tuple[str, tuple[str, dict]]) -> Body:
        _enters, (kind, many) = read
        if made.effect["type"] == "Token":
            return replace(
                made, effect={**made.effect, "enter_with_counters": [[kind, many]]}
            )
        adds = {"type": "AddCounterOnEnter", "counter_type": kind, "count": many}
        more = {"additional_modifications": [{**adds, "if_type": None}]}
        return replace(made, effect={**made.effect, **more})

    if made.acted_on != _THE_TOKEN:
        return comb.alt()
    enters = say(comb.value("", doc.THE_TOKEN_ENTERS), _so_many(ctx))
    return comb.preceded(
        comb.tag(". "), enters.map(lambda read: body((read[0], read[1])))
    )


ARMS: tuple[Arm, ...] = (create, a_copy)
