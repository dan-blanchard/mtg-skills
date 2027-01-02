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
from mtg_utils._analysis.links.takes import card_take_links
from mtg_utils._analysis.links.taps import card_tap_links
from mtg_utils._analysis.write_back import WriteBackSidecar
from mtg_utils._card_ir.crosswalk.core import is_dies_return_trigger
from mtg_utils._card_ir.crosswalk.reads import (
    entries_turn,
    filter_core_types,
    filter_inanyzone_zones,
    filter_inzone_zones,
    filter_owned_controller,
    filter_subtypes,
    is_each_other_player,
    iter_typed_nodes,
    life_gained_by,
    list_field,
    mod_keyword_name,
    replaces_what_a_player_gets,
    static_mode_tag,
    tag_of,
    token_profile_keywords,
    trigger_def_event,
    trigger_watched,
    trigger_zone_changes,
    unit_copied_ability_kind,
    unpreventable,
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
DRAWN, DISCARDED, CRIME, ROLLED = "drawn", "discarded", "crime", "rolled"
#: Mana spent on one spell ("if at least four mana was spent to cast it").
SPENT = "mana spent"
COUNTERS = "counter_added"
#: Counters a player gets, {E} among them (CR 107.14): on no permanent.
COUNTERS_YOU_GET = "counters you get"
#: A card shown from the hand or chosen on your battlefield (CR 701.4a).
BEHOLD = "behold"
#: A token you create, or one made or copied as you make them; a mana spent over a
#: turn (CR 700.14); a permanent leaving for your good.
TOKEN_MADE, EXPEND, LEFT_FOR_YOU = "token made", "expend", "leaves for you"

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
#: A creature's printed keyword.
HAS = "has"
HOWS: tuple[str, ...] = (IS, MAKES, PUTS, DOES, HAS)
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
#: What "enduring story" asks three or more of: artifacts, legendaries, Sagas.
STORY = "artifact, legendary or Saga"
#: ``DOES``: a card you draw (CR 121.1); a +1/+1 counter put on yours; a card you
#: discard; a target of an opponent's things (a crime, CR 700.13); a die rolled; a
#: card taken out of your graveyard; a creature of yours targeted, by a spell alone or
#: by an ability too; a face-down creature (morph, disguise, manifest, cloak).
A_DRAW, A_COUNTER, DISCARDS = "a card drawn", "a +1/+1 counter", "a card discarded"
A_CRIME, A_ROLL, TAKES_OUT = "a crime", "a die rolled", "a card out of the graveyard"
AIMS, AIMS_A_SPELL = "your creature targeted", "your creature targeted by a spell"
AIMS_AT_ANY = "a creature targeted by an instant or sorcery"
FACE_DOWN = "face-down"
#: ``IS``: a card of two colours or more.
MULTICOLOURED = "multicoloured"
#: ``PUTS``: cards into your graveyard; a card discarded as a cost; the card itself.
A_CARD = "a graveyard card"
A_DISCARD = "a discarded card"
ITS_CARD = "itself in the graveyard"
#: ``IS``: a creature paid when it dies; one with an ability of its own that is used
#: from the graveyard (it returns the card, or exiles it for an effect: scavenge, CR
#: 702.97a; encore, CR 702.141a) or that returns itself; a front face that is no
#: creature.
PAID_FOR_DEATH = "paid for its own death"
WORKS_THERE = "works from the graveyard"
NONCREATURE = "noncreature"
CHANGELING = "Changeling"
#: What an Aura does beside sitting there, as marks: it keeps the creature it is on
#: from attacking, blocking or untapping; takes its abilities; removes a permanent.
KEEPS_DOWN, BLANKS, REMOVES = "keeps down", "blanks", "removes"
#: It lowers the creature it is on; it takes the permanent; it goes on a player.
WEAKENS, TAKES, ON_A_PLAYER = "weakens", "takes", "on a player"
#: The mark of a spell that is to target a creature or permanent of ANY player ("that
#: targets a creature"): your removal does it too.
AT_ANY = "at any creature"
#: The mark of an Aura token put on an opponent's creature: attached there, or a
#: Role that weakens (CR 111.10j) and is put on a creature not the card itself.
ON_THEIRS = "put on theirs"
#: The mark of an Aura that goes on a land.
ON_A_LAND = "on a land"
_WEAKENING_ROLE = "Cursed Role"
#: The mark of a permanent you control and an opponent owns (CR 108.3).
BORROWED = "Borrowed"
#: The mark of a cost bargain pays (CR 702.166a).
BARGAIN = "Bargain"
#: The keyword whose cost taps your artifacts and creatures to help (CR 701.67a).
WATERBEND = "Waterbend"
LESSON = "Lesson"
FACE_UP = "turnfaceup"
MODIFIED = "Modified"
#: The mana restrictions that name no spell type, and what each asks for.
_DOOR, _DOWN, _UP = "UnlockDoor", "FaceDownSpell", "TurnPermanentFaceUp"
#: What a permanent's leaving must do to pay you (a card or an owner given back
#: does not).
_PAYS_YOU = frozenset(
    {
        "Token",
        "Draw",
        "PutCounter",
        "PutCounterAll",
        "GainLife",
        "LoseLife",
        "DealDamage",
        "SearchLibrary",
        "Scry",
        "Surveil",
        "Dig",
        "Investigate",
        "Amass",
        "Incubate",
        "Manifest",
        "Proliferate",
        "MoveCounters",
        "Destroy",
        "Pump",
        "PumpAll",
        "RingTemptsYou",
    }
)
#: The effects beside a target player's draw that make it a loss to them too.
_LOSSES = frozenset({"LoseLife", "Discard", "Sacrifice"})
#: The mark of an Aura that goes on no creature; of a spell with X in its cost.
ON_NO_CREATURE, WITH_X = "on no creature", "X in its cost"

#: A creature kind's list: one a type, never of the types the rules group into a
#: party (CR 700.8) or outlaws (CR 700.12): the table names both groups.
BY_CREATURE_TYPE = "creature type"
BY_NAME = "name"
BY_KEYWORD = "keyword"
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
    #: the front face's printed power, on the same links
    power: int | None = None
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
    if tag == "HasChosenName":
        return [_Leaf(ANY_THING, ANYONE, marks=(tag,))]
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
    if any(_aims_at_any(p) for p in list_field(filt, "properties")):
        marks = (*marks, AT_ANY)
    if whose == YOURS and filter_owned_controller(filt) not in (None, "You"):
        marks = (*marks, BORROWED)
    bearer = any(tag_of(p) in _BEARER_MARKS for p in list_field(filt, "properties"))
    about = BEARER if bearer else OTHERS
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


def _aims_at_any(prop: object) -> bool:
    """ "That targets a creature", whoever controls it."""
    return tag_of(prop) == "Targets" and any(
        leaf.whose == ANYONE and leaf.about == OTHERS
        for leaf in _leaves(_get(prop, "filter"))
    )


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


def _lifts_whom_you_aim_at(node: TypedMirrorNode, filt: object) -> bool:
    """A lift of "creatures target player controls": yours, if you aim it so."""
    kind = _words(_get(node, "counter_type"))
    if _get(filt, "controller") != "TargetPlayer" or kind not in ("", "P1P1"):
        return False
    falls = [_words(_get(node, side)) for side in ("power", "toughness")]
    fixed = [_get(_get(node, side), "value") for side in ("power", "toughness")]
    return not any(isinstance(n, int) and n < 0 for n in fixed) and not any(
        "Negative" in word or "-" in word for word in falls
    )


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
    "commitcrime": CRIME,
    "rolled_die": ROLLED,
    "discardedall": DISCARDED,
    "counteraddedonce": COUNTERS,
}
#: The events a player does: their side is the trigger's player, not a filter's.
_PLAYER_EVENTS = frozenset(
    {CAST, LIFE_GAINED, DRAWN, DISCARDED, SACRIFICED, CRIME, ROLLED, "manifestdread"}
)
#: A player's counts of a turn, and the event each counts.
_PLAYER_COUNTS = {
    "CardsDrawnThisTurn": DRAWN,
    "CrimesCommittedThisTurn": CRIME,
    "DiceRolledThisTurn": ROLLED,
    "CardsDiscardedThisTurn": DISCARDED,
}
#: The keyword actions and keywords that put +1/+1 counters on yours.
_COUNTS_UP = frozenset(
    {
        "Amass",
        "Incubate",
        "Connive",
        "Explore",
        "Adapt",
        "Monstrosity",
        "Bolster",
        "Support",
        "Endure",
    }
)
_COUNTER_KEYWORDS = frozenset(
    {
        "Backup",
        "Evolve",
        "Fabricate",
        "Graft",
        "Increment",
        "Mentor",
        "Modular",
        "Outlast",
        "Reinforce",
        "Renown",
        "Training",
        "Undying",
        "Offspring",
    }
) - {"Offspring"}
_TURNED_DOWN = frozenset({"Morph", "Megamorph", "Disguise"})
_KEYWORD_LIST = frozenset(
    {
        "Deathtouch",
        "Defender",
        "DoubleStrike",
        "FirstStrike",
        "Flash",
        "Flying",
        "Haste",
        "Hexproof",
        "Indestructible",
        "Lifelink",
        "Menace",
        "Prowess",
        "Convoke",
        "Reach",
        "Skulk",
        "Trample",
        "Vigilance",
        "Ward",
    }
)
#: Each quantity whose filter names what is counted.
_COUNTED = frozenset(
    {"ObjectCount", "ObjectCountDistinct", "ObjectCountBySharedQuality"}
)
_ZONE_COUNT = "ZoneChangeCountThisTurn"
#: The conditions that ask for a permanent by a filter.
_ASKS_FOR_ONE = frozenset(
    {
        "ControlsType",
        "IsPresent",
        "ControllerControlledMatchingAsCast",
        "ControllerControlsMatching",
    }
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
#: The effects whose "Any" target is "any target" (CR 115.4): elsewhere phase writes
#: it for a spell, a found card or no target at all.
_ANY_TARGET = frozenset({"DealDamage", "Pump"})
#: A filter's controller that is itself a target of the spell.
_PLAYER_INSIDE = frozenset({"TargetPlayer", "TargetOpponent"})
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
    "Endure": (TOKEN, "Creature", "Spirit"),
}
#: Whose token it is: no owner named, you, or you again inside an opponent's choice
#: ("target opponent may have you create": Terrapact Intimidator).
_MAKER = (None, "Controller", "OriginalController")
#: A target player's token, yours if you aim it so.
_AIMED_MAKER = ("Player", "DeclaredPlayer")
#: What fills your graveyard as it resolves (CR 701.25a surveil, 701.62a manifest
#: dread; connive draws, then discards: CR 701.50a).
_FILLS = frozenset({"Surveil", "ManifestDread", "Connive"})
#: What takes cards out of your library to choose among them: the rest may go to
#: your graveyard by a move phase writes as from nowhere, or from the graveyard.
_LOOKED_AT = frozenset({"Dig", "RevealTop", "SearchLibrary"})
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
#: (Devour is read where phase types it, as a sacrifice of what the card names:
#: Famished Worldsire devours lands.)
_SACRIFICES_FOR = frozenset({"Casualty", "Emerge", "Exploit"})
#: The keywords that discard the card itself as their cost (CR 702.29a, 702.29e).
_DISCARDS_ITSELF = frozenset({"Cycling", "Typecycling"})
#: The effects a target of any player's is given for its good.
_GIVES = frozenset({"GenericEffect", "Pump", "PutCounter", "DoublePT"})
#: An effect that ends or sends away what it is done to ...
_ENDS = frozenset({"Destroy", "Sacrifice", "Bounce", "ChangeZone"})
#: The permanent a trigger watched, as its effect names it.
_WATCHED = frozenset({"EventTarget", "TriggeringSource", "SelfRef"})
#: The effects that cost you what they do to you: "unless" there is enough.
_COSTS_YOU = frozenset({"Discard", "LoseLife", "Sacrifice"})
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
#: A keyword a spell is cast by, so a card that is no creature has it too.
_CAST_BY = frozenset({"Convoke"})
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
    #: what a search finds is put onto the battlefield: a land there is extra mana
    to_field: bool = False
    #: the effect is on a land: mana it gives the land is the land's own
    on_land: bool = False
    #: a token's own ability
    token: bool = False
    #: the ability has named a creature of yours as its target
    of_yours: bool = False
    #: the ability does its target good
    helps: bool = False
    #: the condition spares you a loss: "unless there are five or more"
    spares: bool = False
    #: whose the trigger's player is
    triggering: str = ""
    #: under a grant to another permanent: "itself" there is not this card
    lent: bool = False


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
        if at.lent and facts.get("about") == ITSELF:
            return
        self.wants[WantLink(self.tree.name, at.unit, form, event, **facts)] = None

    def supply(
        self, at: _At, how: str, thing: str, marks: tuple[str, ...] = ()
    ) -> None:
        link = SupplyLink(self.tree.name, at.unit, how, thing, marks=marks)
        self.supplies[link] = None

    def rows(
        self, at: _At, form: str, event: str, filt: object, whose: str = ""
    ) -> None:
        """One want a thing the filter names; ``whose``: the side of a filter that
        names none. A card outside the battlefield is asked for where it is."""
        self.greatest(at, form, filt)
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

    def greatest(self, at: _At, form: str, filt: object) -> None:
        """ "A creature you control with the greatest power" asks for a big one."""
        if not any(leaf.whose == YOURS for leaf in _leaves(filt)):
            return
        if any(
            tag_of(q) == "PropertyAggregate" and _get(q, "property") == "Power"
            for p in list_field(filt, "properties")
            if tag_of(p) == "PtComparison" and _get(p, "stat") == "Power"
            for q in iter_typed_nodes(p)
        ):
            self.want(at, form, POWER, thing="Creature")

    def kin(self, at: _At, filt: object) -> None:
        """One want a creature type of yours a filter names, and nothing else of
        it."""
        for leaf in _leaves(filt):
            if leaf.whose == YOURS and leaf.about == OTHERS and _is_kind(leaf.thing):
                self.want(at, HELPS, HAVE, thing=leaf.thing, whose=YOURS)

    # ── a trigger ──
    def trigger(self, trig: object, at: _At) -> None:
        if not isinstance(trig, TypedMirrorNode):
            return
        watched = trigger_watched(trig)
        event = self._trigger_event(trig)
        player = _get(trig, "valid_target")
        whose = _player(player) if player is not None else ANYONE
        paid = _words(trig).split()  # its colours are no amount
        if event == CAST and "ManaSpentToCast" in paid and "DistinctColors" not in paid:
            for leaf in _leaves(watched) or [_Leaf(ANY_THING, whose)]:
                self.want(at, WATCH, SPENT, thing=leaf.thing, marks=leaf.marks)
        mode = _words(_get(trig, "mode"))
        if mode.startswith("TokenCreated") and whose != THEIRS:
            self.want(at, WATCH, TOKEN_MADE, thing=TOKEN, marks=(TOKEN,))
        if mode.startswith("ManaExpend"):
            asked = _get(trig, "expend_threshold")
            self.want(at, WATCH, EXPEND, marks=(f"Cmc:GE:{asked}",))
        if "Saddle" in mode and tag_of(watched) == "SelfRef":
            self.want(at, HELPS, HAVE, thing="Mount")
        paid_off = _pays_you(_get(trig, "execute"))
        if event == LEAVES and tag_of(watched) == "SelfRef" and paid_off:
            self.want(at, WATCH, LEFT_FOR_YOU, about=ITSELF)
        if event == "becomes_target" and _is_theirs(_get(trig, "valid_source")):
            whose = THEIRS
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
        elif (event == "becomes_target" and whose == THEIRS) or (
            event == COUNTERS and "ore" in _words(_get(trig, "counter_filter"))
        ):
            pass  # an opponent's spell or ability; a Saga's lore counter (CR 715.3a)
        elif event == "becomes_target" and _ends_it(_get(trig, "execute")):
            pass  # "... destroy that creature": nothing you aim for
        elif event == CAST or _leaves(watched):
            self.rows(at, WATCH, event, watched)
        clauses = list_field(trig, "zone_change_clauses")
        moves = trigger_zone_changes(trig)
        for clause, (origin, to) in zip(clauses, moves, strict=False):
            if moved := _moved(
                origin, to
            ):  # "... dies or a card leaves your graveyard"
                self.rows(at, WATCH, moved, _get(clause, "valid_card"))
        dies = event == DIES and tag_of(watched) == "SelfRef"
        at = replace(at, triggering=whose)
        self.walk(_get(trig, "execute"), replace(at, form=COUNT, dead=dies))
        condition = _get(trig, "condition")
        if _stuns_itself(_get(trig, "execute")):  # "if you control no other ..."
            for one in iter_typed_nodes(condition):
                if tag_of(one) in _COUNTED:
                    self.kin(at, _get(one, "filter"))
        self.walk(condition, replace(at, form=IF))
        limit = replace(at, form=IF, player=whose if event == CAST else YOURS)
        self.walk(_get(trig, "constraint"), limit)

    @staticmethod
    def _trigger_event(trig: TypedMirrorNode) -> str:
        event = trigger_def_event(trig)
        if event != "changes_zone":
            return _EVENTS.get(event, event)
        origin, to = _get(trig, "origin"), _get(trig, "destination")
        if moved := _moved(origin, to):
            return moved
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
        if tag == "Cost" and X in list_field(node, "shards") and at.side != THEIRS:
            self.want(at, NEEDS, MANA, thing=X)  # an ability's or a trigger's {X}
        if tag == "Sacrifice":
            self.sacrifice(filt, at)
        elif tag == "Discard":
            thing = next((leaf.thing for leaf in _leaves(_get(node, "filter"))), CARD)
            about = ITSELF if _get(node, "self_ref") else OTHERS
            self.want(at, PAYS, DISCARD, thing=thing, about=about)
            self.supply(at, PUTS, A_DISCARD if about == OTHERS else ITS_CARD)
            self.supply(at, DOES, DISCARDS)
        elif tag in ("CollectEvidence", "Forage") or (
            tag == "Exile" and _get(node, "zone") == "Graveyard"
        ):
            self.supply(at, DOES, TAKES_OUT)
        elif tag == "Behold":
            self.rows(at, PAYS, BEHOLD, filt, YOURS)
        elif tag == "TapCreatures":
            self.rows(at, PAYS, TAP, filt, YOURS)
            self.supply(at, DOES, TAPS)
        elif tag == "RemoveCounter" and "P1P1" in _words(_get(node, "counter_type")):
            if any(
                leaf.whose == YOURS and leaf.about == OTHERS for leaf in _leaves(filt)
            ):  # "remove a +1/+1 counter from a creature you control:"
                self.want(at, PAYS, COUNTERS)
        elif tag == WATERBEND:
            self.want(at, PAYS, TAP, thing=_TAPS_FOR[tag], marks=(WATERBEND,))
            self.supply(at, DOES, TAPS)
        elif tag == "Exile" and _get(node, "zone") is None:
            self.rows(at, PAYS, EXILE, filt, YOURS)
        elif tag == "ExileMaterials":
            self.rows(at, PAYS, EXILE, _get(node, "materials"), YOURS)
        for name in ("cost", "costs", "data", "options", "alternatives"):
            self.cost(_get(node, name), at)

    def sacrifice(self, filt: object, at: _At) -> None:
        """A sacrifice of yours, paid or done: a want, and the supply its things
        name; the card itself is only a card put into its graveyard."""
        bargain = BARGAIN in self.tree.card_keywords
        for leaf in _leaves(filt):
            if leaf.about == ITSELF:
                self.want(at, PAYS, SACRIFICE, about=ITSELF)
                if not at.token:  # a token is no card (CR 111.6)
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
        if tag == "ManifestDread" and self._manifested_by_them(at):
            return
        if tag == "Populate" or (
            tag == "CopyTokenOf"
            and any(TOKEN in leaf.marks and leaf.whose != THEIRS for leaf in leaves)
        ):
            self.want(at, NEEDS, TOKEN_MADE, thing=TOKEN, marks=(TOKEN,))
        self._made(node, tag, leaves, at)
        self._put(node, tag, target, at)
        self._done(node, tag, leaves, at)
        if (
            tag == "SetTapState"
            and "Untap" in _words(_get(node, "state"))
            and "All" in _words(_get(node, "scope"))
            and any(leaf.whose == YOURS and leaf.thing != LAND for leaf in leaves)
        ):  # "untap all creatures you control" helps every one
            self.rows(at, HELPS, HAVE, target)
        if tag == "EachSourceDealsDamage":
            self.kin(at, _get(node, "sources"))
            if any("Modified" in f.marks for f in _leaves(_get(node, "sources"))):
                self.rows(at, HELPS, HAVE, _get(node, "sources"))
        if tag == "Sacrifice":
            if tag_of(target) == "SelfRef":
                self.supply(at, PUTS, ITS_CARD)
            elif tag_of(target) == "ParentTarget" and at.of_yours:
                self.want(at, PAYS, SACRIFICE, thing="Creature")  # "then sacrifice it"
                self.supply(at, DOES, SACRIFICES)
            elif not at.side and not at.aimed and _yours_to_give(target):
                self.sacrifice(target, at)
        elif tag in _MASS_LIFTS and any(leaf.whose == YOURS for leaf in leaves):
            self.rows(at, HELPS, HAVE, target)
        elif tag in _MASS_LIFTS and _lifts_whom_you_aim_at(node, target):
            for leaf in leaves:
                self.want(at, HELPS, HAVE, thing=leaf.named, marks=leaf.marks)
        elif tag == "Behold":
            self.rows(at, PAYS, BEHOLD, _get(node, "filter"), YOURS)
        elif (
            tag == "CopySpell"
            and tag_of(target) != "SelfRef"
            and not self._copies_an_ability(node)
        ):
            self.want(at, NEEDS, COPIED, thing=INSTANT_SORCERY)
        self._aimed(node, tag, target, leaves, at)
        beside = {
            "Fight": ("subject",),
            "Token": ("attach_to",),
            "CopyTokenOf": ("target",),
            "EachDealsDamageEqualToPower": ("sources", "extra_source"),
        }
        for name in beside.get(tag, ()):
            self._aim_yours(_get(node, name), at)
        if tag in _NO_TARGET and tag != "CopyTokenOf":
            return
        any_creature = _or_any_creature(target)
        for leaf in leaves:
            away = any(z != "Battlefield" for z in leaf.zones)
            if away or leaf.about == ITSELF:
                continue
            kept = leaf.thing in ("Artifact", "Enchantment")
            if (kept and any_creature) or (tag == "CopyTokenOf" and not kept):
                continue  # any creature will do; a copied creature is an aim
            given = leaf.whose == ANYONE and tag in _GIVES and not _harms(node)
            if leaf.whose == YOURS or (given and _is_kind(leaf.thing)):
                self.want(at, NEEDS, TARGET, thing=leaf.thing, marks=leaf.marks)

    def _manifested_by_them(self, at: _At) -> bool:
        """ "Its controller manifests dread" after a removal or a counter of theirs,
        or the owner of a card you exiled."""
        effects = self.unit.effects if self.unit is not None else ()
        return at.side == THEIRS or any(
            tag_of(e.node) in ("Counter", "Destroy") for e in effects
        )

    def _aimed(
        self,
        node: TypedMirrorNode,
        tag: str,
        target: object,
        leaves: list[_Leaf],
        at: _At,
    ) -> None:
        """What the effect's target is to a crime (CR 700.13), and to a creature of
        yours that pays when it is targeted."""
        found = tag == "SearchLibrary" or _get(node, "origin") in ("Library", "Hand")
        good = (tag in _GIVES and not _harms(node) and _good_counter(node)) or (
            tag == "SetTapState"
            and "Untap" in _words(_get(node, "state"))
            and "All" not in _words(_get(node, "scope"))
        )
        if tag == "ExchangeControl" and any(
            leaf.whose == THEIRS for leaf in _leaves(_get(node, "target_b"))
        ):
            self.supply(at, DOES, A_CRIME)
        players = [_get(node, name) for name in ("player", "owner")]
        aimed_at = tag != "GainLife" and any(_is_a_target_player(p) for p in players)
        crime = aimed_at or self._is_a_crime(
            tag, target, leaves, found=found, good=good
        )
        if crime and not self._only_draws_for(tag, target):
            self.supply(at, DOES, A_CRIME)
        speaks = {"Instant", "Sorcery"} & set(self.tree.card_types)
        if speaks and tag in _ANY_TARGET and tag_of(target) == "Any" and not found:
            self.supply(at, DOES, AIMS_AT_ANY)  # "any target" (CR 115.4)
        mass = (
            tag.endswith("All")
            or "All" in _words(_get(node, "scope"))
            or _get(target, "controller") == "ScopedPlayer"
        )
        for leaf in leaves:
            body = leaf.thing in ("Creature", "Permanent") or _is_kind(leaf.thing)
            if tag in _NO_TARGET or mass or leaf.about != OTHERS or not body:
                continue
            if tag == "Counter" or found or _elsewhere(target):
                continue  # a creature spell, a creature card: no creature
            spell = (
                self.unit is not None
                and self.unit.kind == "Spell"
                and (self.unit.origin == "ability")
            )
            if leaf.whose == YOURS or (spell and good and leaf.whose == ANYONE):
                self.supply(at, DOES, AIMS)
                if spell:
                    self.supply(at, DOES, AIMS_A_SPELL)
            if spell and speaks:
                self.supply(at, DOES, AIMS_AT_ANY)

    def _only_draws_for(self, tag: str, target: object) -> bool:
        """ "Target player draws" with no loss beside it: nobody gives an opponent
        cards, so it is aimed at you."""
        if tag != "Draw" or tag_of(target) != "Player":
            return False
        effects = self.unit.effects if self.unit is not None else ()
        return not any(tag_of(e.node) in _LOSSES for e in effects)

    @staticmethod
    def _is_a_crime(
        tag: str, target: object, leaves: list[_Leaf], *, found: bool, good: bool
    ) -> bool:
        """Whether the effect targets an opponent, what they control or a card in
        their graveyard (CR 700.13): a player inside the filter is a target, and what
        only helps its target is aimed at nobody's opponent."""
        if found:
            return False
        arms = list_field(target, "filters") or [target]
        if any(_get(arm, "controller") in _PLAYER_INSIDE for arm in arms):
            return tag not in _MASS_LIFTS
        if tag in _NO_TARGET:
            return False
        if good and not any(leaf.whose == THEIRS for leaf in leaves):
            return False
        return tag_of(target) in ("Any", "Player", "StackSpell", "Opponent") or any(
            leaf.whose != YOURS
            and leaf.about == OTHERS
            and "Exile" not in leaf.zones  # no permanent, no card buried
            for leaf in leaves
        )

    def _aim_yours(self, filt: object, at: _At) -> None:
        """A creature of yours the effect targets beside its ``target``: the one that
        fights or bites, the one a token copies or is attached to."""
        for leaf in _leaves(filt):
            body = leaf.thing in ("Creature", "Permanent") or _is_kind(leaf.thing)
            if leaf.whose != YOURS or leaf.about != OTHERS or not body:
                continue
            if _elsewhere(filt):
                continue
            self.supply(at, DOES, AIMS)
            if self.unit is None or self.unit.kind != "Spell":
                continue
            if self.unit.origin == "ability":
                self.supply(at, DOES, AIMS_A_SPELL)
                if {"Instant", "Sorcery"} & set(self.tree.card_types):
                    self.supply(at, DOES, AIMS_AT_ANY)

    def _copies_an_ability(self, node: TypedMirrorNode) -> bool:
        """A copy of an activated or triggered ability (CR 707.10), no spell: phase
        types it ``CopySpell`` too."""
        unit = self.unit
        if unit is None:
            return False
        source = tag_of(_get(unit.node, "valid_source"))
        if isinstance(_get(unit.node, "mode"), MirrorVariant):
            return True  # a trigger phase leaves untyped says of no spell it copies
        return source == "StackAbility" or bool(unit_copied_ability_kind(unit, node))

    def _made(
        self, node: TypedMirrorNode, tag: str, leaves: list[_Leaf], at: _At
    ) -> None:
        """The tokens and face-down creatures an effect makes for you."""
        made: list[str] = list(_MADE.get(tag, ()))
        owner = tag_of(_get(node, "owner")) if tag == "Token" else None
        yours = owner in _MAKER or (owner in _AIMED_MAKER and at.side != THEIRS)
        if tag == "Token" and yours:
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
        theirs = "Aura" in made and self._put_on_theirs(node, at)
        for thing in made:
            self.supply(at, MAKES, thing, (ON_THEIRS,) if theirs else ())

    def _put_on_theirs(self, node: TypedMirrorNode, at: _At) -> bool:
        """An Aura token on an opponent's creature: attached to one they control,
        or a weakening Role on a creature that is not the card."""
        onto = _get(node, "attach_to")
        whose = _get(onto, "controller")
        if whose in ("Opponent", "ScopedPlayer"):
            return True
        if whose == "You" or _get(node, "name") != _WEAKENING_ROLE:
            return False
        unit = self.unit
        itself = (  # "when this creature enters, ... attached to it"
            unit is not None
            and unit.origin == "trigger"
            and tag_of(_get(unit.node, "valid_card")) == "SelfRef"
            and _get(_get(unit.node, "execute"), "effect") is node
            and tag_of(onto) != "Typed"  # no target of its own: the card
        )
        return not itself

    def _put(self, node: TypedMirrorNode, tag: str, target: object, at: _At) -> None:
        """What an effect puts into your graveyard, and what comes back from it."""
        whom = tag_of(target)
        drew = whom in ("ParentTarget", "DeclaredPlayer") and self._loots_you()
        if tag in ("Discard", "DiscardCard") and (whom == "Controller" or drew):
            if at.side == THEIRS:
                return
            self.supply(at, DOES, DISCARDS)
            if at.paid:
                self.want(at, PAYS, DISCARD, thing=CARD)
            self.supply(at, PUTS, A_CARD)
        elif tag == "Mill" and at.side != THEIRS:
            if whom in ("Controller", "Player", "ScopedPlayer", "DeclaredPlayer", None):
                self.supply(at, PUTS, A_CARD)
        elif tag in _FILLS or (tag == "Dig" and _names_graveyard(node)):
            self.supply(at, PUTS, A_CARD)
        elif tag in ("ChangeZone", "ChangeZoneAll", "Bounce", "BounceAll"):
            if self._leaves_the_rest(node, target, at):
                self.supply(at, PUTS, A_CARD)
                return
            zones = [z for leaf in _leaves(target) for z in leaf.zones]
            origin = _get(node, "origin") or next(iter(zones), None)
            to = _get(node, "destination")
            back = to in ("Hand", "Battlefield", "Library") or tag.startswith("Bounce")
            mine = any(leaf.whose == YOURS for leaf in _leaves(target))
            taken = back or mine
            gone = at.side == THEIRS or (at.dead and whom == "SelfRef")
            if origin == "Graveyard" and taken and not gone:
                self.supply(at, DOES, TAKES_OUT)
            if origin == "Graveyard" and back:
                if whom != "SelfRef":
                    self.rows(at, RETURNS, GRAVEYARD, target, YOURS)
                elif not at.dead:
                    self.want(at, RETURNS, GRAVEYARD, about=ITSELF)
            lands = any(leaf.thing == LAND for leaf in _leaves(target))
            if to == "Battlefield" and origin in ("Library", "Hand") and lands:
                self.supply(at, DOES, LAND)

    def _loots_you(self) -> bool:
        """ "Target player draws, then discards" with no loss beside it is yours."""
        effects = self.unit.effects if self.unit is not None else ()
        return any(
            tag_of(e.node) == "Draw" and tag_of(target_of(e.node)) == "Player"
            for e in effects
        ) and not any(tag_of(e.node) in ("LoseLife", "Sacrifice") for e in effects)

    def _leaves_the_rest(self, node: TypedMirrorNode, target: object, at: _At) -> bool:
        """A choice among cards taken from your library, the others to your
        graveyard: a search that buries, or a split whose kept pile phase types as
        moved out of the graveyard."""
        effects = self.unit.effects if self.unit is not None else ()
        looked = [e.node for e in effects if tag_of(e.node) in _LOOKED_AT]
        if not looked or at.side == THEIRS:
            return False
        if any(
            _get(n, name) is not None and _player(_get(n, name)) != YOURS
            for n in looked
            for name in ("player", "target_player")
        ):
            return False
        to, origin = _get(node, "destination"), _get(node, "origin")
        if to == "Graveyard":
            return origin in (None, "Library")
        return (
            to == "Hand" and origin == "Graveyard" and tag_of(target) == "ParentTarget"
        )

    def _done(
        self, node: TypedMirrorNode, tag: str, leaves: list[_Leaf], at: _At
    ) -> None:
        """Life, mana, a land, a tap of yours."""
        if tag == "Draw":
            who = target_of(node)
            theirs = tag_of(who) == "ParentTargetController" or _player(who) == THEIRS
            theirs |= tag_of(who) == "TriggeringPlayer" and at.triggering == THEIRS
            if at.side != THEIRS and not theirs:
                self.supply(at, DOES, A_DRAW)
        elif tag == "Forage":  # three cards exiled, or a Food (CR 701.61a)
            self.supply(at, DOES, TAKES_OUT)
            self.want(at, PAYS, SACRIFICE, thing="Food")
        elif tag == "RollDie":
            self.supply(at, DOES, A_ROLL)
        elif tag in ("MultiplyCounter", "Proliferate", "MoveCounters"):
            self.want(at, HELPS, COUNTERS)
        elif tag in ("PutCounter", "PutCounterAll", "AddPendingETBCounters"):
            theirs = bool(leaves) and all(leaf.whose == THEIRS for leaf in leaves)
            if not theirs and _words(_get(node, "counter_type")) == "P1P1":
                self.supply(at, DOES, A_COUNTER)
        if tag in _COUNTS_UP:
            self.supply(at, DOES, A_COUNTER)
        if tag == "Connive":
            self.supply(at, DOES, A_DRAW)
            self.supply(at, DOES, DISCARDS)
        if tag in ("Manifest", "Cloak", "ManifestDread"):
            self.supply(at, MAKES, FACE_DOWN)
        if tag == "GainLife":
            whom = _get(node, "player") or "Controller"
            chosen = tag_of(whom) in ("Player", "DeclaredPlayer")
            if _player(whom) == YOURS or (chosen and at.side != THEIRS):
                self.supply(at, DOES, LIFE)
        elif tag == "Mana":
            if self._only_turns_over(node):
                pass  # no more than the mana paid for it
            elif not at.on_land and LAND not in self.tree.card_types:
                self.supply(at, DOES, MANA)  # else it is the land drop's own
            self._only_for(list_field(node, "restrictions"), at)
        elif tag == "SearchLibrary":
            sought = _leaves(_get(node, "filter"))
            searcher = _get(node, "target_player")
            own = searcher is None or tag_of(searcher) == "Controller"
            land = sought and all(_is_land(leaf.thing) for leaf in sought)
            if own and land and at.to_field:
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

    def _only_for(self, restrictions: list, at: _At) -> None:
        """Mana that may be spent only on a kind of thing is a want of the kind."""
        for one in restrictions:
            if isinstance(one, str):
                if one in (_DOWN, _UP):
                    self.want(at, HELPS, HAVE, marks=("FaceDown",))
                if one == _UP:
                    self.want(at, HELPS, FACE_UP)
                if one == _DOOR:
                    self.want(at, HELPS, HAVE, thing="Room")
                continue
            if not isinstance(one, MirrorVariant):
                continue
            if one.key == "Any":
                self._only_for(one.inner, at)
                continue
            word = one.inner
            word = word if isinstance(word, str) else _get(word, "spell_type")
            if not isinstance(word, str):
                continue
            for part in word.replace(",", " ").split():
                if part in ("Instant", "Sorcery"):
                    self.want(at, HELPS, CAST, thing=INSTANT_SORCERY)
                elif part == "Noncreature":
                    self.want(at, HELPS, CAST, thing=CARD, marks=("Non:Creature",))
                elif part not in ("or", "and", "Spell", "Spells"):
                    self.want(at, HELPS, CAST, thing=part)

    def _only_turns_over(self, node: TypedMirrorNode) -> bool:
        """An ability that asks as much mana as it makes: a filter, no source."""
        unit = self.unit
        cost = _get(unit.node, "cost") if unit is not None else None
        if cost is None:
            return False
        asked = sum(
            (_get(n, "generic") or 0) + len(list_field(n, "shards"))
            for n in iter_typed_nodes(cost)
            if tag_of(n) == "Cost"
        )
        produced = _get(node, "produced")
        fixed = _get(_get(produced, "count"), "value")
        made = fixed if isinstance(fixed, int) else len(list_field(produced, "colors"))
        return 0 < made <= asked

    # ── an amount or a condition ──
    def amount(self, node: TypedMirrorNode, at: _At) -> bool:
        """One typed quantity: whether it was one (its parts are then read)."""
        tag = tag_of(node)
        filt = _get(node, "filter")
        named = _get(node, "player") or life_gained_by(node) or _get(node, "scope")
        whose = at.player if named is None else _player(named)
        if tag in _COUNTED:
            self.rows(at, at.form, HAVE, filt)
        elif (
            tag == "PropertyAggregate"
            and _get(node, "property") == "Power"
            and ("TriggeringBatch" in _words(_get(node, "source")))
        ):
            self.want(at, at.form, POWER, thing="Creature")  # those that attack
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
        elif tag == "DescendedThisTurn":
            self.want(at, at.form, GRAVEYARD, thing="Permanent", whose=whose)
        elif tag in _PLAYER_COUNTS:
            self.want(at, at.form, _PLAYER_COUNTS[tag], whose=whose)
        elif tag in ("CountersOnObjects", "CounterAddedThisTurn"):
            self.want(at, at.form, COUNTERS)
        elif (
            tag == "CountersOn"
            and tag_of(_get(node, "scope")) == "Recipient"
            and at.helps
        ):
            self.want(at, at.form, COUNTERS)  # "if it has a counter on it"
        elif tag == "LifeGained":
            self.want(at, at.form, LIFE_GAINED, whose=whose)
        elif tag == _ZONE_COUNT:
            self.rows(at, at.form, self._moved(node), filt)
        elif entries_turn(node) is not None:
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
        return out or [
            "Adventure" if "HasAdventure" in leaf.marks else leaf.thing
            for leaf in _leaves(_get(node, "filter"))
        ]

    @staticmethod
    def _moved(node: TypedMirrorNode) -> str:
        origin, to = _get(node, "from_"), _get(node, "to")
        if origin == "Graveyard":
            return LEAVES_GRAVEYARD
        if origin == "Battlefield":
            return DIES if to == "Graveyard" else LEAVES
        return ENTERS if to == "Battlefield" else GRAVEYARD

    def _gates_nothing(self) -> bool:
        """Whether all the unit does is "damage can't be prevented" (CR 615.12): nobody
        builds a deck for that, so its condition ("if you control a creature with power
        4 or greater": Wild Slash's first line) wants nothing."""
        effects = self.unit.effects if self.unit is not None else ()
        return bool(effects) and all(unpreventable(e.node) for e in effects)

    def condition(self, node: TypedMirrorNode, at: _At) -> None:
        tag = tag_of(node)
        if tag in _ASKS_FOR_ONE:
            self.rows(at, IF, HAVE, _get(node, "filter"))
        elif tag == "ZoneChangedThisWay":  # "if a Lesson card is milled this way"
            for leaf in _leaves(_get(node, "filter")):
                if leaf.thing == LESSON:
                    self.want(at, IF, HAVE, thing=LESSON)
        elif tag == "AttackersDeclaredCount":
            subject = _get(node, "subject")  # "you attack with a Pirate"
            many = _get(node, "comparator") == "GE" and (_get(node, "count") or 0) > 1
            mine = tag_of(subject) == "Controller" and _get(subject, "scope") == "You"
            if many and mine:  # "with three or more creatures"
                self.want(at, IF, HAVE, thing="Creature", whose=YOURS)
            for leaf in _leaves(_get(subject, "filter")):
                if _get(subject, "scope") == "You" and _is_kind_word(leaf.thing):
                    self.want(at, IF, HAVE, thing=leaf.thing, whose=YOURS)
        elif tag == "TargetMatchesFilter":
            for leaf in _leaves(_get(node, "filter")):
                big = any(m.startswith("Power:GE") for m in leaf.marks)
                if at.of_yours and big:  # "... if its power is 4 or greater"
                    self.want(at, IF, TARGET, thing="Creature", marks=leaf.marks)
                if at.helps and leaf.whose != THEIRS and _is_kind(leaf.thing):
                    self.want(at, IF, TARGET, thing=leaf.thing, marks=leaf.marks)
                counted = any(m.startswith("Counters:GE") for m in leaf.marks)
                p1p1 = counted and any("P1P1" in m for m in leaf.marks)
                if at.helps and leaf.whose != THEIRS and p1p1:
                    self.want(at, IF, COUNTERS)
        elif tag == "SourceIsTapped":
            self.want(at, IF, IS_TAPPED, about=ITSELF)
        elif tag == "HasCounters" and _a_counter(_get(node, "counters")):
            self.want(at, IF, COUNTERS, about=ITSELF)
        elif tag == "SourceIsEquipped":
            self.want(at, IF, HAVE, thing="Equipment", about=BEARER)
        elif tag == "SourceMatchesFilter" and any(
            "Attachment" in (tag_of(n) or "") for n in iter_typed_nodes(node)
        ):
            self.want(at, IF, HAVE, thing="Equipment")
        elif tag == "SourceMatchesFilter" and _asks_modified(_get(node, "filter")):
            self.want(at, IF, HAVE, thing="Creature", marks=(MODIFIED,))
        elif tag == _STORIED:
            self.want(at, IF, HAVE, thing=STORY)

    def solve(self, node: object, at: _At) -> None:
        """What a Case asks for before it is solved: a condition of its own shape."""
        if tag_of(node) != "ObjectCount":
            self.walk(node, at)
        elif _get(node, "comparator") not in ("EQ", "LE", "LT"):
            self.rows(at, IF, HAVE, _get(node, "filter"))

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
            theirs = is_each_other_player(scope) or any(
                w in _words(scope) for w in ("Opponent", "Owners")
            )
            at = replace(at, side=THEIRS if theirs else ANYONE)
        effect = _get(node, "effect")
        if isinstance(effect, TypedMirrorNode):
            at = self._ability(node, effect, at)
        if _get(node, "comparator") is not None:
            if _wants_none(node) and not (at.spares and _few(node)):
                return
            at = replace(at, form=IF)
        self.condition(node, at)
        if self.amount(node, at):
            return
        tag = tag_of(node)
        if tag == "Token":  # what stands under it is the token's own
            at = replace(at, token=True)
        if tag == "Not" and tag_of(_get(node, "condition")) == "SourceIsTapped":
            return  # "as long as it's untapped"
        if _get(node, "relation") is not None and _is_theirs(_get(node, "relation")):
            return  # "if an opponent controls more ... than you"
        if tag in ("PayCost", "EffectCost"):
            self.cost(_get(node, "cost") or node, at)
        self._keyword_given(node, tag, at)
        if tag_of(_get(node, "affected")) == "ParentTarget":
            at = replace(at, lent=True)
        if any(leaf.thing == LAND for leaf in _leaves(_get(node, "affected"))):
            at = replace(at, on_land=True)
        limits = _get(node, "mode") == "Raise" or _get(node, "max") is not None
        for name in type(node).__dataclass_fields__:
            if (name == "spell_filter" and limits) or (
                name == "count" and tag == "Sacrifice"
            ):
                continue  # a tax or a limit on them; how many are given up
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
        lands = [leaf.thing == LAND for leaf in _leaves(target)]
        at = replace(
            at,
            paid=price,
            of_yours=at.of_yours
            or any(
                leaf.whose == YOURS and leaf.thing == "Creature" and not leaf.zones
                for leaf in _leaves(target)
            ),
            on_land=at.on_land or (bool(lands) and all(lands)),
            spares=tag_of(effect) in _COSTS_YOU,
            helps=tag_of(effect) in (*_GIVES, "MultiplyCounter") and not _harms(effect),
            to_field=tag_of(effect) == "SearchLibrary" and _found_to_field(node),
        )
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
        if mode == "CastWithKeyword":
            self._cast_with(node, at)
        if mode == "CrewContribution" and any(
            "Saddle" in list_field(n, "actions")
            for n in iter_typed_nodes(_get(node, "mode").inner)
        ):
            self.want(at, HELPS, HAVE, thing="Mount")
        if mode == _LAND_DROP:
            self.supply(at, DOES, LAND)
        elif (
            mode == _GRAVEYARD_PERMISSION
            and tag_of(_get(node, "affected")) == "SelfRef"
        ):
            self.want(at, RETURNS, GRAVEYARD, about=ITSELF)
            self.supply(at, DOES, TAKES_OUT)

    def _cast_with(self, node: TypedMirrorNode, at: _At) -> None:
        """ "Spells you cast ... have cascade" (or convoke) asks for those spells."""
        given = _words(_get(node, "mode"))
        for leaf in _leaves(_get(node, "affected")):
            if leaf.whose != YOURS:
                continue
            self.want(at, HELPS, CAST, thing=leaf.named, marks=leaf.marks)
            if "Convoke" in given:
                self.want(at, HELPS, TAP, thing="Creature", marks=("Convoke",))

    def _child(self, name: str, value: object, tag: str | None, at: _At) -> None:
        if name == "unless_pay" and value is not None:
            for one in iter_typed_nodes(value):
                if _counts_yours(one):  # what you count sets the price
                    self.amount(one, at)
        if value is None or name == "unless_pay":
            return
        if name in _COSTS:
            if tag != "UnlessPay":  # "can't attack unless they pay": theirs to pay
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
            if not self._gates_nothing():
                self.walk(value, replace(at, form=IF))
        elif name == "affected":
            if any(
                leaf.whose == YOURS and leaf.about == OTHERS for leaf in _leaves(value)
            ):
                self.rows(at, HELPS, HAVE, value)
            for leaf in _leaves(value):
                if leaf.about == BEARER and _is_kind(leaf.thing):
                    self.want(at, HELPS, HAVE, thing=leaf.thing, about=BEARER)
        elif name == "spell_filter":
            self.rows(at, HELPS, CAST, value, YOURS)
            for prop in list_field(value, "properties"):
                if tag_of(prop) == "Targets":  # "if it targets a Mount"
                    for leaf in _leaves(_get(prop, "filter")):
                        if leaf.whose == YOURS and _is_kind_word(leaf.thing):
                            self.want(at, NEEDS, TARGET, thing=leaf.thing)
        elif name != "target" or tag != "Token":
            self.walk(value, at)

    def given(self, trig: object, at: _At) -> None:
        """A trigger an effect or a static gives: read as the card's own."""
        if is_dies_return_trigger(trig):
            self.supply(at, DOES, RETURNS_THE_DEAD)
        self.trigger(trig, at)


