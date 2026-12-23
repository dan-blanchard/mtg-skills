"""What a card WANTS and what a card SUPPLIES, as FACTS read from the typed tree
(ADR-0073's amendment "the wants and the supplies"; the owner's decision 205).

A want (:class:`WantLink`) is one place where a card's own text pays when a thing
happens, is there or is counted: a trigger that WATCHES an event, an IF, a COUNT,
a line that HELPS a group of yours, an effect that NEEDS a target of yours, a cost
it PAYS with, a use from the graveyard it RETURNS by. A supply
(:class:`SupplyLink`) is one way a card is, makes, puts or does such a thing. The
fifteen KINDS of pairing the pairing test found (fourteen that win games, one
clash) are rows over the two in ``data/fit_kinds.json``; :func:`kind_lists` says
which lists a card stands in, and on which side.

Facts only: no number, no worth, no verdict (ADR-0070). The pairing test's own
reader, outside the repo, made the lists the kinds were learned on; this module is
its MIRROR, read from the corrected tree. The rows are wider than the fifteen kinds
(an event no kind names is a fact all the same). Nothing the tuner, a lane, a label
or the coverage meter reads comes from here: the registry (``families.py``) has no
entry for it, since it has no number.

It reads no clause text. What the tree does not hold it cannot say: a condition
phase drops from its line (``dropped_conditions`` parks it with its word), a type
its player chooses, how much a payoff pays.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from functools import cache
from importlib import resources
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis._subtypes import CREATURE_SUBTYPES, LAND_SUBTYPES
from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links.creature_body import _front_tree
from mtg_utils._analysis.links.deaths import _narrowing, card_leave_links
from mtg_utils._analysis.links.labels import removes
from mtg_utils._analysis.links.locks import (
    ABILITIES,
    ATTACK,
    BLOCK,
    BOTH,
    card_lock_links,
)
from mtg_utils._analysis.links.taps import card_tap_links
from mtg_utils._analysis.write_back import WriteBackSidecar
from mtg_utils._card_ir.crosswalk.core import is_dies_return_trigger
from mtg_utils._card_ir.crosswalk.reads import (
    earthbend_effects,
    filter_core_types,
    filter_inanyzone_zones,
    filter_inzone_zones,
    filter_owned_controller,
    filter_subtypes,
    iter_typed_nodes,
    list_field,
    mana_spell_types,
    mod_keyword_name,
    static_mode_tag,
    tag_of,
    token_profile_keywords,
    trigger_def_event,
    trigger_watched,
    unit_copied_ability_kind,
)
from mtg_utils._card_ir.mirror.runtime import MirrorVariant, TypedMirrorNode
from mtg_utils._card_ir.trees import phase_face_names, trees_for

if TYPE_CHECKING:
    from collections.abc import Iterator

    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

# ── the forms of a want ───────────────────────────────────────────────────────────
#: A trigger that waits for the event (CR 603.2).
WATCH = "watch"
#: A condition ("if you control a Raccoon", "as long as you've gained life").
IF = "if"
#: An amount ("for each artifact you control").
COUNT = "count"
#: A static or a mass effect that lifts a group of yours, or cheapens a spell.
HELPS = "helps"
#: An effect that asks for a target of yours, or an amount of mana for its X.
NEEDS = "needs"
#: A cost paid with the thing (CR 118.1).
PAYS = "pays"
#: A use of the card, or of cards, from your graveyard.
RETURNS = "returns"
FORMS: tuple[str, ...] = (WATCH, IF, COUNT, HELPS, NEEDS, PAYS, RETURNS)

# ── whom a want is about ──────────────────────────────────────────────────────────
OTHERS = ""
ITSELF = "itself"
BEARER = "bearer"
YOURS, THEIRS, ANYONE = "yours", "theirs", "any"

# ── the events and states a want names ────────────────────────────────────────────
HAVE = "have"
POWER = "power"
GRAVEYARD = "graveyard"
CAST = "cast"
COPIED = "copied"
ENTERS, DIES, LEAVES, SACRIFICED = "enters", "dies", "leaves", "sacrificed"
LEAVES_GRAVEYARD = "leaves graveyard"
LIFE_GAINED = "life gained"
BECOMES_TAPPED, IS_TAPPED = "becomes tapped", "is tapped"
SACRIFICE, TAP, DISCARD, EXILE = "sacrifice", "tap", "discard", "exile"
TARGET, MANA = "target", "mana"

# ── the things (phase's own type words beside them) ───────────────────────────────
ANY_THING = "any"
INSTANT_SORCERY = "instant or sorcery"
TOKEN, LEGENDARY = "Token", "Legendary"
CARD = "Card"
X = "X"

# ── how a card supplies ───────────────────────────────────────────────────────────
IS = "is"
MAKES = "makes"
PUTS = "puts"
DOES = "does"
HOWS: tuple[str, ...] = (IS, MAKES, PUTS, DOES)
#: ``DOES``: a gain of life of yours, or lifelink (CR 702.15b).
LIFE = "life"
#: ``DOES``: a sacrifice of a creature or permanent of yours.
SACRIFICES = "a creature sacrificed"
#: ``DOES``: a tap of a permanent of yours, as a cost or by an effect.
TAPS = "a permanent tapped"
#: ``DOES``: mana, or a land beside the land drop.
LAND = "Land"
#: ``DOES``: the creature that died comes back.
RETURNS_THE_DEAD = "the dead returned"
#: ``PUTS``: cards into your graveyard; a card discarded as a cost; the card itself.
A_CARD = "a graveyard card"
A_DISCARD = "a discarded card"
ITS_CARD = "itself in the graveyard"
#: ``IS``: a creature paid when it dies; a card used from the graveyard; a front
#: face that is no creature.
PAID_FOR_DEATH = "paid for its own death"
COMES_BACK = "comes back"
NONCREATURE = "noncreature"
CHANGELING = "Changeling"
#: What an Aura does beside sitting there, as marks: it keeps the creature it is on
#: from attacking, blocking or untapping; takes its abilities; removes a permanent.
KEEPS_DOWN, BLANKS, REMOVES = "keeps down", "blanks", "removes"
#: The mark of a cost bargain pays (CR 702.166a).
BARGAIN = "Bargain"

#: A creature kind's list: one a type, never of the types the rules group into a
#: party (CR 700.8) or outlaws (CR 700.12): the table names both groups.
BY_CREATURE_TYPE = "creature type"
BY_NAME = "name"
WANT, SUPPLY = "want", "supply"


@dataclass(frozen=True)
class WantLink:
    """One thing a card's own text pays for, as facts."""

    #: the face's name
    card: str
    #: the unit key ``<face>|<index>`` (the coverage row's), ``<face>|kw:<keyword>``
    #: for a keyword, ``<face>|cost`` for the printed mana cost
    unit: str
    #: one of :data:`FORMS`
    form: str
    #: the event or state (the block above; an event no kind reads keeps
    #: ``reads.trigger_def_event``'s spelling)
    event: str
    #: a core type or subtype in phase's spelling, :data:`INSTANT_SORCERY`,
    #: :data:`TOKEN`, :data:`LEGENDARY`, or :data:`ANY_THING`
    thing: str = ANY_THING
    #: ``yours`` / ``theirs`` / ``any``
    whose: str = YOURS
    #: :data:`OTHERS`, :data:`ITSELF` (the card) or :data:`BEARER` (what it is on)
    about: str = OTHERS
    #: what else the filter asks (``deaths._narrowing``'s tokens: ``Non:Creature``,
    #: ``Tapped``, ``Another``), and :data:`BARGAIN`
    marks: tuple[str, ...] = ()


