"""The cost-change family's links (ADR-0070's amendment "the cost-change family's
links"): one :class:`CostLink` per way a card's own text changes what a spell or an
ability COSTS. Facts, never a verdict; read by nothing yet.

The rules:
- CR 601.2f: the total cost is the mana cost or an alternative cost, plus every
  additional cost and cost increase, minus every cost reduction; reduced to nothing it
  is {0} and can't be less.
- CR 602.2b: an activated ability's activation cost is its analog of a spell's mana
  cost, so the same changes apply to it.
- CR 118.7 and its subrules: a reduction of generic mana touches only the generic
  part (118.7a); a coloured or colourless reduction the cost doesn't ask for reduces
  generic mana (118.7b to 118.7d).
- CR 118.8: an additional cost, paid with the mana cost.
- CR 118.9: an ALTERNATIVE cost is paid RATHER THAN the mana cost ("You may cast
  [this] without paying its mana cost"). It is no change to a cost, so no link of this
  family: alternative costs stay with ``ConceptTree.card_alt_costs`` /
  ``card_curve_costs`` and the unread modes listed here.
- The cost keywords, each by its own rule:
  - affinity (CR 702.41a) and undaunted (CR 702.125a): a reduction "for each" thing;
  - convoke (CR 702.51a), delve (CR 702.66a) and improvise (CR 702.126a): a way to pay
    part of the total cost by tapping or exiling things "rather than pay that mana".
    Their link says what it spends.

What a link says:
- ``what``: the card's own spell (``itself``), other spells (``spells``), activated
  abilities (``abilities``), one named ability (``ability:<keyword>``: cycling,
  equip), the card's own activated ability (``its_ability``), a special action
  (``action:<action>``: plot).
- ``whose``: the player whose spells or abilities it changes: yours, theirs (a tax
  when it raises), each player's, or ``permitted`` (the player a casting permission
  names).
- ``direction``: ``reduce``, ``raise``, ``minimum`` (a cost raised to at least an
  amount), ``pay_instead`` (convoke, delve, improvise).
- The amount: ``amount`` (generic mana a unit), ``shards`` (coloured symbols),
  ``amount_kind``, ``counts`` (what a "for each" amount counts), ``floor`` (the mana
  the change can't take a cost below), ``extra`` (a non-mana cost added: life).
- ``narrowed`` and ``types``: what the change applies to.
- ``condition``: a state condition, as its tag.
- ``delivery`` and ``lasts``.
- The terms facts of a one-shot instruction.

Built by structure over phase's static modes (``ModifyCost``, ``ReduceAbilityCost``,
``ReduceActionCost``, ``DefilerCostReduction``, ``ImposeAdditionalCost``), an
activated ability's own ``cost_reduction``, the one-shot effects
(``ReduceNextSpellCost``; a casting permission's ``cast_cost_modifier``) and the cost
keywords of the phase record. The card's own discount is read by the same shared read
``commander_cost`` and ``links.cast_turn`` price it by
(``commander_cost.discount_from_node``); its reading is carried as ``self_read``.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import having, how_many, legacy, terms
from mtg_utils._analysis.links.choices import Option, option_of
from mtg_utils._analysis.links.deaths import _narrowing, ability_key, host_side
from mtg_utils._analysis.links.draws import plotted_from_hand
from mtg_utils._analysis.links.life import _TURNED_LAYOUTS, _unit_way
from mtg_utils._analysis.links.outcomes import Branch
from mtg_utils._card_ir.crosswalk.reads import (
    OPPONENT_ACTOR_TAGS,
    added_static_mode,
    condition_reads,
    effect_owner_player_scope,
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_subtypes,
    fixed_count,
    iter_typed_nodes,
    list_field,
    memo_on,
    modify_cost_mode,
    names_attached_object,
    since_your_last_turn,
    spells_cast_this_turn,
    static_mode_field,
    static_mode_tag,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.trees import phase_records_for, trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree
    from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode

#: The static modes read here.
STATIC_READS: frozenset[str] = frozenset(
    {
        "ModifyCost",
        "ReduceAbilityCost",
        "ReduceActionCost",
        "DefilerCostReduction",
        "ImposeAdditionalCost",
        "CastFromHandFree",
    }
)

#: The static modes that bear on a cost but are no change to one, each with why.
UNREAD_COST_STATIC_MODES: dict[str, str] = {
    "AlternativeKeywordCost": "an alternative cost (CR 118.9)",
    "CastWithAlternativeCost": "an alternative cost (CR 118.9)",
    "CastWithKeyword": "a keyword granted to spells, read by its own rule",
    "PayLifeAsColoredMana": "another way to pay a coloured symbol, not a change",
    "CantPayCost": "a restriction on paying, not a change",
    "SpendManaAsAnyColor": "what mana pays, not what the cost is",
    "ExileCastPermission": "a permission to cast; its extra cost is the permission's",
    "GraveyardCastPermission": "a permission to cast; its extra cost is the "
    "permission's",
    "TopOfLibraryCastPermission": "a permission to cast",
    "Other": "phase's catch-all for a static it does not type: a cost change can "
    "hide there",
    "Unknown": "phase's catch-all for a static it does not type: a cost change can "
    "hide there",
}

#: The effects read here: a one-shot reduction of the next spell, and a casting
#: permission's own cost change (``cast_cost_modifier``).
EFFECT_READS: frozenset[str] = frozenset(
    {"ReduceNextSpellCost", "CastFromZone", "GrantCastingPermission"}
)

#: The effects that bear on a cost but are no change to one, each with why.
UNREAD_COST_EFFECTS: dict[str, str] = {
    "FreeCastFromZones": "an alternative cost: without paying its mana cost (CR 118.9)",
    "MiracleCast": "an alternative cost: the miracle cost (CR 702.94a)",
    "MadnessCast": "an alternative cost: the madness cost (CR 702.35a)",
    "CastCopyOfCard": "a copy cast without paying its mana cost",
    "PayCost": "a cost paid, not a cost changed",
}

#: The data-carrying static modes that change no cost (phase's schema).
NO_COST_STATIC_MODES: frozenset[str] = frozenset(
    {
        "AbilityTriggered",
        "ActivateAsInstant",
        "ActivateAsThoughUnactivated",
        "AdditionalLandDrop",
        "AttachmentRestriction",
        "BlockRestriction",
        "CantActivateDuring",
        "CantBeActivated",
        "CantBeBlockedBy",
        "CantBeBlockedByMoreThan",
        "CantBeBlockedExceptBy",
        "CantBeCast",
        "CantBeTargeted",
        "CantCastDuring",
        "CantCastFrom",
        "CantCauseForcedAction",
        "CantCauseSacrificeOrExile",
        "CantDraw",
        "CantHaveKeyword",
        "CantSacrifice",
        "CantSearchLibrary",
        "ChangesController",
        "CombatAlone",
        "ControlPlayersDuringOwnLibrarySearch",
        "CountersCantBeRemoved",
        "CountersPersistAcrossZones",
        "CountsAsNamed",
        "CrewContribution",
        "DamageAsThoughSourceHad",
        "DamagePreventionDisabled",
        "DoubleTriggers",
        "DrawFromBottom",
        "EntersWithAdditionalCounters",
        "Explored",
        "ExtraBlockers",
        "FinalSagaChapterAbility",
        "IgnoreLandwalkForBlocking",
        "KeywordAbilityActivated",
        "MaxAttackersEachCombat",
        "MaxBlockersEachCombat",
        "MaxUntapPerType",
        "MaximumHandSize",
        "MayLookAtTopOfLibrary",
        "ModifyActivationLimit",
        "MustAttackDefender",
        "MustBeBlocked",
        "MustBeBlockedByAll",
        "PerTurnCastLimit",
        "PerTurnDrawLimit",
        "Planeswalked",
        "PlayerProtection",
        "RestrictLibrarySearchToTop",
        "RevealHand",
        "RevealTopOfLibrary",
        # "You don't lose the game for having 0 or less life" (Phyrexian Unlife)
        "RuleModExemption",
        "SkipStep",
        "StepEndUnspentMana",
        "SuppressTriggers",
    }
)

#: The effects that change no cost.
NO_COST_EFFECTS: frozenset[str] = frozenset(
    {
        "AbandonScheme",
        "Adapt",
        "AddPendingETBCounters",
        "AddPendingEntersModifications",
        "AddRestriction",
        "AddTargetReplacement",
        "AdditionalPhase",
        "Amass",
        "Animate",
        "ApplyPerpetual",
        "ApplyPostReplacementDamage",
        "ApplySticker",
        "ArrangeLibraryTop",
        "ArrangePlanarDeckTop",
        "AssembleContraptionOnSprocket",
        "AssembleContraptions",
        "AssembleContraptionsFromRollDifference",
        "Attach",
        "BecomeBlocked",
        "BecomeCopy",
        "BecomeMonarch",
        "BecomePrepared",
        "BecomeSaddled",
        "BecomeUnprepared",
        "Behold",
        "BlightEffect",
        "Bolster",
        "Bounce",
        "BounceAll",
        "Cascade",
        "ChangeSpeed",
        "ChangeTargets",
        "ChangeZone",
        "ChangeZoneAll",
        "ChaosEnsues",
        "Choose",
        "ChooseAndSacrificeRest",
        "ChooseAugmentAndCombineWithHost",
        "ChooseCard",
        "ChooseCounterAdjustment",
        "ChooseCounterKind",
        "ChooseDamageSource",
        "ChooseDrawnThisTurnPayOrTopdeck",
        "ChooseFromZone",
        "ChooseObjectsIntoTrackedSet",
        "ChooseOneOf",
        "ChoosePermanent",
        "Clash",
        "Cleanup",
        "Cloak",
        "CollectEvidence",
        "CombineHost",
        "CompletePlayerAction",
        "Conjure",
        "Connive",
        "ControlNextTurn",
        "CopySpell",
        "CopyTokenBlockingAttacker",
        "CopyTokenOf",
        "Counter",
        "CounterAll",
        "CrankContraptions",
        "CreateBoon",
        "CreateCardCopyByName",
        "CreateDamageReplacement",
        "CreateDelayedTrigger",
        "CreateDrawReplacement",
        "CreateEmblem",
        "CreatePlaneswalkReplacement",
        "CreateTokenCopyFromPool",
        "DamageAll",
        "DamageEachPlayer",
        "DealDamage",
        "Destroy",
        "DestroyAll",
        "Detain",
        "Dig",
        "Discard",
        "DiscardCard",
        "Discover",
        "Double",
        "DoublePT",
        "DoublePTAll",
        "DraftFromSpellbook",
        "Draw",
        "EachDealsDamageEqualToPower",
        "EachPlayerCopyChosen",
        "EachSourceDealsDamage",
        "EmpowerJace",
        "Encore",
        "EndCombatPhase",
        "EndTheTurn",
        "Endure",
        "EpicCopy",
        "ExchangeControl",
        "ExchangeLifeTotals",
        "ExchangeLifeWithStat",
        "ExileFaceDownPile",
        "ExileFromTopUntil",
        "ExileHaunting",
        "ExileResolvingSpellInsteadOfGraveyard",
        "ExileTop",
        "ExileTopCardContest",
        "Exploit",
        "Explore",
        "ExploreAll",
        "ExtraTurn",
        "Fight",
        "FlipCoins",
        "FlipPermanent",
        "ForEachCategory",
        "Forage",
        "ForceAttack",
        "ForceBlock",
        "GainActivatedAbilitiesOfTarget",
        "GainControl",
        "GainControlAll",
        "GainEnergy",
        "GainLife",
        "GenericEffect",
        "GiftDelivery",
        "GiveControl",
        "GivePlayerCounter",
        "Goad",
        "GoadAll",
        "GrantExtraLoyaltyActivations",
        "GrantNextSpellAbility",
        "Harness",
        "Heist",
        "HeistExile",
        "HideawayConceal",
        "HordePlayCard",
        "Incubate",
        "Intensify",
        "Investigate",
        "Learn",
        "LookAtFaceDown",
        "LoseAllPlayerCounters",
        "LoseLife",
        "LoseTheGame",
        "Mana",
        "Manifest",
        "ManifestDread",
        "Meld",
        "Mill",
        "ModifyAnnouncedX",
        "Monstrosity",
        "MoveCounters",
        "MultiplyCounter",
        "Myriad",
        "NoOp",
        "NoteManaSpent",
        "NoteNumber",
        "OpenAttractions",
        "OpenBoosterPack",
        "OpponentGuess",
        "PairWith",
        "PhaseIn",
        "PhaseOut",
        "PhysicalContest",
        "Planeswalk",
        "Populate",
        "PreventDamage",
        "ProcessRadCounters",
        "Proliferate",
        "ProliferateTarget",
        "Pump",
        "PumpAll",
        "PutAtLibraryPosition",
        "PutChosenCounter",
        "PutCounter",
        "PutCounterAll",
        "PutOnTopOrBottom",
        "PutSticker",
        "ReassembleContraption",
        "ReassembleContraptionOnSprocket",
        "RedistributeLifeTotals",
        "Regenerate",
        "RegisterBending",
        "RememberCard",
        "RemoveAllDamage",
        "RemoveCounter",
        "RemoveFromCombat",
        "Renown",
        "ReproduceEventCounters",
        "ReselectAttackTarget",
        "ResumeDamageBatch",
        "ReturnAsAura",
        "Reveal",
        "RevealChosenNumbers",
        "RevealFromHand",
        "RevealHand",
        "RevealTop",
        "RevealUntil",
        "ReverseTurnOrder",
        "RingTemptsYou",
        "Ripple",
        "RollDie",
        "RollToVisitAttractions",
        "RuntimeHandled",
        "Sacrifice",
        "Scry",
        "SearchLibrary",
        "SearchOutsideGame",
        "Seek",
        "SeparateIntoPiles",
        "SetClassLevel",
        "SetDayNight",
        "SetLifeTotal",
        "SetRoomDoorLock",
        "SetSchemeInMotion",
        "SetTapState",
        "Shuffle",
        "SkipNextStep",
        "SkipNextTurn",
        "SolveCase",
        "Specialize",
        "StartYourEngines",
        "Surveil",
        "Suspect",
        "SwapChosenLabels",
        "SwitchPT",
        "TakeTheInitiative",
        "TargetOnly",
        "TimeTravel",
        "Token",
        "Transform",
        "Tribute",
        "TurnFaceDown",
        "TurnFaceUp",
        "UnattachAll",
        "Unimplemented",
        "Unsuspect",
        "VentureInto",
        "VentureIntoDungeon",
        "Vote",
        "WinTheGame",
    }
)

#: The cost keywords read here, each by its own rule: what it does to the cost.
#: Offering and emerge reduce a total cost by a sacrificed permanent's mana value
#: (the coordinator's G184 on odd offer 4): a reduction, with what it sacrifices.
KEYWORD_READS: dict[str, tuple[str, str]] = {
    "Affinity": ("reduce", "702.41a"),
    "Undaunted": ("reduce", "702.125a"),
    "Offering": ("reduce", "702.48a"),
    "Emerge": ("reduce", "702.119a"),
    "Convoke": ("pay_instead", "702.51a"),
    "Delve": ("pay_instead", "702.66a"),
    "Improvise": ("pay_instead", "702.126a"),
}

#: THE TABLE of the keywords that cast the card's own spell AT ANOTHER COST (an
#: alternative cost, CR 118.9; plot's special action, CR 702.170a and d, whose cast
#: is without paying the mana cost): one row a keyword, its rule and what else the
#: cheaper cast costs its caster beside the mana (``""``; ``"returned"`` an unblocked
#: creature returned to its owner's hand). A new keyword of the form is a row here,
#: its share of casts a row of ``data/cheaper_casts.json`` (``cost_impact.own_cut``).
OTHER_COSTS: dict[str, tuple[str, str]] = {
    "Madness": ("702.35a", ""),
    "Plot": ("702.170a", ""),
    "Sneak": ("702.190a", "returned"),
    "Spectacle": ("702.137a", ""),
    "Surge": ("702.117a", ""),
}

#: The effect of the unit phase builds for a keyword of the table: the link names it
#: as its unit; a keyword with none keeps the keyword's own key.
_OTHER_COST_EFFECTS: dict[str, str] = {
    "Madness": "MadnessCast",
    "Plot": "Plotted",
}

#: The keywords that bear on a cost but change no cost of this family, each with
#: why: an alternative cost (CR 118.9), an additional cost (CR 118.8), and three
#: others.
UNREAD_COST_KEYWORDS: dict[str, str] = {
    "Bestow": "an alternative cost (CR 118.9)",
    "Blitz": "an alternative cost (CR 118.9)",
    "Cleave": "an alternative cost (CR 118.9)",
    "CommanderNinjutsu": "an alternative cost (CR 118.9)",
    "Dash": "an alternative cost (CR 118.9)",
    "Disguise": "an alternative cost (CR 118.9)",
    "Disturb": "an alternative cost (CR 118.9)",
    "Escape": "an alternative cost (CR 118.9)",
    "Evoke": "an alternative cost (CR 118.9)",
    "Flashback": "an alternative cost (CR 118.9)",
    "Foretell": "an alternative cost (CR 118.9)",
    "Freerunning": "an alternative cost (CR 118.9)",
    "Harmonize": "an alternative cost (CR 118.9)",
    "Impending": "an alternative cost (CR 118.9)",
    "JumpStart": "an alternative cost (CR 118.9)",
    "Mayhem": "an alternative cost (CR 118.9)",
    "Megamorph": "an alternative cost (CR 118.9)",
    "Miracle": "an alternative cost (CR 118.9)",
    "Morph": "an alternative cost (CR 118.9)",
    "Mutate": "an alternative cost (CR 118.9)",
    "Ninjutsu": "an alternative cost (CR 118.9)",
    "Overload": "an alternative cost (CR 118.9)",
    "Prototype": "an alternative cost (CR 118.9)",
    "Prowl": "an alternative cost (CR 118.9)",
    "Retrace": "an alternative cost (CR 118.9)",
    "Suspend": "an alternative cost (CR 118.9)",
    "Warp": "an alternative cost (CR 118.9)",
    "WebSlinging": "an alternative cost (CR 118.9)",
    "Bargain": "an additional cost (CR 118.8)",
    "Buyback": "an additional cost (CR 118.8)",
    "Casualty": "an additional cost (CR 118.8)",
    "Conspire": "an additional cost (CR 118.8)",
    "Entwine": "an additional cost (CR 118.8)",
    "Escalate": "an additional cost (CR 118.8)",
    "Kicker": "an additional cost (CR 118.8)",
    "Offspring": "an additional cost (CR 118.8)",
    "Replicate": "an additional cost (CR 118.8)",
    "Splice": "an additional cost (CR 118.8)",
    "Spree": "an additional cost (CR 118.8)",
    "Squad": "an additional cost (CR 118.8)",
    "Tiered": "an additional cost (CR 118.8)",
    "Assist": "another player pays part of the cost (CR 702.132a): no change",
    "Fuse": "casting both halves pays both mana costs: no change of either",
    "Waterbend": "a cost part of which may be paid by tapping, by its own rule",
}

#: The keywords that change no cost: every other keyword phase's card data and
#: schema name (the roster gate: a new keyword fails until it is classified).
NO_COST_KEYWORDS: frozenset[str] = frozenset(
    {
        "Absorb",
        "Afflict",
        "Afterlife",
        # the half's own cost, cast from the graveyard (CR 702.127a)
        "Aftermath",
        "Amplify",
        "Annihilator",
        "Ascend",
        "Augment",
        "Awaken",
        "Backup",
        "Banding",
        "BandsWithOther",
        "Battlecry",
        "Bloodthirst",
        "Bushido",
        "Cascade",
        "Champion",
        "Changeling",
        "Cipher",
        "Companion",
        "Compleated",
        "Craft",
        "Crew",
        "CumulativeUpkeep",
        "Cycling",
        "Daybound",
        "Deathtouch",
        "Decayed",
        "Defender",
        "Demonstrate",
        "Dethrone",
        "Devoid",
        "Devour",
        "DoubleStrike",
        "DoubleTeam",
        "Dredge",
        "Echo",
        "Embalm",
        "Enchant",
        "Encore",
        "Enlist",
        "Epic",
        "Equip",
        "Eternalize",
        "Evolve",
        "Exalted",
        "Exploit",
        "Explore",
        "Extort",
        "Fabricate",
        "Fading",
        "Fear",
        "Firebending",
        "FirstStrike",
        "Flanking",
        "Flash",
        "Flying",
        "ForMirrodin",
        "Fortify",
        "Frenzy",
        "Gift",
        "Graft",
        "Gravestorm",
        "Haste",
        "Haunt",
        "Hexproof",
        "HexproofFrom",
        "Hideaway",
        "Horsemanship",
        "Increment",
        "Indestructible",
        "Infect",
        "Ingest",
        "Intimidate",
        "JobSelect",
        "Landwalk",
        "LevelUp",
        "Lifelink",
        "LivingMetal",
        "LivingWeapon",
        "Melee",
        "Menace",
        "Mentor",
        "Mobilize",
        "Modular",
        "MoreThanMeetsTheEye",
        "Myriad",
        "Nightbound",
        "Outlast",
        "Paradigm",
        "Partner",
        "Persist",
        "Phasing",
        "Poisonous",
        "Protection",
        "Provoke",
        "Prowess",
        "Rampage",
        "Ravenous",
        "Reach",
        "ReadAhead",
        "Rebound",
        "Reconfigure",
        "Recover",
        "Reinforce",
        "Renown",
        "Riot",
        "Ripple",
        "Saddle",
        "Scavenge",
        "Shadow",
        "Shroud",
        "Skulk",
        "Soulbond",
        "Soulshift",
        "Specialize",
        "SplitSecond",
        "StartYourEngines",
        "StartingIntensity",
        "Station",
        "Storied",
        "Storm",
        "Sunburst",
        "Teamwork",
        "TotemArmor",
        "Toxic",
        "Training",
        "Trample",
        "TrampleOverPlaneswalkers",
        "Transfigure",
        "Transmute",
        "Tribute",
        "Typecycling",
        "Undying",
        "Unearth",
        "Unknown",
        "Unleash",
        "Vanishing",
        "Vigilance",
        "Ward",
        "Wither",
    }
)

#: What a "rather than pay that mana" keyword spends, from its rule, and what an
#: offering or emerge sacrifices.
KEYWORD_SPENDS: dict[str, str] = {
    "Convoke": "untapped_creature",
    "Delve": "graveyard_card",
    "Improvise": "untapped_artifact",
}

#: The rule each static mode's change reads by.
_MODE_RULE: dict[str, str] = {
    "ModifyCost": "601.2f",
    "ReduceAbilityCost": "602.2b",
    "ReduceActionCost": "601.2f",
    "DefilerCostReduction": "118.8",
    "ImposeAdditionalCost": "118.8",
    "CastFromHandFree": "118.9",
}

#: Whose spells a ``Typed`` filter's controller names.
_WHOSE: dict[str | None, str] = {"You": "yours", "Opponent": "theirs", None: "each"}

#: Whose an attached object is, by ``deaths.host_side``'s side.
_HOST_WHOSE: dict[str, str] = {"yours": "yours", "theirs": "theirs"}

#: An activator's tag naming the card's controller.
_CONTROLLER_TAGS: frozenset[str] = frozenset({"Controller", "You"})


#: What a cut's condition asks of an opponent (:attr:`CostLink.state`).
THEIR_CREATURES, THEIR_MULTICOLOURED = "their creatures", "their multicoloured"
THEIR_SPELLS, THEIR_DRAWS = "their spells this turn", "their draws this turn"
YOUR_LIFE = "your life at most"


def _theirs_asked(condition: object) -> tuple[str, int] | None:
    """(what, at least how many) a condition asks of an opponent: creatures, a
    multicolored permanent, spells or cards drawn this turn; or (:data:`YOUR_LIFE`, at
    most how much) of your life total; ``None`` for any other."""
    if tag_of(condition) == "IsPresent":
        kind = getattr(condition, "filter", None)
        asked = {tag_of(p): p for p in list_field(kind, "properties")}
        two = getattr(asked.pop("ColorCount", None), "count", None)
        theirs = getattr(kind, "controller", None) == "Opponent"
        return (THEIR_MULTICOLOURED, 1) if theirs and two else None
    qty = getattr(getattr(condition, "lhs", None), "qty", None)
    least = fixed_count(getattr(condition, "rhs", None))
    compared = getattr(condition, "comparator", None)
    mine = tag_of(getattr(qty, "player", None)) == "Controller"
    if tag_of(qty) == "LifeTotal" and compared == "LE" and least and mine:
        return YOUR_LIFE, least
    if compared != "GE" or not least or since_your_last_turn(qty):
        return None
    if tag_of(qty) == "SpellsCast" and getattr(qty, "scope", None) == "Opponents":
        return THEIR_SPELLS, least
    player = tag_of(getattr(qty, "player", None))
    if tag_of(qty) == "CardsDrawnThisTurn" and player == "Opponent":
        return THEIR_DRAWS, least
    kind = getattr(qty, "filter", None)
    plain = {tag_of(p) for p in list_field(kind, "properties")} <= {"InZone"}
    if (
        tag_of(qty) == "ObjectCount"
        and getattr(kind, "controller", None) == "Opponent"
        and list(list_field(kind, "type_filters")) == ["Creature"]
        and plain
    ):
        return THEIR_CREATURES, least
    return None


@dataclass(frozen=True)
class CostLink:
    """One way a card's own text changes what a spell or ability costs."""

    card: str
    rule: str
    #: The structure read: a static mode, an effect, ``AbilityCostReduction`` (an
    #: activated ability's own), or a keyword.
    verb: str
    what: str
    whose: str
    direction: str
    #: Whether it changes every player's spells or abilities alike (``whose``
    #: ``each``: Helm of Awakening, Thalia, Guardian of Thraben; the
    #: coordinator's G184).
    symmetric: bool = False
    #: For a casting permission's change (``whose`` ``permitted``), the side of
    #: the player the permission names, where the ability reads it: ``theirs``
    #: for the owner of cards it took from an opponent (Elite Spellbinder).
    permitted_side: str = ""
    #: Generic mana a unit (``None`` with none).
    amount: int | None = None
    shards: tuple[str, ...] = ()
    #: ``fixed``, ``counted`` ("for each"), ``spent`` (a keyword's things paid),
    #: ``sacrificed`` (a sacrificed permanent's mana value: offering, emerge),
    #: ``other_cost`` (a row of :data:`OTHER_COSTS`: the printed cost's mana value
    #: less the other cost's, never below 0; ``None`` where that cost holds {X}).
    amount_kind: str = "fixed"
    counts: str = ""
    floor: int | None = None
    #: A non-mana cost added ("an additional 3 life": ``life:3``).
    extra: str = ""
    narrowed: tuple[str, ...] = ()
    types: tuple[str, ...] = ()
    #: What a "rather than pay that mana" keyword spends.
    spends: str = ""
    condition: str = ""
    #: ``static`` (while the card is out), ``this_turn`` (a static an effect
    #: grants until the turn ends), ``granted`` (a "this spell costs less" an
    #: effect hands to other cards), ``next_spell`` (the next spell you cast),
    #: ``cast_this_way`` (a casting permission's), ``its_cast`` (the card's own
    #: spell), ``its_activations`` (the card's own ability), ``keyword``.
    lasts: str = "static"
    delivery: str = ""
    repeatable: bool = False
    #: The option of a choice it is (``choices.Option``: a mode, CR 700.2a; one of a
    #: walker's loyalty abilities, CR 606.3), ``None`` for a part that happens
    #: whatever is chosen: a mark, which no number reads.
    option: Option | None = None
    #: The card's own discount as ``commander_cost.discount_from_node`` prices it
    #: (``count:<types>`` / ``sum:<property>``), else its status: ``unmodelled
    #: (…)`` says only that ``commander_cost`` does not price this discount
    #: (a condition, a fixed amount, a quantity it has no read for). The link
    #: still carries its own ``amount``, ``counts`` and ``condition`` (Avatar of
    #: Woe's conditional 6; Bedlam Reveler's ``ZoneCardCount``).
    self_read: str = ""
    #: Whether a coloured reduction reduces only coloured mana (phase's
    #: ``ModifyCost.reach`` ``ColoredManaOnly``: "This effect reduces only the
    #: amount of colored mana you pay").
    coloured_only: bool = False
    #: Whether the ability it makes cheaper turns the card itself over (CR 701.27a).
    of_its_turning: bool = False
    #: The turns the change holds on where its condition only names whose turn
    #: it is: ``own`` (the card's controller's turns), ``other``, or ``""``.
    turns: str = ""
    #: Which spell of a turn it changes ("The second spell you cast each turn": 2);
    #: 0 every one.
    nth: int = 0
    #: Whether the card makes a card-name choice ("As this enters, choose a card
    #: name": phase's ``Choose`` of ``CardName``), the change's spells perhaps
    #: those of the chosen name.
    names_a_card: bool = False
    #: Whether the card is an Aura that enchants a player (its enchant filter a
    #: player: CR 702.5d), whose change may fall on that player.
    on_a_player: bool = False
    #: Whether the change is on the spells that target the card itself ("Spells your
    #: opponents cast that target this creature cost {1} less to cast").
    aimed_at_it: bool = False
    #: Whether the change is a line of an instant or sorcery face (its card
    #: types), whose abilities usually function only while it is on the stack
    #: (CR 113.6).
    on_a_spell: bool = False
    conditional: bool = False
    #: Of the card's own cut ("This spell costs {1} less to cast if ..."): its
    #: condition's signature (``terms.condition_leaf``) and what that condition
    #: reads (``reads.condition_reads``), what the quick pass reads of its kind
    #: (``quick_pass.admits``); ``""`` and ``()`` on every other link.
    condition_leaf: str = ""
    condition_reads: tuple[tuple[str, int], ...] = ()
    #: What the condition of the card's own cut asks you to have, as (kind, at least,
    #: whether "another") (``holds.turn_asks``); ``None`` for any other condition.
    asks: tuple[str, int, bool] | None = None
    #: What it asks of an opponent, or of your life, where a file counts it by turn
    #: (:func:`_theirs_asked`): :data:`THEIR_CREATURES` or its kin, and how many.
    state: tuple[str, int] | None = None
    #: Of the card's own cut by a count: the count as a board carries it, the
    #: read the mana, removal and life numbers share (``mana._counts``:
    #: ``power:yours``, ``colours``, ``devotion``, ``theirs:<types>``, ...);
    #: ``""`` where no board read answers it, and on every other link.
    board_count: str = ""
    #: "The total power of creatures you control (with flying)": the property its cut of
    #: the card's own cost sums, with what the creatures must be (``Power``,
    #: ``Power:WithKeyword:Flying``), ``""`` for any other count.
    total_of: str = ""
    #: Of the card's own cut held for its spell's TARGET ("if it targets a tapped
    #: creature"): the target's kind (:func:`_target_kind`), ``""`` where it is none
    #: of :data:`TARGET_KINDS`, and on every other link.
    target_kind: str = ""
    own_condition: bool = False
    cast_elsewhere: bool = False
    optional: bool = False
    opponent_decides: bool = False
    branch: tuple[Branch, ...] = ()
    ability: str = ""
    unit: str = ""
    back_face: bool = False
    #: A FREE CAST (``amount_kind`` :data:`FREE_CAST`, CR 118.9): the largest mana
    #: value the card may have, ``None`` for any; ``open_bound`` where the bound is
    #: an amount nothing sizes (X, the damage dealt, another spell's mana value).
    most: int | None = None
    open_bound: bool = False
    #: What such an amount is (``how_many.bound_key``) and how much less the card's mana
    #: value must be ("with lesser mana value": 1); ``("", 0)`` where nothing sizes it.
    bound_at: tuple[str, int] = ("", 0)
    #: The zone the card is cast from; :data:`ITSELF` or :data:`OTHER_FACE`.
    from_zone: str = ""
    #: Whose card it is, by the target's controller (``""`` not said); its types
    #: stand in :attr:`types`.
    cast_of: str = ""
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None


