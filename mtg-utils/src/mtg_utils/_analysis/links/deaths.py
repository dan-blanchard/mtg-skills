"""The "a creature dies" family: links and waits read off a card's trees.

CR 700.4: "The term dies means 'is put into a graveyard from the battlefield.'"

* :func:`death_links` — every way a card's own text can put a creature into a
  graveyard from the battlefield, each a :class:`DeathLink` with the facts that
  make it strong or weak: the route and its rule, certain or needing a big
  enough number, whose creature, one or all, cost or effect, how it is
  delivered, whether it repeats.
* :func:`death_waits` — every trigger of the card that waits for a creature
  dying (or being sacrificed), a :class:`DeathWait` with whose creature it
  watches.
* :func:`feeds` — whether a link can make the creature a wait watches die.

Nothing here rules a card in or out. The rows are rules steps and phase
vocabulary, each checked against ``rules-lookup``; no row names a card.
:data:`EFFECT_ROUTES`, :data:`UNREAD_DEATH_EFFECTS` and :data:`NO_DEATH_EFFECTS`
partition phase's closed ``Effect`` enum (the roster gate in
``test_links_deaths``).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from mtg_utils._analysis._subtypes import LAND_SUBTYPES, subtype_card_type
from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.lanes._shared import sacrificing_side
from mtg_utils._card_ir.crosswalk.boosts import named_object, object_recipient
from mtg_utils._card_ir.crosswalk.reads import (
    acts_on_a_group,
    amount_factor,
    cast_with_keyword_name,
    corrected_scope,
    cost_mana_value,
    counter_kind_any,
    effect_conditional,
    effect_decided_by_another,
    effect_owner_player_scope,
    filter_can_name_creature,
    filter_controller,
    filter_core_types,
    filter_predicates,
    filter_subtypes,
    has_fixed_count,
    has_structural_legend_rule_off,
    iter_cost_leaves,
    iter_static_defs,
    list_field,
    memo_on,
    negative_pt_field,
    or_arms,
    pt_mod_signs,
    sacrifices_every_match,
    static_affected,
    tag_of,
    trigger_zone_changes,
    unit_repeats,
)
from mtg_utils._card_ir.mirror.runtime import MirrorVariant, TypedMirrorNode
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptNode, ConceptTree

#: route -> (rule, certain). Every route ends in CR 700.4 ("dies" means "is put
#: into a graveyard from the battlefield"). A route is certain when the
#: instruction itself moves the creature there, and uncertain when a
#: state-based action does it only if a number is big enough.
ROUTES: dict[str, tuple[str, bool]] = {
    # 701.8a: "To destroy a permanent, move it from the battlefield to its
    # owner's graveyard."
    "destroy": ("CR 701.8a + 700.4", True),
    # 701.21a: "To sacrifice a permanent, its controller moves it from the
    # battlefield directly to its owner's graveyard."
    "sacrifice": ("CR 701.21a + 700.4", True),
    # A move from the battlefield to a graveyard is the definition itself.
    "move": ("CR 700.4", True),
    # 704.5g: a creature with damage marked on it at least equal to its
    # toughness "has been dealt lethal damage and is destroyed".
    "damage": ("CR 704.5g + 701.8a + 700.4", False),
    # 701.14a: "Each of those creatures deals damage equal to its power to the
    # other creature."
    "fight": ("CR 701.14a + 704.5g + 700.4", False),
    # 704.5f: "If a creature has toughness 0 or less, it's put into its
    # owner's graveyard."
    "shrink": ("CR 704.5f + 700.4", False),
    # 704.5j, the legend rule: "If two or more legendary permanents with the
    # same name are controlled by the same player, that player chooses one of
    # them, and the rest are put into their owners' graveyards." Only when the
    # copy is of a legendary creature that player controls.
    "legend": ("CR 704.5j + 700.4", False),
    # Damage to a permanent that is no creature removes counters, and a
    # state-based action puts the permanent with none left into its owner's
    # graveyard. Read only by the wider walk (:func:`leave_links`).
    # 120.3c: "Damage dealt to a planeswalker causes that many loyalty counters
    # to be removed from that planeswalker." 704.5i: "If a planeswalker has
    # loyalty 0, it's put into its owner's graveyard."
    "loyalty": ("CR 120.3c + 704.5i + 700.4", False),
    # 120.3h: "Damage dealt to a battle causes that many defense counters to be
    # removed from that battle." 704.5v: "If a battle has defense 0 and it
    # isn't the source of an ability that has triggered but not yet left the
    # stack, it's put into its owner's graveyard."
    "defense": ("CR 120.3h + 704.5v + 700.4", False),
}

#: The routes indestructible does not stop. 702.12b: "A permanent with
#: indestructible can't be destroyed. Such permanents aren't destroyed by lethal
#: damage, and they ignore the state-based action that checks for lethal damage."
#: 701.8b: a permanent "put into its owner's graveyard for any other reason ...
#: hasn't been 'destroyed'" — a sacrifice (701.21a: "Sacrificing a permanent
#: doesn't destroy it"), a direct move, toughness 0 (704.5f) and the legend rule
#: (704.5j) all still put it there, and so do loyalty 0 (704.5i) and defense 0
#: (704.5v). A fight is damage.
PAST_INDESTRUCTIBLE: frozenset[str] = frozenset(
    {"sacrifice", "move", "shrink", "legend", "loyalty", "defense"}
)

#: The routes that only ever kill a creature: lethal damage and toughness 0
#: are state-based actions on creatures (CR 704.5g, 704.5f), and only
#: creatures fight (CR 701.14a).
_CREATURE_ROUTES: frozenset[str] = frozenset({"damage", "fight", "shrink"})

#: The permanent types besides a creature that damage can be dealt to, and the
#: route by which enough of it puts one into a graveyard.
DAMAGE_ROUTES: dict[str, str] = {"Planeswalker": "loyalty", "Battle": "defense"}

#: A damage target phase names with a tag of its own, and the noncreature
#: permanents it can be. CR 115.4: "any target" "may be creatures, players,
#: planeswalkers, or battles."
_DAMAGE_TARGET_TAGS: dict[str, tuple[str, ...]] = {
    "Any": ("Planeswalker", "Battle"),
    "AttackedPlayerOrPlaneswalker": ("Planeswalker",),
}

#: phase effect tag -> (route, reach). The reach is the tag's own; an effect
#: phase types as one object but the recovery stage marks as a population
#: (``reads.acts_on_a_group``) reaches all.
EFFECT_ROUTES: dict[str, tuple[str, str]] = {
    "Destroy": ("destroy", "one"),
    "DestroyAll": ("destroy", "all"),
    "Sacrifice": ("sacrifice", "one"),
    "ChooseAndSacrificeRest": ("sacrifice", "all"),
    "DealDamage": ("damage", "one"),
    "DamageAll": ("damage", "all"),
    "EachSourceDealsDamage": ("damage", "all"),
    "EachDealsDamageEqualToPower": ("damage", "all"),
    "Fight": ("fight", "one"),
    "Pump": ("shrink", "one"),
    "PumpAll": ("shrink", "all"),
    "PutCounter": ("shrink", "one"),
    "PutCounterAll": ("shrink", "all"),
    # 613.4d: switching power and toughness makes a creature's toughness its
    # power, so one with power 0 has toughness 0.
    "SwitchPT": ("shrink", "one"),
    "ChangeZone": ("move", "one"),
    "ChangeZoneAll": ("move", "all"),
    # A copy of a legendary creature you control (:func:`_legend_link`).
    "BecomeCopy": ("legend", "one"),
    "CopyTokenOf": ("legend", "one"),
}

#: The effects that move a permanent off the battlefield without killing it,
#: read only by the wider "a permanent leaves the battlefield" walk
#: (:func:`leave_links`): a return to its owner's hand (CR 701.x has no
#: "bounce"; the move is the instruction itself), or a tuck into its owner's
#: library ("put target creature on top of its owner's library"). tag ->
#: (route, reach).
LEAVE_ROUTES: dict[str, tuple[str, str]] = {
    "Bounce": ("move", "one"),
    "BounceAll": ("move", "all"),
    "PutAtLibraryPosition": ("move", "one"),
    "PutOnTopOrBottom": ("move", "one"),
}

#: Where each of those puts the permanent when the node names no destination.
_LEAVE_DESTINATIONS: dict[str, str] = {
    "Bounce": "Hand",
    "BounceAll": "Hand",
    "PutAtLibraryPosition": "Library",
    "PutOnTopOrBottom": "Library",
}

#: The core types a permanent can have (CR 110.4), plus the filter word for any.
PERMANENT_TYPES: tuple[str, ...] = (
    "Creature",
    "Artifact",
    "Enchantment",
    "Planeswalker",
    "Land",
    "Battle",
    "Permanent",
)

#: Where a permanent that leaves the battlefield can go, as phase spells it.
_OFF_BATTLEFIELD: frozenset[str] = frozenset({"Graveyard", "Exile", "Hand", "Library"})

#: The default holder of an ability: the card itself (:func:`_link`).
_THE_CARD: object = object()

#: An "it": a target that names what an earlier instruction did.
_IT: frozenset[str] = frozenset({"ParentTarget", "ParentTargetSlot"})

#: The effects that hand out abilities (:func:`_conferred_links`).
_CONFERRING: frozenset[str] = frozenset({"GenericEffect", "Token"})

#: The targets that can name the object that set a trigger off: phase's own
#: tag for it, and an "it" the chain gives no object (``boosts.named_object``).
_EVENT_OBJECTS: frozenset[str] = _IT | {"TriggeringSource"}

#: A target that is a filter of its own, not a reference to another object.
_FILTERS: frozenset[str] = frozenset({"Typed", "Or", "And"})

#: A move's target that points back at something moved earlier: the return
#: half of a blink, not a new instruction.
_BACK_REFERENCES: frozenset[str] = frozenset(
    {
        "TrackedSet",
        "ParentTarget",
        "ParentTargetSlot",
        "ExiledBySource",
        "TriggeringSource",
        "EventTarget",
    }
)

#: phase effect tags that can make a creature die but that no route above reads,
#: each with how. Gaps, not verdicts: a row moves to :data:`EFFECT_ROUTES` once a
#: read for it lands. ``test_links_deaths``'s roster gate keeps these, the routes
#: and :data:`NO_DEATH_EFFECTS` a partition of phase's ``Effect`` enum.
UNREAD_DEATH_EFFECTS: dict[str, str] = {
    # Damage steps phase's engine runs (no card emits them at the pin).
    "ApplyPostReplacementDamage": "damage dealt after replacement (CR 704.5g)",
    "ResumeDamageBatch": "a resumed batch of damage (CR 704.5g)",
    # Toughness lowered by counters (CR 704.5f; CR 122.1: a counter modifies
    # its object's characteristics).
    "RemoveCounter": "removing +1/+1 counters lowers toughness",
    "Proliferate": "another -1/-1 counter (CR 701.34a)",
    "ProliferateTarget": "another -1/-1 counter of a kind already there",
    "MultiplyCounter": "doubling -1/-1 counters",
    "Double": "doubling each kind of counter (Deepglow Skate)",
    "ChooseCounterAdjustment": "removing a chosen counter (Clockspinning)",
    "MoveCounters": "moving +1/+1 counters off, or -1/-1 counters on",
    "PutChosenCounter": "a chosen kind of counter, -1/-1 among them",
    "ReproduceEventCounters": "the same kind of counters, -1/-1 among them",
    "BlightEffect": "-1/-1 counters on a creature you control (CR 701.68a)",
    # Toughness set or switched.
    "ExchangeLifeWithStat": "toughness set to a life total (CR 701.12g)",
    # Containers whose contents this read doesn't open.
    # Its -N/-N and the abilities it grants are read (:func:`_conferred_links`).
    "GenericEffect": "a conferred toughness set to a number",
    "ApplyPerpetual": "a perpetual -N/-N (on the battlefield, read as its Pump view)",
    "CreateEmblem": "an emblem's abilities (a known gap)",
    "CreateBoon": "a boon's one-time trigger",
    "PayCost": "a cost paid on resolution: sacrifice a creature (Crypt Lurker)",
    # A copy of a legendary creature you control (CR 704.5j) by a shape
    # :func:`_legend_link` does not read.
    "CreateTokenCopyFromPool": "a token copy of a card from a pool: the legend rule",
    # A sacrifice the keyword's own rule makes.
    # phase's engine runs these two; the read takes them off the keyword
    # (KEYWORD_SACRIFICES), so the effect tags stay unread.
    "Encore": "the token copies are sacrificed at the next end step (CR 702.141a)",
    "Exploit": "you may sacrifice a creature (CR 702.110a)",
    # A clause phase left unparsed; RECOVERED_ROUTES reads the ones recovered.
    "Unimplemented": "an unparsed clause (a known gap)",
}

#: phase effect tags that make no creature die by themselves: what they do never
#: puts a creature into a graveyard from the battlefield or lowers a toughness.
#: A container's contents (a vote's outcomes, a delayed trigger's body, a coin
#: flip's results) are read as their own nodes.
NO_DEATH_EFFECTS: frozenset[str] = frozenset(
    {
        # draw, life, mana, library, hand and graveyard cards
        "Draw",
        "GainLife",
        "LoseLife",
        "SetLifeTotal",
        "ExchangeLifeTotals",
        "RedistributeLifeTotals",
        "DamageEachPlayer",  # players only
        "Mana",
        "DiscardCard",
        "Discard",
        "Mill",
        "Scry",
        "Surveil",
        "Dig",
        "Shuffle",
        "SearchLibrary",
        "SearchOutsideGame",
        "RevealHand",
        "RevealFromHand",
        "Reveal",
        "RevealChosenNumbers",
        "RevealTop",
        "RevealUntil",
        "ExileTop",
        "ExileFromTopUntil",
        "ExileFaceDownPile",
        "ExileTopCardContest",
        "PutAtLibraryPosition",
        "PutOnTopOrBottom",
        "ChooseDrawnThisTurnPayOrTopdeck",
        "ChooseFromZone",
        "CollectEvidence",
        "Learn",
        "Seek",
        "Conjure",
        "CreateCardCopyByName",
        "DraftFromSpellbook",
        "OpenBoosterPack",
        "Discover",
        "Cascade",
        "Ripple",
        "Heist",
        "HeistExile",
        "HideawayConceal",
        "SeparateIntoPiles",
        # casting and copying spells
        "Counter",  # a countered spell leaves the stack, not the battlefield
        "CounterAll",
        "CopySpell",
        "EpicCopy",
        "CastCopyOfCard",
        "CastFromZone",
        "FreeCastFromZones",
        "MiracleCast",
        "MadnessCast",
        "ExileResolvingSpellInsteadOfGraveyard",
        "GrantCastingPermission",
        "ReduceNextSpellCost",
        "GrantNextSpellAbility",
        "ChangeTargets",
        "ModifyAnnouncedX",
        # objects made or brought in
        "Token",
        "Populate",
        "Myriad",  # its tokens are exiled, not put into a graveyard
        "Investigate",
        "Incubate",
        "Amass",
        "Manifest",
        "ManifestDread",
        "Cloak",
        "Endure",
        "CopyTokenBlockingAttacker",
        "EachPlayerCopyChosen",
        # counters that only raise, and their bookkeeping
        "ChooseCounterKind",
        "Tribute",
        "Monstrosity",
        "Renown",
        "Bolster",
        "Adapt",
        "Connive",
        "TimeTravel",
        "AddPendingETBCounters",
        "GainEnergy",
        "GivePlayerCounter",
        "LoseAllPlayerCounters",
        "ProcessRadCounters",
        "DoublePT",
        "DoublePTAll",
        # zones other than a graveyard, control, state
        "Bounce",
        "BounceAll",
        "PhaseOut",
        "PhaseIn",
        "GainControl",
        "GainControlAll",
        "ExchangeControl",
        "GiveControl",
        "ControlNextTurn",
        "SetTapState",
        "Regenerate",
        "RemoveAllDamage",
        "PreventDamage",
        "CreateDamageReplacement",  # changes damage another source deals
        "CreateDrawReplacement",
        "CreatePlaneswalkReplacement",
        "AddTargetReplacement",
        "AddRestriction",
        "AddPendingEntersModifications",
        "Explore",
        "ExploreAll",
        "PairWith",
        "Attach",
        "UnattachAll",
        "ReturnAsAura",
        "Meld",
        "CombineHost",
        "ChooseAugmentAndCombineWithHost",
        "ExileHaunting",
        "Animate",
        "Transform",
        "FlipPermanent",
        "TurnFaceUp",
        "TurnFaceDown",
        "GainActivatedAbilitiesOfTarget",
        "RegisterBending",
        "Specialize",
        "Intensify",
        "Harness",
        "Suspect",
        "Unsuspect",
        "Goad",
        "GoadAll",
        "Detain",
        "ForceBlock",
        "ForceAttack",
        "RemoveFromCombat",
        "BecomeBlocked",
        "BecomeSaddled",
        "BecomePrepared",
        "BecomeUnprepared",
        "SetClassLevel",
        "SolveCase",
        "SetRoomDoorLock",
        "Forage",  # a Food is an artifact type (CR 205.3g), as the filter read has it
        # choices, notes, containers (their contents are read as their own nodes)
        "TargetOnly",
        "Choose",
        "ChoosePermanent",
        "ChooseCard",
        "ChooseDamageSource",
        "ChooseObjectsIntoTrackedSet",
        "ChooseOneOf",
        "OpponentGuess",
        "SwapChosenLabels",
        "NoteNumber",
        "NoteManaSpent",
        "RememberCard",
        "ForEachCategory",
        "Vote",
        "RollDie",
        "FlipCoins",
        "Clash",
        "PhysicalContest",
        "CreateDelayedTrigger",
        "GiftDelivery",
        "Behold",
        "NoOp",
        "RuntimeHandled",
        "CompletePlayerAction",
        "Cleanup",
        # turns, the game, and other game zones
        "StartYourEngines",
        "ChangeSpeed",
        "BecomeMonarch",
        "TakeTheInitiative",
        "RingTemptsYou",
        "VentureIntoDungeon",
        "VentureInto",
        "EndTheTurn",
        "EndCombatPhase",
        "ExtraTurn",
        "SkipNextTurn",
        "SkipNextStep",
        "AdditionalPhase",
        "GrantExtraLoyaltyActivations",
        "ReverseTurnOrder",
        "SetDayNight",
        "LoseTheGame",  # its objects leave the game (CR 800.4a)
        "WinTheGame",
        "EmpowerJace",
        "HordePlayCard",
        "ArrangePlanarDeckTop",
        "Planeswalk",
        "AbandonScheme",
        "ChaosEnsues",
        "OpenAttractions",
        "RollToVisitAttractions",
        "AssembleContraptions",
        "AssembleContraptionsFromRollDifference",
        "CrankContraptions",
        "ReassembleContraption",
        "AssembleContraptionOnSprocket",
        "ReassembleContraptionOnSprocket",
        "PutSticker",
        "ApplySticker",
    }
)

#: Keyword abilities whose own rule has a creature sacrificed and that phase
#: leaves to its engine, so no effect node carries them (a keyword phase types as
#: a ``Sacrifice`` node — evoke, echo, annihilator — is read as that node; the
#: rules gate, ``links.death_rules``, says which is which). keyword -> (defining
#: subrule, whose, delivery, repeatable).
KEYWORD_SACRIFICES: dict[str, tuple[str, str, str, bool]] = {
    # "When this creature enters, you may sacrifice a creature."
    "Exploit": ("CR 702.110a", "yours", "triggered:enters", False),
    # "As this object enters, you may sacrifice any number of creatures."
    "Devour": ("CR 702.82a", "yours", "replacement", False),
    # "As an additional cost to cast this spell, you may sacrifice a creature
    # with power N or greater."
    "Casualty": ("CR 702.153a", "yours", "cost", False),
    # "As an additional cost to cast this spell, you may sacrifice an artifact,
    # enchantment, or token": a token creature, or an artifact or enchantment
    # creature.
    "Bargain": ("CR 702.166a", "yours", "cost", False),
    # "You may cast this spell by paying [cost] and sacrificing a creature
    # rather than paying its mana cost."
    "Emerge": ("CR 702.119a", "yours", "cost", False),
    # "As an additional cost to cast this spell, you may sacrifice a [quality]
    # permanent": a creature where the quality is a creature type (the Patrons'
    # Goblin, Fox, Rat, Snake and Moonfolk offering), an artifact creature
    # under artifact offering.
    "Offering": ("CR 702.48a", "yours", "cost", False),
    # "When this permanent enters, sacrifice it unless you exile another
    # [object] you control."
    "Champion": ("CR 702.72a", "self", "triggered:enters", False),
    # "When this creature attacks, sacrifice it at end of combat."
    "Decayed": ("CR 702.147a", "self", "triggered:attacks", False),
    # "If this spell's blitz cost was paid, sacrifice the permanent this spell
    # becomes at the beginning of the next end step."
    "Blitz": ("CR 702.152a", "self", "delayed", False),
    # "Whenever this creature attacks, create N 1/1 red Warrior creature tokens
    # ... Sacrifice them at the beginning of the next end step."
    "Mobilize": ("CR 702.181a", "yours", "triggered:attacks", True),
    # "[Cost], Exile this card from your graveyard: For each opponent, create a
    # token that's a copy of this card ... Sacrifice them at the beginning of
    # the next end step."
    "Encore": ("CR 702.141a", "yours", "activated", False),
}

#: The keyword rows whose sacrifice reaches only the tokens the keyword made:
#: a link that kills a creature token of yours, and never another creature.
KEYWORD_TOKEN_SACRIFICES: frozenset[str] = frozenset({"Mobilize", "Encore"})

#: A node phase left unparsed, by the concept the repo's recovery stage read off
#: its description -> route.
RECOVERED_ROUTES: dict[str, str] = {
    "destroy": "destroy",
    "sacrifice": "sacrifice",
    "deal_damage": "damage",
    "fight": "fight",
}

#: The wait events a sacrifice alone feeds: "Whenever you sacrifice …" and
#: exploit's "when this creature exploits a creature" (CR 702.110b: it exploits
#: a creature "when the controller of the exploit ability sacrifices a creature
#: as that ability resolves").
SACRIFICE_EVENTS: frozenset[str] = frozenset({"sacrificed", "exploited"})

#: The zone change a death is (CR 700.4), as ``reads.trigger_zone_changes`` spells it.
_DIES: tuple[str, str] = ("Battlefield", "Graveyard")

#: The ``properties`` tags that name the one creature an Aura or Equipment is on.
_ATTACHED_HOST_PREDICATES: frozenset[str] = frozenset({"EquippedBy", "EnchantedBy"})

#: A filter controller (``You`` / ``Opponent``) or a concept scope (``you`` /
#: ``opponents``) as the side whose creature it is.
_SIDES: dict[str, str] = {
    "You": "yours",
    "Opponent": "theirs",
    "you": "yours",
    "opponents": "theirs",
}


def _side(value: str | None, default: str) -> str:
    """``yours`` / ``theirs`` for a controller or a scope naming one, else
    ``default`` (``either`` for a link, ``any`` for a wait)."""
    return _SIDES.get(value or "", default)


@dataclass(frozen=True)
class DeathLink:
    """One way a card's text can make a creature die. Facts, never a verdict."""

    card: str
    route: str  # a ROUTES key
    rule: str
    certain: bool
    whose: str  # self | yours | theirs | either
    reach: str  # one | all
    role: str  # effect | cost | static
    #: spell | activated | triggered:<event> | delayed | replacement | cost |
    #: on_resolution | static | state | granted:<kind>
    delivery: str
    repeatable: bool
    verb: str  # phase's effect tag, the keyword, or the modification
    #: ``True`` when the only creatures it can kill are tokens it made itself
    #: (mobilize's Warriors, encore's copies): no nontoken creature dies.
    tokens_only: bool = False
    #: The core types its instruction names ("destroy target artifact":
    #: ``("Artifact",)``; ``("Permanent",)`` any). A link that names a creature
    #: and nothing more says ``("Creature",)``; empty where the read can't type
    #: the permanent (a destroyed "it").
    types: tuple[str, ...] = ()
    #: Where the permanent goes: graveyard | exile | hand | library.
    to: str = "graveyard"
    #: Whether the permanent comes back: ``blink`` (the same ability returns
    #: it), ``until_leaves`` (the card returns what it exiled — Oblivion Ring),
    #: or ``""``.
    back: str = ""
    #: Whether the instruction can name a creature (``filter_can_name_creature``).
    #: A death link always can; a wider link ("destroy target artifact") need not.
    creature: bool = True
    #: The fixed number the route works with: 3 damage, 2 for -2 toughness, or
    #: how many permanents each player sacrifices. ``None`` where the number is
    #: X or counted off the board, and on a route with no number.
    amount: int | None = None
    #: Whether the instruction happens only under a condition the ability
    #: states ("if you attacked this turn", ``reads.effect_conditional``).
    conditional: bool = False
    #: What else the permanent has to be, as its filter says, one token a
    #: narrowing (:func:`_narrowing`): ``NotColor:Black``, ``WithKeyword:Flying``,
    #: ``Cmc:LE:3``, ``Power:GE:4``, ``Token``, ``Tapped``, ``Subtype:Goblin``,
    #: ``Non:Artifact``. Empty: any permanent of its types.
    narrowed: tuple[str, ...] = ()
    #: Whether every player a sacrifice names makes it ("each opponent
    #: sacrifices a creature" — Grave Pact), not one chosen or watched player
    #: ("target opponent sacrifices" — Cruel Edict).
    each_player: bool = False
    #: The mana an activated ability asks each time it is used ({T} alone: 0).
    #: ``None`` for a spell (its cost is the card's), a trigger, a static.
    mana: int | None = None

    @property
    def past_indestructible(self) -> bool:
        """Whether the route still kills an indestructible creature
        (:data:`PAST_INDESTRUCTIBLE`, CR 702.12b)."""
        return self.route in PAST_INDESTRUCTIBLE