@dataclass(frozen=True)
class SupplyLink:
    """One thing a card is, makes, puts or does that a want asks for, as facts."""

    card: str
    unit: str
    #: one of :data:`HOWS`
    how: str
    #: a type in phase's spelling or one of the named things above
    thing: str
    #: the front face says it (a card is cast by its front face: CR 712.8)
    front: bool = True
    #: the card's mana value, on an ``IS`` link of its front face
    mana_value: float | None = None
    marks: tuple[str, ...] = ()


# ── the filters ───────────────────────────────────────────────────────────────────
_WHOSE: dict[str | None, str] = {
    "You": YOURS,
    **dict.fromkeys(
        (
            "Opponent",
            "DefendingPlayer",
            "TargetPlayer",
            "TargetOpponent",
            "EachOpponent",
            "ParentTargetController",
        ),
        THEIRS,
    ),
}
_BEARER_MARKS = frozenset({"EquippedBy", "EnchantedBy", "AttachedTo"})
_ZONE_EVENTS = {"Graveyard": GRAVEYARD, "Exile": EXILE, "Hand": "hand"}


@dataclass(frozen=True)
class _Leaf:
    """One arm of a filter: a thing, whose, and what else it asks."""

    thing: str
    whose: str
    marks: tuple[str, ...] = ()
    zones: tuple[str, ...] = ()
    about: str = OTHERS

    @property
    def named(self) -> str:
        """The thing as a kind names it: a legendary, a token, else its type."""
        if any(m.startswith("HasSupertype:Legendary") for m in self.marks):
            return LEGENDARY
        if TOKEN in self.marks and self.thing in ("Permanent", CARD, ANY_THING):
            return TOKEN
        return self.thing


def _get(node: object, name: str) -> Any:  # noqa: ANN401
    """A field of a typed node, ``None`` where phase leaves it out."""
    value = getattr(node, name, None)
    if isinstance(value, (TypedMirrorNode, MirrorVariant, list, str, int, bool)):
        return value
    return None


def _leaves(filt: object) -> list[_Leaf]:
    """The arms of a filter, each with every thing it names: its subtypes, else
    "instant or sorcery", else its core types."""
    tag = tag_of(filt)
    if tag in ("Or", "And"):
        return [leaf for arm in list_field(filt, "filters") for leaf in _leaves(arm)]
    if tag == "SelfRef":
        return [_Leaf(CARD, YOURS, about=ITSELF)]
    if tag == "AttachedTo":
        return [_Leaf(CARD, ANYONE, about=BEARER)]
    if tag != "Typed":
        return []
    controller = _get(filt, "controller")
    controller = controller if isinstance(controller, str) else None
    whose = _WHOSE.get(controller, ANYONE)
    if whose == ANYONE and filter_owned_controller(filt) == "You":
        whose = YOURS
    marks = tuple(
        token
        for token in _narrowing(filt)
        if token.partition(":")[0] not in ("Subtype", "InZone", "InAnyZone", "Owned")
    )
    about = BEARER if any(m.startswith(tuple(_BEARER_MARKS)) for m in marks) else OTHERS
    core = [t for t in (*filter_core_types(filt), *_one_of(filt)) if t != "Any"]
    if filter_subtypes(filt):
        things = list(filter_subtypes(filt))
    elif {"Instant", "Sorcery"} & set(core):
        things = [INSTANT_SORCERY]
    else:
        things = core or [ANY_THING]
    anywhere = filter_inanyzone_zones(filt)
    away = anywhere if set(anywhere) <= {"Graveyard", "Exile"} else ()
    zones = (*filter_inzone_zones(filt), *away)
    return [_Leaf(thing, whose, marks, zones, about) for thing in things]


