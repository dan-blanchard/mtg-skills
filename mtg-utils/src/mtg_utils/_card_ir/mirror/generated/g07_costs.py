"""GENERATED — DO NOT EDIT BY HAND (ADR-0035, Stage 2).

Codegen'd from ``tests/fixtures/phase_mirror_schema.json`` by
``mtg_utils._card_ir.mirror.codegen`` (run via ``build-card-ir-substrate``).

Part of the generated typed-mirror package (see this directory's
``__init__.py``). This module holds content keys ``costs`` .. ``duplicate_of``
(25 keys).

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
    from mtg_utils._card_ir.mirror.generated.g02_keyword import (
        U_ability_tag,
    )
    from mtg_utils._card_ir.mirror.generated.g03_activation_restricti import (
        U_activation_restrictions,
        U_affected,
        U_amount,
    )
    from mtg_utils._card_ir.mirror.generated.g04_attacker_restriction import (
        U_candidate_filter,
    )
    from mtg_utils._card_ir.mirror.generated.g05_condition import (
        U_condition,
    )
    from mtg_utils._card_ir.mirror.generated.g06_conditional_enter_wi import (
        S_cost_reduction,
        U_cost,
    )
    from mtg_utils._card_ir.mirror.generated.g08_dynamic_count import (
        U_effect,
    )
    from mtg_utils._card_ir.mirror.generated.g09_else_ability import (
        U_exponent,
        U_exprs,
        U_filter,
        U_filters,
    )
    from mtg_utils._card_ir.mirror.generated.g10_inner import (
        U_inner,
        U_left,
        U_materials,
        U_max,
        U_maximum,
    )
    from mtg_utils._card_ir.mirror.generated.g11_modifications import (
        S_multi_target,
        S_outcome_template,
        U_modifications,
        U_pace,
    )
    from mtg_utils._card_ir.mirror.generated.g12_player import (
        U_player_scope,
        U_position,
        U_printed,
    )
    from mtg_utils._card_ir.mirror.generated.g13_properties import (
        U_properties,
    )
    from mtg_utils._card_ir.mirror.generated.g14_qty import (
        U_qty,
        U_quantity,
    )
    from mtg_utils._card_ir.mirror.generated.g15_recipient import (
        S_requirement,
        U_right,
    )
    from mtg_utils._card_ir.mirror.generated.g16_selection_constraint import (
        S_sub_ability,
        U_tap_display,
    )
    from mtg_utils._card_ir.mirror.generated.g17_target import (
        S_unless_pay,
        S_value,
        U_target,
        U_value,
    )


# --- struct shapes (untagged records, one per content_key) ---


@dataclass(frozen=True)
class S_counter_filter(TypedMirrorNode):
    counter_type: str
    threshold: int


@dataclass(frozen=True)
class S_damage_amount(TypedMirrorNode):
    comparator: str
    scope: str
    threshold: int


@dataclass(frozen=True)
class S_data(TypedMirrorNode):
    candidate_filter: U_candidate_filter = MISSING
    comparator: str = MISSING
    condition: U_condition = MISSING
    cost: U_cost = MISSING
    costs: list[U_costs] = MISSING
    count: int = MISSING
    counter_kind: str = MISSING
    counters: U_counters = MISSING
    disclosure: str = MISSING
    filter: U_filter | None = MISSING
    max_iterations: int = MISSING
    maximum: int = MISSING
    minimum: int = MISSING
    outcome_template: S_outcome_template = MISSING
    player: MirrorVariant = MISSING
    pool: str = MISSING
    printed_additional_cost_ordinal: int = MISSING
    repeatable: bool = MISSING
    scope: str = MISSING
    selection: str = MISSING
    stop_on_duplicate_exiled_names: bool = MISSING
    stop_on_put_to_hand: bool = MISSING
    value: U_value = MISSING
    zones: list[object] = MISSING


@dataclass(frozen=True)
class S_decline(TypedMirrorNode):
    condition: None
    cost: None
    description: str | None
    duration: str | None
    effect: U_effect
    forward_result: bool
    kind: str
    optional: bool
    optional_targeting: bool
    sub_ability: S_sub_ability | None
    target_prompt: None


@dataclass(frozen=True)
class S_definition(TypedMirrorNode):
    condition: U_condition | None
    description: str | None
    ability_tag: U_ability_tag = MISSING
    activation_restrictions: list[U_activation_restrictions] = MISSING
    active_zones: list[object] = MISSING
    affected: U_affected | None = MISSING
    affected_zone: None = MISSING
    attack_defended: str = MISSING
    characteristic_defining: bool = MISSING
    cost: U_cost | None = MISSING
    cost_reduction: S_cost_reduction = MISSING
    declares_chosen_group: int = MISSING
    duration: str | None = MISSING
    effect: U_effect = MISSING
    effect_zone: None = MISSING
    entry_onset: str = MISSING
    forward_result: bool = MISSING
    is_mana_ability: bool = MISSING
    kind: str = MISSING
    mode: str | MirrorVariant = MISSING
    modifications: list[U_modifications] = MISSING
    multi_target: S_multi_target = MISSING
    optional: bool = MISSING
    optional_targeting: bool = MISSING
    origin: str = MISSING
    player_scope: U_player_scope = MISSING
    sub_ability: S_sub_ability | None = MISSING
    target_choice_timing: str = MISSING
    target_prompt: None = MISSING
    unless_pay: S_unless_pay = MISSING


# --- tagged shapes (discriminated enum nodes) ---


@dataclass(frozen=True)
class T_costs__Behold(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Behold"
    action: str
    count: int
    filter: U_filter


@dataclass(frozen=True)
class T_costs__Blight(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Blight"
    count: int


@dataclass(frozen=True)
class T_costs__CollectEvidence(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CollectEvidence"
    amount: int


@dataclass(frozen=True)
class T_costs__Composite(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Composite"
    costs: list[U_costs]


@dataclass(frozen=True)
class T_costs__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_costs__Discard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Discard"
    count: U_count
    filter: U_filter | None
    random: bool
    self_ref: bool


@dataclass(frozen=True)
class T_costs__EffectCost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EffectCost"
    effect: U_effect


@dataclass(frozen=True)
class T_costs__Exert(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Exert"


@dataclass(frozen=True)
class T_costs__Exile(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Exile"
    count: int | str
    filter: U_filter | None
    zone: str | None


@dataclass(frozen=True)
class T_costs__ExileMaterials(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExileMaterials"
    count: U_count
    materials: U_materials


@dataclass(frozen=True)
class T_costs__Mana(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Mana"
    cost: U_cost


@dataclass(frozen=True)
class T_costs__ManaDynamic(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ManaDynamic"
    printed: U_printed
    quantity: U_quantity


@dataclass(frozen=True)
class T_costs__Mill(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Mill"
    count: int


@dataclass(frozen=True)
class T_costs__OneOf(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OneOf"
    costs: list[U_costs]


@dataclass(frozen=True)
class T_costs__PayEnergy(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayEnergy"
    amount: U_amount


@dataclass(frozen=True)
class T_costs__PayLife(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayLife"
    amount: U_amount


@dataclass(frozen=True)
class T_costs__RemoveCounter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RemoveCounter"
    count: int
    counter_type: U_counter_type
    selection: str
    target: U_target | None


@dataclass(frozen=True)
class T_costs__ReturnToHand(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ReturnToHand"
    count: int
    filter: U_filter


@dataclass(frozen=True)
class T_costs__Reveal(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Reveal"
    count: U_count
    filter: U_filter = MISSING
    shared_quality: str = MISSING


@dataclass(frozen=True)
class T_costs__Sacrifice(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Sacrifice"
    target: U_target
    count: int = MISSING
    requirement: MirrorVariant = MISSING


@dataclass(frozen=True)
class T_costs__SayPhrase(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SayPhrase"
    pace: U_pace
    phrase: str
    repetitions: int


@dataclass(frozen=True)
class T_costs__Tap(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Tap"


@dataclass(frozen=True)
class T_costs__TapCreatures(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TapCreatures"
    filter: U_filter
    requirement: S_requirement | MirrorVariant
    direction: U_direction = MISSING
    tap_display: U_tap_display = MISSING


@dataclass(frozen=True)
class T_costs__Unattach(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Unattach"


@dataclass(frozen=True)
class T_costs__UnattachFrom(TypedMirrorNode):
    _tag: ClassVar[str | None] = "UnattachFrom"
    count: int
    filter: U_filter


@dataclass(frozen=True)
class T_costs__Unimplemented(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Unimplemented"
    description: str


@dataclass(frozen=True)
class T_costs__Untap(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Untap"


@dataclass(frozen=True)
class T_costs__Waterbend(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Waterbend"
    cost: U_cost


@dataclass(frozen=True)
class T_count__AnnouncedX(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AnnouncedX"
    maximum: U_maximum


@dataclass(frozen=True)
class T_count__AtLeast(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AtLeast"
    count: int


@dataclass(frozen=True)
class T_count__ClampMin(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ClampMin"
    inner: U_inner
    minimum: int


@dataclass(frozen=True)
class T_count__Difference(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Difference"
    left: U_left
    right: U_right


@dataclass(frozen=True)
class T_count__DivideRounded(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DivideRounded"
    divisor: int
    inner: U_inner
    rounding: str


@dataclass(frozen=True)
class T_count__Exactly(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Exactly"
    count: int


@dataclass(frozen=True)
class T_count__Fixed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Fixed"
    value: int


@dataclass(frozen=True)
class T_count__Max(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Max"
    exprs: list[U_exprs]


@dataclass(frozen=True)
class T_count__Multiply(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Multiply"
    factor: int
    inner: U_inner


@dataclass(frozen=True)
class T_count__Offset(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Offset"
    inner: U_inner
    offset: int


@dataclass(frozen=True)
class T_count__Power(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Power"
    base: int
    exponent: U_exponent


@dataclass(frozen=True)
class T_count__Ref(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Ref"
    qty: U_qty


@dataclass(frozen=True)
class T_count__Sum(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Sum"
    exprs: list[U_exprs]


@dataclass(frozen=True)
class T_count__UpTo(TypedMirrorNode):
    _tag: ClassVar[str | None] = "UpTo"
    max: U_max


@dataclass(frozen=True)
class T_count_source__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_counter_match__OfType(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OfType"
    data: str


@dataclass(frozen=True)
class T_counter_type__Any(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Any"


@dataclass(frozen=True)
class T_counter_type__OfType(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OfType"
    data: str


@dataclass(frozen=True)
class T_countered_spell_zone__Hand(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Hand"


@dataclass(frozen=True)
class T_countered_spell_zone__Library(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Library"
    position: U_position


@dataclass(frozen=True)
class T_counters__Any(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Any"


@dataclass(frozen=True)
class T_counters__OfType(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OfType"
    data: str


@dataclass(frozen=True)
class T_damage_modification__Double(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Double"


@dataclass(frozen=True)
class T_damage_modification__LifeFloor(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LifeFloor"
    minimum: int


@dataclass(frozen=True)
class T_damage_modification__Minus(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Minus"
    value: int


@dataclass(frozen=True)
class T_damage_modification__Plus(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Plus"
    value: U_value


@dataclass(frozen=True)
class T_damage_modification__PreventionMinus(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PreventionMinus"
    value: int | S_value | MirrorVariant


@dataclass(frozen=True)
class T_damage_modification__SetTo(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetTo"
    value: int


@dataclass(frozen=True)
class T_damage_modification__SetToSourcePower(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetToSourcePower"


@dataclass(frozen=True)
class T_damage_modification__Triple(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Triple"


@dataclass(frozen=True)
class T_damage_source_filter__And(TypedMirrorNode):
    _tag: ClassVar[str | None] = "And"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_damage_source_filter__AttachedTo(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AttachedTo"


@dataclass(frozen=True)
class T_damage_source_filter__ChosenDamageSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChosenDamageSource"
    filter: U_filter = MISSING


@dataclass(frozen=True)
class T_damage_source_filter__HasChosenName(TypedMirrorNode):
    _tag: ClassVar[str | None] = "HasChosenName"


@dataclass(frozen=True)
class T_damage_source_filter__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_damage_source_filter__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_damage_source_filter__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_damage_source_filter__StackSpell(TypedMirrorNode):
    _tag: ClassVar[str | None] = "StackSpell"


@dataclass(frozen=True)
class T_damage_source_filter__TrackedSet(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TrackedSet"
    id: int


@dataclass(frozen=True)
class T_damage_source_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_data__Any(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Any"


@dataclass(frozen=True)
class T_data__Behold(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Behold"
    action: str
    count: int
    filter: U_filter


@dataclass(frozen=True)
class T_data__Blight(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Blight"
    count: int | U_count


@dataclass(frozen=True)
class T_data__CollectEvidence(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CollectEvidence"
    amount: int


@dataclass(frozen=True)
class T_data__Composite(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Composite"
    costs: list[U_costs]


@dataclass(frozen=True)
class T_data__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_data__Discard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Discard"
    count: U_count
    filter: U_filter | None
    random: bool
    self_ref: bool


@dataclass(frozen=True)
class T_data__EffectCost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EffectCost"
    effect: U_effect


@dataclass(frozen=True)
class T_data__Exile(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Exile"
    count: int | str
    filter: U_filter | None
    zone: str | None


@dataclass(frozen=True)
class T_data__Mana(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Mana"
    cost: U_cost = MISSING
    data: U_data = MISSING


@dataclass(frozen=True)
class T_data__OneOf(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OneOf"
    costs: list[U_costs]


@dataclass(frozen=True)
class T_data__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_data__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_data__ParentTargetSlot(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTargetSlot"
    index: int


@dataclass(frozen=True)
class T_data__PayLife(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayLife"
    amount: U_amount = MISSING
    data: int = MISSING


@dataclass(frozen=True)
class T_data__ReturnToHand(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ReturnToHand"
    count: int
    filter: U_filter


@dataclass(frozen=True)
class T_data__Reveal(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Reveal"
    count: U_count
    filter: U_filter


@dataclass(frozen=True)
class T_data__Sacrifice(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Sacrifice"
    target: U_target
    count: int = MISSING
    requirement: MirrorVariant = MISSING


@dataclass(frozen=True)
class T_data__SelfManaCost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfManaCost"


@dataclass(frozen=True)
class T_data__TapCreatures(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TapCreatures"
    filter: U_filter
    requirement: S_requirement
    tap_display: U_tap_display = MISSING


@dataclass(frozen=True)
class T_data__TriggeringSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringSource"


@dataclass(frozen=True)
class T_data__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_data__Unimplemented(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Unimplemented"
    description: str


@dataclass(frozen=True)
class T_data__Waterbend(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Waterbend"
    cost: U_cost


@dataclass(frozen=True)
class T_deck_copy_limit__Unlimited(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Unlimited"


@dataclass(frozen=True)
class T_deck_copy_limit__UpTo(TypedMirrorNode):
    _tag: ClassVar[str | None] = "UpTo"
    data: int


@dataclass(frozen=True)
class T_defender__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_defender__Matching(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Matching"
    filter: U_filter


@dataclass(frozen=True)
class T_depth__Ref(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Ref"
    qty: U_qty


@dataclass(frozen=True)
class T_designation__Monarch(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Monarch"


@dataclass(frozen=True)
class T_destination__AnyDefender(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AnyDefender"


@dataclass(frozen=True)
class T_destination_constraint__NotEquals(TypedMirrorNode):
    _tag: ClassVar[str | None] = "NotEquals"
    data: str


@dataclass(frozen=True)
class T_die_ignore_rule__Lowest(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Lowest"


@dataclass(frozen=True)
class T_direction__Decrease(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Decrease"


@dataclass(frozen=True)
class T_direction__Left(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Left"


@dataclass(frozen=True)
class T_direction__Right(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Right"


@dataclass(frozen=True)
class T_direction__Untap(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Untap"


@dataclass(frozen=True)
class T_distribute__Counters(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Counters"
    data: str


@dataclass(frozen=True)
class T_distribute__Damage(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Damage"


@dataclass(frozen=True)
class T_distribute__EvenSplitDamage(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EvenSplitDamage"


@dataclass(frozen=True)
class T_domain__OnTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OnTarget"


@dataclass(frozen=True)
class T_domain__Printed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Printed"
    excluding_kinds_on_target: bool
    kinds: list[object]


@dataclass(frozen=True)
class T_duplicate_of__And(TypedMirrorNode):
    _tag: ClassVar[str | None] = "And"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_duplicate_of__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_duplicate_of__StackSpell(TypedMirrorNode):
    _tag: ClassVar[str | None] = "StackSpell"


@dataclass(frozen=True)
class T_duplicate_of__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


# --- discriminated-union aliases (one per tagged content_key) ---

type U_costs = (
    T_costs__Behold
    | T_costs__Blight
    | T_costs__CollectEvidence
    | T_costs__Composite
    | T_costs__Cost
    | T_costs__Discard
    | T_costs__EffectCost
    | T_costs__Exert
    | T_costs__Exile
    | T_costs__ExileMaterials
    | T_costs__Mana
    | T_costs__ManaDynamic
    | T_costs__Mill
    | T_costs__OneOf
    | T_costs__PayEnergy
    | T_costs__PayLife
    | T_costs__RemoveCounter
    | T_costs__ReturnToHand
    | T_costs__Reveal
    | T_costs__Sacrifice
    | T_costs__SayPhrase
    | T_costs__Tap
    | T_costs__TapCreatures
    | T_costs__Unattach
    | T_costs__UnattachFrom
    | T_costs__Unimplemented
    | T_costs__Untap
    | T_costs__Waterbend
)
type U_count = (
    T_count__AnnouncedX
    | T_count__AtLeast
    | T_count__ClampMin
    | T_count__Difference
    | T_count__DivideRounded
    | T_count__Exactly
    | T_count__Fixed
    | T_count__Max
    | T_count__Multiply
    | T_count__Offset
    | T_count__Power
    | T_count__Ref
    | T_count__Sum
    | T_count__UpTo
)
type U_count_source = T_count_source__Typed
type U_counter_match = T_counter_match__OfType
type U_counter_type = T_counter_type__Any | T_counter_type__OfType
type U_countered_spell_zone = (
    T_countered_spell_zone__Hand | T_countered_spell_zone__Library
)
type U_counters = T_counters__Any | T_counters__OfType
type U_damage_modification = (
    T_damage_modification__Double
    | T_damage_modification__LifeFloor
    | T_damage_modification__Minus
    | T_damage_modification__Plus
    | T_damage_modification__PreventionMinus
    | T_damage_modification__SetTo
    | T_damage_modification__SetToSourcePower
    | T_damage_modification__Triple
)
type U_damage_source_filter = (
    T_damage_source_filter__And
    | T_damage_source_filter__AttachedTo
    | T_damage_source_filter__ChosenDamageSource
    | T_damage_source_filter__HasChosenName
    | T_damage_source_filter__Or
    | T_damage_source_filter__ParentTarget
    | T_damage_source_filter__SelfRef
    | T_damage_source_filter__StackSpell
    | T_damage_source_filter__TrackedSet
    | T_damage_source_filter__Typed
)
type U_data = (
    T_data__Any
    | T_data__Behold
    | T_data__Blight
    | T_data__CollectEvidence
    | T_data__Composite
    | T_data__Cost
    | T_data__Discard
    | T_data__EffectCost
    | T_data__Exile
    | T_data__Mana
    | T_data__OneOf
    | T_data__Or
    | T_data__ParentTarget
    | T_data__ParentTargetSlot
    | T_data__PayLife
    | T_data__ReturnToHand
    | T_data__Reveal
    | T_data__Sacrifice
    | T_data__SelfManaCost
    | T_data__TapCreatures
    | T_data__TriggeringSource
    | T_data__Typed
    | T_data__Unimplemented
    | T_data__Waterbend
)
type U_deck_copy_limit = T_deck_copy_limit__Unlimited | T_deck_copy_limit__UpTo
type U_defender = T_defender__Controller | T_defender__Matching
type U_depth = T_depth__Ref
type U_designation = T_designation__Monarch
type U_destination = T_destination__AnyDefender
type U_destination_constraint = T_destination_constraint__NotEquals
type U_die_ignore_rule = T_die_ignore_rule__Lowest
type U_direction = (
    T_direction__Decrease | T_direction__Left | T_direction__Right | T_direction__Untap
)
type U_distribute = (
    T_distribute__Counters | T_distribute__Damage | T_distribute__EvenSplitDamage
)
type U_domain = T_domain__OnTarget | T_domain__Printed
type U_duplicate_of = (
    T_duplicate_of__And
    | T_duplicate_of__ParentTarget
    | T_duplicate_of__StackSpell
    | T_duplicate_of__Typed
)