#: ``CostLink.what`` and ``amount_kind`` of a card cast without paying its mana cost.
FREE_CAST = "free_cast"
#: ``CostLink.from_zone`` of a cast of the card itself, and of its other face.
ITSELF, OTHER_FACE = "self", "other face"
#: The effects that cast without paying, by phase's type (a ``CastFromZone`` only
#: where it says so); beside them a card made plotted (:func:`_plots_a_card`).
_FREE_EFFECTS = frozenset(
    {"Discover", "CastFromZone", "CastCopyOfCard", "FreeCastFromZones"}
)


def _zone_prop(filt: object) -> str:
    zones = filter_inzone_zones(filt)
    return zones[0] if zones else ""


def _bound_of(
    node: object, unit: AbilityUnit
) -> tuple[int | None, bool, tuple[str, int]]:
    """``(most, open, at)``: the largest mana value the cast may have, whether the text
    bounds it by an amount no printed number says, and that amount's key with what it
    is less by (:attr:`CostLink.bound_at`). Discover's N (CR 701.57a); a cast's
    own mana value constraint or its target's mana value; where the cast names an
    earlier choice, that choice's."""
    said: list[tuple[str, object]] = []
    limit = getattr(node, "mana_value_limit", MISSING)
    if limit is not MISSING:
        said.append(("LE", limit))
    constraint = getattr(node, "constraint", MISSING)
    if tag_of(constraint) == "ManaValue":
        data = getattr(constraint, "data", None)
        compared = str(getattr(data, "comparator", ""))
        said.append((compared, getattr(data, "value", None)))
    if not said:
        own = getattr(node, "target", None)
        nodes = [own]
        if tag_of(own) in ("TrackedSet", "ParentTarget", None):
            nodes = [n for n in iter_typed_nodes(unit.node) if tag_of(n) == "Typed"]
        said += [
            (str(getattr(p, "comparator", "")), getattr(p, "value", None))
            for n in nodes
            for p in list_field(n, "properties")
            if tag_of(p) == "Cmc"
        ]
    for compared, value in said:
        fixed = value if isinstance(value, int) else fixed_count(value)
        if fixed is None:
            key = how_many.bound_key(value, _before(node, unit), unit)
            return None, True, (key, int(compared == "LT"))
        if compared in ("LE", "EQ"):
            return fixed, False, ("", 0)
        if compared == "LT":
            return fixed - 1, False, ("", 0)
    return None, False, ("", 0)


