"""The body of a printed creature card: the facts its presence is read from
(ADR-0070's amendment "the body presence of a creature card"; the design
``drafts/design-body-slices.md`` section 3), by structure off the card's front
face (CR 712.6a: a transforming card has only its front face's characteristics
until it turns over), through existing reads: whether that face is a creature
(``ConceptTree.is_type``), a Vehicle (its subtype), its printed power and
toughness as integers (``ConceptTree.power`` / ``toughness``: ``None`` for a
``*`` or X size), and flying and reach among its printed keywords
(``ConceptTree.card_keywords``, compared by ``reads.normalised_keyword_name``).
BODIES THAT ARE NOT THE CREATURE PRINTED (the slice "bodies with no number", the
owner's decision 156): a size its own text gives (:class:`SizeCount`,
:func:`_own_size`: a ``*`` a characteristic-defining ability fills from what the
board carries, CR 604.3; the +1/+1 counters a printed toughness of 0 enters with,
CR 614.1c, or the X its controller paid, CR 107.3m); a Vehicle's crew number
(:attr:`CreatureBody.crew`, CR 702.122a); the charge counters a Spacecraft is a
creature at (:attr:`CreatureBody.station`, CR 722.2b). ``read_units`` names the
abilities these facts read. A star no board count fills, a printed toughness of 0
with none of these (a copy's), a Vehicle with no crew, a front face that is no
creature and a DRAWBACK BODY have no presence, and say why
(:attr:`CreatureBody.unread`). A drawback body (the owner's decision of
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
from mtg_utils._analysis.links import (
    having,
    how_many,
    own_limits,
    own_sizes,
    star_sizes,
)
from mtg_utils._analysis.links.deaths import DeathLink, leave_links, needs_its_attack
from mtg_utils._analysis.links.holds import buried_kind
from mtg_utils._analysis.links.mana import _counts
from mtg_utils._analysis.links.supplies import entering_counters
from mtg_utils._card_ir.crosswalk.reads import (
    ENTERS_EVENTS,
    MISSING,
    UPKEEP_COST_KEYWORDS,
    OwnEvasion,
    OwnHandicap,
    blocks_only_fliers,
    blocks_only_one_kind,
    condition_reads,
    earthbend_effects,
    entering_puts,
    enters_tapped_itself,
    entry_condition,
    iter_typed_nodes,
    lets_itself_attack,
    list_field,
    lone_attack_grants,
    normalised_keyword_name,
    own_evasions,
    own_static_handicaps,
    own_untap_units,
    present,
    replacement_event_tag,
    tag_of,
    taps_itself_entering,
    untaps_each_step,
)
from mtg_utils._card_ir.mirror.runtime import MirrorVariant
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Iterable

    from mtg_utils._card_ir.crosswalk import ConceptTree

#: The printed keywords that choose a kind (the measurement's evasion classes).
_FLYING = "flying"
_REACH = "reach"
#: Phase's -1/-1 and +1/+1 counter kinds (CR 122.1a).
_MINUS_COUNTER = "M1M1"
_PLUS_COUNTER = "P1P1"
#: The quantities that ask a permanent's own power, toughness or counters, and the
#: condition that asks its counters.
_OWN_STATE = frozenset({"Power", "Toughness", "CountersOn"})
_HAS_COUNTERS = "HasCounters"
#: The condition that asks what the defending player controls.
_THEIR_BOARD = "DefendingPlayerControls"
#: The combat restriction that holds back only its blocking.
_CANT_BLOCK = "CantBlock"


#: The count of a size that is the X its controller paid for the spell (CR 107.3m).
X_PAID = "x"
#: The counts of yours a size is read from (``mana._counts``' keys; a basic land type
#: by :data:`_BASIC`): not one creature type's, an opponent's, or a greatest power
#: (which the body itself may be).
#: "The number of artifacts and/or creatures you control": an artifact creature once.
CREATURES_AND_ARTIFACTS = "creatures+artifacts"
_SIZE_COUNTS = frozenset(
    {
        "lands",
        "creatures",
        "creatures:others",
        "devotion",
        "colours",
        how_many.BASIC_TYPES,
    }
)
_BASIC = "basic:"
#: What ``how_many`` counts of a body's size on every turn it is out.
_ON_EVERY_TURN = (how_many.NONLAND, how_many.HAND, how_many.DRAWN)
#: The cards in graveyards (``data/graveyard_counts.json``): this, whose and which kind.
GRAVE = "grave:"
_WHOSE = {"Controller": "yours", "Opponents": "theirs", "All": "every"}
_BURIED = {
    frozenset({"Creature"}): "creature",
    frozenset({"Land"}): "land",
    frozenset({"Instant", "Sorcery"}): "spells",
    frozenset({"Permanent"}): "permanent",
    frozenset(): "all",
}
#: The counters its own enters trigger lays on a land (its earthbend's): this and how
#: many (Toph, the Blind Bandit).
LAID = "laid:"


@dataclass(frozen=True)
class TappedEntry:
    """How a creature enters tapped: always, or ``on_theirs`` only on a turn that is
    not yours ("unless it's your turn"); and the stun counters it enters with (CR
    122.1d: each replaces one untap), ``stun`` of them, ``stun_x`` more for each X
    paid (Slumbering Trudge's three minus X)."""

    on_theirs: bool = False
    stun: int = 0
    stun_x: int = 0


@dataclass(frozen=True)
class SizeCount:
    """What a body's size counts beyond its fixed part, as facts: each one counted
    adds ``power`` / ``toughness`` ("twice the number of basic land types": 2 / 2)."""

    #: One of :data:`_SIZE_COUNTS`, ``basic:Island`` and kin, :data:`X_PAID`, or a key
    #: that starts with :data:`GRAVE`, :data:`LAID` or ``own_sizes.OWN``.
    key: str
    power: int
    toughness: int
    #: Counted once, as it enters (counters it enters with, CR 614.1c), else on
    #: every turn it is out (a characteristic-defining ability, CR 604.3).
    entering: bool = False
    #: The card's mana value (an X counts 0, CR 202.3e), the ``{X}`` in its own
    #: mana cost and its colour identity: what the count is read with.
    mana_value: float = 0
    x_symbols: int = 0
    colours: tuple[str, ...] = ()
    #: The body is itself one of what it counts ("the number of artifacts you control"
    #: on an artifact creature; a nonland permanent always is).
    itself: bool = False
    #: The card that asks: a count read of the sets that play it is read with its name.
    asker: str = ""
    #: What counts beside the body whatever the board holds: the noncreature artifact
    #: that makes a token sized by artifacts too (Thousand Moons Smithy).
    beside: int = 0
    #: How many of them make one: a copy that enters with half the counters its card
    #: had, rounded down, has one for each two (Ochre Jelly).
    one_for: int = 1


@dataclass(frozen=True)
class Unless:
    """What lifts the card's own combat restriction ("can't attack unless …", CR
    508.1c), carried as every link carries a condition (``quick_pass.admits``):
    the restriction's ``mode``, the condition's tags and what it reads."""

    mode: str
    condition: str
    condition_reads: tuple[tuple[str, int], ...] = ()
    held: str = "static"
    #: What it asks, where the board answers it by turn (``own_limits``).
    lifts: own_limits.Lifts | None = None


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
    #: it keeps its presence, less what a defender loses (``body_presence``).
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
    #: What the size counts beyond ``power`` / ``toughness`` (its fixed part, the
    #: fixed +1/+1 counters a printed toughness of 0 enters with in it), ``None``
    #: for a fixed size.
    counted: SizeCount | None = None
    #: Its +1/+1 counters are its size (a printed toughness of 0, or an X paid).
    from_counters: bool = False
    #: A Vehicle's crew number, ``None`` with no crew (CR 702.122a).
    crew: int | None = None
    #: The charge counters a Spacecraft is a creature at (CR 722.2b).
    station: int | None = None
    #: What lifts its one drawback, a combat restriction of its own ("can't attack
    #: unless …"), ``None`` where it has another, or the text states none.
    unless: Unless | None = None
    #: The front face's units whose whole text this body's facts read: its size,
    #: the station tier that makes it a creature and that tier's keywords.
    read_units: tuple[int, ...] = ()
    #: The front face's units that say how it enters tapped, and what they say
    #: beyond that (:class:`TappedEntry`).
    tapped_units: tuple[int, ...] = ()
    tapped_entry: TappedEntry = TappedEntry()
    #: The front face's units that say only that it may attack though it has defender
    #: (``reads.lone_attack_grants``): defender's rent reads them already.
    attack_units: tuple[int, ...] = ()
    #: The evasions of its own body (``reads.own_evasions``).
    evasions: tuple[OwnEvasion, ...] = ()
    #: (unit, the graveyard's key, the number it asks) of an evasion under a count of
    #: a graveyard's cards; the key is ``""`` where no file holds that kind.
    evasion_levels: tuple[tuple[int, str, int], ...] = ()
    #: The front face's units of a card that doesn't untap during its untap step
    #: (``reads.own_untap_units``).
    untap_units: tuple[int, ...] = ()
    #: The units of one that untaps during each other player's untap step
    #: (``reads.untaps_each_step``).
    each_step_units: tuple[int, ...] = ()
    #: The units that say it can block only creatures with flying
    #: (``reads.blocks_only_fliers``).
    only_fliers: tuple[int, ...] = ()

    #: The base power and toughness its own text sets on your turn alone ("During
    #: your turn, this creature has base power and toughness 5/2", CR 613.4b).
    own_turn: tuple[int, int] | None = None
    #: (the ends of your own turns it sees before its own text sacrifices it, whether a
    #: cast from elsewhere escapes that), where that is its one drawback and the tree
    #: says when (``own_limits.rounds_out``).
    ends: tuple[int, bool] | None = None
    #: Its "can't block" stands under a condition.
    cant_block_when: bool = False
    #: The best of the bodies its controller chooses among as it enters.
    chosen: bool = False
    #: Its own text returns it to its owner's hand at each end step
    #: (:func:`_goes_home`): there on its controller's turns alone.
    goes_home: bool = False

    @property
    def size(self) -> int | None:
        """Printed power plus toughness less the -1/-1 counters it enters
        with (the fixed part of a :attr:`counted` size), ``None`` where either is
        unread."""
        if self.power is None or self.toughness is None:
            return None
        # each -1/-1 counter takes one from each (CR 122.1a)
        return (self.power - self.counters) + (self.toughness - self.counters)


#: Why a card has no presence: its front face is no creature (no body).
NOT_A_CREATURE = "not a creature"
#: A front face that is no creature but a Vehicle with no crew ability.
VEHICLE = "vehicle"
#: A ``*`` or X power or toughness no count the board carries fills.
STAR_SIZE = "star or X size"
#: A printed toughness of 0 with no counters of its own the tree counts (a copy's).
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
#: A drawback body: its own arrival exchanges it for another creature.
CHANGES_HANDS = "changes hands as it enters"
#: The drawback reasons, in the order a card is tested for them.
DRAWBACKS = (
    SACRIFICES_ITSELF,
    SHRINKS_ITSELF,
    LOSES_CREATURE_TYPE,
    CANT_ATTACK,
    CHANGES_HANDS,
)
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


def _back_tree(card: dict) -> ConceptTree | None:
    """The tree of the card's second face, ``None`` for a card with one face."""
    behind = (card.get("card_faces") or ())[1:]
    if not behind:
        return None
    back = str(behind[0].get("name") or "").strip().casefold()
    return next((t for t in trees_for(card) if t.name.strip().casefold() == back), None)


def _copies_at_its_size(tree: ConceptTree) -> tuple[int, ...]:
    """The replacements that may have the creature enter as a copy with the power and
    toughness it is printed with ("except it's a 4/4 black Zombie", CR 707.9b): its body
    is its own whichever it copies (what the copied card's abilities add is unseen, as
    with every copy, LOW). None that does another thing beside it."""
    printed = {"SetPower": tree.power, "SetToughness": tree.toughness}
    return tuple(
        index
        for index, unit in enumerate(tree.units)
        if unit.origin == "replacement"
        and unit.effects
        and all(
            tag_of(c.node) == "BecomeCopy"
            and printed
            == {
                tag_of(mod): getattr(mod, "value", None)
                for mod in list_field(c.node, "additional_modifications")
                if tag_of(mod) in printed
            }
            for c in unit.effects
        )
    )


@card_read("creature_body")
def card_body(card: dict) -> CreatureBody:
    """The body of ``card``'s front face (:class:`CreatureBody`): a creature's, a
    Vehicle's with crew, a Spacecraft's at its station tier."""
    return body_of(card, _front_tree(card))


@card_read("back_body")
def back_body(card: dict) -> CreatureBody:
    """The body of ``card``'s second face, by the front's own reads; what turns the
    card to it, and when, is ``links.back_face``'s."""
    return body_of(card, _back_tree(card))


def body_of(card: dict, tree: ConceptTree | None) -> CreatureBody:
    """The body one face of ``card`` prints."""
    if tree is None:
        return CreatureBody(unread=NO_TREES)
    creature = tree.is_type("Creature")
    vehicle = "Vehicle" in tree.card_subtypes
    crew = dict(tree.card_keyword_amounts).get("Crew") if vehicle else None
    needed, tier, tier_units, raises = _NO_TIER if creature else _station_tier(tree)
    if not creature and crew is None and needed is None:
        return CreatureBody(
            vehicle=vehicle, unread=VEHICLE if vehicle else NOT_A_CREATURE
        )
    keywords = {normalised_keyword_name(k) for k in (*tree.card_keywords, *tier)}
    size = _own_size(card, tree, raises)
    if (choice := own_sizes.chosen(tree)) is not None:
        size = replace(
            size, power=choice[0][0], toughness=choice[0][1], units=choice[-1]
        )
        keywords |= choice[1]
    own_turn, turn_units = _own_turn(tree)
    tapped_entry, tapped_units = _tapped_entry(tree)
    body = CreatureBody(
        creature=creature,
        vehicle=vehicle,
        crew=crew,
        station=needed,
        power=size.power,
        toughness=size.toughness,
        counted=size.counted,
        from_counters=size.from_counters,
        flying=_FLYING in keywords,
        reach=_REACH in keywords,
        keywords=frozenset(keywords),
        attacks_with_defender=lets_itself_attack(tree),
        enters_tapped=enters_tapped_itself(tree),
        read_units=(*size.units, *tier_units, *turn_units, *_copies_at_its_size(tree)),
        own_turn=own_turn,
        chosen=choice is not None,
        tapped_units=tapped_units,
        tapped_entry=tapped_entry,
        attack_units=lone_attack_grants(tree),
        evasions=own_evasions(tree),
        evasion_levels=_evasion_levels(tree),
        untap_units=own_untap_units(tree),
        each_step_units=untaps_each_step(tree),
        only_fliers=blocks_only_fliers(tree),
    )
    if body.size is None:
        return replace(body, unread=STAR_SIZE)
    if body.toughness == 0 and body.counted is None:
        return replace(body, unread=TOUGHNESS_ZERO)
    counters = entering_counters(tree, _MINUS_COUNTER) or 0
    if body.counted is not None and counters:
        return replace(body, unread=SIZE)
    toughness = body.toughness or 0
    if toughness < 0 or (counters and not 0 < counters < toughness):
        return replace(body, unread=SIZE)
    home = [link.unit_index for link in leave_links(tree) if returns_itself(link)]
    body = replace(
        body,
        counters=counters,
        # one that blocks Spirits alone blocks next to nothing (LOW by those blocks)
        cant_block=_blocks_never(tree) or bool(blocks_only_one_kind(tree)),
        cant_block_when=any(h.conditional for h in _held_back(tree)),
        goes_home=bool(home),
        read_units=(
            *body.read_units,
            *(_counter_units(tree) if counters else ()),
            *home,
        ),
    )
    drawbacks = own_drawbacks(tree)
    if size.shrinks and drawbacks == (SHRINKS_ITSELF,):
        # "-1/-1 for each card in your hand": its size counts it
        drawbacks = ()
    if drawbacks:
        return replace(
            body,
            unread=drawbacks[0],
            drawbacks=drawbacks,
            sacrificed_when=own_sacrifice_moments(tree),
            unless=_lifted_by(tree) if drawbacks == (CANT_ATTACK,) else None,
            ends=own_limits.rounds_out(
                tree, [k for k in leave_links(tree) if _forced_on_itself(tree, k)]
            )
            if drawbacks == (SACRIFICES_ITSELF,)
            else None,
        )
    return body


def _evasion_levels(tree: ConceptTree) -> tuple[tuple[int, str, int], ...]:
    """The own evasions under "as long as there are N or more ... cards in your
    graveyard" (descend, threshold): read by the counted level."""
    out = []
    for evasion in own_evasions(tree):
        if evasion.unit < 0:
            continue
        condition = getattr(tree.units[evasion.unit].node, "condition", None)
        if (
            tag_of(condition) != "QuantityComparison"
            or getattr(condition, "comparator", None) != "GE"
        ):
            continue
        qty = getattr(getattr(condition, "lhs", None), "qty", None)
        zone = getattr(qty, "zone", None)
        if tag_of(qty) != "GraveyardSize" and zone != "Graveyard":
            continue
        least = getattr(getattr(condition, "rhs", None), "value", None)
        if isinstance(least, int):
            out.append((evasion.unit, buried_kind(qty, asked=True), least))
    return tuple(out)


def _own_turn(tree: ConceptTree) -> tuple[tuple[int, int] | None, tuple[int, ...]]:
    """The size a static of the card's own sets on it during your turn and nothing
    else but its types, and the unit that says so."""
    for index, unit in enumerate(tree.units):
        node = unit.node
        if (
            unit.origin != "static"
            or tag_of(getattr(node, "affected", None)) != "SelfRef"
            or tag_of(getattr(node, "condition", None)) != "DuringYourTurn"
        ):
            continue
        sides = {
            str(tag_of(mod)): getattr(mod, "value", None)
            for mod in list_field(node, "modifications")
        }
        power, toughness = sides.pop("SetPower", None), sides.pop("SetToughness", None)
        if (
            isinstance(power, int)
            and isinstance(toughness, int)
            and all("Subtype" in other for other in sides)
        ):
            return (power, toughness), (index,)
    return None, ()


_STUN = "stun"
_NOT_YOUR_TURN = "UnlessYourTurn"
#: What a unit that says how the card enters tapped may do, and no more.
_TAPPED_DOES = frozenset({"SetTapState", "PutCounter"})


def _stuns(tree: ConceptTree) -> tuple[tuple[int, tuple[int, int] | None], ...]:
    """(unit, (stun counters, more for each X paid)) of the card's own entry, the
    pair ``None`` where the count is none the body reads."""
    out = []
    for index, put in entering_puts(tree, _STUN):
        each, fixed, key = _quantity(getattr(put, "count", None)) or (0, 0, "?")
        out.append((index, (fixed, each) if key in ("", X_PAID) else None))
    return tuple(out)


def _waits_on_x(condition: object, stun: tuple[int, int]) -> bool:
    """Whether a tapped entry's condition on X says no more than that a stun counter
    is there ("If X is 2 or less, it enters tapped" beside three minus X)."""
    return (
        tag_of(condition) == "OnlyIfQuantity"
        and getattr(condition, "comparator", None) == "LE"
        and _quantity(getattr(condition, "lhs", None)) == (1, 0, X_PAID)
        and _quantity(getattr(condition, "rhs", None)) == (0, stun[0] - 1, "")
        and stun[1] == -1
    )


def _tapped_entry(tree: ConceptTree) -> tuple[TappedEntry, tuple[int, ...]]:
    """How the card enters tapped (:class:`TappedEntry`) and the units that say it
    and no more: no unit where a condition or a count beside it is unread."""
    plain = TappedEntry()
    stuns = _stuns(tree)
    if len(stuns) > 1 or any(count is None for _i, count in stuns):
        return plain, ()
    stun = next((count for _i, count in stuns if count), (0, 0))
    entry, units = None, [index for index, _count in stuns]
    for index, unit in enumerate(tree.units):
        if not taps_itself_entering(unit):
            continue
        condition = entry_condition(unit)
        theirs = tag_of(condition) == _NOT_YOUR_TURN
        if condition is not None and not theirs and not _waits_on_x(condition, stun):
            return plain, ()
        if not {tag_of(c.node) for c in unit.effects} <= _TAPPED_DOES:
            return plain, ()
        if index not in units:
            units.append(index)
            if any(tag_of(c.node) == "PutCounter" for c in unit.effects):
                return plain, ()  # another counter: its own reading
        entry = TappedEntry(theirs, *stun)
    return (entry, tuple(sorted(units))) if entry is not None else (plain, ())


#: The modifications that set or raise a stat, and the stat each one names.
_SETS = {"SetDynamicPower": "power", "SetDynamicToughness": "toughness"}
_RAISES = {"AddDynamicPower": "power", "AddDynamicToughness": "toughness"}


@dataclass(frozen=True)
class _Size:
    """A front face's own size: the fixed part, what it counts beyond it, and the
    units that say so (:func:`_own_size`)."""

    power: int | None
    toughness: int | None
    counted: SizeCount | None = None
    from_counters: bool = False
    units: tuple[int, ...] = ()
    #: Its own static lowers it by a count ("-1/-1 for each card in your hand").
    shrinks: bool = False


def back_is_creature(card: dict) -> bool:
    """Whether ``card`` has a creature on its back face."""
    back = _back_tree(card)
    return back is not None and back.is_type("Creature")


def _buried(qty: object) -> str:
    """A count of the cards in graveyards as its key, ``""`` for any other count or a
    kind no file holds."""
    if tag_of(qty) == "ZoneCardCount" and getattr(qty, "zone", None) == "Graveyard":
        if present(getattr(qty, "filter", MISSING)):  # a narrowing no file holds
            return ""
        whose = _WHOSE.get(str(getattr(qty, "scope", None)))
        kind = _BURIED.get(frozenset(map(str, list_field(qty, "card_types"))))
        return f"{GRAVE}{whose}:{kind}" if whose and kind else ""
    filt = getattr(qty, "filter", None) if tag_of(qty) == "ObjectCount" else None
    zones = [getattr(p, "zone", None) for p in list_field(filt, "properties")]
    words = list_field(filt, "type_filters")
    without = {str(w.inner) for w in words if isinstance(w, MirrorVariant)}
    if (
        zones == ["Graveyard"]
        and getattr(filt, "controller", None) == "You"
        and [w for w in words if not isinstance(w, MirrorVariant)] == ["Card"]
        and all(w.key == "Non" for w in words if isinstance(w, MirrorVariant))
        and without == {"Creature", "Land"}
    ):
        return f"{GRAVE}yours:noncreature"
    return ""


def _laid(tree: ConceptTree, value: object) -> tuple[int, int, str] | None:
    """The +1/+1 counters on your lands, as :func:`_quantity` gives a count: those the
    card's own enters trigger lays there, ``None`` where it lays none."""
    qty = getattr(value, "qty", None)
    filt = getattr(qty, "filter", None)
    if (
        tag_of(qty) != "CountersOnObjects"
        or getattr(qty, "counter_type", None) != _PLUS_COUNTER
        or getattr(filt, "controller", None) != "You"
        or list_field(filt, "type_filters") != ["Land"]
        or list_field(filt, "properties")
    ):
        return None
    laid = sum(
        int(getattr(getattr(c.node, "count", None), "value", 0))
        for unit in tree.units
        if unit.trigger_event in ENTERS_EVENTS
        for c in unit.effects
        if tag_of(c.node) == "PutCounter" and id(c.node) in earthbend_effects(unit)
    )
    return (1, 0, f"{LAID}{laid}") if laid else None


def _creatures_and_artifacts(qty: object) -> bool:
    """Whether ``qty`` counts your creatures and your artifacts together ("artifacts
    and/or creatures you control"): the count of any other read keeps the creatures
    alone (``boosts._count_key``)."""
    from mtg_utils._analysis.links.boosts import kind_held

    if tag_of(qty) != "ObjectCount" or tag_of(getattr(qty, "filter", None)) != "Or":
        return False
    arms = [
        kind_held(arm) for arm in list_field(getattr(qty, "filter", None), "filters")
    ]
    return sorted(arms, key=str) == [(having.CREATURE, False), ("Type:Artifact", False)]


def _quantity(value: object) -> tuple[int, int, str] | None:
    """(for each one counted, the fixed part, the count's key) of a phase quantity
    ("twice the number of basic land types", "that number plus 1"), ``None`` where
    it counts something no board carries (``mana._counts``)."""
    tag = tag_of(value)
    if tag == "Fixed":
        return 0, int(getattr(value, "value", 0)), ""
    if tag in ("Multiply", "Offset"):
        inner = _quantity(getattr(value, "inner", None))
        if inner is None:
            return None
        each, fixed, key = inner
        if tag == "Offset":
            return each, fixed + int(getattr(value, "offset", 0)), key
        factor = int(getattr(value, "factor", 0))
        return each * factor, fixed * factor, key
    if tag_of(getattr(value, "qty", None)) == "CostXPaid":
        return 1, 0, X_PAID
    if star := star_sizes.key_of(value):
        return 1, 0, star
    qty = getattr(value, "qty", None)
    if (
        tag_of(qty) == "ZoneCardCount"
        and (getattr(qty, "zone", None), getattr(qty, "scope", None))
        == ("Hand", "Controller")
        and not list_field(qty, "card_types")
    ):
        return 1, 0, how_many.HAND
    if _creatures_and_artifacts(qty):
        return 1, 0, CREATURES_AND_ARTIFACTS
    key = _buried(qty) or _counts(value, others=True)
    if key in _SIZE_COUNTS or key.startswith((_BASIC, GRAVE)):
        return 1, 0, key
    from mtg_utils._analysis.links.boosts import _count_key

    # what a body counts on every turn it is out ("that many", another creature's
    # power are an event's: no size)
    key, each = _count_key(value)
    read = each == 1 and (
        key in _SIZE_COUNTS or key.startswith((having.YOURS, *_ON_EVERY_TURN))
    )
    return (1, 0, key) if read else None


def front_cost(card: dict) -> str:
    """The mana cost of the card's front face."""
    faces = card.get("card_faces") or (card,)
    return str(faces[0].get("mana_cost") or card.get("mana_cost") or "")


def _counts_itself(key: str, tree: ConceptTree) -> bool:
    """:attr:`SizeCount.itself`: ``key`` names a kind the front face is
    (``how_many.counts_itself``)."""
    subtypes = {str(s).lower() for s in tree.card_subtypes}

    def is_a(kind: str) -> bool:
        how, _, name = kind.partition(":")
        if kind == having.CREATURE:
            return tree.is_type(kind)
        # any of several types is one kind, written "A|B" ("Fungi and/or Saprolings"); a
        # token's face holds its other types among its subtypes (``token_face``)
        named = {one.lower() for one in name.split("|")}
        return bool(named & subtypes) or (how == "Type" and tree.is_type(name))

    return how_many.counts_itself(key, is_a)


#: The charge counters, keywords, units and raising units of a Spacecraft's tier.
type _Tier = tuple[int | None, tuple[str, ...], tuple[int, ...], tuple[int, ...]]


def _own_size(card: dict, tree: ConceptTree, raises: tuple[int, ...]) -> _Size:
    """The size the front face's own text gives its body. Printed, but for: a
    ``*`` its characteristic-defining ability fills (CR 604.3: a static on itself
    that SETS a stat); on a printed toughness of 0, a body only by what its own
    text adds (CR 704.5f), the +1/+1 counters it enters with (CR 614.1c) and its
    own unconditional raise "for each …"; on any body, the +1/+1 counters of an X
    its controller paid (CR 107.3m); a Spacecraft's raises at the tier it is a creature
    at (the units ``raises``). Other counters and raises are the boost number's. One
    count a body: two different ones are left unread."""
    fixed = {"power": tree.power, "toughness": tree.toughness}
    each = {"power": 0, "toughness": 0}
    printed = _Size(tree.power, tree.toughness)
    bare = tree.toughness == 0
    kinds: set[tuple[str, bool]] = set()
    units: list[int] = []
    shrinks = False
    for index, unit in enumerate(tree.units):
        node = unit.node
        affected = getattr(node, "affected", None)
        alone = tag_of(affected) == "SelfRef"
        # "this creature and enchanted creature each get …" (a bestow's): the other arm
        # is the boost's, so the unit is not the body's to read whole
        among = bare and any(
            tag_of(arm) == "SelfRef" for arm in list_field(affected, "filters")
        )
        if (
            unit.origin != "static"
            or not (alone or among)
            or (index not in raises and present(getattr(node, "condition", MISSING)))
        ):
            continue
        stats = {**_SETS, **_RAISES} if bare or index in raises else _SETS
        mods = list_field(node, "modifications")
        lowers = alone and _lowers(mods)
        if not mods or not all(
            tag_of(mod) in (_RAISES if lowers else stats) for mod in mods
        ):
            continue
        shrinks = shrinks or lowers
        for mod in mods:
            value = getattr(mod, "value", None)
            read = (
                _quantity(value) or _laid(tree, value) or own_sizes.key_of(tree, value)
            )
            if read is None:
                return printed
            per_one, part, key = read
            stat = {**_SETS, **_RAISES}[str(tag_of(mod))]
            fixed[stat] = (0 if tag_of(mod) in _SETS else fixed[stat] or 0) + part
            each[stat] += per_one
            kinds.add((key, False))
        if alone:
            units.append(index)
    from_counters = False
    x_symbols = front_cost(card).count("{X}")
    for index, put in entering_puts(tree, _PLUS_COUNTER):
        node = tree.units[index].node
        condition = getattr(node, "condition", MISSING)
        if getattr(node, "destination_zone", None) != "Battlefield" or (
            present(condition) and not _unless_it_escaped(condition)
        ):
            continue
        read = _quantity(getattr(put, "count", None))
        per_one, part, key = read or (0, 0, "")
        if read is None or (key == X_PAID and not x_symbols):
            if bare:
                return printed
            continue
        if not bare and key != X_PAID:
            continue
        for stat, value in fixed.items():
            fixed[stat] = None if value is None else value + part
            each[stat] += per_one
        kinds.add((key, True))
        units.append(index)
        from_counters = True
    counts = {kind for kind in kinds if kind[0]}
    if len(counts) > 1 or None in fixed.values():
        return printed
    counted = None
    if counts:
        ((key, entering),) = counts
        itself = key == CREATURES_AND_ARTIFACTS or _counts_itself(key, tree)
        counted = SizeCount(
            own_sizes.at_its_pace(key, card),
            each["power"],
            each["toughness"],
            entering,
            float(card.get("cmc") or 0),
            x_symbols,
            tuple(card.get("color_identity") or ()),
            itself,
            str(card.get("name") or "") if key == how_many.BASIC_TYPES else "",
        )
    return _Size(
        fixed["power"],
        fixed["toughness"],
        counted,
        from_counters,
        tuple(units),
        shrinks=shrinks,
    )


def _unless_it_escaped(condition: object) -> bool:
    """Whether a condition holds for the card cast from the hand: "enters with six +1/+1
    counters on it. It escapes with twelve ... instead" (Polukranos, Unchained): phase's
    ``Not{CastViaEscape}`` (CR 702.138b: a spell escaped if its escape cast it from a
    graveyard)."""
    return (
        tag_of(condition) == "Not"
        and tag_of(getattr(condition, "condition", None)) == "CastViaEscape"
    )


def _lowers(mods: Iterable[object]) -> bool:
    """Whether a static on the card itself lowers both its stats by a count this body
    can read each turn ("gets -1/-1 for each card in your hand")."""
    reads = [
        _quantity(getattr(mod, "value", None)) for mod in mods if tag_of(mod) in _RAISES
    ]
    return len(reads) == len(_RAISES) and all(
        read is not None and min(read[:1]) < 0 and read[-1] for read in reads
    )


#: :func:`_station_tier` of a card with no such tier.
_NO_TIER: _Tier = (None, (), (), ())


def _yours_and_it(filt: object) -> bool:
    """Whether a static's filter is your creatures, every one: the card among them."""
    return (
        list_field(filt, "type_filters") == ["Creature"]
        and getattr(filt, "controller", None) == "You"
        and not list_field(filt, "properties")
    )


def _station_tier(tree: ConceptTree) -> _Tier:
    """The charge counters at which a station card is a creature (CR 722.2b), the
    keywords it has with that many (one it gives all your creatures is its own too),
    the units that say so of itself alone, and those that raise it;
    :data:`_NO_TIER` for a card with no such tier."""
    tiers: list[tuple[int, int, list[object]]] = []
    of_all: set[int] = set()
    for index, unit in enumerate(tree.units):
        node = unit.node
        condition = getattr(node, "condition", None)
        needed = getattr(condition, "minimum", None)
        kind = getattr(getattr(condition, "counters", None), "data", None)
        affected = getattr(node, "affected", None)
        if (
            unit.origin == "static"
            and (tag_of(affected) == "SelfRef" or _yours_and_it(affected))
            and tag_of(condition) == _HAS_COUNTERS
            and kind == "charge"
            and isinstance(needed, int)
        ):
            if tag_of(affected) != "SelfRef":
                of_all.add(index)
            tiers.append((index, needed, list(list_field(node, "modifications"))))
    creature = [
        (index, needed)
        for index, needed, mods in tiers
        if any(getattr(mod, "core_type", None) == "Creature" for mod in mods)
    ]
    if not creature:
        return _NO_TIER
    at, needed = creature[0]
    keywords: list[str] = []
    units, raises = [at], []
    for index, n, mods in tiers:
        if n > needed or not mods:
            continue
        if index not in of_all and all(tag_of(m) in _RAISES for m in mods):
            raises.append(index)
        if any(tag_of(m) != "AddKeyword" for m in mods):
            continue
        granted = [getattr(m, "keyword", "") for m in mods]
        keywords += [str(getattr(kw, "key", kw)) for kw in granted]
        if index not in of_all:
            units.append(index)
    return needed, tuple(keywords), tuple(units), tuple(raises)


def _lifted_by(tree: ConceptTree) -> Unless | None:
    """What lifts the card's one combat restriction on itself, ``None`` where it
    states none, has two, asks the body itself to have grown ("unless its power is 6
    or greater", "unless it has five or more +1/+1 counters on it": how soon is
    another ability's), or asks the opponent's board ("unless defending player
    controls an Island")."""
    held = [h for h in _held_back(tree) if h.mode != _CANT_BLOCK]
    if len(held) != 1 or not held[0].conditional:
        return None
    lifts = held[0].unless
    if lifts is None:
        only = own_limits.Lifts(own_limits.ONLY_WHILE)
        return Unless(held[0].mode, "", lifts=only)
    counted = own_limits.lifts(tree, lifts)
    if counted is not None:
        tags = ",".join(str(tag_of(n)) for n in iter_typed_nodes(lifts))
        return Unless(held[0].mode, tags, condition_reads(lifts), lifts=counted)
    if any(
        tag_of(n) in (_HAS_COUNTERS, _THEIR_BOARD)
        or (tag_of(n) in _OWN_STATE and tag_of(getattr(n, "scope", None)) == "Source")
        for n in iter_typed_nodes(lifts)
    ):
        return None
    tags = ",".join(str(tag_of(n)) for n in iter_typed_nodes(lifts))
    return Unless(held[0].mode, tags, condition_reads(lifts))


def _held_back(tree: ConceptTree) -> tuple[OwnHandicap, ...]:
    """The combat restrictions on itself that hold its body back: every one
    but a restriction on one player it can't attack ("can't attack its owner":
    it still attacks the others)."""
    return tuple(
        h for h in own_static_handicaps(tree) if h.kind == "combat" and not h.defended
    )


def _counter_units(tree: ConceptTree) -> tuple[int, ...]:
    """The lines that say the creature enters with -1/-1 counters: its size here."""
    return tuple(
        i
        for i, unit in enumerate(tree.units)
        if replacement_event_tag(unit.node) == "Moved"
        and any(
            tag_of(c.node) == "PutCounter"
            and getattr(c.node, "counter_type", None) == _MINUS_COUNTER
            and tag_of(getattr(c.node, "target", None)) == "SelfRef"
            for c in unit.effects
        )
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
    if 0 <= link.unit_index < len(units) and link.route == "sacrifice":
        unit = units[link.unit_index]
        if own_limits.chosen_sacrifice(unit.node, unit.trigger_event or ""):
            return False
    cast_ways = {normalised_keyword_name(alt.kind) for alt in tree.card_alt_costs}
    return normalised_keyword_name(link.verb) not in cast_ways


def returns_itself(link: DeathLink) -> bool:
    """Whether ``link`` is a card's own "at the beginning of your (or the) end step,
    return this creature to its owner's hand", with no "unless" and no choice."""
    return (
        (link.whose, link.route, link.to) == ("self", "move", "hand")
        and (link.delivery, link.step) == ("triggered:phase", "End")
        and link.certain
        and not (link.conditional or link.avoidable)
    )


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


def _changes_hands(tree: ConceptTree) -> bool:
    """Whether the card's own arrival exchanges control of it and another permanent
    (Gilded Drake; CR 701.12b): from then on the body is another player's."""
    return any(
        tag_of(node) == "ExchangeControl"
        and "SelfRef"
        in (
            tag_of(getattr(node, "target_a", None)),
            tag_of(getattr(node, "target_b", None)),
        )
        for unit in tree.units
        if unit.origin == "trigger"
        and unit.trigger_event == "enters"
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
        for node in iter_typed_nodes(unit.node)
    )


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
        CHANGES_HANDS: _changes_hands(tree),
    }
    return tuple(word for word in DRAWBACKS if found[word])
