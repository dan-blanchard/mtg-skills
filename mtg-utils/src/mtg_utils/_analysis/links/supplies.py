"""The count-once whitelist's cost reads and the supplies it prices by
(ADR-0070: "the graveyard, spare cards, lands past five and life above the
winners' lower quartile as measured supplies"), shared by the removal links
(``links.deaths``, which re-exports them under their old names) and the terms
record (``links.terms``) without an import cycle between them.

Moved from ``links.deaths`` unchanged: what each reads and answers is the
same (the whole-pool identity of every link fact and number proves it).
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, NamedTuple, Self

from mtg_utils._analysis._subtypes import LAND_SUBTYPES
from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._card_ir.crosswalk.core import unparsed_cost_reading
from mtg_utils._card_ir.crosswalk.reads import (
    MISSING,
    entering_put,
    filter_controller,
    filter_predicates,
    iter_cost_leaves,
    iter_typed_nodes,
    list_field,
    or_arms,
    plain_creatures,
    present,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import MirrorVariant

if TYPE_CHECKING:
    from mtg_utils._analysis.links.how_often import Event
    from mtg_utils._card_ir.crosswalk.core import ConceptTree


#: The count phase writes for a number the cost leaves open (an X: u32's
#: largest value).
UNBOUNDED_COUNT = 2**32 - 1

#: The counts phase writes for an amount a cost leaves open, u32's three
#: largest values: an X (:data:`UNBOUNDED_COUNT`), "all" ("Remove all pain
#: counters" — Torture Chamber) and "any number" ("Remove any number of
#: charge counters" — Geistflame Reservoir).
OPEN_COUNTS: frozenset[int] = frozenset(UNBOUNDED_COUNT - k for k in range(3))


def loyalty_cost(leaf: object) -> int | None:
    """A cost leaf's loyalty cost (CR 606.4), or ``None`` for another cost.
    phase writes a -X as removing X loyalty counters (``RemoveCounter`` of the
    ``loyalty`` kind), read as -1: a minus the walker can pay as it arrives."""
    if tag_of(leaf) == "Loyalty":
        amount = getattr(leaf, "amount", None)
        return amount if isinstance(amount, int) else -1
    kind = getattr(getattr(leaf, "counter_type", None), "data", None)
    if tag_of(leaf) == "RemoveCounter" and kind == "loyalty":
        count = getattr(leaf, "count", None)
        fixed = isinstance(count, int) and 0 < count < UNBOUNDED_COUNT
        return -count if fixed else -1
    return None


def loyalty_is_x(leaf: object) -> bool:
    """Whether a loyalty cost leaf (:func:`loyalty_cost`) is a -X: no printed
    number."""
    if tag_of(leaf) == "Loyalty":
        return not isinstance(getattr(leaf, "amount", None), int)
    count = getattr(leaf, "count", None)
    return not (isinstance(count, int) and 0 < count < UNBOUNDED_COUNT)


class LoyaltyCost(int):
    """A minus loyalty cost (CR 606.4) with the two facts of its walker a number
    reads it by: ``paid``, how many times the printed loyalty pays it (1 for a -X
    or an unprinted loyalty), and ``ultimate``, whether no minus of the card's
    costs more."""

    paid: int
    ultimate: bool

    def __new__(cls, cost: int, paid: int = 1, *, ultimate: bool = True) -> Self:
        self = super().__new__(cls, cost)
        self.paid = paid
        self.ultimate = ultimate
        return self


def entering_counters(
    tree: ConceptTree, kind: str | None, *, chosen: bool = False
) -> int | None:
    """How many counters of ``kind`` the card enters with, by its own
    replacement ("This creature enters with X +1/+1 counters on it": -1 for
    the X; Triskelion's three: 3), or ``None`` where it shows none. ``kind``
    ``None`` is a counter of any kind ("Remove two counters" — Gnarlbark
    Elm). ``chosen``: only a replacement of the card's own entering that its
    controller may choose (phase's ``Optional`` mode on a move of the card
    itself to the battlefield): riot, "This creature enters with your choice
    of a +1/+1 counter or haste." (Skarrgan Hellkite; CR 702.136a: "You may
    have this permanent enter with an additional +1/+1 counter on it. If you
    don't, it gains haste."; CR 614.1c: such an effect is a replacement
    effect)."""
    node = entering_put(tree, kind, chosen=chosen)
    if node is None:
        return None
    count = getattr(node, "count", None)
    if tag_of(count) == "Fixed" and isinstance(
        value := getattr(count, "value", None), int
    ):
        return value
    return -1


def entering_counted(tree: ConceptTree, kind: str | None) -> str:
    """What the counters of ``kind`` the card enters with count, where they
    count objects on the battlefield and the board carries that count
    (``mana._counts`` of an ``ObjectCount``, the read a counted amount takes:
    "This enchantment enters with a hope counter on it for each creature you
    control." — Dawn of a New Age: ``creatures``); ``""`` for any other (a
    fixed number, an X, the colours of mana spent to cast it, a count the
    board does not carry)."""
    from mtg_utils._analysis.links.mana import _counts

    count = getattr(entering_put(tree, kind), "count", None)
    if tag_of(getattr(count, "qty", None)) != "ObjectCount":
        return ""
    return _counts(count)


#: A cost leaf the number cannot price, in a plain word.
COST_WORDS: dict[str, str] = {
    "PayLife": "life",
    "Discard": "a discard",
    "Exile": "an exile from a graveyard or hand",
    "PayEnergy": "energy",
    "TapCreatures": "tapping other permanents",
    "Tap": "tapping other permanents",
    "ReturnToHand": "a return to hand",
    "Untap": "an untap",
    "Sacrifice": "a sacrifice that names a type or quality",
    "RemoveCounter": "counters it cannot count",
}


def unparsed_cost_read(leaf: object) -> tuple[str, str] | None:
    """What a cost leaf phase could not parse gives up, as the recovery stage
    read its clause when the tree was built (``crosswalk.core.
    unparsed_cost_reading``, ``recovery.mark_unparsed_costs``), as ``(what,
    tag)``: ``terms.What`` and the tag of the cost leaf phase types for it
    elsewhere, whose word the count-once whitelist gives it
    (:data:`COST_WORDS`). A counter removed from a permanent of yours that is
    not the card itself ("Remove a +1/+1 counter or a charge counter from a
    permanent you control" — Ion Storm) is a typed ``RemoveCounter``'s
    ``other_counters``, one use in full by the owner's G85 (record fixes, part
    six, fix 7). ``None`` for any other leaf."""
    if tag_of(leaf) != "Unimplemented":
        return None
    return unparsed_cost_reading(leaf)


def cost_word(tag: str) -> str:
    """The count-once whitelist's word for a cost leaf it does not price, by
    the leaf's tag (:data:`COST_WORDS`, else the tag)."""
    return COST_WORDS.get(tag, tag.lower())


