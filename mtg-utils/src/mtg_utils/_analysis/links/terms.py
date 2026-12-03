"""The terms of an instruction: what it is subject to, worked out once a tree.

Every instruction a card's text gives (an effect node, a cost leaf, a static
definition) is subject to things the per-card numbers each read their own way
today: who decides it (a "you may", an "unless [a player] pays", "any player
may"), what is given up for it (a cost and where it is written), the conditions
on it and where the text puts them, what an "if you do" waits on, which
exclusive outcome it is (a die's row, a coin flip, a vote, "instead",
"otherwise") and the free choices it sits in (a mode, an "X or Y"). This module
writes those facts down once, as one :class:`Terms` record per instruction
(ADR-0070's amendment "a ruling reaches its reason, and the terms of an
instruction"; the design and its check under
``~/mtg/tuner-work/cause-graph/drafts/``).

Slice 1: the record, read by nothing. No link module, number or lane imports
this module; it changes no link fact. Its records are keyed by POSITION
(:class:`TermsKey`: the face, the unit's origin and index, and the field path
from the unit's node), never by ``id()``, and live in a memo on the tree only
(``reads.memo_on``, an ``_xw_`` attribute no store persists).

The builder reads the parse through the shared reads in
``_card_ir/crosswalk/reads.py`` as they are (the gating chain, the condition
reads, the exclusive arms, the choice before an "if you do"), and the cost
whitelist of ``links.deaths`` for whether a cost's supply is measured. It reads
no oracle text and types in no number. A value it does not know goes to
``unplaced``, never dropped. It decides no card ruling: where the parse admits
two readings, both facts are recorded.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, Literal, NamedTuple, cast

from mtg_utils._analysis.links import deaths
from mtg_utils._card_ir.crosswalk import reads as r
from mtg_utils._card_ir.crosswalk.core import (
    AbilityUnit,
    ConceptTree,
    walk_effect_chain,
)
from mtg_utils._card_ir.crosswalk.reads import MISSING, TypedMirrorNode, tag_of
from mtg_utils._card_ir.mirror.runtime import MirrorVariant

# ── the vocabulary ─────────────────────────────────────────────────────────────

Who = Literal[
    "you",
    "another",
    "each_player",
    "any_player",
    "its_controller",
    "target_controller",
    "triggering_player",
]
How = Literal["may", "unless", "splits_pile"]
DecidedArm = Literal["taken", "declined"]
#: Where the text writes the decision.
Written = Literal[
    "instruction",
    "trigger",
    "carried",
    "replacement",
    "offered",
    "named_player",
    "unless_instruction",
    "unless_trigger",
    "on_decline",
    "pile",
    "keyword",
]
What = Literal[
    "mana",
    "tap_self",
    "loyalty",
    "the_card",
    "plain_creature",
    "land",
    "named_sacrifice",
    "other_permanents_tapped",
    "discard",
    "life",
    "graveyard_cards",
    "energy",
    "own_counters",
    "other_counters",
    "return",
    "exile_other",
    "reveal_behold",
    "token",
    "effect_cost",
    "exert",
    "other",
]
When = Literal["activation", "cast", "resolution"]
Supply = Literal["measured", "unmeasured"]
Surface = Literal["mandatory", "optional", "alternative", "one_of"]
Asks = Literal[
    "done_this_resolution",
    "your_board",
    "the_card",
    "paid_or_cast",
    "action_this_turn",
    "your_resources",
    "target_or_event",
    "turn_or_phase",
    "random_or_revealed",
    "opponents",
    "zone_fact",
    "unread",
    "mixed",
]
Whose = Literal["yours", "another", "game", "chance"]
Placed = Literal[
    "clause",
    "carried",
    "otherwise_of",
    "first_clause",
    "intervening",
    "static",
    "replacement",
    "restriction",
    "scope",
    "cast_restriction",
    "alt_cost",
    "modal",
    "flash",
    "keyword",
    "unread",
    "granting",
]
Settled = Literal["always", "never", "open"]
#: Which of the shared condition reads reaches the instruction: the per-card
#: numbers' (``as_written``), the signal lanes' default, both, or neither (a
#: first clause's check of its own instruction; a condition only the record
#: carries).
ReadBy = Literal["both", "as_written", "default", "neither"]
Relation = Literal["did", "did_not", "when_did", "otherwise_of"]
WaitsOn = Literal[
    "free_option",
    "payment",
    "action",
    "mandatory",
    "another_option",
    "conditional_option",
    "unknown",
]
OutcomeKind = Literal[
    "die", "flip", "vote", "labels", "random", "instead", "otherwise", "if_not", "won"
]
SettledBy = Literal["chance", "condition", "decider", "vote"]
Voters = Literal["each_player", "opponents", "controller", ""]
TieRule = Literal["none", "each_tied", "arm", ""]
ChoiceKind = Literal[
    "spell_mode", "trigger_mode", "ability_mode", "or_branch", "mode_as_entered", "pile"
]
Chooser = Literal["you", "another", "random"]
Role = Literal["instruction", "ability", "cost", "static", "card", "keyword"]


class TermsKey(NamedTuple):
    """Where an instruction is: the face (the tree's name), the unit's origin
    and index in the tree, and the field path from the unit's node (field
    names, list indices, a variant's ``~key``). Costs are ``("costs", i, j)``:
    the ``i``-th cost concept of the unit, its ``j``-th leaf. A card-level
    record is ``("card", 0, ())``; a keyword's ``("keyword", -1, (name,))``; a
    rule's ``("rule", -1, (name,))``."""

    face: str
    origin: str
    unit: int
    path: tuple[str | int, ...]


@dataclass(frozen=True)
class Decider:
    """Who may decline the instruction, or decide whether it happens."""

    who: Who
    how: How
    arm: DecidedArm
    carried: bool
    written: Written


@dataclass(frozen=True)
class Payment:
    """One thing given up: a cost leaf, a resolving option's action, a
    keyword's cost. ``supply`` is the count-once whitelist's own standing
    (``deaths._cost_blockers`` empty: measured)."""

    what: What
    when: When
    supply: Supply
    count: int | None
    surface: Surface
    leaf: str
    #: The supply the count-once whitelist caps the uses by (one of
    #: ``deaths.SUPPLIES``, from ``deaths._cost_spend``), else "".
    pool: str = ""


@dataclass(frozen=True)
class Condition:
    """A state the game must satisfy for the instruction to happen."""

    asks: Asks
    leaf: str
    whose: Whose
    placed: Placed
    settled: Settled
    read_by: ReadBy


@dataclass(frozen=True)
class After:
    """What an "if you do" / "if you don't" / "when you do" waits on: the
    instruction it asks about (``on``, ``None`` when the chain names none) and
    what that instruction is (a free option of yours; a payment of ``what``
    from ``supply``, by a "pay" instruction or by an action that gives it up;
    a mandatory instruction; another player's option; an option under a
    condition of its own)."""

    on: TermsKey | None
    relation: Relation
    waits_on: WaitsOn
    what: tuple[str, ...]
    supply: tuple[str, ...]


@dataclass(frozen=True)
class Outcome:
    """One exclusive outcome the instruction sits in."""

    group: TermsKey | None
    kind: OutcomeKind
    arm: str
    arms: int
    share: float | None
    times: int
    own: bool
    held: bool | None
    voters: Voters
    tie_rule: TieRule
    tie_arm: str | None
    settled_by: SettledBy


@dataclass(frozen=True)
class Choice:
    """A free choice the instruction sits in."""

    kind: ChoiceKind
    chooser: Chooser


@dataclass(frozen=True)
class Terms:
    """What one instruction is subject to. ``gives_up`` names payments
    (:attr:`TreeTerms.payments`) by their keys: an ability's costs are held
    once and referred to. ``ability`` is the key of the ability root the
    instruction belongs to."""

    role: Role
    ability: TermsKey | None
    decides: tuple[Decider, ...] = ()
    gives_up: tuple[TermsKey, ...] = ()
    conditions: tuple[Condition, ...] = ()
    after: After | None = None
    outcome: tuple[Outcome, ...] = ()
    choice: tuple[Choice, ...] = ()
    unplaced: tuple[str, ...] = ()


def _dec(
    who: Who, how: How, arm: DecidedArm, written: Written, *, carried: bool = False
) -> Decider:
    return Decider(who=who, how=how, arm=arm, carried=carried, written=written)


# ── the closed tables (the roster gates' rows) ─────────────────────────────────

#: Combinators: read through, never a leaf.
CONDITION_COMBINATORS: frozenset[str] = frozenset(
    {"And", "Or", "Not", "ConditionInstead", "QuantityCheck", "QuantityComparison"}
)

#: Every phase condition leaf, by what it asks.
CONDITION_GROUPS: Mapping[str, str] = {
    **dict.fromkeys(
        (
            "AdditionalCostPaid",
            "AdditionalCostPaidInstead",
            "AlternativeManaCostPaid",
            "CastVariantPaid",
            "CastVariantPaidInstead",
            "CastVariantPaidPersistent",
            "CastViaEscape",
            "CastViaKicker",
            "CastingAsVariant",
            "ManaColorSpent",
            "ManaSpentCondition",
            "TurnUpCostSourcePaid",
            "TributeNotPaid",
            "WasCast",
            "WasPlayed",
            "CastFromZone",
            "CastDuringPhase",
            "CastTimingPermission",
            "ControllerControlledMatchingAsCast",
        ),
        "paid_or_cast",
    ),
    **dict.fromkeys(
        (
            "EffectOutcome",
            "WhenYouDo",
            "ZoneChangedThisWay",
            "PreviousEffectAmount",
            "DiscardedCardMatchesFilter",
            "CostPaidObjectMatchesFilter",
            "ScopedPlayerMatches",
            "EffectCausedDiscard",
            "EffectCausedPlacement",
            "TriggerEventTargetExploitedBySource",
            "TargetSharesNameWithOtherExiledThisWay",
        ),
        "done_this_resolution",
    ),
    **dict.fromkeys(
        (
            "RevealedHasCardType",
            "TopOfLibraryMatches",
            "EventOutcomeWon",
            "ObjectsShareQuality",
            "CoinFlipOutcome",
        ),
        "random_or_revealed",
    ),
    **dict.fromkeys(
        (
            "TargetMatchesFilter",
            "HasObjectTarget",
            "TargetHasKeywordInstead",
            "ZoneChangeObjectMatchesFilter",
            "ZoneChangeObjectIsTapped",
            "EventObjectMatchesFilter",
            "TriggeringSpellMatchesFilter",
            "TriggeringSpellTargetsFilter",
            "SpellTargetsFilter",
            "RecipientMatchesFilter",
            "RecipientHasCounters",
            "RecipientAttackingOwnerTarget",
            "EventDamageSourceMatchesFilter",
            "DamagedPlayerIsEventSourceOwner",
            "PostReplacementDamageSourceMatchesFilter",
            "WasType",
            "EventSourceControlledBy",
            "TokenCoreTypeMatches",
            "TokenSubtypeMatches",
            "DealtDamageThisTurnBySource",
            "PlacedByAbilitySource",
            "FirstTimeObjectCountersAddedThisTurn",
            "FirstTimeObjectTappedThisTurn",
        ),
        "target_or_event",
    ),
    **dict.fromkeys(
        (
            "SourceMatchesFilter",
            "SourceIsTapped",
            "SourceTappedState",
            "HasCounters",
            "HadCounters",
            "SourceIsAttacking",
            "SourceIsAttackingOrBlocking",
            "SourceIsBlocked",
            "SourceIsBlocking",
            "SourceIsColor",
            "SourceIsEnchanted",
            "SourceIsEquipped",
            "SourceIsFaceUp",
            "SourceIsHarnessed",
            "SourceIsMonstrous",
            "SourceIsPaired",
            "SourceAttachedTo",
            "SourceAttachedToCreature",
            "SourceUntappedAttachedTo",
            "SourceEnteredThisTurn",
            "SourceAttackedThisCombat",
            "SourceAttackedThisTurn",
            "SourceAttackingAlone",
            "SourceExertedThisTurn",
            "SourcePowerAtLeast",
            "SourceHasDealtDamage",
            "SourceLacksKeyword",
            "ClassLevelGE",
            "SolveConditionMet",
            "EchoDue",
            "DealtDamageBySourceThisTurn",
            "IsRenowned",
            "AbilityUseCountThisTurn",
            "ActivatedAbilityIsNonMana",
            "AddedManaWithThisAbilityThisTurn",
            "LoyaltyCountersRemovedAtLeast",
            "IsRingBearer",
            "HasEnduringStory",
            "IsTapped",
            "EnteredFromZone",
            "EnchantedIsFaceDown",
            # activation restrictions that name the card's own state
            "ClassLevelIs",
            "LevelCounterRange",
            "CounterThreshold",
            "IsSolved",
        ),
        "the_card",
    ),
    "SourceInZone": "zone_fact",
    **dict.fromkeys(
        (
            "ControlsType",
            "ControlsCommander",
            "IsPresent",
            "ControlCount",
            "ControllerControlsMatching",
            "UnlessControlsMatching",
            "UnlessControlsCountMatching",
            "UnlessControlsOtherLeq",
            "UnlessControlsSubtype",
            "IfControlsMatching",
            "DevotionGE",
            "SharesColorWithMostCommonColorAmongPermanents",
            "QuantityQuality",
            "ControlsNone",
        ),
        "your_board",
    ),
    **dict.fromkeys(
        (
            "IsMonarch",
            "NoMonarch",
            "HasCityBlessing",
            "IsInitiative",
            "CompletedDungeon",
            "CompletedADungeon",
            "HasMaxSpeed",
            "SpeedGE",
            "IsPoisoned",
            "PlayerIsPoisoned",
            "UnlessPlayerLifeAtMost",
            "OnlyIfQuantity",
            "UnlessQuantity",
            "ZoneCoreTypeCardCountAtLeast",
            "HasBoon",
        ),
        "your_resources",
    ),
    **dict.fromkeys(
        (
            "YouAttackedThisTurn",
            "MinCoAttackers",
            "AttackersDeclaredCount",
            "SpellCastWithVariantThisTurn",
            "FirstTokenCreationEachTurn",
            "ExceptFirstDrawInDrawStep",
            "YouAttackedSourceControllerThisTurn",
            "YouCastSpellThisTurn",
        ),
        "action_this_turn",
    ),
    **dict.fromkeys(
        (
            "OpponentPoisonAtLeast",
            "OpponentDamagedThisTurn",
            "DefendingPlayerControlsNone",
            "DefendingPlayerControls",
            "UnlessMultipleOpponents",
            "AnyPlayerAttackedYouLastTurn",
            "BeenAttackedThisStep",
            "PlayerAttackedPlayer",
        ),
        "opponents",
    ),
    **dict.fromkeys(
        (
            "DuringYourTurn",
            "IsYourTurn",
            "IsOpponentsTurn",
            "DuringPlayersTurn",
            "FirstCombatPhaseOfTurn",
            "EventTime",
            "CurrentPhaseIs",
            "DayNightIs",
            "DayNightIsNeither",
            "FirstEndStepOfTurn",
            "DuringUntapStep",
            "WasStartingPlayer",
            "UnlessYourTurn",
            "OnlyExtraTurn",
        ),
        "turn_or_phase",
    ),
}

#: A mode the controller chose as the permanent entered: a free choice
#: (:class:`Choice` ``mode_as_entered``), never a condition.
MODE_AS_ENTERED: frozenset[str] = frozenset(
    {"ChosenLabelIs", "ChoseRingBearer", "ChoseOtherRingBearer"}
)

#: Condition tags phase writes that are no terms of an instruction, with why.
NOT_TERMS_CONDITIONS: Mapping[str, str] = {
    **dict.fromkeys(
        (
            "AtNextPhase",
            "AtNextPhaseForPlayer",
            "WhenNextEvent",
            "WheneverEvent",
            "WhenDies",
            "WhenDiesOrExiled",
            "WhenLeavesPlayFiltered",
            "WhenEntersBattlefield",
            "AtBeginningOfAddedPhase",
            "AtBeginningOfGrantedTurn",
        ),
        "a delayed trigger's when: how often and when, a use fact",
    ),
}

#: Condition tags the record cannot place, with why: kept in ``unplaced``.
UNPLACED_CONDITIONS: Mapping[str, str] = {
    "Unrecognized": "a condition phase could not parse",
    "OnlyIfStatic": "a static condition phase names only by its text",
    "Static": "a static condition phase names only by its text",
    "UnlessPay": "an unless-payment phase writes as a condition",
}

#: The quantity a ``QuantityComparison`` / ``QuantityCheck`` compares, by what
#: it asks (its left side's ``qty`` tag).
QUANTITY_GROUPS: Mapping[str, str] = {
    **dict.fromkeys(
        (
            "CostXPaid",
            "ManaSpentToCast",
            "ManaSymbolsInManaCost",
            "KickerCount",
            "AdditionalCostPaymentCountFor",
            "ConvokedCreatureCount",
            "Variable",
        ),
        "paid_or_cast",
    ),
    **dict.fromkeys(
        (
            "ObjectCount",
            "ObjectCountDistinct",
            "ObjectCountBySharedQuality",
            "PropertyAggregate",
            "CountersOnObjects",
            "Devotion",
            "PartySize",
            "BasicLandTypeCount",
            "DistinctColorsAmong",
            "ControlledByEachPlayer",
            "DistinctCounterKindsAmong",
            "DistinctSubtypes",
        ),
        "your_board",
    ),
    **dict.fromkeys(
        (
            "GraveyardSize",
            "ZoneCardCount",
            "HandSize",
            "DistinctCardTypes",
            "LifeTotal",
            "LifeAboveStarting",
            "PlayerCounter",
            "UnspentMana",
            "Speed",
            "StartingLifeTotal",
            "StartingDeckSize",
            "CommanderManaValue",
            "ColorsInCommandersColorIdentity",
            "TurnsTaken",
        ),
        "your_resources",
    ),
    **dict.fromkeys(
        (
            "AttackedThisTurn",
            "SpellsCast",
            "SpellsCastThisGame",
            "LifeGainedThisTurn",
            "ZoneChangeCountThisTurn",
            "ZoneChangeAggregateThisTurn",
            "BattlefieldEntriesThisTurn",
            "CardsDrawnThisTurn",
            "CardsDrawnLastTurn",
            "SacrificedThisTurn",
            "CounterAddedThisTurn",
            "CrimesCommittedThisTurn",
            "DescendedThisTurn",
            "CardsDiscardedThisTurn",
            "LifeLost",
            "DamageDealtThisTurn",
            "LoyaltyAbilitiesActivatedThisTurn",
            "TokensCreatedThisTurn",
            "LandsPlayedThisTurn",
            "CardsCycled",
            "PlayerActionsThisTurn",
            "BendTypesThisTurn",
            "EnteredThisTurn",
            "SpellsCastBeforeTriggeringSpell",
            "CommanderCastFromCommandZoneCount",
        ),
        "action_this_turn",
    ),
    **dict.fromkeys(
        (
            "ObjectManaValue",
            "Power",
            "Toughness",
            "BasePower",
            "TargetControllerCounter",
            "EventContextAmount",
            "EventContextPlayerCount",
            "EventContextSourceModesChosen",
            "TargetObjectManaValue",
            "TargetZoneCardCount",
            "ObjectColorCount",
            "ObjectNameWordCount",
            "ObjectTypelineComponentCount",
            "ExiledCardPower",
            "TriggeringDiscoverValue",
            "TriggeringScryBottomCount",
            "TriggeringScryLookCount",
            "NameStickerLetterCount",
        ),
        "target_or_event",
    ),
    **dict.fromkeys(
        ("CountersOn", "CardsExiledBySource", "SelfManaValue", "Intensity"),
        "the_card",
    ),
    **dict.fromkeys(
        (
            "PreviousEffectAmount",
            "PreviousEffectCount",
            "TrackedSetSize",
            "FilteredTrackedSetSize",
            "ExiledFromHandThisResolution",
            "TimesCostPaidThisResolution",
        ),
        "done_this_resolution",
    ),
    **dict.fromkeys(("PlayerCount", "OpponentSpellsCastSinceLastTurn"), "opponents"),
    **dict.fromkeys(
        ("ChosenNumber", "PlayerChosenNumber", "NotedNumber", "VoteCount"),
        "random_or_revealed",
    ),
}

#: A quantity that combines others (``lhs: Sum`` / ``Difference``): it asks
#: what its parts count.
QUANTITY_COMBINATORS: frozenset[str] = frozenset({"Sum", "Difference"})

#: The activation restrictions that are a condition on the game or the card
#: (CR 602.5: "Activate only if"), each read as a :class:`Condition` placed
#: ``restriction``; the rest are timing and count limits, a use fact.
RESTRICTION_CONDITIONS: frozenset[str] = frozenset(
    {
        "RequiresCondition",
        "ClassLevelIs",
        "LevelCounterRange",
        "CounterThreshold",
        "IsSolved",
    }
)

#: Every phase cost leaf kind -> what it gives up. A ``Tap``, ``Sacrifice``,
#: ``Exile``, ``Discard`` or ``RemoveCounter`` leaf is read further by its
#: target (:func:`_what`).
COST_WHAT: Mapping[str, What] = {
    "Mana": "mana",
    "Cost": "mana",
    "ManaDynamic": "mana",
    "SelfManaCost": "mana",
    "SelfManaCostReduced": "mana",
    "SelfManaValue": "mana",
    "Tap": "tap_self",
    "Loyalty": "loyalty",
    "Sacrifice": "named_sacrifice",
    "TapCreatures": "other_permanents_tapped",
    "Untap": "other",
    "Discard": "discard",
    "PayLife": "life",
    "PayEnergy": "energy",
    "PaySpeed": "other",
    "RemoveCounter": "other_counters",
    "PerCounter": "other",
    "ReturnToHand": "return",
    "Exile": "exile_other",
    "ExileWithAggregate": "exile_other",
    "ExileMaterials": "exile_other",
    "Reveal": "reveal_behold",
    "Behold": "reveal_behold",
    "EffectCost": "effect_cost",
    "Exert": "exert",
    "Blight": "other",
    "CollectEvidence": "other",
    "Waterbend": "other",
    "Mill": "other",
    "SayPhrase": "other",
    "NinjutsuFamily": "other",
    "Unattach": "other",
    "UnattachFrom": "other",
}

#: The cost combinators ``reads.iter_cost_leaves`` opens into their leaves: a
#: ``Composite`` (each paid), a ``OneOf`` (one paid: its leaves' surface
#: ``one_of``).
COST_COMBINATORS: frozenset[str] = frozenset({"Composite", "OneOf"})

#: Cost leaf kinds the record cannot say what they give up.
UNPLACED_COSTS: Mapping[str, str] = {
    "Unimplemented": "a cost phase could not parse",
}

#: The keywords whose own rule makes a decision or a payment the links read by
#: the keyword's name (no node carries it), with the terms the defining rule
#: states: who decides and how, what is given up, when and on what surface
#: ("" when the rule gives up nothing). Each row quotes its rule.
KEYWORD_TERMS: Mapping[str, tuple[str, str, What | Literal[""], When, Surface]] = {
    # 702.110a: "When this creature enters, you may sacrifice a creature."
    "Exploit": ("CR 702.110a", "may", "plain_creature", "resolution", "optional"),
    # 702.82a: "As this object enters, you may sacrifice any number of
    # creatures."
    "Devour": ("CR 702.82a", "may", "plain_creature", "resolution", "optional"),
    # 702.153a: "As an additional cost to cast this spell, you may sacrifice a
    # creature with power N or greater."
    "Casualty": ("CR 702.153a", "may", "named_sacrifice", "cast", "optional"),
    # 702.166a: "As an additional cost to cast this spell, you may sacrifice an
    # artifact, enchantment, or token."
    "Bargain": ("CR 702.166a", "may", "named_sacrifice", "cast", "optional"),
    # 702.119a: "You may cast this spell by paying [cost] and sacrificing a
    # creature rather than paying its mana cost."
    "Emerge": ("CR 702.119a", "may", "plain_creature", "cast", "alternative"),
    # 702.48a: "As an additional cost to cast this spell, you may sacrifice a
    # [quality] permanent."
    "Offering": ("CR 702.48a", "may", "named_sacrifice", "cast", "optional"),
    # 702.72a: "sacrifice it unless you exile another [object] you control".
    "Champion": ("CR 702.72a", "unless", "exile_other", "resolution", "optional"),
    # 702.147a: "When this creature attacks, sacrifice it at end of combat."
    "Decayed": ("CR 702.147a", "", "", "resolution", "mandatory"),
    # 702.152a: "You may cast this card by paying [cost] rather than its mana
    # cost"; "If this spell's blitz cost was paid, sacrifice …".
    "Blitz": ("CR 702.152a", "may", "mana", "cast", "alternative"),
    # 702.181a: "Sacrifice them at the beginning of the next end step."
    "Mobilize": ("CR 702.181a", "", "", "resolution", "mandatory"),
    # 702.141a: "[Cost], Exile this card from your graveyard: …"
    "Encore": ("CR 702.141a", "", "the_card", "activation", "mandatory"),
    # 702.85a: "You may cast that card without paying its mana cost …"
    "Cascade": ("CR 702.85a", "may", "", "resolution", "optional"),
    # 702.174a: "As an additional cost to cast this spell, you may choose an
    # opponent."
    "Gift": ("CR 702.174a", "may", "other", "cast", "optional"),
    # 702.189a: "Whenever this creature attacks, add N {R}."
    "Firebending": ("CR 702.189a", "", "", "resolution", "mandatory"),
}

#: The trigger events on the card's own optional keyword action, whose
#: instructions the action buys: exploit (CR 702.110a, "you may sacrifice a
#: creature") and exert (CR 701.43a: "you choose to have it not untap").
KEYWORD_ACTION_EVENTS: Mapping[str, tuple[str, What]] = {
    "exploited": ("Exploit", "plain_creature"),
    "exerted": ("Exert", "exert"),
}

#: Where each field phase writes on an ability wrapper (a spell or activated
#: ability, a clause, a mode, a branch, a granted definition) goes: a
#: :class:`Terms` field, or why it is no term (``use fact``: how often and
#: when, which stays in ``deaths.unit_use_facts``; ``excluded``: a field the
#: design check dropped until a number reads it, change 6).
WRAPPER_FIELDS: Mapping[str, str] = {
    "condition": "conditions",
    "sibling_condition": (
        "not terms: a mark that the clause's condition is its sibling's"
        " (ReplicatedOrBranch); the condition itself is read"
    ),
    "activation_restrictions": "conditions",
    "cost": "gives_up",
    "unless_pay": "decides",
    "optional": "decides",
    "optional_for": "decides",
    "optional_player": "decides",
    "player_scope": "decides",
    "sub_link": "conditions",
    "else_ability": "outcome",
    "mode_abilities": "choice",
    "modal": "choice",
    "target_chooser": "unplaced",
    "effect": "the instruction itself",
    "sub_ability": "the next clause (the gating chain)",
    "modifications": "a static's: its own record",
    "affected": "not terms: what a static affects",
    "ability_tag": "not terms: a label",
    "activation_mana_payment_restriction": "use fact: what mana pays it",
    "activation_zone": "use fact: the zone it works from",
    "activator_filter": "not terms: who may activate it",
    "active_zones": "use fact: the zones it works in",
    "affected_zone": "not terms: where its objects are",
    "announced_x": "use fact: an X",
    "attack_defended": "not terms: an attack's defender",
    "cant_be_copied": "not terms: a copy rule",
    "characteristic_defining": "not terms: a characteristic-defining ability",
    "consumes_source": "use fact: the ability uses up its card (ability_cost)",
    "cost_reduction": "use fact: mana",
    "declares_chosen_group": "not terms: a group the chain names",
    "declares_return_result": "not terms: a result the chain names",
    "description": "not terms: text",
    "distribute": "not terms: a division of an amount",
    "duration": "not terms: how long its effect lasts",
    "effect_zone": "not terms: where its effect acts",
    "entry_onset": "not terms: when an entering effect applies",
    "face_down_in_exile": "not terms: an exile's face",
    "forward_result": "not terms: a result passed down the chain",
    "illegal_targets_disposition": "not terms: a targeting rule",
    "instruction_join": "not terms: how two instructions are joined",
    "is_mana_ability": "not terms: a mana ability (CR 605)",
    "iteration_kind_binding": "not terms: a loop's placeholder",
    "kind": "not terms: the ability's kind",
    "min_x_value": "use fact: an X",
    "mode": "not terms: a static's mode",
    "multi_target": "excluded: how many targets (up to N, change 6)",
    "optional_targeting": "excluded: an optional target (change 6)",
    "origin": "not terms: a zone",
    "reads_chosen_group": "not terms: a group the chain names",
    "reads_return_result": "not terms: a result the chain names",
    "repeat_for": "use fact: how many times",
    "repeat_timing": "use fact: when it repeats",
    "repeat_until": "use fact: how many times",
    "starting_with": "not terms: an order of players, gating nothing",
    "target_choice_timing": "not terms: when its object is chosen",
    "target_constraints": "not terms: a targeting rule",
    "target_prompt": "not terms: text",
    "target_reads": "not terms: what its target reads",
    "target_selection_mode": "not terms: how its target is chosen (at random)",
}

#: Where each field of a trigger definition goes (``WRAPPER_FIELDS``' terms).
TRIGGER_FIELDS: Mapping[str, str] = {
    "condition": "conditions",
    "optional": "decides",
    "unless_pay": "decides",
    "execute": "the trigger's clauses",
    "constraint": "use fact: a limit (once each turn, the nth spell)",
    **dict.fromkeys(
        (
            "attack_cost_condition",
            "attack_target_filter",
            "batched",
            "blocker_count",
            "clash_result",
            "coin_flip_result",
            "counter_filter",
            "damage_amount",
            "damage_kind",
            "destination",
            "destination_constraint",
            "die_result",
            "expend_threshold",
            "gotcha_condition",
            "life_amount",
            "limit_leader_offset",
            "mana_ability_produced",
            "mode",
            "origin",
            "origin_zones",
            "phase",
            "player_actions",
            "saga_chapter",
            "scry_bottom_count",
            "secondary",
            "spell_cast_origin",
            "taps_for_mana_produced",
            "trigger_zones",
            "valid_card",
            "valid_source",
            "valid_subject_player",
            "valid_target",
            "zone_change_clauses",
        ),
        "not terms: the trigger's event (a result trigger is the event)",
    ),
    "description": "not terms: text",
}

#: Where each field of a replacement definition goes.
REPLACEMENT_FIELDS: Mapping[str, str] = {
    "condition": "conditions",
    "mode": "decides",
    "execute": "the replacement's clauses",
    "choice_authority": "unplaced: who chooses among replacements (CR 616.1), no field",
    "entry_payment_max": "use fact: an amount paid as it enters",
    **dict.fromkeys(
        (
            "active_zones",
            "additional_token_spec",
            "combat_scope",
            "consume_on_apply",
            "token_owner_redirect",
            "counter_match",
            "counter_replacement_subject",
            "damage_modification",
            "damage_source_filter",
            "damage_target_filter",
            "destination_zone",
            "die_ignore_rule",
            "draw_scope",
            "ensure_token_specs",
            "enters_under",
            "event",
            "expiry",
            "mana_modification",
            "mana_replacement_scope",
            "quantity_modification",
            "redirect_target",
            "shield_kind",
            "token_owner_scope",
            "valid_card",
            "valid_player",
        ),
        "not terms: the replaced event and what replaces it",
    ),
    "description": "not terms: text",
}

#: The containers of exclusive outcomes and free choices, by effect tag:
#: which record field each puts its arms in.
OUTCOME_CONTAINERS: Mapping[str, str] = {
    "RollDie": "outcome: die",
    "FlipCoins": "outcome: flip",
    "Vote": "outcome: vote / labels",
    "ChooseOneOf": "choice: or_branch",
    "SeparateIntoPiles": "decides: splits_pile, choice: pile",
}
#: Each vote's and mode's selection fields, by tag.
OUTCOME_SELECTORS: Mapping[str, str] = {
    "Random": "outcome: random (a mode chosen at random)",
    "TopVotes": "outcome: vote (the choice with the most votes)",
    "PerVote": "no arms: every vote has its effect",
    "AllTied": "Outcome.tie_rule each_tied",
    "Breaker": "Outcome.tie_rule arm",
    "AllPlayers": "Outcome.voters each_player",
    "EachOpponent": "Outcome.voters opponents",
    "ControllerLabels": "outcome: labels (friend or foe)",
}

#: The rule rows a link carries with no node and no keyword: the Saga's
#: sacrifice (CR 704.5s, a state-based action: no terms).
RULE_RECORDS: frozenset[str] = frozenset({"Saga"})

#: ``EffectOutcome`` signals that ask whether a "you may" was taken: an "if
#: you do" (an :class:`After`).
_OPTION_SIGNALS: frozenset[str] = frozenset({"OptionalEffectPerformed"})

#: ``optional_for`` -> who.
_OFFERED: Mapping[str, Who] = {
    "AnyPlayer": "any_player",
    "AnyOpponent": "another",
    "AnyOtherPlayer": "another",
    "You": "you",
    "Controller": "you",
}
#: A named player's tag (an ``optional_player``, an ``unless_pay`` payer, a
#: ``target_chooser``) -> who decides.
PLAYERS: Mapping[str, Who] = {
    "Controller": "you",
    "You": "you",
    "TriggeringPlayer": "triggering_player",
    "TriggeringSpellController": "triggering_player",
    "ParentTargetController": "target_controller",
    "ParentObjectTargetController": "target_controller",
    "EventTargetController": "target_controller",
    "AllPlayers": "each_player",
    "DefendingPlayer": "another",
    "Opponent": "another",
    "Player": "another",
    "ScopedPlayer": "another",
    "DeclaredPlayer": "another",
    "Typed": "another",
}
_NAMED = PLAYERS
#: The actor a wrapper's ``player_scope`` names (``reads.
#: effect_owner_player_scope``) -> who decides its "may".
_SCOPED: Mapping[str | None, Who] = {
    "All": "each_player",
    "TriggeringPlayer": "triggering_player",
    "ParentTargetController": "target_controller",
    "ParentObjectTargetController": "target_controller",
}
_VOTERS: Mapping[str, Voters] = {
    "AllPlayers": "each_player",
    "EachOpponent": "opponents",
    "ControllerLabels": "controller",
}
_SETTLED_BY: Mapping[str, SettledBy] = {
    "die": "chance",
    "flip": "chance",
    "random": "chance",
    "won": "chance",
    "vote": "vote",
    "labels": "decider",
    "instead": "condition",
    "otherwise": "condition",
    "if_not": "condition",
}
#: The fields an effect walk descends (the shared walk's own list): a child
#: one of them holds that the shared walk skips is a pruned arm.
_WALK_FIELDS: tuple[str, ...] = r._EFFECT_WALK_FIELDS  # noqa: SLF001


# ── the result ─────────────────────────────────────────────────────────────────


class TreeTerms(Mapping[TermsKey, Terms]):
    """Every record of one tree, by key, with the payments its records refer
    to and the in-process lookup from a node to its key (a lookup only: no
    key is an ``id()``)."""

    def __init__(
        self,
        records: dict[TermsKey, Terms],
        payments: dict[TermsKey, Payment],
        index: dict[int, TermsKey],
        nodes: list[object],
    ) -> None:
        self._records = records
        self.payments: Mapping[TermsKey, Payment] = payments
        self._index = index
        # holds the nodes the index names alive for the life of the record
        self._nodes = nodes

    def __getitem__(self, key: TermsKey) -> Terms:
        return self._records[key]

    def __iter__(self) -> Iterator[TermsKey]:
        return iter(self._records)

    def __len__(self) -> int:
        return len(self._records)

    def key_of(self, node: object) -> TermsKey | None:
        """The key of the record a node of the tree belongs to: its own, else
        the nearest record above it on its path (a filter, a mode, a
        replacement's mode node belong to the instruction or ability that
        holds them); ``None`` for a node of no other tree."""
        key = self._index.get(id(node))
        while key is not None and key not in self._records:
            if not key.path:
                return None
            key = key._replace(path=key.path[:-1])
        return key


def terms(tree: ConceptTree) -> TreeTerms:
    """The terms of every instruction of ``tree``, by position. Memoized on
    the tree (in memory only)."""
    return r.memo_on(tree, "_xw_terms", _build)


def keyword_key(tree: ConceptTree, keyword: str) -> TermsKey:
    """The key of a keyword's record (:data:`KEYWORD_TERMS`)."""
    return TermsKey(tree.name, "keyword", -1, (keyword,))


def rule_key(tree: ConceptTree, rule: str) -> TermsKey:
    """The key of a rule's record (:data:`RULE_RECORDS`)."""
    return TermsKey(tree.name, "rule", -1, (rule,))


def card_key(tree: ConceptTree) -> TermsKey:
    """The key of the card-level record: the card's own cast."""
    return TermsKey(tree.name, "card", 0, ())


# ── condition reads ────────────────────────────────────────────────────────────


def condition_leaf(cond: object) -> str:
    """A condition's signature: its tag, opened through ``Not`` / ``And`` /
    ``Or`` / ``ConditionInstead``, a quantity by its left side's quantity."""
    if isinstance(cond, MirrorVariant):
        return condition_leaf(cond.inner)
    tag = tag_of(cond) or type(cond).__name__
    if tag == "Not":
        return f"Not({condition_leaf(getattr(cond, 'condition', None))})"
    if tag in ("And", "Or"):
        parts = sorted(condition_leaf(p) for p in r.list_field(cond, "conditions"))
        return f"{tag}({','.join(parts)})"
    if tag == "ConditionInstead":
        return f"Instead({condition_leaf(getattr(cond, 'inner', None))})"
    if tag in ("QuantityComparison", "QuantityCheck"):
        return f"{tag}[{_quantity_tag(cond)}]"
    if tag == "EffectOutcome":
        return f"EffectOutcome[{getattr(cond, 'signal', '')}]"
    return tag


def _quantity_tag(cond: object) -> str:
    lhs = getattr(cond, "lhs", None)
    if lhs is None:
        lhs = getattr(cond, "quantity", None)
    qty = getattr(lhs, "qty", None) if tag_of(lhs) == "Ref" else lhs
    return tag_of(qty) or type(qty).__name__


def condition_leaves(cond: object) -> Iterator[object]:
    """Each leaf of a condition, through its combinators."""
    if isinstance(cond, MirrorVariant):
        yield from condition_leaves(cond.inner)
        return
    tag = tag_of(cond)
    if tag == "Not":
        yield from condition_leaves(getattr(cond, "condition", None))
    elif tag in ("And", "Or"):
        for part in r.list_field(cond, "conditions"):
            yield from condition_leaves(part)
    elif tag == "ConditionInstead":
        yield from condition_leaves(getattr(cond, "inner", None))
    elif cond is not None and cond is not MISSING:
        yield cond


def leaf_group(leaf: object) -> str | None:
    """What one condition leaf asks (:data:`CONDITION_GROUPS`,
    :data:`QUANTITY_GROUPS`), ``None`` for a leaf no table names. A quantity
    that sums or subtracts others asks what they count."""
    tag = tag_of(leaf) or ""
    if tag not in ("QuantityComparison", "QuantityCheck"):
        return CONDITION_GROUPS.get(tag)
    qty = _quantity_tag(leaf)
    if qty not in QUANTITY_COMBINATORS:
        return QUANTITY_GROUPS.get(qty)
    parts = {
        QUANTITY_GROUPS.get(tag_of(getattr(ref, "qty", None)) or "")
        for ref in r.iter_typed_nodes(leaf)
        if tag_of(ref) == "Ref"
    }
    if not parts or None in parts:
        return None
    return parts.pop() if len(parts) == 1 else "mixed"


def _asks(cond: object) -> tuple[str | None, list[str]]:
    """The group a whole condition asks, and the leaves no table places."""
    groups: set[str] = set()
    unknown: list[str] = []
    for leaf in condition_leaves(cond):
        tag = tag_of(leaf) or type(leaf).__name__
        if tag in UNPLACED_CONDITIONS:
            unknown.append(f"{UNPLACED_CONDITIONS[tag]} ({tag})")
            continue
        group = leaf_group(leaf)
        if group is None:
            unknown.append(f"a condition leaf no table names ({condition_leaf(leaf)})")
            continue
        groups.add(group)
    if not groups:
        return None, unknown
    return (groups.pop() if len(groups) == 1 else "mixed"), unknown


def _done_part(cond: object) -> tuple[Relation, object] | None:
    """An "if you do" / "if you don't" / "when you do" a condition is (or one
    part of an ``And`` is)."""
    tag = tag_of(cond)
    if tag == "WhenYouDo":
        return "when_did", cond
    if tag == "EffectOutcome" and getattr(cond, "signal", None) in _OPTION_SIGNALS:
        return "did", cond
    if tag == "Not":
        inner = getattr(cond, "condition", None)
        if (
            tag_of(inner) == "EffectOutcome"
            and getattr(inner, "signal", None) in _OPTION_SIGNALS
        ):
            return "did_not", cond
    if tag == "And":
        for part in r.list_field(cond, "conditions"):
            found = _done_part(part)
            if found is not None:
                return found
    return None


def _is_mode_as_entered(cond: object) -> bool:
    return any(tag_of(leaf) in MODE_AS_ENTERED for leaf in condition_leaves(cond))


def _is_not_terms(cond: object) -> bool:
    return tag_of(cond) in NOT_TERMS_CONDITIONS


def _won(cond: object) -> bool:
    return any(tag_of(leaf) == "EventOutcomeWon" for leaf in condition_leaves(cond))


def _guessed(cond: object) -> str | None:
    for leaf in condition_leaves(cond):
        if tag_of(leaf) == "EffectOutcome":
            signal = str(getattr(leaf, "signal", "") or "")
            if "Guess" in signal:
                return f"a guessed outcome (EffectOutcome {signal})"
    return None


# ── costs ──────────────────────────────────────────────────────────────────────


def _what(leaf: object) -> What | None:
    """What one cost leaf (or a resolving action read as one) gives up."""
    tag = tag_of(leaf) or ""
    if tag not in COST_WHAT:
        return None
    if tag == "PerCounter":
        # "{1} for each age counter" (cumulative upkeep): what its base gives up
        return _what(getattr(leaf, "base", None)) or COST_WHAT[tag]
    target = getattr(leaf, "target", None)
    named = target if target is not None else getattr(leaf, "filter", None)
    if tag == "Tap":
        return (
            "tap_self"
            if tag_of(target) in (None, "SelfRef")
            else ("other_permanents_tapped")
        )
    if tag in ("Sacrifice", "Exile", "ReturnToHand") and tag_of(named) == "SelfRef":
        return "the_card"
    if tag == "Discard" and getattr(leaf, "self_ref", None) is True:
        return "the_card"
    if tag == "Sacrifice":
        if r.plain_creatures(named):
            return "plain_creature"
        if deaths._lands_only(named, any_land_type=True):  # noqa: SLF001
            return "land"
        if "Token" in r.filter_predicates(named):
            return "token"
        return "named_sacrifice"
    if tag == "Exile" and getattr(leaf, "zone", None) == "Graveyard":
        return "graveyard_cards"
    if tag == "RemoveCounter":
        if deaths._loyalty_cost(leaf) is not None:  # noqa: SLF001
            return "loyalty"
        return (
            "own_counters"
            if tag_of(target) in (None, "SelfRef")
            else ("other_counters")
        )
    return COST_WHAT[tag]


def _keyword_supply(what: str) -> Supply:
    """The standing of a keyword's payment, which has no cost leaf to ask:
    the count-once whitelist prices a sacrifice of plain creatures (capped by
    the creatures you have, ``deaths._cost_blockers``' plain-creature row) and
    no other keyword payment."""
    return "measured" if what == "plain_creature" else "unmeasured"


def _count(leaf: object) -> int | None:
    for name in ("count", "amount"):
        value = getattr(leaf, name, MISSING)
        if value is not MISSING and value is not None:
            return r.fixed_count(value, up_to=False)
    return None


# ── the builder ────────────────────────────────────────────────────────────────

#: "If you win" written as a condition (``EventOutcomeWon``: a clash, a flip):
#: an exclusive outcome settled by chance, its group not typed.
_WON = Outcome(
    group=None,
    kind="won",
    arm="won",
    arms=2,
    share=None,
    times=1,
    own=False,
    held=None,
    voters="",
    tie_rule="",
    tie_arm=None,
    settled_by="chance",
)

#: Root kinds that are triggers (a trigger definition with ``execute``).
_TRIGGER_KINDS: frozenset[str] = frozenset(
    {"trigger", "granted_trigger", "emblem_trigger"}
)


@dataclass(frozen=True)
class _Ctx:
    """The ability root a walk is under, and the arm it is in."""

    root: object
    key: TermsKey
    kind: str
    cast_by_you: bool = False
    #: the decider of an arm the walk is in (a replacement's decline, an
    #: ``on_decline``, a pile)
    arm: tuple[Decider, ...] = ()
    pile: Choice | None = None
    pruned: str = ""
    #: the record of the nearest instruction or static ability above (what
    #: grants a nested ability)
    holder: TermsKey | None = None


@dataclass(frozen=True)
class _RootTerms:
    """What an ability root's every instruction is subject to."""

    decides: tuple[Decider, ...]
    conditions: tuple[Condition, ...]
    payments: tuple[TermsKey, ...]
    choices: tuple[Choice, ...] = ()
    outcomes: tuple[Outcome, ...] = ()


def _children(node: object) -> Iterator[tuple[str | int, object]]:
    """Each child a generic walk descends: a typed node's fields in order, a
    list's items, a variant's payload (``~key``)."""
    if isinstance(node, TypedMirrorNode):
        for f in _fields(type(node)):
            value = getattr(node, f)
            if isinstance(value, (TypedMirrorNode, MirrorVariant, list)):
                yield f, value
    elif isinstance(node, MirrorVariant):
        yield f"~{node.key}", node.inner
    elif isinstance(node, list):
        for i, item in enumerate(node):
            if isinstance(item, (TypedMirrorNode, MirrorVariant, list)):
                yield i, item


_FIELDS: dict[type, tuple[str, ...]] = {}


def _fields(cls: type) -> tuple[str, ...]:
    names = _FIELDS.get(cls)
    if names is None:
        names = _FIELDS[cls] = tuple(
            f.name for f in dataclasses.fields(cast("Any", cls))
        )
    return names


def _casts_by_you(trigger: object) -> bool:
    """Whether a trigger watches spells you cast (the shared walk's own
    reading, ``core.walk_effect_chain``)."""
    return (
        getattr(trigger, "mode", None) == "SpellCast"
        and isinstance(trigger, TypedMirrorNode)
        and r.trigger_caster_scope(trigger) == "you"
    )


class _Builder:
    def __init__(self, tree: ConceptTree) -> None:
        self.tree = tree
        self.records: dict[TermsKey, Terms] = {}
        self.payments: dict[TermsKey, Payment] = {}
        self.index: dict[int, TermsKey] = {}
        self.nodes: list[object] = []
        self.roots: dict[TermsKey, _RootTerms] = {}
        self.jobs: list[tuple] = []
        self.counted = r.counted_read(tree)
        self.zones = self.counted["chosen_zones"]
        self.unread: dict[int, tuple[str, ...]] = {
            id(c.node): c.unread
            for unit in tree.units
            for c in unit.iter_concepts()
            if c.unread
        }
        self.optional_paid = any(
            tag_of(n) in ("AdditionalCostPaid", "AdditionalCostPaidInstead")
            for unit in tree.units
            for n in r.iter_typed_nodes(unit.node)
        )
        self.optional_cast: tuple[TermsKey, ...] = ()
        self.branch_cache: dict[int, dict[int, Choice]] = {}

    # ── keys ──
    def _key(self, node: object, key: TermsKey) -> TermsKey:
        found = self.index.get(id(node))
        if found is not None:
            return found
        self.index[id(node)] = key
        self.nodes.append(node)
        return key

    @staticmethod
    def _sub(key: TermsKey, *more: str | int) -> TermsKey:
        return TermsKey(key.face, key.origin, key.unit, (*key.path, *more))

    # ── payments ──
    def _payment(
        self, key: TermsKey, leaf: object, when: When, surface: Surface
    ) -> str:
        """Writes the payment of one leaf; the reason it can't, else ""."""
        if key in self.payments:
            return ""
        tag = tag_of(leaf) or type(leaf).__name__
        what = _what(leaf)
        if what is None:
            return UNPLACED_COSTS.get(tag, f"a cost leaf no table names ({tag})")
        blocked = deaths._cost_blockers(self.tree, leaf)  # noqa: SLF001
        spend = deaths._cost_spend(leaf)  # noqa: SLF001
        self.payments[key] = Payment(
            what=what,
            when=when,
            supply="unmeasured" if blocked else "measured",
            count=spend[1] if spend is not None else _count(leaf),
            surface=surface,
            leaf=tag,
            pool=spend[0] if spend is not None else "",
        )
        return ""

    def _cost(
        self, cost: object, prefix: TermsKey, when: When, surface: Surface
    ) -> list[tuple[TermsKey, str]]:
        """Each leaf of one cost: its key and why it is unplaced ("")."""
        one_of = tag_of(cost) == "OneOf"
        out = []
        for j, leaf in enumerate(r.iter_cost_leaves(cost)):
            key = self._key(leaf, self._sub(prefix, j))
            out.append(
                (key, self._payment(key, leaf, when, "one_of" if one_of else surface))
            )
        return out

    # ── pass 1: keys and jobs ──
    def build(self) -> TreeTerms:
        tree = self.tree
        self.optional_cast = tuple(
            key
            for unit in tree.units
            if unit.origin == "ability" and unit.kind == "Spell" and self.optional_paid
            for i, cnode in enumerate(unit.costs)
            if cnode.cost_surface == ""
            for key, _ in self._cost(
                cnode.node,
                TermsKey(tree.name, unit.origin, unit.index, ("costs", i)),
                "cast",
                "optional",
            )
        )
        for unit in tree.units:
            base = TermsKey(tree.name, unit.origin, unit.index, ())
            self._key(unit.node, base)
            kind = (
                unit.origin if unit.origin != "ability" else str(unit.kind or "ability")
            )
            ctx = _Ctx(
                unit.node,
                base,
                kind,
                cast_by_you=unit.origin == "trigger" and _casts_by_you(unit.node),
                holder=base if kind == "static" else None,
            )
            self.jobs.append(("unit", unit, ctx))
            # the unit's own costs first, by position in ``unit.costs`` (a
            # spell's merged additional and alternative costs have no path
            # from the unit's node), then what a cost leaf holds
            for i, cnode in enumerate(unit.costs):
                for j, leaf in enumerate(r.iter_cost_leaves(cnode.node)):
                    lk = self._key(leaf, self._sub(base, "costs", i, j))
                    self._walk_children(leaf, lk.path, ctx, unit)
            self._walk(unit.node, (), ctx, unit, parent=None, field="")
            self._alias_views(unit)
        for job in self.jobs:
            getattr(self, f"_job_{job[0]}")(*job[1:])
        self._card()
        self._keywords()
        return TreeTerms(self.records, self.payments, self.index, self.nodes)

    def _alias_views(self, unit: AbilityUnit) -> None:
        """A concept node a correction stage built in place of the parsed one
        (``crosswalk.perpetual``'s ``Pump`` view of a perpetual change): the
        record of the node it stands for, at the same position of the unit's
        effect walk."""
        if all(id(c.node) in self.index for c in unit.effects):
            return
        start = unit.node
        parsed = list(
            walk_effect_chain(
                start, trigger=unit.node if unit.origin == "trigger" else None
            )
        )
        if len(parsed) != len(unit.effects):
            return
        for view, was in zip(unit.effects, parsed, strict=True):
            if id(view.node) not in self.index and view.perpetual:
                key = self.index.get(id(was.node))
                if key is not None:
                    self.index[id(view.node)] = key
                    self.nodes.append(view.node)

    def _walk(
        self,
        node: object,
        path: tuple[str | int, ...],
        ctx: _Ctx,
        unit: AbilityUnit,
        *,
        parent: object,
        field: str | int,
    ) -> None:
        if len(path) > 160:
            return
        if not isinstance(node, TypedMirrorNode):
            for name, child in _children(node):
                self._walk(child, (*path, name), ctx, unit, parent=parent, field=field)
            return
        key = TermsKey(ctx.key.face, ctx.key.origin, ctx.key.unit, path)
        if self.index.get(id(node), key) != key:
            return  # keyed already (a cost leaf of the unit, a shared node)
        self._key(node, key)
        ptag = tag_of(parent)
        nested = ""
        if node is not ctx.root:
            if ptag in r._GRANTED_ABILITY_TAGS and field == "definition":  # noqa: SLF001
                nested = "static" if r._is_static_def(node) else "granted_ability"  # noqa: SLF001
            elif ptag in r._GRANTED_TRIGGER_TAGS and field == "trigger":  # noqa: SLF001
                nested = "granted_trigger"
            elif ptag == "CreateEmblem" and field == "triggers":
                nested = "emblem_trigger"
            elif r._is_static_def(node):  # noqa: SLF001
                nested = "static"
        if nested:
            granted_by = ctx.holder
            ctx = _Ctx(
                node,
                key,
                nested,
                cast_by_you=nested in _TRIGGER_KINDS and _casts_by_you(node),
                pruned=ctx.pruned,
                holder=key if nested == "static" else None,
            )
            self.jobs.append(("root", node, ctx, granted_by))
            for j, leaf in enumerate(r.iter_cost_leaves(getattr(node, "cost", None))):
                lk = self._key(leaf, self._sub(key, "cost", j))
                self._walk_children(leaf, lk.path, ctx, unit)
        elif field == "effect" and tag_of(node) is not None:
            self.jobs.append(("instruction", node, key, ctx, unit, parent))
            ctx = dataclasses.replace(ctx, holder=key)
        self._walk_children(node, path, ctx, unit)

    def _walk_children(
        self,
        node: TypedMirrorNode,
        path: tuple[str | int, ...],
        ctx: _Ctx,
        unit: AbilityUnit,
    ) -> None:
        walked = {
            id(child)
            for _f, _i, child in r.effect_child_items(node, cast_by_you=ctx.cast_by_you)
        }
        for name, child in _children(node):
            sub = self._child_ctx(node, name, child, ctx, walked)
            if sub is not None:
                self._walk(child, (*path, name), sub, unit, parent=node, field=name)

    def _child_ctx(
        self,
        node: TypedMirrorNode,
        name: str | int,
        child: object,
        ctx: _Ctx,
        walked: set[int],
    ) -> _Ctx | None:
        tag = tag_of(node)
        if node is ctx.root and name == "cost":
            return None  # the root's own cost: keyed by position, walked first
        if tag in ("MayCost", "Optional") and name == "decline":
            return dataclasses.replace(
                ctx, arm=(_dec("you", "may", "declined", "replacement"),)
            )
        if name == "on_decline":
            decider = self._option_decider(ctx, node)
            return dataclasses.replace(
                ctx,
                arm=(
                    dataclasses.replace(decider, arm="declined", written="on_decline"),
                ),
            )
        if tag == "SeparateIntoPiles" and name in (
            "chosen_pile_effect",
            "unchosen_pile_effect",
        ):
            subject = tag_of(getattr(node, "partition_subject", None)) or ""
            who: Who = "another" if subject in ("AnOpponent", "EachOpponent") else "you"
            chooser = tag_of(getattr(node, "chooser", None)) or ""
            arm: DecidedArm = "taken" if name == "chosen_pile_effect" else "declined"
            return dataclasses.replace(
                ctx,
                arm=(_dec(who, "splits_pile", arm, "pile"),),
                pile=Choice(
                    "pile", "you" if chooser in ("Controller", "") else "another"
                ),
            )
        if ctx.pruned or name not in _WALK_FIELDS:
            return ctx
        items = child if isinstance(child, list) else [child]
        typed = [item for item in items if isinstance(item, TypedMirrorNode)]
        if typed and not any(id(item) in walked for item in typed):
            return dataclasses.replace(
                ctx, pruned=f"an arm the shared effect walk prunes ({name})"
            )
        return ctx

    # ── pass 2: records ──
    def _job_unit(self, unit: AbilityUnit, ctx: _Ctx) -> None:
        """A card unit's own payments (its ``unit.costs``), then its root."""
        tree = self.tree
        spell = unit.origin == "ability" and unit.kind == "Spell"
        mandatory: list[TermsKey] = []
        unplaced: dict[TermsKey, str] = {}
        for i, cnode in enumerate(unit.costs):
            surface: Surface = "mandatory"
            when: When = "cast" if spell else "activation"
            if cnode.cost_surface in ("alternative", "keyword"):
                surface = "alternative"
            elif cnode.cost_surface in ("upkeep", "echo"):
                surface, when = "optional", "resolution"
            elif spell and self.optional_paid:
                surface = "optional"
            prefix = TermsKey(tree.name, unit.origin, unit.index, ("costs", i))
            for key, reason in self._cost(cnode.node, prefix, when, surface):
                if reason:
                    unplaced[key] = reason
                payment = self.payments.get(key)
                if (
                    payment is not None
                    and payment.when != "resolution"
                    and (payment.surface in ("mandatory", "one_of"))
                ):
                    mandatory.append(key)
        root = self._job_root(unit.node, ctx, unit=unit, payments=tuple(mandatory))
        for key in [
            k
            for k in (*self.payments, *unplaced)
            if k.path[:1] == ("costs",)
            and (k.face, k.origin, k.unit) == (tree.name, unit.origin, unit.index)
        ]:
            gives = root.payments if key in root.payments else (*root.payments, key)
            self.records[key] = Terms(
                role="cost",
                ability=ctx.key,
                gives_up=gives,
                conditions=root.conditions,
                unplaced=(unplaced[key],) if key in unplaced else (),
            )

    def _job_root(
        self,
        root: object,
        ctx: _Ctx,
        granted_by: TermsKey | None = None,
        *,
        unit: AbilityUnit | None = None,
        payments: tuple[TermsKey, ...] | None = None,
    ) -> _RootTerms:
        """The ability's own decisions, conditions and payments, and its
        record. A nested ability (granted, a token's, an emblem's) is also
        subject to the conditions of what grants it (``granting``): it exists
        only while that static holds, or once that instruction happened."""
        decides: list[Decider] = []
        conditions: list[Condition] = []
        choices: list[Choice] = []
        outcomes: list[Outcome] = []
        unplaced: list[str] = []
        grant = self.records.get(granted_by) if granted_by is not None else None
        if grant is not None:
            conditions.extend(
                dataclasses.replace(c, placed="granting", read_by="neither")
                for c in grant.conditions
            )
            choices.extend(c for c in grant.choice if c.kind == "mode_as_entered")
        gives: list[TermsKey] = list(payments or ())
        cost_unplaced: dict[TermsKey, str] = {}
        if ctx.pruned:
            unplaced.append(ctx.pruned)
        if payments is None:
            # a nested root's own cost (a granted activated ability's)
            cost = getattr(root, "cost", None)
            if isinstance(cost, TypedMirrorNode):
                for key, reason in self._cost(
                    cost, self._sub(ctx.key, "cost"), "activation", "mandatory"
                ):
                    gives.append(key)
                    if reason:
                        unplaced.append(reason)
                        cost_unplaced[key] = reason
        is_trigger = ctx.kind in _TRIGGER_KINDS
        if is_trigger and getattr(root, "optional", None) is True:
            decides.append(_dec("you", "may", "taken", "trigger"))
        tax = getattr(root, "unless_pay", None)
        # a trigger's own "unless"; a spell's or an activated ability's sits
        # on its first clause, the root wrapper (read per instruction)
        if is_trigger and isinstance(tax, TypedMirrorNode):
            who = self._payer(tax)
            decides.append(_dec(who, "unless", "declined", "unless_trigger"))
            if who == "you":
                for key, reason in self._cost(
                    getattr(tax, "cost", None),
                    self._sub(ctx.key, "unless_pay", "cost"),
                    "resolution",
                    "optional",
                ):
                    gives.append(key)
                    if reason:
                        unplaced.append(reason)
        mode = getattr(root, "mode", None)
        if ctx.kind == "replacement" and tag_of(mode) in ("Optional", "MayCost"):
            decides.append(_dec("you", "may", "taken", "replacement"))
            cost = getattr(mode, "cost", None)
            if isinstance(cost, TypedMirrorNode):
                for key, reason in self._cost(
                    cost, self._sub(ctx.key, "mode", "cost"), "resolution", "optional"
                ):
                    gives.append(key)
                    if reason:
                        unplaced.append(reason)
        event = unit.trigger_event if unit is not None else None
        if is_trigger and event is None:
            event = (
                r.trigger_def_event(root) if isinstance(root, TypedMirrorNode) else None
            )
        if (
            is_trigger
            and event in KEYWORD_ACTION_EVENTS
            and tag_of(getattr(root, "valid_source", None)) in ("SelfRef", None)
        ):
            keyword, what = KEYWORD_ACTION_EVENTS[str(event)]
            decides.append(_dec("you", "may", "taken", "keyword"))
            pkey = TermsKey(ctx.key.face, "keyword", -1, (keyword, "payment"))
            self.payments.setdefault(
                pkey,
                Payment(
                    what, "resolution", _keyword_supply(what), None, "optional", keyword
                ),
            )
            gives.append(pkey)
        cond = getattr(root, "condition", MISSING)
        placed: Placed | None = None
        if is_trigger:
            placed = "intervening"
        elif ctx.kind == "replacement":
            placed = "replacement"
        elif ctx.kind == "static":
            placed = "static"
        if placed is not None and r._present(cond) and not _is_not_terms(cond):  # noqa: SLF001
            got, more = self._condition(root, root, cond, placed, "both")
            conditions.extend(got)
            unplaced.extend(more)
            if _is_mode_as_entered(cond):
                choices.append(Choice("mode_as_entered", "you"))
            if _won(cond):
                outcomes.append(_WON)
        for restriction in r.list_field(root, "activation_restrictions"):
            tag = tag_of(restriction) or ""
            if tag not in RESTRICTION_CONDITIONS:
                continue
            inner = (
                r.requires_condition_inner(restriction)
                if tag == "RequiresCondition"
                else restriction
            )
            if inner is None:
                unplaced.append("an activation restriction with no condition")
                continue
            got, more = self._condition(root, root, inner, "restriction", "neither")
            conditions.extend(got)
            unplaced.extend(more)
        out = _RootTerms(
            tuple(decides),
            tuple(conditions),
            tuple(gives),
            tuple(dict.fromkeys(choices)),
            tuple(outcomes),
        )
        self.roots[ctx.key] = out
        self.records[ctx.key] = Terms(
            role="static" if ctx.kind == "static" else "ability",
            ability=ctx.key,
            decides=out.decides,
            gives_up=out.payments,
            conditions=out.conditions,
            outcome=out.outcomes,
            choice=out.choices,
            unplaced=tuple(dict.fromkeys(unplaced)),
        )
        if payments is None:
            for key in gives:
                if key.path[: len(ctx.key.path) + 1] == (*ctx.key.path, "cost"):
                    self.records[key] = Terms(
                        role="cost",
                        ability=ctx.key,
                        gives_up=out.payments,
                        conditions=out.conditions,
                        unplaced=(cost_unplaced[key],) if key in cost_unplaced else (),
                    )
        return out

    def _payer(self, tax: object) -> Who:
        return _NAMED.get(tag_of(getattr(tax, "payer", None)) or "", "another")

    # ── one instruction ──
    def _job_instruction(
        self,
        node: TypedMirrorNode,
        key: TermsKey,
        ctx: _Ctx,
        unit: AbilityUnit,
        owner: object,
    ) -> None:
        root = ctx.root
        held = self.roots.get(ctx.key, _RootTerms((), (), ()))
        declined = {d.written for d in ctx.arm if d.arm == "declined"}
        # a declined arm is the option not taken: not its "you may" taken,
        # nor what taking it gives up (a replacement's MayCost)
        decides: list[Decider] = [
            *(d for d in held.decides if d.written not in declined),
            *ctx.arm,
        ]
        conditions: list[Condition] = list(held.conditions)
        gives_up: list[TermsKey] = [
            k
            for k in held.payments
            if not (
                "replacement" in declined
                and k.path[: len(ctx.key.path) + 2] == (*ctx.key.path, "mode", "cost")
            )
        ]
        unplaced: list[str] = [ctx.pruned] if ctx.pruned else []
        choice: list[Choice] = [*held.choices]
        if ctx.pile is not None:
            choice.append(ctx.pile)
        wrapper = (
            owner
            if tag_of(owner) is None and isinstance(owner, TypedMirrorNode)
            else None
        )
        chain = r.gating_wrappers(root, node)
        done = self._done_wrapper(wrapper, chain)
        # who decides
        if getattr(node, "optional", None) is True or isinstance(
            getattr(node, "on_decline", None), TypedMirrorNode
        ):
            # an effect's own "you may" (phase's effect-level ``optional``, or
            # an option whose decline has an arm: "you may reveal … If you
            # don't" — Port Town)
            decides.append(_dec("you", "may", "taken", "instruction"))
        if wrapper is not None:
            if getattr(wrapper, "optional", None) is True or isinstance(
                getattr(wrapper, "optional_for", None), str
            ):
                decides.append(self._option_decider(ctx, wrapper))
            tax = getattr(wrapper, "unless_pay", None)
            if not isinstance(tax, TypedMirrorNode) and ctx.kind not in _TRIGGER_KINDS:
                # a spell's or an activated ability's "unless" on its first
                # clause, which ``reads.effect_decided_by_another`` reads for
                # every instruction of the ability
                carried_tax = getattr(root, "unless_pay", None)
                if isinstance(carried_tax, TypedMirrorNode):
                    decides.append(
                        _dec(
                            self._payer(carried_tax),
                            "unless",
                            "declined",
                            "unless_instruction",
                            carried=True,
                        )
                    )
            if isinstance(tax, TypedMirrorNode):
                who = self._payer(tax)
                decides.append(_dec(who, "unless", "declined", "unless_instruction"))
                if who == "you":
                    for pkey, reason in self._cost(
                        getattr(tax, "cost", None),
                        self._sub(self.index[id(wrapper)], "unless_pay", "cost"),
                        "resolution",
                        "optional",
                    ):
                        gives_up.append(pkey)
                        if reason:
                            unplaced.append(reason)
            if r._present(getattr(wrapper, "target_chooser", MISSING)):  # noqa: SLF001
                unplaced.append(
                    "another player chooses the target (no field until a number"
                    " reads it)"
                )
            if done is None:
                carried = self._carried(ctx, wrapper, chain)
                if carried is not None:
                    decides.append(carried)
        # what it gives up itself, as it resolves: only an action of yours
        # (another player's option gives up nothing of yours)
        theirs = wrapper is not None and any(
            d.how == "may" and d.who != "you"
            for d in decides
            if d.written in ("instruction", "offered", "named_player")
        )
        own = None if theirs else self._resolving_payment(key, node, wrapper, root)
        if own is not None:
            gives_up.append(own)
        # conditions
        got, more, modes, won = self._conditions(ctx, node, wrapper, chain)
        conditions.extend(got)
        unplaced.extend(more)
        choice.extend(modes)
        if self.optional_cast and any(
            "AdditionalCostPaid" in c.leaf for c in conditions
        ):
            gives_up.extend(self.optional_cast)
        for mark in self.unread.get(id(node), ()):
            conditions.append(
                Condition("unread", mark, "game", "unread", "open", "neither")
            )
        after = self._after(ctx, done) if done is not None else None
        outcome = [*held.outcomes, *self._outcomes(root, node)]
        outcome.extend(_WON for _ in won)
        choice.extend(self._modes(ctx, node, unit))
        self.records[key] = Terms(
            role="instruction",
            ability=ctx.key,
            decides=tuple(dict.fromkeys(decides)),
            gives_up=tuple(dict.fromkeys(gives_up)),
            conditions=tuple(dict.fromkeys(conditions)),
            after=after,
            outcome=tuple(dict.fromkeys(outcome)),
            choice=tuple(dict.fromkeys(choice)),
            unplaced=tuple(dict.fromkeys(unplaced)),
        )

    def _option_decider(self, ctx: _Ctx, wrapper: object) -> Decider:
        """Who decides the "you may" on ``wrapper``."""
        offered = getattr(wrapper, "optional_for", None)
        if isinstance(offered, str) and offered in _OFFERED:
            who = _OFFERED[offered]
            return _dec(
                who, "may", "taken", "offered" if who != "you" else "instruction"
            )
        named = getattr(wrapper, "optional_player", MISSING)
        if r._present(named):  # noqa: SLF001
            tag = named if isinstance(named, str) else tag_of(named) or ""
            return _dec(_NAMED.get(tag, "another"), "may", "taken", "named_player")
        effect = getattr(wrapper, "effect", None)
        scope = (
            r.effect_owner_player_scope(ctx.root, effect)
            if isinstance(effect, TypedMirrorNode)
            else None
        )
        who: Who = "you" if scope in r.YOUR_ACTORS else _SCOPED.get(scope, "another")
        if who == "you":
            who = self._actor(effect)
        return _dec(who, "may", "taken", "instruction")

    @staticmethod
    def _actor(effect: object) -> Who:
        """Who performs an option the wrapper names no actor for: a payment's
        payer ("that player may pay {2}" — Smothering Tithe), a sacrifice's
        player, the controller of what it sacrifices (CR 701.21a: "that player
        may sacrifice a creature of their choice" — Pillar Tombs of Aku)."""
        tag = tag_of(effect)
        if tag == "PayCost":
            return PLAYERS.get(tag_of(getattr(effect, "payer", None)) or "", "you")
        if tag == "Sacrifice":
            controller = r.filter_controller(getattr(effect, "target", None))
            if controller not in (None, "You"):
                return PLAYERS.get(str(controller), "another")
        return "you"

    def _carried(
        self, ctx: _Ctx, wrapper: object, chain: r.GatingChain
    ) -> Decider | None:
        """A "you may" of an earlier clause of the same sentence, carried down
        the clause chain to this instruction with no "if you do" between."""
        if getattr(wrapper, "optional", None) is True:
            return None
        for before in chain.wrappers[1:]:
            if id(before) in chain.otherwise_of:
                return None
            if _done_part(getattr(before, "condition", None)) is not None:
                return None
            if getattr(before, "optional", None) is True:
                decider = self._option_decider(ctx, before)
                return dataclasses.replace(decider, carried=True, written="carried")
        return None

    @staticmethod
    def _done_wrapper(
        wrapper: object, chain: r.GatingChain
    ) -> tuple[object, Relation] | None:
        """The clause whose "if you do" / "when you do" reaches the
        instruction: its own wrapper's, else the nearest it continues."""
        for w in chain.wrappers or ((wrapper,) if wrapper is not None else ()):
            found = _done_part(getattr(w, "condition", None))
            if found is not None:
                relation: Relation = (
                    "otherwise_of" if id(w) in chain.otherwise_of else found[0]
                )
                return w, relation
        return None

    def _resolving_payment(
        self, key: TermsKey, node: object, wrapper: object, root: object
    ) -> TermsKey | None:
        """What an instruction gives up as it resolves (CR 118.12: "The action
        [do something] is a cost, paid when the spell or ability resolves"): a
        ``PayCost``'s cost, or an action a later "if you do" asks about; only
        where the controller is the one who pays it (another player's payment
        gives up nothing of theirs: "defending player sacrifices a creature of
        their choice. If they do" — Gisa's Favorite Shovel)."""
        surface: Surface = (
            "optional" if getattr(wrapper, "optional", None) is True else "mandatory"
        )
        if not self._paid_by_you(root, node):
            return None
        if tag_of(node) == "PayCost":
            first: TermsKey | None = None
            for pkey, _reason in self._cost(
                getattr(node, "cost", None),
                self._sub(key, "cost"),
                "resolution",
                surface,
            ):
                first = first or pkey
            return first
        if tag_of(node) in COST_WHAT and self._asked_about(wrapper):
            return key if not self._payment(key, node, "resolution", surface) else None
        return None

    @staticmethod
    def _paid_by_you(root: object, node: object) -> bool:
        """Whether the controller performs a resolving action: its wrapper
        names no other actor (``reads.effect_owner_player_scope``), a payment
        names no other payer, and what it gives up is the controller's own
        (CR 701.21a: a player sacrifices only a permanent they control)."""
        if r.effect_owner_player_scope(root, node) not in r.YOUR_ACTORS:
            return False
        if tag_of(node) == "PayCost":
            return tag_of(getattr(node, "payer", None)) in (None, "Controller", "You")
        target = getattr(node, "target", None)
        if tag_of(target) in (None, "SelfRef", "Controller"):
            return True
        return r.filter_controller(target) in ("You", None)

    @staticmethod
    def _asked_about(wrapper: object) -> bool:
        """Whether a later clause of ``wrapper``'s sentence asks "if you do" /
        "when you do" about it."""
        sub = getattr(wrapper, "sub_ability", None)
        while isinstance(sub, TypedMirrorNode):
            if _done_part(getattr(sub, "condition", None)) is not None:
                return True
            if r.starts_sentence(sub):
                return False
            sub = getattr(sub, "sub_ability", None)
        return False

    def _conditions(
        self,
        ctx: _Ctx,
        node: TypedMirrorNode,
        wrapper: object,
        chain: r.GatingChain,
    ) -> tuple[list[Condition], list[str], list[Choice], list[object]]:
        """Every condition that reaches ``node`` where the text puts it, each
        with which shared reading reaches it."""
        root = ctx.root
        counted = self.counted
        written = {
            id(cond)
            for _s, cond, _h in r._gating_reads(  # noqa: SLF001
                root,
                node,
                as_written=True,
                otherwise=True,
                chosen_zones=counted["chosen_zones"],
                met_scopes=counted["met_scopes"],
            )
        }
        default = {
            id(cond)
            for _s, cond, _h in r._gating_reads(  # noqa: SLF001
                root, node, as_written=False, otherwise=True
            )
        }
        head = getattr(root, "execute", None)
        holders: list[tuple[object, Placed]] = []
        if wrapper is not None:
            holders.append((wrapper, "clause"))
        for w in chain.wrappers[1:]:
            holders.append(
                (w, "otherwise_of" if id(w) in chain.otherwise_of else "carried")
            )
        if isinstance(head, TypedMirrorNode):
            holders.append((head, "first_clause"))
        elif ctx.kind not in _TRIGGER_KINDS | {"replacement", "static"}:
            holders.append((root, "first_clause"))
        out: list[Condition] = []
        unplaced: list[str] = []
        choices: list[Choice] = []
        won: list[object] = []
        seen: set[int] = set()
        for holder, placed in holders:
            if id(holder) in seen:
                continue
            seen.add(id(holder))
            cond = getattr(holder, "condition", MISSING)
            if r._present(cond) and not _is_not_terms(cond):  # noqa: SLF001
                ids = {id(cond)}
                read_by: ReadBy = (
                    "both"
                    if ids & written and ids & default
                    else "as_written"
                    if ids & written
                    else "default"
                    if ids & default
                    else "neither"
                )
                got, more = self._condition(
                    root,
                    holder,
                    cond,
                    placed,
                    read_by,
                    subject=node,
                    flipped=placed == "otherwise_of",
                )
                out.extend(got)
                unplaced.extend(more)
                if _is_mode_as_entered(cond):
                    choices.append(Choice("mode_as_entered", "you"))
                if _won(cond):
                    won.append(cond)
            if placed not in ("clause", "carried", "otherwise_of"):
                continue  # a scope reaches only its own sentence
            scope = r._scope_condition(holder)  # noqa: SLF001
            if scope is not None:
                settled: Settled = (
                    "always" if id(scope) in counted["met_scopes"] else "open"
                )
                out.append(
                    Condition(
                        "your_board",
                        "ControlsCount",
                        "game",
                        "scope",
                        settled,
                        "as_written" if id(scope) in written else "neither",
                    )
                )
        return out, unplaced, choices, won

    def _condition(
        self,
        root: object,
        holder: object,
        cond: object,
        placed: Placed,
        read_by: ReadBy,
        *,
        subject: object = None,
        flipped: bool = False,
    ) -> tuple[list[Condition], list[str]]:
        """One condition as :class:`Condition` rows, with what the record
        cannot place. An "if you do" is the instruction's :class:`After`, a
        mode chosen as it entered a :class:`Choice`, "if you win" an
        :class:`Outcome`; none of them a row."""
        guessed = _guessed(cond)
        if guessed:
            return [], [guessed]
        tag = tag_of(cond)
        if tag != "And" and (
            _done_part(cond) is not None or _is_mode_as_entered(cond) or _won(cond)
        ):
            return [], []
        parts = [cond]
        if tag == "And":
            parts = [
                p
                for p in r.list_field(cond, "conditions")
                if _done_part(p) is None and not _is_mode_as_entered(p) and not _won(p)
            ]
        out: list[Condition] = []
        unplaced: list[str] = []
        effect = subject if subject is not None else getattr(holder, "effect", None)
        head = getattr(root, "execute", None)
        for part in parts:
            asks, more = _asks(part)
            unplaced.extend(more)
            if asks is None:
                continue
            settled: Settled = "open"
            if (holder is root or holder is head) and r.is_zone_fact(root, part):
                settled = "always"
            else:
                held = r.cast_held(root, part, self.zones)
                if held is not None and flipped:
                    held = not held
                settled = (
                    "always" if held is True else "never" if held is False else "open"
                )
            whose: Whose = "yours" if r.condition_owned(root, effect, part) else "game"
            out.append(
                Condition(
                    cast("Asks", asks),
                    condition_leaf(part),
                    whose,
                    placed,
                    settled,
                    read_by,
                )
            )
        return out, unplaced

    def _after(self, ctx: _Ctx, found: tuple[object, Relation]) -> After:
        """What an "if you do" waits on."""
        root = ctx.root
        wrapper, relation = found
        option = r._choice_before(root, wrapper)  # noqa: SLF001
        waits: WaitsOn = "free_option"
        if option is None:
            option, waits = self._referent(root, wrapper)
        okey = self.index.get(id(option)) if option is not None else None
        payment = None
        if (
            okey is not None
            and option is not None
            and waits
            in (
                "free_option",
                "mandatory",
            )
        ):
            owner = r._find_owner_wrapper(root, option)  # noqa: SLF001
            pkey = self._resolving_payment(okey, option, owner, root)
            payment = self.payments.get(pkey) if pkey is not None else None
        if payment is not None and waits == "free_option":
            # "you may pay …" (a ``PayCost``), or an action that gives
            # something up ("you may sacrifice a land")
            waits = "payment" if tag_of(option) == "PayCost" else "action"
        if (
            relation == "did_not"
            and waits in ("free_option", "action")
            and not r.free_decline(root, wrapper)
        ):
            # an option another player has on their own turns ("that player
            # may sacrifice a creature. If that player doesn't" on each
            # player's upkeep — Pillar Tombs of Aku): ``reads.free_decline``
            waits = "another_option"
            payment = None
        what = (payment.what,) if payment is not None else ()
        supply = (payment.supply,) if payment is not None else ()
        return After(okey, relation, waits, what, supply)

    @staticmethod
    def _referent(root: object, owner: object) -> tuple[object | None, WaitsOn]:
        """The instruction an "if you do" that asks about no free option of
        yours refers to, and what it is: the last optional instruction before
        it in the clause chain (another player's, or under a condition of its
        own), else the instruction before it (mandatory)."""
        chain: list[TypedMirrorNode] = []
        w = getattr(root, "execute", None) or root
        while isinstance(w, TypedMirrorNode) and w is not owner:
            chain.append(w)
            w = getattr(w, "sub_ability", None)
        if w is not owner or not chain:
            return None, "unknown"
        for before in reversed(chain):
            cond = getattr(before, "condition", MISSING)
            if getattr(before, "optional", None) is not True:
                if r._present(cond) and _done_part(cond) is None:  # noqa: SLF001
                    return getattr(before, "effect", None), "conditional_option"
                continue
            if r._present(cond):  # noqa: SLF001
                return getattr(before, "effect", None), "conditional_option"
            return getattr(before, "effect", None), "another_option"
        return getattr(chain[-1], "effect", None), "mandatory"

    def _outcomes(self, root: object, node: object) -> Iterator[Outcome]:
        """The exclusive outcomes the shared walk puts ``node`` in
        (``reads.effect_arms``), held for the counted cast."""
        for arm in r.effect_arms(root).get(id(node), ()):
            held = arm.held
            if arm.kind in ("instead", "otherwise"):
                held = r.cast_held(
                    root, getattr(arm.group, "condition", None), self.zones
                )
            voters: Voters = ""
            tie_rule: TieRule = ""
            tie_arm: str | None = None
            if arm.kind in ("vote", "labels"):
                voters = _VOTERS.get(
                    tag_of(getattr(arm.group, "voter_scope", None)) or "", ""
                )
                tally = getattr(arm.group, "tally_mode", None)
                tie = getattr(getattr(tally, "data", None), "inner", None)
                tie_rule = "none"
                if tag_of(tie) == "AllTied":
                    tie_rule = "each_tied"
                elif tag_of(tie) == "Breaker":
                    tie_rule = "arm"
                    index = getattr(tie, "data", None)
                    tie_arm = str(index) if isinstance(index, int) else None
            yield Outcome(
                self.index.get(id(arm.group)),
                cast("OutcomeKind", arm.kind),
                arm.arm,
                arm.arms,
                arm.share,
                arm.times,
                arm.own,
                held,
                voters,
                tie_rule,
                tie_arm,
                _SETTLED_BY.get(arm.kind, "condition"),
            )

    def _modes(self, ctx: _Ctx, node: object, unit: AbilityUnit) -> Iterator[Choice]:
        """The free choices an instruction sits in: a modal spell's mode (phase
        types each as a spell unit, CR 700.2), a mode of a modal ability or
        trigger, an "X or Y" branch."""
        tree = self.tree
        spells = [u for u in tree.units if u.origin == "ability" and u.kind == "Spell"]
        if (
            ctx.root is unit.node
            and unit in spells
            and len(spells) > 1
            and len(tree.card_modal_mode_descriptions) == len(spells)
        ):
            yield Choice("spell_mode", "you")
        found = self._branch_choices(ctx).get(id(node))
        if found is not None:
            yield found

    def _branch_choices(self, ctx: _Ctx) -> dict[int, Choice]:
        """Each node under a chosen mode or an "or" branch of the root, with
        the choice: one walk a root."""
        root = ctx.root
        cached = self.branch_cache.get(id(root))
        if cached is not None:
            return cached
        out: dict[int, Choice] = {}

        def mark(sub: object, choice: Choice) -> None:
            for n in r.iter_typed_nodes(sub):
                out.setdefault(id(n), choice)

        for n in r.iter_typed_nodes(root):
            modal = getattr(n, "modal", None)
            modes = r.list_field(n, "mode_abilities")
            if isinstance(modal, TypedMirrorNode) and modes:
                if tag_of(getattr(modal, "selection", None)) == "Random":
                    continue  # chance, an outcome
                chooser_tag = tag_of(getattr(modal, "chooser", None)) or ""
                chooser: Chooser = (
                    "you" if chooser_tag in ("", "Controller") else "another"
                )
                kind: ChoiceKind = (
                    "trigger_mode"
                    if ctx.kind in _TRIGGER_KINDS
                    else "spell_mode"
                    if ctx.kind == "Spell"
                    else "ability_mode"
                )
                for m in modes:
                    mark(m, Choice(kind, chooser))
            if tag_of(n) == "ChooseOneOf":
                chooser_tag = tag_of(getattr(n, "chooser", None)) or ""
                chooser = (
                    "you"
                    if chooser_tag in ("", "Controller")
                    else "random"
                    if chooser_tag == "Random"
                    else "another"
                )
                for b in r.list_field(n, "branches"):
                    mark(b, Choice("or_branch", chooser))
        self.branch_cache[id(root)] = out
        return out

    # ── the card and its keywords ──
    def _card(self) -> None:
        """The card's own cast: what casting it gives up and what it asks."""
        tree = self.tree
        conditions: list[Condition] = []
        unplaced: list[str] = []
        sources: tuple[tuple[Placed, tuple[object, ...]], ...] = (
            ("cast_restriction", tree.card_cast_conditions),
            ("alt_cost", tree.card_alt_cost_conditions),
            ("modal", tree.card_modal_conditions),
            ("flash", tuple(c for c in tree.card_flash_options if c is not None)),
        )
        for placed, conds in sources:
            for cond in conds:
                asks, more = _asks(cond)
                unplaced.extend(more)
                if asks is not None:
                    conditions.append(
                        Condition(
                            cast("Asks", asks),
                            condition_leaf(cond),
                            "game",
                            placed,
                            "open",
                            "neither",
                        )
                    )
        self.records[card_key(tree)] = Terms(
            role="card",
            ability=None,
            gives_up=tuple(
                k
                for k, p in self.payments.items()
                if k.path[:1] == ("costs",) and p.when == "cast"
            ),
            conditions=tuple(conditions),
            unplaced=tuple(dict.fromkeys(unplaced)),
        )

    def _keywords(self) -> None:
        """A record per keyword the links read by name (:data:`KEYWORD_TERMS`),
        and per rule they carry with no node (:data:`RULE_RECORDS`)."""
        tree = self.tree
        named = [
            *tree.card_keywords,
            # a keyword the card hands spells you cast (Anhelo's casualty)
            *(r.cast_with_keyword_name(u.node) for u in tree.iter_units("static")),
            # a devour phase could not parse, read by the recovery stage
            *(
                "Devour"
                for c in tree.iter_concepts()
                if c.concept == "devour" and tag_of(c.node) == "Unimplemented"
            ),
        ]
        for keyword in dict.fromkeys(k for k in named if isinstance(k, str)):
            row = KEYWORD_TERMS.get(keyword)
            if row is None:
                continue
            _rule, how, what, when, surface = row
            gives_up: tuple[TermsKey, ...] = ()
            if what:
                pkey = TermsKey(tree.name, "keyword", -1, (keyword, "payment"))
                self.payments.setdefault(
                    pkey,
                    Payment(what, when, _keyword_supply(what), None, surface, keyword),
                )
                gives_up = (pkey,)
            decides: tuple[Decider, ...] = ()
            if how:
                arm: DecidedArm = "declined" if how == "unless" else "taken"
                decides = (_dec("you", cast("How", how), arm, "keyword"),)
            self.records[keyword_key(tree, keyword)] = Terms(
                role="keyword", ability=None, decides=decides, gives_up=gives_up
            )
        if tree.is_type("Creature") and "Saga" in tree.card_subtypes:
            self.records[rule_key(tree, "Saga")] = Terms(role="keyword", ability=None)


def _build(tree: ConceptTree) -> TreeTerms:
    return _Builder(tree).build()