@dataclass(frozen=True)
class DeathWait:
    """One trigger of a card that waits for a creature dying or being sacrificed."""

    card: str
    event: str  # dies | sacrificed | exploited | leaves (unit_leave_waits)
    whose: str  # self | yours | theirs | any
    another: bool
    types: tuple[str, ...]
    #: The subtypes the watched creature has to have ("a nontoken Elemental"):
    #: any one of them. Empty: any creature.
    subtypes: tuple[str, ...] = ()
    #: ``True`` when it watches only tokens ("Whenever a creature token dies"),
    #: ``False`` when only nontokens, ``None`` either.
    tokens: bool | None = None
    #: What else the watched creature has to be, as the filter's own predicate
    #: tags ("a creature you control with a counter on it": ``Counters`` — The
    #: Swarmlord). A link kills a creature; whether that creature meets these
    #: is not a fact of the link, so a body made to die (a token, the card
    #: itself) is no supplier of a narrowed wait.
    narrowed: tuple[str, ...] = ()


def _death_link(
    tree: ConceptTree,
    route: str,
    *,
    whose: str,
    reach: str,
    role: str,
    delivery: str,
    repeatable: bool,
    verb: str,
    rule: str | None = None,
    certain: bool = True,
    tokens_only: bool = False,
    types: tuple[str, ...] = (),
    to: str = "graveyard",
    back: str = "",
    creature: bool = True,
    amount: int | None = None,
    mana: int | None = None,
    conditional: bool = False,
    each_player: bool = False,
    narrowed: tuple[str, ...] = (),
) -> DeathLink:
    """A link by ``route``: its rule and certainty from :data:`ROUTES` (a
    keyword row names its own rule); ``certain=False`` makes a certain route
    uncertain, never the reverse."""
    route_rule, route_certain = ROUTES[route]
    return DeathLink(
        card=tree.name,
        route=route,
        rule=rule or route_rule,
        certain=route_certain and certain,
        whose=whose,
        reach=reach,
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb=verb,
        tokens_only=tokens_only,
        types=types or (("Creature",) if creature else ()),
        to=to,
        back=back,
        creature=creature,
        amount=amount,
        mana=mana,
        conditional=conditional,
        each_player=each_player,
        narrowed=narrowed,
    )


