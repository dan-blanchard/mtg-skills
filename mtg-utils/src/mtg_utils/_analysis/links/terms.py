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

Slice 2: the card-draw links (``links.draws``) read their condition, option,
decider, resolving-cost and exclusive-outcome facts off the record (the views
at the end of this module, the design's §4.3), with every place their reading
departs from it kept by name in ``links.legacy``; no other link module, number
or lane reads it, and no link fact moved. Its records are keyed by POSITION
(:class:`TermsKey`: the face, the unit's origin and index, and the field path
from the unit's node), never by ``id()``, and live in a memo on the tree only
(``reads.memo_on``, an ``_xw_`` attribute no store persists).

The builder reads the parse through the shared reads in
``_card_ir/crosswalk/reads.py`` as they are (the gating chain, the condition
reads, the exclusive arms, the choice before an "if you do", the player an
instruction names), and the count-once whitelist of ``links.supplies`` for
whether a cost's supply is measured. It reads
no oracle text and types in no number. A value it does not know goes to
``unplaced``, never dropped. It decides no card ruling: where the parse admits
two readings, both facts are recorded.
"""

from __future__ import annotations

import dataclasses
import functools
from collections.abc import Collection, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal, NamedTuple, cast

from mtg_utils._analysis.links import supplies
from mtg_utils._analysis.links.outcomes import LINE
from mtg_utils._card_ir.crosswalk import reads as r
from mtg_utils._card_ir.crosswalk.boosts import OBJECT_FILTER_TAGS, named_object
from mtg_utils._card_ir.crosswalk.core import (
    AbilityUnit,
    ConceptTree,
    walk_effect_chain,
    watches_your_casts,
)
from mtg_utils._card_ir.crosswalk.reads import (
    MISSING,
    TARGETED_PLAYERS,
    TypedMirrorNode,
    sacrifice_actor,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import MirrorVariant
from mtg_utils._card_ir.paid_costs import MODES, picks_of, split_id

# ── the vocabulary ─────────────────────────────────────────────────────────────

#: Who decides, as the shared read of the player an instruction names says
#: (``reads.instruction_player``, :data:`_SIDE_WHO`): you; another player;
#: each player in turn (a player's own turn or step: you on yours); any
#: player who chooses to ("any player may"); the controller of an object the
#: ability names; a player the controller picks (a target player, who may be
#: the controller); a player the shared read names no side for (either
#: player: the read's ``"any"``, such as the tags of
#: :data:`UNSIDED_PLAYERS`), or an option more than one of these players
#: decides.
Who = Literal[
    "you",
    "another",
    "each_player",
    "any_player",
    "target_controller",
    "chosen_player",
    "either_player",
]
#: The deciders who may be the controller or another player, by the use: each
#: player in turn, either player, a player the controller picks, the
#: controller of an object the ability names (ADR-0070's amendment "the table
#: step, B1: a decider who may be the controller"). ``any_player`` is not one:
#: any player may take the option, an opponent always can (another player's
#: decision on every share).
MAY_BE_YOU: frozenset[Who] = frozenset(
    {"each_player", "either_player", "chosen_player", "target_controller"}
)
#: The player a link is counted for (the B1 design's "share"): the controller
#: of the card, or another player. A view given a share reads each aligned
#: decider who may be the controller (:attr:`Decider.aligned`) as that
#: player (:func:`resolved`); with none, the record is read literally.
Share = Literal["you", "another"]
#: How a decider decides: an option ("may"), a payment that stops it
#: ("unless"), the split of a pile, or a choice made as the ability resolves
#: that decides whether the instruction happens ("chooses": the label that
#: gates it, "target opponent chooses self or others. If that player chooses
#: self, ..." — Feed the Machine; the permanents of theirs it reaches, "Target
#: opponent chooses any number of creatures they control. (...) destroy each
#: of the chosen creatures that didn't attack this turn." — Oracle en-Vec).
How = Literal["may", "unless", "splits_pile", "chooses"]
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
    "up_to",
    # a label chosen in the ability, the condition on it gating the
    # instruction (:meth:`_Builder._label_choice`)
    "label",
    # the permanents another player picked earlier in the ability, which a
    # clause phase left unparsed reaches (``reads.picked_by_an_opponent``)
    "picked",
    # an instruction repeated for each player who took an option an earlier
    # instruction offered them ("For each opponent who does, you create a
    # Treasure token." — Tempting Contract: ``reads.counted_takers``)
    "counted",
]
What = Literal[
    "mana",
    "tap_self",
    "loyalty",
    "the_card",
    "plain_creature",
    "land",
    "named_sacrifice",
    "event_object",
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
#: A payment's standing for the count-once whitelist: measured (the board
#: measures its supply), unmeasured (the whitelist's reading of the cost
#: leaf finds a cost it does not price), or unread (a keyword's own payment,
#: for which phase writes no cost leaf, so the record cannot say: what it
#: gives up by its rule is in :data:`UNREAD_KEYWORD_PAYMENTS`).
Supply = Literal["measured", "unmeasured", "unread"]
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
    # a target only some games hold, chosen by an instruction of the ability
    # (CR 603.3d: an ability with no legal target is removed from the stack)
    "target",
    # what the delayed trigger the instruction is in waits for (:data:`DIES_LATER`)
    "delayed",
]
Settled = Literal["always", "never", "open"]
Relation = Literal["did", "did_not", "when_did", "otherwise_of"]
#: What an "if you do" waits on (:class:`After`): an option (``free_option``:
#: nothing of yours given up is recorded for it; ``payment`` / ``action``: a
#: "pay" instruction or an action of yours that gives something up), a
#: mandatory instruction, an option under a condition of its own, or none
#: found. Whose option it is is :attr:`After.decider`.
WaitsOn = Literal[
    "free_option",
    "payment",
    "action",
    "mandatory",
    "conditional_option",
    "unknown",
]
OutcomeKind = Literal[
    "die", "flip", "vote", "labels", "random", "instead", "otherwise", "if_not", "won"
]
SettledBy = Literal["chance", "condition", "decider", "vote"]
Voters = Literal["each_player", "opponents", "controller", ""]
TieRule = Literal["none", "each_tied", "arm", ""]
#: A free choice's kind; ``label``: a label chosen in the ability itself by
#: another player (:meth:`_Builder._label_choice`), their decision.
ChoiceKind = Literal[
    "spell_mode",
    "trigger_mode",
    "ability_mode",
    "or_branch",
    "mode_as_entered",
    "pile",
    "label",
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
    """Who may decline the instruction, or decide whether it happens.
    ``aligned``, for a decider who may be the controller (:data:`MAY_BE_YOU`)
    or another player's "may" on an INSTRUCTION's record (``None`` for any
    other decider, and on an ability's own record, which no link reads: 42 of
    them hold such a decider unaligned): whether the deciding player is the
    instruction's own player, the one it acts on or for
    (:meth:`_Builder._aligned`; for another player's "may", the player it acts
    for, :meth:`_Builder._acts_for`): "Each player may search their library"
    (Weird Harvest) is; "Counter target spell unless its controller pays {X}.
    Scry 2." (Condescend: the scry is yours, whoever pays) is not; "defending
    player may draw a card" (Harbor Guardian) is, "defending player may have
    you draw a card" (Shakedown Heavy) is not."""

    who: Who
    how: How
    arm: DecidedArm
    carried: bool
    written: Written
    aligned: bool | None = None


@dataclass(frozen=True)
class Payment:
    """One thing given up: a cost leaf, a resolving option's action, a
    keyword's cost. ``supply`` is the count-once whitelist's own standing
    (``supplies.cost_blockers`` empty: measured); a keyword's own payment,
    with no leaf for the whitelist to read, is unread."""

    what: What
    when: When
    supply: Supply
    count: int | None
    surface: Surface
    leaf: str
    #: The supply the count-once whitelist caps the uses by (one of
    #: ``supplies.SUPPLIES``, from ``supplies.cost_spend``), else "".
    pool: str = ""
    #: For the card's own counters, how many uses the counters it enters with
    #: pay for (``supplies.counted_counter_uses``: ``-1`` an X, a count the
    #: board carries by its key), else ``None``.
    uses: int | str | None = None


#: A link fact that reads a condition's words as what it is
#: (:attr:`Condition.read_as`): ``x_needed``, the X the caster pays ("If X is
#: 5 or more, destroy all other creatures." — Martial Coup:
#: ``reads.x_paid_needed``, ``DeathLink.x_needed``); ``narrowed``, what the
#: target has to be ("Destroy target permanent if it's red." — Hydroblast:
#: ``reads.target_check``, ``DeathLink.narrowed``); ``delay``, the turns the
#: card's own step trigger takes to put the counters a threshold asks for
#: ("Then if it has eight or more night counters on it" — Replicating Ring:
#: ``reads.own_counter_delay``, ``ManaLink.delay``); ``creature``, a
#: condition every creature the target can be meets, read for a link that
#: names a creature ("Destroy target nonland permanent if it's a creature or
#: if {G}{W} was spent to cast this spell." — Mythos of Nethroi:
#: ``reads.met_by_a_creature``, ``DeathLink.creature``); ``amount``, an
#: "instead" that changes only how much its one typed instruction does, a
#: removal link reading no size from that amount ("If that creature has
#: flying, it deals twice that much damage to itself instead." — Cut
#: Propulsion: ``reads.instead_sizes_alone``).
ReadAs = Literal["", "x_needed", "narrowed", "delay", "creature", "amount"]


@dataclass(frozen=True)
class Condition:
    """A state the game must satisfy for the instruction to happen.
    ``read_as`` names the link fact that reads the same words as what they
    are (:data:`ReadAs`; ``""`` for none): the text's one owner (the table
    step's B7), so a link that carries that fact does not also read the
    condition (:func:`carried`); a link that carries no such fact reads it as
    a condition."""

    asks: Asks
    leaf: str
    whose: Whose
    placed: Placed
    settled: Settled
    read_as: ReadAs = ""


@dataclass(frozen=True)
class After:
    """What an "if you do" / "if you don't" / "when you do" waits on: the
    instruction it asks about (``on``, ``None`` when the chain names none),
    what that instruction is (an option; a payment of ``what`` from
    ``supply``, by a "pay" instruction or by an action that gives it up; a
    mandatory instruction; an option under a condition of its own) and who
    decides the option (``decider``, :class:`Decider`'s ``who``: ``you``;
    ``another``; ``each_player`` — "that player may draw" on each player's
    turn, you on yours (Peace in Our Time); ``chosen_player``, ``any_player``
    …; ``None`` for no option: a mandatory instruction, an option under a
    condition of its own, none found). Only an option of yours gives up
    something of yours (``what`` and ``supply``)."""

    on: TermsKey | None
    relation: Relation
    waits_on: WaitsOn
    what: tuple[str, ...]
    supply: tuple[str, ...]
    decider: Who | None = None
    #: For a decider who may be the controller (:data:`MAY_BE_YOU`), whether
    #: the instruction holding the wait acts on or for that player ("If the
    #: player does, they draw a card" — Curse of Chaos) or not ("If that
    #: player doesn't, they lose 5 life and you sacrifice this enchantment"
    #: — Pillar Tombs of Aku's own sacrifice); ``None`` otherwise.
    aligned: bool | None = None
    #: Whether the wait is the one of the clause that creates the delayed
    #: triggered ability the instruction is in, reaching into its body ("If
    #: the player does, they draw a card at the beginning of the next end
    #: step" — Horn of Plenty; CR 603.7a), not one of its own clause chain.
    delayed: bool = False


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
    #: The group's outcomes the text gives that no instruction sits in, so
    #: the record holds no outcome for them (a coin flip's: an outcome phase
    #: types that the walk skips as the card's own drawback, or one a clause
    #: parked as "Otherwise" gives: ``reads.flip_outcomes_missing``); ``()``
    #: where the record holds every one.
    missing: tuple[str, ...] = ()
    #: The filter an "instead" asks its target to match ("If that creature has a
    #: +1/+1 counter on it, … instead" — Bring Low), else ``None``.
    asks: object = field(default=None, compare=False, repr=False)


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


def _unplaced_held(cond: object, placed: Placed, *, unplaced: bool) -> list[Condition]:
    """An ability's own condition the record cannot place (``unplaced``: it
    has a leaf of :data:`UNPLACED_CONDITIONS`), held as a condition it does not read
    (asks ``unread``) on the ability and so on each of its instructions, as a
    condition it places is carried: "If damage would be dealt to Outfitted
    Jouster while it's equipped, prevent that damage. When damage is prevented
    this way, sacrifice an Equipment attached to Outfitted Jouster." (phase's
    replacement under ``OnlyIfStatic``: CR 615.1a, a prevention effect, and
    its reflexive sacrifice happens only while that holds). Kept in
    ``unplaced`` too: what it asks is not read."""
    if not unplaced:
        return []
    return [Condition("unread", condition_leaf(cond), "game", placed, "open")]


def _label_deciders(choices: list[Choice]) -> list[Decider]:
    """The decision of another player who chose a label gating the instruction
    (:meth:`_Builder._label_choice`): whether it happens is theirs."""
    if any(c.kind == "label" for c in choices):
        return [_dec("another", "chooses", "taken", "label")]
    return []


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
            # the creature its controller chose as their Ring-bearer as the
            # Ring tempted them (CR 701.54a), in the trigger's event
            "ChoseRingBearer",
            "ChoseOtherRingBearer",
            # whose instruction puts the counters the replaced event would put:
            # "If a modular triggered ability would put (...)" (Zabaz)
            "PlacementByTaggedAbility",
            # "if it isn't being declared as an attacker" (Rhoda, Geist Avenger)
            "TappedByAttackDeclaration",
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
            "SourceBlockedThisCombat",
            "SourceIsColor",
            "SourceIsEnchanted",
            "SourceIsEquipped",
            "SourceIsFaceUp",
            "SourceIsHarnessed",
            "SourceIsMonstrous",
            "SourceIsPaired",
            "SourceIsSolved",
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
            # "if you're the defending player" (Kazuul; CR 508.5: the player the
            # creature is attacking): what an opponent's attack is aimed at
            "IsDefendingPlayer",
        ),
        "opponents",
    ),
    **dict.fromkeys(
        (
            "DuringYourTurn",
            "DuringOpponentsTurn",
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
#: (:class:`Choice` ``mode_as_entered``), never a condition. The choice of a
#: Ring-bearer is not one: CR 701.54a, "Each time the Ring tempts you, choose
#: a creature you control. That creature becomes your Ring-bearer", a choice
#: made as the Ring tempts, which an intervening "if" asks about ("Whenever
#: the Ring tempts you, if you chose a creature other than Galadriel as your
#: Ring-bearer, scry 3." — Galadriel of Lothlórien: a condition, CR 603.4)
#: and which "Whenever you choose a creature as your Ring-bearer" watches as
#: its event (Call of the Ring: :data:`TRIGGER_EVENT_CONDITIONS`).
MODE_AS_ENTERED: frozenset[str] = frozenset({"ChosenLabelIs"})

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

#: The one delayed "when" that is a condition too: "When that creature dies this turn,
#: create a 2/2" (CR 603.7a: the creature the ability named), which a use that has set
#: the trigger up can miss, where the next end step comes each time. The number reads
#: it as any condition nobody counts (``Board.conditional``).
DIES_LATER = "the named creature dies"

#: The tags phase writes on a trigger's own ``condition`` that describe its
#: EVENT, not a state the instruction is subject to: no intervening "if" (CR
#: 603.4: the intervening "if" rule "only applies to an 'if' that immediately
#: follows a trigger condition") and no terms, by tag, each with why and a
#: card. Anywhere else these tags are read by :data:`CONDITION_GROUPS`. A
#: station tier phase writes in the same ``EventTime`` is a state, not the
#: event (:func:`_station_tier`), and so is a solved Case (:func:`_of_its_line`).
TRIGGER_EVENT_CONDITIONS: Mapping[str, str] = {
    "EventTime": (
        "phase's mark of a condition checked only as the event happens, part"
        " of the trigger condition: a 'while' or 'during' of the event"
        " ('Whenever you attack while creatures you control have total power"
        " 8 or greater' — Kirk, Commanding Officer; 'When this creature"
        " enters during the declare attackers step' — Portal Mage), an"
        " event's count ('Whenever you attack with three or more creatures'"
        " — Armasaur Guide), a state trigger's state (CR 603.8: 'When you"
        " control no Swamps, sacrifice this creature' — Bog Serpent; Dark"
        " Depths)"
    ),
    "MinCoAttackers": (
        "the other attackers of an attack trigger: battalion's 'Whenever this"
        " creature and at least two other creatures attack' — Boros"
        " Strike-Captain; its Not, 'attacks alone'"
    ),
    "ExceptFirstDrawInDrawStep": (
        "which draws a draw trigger watches: 'Whenever an opponent draws a"
        " card except the first one they draw in each of their draw steps' —"
        " Orcish Bowmasters"
    ),
    "ChoseRingBearer": (
        "the choice a trigger on the Ring's tempting watches: 'Whenever you"
        " choose a creature as your Ring-bearer' — Call of the Ring, which"
        " phase writes as the Ring tempting you (CR 701.54a: 'Each time the"
        " Ring tempts you, choose a creature you control') with this"
        " condition, not an 'if' after it"
    ),
}

#: The counter a station tier counts (CR 722.2a: "'{N+}[abilities]' means 'As
#: long as this permanent has N or more charge counters on it, it has
#: [abilities].'"), on a card with station (CR 702.184a).
STATION_COUNTER = "charge"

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
    "CoinFlipCount": "random_or_revealed",
    "DieResultCount": "random_or_revealed",
    **dict.fromkeys(
        (
            "CostXPaid",
            "ManaSpentToCast",
            "ManaSymbolsInManaCost",
            "KickerCount",
            "AdditionalCostPaymentCountFor",
            "ConvokedCreatureCount",
            "DevouredCount",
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
            "UnlockedDoorCount",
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
            # "the Ring has tempted you two or more times this game" (Frodo)
            "RingTemptCount",
        ),
        "your_resources",
    ),
    **dict.fromkeys(
        (
            "AttackedThisTurn",
            "SpellsCast",
            "SpellsCastThisGame",
            "LifeGained",
            "EnergyPaidOrLostThisTurn",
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
            "AbilitiesActivatedThisTurn",
            "TokensCreatedThisTurn",
            "LandsPlayedThisTurn",
            "CardsCycled",
            "PlayerActionsThisTurn",
            "BendTypesThisTurn",
            "EnteredThisTurn",
            "SpellsCastBeforeTriggeringSpell",
            "CommanderCastFromCommandZoneCount",
            # "each creature that crewed it this turn" (Luxurious Locomotive)
            "CrewHistoryCount",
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
            # a corrupted spell's "its controller has three or more poison counters"
            "SinglePlayerCounter",
            "EventContextAmount",
            # "that much" of a prevention: the damage it prevents (CR 615.5)
            "PreventionDamageAmount",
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
            "InstructionResultAmount",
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

#: The filter properties that ask what happened to an object this turn
#: (phase's property tags: "target creature token that entered the
#: battlefield this turn" — Octomancer's ``EnteredThisTurn``), the
#: ``action_this_turn`` kind on a target's filter.
THIS_TURN_PROPERTIES: frozenset[str] = frozenset(
    {
        "AttackedOrBlockedThisTurn",
        "AttackedThisTurn",
        "BlockedThisTurn",
        "CastThisTurn",
        "CountersPutOnThisTurn",
        "CrewedThisTurn",
        "DealtDamageThisTurn",
        "EnteredThisTurn",
        "FoughtThisTurn",
        "WasDealtDamageThisTurn",
        "ZoneChangedThisTurn",
    }
)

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

#: The condition leaves of an activation restriction that name only WHEN its
#: controller may use the ability: a step, a phase, whose turn (Desert's
#: "Activate only during the end of combat step", Lavinia, Foil to
#: Conspiracy's "Activate only during an opponent's turn", Ghost Town's
#: "Activate only if it's not your turn"). The owner's ruling of 2026-12-04:
#: "An activation restriction on a state is a condition in every number; one
#: on timing is none (...) Desert's "Activate only during the end of combat
#: step" is its controller choosing when, and takes none." The record holds
#: no such restriction (:func:`restriction_parts`); the count-once whitelist
#: reads it as once a turn (``deaths._restriction_blockers``).
TIMING_RESTRICTIONS: frozenset[str] = frozenset(
    {
        "IsOpponentsTurn",
        "IsYourTurn",
        "DuringYourTurn",
        "DuringPlayersTurn",
        "CurrentPhaseIs",
        "FirstCombatPhaseOfTurn",
        "FirstEndStepOfTurn",
        "DuringUntapStep",
    }
)

#: The activation conditions that hold only in a turn the card attacks, which
#: the numbers price at the board's attack rate (``deaths.ability_cost``'s
#: ``attacked``): boast's "Activate only if this creature attacked this turn"
#: (CR 702.142a: ""Boast — [Cost]: [Effect]" means "[Cost]: [Effect].
#: Activate only if this creature attacked this turn and only once each
#: turn.""), and "Activate only if this creature is attacking" (Ancient
#: Hellkite). Read once, by that price: the record holds such a restriction,
#: when it is the restriction's whole condition, as no condition.
ATTACK_RESTRICTIONS: frozenset[str] = frozenset(
    {"SourceAttackedThisTurn", "SourceIsAttacking"}
)


def _timing(cond: object) -> bool:
    """Whether every leaf of a condition is a timing
    (:data:`TIMING_RESTRICTIONS`), through ``Not`` / ``And`` / ``Or``."""
    leaves = list(condition_leaves(cond))
    return bool(leaves) and all(tag_of(x) in TIMING_RESTRICTIONS for x in leaves)


def restriction_condition(restriction: object) -> object:
    """The condition one activation restriction carries, where it is one
    (:data:`RESTRICTION_CONDITIONS`): a ``RequiresCondition``'s inner
    (``None`` for the empty marker phase leaves), or the restriction itself
    for a level, a counter threshold or "Solved"; ``MISSING`` for a timing
    or count limit, which is no condition (a use fact)."""
    tag = tag_of(restriction) or ""
    if tag not in RESTRICTION_CONDITIONS:
        return MISSING
    return (
        r.requires_condition_inner(restriction)
        if tag == "RequiresCondition"
        else restriction
    )


def restriction_on_own_zones(c: Condition) -> bool:
    """An activation restriction the record holds open on the zones the card
    is in: one the zones the ability works from do not settle
    (``reads.is_zone_fact`` settles one such zone and, since record fixes part
    two's fix 7, an "or" of them: "Activate only if Skyblade's Boon is on the
    battlefield or in your graveyard"). :func:`holds_restriction` leaves its
    count-once word."""
    return c.placed == "restriction" and c.asks == "zone_fact" and c.settled == "open"


def restriction_parts(inner: object) -> tuple[object, ...]:
    """The parts of an activation restriction's condition (``inner``: a
    ``RequiresCondition``'s, or the restriction itself for a level, a
    counter threshold or "Solved") the record holds as conditions placed
    ``restriction``: each part of an ``And`` (or the whole) that is not a
    timing (:func:`_timing`), and not the whole condition when that is an
    attack the numbers price (:data:`ATTACK_RESTRICTIONS`). Empty where the
    restriction is all timing or priced: it is no condition in any number."""
    if tag_of(inner) in ATTACK_RESTRICTIONS:
        return ()
    parts = r.list_field(inner, "conditions") if tag_of(inner) == "And" else [inner]
    return tuple(p for p in parts if not _timing(p))


def met_as_it_enters(tree: ConceptTree, cond: object) -> bool:
    """Whether an activation restriction's part asks for counters on the card
    itself that the card's own choice as it enters places: "Activate only if
    this creature has a +1/+1 counter on it" beside riot's "This creature
    enters with your choice of a +1/+1 counter or haste." (Skarrgan Hellkite;
    ``supplies.entering_counters`` with ``chosen``). A mode chosen as the card
    enters is a free choice (the owner's ruling of 2026-12-04; ``GLOSSARY.md``,
    "Free choice": "The number reads the outcome that is best for the thing
    it counts"): the restriction is met by that choice, no condition. Its
    shape: a ``QuantityComparison`` of ``CountersOn`` the ``Source``, at least
    (``GE``) or more than (``GT``) a fixed number, which the counters of that
    kind the choice places reach."""
    qty = getattr(getattr(cond, "lhs", None), "qty", None)
    comparator = getattr(cond, "comparator", None)
    if (
        tag_of(cond) != "QuantityComparison"
        or comparator not in ("GE", "GT")
        or tag_of(qty) != "CountersOn"
        or tag_of(getattr(qty, "scope", None)) != "Source"
    ):
        return False
    kind = getattr(qty, "counter_type", None)
    need = r.fixed_count(getattr(cond, "rhs", None), up_to=False)
    if not isinstance(kind, str) or need is None:
        return False
    placed = supplies.entering_counters(tree, kind, chosen=True)
    return placed is not None and placed > 0 and placed >= need + (comparator == "GT")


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

#: The instructions of :data:`COST_WHAT` whose ``target`` names the player who
#: performs them, not an object they act on (a discard, a payment of life or
#: energy, a mill).
PLAYER_ACTIONS: frozenset[str] = frozenset({"Discard", "PayLife", "PayEnergy", "Mill"})

#: The cost combinators ``reads.iter_cost_leaves`` opens into their leaves: a
#: ``Composite`` (each paid), a ``OneOf`` (one paid: its leaves' surface
#: ``one_of``).
COST_COMBINATORS: frozenset[str] = frozenset({"Composite", "OneOf"})

#: Why an "if you do" points at no instruction (``After.on`` ``None``): the
#: clause chain the "if you do" reads walk (``reads.choice_before``,
#: :meth:`_Builder._referent`: a chain's ``sub_ability`` links, from its
#: start) does not hold it, as an "otherwise" arm's does not ("You may
#: discard a card. If you do, draw a card. If a creature card was discarded
#: this way, draw two cards instead." — Lukka, Wayward Bonder's draw of one).
UNPLACED_AFTER = (
    "an 'if you do' whose instruction no clause chain reaches (an 'otherwise' arm's)"
)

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
    # 702.15b: "Damage dealt by a source with lifelink causes that source's
    # controller, or its owner if it has no controller, to gain that much
    # life" (the life links, ``links.life.KEYWORD_ROUTES``).
    "Lifelink": ("CR 702.15b", "", "", "resolution", "mandatory"),
    # 702.21a: "Whenever this permanent becomes the target of a spell or ability
    # an opponent controls, counter that spell or ability unless that player
    # pays [cost]" (the counter links, ``links.countering``): the targeting
    # player decides (:data:`KEYWORD_DECIDERS`).
    "Ward": ("CR 702.21a", "unless", "", "resolution", "mandatory"),
}

#: Who decides a keyword's option where it is not the card's controller (the
#: default ``you``): ward's "unless that player pays" is the player whose spell
#: or ability targets the permanent, an opponent (CR 702.21a, 118.12a).
KEYWORD_DECIDERS: Mapping[str, Who] = {"Ward": "another"}

#: The instructions phase types for a keyword's second ability that happens
#: only if the keyword's optional additional cost was paid, by the keyword
#: (:data:`KEYWORD_TERMS`): gift's delivery (CR 702.174b: "On a permanent, the
#: second ability represented by gift is 'When this permanent enters, if its
#: gift cost was paid, [effect].' On an instant or sorcery spell, the second
#: ability represented by gift is 'If this spell's gift cost was paid,
#: [effect].'"). The cost is the controller's own option (CR 702.174a: "As an
#: additional cost to cast this spell, you may choose an opponent."), so the
#: delivery's record holds that option and its payment, the keyword's, as the
#: keyword's own record does: an option of the controller's, no condition.
KEYWORD_DELIVERIES: Mapping[str, str] = {"GiftDelivery": "Gift"}

#: What each keyword whose payment phase writes no cost leaf for (a payment
#: :data:`Supply` "unread") gives up by its defining rule, quoted, so the
#: table step can price it: the supply and how many its rule names.
UNREAD_KEYWORD_PAYMENTS: Mapping[str, str] = {
    "Exploit": (
        "CR 702.110a: 'When this creature enters, you may sacrifice a"
        " creature.' A creature of yours, any creature, one"
    ),
    "Devour": (
        "CR 702.82a: 'As this object enters, you may sacrifice any number of"
        " creatures.' Creatures of yours, any creatures, as many as you choose"
    ),
    "Emerge": (
        "CR 702.119a: 'You may cast this spell by paying [cost] and"
        " sacrificing a creature rather than paying its mana cost.' A creature"
        " of yours, any creature, one (the [cost] is mana, read where phase"
        " writes the alternative cost)"
    ),
    "Blitz": (
        "CR 702.152a: 'You may cast this card by paying [cost] rather than"
        " its mana cost.' Mana, the blitz cost"
    ),
    "Casualty": (
        "CR 702.153a: 'As an additional cost to cast this spell, you may"
        " sacrifice a creature with power N or greater.' A creature of yours"
        " of that power, one (here a casualty a static hands your spells:"
        " Anhelo, the Painter)"
    ),
    "Offering": (
        "CR 702.48a: 'As an additional cost to cast this spell, you may"
        " sacrifice a [quality] permanent.' A permanent of yours of that"
        " quality, one"
    ),
    "Champion": (
        "CR 702.72a: 'When this permanent enters, sacrifice it unless you"
        " exile another [object] you control.' Another permanent of yours of"
        " that kind, one, exiled until this one leaves"
    ),
    "Gift": (
        "CR 702.174a: 'As an additional cost to cast this spell, you may"
        " choose an opponent.' Nothing of yours: the chosen opponent gets the"
        " gift (CR 702.174b)"
    ),
    "Exert": (
        "CR 701.43a: 'To exert a permanent, you choose to have it not untap"
        " during your next untap step.' The card's next untap"
    ),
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
    "linked_exile_role": "not terms: which of two linked abilities it is (CR 607.2a)",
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
    "pawprint_row": "not terms: which printed row the mode stands on",
    "printed_clause": "not terms: where its words stand on the card",
    "optional_targeting": "excluded: an optional target (change 6)",
    "origin": "not terms: a zone",
    "reads_chosen_group": "not terms: a group the chain names",
    "reads_instruction_card_type": "not terms: a card type the chain names",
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
            # which attack of the turn it watches (Aurelia: the first)
            "attack_declaration_ordinal",
            "attack_target_filter",
            "batched",
            # the first such zone change of each turn (Crawling Sensation)
            "zone_change_occurrence",
            "blocker_count",
            "clash_result",
            "coin_flip_result",
            "counter_filter",
            "damage_amount",
            "damage_kind",
            "damage_received_grouping",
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
            "play_origin_qualifier",
            "player_actions",
            "saga_chapter",
            "scry_bottom_count",
            "secondary",
            "spell_cast_origin",
            "tap_cause",  # OUR slot: what a tap pays for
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
            "prevention_application_scope",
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
#: A vote's tie, by its ``tally_mode`` tie tag -> ``Outcome.tie_rule``.
_TIES: Mapping[str, TieRule] = {"AllTied": "each_tied", "Breaker": "arm"}
#: A vote's voters, by its ``voter_scope`` tag -> ``Outcome.voters``.
_VOTERS: Mapping[str, Voters] = {
    "AllPlayers": "each_player",
    "EachOpponent": "opponents",
    "ControllerLabels": "controller",
}
#: Each vote's and mode's selection fields, by tag.
OUTCOME_SELECTORS: Mapping[str, str] = {
    "Random": "outcome: random (a mode chosen at random)",
    "TopVotes": "outcome: vote (the choice with the most votes)",
    "Chosen": "choice: a mode picked, not random, on a condition (Typhoid Mary)",
    "PerVote": "no arms: every vote has its effect",
    **{tag: f"Outcome.tie_rule {rule}" for tag, rule in _TIES.items()},
    **{tag: f"Outcome.voters {who}" for tag, who in _VOTERS.items()},
}

#: The rule rows a link carries with no node and no keyword: the Saga's
#: sacrifice (CR 704.5s, a state-based action: no terms).
RULE_RECORDS: frozenset[str] = frozenset({"Saga"})

#: The side of the player an instruction names (``reads.instruction_player``'s
#: ``side``) -> who decides: the shared read resolves a trigger's "that
#: player" (``reads.triggering_actor_side``, ``reads.step_player``: "each
#: player's turn, that player may draw" is each player on their own turn, you
#: on yours — Peace in Our Time), a wrapper's actor and a payer's tag.
_SIDE_WHO: Mapping[str, Who] = {
    "you": "you",
    "each": "each_player",
    "opponents": "another",
    "chosen": "chosen_player",
    "object_controller": "target_controller",
    "any": "either_player",
}
#: The player tags phase writes on a payer, a named player who may or a
#: chooser of targets that the shared player read
#: (``reads.instruction_player``) resolves to no side (``"any"``), with why;
#: the record reads each as either player's (:data:`_SIDE_WHO`). The roster
#: gate's rows: a new tag fails until the shared read or this table names it.
UNSIDED_PLAYERS: Mapping[str, str] = {
    "EventTargetController": "the controller of the event's target: either",
    "TriggeringSpellController": "the controller of the triggering spell: either",
}
#: The payer tags of an "unless" that name any player who chooses to pay
#: ("unless any player pays {2}" — Rhystic Tutor: phase's ``AllPlayers``),
#: which the shared player read takes for every player in turn
#: (``reads.instruction_player``: each): the record names any player
#: (:meth:`_Builder._payer`).
ANY_PAYERS: frozenset[str] = frozenset({"AllPlayers"})
#: Who sacrifices (``reads.sacrifice_actor``'s rules read) -> who.
_SACRIFICER_WHO: Mapping[str | None, Who] = {
    None: "you",
    "opponents": "another",
    "each": "each_player",
    TARGETED_PLAYERS: "chosen_player",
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


# ── the numbers' own conditions ────────────────────────────────────────────────


class NumbersOwnCondition(NamedTuple):
    """A condition a per-card number makes for itself from a link fact, not
    from the parsed tree: outside the record (the design check's adopted
    change 9), listed so the table step can name each."""

    #: The function that makes it (module.function).
    site: str
    #: The link fact it is made from.
    fact: str
    #: What it asks.
    asks: str


#: Every condition the numbers make from link facts (``impact._chance``,
#: ``impact.with_x``, ``impact.repeat_reading``,
#: ``draw_impact.delivered_share``, ``outcomes.combine``,
#: ``mana_impact.link_mana``),
#: by a short name: each reads the one condition value or a chance of its
#: own. A condition the record holds (an open ``Condition``, an ``After``,
#: an ``Outcome``, a ``Decider`` another player is) reaches the numbers as
#: the link's ``conditional`` / ``opponent_decides`` / ``branch`` facts and
#: is not listed here. ``mana_impact`` makes none of its own past the second
#: copy; who receives its mana (``ManaLink.chosen``) is a link fact, no
#: condition.
NUMBERS_OWN_CONDITIONS: Mapping[str, NumbersOwnCondition] = {
    "x-targets": NumbersOwnCondition(
        "impact.with_x",
        "DeathLink.counts == 'x-targets'",
        "a sweep of as many creatures as its X targets: that they are there"
        " (conditional, not its controller's own)",
    ),
    "later": NumbersOwnCondition(
        "impact._chance",
        "DeathLink.delivery == 'delayed' and DeathLink.counted_amount",
        "a delayed sweep sized by a later event's amount (Arcbond): that the"
        " event happens",
    ),
    "declined": NumbersOwnCondition(
        "impact._chance",
        "not DeathLink.certain on a destroy, sacrifice or move route",
        "that the player another loss is offered to does not decline it",
    ),
    "held-back condition": NumbersOwnCondition(
        "impact.repeat_reading",
        "a condition word among DeathLink/DrawLink/ManaLink.unpriced",
        "a held-back use read at its own rate: the condition its count-once"
        " words name (impact._held_at_its_rate)",
    ),
    "another stops it": NumbersOwnCondition(
        "draw_impact.delivered_share",
        "DrawLink.opponent_decides",
        "that another player does not stop the delivery",
    ),
    "the other arm": NumbersOwnCondition(
        "outcomes.combine",
        "DrawLink.branch (instead / otherwise / if_not, arm 'rest')",
        "the arm an 'instead' or 'otherwise' condition does not give: the"
        " rest of the condition value (outcomes.arm_chance, weighed)",
    ),
    "found dig": NumbersOwnCondition(
        "outcomes.combine",
        "an 'if you don't' after a dig's or a milled take (draw_impact._finds)",
        "as often as no card of its kind was there; nothing after one read as found",
    ),
    "the smaller outcome": NumbersOwnCondition(
        "outcomes.combine",
        "DrawLink.branch (vote; no share read)",
        "a vote, or outcomes no chance is read for (a die with a modifier,"
        " several dice, flips until a loss): the smaller, stated",
    ),
    "a second copy": NumbersOwnCondition(
        "mana_impact.link_mana",
        "ManaLink.needs_copy (and DeathLink / DrawLink alike)",
        "a cost discarding a second copy of the card: as often as a game sees"
        " one (Board.second_copy_seen)",
    ),
}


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
        result_carried: frozenset[TermsKey] = frozenset(),
    ) -> None:
        self._records = records
        self.payments: Mapping[TermsKey, Payment] = payments
        #: The instructions whose wait the builder carried from the clause
        #: whose result they act on (:meth:`_Builder._carry_result_waits`).
        self.result_carried = result_carried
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

    def typed_wait(self, on: TermsKey, wait: After) -> bool:
        """Whether an instruction holding ``wait`` (one of ``asked_by[on]``) is
        typed: no node of its record is one phase left ``Unimplemented``."""
        holders = {
            key
            for key, rec in self._records.items()
            if rec.after == wait and rec.after.on == on
        }
        return any(
            all(
                tag_of(node) != "Unimplemented"
                for node in self._nodes
                if self._index.get(id(node)) == key
            )
            for key in holders
        )

    @functools.cached_property
    def asked_by(self) -> Mapping[TermsKey, tuple[After, ...]]:
        """Each instruction an "if you do" / "if you don't" / "when you do" of
        the tree asks about, with the waits (:class:`After`) on it."""
        out: dict[TermsKey, list[After]] = {}
        for rec in self._records.values():
            if rec.after is not None and rec.after.on is not None:
                out.setdefault(rec.after.on, []).append(rec.after)
        return {key: tuple(waits) for key, waits in out.items()}

    def carried_before_wait(self, on: TermsKey) -> list[TermsKey]:
        """The later instructions of ``on``'s unit its "you may" is carried to before
        the wait on it ("you may pay {3} and sacrifice it. If you do": the sacrifice,
        Canoptek Wraith)."""
        unit = on[:3]
        waiters = {
            key
            for key, rec in self._records.items()
            if rec.after is not None and rec.after.on == on
        }
        deepest = max((len(k.path) for k in waiters if k[:3] == unit), default=0)
        return [
            key
            for key, rec in self._records.items()
            if key[:3] == unit
            and key not in waiters
            and rec.role == "instruction"
            and len(on.path) < len(key.path) < deepest
            and any(d.written == "carried" for d in rec.decides)
        ]

    def is_an_arm_of(self, on: TermsKey, key: TermsKey) -> bool:
        """Whether ``key`` is one way to do ``on``, a choice, that gives something up
        ("you may sacrifice an artifact or discard a card": Vision of Love)."""
        return (
            key != on
            and key[:3] == on[:3]
            and key.path[: len(on.path)] == on.path
            and key in self.payments
        )

    @functools.cached_property
    def given_with(self) -> Mapping[TermsKey, tuple[Payment, ...]]:
        """Each instruction an "if you do" / "when you do" asks about, with
        everything given up as it is done, as the ability resolves: the
        payments at its own key and under it (a ``PayCost``'s leaves), those
        of each later instruction of its unit its "you may" is carried to
        before the wait ("you may pay {1}{R} and discard a card. If you do" —
        Wolf of Devil's Breach: the discard), and those of each instruction
        that waits on it (phase writes "You may sacrifice this enchantment
        and pay {2}{G}{G}. If you do" — Preferred Selection — as the
        sacrifice and a payment waiting on it). Resolution payments only."""
        out: dict[TermsKey, tuple[Payment, ...]] = {}
        for on in self.asked_by:
            waiters = [
                key
                for key, rec in self._records.items()
                if rec.after is not None and rec.after.on == on
            ]
            keys = [on, *waiters, *self.carried_before_wait(on)]
            out[on] = tuple(
                p
                for pkey, p in self.payments.items()
                if p.when == "resolution"
                and any(
                    pkey[:3] == key[:3] and pkey.path[: len(key.path)] == key.path
                    for key in keys
                )
            )
        return out


def terms(tree: ConceptTree) -> TreeTerms:
    """The terms of every instruction of ``tree``, by position. Memoized on
    the tree (in memory only)."""
    return r.memo_on(tree, "_xw_terms", _build)


def holds_restriction(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether the record of one of the card's own abilities holds an open
    condition from its activation restrictions (placed ``restriction``,
    :func:`restriction_parts`): a state of the game the ability waits on,
    which every number reads by that condition alone; not an "or" of the
    zones the ability works from (:func:`restriction_on_own_zones`)."""
    rec = terms(tree).get(TermsKey(tree.name, unit.origin, unit.index, ()))
    return rec is not None and any(
        c.placed == "restriction"
        and c.settled == "open"
        and not restriction_on_own_zones(c)
        for c in rec.conditions
    )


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


def _of_its_line(cond: object) -> object:
    """``cond``, or what stands inside it where phase's ``EventTime`` says what the
    trigger's LINE waits for and not its event: "Solved" in front of a triggered
    ability, which "triggers only if this Case is solved" (CR 702.169c)."""
    state = getattr(cond, "condition", None) if tag_of(cond) == "EventTime" else None
    return state if tag_of(state) == "SourceIsSolved" else cond


def condition_leaf(cond: object) -> str:
    """A condition's signature: its tag, opened through ``Not`` / ``And`` /
    ``Or`` / ``ConditionInstead``, a quantity by its left side's quantity."""
    if isinstance(cond, MirrorVariant):
        return condition_leaf(cond.inner)
    cond = _of_its_line(cond)
    tag = tag_of(cond) or type(cond).__name__
    if tag == "Not":
        return f"Not({condition_leaf(getattr(cond, 'condition', None))})"
    if tag in ("And", "Or"):
        parts = sorted(condition_leaf(p) for p in r.list_field(cond, "conditions"))
        return f"{tag}({','.join(parts)})"
    if tag == "ConditionInstead":
        inner = condition_leaf(getattr(cond, "inner", None))
        # an "instead" on a cost paid has a leaf of its own, however phase writes it
        # (Dragon's Fire: ``ConditionInstead{AdditionalCostPaid}``)
        own = f"{inner}Instead"
        return own if own in CONDITION_GROUPS else f"Instead({inner})"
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
    cond = _of_its_line(cond)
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


def amount_asks(amount: object) -> str | None:
    """What a counted amount asks, by the groups a condition's quantity takes
    (:data:`QUANTITY_GROUPS`): the amount ``Ref``'s quantity ("create X 1/1
    white Spirit creature tokens with flying, where X is the number of tokens
    you created this turn" — ``TokensCreatedThisTurn``, ``action_this_turn``),
    an amount that sums or subtracts others what they count, ``"mixed"``
    where they differ; ``None`` for a fixed amount or a quantity no table
    names."""
    qty = getattr(amount, "qty", None) if tag_of(amount) == "Ref" else amount
    tag = tag_of(qty) or ""
    if tag not in QUANTITY_COMBINATORS:
        return QUANTITY_GROUPS.get(tag)
    parts = {
        QUANTITY_GROUPS.get(tag_of(getattr(ref, "qty", None)) or "")
        for ref in r.iter_typed_nodes(qty)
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


def _upgrade_unread(arm: r.ExclusiveArm) -> bool:
    """Whether ``arm`` is the plain half of an "instead" whose better half phase left
    parked ("deals 4 damage ... If you attacked this turn, instead ~ deals 5 damage"
    — Arrow Storm): the plain half is what the card does at least (CR 608.2c, 614.1a),
    so nothing is taken off it for a half no number counts (LOW)."""
    better = getattr(arm.group, "effect", None)
    return (arm.kind, arm.arm) == ("instead", "rest") and (
        tag_of(better) == "Unimplemented"
    )


def _completes_a_move(move: object, shuffle: object) -> bool:
    """Whether ``shuffle`` is the library shuffle that completes the move of
    cards from a hand into a library just before it ("Shuffle a card from your
    hand into your library": phase's ``ChangeZone`` from ``Hand`` to
    ``Library`` and a ``Shuffle``), so the two are one action an "if you do"
    asks about (CR 701.24a: to shuffle a library is to randomize it)."""
    return (
        tag_of(shuffle) == "Shuffle"
        and tag_of(move) == "ChangeZone"
        and getattr(move, "origin", None) == "Hand"
        and getattr(move, "destination", None) == "Library"
    )


def _done_part(cond: object) -> tuple[Relation, object] | None:
    """An "if you do" / "if you don't" / "when you do" a condition is (or one
    part of an ``And`` is): the shared reads' conditions on an earlier
    instruction having happened (``reads.DONE_CONDITIONS``, the set
    ``reads.condition_owned``, ``choice_before`` and ``creatures_given_up``
    read) and their ``Not`` (``reads.instead_kind``'s "if you don't"); a
    guessed outcome is none (a condition, :func:`_guessed`)."""
    if _guessed(cond):
        return None
    tag = tag_of(cond)
    if (
        tag == "ScopedPlayerMatches"
        and tag_of(done := getattr(cond, "filter", None)) == "PerformedActionThisWay"
        and tag_of(getattr(done, "relation", None)) == "Controller"
    ):
        # "If you search your library this way" (Unlucky Cabbage Merchant)
        return "did", cond
    if tag in r.DONE_CONDITIONS:
        return ("when_did" if tag == "WhenYouDo" else "did"), cond
    if tag == "Not" and tag_of(getattr(cond, "condition", None)) in r.DONE_CONDITIONS:
        return "did_not", cond
    if tag == "And":
        for part in r.list_field(cond, "conditions"):
            found = _done_part(part)
            if found is not None:
                return found
    if tag == "Or":
        # "If you didn't create a token this way" (Springheart Nantuko, phase
        # v0.148.0): the option declined, or taken with nothing made
        others = [
            part for part in r.list_field(cond, "conditions") if not _made_nothing(part)
        ]
        found = _done_part(others[0]) if len(others) == 1 else None
        if found is not None and found[0] == "did_not":
            return found
    return None


def _made_nothing(cond: object) -> bool:
    """Whether a condition asks that no token was made just before it."""
    counted = getattr(getattr(cond, "lhs", None), "qty", None)
    return (
        tag_of(cond) == "QuantityCheck"
        and getattr(cond, "comparator", None) == "EQ"
        and getattr(getattr(cond, "rhs", None), "value", None) == 0
        and tag_of(counted) == "ObjectCount"
        and any(
            tag_of(n) == "LastCreated"
            for n in r.iter_typed_nodes(getattr(counted, "filter", None))
        )
    )


def _is_mode_as_entered(cond: object) -> bool:
    return any(tag_of(leaf) in MODE_AS_ENTERED for leaf in condition_leaves(cond))


def _cast_for_another_price(node: object) -> bool:
    """Whether an instruction offers a cast as it resolves for a price of its own
    ("You may cast that card by paying an amount of {E} equal to its mana value
    rather than paying its mana cost" — Amped Raptor): its player's option, which
    phase v0.148.0 writes with no ``optional`` (CR 118.9)."""
    return (
        tag_of(node) == "CastFromZone"
        and getattr(node, "driver", None) == "DuringResolution"
        and r.present(getattr(node, "alt_ability_cost", MISSING))
    )


def _is_not_terms(cond: object) -> bool:
    return tag_of(cond) in NOT_TERMS_CONDITIONS or _asks_only_for_some(cond)


def _asks_only_for_some(cond: object) -> bool:
    """Whether a condition asks no more than that the amount its instruction counts is
    not none: "When damage is prevented this way, (it) deals that much damage" (New
    Way Forward, Deflecting Palm: phase v0.148.0 writes ``EventContextAmount`` above
    0). At none the instruction does nothing with or without it."""
    asked = getattr(getattr(cond, "lhs", None), "qty", None)
    least = getattr(getattr(cond, "rhs", None), "value", None)
    return (
        tag_of(cond) in ("QuantityCheck", "QuantityComparison")
        and tag_of(asked) == "EventContextAmount"
        and (getattr(cond, "comparator", None), least) == ("GT", 0)
    )


def trigger_event(cond: object) -> bool:
    """Whether a trigger's own condition is its event
    (:data:`TRIGGER_EVENT_CONDITIONS`, or the ``Not`` of one)."""
    if tag_of(cond) == "Not":
        cond = getattr(cond, "condition", None)
    return tag_of(_of_its_line(cond)) in TRIGGER_EVENT_CONDITIONS


def _station_tier(tree: ConceptTree, cond: object) -> object | None:
    """The state a station tier puts its trigger under, where the trigger's
    own condition is one: CR 722.2a, "'{N+}[abilities]' means 'As long as this
    permanent has N or more charge counters on it, it has [abilities]'", a
    static ability of the card (CR 722.2) the trigger exists under, not its
    event. phase writes the tier on the trigger as ``EventTime`` over a
    ``HasCounters`` of charge counters with a minimum ("8+ | … Whenever H.M.S.
    Bounty deals combat damage to a player, draw a card" — H.M.S. Bounty,
    Unlikely Timeship; D-7 Battle Cruiser's "3+ | At the beginning of combat
    on your turn"), the same tags it writes for a "while" of the event
    ("Whenever another creature you control enters while this creature has a
    -1/-1 counter on it" — Bristlebane Battler; Pyromancer Ascension's quest
    counters) and a state trigger ("When this artifact has twenty or more
    charge counters on it, you win the game" — Darksteel Reactor), so the
    tier is told by the card's station keyword (CR 702.184a) and the charge
    counter its rule counts. The ``HasCounters``, else ``None``."""
    if "Station" not in tree.card_keywords or tag_of(cond) != "EventTime":
        return None
    state = getattr(cond, "condition", None)
    counters = getattr(state, "counters", None)
    if (
        tag_of(state) == "HasCounters"
        and tag_of(counters) == "OfType"
        and getattr(counters, "data", None) == STATION_COUNTER
        and isinstance(getattr(state, "minimum", None), int)
    ):
        return state
    return None


def _won(cond: object) -> bool:
    return any(tag_of(leaf) == "EventOutcomeWon" for leaf in condition_leaves(cond))


def _guessed(cond: object) -> bool:
    """Whether a condition asks how another player guessed: phase's outcome
    of its ``OpponentGuess`` ("an opponent guesses which number you chose,
    then you reveal the number you chose. If they guessed wrong, (...) you
    draw a card. If they guessed right, sacrifice this enchantment." — The
    Toymaker's Trap; "Defending player guesses whether (...). If they guessed
    wrong, you may cast it" — The Seventh Doctor), an ``EffectOutcome``
    whose signal is ``Guessed``. A condition the guessing player's choice
    settles, theirs (:meth:`_Builder._condition`), never an "if you do"."""
    return any(
        tag_of(leaf) == "EffectOutcome"
        and isinstance(signal := getattr(leaf, "signal", None), MirrorVariant)
        and signal.key == "Guessed"
        for leaf in condition_leaves(cond)
    )


def _read_as(
    part: object,
    placed: Placed,
    *,
    whole: bool,
    unit: AbilityUnit | None,
    sized: bool = False,
) -> ReadAs:
    """The link fact that reads a condition's words (:attr:`Condition.
    read_as`), by the shared read that fact is read by: the whole condition
    on the instruction's own clause (``placed`` ``clause``) that is an "If X
    is N or more" (``reads.x_paid_needed``: ``x_needed``) or a check of the
    instruction's target ("if it's red", ``reads.target_check``:
    ``narrowed``) or one every creature it targets meets ("if it's a creature
    or if ...", ``reads.met_by_a_creature``: ``creature``) or an "instead"
    that changes only how much the instruction does (``sized``,
    ``reads.instead_sizes_alone``: ``amount``); the whole
    condition of a clause at or above it in its
    sentence (``clause`` or ``carried``, as the mana family's chain walk reads
    them) that is a threshold of the card's own counters its step trigger
    ``unit`` counts up to (``reads.own_counter_delay``: ``delay``); a static
    ability's whole condition that checks the creature it applies to ("as
    long as it's a Vampire", ``reads.recipient_check``: ``narrowed``). ``""``
    for every other condition."""
    if not whole:
        return ""
    if placed == "clause":
        if r.x_paid_needed(part):
            return "x_needed"
        if r.target_check(part) is not None:
            return "narrowed"
        if r.met_by_a_creature(part):
            return "creature"
        if sized:
            return "amount"
    if placed in ("clause", "carried") and r.own_counter_delay(unit, part) is not None:
        return "delay"
    if placed == "static" and r.recipient_check(part) is not None:
        return "narrowed"
    return ""


# ── costs ──────────────────────────────────────────────────────────────────────


def _what(leaf: object) -> What | None:
    """What one cost leaf (or a resolving action read as one) gives up: a card
    moved from your hand into your library a discard's
    (``supplies.from_hand_to_library``, the owner's ruling G63)."""
    tag = tag_of(leaf) or ""
    if supplies.from_hand_to_library(leaf):
        return "discard"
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
        if supplies.lands_only(named, any_land_type=True):
            return "land"
        if "Token" in r.filter_predicates(named):
            return "token"
        return "named_sacrifice"
    if tag == "Exile" and getattr(leaf, "zone", None) == "Graveyard":
        return "graveyard_cards"
    if tag == "RemoveCounter":
        if supplies.loyalty_cost(leaf) is not None:
            return "loyalty"
        return (
            "own_counters"
            if tag_of(target) in (None, "SelfRef")
            else ("other_counters")
        )
    return COST_WHAT[tag]


#: The moves phase types for a card or a permanent changing zones, which a
#: resolving option gives up where it moves an object of the controller's own
#: away (:func:`_action_what`).
_MOVES: frozenset[str] = frozenset(
    {"ChangeZone", "ChangeZoneAll", "PutAtLibraryPosition", "Bounce"}
)

#: The zones an object of the controller's own is given up from when a
#: resolving option moves it to another zone that is not the battlefield
#: (:func:`_action_what`): a permanent, a card in the hand or the graveyard,
#: a spell. A card returned from the graveyard to the hand is no give-up.
_GIVEN_UP_FROM: frozenset[str] = frozenset(
    {"Battlefield", "Hand", "Graveyard", "Stack"}
)


def _filter_zone(target: object) -> str | None:
    """The zone a target filter names its objects in (phase's ``InZone``
    property, an ``Or``'s first arm that names one), else ``None``."""
    if tag_of(target) in ("Or", "And"):
        for arm in r.list_field(target, "filters"):
            zone = _filter_zone(arm)
            if zone is not None:
                return zone
        return None
    for prop in r.list_field(target, "properties"):
        if tag_of(prop) == "InZone" and isinstance(getattr(prop, "zone", None), str):
            return prop.zone
    return None


def _watches_itself(ctx: _Ctx, target: object) -> bool:
    """Whether ``target`` is the card itself: ``SelfRef``, or the object a
    trigger watching only the card names (``TriggeringSource`` on a trigger
    whose ``valid_card`` is the card: "When this creature dies, you may exile
    it" — Cavalier of Thorns)."""
    tag = tag_of(target)
    if tag == "SelfRef":
        return True
    return (
        tag == "TriggeringSource"
        and ctx.kind in _TRIGGER_KINDS
        and tag_of(getattr(ctx.root, "valid_card", None)) == "SelfRef"
    )


def _event_object(ctx: _Ctx, node: object) -> What | None:
    """``event_object`` where a resolving instruction sacrifices the permanent
    its trigger's event names, other than the card, and that permanent is
    named as the controller's own ("Whenever another Goblin you control
    becomes blocked, sacrifice it. If you do, it deals 4 damage to each
    creature blocking it." — Ib Halfheart, Goblin Tactician: phase's
    "it", ``ParentTarget``, naming no earlier object, on a trigger whose
    ``valid_card`` is a Goblin you control): what is given up is the
    trigger's own object, there to give up as the trigger resolves, as the
    card itself is (the owner's ruling on "Do X. If you do, Y" with X
    mandatory: "Giving up the card itself is always payable and is no
    condition"; the coordinator's G107; CR 701.21a: a player sacrifices only
    a permanent they control). ``None`` for anything
    else, the card itself among them.

    Also the card a dies trigger's event put into the graveyard, moved
    from there by a mandatory instruction ("Whenever another nontoken
    creature you control dies, exile it. If you do, create a token that's
    a copy of that creature" — Hofri Ghostforge: ``TriggeringSource``, a
    move to exile under no option): a card in the graveyard, a supply the
    owner's COST ruling names as measured, there whenever the trigger
    resolves (the coordinator's G105: "the creature card that just died, a
    card in your graveyard (...) this one is there whenever the trigger
    resolves"; CR 700.4: "dies" means "is put into a graveyard from the
    battlefield")."""
    if ctx.kind not in _TRIGGER_KINDS:
        return None
    if tag_of(node) in _MOVES:
        if not _moves_the_card_that_died(ctx, node):
            return None
    elif tag_of(node) == "Sacrifice":
        target = getattr(node, "target", None)
        # an "it" no earlier clause names is the trigger's own object, phase's
        # event-context reading (``boosts.trigger_referent``)
        if not (_bare_it(ctx, node) or tag_of(target) == "TriggeringSource"):
            return None
    else:
        return None
    if not _watches_another(ctx):
        return None
    watched = getattr(ctx.root, "valid_card", None)
    return "event_object" if r.filter_controller(watched, ctx.unit) == "You" else None


def _bare_it(ctx: _Ctx, node: object) -> bool:
    """Whether ``node``'s target is an "it" (``ParentTarget``) the shared
    anaphora walk (``boosts.named_object``) places on no earlier object."""
    return (
        tag_of(getattr(node, "target", None)) == "ParentTarget"
        and ctx.unit is not None
        and named_object(ctx.unit, node) is None
    )


def _watches_another(ctx: _Ctx) -> bool:
    """Whether the root is a trigger watching an object other than the card
    (a ``valid_card`` that is neither absent nor ``SelfRef``)."""
    return tag_of(getattr(ctx.root, "valid_card", None)) not in (None, "SelfRef")


def _moves_the_card_that_died(ctx: _Ctx, node: object) -> bool:
    """:func:`_event_object` for a move: whether a mandatory instruction
    (neither it nor its clause a "may") moves the card a dies trigger put
    into the graveyard (``TriggeringSource``; the trigger's ``mode``
    ``ChangesZone`` from the battlefield to the graveyard) to a zone other
    than the battlefield or the graveyard."""
    root = ctx.root
    return not (
        tag_of(getattr(node, "target", None)) != "TriggeringSource"
        or getattr(root, "mode", None) != "ChangesZone"
        or getattr(root, "origin", None) != "Battlefield"
        or getattr(root, "destination", None) != "Graveyard"
        or getattr(node, "destination", None) in ("Battlefield", "Graveyard")
        or getattr(node, "optional", None) is True
        or getattr(r.find_owner_wrapper(root, node), "optional", None) is True
    )


def _itself_in_a_graveyard(ctx: _Ctx, target: object) -> bool:
    """Whether ``target`` is the card itself where its own trigger finds it in
    a graveyard: one that works only from there
    (``reads.works_only_from_graveyard``: "Whenever you scry, if you control
    an Island, you may exile this card from your graveyard" — Council's
    Deliberation), or one whose event puts it there ("When this creature
    dies, you may exile it" — The Balrog of Moria; CR 700.4: "dies" means "is
    put into a graveyard from the battlefield"). Not an "it" phase writes for
    other cards on a trigger of the card's own entering (Specter of
    Mortality's "exile one or more creature cards from your graveyard")."""
    if ctx.kind not in _TRIGGER_KINDS or not _watches_itself(ctx, target):
        return False
    if ctx.unit is not None and r.works_only_from_graveyard(ctx.unit):
        return True
    root = ctx.root
    return (
        getattr(root, "mode", None) == "ChangesZone"
        and getattr(root, "destination", None) == "Graveyard"
    )


def _object_zone(ctx: _Ctx, node: object) -> str:
    """Where the object a resolving move takes is as the move begins: the
    move's own ``origin``, a bounce's battlefield, the zone its target filter
    names; for the card itself or the object a trigger watches, the zone the
    trigger's event put it in (a dies trigger's graveyard, a discarded card's
    graveyard: CR 701.9a; a cast spell's stack: CR 601.2a), the graveyard of
    a trigger that works only from there (``reads.works_only_from_graveyard``),
    a spell's stack for the spell itself; else the battlefield."""
    origin = getattr(node, "origin", None)
    if isinstance(origin, str):
        return origin
    if tag_of(node) == "Bounce":
        return "Battlefield"
    target = getattr(node, "target", None)
    zone = _filter_zone(target)
    if zone is not None:
        return zone
    tag = tag_of(target)
    root = ctx.root
    if ctx.kind in _TRIGGER_KINDS and tag in ("SelfRef", "TriggeringSource"):
        if (
            tag == "SelfRef"
            and ctx.unit is not None
            and r.works_only_from_graveyard(ctx.unit)
        ):
            return "Graveyard"
        if tag == "TriggeringSource" or _watches_itself(ctx, target):
            mode = getattr(root, "mode", None)
            if mode == "Discarded":
                return "Graveyard"
            if mode == "SpellCast":
                # the spell a cast trigger watches, on the stack (CR 601.2a)
                return "Stack"
            destination = getattr(root, "destination", None)
            if mode == "ChangesZone" and isinstance(destination, str):
                return destination
    if tag == "SelfRef" and ctx.kind == "Spell":
        return "Stack"
    return "Battlefield"


def _of_yours(ctx: _Ctx, target: object) -> bool:
    """Whether a resolving action's ``target`` is the controller's own: the
    card itself, the controller, a filter naming their objects (its
    controller, or the owner of every arm: "a nonland permanent you own" —
    Phenomenon Investigators), or the object a trigger watches where that is
    theirs (``reads.watched_object_side``: "Whenever you cast a spell, you
    may put it on the bottom of its owner's library" — Neera, Wild Mage)."""
    tag = tag_of(target)
    if tag in ("SelfRef", "Controller") or _watches_itself(ctx, target):
        return True
    if tag == "TriggeringSource":
        return ctx.unit is not None and r.watched_object_side(ctx.unit) == "you"
    if tag not in ("Typed", "Or", "And"):
        return False
    if r.filter_controller(target, ctx.unit) == "You":
        return True
    owners = r.filter_owners(target)
    return bool(owners) and all(o == "You" for o in owners)


def _action_what(ctx: _Ctx, node: object) -> What | None:
    """What a resolving action of the controller's gives up of their own
    that no cost leaf kind names (:data:`COST_WHAT`), read by its structure
    (CR 118.12: "[A player] may [do something]. If [that player] [does] (...)
    The action [do something] is a cost, paid when the spell or ability
    resolves"; the owner's ruling on costs: "wherever the card writes it"):
    a move of an object of theirs away from the battlefield, their hand,
    their graveyard or the stack to any zone but the battlefield (a card
    returned from the graveyard to the hand is a gain) — the card itself
    from the battlefield or as a spell (``the_card``), cards from the hand
    (``discard``: G63's reason, a card given up from the hand), cards from
    the graveyard, the card itself among them (``graveyard_cards``), a
    permanent returned to the hand (``return``) or put elsewhere
    (``exile_other``), a spell (``other``); blight (CR 701.68a: "To "blight
    N" means to put N -1/-1 counters on a creature you control") and -1/-1
    counters on their own permanent, damage to their own creature, control of
    their permanent given away (``other``); damage dealt to them or life they
    lose (``life``: CR 120.3a, damage dealt to a player causes that player to
    lose that much life); the card itself tapped (``tap_self``), another
    untapped permanent of theirs tapped (``other_permanents_tapped``).
    ``None`` for anything else (a free action: nothing of theirs given up)."""
    tag = tag_of(node) or ""
    target = getattr(node, "target", None)
    if tag in _MOVES:
        if not _of_yours(ctx, target):
            return None
        zone = _object_zone(ctx, node)
        destination = getattr(node, "destination", None)
        if tag == "Bounce":
            destination = "Hand"
        elif tag == "PutAtLibraryPosition":
            destination = "Library"
        if (
            zone not in _GIVEN_UP_FROM
            or destination in ("Battlefield", zone)
            or (zone == "Graveyard" and destination == "Hand")
        ):
            return None
        if zone == "Graveyard":
            # the card itself, where its own ability or trigger finds it in the
            # graveyard, is the card given up (the coordinator's ruling G81 of
            # 2026-12-06, under the owner's delegation: "An option that exiles
            # the card itself from a graveyard is a cost that goes off once,
            # no condition"); any other card there is a graveyard card
            return (
                "the_card"
                if _itself_in_a_graveyard(ctx, target)
                else ("graveyard_cards")
            )
        if zone == "Hand":
            return "discard"
        if _watches_itself(ctx, target):
            return "the_card"
        if zone == "Stack":
            return "other"
        return "return" if destination == "Hand" else "exile_other"
    if tag == "BlightEffect":
        return "other"
    if tag == "PutCounter":
        return (
            "other"
            if getattr(node, "counter_type", None) == "M1M1" and _of_yours(ctx, target)
            else None
        )
    if tag in ("DealDamage", "LoseLife"):
        if tag_of(target) == "Controller":
            return "life"
        return "other" if tag == "DealDamage" and _of_yours(ctx, target) else None
    if tag == "SetTapState":
        if tag_of(getattr(node, "state", None)) != "Tap":
            return None
        if tag_of(target) == "SelfRef":
            return "tap_self"
        return "other_permanents_tapped" if _of_yours(ctx, target) else None
    if tag == "GiveControl":
        return "other" if _of_yours(ctx, target) else None
    if tag == "ExchangeControl":
        return (
            "other"
            if any(
                _of_yours(ctx, getattr(node, side, None))
                for side in ("target_a", "target_b")
            )
            else None
        )
    return None


#: What a ``Sacrifice`` cost leaf gives up (:func:`_what`'s readings of
#: one): a keyword row naming one of them is that leaf where the card has it.
_SACRIFICED: frozenset[What] = frozenset(
    {"the_card", "plain_creature", "land", "token", "named_sacrifice"}
)


def _count(leaf: object) -> int | None:
    """How many of what one leaf gives up, where it states a number: its
    ``count`` or ``amount``, or the number of untapped creatures a tap of
    others asks ("Tap three untapped Elves you control" — Heritage Druid:
    ``TapCreatures``' ``requirement``)."""
    requirement = getattr(leaf, "requirement", None)
    if getattr(requirement, "requirement", None) == "count":
        return r.fixed_count(getattr(requirement, "count", None), up_to=False)
    for name in ("count", "amount"):
        value = getattr(leaf, name, MISSING)
        if value is not MISSING and value is not None:
            return r.fixed_count(value, up_to=False)
    return None


# ── whose option an "if you do" waits on ──────────────────────────────────────


def option_deciders(
    record: Terms | None, *, share: Share | None = None
) -> frozenset[Who]:
    """Who decides the option an "if you do" waits on, as its record says
    (read on ``share``: :func:`resolved`): the players of its taken "may"
    deciders. An effect's "up to" is left out (its "if you don't" arms still
    wait on a mandatory instruction: the backlog's)."""
    if record is None:
        return frozenset()
    return frozenset(
        d.who
        for d in resolved(record, share).decides
        if d.how == "may" and d.arm == "taken" and d.written != "up_to"
    )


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


#: Root kinds whose own condition the root's record holds (an intervening
#: "if", a replacement's, a static's), never an instruction's first clause.
_FIRST_CLAUSE_HELD: frozenset[str] = _TRIGGER_KINDS | {"replacement", "static"}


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
    #: the card's unit the walk is in (the shared player read's)
    unit: AbilityUnit | None = None


@functools.cache
def _field_names(cls: type) -> tuple[str, ...]:
    return tuple(f.name for f in dataclasses.fields(cast("Any", cls)))


def _children(node: object) -> Iterator[tuple[str | int, object]]:
    """Each child a generic walk descends: a typed node's fields in order, a
    list's items, a variant's payload (``~key``)."""
    if isinstance(node, TypedMirrorNode):
        for f in _field_names(type(node)):
            value = getattr(node, f)
            if isinstance(value, (TypedMirrorNode, MirrorVariant, list)):
                yield f, value
    elif isinstance(node, MirrorVariant):
        yield f"~{node.key}", node.inner
    elif isinstance(node, list):
        for i, item in enumerate(node):
            if isinstance(item, (TypedMirrorNode, MirrorVariant, list)):
                yield i, item


def _offer_slot(effect: object, wrapper: object = None) -> object:
    """The player slot naming who an option is OFFERED to where its clause
    gives it to a player it names: the clause's own actor (``player_scope``:
    "The first player may discard their hand" — Oath of Scholars; "defending
    player may pay {U}" — Mtenda Lion, whose payment phase writes as the
    scoped player's ``Controller``), else a payment's payer ("that player may
    pay {2}" — Smothering Tithe: a payment is its payer's to make); ``None``
    where the clause names none, a "you may" of its controller. The player
    an effect acts on or for (a dig's ``player``, whose library it looks at)
    is no offer: "you may look at the top card of target opponent's library"
    is yours (Precognition)."""
    for holder, name in ((wrapper, "player_scope"), (effect, "payer")):
        slot = getattr(holder, name, MISSING)
        if isinstance(slot, TypedMirrorNode):
            return slot
    return None


def _declared(named: object, effect: object, root: object) -> object:
    """The player slot a named player's "may" (``optional_player``) is read
    at. phase's ``DeclaredPlayer{group}`` is the player a clause of the
    ability declares (``declares_chosen_group``): the target of that clause
    ("Target opponent discards a card. Then they may discard an additional
    card" — Undercity Plunder: the first discard's target opponent; "Choose
    target player. They may discard up to X cards" — Mishra's Command: a
    target player), else the clause's own player slot ("Target opponent may
    draw a card": the draw's ``target``, a target opponent — Phelddagrif,
    Kuroki, Thief of Talents), so the record names the player the text
    names. Any other named player is read as written."""
    if tag_of(named) != "DeclaredPlayer":
        return named
    group = getattr(named, "group", None)
    for clause in r.iter_typed_nodes(root):
        if (
            group is not None
            and getattr(clause, "declares_chosen_group", None) == group
        ):
            declared = getattr(getattr(clause, "effect", None), "target", None)
            if isinstance(declared, TypedMirrorNode):
                return declared
    own = getattr(effect, "target", None)
    return own if isinstance(own, TypedMirrorNode) else named


#: The ``target`` tags that name no player an instruction acts for: an object
#: (a filter, any target, an object an earlier clause or the event named, the
#: card itself).
_OBJECT_TARGETS: frozenset[str] = frozenset(
    {
        *r.OBJECT_FILTER_TAGS,
        "Any",
        "ParentTarget",
        "EventTarget",
        "SelfRef",
        "TriggeringSource",
    }
)
#: The zones a move takes cards from, not permanents: a card there is its
#: owner's (a hand, a library, a graveyard, exile).
_CARD_ZONES: frozenset[str] = frozenset({"Hand", "Library", "Graveyard", "Exile"})


def _player_slot(node: object) -> object:
    """An instruction's own player slot: its ``target`` where that names a
    player (a draw's "that player", a typeless filter naming a player:
    "target opponent"), else its ``player`` (a dig's, a search's), else
    ``None`` (the clause's actor)."""
    target = getattr(node, "target", None)
    if tag_of(node) == "Mana":
        # "they add {C}": the recipient its target slot names
        target = getattr(target, "recipient", None)
    if isinstance(target, TypedMirrorNode) and not _names_an_object(target):
        return target
    player = getattr(node, "player", None)
    return player if isinstance(player, TypedMirrorNode) else None


def _names_an_object(target: object) -> bool:
    """Whether a ``target`` names an object, not a player: an object filter
    with a type ("target creature"; a typeless filter is a player: "target
    opponent"), any target, an earlier or the event's object, the card."""
    tag = tag_of(target) or ""
    if tag == "Typed":
        return bool(getattr(target, "type_filters", None))
    return tag in _OBJECT_TARGETS


def _acts_on_another(node: object) -> bool:
    """Whether an instruction acts on a permanent or a player other than the
    card itself and the controller: a sacrifice of a permanent other than the
    card, or a ``target`` naming an object or a player that is neither the
    card nor the controller's own ("target creature", "that land", "target
    opponent"; not "this card", "creature cards from your graveyard", the
    controller's own draw or scry)."""
    target = getattr(node, "target", None)
    if not isinstance(target, TypedMirrorNode):
        return False
    tag = tag_of(target)
    if tag in ("SelfRef", "Controller", "You"):
        return False
    return r.filter_controller(target) not in ("You", "Controller")


def _picks_a_permanent(node: object) -> bool:
    """Whether an instruction acts on a permanent its clause's player picks
    from any player's: an object ``target`` naming no controller (any
    target, a creature filter), not a move of cards out of a hand, library,
    graveyard or exile (:data:`_CARD_ZONES`: "each player may return a blue
    card from their graveyard" — Minamo), and not an object an earlier clause
    or the event named ("That creature's controller may have this artifact
    deal 1 damage to it" — Requiem Monolith)."""
    target = getattr(node, "target", None)
    if tag_of(target) not in (*r.OBJECT_FILTER_TAGS, "Any"):
        return False
    if tag_of(target) == "Typed" and not getattr(target, "type_filters", None):
        return False  # a player
    if getattr(node, "origin", None) in _CARD_ZONES:
        return False
    return r.filter_controller(target) is None


#: The sacrificed filter's controllers that are a player the clause itself
#: targets, chosen by the ability's controller as it is cast or put on the
#: stack (CR 601.2c, 603.3d): "you may have target opponent sacrifice a
#: creature of their choice" (Predatory Nightstalker) is the controller's
#: option, the opponent only the one who sacrifices (CR 701.21a).
_TARGETED_SACRIFICERS: frozenset[str] = frozenset({"TargetOpponent", "TargetPlayer"})


#: The target of a cast that picks among the cards an earlier clause exiled
#: ("from among them": phase's ``ExiledBySource``), whose constraint filters a
#: pool of cards rather than gating one (:meth:`_Builder._cast_terms`).
POOL_CASTS: frozenset[str] = frozenset({"ExiledBySource"})


def casts_from_a_pool(node: object) -> bool:
    """Whether ``node`` is a cast that picks among the cards an earlier clause
    exiled (a ``CastFromZone`` whose target is one of :data:`POOL_CASTS`)."""
    return tag_of(node) == "CastFromZone" and (
        tag_of(getattr(node, "target", None)) in POOL_CASTS
    )


def _taken_off(option: object, wrapper: object) -> bool:
    """Whether an "if you do" on the card a look let you exile acts on that card
    ("You may exile a nonland card from among them. If you do, it becomes plotted" —
    Make Your Own Luck: phase's ``Dig`` into exile, "up to" one): your own free
    choice. Whether the look holds such a card is the instruction's own fact (the
    draw family's ``takes``), so it is asked once."""
    return (
        tag_of(option) == "Dig"
        and getattr(option, "destination", None) == "Exile"
        and getattr(option, "up_to", None) is True
        and tag_of(getattr(getattr(wrapper, "effect", None), "target", None))
        in ("ParentTarget", "TrackedSet", "TrackedSetFiltered")
    )


class _Builder:
    def __init__(self, tree: ConceptTree) -> None:
        self.tree = tree
        self.records: dict[TermsKey, Terms] = {}
        self.payments: dict[TermsKey, Payment] = {}
        self.index: dict[int, TermsKey] = {}
        self.nodes: list[object] = []
        self.result_carried: set[TermsKey] = set()
        self.jobs: list[tuple] = []
        self.counted = r.counted_read(tree)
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
        self.spell_units = [
            u for u in tree.units if u.origin == "ability" and u.kind == "Spell"
        ]
        self.branch_cache: dict[int, dict[int, Choice]] = {}
        #: each instruction record's walk context and node (:meth:`_align`)
        self.instructions: dict[TermsKey, tuple[_Ctx, TypedMirrorNode]] = {}
        #: each nested ability's record, by the record of the instruction or
        #: static that hands it out (:meth:`_carry_granting_waits`)
        self.granted: dict[TermsKey, TermsKey] = {}
        #: per unit (by ``id``, the tree alive), whether one of its
        #: instructions chooses a target only some games hold
        self.some_games: dict[int, bool] = {}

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
        self,
        key: TermsKey,
        leaf: object,
        when: When,
        surface: Surface,
        what: What | None = None,
    ) -> str:
        """Writes the payment of one leaf (what it gives up: ``what`` where
        the caller read it, else :func:`_what`); the reason it can't, else
        ""."""
        if key in self.payments:
            return ""
        tag = tag_of(leaf) or type(leaf).__name__
        read = None if what else supplies.unparsed_cost_read(leaf)
        if read is not None:
            what, tag = cast("What", read[0]), read[1]
        what = what or _what(leaf)
        if what is None:
            return UNPLACED_COSTS.get(tag, f"a cost leaf no table names ({tag})")
        count = _count(leaf)
        if what == "loyalty":
            # CR 606.4: a loyalty cost puts loyalty counters on the permanent
            # or removes them; a plus (or zero) ability gives up nothing, a
            # minus one gives up its count (``supplies.loyalty_cost``: the
            # signed cost; an X its count, none fixed)
            signed = supplies.loyalty_cost(leaf)
            if isinstance(getattr(leaf, "amount", None), int) and signed is not None:
                if signed >= 0:
                    return ""
                count = -signed
        # a supply the card's own text makes is a delay, and a card exiled
        # from the hand a discard's, only for an activation cost (ADR-0070's
        # amendment "costs, part three")
        activation = when == "activation"
        blocked = supplies.cost_blockers(self.tree, leaf, activation=activation)
        spend = (
            supplies.activation_spend(leaf) if activation else supplies.cost_spend(leaf)
        )
        spend = supplies.others_tapped(self.tree, leaf, spend)
        self.payments[key] = Payment(
            what=what,
            when=when,
            supply="unmeasured" if blocked else "measured",
            count=spend[1] if spend is not None else count,
            surface=surface,
            leaf=tag,
            pool=spend[0] if spend is not None else "",
            uses=(
                supplies.counted_counter_uses(self.tree, leaf)
                if what == "own_counters"
                else None
            ),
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

    def _give(
        self,
        cost: object,
        prefix: TermsKey,
        how: tuple[When, Surface],
        gives: list[TermsKey],
        unplaced: list[str],
    ) -> dict[TermsKey, str]:
        """Gives up one cost: its leaves' keys onto ``gives``, the reasons it
        cannot place onto ``unplaced``; the reasons by key."""
        reasons: dict[TermsKey, str] = {}
        for key, reason in self._cost(cost, prefix, *how):
            if key not in self.payments and not reason:
                continue  # gives up nothing (a plus loyalty cost)
            gives.append(key)
            if reason:
                unplaced.append(reason)
                reasons[key] = reason
        return reasons

    def _keyword_payment(
        self, keyword: str, what: What, when: When, surface: Surface
    ) -> tuple[TermsKey, ...]:
        """What a keyword gives up: the card's own cost leaf its cost is,
        where phase writes one (encore's "Exile this card from your
        graveyard" — Angel of Indemnity; casualty's and bargain's additional
        sacrifice), so the keyword's record and the leaf's are one payment,
        its supply the count-once whitelist's (``supplies.cost_blockers`` on
        that leaf); else one payment of the keyword's own (one per keyword
        and face), "unread": the whitelist reads a cost leaf, and a keyword
        phase leaves to its engine has none for it to read (exploit, devour,
        emerge, blitz, offering, champion, gift, exert, a casualty a static
        hands out). What it gives up by its rule, for the table step to
        price, is :data:`UNREAD_KEYWORD_PAYMENTS`'s row."""
        leaves = self._keyword_leaves(what, when)
        if leaves:
            return leaves
        key = TermsKey(self.tree.name, "keyword", -1, (keyword, "payment"))
        self.payments.setdefault(
            key, Payment(what, when, "unread", None, surface, keyword)
        )
        return (key,)

    def _keyword_leaves(self, what: What, when: When) -> tuple[TermsKey, ...]:
        """The card unit's cost a keyword's cost is: the one cost of one unit
        with a leaf given up when it is (``when``), of what it names (a
        sacrifice the row names is a ``Sacrifice`` leaf, :data:`_SACRIFICED`),
        every leaf of it (CR 702.141a: "Encore [cost]" means "[Cost], Exile
        this card from your graveyard: …"); none where no cost or more than
        one has such a leaf."""
        found = [
            k
            for k, p in self.payments.items()
            if k.origin != "keyword"
            and k.path[:1] == ("costs",)
            and p.when == when
            and (p.what == what or (what in _SACRIFICED and p.leaf == "Sacrifice"))
        ]
        costs = {(k.origin, k.unit, k.path[:2]) for k in found}
        if len(costs) != 1:
            return ()
        (cost,) = costs
        return tuple(
            k
            for k in self.payments
            if k.origin != "keyword" and (k.origin, k.unit, k.path[:2]) == cost
        )

    # ── pass 1: keys and jobs ──
    def build(self) -> TreeTerms:
        tree = self.tree
        self.optional_cast = tuple(
            key
            for unit in (self.spell_units if self.optional_paid else ())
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
                cast_by_you=unit.origin == "trigger" and watches_your_casts(unit.node),
                holder=base if kind == "static" else None,
                unit=unit,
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
        self._settle_afters()
        self._carry_granting_waits()
        self._carry_result_waits()
        self._align()
        self._card()
        self._keywords()
        return TreeTerms(
            self.records,
            self.payments,
            self.index,
            self.nodes,
            frozenset(self.result_carried),
        )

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
            if ptag in r.GRANTED_ABILITY_TAGS and field == "definition":
                nested = "static" if r.is_static_def(node) else "granted_ability"
            elif ptag in r.GRANTED_TRIGGER_TAGS and field == "trigger":
                nested = "granted_trigger"
            elif ptag == "CreateEmblem" and field == "triggers":
                nested = "emblem_trigger"
            elif r.is_static_def(node):
                nested = "static"
        if nested:
            granted_by = ctx.holder
            ctx = _Ctx(
                node,
                key,
                nested,
                cast_by_you=nested in _TRIGGER_KINDS and watches_your_casts(node),
                pruned=ctx.pruned,
                holder=key if nested == "static" else None,
                unit=ctx.unit,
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
        walked: set[int] | None = None
        for name, child in _children(node):
            # a child of a field the shared effect walk descends
            # (``reads.EFFECT_WALK_FIELDS``) that it skips is a pruned arm
            if walked is None and name in r.EFFECT_WALK_FIELDS and not ctx.pruned:
                walked = {
                    id(item)
                    for _f, _i, item in r.effect_child_items(
                        node, cast_by_you=ctx.cast_by_you
                    )
                }
            sub = self._child_ctx(node, name, child, ctx, walked or set())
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
        if name == "unless_pay" and isinstance(child, TypedMirrorNode):
            # what the payer may do instead (CR 118.12a: "[Do something]
            # unless [a player does something else]" means "[A player may do
            # something else]. If [that player doesn't], [do something]"): an
            # effect written as the "unless" cost is that player's option
            # taken ("unless that creature's controller has Blazing Salvo
            # deal 5 damage to them")
            trigger = node is ctx.root and ctx.kind in _TRIGGER_KINDS
            clause = getattr(node, "execute", None) if trigger else node
            acting = getattr(clause, "effect", None)
            who = self._payer(ctx, acting, child)
            written: Written = "unless_trigger" if trigger else "unless_instruction"
            return dataclasses.replace(
                ctx, arm=(*ctx.arm, _dec(who, "unless", "taken", written))
            )
        if tag in ("MayCost", "Optional") and name == "decline":
            return dataclasses.replace(
                ctx, arm=(_dec("you", "may", "declined", "replacement"),)
            )
        if name == "on_decline":
            who = self._offered(ctx, node)
            return dataclasses.replace(
                ctx, arm=(_dec(who, "may", "declined", "on_decline"),)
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
        if ctx.pruned or name not in r.EFFECT_WALK_FIELDS:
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
            gives = root.gives_up if key in root.gives_up else (*root.gives_up, key)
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
    ) -> Terms:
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
        if granted_by is not None:
            self.granted[ctx.key] = granted_by
        if grant is not None:
            conditions.extend(
                dataclasses.replace(c, placed="granting") for c in grant.conditions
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
                cost_unplaced = self._give(
                    cost,
                    self._sub(ctx.key, "cost"),
                    ("activation", "mandatory"),
                    gives,
                    unplaced,
                )
        is_trigger = ctx.kind in _TRIGGER_KINDS
        if is_trigger and getattr(root, "optional", None) is True:
            decides.append(
                _dec(self._trigger_may(ctx, root), "may", "taken", "trigger")
            )
        tax = getattr(root, "unless_pay", None)
        # a trigger's own "unless"; a spell's or an activated ability's sits
        # on its first clause, the root wrapper (read per instruction)
        if is_trigger and isinstance(tax, TypedMirrorNode):
            who = self._payer(
                ctx, getattr(getattr(root, "execute", None), "effect", None), tax
            )
            decides.append(_dec(who, "unless", "declined", "unless_trigger"))
            if who == "you":
                self._give(
                    getattr(tax, "cost", None),
                    self._sub(ctx.key, "unless_pay", "cost"),
                    ("resolution", "optional"),
                    gives,
                    unplaced,
                )
        mode = getattr(root, "mode", None)
        if ctx.kind == "replacement" and tag_of(mode) in ("Optional", "MayCost"):
            decides.append(_dec("you", "may", "taken", "replacement"))
            cost = getattr(mode, "cost", None)
            if isinstance(cost, TypedMirrorNode):
                self._give(
                    cost,
                    self._sub(ctx.key, "mode", "cost"),
                    ("resolution", "optional"),
                    gives,
                    unplaced,
                )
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
            gives.extend(self._keyword_payment(keyword, what, "resolution", "optional"))
        cond = _of_its_line(getattr(root, "condition", MISSING))
        placed: Placed | None = None
        if is_trigger:
            placed = "intervening"
        elif ctx.kind == "replacement":
            placed = "replacement"
        elif ctx.kind == "static":
            placed = "static"
        tier = _station_tier(self.tree, cond) if ctx.kind == "trigger" else None
        if tier is not None:
            # the station static the trigger exists under (CR 722.2a)
            cond, placed = tier, "granting"
        elif is_trigger and trigger_event(cond):
            placed = None  # the trigger's event, not an intervening "if"
        if placed is not None and r.present(cond) and not _is_not_terms(cond):
            got, more = self._condition(root, root, cond, placed)
            conditions.extend(got)
            conditions.extend(_unplaced_held(cond, placed, unplaced=bool(more)))
            unplaced.extend(more)
            if _is_mode_as_entered(cond):
                choices.append(self._label_choice(ctx))
            if _won(cond):
                outcomes.append(_WON)
        for restriction in r.list_field(root, "activation_restrictions"):
            inner = restriction_condition(restriction)
            if inner is MISSING:
                continue
            if inner is None:
                unplaced.append("an activation restriction with no condition")
                continue
            for part in restriction_parts(inner):
                got, more = self._condition(root, root, part, "restriction")
                conditions.extend(got)
                conditions.extend(
                    _unplaced_held(part, "restriction", unplaced=bool(more))
                )
                unplaced.extend(more)
        decides.extend(_label_deciders(choices))
        if ctx.kind == "static":
            outcomes.extend(self._static_outcome(root))
        out = self.records[ctx.key] = Terms(
            role="static" if ctx.kind == "static" else "ability",
            ability=ctx.key,
            decides=tuple(decides),
            gives_up=tuple(gives),
            conditions=tuple(conditions),
            outcome=tuple(outcomes),
            choice=tuple(dict.fromkeys(choices)),
            unplaced=tuple(dict.fromkeys(unplaced)),
        )
        if payments is None:
            for key in gives:
                if key.path[: len(ctx.key.path) + 1] == (*ctx.key.path, "cost"):
                    self.records[key] = Terms(
                        role="cost",
                        ability=ctx.key,
                        gives_up=out.gives_up,
                        conditions=out.conditions,
                        unplaced=(cost_unplaced[key],) if key in cost_unplaced else (),
                    )
        return out

    @staticmethod
    def _label_choice(ctx: _Ctx) -> Choice:
        """Who chose the label a ``ChosenLabelIs`` asks about: the controller
        as the permanent entered (a free choice, ``mode_as_entered``: "As this
        Siege enters, choose Khans or Dragons" — Outpost Siege, a replacement
        of its own with no chooser), or an opponent the ability itself has
        choose it ("When you set this scheme in motion, target opponent chooses
        self or others. If that player chooses self, the player sacrifices two
        creatures of their choice." — Feed the Machine: phase's ``Choose`` in
        the same ability with a ``chooser`` naming an opponent,
        ``reads.OPPONENT_CHOOSERS``), that player's decision
        (:func:`_label_deciders`)."""
        for node in r.iter_typed_nodes(ctx.root):
            if tag_of(node) == "Choose" and r.chooser_tag(node) in r.OPPONENT_CHOOSERS:
                return Choice("label", "another")
        return Choice("mode_as_entered", "you")

    def _trigger_may(self, ctx: _Ctx, root: object) -> Who:
        """Whose option an optional trigger's "may" is (CR 603.5: "Some
        triggered abilities' effects are optional (they contain 'may' …)"):
        where phase also writes it on the trigger's first clause, the one
        option that clause offers (:meth:`_option_decider`: "Whenever a player
        casts a spell, they may pay {1}" — Horn of Plenty, each player's;
        "they may pay {2}" on each opponent's turn — Jace, Multiverse
        Architect, an opponent's); else the controller's."""
        head = getattr(root, "execute", None)
        if (
            isinstance(head, TypedMirrorNode)
            and getattr(head, "optional", None) is True
        ):
            return self._option_decider(ctx, head).who
        return "you"

    def _who(self, ctx: _Ctx, node: object, slot: object) -> Who:
        """Who a player slot of an instruction names, as the shared read
        says (``reads.instruction_player``: the wrapper's actor, then the
        slot; a trigger's "that player"): an option another player decides
        for you ("target opponent may have you draw" — Palantír of Orthanc)
        is theirs."""
        if ctx.unit is None:
            return "you"
        if slot is None and tag_of(node) == "Sacrifice":
            # who sacrifices is the controller of what is sacrificed (CR
            # 701.21a: "A player can't sacrifice … a permanent they don't
            # control"): "that player may sacrifice a creature" on each
            # player's upkeep — Pillar Tombs of Aku
            actor = sacrifice_actor(ctx.unit, cast("TypedMirrorNode", node), rules=True)
            who: Who = _SACRIFICER_WHO.get(actor, "another")
            return self._departs(ctx, node, who)
        player = r.instruction_player(ctx.unit, ctx.root, node, slot, self.tree)
        return "another" if player.opponent_decides else _SIDE_WHO[player.side]

    def _offered(self, ctx: _Ctx, node: object, wrapper: object = None) -> Who:
        """Who a "may" on ``node`` is offered to, which is who decides it (not
        always who performs it): the player its clause names as its own
        (:func:`_offer_slot`: "that player may pay {2}", "defending player
        may", "The first player may"), read by the shared player read
        (:meth:`_who`); a sacrifice's player where the text gives the option
        to the player who sacrifices, named back ("that player may sacrifice
        a creature" — Pillar Tombs of Aku; "that permanent's controller may
        sacrifice a land" — Chain of Vapor: CR 701.21a, a player sacrifices
        only what they control); else the controller's, whoever acts: "you
        may look at the top card of target opponent's library" (Precognition),
        "you may have target opponent sacrifice a creature"
        (:data:`_TARGETED_SACRIFICERS`: Predatory Nightstalker). An "any
        player may" and a named player's "may" are read where the wrapper
        writes them (:meth:`_option_decider`)."""
        slot = _offer_slot(node, wrapper)
        if slot is None and r.its_controllers(node):
            named = self._object_controller(ctx)
            if named is not None:
                return named
        if (
            slot is None
            and tag_of(node) == "Sacrifice"
            and r.filter_controller(getattr(node, "target", None))
            in _TARGETED_SACRIFICERS
        ):
            return "you"
        return self._who(ctx, node, slot)

    def _payer(self, ctx: _Ctx, effect: object, tax: object) -> Who:
        """Who pays an "unless" on ``effect``'s clause or ability: the payer
        slot, read by the shared player read (Rhystic Study's "that player"
        is the opponent who cast). It departs from that read in three cases.
        The controller of the object the instruction itself targets is that
        object's, not the event's: "Whenever Combustion Man attacks, destroy
        target permanent unless its controller has Combustion Man deal damage
        to them" (:meth:`_object_controller`). Next (:meth:`_departs`), where
        it names you but ``reads.effect_decided_by_another`` says another
        player pays ("unless that player sacrifices a creature" for each
        opponent — Acererak the Archlich; "unless they pay {1}" of a source an
        opponent controls — Elesh Norn; "unless its controller pays 2 life" —
        Giant Albatross: the census's flag L46), the payer is another player:
        ``instruction_player`` reads the controller of an object the trigger
        watches as that object's side, which the payer of an "unless" is not.

        Last, a payer phase writes ``AllPlayers`` (:data:`ANY_PAYERS`) is
        any player who chooses to pay, not each player in turn: "Unless any
        player pays {2}, search your library for a card" (Rhystic Tutor),
        "destroy that land unless any player pays 1 life" (Cleansing). One
        payment by any player stops the instruction, and an opponent can
        always make it, so the record names any player (``any_player``), as
        it names "any player may" (:meth:`_option_decider`)."""
        payer = getattr(tax, "payer", None)
        if tag_of(payer) in ANY_PAYERS:
            return "any_player"
        if (
            tag_of(payer) == "ParentTargetController"
            and tag_of(getattr(effect, "target", None)) in r.OBJECT_FILTER_TAGS
            and (named := self._object_controller(ctx)) is not None
        ):
            return named
        who = self._who(ctx, effect, payer)
        return self._departs(ctx, effect, who, tax=tax)

    def _departs(
        self, ctx: _Ctx, effect: object, who: Who, *, tax: object = None
    ) -> Who:
        """Where the record's ``who`` departs from the shared player reads
        because the read names you and the text names another player (census
        flag L46; the record's other departures: a payer named any player,
        :meth:`_payer`; a declared player read at the clause that declares
        it, :func:`_declared`):

        * the payer of an "unless" where ``reads.effect_decided_by_another``
          says another player pays but ``reads.instruction_player`` reads
          the controller of an object the trigger watches as that object's
          side ("for each opponent, you create a 2/2 … unless that player
          sacrifices a creature" — Acererak the Archlich; "that source's
          controller loses 2 life unless they pay {1}" — Elesh Norn;
          "unless its controller pays 2 life" — Giant Albatross);
        * a sacrifice of a permanent the filter says another player controls
          where ``reads.sacrifice_actor`` keeps a spell's or an
          activated ability's "that permanent's controller may sacrifice a
          land" as yours for the edict lanes (CR 701.21a: "A player can't
          sacrifice … a permanent they don't control"): the controller of an
          object the ability names where the filter names one
          (``reads.OBJECT_CONTROLLER_TAGS``: "Return target nonland permanent
          to its owner's hand. Then that permanent's controller may sacrifice
          a land of their choice." — Chain of Vapor, whose target may be the
          controller's own permanent, read as the record reads Chain of
          Silence's "That creature's controller may sacrifice a land of their
          choice."), else another player."""
        if who != "you":
            return who
        if tax is not None:
            return "another" if r.effect_decided_by_another(ctx.root, effect) else who
        target = getattr(effect, "target", None)
        if tag_of(target) in r.PLAYER_BACK_REFERENCES:
            # "Its controller may sacrifice it" (Star Athlete): the object the
            # ability targets, sacrificed by its controller (CR 701.21a); an
            # "it" no target of the ability names keeps the reading below
            # ("you may sacrifice it" of the creature a trigger watches —
            # Gorbag of Minas Morgul)
            named = self._object_controller(ctx)
            if named is not None:
                return named
        controller = r.filter_controller(target)
        if controller in (None, "You"):
            return who
        return (
            "target_controller" if controller in r.OBJECT_CONTROLLER_TAGS else "another"
        )

    @staticmethod
    def _object_controller(ctx: _Ctx) -> Who | None:
        """The controller of the object the ability names (its first object
        target, ``reads.root_target_filter``, which ``ParentTarget`` and
        ``ParentTargetController`` resolve through): you where the filter names
        your permanents, another player where an opponent's ("For each
        opponent, choose up to one target artifact or enchantment that player
        controls. For each permanent chosen this way, its controller may exile
        it." — Disorienting Choice), else the controller of that object, who
        may be you ("Choose another target creature. Its controller may exile
        it with an aegis counter on it." — Livio, Oathsworn Sentinel). ``None``
        where the ability targets no object."""
        found = r.root_target_filter(ctx.unit) if ctx.unit is not None else None
        if found is None:
            return None
        side = r.filter_controller_side(found)
        if side == "you":
            return "you"
        return "another" if side == "opponents" else "target_controller"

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
        # the ability root's own record (its job runs before its instructions')
        held = self.records[ctx.key]
        declined = {d.written for d in ctx.arm if d.arm == "declined"}
        # a declined arm is the option not taken: not its "you may" taken,
        # nor what taking it gives up (a replacement's MayCost); the
        # trigger's own "you may" is placed at the end (one option, once)
        trigger_may = [d for d in held.decides if d.written == "trigger"]
        decides: list[Decider] = [
            *(
                d
                for d in held.decides
                if d.written not in declined and d.written != "trigger"
            ),
            *ctx.arm,
        ]
        conditions: list[Condition] = list(held.conditions)
        gives_up: list[TermsKey] = [
            k
            for k in held.gives_up
            if not (
                "replacement" in declined
                and k.path[: len(ctx.key.path) + 2] == (*ctx.key.path, "mode", "cost")
            )
        ]
        unplaced: list[str] = [ctx.pruned] if ctx.pruned else []
        choice: list[Choice] = [*held.choice]
        if ctx.pile is not None:
            choice.append(ctx.pile)
        wrapper = (
            owner
            if tag_of(owner) is None and isinstance(owner, TypedMirrorNode)
            else None
        )
        chain = r.gating_wrappers(root, node)
        done = self._done_wrapper(wrapper, chain)
        delayed = False
        if done is None and r.effect_is_delayed(root, node):
            # an "if you do" on the clause that creates the delayed trigger
            # this instruction is in reaches it ("If the player does, they
            # draw a card at the beginning of the next end step" — Horn of
            # Plenty; CR 603.7a)
            done = self._done_wrapper(
                wrapper, r.gating_wrappers(root, node, delayed=True)
            )
            delayed = done is not None
        # who decides
        if getattr(node, "optional", None) is True or isinstance(
            getattr(node, "on_decline", None), TypedMirrorNode
        ):
            # an effect's own "you may" (phase's effect-level ``optional``, or
            # an option whose decline has an arm: "you may reveal … If you
            # don't" — Port Town)
            who = self._offered(ctx, node, wrapper)
            decides.append(_dec(who, "may", "taken", "instruction"))
        if getattr(node, "up_to", None) is True:
            # "You may reveal an artifact card from among them and put it into
            # your hand" (Faerie Mechanist): phase's effect-level ``up_to``, a
            # choice of how many of the cards to take, none among them
            who = self._offered(ctx, node, wrapper)
            decides.append(_dec(who, "may", "taken", "up_to"))
        cnode = (
            next((c for c in unit.effects if c.node is node), None)
            if tag_of(node) == "Unimplemented"
            else None
        )
        if cnode is not None and r.picked_by_an_opponent(unit, cnode):
            # the opponent who picked the permanents it reaches, any number
            # of them, none among them
            decides.append(_dec("another", "chooses", "taken", "picked"))
        keyword = KEYWORD_DELIVERIES.get(tag_of(node) or "")
        if keyword is not None:
            # the keyword's own optional cost, paid as the spell was cast
            kw_decides, kw_gives = self._keyword_terms(keyword)
            decides.extend(kw_decides)
            gives_up.extend(kw_gives)
        if wrapper is not None:
            if (
                getattr(wrapper, "optional", None) is True
                or isinstance(getattr(wrapper, "optional_for", None), str)
                or _cast_for_another_price(node)
            ):
                decides.append(self._option_decider(ctx, wrapper))
            tax = getattr(wrapper, "unless_pay", None)
            if (
                not isinstance(tax, TypedMirrorNode)
                and ctx.kind not in _TRIGGER_KINDS
                and isinstance(getattr(root, "unless_pay", None), TypedMirrorNode)
                and any(w is root for w in chain.wrappers)
            ):
                # a spell's or an activated ability's "unless" on its first
                # clause, carried down its own sentence only (the chain
                # reaches the root with no new sentence between): "Counter
                # target spell unless its controller pays {1}. You create a
                # 1/1 colorless Eldrazi Scion creature token." (Abstruse
                # Interference; the ruling: "You get the Eldrazi Scion even if
                # the controller of the spell pays {1}") is a token whatever
                # that player does (CR 118.12a: "[Do something] unless [a
                # player does something else]" binds the payment to its own
                # "[do something]"). ``reads.effect_decided_by_another``, the
                # lanes' read, still carries it to every instruction.
                carried_tax = getattr(root, "unless_pay", None)
                if isinstance(carried_tax, TypedMirrorNode):
                    decides.append(
                        _dec(
                            self._payer(
                                ctx, getattr(root, "effect", node), carried_tax
                            ),
                            "unless",
                            "declined",
                            "unless_instruction",
                            carried=True,
                        )
                    )
            if isinstance(tax, TypedMirrorNode):
                who = self._payer(ctx, node, tax)
                decides.append(_dec(who, "unless", "declined", "unless_instruction"))
                if who == "you":
                    self._give(
                        getattr(tax, "cost", None),
                        self._sub(self.index[id(wrapper)], "unless_pay", "cost"),
                        ("resolution", "optional"),
                        gives_up,
                        unplaced,
                    )
            if r.counted_takers(wrapper) == "Opponent":
                # repeated once for each opponent who took the option: each
                # opponent decides whether their repetition happens
                decides.append(_dec("another", "may", "taken", "counted"))
            if r.present(getattr(wrapper, "target_chooser", MISSING)):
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
        own = None if theirs else self._resolving_payment(key, node, wrapper, ctx)
        if own is not None:
            gives_up.append(own)
        # conditions
        got, more, modes, won = self._conditions(ctx, node, wrapper, chain)
        conditions.extend(got)
        unplaced.extend(more)
        choice.extend(modes)
        decides.extend(_label_deciders(modes))
        if self.optional_cast and any(
            "AdditionalCostPaid" in c.leaf for c in conditions
        ):
            gives_up.extend(self.optional_cast)
        if tag_of(node) == "CastFromZone":
            self._cast_terms(node, key, conditions, gives_up, unplaced)
        parked = {
            (a.kind, a.arm)
            for a in r.effect_arms(root).get(id(node), ())
            if r.parked_arm(a)
        }
        if ("otherwise", "taken") in parked:
            # the "if" phase drops before a parked "Otherwise"
            # (``reads.parked_otherwise_weighed``): a condition the record
            # cannot place, on the arm it gives
            conditions.append(
                Condition("unread", UNREAD_CONDITION, "game", "clause", "open")
            )
        if r.waits_on_the_named_death(root, node):
            conditions.append(
                Condition("action_this_turn", DIES_LATER, "game", "delayed", "open")
            )
        for mark in self.unread.get(id(node), ()):
            if mark == UNREAD_CONDITION and any(kind == "flip" for kind, _ in parked):
                # after a parked "Otherwise" that is a coin flip's other
                # outcome (``reads.parked_flip_otherwise``) the mark is the
                # lost flip, weighed at its half: no condition
                continue
            # the recovery stage's "a condition" after a parked "Otherwise" is
            # that "if" turned over: the arm's own flipped condition, which
            # the outcome weighs (:func:`weighed_otherwise`)
            placed: Placed = (
                "otherwise_of"
                if ("otherwise", "rest") in parked and mark == UNREAD_CONDITION
                else "unread"
            )
            conditions.append(Condition("unread", mark, "game", placed, "open"))
        after = self._after(ctx, done) if done is not None else None
        if after is not None and delayed:
            after = dataclasses.replace(after, delayed=True)
        if after is not None and after.relation == "did_not":
            # the "if you don't" arm of the first clause's own option is not
            # gated by that clause's condition: where it fails the option is
            # not taken and the arm happens ("you may pay {1}{G} if this
            # permanent is attached to a creature you control. If you do,
            # create a token that's a copy of that creature. If you didn't
            # create a token this way, create a 1/1 green Insect creature
            # token." — Springheart Nantuko; WHERE-PUT: a condition gates the
            # clause it opens)
            first = getattr(root, "execute", None) or root
            if after.on == self.index.get(id(getattr(first, "effect", None))):
                conditions = [c for c in conditions if c.placed != "first_clause"]
        if after is not None and after.on is None:
            unplaced.append(UNPLACED_AFTER)
        if not self._own_option(root, decides, after):
            decides.extend(trigger_may)
        outcome = [*held.outcome, *self._outcomes(root, node, unit)]
        outcome.extend(_WON for _ in won)
        choice.extend(self._modes(ctx, node, unit))
        self.instructions[key] = (ctx, node)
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

    @staticmethod
    def _own_option(root: object, decides: list[Decider], after: After | None) -> bool:
        """Whether the trigger's "you may" (CR 603.5: "Some triggered
        abilities' effects are optional (they contain 'may' …)") is recorded
        on this instruction already, or waited on: one option is recorded
        once. phase also writes the trigger's "may" on its first clause
        ("you may sacrifice another creature" — Ziatora, the Incinerator: the
        trigger and the clause both ``optional``), which records it, its
        sentence carries it, and an "if you do" / "if you don't" / "when you
        do" waits on it (:class:`After`, the design's §4.2: the option's own
        terms give the meaning); an instruction with an option of its own
        holds that one."""
        head = getattr(root, "execute", None)
        return (
            getattr(head, "optional", None) is True
            or (after is not None and after.on is not None)
            or any(d.how == "may" and d.arm == "taken" for d in decides)
        )

    def _option_decider(self, ctx: _Ctx, wrapper: object) -> Decider:
        """Who decides the "you may" on ``wrapper``: the players it is offered
        to, where the wrapper writes the offer (``reads.effect_offered_to``:
        "any player may", "any opponent may"; ``optional_player``: a named
        player's "that player may"), else where its clause names the player
        (:meth:`_offered`: the clause's actor, a payment's payer, the player
        who sacrifices named back), else the controller's."""
        effect = getattr(wrapper, "effect", None)
        offered = (
            r.effect_offered_to(ctx.root, effect)
            if isinstance(effect, TypedMirrorNode)
            else None
        )
        if offered is not None:
            who: Who = "any_player" if offered == r.ANY_PLAYER_SCOPE else "another"
            return _dec(who, "may", "taken", "offered")
        named = getattr(wrapper, "optional_player", MISSING)
        if r.present(named):
            return _dec(
                self._who(ctx, effect, _declared(named, effect, ctx.root)),
                "may",
                "taken",
                "named_player",
            )
        return _dec(
            self._offered(ctx, effect, wrapper),
            "may",
            "taken",
            "instruction",
        )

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
        self, key: TermsKey, node: object, wrapper: object, ctx: _Ctx
    ) -> TermsKey | None:
        """What an instruction gives up as it resolves (CR 118.12: "The action
        [do something] is a cost, paid when the spell or ability resolves"): a
        ``PayCost``'s cost, or an action a later "if you do" asks about (a
        cost leaf kind's, :func:`_what`, or one no cost leaf kind names,
        :func:`_action_what`; of a "you may X or Y", phase's ``ChooseOneOf``,
        each branch's, held as one of them: "You may discard a card or
        sacrifice a land. If you do" — Highway Robbery); only where the
        controller is the one who pays it (another player's payment gives up
        nothing of theirs: "defending player sacrifices a creature of their
        choice. If they do" — Gisa's Favorite Shovel)."""
        root = ctx.root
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
        if not self._asked_about(wrapper) or isinstance(
            getattr(wrapper, "unless_pay", None), TypedMirrorNode
        ):
            # an instruction under an "unless" happens where its payer
            # declines to pay: what it does is no cost of what waits on the
            # payment (recover: "you may pay {2}{U}{U}. If you do, return this
            # card from your graveyard to your hand. Otherwise, exile this
            # card." — Controvert, phase's exile "unless you pay"; CR 118.12a)
            return None
        if tag_of(node) == "ChooseOneOf":
            return self._one_of_payment(key, node, ctx)
        what = _event_object(ctx, node) or _what(node) or _action_what(ctx, node)
        if what is None:
            return None
        reason = self._payment(key, node, "resolution", surface, what)
        return key if not reason else None

    def _one_of_payment(
        self, key: TermsKey, node: object, ctx: _Ctx
    ) -> TermsKey | None:
        """The payments of a resolving "X or Y" of the controller's (phase's
        ``ChooseOneOf``), one per branch that gives something up, each held
        ``one_of`` (the surface a ``OneOf`` cost leaf's are held at), keyed
        under the instruction; the first, else ``None``. A branch that gives
        up nothing makes the choice no payment (none written)."""
        branches = [getattr(b, "effect", None) for b in r.list_field(node, "branches")]
        whats = [_what(e) or _action_what(ctx, e) for e in branches]
        if not branches or any(w is None for w in whats):
            return None
        first: TermsKey | None = None
        for i, (effect, what) in enumerate(zip(branches, whats, strict=True)):
            pkey = self._key(effect, self._sub(key, "branches", i, "effect"))
            if not self._payment(pkey, effect, "resolution", "one_of", what):
                first = first or pkey
        return first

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
        if tag_of(node) in PLAYER_ACTIONS:
            # the player who acts is the target ("that player discards a card
            # at random. If the player does" — Skullknocker Ogre: the damaged
            # opponent's discard, no payment of yours)
            return tag_of(target) in (None, "Controller", "You")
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
        """Every condition that reaches ``node`` where the text puts it: the
        clauses of its sentence (``reads.gating_wrappers``) and its ability's
        first clause, each where the as-written condition read
        (``reads.gating_reads``, ADR-0070's amendment "a condition is read
        where the text puts it") reaches the instruction. A spell's or an
        activated ability's first clause gates only its own sentence ("Raid —
        If you attacked this turn, you may pay {U} rather than pay this
        spell's mana cost. Counter target spell." — Admiral's Order) and not
        where it checks only its own instruction ("Counter target instant
        spell if it's blue. Draw a card …" — Burnout; "Put a +1/+1 counter on
        target creature you control if it's legendary. Then it fights …" —
        Ancient Animus). A zone fact on the ability's first clause is kept,
        settled (the read drops it as no condition)."""
        root = ctx.root
        counted = self.counted
        written = {
            id(cond)
            for _s, cond, _h in r.gating_reads(
                root,
                node,
                as_written=True,
                otherwise=True,
                chosen_zones=counted["chosen_zones"],
                met_scopes=counted["met_scopes"],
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
        elif ctx.kind not in _FIRST_CLAUSE_HELD:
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
            if (
                r.present(cond)
                and not _is_not_terms(cond)
                and self._reaches(root, node, holder, placed, cond, written)
            ):
                got, more = self._condition(
                    root,
                    holder,
                    cond,
                    placed,
                    subject=node,
                    flipped=placed == "otherwise_of",
                    unit=ctx.unit,
                )
                out.extend(got)
                unplaced.extend(more)
                if _is_mode_as_entered(cond):
                    choices.append(self._label_choice(ctx))
                if _won(cond):
                    won.append(cond)
            if placed not in ("clause", "carried", "otherwise_of"):
                continue  # a scope reaches only its own sentence
            scope = r.scope_condition(holder)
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
                    )
                )
        if ctx.unit is not None and self._targets_some_games_hold(ctx.unit):
            # "that player chooses target player who controls more lands than
            # they do and is their opponent" (Oath of Lieges): a target only
            # some games hold, a condition of the game's on every instruction
            # of the ability (CR 603.3d: with no legal choice "the ability is
            # simply removed from the stack")
            out.append(
                Condition("target_or_event", "ControlsCount", "game", "target", "open")
            )
        return out, unplaced, choices, won

    def _targets_some_games_hold(self, unit: AbilityUnit) -> bool:
        """Whether an instruction of ``unit`` chooses a target only some games
        hold (``reads.target_some_games_hold``), once a unit."""
        found = self.some_games.get(id(unit))
        if found is None:
            found = any(r.target_some_games_hold(c.node) for c in unit.effects)
            self.some_games[id(unit)] = found
        return found

    @staticmethod
    def _reaches(
        root: object,
        node: object,
        holder: object,
        placed: Placed,
        cond: object,
        written: set[int],
    ) -> bool:
        """Whether a clause's condition reaches the instruction by the text:
        its own clause's always; another clause's where the as-written read
        (``written``) reaches it; a zone fact on the first clause, settled.

        THE ONE PLACE the record's conditions depart from that read (census
        flag L47): the condition of an ability's first clause carried to an
        instruction of its own sentence reaches it, where the read takes a
        kicker's or a bargain's rider, a test of the target or a clause
        phase left unparsed for a check of the first instruction alone
        (``reads.gating_reads``' own-instruction exemption): "If target
        attacking creature token is the chosen type, put three +1/+1
        counters on it and it gains deathtouch until end of turn" (A Killer
        Among Us); "If this spell was bargained, look at the top four cards
        …, then put up to two of them back …" (Rowan's Grim Search); "If you
        control Equipment named …, create Kaldra …" (Helm of Kaldra). An
        "instead" arm is not reached: it replaces the clause the condition
        checks ("Destroy that creature if it has mana value 4 or less
        instead if …" — Fatal Push; Anoint with Affliction)."""
        if placed == "clause" or id(cond) in written:
            return True
        if placed == "first_clause":
            return r.is_zone_fact(root, cond)
        return (
            placed == "carried"
            and holder is root
            and not any(
                a.kind == "instead" for a in r.effect_arms(root).get(id(node), ())
            )
        )

    def _condition(
        self,
        root: object,
        holder: object,
        cond: object,
        placed: Placed,
        *,
        subject: object = None,
        flipped: bool = False,
        unit: AbilityUnit | None = None,
    ) -> tuple[list[Condition], list[str]]:
        """One condition as :class:`Condition` rows, with what the record
        cannot place. An "if you do" is the instruction's :class:`After`, a
        mode chosen as it entered a :class:`Choice`, "if you win" an
        :class:`Outcome`; none of them a row. How another player guessed is a
        condition of theirs (:func:`_guessed`): the two outcomes of one guess
        exclude each other, but the record holds no :class:`Outcome` for them,
        so no number weighs them as one (each arm reads its condition)."""
        if _guessed(cond):
            leaf = condition_leaf(cond)
            return [
                Condition("random_or_revealed", leaf, "another", placed, "open")
            ], []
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
            elif placed == "restriction" and (
                met_as_it_enters(self.tree, part) or r.met_by_its_cost(root, part)
            ):
                # met by the card's own free choice as it enters, or by every
                # use that pays the ability's cost: no condition
                settled = "always"
            elif (
                r.met_by_own_pick(root, part)
                or r.met_by_its_own_event(self.tree, root, part)
                or r.met_by_its_printed_type(self.tree, part)
                or (
                    placed == "static"
                    and part is cond
                    and r.names_whose_turn_only(part)
                )
            ):
                # the controller's own pick of the target it checks, a free
                # choice read at its best ("If that's another creature" —
                # backup), what the event the number counts always is
                # ("When Harold and Bob dies, if it was a creature"), or a
                # type the card prints ("If Kellan is a Scout"), or a static's
                # whole condition on whose turn it is (G96): no condition,
                # here and on what it grants
                settled = "always"
            else:
                held = r.cast_held(root, part, self.counted["chosen_zones"])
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
                    _read_as(
                        part,
                        placed,
                        whole=part is cond,
                        unit=unit,
                        sized=placed == "clause"
                        and r.instead_sizes_alone(root, holder),
                    ),
                )
            )
        return out, unplaced

    def _after(self, ctx: _Ctx, found: tuple[object, Relation]) -> After:
        """What an "if you do" waits on."""
        root = ctx.root
        wrapper, relation = found
        start = self._chain_root(root, wrapper)
        option = r.choice_before(start, wrapper)
        waits: WaitsOn = "free_option"
        decider: Who | None = "you"
        if option is None:
            option, waits, decider = self._referent(start, wrapper)
        elif (tag_of(option) or "") in UNPLACED_COSTS and relation != "did_not":
            # an option phase could not parse ("you may sacrifice another
            # creature or a token. When you do" — Old Man Willow) is no
            # instruction the record can read: what taking it gives up, if
            # anything, is unknown, as a mandatory one's is
            # (:meth:`_mandatory_referent`). Declining it gives up nothing
            # whatever it is ("you may compliment that player on their game
            # play. If you don't, sacrifice this creature." — Miss Demeanor):
            # an "if you don't" keeps its free decline
            waits, decider = "unknown", None
        okey = self.index.get(id(option)) if option is not None else None
        payment = None
        if waits == "mandatory" and relation == "did" and _taken_off(option, wrapper):
            waits, decider = "free_option", "you"
        if waits == "mandatory" and option is not None:
            waits, decider, payment = self._mandatory_referent(ctx, option)
        if (
            payment is None
            and okey is not None
            and option is not None
            and decider in ("you", None)
            and waits in ("free_option", "mandatory")
        ):
            owner = r.find_owner_wrapper(root, option)
            pkey = self._resolving_payment(okey, option, owner, ctx)
            payment = self.payments.get(pkey) if pkey is not None else None
        if payment is not None and waits == "free_option":
            # "you may pay …" (a ``PayCost``), or an action that gives
            # something up ("you may sacrifice a land")
            waits = "payment" if tag_of(option) == "PayCost" else "action"
        if (
            relation == "did_not"
            and decider == "you"
            and waits in ("free_option", "action")
            and not r.free_decline(root, wrapper)
        ):
            # an option another player has on their own turns ("that player
            # may sacrifice a creature. If that player doesn't" on each
            # player's upkeep — Pillar Tombs of Aku): ``reads.free_decline``;
            # whose exactly is the option's own record (:meth:`_settle_afters`)
            waits, decider = "free_option", "another"
            payment = None
        what = (payment.what,) if payment is not None else ()
        supply = (payment.supply,) if payment is not None else ()
        if (
            payment is None
            and waits == "mandatory"
            and option is not None
            and self._gives_up_itself(ctx, option)
        ):
            what = ("the_card",)
        return After(okey, relation, waits, what, supply, decider)

    def _gives_up_itself(self, ctx: _Ctx, option: object) -> bool:
        """Whether a mandatory instruction an "if you do" asks about, which
        holds no payment of its own, gives up the card itself: it acts on the
        card (``SelfRef``, or an "it" the shared anaphora walk places nowhere
        on an ability that watches no other object: "At the beginning of
        your end step, if this creature attacked this turn, return it to its
        owner's hand. If you do" — Riders of the Mark) and moves it to a zone
        other than the battlefield, turns it over ("convert Soundwave. If you
        do" — Soundwave, Superior Captain: phase's ``Transform``; CR 701.28a,
        a convert follows the transform rules), or returns it to the
        battlefield where an earlier clause of its sentence gave it up
        ("exile Liliana, Heretical Healer, then return her to the battlefield
        transformed under her owner's control. If you do" — the exile is the
        card's own payment, :func:`_action_what`). The owner's ruling on "Do
        X. If you do, Y" with X mandatory: "Giving up the card itself is
        always payable and is no condition" (:func:`paid_mandatory`)."""
        target = getattr(option, "target", None)
        if tag_of(target) == "ParentTarget":
            if not _bare_it(ctx, option) or (
                ctx.kind in _TRIGGER_KINDS and _watches_another(ctx)
            ):
                return False
        elif tag_of(target) != "SelfRef":
            return False
        tag = tag_of(option) or ""
        if tag == "Transform":
            return True
        if tag not in _MOVES:
            return False
        if getattr(option, "destination", None) != "Battlefield":
            return True
        chain = r.gating_wrappers(ctx.root, option)
        return any(
            (key := self.index.get(id(getattr(w, "effect", None)))) is not None
            and (paid := self.payments.get(key)) is not None
            and paid.what == "the_card"
            for w in chain.wrappers[1:]
        )

    def _mandatory_referent(
        self, ctx: _Ctx, option: object
    ) -> tuple[WaitsOn, Who | None, Payment | None]:
        """What an "if [a player] does" refers to where the instruction before
        it is no option of its own: an "unless" on that instruction (CR
        118.12a: "[Do something] unless [a player does something else]" means
        "[A player may do something else]. If [that player doesn't], [do
        something]") makes it the payer's option, so "If they do" asks whether
        the payer paid ("Counter target spell unless its controller pays {2}.
        If they do, you create a Lander token." — Divert Disaster: another
        player's option, no payment of yours; recover's "exile it unless you
        pay": your payment); an instruction phase could not parse
        (:data:`UNPLACED_COSTS`: "Target player discards a card unless they
        put a card from their hand on top of their library. If that player
        discards a card this way" — Tainted Specter) is no instruction the
        record can read, so the wait is ``unknown``; else the instruction is
        mandatory, as it reads (its payment, if any, read by the caller)."""
        if (tag_of(option) or "") in UNPLACED_COSTS:
            return "unknown", None, None
        owner = r.find_owner_wrapper(ctx.root, option)
        tax = getattr(owner, "unless_pay", None)
        if not isinstance(tax, TypedMirrorNode):
            if (
                r.effect_targets_optional(ctx.root, option)
                and r.effect_targets(ctx.root, option, ctx.unit)
                and not r.present(getattr(owner, "target_chooser", MISSING))
            ):
                # "exile up to one target creature card from an opponent's
                # graveyard. If you do" (Uchuulon: phase's ``multi_target``
                # from 0): how many targets is the controller's own choice as
                # the ability goes on the stack (CR 601.2c: "If the spell has
                # a variable number of targets, the player announces how many
                # targets they will choose"; CR 603.3d for a trigger), so the
                # "if you do" waits on a free option of theirs (no other
                # player choosing the target). Only a target: "Tap any number
                # of untapped creatures you control. When you do" (Teferi
                # Akosa of Zhalfir's -3) chooses no target and stays a
                # mandatory instruction (costs, part one, item 4)
                return "free_option", "you", None
            return "mandatory", None, None
        who = self._payer(ctx, option, tax)
        if who != "you":
            return "free_option", who, None
        paid = next(
            (
                self.payments[key]
                for leaf in r.iter_cost_leaves(getattr(tax, "cost", None))
                if (key := self.index.get(id(leaf))) is not None
                and key in self.payments
            ),
            None,
        )
        return "payment", "you", paid

    def _settle_afters(self) -> None:
        """Each "if you do" / "if you don't" / "when you do" carries the
        decider of the option it waits on as the option's own record names it
        (:func:`option_deciders`), once every record is built. An option not
        yours alone is an option (``free_option``) naming nothing of yours
        given up, its decider the option's: another player's ("they may pay
        {1}. If the player does" on each opponent's turn — Jace, Multiverse
        Architect), each player's on their own turn (Peace in Our Time's
        "that player may draw", you on yours; "that attacking player may
        discard a card. If the player does" — Curse of Chaos), a player the
        controller picks, any player's; more than one player's
        ``either_player``. Yours ("you may have that player gain control of
        Slicer … If you don't" — Slicer, Hired Muscle; a "you may have ~
        enter as a copy … When you do" — Superior Spider-Man) waits on a free
        option, a payment or an action of yours. A mandatory instruction and
        an option under a condition of its own have no decider. An "up to"
        is no option of this read (the backlog's "up to" puts)."""
        for key, rec in list(self.records.items()):
            after = rec.after
            if (
                after is None
                or after.on is None
                or after.waits_on in ("conditional_option", "unknown")
            ):
                continue
            whos = option_deciders(self.records.get(after.on))
            if not whos:
                continue
            if whos != {"you"}:
                who: Who = next(iter(whos)) if len(whos) == 1 else "either_player"
                waits = (
                    self._theirs_given_up(after.on)
                    if who in MAY_BE_YOU and after.relation in ("did", "when_did")
                    else "free_option"
                )
                what, supply = (
                    self._theirs_paid(after.on) if waits != "free_option" else ((), ())
                )
                if (
                    after.decider == who
                    and after.waits_on == waits
                    and (after.what, after.supply) == (what, supply)
                ):
                    continue
                settled = dataclasses.replace(
                    after, waits_on=waits, what=what, supply=supply, decider=who
                )
            else:
                carried = self._carried_given_up(key, after)
                if after.decider == "you" and carried is None:
                    continue
                settled = self._yours(after) if after.decider != "you" else after
                if carried is not None:
                    waits, what, supply = carried
                    settled = dataclasses.replace(
                        settled, waits_on=waits, what=what, supply=supply
                    )
            self.records[key] = dataclasses.replace(rec, after=settled)

    def _carry_granting_waits(self) -> None:
        """Each instruction of an ability an instruction hands out (a granted
        ability, a made token's) whose own clause chain waits on nothing
        waits on what the instruction that hands it out waits on, as the
        conditions of what grants a nested ability are carried to it
        (``granting``, :meth:`_job_root`): the ability exists only once that
        instruction happened. "When you cast this spell, you may pay {C}. If
        you do, create a 1/1 colorless Eldrazi Scion creature token for each
        nontoken creature that died under your control this turn. Those
        tokens have "Sacrifice this token: Add {C}."" (Vile Redeemer): the
        tokens' mana waits on the {C} paid. Read up through a static that
        hands it out to the instruction that made that static (the tokens'
        "have" is a static its clause creates)."""
        if not self.granted:
            return
        for key, rec in list(self.records.items()):
            if rec.role != "instruction" or rec.after is not None:
                continue
            after = self._granting_wait(rec.ability)
            if after is not None:
                self.records[key] = dataclasses.replace(rec, after=after)

    def _cast_terms(
        self,
        node: TypedMirrorNode,
        key: TermsKey,
        conditions: list[Condition],
        gives_up: list[TermsKey],
        unplaced: list[str],
    ) -> None:
        """What a cast an instruction permits is subject to by its own text
        (record fixes, part five, fix 6): a constraint on the spell cast
        ("You may cast the exiled card without paying its mana cost if it's a
        spell with mana value less than or equal to Ryan's power" — Ryan
        Sinclair: phase's ``constraint``), a condition on what was revealed
        (the owner's ruling "one value for every condition": "a state of the
        game, a count"), where the cast is of one card; a constraint on which of
        the cards exiled may be cast "from among them" (:data:`POOL_CASTS`:
        "You may cast any number of spells with mana value 5 or less from among
        them" — Hazoret's Undying Fury) filters a pool, no chance on one card,
        and is not read here (DRAW L2g); and the alternative cost paid as it is
        cast ("You may
        cast that card by discarding a card rather than paying its mana cost"
        — The Infamous Cruelclaw: ``alt_ability_cost``, CR 118.9), given up
        as the ability resolves, priced by its supply where the board
        measures it (:func:`own_cost_paid`)."""
        constraint = getattr(node, "constraint", MISSING)
        if r.present(constraint) and not casts_from_a_pool(node):
            conditions.append(
                Condition(
                    "random_or_revealed",
                    condition_leaf(constraint),
                    "game",
                    "clause",
                    "open",
                )
            )
        alt = getattr(node, "alt_ability_cost", MISSING)
        if r.present(alt):
            self._give(
                alt,
                self._sub(key, "alt_ability_cost"),
                ("resolution", "optional"),
                gives_up,
                unplaced,
            )

    def _carry_result_waits(self) -> None:
        """Each instruction whose own clause chain waits on nothing, and that
        acts on what the nearest earlier clause of its chain named or made
        (``reads.acts_on_earlier_result``), waits on what that clause waits
        on, whatever sentence it is in: it acts on the objects that clause
        made, so it happens only if that clause did (the coordinator's ruling
        G92: "the search acts on the land the paid-for instruction chose, so
        it happens only if that was paid"; record fixes, part five, fix 5).
        "you may pay {3} and sacrifice it. If you do, choose a land you
        control. Then search your library for up to two basic land cards which
        have the same name as the chosen land" (Canoptek Wraith); "you may
        discard a card. If you do, exile the top two cards of your library,
        then choose one of them. You may play that card this turn." (Party
        Thrasher). A parked clause that holds no wait of its own carries
        none: what the instruction acts on came to it through that clause
        from the one before, which it looks at, changes or picks among, so
        the walk goes on to that one (``reads.earlier_clause``: "If you do,
        exile the top card of your library face down. You may look at that
        card (...) You may play that card" — Intet, the Dreamer); a parked
        clause with a wait of its own may have made what it acts on, and
        its wait is carried ("If you do, that player reveals X cards from
        their hand and you choose one of them. That player discards that
        card." — Hollow Specter). Carried in chain order, so a later
        instruction on the same objects reads the wait too."""
        chain = sorted(self.instructions.items(), key=lambda kv: len(kv[0].path))
        for key, (ctx, node) in chain:
            rec = self.records[key]
            if rec.role != "instruction" or rec.after is not None:
                continue
            earlier = r.acts_on_earlier_result(ctx.root, node)
            held = self._instruction_record(earlier)
            while tag_of(earlier) == "Unimplemented" and (
                held is None or held.after is None
            ):
                earlier = r.earlier_clause(ctx.root, earlier)
                held = self._instruction_record(earlier)
            if held is not None and held.after is not None:
                self.records[key] = dataclasses.replace(rec, after=held.after)
                self.result_carried.add(key)

    def _instruction_record(self, effect_node: object) -> Terms | None:
        """The record of the instruction ``effect_node`` is, ``None`` for no
        node or one that is no instruction."""
        k = self.index.get(id(effect_node)) if effect_node is not None else None
        return self.records.get(k) if k in self.instructions else None

    def _granting_wait(self, ability: TermsKey | None) -> After | None:
        """The wait of the nearest instruction that hands out the nested
        ability ``ability`` (:attr:`granted`, up through the statics and
        nested abilities between), ``None`` where none waits."""
        seen: set[TermsKey] = set()
        grant = self.granted.get(ability) if ability is not None else None
        while grant is not None and grant not in seen:
            seen.add(grant)
            held = self.records.get(grant)
            if held is None:
                return None
            if held.after is not None:
                return held.after
            up = held.ability if held.role == "instruction" else grant
            grant = self.granted.get(up) if up is not None else None
        return None

    def _theirs_given_up(self, on: TermsKey) -> WaitsOn:
        """What the option an "if [that player] does" / "when [that player]
        does" waits on gives up, where its decider may be the controller
        (:data:`MAY_BE_YOU`: on the controller's own share it reads as theirs,
        :func:`resolved`), as its own instruction reads (:meth:`_settle_afters`):
        a "pay" (``PayCost``: "they may pay {1}. If the player does" — Horn of
        Plenty) a payment, an action that gives up something of that player's
        (:func:`_what`, :func:`_action_what`: "that attacking player may
        discard a card. If the player does" — Curse of Chaos) an action, else a
        free option. No payment is written for it (the record names no payer
        it can hold as the controller), so on the controller's own share it
        reads as the controller's own condition, as before (the backlog's
        pricing of such a payment by its supply); another player's option
        alone stays a free option of theirs (nothing of yours given up)."""
        found = self.instructions.get(on)
        if found is None:
            return "free_option"
        ctx, node = found
        if tag_of(node) == "PayCost":
            return "payment"
        if _what(node) is not None or _action_what(ctx, node) is not None:
            return "action"
        return "free_option"

    def _theirs_paid(self, on: TermsKey) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """The payment written for the option of a player who may be the
        controller (:meth:`_theirs_given_up`) where it gives up a card from the
        hand or life, a supply the board measures: the coordinator's ruling G82
        of 2026-12-06, under the owner's delegation ("A discard or life a
        player who may be the controller gives up is priced on the
        controller's share as their own": Curse of Chaos's "that attacking
        player may discard a card. If the player does, they draw a card"; Gix,
        Yawgmoth Praetor's "its controller may pay 1 life"). Written at the
        option's key (a ``PayCost`` at its cost's leaves), given up as the
        ability resolves, so :func:`priced_option` prices it on the
        controller's share (:func:`resolved` reads the decider as theirs) and
        another player's share reads that player's choice; its ``what`` and
        ``supply`` for the wait. Anything else (mana on a trigger) writes
        none: ``((), ())``."""
        found = self.instructions.get(on)
        if found is None:
            return (), ()
        _ctx, node = found
        keys: list[TermsKey] = []
        if tag_of(node) == "PayCost":
            leaves = list(r.iter_cost_leaves(getattr(node, "cost", None)))
            if not leaves or any(_what(leaf) != "life" for leaf in leaves):
                return (), ()
            keys = [
                key
                for key, reason in self._cost(
                    getattr(node, "cost", None),
                    self._sub(on, "cost"),
                    "resolution",
                    "optional",
                )
                if not reason
            ]
        elif _what(node) == "discard":
            if self._payment(on, node, "resolution", "optional"):
                return (), ()
            keys = [on]
        paid = [self.payments[k] for k in keys if k in self.payments]
        if not paid:
            return (), ()
        return tuple(p.what for p in paid), tuple(p.supply for p in paid)

    def _carried_given_up(
        self, key: TermsKey, after: After
    ) -> tuple[WaitsOn, tuple[str, ...], tuple[str, ...]] | None:
        """What an instruction the controller's free option is carried to
        before the "if you do" gives up as the ability resolves (the
        instructions :attr:`TreeTerms.given_with` adds for a carried "you
        may"), where the wait reads a free option of the controller's: its
        payment ("you may remove a +1/+1 counter from each of two creatures
        you control. If you do" — Dyadrine, Synthesis Amalgam: phase's choice
        of the two creatures, then the removal it carries the option to), or
        a "pay" or an action of its player's that gives something up for which
        the record writes no payment (another payer: "that player may choose
        any number of tapped nongreen creatures they control and pay {2} for
        each creature chosen this way. If the player does" — Dream Tides), as
        the wait's ``waits_on``, ``what`` and ``supply``; else ``None``."""
        if (
            after.on is None
            or after.waits_on != "free_option"
            or after.decider not in ("you", None)
            or after.relation not in ("did", "when_did")
        ):
            return None
        on = after.on
        for ckey, crec in self.records.items():
            if (
                ckey[:3] != on[:3]
                or crec.role != "instruction"
                or not len(on.path) < len(ckey.path) < len(key.path)
                or not any(d.written == "carried" for d in crec.decides)
            ):
                continue
            for pkey, p in self.payments.items():
                if (
                    p.when == "resolution"
                    and pkey[:3] == ckey[:3]
                    and pkey.path[: len(ckey.path)] == ckey.path
                ):
                    return "action", (p.what,), (p.supply,)
            found = self.instructions.get(ckey)
            if found is None:
                continue
            ctx, node = found
            if tag_of(node) == "PayCost":
                return "payment", (), ()
            if _what(node) is not None or _action_what(ctx, node) is not None:
                return "action", (), ()
        return None

    def _align(self) -> None:
        """Each instruction record's deciders who may be the controller
        (:data:`MAY_BE_YOU`), and its "if you do" on such a player's option,
        with whether that player is the instruction's own
        (:meth:`_aligned`), once every record and every wait is settled; and
        each other player's "may" with whether the instruction acts for that
        player (:meth:`_gains_for`: "defending player may draw a card" —
        Harbor Guardian, the draw that player's own; "defending player may
        have you draw a card" — Shakedown Heavy, yours), which a gain's view
        reads (:func:`resolved`'s ``gains``)."""
        for key, (ctx, node) in self.instructions.items():
            rec = self.records[key]
            decides = tuple(
                dataclasses.replace(d, aligned=self._aligned(ctx, node, d))
                if d.who in MAY_BE_YOU
                else dataclasses.replace(d, aligned=self._gains_for(ctx, node) == d.who)
                if d.who == "another" and d.how == "may"
                else d
                for d in rec.decides
            )
            after = rec.after
            if after is not None and after.decider in MAY_BE_YOU:
                after = dataclasses.replace(
                    after, aligned=self._acts_for(ctx, node) == after.decider
                )
            if decides != rec.decides or after is not rec.after:
                self.records[key] = dataclasses.replace(
                    rec, decides=decides, after=after
                )

    def _aligned(self, ctx: _Ctx, node: TypedMirrorNode, d: Decider) -> bool:
        """Whether a decider who may be the controller is the instruction's
        own player: the player whose permanent it acts on, or the player it
        acts for (the B1 design's rule 4 against rule 5, its §3 item 1).

        * An "unless" (CR 118.12a: "[Do something] unless [a player does
          something else]" means "[A player may do something else]. If [that
          player doesn't], [do something]"): where the instruction acts on a
          permanent or a player other than the card itself and the
          controller (:func:`_acts_on_another`), the payer is that
          permanent's controller or that player ("Return target creature to
          its owner's hand unless its controller pays {1}" — Crystal Shard;
          "that player sacrifices a permanent of their choice unless they pay
          {1}" — Aether Barrier); an instruction that acts for the
          controller is not the payer's ("Counter target spell unless its
          controller pays {X}. Scry 2." — Condescend; "Exile this card and
          target creature unless that creature's controller pays {2}" —
          Carrionette's own exile).
        * A "may" carried from an earlier clause of the sentence: the player
          the instruction acts for, by the shared read (:meth:`_acts_for`),
          is the decider ("Each player may discard their hand and draw five
          cards" — Snort's draw).
        * Any other "may" is offered to the player the clause names, who
          acts (:meth:`_offered`): the decider, save where the instruction
          acts on a permanent that player picks ("that creature's controller
          may have it deal damage equal to its power to any target of their
          choice" — Pandemonium; "may have target creature of their choice
          get -3/-3" — Death Match: the permanent is whoever's that player
          picks). A sacrifice is always its decider's own (CR 701.21a: "A
          player can't sacrifice ... a permanent they don't control")."""
        if d.how == "unless":
            return _acts_on_another(node)
        if d.carried:
            return self._acts_for(ctx, node) == d.who
        return tag_of(node) == "Sacrifice" or not _picks_a_permanent(node)

    def _gains_for(self, ctx: _Ctx, node: TypedMirrorNode) -> Who:
        """The player an instruction acts for as the side its player slot
        names, whoever decides it (``reads.instruction_player``'s ``side``,
        not its ``opponent_decides``): "target opponent may have you draw a
        card" (Bane, Lord of Darkness) acts for you, as "defending player may
        have you draw a card" (Shakedown Heavy) does; "defending player may
        draw a card" (Harbor Guardian) for that player. A sacrifice's is its
        sacrificer (:meth:`_acts_for`)."""
        if tag_of(node) == "Sacrifice" or ctx.unit is None:
            return self._acts_for(ctx, node)
        player = r.instruction_player(
            ctx.unit, ctx.root, node, _player_slot(node), self.tree
        )
        return _SIDE_WHO[player.side]

    def _acts_for(self, ctx: _Ctx, node: TypedMirrorNode) -> Who:
        """The player an instruction acts for, by the shared player read
        (:meth:`_who`): the sacrificer of a sacrifice (CR 701.21a), else the
        player its own player slot names (a draw's, a search's: "they draw a
        card" after "that attacking player may discard a card" — Curse of
        Chaos), else its clause's actor."""
        if tag_of(node) == "Sacrifice":
            return self._who(ctx, node, None)
        return self._who(ctx, node, _player_slot(node))

    def _yours(self, after: After) -> After:
        """``after`` waiting on an option of yours, as :meth:`_after` reads
        one: an action that gives something up (the instruction's own
        payment), a payment by a "pay" instruction (the first leaf of its
        cost the option's record gives up), else a free option."""
        on = cast("TermsKey", after.on)
        given = [
            k
            for k in self.records[on].gives_up
            if k[:3] == on[:3] and k.path[: len(on.path)] == on.path
        ]
        paid = next((k for k in given if k != on), None)
        waits: WaitsOn
        payment: Payment | None
        if on in given:
            waits = "action"
            payment = self.payments.get(on)
        elif paid is not None:
            waits, payment = "payment", self.payments.get(paid)
        else:
            waits, payment = "free_option", None
        return dataclasses.replace(
            after,
            waits_on=waits,
            what=(payment.what,) if payment is not None else (),
            supply=(payment.supply,) if payment is not None else (),
            decider="you",
        )

    @staticmethod
    def _chain_root(root: object, owner: object) -> object:
        """Where the clause chain holding ``owner`` starts, for the "if you
        do" reads that walk it from its start (``reads.choice_before``,
        :meth:`_referent`): ``root`` where its own chain (its ``execute``,
        else itself, down the ``sub_ability`` links) reaches ``owner``; else
        the first clause of ``owner``'s own chain, which no chain from the
        root reaches: a delayed trigger's ("At the beginning of your next
        upkeep, pay {3}{U}{U}. If you don't, you lose the game." — Pact of
        Negation), a chosen mode's (a Saga's chapter: Teachings of the
        Kirin)."""
        w = getattr(root, "execute", None) or root
        while isinstance(w, TypedMirrorNode):
            if w is owner:
                return root
            w = getattr(w, "sub_ability", None)
        parents = {
            id(sub): n
            for n in r.iter_typed_nodes(root)
            if isinstance(sub := getattr(n, "sub_ability", None), TypedMirrorNode)
        }
        head = owner
        while id(head) in parents:
            head = parents[id(head)]
        return head

    @staticmethod
    def _referent(
        root: object, owner: object
    ) -> tuple[object | None, WaitsOn, Who | None]:
        """The instruction an "if you do" that asks about no free option of
        yours refers to, what it is and who decides it: the last optional
        instruction before it in the clause chain (another player's option,
        its decider settled by its own record, :meth:`_settle_afters`; or
        under a condition of its own, no decider), else the instruction
        before it (mandatory, none)."""
        chain: list[TypedMirrorNode] = []
        w = getattr(root, "execute", None) or root
        while isinstance(w, TypedMirrorNode) and w is not owner:
            chain.append(w)
            w = getattr(w, "sub_ability", None)
        if w is not owner or not chain:
            return None, "unknown", None
        for before in reversed(chain):
            cond = getattr(before, "condition", MISSING)
            if getattr(before, "optional", None) is not True:
                if r.present(cond) and _done_part(cond) is None:
                    return getattr(before, "effect", None), "conditional_option", None
                continue
            if r.present(cond):
                return getattr(before, "effect", None), "conditional_option", None
            return getattr(before, "effect", None), "free_option", "another"
        last = getattr(chain[-1], "effect", None)
        if len(chain) > 1 and _completes_a_move(
            getattr(chain[-2], "effect", None), last
        ):
            # "Shuffle a card from your hand into your library. If you do"
            # (Lat-Nam's Legacy): phase writes the move and the shuffle that
            # completes it as two instructions; the "if you do" asks about the
            # move (the owner's ruling G63 prices it as a discard)
            return getattr(chain[-2], "effect", None), "mandatory", None
        return last, "mandatory", None

    def _outcomes(
        self, root: object, node: object, unit: AbilityUnit | None = None
    ) -> Iterator[Outcome]:
        """The exclusive outcomes the shared walk puts ``node`` in
        (``reads.effect_arms``), held for the counted cast, an "otherwise"
        the step's player declines to end the card on a trigger of every
        player's turn held never met (:meth:`_declined_once`), and an
        "instead" nobody reads held never met (:func:`_upgrade_unread`)."""
        for arm in r.effect_arms(root).get(id(node), ()):
            held = arm.held
            if arm.kind in ("instead", "otherwise"):
                held = r.cast_held(
                    root,
                    getattr(arm.group, "condition", None),
                    self.counted["chosen_zones"],
                )
            if held is None and self._declined_once(root, arm, unit):
                held = False
            if held is None and _upgrade_unread(arm):
                held = False
            voters: Voters = ""
            tie_rule: TieRule = ""
            tie_arm: str | None = None
            if arm.kind in ("vote", "labels"):
                voters = _VOTERS.get(
                    tag_of(getattr(arm.group, "voter_scope", None)) or "", ""
                )
                tally = getattr(arm.group, "tally_mode", None)
                tie = getattr(getattr(tally, "data", None), "inner", None)
                tie_rule = _TIES.get(tag_of(tie) or "", "none")
                if tie_rule == "arm":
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
                arm.missing,
                _asked_of_target(arm.group) if arm.kind == "instead" else None,
            )

    def _static_outcome(self, root: object) -> Iterator[Outcome]:
        """The arm of a static's "instead" a static definition is
        (``reads.static_arms``: "Enchanted creature gets -2/-2. It gets -5/-5
        instead as long as you've completed a dungeon." — Precipitous Drop),
        its group the key of the static under the condition."""
        arm = r.static_arms(self.tree).get(id(root))
        if arm is None:
            return
        yield Outcome(
            group=self.index.get(id(arm.group)),
            kind="instead",
            arm=arm.arm,
            arms=arm.arms,
            share=None,
            times=1,
            own=False,
            held=None,
            voters="",
            tie_rule="",
            tie_arm=None,
            settled_by="condition",
        )

    def _declined_once(
        self, root: object, arm: r.ExclusiveArm, unit: AbilityUnit | None
    ) -> bool:
        """Whether ``arm``'s group is an "if they do … Otherwise …" whose "if"
        is an option of the step's player on a trigger at a step of every
        player's turn (``reads.every_players_step``: "At the beginning of
        each player's upkeep, that player may pay {2}. If they do, … Otherwise,
        exile this artifact and each creature without a rope counter on it"
        — Fraying Line), the "otherwise" removing the card itself, so it goes
        off once (``reads.with_its_removal``). The owner's ruling G61 of
        2026-12-06: "A decision that falls to each turn's active player is
        the controller's own on the controller's own turn" (CR 102.1: "The
        active player is the player whose turn it is"); declining is the
        controller's free choice there, so the one use that ends the card
        comes by the controller's own decline at their first such step after
        it arrives at the latest (earlier where an opponent declines first),
        and the "if" is never met on the use counted (``held`` ``False``: the
        "otherwise" whole). A repeating "otherwise" of the shape (none on the
        bulk, 2026-12-06) is not read so."""
        if (
            unit is None
            or arm.kind != "otherwise"
            or _done_part(getattr(arm.group, "condition", None)) is None
            or not r.every_players_step(self.tree, unit)
        ):
            return False
        removal = r.with_its_removal(unit)
        arms = r.effect_arms(root)
        return any(
            one.group is arm.group and one.arm == "rest"
            for c in unit.effects
            if id(c.node) in removal
            for one in arms.get(id(c.node), ())
        )

    def _modes(self, ctx: _Ctx, node: object, unit: AbilityUnit) -> Iterator[Choice]:
        """The free choices an instruction sits in: a modal spell's mode (phase
        types each as a spell unit, CR 700.2), a mode of a modal ability or
        trigger, an "X or Y" branch."""
        tree = self.tree
        spells = self.spell_units
        if (
            ctx.root is unit.node
            and any(u is unit for u in spells)
            and len(spells) > 1
            and len(tree.card_modal_mode_descriptions) == len(spells)
        ):
            yield Choice("spell_mode", "you")
        found = self._branch_choices(ctx).get(id(node))
        if found is not None:
            yield found

    def _branch_choices(self, ctx: _Ctx) -> dict[int, Choice]:
        """Each node under a chosen mode or an "or" branch of the root, with
        the choice, off the shared owner walk (``reads.owner_index``): a mode
        is a wrapper its ``mode_parents`` names (the clause choosing it, whose
        ``modal`` says who chooses; one chosen at random is chance, an
        outcome); an "or" is a ``ChooseOneOf`` its ``paths`` name, chosen at
        random where phase says so and by another player where the walk
        names who faces the choice (``reads.effect_facing_player``)."""
        root = ctx.root
        cached = self.branch_cache.get(id(root))
        if cached is not None:
            return cached
        out: dict[int, Choice] = {}
        index = r.owner_index(root)
        kind: ChoiceKind = (
            "trigger_mode"
            if ctx.kind in _TRIGGER_KINDS
            else "spell_mode"
            if ctx.kind == "Spell"
            else "ability_mode"
        )
        nodes = {id(n): n for n in r.iter_typed_nodes(root)}
        for mode_id, parent in index.mode_parents.items():
            modal = getattr(parent, "modal", None)
            if tag_of(getattr(modal, "selection", None)) == "Random":
                continue  # chance, an outcome
            chooser_tag = tag_of(getattr(modal, "chooser", None)) or ""
            chooser: Chooser = "you" if chooser_tag in ("", "Controller") else "another"
            for n in r.iter_typed_nodes(nodes.get(mode_id)):
                out.setdefault(id(n), Choice(kind, chooser))
        for node_id, path in index.paths.items():
            for choosing in path:
                branching = nodes.get(choosing)
                if tag_of(branching) != "ChooseOneOf":
                    continue
                if tag_of(getattr(branching, "chooser", None)) == "Random":
                    who: Chooser = "random"
                elif r.effect_facing_player(root, nodes.get(node_id)) is not None:
                    who = "another"
                else:
                    who = "you"
                out.setdefault(node_id, Choice("or_branch", who))
        for branching in nodes.values():
            # an "or" in an arm the shared walk prunes (champion's "sacrifice
            # it unless you exile another …"), which the record walks too
            if tag_of(branching) != "ChooseOneOf":
                continue
            chooser_tag = tag_of(getattr(branching, "chooser", None)) or ""
            pruned: Chooser = (
                "you"
                if chooser_tag in ("", "Controller")
                else "random"
                if chooser_tag == "Random"
                else "another"
            )
            for b in r.list_field(branching, "branches"):
                for n in r.iter_typed_nodes(b):
                    if id(n) not in index.paths:
                        out.setdefault(id(n), Choice("or_branch", pruned))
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

    def _keyword_terms(
        self, keyword: str
    ) -> tuple[tuple[Decider, ...], tuple[TermsKey, ...]]:
        """What a keyword of :data:`KEYWORD_TERMS` has its controller decide
        and give up, as its own record holds it and as an instruction it
        delivers (:data:`KEYWORD_DELIVERIES`) carries it."""
        _rule, how, what, when, surface = KEYWORD_TERMS[keyword]
        gives_up: tuple[TermsKey, ...] = ()
        if what:
            gives_up = self._keyword_payment(keyword, what, when, surface)
        decides: tuple[Decider, ...] = ()
        if how:
            arm: DecidedArm = "declined" if how == "unless" else "taken"
            who = KEYWORD_DECIDERS.get(keyword, "you")
            decides = (_dec(who, cast("How", how), arm, "keyword"),)
        return decides, gives_up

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
            if keyword not in KEYWORD_TERMS:
                continue
            decides, gives_up = self._keyword_terms(keyword)
            self.records[keyword_key(tree, keyword)] = Terms(
                role="keyword", ability=None, decides=decides, gives_up=gives_up
            )
        if tree.is_type("Creature"):
            for rule in RULE_RECORDS & set(tree.card_subtypes):
                self.records[rule_key(tree, rule)] = Terms(role="keyword", ability=None)


def _build(tree: ConceptTree) -> TreeTerms:
    return _Builder(tree).build()


# ── the link facts, read off the record (the design's §4.3) ───────────────────
#
# Family-neutral: each view is the design's §4.3 rule as written, read off the
# record alone, and says what the record says, literally. An "otherwise" arm's
# flipped "if" is a condition and its :class:`Outcome` an outcome; an "if you
# win" is an outcome; a "you may" of yours is an option wherever the record
# writes it; an activation restriction is a condition like any other. The mana
# and removal links can read them as they are. Where a family's reading
# departs from them, the departure is a row of ``links.legacy`` (slice 2: card
# draw's, ``legacy.DRAW``), never a rule in a view.


@dataclass(frozen=True)
class Site:
    """The record one link is read at: its tree's records, the key and record
    of the link's instruction, and the card's unit the record's ability is in
    (the unit that grants it, for a granted, token or emblem ability)."""

    tree: ConceptTree
    terms: TreeTerms
    key: TermsKey
    record: Terms
    unit: AbilityUnit | None


def site(tree: ConceptTree, node: object) -> Site | None:
    """The record ``node`` (the instruction a link is built from) is read at,
    ``None`` for a node of no record."""
    tt = terms(tree)
    key = tt.key_of(node)
    return None if key is None else _site(tree, tt, key)


def lines_all_done(tree: ConceptTree) -> bool:
    """Whether every spell line of ``tree`` is done as the spell resolves (CR 608.2c): a
    spell with no modes (Hymn of the Faller). A modal card read on a way that takes
    several of its modes is still read as its best mode."""
    kind, _picks = picks_of(split_id(tree.oracle_id or "")[1])
    return not tree.card_modal_mode_descriptions and kind != MODES


def _own_unit(tree: ConceptTree, key: TermsKey | None) -> AbilityUnit | None:
    """The unit a record's key stands in."""
    return next(
        (
            u
            for u in tree.units
            if key and (u.origin, u.index) == (key.origin, key.unit)
        ),
        None,
    )


def is_line(tree: ConceptTree, unit: AbilityUnit | None) -> bool:
    """Whether ``unit`` is one line of a spell whose lines are all done (a trigger's
    body is typed ``Spell`` too, and is none)."""
    return (
        unit is not None
        and unit.origin == "ability"
        and unit.kind == "Spell"
        and lines_all_done(tree)
    )


#: phase's tag for a sentence it did not read.
_UNREAD = "Unimplemented"
#: phase's tag for an "X or Y", the field of its arms, and its own controller's choice.
_CHOICE = "ChooseOneOf"
_BRANCHES = "branches"
_CONTROLLER = "Controller"
#: phase's scope of the players who voted for, or chose, an option.
_VOTED_FOR = "VotedFor"
#: phase's filter of the players who took an offer ("for each opponent who does").
_WHO_DID = "PerformedActionThisWay"


def _in_doubt(tree: ConceptTree, key: TermsKey, node: object) -> bool:
    """Whether nobody says that ``node``'s instruction is done with its ability's
    others: a sentence of it phase did not read ("It deals X plus 1 damage instead",
    Light Up the Night; "Choose an order for artifacts, creatures, and lands", Rite of
    Ruin), or another player decides on it: a voter's own ("that player creates a
    Treasure token", Master of Ceremonies), "each opponent may" and "for each opponent
    who does" (Tempt with Glory), a branch of a choice another player makes (This Is How
    It Ends)."""
    unit = _own_unit(tree, key)
    if unit is None:
        return False
    for c in unit.effects:
        by = tag_of(getattr(c.node, "chooser", None))
        if tag_of(c.node) == _CHOICE and by not in (None, _CONTROLLER):
            choice = terms(tree).key_of(c.node)
            branch = (*choice.path, _BRANCHES) if choice is not None else ()
            if branch and tuple(key.path[: len(branch)]) == branch:
                return True
    if any(tag_of(c.node) == _UNREAD for c in unit.effects):
        return True
    scope = tag_of(r.effect_wrapper_field(unit.node, node, "player_scope"))
    if scope == _VOTED_FOR:
        return True
    if r.effect_wrapper_field(unit.node, node, "optional") is True and scope:
        return True
    each = getattr(r.effect_wrapper_field(unit.node, node, "repeat_for"), "qty", None)
    return tag_of(getattr(each, "filter", None)) == _WHO_DID


def place_of(tree: ConceptTree, node: object) -> str:
    """Which instruction of ``tree`` ``node`` is, as one word: its record's key
    (:meth:`TreeTerms.key_of`) with the face left out, :data:`LINE` for its origin in a
    spell with no modes; ``""`` for a node of no record, and for one nobody says is done
    beside the others (:func:`_in_doubt`)."""
    key = terms(tree).key_of(node)
    if key is None or _in_doubt(tree, key, node):
        return ""
    origin = LINE if is_line(tree, _own_unit(tree, key)) else key.origin
    return "|".join((origin, str(key.unit), *map(str, key.path)))


#: A target that is the object an earlier instruction of the ability named ("that
#: creature", "it", "those creatures").
_AS_BEFORE: frozenset[str] = frozenset(
    {"ParentTarget", "ParentTargetSlot", "TrackedSet"}
)
#: The one object every such instruction shares: the card itself, the event's own.
EVENTS_OWN = "event"
_ONE_OBJECT: Mapping[str, str] = {"SelfRef": "itself", "TriggeringSource": EVENTS_OWN}
#: The one spell there is to answer or copy as a spell or ability is put on the stack:
#: nobody counted a second beside it ("copy target instant or sorcery spell you control"
#: and "copy target creature spell you control": Choreographed Sparks).
_SPELL_THERE = "the stack"


def acts_on(tree: ConceptTree, node: object, on: object = None) -> str:
    """Whose object the instruction ``node`` acts on, as the place of the instruction
    that names it (:func:`place_of`): an earlier one's of its ability for "that
    creature" ("put a +1/+1 counter and a reach counter on target creature": one
    creature, two instructions), its own for a target or a group of its own. ``on``:
    the object a grant's static names, where the grant has no target of its own ("it
    gains first strike": Legion Leadership). A target
    another player chooses ("then destroy target creature of an opponent's choice" —
    Diaochan, Artful Beauty) is read by every number as its controller's own aim, so it
    is no second object beside theirs."""
    here = place_of(tree, node)
    target = tag_of(getattr(node, "target", None)) or tag_of(on) or ""
    if target in _ONE_OBJECT:
        return _ONE_OBJECT[target]
    if r.stack_object_kinds(getattr(node, "target", None)):
        return _SPELL_THERE
    unit = _own_unit(tree, terms(tree).key_of(node))
    if unit is None or not (
        target in _AS_BEFORE
        or r.present(r.effect_wrapper_field(unit.node, node, "target_chooser"))
    ):
        return here
    # a later line of a spell speaks of an earlier one's creature (Efflorescence)
    units = (
        [u for u in tree.units if is_line(tree, u)] if is_line(tree, unit) else [unit]
    )
    named = here
    for c in (c for u in units for c in u.effects):
        if c.node is node:
            break
        aims = tag_of(getattr(c.node, "target", None)) in OBJECT_FILTER_TAGS | {"Any"}
        # ("each Wolf tapped this way deals damage to target creature")
        if aims or r.present(getattr(c.node, "recipient", None)):
            named = place_of(tree, c.node)
    return named


def keyword_site(tree: ConceptTree, keyword: str) -> Site | None:
    """The record a keyword's own link (one with no node: cascade's cast) is
    read at, ``None`` for a keyword with none (:data:`KEYWORD_TERMS`)."""
    return _site_at(tree, keyword_key(tree, keyword))


def rule_site(tree: ConceptTree, rule: str) -> Site | None:
    """The record a rule's own link (one with no node: a Saga's sacrifice, CR
    704.5s) is read at, ``None`` for a rule with none (:data:`RULE_RECORDS`)."""
    return _site_at(tree, rule_key(tree, rule))


def reads_by_share(tree: ConceptTree) -> bool:
    """Whether a share changes how ``tree``'s records read: some record holds
    a decider who may be the controller and is the instruction's own player
    (:func:`resolved`). A tree with none reads the same on every share, so
    its links are built once (``links.deaths.leave_links``)."""
    return r.memo_on(tree, "_xw_terms_by_share", _reads_by_share)


def _reads_by_share(tree: ConceptTree) -> bool:
    return any(
        any(map(_follows_share, rec.decides))
        or (rec.after is not None and rec.after.aligned is True)
        for rec in terms(tree).values()
    )


def _site_at(tree: ConceptTree, key: TermsKey) -> Site | None:
    """The site at ``key``, ``None`` where the tree holds no record there."""
    tt = terms(tree)
    return _site(tree, tt, key) if key in tt else None


def site_of(tree: ConceptTree, key: TermsKey) -> Site:
    """The record at ``key`` with the unit it sits in, as every read of one asks it."""
    return _site(tree, terms(tree), key)


def _site(tree: ConceptTree, tt: TreeTerms, key: TermsKey) -> Site:
    rec = tt[key]
    ab = rec.ability
    unit = (
        next(
            (u for u in tree.units if u.origin == ab.origin and u.index == ab.unit),
            None,
        )
        if ab is not None
        else None
    )
    return Site(tree, tt, key, rec, unit)


def resolved(record: Terms, share: Share | None, *, gains: bool = False) -> Terms:
    """The record as it reads for the player a link is counted for (the B1
    design's rule, ADR-0070's amendment "the table step, B1: a decider who
    may be the controller"): each decider who may be the controller
    (:data:`MAY_BE_YOU`) that is the instruction's own player
    (:attr:`Decider.aligned`, :attr:`After.aligned`) is that share's player,
    ``you`` on the controller's share and ``another`` on another player's; a
    decider that is not the instruction's own player ("unless its controller
    pays" before your own scry — Condescend) is read as written, another
    player's decision on every share. ``None``: the record as written (the
    lanes' and the removal labels' builds; every number passes its share
    since the table step's B1-3).

    ``gains``: the link counts what the instruction gives the share's player
    (card draw's links, counted for who gains, ``draws.counted_share``). On
    another player's share another player's "may" on an instruction that acts
    for that player (:attr:`Decider.aligned`) is the gaining player's own
    option there, read as the share's own ``you``, and no other player's
    decision: "Whenever this
    creature attacks, defending player may draw a card." (Harbor Guardian)
    is the defending player's free option on their share, and no gain of the
    controller's at all (record fixes, part five, fix 2)."""
    if share is None:
        return record
    decides = tuple(_on_share(d, share, gains=gains) for d in record.decides)
    after = record.after
    if after is not None and after.aligned and after.decider in MAY_BE_YOU:
        # only the decider: the wait's ``waits_on``, ``what`` and ``supply``
        # stay as the builder settled them (``_Builder._settle_afters``): a
        # free option, or what that player's option gives up, a discard or
        # life written as a payment (the coordinator's ruling G82 of
        # 2026-12-06: priced on the controller's share as their own, Curse of
        # Chaos's discard, Gix, Yawgmoth Praetor's 1 life), anything else
        # (mana on a trigger: Unifying Theory, Horn of Plenty) named by its
        # ``waits_on`` alone, the controller's own condition on their share
        after = dataclasses.replace(after, decider=share)
    if decides == record.decides and after is record.after:
        return record
    return dataclasses.replace(record, decides=decides, after=after)


def _on_share(d: Decider, share: Share | None, *, gains: bool = False) -> Decider:
    """``d`` as it reads on ``share`` (:func:`resolved`): the share's player
    where it follows the share (:func:`_follows_share`), else as written; on
    another player's share of a gain, the gaining player's own "may" is the
    share's own (:func:`_gainers_own_may`)."""
    if share == "another" and gains and _gainers_own_may(d):
        return dataclasses.replace(d, who="you")
    if share is None or not _follows_share(d):
        return d
    return dataclasses.replace(d, who=share)


def _gainers_own_may(d: Decider) -> bool:
    """Another player's "may" on an instruction that acts for that player
    (:attr:`Decider.aligned`). A decider who may be the controller keeps the
    B1 reading on another player's share, another player's decision ("Its
    controller may draw up to two cards" — Arcane Denial: the backlog)."""
    return d.how == "may" and d.aligned is True and d.who == "another"


def _follows_share(d: Decider) -> bool:
    """Whether a decider reads as the share's player (:func:`resolved`): one
    who may be the controller (:data:`MAY_BE_YOU`) and is the instruction's
    own player. Both are asked: a row of ``links.legacy`` that reads such a
    decider as the controller's (``who`` ``you``) keeps its ``aligned``, and
    a standing row still turns what it turned on every share."""
    return d.aligned is True and d.who in MAY_BE_YOU


def _at(s: Site, share: Share | None) -> Site:
    """``s`` with its record read on ``share`` (:func:`resolved`)."""
    rec = resolved(s.record, share)
    return s if rec is s.record else dataclasses.replace(s, record=rec)


def carried(s: Site, facts: Collection[str]) -> Site:
    """``s`` as a link that carries the link facts ``facts`` reads it: without
    the conditions whose words one of those facts reads as what they are
    (:attr:`Condition.read_as`), so the text has ONE owner (the table step's
    B7): a removal link that waits for its X ("If X is 5 or more, destroy all
    other creatures." — Martial Coup, ``DeathLink.x_needed``) reads no
    condition there. The record keeps the condition: a link that carries no
    such fact (another family's, built from the same instruction) still
    reads it as one. The fact and the record's mark are read by one shared
    read each (:func:`_read_as`)."""
    keep = tuple(c for c in s.record.conditions if c.read_as not in facts)
    if len(keep) == len(s.record.conditions):
        return s
    return dataclasses.replace(s, record=dataclasses.replace(s.record, conditions=keep))


#: The leaf of the condition :func:`gated_by_its_trigger` writes, before the
#: trigger's event.
LINKED_TRIGGER_EVENT = "linked trigger event"


def gated_by_its_trigger(s: Site) -> Site:
    """``s``, the record of an instruction of a triggered ability, read for a
    link another ability of the card delivers (a hideaway's play, its linked
    ability, CR 607.2a: "Whenever this Vehicle deals combat damage to a
    player, you may cast the exiled card without paying its mana cost." —
    Smuggler's Buggy, whose link the hideaway's enters trigger delivers): the
    trigger's own event is a condition of it, which the instruction's record
    does not hold (its own trigger delivers it), read as the owner's ruling
    G48 reads an event's qualifier ("keeps the condition value until the
    event's rate reads it"). The gate is the controller's own where the
    trigger names them as the event's player ("Whenever you cast a
    multicolored spell" — Widespread Thieving: ``reads.triggering_player_side``),
    else the game's. A record of no trigger, or of a trigger at a step
    (an event of the turn structure, which every turn the card is out holds),
    is ``s`` itself."""
    unit = s.unit
    if unit is None or unit.origin != "trigger" or unit.trigger_event == "phase":
        return s
    gate = Condition(
        "action_this_turn",
        f"{LINKED_TRIGGER_EVENT}:{unit.trigger_event}",
        "yours" if r.triggering_player_side(unit) == "you" else "game",
        "intervening",
        "open",
    )
    return dataclasses.replace(
        s, record=dataclasses.replace(s.record, conditions=(*s.record.conditions, gate))
    )


#: The recovery stage's mark for a condition the text states and no node
#: carries (``ConceptNode.unread``): the one unread mark that is a condition
#: (the others are limits, a use fact).
UNREAD_CONDITION = "a condition"


def weighed_otherwise(s: Site) -> bool:
    """Whether the instruction sits in the arm of an "otherwise" its condition
    does not give, an outcome the record holds (an :class:`Outcome` of kind
    ``otherwise``, arm ``rest``): the numbers weigh that arm at the rest of
    its condition's value (``outcomes.arm_chance``; the owner's ruling R13 of
    2026-12-02: "an "instead" or "otherwise" the arm its condition gives at
    that condition's value and the other arm at the rest of it"), so the
    flipped "if" it carries (``placed`` ``otherwise_of``) and the "if you do"
    it is the rest of are no condition of its own (either/or outcomes' S5).
    An "otherwise" the record holds no outcome for (a parked "Otherwise")
    keeps its flipped "if" as a condition."""
    return any(o.kind == "otherwise" and o.arm == "rest" for o in s.record.outcome)


def _gating(s: Site) -> tuple[Condition, ...]:
    """The record's conditions on the instruction, without an "otherwise"
    arm's flipped "if" where the arm is weighed (:func:`weighed_otherwise`)."""
    if not weighed_otherwise(s):
        return s.record.conditions
    return tuple(c for c in s.record.conditions if c.placed != "otherwise_of")


def open_conditions(s: Site) -> tuple[Condition, ...]:
    """The conditions gating the instruction that the counted cast leaves
    open, wherever the text places them (an "otherwise" arm's flipped "if"
    where no outcome weighs the arm, and an activation restriction among
    them): every one but an unread mark that is no condition (a limit, a use
    fact)."""
    return tuple(
        c
        for c in _gating(s)
        if c.settled == "open" and (c.placed != "unread" or c.leaf == UNREAD_CONDITION)
    )


#: The waits on an instruction that gives something up: an action of the
#: controller's or a "pay" instruction (:meth:`_Builder._after`).
GIVING_UP_WAITS: frozenset[WaitsOn] = frozenset({"action", "payment"})


def _your_cost(a: After) -> bool:
    """The wait is on an option of the controller's own that gives something
    up (:data:`GIVING_UP_WAITS`)."""
    return a.waits_on in GIVING_UP_WAITS and a.decider == "you"


def _mandatory_cost(a: After) -> bool:
    """An "if you do" on a mandatory instruction ("Do X. If you do, Y" with X
    mandatory): the owner's ruling of 2026-12-04, "a cost priced by its
    supply" (CR 118.12: the clause "checks whether the player chose to pay an
    optional cost or started to pay a mandatory cost")."""
    return a.relation == "did" and a.waits_on == "mandatory"


def paid_mandatory(a: After) -> bool:
    """A mandatory "Do X. If you do, Y" whose X the board prices
    (:func:`_mandatory_cost`): the card itself, "always payable" (the owner's
    ruling: "sacrifice this Equipment. If you do, draw three cards" — Mystery
    Key), the permanent its trigger's event names, there as the trigger
    resolves (``event_object``: "Whenever another Goblin you control becomes
    blocked, sacrifice it. If you do" — Ib Halfheart, Goblin Tactician; the
    coordinator's G107), or a payment whose supply the count-once whitelist measures (a
    plain creature, a land of a basic land type, the card's own counters it
    entered with, mana: "Sacrifice a Mountain. If you do" — The First
    Eruption; "remove a hope counter from this enchantment. If you do" — Dawn
    of a New Age): no condition. What the board cannot price (an artifact, a
    creature of a named kind) keeps the condition value."""
    return _mandatory_cost(a) and (
        a.what in (("the_card",), ("event_object",)) or a.supply == ("measured",)
    )


def _priced_wait(a: After) -> bool:
    """An "if you do" / "when you do" on a plain creature of the controller's
    given up as the ability resolves, at the controller's own option ("you
    may sacrifice a creature. If you do" — Thomil, the Destroyer's [0]; "you
    may sacrifice another creature. When you do" — Cavalier of Night's enters
    trigger) or by a mandatory instruction ("Sacrifice a creature. If you do"
    — Garruk, the Veil-Cursed's -1; "Sacrifice a creature. When you do, all
    creatures get -X/-X" — Tip the Scales, no condition already,
    :func:`reflexive_on_mandatory`): a cost priced by the creatures you have
    (the owner's rulings on an optional creature cost and on costs, "whether
    the ability is one-shot or repeating", and on "Do X. If you do, Y" with X
    mandatory; CR 118.12: "The action [do something] is a cost, paid when the
    spell or ability resolves"), no condition and no option."""
    return (
        a.relation in ("did", "when_did")
        and a.what == ("plain_creature",)
        and (_your_cost(a) or a.waits_on == "mandatory")
    )


#: What an option of the controller's own may give up as the ability
#: resolves that is priced as the same payment in an activation cost is (the
#: owner's ruling on costs, "wherever the card writes it and whether the
#: ability is one-shot or repeating"; ADR-0070's amendment "costs, part two"):
#: the card itself, always there to give up (the reason of the owner's ruling
#: on a mandatory "Do X. If you do": "always payable"), cards from your hand
#: (a discard, by spare cards), life (by the life above the winners' lower
#: quartile), a land (by the lands past those kept), cards exiled from your
#: graveyard (by the cards put there), untapped creatures of yours tapped
#: (by the share of turns you have them; the whitelist measures a tap of
#: plain creatures alone), the card itself tapped (as a {T} in an activation
#: cost is: "you may tap it. When you do" — The Fire Nation Drill) and the
#: card's own counters (by the counters it enters with). A plain creature is
#: :func:`_priced_wait`'s.
#: Mana is not among them: a trigger's or a spell's payment has no reading in
#: the use-rate table (measured on activated abilities), the amendment's
#: item 4.
PRICED_ON_RESOLUTION: frozenset[What] = frozenset(
    {
        "the_card",
        "tap_self",
        "discard",
        "life",
        "land",
        "graveyard_cards",
        "other_permanents_tapped",
        "own_counters",
    }
)


def priced_option(tt: TreeTerms, a: After | None) -> bool:
    """Whether an "if you do" / "when you do" waits on an option of the
    controller's own whose every payment as it is done (:attr:`TreeTerms.
    given_with`) is one the board prices as it prices the same payment in an
    activation cost (:data:`PRICED_ON_RESOLUTION`; a supply the count-once
    whitelist measures, the card itself always there): "you may sacrifice
    it. If you do, destroy target creature and target land." (Goblin
    Grenadiers). CR 118.12: "[A player] may [do something]. If [that player]
    [does] … The action [do something] is a cost, paid when the spell or
    ability resolves." No condition and no option: a cost."""
    if (
        a is None
        or a.on is None
        or a.relation not in ("did", "when_did")
        or not _your_cost(a)
    ):
        return False
    paid = tt.given_with.get(a.on, ())
    return bool(paid) and all(map(priced_on_resolution, paid))


def priced_on_resolution(p: Payment) -> bool:
    """Whether the board prices ``p``, paid as an ability resolves, as it prices the
    same payment in an activation cost (:data:`PRICED_ON_RESOLUTION`)."""
    return p.what in PRICED_ON_RESOLUTION and (
        p.what == "the_card" or p.supply == "measured"
    )


def _priced(s: Site) -> bool:
    """The instruction waits on an option priced as a cost
    (:func:`priced_option`), is one such an option gives up, or is a cast
    whose alternative cost is priced (:func:`own_cost_paid`)."""
    if priced_option(s.terms, s.record.after) or own_cost_paid(s):
        return True
    return any(
        priced_option(s.terms, a) for a in s.terms.asked_by.get(s.key, ())
    ) and any(
        p.when == "resolution"
        for k in s.record.gives_up
        if (p := s.terms.payments.get(k)) is not None
    )


def ends_its_card(s: Site) -> bool:
    """Whether the instruction happens only as its controller gives up the
    card itself for it as the ability resolves (an option priced as a cost,
    :func:`priced_option`: "At the beginning of your upkeep, you may
    sacrifice this creature. If you do, search your library for a Demon
    card" — Blood Speaker): it goes off once, as a use whose activation cost
    sacrifices the card does (CR 701.21a: "its controller moves it from the
    battlefield directly to its owner's graveyard")."""
    a = s.record.after
    return (
        a is not None
        and priced_option(s.terms, a)
        and any(p.what == "the_card" for p in s.terms.given_with.get(a.on, ()))
    )


def ends_its_card_at(tree: ConceptTree, node: object) -> bool:
    """:func:`ends_its_card` at the instruction ``node`` of ``tree`` (none
    where it has no record), the one read the removal, card-draw and mana
    links make of it."""
    found = site(tree, node) if node is not None else None
    return found is not None and ends_its_card(found)


def _priced_after(s: Site) -> bool:
    """The instruction waits on a plain creature priced as a cost
    (:func:`_priced_wait`)."""
    a = s.record.after
    return a is not None and _priced_wait(a)


def _given_itself(s: Site) -> bool:
    """The instruction is itself a plain creature of yours given up as the
    ability resolves, which an "if you do" / "when you do" priced as a cost
    (:func:`_priced_wait`) asks about."""
    p = s.terms.payments.get(s.key)
    return (
        p is not None
        and p.when == "resolution"
        and p.what == "plain_creature"
        and s.key in s.record.gives_up
        and any(map(_priced_wait, s.terms.asked_by.get(s.key, ())))
    )


def reflexive_on_mandatory(a: After) -> bool:
    """A reflexive "when you do" after a mandatory instruction (relation
    ``when_did``, the wait ``mandatory``: no option, no condition of its own,
    :meth:`_Builder._referent`): "Do X. When you do, Y" with X mandatory is no
    condition (the owner's ruling of 2026-12-04; CR 603.12: reflexive
    triggers "trigger based on whether the trigger event or events occurred
    earlier during the resolution", and X, no choice, is read as occurring).
    Not an "if you do" after a mandatory instruction (relation ``did``: the
    owner's ruling on such a cost, priced by its supply, CR 118.12), nor a
    "when you do" after an option or a payment."""
    return a.relation == "when_did" and a.waits_on == "mandatory"


def free_choice(a: After) -> bool:
    """An "if you do" / "when you do" after the controller's own FREE option
    (relation ``did`` / ``when_did``, the wait ``free_option``, decided by
    the controller: nothing of theirs given up, which the record holds as a
    payment or an action where it is, and an option phase could not parse
    waits on ``unknown``). The owner's ruling G62 of 2026-12-06: "An "if you
    do" after the controller's own free "you may" is a free choice read at
    its best, no condition" (Hazoret's Favor: "you may have target creature
    you control get +2/+0 and gain haste until end of turn. If you do,
    sacrifice it at the beginning of the next end step."); the glossary's
    "Free choice": "The number reads the outcome that is best for the thing
    it counts". CR 603.5: an optional trigger's choice "is made when the
    ability resolves"."""
    return (
        a.relation in ("did", "when_did")
        and a.waits_on == "free_option"
        and a.decider == "you"
    )


def after_is_condition(s: Site, *, share: Share | None = None) -> bool:
    """Whether the "if you do" / "if you don't" / "when you do", or the
    "otherwise" of one, that the instruction waits on gates it: any but a
    free decline of the controller's own option (an "if you don't",
    ``reads.free_decline``), a wait on the controller's own free option (an
    "if you do", :func:`free_choice`), a creature priced as a cost
    (:func:`_priced_after`), another option of the controller's priced as a
    cost (:func:`priced_option`), a mandatory cost the board prices
    (:func:`paid_mandatory`), a "when you do" after a mandatory
    instruction (:func:`reflexive_on_mandatory`) and a free decline after the
    controller's own free option under a condition of its own
    (:func:`free_conditional_option`).
    Read on ``share`` (:func:`resolved`; ``None``: as written), as every
    view below."""
    s = _at(s, share)
    a = s.record.after
    if (
        a is None
        or free_choice(a)
        or _priced_after(s)
        or reflexive_on_mandatory(a)
        or paid_mandatory(a)
        or priced_option(s.terms, a)
    ):
        return False
    if a.relation == "otherwise_of" and weighed_otherwise(s):
        # the "otherwise" of an "if you do", weighed as its arm
        return False
    if a.relation == "did_not" and free_conditional_option(s, a, share=share):
        return False
    return not (
        a.relation == "did_not"
        and a.waits_on in ("free_option", "action")
        and a.decider == "you"
    )


def free_conditional_option(s: Site, a: After, *, share: Share | None = None) -> bool:
    """Whether the wait is on an option under a condition of its own
    (``conditional_option``) that is the controller's own "you may" and gives
    nothing of theirs up as it is done (:attr:`TreeTerms.given_with` empty):
    "If it's a permanent card, you may put it onto the battlefield under your
    control. If you don't, create a 1/1 blue Fish creature token." (Fishing
    Gear). Its "if you don't" is a free decline whether or not the option's
    own condition holds, for where the condition fails the option cannot be
    taken and the decline's arm happens (the owner's FREE-DECLINE: "An "if
    you don't" after the controller's own free option is no condition"). An
    option that gives something up (a payment: "you may pay {1}{G} if this
    permanent is attached to a creature you control" — Springheart Nantuko)
    is not free, as an "if you don't" after a payment under no condition is
    not (:func:`after_is_condition`)."""
    if a.waits_on != "conditional_option" or a.on is None:
        return False
    return option_deciders(s.terms.get(a.on), share=share) == {
        "you"
    } and not s.terms.given_with.get(a.on)


def conditional(s: Site, *, share: Share | None = None) -> bool:
    """Whether a condition gates the instruction (§4.3): an open condition
    (:func:`open_conditions`) or an "if you do" that is one
    (:func:`after_is_condition`)."""
    return bool(open_conditions(s)) or after_is_condition(s, share=share)


def own_condition(s: Site, *, share: Share | None = None) -> bool:
    """Whether every condition gating it is the controller's own (§4.3):
    each open condition theirs, and an "if you do" on an option of the
    controller's alone."""
    s = _at(s, share)
    if not conditional(s):
        return False
    if any(c.whose != "yours" for c in open_conditions(s)):
        return False
    a = s.record.after
    return not after_is_condition(s) or (
        a is not None
        and a.relation in ("did", "when_did")
        and a.waits_on in ("free_option", "payment", "action")
        and a.decider == "you"
    )


def cast_elsewhere(s: Site) -> bool:
    """Whether a condition gating it is one the counted cast never meets
    (§4.3: settled ``never``; "if this spell was cast from a graveyard")."""
    return any(c.settled == "never" for c in _gating(s))


def paid_to_escape(s: Site | None) -> bool:
    """Whether the instruction waits on another player taking up the "unless" of an
    earlier one ("Counter target spell unless its controller pays {2}. If they do,
    surveil 2"): it happens only when they pay, which is what their one choice leaves,
    never a condition and an option apart (CR 118.12a)."""
    a = None if s is None else s.record.after
    if s is None or a is None or a.on is None:
        return False
    if a.relation not in ("did", "when_did") or a.decider in (None, "you"):
        return False
    waited = s.terms.get(a.on)
    return waited is not None and any(d.how == "unless" for d in waited.decides)


def decided(s: Site, *, share: Share | None = None) -> bool:
    """Whether another player decides whether it happens (§4.3): a decider
    who is not the controller, or an "if you do" on an option not the
    controller's alone. A pile's splitter (``how`` ``splits_pile``) decides
    which cards are in which pile, not whether the pile's instruction happens
    (the owner's ruling of 2026-12-04, "piles are certain; the other player
    shapes how many": ADR-0070's amendment "rulings for the table step"); the
    picker of a pile is a choice (:attr:`Terms.choice`), no decider. The
    "otherwise" of another player's option, where the record holds the
    outcome (:func:`weighed_otherwise`), is that outcome's arm: the numbers
    weigh it at the rest of the option's value (``outcomes.arm_chance``; the
    owner's ruling R13 of 2026-12-02: "the other arm at the rest of it"), so
    the option is no decider of it apart, read once ("Then any other player
    may pay 2 life. If a player does, put that card into its owner's
    graveyard. Otherwise, that player draws a card." — Zur's Weirding; record
    fixes, part five, fix 3), as :func:`after_is_condition` reads no condition
    there."""
    s = _at(s, share)
    a = s.record.after
    weighed = a is not None and a.relation == "otherwise_of" and weighed_otherwise(s)
    return (a is not None and not weighed and a.decider not in (None, "you")) or any(
        d.who != "you" and d.how != "splits_pile" for d in s.record.decides
    )


#: The give-ups of the card's own optional keyword actions
#: (:data:`KEYWORD_ACTION_EVENTS`) that are a cost of the instructions the
#: action buys, no option of theirs (the owner's G44: "Exploit and exert are
#: optional costs, priced by the ruling on costs"): exploit's creature, a
#: plain creature of yours (CR 702.110a: "you may sacrifice a creature"), and
#: exert's choice (CR 701.43a: "you choose to have it not untap during your
#: next untap step"), which the number's own exert reading already prices
#: (the owner's G74: "the slower attack rate is the cost, and \"When you do\"
#: adds no condition").
PRICED_KEYWORD_ACTIONS: frozenset[What] = frozenset({"plain_creature", "exert"})


def keyword_action_paid(s: Site) -> tuple[Payment, ...]:
    """What the card's own optional keyword action an instruction is bought
    by gives up, priced as a cost (:data:`PRICED_KEYWORD_ACTIONS`): the
    instruction (not the keyword's own record) holds the action's "you may"
    (written ``keyword``) and gives up the keyword's payment (Vulturous Aven's
    "When this creature exploits a creature, you draw two cards": the
    creature exploited; Watchful Naga's "You may exert this creature as it
    attacks. When you do, draw a card": the exert)."""
    if s.record.role == "keyword" or not any(
        x.written == "keyword" and your_option(x) for x in s.record.decides
    ):
        return ()
    actions = {keyword for keyword, _what in KEYWORD_ACTION_EVENTS.values()}
    return tuple(
        p
        for k in s.record.gives_up
        if k.origin == "keyword"
        and (p := s.terms.payments.get(k)) is not None
        and p.leaf in actions
        and p.what in PRICED_KEYWORD_ACTIONS
    )


def optional(s: Site, *, share: Share | None = None) -> bool:
    """Whether the controller may decline it (§4.3: ``decides.who=you,
    how=may``, not carried, no ``gives_up`` it pays for): a "you may" of
    theirs taken for it (not one whose declined arm it is), wherever the
    record writes it (the instruction, its trigger, a named player, an "up
    to", a keyword, a replacement), not carried from an earlier instruction,
    and no creature, nor any other payment, given up for it priced as a cost
    (:func:`priced_option`); a keyword action's "may", whose give-up is a
    cost of the instructions it buys (:func:`keyword_action_paid`), is no
    option of theirs, their own "may" one ("When Sidisi exploits a creature,
    you may search your library")."""
    s = _at(s, share)
    paid = keyword_action_paid(s)
    own = (x for x in s.record.decides if not (paid and x.written == "keyword"))
    return (
        any(map(your_option, own))
        and creatures_given(s) == _keyword_creatures(paid)
        and not _priced(s)
    )


def _keyword_creatures(paid: tuple[Payment, ...]) -> int:
    """The plain creatures a keyword action's payments give up (exploit's)."""
    return sum(p.count or 1 for p in paid if p.what == "plain_creature")


def may_decline(s: Site, *, share: Share | None = None) -> bool:
    """Whether the controller may decline it as it resolves: a "you may" of
    theirs taken for it (:func:`optional`), or an option of theirs priced as
    a cost that it waits on or is (:func:`creatures_given`: "you may sacrifice
    another creature. If you do, add an amount of {R} …" — Fire Lord Ozai;
    :func:`priced_option`):
    a cost is no option of :func:`optional`'s, yet declining it declines what
    waits on it (CR 118.12: the "If [a player] [does]" clause "checks whether
    the player chose to pay an optional cost"). The mana number's floor on a
    use its controller chooses (``mana_impact.chooses``) reads it."""
    s = _at(s, share)
    if any(map(your_option, s.record.decides)):
        return True
    a = s.record.after
    asked = s.terms.asked_by.get(s.key, ())
    return _priced(s) or (
        creatures_given(s) > 0
        and ((a is not None and _your_cost(a)) or any(map(_your_cost, asked)))
    )


#: The conditions that ask whether the controller took a way to cast the card, or paid
#: an additional cost, that they need not (phase's leaves): a kicker or bargain paid
#: (CR 702.33a, 702.166a: "you may"), an evoke, blitz or emerge cast (CR 118.9: an
#: alternative cost). Not whether the card was cast at all (``WasCast``: "if you cast
#: it"), nor what mana was spent.
CHOSEN_WAYS: frozenset[str] = frozenset(
    {
        "AdditionalCostPaid",
        "AdditionalCostPaidInstead",
        "AlternativeManaCostPaid",
        "CastVariantPaid",
        "CastVariantPaidInstead",
        "CastVariantPaidPersistent",
        "CastViaKicker",
        "CastingAsVariant",
    }
)

#: What a way out of an "unless" gives up that is a permanent of the controller's too
#: (champion's "unless you exile another [object] you control", CR 702.72a;
#: "unless you return another creature you control to its owner's hand"): one of
#: theirs goes whichever they choose.
PERMANENTS_GIVEN: frozenset[What] = frozenset(
    {
        "plain_creature",
        "named_sacrifice",
        "land",
        "return",
        "exile_other",
        "event_object",
        "the_card",
        "token",
    }
)


def avoidable(s: Site, *, share: Share | None = None) -> bool:
    """Whether the controller may leave it undone in a use the numbers count: the
    use happens and they choose not to. A fact of the record, no condition and no
    price (:func:`optional` leaves a "you may" priced as a cost out; this holds it):

    * a "you may" of theirs, on it or carried to it ("you may return another target
      nonland permanent you control to its owner's hand"), or an "if you do" / "if
      you don't" on an option of theirs;
    * a cost they need not pay, or can pay another way: an optional additional cost
      (kicker, bargain, casualty), an alternative cost (emerge), one of two costs
      ("sacrifice a land or discard a card");
    * what happens only where they took such a way (:data:`CHOSEN_WAYS`: evoke's
      "if its evoke cost was paid, sacrifice it");
    * what a payment of theirs stops ("sacrifice it unless you pay {2}", CR 118.12a),
      but where the payment gives up a permanent of theirs too
      (:data:`PERMANENTS_GIVEN`).

    An activation cost is none of these: a use of the ability is a use that paid."""
    s = _at(s, share)
    paid = s.terms.payments.get(s.key)
    if paid is not None and paid.surface != "mandatory":
        return True
    if any(d.who == "you" and d.how == "may" for d in s.record.decides):
        return True
    a = s.record.after
    if a is not None and a.decider == "you":
        return True
    if any(d.who == "you" and d.how == "unless" for d in s.record.decides):
        given = {p.what for k in s.record.gives_up if (p := s.terms.payments.get(k))}
        return not given & PERMANENTS_GIVEN
    return any(c.leaf in CHOSEN_WAYS for c in s.record.conditions)


def follows_an_option(s: Site, *, share: Share | None = None) -> bool:
    """Whether the instruction is what an "if you do" or "when you do" adds to a free
    option of the controller's ("you may put a creature card from your hand onto the
    battlefield. If you do, return this creature to its owner's hand"): each use that
    takes the option brings it, where :func:`avoidable` says it can be left undone by
    leaving the option (Unlucky Cabbage Merchant, Dermoplasm)."""
    after = _at(s, share).record.after
    return (
        after is not None
        and after.decider == "you"
        and after.relation in ("did", "when_did")
        and after.waits_on == "free_option"
    )


def paid_on_resolution(s: Site, *, share: Share | None = None) -> bool:
    """Whether the instruction is one that a typed instruction of the same
    ability waits on with an "if you do" or a "when you do", as the price of
    what follows. CR 118.12: "Some spells, activated abilities, and triggered
    abilities read, '[Do something]. If [a player] [does, doesn't, or can't],
    [effect].' Or '[A player] may [do something]. If [that player] [does,
    doesn't, or can't], [effect].' The action [do something] is a cost, paid
    when the spell or ability resolves." So a mandatory instruction is a price
    too, and an option of the controller's where it gives something up
    (:func:`_your_cost`; "you may" carried to it before the wait counts: "you
    may pay {3} and sacrifice it. If you do"). A reflexive "when you do" (CR
    603.12: an ability that "triggers "when [a player] [does or doesn't]" take
    that action"; its example, Heart-Piercer Manticore's, "triggers only when
    you sacrifice another creature due to the original triggered ability") is
    no "cost" in 118.12's word, but is paid in the same way and read alike
    (Gogo, Mysterious Mime's copy and Superior Spider-Man's give nothing up, and
    are no price).
    A wait phase left parked (``Unimplemented``) is not typed; an "if you
    don't" or "when you don't" asks about no payment. A cost of casting the
    spell (kicker, bargain, casualty) has no such wait. An arm of a choice the wait is
    on is the price of the uses that take it ("you may sacrifice an artifact or discard
    a card. If you do")."""
    s = _at(s, share)
    return any(
        w.relation in ("did", "when_did")
        and (_your_cost(w) or w.waits_on == "mandatory")
        and s.terms.typed_wait(on, w)
        and (
            on == s.key
            or s.key in s.terms.carried_before_wait(on)
            or s.terms.is_an_arm_of(on, s.key)
        )
        for on, waits in s.terms.asked_by.items()
        for w in waits
    )


def your_option(d: Decider, *, share: Share | None = None) -> bool:
    """Whether a decider is a "you may" of the controller's taken for the
    instruction and not carried from an earlier one (:func:`optional`), read
    on ``share`` (an aligned decider who may be the controller is the
    share's player: the one reading :func:`resolved` gives a decider)."""
    d = _on_share(d, share)
    return d.who == "you" and d.how == "may" and d.arm == "taken" and not d.carried


def creatures_given(s: Site) -> int:
    """The plain creatures of the controller's given up for it as the ability
    resolves, priced as a cost (§4.3 ``sacrifices``, the resolving part: the
    instruction itself, the option an "if you do" / "when you do" on it
    waits on, :func:`_priced_wait`, or exploit's creature for an instruction
    its exploit buys, :func:`keyword_action_paid`), by each payment's count;
    an activation cost's are the use facts' own (``deaths.unit_use_facts``)."""
    n = _keyword_creatures(keyword_action_paid(s))
    if _given_itself(s):
        p = s.terms.payments[s.key]
        n += p.count or 1
    a = s.record.after
    if a is not None and _priced_after(s):
        op = s.terms.payments.get(a.on) if a.on is not None else None
        n += (op.count or 1) if op else 1
    return n


def own_cost_paid(s: Site) -> tuple[Payment, ...]:
    """The alternative cost of the cast the instruction is (``CastFromZone``'s
    ``alt_ability_cost``, :meth:`_Builder._cast_terms`), where the cast is the
    controller's own option and every payment of that cost is one the board
    prices as it prices the same payment in an activation cost
    (:data:`PRICED_ON_RESOLUTION`, a measured supply): "You may cast that card
    by discarding a card rather than paying its mana cost" (The Infamous
    Cruelclaw) gives up a card from the cards you can spare. CR 118.9: an
    alternative cost is paid instead of the mana cost. A cost of no measured
    supply, or of an amount the record cannot count, is none here."""
    if not any(map(your_option, s.record.decides)):
        return ()
    paid = tuple(
        p
        for k in s.record.gives_up
        if k[:3] == s.key[:3]
        and k.path[: len(s.key.path) + 1] == (*s.key.path, "alt_ability_cost")
        and (p := s.terms.payments.get(k)) is not None
    )
    if paid and all(
        p.what in PRICED_ON_RESOLUTION
        and p.supply == "measured"
        and p.count is not None
        for p in paid
    ):
        return paid
    return ()


def _given_on_resolution(s: Site) -> tuple[Payment, ...]:
    """What the option priced as a cost (:func:`priced_option`) or the
    mandatory cost the board prices (:func:`paid_mandatory`) that the
    instruction waits on gives up as the ability resolves
    (:attr:`TreeTerms.given_with`), or the priced alternative cost of the
    cast it is (:func:`own_cost_paid`); none for any other wait."""
    own = own_cost_paid(s)
    if own:
        return own
    a = s.record.after
    if (
        a is None
        or a.on is None
        or not (priced_option(s.terms, a) or paid_mandatory(a))
    ):
        return ()
    return s.terms.given_with.get(a.on, ())


def supplies_given(s: Site) -> tuple[tuple[str, int], ...]:
    """The measured supplies given up for the instruction as the ability
    resolves (§4.3 ``spends``, the resolving part; :func:`supplies_spent` is
    the activation cost's): the pools of what the option priced as a cost
    (:func:`priced_option`) or the mandatory cost the board prices
    (:func:`paid_mandatory`) that it waits on gives up (:attr:`TreeTerms.
    given_with`), by each payment's count, summed by pool and sorted: "At the
    beginning of your end step, you may discard a card. If you do, draw a
    card" caps the draw by the cards you can spare, as a discard in an
    activation cost does."""
    return supplies.add_spends(
        *(
            ((p.pool, 1 if p.count is None else p.count),)
            for p in _given_on_resolution(s)
            if p.supply == "measured" and p.pool
        )
    )


def counters_given(s: Site) -> supplies.Uses | None:
    """How many uses the card's own counters pay for where the instruction
    waits on the option priced as a cost (:func:`priced_option`) or the
    mandatory cost the board prices (:func:`paid_mandatory`) that removes
    them as the ability resolves (§4.3 ``counter_uses``, the resolving part;
    an activation cost's is the use facts'): "At the beginning of your end
    step, remove a hope counter from this enchantment. If you do, draw a
    card." (Dawn of a New Age) draws no more often than the counters it
    enters with pay for, as a cost removing them in an activation cost does;
    ``None`` for any other."""
    return supplies.fewer_uses(
        *(
            p.uses
            for p in _given_on_resolution(s)
            if p.what == "own_counters" and p.supply == "measured"
        )
    )


def activation_payments(s: Site) -> Iterator[Payment]:
    """The payments the instruction's ability gives up as it is activated,
    in the order the cost writes them (each a leaf the record places)."""
    for key in s.record.gives_up:
        p = s.terms.payments.get(key)
        if p is not None and p.when == "activation":
            yield p


def creatures_paid(s: Site) -> int:
    """The plain creatures of the controller's its ability's activation cost
    gives up (§4.3 ``sacrifices``, the activation part: "{2}{B}, Sacrifice a
    creature: …"), by each payment's count, one where it states none."""
    return sum(
        p.count or 1 for p in activation_payments(s) if p.what == "plain_creature"
    )


def supplies_spent(s: Site) -> tuple[tuple[str, int], ...]:
    """The measured supplies its ability's activation cost spends (§4.3
    ``spends``: a payment whose supply the count-once whitelist measures, by
    the pool it caps the uses by and its count), summed by pool and sorted."""
    return supplies.add_spends(
        *(
            ((p.pool, 1 if p.count is None else p.count),)
            for p in activation_payments(s)
            if p.supply == "measured" and p.pool
        )
    )


def unmeasured_costs(s: Site) -> tuple[str, ...]:
    """The cost leaves (phase's tags) its ability's activation cost gives up
    whose supply the count-once whitelist does not measure (§4.3 ``unpriced``
    words: a payment ``unmeasured``), in the order the cost writes them."""
    return tuple(p.leaf for p in activation_payments(s) if p.supply == "unmeasured")


def _asked_of_target(wrapper: object) -> object:
    """:attr:`Outcome.asks` of an "instead" sub-ability."""
    cond = getattr(wrapper, "condition", None)
    if tag_of(cond) == "ConditionInstead":
        cond = getattr(cond, "inner", None)
    if tag_of(cond) != "TargetMatchesFilter":
        return None
    return getattr(cond, "filter", None)


def outcomes(s: Site) -> tuple[Outcome, ...]:
    """The exclusive outcomes the instruction sits in, outermost first, an
    "if you win" written as a condition among them (``won``, its group not
    typed)."""
    return s.record.outcome
