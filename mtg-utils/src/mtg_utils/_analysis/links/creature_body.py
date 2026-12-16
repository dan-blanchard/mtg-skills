"""The body of a printed creature card: the facts its presence is read from
(ADR-0070's amendment "the body presence of a creature card"; the design
``drafts/design-body-slices.md`` section 3), by structure off the card's front
face (CR 712.8a: a transforming card has only its front face's characteristics
until it turns over), through existing reads: whether that face is a creature
(``ConceptTree.is_type``), a Vehicle (its subtype), its printed power and
toughness as integers (``ConceptTree.power`` / ``toughness``: ``None`` for a
``*`` or X size), and flying and reach among its printed keywords
(``ConceptTree.card_keywords``, compared by ``reads.normalised_keyword_name``).
A star or X size, a printed toughness of 0 (the counters family's), a Vehicle
(slice 7: its rent times the share of its own turns it is crewed), a front
face that is no creature (slice 7) and a DRAWBACK BODY have no presence, and
say why (:attr:`CreatureBody.unread`). A drawback body (the owner's decision of
2026-12-15, "Unread until its drawback is read") is one whose own text, by
structure: sacrifices it (a leave link of its own front face, ``whose``
``self``, by the sacrifice route, an effect its own trigger, delayed trigger,
replacement or static makes and no option of its controller's: an enters or
upkeep sacrifice, "unless you pay", cumulative upkeep's and echo's, CR 702.24a,
702.30a, champion's, 702.72a; never an activation cost, a sacrifice only on a
cast its controller chooses, evoke's or blitz's, CR 702.74a, 702.152a);
shrinks it (a leave link of the toughness route on itself, or a static negative
power or toughness change on itself, ``reads.own_static_handicaps``); takes its
own creature type (a static ``RemoveType`` of ``Creature`` on itself: "As long as
…, this isn't a creature"; not under a condition its controller meets by choice,
reconfigure's attachment or impending's cast, ``OwnHandicap.chosen``); or
keeps it from attacking (a combat restriction static on itself, unconditional
or under a condition, CR 508.1c, 509.1b, but a restriction on one player it
can't attack). Fix round 2 (the owner's decision of
2026-12-15, "Keep its value, marked"): a creature that can only not block keeps
its presence, marked (:attr:`CreatureBody.cant_block`; unleash's restriction,
CR 702.98a, is one); the -1/-1 counters it enters with are its size, not a
drawback (:attr:`CreatureBody.counters`; a number the tree does not fix, or as
many as its toughness: unread, ``size``). Defender is a measured keyword
(slice 2), not a drawback here. Facts, never a verdict; the number is
``links.body_presence``. A made token's body is not read here (slice 5: the
token count's ``BodyLink``)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links.deaths import DeathLink, leave_links, needs_its_attack
from mtg_utils._analysis.links.supplies import entering_counters
from mtg_utils._card_ir.crosswalk.reads import (
    ENTERS_EVENTS,
    UPKEEP_COST_KEYWORDS,
    OwnHandicap,
    enters_tapped_itself,
    lets_itself_attack,
    normalised_keyword_name,
    own_static_handicaps,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._card_ir.crosswalk import ConceptTree

#: The printed keywords that choose a kind (the measurement's evasion classes).
_FLYING = "flying"
_REACH = "reach"
#: Phase's -1/-1 counter kind (CR 122.1).
_MINUS_COUNTER = "M1M1"
#: The combat restriction that holds back only its blocking.
_CANT_BLOCK = "CantBlock"


@dataclass(frozen=True)
class CreatureBody:
    """A printed creature card's body facts, by structure. ``unread`` names why
    a creature card has no presence here (``""`` when it has one); ``creature``
    is False for a card whose front face is no creature (no body)."""

    creature: bool = False
    vehicle: bool = False
    power: int | None = None
    toughness: int | None = None
    flying: bool = False
    reach: bool = False
    unread: str = ""
    #: The -1/-1 counters it enters with by its own replacement (CR 614.1c:
    #: "This creature enters with two -1/-1 counters on it"): its body is its
    #: printed size less them.
    counters: int = 0
    #: It can't block, and nothing else holds its combat back (a "can't block"
    #: alone: the owner's decision of 2026-12-15, "Keep its value, marked"):
    #: it keeps its presence, its blocking loss unread.
    cant_block: bool = False
    #: Its front face's printed keywords, folded
    #: (``reads.normalised_keyword_name``): the body slices read the measured
    #: ones (``links.body_presence``).
    keywords: frozenset[str] = frozenset()
    #: Whether and how its own text lets it attack though it has defender
    #: (``reads.lets_itself_attack``): ``always`` (no condition, no cost),
    #: ``conditionally`` (a condition, a cost or an event: Novice Knight,
    #: Wall of Wonder), ``""`` (none).
    attacks_with_defender: str = ""
    #: It enters the battlefield tapped whatever else holds
    #: (``reads.enters_tapped_itself``): it cannot attack on its arrival turn
    #: (CR 508.1a: the chosen attackers must be untapped).
    enters_tapped: bool = False
    #: Every drawback its own text puts on its body (:func:`own_drawbacks`, in
    #: :data:`DRAWBACKS`' order; the first is :attr:`unread`'s word): a body
    #: whose only one is that it sacrifices itself still makes its arrival-turn
    #: attack (body slice 4's fix round, the coordinator's G190).
    drawbacks: tuple[str, ...] = ()
    #: When each sacrifice of itself its own text forces comes
    #: (:func:`own_sacrifice_moments`): ``enters`` (its own enters trigger,
    #: champion's among them), ``attack`` (a trigger only its own attack or
    #: block sets off), else ``later``; body slice 4b reads the first two as
    #: no "attack first, then the sacrifice".
    sacrificed_when: tuple[str, ...] = ()

    @property
    def size(self) -> int | None:
        """Printed power plus toughness less the -1/-1 counters it enters
        with, ``None`` where either is unread."""
        if self.power is None or self.toughness is None:
            return None
        # each -1/-1 counter takes one from each (CR 122.1a)
        return (self.power - self.counters) + (self.toughness - self.counters)


#: Why a card has no presence: its front face is no creature (no body).
NOT_A_CREATURE = "not a creature"
#: A front face that is no creature but a Vehicle (slice 7: crewed turns).
VEHICLE = "vehicle"
#: A ``*`` or X power or toughness (no characteristic-defining amount read).
STAR_SIZE = "star or X size"
#: A printed toughness of 0 (the counters family's).
TOUGHNESS_ZERO = "toughness 0"
#: No phase tree for the card.
NO_TREES = "no trees"
#: A drawback body: its own text sacrifices it.
SACRIFICES_ITSELF = "sacrifices itself"
#: A drawback body: its own text lowers its power or toughness.
SHRINKS_ITSELF = "shrinks itself"
#: A drawback body: its own text keeps it from attacking ("can't attack", or
#: "can't attack or block", each with or without a condition).
CANT_ATTACK = "can't attack"
#: A drawback body: a static of its own takes its creature type ("As long as
#: …, this isn't a creature").
LOSES_CREATURE_TYPE = "not a creature"
#: The drawback reasons, in the order a card is tested for them.
DRAWBACKS = (SACRIFICES_ITSELF, SHRINKS_ITSELF, LOSES_CREATURE_TYPE, CANT_ATTACK)
#: A body whose size its own text leaves unknown: -1/-1 counters it enters
#: with in a number the tree does not fix, or as many as its toughness.
SIZE = "size"

#: The deliveries of an instruction the card's own text forces on its body:
#: its triggers (``triggered:<event>``), a delayed trigger, a replacement as it
#: enters, a static. Not an activation (its controller's choice to use) and
#: not an ability it hands another object (``granted:…``).
_FORCED_DELIVERIES = ("delayed", "replacement", "static")
_TRIGGERED = "triggered:"


def _front_tree(card: dict) -> ConceptTree | None:
    """The tree of the card's front face (its first face's name), or its one
    tree when the record has no faces."""
    trees = trees_for(card)
    if not trees:
        return None
    faces = card.get("card_faces") or ()
    if not faces:
        return trees[0]
    front = str(faces[0].get("name") or "").strip().casefold()
    return next((t for t in trees if t.name.strip().casefold() == front), None)


@card_read("creature_body")
def card_body(card: dict) -> CreatureBody:
    """The printed body of ``card``'s front face (:class:`CreatureBody`)."""
    tree = _front_tree(card)
    if tree is None:
        return CreatureBody(unread=NO_TREES)
    vehicle = "Vehicle" in tree.card_subtypes
    if not tree.is_type("Creature"):
        return CreatureBody(
            vehicle=vehicle, unread=VEHICLE if vehicle else NOT_A_CREATURE
        )
    keywords = {normalised_keyword_name(k) for k in tree.card_keywords}
    body = CreatureBody(
        creature=True,
        vehicle=vehicle,
        power=tree.power,
        toughness=tree.toughness,
        flying=_FLYING in keywords,
        reach=_REACH in keywords,
        keywords=frozenset(keywords),
        attacks_with_defender=lets_itself_attack(tree),
        enters_tapped=enters_tapped_itself(tree),
    )
    if body.size is None:
        return replace(body, unread=STAR_SIZE)
    if body.toughness == 0:
        return replace(body, unread=TOUGHNESS_ZERO)
    counters = entering_counters(tree, _MINUS_COUNTER) or 0
    if counters < 0 or counters >= (body.toughness or 0):
        return replace(body, unread=SIZE)
    body = replace(body, counters=counters, cant_block=_blocks_never(tree))
    drawbacks = own_drawbacks(tree)
    if drawbacks:
        return replace(
            body,
            unread=drawbacks[0],
            drawbacks=drawbacks,
            sacrificed_when=own_sacrifice_moments(tree),
        )
    return body


