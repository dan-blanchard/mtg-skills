"""GENERATED — DO NOT EDIT BY HAND (ADR-0035, Stage 2).

Codegen'd from ``tests/fixtures/phase_mirror_schema.json`` by
``mtg_utils._card_ir.mirror.codegen`` (run via ``build-card-ir-substrate``).

Part of the generated typed-mirror package (see this directory's
``__init__.py``). This module holds content keys ``target`` ..
``zone_selection`` (36 keys).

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
    from mtg_utils._card_ir.mirror.generated.g03_activation_restricti import (
        U_attack_cost_condition,
    )
    from mtg_utils._card_ir.mirror.generated.g04_attacker import (
        S_blocker_count,
    )
    from mtg_utils._card_ir.mirror.generated.g05_condition import (
        U_condition,
    )
    from mtg_utils._card_ir.mirror.generated.g06_conditional_enter_wi import (
        U_constraint,
        U_cost,
    )
    from mtg_utils._card_ir.mirror.generated.g07_costs import (
        S_counter_filter,
        S_damage_amount,
        U_count,
        U_count_source,
        U_destination_constraint,
    )
    from mtg_utils._card_ir.mirror.generated.g08_duplicate_of import (
        U_effect,
    )
    from mtg_utils._card_ir.mirror.generated.g09_else_ability import (
        S_execute,
        U_exprs,
        U_filter,
        U_filters,
        U_gotcha_condition,
    )
    from mtg_utils._card_ir.mirror.generated.g10_host import (
        U_inner,
        U_mana_ability_produced,
    )
    from mtg_utils._card_ir.mirror.generated.g11_modifications import (
        U_origin,
        U_payer,
    )
    from mtg_utils._card_ir.mirror.generated.g12_permission import (
        U_player,
    )
    from mtg_utils._card_ir.mirror.generated.g13_properties import (
        U_properties,
    )
    from mtg_utils._card_ir.mirror.generated.g14_qty import (
        U_qty,
    )
    from mtg_utils._card_ir.mirror.generated.g15_recipient import (
        U_recipient,
        U_rhs,
    )
    from mtg_utils._card_ir.mirror.generated.g16_segment import (
        S_sub_ability,
        U_spell_cast_origin,
        U_tag,
        U_tap_cause,
    )


# --- struct shapes (untagged records, one per content_key) ---


@dataclass(frozen=True)
class S_target(TypedMirrorNode):
    role: str
    count_source: U_count_source = MISSING
    recipient: U_recipient = MISSING


@dataclass(frozen=True)
class S_target_condition(TypedMirrorNode):
    comparator: str
    rhs: U_rhs


@dataclass(frozen=True)
class S_trigger(TypedMirrorNode):
    batched: bool
    condition: U_condition | None
    constraint: U_constraint | None
    damage_kind: str
    description: str | None
    destination: str | None
    execute: S_execute | None
    mode: str | MirrorVariant
    optional: bool
    origin: str | None
    phase: str | None
    secondary: bool
    trigger_zones: list[object]
    valid_card: U_valid_card | None
    valid_source: U_valid_source | None
    valid_target: U_valid_target | None
    attack_target_filter: str = MISSING
    coin_flip_result: str = MISSING
    counter_filter: S_counter_filter | MirrorVariant = MISSING
    damage_received_grouping: str = MISSING
    spell_cast_origin: U_spell_cast_origin = MISSING
    unless_pay: S_unless_pay = MISSING
    zone_change_clauses: list[S_zone_change_clauses] = MISSING


@dataclass(frozen=True)
class S_triggers(TypedMirrorNode):
    batched: bool
    condition: U_condition | None
    constraint: U_constraint | None
    damage_kind: str
    description: str | None
    destination: str | None
    execute: S_execute | None
    mode: str | MirrorVariant
    optional: bool
    origin: str | None
    phase: str | None
    secondary: bool
    trigger_zones: list[object]
    valid_card: U_valid_card | None
    valid_source: U_valid_source | None
    valid_target: U_valid_target | None
    attack_cost_condition: U_attack_cost_condition = MISSING
    attack_declaration_ordinal: int = MISSING
    attack_target_filter: str | MirrorVariant = MISSING
    blocker_count: S_blocker_count | MirrorVariant = MISSING
    clash_result: str = MISSING
    coin_flip_result: str = MISSING
    counter_filter: S_counter_filter | MirrorVariant = MISSING
    damage_amount: S_damage_amount | list[S_damage_amount] = MISSING
    damage_received_grouping: str = MISSING
    destination_constraint: U_destination_constraint = MISSING
    die_result: MirrorVariant = MISSING
    expend_threshold: int = MISSING
    gotcha_condition: U_gotcha_condition = MISSING
    life_amount: list[object] = MISSING
    limit_leader_offset: int = MISSING
    mana_ability_produced: U_mana_ability_produced = MISSING
    origin_zones: list[object] = MISSING
    play_origin_qualifier: str = MISSING
    player_actions: list[object] = MISSING
    saga_chapter: int = MISSING
    scry_bottom_count: list[object] = MISSING
    spell_cast_origin: U_spell_cast_origin = MISSING
    tap_cause: U_tap_cause = MISSING
    taps_for_mana_produced: list[object] = MISSING
    unless_pay: S_unless_pay = MISSING
    valid_subject_player: U_valid_subject_player = MISSING
    zone_change_clauses: list[S_zone_change_clauses] = MISSING
    zone_change_occurrence: str = MISSING


@dataclass(frozen=True)
class S_unchosen_pile_effect(TypedMirrorNode):
    condition: None
    cost: None
    description: None
    duration: None
    effect: U_effect
    forward_result: bool
    kind: str
    optional: bool
    optional_targeting: bool
    sub_ability: None
    target_prompt: None


@dataclass(frozen=True)
class S_unit_span(TypedMirrorNode):
    end_byte: int
    first_line: int
    last_line: int
    ordinal_within_span: int
    precision: str
    start_byte: int


@dataclass(frozen=True)
class S_unless_pay(TypedMirrorNode):
    cost: U_cost
    payer: U_payer


@dataclass(frozen=True)
class S_value(TypedMirrorNode):
    denominator: int
    numerator: int
    rounding: str


@dataclass(frozen=True)
class S_win_effect(TypedMirrorNode):
    condition: None
    cost: None
    description: None
    duration: str | None
    effect: U_effect
    forward_result: bool
    kind: str
    optional: bool
    optional_targeting: bool
    sub_ability: S_sub_ability | None
    target_prompt: None
    declares_chosen_group: int = MISSING
    is_mana_ability: bool = MISSING
    reads_chosen_group: int = MISSING
    sub_link: str = MISSING


@dataclass(frozen=True)
class S_winner_effect(TypedMirrorNode):
    condition: None
    cost: None
    description: None
    duration: None
    effect: U_effect
    forward_result: bool
    kind: str
    optional: bool
    optional_targeting: bool
    sub_ability: None
    target_prompt: None


@dataclass(frozen=True)
class S_zone_change_clauses(TypedMirrorNode):
    origin: U_origin
    valid_card: U_valid_card
    destination: str = MISSING


# --- tagged shapes (discriminated enum nodes) ---


@dataclass(frozen=True)
class T_target__AllPlayers(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AllPlayers"


@dataclass(frozen=True)
class T_target__AmassedArmy(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AmassedArmy"


@dataclass(frozen=True)
class T_target__And(TypedMirrorNode):
    _tag: ClassVar[str | None] = "And"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_target__Any(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Any"


@dataclass(frozen=True)
class T_target__AttachedTo(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AttachedTo"


@dataclass(frozen=True)
class T_target__AttackedPlayerOrPlaneswalker(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AttackedPlayerOrPlaneswalker"


@dataclass(frozen=True)
class T_target__ChoiceAssignment(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChoiceAssignment"
    side: str


@dataclass(frozen=True)
class T_target__ChoiceResult(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChoiceResult"


@dataclass(frozen=True)
class T_target__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_target__ControllerAndControlledPermanents(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ControllerAndControlledPermanents"
    permanent_type: str | None


@dataclass(frozen=True)
class T_target__CostPaidObject(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CostPaidObject"


@dataclass(frozen=True)
class T_target__DeclaredPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DeclaredPlayer"
    group: int


@dataclass(frozen=True)
class T_target__DefendingPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DefendingPlayer"
    reading: str = MISSING


@dataclass(frozen=True)
class T_target__EventTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EventTarget"


@dataclass(frozen=True)
class T_target__EventTargetController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EventTargetController"


@dataclass(frozen=True)
class T_target__ExiledBySource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExiledBySource"


@dataclass(frozen=True)
class T_target__ExiledCardByIndex(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExiledCardByIndex"
    index: int


@dataclass(frozen=True)
class T_target__GrantingObject(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GrantingObject"


@dataclass(frozen=True)
class T_target__LastCreated(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LastCreated"


@dataclass(frozen=True)
class T_target__LastRevealed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LastRevealed"


@dataclass(frozen=True)
class T_target__LastZoneChanged(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LastZoneChanged"


@dataclass(frozen=True)
class T_target__None(TypedMirrorNode):
    _tag: ClassVar[str | None] = "None"


@dataclass(frozen=True)
class T_target__Opponent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Opponent"


@dataclass(frozen=True)
class T_target__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_target__OriginalController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OriginalController"


@dataclass(frozen=True)
class T_target__Owner(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Owner"


@dataclass(frozen=True)
class T_target__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_target__ParentTargetController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTargetController"


@dataclass(frozen=True)
class T_target__ParentTargetOwner(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTargetOwner"


@dataclass(frozen=True)
class T_target__ParentTargetSlot(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTargetSlot"
    index: int


@dataclass(frozen=True)
class T_target__Player(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Player"


@dataclass(frozen=True)
class T_target__PlayerMatching(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PlayerMatching"
    player: U_player


@dataclass(frozen=True)
class T_target__PostReplacementDamageSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PostReplacementDamageSource"


@dataclass(frozen=True)
class T_target__PostReplacementDamageTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PostReplacementDamageTarget"


@dataclass(frozen=True)
class T_target__PostReplacementSourceController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PostReplacementSourceController"


@dataclass(frozen=True)
class T_target__PriorDamageRecipients(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PriorDamageRecipients"


@dataclass(frozen=True)
class T_target__ScopedPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ScopedPlayer"


@dataclass(frozen=True)
class T_target__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_target__SourceChosenPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SourceChosenPlayer"


@dataclass(frozen=True)
class T_target__SourceController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SourceController"


@dataclass(frozen=True)
class T_target__StackAbility(TypedMirrorNode):
    _tag: ClassVar[str | None] = "StackAbility"
    controller: str = MISSING
    kind: str = MISSING


@dataclass(frozen=True)
class T_target__StackSpell(TypedMirrorNode):
    _tag: ClassVar[str | None] = "StackSpell"


@dataclass(frozen=True)
class T_target__TrackedSet(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TrackedSet"
    id: int


@dataclass(frozen=True)
class T_target__TrackedSetFiltered(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TrackedSetFiltered"
    filter: U_filter
    id: int
    caused_by: str = MISSING


@dataclass(frozen=True)
class T_target__TriggeringPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringPlayer"


@dataclass(frozen=True)
class T_target__TriggeringSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringSource"


@dataclass(frozen=True)
class T_target__TriggeringSourceController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringSourceController"


@dataclass(frozen=True)
class T_target__TriggeringSpellController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringSpellController"


@dataclass(frozen=True)
class T_target__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | MirrorVariant | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_target_a__And(TypedMirrorNode):
    _tag: ClassVar[str | None] = "And"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_target_a__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_target_a__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_target_a__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_target_b__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_target_b__TriggeringSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringSource"


@dataclass(frozen=True)
class T_target_b__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_target_chooser__Opponent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Opponent"


@dataclass(frozen=True)
class T_target_chooser__ParentTargetController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTargetController"


@dataclass(frozen=True)
class T_target_chooser__ScopedPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ScopedPlayer"


@dataclass(frozen=True)
class T_target_constraints__DistinctCardTypes(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DistinctCardTypes"
    categories: list[object]


@dataclass(frozen=True)
class T_target_constraints__ObjectControllers(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ObjectControllers"
    relation: str


@dataclass(frozen=True)
class T_target_constraints__SameZoneOwner(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SameZoneOwner"
    zone: str


@dataclass(frozen=True)
class T_target_constraints__Total(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Total"
    comparator: str
    property: str
    value: U_value


@dataclass(frozen=True)
class T_target_kind__Counters(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Counters"
    data: MirrorVariant


@dataclass(frozen=True)
class T_target_kind__LifeTotal(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LifeTotal"


@dataclass(frozen=True)
class T_target_kind__ManaPool(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ManaPool"
    data: MirrorVariant


@dataclass(frozen=True)
class T_target_player__DeclaredPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DeclaredPlayer"
    group: int


@dataclass(frozen=True)
class T_target_player__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_target_player__ParentTargetController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTargetController"


@dataclass(frozen=True)
class T_target_player__Player(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Player"


@dataclass(frozen=True)
class T_target_player__ScopedPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ScopedPlayer"


@dataclass(frozen=True)
class T_target_player__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_target_selection_mode__Random(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Random"


@dataclass(frozen=True)
class T_targets__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_targets__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_threshold__Fixed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Fixed"
    value: int


@dataclass(frozen=True)
class T_tie__AllTied(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AllTied"


@dataclass(frozen=True)
class T_tie__Breaker(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Breaker"
    data: int


@dataclass(frozen=True)
class T_timing__AtNextPhase(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AtNextPhase"
    phase: str


@dataclass(frozen=True)
class T_to__DeclaredTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DeclaredTarget"
    slot: int


@dataclass(frozen=True)
class T_to__Host(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Host"
    filter: U_filter


@dataclass(frozen=True)
class T_to__Player(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Player"
    player: str


@dataclass(frozen=True)
class T_to__Recipient(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Recipient"


@dataclass(frozen=True)
class T_to__Source(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Source"


@dataclass(frozen=True)
class T_top_position__NthFromTop(TypedMirrorNode):
    _tag: ClassVar[str | None] = "NthFromTop"
    n: int


@dataclass(frozen=True)
class T_total_power_cap__Fixed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Fixed"
    value: int


@dataclass(frozen=True)
class T_toughness__ClampMin(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ClampMin"
    inner: U_inner
    minimum: int


@dataclass(frozen=True)
class T_toughness__Fixed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Fixed"
    value: int


@dataclass(frozen=True)
class T_toughness__Quantity(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Quantity"
    value: U_value


@dataclass(frozen=True)
class T_toughness__Ref(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Ref"
    qty: U_qty


@dataclass(frozen=True)
class T_toughness__Variable(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Variable"
    value: str


@dataclass(frozen=True)
class T_trigger_source_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_unless_filter__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_unless_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_until__CumulativeThreshold(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CumulativeThreshold"
    comparator: str
    property: str
    threshold: U_threshold


@dataclass(frozen=True)
class T_until__NextMatches(TypedMirrorNode):
    _tag: ClassVar[str | None] = "NextMatches"
    filter: U_filter
    count: U_count = MISSING


@dataclass(frozen=True)
class T_valid_card__And(TypedMirrorNode):
    _tag: ClassVar[str | None] = "And"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_valid_card__Any(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Any"


@dataclass(frozen=True)
class T_valid_card__AttachedTo(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AttachedTo"


@dataclass(frozen=True)
class T_valid_card__ChosenCard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChosenCard"


@dataclass(frozen=True)
class T_valid_card__HasChosenName(TypedMirrorNode):
    _tag: ClassVar[str | None] = "HasChosenName"


@dataclass(frozen=True)
class T_valid_card__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_valid_card__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_valid_card__ParentTargetSlot(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTargetSlot"
    index: int


@dataclass(frozen=True)
class T_valid_card__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_valid_card__SpecificObject(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SpecificObject"
    id: int


@dataclass(frozen=True)
class T_valid_card__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_valid_source__And(TypedMirrorNode):
    _tag: ClassVar[str | None] = "And"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_valid_source__AttachedTo(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AttachedTo"


@dataclass(frozen=True)
class T_valid_source__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_valid_source__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_valid_source__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_valid_source__Player(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Player"


@dataclass(frozen=True)
class T_valid_source__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_valid_source__StackAbility(TypedMirrorNode):
    _tag: ClassVar[str | None] = "StackAbility"
    controller: str = MISSING
    kind: str = MISSING
    tag: U_tag = MISSING


@dataclass(frozen=True)
class T_valid_source__StackSpell(TypedMirrorNode):
    _tag: ClassVar[str | None] = "StackSpell"


@dataclass(frozen=True)
class T_valid_source__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_valid_subject_player__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_valid_subject_player__Player(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Player"


@dataclass(frozen=True)
class T_valid_target__AttachedTo(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AttachedTo"


@dataclass(frozen=True)
class T_valid_target__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_valid_target__Opponent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Opponent"


@dataclass(frozen=True)
class T_valid_target__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_valid_target__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_valid_target__ParentTargetController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTargetController"


@dataclass(frozen=True)
class T_valid_target__Player(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Player"


@dataclass(frozen=True)
class T_valid_target__PlayerMatching(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PlayerMatching"
    player: U_player


@dataclass(frozen=True)
class T_valid_target__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_valid_target__SourceChosenPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SourceChosenPlayer"


@dataclass(frozen=True)
class T_valid_target__TriggeringPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringPlayer"


@dataclass(frozen=True)
class T_valid_target__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_value__ClampMin(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ClampMin"
    inner: U_inner
    minimum: int


@dataclass(frozen=True)
class T_value__DivideRounded(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DivideRounded"
    divisor: int
    inner: U_inner
    rounding: str


@dataclass(frozen=True)
class T_value__Fixed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Fixed"
    value: int


@dataclass(frozen=True)
class T_value__Max(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Max"
    exprs: list[U_exprs]


@dataclass(frozen=True)
class T_value__Multiply(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Multiply"
    factor: int
    inner: U_inner


@dataclass(frozen=True)
class T_value__Offset(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Offset"
    inner: U_inner
    offset: int


@dataclass(frozen=True)
class T_value__Ref(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Ref"
    qty: U_qty


@dataclass(frozen=True)
class T_value__Sum(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Sum"
    exprs: list[U_exprs]


@dataclass(frozen=True)
class T_visibility__Open(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Open"


@dataclass(frozen=True)
class T_visibility__Secret(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Secret"


@dataclass(frozen=True)
class T_voter_scope__AllPlayers(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AllPlayers"


@dataclass(frozen=True)
class T_voter_scope__ControllerLabels(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ControllerLabels"


@dataclass(frozen=True)
class T_voter_scope__EachOpponent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EachOpponent"


@dataclass(frozen=True)
class T_zone_selection__AnyListed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AnyListed"


# --- discriminated-union aliases (one per tagged content_key) ---

type U_target = (
    T_target__AllPlayers
    | T_target__AmassedArmy
    | T_target__And
    | T_target__Any
    | T_target__AttachedTo
    | T_target__AttackedPlayerOrPlaneswalker
    | T_target__ChoiceAssignment
    | T_target__ChoiceResult
    | T_target__Controller
    | T_target__ControllerAndControlledPermanents
    | T_target__CostPaidObject
    | T_target__DeclaredPlayer
    | T_target__DefendingPlayer
    | T_target__EventTarget
    | T_target__EventTargetController
    | T_target__ExiledBySource
    | T_target__ExiledCardByIndex
    | T_target__GrantingObject
    | T_target__LastCreated
    | T_target__LastRevealed
    | T_target__LastZoneChanged
    | T_target__None
    | T_target__Opponent
    | T_target__Or
    | T_target__OriginalController
    | T_target__Owner
    | T_target__ParentTarget
    | T_target__ParentTargetController
    | T_target__ParentTargetOwner
    | T_target__ParentTargetSlot
    | T_target__Player
    | T_target__PlayerMatching
    | T_target__PostReplacementDamageSource
    | T_target__PostReplacementDamageTarget
    | T_target__PostReplacementSourceController
    | T_target__PriorDamageRecipients
    | T_target__ScopedPlayer
    | T_target__SelfRef
    | T_target__SourceChosenPlayer
    | T_target__SourceController
    | T_target__StackAbility
    | T_target__StackSpell
    | T_target__TrackedSet
    | T_target__TrackedSetFiltered
    | T_target__TriggeringPlayer
    | T_target__TriggeringSource
    | T_target__TriggeringSourceController
    | T_target__TriggeringSpellController
    | T_target__Typed
)
type U_target_a = (
    T_target_a__And | T_target_a__Or | T_target_a__SelfRef | T_target_a__Typed
)
type U_target_b = T_target_b__Or | T_target_b__TriggeringSource | T_target_b__Typed
type U_target_chooser = (
    T_target_chooser__Opponent
    | T_target_chooser__ParentTargetController
    | T_target_chooser__ScopedPlayer
)
type U_target_constraints = (
    T_target_constraints__DistinctCardTypes
    | T_target_constraints__ObjectControllers
    | T_target_constraints__SameZoneOwner
    | T_target_constraints__Total
)
type U_target_kind = (
    T_target_kind__Counters | T_target_kind__LifeTotal | T_target_kind__ManaPool
)
type U_target_player = (
    T_target_player__DeclaredPlayer
    | T_target_player__ParentTarget
    | T_target_player__ParentTargetController
    | T_target_player__Player
    | T_target_player__ScopedPlayer
    | T_target_player__Typed
)
type U_target_selection_mode = T_target_selection_mode__Random
type U_targets = T_targets__SelfRef | T_targets__Typed
type U_threshold = T_threshold__Fixed
type U_tie = T_tie__AllTied | T_tie__Breaker
type U_timing = T_timing__AtNextPhase
type U_to = (
    T_to__DeclaredTarget | T_to__Host | T_to__Player | T_to__Recipient | T_to__Source
)
type U_top_position = T_top_position__NthFromTop
type U_total_power_cap = T_total_power_cap__Fixed
type U_toughness = (
    T_toughness__ClampMin
    | T_toughness__Fixed
    | T_toughness__Quantity
    | T_toughness__Ref
    | T_toughness__Variable
)
type U_trigger_source_filter = T_trigger_source_filter__Typed
type U_unless_filter = T_unless_filter__Or | T_unless_filter__Typed
type U_until = T_until__CumulativeThreshold | T_until__NextMatches
type U_valid_card = (
    T_valid_card__And
    | T_valid_card__Any
    | T_valid_card__AttachedTo
    | T_valid_card__ChosenCard
    | T_valid_card__HasChosenName
    | T_valid_card__Or
    | T_valid_card__ParentTarget
    | T_valid_card__ParentTargetSlot
    | T_valid_card__SelfRef
    | T_valid_card__SpecificObject
    | T_valid_card__Typed
)
type U_valid_source = (
    T_valid_source__And
    | T_valid_source__AttachedTo
    | T_valid_source__Controller
    | T_valid_source__Or
    | T_valid_source__ParentTarget
    | T_valid_source__Player
    | T_valid_source__SelfRef
    | T_valid_source__StackAbility
    | T_valid_source__StackSpell
    | T_valid_source__Typed
)
type U_valid_subject_player = (
    T_valid_subject_player__Controller | T_valid_subject_player__Player
)
type U_valid_target = (
    T_valid_target__AttachedTo
    | T_valid_target__Controller
    | T_valid_target__Opponent
    | T_valid_target__Or
    | T_valid_target__ParentTarget
    | T_valid_target__ParentTargetController
    | T_valid_target__Player
    | T_valid_target__PlayerMatching
    | T_valid_target__SelfRef
    | T_valid_target__SourceChosenPlayer
    | T_valid_target__TriggeringPlayer
    | T_valid_target__Typed
)
type U_value = (
    T_value__ClampMin
    | T_value__DivideRounded
    | T_value__Fixed
    | T_value__Max
    | T_value__Multiply
    | T_value__Offset
    | T_value__Ref
    | T_value__Sum
)
type U_visibility = T_visibility__Open | T_visibility__Secret
type U_voter_scope = (
    T_voter_scope__AllPlayers
    | T_voter_scope__ControllerLabels
    | T_voter_scope__EachOpponent
)
type U_zone_selection = T_zone_selection__AnyListed