#: The supplies an activation cost spends that the number caps its uses by
#: (``DeathLink.spends``, ``impact.Board.supply``): cards put into your
#: graveyard, cards you can spare from your hand, life you can spare, lands
#: you can spare, and other untapped creatures of yours.
SUPPLIES: frozenset[str] = frozenset(
    {"graveyard", "discard", "life", "lands", "tapped"}
)


#: The basic land types (CR 205.3i).
BASIC_LAND_TYPES: frozenset[str] = frozenset(
    {"Plains", "Island", "Swamp", "Mountain", "Forest"}
)


def lands_only(filt: object, *, any_land_type: bool = False) -> bool:
    """Whether a filter names lands and nothing narrower than one basic land
    type ("Sacrifice a land" — Magma Vein; "Sacrifice a Mountain" —
    Valleymaker, read as any land of a deck that runs the card). With
    ``any_land_type`` (the mana number's read of a land given up), any land
    type names a land (CR 205.3i: "Lands have their own unique set of
    subtypes; these subtypes are called land types"; ``_subtypes.
    LAND_SUBTYPES``) and so does a choice of them ("Sacrifice a Forest or
    Plains" — Knight of the Reliquary); the death whitelist keeps the
    narrower read."""
    if any_land_type and tag_of(filt) == "Or":
        arms = list_field(filt, "filters")
        return bool(arms) and all(lands_only(arm, any_land_type=True) for arm in arms)
    if tag_of(filt) != "Typed" or set(filter_predicates(filt)) - {"Another"}:
        return False
    words = list_field(filt, "type_filters")
    return bool(words) and all(
        (isinstance(w, str) and w == "Land")
        or (
            isinstance(w, MirrorVariant)
            and w.key == "Subtype"
            and isinstance(w.inner, str)
            and (
                w.inner in BASIC_LAND_TYPES
                or (any_land_type and w.inner.lower() in LAND_SUBTYPES)
            )
        )
        for w in words
    )