#: Filter predicates that say whose or where a permanent is, or that it is not
#: the card itself: read as their own facts, no narrowing of what it can be.
_NOT_NARROWING: frozenset[str] = frozenset(
    {"Another", "Owned", "InZone", "EnchantedBy", "EquippedBy", "AttachedTo"}
)


def _narrowing_token(prop: object) -> str:
    """One filter predicate as a token: its tag, with the colour, keyword or
    supertype it names, or the comparison it makes."""
    tag = tag_of(prop) or ""
    for field_name in ("color", "value"):
        named = getattr(prop, field_name, None)
        if isinstance(named, str):
            return f"{tag}:{named}"
    comparator = getattr(prop, "comparator", None)
    number = getattr(getattr(prop, "value", None), "value", None)
    if isinstance(comparator, str) and isinstance(number, int):
        stat = getattr(prop, "stat", None)
        return f"{stat if isinstance(stat, str) else tag}:{comparator}:{number}"
    return tag


def _narrowing(filt: object) -> tuple[str, ...]:
    """What else a filter asks of the permanent it names
    (:attr:`DeathLink.narrowed`): its predicates and its "non-" and subtype
    words. An ``Or`` narrows only by what every arm asks."""
    tag = tag_of(filt)
    if tag in ("Or", "And"):
        arms = [set(_narrowing(arm)) for arm in list_field(filt, "filters")]
        if not arms:
            return ()
        joined = set.intersection(*arms) if tag == "Or" else set.union(*arms)
        return tuple(sorted(joined))
    if tag != "Typed":
        return ()
    tokens = {
        _narrowing_token(prop)
        for prop in list_field(filt, "properties")
        if tag_of(prop) not in _NOT_NARROWING
    }
    for word in getattr(filt, "type_filters", None) or ():
        if isinstance(word, MirrorVariant):
            inner = (
                word.inner.inner
                if isinstance(word.inner, MirrorVariant)
                else word.inner
            )
            tokens.add(f"{word.key}:{inner}")
    return tuple(sorted(tokens))