def _one_of(filt: object) -> list[str]:
    """The core types of an "instant or sorcery" list phase writes as one
    ``AnyOf`` (Frantic Firebolt), which ``reads.filter_core_types`` leaves out."""
    return [
        word
        for entry in list_field(filt, "type_filters")
        if isinstance(entry, MirrorVariant) and entry.key == "AnyOf"
        for word in (entry.inner if isinstance(entry.inner, list) else ())
        if isinstance(word, str)
    ]


def _player(node: object) -> str:
    """Whose a player node is: ``yours``, ``theirs`` or ``any``."""
    tag, controller = tag_of(node), _get(node, "controller")
    if "Controller" in (tag, node) or controller == "You":
        return YOURS
    if tag in ("Opponent", "DefendingPlayer") or node in ("Opponent", "Opponents"):
        return THEIRS
    return THEIRS if _WHOSE.get(str(controller)) == THEIRS else ANYONE


# ── the walk ──────────────────────────────────────────────────────────────────────
#: A trigger's events in this module's words; one that is not here keeps
#: ``reads.trigger_def_event``'s.
_EVENTS = {
    "cast_spell": CAST,
    "spellcastorcopy": CAST,
    "life_gained": LIFE_GAINED,
    "lifechanged": LIFE_GAINED,
    "taps": BECOMES_TAPPED,
    "attacksorblocks": "attacks",
}
#: The events a player does: their side is the trigger's player, not a filter's.
_PLAYER_EVENTS = frozenset({CAST, LIFE_GAINED, "drawn", "discarded", SACRIFICED})
#: Each quantity whose filter names what is counted.
_COUNTED = frozenset(
    {"ObjectCount", "ObjectCountDistinct", "ObjectCountBySharedQuality"}
)
_ZONE_COUNT = "ZoneChangeCountThisTurn"
#: The conditions that ask for a permanent by a filter.
_ASKS_FOR_ONE = frozenset(
    {"ControlsType", "IsPresent", "ControllerControlledMatchingAsCast"}
)
#: The filters that say what a search or a look may take: no want of the card's.
_LOOKS = frozenset(
    {
        "SearchLibrary",
        "Dig",
        "RevealUntil",
        "ExileFromTopUntil",
        "ChooseFromZone",
        "RevealTop",
    }
)
_MASS_LIFTS = frozenset({"PumpAll", "PutCounterAll", "DoublePTAll"})
#: The effects whose ``target`` is a group or no target at all.
_NO_TARGET = frozenset(
    {
        "Token",
        "CopyTokenOf",
        *_MASS_LIFTS,
        "ChangeZoneAll",
        "DestroyAll",
        "DamageAll",
        "BounceAll",
        "Sacrifice",
    }
) - {"DoublePTAll"}
_COSTS = frozenset({"cost", "additional_cost", "kicker_cost", "costs"})
_CONDITIONS = frozenset({"condition", "activation_restrictions", "constraint"})
#: What a keyword action makes (CR 701.47a amass, 701.53a incubate, 701.16a
#: investigate, 701.40a manifest, 701.58a cloak, 701.62a manifest dread).
_MADE = {
    "Amass": (TOKEN, "Creature", "Army"),
    "Incubate": (TOKEN, "Artifact", "Creature", "Incubator", "Phyrexian"),
    "Investigate": (TOKEN, "Artifact", "Clue"),
    "Manifest": ("Creature",),
    "Cloak": ("Creature",),
    "ManifestDread": ("Creature",),
}
#: Whose token it is: no owner named, you, or you again inside an opponent's choice
#: ("target opponent may have you create": Terrapact Intimidator).
_MAKER = (None, "Controller", "OriginalController")
_FILLS = frozenset({"Surveil", "ManifestDread"})
#: The keywords that are a cost paid with a tapped permanent of yours, a
#: sacrificed creature, a creature token, a use from the graveyard.
_TAPS_FOR = {
    "Convoke": "Creature",
    "Crew": "Creature",
    "Saddle": "Creature",
    "Station": "Creature",
    "Waterbend": "Permanent",
    "Improvise": "Artifact",
}
_SACRIFICES_FOR = frozenset({"Casualty", "Emerge", "Devour"})
_BRINGS_A_BODY = frozenset({"Offspring", "LivingWeapon", "ForMirrodin", "JobSelect"})
_FROM_THE_GRAVEYARD = frozenset(
    {
        "Flashback",
        "Harmonize",
        "Escape",
        "Embalm",
        "Eternalize",
        "Unearth",
        "Scavenge",
        "Encore",
        "JumpStart",
        "Retrace",
        "Aftermath",
        "Disturb",
        "Renew",
        "Mayhem",
    }
)
_DIES_AGAIN = frozenset({"Undying", "Persist"})
_LIFELINK = "Lifelink"
_STORIED = "HasEnduringStory"
_GRAVEYARD_PERMISSION = "GraveyardCastPermission"
_LAND_DROP = "MayPlayAdditionalLand"


@dataclass(frozen=True)
class _At:
    """Where the walk stands in an ability."""

    unit: str
    form: str = COUNT
    #: a scope that names the opponents, or every player, does not name you
    side: str = ""
    #: "you may ... . If you do": the optional instruction is a price
    paid: bool = False
    #: the ability's target player does what follows
    aimed: bool = False
    #: the card's own death set this off
    dead: bool = False
    #: whose a count is that names no player: a trigger's limit counts its own player's
    player: str = YOURS