def cost_count(value: object) -> int | None:
    """A cost's count as a number: a plain int or phase's ``Fixed``."""
    if tag_of(value) == "Fixed":
        value = getattr(value, "value", None)
    if isinstance(value, int) and 0 < value < UNBOUNDED_COUNT:
        return value
    return None


def cost_spend(leaf: object, *, any_land_type: bool = False) -> tuple[str, int] | None:
    """What a cost leaf spends of a supply the number counts (:data:`SUPPLIES`),
    or ``None``: a fixed amount of life (CR 118.3: a player can't pay a cost
    without the resources to pay it fully), a fixed number of any cards from
    your hand or your graveyard (a card moved from your hand into your
    library a discard's: :func:`from_hand_to_library`), lands with nothing
    narrower named than a basic land type, other untapped creatures you
    control. With ``any_land_type`` (the mana number's read), lands of any
    land type, and lands returned to your hand as well as sacrificed
    (:func:`lands_only`)."""
    tag = tag_of(leaf)
    if tag == "PayLife":
        life = cost_count(getattr(leaf, "amount", None))
        return ("life", life) if life is not None else None
    if from_hand_to_library(leaf):
        return ("discard", 1)
    moved = _any_cards_moved(leaf)
    if moved is not None:
        return moved
    if tag in ("DealDamage", "LoseLife") and tag_of(getattr(leaf, "target", None)) == (
        "Controller"
    ):
        # a resolving action's damage dealt to you, or life you lose (CR
        # 120.3a: damage dealt to a player causes that player to lose that
        # much life): life you can spare, as a payment of life is
        life = cost_count(getattr(leaf, "amount", None))
        return ("life", life) if life is not None else None
    if tag == "Discard" and getattr(leaf, "self_ref", None) is not True:
        count = cost_count(getattr(leaf, "count", None))
        if _any_card(leaf) and count is not None:
            return ("discard", count)
        return None
    if tag == "Exile" and getattr(leaf, "zone", None) == "Graveyard":
        count = cost_count(getattr(leaf, "count", None))
        if getattr(leaf, "filter", None) is None and count is not None:
            return ("graveyard", count)
        return None
    gives_up = ("Sacrifice", "ReturnToHand") if any_land_type else ("Sacrifice",)
    if tag in gives_up and lands_only(
        getattr(leaf, "target", None), any_land_type=any_land_type
    ):
        return ("lands", cost_count(getattr(leaf, "count", 1)) or 1)
    if tag == "TapCreatures":
        filt = getattr(leaf, "filter", None)
        requirement = getattr(leaf, "requirement", None)
        count = cost_count(getattr(requirement, "count", None))
        if (
            plain_creatures(filt)
            and filter_controller(filt) == "You"
            and getattr(requirement, "requirement", None) == "count"
            and count is not None
        ):
            return ("tapped", count)
    return None