def _before(node: object, unit: AbilityUnit) -> tuple[object, ...]:
    """The instructions of ``unit`` that resolve before ``node``, in order."""
    nodes = [effect.node for effect in unit.effects]
    at = next((i for i, one in enumerate(nodes) if one is node), 0)
    return tuple(nodes[:at])


def _paid_at_its_value(node: object, unit: AbilityUnit, key: str) -> bool:
    """Whether the card ``node`` casts costs the {X} the same ability has just had paid
    ("you may pay {X}. When you do, you may cast target ... card with mana value X ...
    without paying its mana cost"): what the cast saves was paid."""
    return key == how_many.X and any(
        tag_of(done) == "PayCost" for done in _before(node, unit)
    )


def _plots_a_card(unit: AbilityUnit, node: object) -> bool:
    """Whether ``node`` makes another card plotted, not one of your own hand: its owner
    casts it on a later turn without paying (CR 702.170d). A card's own plot has its
    cost, and a card from your hand is none the card brings you (its cast is learned:
    ``draws.plotted_from_hand``)."""
    return (
        tag_of(node) == "GrantCastingPermission"
        and tag_of(getattr(node, "permission", None)) == "Plotted"
        and tag_of(getattr(node, "target", None)) != "SelfRef"
        and plotted_from_hand(unit, node) is None
    )