#: The wrapper scopes under which every such player sacrifices.
_EACH_PLAYER_SCOPES: frozenset[str] = frozenset({"Opponent", "All"})

#: The field that holds each numbered effect's number.
_AMOUNT_FIELDS: dict[str, str] = {
    "DealDamage": "amount",
    "DamageAll": "amount",
    "Pump": "toughness",
    "PumpAll": "toughness",
    "PutCounter": "count",
    "PutCounterAll": "count",
    "Sacrifice": "count",
}


def _amount(node: object) -> int | None:
    """The fixed number an instruction works with (:attr:`DeathLink.amount`)."""
    field = _AMOUNT_FIELDS.get(tag_of(node) or "")
    if field is None or not isinstance(node, TypedMirrorNode):
        return None
    return abs(amount_factor(node, field)) if has_fixed_count(node, field) else None


def _static_amount(sdef: object) -> int | None:
    """The fixed toughness a continuous effect takes away, as a positive
    number; ``None`` where any part of it is counted."""
    values = [
        getattr(mod, "value", None)
        for mod in list_field(sdef, "modifications")
        if tag_of(mod) in ("AddToughness", "AddDynamicToughness")
    ]
    fixed = [value for value in values if isinstance(value, int)]
    return abs(sum(fixed)) if values and len(fixed) == len(values) else None


def _ability_mana(cost: object) -> int:
    """The mana an activated ability's cost asks (CR 202.3's count, an X
    counting 0): its mana leaves' total, 0 for a cost with none ({T})."""
    return sum(
        cost_mana_value(getattr(leaf, "cost", None)) or 0
        for leaf in iter_cost_leaves(cost)
        if tag_of(leaf) == "Mana"
    )


def unit_delivery(unit: AbilityUnit, tree: ConceptTree) -> str:
    """How a unit's instructions are delivered."""
    if unit.origin == "trigger":
        return f"triggered:{unit.trigger_event or 'other'}"
    if unit.origin == "ability" and unit.kind == "Activated":
        return "activated"
    if unit.origin == "ability":
        spell = tree.is_type("Instant") or tree.is_type("Sorcery")
        return "spell" if spell else "on_resolution"
    return unit.origin


def _shrinks(tag: str, node: object) -> bool:
    """Whether a pump or a counter lowers toughness: a negative toughness
    (``reads.negative_pt_field``) or a -1/-1 counter."""
    if tag == "SwitchPT":
        return True
    if tag in ("Pump", "PumpAll"):
        return isinstance(node, TypedMirrorNode) and negative_pt_field(
            node, "toughness"
        )
    return isinstance(node, TypedMirrorNode) and counter_kind_any(node) == "M1M1"


def _instructions(
    nodes: tuple[ConceptNode, ...],
) -> Iterator[tuple[ConceptNode, TypedMirrorNode]]:
    """Each concept node's typed instruction; a composite cost opened into its
    leaves ("{B}, Sacrifice a creature" is one ``Composite`` node)."""
    for cnode in nodes:
        if cnode.role == "cost":
            for leaf in iter_cost_leaves(cnode.node):
                yield cnode, leaf
        else:
            yield cnode, cnode.node


def host_side(tree: ConceptTree, affected: object) -> str | None:
    """Whose the creature an Equipment or Aura is attached to is, when the
    filter names it: an Equipment's is yours (CR 702.6a: equip attaches it to
    "target creature you control"; another effect or a change of control can
    move it, which this read doesn't follow); an Aura's is the side its printed
    enchant restriction names ("Enchant creature you control"), else ``None``
    (CR 303.4a: its target is defined by its enchant ability)."""
    preds = set(filter_predicates(affected))
    if "EquippedBy" in preds or (
        tag_of(affected) == "AttachedTo" and "Equipment" in tree.card_subtypes
    ):
        return "yours"
    if "EnchantedBy" in preds or tag_of(affected) == "AttachedTo":
        return _SIDES.get(filter_controller(tree.card_enchant_filter) or "")
    return None