def _elsewhere(target: object) -> bool:
    """A target asked for outside the battlefield (or there and elsewhere)."""
    arms = list_field(target, "filters") or [target]
    zones = {
        zone
        for arm in arms
        for zone in (*filter_inzone_zones(arm), *filter_inanyzone_zones(arm))
    }
    return bool(zones - {"Battlefield"})


def _ends_it(execute: object) -> bool:
    """A trigger that destroys, sacrifices or sends away the permanent it watches."""
    effect = _get(execute, "effect")
    return tag_of(effect) in _ENDS and tag_of(_get(effect, "target")) in _WATCHED


def _is_a_target_player(node: object) -> bool:
    """ "Target player" or "target opponent" as the one an effect is done by."""
    if tag_of(node) == "Player" or node == "Player":
        return True
    return (
        tag_of(node) == "Typed"
        and _get(node, "controller") == "Opponent"
        and not list_field(node, "type_filters")
    )


def _pays_you(execute: object) -> bool:
    """A trigger's effect that does you good, done by you; of a choice, any one."""
    modes = list_field(execute, "mode_abilities")
    if modes and _get(execute, "player_scope") is None:
        return any(_pays_you(mode) for mode in modes)
    effect = _get(execute, "effect")
    if tag_of(effect) not in _PAYS_YOU or _get(execute, "player_scope") is not None:
        return False
    if tag_of(effect) == "Draw":
        return tag_of(target_of(effect)) == "Controller" or (
            target_of(effect) == "Controller"
        )
    return tag_of(effect) != "Token" or tag_of(_get(effect, "owner")) in _MAKER


