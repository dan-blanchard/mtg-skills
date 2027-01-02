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
    GENERIC_MANA,
    HAS,
    KEYWORDS,
    lit,
    map_opt,
    one_of,
    say,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    KINDS_OF_SPELLS,
    SPELLS,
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


#: Where phase puts what an object is granted, by what it is.
_GRANTED_AS = {
    "Ability": "definition",
    "Trigger": "trigger",
    "Replacement": "replacement",
}


def grant(kind: str, what: dict) -> dict:
    """The modification that gives an object ``what``, an ability of its own."""
    return {"type": f"Grant{kind}", _GRANTED_AS[kind]: what}


def with_an_ability(ctx: ParseContext) -> comb.Parser[Callable[[dict], Nodes]]:
    """ "<object> [gets +N/+N and] has [<keywords> and]", "<object> can't attack or
    block and has", in front of an ability in quotes: the nodes of the line, once it is
    told what that ability is."""

    def of(read: list) -> Callable[[dict], Nodes]:
        thing, beside, keywords = read
        verbs, sized = beside or (_CHANGED, [])
        held = changed(None, keywords or [])

        def nodes(ability: dict) -> Nodes:
            gives = grant("Ability", ability)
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


_CAST_SO = comb.alt(
    comb.value(None, say("if you cast", _THIS_CARD, "this way")),
    comb.value(None, say("if", "a spell cast", "this way")),
)
_USED_UP = say("would be put into", "your graveyard", ",", "exile it instead")


def _exiled_after(s: str) -> tuple[str, str] | None:
    """What becomes of a card cast so once it is used up (CR 614.1a): phase's
    ``graveyard_destination_replacement``. "If a spell cast this way would be put into
    your graveyard, exile it instead", and the same said of the card itself."""
    cast = comb.seq(_CAST_SO, comb.opt(comb.tag(" and it")), comb.tag(" ")).run(s)
    used_up = cast and _USED_UP.run(cast[1])
    return ("Exile", used_up[1]) if used_up else None


def _cast_for_another_cost(_ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "You may cast ~ from your graveyard by paying {B}{B} and sacrificing two
    creatures rather than paying its mana cost." (CR 118.9), and what is exiled
    afterwards."""

    def go(s: str) -> tuple[Nodes, str] | None:
        said = _FROM_THE_YARD.run(s)
        if said is None:
            return None
        then = comb.preceded(comb.tag(". "), comb.Parser(_exiled_after))
        after, rest = then.run(said[1]) or (None, said[1])
        paid = {"cost": said[0][1], "mode": "Alternative"}
        may = {"frequency": "Unlimited", "play_mode": "Cast", "extra_cost": paid}
        if after:
            may[_AFTERWARDS] = after
        made = static({"GraveyardCastPermission": may}, SELF, [], None)
        return ((STATIC, {**made, "active_zones": [_YARD]}),), rest

    return comb.Parser(go)


_AFTERWARDS = "graveyard_destination_replacement"


# ── Mana spent on some spells as though it were of any color ─────────────────

#: Phase's ``ManaSpendPermission``. Its default, which it may leave unsaid; each of its
#: records for some spells alone says which it is, and so do ours.
_ANY_COLOR = {"concession": "AnyColor"}


def _all_with(held: dict, kinds: dict) -> dict:
    """``kinds`` with the property ``held`` on each kind."""
    if kinds["type"] == "Or":
        return {**kinds, "filters": [_all_with(held, k) for k in kinds["filters"]]}
    return {**kinds, "properties": [*kinds["properties"], held]}


#: The number chosen as the card entered, or before the game, as phase has it of
#: "whenever an opponent casts a spell with ..." (Ominous Lockbox).
_THE_CHOSEN_NUMBER = {
    "type": "Cmc",
    "comparator": "EQ",
    "value": {"type": "Ref", "qty": {"type": "ChosenNumber"}},
}
_OF_THE_NUMBER = comb.value(
    _THE_CHOSEN_NUMBER, say("with mana value", "equal to", "the chosen number")
)
_SOME_SPELLS = comb.alt(
    comb.value({"type": "HasChosenName"}, say("spells", "with the chosen name")),
    say(KINDS_OF_SPELLS, SPELLS, comb.opt(_OF_THE_NUMBER)).map(
        lambda read: _all_with(read[2], read[0]) if read[2] else read[0]
    ),
)


def _any_mana_for(_ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "You may spend mana as though it were mana of any color to cast planeswalker
    spells." (CR 609.4b)."""

    def nodes(read: list) -> Nodes:
        mode = {"SpendManaAsAnyColor": {"spell_filter": read[1], **_ANY_COLOR}}
        return ((STATIC, static(mode, {"type": "Controller"}, [], None)),)

    as_though = say(
        "you may", "spend mana", "as though", "it were", "mana of any color"
    )
    return say(comb.value(None, as_though), "to cast", _SOME_SPELLS).map(nodes)


# ── What a player casts for less, or for more ────────────────────────────────

#: Phase has whose spells they are beside the change, and nobody's where none is said.
_WHOSE_SPELLS = comb.opt(one_of({"you cast": "You", "your opponents cast": "Opponent"}))
_MORE_OR_LESS = one_of({"more": "Raise", "less": "Reduce"})


def _costs_otherwise(_ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "Creature spells cost {2} more to cast.", "Noncreature spells you cast cost {1}
    less to cast." (CR 601.2f)."""

    def nodes(read: list) -> Nodes:
        kinds, whose, many, how = read
        amount = {"type": "Cost", "shards": [], "generic": many}
        change = {"mode": how, "amount": amount, "spell_filter": kinds}
        spells = Filter(("Card",), whose).node()
        return ((STATIC, static({"ModifyCost": change}, spells, [], None)),)

    spells = (KINDS_OF_SPELLS, "spells", _WHOSE_SPELLS)
    return say(*spells, "cost", GENERIC_MANA, _MORE_OR_LESS, "to cast").map(nodes)


_BEHIND_A_CONDITION = (_of_an_object, _activates_as_though, _cast_for_another_cost)
#: An arm reads a whole line, but for its full stop.
ARMS: tuple[Callable[[ParseContext], comb.Parser[Nodes]], ...] = (
    _opponents_cannot,
    _of_an_object,
    _as_long_as,
    _activates_as_though,
    _cast_for_another_cost,
    _cast_by_its_keyword,
    _any_mana_for,
    _costs_otherwise,
)