def tapped_beside(tree: ConceptTree, cost: object) -> tuple[tuple[str, int], ...]:
    """The creatures "untapped artifacts and/or creatures you control" may be: a
    creature may pay, so the line is used only on the turns that many are there (G789
    (3); the artifacts that could pay beside them are not counted, so it reads a
    little low). The cost stays unmeasured: the line's uses are read as before and
    thinned (``impact.paced``)."""
    out: list[tuple[str, int]] = []
    for leaf in iter_cost_leaves(cost):
        if tag_of(leaf) != "TapCreatures":
            continue
        arms = or_arms(getattr(leaf, "filter", None))
        words = [list_field(arm, "type_filters") for arm in arms]
        requirement = getattr(leaf, "requirement", None)
        count = cost_count(getattr(requirement, "count", None))
        if (
            count is not None
            and len(words) > 1
            and ["Creature"] in words
            and all(one in (["Creature"], ["Artifact"]) for one in words)
            and filter_controller(getattr(leaf, "filter", None)) == "You"
            and not any(filter_predicates(arm) for arm in arms)
            and (spent := others_tapped(tree, leaf, ("tapped", count))) is not None
        ):
            out.append(spent)
    return add_spends(*((one,) for one in out))


def others_tapped(
    tree: ConceptTree, leaf: object, spend: tuple[str, int] | None
) -> tuple[str, int] | None:
    """``spend`` with the creature it is printed on as one of the creatures it taps
    ("tap two untapped creatures you control" asks one other): it may be tapped for it
    even as it arrives (CR 302.6 keeps {T} alone from it). Not where the text says
    "another", nor where the same cost taps it already ({T}, CR 107.5), nor where the
    line is about the card itself (its size, its attack, its untapping, its return from
    the graveyard): tapped for it, the card gains nothing by it."""
    if spend is None or tag_of(leaf) != "TapCreatures":
        return spend
    named = filter_predicates(getattr(leaf, "filter", None))
    if "Creature" not in tree.card_types or "Another" in named:
        return spend
    for unit in tree.units:
        line = tuple(iter_typed_nodes(unit.node))
        if any(node is leaf for node in line):
            break
    else:
        return spend
    cost = iter_cost_leaves(getattr(unit.node, "cost", None))
    if any(tag_of(one) == "Tap" for one in cost) or any(
        tag_of(node) == "SelfRef" for node in line
    ):
        return spend
    return spend[0], spend[1] - 1


def activation_spend(
    leaf: object, *, any_land_type: bool = False
) -> tuple[str, int] | None:
    """:func:`cost_spend` for an activation cost's leaf, and a card exiled
    from your hand (:func:`exiles_from_your_hand`), paid from the spare cards
    held as a discard is (the owner's G83, "A card exiled from the hand as a
    cost is priced as a discard", by G63's reason; ADR-0070's amendment
    "costs, part three")."""
    spend = cost_spend(leaf, any_land_type=any_land_type)
    if spend is None and exiles_from_your_hand(leaf):
        count = cost_count(getattr(leaf, "count", None))
        return ("discard", count) if count is not None else None
    return spend


def exiles_from_your_hand(leaf: object) -> bool:
    """Whether a cost leaf exiles any card of its controller's from their hand,
    naming no type narrower than a card ("Exile a card from your hand: Add
    {B}{B} or {G}{G}." — Cadaverous Bloom: phase's ``Exile`` from ``Hand`` of
    a card of yours in your hand). Priced as a discard, by the spare cards the
    player holds (the owner's G83: "A card exiled from the hand as a cost is
    priced as a discard")."""
    return (
        tag_of(leaf) == "Exile"
        and getattr(leaf, "zone", None) == "Hand"
        and _any_card_in_your_hand(getattr(leaf, "filter", None))
    )


def exiles_your_creature(leaf: object) -> bool:
    """Whether a cost leaf exiles a plain creature of its controller's from
    the battlefield ("Exile a creature you control: Add X mana …" — Food
    Chain: phase's ``Exile`` of creatures you control with no zone named, no
    type or quality narrower than a creature). A creature given up, priced
    by the creatures you have as a sacrificed one is (``deaths.
    creatures_sacrificed``; the owner's ruling on an optional creature
    cost)."""
    filt = getattr(leaf, "filter", None)
    return (
        tag_of(leaf) == "Exile"
        and getattr(leaf, "zone", None) in (None, "Battlefield")
        and filter_controller(filt) == "You"
        and "Creature" in list_field(filt, "type_filters")
        and plain_creatures(filt)
    )