@dataclass
class _Reader:
    """The wants and supplies of one face, collected."""

    tree: ConceptTree
    unit: AbilityUnit | None = None
    wants: dict[WantLink, None] = field(default_factory=dict)
    supplies: dict[SupplyLink, None] = field(default_factory=dict)

    def want(
        self,
        at: _At,
        form: str,
        event: str,
        **facts: Any,  # noqa: ANN401
    ) -> None:
        self.wants[WantLink(self.tree.name, at.unit, form, event, **facts)] = None

    def supply(self, at: _At, how: str, thing: str) -> None:
        self.supplies[SupplyLink(self.tree.name, at.unit, how, thing)] = None

    def rows(
        self, at: _At, form: str, event: str, filt: object, whose: str = ""
    ) -> None:
        """One want a thing the filter names; ``whose``: the side of a filter that
        names none. A card outside the battlefield is asked for where it is."""
        for leaf in _leaves(filt):
            zone = next((z for z in _ZONE_EVENTS if z in leaf.zones), "")
            moved = event == HAVE or (event == ENTERS and zone == "Graveyard")
            self.want(
                at,
                form,
                _ZONE_EVENTS[zone] if zone and moved else event,
                thing=leaf.named,
                whose=whose if whose and leaf.whose == ANYONE else leaf.whose,
                about=leaf.about,
                marks=leaf.marks,
            )

    # ── a trigger ──
    def trigger(self, trig: object, at: _At) -> None:
        if not isinstance(trig, TypedMirrorNode):
            return
        watched = trigger_watched(trig)
        event = self._trigger_event(trig)
        player = _get(trig, "valid_target")
        whose = _player(player) if player is not None else ANYONE
        if tag_of(_get(trig, "mode")) == "EntersOrAttacks" or (
            _get(trig, "mode") == "EntersOrAttacks"
        ):
            self.rows(at, WATCH, ENTERS, watched)
            self.rows(at, WATCH, "attacks", watched)
        elif event in _PLAYER_EVENTS and not (event == SACRIFICED and watched):
            if _leaves(watched):
                self.rows(at, WATCH, event, watched, whose)
            else:
                self.want(at, WATCH, event, whose=whose)
        elif event == CAST or _leaves(watched):
            self.rows(at, WATCH, event, watched)
        dies = event == DIES and tag_of(watched) == "SelfRef"
        self.walk(_get(trig, "execute"), replace(at, form=COUNT, dead=dies))
        self.walk(_get(trig, "condition"), replace(at, form=IF))
        limit = replace(at, form=IF, player=whose if event == CAST else YOURS)
        self.walk(_get(trig, "constraint"), limit)

    @staticmethod
    def _trigger_event(trig: TypedMirrorNode) -> str:
        event = trigger_def_event(trig)
        if event != "changes_zone":
            return _EVENTS.get(event, event)
        origin, to = _get(trig, "origin"), _get(trig, "destination")
        if origin == "Graveyard":
            return LEAVES_GRAVEYARD
        if to == "Graveyard":
            return GRAVEYARD if origin != "Battlefield" else DIES
        left = origin == "Battlefield" or (origin is None and to in ("Hand", "Exile"))
        return LEAVES if left else event

    # ── a cost ──
    def cost(self, node: object, at: _At) -> None:
        if isinstance(node, list):
            for one in node:
                self.cost(one, at)
            return
        if isinstance(node, MirrorVariant):
            self.cost(node.inner, at)
            return
        if not isinstance(node, TypedMirrorNode):
            return
        tag = tag_of(node)
        filt = _get(node, "target") or _get(node, "filter")
        if tag == "Sacrifice":
            self.sacrifice(filt, at)
        elif tag == "Discard":
            thing = next((leaf.thing for leaf in _leaves(_get(node, "filter"))), CARD)
            about = ITSELF if _get(node, "self_ref") else OTHERS
            self.want(at, PAYS, DISCARD, thing=thing, about=about)
            if about == OTHERS:
                self.supply(at, PUTS, A_DISCARD)
        elif tag == "TapCreatures":
            self.rows(at, PAYS, TAP, filt, YOURS)
            self.supply(at, DOES, TAPS)
        elif tag == "Waterbend":
            self.want(at, PAYS, TAP, thing=_TAPS_FOR[tag])
            self.supply(at, DOES, TAPS)
        elif tag == "Exile" and _get(node, "zone") is None:
            self.rows(at, PAYS, EXILE, filt, YOURS)
        for name in ("cost", "costs", "data", "options", "alternatives"):
            self.cost(_get(node, name), at)

    def sacrifice(self, filt: object, at: _At) -> None:
        """A sacrifice of yours, paid or done: a want, and the supply its things
        name; the card itself is only a card put into its graveyard."""
        bargain = BARGAIN in self.tree.card_keywords
        for leaf in _leaves(filt):
            if leaf.about == ITSELF:
                self.want(at, PAYS, SACRIFICE, about=ITSELF)
                self.supply(at, PUTS, ITS_CARD)
                continue
            whose = YOURS if leaf.whose == ANYONE else leaf.whose
            marks = (*leaf.marks, BARGAIN) if bargain else leaf.marks
            self.want(
                at,
                PAYS,
                SACRIFICE,
                thing=leaf.named,
                whose=whose,
                about=leaf.about,
                marks=marks,
            )
            one = leaf.named in ("Creature", "Permanent")
            if one and whose == YOURS and leaf.about == OTHERS and not bargain:
                self.supply(at, DOES, SACRIFICES)

    # ── an effect ──
    def effect(self, node: TypedMirrorNode, at: _At) -> None:
        tag = tag_of(node) or ""
        target = _get(node, "target")
        leaves = _leaves(target)
        self._made(node, tag, leaves, at)
        self._put(node, tag, target, at)
        self._done(node, tag, leaves, at)
        if tag == "Sacrifice":
            if tag_of(target) == "SelfRef":
                self.supply(at, PUTS, ITS_CARD)
            elif not at.side and not at.aimed and _player(target) != THEIRS:
                self.sacrifice(target, at)
        elif tag in _MASS_LIFTS and any(leaf.whose == YOURS for leaf in leaves):
            self.rows(at, HELPS, HAVE, target)
        elif tag == "CopySpell" and not self._copies_an_ability(node):
            self.want(at, NEEDS, COPIED, thing=INSTANT_SORCERY)
        if tag in _NO_TARGET:
            return
        for leaf in leaves:
            away = any(z != "Battlefield" for z in leaf.zones)
            if leaf.whose == YOURS and leaf.about != ITSELF and not away:
                self.want(at, NEEDS, TARGET, thing=leaf.thing, marks=leaf.marks)

    def _copies_an_ability(self, node: TypedMirrorNode) -> bool:
        """A copy of an activated or triggered ability (CR 707.10), no spell: phase
        types it ``CopySpell`` too."""
        unit = self.unit
        if unit is None:
            return False
        source = tag_of(_get(unit.node, "valid_source"))
        return source == "StackAbility" or bool(unit_copied_ability_kind(unit, node))

    def _made(
        self, node: TypedMirrorNode, tag: str, leaves: list[_Leaf], at: _At
    ) -> None:
        """The tokens and face-down creatures an effect makes for you."""
        made: list[str] = list(_MADE.get(tag, ()))
        if tag == "Token" and tag_of(_get(node, "owner")) in _MAKER:
            made = [TOKEN, *(t for t in list_field(node, "types") if _is_word(t))]
            if "Prowess" in token_profile_keywords(node):
                self.want(
                    at, WATCH, CAST, thing=CARD, about=OTHERS, marks=("Non:Creature",)
                )
        elif tag == "CopyTokenOf":
            copied = [
                leaf.thing
                for leaf in leaves
                if leaf.about != ITSELF and leaf.thing != ANY_THING
            ]
            made = [TOKEN, *(copied or ["Creature"])]
        elif tag == "Amass" and _is_word(_get(node, "subtype")):
            made.append(_get(node, "subtype"))
        for thing in made:
            self.supply(at, MAKES, thing)

    def _put(self, node: TypedMirrorNode, tag: str, target: object, at: _At) -> None:
        """What an effect puts into your graveyard, and what comes back from it."""
        whom = tag_of(target)
        if tag in ("Discard", "DiscardCard") and whom == "Controller":
            if at.paid:
                self.want(at, PAYS, DISCARD, thing=CARD)
            self.supply(at, PUTS, A_CARD)
        elif tag == "Mill" and at.side != THEIRS:
            if whom in ("Controller", "Player", "ScopedPlayer", "DeclaredPlayer", None):
                self.supply(at, PUTS, A_CARD)
        elif tag in _FILLS or (tag == "Dig" and _names_graveyard(node)):
            self.supply(at, PUTS, A_CARD)
        elif tag in ("ChangeZone", "ChangeZoneAll", "Bounce", "BounceAll"):
            zones = [z for leaf in _leaves(target) for z in leaf.zones]
            origin = _get(node, "origin") or next(iter(zones), None)
            to = _get(node, "destination")
            back = to in ("Hand", "Battlefield", "Library") or tag.startswith("Bounce")
            if origin == "Graveyard" and back:
                if whom != "SelfRef":
                    self.rows(at, RETURNS, GRAVEYARD, target, YOURS)
                elif not at.dead:
                    self.want(at, RETURNS, GRAVEYARD, about=ITSELF)
            lands = any(leaf.thing == LAND for leaf in _leaves(target))
            if to == "Battlefield" and origin in ("Library", "Hand") and lands:
                self.supply(at, DOES, LAND)

    def _done(
        self, node: TypedMirrorNode, tag: str, leaves: list[_Leaf], at: _At
    ) -> None:
        """Life, mana, a land, a tap of yours."""
        if tag == "GainLife":
            if _player(_get(node, "player") or "Controller") == YOURS:
                self.supply(at, DOES, LIFE)
        elif tag == "Mana":
            self.supply(at, DOES, MANA)
            spells = " ".join(mana_spell_types(node, any_of=True))
            if "Instant" in spells or "Sorcery" in spells:
                self.want(at, HELPS, CAST, thing=INSTANT_SORCERY)
        elif tag == "SearchLibrary":
            sought = _leaves(_get(node, "filter"))
            searcher = _get(node, "target_player")
            own = searcher is None or tag_of(searcher) == "Controller"
            if own and sought and all(_is_land(leaf.thing) for leaf in sought):
                self.supply(at, DOES, LAND)
        elif (
            tag == "SetTapState"
            and "Untap" not in _words(_get(node, "state"))
            and any(
                leaf.whose == YOURS
                and leaf.about != ITSELF
                and leaf.thing in ("Creature", "Permanent")
                for leaf in leaves
            )
        ):
            self.supply(at, DOES, TAPS)

    # ── an amount or a condition ──
    def amount(self, node: TypedMirrorNode, at: _At) -> bool:
        """One typed quantity: whether it was one (its parts are then read)."""
        tag = tag_of(node)
        filt = _get(node, "filter")
        named = _get(node, "player") or _get(node, "scope")
        whose = at.player if named is None else _player(named)
        if tag in _COUNTED:
            self.rows(at, at.form, HAVE, filt)
        elif tag == "PropertyAggregate":
            power = _get(node, "property") == "Power"
            for leaf in _leaves(_get(_get(node, "source"), "filter")):
                buried = "Graveyard" in leaf.zones
                state = GRAVEYARD if buried else POWER if power else HAVE
                if leaf.whose == YOURS:
                    self.want(at, at.form, state, thing=leaf.thing, marks=leaf.marks)
        elif tag == "GraveyardSize":
            self.want(at, at.form, GRAVEYARD, thing=CARD, whose=whose)
        elif tag == "ZoneCardCount" and _get(node, "zone") == "Graveyard":
            for thing in self._buried_types(node) or [CARD]:
                self.want(at, at.form, GRAVEYARD, thing=thing, whose=whose)
        elif tag == "DistinctCardTypes" and _names_graveyard(_get(node, "source")):
            self.want(at, at.form, GRAVEYARD, thing=CARD)
        elif tag in ("SpellsCast", "NthSpellThisTurn"):
            if _get(node, "window") != "LastTurn":
                self.rows(at, at.form, CAST, filt, whose)
        elif tag == "LifeGainedThisTurn":
            self.want(at, at.form, LIFE_GAINED, whose=whose)
        elif tag == _ZONE_COUNT:
            self.rows(at, at.form, self._moved(node), filt)
        elif tag == "BattlefieldEntriesThisTurn":
            self.rows(at, at.form, ENTERS, filt, whose)
        else:
            return False
        return True

    @staticmethod
    def _buried_types(node: TypedMirrorNode) -> list[str]:
        out: list[str] = []
        for word in list_field(node, "card_types"):
            name = word.inner if isinstance(word, MirrorVariant) else word
            if isinstance(name, str):
                spell = name in ("Instant", "Sorcery")
                out.append(INSTANT_SORCERY if spell else name)
        return out or [leaf.thing for leaf in _leaves(_get(node, "filter"))]

    @staticmethod
    def _moved(node: TypedMirrorNode) -> str:
        origin, to = _get(node, "from_"), _get(node, "to")
        if origin == "Graveyard":
            return LEAVES_GRAVEYARD
        if origin == "Battlefield":
            return DIES if to == "Graveyard" else LEAVES
        return ENTERS if to == "Battlefield" else GRAVEYARD

    def condition(self, node: TypedMirrorNode, at: _At) -> None:
        tag = tag_of(node)
        if tag in _ASKS_FOR_ONE:
            self.rows(at, IF, HAVE, _get(node, "filter"))
        elif tag == "SourceIsTapped":
            self.want(at, IF, IS_TAPPED, about=ITSELF)
        elif tag == "SourceIsEquipped":
            self.want(at, IF, HAVE, thing="Equipment", about=BEARER)
        elif tag == "SourceMatchesFilter" and any(
            "Attachment" in (tag_of(n) or "") for n in iter_typed_nodes(node)
        ):
            self.want(at, IF, HAVE, thing="Equipment")
        elif tag == _STORIED:
            for thing in ("Artifact", LEGENDARY, "Saga"):
                self.want(at, IF, HAVE, thing=thing)

    # ── the walk itself ──
    def walk(self, node: object, at: _At) -> None:
        if isinstance(node, list):
            for one in node:
                self.walk(one, at)
            return
        if isinstance(node, MirrorVariant):
            self.walk(node.inner, at)
            return
        if not isinstance(node, TypedMirrorNode):
            return
        scope = _get(node, "player_scope")
        if scope is not None:
            theirs = "Opponent" in _words(scope)
            at = replace(at, side=THEIRS if theirs else ANYONE)
        effect = _get(node, "effect")
        if isinstance(effect, TypedMirrorNode):
            at = self._ability(node, effect, at)
        if _get(node, "comparator") is not None:
            if _wants_none(node):
                return
            at = replace(at, form=IF)
        self.condition(node, at)
        if self.amount(node, at):
            return
        tag = tag_of(node)
        if tag in ("PayCost", "EffectCost"):
            self.cost(_get(node, "cost") or node, at)
        self._keyword_given(node, tag, at)
        for name in type(node).__dataclass_fields__:
            self._child(name, _get(node, name), tag, at)

    def _ability(self, node: TypedMirrorNode, effect: TypedMirrorNode, at: _At) -> _At:
        """An ability's own effect, and where its later instructions stand."""
        target = _get(effect, "target")
        if tag_of(effect) == "TargetOnly" and (
            tag_of(target) == "Player"
            or (tag_of(target) == "Typed" and not list_field(target, "type_filters"))
        ):
            at = replace(at, aimed=True)
        then = tag_of(_get(_get(node, "sub_ability"), "condition"))
        price = bool(_get(node, "optional")) and then in ("EffectOutcome", "WhenYouDo")
        at = replace(at, paid=price)
        self.effect(effect, at)
        return at

    def _keyword_given(self, node: TypedMirrorNode, tag: str | None, at: _At) -> None:
        if tag == "AddKeyword":
            name = mod_keyword_name(node)
            if name == _LIFELINK:
                self.supply(at, DOES, LIFE)
            if name in _DIES_AGAIN:
                self.supply(at, DOES, RETURNS_THE_DEAD)
        mode = static_mode_tag(node) if _get(node, "mode") is not None else None
        if mode == _LAND_DROP:
            self.supply(at, DOES, LAND)
        elif (
            mode == _GRAVEYARD_PERMISSION
            and tag_of(_get(node, "affected")) == "SelfRef"
        ):
            self.want(at, RETURNS, GRAVEYARD, about=ITSELF)

    def _child(self, name: str, value: object, tag: str | None, at: _At) -> None:
        if value is None or name == "unless_pay":
            return
        if name in _COSTS:
            self.cost(value, at)
        elif name in ("filter", "rest_filter") and tag in _LOOKS:
            return
        elif name in ("triggers", "trigger", "trigger_definition"):
            for one in value if isinstance(value, list) else [value]:
                if _get(one, "mode") is not None:
                    self.given(one, at)
                else:
                    self.walk(one, at)
        elif name in _CONDITIONS:
            self.walk(value, replace(at, form=IF))
        elif name == "affected":
            if any(
                leaf.whose == YOURS and leaf.about == OTHERS for leaf in _leaves(value)
            ):
                self.rows(at, HELPS, HAVE, value)
        elif name == "spell_filter":
            self.rows(at, HELPS, CAST, value, YOURS)
        elif name != "target" or tag != "Token":
            self.walk(value, at)

    def given(self, trig: object, at: _At) -> None:
        """A trigger an effect or a static gives: read as the card's own."""
        if is_dies_return_trigger(trig):
            self.supply(at, DOES, RETURNS_THE_DEAD)
        self.trigger(trig, at)