def _free_link(
    node: object, unit: AbilityUnit, facts: dict[str, Any]
) -> CostLink | None:
    """The free cast an instruction makes (CR 118.9: an alternative cost of
    nothing), ``None`` for one that asks its cost (:func:`_paid_at_its_value`)."""
    tag = tag_of(node) or ""
    if tag == "CastFromZone" and (
        getattr(node, "without_paying_mana_cost", False) is not True
    ):
        return None
    target = getattr(node, "target", None)
    most, open_bound, bound_at = _bound_of(node, unit)
    if _paid_at_its_value(node, unit, bound_at[0]):
        return None
    kinds: list[str] = []
    for word in list_field(target, "type_filters"):
        inner = getattr(word, "inner", word)
        kinds += map(str, inner if isinstance(inner, (list, tuple)) else [inner])
    if tag == "Discover":
        zone = "Library"
    elif tag_of(target) == "SelfRef":
        other = getattr(node, "cast_transformed", False) is True
        zone = OTHER_FACE if other else ITSELF
    else:
        zone = _zone_prop(target) or "Exile"
    return CostLink(
        **facts,
        rule={"Discover": "CR 701.57a", "GrantCastingPermission": "CR 702.170d"}.get(
            tag, "CR 118.9"
        ),
        verb=tag,
        what=FREE_CAST,
        whose="yours",
        direction="free",
        amount_kind=FREE_CAST,
        types=tuple(kinds),
        most=most,
        open_bound=open_bound,
        bound_at=bound_at,
        from_zone=zone,
        cast_of=str(getattr(target, "controller", "") or ""),
    )