def from_hand_to_library(leaf: object) -> bool:
    """Whether an instruction moves any one card of its controller's from
    their hand into their library ("Shuffle a card from your hand into your
    library. If you do, draw two cards at the beginning of the next turn's
    upkeep." — Lat-Nam's Legacy: phase's ``ChangeZone`` from ``Hand`` to
    ``Library`` of a card of yours in your hand, no type narrower than a
    card named). As a cost it is priced like a discard, by the spare cards
    the player holds (the owner's ruling G63 of 2026-12-06): a card given up
    from the hand either way."""
    if (
        tag_of(leaf) != "ChangeZone"
        or getattr(leaf, "origin", None) != "Hand"
        or getattr(leaf, "destination", None) != "Library"
    ):
        return False
    return _any_card_in_your_hand(getattr(leaf, "target", None))


def _any_card_in_your_hand(filt: object) -> bool:
    """Whether a filter names any card of yours in your hand, no type
    narrower than a card (:func:`from_hand_to_library`,
    :func:`exiles_from_your_hand`)."""
    return (
        tag_of(filt) == "Typed"
        and filter_controller(filt) in ("You", None)
        and set(list_field(filt, "type_filters")) <= {"Card"}
        and all(
            tag_of(prop) == "InZone" and getattr(prop, "zone", None) == "Hand"
            for prop in list_field(filt, "properties")
        )
    )


#: The moves phase types for cards changing zones (a zone change, a put at a
#: library position): one card where phase states no count.
_CARD_MOVES: frozenset[str] = frozenset({"ChangeZone", "PutAtLibraryPosition"})


def _any_cards_moved(leaf: object) -> tuple[str, int] | None:
    """What a resolving action moving any cards of its controller's out of
    their hand or their graveyard to another zone spends (``None`` for any
    other): from the hand to the library or exile, cards they can spare, as
    a discard (the owner's ruling G63 of 2026-12-06: "A card shuffled from
    the hand as a cost is priced like a discard", its reason a card given up
    from the hand either way: "You may put a card from your hand on the
    bottom of your library. If you do, draw a card." — Fire Prophecy; "you
    may exile a card from your hand. If you do" — Forsaken City); from the
    graveyard to exile or the library, cards put there ("you may exile a
    card from your graveyard. When you do" — Stet, Draconic Proofreader).
    Any card only (no type named), their own, a fixed count (phase's single
    ``ChangeZone`` one card: G63's reading); a whole hand or graveyard
    (``ChangeZoneAll``) and a named kind are none."""
    tag = tag_of(leaf)
    if tag not in _CARD_MOVES:
        return None
    target = getattr(leaf, "target", None)
    if (
        tag_of(target) != "Typed"
        or filter_controller(target) not in ("You", None)
        or not set(list_field(target, "type_filters")) <= {"Card"}
    ):
        return None
    zones = [
        getattr(p, "zone", None)
        for p in list_field(target, "properties")
        if tag_of(p) == "InZone"
    ]
    if any(tag_of(p) != "InZone" for p in list_field(target, "properties")):
        return None
    origin = getattr(leaf, "origin", None)
    zone = origin if isinstance(origin, str) else (zones[0] if zones else None)
    destination = getattr(leaf, "destination", None)
    if tag == "PutAtLibraryPosition":
        destination = "Library"
    stated = getattr(leaf, "count", MISSING)
    count = 1 if stated is MISSING or stated is None else cost_count(stated)
    if count is None:
        return None
    if zone == "Hand" and destination in ("Library", "Exile"):
        return ("discard", count)
    if zone == "Graveyard" and destination in ("Library", "Exile"):
        return ("graveyard", count)
    return None


def _any_card(leaf: object) -> bool:
    """Whether a discard names no card: a cost leaf's ``filter`` of ``None``,
    or an instruction's phase writes none for (``MISSING``: "you may discard
    a card. If you do, draw a card." — Akki Ronin; "Discard a card. If you
    do, draw a card." — Akoum Flameseeker), unless it discards at random or
    under an "unless" filter (a card its player does not pick)."""
    found = getattr(leaf, "filter", None)
    if found is None:
        return True
    return (
        found is MISSING
        and getattr(leaf, "random", None) is not True
        and not present(getattr(leaf, "unless_filter", MISSING))
    )