def _link(
    tree: ConceptTree,
    node: TypedMirrorNode,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
    unit: AbilityUnit | None = None,
    root: object = None,
    cnode: ConceptNode | None = None,
    leaves: bool = False,
    back: str = "",
    holder: object = _THE_CARD,
    mana: int | None = None,
) -> DeathLink | None:
    """The death link one instruction makes, if any; with ``leaves``, the link
    of any instruction that moves a permanent off the battlefield, whatever its
    type and wherever it goes (:func:`leave_links`). ``cnode`` is the tree's own
    reading of the node: its subject and scope stand in where the filter is a
    back-reference ("it") the filter read can't place, and an overlay stage's
    corrected scope (``reads.corrected_scope``) anywhere; ``root`` is the
    ability whose wrappers name who acts and who decides."""
    tag = tag_of(node) or ""
    routed = EFFECT_ROUTES.get(tag) or (LEAVE_ROUTES.get(tag) if leaves else None)
    if routed is None:
        return None
    route, reach = routed
    if route == "legend":
        return _legend_link(
            tree, node, role, delivery=delivery, repeatable=repeatable, unit=unit
        )
    if route == "shrink" and not _shrinks(tag, node):
        return None
    target = getattr(node, "sacrifice_filter", None) or getattr(node, "target", None)
    an_it = unit is not None and tag_of(target) in _IT
    if an_it:
        # "Target creature gets +2/+0 … deals 2 damage to that creature"
        # (Burning Cloak): the object the "it" names, where the chain says.
        target = named_object(unit, node) or target
    held = False
    if (
        holder is not _THE_CARD
        and tag_of(target) == "SelfRef"
        and tag_of(holder) != "SelfRef"
    ):
        # "This" in an ability the card hands out is whatever holds it:
        # "Treasures you control have '{T}, Sacrifice this artifact: …'"
        # (Goldspan Dragon) sacrifices a Treasure, never the card. A holder
        # that is no filter (a token just made, an "it") the read can't type.
        if tag_of(holder) not in _FILTERS:
            return None
        target, held = holder, True
    to = "graveyard"
    if route == "move":
        moved = _moves_to(tree, node, target, leaves=leaves)
        if moved is None:
            return None
        to = moved
    hit = filter_can_name_creature(target, self_is_creature=tree.is_type("Creature"))
    if tag == "ChooseAndSacrificeRest" and "Creature" in list_field(node, "categories"):
        hit = True  # "sacrifices the rest" by card type (Cataclysm)
    if route == "fight" or (route == "shrink" and tag_of(target) in _BACK_REFERENCES):
        # Only creatures fight (CR 701.14a), and only a creature has a
        # toughness to lower (CR 208.1, 704.5f), whatever names it: flanking's
        # "the blocking creature gets -1/-1" (CR 702.25a) is typed as the
        # trigger's object.
        hit = True
    # The tree's scope for a filter with no controller, or for an "it", is a
    # default and no reading ("target legendary permanent"; "destroy that
    # creature"): only a scope an overlay stage corrected says whose.
    side = (corrected_scope(cnode) or "") if cnode is not None else ""
    if hit is None and tag_of(target) in _EVENT_OBJECTS:
        # the trigger's own object, or an "it" no earlier clause names
        hit = _trigger_object_is_creature(tree, unit, node, target)
    if hit is None:  # a back-reference, or a filter that can't say
        hit = cnode is not None and "Creature" in cnode.subject
    if route in _CREATURE_ROUTES:
        types: tuple[str, ...] = ("Creature",)
    else:
        types = _named_types(tree, node, target, cnode)
        if hit and not types:
            types = ("Creature",)  # a creature type alone ("target Rebel")
    # CR 701.8a, 701.21a: only a permanent is destroyed or sacrificed, so an
    # "it" or "those" a wider link can't type still names one ("Destroy each
    # creature chosen this way" — Call to the Void).
    untyped_permanent = route in ("destroy", "sacrifice") and (
        tag_of(target) in _BACK_REFERENCES
    )
    if not hit and not (
        leaves and (types or untyped_permanent) and route not in _CREATURE_ROUTES
    ):
        # No creature: a death link names one, and so do damage, a fight and a
        # toughness reduction; a wider link needs a permanent to name.
        return None
    if reach == "one" and (acts_on_a_group(node, unit) or sacrifices_every_match(node)):
        reach = "all"
    if held:
        # the holder's controller pays or acts, whoever that is
        whose = host_side(tree, holder) or _side(
            filter_controller(holder, unit), "either"
        )
    elif tag_of(target) == "SelfRef":
        whose = "self"
    elif route == "sacrifice":
        whose = "yours" if role == "cost" else sacrificing_side(unit, node)
        if whose == "yours" and unit is not None and an_it:
            whose = _sacrificed_it_side(
                unit, node, target, cnode.sacrificed_it if cnode else ""
            )
    elif route == "fight":
        whose = "either"  # both creatures are dealt damage (CR 701.14a)
    else:
        whose = (
            _side(filter_controller(target, unit), "")
            or _it_side(unit, node, target)
            or _side(side, "either")
        )
    decided = (
        role == "effect" and root is not None and effect_decided_by_another(root, node)
    )
    return _death_link(
        tree,
        route,
        whose=whose,
        reach=reach,
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb=tag,
        certain=not decided,
        types=types,
        to=to,
        back=back if to == "exile" else "",
        creature=bool(hit),
        amount=_amount(node),
        mana=mana,
        conditional=root is not None and effect_conditional(root, node),
        narrowed=_narrowing(target),
        each_player=route == "sacrifice"
        and role == "effect"
        and (
            tag == "ChooseAndSacrificeRest"
            or effect_owner_player_scope(root, node) in _EACH_PLAYER_SCOPES
        ),
    )


def _watched(unit: AbilityUnit) -> object:
    """The object a trigger watches: its ``valid_card``, or a damage trigger's
    ``valid_source``."""
    watched = getattr(unit.node, "valid_card", None)
    return getattr(unit.node, "valid_source", None) if watched is None else watched


def _trigger_object_is_creature(
    tree: ConceptTree, unit: AbilityUnit | None, node: TypedMirrorNode, target: object
) -> bool | None:
    """Whether the object that set a trigger off is a creature: the filter the
    trigger watches says ("Whenever a creature enters, this enchantment deals 2
    damage to it" — Aether Flash); a trigger watching the card names the
    creature in combat with it, or the card. ``None`` where neither says."""
    if unit is None or unit.origin != "trigger":
        return None
    watched = _watched(unit)
    if tag_of(watched) == "SelfRef":
        other = object_recipient(unit, target, node) == "opponents"
        return other or tree.is_type("Creature")
    if tag_of(watched) in _FILTERS:
        return filter_can_name_creature(watched, self_is_creature=False)
    return None


def _sacrificed_it_side(
    unit: AbilityUnit, node: TypedMirrorNode, target: object, reading: str
) -> str:
    """Whose permanent a sacrificed "it" is, where the ability's structure
    names nobody who sacrifices (``sacrificing_side`` reads the ones it
    names). Phase writes three texts as this one node, and the recovery stage
    marks which (``ConceptNode.sacrificed_it``, ``reading`` here):

    * ``"controller"`` — the object's controller is told to sacrifice it, so
      the side is the named object's: either player's for "Target artifact
      creature's controller sacrifices it" (Arcum Dagsson), another player's
      for the creature in combat with the card (Basalt Golem);
    * ``"card"`` — the text names the card itself (Heart Wolf's "sacrifice
      this creature", bound by phase to the ability's target);
    * ``""`` — you are told to sacrifice it ("Sacrifice it at the beginning of
      the next end step" — Slave of Bolas), and a player sacrifices only a
      permanent they control (CR 701.21a), so it is yours or nothing."""
    if reading == "card":
        return "self"
    if reading != "controller":
        return "yours"
    if tag_of(target) in _FILTERS:
        return _side(filter_controller(target, unit), "either")
    return "theirs" if _it_side(unit, node, target) == "theirs" else "either"


def _it_side(unit: AbilityUnit | None, node: TypedMirrorNode, target: object) -> str:
    """Whose an "it" is, where the ability says (``boosts.object_recipient``):
    the creature in combat with the card is another player's ("Whenever this
    creature becomes blocked by a creature, destroy that creature" — Sylvan
    Basilisk, CR 509.1a), a trigger watching the card names the card, and one
    watching your permanents names yours ("Whenever a creature you control
    enters, … destroy that creature" — The Sibsig Ceremony). ``""`` where it
    doesn't: that read's "yours" takes in a filter with no controller."""
    if unit is None or tag_of(target) not in _BACK_REFERENCES:
        return ""
    named = object_recipient(unit, target, node)
    if named == "opponents":
        return "theirs"
    if named == "self":
        return "self"
    if named == "yours" and unit.origin == "trigger":
        return _side(filter_controller(_watched(unit), unit), "").replace("theirs", "")
    return ""


def _counter_damage_links(
    tree: ConceptTree,
    node: TypedMirrorNode,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
    unit: AbilityUnit | None = None,
    mana: int | None = None,
) -> Iterator[DeathLink]:
    """The wider walk's links for damage that can be dealt to a planeswalker
    or a battle (:data:`DAMAGE_ROUTES`), one a type: "any target" (CR 115.4), a
    filter naming the type ("target player or planeswalker"), or the player or
    planeswalker a creature attacks. Whose it is comes from the arm naming the
    type: "target opponent or planeswalker" is any planeswalker."""
    tag = tag_of(node) or ""
    if EFFECT_ROUTES.get(tag, ("", ""))[0] != "damage":
        return
    target = getattr(node, "target", None)
    by_tag = _DAMAGE_TARGET_TAGS.get(tag_of(target) or "", ())
    reach = "all" if acts_on_a_group(node, unit) else EFFECT_ROUTES[tag][1]
    for kind, route in DAMAGE_ROUTES.items():
        arms = [arm for arm in or_arms(target) if kind in filter_core_types(arm)]
        if not arms and kind not in by_tag:
            continue
        yield _death_link(
            tree,
            route,
            whose=_side(filter_controller(arms[0], unit) if arms else None, "either"),
            reach=reach,
            role=role,
            delivery=delivery,
            repeatable=repeatable,
            verb=tag,
            types=(kind,),
            creature=False,
            amount=_amount(node),
            mana=mana,
            conditional=unit is not None and effect_conditional(unit.node, node),
        )


def _moves_to(
    tree: ConceptTree, node: TypedMirrorNode, target: object, *, leaves: bool
) -> str | None:
    """Where a move puts a permanent it takes off the battlefield, or ``None``
    when it is no such move. A death is the move the rules define it as (CR
    700.4), stated: battlefield to graveyard. The wider read also takes a move
    with no stated origin whose target is a permanent — phase marks a card in
    another zone with its zone (``InZone``) — to exile, a hand or a library,
    and never the return half of a blink (a back-reference)."""
    origin = getattr(node, "origin", None)
    destination = getattr(node, "destination", None)
    if (origin, destination) == _DIES:
        return "graveyard"
    if not leaves:
        return None
    destination = destination or _LEAVE_DESTINATIONS.get(tag_of(node) or "")
    if origin not in (None, "Battlefield") or destination not in _OFF_BATTLEFIELD:
        return None
    if destination == "Graveyard" or not _names_a_permanent(tree, target):
        return None
    return destination.lower()


