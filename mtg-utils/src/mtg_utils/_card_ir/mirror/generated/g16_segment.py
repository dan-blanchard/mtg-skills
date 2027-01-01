"""GENERATED — DO NOT EDIT BY HAND (ADR-0035, Stage 2).

Codegen'd from ``tests/fixtures/phase_mirror_schema.json`` by
``mtg_utils._card_ir.mirror.codegen`` (run via ``build-card-ir-substrate``).

Part of the generated typed-mirror package (see this directory's
``__init__.py``). This module holds content keys ``segment`` .. ``tap_display``
(31 keys).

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
        U_affected,
        U_announced_x,
    )
    from mtg_utils._card_ir.mirror.generated.g05_condition import (
        U_condition,
    )
    from mtg_utils._card_ir.mirror.generated.g07_costs import (
        S_data,
        U_distribute,
    )
    from mtg_utils._card_ir.mirror.generated.g08_duplicate_of import (
        U_effect,
    )
    from mtg_utils._card_ir.mirror.generated.g09_else_ability import (
        S_else_ability,
        U_filter,
        U_filters,
    )
    from mtg_utils._card_ir.mirror.generated.g10_host import (
        S_modal,
        S_mode_abilities,
        U_iteration_kind_binding,
        U_journal,
        U_kind,
        U_lhs,
    )
    from mtg_utils._card_ir.mirror.generated.g11_modifications import (
        S_multi_target,
        U_modifications,
        U_optional_player,
        U_per_player_condition,
    )
    from mtg_utils._card_ir.mirror.generated.g12_permission import (
        S_printed_clause,
        U_player_scope,
    )
    from mtg_utils._card_ir.mirror.generated.g13_properties import (
        U_properties,
    )
    from mtg_utils._card_ir.mirror.generated.g14_qty import (
        S_reads_instruction_card_type,
        S_reads_return_result,
    )
    from mtg_utils._card_ir.mirror.generated.g15_recipient import (
        U_repeat_for,
        U_rhs,
        U_scope,
    )
    from mtg_utils._card_ir.mirror.generated.g17_target import (
        S_unless_pay,
        U_target_chooser,
        U_target_constraints,
        U_target_selection_mode,
    )


# --- struct shapes (untagged records, one per content_key) ---


@dataclass(frozen=True)
class S_split(TypedMirrorNode):
    primary_count: int
    primary_destination: str
    rest_destination: str
    primary_enter_tapped: bool = MISSING


@dataclass(frozen=True)
class S_static_abilities(TypedMirrorNode):
    active_zones: list[object]
    affected: U_affected | None
    affected_zone: str | None
    characteristic_defining: bool
    condition: U_condition | None
    description: str | None
    effect_zone: None
    mode: str | MirrorVariant
    modifications: list[U_modifications]
    attack_defended: str = MISSING
    bound_actor: str = MISSING
    bypass_beneficiary: str = MISSING
    per_player_condition: U_per_player_condition = MISSING
    protection_does_not_remove: str = MISSING


@dataclass(frozen=True)
class S_static_def(TypedMirrorNode):
    active_zones: list[object]
    affected: None
    affected_zone: None
    characteristic_defining: bool
    condition: None
    description: None
    effect_zone: None
    mode: str
    modifications: list[U_modifications]


@dataclass(frozen=True)
class S_statics(TypedMirrorNode):
    active_zones: list[object]
    affected: U_affected | None
    affected_zone: None
    characteristic_defining: bool
    condition: U_condition | None
    description: str
    effect_zone: None
    mode: str | MirrorVariant
    modifications: list[U_modifications]


@dataclass(frozen=True)
class S_sub_ability(TypedMirrorNode):
    condition: U_condition | None
    cost: None
    description: str | None
    duration: str | MirrorVariant | None
    effect: U_effect
    forward_result: bool
    kind: str
    optional: bool
    optional_targeting: bool
    sub_ability: S_sub_ability | None
    target_prompt: None
    announced_x: U_announced_x = MISSING
    declares_chosen_group: int = MISSING
    declares_return_result: int | MirrorVariant = MISSING
    distribute: U_distribute = MISSING
    else_ability: S_else_ability = MISSING
    entry_onset: str = MISSING
    face_down_in_exile: bool = MISSING
    instruction_join: str = MISSING
    is_mana_ability: bool = MISSING
    iteration_kind_binding: U_iteration_kind_binding = MISSING
    modal: S_modal = MISSING
    mode_abilities: list[S_mode_abilities] = MISSING
    multi_target: S_multi_target = MISSING
    optional_for: str = MISSING
    optional_player: U_optional_player = MISSING
    player_scope: U_player_scope = MISSING
    printed_clause: S_printed_clause = MISSING
    reads_chosen_group: int = MISSING
    reads_instruction_card_type: S_reads_instruction_card_type = MISSING
    reads_return_result: list[S_reads_return_result | MirrorVariant] = MISSING
    repeat_for: U_repeat_for = MISSING
    repeat_timing: str = MISSING
    sibling_condition: str = MISSING
    starting_with: str = MISSING
    sub_link: str = MISSING
    target_choice_timing: str = MISSING
    target_chooser: U_target_chooser = MISSING
    target_constraints: list[U_target_constraints] = MISSING
    target_reads: str = MISSING
    target_selection_mode: U_target_selection_mode = MISSING
    unless_pay: S_unless_pay = MISSING


@dataclass(frozen=True)
class S_supplier(TypedMirrorNode):
    face_name: str
    printed_index: int


# --- tagged shapes (discriminated enum nodes) ---


@dataclass(frozen=True)
class T_segment__CreatedPhase(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CreatedPhase"
    data: str


@dataclass(frozen=True)
class T_segment__Phase(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Phase"
    data: str


@dataclass(frozen=True)
class T_segment__Step(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Step"
    data: str


@dataclass(frozen=True)
class T_selection__Chosen(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Chosen"


@dataclass(frozen=True)
class T_selection__Random(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Random"


@dataclass(frozen=True)
class T_selection_constraint__MatchEachFilter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "MatchEachFilter"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_selection_constraint__SharesQualities(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SharesQualities"
    qualities: list[object]
    relation: str


@dataclass(frozen=True)
class T_selection_constraint__TotalManaValue(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TotalManaValue"
    comparator: str
    value: int


@dataclass(frozen=True)
class T_separator__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_separator__ElectedOpponent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ElectedOpponent"


@dataclass(frozen=True)
class T_separator__TargetOpponent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TargetOpponent"
    data: MirrorVariant


@dataclass(frozen=True)
class T_solve_condition__Condition(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Condition"
    condition: U_condition


@dataclass(frozen=True)
class T_solve_condition__ObjectCount(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ObjectCount"
    comparator: str
    filter: U_filter
    threshold: int


@dataclass(frozen=True)
class T_solve_condition__Text(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Text"
    description: str


@dataclass(frozen=True)
class T_source__And(TypedMirrorNode):
    _tag: ClassVar[str | None] = "And"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_source__Any(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Any"


@dataclass(frozen=True)
class T_source__AnyOf(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AnyOf"
    sources: list[U_sources]


@dataclass(frozen=True)
class T_source__AttachedTo(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AttachedTo"


@dataclass(frozen=True)
class T_source__ExiledBySource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExiledBySource"


@dataclass(frozen=True)
class T_source__Objects(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Objects"
    filter: U_filter


@dataclass(frozen=True)
class T_source__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_source__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_source__TargetedObjects(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TargetedObjects"


@dataclass(frozen=True)
class T_source__ThisObject(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ThisObject"


@dataclass(frozen=True)
class T_source__TrackedSet(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TrackedSet"
    caused_by: str = MISSING
    filter: U_filter = MISSING
    set: str = MISSING


@dataclass(frozen=True)
class T_source__TriggeringSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringSource"


@dataclass(frozen=True)
class T_source__TurnJournal(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TurnJournal"
    journal: U_journal
    scope: str
    filter: U_filter = MISSING


@dataclass(frozen=True)
class T_source__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_source__Zone(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Zone"
    scope: str
    zone: str


@dataclass(frozen=True)
class T_source_filter__And(TypedMirrorNode):
    _tag: ClassVar[str | None] = "And"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_source_filter__ChosenDamageSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChosenDamageSource"


@dataclass(frozen=True)
class T_source_filter__HasChosenName(TypedMirrorNode):
    _tag: ClassVar[str | None] = "HasChosenName"


@dataclass(frozen=True)
class T_source_filter__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_source_filter__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_source_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_source_filters__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_source_pool__SideboardAndFaceUpExile(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SideboardAndFaceUpExile"


@dataclass(frozen=True)
class T_source_rider__Destroy(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Destroy"


@dataclass(frozen=True)
class T_source_rider__LosesAbilities(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LosesAbilities"
    duration: str
    source_filter: U_source_filter
    static_def: S_static_def


@dataclass(frozen=True)
class T_sources__Objects(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Objects"
    filter: U_filter


@dataclass(frozen=True)
class T_sources__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_sources__TrackedSet(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TrackedSet"
    id: int


@dataclass(frozen=True)
class T_sources__TrackedSetFiltered(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TrackedSetFiltered"
    caused_by: str
    filter: U_filter
    id: int


@dataclass(frozen=True)
class T_sources__TurnJournal(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TurnJournal"
    journal: U_journal
    scope: str


@dataclass(frozen=True)
class T_sources__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_spell_cast_origin__Equals(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Equals"
    data: str


@dataclass(frozen=True)
class T_spell_cast_origin__NotEquals(TypedMirrorNode):
    _tag: ClassVar[str | None] = "NotEquals"
    data: str


@dataclass(frozen=True)
class T_spell_filter__And(TypedMirrorNode):
    _tag: ClassVar[str | None] = "And"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_spell_filter__HasChosenName(TypedMirrorNode):
    _tag: ClassVar[str | None] = "HasChosenName"


@dataclass(frozen=True)
class T_spell_filter__Not(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Not"
    filter: U_filter


@dataclass(frozen=True)
class T_spell_filter__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_spell_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_state__Tap(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Tap"


@dataclass(frozen=True)
class T_state__Untap(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Untap"


@dataclass(frozen=True)
class T_step__CombatPhase(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CombatPhase"


@dataclass(frozen=True)
class T_step__Step(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Step"
    data: str


@dataclass(frozen=True)
class T_step_owner__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_step_owner__RecipientController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RecipientController"


@dataclass(frozen=True)
class T_stickers__OnObject(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OnObject"
    scope: U_scope


@dataclass(frozen=True)
class T_stickers__ThatSticker(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ThatSticker"


@dataclass(frozen=True)
class T_strive_cost__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_subject__AttackTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AttackTarget"
    attacked: str
    controller: str
    filter: U_filter = MISSING


@dataclass(frozen=True)
class T_subject__CommittedChoice(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CommittedChoice"
    choice_type: MirrorVariant


@dataclass(frozen=True)
class T_subject__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"
    scope: str
    filter: U_filter = MISSING


@dataclass(frozen=True)
class T_subject__CurrentCombat(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CurrentCombat"
    exclude_source: str


@dataclass(frozen=True)
class T_subject__EventSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EventSource"


@dataclass(frozen=True)
class T_subject__EventTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EventTarget"


@dataclass(frozen=True)
class T_subject__LastRevealed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LastRevealed"


@dataclass(frozen=True)
class T_subject__Named(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Named"


@dataclass(frozen=True)
class T_subject__Objects(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Objects"
    data: S_data


@dataclass(frozen=True)
class T_subject__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_subject__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_subject__Proposition(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Proposition"
    comparator: str
    lhs: U_lhs
    rhs: U_rhs


@dataclass(frozen=True)
class T_subject__SelfRef(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfRef"


@dataclass(frozen=True)
class T_subject__Target(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Target"


@dataclass(frozen=True)
class T_subject__TriggeringSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringSource"


@dataclass(frozen=True)
class T_subject__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_substitution__Chosen(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Chosen"
    data: MirrorVariant


@dataclass(frozen=True)
class T_subtype_filter__HasChosenName(TypedMirrorNode):
    _tag: ClassVar[str | None] = "HasChosenName"


@dataclass(frozen=True)
class T_subtype_filter__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_subtype_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_tag__Backup(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Backup"


@dataclass(frozen=True)
class T_tag__Exhaust(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Exhaust"


@dataclass(frozen=True)
class T_tag__Modular(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Modular"


@dataclass(frozen=True)
class T_tally_mode__PerVote(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PerVote"


@dataclass(frozen=True)
class T_tally_mode__TopVotes(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TopVotes"
    data: MirrorVariant


@dataclass(frozen=True)
class T_tap_cause__CostPayment(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CostPayment"
    kind: U_kind


@dataclass(frozen=True)
class T_tap_display__ControlledSubtype(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ControlledSubtype"
    subtype: str


@dataclass(frozen=True)
class T_tap_display__Creature(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Creature"


# --- discriminated-union aliases (one per tagged content_key) ---

type U_segment = T_segment__CreatedPhase | T_segment__Phase | T_segment__Step
type U_selection = T_selection__Chosen | T_selection__Random
type U_selection_constraint = (
    T_selection_constraint__MatchEachFilter
    | T_selection_constraint__SharesQualities
    | T_selection_constraint__TotalManaValue
)
type U_separator = (
    T_separator__Controller | T_separator__ElectedOpponent | T_separator__TargetOpponent
)
type U_solve_condition = (
    T_solve_condition__Condition
    | T_solve_condition__ObjectCount
    | T_solve_condition__Text
)
type U_source = (
    T_source__And
    | T_source__Any
    | T_source__AnyOf
    | T_source__AttachedTo
    | T_source__ExiledBySource
    | T_source__Objects
    | T_source__Or
    | T_source__SelfRef
    | T_source__TargetedObjects
    | T_source__ThisObject
    | T_source__TrackedSet
    | T_source__TriggeringSource
    | T_source__TurnJournal
    | T_source__Typed
    | T_source__Zone
)
type U_source_filter = (
    T_source_filter__And
    | T_source_filter__ChosenDamageSource
    | T_source_filter__HasChosenName
    | T_source_filter__Or
    | T_source_filter__SelfRef
    | T_source_filter__Typed
)
type U_source_filters = T_source_filters__Typed
type U_source_pool = T_source_pool__SideboardAndFaceUpExile
type U_source_rider = T_source_rider__Destroy | T_source_rider__LosesAbilities
type U_sources = (
    T_sources__Objects
    | T_sources__ParentTarget
    | T_sources__TrackedSet
    | T_sources__TrackedSetFiltered
    | T_sources__TurnJournal
    | T_sources__Typed
)
type U_spell_cast_origin = T_spell_cast_origin__Equals | T_spell_cast_origin__NotEquals
type U_spell_filter = (
    T_spell_filter__And
    | T_spell_filter__HasChosenName
    | T_spell_filter__Not
    | T_spell_filter__Or
    | T_spell_filter__Typed
)
type U_state = T_state__Tap | T_state__Untap
type U_step = T_step__CombatPhase | T_step__Step
type U_step_owner = T_step_owner__Controller | T_step_owner__RecipientController
type U_stickers = T_stickers__OnObject | T_stickers__ThatSticker
type U_strive_cost = T_strive_cost__Cost
type U_subject = (
    T_subject__AttackTarget
    | T_subject__CommittedChoice
    | T_subject__Controller
    | T_subject__CurrentCombat
    | T_subject__EventSource
    | T_subject__EventTarget
    | T_subject__LastRevealed
    | T_subject__Named
    | T_subject__Objects
    | T_subject__Or
    | T_subject__ParentTarget
    | T_subject__Proposition
    | T_subject__SelfRef
    | T_subject__Target
    | T_subject__TriggeringSource
    | T_subject__Typed
)
type U_substitution = T_substitution__Chosen
type U_subtype_filter = (
    T_subtype_filter__HasChosenName | T_subtype_filter__Or | T_subtype_filter__Typed
)
type U_tag = T_tag__Backup | T_tag__Exhaust | T_tag__Modular
type U_tally_mode = T_tally_mode__PerVote | T_tally_mode__TopVotes
type U_tap_cause = T_tap_cause__CostPayment
type U_tap_display = T_tap_display__ControlledSubtype | T_tap_display__Creature
