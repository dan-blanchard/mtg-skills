"""WHO ANSWERS FOR AN EFFECT (ADR-0070's amendment "silent clauses"; G553): a line is
READ only where EVERY effect its tree types is answered for: by a link of a family the
one table names for that kind (sized, or unsized with its word), by a link that FOLDS
it into its own number (``families.Family.folds``, from the link's own facts), by the
card's own ability that spends it (a counter on itself, energy), or because it is a
step of its line and no effect of its own. An effect nobody answers for is SILENT: the
line stays counted or learned, and it is OPEN on the meter
(``ability_classes.Ability.silent``).

The table is ``data/effect_events.json``: its ``in`` kinds are the events family's own
(answered by a link of that name alone), its ``answers`` block says of every other kind
who answers for it and how it is said. A kind in neither is itself a finding
(:data:`NO_ROW`). Facts only: no card's name, no clause's words.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.links.effect_events import (
    GENERIC,
    SPELL_RETURNED,
    THEIR_SEARCH,
    cast_rider,
    change_name,
    event_name,
    own_changes,
    table,
)
from mtg_utils._card_ir.crosswalk.core import iter_nested_granted_effect_concepts
from mtg_utils._card_ir.crosswalk.reads import counter_keyword, list_field, tag_of
from mtg_utils._card_ir.mirror.runtime import MISSING

if TYPE_CHECKING:
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit

_SELF = "SelfRef"
#: The Equipment or Aura that hands a creature the ability ("sacrifice <this>").
_HANDED_BY = "GrantingObject"
_MOVES = frozenset({"ChangeZone", "ChangeZoneAll"})
_COUNTERS = frozenset({"PutCounter", "PutCounterAll"})
_SIZES = frozenset({"P1P1", "M1M1"})
#: A keyword counter (CR 122.1b): the number that reads THAT keyword says so
#: (``families.Family.folds``), never the +1/+1 counter put on beside it.
KEYWORD_PUT = "PutCounter/keyword"
#: Cards an earlier step of the same line looked at, found or moved.
_TRACKED = "TrackedSet"
#: The hand-outs whose text types effects of its own: those answer for themselves.
_HANDED = frozenset({"GrantTrigger", "GrantAbility", "GrantStaticAbility"})
EMBLEM = "CreateEmblem"
EVENTS = "effect_events"
#: What the table answers with where the card's own other ability must spend it.
SPENT = "spent"
#: The words of a kind the table does not hold: a finding.
NO_ROW = "a kind of effect no row of the table names"
#: A clause phase left out of a line a number counts.
NO_QUANTITY = "a count the parser could not read"
NO_CONDITION = "a condition the parser could not read"
#: The word of a link an opponent may choose in place of the line's counted half
#: ("target opponent may have you ... If they don't, ..."): it answers for nothing.
THEIR_CHOICE = "an opponent chooses between it and the line's other half: unread"
#: A creature token whose size nobody reads, the words of its "token body" link: the
#: count of tokens alone does not answer for it (G592 (2): the refit reads the points
#: in place of the count, G587).
NO_SIZE = "a token whose size no count of the board gives: unread"
UNREAD_TOKENS = (NO_SIZE,)
TOKEN_BODY = "token body"
#: The second half of an effect that does two things (an explore's or a connive's
#: counter beside its card): a row of the table of its own, answered for by itself.
COUNTER_HALF = "/counter"
#: "... and that spell can't be countered", "if that mana is spent on a creature
#: spell, it gains haste": what a line's mana gives the spell it pays for (phase's
#: ``grants``), a second effect beside the mana itself.
MANA_RIDER = "Mana/grants"
#: A creature that enters as a copy (CR 707.5): the leave family's own copies.
COPY_AS_IT_ENTERS = "BecomeCopy/enters"


#: A permanent made a creature with no size said (a Vehicle's printed one).
WAKES = "GenericEffect/AddType/creature"
_SIZED_BY = frozenset(
    {
        "SetPower",
        "SetToughness",
        "SetDynamicPower",
        "SetDynamicToughness",
        "SetPowerDynamic",
        "AddPower",
        "AddToughness",
        "AddDynamicPower",
        "AddDynamicToughness",
    }
)
#: The end of a spell cast by the line itself, a step of it.
CAST_ENDS = "ExileResolvingSpellInsteadOfGraveyard"
_TOKENS = frozenset({"Token", "CopyTokenOf"})
_CITES = re.compile(r"\s*\((?:CR|G\d|digital)[^)]*\)")


def _name(unit: AbilityUnit, node: object) -> str:
    """The effect's name in the table: the events family's, a zone move by where it
    goes, a counter by what it does, a card put back into a library by whose."""
    tag = tag_of(node) or ""
    target = tag_of(getattr(node, "target", None)) or ""
    if tag in _MOVES:
        to = str(getattr(node, "destination", None) or "")
        if to == "Battlefield" and target == "Any" and _found_by_them(unit, node):
            return THEIR_SEARCH  # the land they find, put where they find it
        if to == "Exile" and _ends_a_cast(unit, node):
            return CAST_ENDS
        own = target == _SELF and to != "Battlefield"
        own = own or (to == "Exile" and _own_card_that_died(unit, node))
        return "ChangeZone/self" if own else f"ChangeZone/{to}"
    if tag in _COUNTERS:
        kind = str(getattr(node, "counter_type", None) or "")
        if kind in _SIZES:
            return "PutCounter/size"
        name = event_name(unit, node)
        if name in table()["in"]:
            return name
        if kind in ("stun", "shield"):
            return f"PutCounter/{kind}"
        if counter_keyword(kind):
            return KEYWORD_PUT
        return "PutCounter/own" if target == _SELF else "PutCounter/other"
    if tag == "BecomeCopy" and unit.origin == "replacement":
        return COPY_AS_IT_ENTERS
    if tag == "Bounce" and event_name(unit, node) == SPELL_RETURNED:
        return SPELL_RETURNED
    if tag == "Sacrifice" and target in (_SELF, _HANDED_BY):
        return f"{tag}/self"  # what the line spends of its own card
    if tag == "RevealHand" and target == "Controller":
        return f"{tag}/yours"  # a card of your own hand shown: no effect
    if tag == "GrantCastingPermission" and (
        tag_of(getattr(node, "grantee", None)) == "ObjectOwner"
    ):
        return f"{tag}/owner"
    if tag == "PutAtLibraryPosition" and (
        target == _SELF or target.startswith(_TRACKED)
    ):
        return f"{tag}/rest"
    return event_name(unit, node)


def _own_card_that_died(unit: AbilityUnit, node: object) -> bool:
    """Whether what an exile takes is the card itself, just died ("When this creature
    dies, exile it and create ...", "... you may exile it. If you do, return this card
    ..."): a step of the line, whose other effect is read."""
    return tag_of(getattr(node, "target", None)) == "TriggeringSource" and any(
        tag_of(getattr(one, "valid_card", None)) == _SELF
        and str(getattr(one, "origin", "")) == "Battlefield"
        and str(getattr(one, "destination", "")) == "Graveyard"
        for one in (unit.node,)
    )


def _ends_a_cast(unit: AbilityUnit, node: object) -> bool:
    """Whether an exile is what becomes of a spell the same line lets you cast ("If a
    spell cast this way would be put into a graveyard, exile it instead"): the
    instruction right after the cast, on the same card, from no zone of its own."""
    nodes = [c.node for c in unit.effects]
    at = next((i for i, one in enumerate(nodes) if one is node), 0)
    return (
        at > 0
        and tag_of(nodes[at - 1]) == "CastFromZone"
        and tag_of(getattr(node, "target", None)) == "ParentTarget"
        and getattr(node, "origin", None) in (None, MISSING)
    )


def _found_by_them(unit: AbilityUnit, node: object) -> bool:
    """Whether a card put onto the battlefield from a library is the one another
    player's search of the same line found."""
    return str(getattr(node, "origin", "")) == "Library" and any(
        event_name(unit, c.node) == THEIR_SEARCH for c in unit.effects
    )


def _wakes(unit: AbilityUnit) -> frozenset[int]:
    """The changes that make a permanent a creature and say no size: nothing else of
    the line stands for the creature it is then, so a body must answer for it."""
    out: set[int] = set()
    for node in unit.iter_typed():
        mods = list_field(node, "modifications")
        if {str(tag_of(mod)) for mod in mods} & _SIZED_BY:
            continue
        out |= {
            id(mod)
            for mod in mods
            if tag_of(mod) == "AddType"
            and getattr(mod, "core_type", None) == "Creature"
        }
    return frozenset(out)


def _change(unit: AbilityUnit, change: object) -> str:
    """One change of a static handed out, by its name in the table: an extra land play
    is the mana family's own kind, a creature made with no size a body's."""
    if id(change) in _wakes(unit):
        return WAKES
    mode = getattr(change, "mode", None)
    if str(getattr(mode, "key", mode)) == "MayPlayAdditionalLand":
        return "AdditionalLandDrop"
    return change_name(unit, change)


def typed(unit: AbilityUnit) -> tuple[str, ...]:
    """Every effect ``unit`` types, by its name, once a kind: its instructions, what a
    static of it changes, and the effects of the text it hands out (a granted ability,
    a token's own, an emblem's)."""
    handed = [
        _name(unit, c.node) for c in iter_nested_granted_effect_concepts(unit.node)
    ]
    out = [
        _name(unit, c.node)
        for c in unit.effects
        if tag_of(c.node) != GENERIC
        and not (handed and tag_of(c.node) == EMBLEM)
        and not cast_rider(unit, c.node)
    ]
    own = own_changes(unit)
    out += [
        _change(unit, c.node)
        for c in unit.statics
        if (mod := tag_of(c.node))
        and not (handed and mod in _HANDED)
        and id(c.node) not in own
    ]
    every = [name for name in (*out, *handed) if name]
    if any(tag_of(n) == "Mana" and list_field(n, "grants") for n in unit.iter_typed()):
        every.append(MANA_RIDER)
    rows = table()["answers"]
    every += [half for name in every if (half := name + COUNTER_HALF) in rows]
    return tuple(dict.fromkeys(every))


def _row(name: str) -> Mapping[str, Any] | None:
    rows = table()["answers"]
    return rows.get(name) or rows.get(name.partition("/")[0])


def said(name: str) -> str:
    """The effect ``name`` in plain words."""
    if name in (NO_QUANTITY, NO_CONDITION, *UNREAD_TOKENS):
        return name
    own = table()["in"].get(name)
    if own is not None:
        return _CITES.sub("", own)
    row = _row(name)
    return row["said"] if row else f"{NO_ROW}: {name}"


def _answered(name: str, links: Sequence[Mapping[str, Any]], *, spent: bool) -> bool:
    if any(
        name in lk.get("folds", ())
        or (
            lk["family"] == EVENTS
            and lk["verb"] == name
            # beside a counted effect only a figure answers: a word leaves it open
            and (not lk.get("alongside") or lk["state"] == "sized")
        )
        for lk in links
    ):
        return True
    links = [lk for lk in links if lk.get("why") != THEIR_CHOICE]
    row = table()["answers"].get(name)
    if row is None and name in table()["in"]:
        return False  # the events family's own, and no link of that name
    row = row or _row(name)
    if row is None:
        return False
    if not row["by"]:  # a step of its line
        return True
    return any(
        spent
        if by == SPENT
        else any(
            lk["family"] == by.partition(":")[0]
            and by.partition(":")[2] in ("", lk["verb"])
            for lk in links
        )
        for by in row["by"]
    )


def unanswered(
    names: Iterable[str], links: Sequence[Mapping[str, Any]], *, spent: bool = False
) -> tuple[str, ...]:
    """The effects of ``names`` nobody answers for, of a line with the link rows
    ``links`` (``families.LINK``); ``spent``: another ability of the card spends the
    counters or the energy it makes. A creature token whose size the "token body"
    family gives a word and no link of it points is that word, whoever counts
    it."""
    bodies = [lk for lk in links if lk["family"] == TOKEN_BODY]
    sized = any(lk["state"] == "sized" for lk in bodies)
    why = next((lk["why"] for lk in bodies if lk["why"] in UNREAD_TOKENS), "")
    out = (
        why
        if why and not sized and n in _TOKENS
        else None
        if _answered(n, links, spent=spent)
        else n
        for n in names
    )
    return tuple(dict.fromkeys(filter(None, out)))


def _step(name: str) -> bool:
    if name not in table()["answers"] and name in table()["in"]:
        return False  # the events family's own
    row = _row(name)
    return row is not None and not row["by"]


def beside_learned(
    names: Iterable[str],
    out: tuple[str, ...],
    *,
    reads: set[str],
    hands_out: bool,
) -> tuple[str, ...]:
    """``out`` less what a line's learned kind is made of: a learned line's worth is
    learned whole, so only a SECOND effect beside its own is silent (G568). ``reads``:
    the effects its kinds are made of. ``hands_out``: a kind that is a text handed out,
    made of that text's effect where the line types one effect alone; of two, the
    parser does not say which is the line's, and each stays."""
    if hands_out and len([n for n in names if not _step(n)]) == 1:
        return ()
    return tuple(n for n in out if n not in reads)


__all__ = [
    "KEYWORD_PUT",
    "MANA_RIDER",
    "NO_CONDITION",
    "NO_QUANTITY",
    "NO_ROW",
    "NO_SIZE",
    "SPENT",
    "THEIR_CHOICE",
    "TOKEN_BODY",
    "UNREAD_TOKENS",
    "WAKES",
    "beside_learned",
    "said",
    "typed",
    "unanswered",
]
