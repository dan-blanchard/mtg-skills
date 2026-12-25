"""THE WAITS: what a card's trigger waits for that another card of the deck can make
happen (ADR-0073's amendment "the payoff waits: casts"; the owner's decisions 103 to
106 of 2026-12-20). A wait is a fact record, never a verdict and never a number: the
number built on it is plan value (``links.plan_value``).

Slice 1 builds the CAST waits: a trigger on a spell being cast ("Whenever you cast an
instant or sorcery spell"; phase's ``SpellCast``, ``reads.trigger_def_event``'s
``cast_spell``) and a printed prowess (CR 702.108a: "Whenever you cast a noncreature
spell, this creature gets +1/+1 until end of turn"). Its supply is a card's own cast:
:class:`CastSupply`, the types of the spell a card is cast as.

Slice 2 (the amendment "the payoff waits: deaths") wraps the DEATH and LEAVE waits:
each ``deaths.DeathWait`` of a trigger unit (``deaths.unit_death_waits`` /
``unit_leave_waits``, unchanged) is carried whole on :attr:`WaitLink.death`, and
``deaths.feeds`` stays the one reading of which link feeds it (:func:`feeds_death`).
Its supply is a card's leave links (``deaths.card_leave_links``).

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
* CR 700.4: "dies" means "is put into a graveyard from the battlefield"; CR 603.6c:
  a leaves-the-battlefield ability triggers when a permanent moves from the
  battlefield to another zone; CR 603.10a: such a trigger (and one on a sacrifice)
  looks back in time, so a creature dying at the same time as the watcher still
  sets it off; CR 111.7: a token that changes zones sets its triggers off before
  it ceases to exist, so a token's death is a death; CR 701.21a: a sacrifice is
  its controller's own act, never a destruction.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links.boosts import PROWESS
from mtg_utils._analysis.links.creature_body import _front_tree
from mtg_utils._analysis.links.deaths import (
    SACRIFICE_EVENTS,
    DeathLink,
    DeathWait,
    _condition_blockers,
    _wait_narrowing,
    feeds,
    unit_death_waits,
    unit_leave_waits,
)
from mtg_utils._analysis.links.impact import printed_value
from mtg_utils._card_ir.crosswalk.cost_text import mana_value_of_cost
from mtg_utils._card_ir.crosswalk.reads import (
    cast_trigger_origin,
    filter_core_types,
    filter_inzone_zones,
    filter_owned_controller,
    filter_subtypes,
    list_field,
    memo_on,
    normalised_keyword_name,
    tag_of,
    trigger_caster_scope,
    trigger_constraint_n,
    trigger_constraint_tag,
    trigger_def_event,
    trigger_watched,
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
#: The death and leave events (``deaths.DeathWait.event``), the waits slice 2 wraps.
DEATH_EVENTS: tuple[str, ...] = ("dies", "leaves", *sorted(SACRIFICE_EVENTS))
#: The edict givers (``DeathLink.giver``) whose player the caster picks.
PICKED_GIVERS: tuple[str, ...] = ("target", "chosen")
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
    #: the wrapped death or leave wait (``deaths.unit_death_waits`` /
    #: ``unit_leave_waits``, unchanged: its ``another``, ``tokens``, ``by_self``);
    #: ``None`` for a cast wait
    death: DeathWait | None = None
    #: ``True`` when the trigger watches only the creature the card is attached to
    #: (``reads.trigger_watched``'s ``AttachedTo``: "Whenever equipped creature
    #: dies" — Skullclamp; CR 301.5a, 303.4b), or a cast wait only the casts of
    #: the player the card is attached to (the trigger's ``valid_target``
    #: ``AttachedTo``: "Whenever enchanted player casts", a Curse; CR 303.4)
    carrier: bool = False
    #: ``True`` when phase types the trigger ``batched`` ("Whenever one or more
    #: creatures you control die": one firing for the whole group, CR 603.2c, never
    #: one a creature)
    batched: bool = False
    #: ``True`` when the trigger carries an intervening "if" of its own
    #: (``deaths._condition_blockers``: CR 603.4, the ability checks the stated
    #: condition when the trigger event occurs), a fact the wait's reading keeps
    #: unread
    conditional: bool = False
    #: the owner the watched spell's filter names (``reads.filter_owned_controller``:
    #: ``Opponent`` for "a spell they don't own", CR 108.3); ``""`` for none
    owner: str = ""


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


def unit_cast_waits(
    tree: ConceptTree,
    index: int,
    unit: AbilityUnit,
    events: tuple[str, ...] = (CAST,),
) -> list[WaitLink]:
    """The cast wait of one trigger unit: a ``cast_spell`` trigger whose spell is
    not the card's own ("When you cast this spell" is its own cast, no wait). Empty
    for any other unit. ``events``: the trigger events read as a cast (the growth
    reading reads magecraft's too)."""
    if unit.origin != "trigger":
        return []
    trig = unit.node
    if trigger_def_event(trig) not in events:
        return []
    valid = getattr(trig, "valid_card", None)
    if tag_of(valid) == "SelfRef":
        return []
    origin = cast_trigger_origin(trig)
    # "a spell from your graveyard", said on the spell itself (Sevinne)
    zones = filter_inzone_zones(valid)
    origin = origin or (("Equals", zones[0]) if zones else None)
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
            # "Whenever enchanted player casts" (a Curse): the player the Aura is
            # attached to (CR 303.4), no caster scope of its own
            carrier=tag_of(getattr(trig, "valid_target", None)) == "AttachedTo",
            conditional=bool(_condition_blockers(unit)),
            owner=_spells_owner(valid),
        )
    ]