def _held_back(tree: ConceptTree) -> tuple[OwnHandicap, ...]:
    """The combat restrictions on itself that hold its body back: every one
    but a restriction on one player it can't attack ("can't attack its owner":
    it still attacks the others)."""
    return tuple(
        h for h in own_static_handicaps(tree) if h.kind == "combat" and not h.defended
    )


def _blocks_never(tree: ConceptTree) -> bool:
    """Whether its only combat restriction on itself is "can't block" (with or
    without a condition: unleash's, CR 702.98a, is one)."""
    held = _held_back(tree)
    return bool(held) and all(h.mode == _CANT_BLOCK for h in held)


def _forced_on_itself(tree: ConceptTree, link: DeathLink) -> bool:
    """Whether ``link`` is an instruction the card's own text forces on its own
    body: ``whose`` ``self``, an effect or static (never a cost), delivered by
    its own trigger, delayed trigger, replacement or static, no option of its
    controller's (the trigger's own "you may"), and no condition its controller
    meets by their own choice (``DeathLink.own_condition``: evoke's "if its
    evoke cost was paid") nor a keyword of a cast its controller chooses
    (blitz: one of the card's alternative costs, ``card_alt_costs``)."""
    # a cost is never forced: on the whole bulk every own-card cost is an
    # activation's or a granted one, both left out by their delivery below
    if link.whose != "self" or link.own_condition:
        return False
    if not (
        link.delivery.startswith(_TRIGGERED) or link.delivery in _FORCED_DELIVERIES
    ):
        return False
    units = tree.units
    if 0 <= link.unit_index < len(units) and (
        getattr(units[link.unit_index].node, "optional", False) is True
    ):
        return False
    cast_ways = {normalised_keyword_name(alt.kind) for alt in tree.card_alt_costs}
    return normalised_keyword_name(link.verb) not in cast_ways


