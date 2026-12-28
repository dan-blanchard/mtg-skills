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
    EXHAUST,
    Joined,
    YourTurn,
    condition,
    lower,
    spoken_of,
)
from mtg_utils._card_ir.oracle.oracle_cost import by_paying
from mtg_utils._card_ir.oracle.oracle_effect.subject import (
    GETS,
    SIZE_CHANGE,
    changed,
    static,
)
from mtg_utils._card_ir.oracle.oracle_nom import (
    ARTICLE,
    GENERIC_MANA,
    HAS,
    KEYWORDS,
    lit,
    map_opt,
    one_of,
    only_behind,
    say,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    KINDS_OF_SPELLS,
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

#: What a line changes of its object itself.
_CHANGED = (_Verb("Continuous"),)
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


_SIZED = say(GETS, SIZE_CHANGE).map(lambda read: (_CHANGED, changed(read[1], [])))
_BESIDE_AN_ABILITY = comb.alt(_SIZED, _CANNOT.map(lambda verbs: (verbs, [])))


def with_an_ability(ctx: ParseContext) -> comb.Parser[Callable[[dict], Nodes]]:
    """ "<object> [gets +N/+N and] has [<keywords> and]", "<object> can't attack or
    block and has", in front of an ability in quotes: the nodes of the line, once it is
    told what that ability is."""

    def of(read: list) -> Callable[[dict], Nodes]:
        thing, beside, keywords = read
        verbs, sized = beside or (_CHANGED, [])
        held = changed(None, keywords or [])

        def nodes(ability: dict) -> Nodes:
            gives = {"type": "GrantAbility", "definition": ability}
            both = _Verb("Continuous", (*sized, *held, gives))
            others = () if verbs is _CHANGED else _made(thing, verbs, None)
            return (*others, *_made(thing, (both,), None))

        return nodes

    front = say(
        _of_whom(ctx),
        comb.opt(say(_BESIDE_AN_ABILITY, "and").map(lambda read: read[0])),
        comb.value(None, HAS),
        comb.opt(say(KEYWORDS, "and").map(lambda read: read[0])),
    )
    return front.map(lambda read: of([read[0], read[1], read[3]]))


def _all_must_block(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "all creatures able to block enchanted creature do so" (CR 509.1c)."""
    whom = comb.alt(already_named(ctx), group(ctx), bare_group(ctx))
    said = say("all creatures", "able to block", whom, "do so")
    must = _Verb("MustBeBlockedByAll", of=lambda _affected: {})
    return said.map(lambda read: _made(read[0], (must,), None))


def _as_long_as(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "[During your turn, ]as long as <condition>, <the rest of the line>": the
    condition is of each of its nodes, and what it speaks of is what "it" is behind
    it."""
    yours = comb.value(YourTurn(), comb.tag("During your turn, "))
    opens = comb.seq(comb.opt(yours), comb.tag("as long as "), condition(ctx))

    def go(s: str) -> tuple[Nodes, str] | None:
        asks = comb.seq(opens, comb.tag(", ")).run(s)
        if asks is None:
            return None
        ((turn, _as, asked), _comma), rest = asks
        asked = Joined("And", (turn, asked)) if turn else asked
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


#: Abilities named by the keyword in front of them, by phase's ``AbilityTag``.
_BY_KEYWORD = one_of(
    {
        "exhaust abilities": EXHAUST,
        "boast abilities": {"type": "Boast"},
        "power-up abilities": {"type": "PowerUp"},
    }
)
_HASTE = "CanActivateAbilitiesAsThoughHaste"
#: Of whom something is taken for so while they are activated, and what.
_OF_WHOM = one_of({"they": True, "those creatures": False, "those permanents": False})
_TAKEN_FOR = one_of(
    {"haven't been activated": "ActivateAsThoughUnactivated", "had haste": _HASTE}
)


def _activates_as_though(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "you may activate <which abilities> as though <what>": those of your creatures
    as though they had haste (CR 702.10c), and those of a keyword that are activated
    once, exhaust abilities (702.177a), as though they had not been."""

    def nodes(read: list) -> Nodes | None:
        _may, (whose, tag), themselves, what = read
        # an ability was activated or not, and what has it has haste
        if {tag is not None, themselves, what != _HASTE} not in ({True}, {False}):
            return None
        mode = what if tag is None else {what: {"tag": tag}}
        return ((STATIC, static(mode, whose, [], None)),)

    yours = Filter(("Permanent",), "You").node()
    which = comb.alt(
        _BY_KEYWORD.map(lambda tag: (yours, tag)),
        say("abilities of", bare_group(ctx)).map(lambda read: (read[0].node, None)),
    )
    may = one_of({"You may": None, "you may": None})
    return map_opt(
        say(may, "activate", which, "as though", _OF_WHOM, _TAKEN_FOR), nodes
    )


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


# ── A card cast from the graveyard ───────────────────────────────────────────

#: The keywords an effect lets a card be cast by, for that cost and no other (CR
#: 118.9b), by phase's ``KeywordKind``.
_CAST_BY = one_of(
    {
        "bestow": "Bestow",
        "blitz": "Blitz",
        "mutate": "Mutate",
        "sneak": "Sneak",
        "warp": "Warp",
    }
)
_THIS_CARD = one_of({"this card": SELF, "~": SELF})
#: Whose keyword it is, the one card's or each one's, and the noun that goes with it.
_ITS = one_of({"its": True, "their": False})
_ABILITY = one_of({"ability": True, "abilities": False})


def _cast_by_its_keyword(_ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "You may cast this card from your graveyard using its warp ability.", "You may
    cast creature spells from your graveyard using their sneak abilities.": of the card
    itself, while it lies there; of others, while the card is on the battlefield."""

    def nodes(read: list) -> Nodes | None:
        (whom, one), its, keyword, ability = read
        if not one == its == ability:
            return None
        by = {"required_cast_keyword": keyword}
        may = {"frequency": "Unlimited", "play_mode": "Cast", **by}
        made = static({"GraveyardCastPermission": may}, whom, [], None)
        return ((STATIC, {**made, "active_zones": [_YARD] if one else []}),)

    itself = _THIS_CARD.map(lambda card: (card, True))
    spells = say(KINDS_OF_SPELLS, "spells").map(lambda read: (read[0], False))
    whom = comb.alt(itself, spells)
    by = ("using", _ITS, _CAST_BY, _ABILITY)
    return map_opt(say("you may cast", whom, "from your graveyard", *by), nodes)


_YARD = "Graveyard"
_FROM_THE_YARD = say(
    "you may cast",
    _THIS_CARD,
    "from your graveyard",
    comb.Parser(by_paying),
    "rather than paying",
    "its mana cost",
)


def asked_of_its_cast(s: str) -> tuple[dict, str] | None:
    """ "You may cast this card from exile as long as <condition>", an ability of the
    exiled card itself: its condition."""
    ctx = ParseContext(uncast=True)
    may = say("you may cast", "this card").run(s)
    while_so = comb.preceded(
        comb.tag(" "), say("from exile", "as long as", condition(ctx))
    )
    read = may and while_so.run(may[1])
    asked = read and lower(read[0][0], "static", ctx)
    return (asked, read[1]) if read and asked else None


def _cast_for_another_cost(_ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "You may cast ~ from your graveyard by paying {B}{B} and sacrificing two
    creatures rather than paying its mana cost." (CR 118.9)."""

    def node(read: list) -> Nodes:
        cost = {"cost": read[1], "mode": "Alternative"}
        may = {"frequency": "Unlimited", "play_mode": "Cast", "extra_cost": cost}
        made = static({"GraveyardCastPermission": may}, SELF, [], None)
        return ((STATIC, {**made, "active_zones": [_YARD]}),)

    return _FROM_THE_YARD.map(node)


# ── What a player casts for less, or for more ────────────────────────────────

#: Who casts the spells a line is about.
_WHO_CASTS = one_of({"you cast": "You", "your opponents cast": "Opponent"})
#: The player an Aura is attached to, by phase's word for whatever that is.
_ENCHANTED_PLAYER = comb.value({"type": "AttachedTo"}, lit("enchanted player"))
_FOR_HOW_MUCH = say(
    "cost", GENERIC_MANA, one_of({"less": "Reduce", "more": "Raise"}), "to cast"
)


_SPELLS_THAT_TARGET = say("spells", _WHO_CASTS, "that target")


def _one_of_them(read: list) -> dict | None:
    """What "a creature or planeswalker" is; nothing for kinds behind "and", where one
    thing is not said to be both or either."""
    _article, (kinds, joints) = read
    return None if " and " in joints else joined(kinds)


def _spells_that_target(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "Spells you cast that target enchanted player cost {1} less to cast.", "Spells
    your opponents cast that target ~ cost {2} more to cast."."""

    def whom_and_how_much() -> comb.Parser[list]:
        itself = already_named(ctx).map(lambda thing: thing.node)
        one = map_opt(
            say(ARTICLE, filters(ctx)),
            _one_of_them,
        )
        return say(comb.alt(_ENCHANTED_PLAYER, itself, one), _FOR_HOW_MUCH)

    def nodes(read: tuple[list, list]) -> Nodes:
        (who,), (target, (generic, way)) = read
        amount = {"type": "Cost", "shards": [], "generic": generic}
        aims = {"type": "Targets", "filter": target}
        which = Filter(("Card",), None, (aims,)).node()
        cost = {"mode": way, "amount": amount, "spell_filter": which}
        whose = Filter(("Card",), who).node()
        return ((STATIC, static({"ModifyCost": cost}, whose, [], None)),)

    return only_behind(_SPELLS_THAT_TARGET, whom_and_how_much).map(nodes)


_BEHIND_A_CONDITION = (_all_must_block, _of_an_object, _activates_as_though)
#: An arm reads a whole line, but for its full stop.
ARMS: tuple[Callable[[ParseContext], comb.Parser[Nodes]], ...] = (
    _opponents_cannot,
    _all_must_block,
    _of_an_object,
    _as_long_as,
    _activates_as_though,
    _cast_for_another_cost,
    _cast_by_its_keyword,
    _spells_that_target,
)