def _cascade_links(tree: ConceptTree, common: dict[str, Any]) -> list[CostLink]:
    """Cascade's own cast (CR 702.85a): a nonland card of lower mana value."""
    if "Cascade" not in tree.card_keywords:
        return []
    return [
        CostLink(
            **common,
            rule="CR 702.85a",
            verb="Cascade",
            what=FREE_CAST,
            whose="yours",
            direction="free",
            amount_kind=FREE_CAST,
            most=int(tree.cmc) - 1,
            from_zone="Library",
            optional=True,
            lasts="its_cast",
        )
    ]


def _asked(condition: object) -> tuple[str, int, bool] | None:
    # boosts reads this module's neighbours: read at call time
    from mtg_utils._analysis.links.holds import turn_asks

    return turn_asks(condition)


def _record_facts(tree: ConceptTree, node: object) -> dict[str, Any]:
    """A one-shot instruction's record facts on the controller's share. A link
    with no record raises, as every family's does."""
    found = terms.site(tree, node)
    if found is None:
        msg = f"{tree.name}: a cost link with no terms record"
        raise LookupError(msg)
    rec = terms.resolved(found.record, "you")
    site = found if rec is found.record else dataclasses.replace(found, record=rec)
    return {
        "conditional": terms.conditional(site),
        "own_condition": terms.own_condition(site),
        "cast_elsewhere": terms.cast_elsewhere(site),
        "optional": terms.optional(site),
        "opponent_decides": terms.decided(site),
        "branch": legacy.branches(site),
    }


def _mana(amount: object) -> tuple[int | None, tuple[str, ...]]:
    """A ``Cost`` amount's generic mana and coloured symbols."""
    generic = getattr(amount, "generic", None)
    shards = tuple(str(s) for s in list_field(amount, "shards"))
    return (generic if isinstance(generic, int) else None), shards


def count_token(qty: object) -> str:
    """What a "for each" amount counts, as a token: the quantity's tag, then for an
    object count whose objects and their kinds ("ObjectCount:You:Artifact"), for an
    aggregate the function and property ("PropertyAggregate:Max:Power")."""
    tag = tag_of(qty)
    if tag is None:
        return ""
    if tag == "Ref":
        return count_token(getattr(qty, "qty", None))
    if tag in ("ObjectCount", "ObjectCountDistinct"):
        filt = getattr(qty, "filter", None)
        kinds = [*filter_core_types(filt), *filter_subtypes(filt)]
        token = f"{tag}:{filter_controller(filt) or 'any'}:{'+'.join(kinds) or 'any'}"
        rest = [t for t in _narrowing(filt) if not t.startswith("InZone")]
        return f"{token}:{'+'.join(rest)}" if rest else token
    if tag == "PropertyAggregate":
        return f"{tag}:{getattr(qty, 'function', '')}:{getattr(qty, 'property', '')}"
    return tag


def _spell_filter_facts(filt: object) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """A spell filter's narrowing tokens (the removal links' ``_narrowing``, and
    ``From:<zone>`` for the zone a spell is cast from: "Spells you cast from your
    graveyard", ``reads.filter_inzone_zones``) and its card types (``Card``
    dropped: every spell is a card)."""
    if filt is None or filt is MISSING:
        return (), ()
    types = tuple(dict.fromkeys(t for t in filter_core_types(filt) if t != "Card"))
    zones = tuple(f"From:{zone}" for zone in filter_inzone_zones(filt))
    return (*_narrowing(filt), *zones), types


def _board_count(qty: object) -> str:
    """A cut's count as a board carries it: the mana links' read of a counted
    amount (``mana._counts``, which the removal and life links share), here of
    the static's bare quantity; else the counts a cut of the card's own cost reads
    from the average deck's play (:func:`_deck_count`)."""
    from mtg_utils._analysis.links.mana import _counts

    return _counts(qty, bare=True) or _deck_count(qty) or _kind_count(qty)


def _total_of(qty: object) -> str:
    """:attr:`CostLink.total_of` of a static's bare quantity."""
    ref = getattr(qty, "qty", qty)
    filt = getattr(getattr(ref, "source", None), "filter", None)
    if (
        tag_of(ref) != "PropertyAggregate"
        or getattr(ref, "function", "") != "Sum"
        or filter_controller(filt) != "You"
        or filter_core_types(filt) != ("Creature",)
    ):
        return ""
    asked = [t for t in _narrowing(filt) if not t.startswith("InZone")]
    return ":".join((str(getattr(ref, "property", "")), *asked))


def _kind_count(qty: object) -> str:
    """The count ``how_many`` answers that a quantity names, or ``""``: its own keys;
    your creatures of a size, or your lands of a subtype (of "a Cave you control and
    a Cave card in your graveyard" the ones you control alone, LOW); the instant and
    sorcery cards in your graveyard where cards with an Adventure count too (those
    unseen, LOW)."""
    from mtg_utils._analysis.links.holds import kind_held

    ref = getattr(qty, "qty", qty)
    if found := how_many.key_of(ref):
        return found
    tag, filt = tag_of(ref), getattr(ref, "filter", None)
    arms = list(cast("Any", filt).filters) if tag_of(filt) == "Or" else [filt]
    if tag == "ZoneCardCount":
        mine = (getattr(ref, "zone", ""), getattr(ref, "scope", None))
        spells = any(
            getattr(w, "key", "") == "AnyOf" and list(w.inner) == ["Instant", "Sorcery"]
            for arm in arms
            for w in list_field(arm, "type_filters")
        )
        return (
            GRAVEYARD_SPELLS if spells and mine == ("Graveyard", "Controller") else ""
        )
    if tag != "ObjectCount":
        return ""
    for name, others in filter(None, (kind_held(arm) for arm in arms)):
        lands = name in having.kinds_of_land()["lands"]
        sized = name.startswith(having.CREATURE) and "Power" in name
        if (len(arms) == 1 and sized) or lands:
            return (having.OTHERS if others else having.YOURS) + name
    return ""


#: The counts of the average deck's play (``cost_impact.deck_count`` reads each):
#: the creature cards, or the instant and sorcery cards, in your graveyard; the
#: creatures attacking this turn; the cards you have drawn this turn.
#: The word of a clause held for a condition (``legacy.A_CONDITION``).
A_CONDITION = legacy.A_CONDITION
GRAVEYARD_CREATURES = "graveyard:creatures"
GRAVEYARD_SPELLS = "graveyard:spells"
ATTACKING = "attacking"
DRAWN = "drawn"


def _deck_count(qty: object) -> str:
    """The count of the average deck's play a quantity names, or ``""``: your
    graveyard's creature cards (alone, or with another kind: "artifact and/or
    creature", "permanent": the creatures alone are carried) or its instant and
    sorcery cards (alone, with another kind, or as "noncreature, nonland");
    creatures attacking, or that attacked this turn; your cards drawn this turn."""
    ref = getattr(qty, "qty", qty)
    tag = tag_of(ref)
    if tag == "CardsDrawnThisTurn":
        return DRAWN if tag_of(getattr(ref, "player", None)) == "Controller" else ""
    if tag == "ZoneCardCount":
        yours = getattr(ref, "scope", None) == "Controller"
        zones = {str(getattr(ref, "zone", ""))}
        kinds = set(list_field(ref, "card_types"))
        tokens: tuple[str, ...] = ()
    elif tag == "ObjectCount":
        filt = getattr(ref, "filter", None)
        kinds, tokens = set(filter_core_types(filt)), _narrowing(filt)
        if "Creature" in kinds and {"Attacking", "AttackedThisTurn"} & set(tokens):
            # "for each creature attacking you" counts your opponents' attackers
            attacks_you = any(
                tag_of(node) == "Attacking"
                and str(getattr(node, "defender", None)) == "You"
                for node in iter_typed_nodes(filt)
            )
            return "" if attacks_you else ATTACKING
        yours = any(
            getattr(node, "controller", None) == "You"
            for node in iter_typed_nodes(filt)
        )
        zones = {
            str(zone)
            for node in iter_typed_nodes(filt)
            for zone in (getattr(node, "zone", None), *list_field(node, "zones"))
            if zone
        }
    else:
        return ""
    if not yours or "Graveyard" not in zones:
        return ""
    if kinds & {"Creature", "Permanent"}:
        return GRAVEYARD_CREATURES
    if kinds & _SPELL_TYPES or {"Non:Creature", "Non:Land"} <= set(tokens):
        return GRAVEYARD_SPELLS
    return ""