def _entering_put(link: DeathLink) -> bool:
    """Whether a shrink link is the -1/-1 counters the card enters with (its
    replacement's ``PutCounter``): its size, read by :func:`card_body`, not a
    drawback."""
    return link.delivery == "replacement" and link.verb == "PutCounter"


#: When a forced sacrifice of itself comes (``CreatureBody.sacrificed_when``).
SACRIFICED_AS_IT_ENTERS = "enters"
SACRIFICED_ON_ITS_ATTACK = "attack"
SACRIFICED_LATER = "later"


def own_sacrifice_moments(tree: ConceptTree) -> tuple[str, ...]:
    """When each sacrifice of itself the card's own text forces comes, one word
    a link (:func:`_forced_on_itself`): as it enters (a trigger on an event in
    ``reads.ENTERS_EVENTS``, the unit's or, for a keyword's own trigger with no
    unit of its own, its delivery's: champion, CR 702.72a), on its own attack
    (``deaths.needs_its_attack``: a trigger its attack or block alone sets off),
    else later (an end step's, an upkeep's)."""
    words = []
    units = tree.units
    for link in leave_links(tree):
        if link.route != "sacrifice" or not _forced_on_itself(tree, link):
            continue
        unit = units[link.unit_index] if 0 <= link.unit_index < len(units) else None
        event = (
            unit.trigger_event
            if unit is not None
            else (link.delivery.removeprefix(_TRIGGERED))
        )
        if event in ENTERS_EVENTS:
            words.append(SACRIFICED_AS_IT_ENTERS)
        elif unit is not None and needs_its_attack(tree, unit):
            words.append(SACRIFICED_ON_ITS_ATTACK)
        else:
            words.append(SACRIFICED_LATER)
    return tuple(dict.fromkeys(words))


def own_drawbacks(tree: ConceptTree) -> tuple[str, ...]:
    """The drawbacks the card's front face puts on its own body, in
    :data:`DRAWBACKS`' order, ``()`` with none: a sacrifice of itself its own text
    forces (:func:`_forced_on_itself` over its leave links) or its upkeep-cost
    keyword's rule makes (``reads.UPKEEP_COST_KEYWORDS``: cumulative upkeep,
    CR 702.24a, whatever it is paid in; champion, CR 702.72a); a shrink of
    itself (a leave link of the toughness route, the -1/-1 counters it enters
    with apart, or a static negative power or toughness change on itself); a
    static of its own taking its creature type; a restriction on its own
    attacking (:func:`_held_back`; "can't block" alone keeps its presence)."""
    forced = [link for link in leave_links(tree) if _forced_on_itself(tree, link)]
    handicaps = own_static_handicaps(tree)
    found = {
        SACRIFICES_ITSELF: any(link.route == "sacrifice" for link in forced)
        or bool(UPKEEP_COST_KEYWORDS & set(tree.card_keywords)),
        SHRINKS_ITSELF: any(
            link.route == "shrink" and not _entering_put(link) for link in forced
        )
        or any(h.kind == "shrink" for h in handicaps),
        LOSES_CREATURE_TYPE: any(
            h.kind == LOSES_CREATURE_TYPE and not h.chosen for h in handicaps
        ),
        CANT_ATTACK: any(h.mode != _CANT_BLOCK for h in _held_back(tree)),
    }
    return tuple(word for word in DRAWBACKS if found[word])