def _stuns_itself(execute: object) -> bool:
    effect = _get(execute, "effect")
    return (
        tag_of(effect) == "PutCounter"
        and "stun" in _words(_get(effect, "counter_type")).lower()
        and tag_of(_get(effect, "target")) == "SelfRef"
    )


def _or_any_creature(target: object) -> bool:
    """A target of several kinds, one of them a creature with nothing asked of it."""
    if tag_of(target) != "Or":
        return False
    for arm in list_field(target, "filters"):
        leaves = _leaves(arm)
        if (
            len(leaves) == 1
            and leaves[0].thing == "Creature"
            and leaves[0].whose != THEIRS
            and all(m.startswith("Another") for m in leaves[0].marks)
        ):
            return True
    return False


def _counts_yours(node: object) -> bool:
    """A quantity that counts something of yours."""
    tag = tag_of(node)
    if tag == "PropertyAggregate":
        return True
    if tag in _COUNTED:
        return any(leaf.whose == YOURS for leaf in _leaves(_get(node, "filter")))
    if tag in ("GraveyardSize", "ZoneCardCount"):
        who = _get(node, "player") or _get(node, "scope")
        return who is None or _player(who) == YOURS
    return False


def _a_counter(counters: object) -> bool:
    """A +1/+1 counter, or any counter at all."""
    words = _words(counters)
    return "P1P1" in words or "Any" in words.split()


