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
from dataclasses import dataclass
from typing import TYPE_CHECKING

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.lanes._shared import sacrificing_side
from mtg_utils._card_ir.crosswalk.reads import (
    acts_on_a_group,
    corrected_scope,
    counter_kind_any,
    effect_decided_by_another,
    filter_can_name_creature,
    filter_controller,
    filter_core_types,
    filter_predicates,
    filter_subtypes,
    has_structural_legend_rule_off,
    iter_cost_leaves,
    iter_static_defs,
    list_field,
    negative_pt_field,
    static_affected,
    tag_of,
    trigger_zone_changes,
    unit_repeats,
)
from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode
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
}

#: The routes indestructible does not stop. 702.12b: "A permanent with
#: indestructible can't be destroyed. Such permanents aren't destroyed by lethal
#: damage, and they ignore the state-based action that checks for lethal damage."
#: 701.8b: a permanent "put into its owner's graveyard for any other reason ...
#: hasn't been 'destroyed'" — a sacrifice (701.21a: "Sacrificing a permanent
#: doesn't destroy it"), a direct move, toughness 0 (704.5f) and the legend rule
#: (704.5j) all still put it there. A fight is damage.
PAST_INDESTRUCTIBLE: frozenset[str] = frozenset(
    {"sacrifice", "move", "shrink", "legend"}
)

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

#: A move's target that points back at something moved earlier: the return
#: half of a blink, not a new instruction.
_BACK_REFERENCES: frozenset[str] = frozenset(
    {"TrackedSet", "ParentTarget", "ExiledBySource"}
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
    "SwitchPT": "a 0-power creature's toughness becomes 0 (CR 613.4d)",
    "ExchangeLifeWithStat": "toughness set to a life total (CR 701.12g)",
    # Containers whose contents this read doesn't open.
    "GenericEffect": "a conferred continuous effect: -N/-N, a granted ability",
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
    #: ``("Artifact",)``; ``("Permanent",)`` any). Empty where the read names
    #: none (a keyword's row, a static).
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

    @property
    def past_indestructible(self) -> bool:
        """Whether the route still kills an indestructible creature
        (:data:`PAST_INDESTRUCTIBLE`, CR 702.12b)."""
        return self.route in PAST_INDESTRUCTIBLE


@dataclass(frozen=True)
class DeathWait:
    """One trigger of a card that waits for a creature dying or being sacrificed."""

    card: str
    event: str  # dies | sacrificed | exploited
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
        types=types,
        to=to,
        back=back,
        creature=creature,
    )


def _delivery(unit: AbilityUnit, tree: ConceptTree) -> str:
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


