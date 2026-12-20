"""THE WAITS: what a card's trigger waits for that another card of the deck can make
happen (ADR-0073's amendment "the payoff waits: casts"; the owner's decisions 103 to
106 of 2026-12-20). A wait is a fact record, never a verdict and never a number: the
number built on it is plan value (``links.plan_value``).

Slice 1 builds the CAST waits: a trigger on a spell being cast ("Whenever you cast an
instant or sorcery spell"; phase's ``SpellCast``, ``reads.trigger_def_event``'s
``cast_spell``) and a printed prowess (CR 702.108a: "Whenever you cast a noncreature
spell, this creature gets +1/+1 until end of turn"). Its supply is a card's own cast:
:class:`CastSupply`, the types of the spell a card is cast as.

The rules it reads (each from ``rules-lookup`` on the Comprehensive Rules of
2026-11-06):

* CR 601.2i: once the casting steps are completed the spell becomes cast; abilities
  that trigger when a spell is cast trigger at that time.
* CR 113.6: abilities of an object other than an instant or sorcery spell usually
  function only while it is on the battlefield, so a permanent's cast trigger never
  sees its own cast (the plan value skips a payoff copy's own cast, and no other
  copy's; :func:`feeds_cast` is the kind rule alone); a wait that works from
  another zone is kept with its ``zones``.
* CR 712.8: a double-faced spell is cast with its front face up by default: the
  supply reads the front face.
* CR 109.5: "you" in a triggered ability is the controller of its object: "whenever
  you cast" is fed by the deck's own casts alone.
* CR 707.10: a copy of a spell isn't cast (phase's ``SpellCastOrCopy`` is another
  event, not read here).
* CR 116.2a: playing a land is a special action, not a cast: a land face supplies
  nothing.
* CR 601.2: to cast a spell is to take it from where it is (usually the hand); a
  cast from a graveyard (CR 702.34a, flashback) or the command zone (CR 903.8) is a
  cast.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links.boosts import PROWESS
from mtg_utils._analysis.links.creature_body import _front_tree
from mtg_utils._analysis.links.deaths import _wait_narrowing
from mtg_utils._analysis.links.impact import printed_value
from mtg_utils._card_ir.crosswalk.cost_text import mana_value_of_cost
from mtg_utils._card_ir.crosswalk.reads import (
    cast_trigger_origin,
    filter_core_types,
    filter_subtypes,
    memo_on,
    normalised_keyword_name,
    tag_of,
    trigger_caster_scope,
    trigger_constraint_n,
    trigger_constraint_tag,
    trigger_def_event,
)
from mtg_utils._card_ir.trees import phase_face_names, trees_for

if TYPE_CHECKING:
    from collections.abc import Callable

    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

#: The cast event, as ``reads.trigger_def_event`` spells phase's ``SpellCast``.
CAST = "cast_spell"
#: The zone a permanent's triggered ability works from (CR 113.6).
BATTLEFIELD = "Battlefield"
#: A narrowing token that says what the spell is NOT ("noncreature": ``Non:Creature``,
#: ``deaths._narrowing``'s spelling), the one kind of token :func:`feeds_cast` reads.
NON = "Non"
#: Prowess's spell filter (CR 702.108a: "a noncreature spell").
PROWESS_NARROWED = (f"{NON}:Creature",)
#: A trigger's caster scope (``reads.trigger_caster_scope``) as a wait's side: "you"
#: is the deck's own casts (CR 109.5), "opponents" theirs; none or "each" any player's.
_WHOSE: dict[str | None, str] = {"you": "yours", "opponents": "theirs"}


@dataclass(frozen=True)
class WaitLink:
    """One trigger of a card that waits for an event another card of the deck can
    make happen, as facts read from the typed tree."""

    #: the card's (face's) name
    card: str
    #: the unit key ``<face>|<index>`` (the coverage row's unit), or
    #: ``<face>|kw:<keyword>`` for a printed prowess (its keyword row)
    unit: str
    #: ``reads.trigger_def_event``'s spelling (``cast_spell``)
    event: str
    #: who does it: ``yours`` / ``theirs`` / ``any`` (``reads.trigger_caster_scope``)
    whose: str
    #: the core types the spell has to have one of (``reads.filter_core_types`` on
    #: the trigger's ``valid_card``); empty: any spell
    types: tuple[str, ...] = ()
    #: the subtypes the spell has to have one of (``reads.filter_subtypes``)
    subtypes: tuple[str, ...] = ()
    #: what else the spell has to be, as narrowing tokens (``deaths._wait_narrowing``:
    #: ``Non:Creature`` for "noncreature", ``HasColor:Red``, ``Cmc:GE:4`` ...)
    narrowed: tuple[str, ...] = ()
    #: the tag of phase's typed ``constraint`` on the trigger
    #: (``reads.trigger_constraint_tag``: ``OncePerTurn``, ``NthSpellThisTurn`` ...);
    #: ``""`` for none
    limit: str = ""
    #: the constraint's ``n`` (``reads.trigger_constraint_n``: 2 for "your second
    #: spell each turn"); 0 for none
    nth: int = 0
    #: the zone the spell has to be cast from, ``<comparator>:<zone>``
    #: (``reads.cast_trigger_origin``: "from exile" ``Equals:Exile``); ``""`` for none
    origin: str = ""
    #: the zones the trigger works from (the trigger's ``trigger_zones``; empty where
    #: phase names none: a permanent's then work on the battlefield, CR 113.6)
    zones: tuple[str, ...] = ()
    #: "you may" (phase's typed ``optional`` flag)
    optional: bool = False


@dataclass(frozen=True)
class CastSupply:
    """What a card supplies to the cast waits: the spell it is cast as, by its front
    face (a land face supplies nothing: CR 116.2a)."""

    card: str
    #: the front face's core types (``ConceptTree.card_types``)
    types: tuple[str, ...]
    #: the front face's subtypes (``ConceptTree.card_subtypes``)
    subtypes: tuple[str, ...]
    #: the mana it is cast for (``impact.printed_value``)
    mana_value: float


def unit_cast_waits(tree: ConceptTree, index: int, unit: AbilityUnit) -> list[WaitLink]:
    """The cast wait of one trigger unit: a ``cast_spell`` trigger whose spell is
    not the card's own ("When you cast this spell" is its own cast, no wait). Empty
    for any other unit."""
    if unit.origin != "trigger":
        return []
    trig = unit.node
    if trigger_def_event(trig) != CAST:
        return []
    valid = getattr(trig, "valid_card", None)
    if tag_of(valid) == "SelfRef":
        return []
    origin = cast_trigger_origin(trig)
    return [
        WaitLink(
            card=tree.name,
            unit=f"{tree.name}|{index}",
            event=CAST,
            whose=_WHOSE.get(trigger_caster_scope(trig), "any"),
            types=filter_core_types(valid),
            subtypes=filter_subtypes(valid),
            narrowed=_wait_narrowing(valid),
            limit=trigger_constraint_tag(trig) or "",
            nth=trigger_constraint_n(trig) or 0,
            origin=":".join(origin) if origin else "",
            zones=tuple(getattr(trig, "trigger_zones", None) or ()),
            optional=bool(getattr(trig, "optional", False)),
        )
    ]


def _prowess_waits(tree: ConceptTree) -> list[WaitLink]:
    """A printed prowess's wait, keyed on its keyword row (CR 702.108a)."""
    return [
        WaitLink(
            card=tree.name,
            unit=f"{tree.name}|kw:{kw}",
            event=CAST,
            whose="yours",
            narrowed=PROWESS_NARROWED,
            zones=(BATTLEFIELD,),
        )
        for kw in dict.fromkeys(tree.card_keywords)
        if normalised_keyword_name(kw) == normalised_keyword_name(PROWESS)
    ]


