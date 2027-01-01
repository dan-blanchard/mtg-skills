"""GENERATED — DO NOT EDIT BY HAND (ADR-0035, Stage 2).

Codegen'd from ``tests/fixtures/phase_mirror_schema.json`` by
``mtg_utils._card_ir.mirror.codegen`` (run via ``build-card-ir-substrate``).

Part of the generated typed-mirror package (see this directory's
``__init__.py``). This module holds content keys ``duplicate_of`` .. ``effect``
(4 keys).

Class naming: ``S_<ckey>`` for a struct shape, ``T_<ckey>__<tag>`` for a tagged
shape, ``U_<ckey>`` for the union of all tagged shapes at one content_key.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, ClassVar

from mtg_utils._card_ir.mirror.runtime import (
    MISSING,
    MirrorVariant,
    TypedMirrorNode,
)

if TYPE_CHECKING:
    from mtg_utils._card_ir.mirror.generated.g02_keyword import (
        U_action,
    )
    from mtg_utils._card_ir.mirror.generated.g03_activation_restricti import (
        S_attack_requirement,
        U_additional_cost,
        U_additional_members,
        U_additional_modifications,
        U_after,
        U_alt_ability_cost,
        U_amount,
        U_amount_dynamic,
        U_arranger,
        U_attach_to,
        U_attachment,
        U_attack_destination,
    )
    from mtg_utils._card_ir.mirror.generated.g04_attacker import (
        S_branches,
        S_cards,
        S_cast_cost_modifier,
        S_chosen_pile_effect,
        U_attacker,
        U_attacker_restriction,
        U_basis,
        U_card_filter,
        U_choice_count,
        U_choose_filter,
        U_choose_scope,
        U_chooser,
        U_colors,
    )
    from mtg_utils._card_ir.mirror.generated.g05_condition import (
        U_condition,
    )
    from mtg_utils._card_ir.mirror.generated.g06_conditional_enter_wi import (
        U_conditional_enter_with_counters,
        U_constraint,
        U_contestant,
        U_copy_modifications,
        U_cost,
    )
    from mtg_utils._card_ir.mirror.generated.g07_costs import (
        U_count,
        U_countered_spell_zone,
        U_damage_source_filter,
        U_direction,
        U_domain,
    )
    from mtg_utils._card_ir.mirror.generated.g09_else_ability import (
        S_else_ability,
        S_face_down_profile,
        U_enchant_filter,
        U_end_cost,
        U_enter_with_counters,
        U_enters_blocking,
        U_enters_modified_if,
        U_entry,
        U_excess,
        U_extra_source,
        U_filter,
        U_filters,
        U_flipper,
        U_flips,
        U_followed_by,
        U_forced_to,
        U_grantee,
        U_grants,
        U_graveyard_replacement,
        U_holder,
    )
    from mtg_utils._card_ir.mirror.generated.g10_host import (
        S_keeper_counter,
        S_lose_effect,
        S_mana_spend_concession,
        S_modal,
        S_mode_abilities,
        S_modification,
        U_host,
        U_host_restriction,
        U_keep_count_expr,
        U_keep_on_top,
        U_keeper_constraint,
        U_kept_destination_if,
        U_kind,
        U_library_players,
        U_library_position,
        U_library_shuffle,
        U_life_payment,
        U_lifetime,
        U_mana_value_limit,
        U_matched_disposition,
        U_max_ticket_cost,
        U_modification,
    )
    from mtg_utils._card_ir.mirror.generated.g11_modifications import (
        S_multi_target,
        S_on_decline,
        S_opponent_choice,
        S_per_choice_effect,
        U_modifier,
        U_object_filter,
        U_object_source,
        U_op,
        U_optional_player,
        U_owner,
        U_partition_subject,
        U_partner_filter,
        U_payer,
    )
    from mtg_utils._card_ir.mirror.generated.g12_permission import (
        S_profile,
        U_permission,
        U_pile_source,
        U_player,
        U_player_a,
        U_player_b,
        U_player_filter,
        U_player_scope,
        U_players,
        U_position,
        U_power,
        U_produced,
    )
    from mtg_utils._card_ir.mirror.generated.g13_properties import (
        U_properties,
    )
    from mtg_utils._card_ir.mirror.generated.g14_qty import (
        U_qty,
    )
    from mtg_utils._card_ir.mirror.generated.g15_recipient import (
        S_replacement,
        S_replacement_effect,
        S_results,
        S_rider,
        S_scale,
        S_second_keep,
        U_recipient,
        U_recipient_object_filter,
        U_recipient_scope,
        U_redirect_lifetime,
        U_redirect_object_filter,
        U_redirect_to,
        U_relation,
        U_repeat_for,
        U_replacement_effect,
        U_required_defender,
        U_rest_split_top_count,
        U_restriction,
        U_retarget,
        U_retention,
        U_sacrifice_filter,
        U_scale,
        U_scope,
    )
    from mtg_utils._card_ir.mirror.generated.g16_segment import (
        S_split,
        S_static_abilities,
        S_statics,
        S_sub_ability,
        U_segment,
        U_selection,
        U_selection_constraint,
        U_separator,
        U_source,
        U_source_filter,
        U_source_pool,
        U_source_rider,
        U_sources,
        U_spell_filter,
        U_state,
        U_step,
        U_subject,
        U_tally_mode,
    )
    from mtg_utils._card_ir.mirror.generated.g17_target import (
        S_target,
        S_target_condition,
        S_trigger,
        S_triggers,
        S_unchosen_pile_effect,
        S_unless_pay,
        S_win_effect,
        S_winner_effect,
        U_target,
        U_target_a,
        U_target_b,
        U_target_kind,
        U_target_player,
        U_target_selection_mode,
        U_top_position,
        U_total_power_cap,
        U_toughness,
        U_unless_filter,
        U_until,
        U_value,
        U_visibility,
        U_voter_scope,
        U_zone_selection,
    )


# --- struct shapes (untagged records, one per content_key) ---


@dataclass(frozen=True)
class S_effect(TypedMirrorNode):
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
    declares_chosen_group: int = MISSING
    else_ability: S_else_ability = MISSING
    instruction_join: str = MISSING
    is_mana_ability: bool = MISSING
    modal: S_modal = MISSING
    mode_abilities: list[S_mode_abilities] = MISSING
    multi_target: S_multi_target = MISSING
    optional_player: U_optional_player = MISSING
    player_scope: U_player_scope = MISSING
    repeat_for: U_repeat_for = MISSING
    target_choice_timing: str = MISSING
    target_selection_mode: U_target_selection_mode = MISSING
    unless_pay: S_unless_pay = MISSING


# --- tagged shapes (discriminated enum nodes) ---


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


@dataclass(frozen=True)
class T_dynamic_count__AttackedThisTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AttackedThisTurn"
    scope: str


@dataclass(frozen=True)
class T_dynamic_count__BasicLandTypeCount(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BasicLandTypeCount"
    controller: str


@dataclass(frozen=True)
class T_dynamic_count__CardsDiscardedThisTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CardsDiscardedThisTurn"
    player: U_player


@dataclass(frozen=True)
class T_dynamic_count__CardsDrawnThisTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CardsDrawnThisTurn"
    player: U_player


@dataclass(frozen=True)
class T_dynamic_count__CommanderCastFromCommandZoneCount(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CommanderCastFromCommandZoneCount"


@dataclass(frozen=True)
class T_dynamic_count__ControlledByEachPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ControlledByEachPlayer"
    aggregate: str
    filter: U_filter
    relation: U_relation


@dataclass(frozen=True)
class T_dynamic_count__CountersOn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CountersOn"
    counter_type: str
    scope: U_scope


@dataclass(frozen=True)
class T_dynamic_count__DamageDealtThisTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DamageDealtThisTurn"
    damage_kind: str
    source: U_source
    target: U_target


@dataclass(frozen=True)
class T_dynamic_count__Devotion(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Devotion"
    colors: U_colors


@dataclass(frozen=True)
class T_dynamic_count__DistinctCardTypes(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DistinctCardTypes"
    source: U_source


@dataclass(frozen=True)
class T_dynamic_count__DistinctColorsAmong(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DistinctColorsAmong"
    source: U_source


@dataclass(frozen=True)
class T_dynamic_count__EnergyPaidOrLostThisTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EnergyPaidOrLostThisTurn"


@dataclass(frozen=True)
class T_dynamic_count__FilteredTrackedSetSize(TypedMirrorNode):
    _tag: ClassVar[str | None] = "FilteredTrackedSetSize"
    caused_by: str
    filter: U_filter


@dataclass(frozen=True)
class T_dynamic_count__LifeGained(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LifeGained"
    basis: U_basis


@dataclass(frozen=True)
class T_dynamic_count__LifeLost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LifeLost"
    player: U_player


@dataclass(frozen=True)
class T_dynamic_count__ObjectCount(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ObjectCount"
    filter: U_filter


@dataclass(frozen=True)
class T_dynamic_count__ObjectCountDistinct(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ObjectCountDistinct"
    filter: U_filter
    qualities: list[object]


@dataclass(frozen=True)
class T_dynamic_count__PartySize(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PartySize"
    player: U_player


@dataclass(frozen=True)
class T_dynamic_count__PlayerCount(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PlayerCount"
    filter: U_filter


@dataclass(frozen=True)
class T_dynamic_count__PlayerCounter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PlayerCounter"
    kind: str
    scope: str


@dataclass(frozen=True)
class T_dynamic_count__Power(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Power"
    scope: U_scope


@dataclass(frozen=True)
class T_dynamic_count__PropertyAggregate(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PropertyAggregate"
    function: str
    property: str
    source: U_source


@dataclass(frozen=True)
class T_dynamic_count__SacrificedThisTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SacrificedThisTurn"
    filter: U_filter
    player: U_player


@dataclass(frozen=True)
class T_dynamic_count__SharedCardTypes(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SharedCardTypes"
    source: U_source


@dataclass(frozen=True)
class T_dynamic_count__Speed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Speed"
    player: U_player


@dataclass(frozen=True)
class T_dynamic_count__SpellsCast(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SpellsCast"
    scope: str
    filter: U_filter = MISSING


@dataclass(frozen=True)
class T_dynamic_count__ZoneCardCount(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ZoneCardCount"
    card_types: list[MirrorVariant]
    scope: str
    zone: str
    filter: U_filter = MISSING


@dataclass(frozen=True)
class T_dynamic_count__ZoneChangeCountThisTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ZoneChangeCountThisTurn"
    filter: U_filter
    from_: str = field(metadata={"json": "from"})
    to: str


@dataclass(frozen=True)
class T_dynamic_max_choices__Ref(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Ref"
    qty: U_qty


@dataclass(frozen=True)
class T_effect__AbandonScheme(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AbandonScheme"


@dataclass(frozen=True)
class T_effect__Adapt(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Adapt"
    count: U_count


@dataclass(frozen=True)
class T_effect__AddPendingETBCounters(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AddPendingETBCounters"
    count: U_count
    counter_type: str


@dataclass(frozen=True)
class T_effect__AddPendingEntersModifications(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AddPendingEntersModifications"
    rider: S_rider


@dataclass(frozen=True)
class T_effect__AddRestriction(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AddRestriction"
    restriction: U_restriction


@dataclass(frozen=True)
class T_effect__AddTargetReplacement(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AddTargetReplacement"
    replacement: S_replacement
    target: U_target


@dataclass(frozen=True)
class T_effect__AdditionalPhase(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AdditionalPhase"
    after: U_after
    attacker_restriction: U_attacker_restriction | None
    count: U_count
    followed_by: list[U_followed_by]
    recipient: U_recipient
    segment: U_segment


@dataclass(frozen=True)
class T_effect__Amass(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Amass"
    count: U_count
    subtype: str
    player: U_player = MISSING


@dataclass(frozen=True)
class T_effect__Animate(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Animate"
    power: U_power | None
    target: U_target
    toughness: U_toughness | None
    types: list[object]
    keywords: list[MirrorVariant] = MISSING
    remove_types: list[object] = MISSING


@dataclass(frozen=True)
class T_effect__ApplyPerpetual(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ApplyPerpetual"
    modification: S_modification
    target: U_target


@dataclass(frozen=True)
class T_effect__ArrangeLibraryTop(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ArrangeLibraryTop"
    count: U_count
    holder: U_holder


@dataclass(frozen=True)
class T_effect__ArrangePlanarDeckTop(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ArrangePlanarDeckTop"
    count: U_count
    keep_on_top: U_keep_on_top


@dataclass(frozen=True)
class T_effect__AssembleContraptions(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AssembleContraptions"
    count: U_count


@dataclass(frozen=True)
class T_effect__Attach(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Attach"
    target: U_target
    attachment: U_attachment = MISSING
    selection: MirrorVariant = MISSING


@dataclass(frozen=True)
class T_effect__BecomeBlocked(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BecomeBlocked"
    target: U_target


@dataclass(frozen=True)
class T_effect__BecomeCopy(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BecomeCopy"
    target: U_target
    additional_modifications: list[U_additional_modifications] = MISSING
    duration: str | MirrorVariant = MISSING
    mana_value_limit: str = MISSING
    recipient: U_recipient = MISSING


@dataclass(frozen=True)
class T_effect__BecomeMonarch(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BecomeMonarch"
    target: U_target = MISSING


@dataclass(frozen=True)
class T_effect__BecomePrepared(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BecomePrepared"
    scope: U_scope
    target: U_target


@dataclass(frozen=True)
class T_effect__BecomeSaddled(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BecomeSaddled"
    target: U_target


@dataclass(frozen=True)
class T_effect__BecomeUnprepared(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BecomeUnprepared"
    scope: U_scope
    target: U_target


@dataclass(frozen=True)
class T_effect__Behold(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Behold"
    filter: U_filter


@dataclass(frozen=True)
class T_effect__BlightEffect(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BlightEffect"
    count: int
    player: U_player = MISSING


@dataclass(frozen=True)
class T_effect__Bolster(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Bolster"
    count: U_count


@dataclass(frozen=True)
class T_effect__Bounce(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Bounce"
    destination: None
    target: U_target
    selection: str = MISSING


@dataclass(frozen=True)
class T_effect__BounceAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BounceAll"
    target: U_target
    count: U_count = MISSING


@dataclass(frozen=True)
class T_effect__CastCopyOfCard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CastCopyOfCard"
    cost: U_cost
    count: U_count | None
    target: U_target
    constraint: U_constraint = MISSING


@dataclass(frozen=True)
class T_effect__CastFromZone(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CastFromZone"
    mode: str
    target: U_target
    without_paying_mana_cost: bool
    additional_cost: U_additional_cost = MISSING
    alt_ability_cost: U_alt_ability_cost = MISSING
    cast_cost_modifier: S_cast_cost_modifier = MISSING
    cast_transformed: bool = MISSING
    constraint: U_constraint = MISSING
    driver: str | MirrorVariant = MISSING
    duration: str | MirrorVariant = MISSING
    mana_spend_permission: str = MISSING


@dataclass(frozen=True)
class T_effect__ChangeSpeed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChangeSpeed"
    amount: U_amount
    direction: U_direction
    floor: int
    player_scope: U_player_scope


@dataclass(frozen=True)
class T_effect__ChangeTargets(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChangeTargets"
    forced_to: U_forced_to | None
    scope: U_scope
    target: U_target


@dataclass(frozen=True)
class T_effect__ChangeZone(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChangeZone"
    destination: str
    enter_tapped: bool
    enter_transformed: bool
    enters_attacking: bool
    origin: str | None
    owner_library: bool
    target: U_target
    actor: str | MirrorVariant = MISSING
    conditional_enter_with_counters: list[U_conditional_enter_with_counters] = MISSING
    enter_with_counters: list[U_enter_with_counters] = MISSING
    enters_modified_if: U_enters_modified_if = MISSING
    enters_under: str = MISSING
    face_down_profile: S_face_down_profile | MirrorVariant = MISSING
    library_shuffle: U_library_shuffle = MISSING
    up_to: bool = MISSING


@dataclass(frozen=True)
class T_effect__ChangeZoneAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChangeZoneAll"
    destination: str
    origin: str | None
    target: U_target
    actor: MirrorVariant = MISSING
    conditional_enter_with_counters: list[U_conditional_enter_with_counters] = MISSING
    enter_tapped: bool = MISSING
    enter_with_counters: list[U_enter_with_counters] = MISSING
    enters_under: str = MISSING
    face_down_profile: S_face_down_profile = MISSING
    host_restriction: U_host_restriction = MISSING
    library_position: U_library_position = MISSING
    library_shuffle: U_library_shuffle = MISSING
    random_order: bool = MISSING


@dataclass(frozen=True)
class T_effect__ChaosEnsues(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChaosEnsues"


@dataclass(frozen=True)
class T_effect__Choose(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Choose"
    choice_type: str | MirrorVariant
    persist: bool
    chooser: str = MISSING
    selection: U_selection = MISSING


@dataclass(frozen=True)
class T_effect__ChooseAndSacrificeRest(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChooseAndSacrificeRest"
    categories: list[object]
    choose_filter: U_choose_filter
    chooser_scope: str
    sacrifice_filter: U_sacrifice_filter
    keeper_constraint: U_keeper_constraint = MISSING
    keeper_counter: S_keeper_counter = MISSING
    total_power_cap: U_total_power_cap = MISSING


@dataclass(frozen=True)
class T_effect__ChooseAugmentAndCombineWithHost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChooseAugmentAndCombineWithHost"
    filter: U_filter
    host: U_host
    zones: list[object]


@dataclass(frozen=True)
class T_effect__ChooseCounterAdjustment(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChooseCounterAdjustment"
    adjustment: str
    count: U_count
    counter_type: str = MISSING
    target: U_target = MISSING


@dataclass(frozen=True)
class T_effect__ChooseCounterKind(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChooseCounterKind"
    chooser: U_chooser
    domain: U_domain
    target: U_target


@dataclass(frozen=True)
class T_effect__ChooseDrawnThisTurnPayOrTopdeck(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChooseDrawnThisTurnPayOrTopdeck"
    count: U_count
    life_payment: U_life_payment
    player: U_player


@dataclass(frozen=True)
class T_effect__ChooseFromZone(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChooseFromZone"
    chooser: str | MirrorVariant
    count: int
    up_to: bool
    zone: str
    zone_owner: str | MirrorVariant
    additional_zones: list[object] = MISSING
    candidate_source: str = MISSING
    constraint: U_constraint = MISSING
    filter: U_filter = MISSING
    gather_role: str = MISSING
    random: bool = MISSING
    reciprocal_role: str = MISSING


@dataclass(frozen=True)
class T_effect__ChooseObjectsIntoTrackedSet(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChooseObjectsIntoTrackedSet"
    chooser: U_chooser
    filter: U_filter
    max: int | None
    min: int
    cardinality: str | MirrorVariant = MISSING
    eligibility: MirrorVariant = MISSING


@dataclass(frozen=True)
class T_effect__ChooseOneOf(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChooseOneOf"
    branches: list[S_branches]
    chooser: U_chooser
    kind: str = MISSING


@dataclass(frozen=True)
class T_effect__ChoosePermanent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChoosePermanent"
    filter: U_filter


@dataclass(frozen=True)
class T_effect__Clash(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Clash"


@dataclass(frozen=True)
class T_effect__Cloak(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cloak"
    count: U_count
    enters_under: str
    target: U_target
    object_source: U_object_source = MISSING


@dataclass(frozen=True)
class T_effect__CollectEvidence(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CollectEvidence"
    amount: int


@dataclass(frozen=True)
class T_effect__CombineHost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CombineHost"
    host: U_host
    source: str


@dataclass(frozen=True)
class T_effect__Conjure(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Conjure"
    cards: list[S_cards]
    destination: str
    tapped: bool
    library_players: U_library_players = MISSING
    library_position: U_library_position = MISSING


@dataclass(frozen=True)
class T_effect__Connive(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Connive"
    count: U_count
    target: U_target


@dataclass(frozen=True)
class T_effect__ControlNextTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ControlNextTurn"
    grant_extra_turn_after: bool
    target: U_target
    window: str


@dataclass(frozen=True)
class T_effect__CopySpell(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CopySpell"
    retarget: U_retarget
    starting_loyalty_from_casualty_sacrifice: bool
    target: U_target
    additional_modifications: list[U_additional_modifications] = MISSING
    copier: str = MISSING


@dataclass(frozen=True)
class T_effect__CopyTokenBlockingAttacker(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CopyTokenBlockingAttacker"
    owner: U_owner
    source_filter: U_source_filter


@dataclass(frozen=True)
class T_effect__CopyTokenOf(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CopyTokenOf"
    count: U_count
    enters_attacking: bool
    owner: U_owner
    tapped: bool
    target: U_target
    additional_modifications: list[U_additional_modifications] = MISSING
    attack_destination: U_attack_destination = MISSING
    extra_keywords: list[MirrorVariant] = MISSING
    source_filter: U_source_filter = MISSING


@dataclass(frozen=True)
class T_effect__Counter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Counter"
    target: U_target
    countered_spell_zone: U_countered_spell_zone = MISSING
    source_rider: U_source_rider = MISSING


@dataclass(frozen=True)
class T_effect__CounterAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CounterAll"
    target: U_target


@dataclass(frozen=True)
class T_effect__CreateBoon(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CreateBoon"
    recipient: U_recipient
    trigger: S_trigger


@dataclass(frozen=True)
class T_effect__CreateCardCopyByName(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CreateCardCopyByName"
    count: U_count


@dataclass(frozen=True)
class T_effect__CreateDamageReplacement(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CreateDamageReplacement"
    combat_scope: str = MISSING
    modification: U_modification = MISSING
    recipient_object_filter: U_recipient_object_filter = MISSING
    redirect_amount: MirrorVariant = MISSING
    redirect_lifetime: U_redirect_lifetime = MISSING
    redirect_object_filter: U_redirect_object_filter = MISSING
    redirect_to: U_redirect_to = MISSING
    source_filter: U_source_filter = MISSING
    target_filter: MirrorVariant = MISSING


@dataclass(frozen=True)
class T_effect__CreateDelayedTrigger(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CreateDelayedTrigger"
    condition: U_condition
    effect: S_effect
    uses_tracked_set: bool


@dataclass(frozen=True)
class T_effect__CreateDrawReplacement(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CreateDrawReplacement"
    replacement_effect: S_replacement_effect


@dataclass(frozen=True)
class T_effect__CreateEmblem(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CreateEmblem"
    statics: list[S_statics]
    triggers: list[S_triggers]
    kind: str = MISSING


@dataclass(frozen=True)
class T_effect__CreatePlaneswalkReplacement(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CreatePlaneswalkReplacement"
    replacement_effect: U_replacement_effect


@dataclass(frozen=True)
class T_effect__DamageAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DamageAll"
    amount: U_amount
    target: U_target
    damage_source: str = MISSING
    player_filter: U_player_filter = MISSING


@dataclass(frozen=True)
class T_effect__DamageEachPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DamageEachPlayer"
    amount: U_amount
    player_filter: U_player_filter
    damage_source: str = MISSING


@dataclass(frozen=True)
class T_effect__DealDamage(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DealDamage"
    amount: U_amount
    target: U_target
    damage_source: str | MirrorVariant = MISSING
    excess: U_excess = MISSING


@dataclass(frozen=True)
class T_effect__Destroy(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Destroy"
    cant_regenerate: bool
    target: U_target


@dataclass(frozen=True)
class T_effect__DestroyAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DestroyAll"
    cant_regenerate: bool
    target: U_target


@dataclass(frozen=True)
class T_effect__Detain(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Detain"
    target: U_target


@dataclass(frozen=True)
class T_effect__Dig(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Dig"
    count: U_count
    destination: str | None
    enter_tapped: bool
    enters_attacking: bool
    filter: U_filter
    keep_count: int | None
    player: U_player
    rest_destination: str | None
    reveal: bool
    up_to: bool
    constraint: U_constraint = MISSING
    enter_with_counters: list[U_enter_with_counters] = MISSING
    keep_count_expr: U_keep_count_expr = MISSING
    rest_order: str = MISSING
    rest_remainder: str = MISSING
    rest_split_top_count: U_rest_split_top_count = MISSING
    second_keep: S_second_keep = MISSING
    source: str = MISSING


@dataclass(frozen=True)
class T_effect__Discard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Discard"
    count: U_count
    target: U_target
    filter: U_filter = MISSING
    min_count: int = MISSING
    random: bool = MISSING
    unless_filter: U_unless_filter = MISSING


@dataclass(frozen=True)
class T_effect__DiscardCard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DiscardCard"
    count: int
    target: U_target


@dataclass(frozen=True)
class T_effect__Discover(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Discover"
    mana_value_limit: U_mana_value_limit
    player: U_player = MISSING


@dataclass(frozen=True)
class T_effect__Double(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Double"
    target: U_target
    target_kind: U_target_kind


@dataclass(frozen=True)
class T_effect__DoublePT(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DoublePT"
    factor: int
    mode: str
    target: U_target


@dataclass(frozen=True)
class T_effect__DoublePTAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DoublePTAll"
    factor: int
    mode: str
    target: U_target


@dataclass(frozen=True)
class T_effect__DraftFromSpellbook(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DraftFromSpellbook"
    destination: str
    selection: str
    tapped: bool


@dataclass(frozen=True)
class T_effect__Draw(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Draw"
    count: U_count
    target: U_target


@dataclass(frozen=True)
class T_effect__EachDealsDamageEqualToPower(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EachDealsDamageEqualToPower"
    recipient: U_recipient
    sources: U_sources
    extra_source: U_extra_source = MISSING


@dataclass(frozen=True)
class T_effect__EachPlayerCopyChosen(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EachPlayerCopyChosen"
    choose_filter: U_choose_filter
    choose_scope: U_choose_scope
    copy_modifications: list[U_copy_modifications]
    max: int
    min: int
    scale: S_scale = MISSING


@dataclass(frozen=True)
class T_effect__EachSourceDealsDamage(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EachSourceDealsDamage"
    amount: U_amount
    recipient: U_recipient
    sources: U_sources


@dataclass(frozen=True)
class T_effect__EmpowerJace(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EmpowerJace"
    count: U_count


@dataclass(frozen=True)
class T_effect__Encore(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Encore"


@dataclass(frozen=True)
class T_effect__EndCombatPhase(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EndCombatPhase"


@dataclass(frozen=True)
class T_effect__EndTheTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EndTheTurn"


@dataclass(frozen=True)
class T_effect__Endure(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Endure"
    amount: U_amount
    subject: U_subject


@dataclass(frozen=True)
class T_effect__ExchangeControl(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExchangeControl"
    target_a: U_target_a
    target_b: U_target_b


@dataclass(frozen=True)
class T_effect__ExchangeLifeTotals(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExchangeLifeTotals"
    player_a: U_player_a
    player_b: U_player_b


@dataclass(frozen=True)
class T_effect__ExchangeLifeWithStat(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExchangeLifeWithStat"
    player: U_player
    stat: str


@dataclass(frozen=True)
class T_effect__ExileFromTopUntil(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExileFromTopUntil"
    player: U_player
    until: U_until


@dataclass(frozen=True)
class T_effect__ExileHaunting(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExileHaunting"
    target: U_target


@dataclass(frozen=True)
class T_effect__ExileResolvingSpellInsteadOfGraveyard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExileResolvingSpellInsteadOfGraveyard"
    on_exile: str | MirrorVariant = MISSING


@dataclass(frozen=True)
class T_effect__ExileTop(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExileTop"
    count: U_count
    player: U_player
    position: U_position
    actor: str | MirrorVariant = MISSING
    face_down: bool = MISSING


@dataclass(frozen=True)
class T_effect__ExileTopCardContest(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExileTopCardContest"
    winner_effect: S_winner_effect


@dataclass(frozen=True)
class T_effect__Explore(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Explore"


@dataclass(frozen=True)
class T_effect__ExploreAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExploreAll"
    filter: U_filter


@dataclass(frozen=True)
class T_effect__ExtraTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ExtraTurn"
    target: U_target
    count: U_count = MISSING


@dataclass(frozen=True)
class T_effect__Fight(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Fight"
    subject: U_subject
    target: U_target


@dataclass(frozen=True)
class T_effect__FlipCoins(TypedMirrorNode):
    _tag: ClassVar[str | None] = "FlipCoins"
    flips: U_flips
    lose_effect: S_lose_effect | None
    win_effect: S_win_effect | None
    flipper: U_flipper = MISSING


@dataclass(frozen=True)
class T_effect__FlipPermanent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "FlipPermanent"
    target: U_target


@dataclass(frozen=True)
class T_effect__ForEachCategory(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ForEachCategory"
    action: U_action
    category: str
    chooser: str


@dataclass(frozen=True)
class T_effect__Forage(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Forage"


@dataclass(frozen=True)
class T_effect__ForceAttack(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ForceAttack"
    duration: str
    required_defender: U_required_defender
    scope: U_scope
    target: U_target


@dataclass(frozen=True)
class T_effect__ForceBlock(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ForceBlock"
    duration: str
    target: U_target
    attacker: U_attacker = MISSING


@dataclass(frozen=True)
class T_effect__FreeCastFromZones(TypedMirrorNode):
    _tag: ClassVar[str | None] = "FreeCastFromZones"
    count: int
    filter: U_filter
    zones: list[object]
    graveyard_replacement: U_graveyard_replacement = MISSING
    max_total_mv: int = MISSING


@dataclass(frozen=True)
class T_effect__GainActivatedAbilitiesOfTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GainActivatedAbilitiesOfTarget"
    duration: str
    recipient: U_recipient
    scope: str
    target: U_target
    mana_spend_concession: S_mana_spend_concession = MISSING


@dataclass(frozen=True)
class T_effect__GainControl(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GainControl"
    target: U_target


@dataclass(frozen=True)
class T_effect__GainControlAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GainControlAll"
    target: U_target


@dataclass(frozen=True)
class T_effect__GainEnergy(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GainEnergy"
    amount: U_amount


@dataclass(frozen=True)
class T_effect__GainLife(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GainLife"
    amount: U_amount
    player: U_player = MISSING


@dataclass(frozen=True)
class T_effect__GenericEffect(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GenericEffect"
    duration: str | MirrorVariant | None
    static_abilities: list[S_static_abilities]
    target: U_target | None
    end_cost: U_end_cost = MISSING


@dataclass(frozen=True)
class T_effect__GiftDelivery(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GiftDelivery"
    kind: U_kind


@dataclass(frozen=True)
class T_effect__GiveControl(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GiveControl"
    recipient: U_recipient
    target: U_target


@dataclass(frozen=True)
class T_effect__GivePlayerCounter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GivePlayerCounter"
    count: U_count
    counter_kind: str
    target: U_target


@dataclass(frozen=True)
class T_effect__Goad(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Goad"
    target: U_target


@dataclass(frozen=True)
class T_effect__GoadAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GoadAll"
    target: U_target


@dataclass(frozen=True)
class T_effect__GrantCastingPermission(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GrantCastingPermission"
    permission: U_permission
    target: U_target
    grantee: U_grantee = MISSING


@dataclass(frozen=True)
class T_effect__GrantExtraLoyaltyActivations(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GrantExtraLoyaltyActivations"
    amount: U_amount
    target: U_target


@dataclass(frozen=True)
class T_effect__GrantNextSpellAbility(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GrantNextSpellAbility"
    modifier: U_modifier
    player: U_player
    spell_filter: U_spell_filter = MISSING


@dataclass(frozen=True)
class T_effect__Harness(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Harness"


@dataclass(frozen=True)
class T_effect__Heist(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Heist"
    look_count: int
    target: U_target


@dataclass(frozen=True)
class T_effect__HideawayConceal(TypedMirrorNode):
    _tag: ClassVar[str | None] = "HideawayConceal"
    target: U_target
    grantee: U_grantee = MISSING


@dataclass(frozen=True)
class T_effect__Incubate(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Incubate"
    count: U_count


@dataclass(frozen=True)
class T_effect__Intensify(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Intensify"
    amount: U_amount
    scope: U_scope


@dataclass(frozen=True)
class T_effect__Investigate(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Investigate"


@dataclass(frozen=True)
class T_effect__Learn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Learn"


@dataclass(frozen=True)
class T_effect__LookAtFaceDown(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LookAtFaceDown"
    target: U_target


@dataclass(frozen=True)
class T_effect__LoseAllPlayerCounters(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LoseAllPlayerCounters"
    target: U_target


@dataclass(frozen=True)
class T_effect__LoseLife(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LoseLife"
    amount: U_amount
    target: U_target = MISSING


@dataclass(frozen=True)
class T_effect__LoseTheGame(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LoseTheGame"
    target: U_target = MISSING


@dataclass(frozen=True)
class T_effect__MadnessCast(TypedMirrorNode):
    _tag: ClassVar[str | None] = "MadnessCast"
    cost: U_cost


@dataclass(frozen=True)
class T_effect__Mana(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Mana"
    produced: U_produced
    expiry: str = MISSING
    grants: list[U_grants | MirrorVariant] = MISSING
    restrictions: list[MirrorVariant] = MISSING
    target: S_target = MISSING


@dataclass(frozen=True)
class T_effect__Manifest(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Manifest"
    count: U_count
    target: U_target
    enters_under: str = MISSING
    object_source: U_object_source = MISSING
    profile: S_profile = MISSING


@dataclass(frozen=True)
class T_effect__ManifestDread(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ManifestDread"


@dataclass(frozen=True)
class T_effect__Meld(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Meld"
    entry: U_entry
    partner: str
    partner_filter: U_partner_filter
    result: str
    source: str
    source_filter: U_source_filter


@dataclass(frozen=True)
class T_effect__Mill(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Mill"
    count: U_count
    destination: str
    target: U_target
    position: U_position = MISSING


@dataclass(frozen=True)
class T_effect__ModifyAnnouncedX(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ModifyAnnouncedX"
    modification: U_modification


@dataclass(frozen=True)
class T_effect__Monstrosity(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Monstrosity"
    count: U_count


@dataclass(frozen=True)
class T_effect__MoveCounters(TypedMirrorNode):
    _tag: ClassVar[str | None] = "MoveCounters"
    count: U_count | None
    counter_type: str | None
    mode: str
    selection: str
    source: U_source
    target: U_target


@dataclass(frozen=True)
class T_effect__MultiplyCounter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "MultiplyCounter"
    counter_type: str
    multiplier: int
    target: U_target


@dataclass(frozen=True)
class T_effect__Myriad(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Myriad"


@dataclass(frozen=True)
class T_effect__NoOp(TypedMirrorNode):
    _tag: ClassVar[str | None] = "NoOp"


@dataclass(frozen=True)
class T_effect__NoteManaSpent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "NoteManaSpent"


@dataclass(frozen=True)
class T_effect__NoteNumber(TypedMirrorNode):
    _tag: ClassVar[str | None] = "NoteNumber"
    value: U_value


@dataclass(frozen=True)
class T_effect__OpenAttractions(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OpenAttractions"
    count: int


@dataclass(frozen=True)
class T_effect__OpenBoosterPack(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OpenBoosterPack"
    count: U_count
    destination: str
    filter: U_filter
    reveal: bool


@dataclass(frozen=True)
class T_effect__OpponentGuess(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OpponentGuess"
    guesser: str | MirrorVariant
    subject: U_subject


@dataclass(frozen=True)
class T_effect__PairWith(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PairWith"
    target: U_target


@dataclass(frozen=True)
class T_effect__PayCost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayCost"
    cost: U_cost
    payer: U_payer
    scale: U_scale = MISSING


@dataclass(frozen=True)
class T_effect__PhaseIn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PhaseIn"
    target: U_target


@dataclass(frozen=True)
class T_effect__PhaseOut(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PhaseOut"
    target: U_target
    scope: U_scope = MISSING


@dataclass(frozen=True)
class T_effect__PhysicalContest(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PhysicalContest"
    contestant: U_contestant
    kind: str


@dataclass(frozen=True)
class T_effect__Planeswalk(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Planeswalk"


@dataclass(frozen=True)
class T_effect__Populate(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Populate"


@dataclass(frozen=True)
class T_effect__PreventDamage(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PreventDamage"
    amount: str | MirrorVariant
    recipient_scope: U_recipient_scope
    scope: str
    target: U_target
    amount_dynamic: U_amount_dynamic = MISSING
    damage_source_filter: U_damage_source_filter = MISSING
    lifetime: U_lifetime = MISSING
    prevention_duration: str = MISSING


@dataclass(frozen=True)
class T_effect__Proliferate(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Proliferate"


@dataclass(frozen=True)
class T_effect__ProliferateTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ProliferateTarget"
    target: U_target


@dataclass(frozen=True)
class T_effect__Pump(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Pump"
    power: U_power
    target: U_target
    toughness: U_toughness


@dataclass(frozen=True)
class T_effect__PumpAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PumpAll"
    power: U_power
    target: U_target
    toughness: U_toughness


@dataclass(frozen=True)
class T_effect__PutAtLibraryPosition(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PutAtLibraryPosition"
    count: U_count
    position: U_position
    target: U_target
    arranger: U_arranger = MISSING


@dataclass(frozen=True)
class T_effect__PutChosenCounter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PutChosenCounter"
    count: U_count
    target: U_target
    target_condition: S_target_condition = MISSING


@dataclass(frozen=True)
class T_effect__PutCounter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PutCounter"
    count: U_count
    counter_type: str
    target: U_target


@dataclass(frozen=True)
class T_effect__PutCounterAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PutCounterAll"
    count: U_count
    counter_type: str
    target: U_target


@dataclass(frozen=True)
class T_effect__PutOnTopOrBottom(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PutOnTopOrBottom"
    target: U_target
    chooser: U_chooser = MISSING
    top_position: U_top_position = MISSING


@dataclass(frozen=True)
class T_effect__PutSticker(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PutSticker"
    count: U_count
    target: U_target
    kind: str = MISSING
    max_ticket_cost: U_max_ticket_cost = MISSING
    ticket_cost_payment: str = MISSING


@dataclass(frozen=True)
class T_effect__ReassembleContraption(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ReassembleContraption"
    control_mode: str
    target: U_target


@dataclass(frozen=True)
class T_effect__RedistributeLifeTotals(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RedistributeLifeTotals"


@dataclass(frozen=True)
class T_effect__ReduceNextSpellCost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ReduceNextSpellCost"
    amount: U_amount
    spell_filter: U_spell_filter = MISSING


@dataclass(frozen=True)
class T_effect__Regenerate(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Regenerate"
    target: U_target
    scope: U_scope = MISSING


@dataclass(frozen=True)
class T_effect__RegisterBending(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RegisterBending"
    kind: str


@dataclass(frozen=True)
class T_effect__RememberCard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RememberCard"
    target: U_target
    retention: U_retention = MISSING


@dataclass(frozen=True)
class T_effect__RemoveAllDamage(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RemoveAllDamage"
    target: U_target


@dataclass(frozen=True)
class T_effect__RemoveCounter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RemoveCounter"
    count: U_count
    counter_type: str | None
    target: U_target
    scope: U_scope = MISSING


@dataclass(frozen=True)
class T_effect__RemoveFromCombat(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RemoveFromCombat"
    target: U_target
    scope: U_scope = MISSING


@dataclass(frozen=True)
class T_effect__Renown(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Renown"
    count: U_count


@dataclass(frozen=True)
class T_effect__ReproduceEventCounters(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ReproduceEventCounters"
    per_kind_count: str | MirrorVariant
    target: U_target


@dataclass(frozen=True)
class T_effect__ReselectAttackTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ReselectAttackTarget"
    target: U_target


@dataclass(frozen=True)
class T_effect__ReturnAsAura(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ReturnAsAura"
    enchant_filter: U_enchant_filter
    grants: list[U_grants | MirrorVariant]


@dataclass(frozen=True)
class T_effect__Reveal(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Reveal"
    target: U_target


@dataclass(frozen=True)
class T_effect__RevealChosenNumbers(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RevealChosenNumbers"
    players: U_players


@dataclass(frozen=True)
class T_effect__RevealFromHand(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RevealFromHand"
    filter: U_filter
    on_decline: S_on_decline


@dataclass(frozen=True)
class T_effect__RevealHand(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RevealHand"
    card_filter: U_card_filter
    count: U_count | None
    reveal: bool
    target: U_target
    cardinality: str = MISSING
    choice_count: U_choice_count = MISSING
    choice_optional: bool = MISSING
    random: bool = MISSING


@dataclass(frozen=True)
class T_effect__RevealTop(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RevealTop"
    count: int
    player: U_player


@dataclass(frozen=True)
class T_effect__RevealUntil(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RevealUntil"
    count: U_count
    filter: U_filter
    kept_destination: str
    player: U_player
    rest_destination: str
    enter_tapped: bool = MISSING
    enters_attacking: bool = MISSING
    enters_under: str = MISSING
    kept_destination_if: list[U_kept_destination_if] = MISSING
    kept_optional_to: str = MISSING
    matched_disposition: U_matched_disposition = MISSING
    rest_order: str = MISSING


@dataclass(frozen=True)
class T_effect__ReverseTurnOrder(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ReverseTurnOrder"


@dataclass(frozen=True)
class T_effect__RingTemptsYou(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RingTemptsYou"


@dataclass(frozen=True)
class T_effect__RollDie(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RollDie"
    count: U_count
    results: list[S_results]
    sides: int
    modifier: U_modifier = MISSING


@dataclass(frozen=True)
class T_effect__RollToVisitAttractions(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RollToVisitAttractions"


@dataclass(frozen=True)
class T_effect__RuntimeHandled(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RuntimeHandled"
    handler: str


@dataclass(frozen=True)
class T_effect__Sacrifice(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Sacrifice"
    count: str | U_count
    target: U_target
    min_count: int = MISSING


@dataclass(frozen=True)
class T_effect__Scry(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Scry"
    count: U_count
    target: U_target


@dataclass(frozen=True)
class T_effect__SearchLibrary(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SearchLibrary"
    count: U_count
    filter: U_filter
    reveal: bool
    selection_constraint: U_selection_constraint = MISSING
    source_zones: list[object] = MISSING
    split: S_split = MISSING
    target_player: U_target_player = MISSING
    zone_selection: U_zone_selection = MISSING


@dataclass(frozen=True)
class T_effect__SearchOutsideGame(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SearchOutsideGame"
    count: U_count
    destination: str
    filter: U_filter
    reveal: bool
    opponent_choice: S_opponent_choice = MISSING
    selection_constraint: U_selection_constraint = MISSING
    source_pool: U_source_pool = MISSING


@dataclass(frozen=True)
class T_effect__Seek(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Seek"
    count: U_count
    destination: str
    enter_tapped: bool
    filter: U_filter
    from_top: int = MISSING


@dataclass(frozen=True)
class T_effect__SeparateIntoPiles(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SeparateIntoPiles"
    chooser: U_chooser
    chosen_pile_effect: S_chosen_pile_effect
    object_filter: U_object_filter
    partition_subject: U_partition_subject
    pile_source: U_pile_source
    unchosen_pile_effect: S_unchosen_pile_effect | None
    pile_chooser: str = MISSING
    pile_faces: str = MISSING
    separator: U_separator = MISSING


@dataclass(frozen=True)
class T_effect__SetClassLevel(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetClassLevel"
    level: int


@dataclass(frozen=True)
class T_effect__SetDayNight(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetDayNight"
    to: str


@dataclass(frozen=True)
class T_effect__SetLifeTotal(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetLifeTotal"
    amount: U_amount
    target: U_target


@dataclass(frozen=True)
class T_effect__SetRoomDoorLock(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetRoomDoorLock"
    op: U_op
    target: U_target


@dataclass(frozen=True)
class T_effect__SetSchemeInMotion(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetSchemeInMotion"
    target: U_target


@dataclass(frozen=True)
class T_effect__SetTapState(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SetTapState"
    scope: U_scope
    state: U_state
    target: U_target


@dataclass(frozen=True)
class T_effect__Shuffle(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Shuffle"
    target: U_target


@dataclass(frozen=True)
class T_effect__SkipNextStep(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SkipNextStep"
    count: U_count
    scope: str
    step: U_step
    target: U_target


@dataclass(frozen=True)
class T_effect__SkipNextTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SkipNextTurn"
    count: U_count
    target: U_target


@dataclass(frozen=True)
class T_effect__SolveCase(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SolveCase"


@dataclass(frozen=True)
class T_effect__Specialize(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Specialize"


@dataclass(frozen=True)
class T_effect__StartYourEngines(TypedMirrorNode):
    _tag: ClassVar[str | None] = "StartYourEngines"
    player_scope: U_player_scope


@dataclass(frozen=True)
class T_effect__Surveil(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Surveil"
    count: U_count
    target: U_target


@dataclass(frozen=True)
class T_effect__Suspect(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Suspect"
    scope: U_scope
    target: U_target


@dataclass(frozen=True)
class T_effect__SwapChosenLabels(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SwapChosenLabels"
    first: str
    second: str


@dataclass(frozen=True)
class T_effect__SwitchPT(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SwitchPT"
    target: U_target


@dataclass(frozen=True)
class T_effect__TakeTheInitiative(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TakeTheInitiative"


@dataclass(frozen=True)
class T_effect__TargetOnly(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TargetOnly"
    target: U_target


@dataclass(frozen=True)
class T_effect__TimeTravel(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TimeTravel"


@dataclass(frozen=True)
class T_effect__Token(TypedMirrorNode):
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
    additional_members: list[U_additional_members] = MISSING
    attach_to: U_attach_to = MISSING
    attack_destination: U_attack_destination = MISSING
    attack_requirement: S_attack_requirement = MISSING
    enter_with_counters: list[U_enter_with_counters] = MISSING
    enters_blocking: U_enters_blocking = MISSING
    static_abilities: list[S_static_abilities] = MISSING
    supertypes: list[object] = MISSING


@dataclass(frozen=True)
class T_effect__Transform(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Transform"
    scope: U_scope
    target: U_target


@dataclass(frozen=True)
class T_effect__Tribute(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Tribute"
    count: int


@dataclass(frozen=True)
class T_effect__TurnFaceDown(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TurnFaceDown"
    profile: S_profile | MirrorVariant
    target: U_target


@dataclass(frozen=True)
class T_effect__TurnFaceUp(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TurnFaceUp"
    target: U_target


@dataclass(frozen=True)
class T_effect__UnattachAll(TypedMirrorNode):
    _tag: ClassVar[str | None] = "UnattachAll"
    attachment: U_attachment
    target: U_target


@dataclass(frozen=True)
class T_effect__Unimplemented(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Unimplemented"
    description: str | None
    name: str


@dataclass(frozen=True)
class T_effect__Unsuspect(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Unsuspect"
    scope: U_scope
    target: U_target


@dataclass(frozen=True)
class T_effect__VentureIntoDungeon(TypedMirrorNode):
    _tag: ClassVar[str | None] = "VentureIntoDungeon"


@dataclass(frozen=True)
class T_effect__Vote(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Vote"
    choices: list[object]
    per_choice_effect: list[S_per_choice_effect]
    starting_with: str
    subject: U_subject
    tally_mode: U_tally_mode
    visibility: U_visibility
    voter_scope: U_voter_scope


@dataclass(frozen=True)
class T_effect__WinTheGame(TypedMirrorNode):
    _tag: ClassVar[str | None] = "WinTheGame"
    target: U_target = MISSING


# --- discriminated-union aliases (one per tagged content_key) ---

type U_duplicate_of = (
    T_duplicate_of__And
    | T_duplicate_of__ParentTarget
    | T_duplicate_of__StackSpell
    | T_duplicate_of__Typed
)
type U_dynamic_count = (
    T_dynamic_count__AttackedThisTurn
    | T_dynamic_count__BasicLandTypeCount
    | T_dynamic_count__CardsDiscardedThisTurn
    | T_dynamic_count__CardsDrawnThisTurn
    | T_dynamic_count__CommanderCastFromCommandZoneCount
    | T_dynamic_count__ControlledByEachPlayer
    | T_dynamic_count__CountersOn
    | T_dynamic_count__DamageDealtThisTurn
    | T_dynamic_count__Devotion
    | T_dynamic_count__DistinctCardTypes
    | T_dynamic_count__DistinctColorsAmong
    | T_dynamic_count__EnergyPaidOrLostThisTurn
    | T_dynamic_count__FilteredTrackedSetSize
    | T_dynamic_count__LifeGained
    | T_dynamic_count__LifeLost
    | T_dynamic_count__ObjectCount
    | T_dynamic_count__ObjectCountDistinct
    | T_dynamic_count__PartySize
    | T_dynamic_count__PlayerCount
    | T_dynamic_count__PlayerCounter
    | T_dynamic_count__Power
    | T_dynamic_count__PropertyAggregate
    | T_dynamic_count__SacrificedThisTurn
    | T_dynamic_count__SharedCardTypes
    | T_dynamic_count__Speed
    | T_dynamic_count__SpellsCast
    | T_dynamic_count__ZoneCardCount
    | T_dynamic_count__ZoneChangeCountThisTurn
)
type U_dynamic_max_choices = T_dynamic_max_choices__Ref
type U_effect = (
    T_effect__AbandonScheme
    | T_effect__Adapt
    | T_effect__AddPendingETBCounters
    | T_effect__AddPendingEntersModifications
    | T_effect__AddRestriction
    | T_effect__AddTargetReplacement
    | T_effect__AdditionalPhase
    | T_effect__Amass
    | T_effect__Animate
    | T_effect__ApplyPerpetual
    | T_effect__ArrangeLibraryTop
    | T_effect__ArrangePlanarDeckTop
    | T_effect__AssembleContraptions
    | T_effect__Attach
    | T_effect__BecomeBlocked
    | T_effect__BecomeCopy
    | T_effect__BecomeMonarch
    | T_effect__BecomePrepared
    | T_effect__BecomeSaddled
    | T_effect__BecomeUnprepared
    | T_effect__Behold
    | T_effect__BlightEffect
    | T_effect__Bolster
    | T_effect__Bounce
    | T_effect__BounceAll
    | T_effect__CastCopyOfCard
    | T_effect__CastFromZone
    | T_effect__ChangeSpeed
    | T_effect__ChangeTargets
    | T_effect__ChangeZone
    | T_effect__ChangeZoneAll
    | T_effect__ChaosEnsues
    | T_effect__Choose
    | T_effect__ChooseAndSacrificeRest
    | T_effect__ChooseAugmentAndCombineWithHost
    | T_effect__ChooseCounterAdjustment
    | T_effect__ChooseCounterKind
    | T_effect__ChooseDrawnThisTurnPayOrTopdeck
    | T_effect__ChooseFromZone
    | T_effect__ChooseObjectsIntoTrackedSet
    | T_effect__ChooseOneOf
    | T_effect__ChoosePermanent
    | T_effect__Clash
    | T_effect__Cloak
    | T_effect__CollectEvidence
    | T_effect__CombineHost
    | T_effect__Conjure
    | T_effect__Connive
    | T_effect__ControlNextTurn
    | T_effect__CopySpell
    | T_effect__CopyTokenBlockingAttacker
    | T_effect__CopyTokenOf
    | T_effect__Counter
    | T_effect__CounterAll
    | T_effect__CreateBoon
    | T_effect__CreateCardCopyByName
    | T_effect__CreateDamageReplacement
    | T_effect__CreateDelayedTrigger
    | T_effect__CreateDrawReplacement
    | T_effect__CreateEmblem
    | T_effect__CreatePlaneswalkReplacement
    | T_effect__DamageAll
    | T_effect__DamageEachPlayer
    | T_effect__DealDamage
    | T_effect__Destroy
    | T_effect__DestroyAll
    | T_effect__Detain
    | T_effect__Dig
    | T_effect__Discard
    | T_effect__DiscardCard
    | T_effect__Discover
    | T_effect__Double
    | T_effect__DoublePT
    | T_effect__DoublePTAll
    | T_effect__DraftFromSpellbook
    | T_effect__Draw
    | T_effect__EachDealsDamageEqualToPower
    | T_effect__EachPlayerCopyChosen
    | T_effect__EachSourceDealsDamage
    | T_effect__EmpowerJace
    | T_effect__Encore
    | T_effect__EndCombatPhase
    | T_effect__EndTheTurn
    | T_effect__Endure
    | T_effect__ExchangeControl
    | T_effect__ExchangeLifeTotals
    | T_effect__ExchangeLifeWithStat
    | T_effect__ExileFromTopUntil
    | T_effect__ExileHaunting
    | T_effect__ExileResolvingSpellInsteadOfGraveyard
    | T_effect__ExileTop
    | T_effect__ExileTopCardContest
    | T_effect__Explore
    | T_effect__ExploreAll
    | T_effect__ExtraTurn
    | T_effect__Fight
    | T_effect__FlipCoins
    | T_effect__FlipPermanent
    | T_effect__ForEachCategory
    | T_effect__Forage
    | T_effect__ForceAttack
    | T_effect__ForceBlock
    | T_effect__FreeCastFromZones
    | T_effect__GainActivatedAbilitiesOfTarget
    | T_effect__GainControl
    | T_effect__GainControlAll
    | T_effect__GainEnergy
    | T_effect__GainLife
    | T_effect__GenericEffect
    | T_effect__GiftDelivery
    | T_effect__GiveControl
    | T_effect__GivePlayerCounter
    | T_effect__Goad
    | T_effect__GoadAll
    | T_effect__GrantCastingPermission
    | T_effect__GrantExtraLoyaltyActivations
    | T_effect__GrantNextSpellAbility
    | T_effect__Harness
    | T_effect__Heist
    | T_effect__HideawayConceal
    | T_effect__Incubate
    | T_effect__Intensify
    | T_effect__Investigate
    | T_effect__Learn
    | T_effect__LookAtFaceDown
    | T_effect__LoseAllPlayerCounters
    | T_effect__LoseLife
    | T_effect__LoseTheGame
    | T_effect__MadnessCast
    | T_effect__Mana
    | T_effect__Manifest
    | T_effect__ManifestDread
    | T_effect__Meld
    | T_effect__Mill
    | T_effect__ModifyAnnouncedX
    | T_effect__Monstrosity
    | T_effect__MoveCounters
    | T_effect__MultiplyCounter
    | T_effect__Myriad
    | T_effect__NoOp
    | T_effect__NoteManaSpent
    | T_effect__NoteNumber
    | T_effect__OpenAttractions
    | T_effect__OpenBoosterPack
    | T_effect__OpponentGuess
    | T_effect__PairWith
    | T_effect__PayCost
    | T_effect__PhaseIn
    | T_effect__PhaseOut
    | T_effect__PhysicalContest
    | T_effect__Planeswalk
    | T_effect__Populate
    | T_effect__PreventDamage
    | T_effect__Proliferate
    | T_effect__ProliferateTarget
    | T_effect__Pump
    | T_effect__PumpAll
    | T_effect__PutAtLibraryPosition
    | T_effect__PutChosenCounter
    | T_effect__PutCounter
    | T_effect__PutCounterAll
    | T_effect__PutOnTopOrBottom
    | T_effect__PutSticker
    | T_effect__ReassembleContraption
    | T_effect__RedistributeLifeTotals
    | T_effect__ReduceNextSpellCost
    | T_effect__Regenerate
    | T_effect__RegisterBending
    | T_effect__RememberCard
    | T_effect__RemoveAllDamage
    | T_effect__RemoveCounter
    | T_effect__RemoveFromCombat
    | T_effect__Renown
    | T_effect__ReproduceEventCounters
    | T_effect__ReselectAttackTarget
    | T_effect__ReturnAsAura
    | T_effect__Reveal
    | T_effect__RevealChosenNumbers
    | T_effect__RevealFromHand
    | T_effect__RevealHand
    | T_effect__RevealTop
    | T_effect__RevealUntil
    | T_effect__ReverseTurnOrder
    | T_effect__RingTemptsYou
    | T_effect__RollDie
    | T_effect__RollToVisitAttractions
    | T_effect__RuntimeHandled
    | T_effect__Sacrifice
    | T_effect__Scry
    | T_effect__SearchLibrary
    | T_effect__SearchOutsideGame
    | T_effect__Seek
    | T_effect__SeparateIntoPiles
    | T_effect__SetClassLevel
    | T_effect__SetDayNight
    | T_effect__SetLifeTotal
    | T_effect__SetRoomDoorLock
    | T_effect__SetSchemeInMotion
    | T_effect__SetTapState
    | T_effect__Shuffle
    | T_effect__SkipNextStep
    | T_effect__SkipNextTurn
    | T_effect__SolveCase
    | T_effect__Specialize
    | T_effect__StartYourEngines
    | T_effect__Surveil
    | T_effect__Suspect
    | T_effect__SwapChosenLabels
    | T_effect__SwitchPT
    | T_effect__TakeTheInitiative
    | T_effect__TargetOnly
    | T_effect__TimeTravel
    | T_effect__Token
    | T_effect__Transform
    | T_effect__Tribute
    | T_effect__TurnFaceDown
    | T_effect__TurnFaceUp
    | T_effect__UnattachAll
    | T_effect__Unimplemented
    | T_effect__Unsuspect
    | T_effect__VentureIntoDungeon
    | T_effect__Vote
    | T_effect__WinTheGame
)