def _names_a_permanent(tree: ConceptTree, filt: object) -> bool:
    """Whether a move's target is a permanent on the battlefield: the card
    itself where it is a permanent, or a filter with a permanent type or a
    creature type and no other zone."""
    tag = tag_of(filt)
    if tag == "SelfRef":
        return any(tree.is_type(kind) for kind in PERMANENT_TYPES)
    if tag in ("Or", "And"):
        parts = [_names_a_permanent(tree, part) for part in list_field(filt, "filters")]
        return all(parts) if tag == "And" else any(parts)
    if tag != "Typed":
        return False
    zones = {
        getattr(prop, "zone", None)
        for prop in list_field(filt, "properties")
        if tag_of(prop) == "InZone"
    }
    if not zones <= {"Battlefield"}:
        return False
    return bool(_filter_types(filt))


def _names_tokens_of_any_type(filt: object) -> bool:
    """Whether a filter, or an arm of its ``Or``, names tokens and no type
    ("sacrifice a token or a land" — West Wind Avatar): a token on the
    battlefield is a permanent of whatever type it is (CR 110.1)."""
    if tag_of(filt) == "Or":
        return any(
            _names_tokens_of_any_type(part) for part in list_field(filt, "filters")
        )
    return (
        tag_of(filt) == "Typed"
        and not list_field(filt, "type_filters")
        and any(tag_of(prop) == "Token" for prop in list_field(filt, "properties"))
    )


def _filter_types(filt: object) -> list[str]:
    """The permanent types a filter names: its core types, and the type each
    subtype it names belongs to ("target Equipment" is an artifact, "target
    nontoken Rebel" a creature, "all Islands" lands — CR 205.3g-m)."""
    named = [kind for kind in filter_core_types(filt) if kind in PERMANENT_TYPES]
    if _names_tokens_of_any_type(filt):
        named.append("Permanent")
    for subtype in filter_subtypes(filt):
        kind = subtype_card_type(subtype)
        if kind is None and subtype.lower() in LAND_SUBTYPES:
            kind = "Land"
        if kind in PERMANENT_TYPES:
            named.append(kind)
    return named


def _named_types(
    tree: ConceptTree, node: TypedMirrorNode, target: object, cnode: ConceptNode | None
) -> tuple[str, ...]:
    """The permanent types an instruction names: its filter's core types, the
    card's own for the card itself, a keep-one sacrifice's categories, or — for
    a back-reference — the types the tree read for it."""
    if tag_of(target) == "SelfRef":
        named = [kind for kind in PERMANENT_TYPES if tree.is_type(kind)]
    else:
        named = _filter_types(target)
        if tag_of(node) == "ChooseAndSacrificeRest":
            named += list_field(node, "categories")
        if not named and cnode is not None:
            named = [kind for kind in PERMANENT_TYPES if kind in cnode.subject]
    return tuple(dict.fromkeys(kind for kind in named if kind in PERMANENT_TYPES))


def _excludes_legendary(filt: object) -> bool:
    """Whether every part of a copy's target filter rules out a legendary
    permanent ("target nonlegendary creature you control" — Kiki-Jiki, Mirror
    Breaker)."""
    tag = tag_of(filt)
    if tag in ("Or", "And"):
        parts = [_excludes_legendary(part) for part in list_field(filt, "filters")]
        return any(parts) if tag == "And" else bool(parts) and all(parts)
    return any(
        tag_of(prop) == "NotSupertype" and getattr(prop, "value", None) == "Legendary"
        for prop in list_field(filt, "properties")
    )


def _legend_link(
    tree: ConceptTree,
    node: TypedMirrorNode,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
    unit: AbilityUnit | None,
) -> DeathLink | None:
    """The legend rule's link (CR 704.5j) for a copy effect: you end up with two
    legendary creatures of one name, choose one, and the other is put into its
    owner's graveyard. Only where the copy can be of a legendary creature you
    control and stays legendary: not a copy "except it isn't legendary" (a
    ``RemoveSupertype`` among the copy's modifications — Helm of the Host,
    Spark Double), not a target that has to be nonlegendary, not a creature an
    opponent has to control, and not a card whose own static switches the rule
    off (``reads.has_structural_legend_rule_off`` — Sakashima of a Thousand
    Faces). A copy of the card itself needs the card to be legendary."""
    target = getattr(node, "target", None)
    if any(
        tag_of(mod) == "RemoveSupertype"
        and getattr(mod, "supertype", None) == "Legendary"
        for mod in list_field(node, "additional_modifications")
    ):
        return None
    if has_structural_legend_rule_off(tree) or _excludes_legendary(target):
        return None
    if tag_of(target) == "SelfRef":
        if not (tree.is_type("Creature") and "Legendary" in tree.card_supertypes):
            return None
    elif not filter_can_name_creature(
        target, self_is_creature=tree.is_type("Creature")
    ):
        return None
    if filter_controller(target, unit) == "Opponent":
        return None
    return _death_link(
        tree,
        "legend",
        whose="yours",
        reach="one",
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb=tag_of(node) or "",
    )


def _recovered_link(
    tree: ConceptTree,
    cnode: ConceptNode,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
) -> DeathLink | None:
    """The link of a node phase left unparsed (``Unimplemented``), read off the
    recovery stage's concept, subject and scope for it."""
    if "Creature" not in cnode.subject:
        return None
    return _death_link(
        tree,
        RECOVERED_ROUTES[cnode.concept],
        whose=_side(cnode.scope, "either"),
        reach="all" if "Mass" in cnode.subject else "one",
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb="Unimplemented",
    )


def _static_links(
    tree: ConceptTree, unit: AbilityUnit, *, leaves: bool = False
) -> Iterator[DeathLink]:
    """The links a static ability makes: a toughness reduction it applies (CR
    704.5f), and the abilities it grants ("... has '{T}: Destroy target black
    creature.'" — CR 113.1a: "Abilities can also be granted to objects by rules
    or effects")."""
    if unit.origin != "static":
        return
    for sdef in iter_static_defs(unit.node):
        affected = static_affected(sdef, unit)
        # A fixed -N or a counted -X ("Enchanted creature gets -1/-1 for each
        # Swamp you control" — Quag Sickness): ``reads.pt_mod_signs``.
        if pt_mod_signs(sdef)[1] < 0 and filter_can_name_creature(
            affected, self_is_creature=tree.is_type("Creature")
        ):
            yield _static_shrink(tree, affected, unit, _static_amount(sdef))
        for definition, kind in _grants(list_field(sdef, "modifications")):
            yield from _granted_links(tree, definition, kind, affected, leaves=leaves)


def _static_shrink(
    tree: ConceptTree, affected: object, unit: AbilityUnit, amount: int | None
) -> DeathLink:
    """A static toughness reduction's link: on the card itself, on the one
    creature an Aura or Equipment is attached to (:func:`host_side`), or on
    every creature its filter names."""
    is_self = tag_of(affected) == "SelfRef"
    one = is_self or bool(_ATTACHED_HOST_PREDICATES & set(filter_predicates(affected)))
    if is_self:
        whose = "self"
    else:
        whose = (one and host_side(tree, affected)) or _side(
            filter_controller(affected, unit), "either"
        )
    return _death_link(
        tree,
        "shrink",
        whose=whose,
        reach="one" if one else "all",
        role="static",
        delivery="static",
        repeatable=True,
        verb="AddToughness",
        amount=amount,
        narrowed=_narrowing(affected),
    )


def _grants(mods: list) -> Iterator[tuple[TypedMirrorNode, str]]:
    """Each ability a list of modifications grants, with its kind: a granted
    ability's definition (``GrantAbility``, its own kind) and a granted
    trigger's body (``GrantTrigger`` — "All Slivers have 'When this permanent
    enters, destroy target artifact or enchantment'": Harmonic Sliver)."""
    for mod in mods:
        definition = getattr(mod, "definition", None)
        if isinstance(definition, TypedMirrorNode):
            kind = getattr(definition, "kind", None)
            yield definition, kind if isinstance(kind, str) else "ability"
        body = getattr(getattr(mod, "trigger", None), "execute", None)
        if isinstance(body, TypedMirrorNode):
            yield body, "Triggered"