def add_spends(
    *spends: tuple[tuple[str, int], ...],
) -> tuple[tuple[str, int], ...]:
    """Supplies spent (``DeathLink.spends``'s form), added by pool and sorted:
    an activation cost's and those given up as the ability resolves; none where the
    card itself is all it asks (:func:`others_tapped`)."""
    out: dict[str, int] = {}
    for spent in spends:
        for pool, each in spent:
            if each:
                out[pool] = out.get(pool, 0) + each
    return tuple(sorted(out.items()))


class Refill(NamedTuple):
    """What the card's own text makes of the supply one activation cost
    spends, where that cost is a delay and not a chance (ADR-0070's amendment
    "costs, part three": the owner's G85, "a cost a card supplies itself (its
    own counters, its own tokens, its own energy) reads as a DELAY"): what
    one use spends (``each``), what the card has of it as it arrives
    (``start``: energy or tokens its own enters trigger gives), and what each
    of its producing events gives (``per``) on the event's rate the board
    already has (``event``: ``step:<Step>`` a step of each of your turns,
    ``landfall``, ``combat:<event>`` its own combat, a cast of yours as a
    ``how_often.Event``; ``""`` none, the start alone). Read by
    ``impact.refill_wait`` (the turns before it first pays a use) and
    ``impact.counter_bound`` (the uses it pays for over a game), as a
    ``counter_uses`` the counters it enters with are."""

    each: int
    start: int = 0
    per: int = 0
    event: str | Event = ""
    #: Whether its producing trigger waits out summoning sickness
    #: (``deaths.summoning_sick`` on the producer: an attack without haste;
    #: a block never waits, CR 302.6), as a link's ``sick`` is.
    sick: bool = False
    #: The counted curve of a use that asks energy (``energy.counted``): the uses by
    #: turn out are the count's, in place of a use rate held to a delay; ``""`` none.
    counted: str = ""

    @property
    def never(self) -> bool:
        """Whether nothing the card gives ever pays a use: too little as it arrives,
        an amount or an event no read carries, no energy of its own at all."""
        return not (self.counted or self.event) and self.start < self.each


#: What a cost's uses are bounded by (``DeathLink.counter_uses``): a number of
#: uses (``-1`` an X), a count the board carries, or the card's own refill.
Uses = int | str | Refill


def fewer_uses(*uses: Uses | None) -> Uses | None:
    """Of the uses counters pay for (:func:`counted_counter_uses`: ``-1`` an
    X, read as ``costs.X_COST_VALUE``; a count the board carries; a
    :class:`Refill`), the fewest; ``None`` where none is read: an activation
    cost's and those given up as the ability resolves. A number beside a
    count the board carries or a refill is taken as the fewer (no card of the
    bulk has both, 2026-12-05)."""
    read = [n for n in uses if n is not None]
    if not read:
        return None
    return min(
        read,
        key=lambda n: (
            n
            if isinstance(n, int) and n >= 0
            else X_COST_VALUE
            if isinstance(n, int)
            else math.inf
        ),
    )


def cost_spends(
    tree: ConceptTree, cost: object, *, any_land_type: bool = False
) -> tuple[tuple[str, int], ...]:
    """The supplies an activation cost of ``tree`` spends each use
    (``DeathLink.spends``; ``any_land_type``: :func:`cost_spend`)."""
    spent = (
        others_tapped(tree, leaf, activation_spend(leaf, any_land_type=any_land_type))
        for leaf in iter_cost_leaves(cost)
    )
    return add_spends(*((spend,) for spend in spent if spend is not None))