#: What a cut's TARGET can be told by, the first that fits (a narrowing token's head,
#: ``deaths._narrowing``): a tapped, attacking, blocking or damaged creature, a
#: colour, a keyword, a mana value.
TARGET_KINDS: tuple[str, ...] = (
    "Tapped",
    "Attacking",
    "Blocking",
    "WasDealtDamageThisTurn",
    "HasColor",
    "WithKeyword",
    "Cmc",
)
#: The one mana-value condition a share was counted on ("with mana value 1").
_COUNTED_MANA_VALUE = "Cmc:EQ:1"
#: A target of yours, whatever else it is; a spell or permanent of a card type alone.
YOURS_TARGET = "yours"
TYPE_TARGET = "spell"


def _target_kind(filt: object) -> str:
    """The kind of target a cut of the card's own spell asks for ("if it targets a
    tapped creature"), off the filter inside phase's ``Targets`` property."""
    for prop in iter_typed_nodes(filt):
        if tag_of(prop) != _TARGETS:
            continue
        inner = getattr(prop, "filter", None)
        # a target's own target ("a spell or ability that targets a creature you
        # control") is no kind a share was counted on
        if any(tag_of(n) == _TARGETS for n in iter_typed_nodes(inner)):
            return ""
        if any(
            getattr(n, "controller", None) == "You" for n in iter_typed_nodes(inner)
        ):
            return YOURS_TARGET
        # a mana value keeps its whole token: only the counted condition is ``Cmc``
        heads = {
            "Cmc"
            if part == _COUNTED_MANA_VALUE
            else part
            if part.startswith("Cmc:")
            else part.partition(":")[0]
            for token in _narrowing(inner)
            for part in token.removeprefix("Either:").split("|")
        }
        if not heads:
            return TYPE_TARGET if filter_core_types(inner) else ""
        return next((kind for kind in TARGET_KINDS if kind in heads), "")
    return ""


#: phase's property of a spell filter that names the spell's target.
_TARGETS = "Targets"


def _self_read(node: object) -> str:
    """The card's own discount as ``commander_cost`` prices it."""
    from mtg_utils import commander_cost

    read = commander_cost.discount_from_node(node)
    if isinstance(read, commander_cost.SelfDiscount):
        kinds = "+".join([*read.core_types, *read.subtypes, *read.keywords]) or "any"
        what = read.property if read.kind == "sum" else kinds
        return f"{read.kind}:{what}"
    return read


#: The narrowing token of a change to the Nth spell a player casts each turn.
NTH_SPELL = "NthSpellThisTurn"

#: phase's static for spells of your hand cast "without paying their mana costs", and
#: the count such a link carries: the whole cost of each spell it frees.
FREE_FROM_HAND = "CastFromHandFree"
WHOLE_COST = "ManaCost"

#: phase's ``ModifyCost.reach`` for a reduction of coloured mana alone.
_COLOURED_ONLY = "ColoredManaOnly"


#: The condition tag of "during your turn" (phase's ``DuringYourTurn``).
_DURING_YOUR_TURN = "DuringYourTurn"


def _turn_window(condition: object) -> str:
    """The turns a static's change holds on where its condition only names whose
    turn it is: ``own`` ("during your turn": phase's ``DuringYourTurn``),
    ``other`` ("during turns other than yours": its ``Not``), else ``""``."""
    if tag_of(condition) == _DURING_YOUR_TURN:
        return "own"
    if tag_of(condition) == "Not" and (
        tag_of(getattr(condition, "condition", None)) == _DURING_YOUR_TURN
    ):
        return "other"
    return ""


def _nth_spell(condition: object) -> int:
    """Which spell of a turn a static's condition names where it only counts the spells
    cast this turn ("The second spell you cast each turn": a comparison whose left side
    is phase's ``SpellsCast`` count, ``reads.spells_cast_this_turn``, with one cast
    before it); 0 for any other condition."""
    if tag_of(condition) != "QuantityComparison":
        return 0
    lhs = getattr(condition, "lhs", None)
    qty = getattr(lhs, "qty", None) if tag_of(lhs) == "Ref" else lhs
    if not spells_cast_this_turn(qty):
        return 0
    return (fixed_count(getattr(condition, "rhs", None)) or 0) + 1


def _static_link(tree: ConceptTree, carrier: object, lasts: str) -> CostLink | None:
    """The link of one cost-changing static (``carrier`` holds the mode)."""
    mode = static_mode_tag(carrier)
    if mode not in STATIC_READS:
        return None
    affected = getattr(carrier, "affected", None)
    condition = getattr(carrier, "condition", None)
    cond = tag_of(condition) or ""
    # "The second spell you cast each turn": a count of the spells cast this
    # turn is no state of the game but which spell the change touches, the
    # narrowing ``reads.cast_trigger_breadth`` calls narrow for a cast trigger
    nth = _nth_spell(condition)
    # "During your turn" / "During turns other than yours": which turns the
    # change holds on, a fact of the turn structure, no state condition
    window = _turn_window(condition)
    # "Once during each of your turns, you may cast ...": the window is when the one use
    # is made, and a spell you would have held for their turn may be the one
    once = static_mode_field(carrier, "frequency") == "OncePerTurn"
    base: dict[str, Any] = {
        "card": tree.name,
        "rule": _MODE_RULE[mode],
        "verb": mode,
        "lasts": lasts,
        "condition": NTH_SPELL if nth else cond,
        "conditional": bool(cond) and not nth and not window,
        "repeatable": True,
        "turns": "" if once else window,
    }
    # "This spell costs {1} less" on the card's own static; the same words an
    # effect hands to other cards ("each instant card in your hand perpetually
    # gains 'This spell costs {1} less to cast'") change those cards' spells
    granted = tag_of(affected) == "SelfRef" and lasts != "static"
    own = tag_of(affected) == "SelfRef" and not granted
    whose = (
        "yours"
        if tag_of(affected) == "SelfRef"
        else _WHOSE.get(_affected_controller(affected), "each")
    )
    if granted:
        base["lasts"] = "granted"
    if mode == "ModifyCost":
        if own:
            # the card's own spell: each cast of it, no repeat of a use
            base["lasts"] = "its_cast"
            base["repeatable"] = False
        direction = (modify_cost_mode(cast("TypedMirrorNode", carrier)) or "").lower()
        generic, shards = _mana(static_mode_field(carrier, "amount"))
        counted = static_mode_field(carrier, "dynamic_count")
        narrowed, types = _spell_filter_facts(
            static_mode_field(carrier, "spell_filter")
        )
        floor = generic if direction == "minimum" else None
        if own:
            # the card's own cut: what the quick pass reads of its condition,
            # and its count as a board carries it
            base["condition_leaf"] = terms.condition_leaf(condition) if cond else ""
            base["condition_reads"] = condition_reads(condition) if cond else ()
            base["asks"] = _asked(condition) if cond else None
            base["state"] = _theirs_asked(condition) if cond else None
            base["board_count"] = _board_count(counted) if counted is not None else ""
            base["total_of"] = _total_of(counted) if counted is not None else ""
            base["target_kind"] = _target_kind(
                static_mode_field(carrier, "spell_filter")
            )
        return CostLink(
            **base,
            what="itself" if own else "spells",
            whose=whose,
            direction=direction,
            amount=generic,
            shards=shards,
            amount_kind="counted" if counted is not None else "fixed",
            counts=count_token(counted),
            floor=floor,
            narrowed=(
                *(("Granted",) if granted else ()),
                *narrowed,
                *((NTH_SPELL,) if nth else ()),
            ),
            types=types,
            nth=nth,
            self_read=_self_read(carrier) if own and direction == "reduce" else "",
            coloured_only=static_mode_field(carrier, "reach") == _COLOURED_ONLY,
            aimed_at_it=any(
                tag_of(prop) == _TARGETS and tag_of(prop.filter) == "SelfRef"
                for prop in list_field(
                    static_mode_field(carrier, "spell_filter"), "properties"
                )
            ),
        )
    if mode == "ReduceAbilityCost":
        keyword = str(static_mode_field(carrier, "keyword") or "")
        activator = tag_of(static_mode_field(carrier, "activator"))
        if activator in _CONTROLLER_TAGS:
            whose = "yours"
        amount = static_mode_field(carrier, "amount")
        floor = static_mode_field(carrier, "minimum_mana")
        narrowed, types = _spell_filter_facts(affected)
        if names_attached_object(affected):
            # "Enchanted artifact's activated abilities": the one permanent the
            # Aura or Equipment is attached to, whose by the shared host read
            # (``deaths.host_side``: an Equipment's yours, an Aura's by its
            # enchant restriction), else the attached object's controller
            whose = _HOST_WHOSE.get(host_side(tree, affected) or "", "attached")
            narrowed = ("Attached", *narrowed)
        return CostLink(
            **base,
            what="abilities" if keyword == "activated" else f"ability:{keyword}",
            whose=whose,
            direction=str(static_mode_field(carrier, "mode") or "").lower(),
            amount=amount if isinstance(amount, int) else None,
            amount_kind=(
                "counted"
                if static_mode_field(carrier, "dynamic_count") is not None
                else "fixed"
            ),
            counts=count_token(static_mode_field(carrier, "dynamic_count")),
            floor=floor if isinstance(floor, int) else None,
            narrowed=narrowed,
            types=types,
        )
    if mode == "ReduceActionCost":
        amount = static_mode_field(carrier, "amount")
        action = str(static_mode_field(carrier, "action") or "").lower()
        return CostLink(
            **base,
            what=f"action:{action}",
            whose="yours",
            direction=str(static_mode_field(carrier, "mode") or "").lower(),
            amount=amount if isinstance(amount, int) else None,
        )
    if mode == "DefilerCostReduction":
        generic, shards = _mana(static_mode_field(carrier, "mana_reduction"))
        colour = str(static_mode_field(carrier, "color") or "")
        life = static_mode_field(carrier, "life_cost")
        return CostLink(
            **base,
            what="spells",
            whose="yours",
            direction="reduce",
            amount=generic,
            shards=shards,
            extra=f"life:{life}" if isinstance(life, int) else "",
            narrowed=(f"HasColor:{colour}", "Permanent"),
            optional=True,
        )
    if mode == FREE_FROM_HAND:
        # a permission is its controller's, unless it names each player on their turn
        each = _affected_controller(affected) == "ScopedPlayer"
        narrowed, types = _spell_filter_facts(affected)
        once = static_mode_field(carrier, "frequency") == "OncePerTurn"
        return CostLink(
            **base,
            what="spells",
            whose="each" if each else "yours",
            direction="reduce",
            amount_kind="counted",
            counts=WHOLE_COST,
            narrowed=(
                *(t for t in narrowed if t != "Controller:ScopedPlayer"),
                *((NTH_SPELL,) if once else ()),
            ),
            types=types,
        )
    # ImposeAdditionalCost: a cost added to the spells it names (CR 118.8)
    cost = static_mode_field(carrier, "cost")
    narrowed, types = _spell_filter_facts(static_mode_field(carrier, "spell_filter"))
    return CostLink(
        **base,
        what="spells",
        whose=whose,
        direction="raise",
        extra=_extra_cost(cost),
        narrowed=narrowed,
        types=types,
    )