def _granted_links(
    tree: ConceptTree,
    definition: TypedMirrorNode,
    kind: str,
    holder: object,
    *,
    leaves: bool = False,
    repeatable: bool | None = None,
) -> Iterator[DeathLink]:
    """The links of an ability granted to ``holder`` (the filter it is granted
    to, or the node of the token that has it): its first effect and its cost.
    It repeats when it is an activated ability, unless ``repeatable`` says."""
    again = kind == "Activated" if repeatable is None else repeatable
    how = f"granted:{kind.lower()}"
    mana = (
        _ability_mana(getattr(definition, "cost", None))
        if kind == "Activated"
        else None
    )
    effect = getattr(definition, "effect", None)
    if isinstance(effect, TypedMirrorNode):
        link = _link(
            tree,
            effect,
            "effect",
            delivery=how,
            repeatable=again,
            root=definition,
            leaves=leaves,
            holder=holder,
            mana=mana,
        )
        if link:
            yield link
        if leaves:
            yield from _counter_damage_links(
                tree, effect, "effect", delivery=how, repeatable=again, mana=mana
            )
    for leaf in iter_cost_leaves(getattr(definition, "cost", None)):
        link = _link(
            tree,
            leaf,
            "cost",
            delivery=how,
            repeatable=again,
            leaves=leaves,
            holder=holder,
            mana=mana,
        )
        if link:
            yield link


def _conferred_links(
    tree: ConceptTree,
    node: TypedMirrorNode,
    *,
    delivery: str,
    repeatable: bool,
    leaves: bool,
    unit: AbilityUnit | None = None,
) -> Iterator[DeathLink]:
    """The links of abilities an effect hands out: to objects for a while
    ("Until end of turn, all creatures gain '{T}: This creature deals damage
    equal to its power to target creature'" — Brawl's ``GenericEffect``), or
    to a token it makes ("a 1/1 red Devil creature token with 'When this token
    dies, it deals 1 damage to any target'" — Maestros Diabolist). Such an
    ability goes off again only when the effect that hands it out does, except
    a token's activated ability. What a token's ability does to the token
    itself (its own sacrifice cost) is not read: the read can't type a token
    just made (:func:`_link`'s ``holder``). A toughness reduction handed out
    the same way is a link of its own ("Target creature gets +1/-1 and gains
    haste until end of turn" — Flowstone Strike, CR 704.5f)."""
    token = tag_of(node) == "Token"
    for word in list_field(node, "keywords") if token else ():
        # A keyword of the token whose own rule has its controller sacrifice
        # other creatures ("a 1/1 red and green Dragon creature token with
        # flying and devour 2" — Dragon Broodmother, CR 702.82a).
        keyword = word.key if isinstance(word, MirrorVariant) else word
        if keyword in KEYWORD_SACRIFICES and KEYWORD_SACRIFICES[keyword][1] == "yours":
            yield _keyword_link(
                tree, keyword, delivery="granted:token", repeatable=repeatable
            )
    for sdef in list_field(node, "static_abilities"):
        affected = getattr(sdef, "affected", None)
        group = tag_of(affected) in _FILTERS
        lowered = affected if group else getattr(node, "target", None)
        if (
            not token
            and pt_mod_signs(sdef)[1] < 0
            and filter_can_name_creature(lowered, self_is_creature=False)
        ):
            yield _death_link(
                tree,
                "shrink",
                whose=_side(filter_controller(lowered, unit), "either"),
                reach="all" if group else "one",
                role="effect",
                delivery=delivery,
                repeatable=repeatable,
                verb="GenericEffect",
                types=("Creature",),
                amount=_static_amount(sdef),
                narrowed=_narrowing(lowered),
            )
        for definition, kind in _grants(list_field(sdef, "modifications")):
            yield from _granted_links(
                tree,
                definition,
                kind,
                node if token else lowered,
                leaves=leaves,
                repeatable=repeatable or (token and kind == "Activated"),
            )


def _comes_back(tree: ConceptTree, unit: AbilityUnit) -> str:
    """How what a unit exiles returns: ``blink`` when the same ability puts it
    back onto the battlefield (Cloudshift's "then return that card", Flickerwisp's
    delayed return), ``until_leaves`` when another ability of the card returns
    what the card exiled (Oblivion Ring), else ``""``."""

    def returns(nodes: tuple[ConceptNode, ...], targets: frozenset[str]) -> bool:
        return any(
            tag_of(node) in ("ChangeZone", "ChangeZoneAll")
            and getattr(node, "destination", None) == "Battlefield"
            and tag_of(getattr(node, "target", None)) in targets
            for _cnode, node in _instructions(nodes)
        )

    if returns(unit.effects, frozenset({"TrackedSet", "ParentTarget"})):
        return "blink"
    if any(returns(u.effects, frozenset({"ExiledBySource"})) for u in tree.units):
        return "until_leaves"
    return ""


def _way(link: DeathLink) -> DeathLink:
    """A link without its number and its condition: what a restated "it"
    ("deals 4 damage instead if …") shares with the link it restates."""
    return replace(link, amount=None, conditional=False)


def death_links(tree: ConceptTree, *, leaves: bool = False) -> list[DeathLink]:
    """Every way the card's own text can make a creature die (CR 700.4); with
    ``leaves``, every way it can make a permanent leave the battlefield
    (:func:`leave_links`: the death links are the slice of those that put a
    creature into a graveyard). A link repeats when its ability can go off
    again while the card stays on the battlefield (``reads.unit_repeats``, an
    "enters or attacks" trigger firing on each attack)."""
    links: list[DeathLink] = []
    for unit in tree.units:
        delivery = unit_delivery(unit, tree)
        repeatable = unit_repeats(unit, tree, attacks_again=True)
        back = _comes_back(tree, unit) if leaves else ""
        mana = (
            sum(
                cost_mana_value(getattr(leaf, "cost", None)) or 0
                for _cost, leaf in _instructions(unit.costs)
                if tag_of(leaf) == "Mana"
            )
            if delivery == "activated"
            else None
        )
        for role, nodes in (("effect", unit.effects), ("cost", unit.costs)):
            for cnode, node in _instructions(nodes):
                if cnode.concept == "devour" and tag_of(node) == "Unimplemented":
                    # a devour phase could not parse, read by the recovery
                    # stage ("Devour X, where X is …" — Thromok the Insatiable)
                    links.append(_keyword_link(tree, "Devour"))
                    continue
                recovered = cnode.concept in RECOVERED_ROUTES
                if recovered and tag_of(node) == "Unimplemented":
                    # phase could not parse it; the recovery stage's reading
                    # stands in
                    link = _recovered_link(
                        tree, cnode, role, delivery=delivery, repeatable=repeatable
                    )
                else:
                    # A payment to keep the permanent comes due at your
                    # upkeep, not at the cast: each one for cumulative upkeep
                    # (Phyrexian Soulgorger's "Cumulative upkeep—Sacrifice a
                    # creature", CR 702.24a), the next one for echo (CR
                    # 702.30a).
                    at_upkeep = cnode.cost_surface in ("upkeep", "echo")
                    link = _link(
                        tree,
                        node,
                        role,
                        delivery="triggered:phase" if at_upkeep else delivery,
                        repeatable=repeatable or cnode.cost_surface == "upkeep",
                        unit=unit,
                        root=unit.node,
                        cnode=cnode,
                        leaves=leaves,
                        back=back,
                        mana=mana,
                    )
                again = tag_of(getattr(node, "target", None)) in _IT
                if link and not (again and _way(link) in map(_way, links)):
                    # an "it" that restates the link before it ("deals 4
                    # damage instead" — Galvanic Blast) is the same way
                    links.append(link)
                if leaves and not again:
                    links.extend(
                        _counter_damage_links(
                            tree,
                            node,
                            role,
                            delivery=delivery,
                            repeatable=repeatable,
                            unit=unit,
                            mana=mana,
                        )
                    )
                if role == "effect" and tag_of(node) in _CONFERRING:
                    links.extend(
                        _conferred_links(
                            tree,
                            node,
                            delivery=delivery,
                            repeatable=repeatable,
                            leaves=leaves,
                            unit=unit,
                        )
                    )
        links.extend(_static_links(tree, unit, leaves=leaves))
    if "Overload" in tree.card_keywords:
        # 702.96a: cast for its overload cost, the spell's text has "each" for
        # every "target". Each link of the spell that reaches one permanent
        # has a second form that reaches all.
        links.extend(
            replace(link, reach="all", verb="Overload")
            for link in list(links)
            if link.delivery == "spell"
            and link.role == "effect"
            and link.reach == "one"
        )
    for keyword in tree.card_keywords:
        if keyword in KEYWORD_SACRIFICES:
            if KEYWORD_SACRIFICES[keyword][1] == "self" and not tree.is_type(
                "Creature"
            ):
                continue  # the permanent sacrificed is no creature
            links.append(_keyword_link(tree, keyword))
    for unit in tree.iter_units("static"):
        # A keyword the card gives spells you cast ("The first instant or
        # sorcery spell you cast each turn has casualty 2" — Anhelo, the
        # Painter; CR 113.1a: abilities "can also be granted to objects by
        # rules or effects"): its sacrifice is yours to make while the card
        # stays.
        keyword = cast_with_keyword_name(unit.node)
        if (
            keyword in KEYWORD_SACRIFICES
            and KEYWORD_SACRIFICES[keyword][1] == "yours"
            and filter_controller(getattr(unit.node, "affected", None)) != "Opponent"
        ):
            links.append(
                _keyword_link(tree, keyword, delivery="granted:cost", repeatable=True)
            )
    if tree.is_type("Creature") and "Saga" in tree.card_subtypes:
        # 704.5s: once a Saga's lore counters reach its final chapter number
        # and that chapter has left the stack, "that Saga's controller
        # sacrifices it" — a state-based action, so no effect node carries it.
        links.append(
            _death_link(
                tree,
                "sacrifice",
                rule="CR 704.5s + 701.21a + 700.4",
                whose="self",
                reach="one",
                role="effect",
                delivery="state",
                repeatable=False,
                verb="Saga",
            )
        )
    return links