def counted_counter_uses(tree: ConceptTree, leaf: object) -> int | str | None:
    """How many times a cost that removes counters from the card itself can
    be paid out of the counters the card enters with: those counters over
    the number each use removes ("Remove two counters": two). ``-1`` where
    it enters with X of them and each use removes one (read as
    ``costs.X_COST_VALUE`` uses); where it enters with one for each object
    its controller has that the board counts and each use removes one, what
    they count (:func:`entering_counted`: ``creatures`` for Dawn of a New
    Age's hope counters, read at the board's count as the card arrives,
    ``impact.counter_bound``); ``None`` where the read counts none (it enters
    with none, or gets them later: Karlov, Fire Nation Turret)."""
    named = getattr(leaf, "counter_type", None)
    # a cost leaf names its kind as a variant's data, an instruction as a
    # string ("remove a +1/+1 counter from it" — Guiding Hydra's ``P1P1``)
    data = named if isinstance(named, str) else getattr(named, "data", None)
    kind = data if isinstance(data, str) else None
    entering = entering_counters(tree, kind)
    if entering is None:
        return None
    count = getattr(leaf, "count", 1)
    each = count if isinstance(count, int) and 0 < count < UNBOUNDED_COUNT else 1
    if entering < 0:
        if each == 1:
            return entering_counted(tree, kind) or -1
        return int(X_COST_VALUE) // each
    return entering // each


def cost_blockers(
    tree: ConceptTree,
    cost: object,
    *,
    any_land_type: bool = False,
    activation: bool = False,
) -> tuple[str, ...]:
    """The cost leaves of an activated ability the number does not price.
    It prices mana (an X at ``costs.X_COST_VALUE``), a tap of the card,
    loyalty, the card's own sacrifice, exile, discard or return to its owner's
    hand (it then goes off once), exerting it (a use every other turn at
    most), a sacrifice of your own creatures with no further type or quality
    named (capped by the creatures you have: ``DeathLink.sacrifices``),
    counters removed from the card itself where the counters it enters with
    bound the uses (:func:`counted_counter_uses`), and a supply it caps the
    uses by (:func:`cost_spend`: life, cards, lands, other creatures). With
    ``activation`` (an activation cost's leaf), also a card exiled from your
    hand (:func:`activation_spend`) and a supply the card's own text makes on
    a rate the board has (``deaths.own_refill``: a delay)."""
    out: list[str] = []
    spend = activation_spend if activation else cost_spend
    for leaf in iter_cost_leaves(cost):
        tag = tag_of(leaf) or ""
        target = getattr(leaf, "target", None)
        named = target if target is not None else getattr(leaf, "filter", None)
        if tag in ("Mana", "Loyalty"):
            continue
        if tag == "Tap" and tag_of(target) in (None, "SelfRef"):
            continue
        if tag in ("Sacrifice", "Exile", "ReturnToHand") and tag_of(named) == "SelfRef":
            continue
        if tag == "Exert":
            # exert's give-up is the untap it skips (CR 701.43a), read as the
            # use's rate (``deaths.untapped_by``: ``exerted``)
            continue
        if (
            tag == "SetTapState"
            and tag_of(getattr(leaf, "state", None)) == "Tap"
            and tag_of(target) == "SelfRef"
        ):
            # a resolving "you may tap it" of the card itself, priced as a
            # {T} in an activation cost is (CR 107.5: the tap symbol in a cost
            # means "Tap this permanent")
            continue
        if tag == "Discard" and getattr(leaf, "self_ref", None) is True:
            continue
        if (tag == "Sacrifice" and plain_creatures(named)) or exiles_your_creature(
            leaf
        ):
            continue
        if spend(leaf, any_land_type=any_land_type) is not None:
            continue
        if tag == "RemoveCounter" and tag_of(target) in (None, "SelfRef"):
            if loyalty_cost(leaf) is not None:
                continue
            if counted_counter_uses(tree, leaf) is not None:
                continue
        if activation:
            from mtg_utils._analysis.links.deaths import own_refill

            refill = own_refill(tree, leaf)
            if refill is not None and not refill.never:
                continue
        read = unparsed_cost_read(leaf)
        out.append(cost_word(read[1] if read is not None else tag))
    return tuple(dict.fromkeys(out))