def _affected_controller(affected: object) -> str | None:
    if tag_of(affected) == "Typed":
        return filter_controller(affected)
    return None


def _extra_cost(cost: object) -> str:
    """A non-mana cost added, as ``<kind>:<amount>`` (``PayLife`` of 3:
    ``life:3``)."""
    tag = tag_of(cost) or ""
    amount = getattr(getattr(cost, "amount", None), "value", None)
    kind = {"PayLife": "life"}.get(tag, tag)
    return f"{kind}:{amount}" if isinstance(amount, int) else kind


def _permitted_side(root: object, node: object) -> str:
    """The side of the player a casting permission names (its ``grantee``): the
    owner of cards the same ability took from an opponent (a player target an
    opponent's, or an instruction under an opponent scope) is ``theirs``; else
    unread (``""``)."""
    if tag_of(getattr(node, "grantee", None)) not in _OWNER_GRANTEES:
        return ""
    for other in iter_typed_nodes(root):
        if effect_owner_player_scope(root, other) in OPPONENT_ACTOR_TAGS:
            return "theirs"
        target = getattr(other, "target", None)
        if (
            tag_of(target) == "Typed"
            and filter_controller(target) == "Opponent"
            and not list_field(target, "type_filters")
        ):
            return "theirs"
    return ""


#: A permission's grantee naming the owner of the cards it lets be played.
_OWNER_GRANTEES: frozenset[str] = frozenset({"ObjectOwner"})


def _modifier_link(
    node: object, modifier: object, base: dict[str, Any], root: object
) -> CostLink:
    """A casting permission's own cost change ("Spells you cast this way cost {2}
    less" — a ``cast_cost_modifier``)."""
    generic, shards = _mana(getattr(modifier, "amount", None))
    return CostLink(
        **base,
        rule="601.2f",
        verb=tag_of(node) or "",
        what="spells",
        whose="permitted",
        direction=str(getattr(modifier, "mode", "") or "").lower(),
        amount=generic,
        shards=shards,
        narrowed=("CastThisWay",),
        lasts="cast_this_way",
        permitted_side=_permitted_side(root, node),
    )


def _ability_link(node: object, base: dict[str, Any]) -> CostLink:
    """An activated ability's own cost change ("This ability costs {1} less to
    activate for each legendary creature you control"; CR 602.2b)."""
    reduction = getattr(node, "cost_reduction", None)
    count = getattr(reduction, "count", None)
    per = getattr(reduction, "amount_per", None)
    cond = tag_of(getattr(reduction, "condition", None)) or ""
    mode = getattr(reduction, "mode", MISSING)
    direction = mode.lower() if isinstance(mode, str) else "reduce"
    counted = tag_of(count) == "Ref"
    fixed = getattr(count, "value", None) if tag_of(count) == "Fixed" else None
    amount = per if isinstance(per, int) else None
    if not counted and isinstance(fixed, int) and amount is not None:
        amount *= fixed
    return CostLink(
        **base,
        conditional=bool(cond),
        rule="602.2b",
        verb="AbilityCostReduction",
        what="its_ability",
        whose="yours",
        direction=direction,
        amount=amount,
        amount_kind="counted" if counted else "fixed",
        counts=count_token(count) if counted else "",
        board_count=_board_count(count) if counted else "",
        condition=cond,
        condition_reads=condition_reads(getattr(reduction, "condition", None))
        if cond
        else (),
        lasts="its_activations",
        of_its_turning=tag_of(getattr(node, "effect", None)) == "Transform",
    )


def _unit_links(tree: ConceptTree, unit: AbilityUnit) -> list[CostLink]:
    """The links one unit's text makes: its statics (its own, or one an effect
    grants until the turn ends), its one-shot effects, an activated ability's
    own cost reduction."""
    out: list[CostLink] = []
    way = _unit_way(tree, unit)
    common: dict[str, Any] = {
        "card": tree.name,
        "delivery": way.delivery,
        "repeatable": way.repeatable,
    }
    seen: set[int] = set()
    for node in iter_typed_nodes(unit.node):
        carrier = (
            added_static_mode(node) if tag_of(node) == "GrantStaticAbility" else node
        )
        if id(carrier) in seen:
            continue
        mode = static_mode_tag(carrier)
        if mode in STATIC_READS:
            seen.add(id(carrier))
            lasts = "static" if unit.origin == "static" else "this_turn"
            found = _static_link(tree, carrier, lasts)
            if found is not None:
                if unit.origin != "static":
                    found = replace(
                        found,
                        delivery=way.delivery,
                        repeatable=way.repeatable,
                        **_record_facts(tree, node),
                    )
                else:
                    found = replace(found, delivery="static")
                out.append(found)
            continue
        tag = tag_of(node)
        if tag in _FREE_EFFECTS or _plots_a_card(unit, node):
            free = _free_link(node, unit, common)
            if free is not None:
                out.append(replace(free, **_record_facts(tree, node)))
        if tag == "ReduceNextSpellCost":
            amount = getattr(node, "amount", None)
            narrowed, types = _spell_filter_facts(getattr(node, "spell_filter", None))
            out.append(
                CostLink(
                    **common,
                    **_record_facts(tree, node),
                    rule="601.2f",
                    verb=tag,
                    what="spells",
                    whose="yours",
                    direction="reduce",
                    amount=fixed_count(amount),
                    narrowed=narrowed,
                    types=types,
                    lasts="next_spell",
                )
            )
            continue
        modifier = _cast_cost_modifier(node)
        if tag in EFFECT_READS and modifier is not None:
            out.append(
                _modifier_link(
                    node, modifier, {**common, **_record_facts(tree, node)}, unit.node
                )
            )
    reduction = getattr(unit.node, "cost_reduction", MISSING)
    if unit.origin == "ability" and reduction not in (MISSING, None):
        out.append(_ability_link(unit.node, common))
    return out


def _cast_cost_modifier(node: object) -> object | None:
    """A casting permission's ``cast_cost_modifier``: on the effect
    (``CastFromZone``) or on the permission it grants (``PlayFromExile``)."""
    for holder in (node, getattr(node, "permission", None)):
        found = getattr(holder, "cast_cost_modifier", MISSING)
        if found not in (MISSING, None):
            return found
    return None


