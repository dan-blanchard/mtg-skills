"""GENERATED — DO NOT EDIT BY HAND (ADR-0035, Stage 2).

Codegen'd from ``tests/fixtures/phase_mirror_schema.json`` by
``mtg_utils._card_ir.mirror.codegen`` (run via ``build-card-ir-substrate``).

Part of the generated typed-mirror package (see this directory's
``__init__.py``). This module holds content keys ``Keyword`` .. ``action`` (75
keys).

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
        U_activation_restrictions,
        U_activation_source_filter,
        U_activator,
        U_activator_filter,
        U_alt_cost,
        U_amount,
        U_announced_x,
    )
    from mtg_utils._card_ir.mirror.generated.g05_condition import (
        U_condition,
    )
    from mtg_utils._card_ir.mirror.generated.g06_conditional_enter_wi import (
        S_cost_reduction,
        U_cost,
    )
    from mtg_utils._card_ir.mirror.generated.g07_costs import (
        S_data,
        U_count,
        U_data,
        U_distribute,
    )
    from mtg_utils._card_ir.mirror.generated.g08_duplicate_of import (
        U_dynamic_count,
        U_effect,
    )
    from mtg_utils._card_ir.mirror.generated.g09_else_ability import (
        S_else_ability,
        S_enters_modifications,
        U_filter,
        U_filters,
    )
    from mtg_utils._card_ir.mirror.generated.g10_host import (
        S_modal,
        S_mode_abilities,
    )
    from mtg_utils._card_ir.mirror.generated.g11_modifications import (
        S_multi_target,
        S_pawprint_row,
        U_optional_player,
    )
    from mtg_utils._card_ir.mirror.generated.g12_permission import (
        U_player,
        U_player_scope,
    )
    from mtg_utils._card_ir.mirror.generated.g13_properties import (
        U_properties,
    )
    from mtg_utils._card_ir.mirror.generated.g14_qty import (
        U_qty,
    )
    from mtg_utils._card_ir.mirror.generated.g15_recipient import (
        U_repeat_for,
        U_repeat_until,
    )
    from mtg_utils._card_ir.mirror.generated.g16_segment import (
        S_sub_ability,
        U_source_filter,
        U_spell_filter,
        U_tap_display,
    )
    from mtg_utils._card_ir.mirror.generated.g17_target import (
        S_unless_pay,
        U_target,
        U_target_chooser,
        U_target_constraints,
        U_target_selection_mode,
        U_targets,
        U_timing,
        U_trigger_source_filter,
    )


# --- struct shapes (untagged records, one per content_key) ---


@dataclass(frozen=True)
class S_Keyword(TypedMirrorNode):
    count: int
    options: list[MirrorVariant]


@dataclass(frozen=True)
class S_ManaValue(TypedMirrorNode):
    comparator: str
    value: int


@dataclass(frozen=True)
class S_MaxAttackersEachCombat(TypedMirrorNode):
    defender: str | None
    max: int


@dataclass(frozen=True)
class S_MaxUntapPerType(TypedMirrorNode):
    filter: U_filter
    max: int


@dataclass(frozen=True)
class S_ModifyActivationLimit(TypedMirrorNode):
    keyword: str
    new_limit: int


@dataclass(frozen=True)
class S_ModifyCost(TypedMirrorNode):
    amount: U_amount
    mode: str
    spell_filter: U_spell_filter | None
    dynamic_count: U_dynamic_count = MISSING
    reach: str = MISSING


@dataclass(frozen=True)
class S_MustBeBlockedByAll(TypedMirrorNode):
    pass


@dataclass(frozen=True)
class S_NumberRange(TypedMirrorNode):
    max: int
    min: int
    distinctness: str = MISSING


@dataclass(frozen=True)
class S_Opponent(TypedMirrorNode):
    distinctness: str
    restriction: None


@dataclass(frozen=True)
class S_PerTurnCastLimit(TypedMirrorNode):
    max: int
    spell_filter: U_spell_filter | None
    who: str


@dataclass(frozen=True)
class S_PerTurnDrawLimit(TypedMirrorNode):
    max: int
    who: str


@dataclass(frozen=True)
class S_PlayerAction(TypedMirrorNode):
    action: str
    player: U_player


@dataclass(frozen=True)
class S_PlayerOrPermanentsControlledBy(TypedMirrorNode):
    permanent_type: str | None
    player: U_player
    source_scope: str = MISSING


@dataclass(frozen=True)
class S_Prototype(TypedMirrorNode):
    cost: U_cost
    power: int
    toughness: int


@dataclass(frozen=True)
class S_ReduceAbilityCost(TypedMirrorNode):
    amount: int
    exemption: str
    keyword: str
    mode: str
    activator: U_activator = MISSING
    dynamic_count: U_dynamic_count = MISSING
    frequency: str = MISSING
    minimum_mana: int = MISSING
    targets: U_targets = MISSING


@dataclass(frozen=True)
class S_ReduceActionCost(TypedMirrorNode):
    action: str
    amount: int
    mode: str


@dataclass(frozen=True)
class S_Reinforce(TypedMirrorNode):
    cost: U_cost
    count: int


@dataclass(frozen=True)
class S_RestrictLibrarySearchToTop(TypedMirrorNode):
    count: int
    who: str


@dataclass(frozen=True)
class S_ReturnTo(TypedMirrorNode):
    destination: str
    timing: U_timing


@dataclass(frozen=True)
class S_SpellFromZone(TypedMirrorNode):
    polarity: str
    zone: str


@dataclass(frozen=True)
class S_SpellMatchingCostCriteria(TypedMirrorNode):
    criteria: list[MirrorVariant]
    spell_type: str


@dataclass(frozen=True)
class S_SpellTypeOrAbilityActivation(TypedMirrorNode):
    ability: str
    spell_type: str


@dataclass(frozen=True)
class S_SpellWithColorCount(TypedMirrorNode):
    comparator: str
    count: int


@dataclass(frozen=True)
class S_SpellWithKeywordKindFromZone(TypedMirrorNode):
    kind: str
    zone: str


@dataclass(frozen=True)
class S_SpellWithManaValue(TypedMirrorNode):
    comparator: str
    value: int


@dataclass(frozen=True)
class S_SpendManaAsAnyColor(TypedMirrorNode):
    activation_source_filter: U_activation_source_filter = MISSING
    concession: str = MISSING
    input_type: str = MISSING
    spell_filter: U_spell_filter = MISSING


@dataclass(frozen=True)
class S_Splice(TypedMirrorNode):
    cost: U_cost
    subtype: str


@dataclass(frozen=True)
class S_StepEndUnspentMana(TypedMirrorNode):
    action: str | MirrorVariant
    filter: str | None


@dataclass(frozen=True)
class S_SuppressTriggers(TypedMirrorNode):
    events: list[object]
    source_filter: U_source_filter
    trigger_source_filter: U_trigger_source_filter | None


@dataclass(frozen=True)
class S_Suspend(TypedMirrorNode):
    cost: U_cost
    count: U_count


@dataclass(frozen=True)
class S_TopOfLibraryCastPermission(TypedMirrorNode):
    alt_cost: U_alt_cost | None
    frequency: str
    library: str
    play_mode: str
    enters_modifications: S_enters_modifications = MISSING
    mana_spend_permission: str = MISSING


@dataclass(frozen=True)
class S_TriggerOnSpend(TypedMirrorNode):
    ability: S_ability
    filter: U_filter


@dataclass(frozen=True)
class S_Typecycling(TypedMirrorNode):
    cost: U_cost
    subtype: str


@dataclass(frozen=True)
class S_UntilControllersNextTurn(TypedMirrorNode):
    after: str
    ends: str


@dataclass(frozen=True)
class S_UntilEndOfAddedCombat(TypedMirrorNode):
    pass


@dataclass(frozen=True)
class S_UntilEndOfGrantedTurn(TypedMirrorNode):
    pass


@dataclass(frozen=True)
class S_UntilNextStepOf(TypedMirrorNode):
    player: U_player
    step: str


@dataclass(frozen=True)
class S_abilities(TypedMirrorNode):
    condition: U_condition | None
    cost: U_cost | None
    description: str | None
    duration: str | MirrorVariant | None
    effect: U_effect
    forward_result: bool
    kind: str
    optional: bool
    optional_targeting: bool
    sub_ability: S_sub_ability | None
    target_prompt: None
    ability_tag: U_ability_tag = MISSING
    activation_mana_payment_restriction: str = MISSING
    activation_restrictions: list[U_activation_restrictions] = MISSING
    activation_zone: str = MISSING
    activator_filter: U_activator_filter = MISSING
    announced_x: U_announced_x = MISSING
    cant_be_copied: bool = MISSING
    consumes_source: bool = MISSING
    cost_reduction: S_cost_reduction = MISSING
    declares_chosen_group: int = MISSING
    declares_return_result: MirrorVariant = MISSING
    distribute: U_distribute = MISSING
    else_ability: S_else_ability = MISSING
    entry_onset: str = MISSING
    face_down_in_exile: bool = MISSING
    is_mana_ability: bool = MISSING
    linked_exile_role: MirrorVariant = MISSING
    min_x_value: int = MISSING
    modal: S_modal = MISSING
    mode_abilities: list[S_mode_abilities] = MISSING
    multi_target: S_multi_target = MISSING
    optional_for: str = MISSING
    optional_player: U_optional_player = MISSING
    pawprint_row: S_pawprint_row = MISSING
    player_scope: U_player_scope = MISSING
    repeat_for: U_repeat_for = MISSING
    repeat_timing: str = MISSING
    repeat_until: U_repeat_until = MISSING
    starting_with: str = MISSING
    sub_link: str = MISSING
    target_choice_timing: str = MISSING
    target_chooser: U_target_chooser = MISSING
    target_constraints: list[U_target_constraints] = MISSING
    target_selection_mode: U_target_selection_mode = MISSING
    unless_pay: S_unless_pay = MISSING


@dataclass(frozen=True)
class S_ability(TypedMirrorNode):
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


# --- tagged shapes (discriminated enum nodes) ---


@dataclass(frozen=True)
class T_KeywordAbilityActivated__Boast(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Boast"


@dataclass(frozen=True)
class T_KeywordAbilityActivated__Exhaust(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Exhaust"


@dataclass(frozen=True)
class T_KeywordAbilityActivated__Outlast(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Outlast"


@dataclass(frozen=True)
class T_KeywordAbilityActivated__PowerUp(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PowerUp"


@dataclass(frozen=True)
class T_Kicker__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_LevelUp__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Madness__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Mayhem__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Mayhem__SelfManaCost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfManaCost"


@dataclass(frozen=True)
class T_Megamorph__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Miracle__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Miracle__SelfManaCostReduced(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfManaCostReduced"
    reduction: int


@dataclass(frozen=True)
class T_Mobilize__Fixed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Fixed"
    value: int


@dataclass(frozen=True)
class T_Mobilize__Ref(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Ref"
    qty: U_qty


@dataclass(frozen=True)
class T_MoreThanMeetsTheEye__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Morph__Mana(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Mana"
    data: U_data


@dataclass(frozen=True)
class T_Morph__NonMana(TypedMirrorNode):
    _tag: ClassVar[str | None] = "NonMana"
    data: U_data


@dataclass(frozen=True)
class T_Mutate__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Ninjutsu__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Offspring__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Outlast__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Overload__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Partner__CharacterSelect(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CharacterSelect"


@dataclass(frozen=True)
class T_Partner__ChooseABackground(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChooseABackground"


@dataclass(frozen=True)
class T_Partner__DoctorsCompanion(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DoctorsCompanion"


@dataclass(frozen=True)
class T_Partner__FriendsForever(TypedMirrorNode):
    _tag: ClassVar[str | None] = "FriendsForever"


@dataclass(frozen=True)
class T_Partner__Generic(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Generic"


@dataclass(frozen=True)
class T_Partner__With(TypedMirrorNode):
    _tag: ClassVar[str | None] = "With"
    data: str


@dataclass(frozen=True)
class T_Plot__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Prowl__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Quality__Any(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Any"


@dataclass(frozen=True)
class T_Quality__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_Quality__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_Reconfigure__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Recover__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Replicate__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Replicate__PayEnergy(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayEnergy"
    amount: int


@dataclass(frozen=True)
class T_Replicate__SelfManaCost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfManaCost"


@dataclass(frozen=True)
class T_Replicate__TapOne(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TapOne"
    filter: U_filter
    tap_display: U_tap_display


@dataclass(frozen=True)
class T_Scavenge__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Scavenge__SelfManaCost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SelfManaCost"


@dataclass(frozen=True)
class T_Sneak__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Specialize__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Spectacle__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Squad__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Surge__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Transfigure__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Transmute__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Unearth__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Ward__Blight(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Blight"
    data: int


@dataclass(frozen=True)
class T_Ward__Compound(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Compound"
    data: list[U_data | S_data | MirrorVariant]


@dataclass(frozen=True)
class T_Ward__Discard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Discard"
    data: S_data


@dataclass(frozen=True)
class T_Ward__GetPlayerCounters(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GetPlayerCounters"
    data: S_data


@dataclass(frozen=True)
class T_Ward__Mana(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Mana"
    data: U_data


@dataclass(frozen=True)
class T_Ward__NonMana(TypedMirrorNode):
    _tag: ClassVar[str | None] = "NonMana"
    data: U_data


@dataclass(frozen=True)
class T_Ward__PayLife(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayLife"
    data: int


@dataclass(frozen=True)
class T_Ward__PayLifeEqualToPower(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayLifeEqualToPower"


@dataclass(frozen=True)
class T_Ward__Sacrifice(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Sacrifice"
    data: S_data


@dataclass(frozen=True)
class T_Ward__Waterbend(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Waterbend"
    data: U_data


@dataclass(frozen=True)
class T_Warp__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_Warp__NonMana(TypedMirrorNode):
    _tag: ClassVar[str | None] = "NonMana"
    data: U_data


@dataclass(frozen=True)
class T_WebSlinging__Cost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cost"
    generic: int
    shards: list[object]


@dataclass(frozen=True)
class T_ability_tag__Augment(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Augment"


@dataclass(frozen=True)
class T_ability_tag__Backup(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Backup"


@dataclass(frozen=True)
class T_ability_tag__Boast(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Boast"


@dataclass(frozen=True)
class T_ability_tag__Cycling(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Cycling"


@dataclass(frozen=True)
class T_ability_tag__Equip(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Equip"


@dataclass(frozen=True)
class T_ability_tag__Evolve(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Evolve"


@dataclass(frozen=True)
class T_ability_tag__Exhaust(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Exhaust"


@dataclass(frozen=True)
class T_ability_tag__Modular(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Modular"


@dataclass(frozen=True)
class T_ability_tag__Outlast(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Outlast"


@dataclass(frozen=True)
class T_ability_tag__PowerUp(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PowerUp"


@dataclass(frozen=True)
class T_action__exile_from_pool(TypedMirrorNode):
    _tag: ClassVar[str | None] = "exile_from_pool"
    up_to: bool
    zone: str


@dataclass(frozen=True)
class T_action__put_counter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "put_counter"
    count: U_count
    counter_type: str
    target: U_target


# --- discriminated-union aliases (one per tagged content_key) ---

type U_KeywordAbilityActivated = (
    T_KeywordAbilityActivated__Boast
    | T_KeywordAbilityActivated__Exhaust
    | T_KeywordAbilityActivated__Outlast
    | T_KeywordAbilityActivated__PowerUp
)
type U_Kicker = T_Kicker__Cost
type U_LevelUp = T_LevelUp__Cost
type U_Madness = T_Madness__Cost
type U_Mayhem = T_Mayhem__Cost | T_Mayhem__SelfManaCost
type U_Megamorph = T_Megamorph__Cost
type U_Miracle = T_Miracle__Cost | T_Miracle__SelfManaCostReduced
type U_Mobilize = T_Mobilize__Fixed | T_Mobilize__Ref
type U_MoreThanMeetsTheEye = T_MoreThanMeetsTheEye__Cost
type U_Morph = T_Morph__Mana | T_Morph__NonMana
type U_Mutate = T_Mutate__Cost
type U_Ninjutsu = T_Ninjutsu__Cost
type U_Offspring = T_Offspring__Cost
type U_Outlast = T_Outlast__Cost
type U_Overload = T_Overload__Cost
type U_Partner = (
    T_Partner__CharacterSelect
    | T_Partner__ChooseABackground
    | T_Partner__DoctorsCompanion
    | T_Partner__FriendsForever
    | T_Partner__Generic
    | T_Partner__With
)
type U_Plot = T_Plot__Cost
type U_Prowl = T_Prowl__Cost
type U_Quality = T_Quality__Any | T_Quality__Or | T_Quality__Typed
type U_Reconfigure = T_Reconfigure__Cost
type U_Recover = T_Recover__Cost
type U_Replicate = (
    T_Replicate__Cost
    | T_Replicate__PayEnergy
    | T_Replicate__SelfManaCost
    | T_Replicate__TapOne
)
type U_Scavenge = T_Scavenge__Cost | T_Scavenge__SelfManaCost
type U_Sneak = T_Sneak__Cost
type U_Specialize = T_Specialize__Cost
type U_Spectacle = T_Spectacle__Cost
type U_Squad = T_Squad__Cost
type U_Surge = T_Surge__Cost
type U_Transfigure = T_Transfigure__Cost
type U_Transmute = T_Transmute__Cost
type U_Unearth = T_Unearth__Cost
type U_Ward = (
    T_Ward__Blight
    | T_Ward__Compound
    | T_Ward__Discard
    | T_Ward__GetPlayerCounters
    | T_Ward__Mana
    | T_Ward__NonMana
    | T_Ward__PayLife
    | T_Ward__PayLifeEqualToPower
    | T_Ward__Sacrifice
    | T_Ward__Waterbend
)
type U_Warp = T_Warp__Cost | T_Warp__NonMana
type U_WebSlinging = T_WebSlinging__Cost
type U_ability_tag = (
    T_ability_tag__Augment
    | T_ability_tag__Backup
    | T_ability_tag__Boast
    | T_ability_tag__Cycling
    | T_ability_tag__Equip
    | T_ability_tag__Evolve
    | T_ability_tag__Exhaust
    | T_ability_tag__Modular
    | T_ability_tag__Outlast
    | T_ability_tag__PowerUp
)
type U_action = T_action__exile_from_pool | T_action__put_counter
