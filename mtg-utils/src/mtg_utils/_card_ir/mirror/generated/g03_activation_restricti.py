"""GENERATED — DO NOT EDIT BY HAND (ADR-0035, Stage 2).

Codegen'd from ``tests/fixtures/phase_mirror_schema.json`` by
``mtg_utils._card_ir.mirror.codegen`` (run via ``build-card-ir-substrate``).

Part of the generated typed-mirror package (see this directory's
``__init__.py``). This module holds content keys ``activation_restrictions`` ..
``attacker`` (25 keys).

Class naming: ``S_<ckey>`` for a struct shape, ``T_<ckey>__<tag>`` for a tagged
shape, ``U_<ckey>`` for the union of all tagged shapes at one content_key.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar

from mtg_utils._card_ir.mirror.runtime import (
    MISSING,
    MirrorVariant,
    TypedMirrorNode,
)

if TYPE_CHECKING:
    from mtg_utils._card_ir.mirror.generated.g04_attacker_restriction import (
        S_characteristics,
        U_colors,
    )
    from mtg_utils._card_ir.mirror.generated.g05_condition import (
        U_condition,
    )
    from mtg_utils._card_ir.mirror.generated.g07_costs import (
        S_data,
        S_definition,
        U_count,
        U_data,
    )
    from mtg_utils._card_ir.mirror.generated.g09_else_ability import (
        U_enter_with_counters,
        U_exprs,
        U_filter,
        U_filters,
    )
    from mtg_utils._card_ir.mirror.generated.g10_inner import (
        U_inner,
        U_land_filter,
        U_left,
    )
    from mtg_utils._card_ir.mirror.generated.g11_modifications import (
        U_only_tag,
        U_owner,
    )
    from mtg_utils._card_ir.mirror.generated.g12_player import (
        U_power,
    )
    from mtg_utils._card_ir.mirror.generated.g13_properties import (
        U_properties,
        U_protected_scope,
    )
    from mtg_utils._card_ir.mirror.generated.g14_qty import (
        U_qty,
    )
    from mtg_utils._card_ir.mirror.generated.g15_recipient import (
        U_reference,
        U_right,
    )
    from mtg_utils._card_ir.mirror.generated.g16_selection_constraint import (
        S_static_abilities,
        U_spell_filter,
    )
    from mtg_utils._card_ir.mirror.generated.g17_target import (
        S_trigger,
        U_toughness,
        U_value,
    )


# --- struct shapes (untagged records, one per content_key) ---


@dataclass(frozen=True)
class S_additional_token_spec(TypedMirrorNode):
    characteristics: S_characteristics
    controller: int
    count: U_count
    enter_with_counters: list[U_enter_with_counters]
    enters_attacking: bool
    sacrifice_at: None
    script_name: str
    source_id: int
    static_abilities: list[S_static_abilities]
    tapped: bool


@dataclass(frozen=True)
class S_at_resolution(TypedMirrorNode):
    pass


# --- tagged shapes (discriminated enum nodes) ---


@dataclass(frozen=True)
class T_activation_restrictions__AsInstant(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AsInstant"


@dataclass(frozen=True)
class T_activation_restrictions__AsSorcery(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AsSorcery"


@dataclass(frozen=True)
class T_activation_restrictions__BeforeAttackersDeclared(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BeforeAttackersDeclared"


@dataclass(frozen=True)
class T_activation_restrictions__BeforeCombatDamage(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BeforeCombatDamage"


@dataclass(frozen=True)
class T_activation_restrictions__ClassLevelIs(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ClassLevelIs"
    data: MirrorVariant


@dataclass(frozen=True)
class T_activation_restrictions__CounterThreshold(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CounterThreshold"
    data: S_data


@dataclass(frozen=True)
class T_activation_restrictions__DuringCombat(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DuringCombat"


@dataclass(frozen=True)
class T_activation_restrictions__DuringYourTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DuringYourTurn"


@dataclass(frozen=True)
class T_activation_restrictions__DuringYourUpkeep(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DuringYourUpkeep"


@dataclass(frozen=True)
class T_activation_restrictions__IsSolved(TypedMirrorNode):
    _tag: ClassVar[str | None] = "IsSolved"


@dataclass(frozen=True)
class T_activation_restrictions__LevelCounterRange(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LevelCounterRange"
    data: S_data | MirrorVariant


@dataclass(frozen=True)
class T_activation_restrictions__MatchesCardCastTiming(TypedMirrorNode):
    _tag: ClassVar[str | None] = "MatchesCardCastTiming"


@dataclass(frozen=True)
class T_activation_restrictions__MaxTimesEachTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "MaxTimesEachTurn"
    data: MirrorVariant


@dataclass(frozen=True)
class T_activation_restrictions__OnlyOnce(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OnlyOnce"


@dataclass(frozen=True)
class T_activation_restrictions__OnlyOnceEachTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OnlyOnceEachTurn"


@dataclass(frozen=True)
class T_activation_restrictions__RequiresCondition(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RequiresCondition"
    data: MirrorVariant


@dataclass(frozen=True)
class T_activation_source_filter__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_activation_source_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_activator__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_activator__Opponent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Opponent"


@dataclass(frozen=True)
class T_activator_filter__All(TypedMirrorNode):
    _tag: ClassVar[str | None] = "All"


@dataclass(frozen=True)
class T_activator_filter__Opponent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Opponent"


@dataclass(frozen=True)
class T_activity__ActivateAbilities(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ActivateAbilities"
    exemption: str
    only_tag: U_only_tag = MISSING


@dataclass(frozen=True)
class T_activity__Attack(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Attack"
    defended: str | MirrorVariant
    protected_scope: U_protected_scope = MISSING


@dataclass(frozen=True)
class T_activity__BlockWithMoreThan(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BlockWithMoreThan"
    max: int


@dataclass(frozen=True)
class T_activity__CastOnlyFromZones(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CastOnlyFromZones"
    allowed_zones: list[object]


@dataclass(frozen=True)
class T_activity__CastSpells(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CastSpells"
    spell_filter: U_spell_filter = MISSING


@dataclass(frozen=True)
class T_activity__PlayLands(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PlayLands"
    land_filter: U_land_filter


@dataclass(frozen=True)
class T_activity__ProhibitPlayFromZone(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ProhibitPlayFromZone"
    zone: str


@dataclass(frozen=True)
class T_additional_cost__Choice(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Choice"
    data: list[U_data | S_data | MirrorVariant]


@dataclass(frozen=True)
class T_additional_cost__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_additional_cost__Kicker(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Kicker"
    data: S_data | MirrorVariant


@dataclass(frozen=True)
class T_additional_cost__Optional(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Optional"
    data: S_data | MirrorVariant


@dataclass(frozen=True)
class T_additional_cost__Required(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Required"
    data: U_data


@dataclass(frozen=True)
class T_additional_filter__Cmc(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cmc"
    comparator: str
    value: U_value


@dataclass(frozen=True)
class T_additional_filter__DoubleFaced(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DoubleFaced"


@dataclass(frozen=True)
class T_additional_filter__IsChosenCreatureType(TypedMirrorNode):
    _tag: ClassVar[str | None] = "IsChosenCreatureType"


@dataclass(frozen=True)
class T_additional_filter__MatchesLastChosenCardPredicate(TypedMirrorNode):
    _tag: ClassVar[str | None] = "MatchesLastChosenCardPredicate"


@dataclass(frozen=True)
class T_additional_filter__PtComparison(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PtComparison"
    comparator: str
    scope: str
    stat: str
    value: U_value


@dataclass(frozen=True)
class T_additional_filter__SharesQuality(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SharesQuality"
    quality: str
    reference: U_reference


@dataclass(frozen=True)
class T_additional_members__Token(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Token"
    colors: list[U_colors]
    count: U_count
    enters_attacking: bool
    keywords: list[MirrorVariant]
    name: str
    owner: U_owner
    power: U_power
    tapped: bool
    toughness: U_toughness
    types: list[object]
    attach_to: U_attach_to = MISSING
    host_choice_timing: str = MISSING
    static_abilities: list[S_static_abilities] = MISSING


@dataclass(frozen=True)
class T_additional_modifications__AddColor(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AddColor"
    color: str


@dataclass(frozen=True)
class T_additional_modifications__AddCounterOnEnter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AddCounterOnEnter"
    count: U_count
    counter_type: str
    if_type: str | None


@dataclass(frozen=True)
class T_additional_modifications__AddKeyword(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AddKeyword"
    keyword: str | MirrorVariant


@dataclass(frozen=True)
class T_additional_modifications__AddSubtype(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AddSubtype"
    subtype: str


@dataclass(frozen=True)
class T_additional_modifications__AddSupertype(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AddSupertype"
    supertype: str


@dataclass(frozen=True)
class T_additional_modifications__AddType(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AddType"
    core_type: str


@dataclass(frozen=True)
class T_additional_modifications__GrantAbility(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GrantAbility"
    definition: S_definition


@dataclass(frozen=True)
class T_additional_modifications__GrantStaticAbility(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GrantStaticAbility"
    definition: S_definition


@dataclass(frozen=True)
class T_additional_modifications__GrantTrigger(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GrantTrigger"
    trigger: S_trigger


@dataclass(frozen=True)
class T_additional_modifications__RemoveAllSubtypes(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RemoveAllSubtypes"
    set: str


@dataclass(frozen=True)
class T_additional_modifications__RemoveManaCost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RemoveManaCost"


@dataclass(frozen=True)
class T_additional_modifications__RemoveSupertype(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RemoveSupertype"
    supertype: str


@dataclass(frozen=True)
class T_additional_modifications__RetainAllOtherAbilitiesFromSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RetainAllOtherAbilitiesFromSource"


@dataclass(frozen=True)
class T_additional_modifications__RetainPrintedAbilityFromSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RetainPrintedAbilityFromSource"
    source_ability_index: int


@dataclass(frozen=True)
class T_additional_modifications__RetainPrintedTriggerFromSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RetainPrintedTriggerFromSource"
    source_trigger_index: int


@dataclass(frozen=True)
class T_additional_modifications__SetCardTypes(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetCardTypes"
    core_types: list[object]


@dataclass(frozen=True)
class T_additional_modifications__SetColor(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetColor"
    colors: list[U_colors]


@dataclass(frozen=True)
class T_additional_modifications__SetName(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetName"
    name: str


@dataclass(frozen=True)
class T_additional_modifications__SetPower(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetPower"
    value: int


@dataclass(frozen=True)
class T_additional_modifications__SetPowerDynamic(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetPowerDynamic"
    value: U_value


@dataclass(frozen=True)
class T_additional_modifications__SetStartingLoyalty(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetStartingLoyalty"
    value: int


@dataclass(frozen=True)
class T_additional_modifications__SetToughness(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetToughness"
    value: int


@dataclass(frozen=True)
class T_additional_modifications__SetToughnessDynamic(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetToughnessDynamic"
    value: U_value


@dataclass(frozen=True)
class T_affected__And(TypedMirrorNode):
    _tag: ClassVar[str | None] = "And"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_affected__Any(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Any"


@dataclass(frozen=True)
class T_affected__AttachedTo(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AttachedTo"


@dataclass(frozen=True)
class T_affected__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_affected__EventTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EventTarget"


@dataclass(frozen=True)
class T_affected__HasChosenName(TypedMirrorNode):
    _tag: ClassVar[str | None] = "HasChosenName"


@dataclass(frozen=True)
class T_affected__LastCreated(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LastCreated"


@dataclass(frozen=True)
class T_affected__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_affected__OriginalSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OriginalSource"


@dataclass(frozen=True)
class T_affected__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_affected__Player(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Player"


@dataclass(frozen=True)
class T_affected__PlayerWhoChoseLabel(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PlayerWhoChoseLabel"
    label: str


@dataclass(frozen=True)
class T_affected__ScopedPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ScopedPlayer"


@dataclass(frozen=True)
class T_affected__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_affected__SourceOrPaired(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SourceOrPaired"


@dataclass(frozen=True)
class T_affected__TrackedSet(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TrackedSet"
    id: int


@dataclass(frozen=True)
class T_affected__TrackedSetFiltered(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TrackedSetFiltered"
    filter: U_filter
    id: int


@dataclass(frozen=True)
class T_affected__TriggeringPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringPlayer"


@dataclass(frozen=True)
class T_affected__TriggeringSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringSource"


@dataclass(frozen=True)
class T_affected__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_affected_players__AllPlayers(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AllPlayers"


@dataclass(frozen=True)
class T_affected_players__DefendingPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DefendingPlayer"


@dataclass(frozen=True)
class T_affected_players__OpponentsOfSourceController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OpponentsOfSourceController"


@dataclass(frozen=True)
class T_affected_players__ParentObjectTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentObjectTarget"
    data: MirrorVariant


@dataclass(frozen=True)
class T_affected_players__ParentTargetedPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTargetedPlayer"


@dataclass(frozen=True)
class T_affected_players__ScopedPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ScopedPlayer"


@dataclass(frozen=True)
class T_affected_players__SourceController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SourceController"


@dataclass(frozen=True)
class T_affected_players__TargetedPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TargetedPlayer"


@dataclass(frozen=True)
class T_after__FirstOfTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "FirstOfTurn"
    data: str


@dataclass(frozen=True)
class T_after__ThisPhase(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ThisPhase"
    data: MirrorVariant


@dataclass(frozen=True)
class T_after__ThisStep(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ThisStep"


@dataclass(frozen=True)
class T_alt_ability_cost__Discard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Discard"
    count: U_count
    filter: None
    random: bool
    self_ref: bool


@dataclass(frozen=True)
class T_alt_ability_cost__KeywordCostOfCastSpell(TypedMirrorNode):
    _tag: ClassVar[str | None] = "KeywordCostOfCastSpell"
    keyword: str


@dataclass(frozen=True)
class T_alt_ability_cost__PayEnergy(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayEnergy"
    amount: U_amount


@dataclass(frozen=True)
class T_alt_ability_cost__PayLife(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayLife"
    amount: U_amount


@dataclass(frozen=True)
class T_alt_cost__PayLife(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayLife"
    amount: U_amount


@dataclass(frozen=True)
class T_amount__ClampMin(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ClampMin"
    inner: U_inner
    minimum: int


@dataclass(frozen=True)
class T_amount__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_amount__Difference(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Difference"
    left: U_left
    right: U_right


@dataclass(frozen=True)
class T_amount__DivideRounded(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DivideRounded"
    divisor: int
    inner: U_inner
    rounding: str


@dataclass(frozen=True)
class T_amount__Fixed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Fixed"
    value: int


@dataclass(frozen=True)
class T_amount__Max(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Max"
    exprs: list[U_exprs]


@dataclass(frozen=True)
class T_amount__Multiply(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Multiply"
    factor: int
    inner: U_inner


@dataclass(frozen=True)
class T_amount__Offset(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Offset"
    inner: U_inner
    offset: int


@dataclass(frozen=True)
class T_amount__Ref(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Ref"
    qty: U_qty


@dataclass(frozen=True)
class T_amount__Sum(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Sum"
    exprs: list[U_exprs]


@dataclass(frozen=True)
class T_amount_dynamic__Ref(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Ref"
    qty: U_qty


@dataclass(frozen=True)
class T_announced_x__Offset(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Offset"
    inner: U_inner
    offset: int


@dataclass(frozen=True)
class T_announced_x__Ref(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Ref"
    qty: U_qty


@dataclass(frozen=True)
class T_arranger__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_attach_to__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_attach_to__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_attachment__GrantingObject(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GrantingObject"


@dataclass(frozen=True)
class T_attachment__LastCreated(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LastCreated"


@dataclass(frozen=True)
class T_attachment__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_attachment__OriginalSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OriginalSource"


@dataclass(frozen=True)
class T_attachment__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_attachment__ParentTargetSlot(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTargetSlot"
    index: int


@dataclass(frozen=True)
class T_attachment__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_attachment__TriggeringSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringSource"


@dataclass(frozen=True)
class T_attachment__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_attack_cost_condition__Not(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Not"
    condition: U_condition


@dataclass(frozen=True)
class T_attack_destination__EachPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EachPlayer"
    data: S_data


@dataclass(frozen=True)
class T_attack_destination__Player(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Player"
    data: S_data


@dataclass(frozen=True)
class T_attacker__EventSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EventSource"


@dataclass(frozen=True)
class T_attacker__Source(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Source"


@dataclass(frozen=True)
class T_attacker__Target(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Target"


# --- discriminated-union aliases (one per tagged content_key) ---

type U_activation_restrictions = (
    T_activation_restrictions__AsInstant
    | T_activation_restrictions__AsSorcery
    | T_activation_restrictions__BeforeAttackersDeclared
    | T_activation_restrictions__BeforeCombatDamage
    | T_activation_restrictions__ClassLevelIs
    | T_activation_restrictions__CounterThreshold
    | T_activation_restrictions__DuringCombat
    | T_activation_restrictions__DuringYourTurn
    | T_activation_restrictions__DuringYourUpkeep
    | T_activation_restrictions__IsSolved
    | T_activation_restrictions__LevelCounterRange
    | T_activation_restrictions__MatchesCardCastTiming
    | T_activation_restrictions__MaxTimesEachTurn
    | T_activation_restrictions__OnlyOnce
    | T_activation_restrictions__OnlyOnceEachTurn
    | T_activation_restrictions__RequiresCondition
)
type U_activation_source_filter = (
    T_activation_source_filter__SelfRef | T_activation_source_filter__Typed
)
type U_activator = T_activator__Controller | T_activator__Opponent
type U_activator_filter = T_activator_filter__All | T_activator_filter__Opponent
type U_activity = (
    T_activity__ActivateAbilities
    | T_activity__Attack
    | T_activity__BlockWithMoreThan
    | T_activity__CastOnlyFromZones
    | T_activity__CastSpells
    | T_activity__PlayLands
    | T_activity__ProhibitPlayFromZone
)
type U_additional_cost = (
    T_additional_cost__Choice
    | T_additional_cost__Cost
    | T_additional_cost__Kicker
    | T_additional_cost__Optional
    | T_additional_cost__Required
)
type U_additional_filter = (
    T_additional_filter__Cmc
    | T_additional_filter__DoubleFaced
    | T_additional_filter__IsChosenCreatureType
    | T_additional_filter__MatchesLastChosenCardPredicate
    | T_additional_filter__PtComparison
    | T_additional_filter__SharesQuality
)
type U_additional_members = T_additional_members__Token
type U_additional_modifications = (
    T_additional_modifications__AddColor
    | T_additional_modifications__AddCounterOnEnter
    | T_additional_modifications__AddKeyword
    | T_additional_modifications__AddSubtype
    | T_additional_modifications__AddSupertype
    | T_additional_modifications__AddType
    | T_additional_modifications__GrantAbility
    | T_additional_modifications__GrantStaticAbility
    | T_additional_modifications__GrantTrigger
    | T_additional_modifications__RemoveAllSubtypes
    | T_additional_modifications__RemoveManaCost
    | T_additional_modifications__RemoveSupertype
    | T_additional_modifications__RetainAllOtherAbilitiesFromSource
    | T_additional_modifications__RetainPrintedAbilityFromSource
    | T_additional_modifications__RetainPrintedTriggerFromSource
    | T_additional_modifications__SetCardTypes
    | T_additional_modifications__SetColor
    | T_additional_modifications__SetName
    | T_additional_modifications__SetPower
    | T_additional_modifications__SetPowerDynamic
    | T_additional_modifications__SetStartingLoyalty
    | T_additional_modifications__SetToughness
    | T_additional_modifications__SetToughnessDynamic
)
type U_affected = (
    T_affected__And
    | T_affected__Any
    | T_affected__AttachedTo
    | T_affected__Controller
    | T_affected__EventTarget
    | T_affected__HasChosenName
    | T_affected__LastCreated
    | T_affected__Or
    | T_affected__OriginalSource
    | T_affected__ParentTarget
    | T_affected__Player
    | T_affected__PlayerWhoChoseLabel
    | T_affected__ScopedPlayer
    | T_affected__SelfRef
    | T_affected__SourceOrPaired
    | T_affected__TrackedSet
    | T_affected__TrackedSetFiltered
    | T_affected__TriggeringPlayer
    | T_affected__TriggeringSource
    | T_affected__Typed
)
type U_affected_players = (
    T_affected_players__AllPlayers
    | T_affected_players__DefendingPlayer
    | T_affected_players__OpponentsOfSourceController
    | T_affected_players__ParentObjectTarget
    | T_affected_players__ParentTargetedPlayer
    | T_affected_players__ScopedPlayer
    | T_affected_players__SourceController
    | T_affected_players__TargetedPlayer
)
type U_after = T_after__FirstOfTurn | T_after__ThisPhase | T_after__ThisStep
type U_alt_ability_cost = (
    T_alt_ability_cost__Discard
    | T_alt_ability_cost__KeywordCostOfCastSpell
    | T_alt_ability_cost__PayEnergy
    | T_alt_ability_cost__PayLife
)
type U_alt_cost = T_alt_cost__PayLife
type U_amount = (
    T_amount__ClampMin
    | T_amount__Cost
    | T_amount__Difference
    | T_amount__DivideRounded
    | T_amount__Fixed
    | T_amount__Max
    | T_amount__Multiply
    | T_amount__Offset
    | T_amount__Ref
    | T_amount__Sum
)
type U_amount_dynamic = T_amount_dynamic__Ref
type U_announced_x = T_announced_x__Offset | T_announced_x__Ref
type U_arranger = T_arranger__Controller
type U_attach_to = T_attach_to__ParentTarget | T_attach_to__Typed
type U_attachment = (
    T_attachment__GrantingObject
    | T_attachment__LastCreated
    | T_attachment__Or
    | T_attachment__OriginalSource
    | T_attachment__ParentTarget
    | T_attachment__ParentTargetSlot
    | T_attachment__SelfRef
    | T_attachment__TriggeringSource
    | T_attachment__Typed
)
type U_attack_cost_condition = T_attack_cost_condition__Not
type U_attack_destination = (
    T_attack_destination__EachPlayer | T_attack_destination__Player
)
type U_attacker = T_attacker__EventSource | T_attacker__Source | T_attacker__Target