def _asks_modified(filt: object) -> bool:
    return any(MODIFIED in leaf.marks for leaf in _leaves(filt))


def _is_kind_word(thing: str) -> bool:
    return _is_kind(thing) or thing in ("Mount", "Vehicle")


def _is_word(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def target_of(node: TypedMirrorNode) -> object:
    """Who draws: the effect's player, you where phase names none."""
    return _get(node, "target") or _get(node, "player") or "Controller"


def _good_counter(node: TypedMirrorNode) -> bool:
    kind = _words(_get(node, "counter_type"))
    return kind in ("", "P1P1") or not kind.startswith(("M", "Stun", "stun"))


def _is_kind(thing: str) -> bool:
    return thing.lower() in CREATURE_SUBTYPES


def _yours_to_give(target: object) -> bool:
    """A sacrifice you make: not an opponent's, nor "that player"'s (Sheoldred)."""
    return _player(target) != THEIRS and _get(target, "controller") != "ScopedPlayer"


def _is_theirs(relation: object) -> bool:
    return "Opponent" in _words(relation)


def _moved(origin: object, to: object) -> str:
    """What a change of zone is to the graveyard: a card leaves it, a permanent dies, a
    card comes to it from elsewhere; else nothing."""
    if origin == "Graveyard":
        return LEAVES_GRAVEYARD
    if to == "Graveyard":
        return DIES if origin == "Battlefield" else GRAVEYARD
    return ""


def _harms(effect: TypedMirrorNode) -> bool:
    """A pump that lowers, a base power of nothing, or a grant that forbids: nothing to
    give your own. ("Can't be blocked", "can't lose the game" and "must be blocked"
    are.)"""
    lifts = [effect, *list_field(effect, "static_abilities")]
    low = any(
        _lowers(value)
        for node in lifts
        for name in ("power", "toughness", "modifications")
        for value in (_get(node, name),)
    )
    forbids = any(
        word.startswith(("Cant", "Must", "Minus"))
        and not word.startswith(("CantBe", "CantLose", "MustBe"))
        for word in _words(effect).split()
    )
    none = any(
        tag_of(change) == "SetPower" and _get(change, "value") == 0
        for node in lifts
        for change in list_field(node, "modifications")
    )
    return low or forbids or none


def _lowers(value: object) -> bool:
    """A power or toughness below nothing: a fixed amount, "-X", a count times -1."""
    if isinstance(value, list):
        return any(_lowers(one) for one in value)
    if not isinstance(value, TypedMirrorNode):
        return False
    return any(
        (isinstance(part, int) and part < 0)
        or (isinstance(part, str) and part.startswith("-"))
        for node in iter_typed_nodes(value)
        for name in type(node).__dataclass_fields__
        for part in (_get(node, name),)
    )


def _found_to_field(node: TypedMirrorNode) -> bool:
    """A search whose find is put onto the battlefield, by a later instruction."""
    if "Battlefield" in _words(_get(_get(node, "effect"), "split")):
        return True
    then = _get(node, "sub_ability")
    while then is not None:
        effect = _get(then, "effect")
        if (
            tag_of(effect) == "ChangeZone"
            and _get(effect, "destination") == "Battlefield"
        ):
            return True
        then = _get(then, "sub_ability")
    return False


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


def _few(node: TypedMirrorNode) -> bool:
    """ "Fewer than five", met until there are enough (never "none")."""
    value = _get(_get(node, "rhs"), "value")
    return isinstance(value, int) and value > (_get(node, "comparator") == "LT")


# ── a face, a card ────────────────────────────────────────────────────────────────
def _keywords(read: _Reader) -> None:
    """What a printed keyword wants and supplies."""
    tree = read.tree
    for name in dict.fromkeys(tree.card_keywords):
        at = _At(f"{tree.name}|kw:{name}")
        if name in _COUNTER_KEYWORDS:
            read.supply(at, DOES, A_COUNTER)
        if name in _TURNED_DOWN:
            read.supply(at, MAKES, FACE_DOWN)
        if name in _KEYWORD_LIST and (
            "Creature" in tree.card_types or name in _CAST_BY
        ):
            read.supply(at, HAS, name)
        if name == "Cycling":
            read.supply(at, DOES, A_DRAW)
        if name in _DISCARDS_ITSELF:
            read.supply(at, DOES, DISCARDS)
        if name == "Blitz":  # it draws a card when it dies (CR 702.152a)
            read.want(at, WATCH, DIES, about=ITSELF)
        if name == "Madness":
            read.want(at, WATCH, DISCARDED, about=ITSELF)
        if name == "Increment":
            read.want(at, WATCH, SPENT)
        if name in _FROM_THE_GRAVEYARD or name == "Delve":
            read.supply(at, DOES, TAKES_OUT)
        if name in _TAPS_FOR:
            marks = (name,) if name in ("Convoke", WATERBEND) else ()
            read.want(at, PAYS, TAP, thing=_TAPS_FOR[name], marks=marks)
            read.supply(at, DOES, TAPS)
        elif name in _SACRIFICES_FOR:
            read.want(at, PAYS, SACRIFICE, thing="Creature")
            read.supply(at, DOES, SACRIFICES)
        elif name in _BRINGS_A_BODY:
            read.supply(at, MAKES, TOKEN)
            read.supply(at, MAKES, "Creature")
        elif name in _FROM_THE_GRAVEYARD:
            read.want(at, RETURNS, GRAVEYARD, about=ITSELF)
        elif name in _DISCARDS_ITSELF:
            read.supply(at, PUTS, ITS_CARD)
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


#: The events a replacement of yours betters, and the want each is.
_REPLACED = {
    "AddCounter": COUNTERS,
    "GainLife": LIFE_GAINED,
    "Draw": DRAWN,
    "RollDice": ROLLED,
}


def _replaces(read: _Reader, node: TypedMirrorNode, at: _At) -> None:
    event = _get(node, "event")
    if event == "CreateToken" and _get(node, "token_owner_scope") != "Opponent":
        read.want(at, HELPS, TOKEN_MADE, thing=TOKEN, marks=(TOKEN,))
    elif replaces_what_a_player_gets(node):
        read.want(at, HELPS, COUNTERS_YOU_GET)
    elif event == "AddCounter" or (
        event in _REPLACED and "Opponent" not in _words(node)
    ):
        read.want(at, HELPS, _REPLACED[event])


def _read_face(tree: ConceptTree) -> _Reader:
    """Every want and supply of one face."""
    read = _Reader(tree)
    for index, unit in enumerate(tree.units):
        if unit.origin == "keyword":
            continue
        read.unit = unit
        _replaces(read, unit.node, _At(f"{tree.name}|{index}"))
        at = _At(f"{tree.name}|{index}")
        if unit.origin == "trigger":
            read.given(unit.node, at)
        else:
            read.walk(unit.node, at)
        if unit.kind == "Spell":
            for cost in unit.costs:
                read.cost(cost.node, at)
        if unit.origin == "replacement":
            for name in ("valid_card", "damage_source_filter"):
                read.kin(at, _get(unit.node, name))
        if _get(unit.node, "activation_zone") == "Graveyard":
            read.want(at, RETURNS, GRAVEYARD, about=ITSELF)
    read.unit = None
    for option in tree.card_flash_options:  # "has flash as long as ..."
        if option is not None:
            read.walk(option, _At(f"{tree.name}|flash", form=IF))
    if tree.solve_condition is not None:  # a Case's "To solve" (CR 720.3a)
        read.solve(tree.solve_condition, _At(f"{tree.name}|solve", form=IF))
    for name, quantity in tree.card_keyword_quantities:
        read.walk(quantity, _At(f"{tree.name}|kw:{name}"))
    _keywords(read)
    return read


def _is_links(
    tree: ConceptTree,
    read: _Reader,
    *,
    front: bool,
    value: float,
    aura: tuple[str, ...],
    colours: int,
    has_x: bool = False,
) -> Iterator[SupplyLink]:
    """What the face IS: its types, and a creature that wants its own end."""
    things = [*tree.card_types, *tree.card_subtypes]
    if LEGENDARY in tree.card_supertypes:
        things.append(LEGENDARY)
    if {"Instant", "Sorcery"} & set(tree.card_types):
        things.append(INSTANT_SORCERY)
    if "Creature" not in tree.card_types:
        things.append(NONCREATURE)
    if front and colours > 1:
        things.append(MULTICOLOURED)
    if any(w.event == DIES and w.about == ITSELF for w in read.wants):
        things.append(PAID_FOR_DEATH)
    if any(w.form == RETURNS and w.about == ITSELF for w in read.wants):
        things.append(WORKS_THERE)
    for thing in things:
        yield SupplyLink(
            card=tree.name,
            unit=f"{tree.name}|type",
            how=IS,
            thing=thing,
            front=front,
            mana_value=value if front else None,
            power=tree.power if front else None,
            marks=aura
            if thing == "Aura"
            else (WITH_X,)
            if has_x and thing == INSTANT_SORCERY
            else (),
        )


def _aura_marks(card: dict) -> tuple[str, ...]:
    """What the card's Aura does to a permanent, from the locks', the taps', the takes'
    and the departures' own links, and from its enchant line."""
    locks = {link.what for link in card_lock_links(card)}
    marks = [BLANKS] if ABILITIES in locks else []
    if card_tap_links(card) or locks & {ATTACK, BLOCK, BOTH}:
        marks.append(KEEPS_DOWN)
    if card_take_links(card):
        marks.append(TAKES)
    auras = [t for t in trees_for(dict(card)) if "Aura" in t.card_subtypes]
    if any(_weakens(tree) for tree in auras):
        marks.append(WEAKENS)
    lines = [t.card_enchant_filter for t in auras if t.card_enchant_filter is not None]
    if any(_is_land(leaf.thing) for line in lines for leaf in _leaves(line)):
        marks.append(ON_A_LAND)
    if any(tag_of(line) == "Player" for line in lines):
        marks.append(ON_A_PLAYER)
    if lines and not any(
        leaf.thing in ("Creature", "Permanent") or _is_kind(leaf.thing)
        for line in lines
        for leaf in _leaves(line)
    ):
        marks.append(ON_NO_CREATURE)
    verbs = {link.verb for link in card_leave_links(card) if removes(link)}
    return (*marks, *(f"{REMOVES}:{verb}" for verb in sorted(verbs)))


def _weakens(tree: ConceptTree) -> bool:
    """A static that lowers the creature the Aura is on."""
    return any(
        _lowers(node)
        for unit in tree.units
        if any(leaf.about == BEARER for leaf in _leaves(_get(unit.node, "affected")))
        for node in list_field(unit.node, "modifications")
    )


def _printed_cost(card: dict) -> str:
    """The cost the card is cast for: its own, else its front face's."""
    faces = card.get("card_faces") or ({},)
    return str(card.get("mana_cost") or faces[0].get("mana_cost") or "")


def _colours(card: dict) -> int:
    """How many colours the card has as it is cast (CR 105.2, 712.8)."""
    faces = card.get("card_faces") or ({},)
    return len(card.get("colors") or faces[0].get("colors") or ())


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
        supplies += _is_links(
            tree,
            read,
            front=is_front,
            value=value,
            aura=aura,
            colours=_colours(card),
            has_x="{X}" in _printed_cost(card),
        )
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
        and all(
            mark.split(":")[3:] in ([], row["counters"])
            for mark in link.marks
            if "counters" in row and mark.startswith("Counters:")
        )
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
        and ("marked" not in row or _marked(link.marks, row["marked"]))
        and (link.mana_value or 0) >= row.get("mana_value_at_least", 0)
        and (link.power or 0) >= row.get("power_at_least", 0)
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
                _supply_fits(row, link)
                and set(row.get("also", ())) <= types
                and not set(row.get("never", ())) & types
                for row in kind["supplies"]
            )
        ]
        named = {link.thing for link in wanted}
        if "group" in kind and not (
            kind["group"] in named or set(table["groups"][kind["group"]]) <= named
        ):
            wanted = []  # one of the group's types alone is not the group
        if kind.get("lists") == BY_KEYWORD:
            asked = {
                mark.partition(":")[2]
                for link in wanted
                for mark in link.marks
                if mark.startswith("WithKeyword:")
            }
            out += [KindEntry(kind["kind"], k, WANT) for k in sorted(asked)]
            held = {link.thing for link in given} - asked
            out += [KindEntry(kind["kind"], k, SUPPLY) for k in sorted(held)]
        elif kind.get("lists") == BY_CREATURE_TYPE:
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