def _spells_owner(valid: object) -> str:
    """The owner a cast trigger asks its spell to have: phase's ``Owned`` (CR 108.3),
    and "a spell they don't own" (Gonti, Night Minister: the ``Not`` of one its caster
    owns) an opponent of theirs."""
    for prop in list_field(valid, "properties"):
        owned = getattr(prop, "prop", None) if tag_of(prop) == "Not" else None
        if (
            tag_of(owned) == "Owned"
            and getattr(owned, "controller", None) == "TriggeringPlayer"
        ):
            return "Opponent"
    return filter_owned_controller(valid) or ""


def unit_death_wait_links(
    tree: ConceptTree, index: int, unit: AbilityUnit
) -> list[WaitLink]:
    """The death and leave waits of one trigger unit, each ``deaths.DeathWait``
    wrapped whole (its side, types, subtypes and narrowing copied as the wait's
    facts), with the trigger's limit, zones and "you may" read as a cast wait's
    are. Empty for any other unit."""
    held = [*unit_death_waits(tree, unit), *unit_leave_waits(tree, unit)]
    if not held:
        return []
    trig = unit.node
    return [
        WaitLink(
            card=tree.name,
            unit=f"{tree.name}|{index}",
            event=death.event,
            whose=death.whose,
            types=death.types,
            subtypes=death.subtypes,
            narrowed=death.narrowed,
            limit=trigger_constraint_tag(trig) or "",
            nth=trigger_constraint_n(trig) or 0,
            zones=tuple(getattr(trig, "trigger_zones", None) or ()),
            optional=bool(getattr(trig, "optional", False)),
            death=death,
            carrier=tag_of(trigger_watched(trig)) == "AttachedTo",
            batched=bool(getattr(trig, "batched", False)),
            conditional=bool(_condition_blockers(unit)),
        )
        for death in held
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
    """Every wait of one tree: its trigger units' cast, death and leave waits and
    its printed prowess."""

    def build(t: ConceptTree) -> list[WaitLink]:
        out = [
            wait
            for index, unit in enumerate(t.units)
            for wait in (
                *unit_cast_waits(t, index, unit),
                *unit_death_wait_links(t, index, unit),
            )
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


def feeds_death(link: DeathLink, wait: WaitLink) -> bool:
    """Can ``link`` (a leave link of a card of the deck) set ``wait`` off?
    ``deaths.feeds`` on the wrapped wait, the one reading of who feeds what, less
    a link whose creature is a target its controller picks (``DeathLink.targeted``:
    a kill spell is read as aimed at the opponents' creatures, the removal
    number's own side, never as a death of yours it supplies) and a link whose
    player the caster picks (``DeathLink.giver`` ``target`` or ``chosen``: an edict
    aimed at one player, CR 115.1, is read as the opponent's, the same reading;
    ``each`` and ``opponents`` stay)."""
    return (
        wait.death is not None
        and not link.targeted
        and link.giver not in PICKED_GIVERS
        and feeds(link, wait.death)
    )


#: One feeding rule a wait family, by its event.
FEEDS: dict[str, Callable[[Any, WaitLink], bool]] = {
    CAST: feeds_cast,
    **dict.fromkeys(DEATH_EVENTS, feeds_death),
}