def _tree_links(tree: ConceptTree) -> tuple[CostLink, ...]:
    """Every unit's links, with its ability key and unit, and the tree's own
    facts (a card-name choice; an Aura on a player)."""
    out: list[CostLink] = []
    names = _names_a_card(tree)
    on_player = tag_of(tree.card_enchant_filter) == "Player"
    on_spell = bool(set(tree.card_types) & _SPELL_TYPES)
    for index, unit in enumerate(tree.units):
        key = ability_key(tree, index, unit)
        out.extend(
            replace(
                link,
                ability=key,
                unit=f"{tree.name}|{index}",
                option=option_of(tree, unit),
                symmetric=link.whose == "each",
                names_a_card=names,
                on_a_player=on_player,
                on_a_spell=on_spell,
            )
            for link in _unit_links(tree, unit)
        )
    out.extend(
        _cascade_links(tree, {"card": tree.name, "delivery": "triggered:cast_spell"})
    )
    return tuple(out)


#: The card types whose objects' abilities usually work only on the stack
#: (CR 113.6).
_SPELL_TYPES = frozenset({"Instant", "Sorcery"})

#: phase's choice type of a card name.
_CARD_NAME = "CardName"


def _names_a_card(tree: ConceptTree) -> bool:
    """Whether the card makes a card-name choice (phase's ``Choose`` of
    ``CardName``), in any of its units."""
    return any(
        tag_of(node) == "Choose" and getattr(node, "choice_type", None) == _CARD_NAME
        for unit in tree.units
        for node in iter_typed_nodes(unit.node)
    )


def cost_links(tree: ConceptTree) -> tuple[CostLink, ...]:
    """Every way one tree's text changes a cost. Walked once a tree
    (``reads.memo_on``)."""
    return memo_on(tree, "_xw_cost_links", _tree_links)


def _keyword_links(card: dict) -> tuple[CostLink, ...]:
    """The cost keywords of the card's phase record, each by its own rule: affinity
    "for each [text] you control" and undaunted "for each opponent you have" a
    counted reduction of the card's own spell; convoke, delve and improvise a way
    to pay part of it, saying what it spends."""
    out: list[CostLink] = []
    name = str(card.get("name") or "").split(" // ")[0]
    for record in phase_records_for(str(card.get("oracle_id") or "")):
        for keyword in record.get("keywords") or ():
            key, data = (
                next(iter(keyword.items()))
                if isinstance(keyword, dict) and keyword
                else (keyword, None)
            )
            if key in OTHER_COSTS:
                out.append(_other_cost_link(card, record, str(key), data))
                continue
            if key not in KEYWORD_READS:
                continue
            direction, rule = KEYWORD_READS[key]
            counts, kind, spends = "", "counted", KEYWORD_SPENDS.get(str(key), "")
            if key == "Affinity" and isinstance(data, dict):
                counts = f"ObjectCount:You:{_record_kinds(data)}"
            elif key == "Undaunted":
                counts = "Opponents"
            elif key in _SACRIFICED:
                # "As an additional cost … you may sacrifice a [quality]
                # permanent … reduced by the sacrificed permanent's mana cost"
                # (CR 702.48a); emerge's "reduced by … the sacrificed
                # creature's mana value" (CR 702.119a)
                kind, counts = "sacrificed", "SacrificedManaValue"
                quality = (
                    _record_kinds(data.get("sacrifice_filter") or {})
                    if isinstance(data, dict)
                    else str(data or "any")
                )
                spends = f"sacrifice:{quality}"
            out.append(
                CostLink(
                    card=str(record.get("name") or name),
                    rule=rule,
                    verb=str(key),
                    what="itself",
                    whose="yours",
                    direction=direction,
                    amount=1 if kind == "counted" and direction == "reduce" else None,
                    amount_kind=kind if direction == "reduce" else "spent",
                    counts=counts,
                    spends=spends,
                    optional=key in _SACRIFICED,
                    narrowed=("AlternativeCost:Emerge",) if key == "Emerge" else (),
                    lasts="keyword",
                    delivery="keyword",
                    # the keyword's own key, as the other families name a
                    # keyword's link (``deaths``: "<face>|kw:<keyword>")
                    ability=f"{record.get('name') or name}|kw:{key}",
                )
            )
        strive = _strive_link(record, name)
        if strive is not None:
            out.append(strive)
    return tuple(out)


def _mana_value(cost: object) -> int | None:
    """A phase record's cost as a mana value (its generic mana and one for each
    symbol, CR 202.3); ``None`` where it holds {X} or is no mana cost."""
    if not isinstance(cost, dict):
        return None
    shards = [str(s) for s in cost.get("shards") or ()]
    if "X" in shards or cost.get("type") not in (None, "Cost"):
        return None
    return int(cost.get("generic") or 0) + len(shards)


def _other_cost_link(card: dict, record: dict, key: str, data: object) -> CostLink:
    """A keyword that casts the card's own spell at another cost
    (:data:`OTHER_COSTS`): the mana it saves on that cast, the printed cost's mana
    value less the other cost's, 0 where the other cost is no less (nobody has to
    take it, CR 118.9), and what else it takes (``spends``)."""
    rule, spends = OTHER_COSTS[key]
    name = str(record.get("name") or card.get("name") or "").split(" // ")[0]
    printed, other = _mana_value(record.get("mana_cost")), _mana_value(data)
    saved = None if printed is None or other is None else max(0, printed - other)
    effect = _OTHER_COST_EFFECTS.get(key)
    unit = next(
        (
            f"{tree.name}|{index}"
            for tree in trees_for(dict(card))
            if effect is not None and tree.name == name
            for index, unit in enumerate(tree.units)
            if any(tag_of(node) == effect for node in iter_typed_nodes(unit.node))
        ),
        "",
    )
    return CostLink(
        card=name,
        rule=rule,
        verb=key,
        what="itself",
        whose="yours",
        direction="reduce",
        amount=saved,
        amount_kind="other_cost",
        spends=spends,
        optional=True,
        lasts="keyword",
        delivery="keyword",
        ability=f"{name}|kw:{key}",
        unit=unit,
    )


#: The keywords that reduce a total cost by a sacrificed permanent's mana value.
_SACRIFICED: frozenset[str] = frozenset({"Offering", "Emerge"})


def _kind_word(word: str | dict) -> str:
    """One type or subtype of a phase record's filter."""
    return word if isinstance(word, str) else str(next(iter(word.values())))


#: The creature types of an outlaw (CR 700.12).
OUTLAWS: frozenset[str] = frozenset(
    {"Assassin", "Mercenary", "Pirate", "Rogue", "Warlock"}
)


def _record_kinds(data: dict) -> str:
    """A phase record's keyword filter's card types and subtypes, joined; an outlaw
    as the one kind it is, though phase lists its five types (CR 700.12: "an
    object that has the Assassin, Mercenary, Pirate, Rogue, and/or Warlock creature
    types"), any other list of kinds by its members."""
    words = []
    for word in data.get("type_filters") or ():
        if isinstance(word, dict) and isinstance(word.get("AnyOf"), list):
            some = {_kind_word(w) for w in word["AnyOf"]}
            words.append("Outlaw" if some == OUTLAWS else "|".join(sorted(some)))
        elif isinstance(word, str | dict) and word:
            words.append(_kind_word(word))
    return "+".join(words) or "any"


def _strive_link(record: dict, name: str) -> CostLink | None:
    """Strive (an ability word, CR 207.2c): "This spell costs [cost] more to cast
    for each target beyond the first", the phase record's ``strive_cost`` — a
    raise of the card's own spell (CR 601.2f), counted by its extra targets."""
    cost = record.get("strive_cost")
    if not isinstance(cost, dict):
        return None
    generic = cost.get("generic")
    return CostLink(
        card=str(record.get("name") or name),
        rule="601.2f",
        verb="Strive",
        what="itself",
        whose="yours",
        direction="raise",
        amount=generic if isinstance(generic, int) else None,
        shards=tuple(str(s) for s in cost.get("shards") or ()),
        amount_kind="counted",
        counts="TargetsBeyondFirst",
        lasts="its_cast",
        delivery="static",
    )


@card_read("cost_links")
def card_cost_links(card: dict) -> tuple[CostLink, ...]:
    """:func:`cost_links` over every face's tree of ``card``, then its cost
    keywords; a link on a face the card reaches only by transforming says so
    (``back_face``)."""
    front = str(card.get("name") or "").split(" // ")[0]
    turned = card.get("layout") in _TURNED_LAYOUTS
    links = tuple(
        replace(link, back_face=True) if turned and tree.name != front else link
        for tree in trees_for(dict(card))
        for link in cost_links(tree)
    )
    return links + _keyword_links(card)


__all__ = [
    "EFFECT_READS",
    "FREE_CAST",
    "KEYWORD_READS",
    "KEYWORD_SPENDS",
    "STATIC_READS",
    "UNREAD_COST_EFFECTS",
    "UNREAD_COST_KEYWORDS",
    "UNREAD_COST_STATIC_MODES",
    "CostLink",
    "card_cost_links",
    "cost_links",
    "count_token",
]
