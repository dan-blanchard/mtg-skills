"""GENERATED — DO NOT EDIT BY HAND (ADR-0035, Stage 2).

Codegen'd from ``tests/fixtures/phase_mirror_schema.json`` by
``mtg_utils._card_ir.mirror.codegen`` (run via ``build-card-ir-substrate``).

Part of the generated typed-mirror package (see this directory's
``__init__.py``). This module holds content keys ``attacker`` .. ``colors`` (30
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
    from mtg_utils._card_ir.mirror.generated.g02_keyword import (
        S_abilities,
    )
    from mtg_utils._card_ir.mirror.generated.g03_activation_restricti import (
        U_amount,
    )
    from mtg_utils._card_ir.mirror.generated.g05_condition import (
        U_condition,
    )
    from mtg_utils._card_ir.mirror.generated.g06_conditional_enter_wi import (
        U_cost,
    )
    from mtg_utils._card_ir.mirror.generated.g07_costs import (
        S_data,
        U_costs,
        U_count,
        U_direction,
    )
    from mtg_utils._card_ir.mirror.generated.g08_duplicate_of import (
        U_duplicate_of,
        U_effect,
    )
    from mtg_utils._card_ir.mirror.generated.g09_else_ability import (
        U_filter,
        U_filters,
    )
    from mtg_utils._card_ir.mirror.generated.g10_host import (
        U_iteration_kind_binding,
    )
    from mtg_utils._card_ir.mirror.generated.g11_modifications import (
        U_optional_player,
        U_pace,
    )
    from mtg_utils._card_ir.mirror.generated.g12_permission import (
        U_player,
        U_player_scope,
    )
    from mtg_utils._card_ir.mirror.generated.g13_properties import (
        U_properties,
    )
    from mtg_utils._card_ir.mirror.generated.g14_qty import (
        S_reads_instruction_card_type,
        U_qty,
    )
    from mtg_utils._card_ir.mirror.generated.g15_recipient import (
        S_replacements,
        U_relation,
    )
    from mtg_utils._card_ir.mirror.generated.g16_segment import (
        S_static_abilities,
        S_sub_ability,
    )
    from mtg_utils._card_ir.mirror.generated.g17_target import (
        S_triggers,
        S_value,
        U_target,
        U_value,
    )


# --- struct shapes (untagged records, one per content_key) ---


@dataclass(frozen=True)
class S_blocker_count(TypedMirrorNode):
    blocker: U_blocker
    minimum: int


@dataclass(frozen=True)
class S_bounds(TypedMirrorNode):
    max_casts: int = MISSING
    pool: str = MISSING


@dataclass(frozen=True)
class S_bracket_signals(TypedMirrorNode):
    efficient_tutor: bool
    extra_turn: bool
    game_changer: bool
    mass_land_denial: bool
    permanent_fast_mana: bool


@dataclass(frozen=True)
class S_branches(TypedMirrorNode):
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
    iteration_kind_binding: U_iteration_kind_binding = MISSING
    optional_player: U_optional_player = MISSING
    player_scope: U_player_scope = MISSING
    reads_instruction_card_type: S_reads_instruction_card_type = MISSING
    target_choice_timing: str = MISSING


@dataclass(frozen=True)
class S_card_type(TypedMirrorNode):
    core_types: list[object]
    subtypes: list[object]
    supertypes: list[object]


@dataclass(frozen=True)
class S_cards(TypedMirrorNode):
    count: U_count
    duplicate_of: U_duplicate_of = MISSING
    name: str = MISSING


@dataclass(frozen=True)
class S_cast_cost_modifier(TypedMirrorNode):
    amount: U_amount
    mode: str


@dataclass(frozen=True)
class S_casting_options(TypedMirrorNode):
    kind: str
    condition: U_condition = MISSING
    cost: U_cost = MISSING


@dataclass(frozen=True)
class S_characteristics(TypedMirrorNode):
    colors: list[U_colors]
    core_types: list[object]
    display_name: str
    keywords: list[MirrorVariant]
    power: int | None
    subtypes: list[object]
    supertypes: list[object]
    toughness: int | None


@dataclass(frozen=True)
class S_chosen_pile_effect(TypedMirrorNode):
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
    player_scope: U_player_scope = MISSING


@dataclass(frozen=True)
class S_cleave_variant(TypedMirrorNode):
    abilities: list[S_abilities]
    replacements: list[S_replacements]
    static_abilities: list[S_static_abilities]
    triggers: list[S_triggers]


# --- tagged shapes (discriminated enum nodes) ---


@dataclass(frozen=True)
class T_attacker__EventSource(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EventSource"


@dataclass(frozen=True)
class T_attacker__Source(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Source"


@dataclass(frozen=True)
class T_attacker__Target(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Target"


@dataclass(frozen=True)
class T_attacker_restriction__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_attacker_restriction__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_attr__BattlefieldEntriesThisTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BattlefieldEntriesThisTurn"
    filter: U_filter
    player: U_player


@dataclass(frozen=True)
class T_attr__CardsDrawnThisTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CardsDrawnThisTurn"
    player: U_player


@dataclass(frozen=True)
class T_attr__GraveyardSize(TypedMirrorNode):
    _tag: ClassVar[str | None] = "GraveyardSize"
    player: U_player


@dataclass(frozen=True)
class T_attr__HandSize(TypedMirrorNode):
    _tag: ClassVar[str | None] = "HandSize"
    player: U_player


@dataclass(frozen=True)
class T_attr__LifeLost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LifeLost"
    player: U_player


@dataclass(frozen=True)
class T_attr__LifeTotal(TypedMirrorNode):
    _tag: ClassVar[str | None] = "LifeTotal"
    player: U_player


@dataclass(frozen=True)
class T_attr__PlayerActionsThisTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PlayerActionsThisTurn"
    action: str
    player: U_player


@dataclass(frozen=True)
class T_attr__PlayerChosenNumber(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PlayerChosenNumber"
    player: U_player


@dataclass(frozen=True)
class T_attr__PlayerCounter(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PlayerCounter"
    kind: str
    scope: str


@dataclass(frozen=True)
class T_attr__SpellsCast(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SpellsCast"
    scope: str
    window: str


@dataclass(frozen=True)
class T_attr__ZoneCardCount(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ZoneCardCount"
    card_types: list[MirrorVariant]
    scope: str
    zone: str


@dataclass(frozen=True)
class T_base__Discard(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Discard"
    count: U_count
    filter: None
    random: bool
    self_ref: bool


@dataclass(frozen=True)
class T_base__EffectCost(TypedMirrorNode):
    _tag: ClassVar[str | None] = "EffectCost"
    effect: U_effect


@dataclass(frozen=True)
class T_base__Exile(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Exile"
    count: int
    filter: None
    zone: str


@dataclass(frozen=True)
class T_base__Mana(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Mana"
    cost: U_cost


@dataclass(frozen=True)
class T_base__OneOf(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OneOf"
    costs: list[U_costs]


@dataclass(frozen=True)
class T_base__PayLife(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PayLife"
    amount: U_amount


@dataclass(frozen=True)
class T_base__Sacrifice(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Sacrifice"
    count: int
    target: U_target


@dataclass(frozen=True)
class T_base__SayPhrase(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SayPhrase"
    pace: U_pace
    phrase: str
    repetitions: int


@dataclass(frozen=True)
class T_basis__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_basis__Opponent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Opponent"
    aggregate: str


@dataclass(frozen=True)
class T_blocker__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_blockers__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str | None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_bounds__AtLeast(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AtLeast"
    count: int


@dataclass(frozen=True)
class T_by__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_candidate_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: str
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_cap__OnlyOnceEachTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OnlyOnceEachTurn"


@dataclass(frozen=True)
class T_card_filter__Any(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Any"


@dataclass(frozen=True)
class T_card_filter__None(TypedMirrorNode):
    _tag: ClassVar[str | None] = "None"


@dataclass(frozen=True)
class T_card_filter__Or(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Or"
    filters: list[U_filters]


@dataclass(frozen=True)
class T_card_filter__ParentTarget(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentTarget"


@dataclass(frozen=True)
class T_card_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_cast_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_casting_restrictions__AfterBlockersDeclared(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AfterBlockersDeclared"


@dataclass(frozen=True)
class T_casting_restrictions__AfterCombat(TypedMirrorNode):
    _tag: ClassVar[str | None] = "AfterCombat"


@dataclass(frozen=True)
class T_casting_restrictions__BeforeAttackersDeclared(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BeforeAttackersDeclared"


@dataclass(frozen=True)
class T_casting_restrictions__BeforeBlockersDeclared(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BeforeBlockersDeclared"


@dataclass(frozen=True)
class T_casting_restrictions__BeforeCombatDamage(TypedMirrorNode):
    _tag: ClassVar[str | None] = "BeforeCombatDamage"


@dataclass(frozen=True)
class T_casting_restrictions__CantSpendMana(TypedMirrorNode):
    _tag: ClassVar[str | None] = "CantSpendMana"


@dataclass(frozen=True)
class T_casting_restrictions__DeclareAttackersStep(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DeclareAttackersStep"


@dataclass(frozen=True)
class T_casting_restrictions__DeclareBlockersStep(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DeclareBlockersStep"


@dataclass(frozen=True)
class T_casting_restrictions__DuringCombat(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DuringCombat"


@dataclass(frozen=True)
class T_casting_restrictions__DuringOpponentsTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DuringOpponentsTurn"


@dataclass(frozen=True)
class T_casting_restrictions__DuringOpponentsUpkeep(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DuringOpponentsUpkeep"


@dataclass(frozen=True)
class T_casting_restrictions__DuringYourEndStep(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DuringYourEndStep"


@dataclass(frozen=True)
class T_casting_restrictions__DuringYourTurn(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DuringYourTurn"


@dataclass(frozen=True)
class T_casting_restrictions__MinimumX(TypedMirrorNode):
    _tag: ClassVar[str | None] = "MinimumX"
    data: MirrorVariant


@dataclass(frozen=True)
class T_casting_restrictions__OnlyFromZones(TypedMirrorNode):
    _tag: ClassVar[str | None] = "OnlyFromZones"
    data: S_data


@dataclass(frozen=True)
class T_casting_restrictions__RequiresCondition(TypedMirrorNode):
    _tag: ClassVar[str | None] = "RequiresCondition"
    data: MirrorVariant


@dataclass(frozen=True)
class T_casting_restrictions__SpendOnlyOnX(TypedMirrorNode):
    _tag: ClassVar[str | None] = "SpendOnlyOnX"
    data: MirrorVariant


@dataclass(frozen=True)
class T_choice_count__Ref(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Ref"
    qty: U_qty


@dataclass(frozen=True)
class T_choose_filter__TrackedSet(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TrackedSet"
    id: int


@dataclass(frozen=True)
class T_choose_filter__Typed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Typed"
    controller: None
    properties: list[U_properties]
    type_filters: list[MirrorVariant]


@dataclass(frozen=True)
class T_choose_scope__Any(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Any"


@dataclass(frozen=True)
class T_choose_scope__Chooser(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Chooser"


@dataclass(frozen=True)
class T_choose_scope__Neighbor(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Neighbor"
    direction: U_direction


@dataclass(frozen=True)
class T_chooser__ChosenPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChosenPlayer"
    index: int


@dataclass(frozen=True)
class T_chooser__Controller(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Controller"


@dataclass(frozen=True)
class T_chooser__DefendingPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "DefendingPlayer"


@dataclass(frozen=True)
class T_chooser__Opponent(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Opponent"


@dataclass(frozen=True)
class T_chooser__ParentObjectTargetController(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentObjectTargetController"


@dataclass(frozen=True)
class T_chooser__ParentObjectTargetOwner(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ParentObjectTargetOwner"


@dataclass(frozen=True)
class T_chooser__Player(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Player"


@dataclass(frozen=True)
class T_chooser__PlayerAttribute(TypedMirrorNode):
    _tag: ClassVar[str | None] = "PlayerAttribute"
    attr: U_attr
    comparator: str
    relation: U_relation
    value: U_value


@dataclass(frozen=True)
class T_chooser__Random(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Random"


@dataclass(frozen=True)
class T_chooser__TriggeringPlayer(TypedMirrorNode):
    _tag: ClassVar[str | None] = "TriggeringPlayer"


@dataclass(frozen=True)
class T_color__ManaSymbol(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ManaSymbol"
    color: str


@dataclass(frozen=True)
class T_colors__ChosenColor(TypedMirrorNode):
    _tag: ClassVar[str | None] = "ChosenColor"


@dataclass(frozen=True)
class T_colors__Fixed(TypedMirrorNode):
    _tag: ClassVar[str | None] = "Fixed"
    value: list[U_value | S_value | MirrorVariant]


# --- discriminated-union aliases (one per tagged content_key) ---

type U_attacker = T_attacker__EventSource | T_attacker__Source | T_attacker__Target
type U_attacker_restriction = (
    T_attacker_restriction__ParentTarget | T_attacker_restriction__Typed
)
type U_attr = (
    T_attr__BattlefieldEntriesThisTurn
    | T_attr__CardsDrawnThisTurn
    | T_attr__GraveyardSize
    | T_attr__HandSize
    | T_attr__LifeLost
    | T_attr__LifeTotal
    | T_attr__PlayerActionsThisTurn
    | T_attr__PlayerChosenNumber
    | T_attr__PlayerCounter
    | T_attr__SpellsCast
    | T_attr__ZoneCardCount
)
type U_base = (
    T_base__Discard
    | T_base__EffectCost
    | T_base__Exile
    | T_base__Mana
    | T_base__OneOf
    | T_base__PayLife
    | T_base__Sacrifice
    | T_base__SayPhrase
)
type U_basis = T_basis__Controller | T_basis__Opponent
type U_blocker = T_blocker__Typed
type U_blockers = T_blockers__Typed
type U_bounds = T_bounds__AtLeast
type U_by = T_by__Typed
type U_candidate_filter = T_candidate_filter__Typed
type U_cap = T_cap__OnlyOnceEachTurn
type U_card_filter = (
    T_card_filter__Any
    | T_card_filter__None
    | T_card_filter__Or
    | T_card_filter__ParentTarget
    | T_card_filter__Typed
)
type U_cast_filter = T_cast_filter__Typed
type U_casting_restrictions = (
    T_casting_restrictions__AfterBlockersDeclared
    | T_casting_restrictions__AfterCombat
    | T_casting_restrictions__BeforeAttackersDeclared
    | T_casting_restrictions__BeforeBlockersDeclared
    | T_casting_restrictions__BeforeCombatDamage
    | T_casting_restrictions__CantSpendMana
    | T_casting_restrictions__DeclareAttackersStep
    | T_casting_restrictions__DeclareBlockersStep
    | T_casting_restrictions__DuringCombat
    | T_casting_restrictions__DuringOpponentsTurn
    | T_casting_restrictions__DuringOpponentsUpkeep
    | T_casting_restrictions__DuringYourEndStep
    | T_casting_restrictions__DuringYourTurn
    | T_casting_restrictions__MinimumX
    | T_casting_restrictions__OnlyFromZones
    | T_casting_restrictions__RequiresCondition
    | T_casting_restrictions__SpendOnlyOnX
)
type U_choice_count = T_choice_count__Ref
type U_choose_filter = T_choose_filter__TrackedSet | T_choose_filter__Typed
type U_choose_scope = (
    T_choose_scope__Any | T_choose_scope__Chooser | T_choose_scope__Neighbor
)
type U_chooser = (
    T_chooser__ChosenPlayer
    | T_chooser__Controller
    | T_chooser__DefendingPlayer
    | T_chooser__Opponent
    | T_chooser__ParentObjectTargetController
    | T_chooser__ParentObjectTargetOwner
    | T_chooser__Player
    | T_chooser__PlayerAttribute
    | T_chooser__Random
    | T_chooser__TriggeringPlayer
)
type U_color = T_color__ManaSymbol
type U_colors = T_colors__ChosenColor | T_colors__Fixed