def _host_side(tree: ConceptTree, affected: object) -> str | None:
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
    to = "graveyard"
    if route == "move":
        moved = _moves_to(tree, node, target, leaves=leaves)
        if moved is None:
            return None
        to = moved
    if tag == "ChooseAndSacrificeRest":
        hit: bool | None = "Creature" in list_field(node, "categories")
    else:
        hit = filter_can_name_creature(
            target, self_is_creature=tree.is_type("Creature")
        )
    side = cnode.scope if cnode is not None else ""
    if hit is None:  # a back-reference, or a filter phase left empty
        hit = cnode is not None and "Creature" in cnode.subject
    elif cnode is not None:
        # The filter names the object; the substrate's scope for one with no
        # controller is a default, not a reading ("target legendary permanent").
        side = corrected_scope(cnode) or ""
    types = _named_types(tree, node, target, cnode)
    if not hit and not (leaves and types and route in ("destroy", "sacrifice", "move")):
        # No creature: a death link names one, and so do damage, a fight and a
        # toughness reduction; a wider link needs a permanent type to name.
        return None
    if reach == "one" and acts_on_a_group(node, unit):
        reach = "all"
    if tag_of(target) == "SelfRef":
        whose = "self"
    elif route == "sacrifice":
        whose = "yours" if role == "cost" else sacrificing_side(unit, node)
    elif route == "fight":
        whose = "either"  # both creatures are dealt damage (CR 701.14a)
    else:
        whose = _side(filter_controller(target, unit), "") or _side(side, "either")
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
    itself where it is a permanent, or a filter with a permanent type and no
    other zone."""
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
    return zones <= {"Battlefield"} and bool(
        set(filter_core_types(filt)) & set(PERMANENT_TYPES)
    )


def _named_types(
    tree: ConceptTree, node: TypedMirrorNode, target: object, cnode: ConceptNode | None
) -> tuple[str, ...]:
    """The permanent types an instruction names: its filter's core types, the
    card's own for the card itself, a keep-one sacrifice's categories, or — for
    a back-reference — the types the tree read for it."""
    if tag_of(node) == "ChooseAndSacrificeRest":
        named = list_field(node, "categories")
    elif tag_of(target) == "SelfRef":
        named = [kind for kind in PERMANENT_TYPES if tree.is_type(kind)]
    else:
        named = list(filter_core_types(target))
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


def _static_links(tree: ConceptTree, unit: AbilityUnit) -> Iterator[DeathLink]:
    """The links a static ability makes: a toughness reduction it applies (CR
    704.5f), and the abilities it grants ("... has '{T}: Destroy target black
    creature.'" — CR 113.1a: "Abilities can also be granted to objects by rules
    or effects")."""
    if unit.origin != "static":
        return
    for sdef in iter_static_defs(unit.node):
        affected = static_affected(sdef, unit)
        for mod in list_field(sdef, "modifications"):
            value = getattr(mod, "value", None)
            if (
                tag_of(mod) == "AddToughness"
                and isinstance(value, int)
                and value < 0
                and filter_can_name_creature(
                    affected, self_is_creature=tree.is_type("Creature")
                )
            ):
                yield _static_shrink(tree, affected, unit)
            definition = getattr(mod, "definition", None)
            if isinstance(definition, TypedMirrorNode):
                yield from _granted_links(tree, definition)


def _static_shrink(tree: ConceptTree, affected: object, unit: AbilityUnit) -> DeathLink:
    """A static toughness reduction's link: on the card itself, on the one
    creature an Aura or Equipment is attached to (:func:`_host_side`), or on
    every creature its filter names."""
    is_self = tag_of(affected) == "SelfRef"
    one = is_self or bool(_ATTACHED_HOST_PREDICATES & set(filter_predicates(affected)))
    if is_self:
        whose = "self"
    else:
        whose = (one and _host_side(tree, affected)) or _side(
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
    )


def _granted_links(
    tree: ConceptTree, definition: TypedMirrorNode
) -> Iterator[DeathLink]:
    """The links of an ability a static grants: its first effect and its cost."""
    kind = getattr(definition, "kind", None)
    kind = kind if isinstance(kind, str) else "ability"
    again = kind == "Activated"
    how = f"granted:{kind.lower()}"
    effect = getattr(definition, "effect", None)
    if isinstance(effect, TypedMirrorNode):
        link = _link(
            tree, effect, "effect", delivery=how, repeatable=again, root=definition
        )
        if link:
            yield link
    for leaf in iter_cost_leaves(getattr(definition, "cost", None)):
        link = _link(tree, leaf, "cost", delivery=how, repeatable=again)
        if link:
            yield link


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


def death_links(tree: ConceptTree, *, leaves: bool = False) -> list[DeathLink]:
    """Every way the card's own text can make a creature die (CR 700.4); with
    ``leaves``, every way it can make a permanent leave the battlefield
    (:func:`leave_links`: the death links are the slice of those that put a
    creature into a graveyard). A link repeats when its ability can go off
    again while the card stays on the battlefield (``reads.unit_repeats``, an
    "enters or attacks" trigger firing on each attack)."""
    links: list[DeathLink] = []
    for unit in tree.units:
        delivery = _delivery(unit, tree)
        repeatable = unit_repeats(unit, tree, attacks_again=True)
        back = _comes_back(tree, unit) if leaves else ""
        for role, nodes in (("effect", unit.effects), ("cost", unit.costs)):
            for cnode, node in _instructions(nodes):
                recovered = cnode.concept in RECOVERED_ROUTES
                if recovered and tag_of(node) == "Unimplemented":
                    # phase could not parse it; the recovery stage's reading
                    # stands in
                    link = _recovered_link(
                        tree, cnode, role, delivery=delivery, repeatable=repeatable
                    )
                else:
                    link = _link(
                        tree,
                        node,
                        role,
                        delivery=delivery,
                        repeatable=repeatable,
                        unit=unit,
                        root=unit.node,
                        cnode=cnode,
                        leaves=leaves,
                        back=back,
                    )
                if link:
                    links.append(link)
        links.extend(_static_links(tree, unit))
    for keyword in tree.card_keywords:
        if keyword in KEYWORD_SACRIFICES:
            rule, whose, how, again = KEYWORD_SACRIFICES[keyword]
            if whose == "self" and not tree.is_type("Creature"):
                continue  # the permanent sacrificed is no creature
            links.append(
                _death_link(
                    tree,
                    "sacrifice",
                    rule=f"{rule} + 701.21a + 700.4",
                    whose=whose,
                    reach="one",
                    role="cost" if how == "cost" else "effect",
                    delivery=how,
                    repeatable=again,
                    verb=keyword,
                    tokens_only=keyword in KEYWORD_TOKEN_SACRIFICES,
                )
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
    elif event in ("sacrificed", "exploited"):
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
        return _host_side(tree, valid) or "any", False, ("Creature",)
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


def feeds(link: DeathLink, wait: DeathWait) -> bool:
    """Can this link make the creature that wait watches die? ``yours`` /
    ``theirs`` are read from one player's seat: the card with the link and the
    card with the wait are in the same deck."""
    if wait.event in ("sacrificed", "exploited") and link.route != "sacrifice":
        # A sacrifice is its own act, its controller moving the permanent (CR
        # 701.21a); destruction comes only from a "destroy" effect or the
        # lethal-damage and deathtouch state-based actions (CR 701.8b).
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


def leave_links(tree: ConceptTree) -> list[DeathLink]:
    """Every way the card's own text can make a permanent leave the battlefield:
    the death links, and every destroy, sacrifice, exile, return to hand and
    tuck of a permanent of any type. Each says what the permanent has to be
    (``types``, ``creature``), where it goes (``to``) and whether it comes back
    (``back``)."""
    return death_links(tree, leaves=True)


@card_read("leave_links")
def card_leave_links(card: dict) -> tuple[DeathLink, ...]:
    """:func:`leave_links` over every face's tree of ``card``."""
    return tuple(link for tree in trees_for(dict(card)) for link in leave_links(tree))