def _keyword_link(
    tree: ConceptTree,
    keyword: str,
    *,
    delivery: str | None = None,
    repeatable: bool | None = None,
) -> DeathLink:
    """The sacrifice a keyword's own rule makes (:data:`KEYWORD_SACRIFICES`):
    on the card as printed, or — with ``delivery`` and ``repeatable`` stated
    — as the card hands the keyword out (to a spell you cast, to a token it
    makes)."""
    rule, whose, how, again = KEYWORD_SACRIFICES[keyword]
    return _death_link(
        tree,
        "sacrifice",
        rule=f"{rule} + 701.21a + 700.4",
        whose=whose,
        reach="one",
        role="cost" if how == "cost" else "effect",
        delivery=delivery or how,
        repeatable=again if repeatable is None else repeatable,
        verb=keyword,
        tokens_only=keyword in KEYWORD_TOKEN_SACRIFICES,
    )


def unit_death_waits(tree: ConceptTree, unit: AbilityUnit) -> list[DeathWait]:
    """The waits of one trigger of the card: a creature dying, or a sacrifice
    (``sacrificed`` / ``exploited``, which a sacrifice alone feeds). A sacrifice
    wait is kept whatever it watches ("Whenever you sacrifice a permanent"):
    its ``types`` say what that is. Empty for any other unit."""
    if unit.origin != "trigger":
        return []
    trig = unit.node
    event = unit.trigger_event or ""
    clauses = list_field(trig, "zone_change_clauses")
    # One clause of several can watch a death (Syr Konrad, the Grim).
    dying = [
        getattr(clause, "valid_card", None)
        for clause, move in zip(clauses, trigger_zone_changes(trig), strict=False)
        if move == _DIES
    ]
    if dying:
        valids, event = dying, "dies"
    elif (
        event == "dies"
        or (
            getattr(trig, "origin", None),
            getattr(trig, "destination", None),
        )
        == _DIES
    ):
        valids, event = [getattr(trig, "valid_card", None)], "dies"
    elif event in SACRIFICE_EVENTS:
        valids = [getattr(trig, "valid_card", None)]
    else:
        return []
    waits: list[DeathWait] = []
    for valid in valids:
        if (
            event != "sacrificed"
            and filter_can_name_creature(
                valid, self_is_creature=tree.is_type("Creature")
            )
            is False
        ):
            continue
        waits.append(
            DeathWait(
                tree.name,
                event,
                *_wait_scope(tree, valid, unit),
                subtypes=filter_subtypes(valid),
                tokens=_watches_tokens(valid),
                narrowed=tuple(
                    sorted(set(filter_predicates(valid)) - _READ_WAIT_PREDICATES)
                ),
            )
        )
    return waits


def unit_leave_waits(tree: ConceptTree, unit: AbilityUnit) -> list[DeathWait]:
    """The wait of a trigger on a permanent leaving the battlefield for any
    zone (CR 603.6c; phase's ``LeavesBattlefield``), as a wait whose event is
    ``leaves``: every leave link of a matching type feeds it, a blink and a
    bounce as much as a death. Empty for any other unit; a "dies" trigger is
    :func:`unit_death_waits`'."""
    if unit.origin != "trigger" or unit.trigger_event != "leaves":
        return []
    valid = getattr(unit.node, "valid_card", None)
    return [
        DeathWait(
            tree.name,
            "leaves",
            *_wait_scope(tree, valid, unit),
            subtypes=filter_subtypes(valid),
            tokens=_watches_tokens(valid),
            narrowed=tuple(
                sorted(set(filter_predicates(valid)) - _READ_WAIT_PREDICATES)
            ),
        )
    ]


def death_waits(tree: ConceptTree) -> list[DeathWait]:
    """Every trigger of the card that waits for a creature dying, or for a
    sacrifice (:func:`unit_death_waits`)."""
    return [wait for unit in tree.units for wait in unit_death_waits(tree, unit)]


#: The predicates of a watched filter the wait's other facts already carry:
#: ``another``, ``tokens``, the attached host (``_wait_scope``), and ownership
#: (a creature you control is, but for a stolen one, a creature you own).
_READ_WAIT_PREDICATES: frozenset[str] = frozenset(
    {"Another", "Token", "NonToken", "Owned", "EquippedBy", "EnchantedBy"}
)


def _watches_tokens(valid: object) -> bool | None:
    """``True`` when every part of the watched filter names only tokens, ``False``
    when every part names only nontokens, else ``None`` (the card itself, the
    creature an Aura or Equipment is on, a filter that says neither)."""
    if tag_of(valid) not in ("Typed", "Or", "And"):
        return None
    parts = list_field(valid, "filters") if tag_of(valid) in ("Or", "And") else [valid]
    marks = {
        ("Token" in preds) - ("NonToken" in preds)
        for part in parts
        for preds in (set(filter_predicates(part)),)
    }
    if marks == {1}:
        return True
    return False if marks == {-1} else None


def _wait_scope(
    tree: ConceptTree, valid: object, unit: AbilityUnit
) -> tuple[str, bool, tuple[str, ...]]:
    """Whose creature a wait watches, whether it says "another", and the core
    types it names."""
    tag = tag_of(valid)
    if tag is None:
        return "any", False, ()
    if tag == "SelfRef":
        return "self", False, ()
    if tag == "AttachedTo":  # the creature this Aura or Equipment is on
        return host_side(tree, valid) or "any", False, ("Creature",)
    parts = list_field(valid, "filters") if tag in ("Or", "And") else [valid]
    whose: set[str] = set()
    another = False
    types: list[str] = []
    for part in parts:
        if not isinstance(part, TypedMirrorNode):
            continue
        if tag_of(part) == "SelfRef":
            whose.add("self")
            continue
        whose.add(_side(filter_controller(part, unit), "any"))
        another |= "Another" in filter_predicates(part)
        types += filter_core_types(part)
    wide = whose - {"self"}
    if "any" in wide or len(wide) > 1:
        return "any", another, tuple(dict.fromkeys(types))
    return (wide.pop() if wide else "self"), another, tuple(dict.fromkeys(types))


def _types_meet(link: DeathLink, wait: DeathWait) -> bool:
    """Whether the permanent a link moves can be one a "leaves" wait watches:
    either names any permanent or none, or they share a type."""
    if not link.types or not wait.types:
        return True
    named = {*link.types, *wait.types}
    return "Permanent" in named or bool(set(link.types) & set(wait.types))


def feeds(link: DeathLink, wait: DeathWait) -> bool:
    """Can this link make the creature that wait watches die? ``yours`` /
    ``theirs`` are read from one player's seat: the card with the link and the
    card with the wait are in the same deck."""
    if wait.event in SACRIFICE_EVENTS and link.route != "sacrifice":
        # A sacrifice is its own act, its controller moving the permanent (CR
        # 701.21a); destruction comes only from a "destroy" effect or the
        # lethal-damage and deathtouch state-based actions (CR 701.8b).
        return False
    if wait.event == "leaves" and not _types_meet(link, wait):
        return False
    if link.tokens_only and (wait.tokens is False or wait.whose == "self"):
        # Only a token the card made dies: no nontoken creature, and never the
        # card with the wait (CR 111.1: a token is not a card).
        return False
    if wait.whose == "any":
        return True
    if wait.whose in ("self", "yours"):  # one of your own has to die
        return link.whose in ("yours", "either", "self") and (
            wait.whose == "yours" or link.whose != "self"
        )
    return link.whose in ("theirs", "either")


@card_read("death_links")
def card_death_links(card: dict) -> tuple[DeathLink, ...]:
    """:func:`death_links` over every face's tree of ``card``."""
    return tuple(link for tree in trees_for(dict(card)) for link in death_links(tree))


@card_read("death_waits")
def card_death_waits(card: dict) -> tuple[DeathWait, ...]:
    """:func:`death_waits` over every face's tree of ``card``."""
    return tuple(wait for tree in trees_for(dict(card)) for wait in death_waits(tree))


def leave_links(tree: ConceptTree) -> tuple[DeathLink, ...]:
    """Every way the card's own text can make a permanent leave the battlefield:
    the death links, and every destroy, sacrifice, exile, return to hand and
    tuck of a permanent of any type. Each says what the permanent has to be
    (``types``, ``creature``), where it goes (``to``) and whether it comes back
    (``back``). Walked once a tree (``reads.memo_on``): the card read, the
    lanes that are views over the links and the ledger share it."""
    return memo_on(
        tree, "_xw_leave_links", lambda t: tuple(death_links(t, leaves=True))
    )


@card_read("leave_links")
def card_leave_links(card: dict) -> tuple[DeathLink, ...]:
    """:func:`leave_links` over every face's tree of ``card``."""
    return tuple(link for tree in trees_for(dict(card)) for link in leave_links(tree))