def _is_word(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def _is_land(thing: str) -> bool:
    return thing == LAND or thing.lower() in LAND_SUBTYPES


def _words(value: object) -> str:
    """The typed words under a value (a tag, a key, a plain word), joined."""
    if isinstance(value, str):
        return value
    if isinstance(value, MirrorVariant):
        return f"{value.key} {_words(value.inner)}"
    if isinstance(value, TypedMirrorNode):
        return " ".join(
            f"{tag_of(n) or ''} "
            + " ".join(
                v for f in type(n).__dataclass_fields__ if _is_word(v := _get(n, f))
            )
            for n in iter_typed_nodes(value)
        )
    return ""


def _names_graveyard(value: object) -> bool:
    return "Graveyard" in _words(value)


def _wants_none(node: TypedMirrorNode) -> bool:
    """A comparison met by few or none of the thing ("if you have no cards in
    hand"): no want of it."""
    comparator, bound = _get(node, "comparator"), _get(node, "rhs")
    none = tag_of(bound) == "Fixed" and _get(bound, "value") == 0
    return comparator in ("LE", "LT") or (comparator == "EQ" and none)


# ── a face, a card ────────────────────────────────────────────────────────────────
def _keywords(read: _Reader) -> None:
    """What a printed keyword wants and supplies."""
    tree = read.tree
    for name in dict.fromkeys(tree.card_keywords):
        at = _At(f"{tree.name}|kw:{name}")
        if name in _TAPS_FOR:
            read.want(at, PAYS, TAP, thing=_TAPS_FOR[name])
            read.supply(at, DOES, TAPS)
        elif name in _SACRIFICES_FOR:
            read.want(at, PAYS, SACRIFICE, thing="Creature")
            read.supply(at, DOES, SACRIFICES)
        elif name in _BRINGS_A_BODY:
            read.supply(at, MAKES, TOKEN)
            read.supply(at, MAKES, "Creature")
        elif name in _FROM_THE_GRAVEYARD:
            read.want(at, RETURNS, GRAVEYARD, about=ITSELF)
        elif name == "Prowess":
            read.want(at, WATCH, CAST, thing=CARD, marks=("Non:Creature",))
        elif name == _LIFELINK:
            read.supply(at, DOES, LIFE)
        elif name == CHANGELING:
            read.supply(at, IS, CHANGELING)
    for name, things in tree.card_keyword_types:
        if name == "Affinity":
            at = _At(f"{tree.name}|kw:{name}")
            for thing in things:
                read.want(at, COUNT, HAVE, thing=thing)


def _read_face(tree: ConceptTree) -> _Reader:
    """Every want and supply of one face."""
    read = _Reader(tree)
    for index, unit in enumerate(tree.units):
        if unit.origin == "keyword":
            continue
        read.unit = unit
        at = _At(f"{tree.name}|{index}")
        if unit.origin == "trigger":
            read.given(unit.node, at)
        else:
            read.walk(unit.node, at)
        if unit.kind == "Spell":
            for cost in unit.costs:
                read.cost(cost.node, at)
        if earthbend_effects(unit):
            read.supply(at, DOES, RETURNS_THE_DEAD)
        if _get(unit.node, "activation_zone") == "Graveyard":
            read.want(at, RETURNS, GRAVEYARD, about=ITSELF)
    _keywords(read)
    return read


def _is_links(
    tree: ConceptTree,
    read: _Reader,
    *,
    front: bool,
    value: float,
    aura: tuple[str, ...],
) -> Iterator[SupplyLink]:
    """What the face IS: its types, and a creature that wants its own end."""
    things = [*tree.card_types, *tree.card_subtypes]
    if LEGENDARY in tree.card_supertypes:
        things.append(LEGENDARY)
    if {"Instant", "Sorcery"} & set(tree.card_types):
        things.append(INSTANT_SORCERY)
    if "Creature" not in tree.card_types:
        things.append(NONCREATURE)
    if any(w.event == DIES and w.about == ITSELF for w in read.wants):
        things.append(PAID_FOR_DEATH)
    if any(w.form == RETURNS and w.about == ITSELF for w in read.wants):
        things.append(COMES_BACK)
    for thing in things:
        yield SupplyLink(
            card=tree.name,
            unit=f"{tree.name}|type",
            how=IS,
            thing=thing,
            front=front,
            mana_value=value if front else None,
            marks=aura if thing == "Aura" else (),
        )


def _aura_marks(card: dict) -> tuple[str, ...]:
    """What the card's Aura does to a permanent, from the locks', the taps' and the
    departures' own links."""
    locks = {link.what for link in card_lock_links(card)}
    marks = [BLANKS] if ABILITIES in locks else []
    if card_tap_links(card) or locks & {ATTACK, BLOCK, BOTH}:
        marks.append(KEEPS_DOWN)
    verbs = {link.verb for link in card_leave_links(card) if removes(link)}
    return (*marks, *(f"{REMOVES}:{verb}" for verb in sorted(verbs)))


def _printed_cost(card: dict) -> str:
    """The cost the card is cast for: its own, else its front face's."""
    faces = card.get("card_faces") or ({},)
    return str(card.get("mana_cost") or faces[0].get("mana_cost") or "")


@card_read("wants_and_supplies")
def _read_card(card: dict) -> tuple[tuple[WantLink, ...], tuple[SupplyLink, ...]]:
    faces = phase_face_names(str(card.get("oracle_id") or ""))
    front = _front_tree(dict(card))
    wants: list[WantLink] = []
    supplies: list[SupplyLink] = []
    value = float(card.get("cmc") or 0)
    aura = _aura_marks(card)
    for i, tree in enumerate(trees_for(dict(card))):
        if tree.name.lower() not in faces and (faces or i):
            continue
        read = _read_face(tree)
        wants += read.wants
        is_front = front is not None and tree.name == front.name
        supplies += [replace(s, front=is_front) for s in read.supplies]
        supplies += _is_links(tree, read, front=is_front, value=value, aura=aura)
    if "{X}" in _printed_cost(card):
        name = front.name if front is not None else str(card.get("name") or "")
        wants.append(WantLink(name, f"{name}|cost", NEEDS, MANA, thing=X))
    return tuple(wants), tuple(supplies)


def card_want_links(card: dict) -> tuple[WantLink, ...]:
    """Every thing the card's own faces want (:class:`WantLink`)."""
    return _read_card(card)[0]


def card_supply_links(card: dict) -> tuple[SupplyLink, ...]:
    """Every thing the card's own faces are, make, put or do
    (:class:`SupplyLink`)."""
    return _read_card(card)[1]


# ── the kinds ─────────────────────────────────────────────────────────────────────
@cache
def fit_kinds() -> dict[str, Any]:
    """The table ``data/fit_kinds.json``: the kinds of pairing, one row a list."""
    path = resources.files("mtg_utils") / "data" / "fit_kinds.json"
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class KindEntry:
    """One list a card stands in: the kind, its list (``""``, a type or a name)
    and the side, ``want`` or ``supply``."""

    kind: str
    list: str
    role: str


def _want_fits(row: dict[str, Any], link: WantLink) -> bool:
    """Whether a want link is what a table row names: every key it gives, and none
    of the marks it leaves out. A want of theirs is no want of a deck's."""
    return (
        link.event in row["events"]
        and link.about == row.get("about", OTHERS)
        and link.whose != THEIRS
        and link.form in row.get("forms", FORMS)
        and ("things" not in row or link.thing in row["things"])
        and ("marked" not in row or _marked(link.marks, row["marked"]))
        and not _marked(link.marks, row.get("unmarked", ()))
    )


def _marked(marks: tuple[str, ...], prefixes: list[str] | tuple[str, ...]) -> bool:
    return any(mark.startswith(tuple(prefixes)) for mark in marks if prefixes)


def _supply_fits(row: dict[str, Any], link: SupplyLink) -> bool:
    return (
        link.how == row["how"]
        and ("things" not in row or link.thing in row["things"])
        and (not row.get("front") or link.front)
        and (
            "mana_value_at_most" not in row
            or (link.mana_value or 0) <= row["mana_value_at_most"]
        )
        and not _marked(link.marks, row.get("unmarked", ()))
    )


#: Never attached, so :func:`kind_lists` is memoized in this process and persisted
#: nowhere: it rests on the table, which no sidecar's key sees.
_IN_PROCESS = WriteBackSidecar("", str)


def _creature_types(
    things: set[str], apart: list[str], groups: dict[str, list[str]]
) -> set[str]:
    """The creature types among ``things`` (CR 205.3m), less those the table sets
    ``apart`` (an artifact, enchantment or land type some creature card carries; the
    Mounts, a kind of their own) and each group named whole (a party, outlaws)."""
    kept = {t for t in things if t.lower() in CREATURE_SUBTYPES} - set(apart)
    for members in groups.values():
        if set(members) <= kept:
            kept -= set(members)
    return kept


@card_read("fit_kind_lists", sidecar=_IN_PROCESS)
def kind_lists(card: dict) -> tuple[KindEntry, ...]:
    """Every list of every kind the card stands in. A card that wants a thing is no
    supplier of that list; a land face up is in none (the test's population)."""
    front = _front_tree(dict(card))
    if front is None or LAND in front.card_types:
        return ()
    wants, supplies = card_want_links(card), card_supply_links(card)
    types = {link.thing for link in supplies if link.how == IS}
    table = fit_kinds()
    out: list[KindEntry] = []
    for kind in table["kinds"]:
        need = kind.get("want_is")
        wanted = [
            link
            for link in wants
            if (need is None or need in types)
            and any(_want_fits(row, link) for row in kind["wants"])
        ]
        given = [
            link
            for link in supplies
            if any(
                _supply_fits(row, link) and set(row.get("also", ())) <= types
                for row in kind["supplies"]
            )
        ]
        if kind.get("lists") == BY_CREATURE_TYPE:
            asked = _creature_types(
                {link.thing for link in wanted}, kind["apart"], table["groups"]
            )
            held = {link.thing for link in given}
            every = CHANGELING in held
            named = _creature_types(held, kind["apart"], {}) - asked
            out += [KindEntry(kind["kind"], t, WANT) for t in sorted(asked)]
            out += [KindEntry(kind["kind"], t, SUPPLY) for t in sorted(named)]
            if every:
                out.append(KindEntry(kind["kind"], CHANGELING, SUPPLY))
        elif kind.get("lists") == BY_NAME:
            if given:
                name = str(card.get("name") or "")
                out += [KindEntry(kind["kind"], name, r) for r in (WANT, SUPPLY)]
        elif wanted or given:
            role = WANT if wanted else SUPPLY
            out.append(KindEntry(kind["kind"], kind.get("list", ""), role))
    return tuple(out)