def wait_links(tree: ConceptTree) -> list[WaitLink]:
    """Every cast wait of one tree: its trigger units' and its printed prowess."""

    def build(t: ConceptTree) -> list[WaitLink]:
        out = [
            wait
            for index, unit in enumerate(t.units)
            for wait in unit_cast_waits(t, index, unit)
        ]
        return out + _prowess_waits(t)

    return memo_on(tree, "_xw_wait_links", build)


@card_read("wait_links")
def card_wait_links(card: dict) -> tuple[WaitLink, ...]:
    """:func:`wait_links` over the card's own faces (a token's tree the card makes
    is no face of it: its waits are the token's)."""
    faces = phase_face_names(str(card.get("oracle_id") or ""))
    return tuple(
        wait
        for i, tree in enumerate(trees_for(dict(card)))
        if tree.name.lower() in faces or (not faces and not i)
        for wait in wait_links(tree)
    )


def card_cast_supply(card: dict) -> CastSupply | None:
    """The spell ``card`` is cast as: its FRONT face (the first face's name, read by
    ``creature_body._front_tree``, never the first tree: CR 712.8, a double-faced
    spell is cast with its front face up); its mana value that face's printed cost
    where the record gives one; ``None`` for a land front or no front tree."""
    front = _front_tree(dict(card))
    if front is None or "Land" in front.card_types:
        return None
    faces = card.get("card_faces") or ()
    cost = str(faces[0].get("mana_cost") or "") if faces else ""
    value = mana_value_of_cost(cost)
    return CastSupply(
        card=front.name,
        types=tuple(front.card_types),
        subtypes=tuple(front.card_subtypes),
        mana_value=(
            printed_value({"cmc": value, "mana_cost": cost})
            if value is not None
            else printed_value(card)
        ),
    )


def reads_kind(wait: WaitLink) -> bool:
    """Whether :func:`feeds_cast` reads every fact of the spell ``wait`` watches:
    each narrowing token a "non-" token, no cast zone named."""
    return not wait.origin and all(
        token.partition(":")[0] == NON for token in wait.narrowed
    )


def feeds_cast(supply: CastSupply, wait: WaitLink) -> bool:
    """Can casting ``supply``'s card set ``wait`` off? The deck casts its own spells,
    so a wait on the opponents' casts is never fed (CR 109.5); the spell has one of
    the types and subtypes the wait names and none it excludes. A narrowing token
    :func:`reads_kind` does not read feeds nothing."""
    if wait.event != CAST or wait.whose == "theirs":
        return False
    if not reads_kind(wait):
        return False
    if wait.types and not set(wait.types) & set(supply.types):
        return False
    if wait.subtypes and not set(wait.subtypes) & set(supply.subtypes):
        return False
    excluded = {token.partition(":")[-1] for token in wait.narrowed}
    return not excluded & {*supply.types, *supply.subtypes}


#: One feeding rule a wait family, by its event (slice 2 adds the deaths).
FEEDS: dict[str, Callable[[CastSupply, WaitLink], bool]] = {CAST: feeds_cast}
