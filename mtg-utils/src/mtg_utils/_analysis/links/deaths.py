"""The "a creature dies" family: links and waits read off a card's trees.

CR 700.4: "The term dies means 'is put into a graveyard from the battlefield.'"

* :func:`death_links` — every way a card's own text can put a creature into a
  graveyard from the battlefield, each a :class:`DeathLink` with the facts that
  make it strong or weak: the route and its rule, certain or needing a big
  enough number, whose creature, one or all, cost or effect, how it is
  delivered, whether it repeats.
* :func:`death_waits` — every trigger of the card that waits for a creature
  dying (or being sacrificed), a :class:`DeathWait` with whose creature it
  watches.
* :func:`feeds` — whether a link can make the creature a wait watches die.

A link's condition, decider, resolving-cost, random-mode and activation-cost
facts are read off the terms record (``links.terms``) at the key of the
instruction it is built from, with every place removal's reading departs from
the record a named row of ``links.legacy.DEATH`` (and, for the use facts the
card-draw and mana links share, ``legacy.USES``): terms slice 4, ADR-0070's
amendment "a ruling reaches its reason, and the terms of an instruction".

Nothing here rules a card in or out. The rows are rules steps and phase
vocabulary, each checked against ``rules-lookup``; no row names a card.
:data:`EFFECT_ROUTES`, :data:`UNREAD_DEATH_EFFECTS` and :data:`NO_DEATH_EFFECTS`
partition phase's closed ``Effect`` enum, and :data:`LEAVE_ROUTES`,
:data:`UNREAD_LEAVE_EFFECTS` and :data:`NO_LEAVE_EFFECTS` partition the last of
those (the roster gates in ``test_links_deaths``).
"""

from __future__ import annotations

import functools
import itertools
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, NamedTuple, get_args

from mtg_utils._analysis._subtypes import LAND_SUBTYPES, subtype_card_type
from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.lanes._shared import sacrificing_side
from mtg_utils._analysis.links import (
    aimed,
    at_once,
    energy,
    five_colours,
    gates,
    how_often,
    land_uses,
    legacy,
    terms,
)
from mtg_utils._analysis.links.choices import Option, option_of
from mtg_utils._analysis.links.having import GAINED
from mtg_utils._analysis.links.how_many import BASIC_TYPES, DEVOURED_KIND
from mtg_utils._analysis.links.how_often import ENTERS_OR_ATTACKS
from mtg_utils._analysis.links.outcomes import Branch, GroupKey, other_arm

# The count-once whitelist's cost reads and supplies live in ``links.supplies``
# (shared with the terms record); the names this module and its readers use
# are kept here.
from mtg_utils._analysis.links.supplies import (
    OPEN_COUNTS,
    SUPPLIES,  # noqa: F401
    LoyaltyCost,
    Refill,
    Uses,
    add_spends,
    cost_word,
    exiles_your_creature,
    fewer_uses,
    loyalty_is_x,
    tapped_beside,
)
from mtg_utils._analysis.links.supplies import (
    UNBOUNDED_COUNT as _UNBOUNDED_COUNT,
)
from mtg_utils._analysis.links.supplies import cost_count as _cost_count
from mtg_utils._analysis.links.supplies import (
    counted_counter_uses as _counted_counter_uses,
)
from mtg_utils._analysis.links.supplies import loyalty_cost as _loyalty_cost
from mtg_utils._card_ir.crosswalk.boosts import named_object, object_recipient
from mtg_utils._card_ir.crosswalk.core import (
    iter_typed_nodes,
    trigger_def_unit,
    walk_effect_chain,
)
from mtg_utils._card_ir.crosswalk.reads import (
    ATTACHED_OBJECT_PREDICATES,
    COLOR_WORDS,
    EACH_PLAYER_SCOPES,
    GIVER_CHOSEN,
    GIVER_EACH,
    GIVER_OPPONENTS,
    MISSING,
    RETURNS_LEAVES,
    UNDER_OPPONENT,
    UNDER_OWNER,
    UNDER_YOU,
    LoggedObject,
    ObjectFacts,
    acts_on_a_group,
    affected_tag,
    aggregate_filter,
    amount_factor,
    animates,
    attack_trigger_side,
    blink_return,
    cast_held,
    cast_trigger_breadth,
    cast_with_keyword_amount,
    cast_with_keyword_name,
    chapter_number,
    chosen_by_a_scoped_player,
    chosen_filter,
    chosen_into_the_set,
    chosen_per_opponent,
    combat_with_one_object,
    control_of_its_target,
    corrected_scope,
    cost_mana_value,
    counter_kind_any,
    damage_target_names_a_player,
    delayed_object_check,
    delayed_trigger_conditions,
    edict_giver,
    effect_conditional,
    effect_filter,
    effect_owner_player_scope,
    effect_owner_reads_chosen_group,
    effect_owner_targets_per_opponent,
    effect_scope_deed,
    effect_takes_any_number,
    effect_target_constraints,
    effect_target_count,
    effect_targets_deeds,
    effect_targets_object,
    effect_targets_optional,
    effect_trigger_def,
    effect_wrapper_field,
    every_one_chosen,
    exiles_until_host_leaves,
    exiles_what_it_hits_instead,
    filter_admits,
    filter_can_name_creature,
    filter_controller,
    filter_controller_side,
    filter_core_types,
    filter_named_zones,
    filter_names_creatures,
    filter_predicates,
    filter_subtypes,
    filter_takes_in_card,
    final_chapter,
    fixed_count,
    given_as_offered,
    has_fixed_count,
    has_structural_legend_rule_off,
    in_combat_with_the_source,
    is_made_tokens_end,
    is_self_enters_trigger,
    is_self_leaves_trigger,
    is_ultimate,
    is_zone_fact,
    iter_cost_leaves,
    iter_static_defs,
    its_own_event,
    just_chosen,
    kept_by_each_player,
    kept_by_its_controller,
    lent_for_a_turn,
    library_place,
    life_gained_by,
    linked_return,
    list_field,
    looped_population,
    made_creature_types,
    memo_on,
    moved_by_each_scoped_player,
    moves_it_either_way,
    names_attached_object,
    names_no_watched_object,
    names_tokens_it_made,
    negative_pt_field,
    of_different_controllers,
    once_with_its_removal,
    opponent_chose_before,
    opponents_carry_out,
    or_arms,
    partner_kind,
    picked_by_an_opponent,
    picked_on_resolution,
    plain_creatures,
    player_scope_tag,
    pt_mod_signs,
    random_mode_count,
    recipient_check,
    removes_its_card,
    replacement_event_tag,
    return_control,
    return_timing,
    root_target_filter,
    sacrifices_every_match,
    set_off_by_its_cast,
    static_affected,
    static_mode_field,
    static_mode_tag,
    step_player,
    sweep_rider,
    tag_of,
    target_check,
    targets_a_player,
    targets_the_card,
    total_power_kept,
    trigger_def_event,
    trigger_watched,
    trigger_zone_changes,
    triggering_player_side,
    triggers_once_an_object,
    unit_repeats,
    works_only_from_graveyard,
    x_paid_needed,
)
from mtg_utils._card_ir.mirror.runtime import MirrorVariant, TypedMirrorNode
from mtg_utils._card_ir.paid_costs import (
    FROM_THE_YARD,
    split_id,
    turns_from_the_yard,
)
from mtg_utils._card_ir.recovery import (
    TARGET_OBJECT,
    TARGETED,
    YOUR_TARGET,
)
from mtg_utils._card_ir.trees import phase_face_names, phase_records_for, trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptNode, ConceptTree
    from mtg_utils._card_ir.crosswalk.reads import GrantedTrigger

#: The route of an Aura that leaves a creature no creature (no permanent leaves).
RETYPE = "retype"

#: route -> (rule, certain). Every route ends in CR 700.4 ("dies" means "is put
#: into a graveyard from the battlefield"). A route is certain when the
#: instruction itself moves the creature there, and uncertain when a
#: state-based action does it only if a number is big enough.
ROUTES: dict[str, tuple[str, bool]] = {
    # 701.8a: "To destroy a permanent, move it from the battlefield to its
    # owner's graveyard."
    "destroy": ("CR 701.8a + 700.4", True),
    # 701.21a: "To sacrifice a permanent, its controller moves it from the
    # battlefield directly to its owner's graveyard."
    "sacrifice": ("CR 701.21a + 700.4", True),
    # A move from the battlefield to a graveyard is the definition itself.
    "move": ("CR 700.4", True),
    # 704.5g: a creature with damage marked on it at least equal to its
    # toughness "has been dealt lethal damage and is destroyed".
    "damage": ("CR 704.5g + 701.8a + 700.4", False),
    # 701.14a: "Each of those creatures deals damage equal to its power to the
    # other creature."
    "fight": ("CR 701.14a + 704.5g + 700.4", False),
    # 704.5f: "If a creature has toughness 0 or less, it's put into its
    # owner's graveyard."
    "shrink": ("CR 704.5f + 700.4", False),
    # 704.5j, the legend rule: "If two or more legendary permanents with the
    # same name are controlled by the same player, that player chooses one of
    # them, and the rest are put into their owners' graveyards." Only when the
    # copy is of a legendary creature that player controls.
    "legend": ("CR 704.5j + 700.4", False),
    # Damage to a permanent that is no creature removes counters, and a
    # state-based action puts the permanent with none left into its owner's
    # graveyard. Read only by the wider walk (:func:`leave_links`).
    # 120.3c: "Damage dealt to a planeswalker causes that many loyalty counters
    # to be removed from that planeswalker." 704.5i: "If a planeswalker has
    # loyalty 0, it's put into its owner's graveyard."
    "loyalty": ("CR 120.3c + 704.5i + 700.4", False),
    # 120.3h: "Damage dealt to a battle causes that many defense counters to be
    # removed from that battle." 704.5v: "If a battle has defense 0 and it
    # isn't the source of an ability that has triggered but not yet left the
    # stack, it's put into its owner's graveyard."
    "defense": ("CR 120.3h + 704.5v + 700.4", False),
    # An Aura that sets its creature's card types to others: 205.1a: "the new card
    # type(s) replaces any existing card types". No zone change and no death, but the
    # creature is gone from the board.
    RETYPE: ("CR 205.1a", True),
}

#: The routes indestructible does not stop. 702.12b: "A permanent with
#: indestructible can't be destroyed. Such permanents aren't destroyed by lethal
#: damage, and they ignore the state-based action that checks for lethal damage."
#: 701.8b: a permanent "put into its owner's graveyard for any other reason ...
#: hasn't been 'destroyed'" — a sacrifice (701.21a: "Sacrificing a permanent
#: doesn't destroy it"), a direct move, toughness 0 (704.5f) and the legend rule
#: (704.5j) all still put it there, and so do loyalty 0 (704.5i) and defense 0
#: (704.5v). A fight is damage.
PAST_INDESTRUCTIBLE: frozenset[str] = frozenset(
    {"sacrifice", "move", "shrink", "legend", "loyalty", "defense", RETYPE}
)

#: The routes that only ever kill a creature: lethal damage and toughness 0
#: are state-based actions on creatures (CR 704.5g, 704.5f), and only
#: creatures fight (CR 701.14a).
_CREATURE_ROUTES: frozenset[str] = frozenset({"damage", "fight", "shrink"})

#: The routes on which "those" are the objects the instruction just before chose. Not
#: a destroy: there the same set may be "the rest" of them (Divine Reckoning).
_ACTS_ON_THE_CHOSEN: frozenset[str] = frozenset({"move", "damage"})

#: The permanent types besides a creature that damage can be dealt to, and the
#: route by which enough of it puts one into a graveyard.
DAMAGE_ROUTES: dict[str, str] = {"Planeswalker": "loyalty", "Battle": "defense"}

#: A damage target phase names with a tag of its own, and the noncreature
#: permanents it can be. CR 115.4: "any target" "may be creatures, players,
#: planeswalkers, or battles."
_DAMAGE_TARGET_TAGS: dict[str, tuple[str, ...]] = {
    "Any": ("Planeswalker", "Battle"),
    "AttackedPlayerOrPlaneswalker": ("Planeswalker",),
}

#: Whose the permanent a damage target tag names is, where the tag says: the
#: planeswalker a creature attacks is the defending player's (CR 506.2: "that
#: player, planeswalkers they control, and battles they protect may be
#: attacked" — Hellrider).
_DAMAGE_TARGET_SIDES: dict[str, str] = {"AttackedPlayerOrPlaneswalker": "theirs"}

#: phase effect tag -> (route, reach). The reach is the tag's own; an effect
#: phase types as one object but the recovery stage marks as a population
#: (``reads.acts_on_a_group``) reaches all.
EFFECT_ROUTES: dict[str, tuple[str, str]] = {
    "Destroy": ("destroy", "one"),
    "DestroyAll": ("destroy", "all"),
    "Sacrifice": ("sacrifice", "one"),
    "ChooseAndSacrificeRest": ("sacrifice", "all"),
    "DealDamage": ("damage", "one"),
    "DamageAll": ("damage", "all"),
    "EachSourceDealsDamage": ("damage", "all"),
    "EachDealsDamageEqualToPower": ("damage", "all"),
    "Fight": ("fight", "one"),
    "Pump": ("shrink", "one"),
    "PumpAll": ("shrink", "all"),
    "PutCounter": ("shrink", "one"),
    "PutCounterAll": ("shrink", "all"),
    # 613.4d: switching power and toughness makes a creature's toughness its
    # power, so one with power 0 has toughness 0.
    "SwitchPT": ("shrink", "one"),
    "ChangeZone": ("move", "one"),
    "ChangeZoneAll": ("move", "all"),
    # A copy of a legendary creature you control (:func:`_legend_link`).
    "BecomeCopy": ("legend", "one"),
    "CopyTokenOf": ("legend", "one"),
}

#: The effects that move a permanent off the battlefield without killing it,
#: read only by the wider "a permanent leaves the battlefield" walk
#: (:func:`leave_links`): a return to its owner's hand (CR 701.x has no
#: "bounce"; the move is the instruction itself), or a tuck into its owner's
#: library ("put target creature on top of its owner's library"). tag ->
#: (route, reach).
LEAVE_ROUTES: dict[str, tuple[str, str]] = {
    "Bounce": ("move", "one"),
    "BounceAll": ("move", "all"),
    "PutAtLibraryPosition": ("move", "one"),
    "PutOnTopOrBottom": ("move", "one"),
}

#: Where each of those puts the permanent when the node names no destination.
_LEAVE_DESTINATIONS: dict[str, str] = {
    "Bounce": "Hand",
    "BounceAll": "Hand",
    "PutAtLibraryPosition": "Library",
    "PutOnTopOrBottom": "Library",
}

#: The core types a permanent can have (CR 110.4), plus the filter word for any.
PERMANENT_TYPES: tuple[str, ...] = (
    "Creature",
    "Artifact",
    "Enchantment",
    "Planeswalker",
    "Land",
    "Battle",
    "Permanent",
)

#: Where a permanent that leaves the battlefield can go, as phase spells it.
_OFF_BATTLEFIELD: frozenset[str] = frozenset({"Graveyard", "Exile", "Hand", "Library"})

#: The default holder of an ability: the card itself (:func:`_link`).
_THE_CARD: object = object()

#: An "it": a target that names what an earlier instruction did.
_IT: frozenset[str] = frozenset({"ParentTarget", "ParentTargetSlot"})

#: The effects that hand out abilities (:func:`_conferred_links`).
_CONFERRING: frozenset[str] = frozenset({"GenericEffect", "Token", "CopyTokenOf"})

#: The targets that can name the object that set a trigger off: phase's own
#: tags for it (``TriggeringSource``; ``EventTarget``, the object an event
#: happened to — "Whenever this creature deals combat damage to a creature,
#: destroy that creature": Ohran Viper), and an "it" the chain gives no object
#: (``boosts.named_object``).
_EVENT_OBJECTS: frozenset[str] = _IT | {"TriggeringSource", "EventTarget"}

#: The object an Equipment is attached to: a creature (CR 301.5: "It can't
#: legally be attached to anything that isn't a creature").
_A_CREATURE: object = object()

#: The targets that name objects the ability itself made or brought onto the
#: battlefield (:class:`_Made`): the token it just created (``LastCreated`` —
#: Kiki-Jiki, Mirror Breaker), "those tokens" (``TrackedSet`` — Thatcher
#: Revolt), and an "it" (Animate Dead's "that creature's controller
#: sacrifices it").
_MADE_REFERENCES: frozenset[str] = _IT | {"LastCreated", "TrackedSet"}

#: A target that is a filter of its own, not a reference to another object.
_FILTERS: frozenset[str] = frozenset({"Typed", "Or", "And"})

#: The holder of an ability a soulbond card grants while paired: the card
#: and the creature it is paired with (phase's ``SourceOrPaired``).
_SOULBOND_PAIR = "SourceOrPaired"

#: A move's target that points back at something moved earlier: the return
#: half of a blink, not a new instruction.
_BACK_REFERENCES: frozenset[str] = frozenset(
    {
        "TrackedSet",
        "ParentTarget",
        "ParentTargetSlot",
        "ExiledBySource",
        "TriggeringSource",
        "EventTarget",
    }
)

#: phase effect tags that can make a creature die but that no route above reads,
#: each with how. Gaps, not verdicts: a row moves to :data:`EFFECT_ROUTES` once a
#: read for it lands. ``test_links_deaths``'s roster gate keeps these, the routes
#: and :data:`NO_DEATH_EFFECTS` a partition of phase's ``Effect`` enum.
UNREAD_DEATH_EFFECTS: dict[str, str] = {
    # Damage steps phase's engine runs (no card emits them at the pin).
    "ApplyPostReplacementDamage": "damage dealt after replacement (CR 704.5g)",
    "ResumeDamageBatch": "a resumed batch of damage (CR 704.5g)",
    # Toughness lowered by counters (CR 704.5f; CR 122.1: a counter modifies
    # its object's characteristics).
    "RemoveCounter": "removing +1/+1 counters lowers toughness",
    "Proliferate": "another -1/-1 counter (CR 701.34a)",
    "ProliferateTarget": "another -1/-1 counter of a kind already there",
    "MultiplyCounter": "doubling -1/-1 counters",
    "Double": "doubling each kind of counter (Deepglow Skate)",
    "ChooseCounterAdjustment": "removing a chosen counter (Clockspinning)",
    "MoveCounters": "moving +1/+1 counters off, or -1/-1 counters on",
    "PutChosenCounter": "a chosen kind of counter, -1/-1 among them",
    "ReproduceEventCounters": "the same kind of counters, -1/-1 among them",
    "BlightEffect": "-1/-1 counters on a creature you control (CR 701.68a)",
    # Toughness set or switched.
    "ExchangeLifeWithStat": "toughness set to a life total (CR 701.12g)",
    # Containers whose contents this read doesn't open.
    # Its -N/-N and the abilities it grants are read (:func:`_conferred_links`).
    "GenericEffect": "a conferred toughness set to a number",
    "ApplyPerpetual": "a perpetual -N/-N (on the battlefield, read as its Pump view)",
    "CreateEmblem": "an emblem's abilities (a known gap)",
    "CreateBoon": "a boon's one-time trigger",
    "PayCost": "a cost paid on resolution: sacrifice a creature (Crypt Lurker)",
    # A copy of a legendary creature you control (CR 704.5j) by a shape
    # :func:`_legend_link` does not read.
    "CreateTokenCopyFromPool": "a token copy of a card from a pool: the legend rule",
    # A sacrifice the keyword's own rule makes.
    # phase's engine runs these two; the read takes them off the keyword
    # (KEYWORD_SACRIFICES), so the effect tags stay unread.
    "Encore": "the token copies are sacrificed at the next end step (CR 702.141a)",
    "Exploit": "you may sacrifice a creature (CR 702.110a)",
    # A clause phase left unparsed; RECOVERED_ROUTES reads the ones recovered.
    "Unimplemented": "an unparsed clause (a known gap)",
    # 704.5f: a creature with toughness 0 dies. "Target noncreature artifact
    # becomes an artifact creature with power and toughness each equal to its
    # mana value" (Karn, Silver Golem) makes a mana-value-0 artifact a 0/0
    # (March of the Machines' ruling: artifact lands "are put into the
    # graveyard as a state-based action").
    "Animate": "a permanent animated with toughness 0 or less (CR 704.5f)",
    # 702.116a: myriad's tokens are copies of the creature, exiled at end of
    # combat; copies of a legendary creature fall to the legend rule (CR
    # 704.5j; Blade of Selves' ruling: "The others will be put into your
    # graveyard").
    "Myriad": "token copies of a legendary creature: the legend rule (CR 704.5j)",
    # 701.54c: the Ring's third ability, "the blocking creature's controller
    # sacrifices it at end of combat" (``death_rules``' gap row).
    "RingTemptsYou": "the Ring's blocker sacrifice (CR 701.54c)",
}

#: phase effect tags that move no permanent off the battlefield by themselves:
#: what they do never puts one into a graveyard, exile, a hand or a library from
#: the battlefield, nor lowers a toughness. A container's contents (a vote's
#: outcomes, a delayed trigger's body, a coin flip's results) are read as their
#: own nodes.
NO_LEAVE_EFFECTS: frozenset[str] = frozenset(
    {
        # draw, life, mana, library, hand and graveyard cards
        "Draw",
        "GainLife",
        "LookAtFaceDown",
        "LoseLife",
        "SetLifeTotal",
        "ExchangeLifeTotals",
        "RedistributeLifeTotals",
        "DamageEachPlayer",  # players only
        "Mana",
        "DiscardCard",
        "Discard",
        "Mill",
        "Scry",
        "Surveil",
        "Dig",
        "Shuffle",
        "SearchLibrary",
        "SearchOutsideGame",
        "RevealHand",
        "RevealFromHand",
        "Reveal",
        "RevealChosenNumbers",
        "RevealTop",
        "RevealUntil",
        "ExileTop",
        "ExileFromTopUntil",
        "ExileFaceDownPile",
        "ExileTopCardContest",
        "ChooseDrawnThisTurnPayOrTopdeck",
        "ChooseFromZone",
        "CollectEvidence",
        "Learn",
        "Seek",
        "Conjure",
        "CreateCardCopyByName",
        "DraftFromSpellbook",
        "OpenBoosterPack",
        "Discover",
        "Cascade",
        "Ripple",
        "Heist",
        "HeistExile",
        "HideawayConceal",
        "SeparateIntoPiles",
        # casting and copying spells
        "Counter",  # a countered spell leaves the stack, not the battlefield
        "CounterAll",
        "CopySpell",
        "EpicCopy",
        "CastCopyOfCard",
        "CastFromZone",
        "FreeCastFromZones",
        "MiracleCast",
        "MadnessCast",
        "ExileResolvingSpellInsteadOfGraveyard",
        "GrantCastingPermission",
        "ReduceNextSpellCost",
        "GrantNextSpellAbility",
        "ChangeTargets",
        "ModifyAnnouncedX",
        # objects made or brought in
        "Token",
        "Populate",
        "Investigate",
        "Incubate",
        "Amass",
        "Manifest",
        "ManifestDread",
        "Cloak",
        "Endure",
        "CopyTokenBlockingAttacker",
        "EachPlayerCopyChosen",
        # counters that only raise, and their bookkeeping
        "ChooseCounterKind",
        "Tribute",
        "Monstrosity",
        "Renown",
        "Bolster",
        "Adapt",
        "Connive",
        "TimeTravel",
        "AddPendingETBCounters",
        "GainEnergy",
        "GivePlayerCounter",
        "LoseAllPlayerCounters",
        "ProcessRadCounters",
        "DoublePT",
        "DoublePTAll",
        # zones other than a graveyard, control, state
        "PhaseOut",
        "PhaseIn",
        "GainControl",
        "GainControlAll",
        "ExchangeControl",
        "GiveControl",
        "ControlNextTurn",
        "SetTapState",
        "Regenerate",
        "RemoveAllDamage",
        "PreventDamage",
        "CreateDamageReplacement",  # changes damage another source deals
        "CreateDrawReplacement",
        "CreatePlaneswalkReplacement",
        "AddTargetReplacement",
        "AddRestriction",
        "AddPendingEntersModifications",
        "Explore",
        "ExploreAll",
        "PairWith",
        "Attach",
        "UnattachAll",
        "ReturnAsAura",
        "CombineHost",
        "ChooseAugmentAndCombineWithHost",
        "ExileHaunting",
        "Transform",
        "FlipPermanent",
        "TurnFaceUp",
        "TurnFaceDown",
        "GainActivatedAbilitiesOfTarget",
        "RegisterBending",
        "Specialize",
        "Intensify",
        "Harness",
        "Suspect",
        "Unsuspect",
        "Goad",
        "GoadAll",
        "Detain",
        "ForceBlock",
        "ForceAttack",
        "RemoveFromCombat",
        "BecomeBlocked",
        "ReselectAttackTarget",
        "BecomeSaddled",
        "BecomePrepared",
        "BecomeUnprepared",
        "SetClassLevel",
        "SolveCase",
        "SetRoomDoorLock",
        # choices, notes, containers (their contents are read as their own nodes)
        "TargetOnly",
        "Choose",
        "ChoosePermanent",
        "ChooseCard",
        "ChooseDamageSource",
        "ChooseObjectsIntoTrackedSet",
        "ChooseOneOf",
        "OpponentGuess",
        "SwapChosenLabels",
        "NoteNumber",
        "NoteManaSpent",
        "RememberCard",
        "ForEachCategory",
        "Vote",
        "RollDie",
        "FlipCoins",
        "Clash",
        "PhysicalContest",
        "CreateDelayedTrigger",
        "GiftDelivery",
        "Behold",
        "NoOp",
        "RuntimeHandled",
        "CompletePlayerAction",
        "Cleanup",
        # turns, the game, and other game zones
        "StartYourEngines",
        "ChangeSpeed",
        "BecomeMonarch",
        "TakeTheInitiative",
        "VentureIntoDungeon",
        "VentureInto",
        "EndTheTurn",
        "EndCombatPhase",
        "ExtraTurn",
        "SkipNextTurn",
        "SkipNextStep",
        "AdditionalPhase",
        "GrantExtraLoyaltyActivations",
        "ReverseTurnOrder",
        "SetDayNight",
        "WinTheGame",
        "EmpowerJace",
        "HordePlayCard",
        "ArrangeLibraryTop",
        "ArrangePlanarDeckTop",
        "Planeswalk",
        "AbandonScheme",
        "SetSchemeInMotion",
        "ChaosEnsues",
        "OpenAttractions",
        "RollToVisitAttractions",
        "AssembleContraptions",
        "AssembleContraptionsFromRollDifference",
        "CrankContraptions",
        "ReassembleContraption",
        "AssembleContraptionOnSprocket",
        "ReassembleContraptionOnSprocket",
        "PutSticker",
        "ApplySticker",
    }
)


#: phase effect tags that can move a permanent off the battlefield without
#: killing a creature and that the wider walk (:func:`leave_links`) does not read,
#: each with how: gaps of the leave side, as :data:`UNREAD_DEATH_EFFECTS` are of
#: the death side (every death gap is a leave gap too).
UNREAD_LEAVE_EFFECTS: dict[str, str] = {
    # 701.61a: "To forage means 'Exile three cards from your graveyard or
    # sacrifice a Food.'" A Food is an artifact (CR 205.3g).
    "Forage": "a Food sacrificed (CR 701.61a)",
    # 800.4a: when a player leaves the game, "all objects ... owned by that
    # player leave the game", and the ones they still control are exiled.
    "LoseTheGame": "a player who leaves the game takes their permanents (CR 800.4a)",
    # "exile them, then meld them into …" (Gisela, the Broken Blade): phase's
    # Meld effect exiles the pair itself and puts them onto the battlefield
    # melded (CR 701.42a), a blink of your own two permanents.
    "Meld": "the meld pair exiled and put back melded (CR 701.42a)",
}

#: phase effect tags that make no creature die by themselves: the ones that move
#: no permanent at all, the leave routes (a bounce, a tuck) and the leave gaps.
#: ``test_links_deaths``'s roster gates keep the death side (this, the routes and
#: :data:`UNREAD_DEATH_EFFECTS`) and the leave side (:data:`NO_LEAVE_EFFECTS`,
#: :data:`LEAVE_ROUTES`, :data:`UNREAD_LEAVE_EFFECTS`) each a partition.
NO_DEATH_EFFECTS: frozenset[str] = (
    NO_LEAVE_EFFECTS | frozenset(LEAVE_ROUTES) | frozenset(UNREAD_LEAVE_EFFECTS)
)


class KeywordSacrifice(NamedTuple):
    """One keyword whose own rule has a creature sacrificed
    (:data:`KEYWORD_SACRIFICES`)."""

    #: The defining subrule.
    rule: str
    #: ``yours`` (another creature of yours) or ``self`` (the card itself).
    whose: str
    delivery: str
    repeatable: bool


#: Keyword abilities whose own rule has a creature sacrificed and that phase
#: leaves to its engine, so no effect node carries them (a keyword phase types as
#: a ``Sacrifice`` node — evoke, echo, annihilator — is read as that node; the
#: rules gate, ``links.death_rules``, says which is which). What a keyword with a
#: quality sacrifices is that quality ("artifact offering", "devour Food"), read
#: off the printed keyword (:func:`_keyword_types`).
KEYWORD_SACRIFICES: dict[str, KeywordSacrifice] = {
    # "When this creature enters, you may sacrifice a creature."
    "Exploit": KeywordSacrifice(
        "CR 702.110a", "yours", "triggered:enters", repeatable=False
    ),
    # "As this object enters, you may sacrifice any number of creatures"; devour
    # [quality], "any number of [quality] permanents" (CR 702.82c).
    "Devour": KeywordSacrifice("CR 702.82a", "yours", "replacement", repeatable=False),
    # "As an additional cost to cast this spell, you may sacrifice a creature
    # with power N or greater."
    "Casualty": KeywordSacrifice("CR 702.153a", "yours", "cost", repeatable=False),
    # "As an additional cost to cast this spell, you may sacrifice an artifact,
    # enchantment, or token": a token creature, or an artifact or enchantment
    # creature.
    "Bargain": KeywordSacrifice("CR 702.166a", "yours", "cost", repeatable=False),
    # "You may cast this spell by paying [cost] and sacrificing a creature
    # rather than paying its mana cost."
    "Emerge": KeywordSacrifice("CR 702.119a", "yours", "cost", repeatable=False),
    # "As an additional cost to cast this spell, you may sacrifice a [quality]
    # permanent": a creature where the quality is a creature type (the Patrons'
    # Goblin, Fox, Rat, Snake and Moonfolk offering), an artifact under artifact
    # offering (Blast-Furnace Hellkite).
    "Offering": KeywordSacrifice("CR 702.48a", "yours", "cost", repeatable=False),
    # "When this permanent enters, sacrifice it unless you exile another
    # [object] you control."
    "Champion": KeywordSacrifice(
        "CR 702.72a", "self", "triggered:enters", repeatable=False
    ),
    # "When this creature attacks, sacrifice it at end of combat."
    "Decayed": KeywordSacrifice(
        "CR 702.147a", "self", "triggered:attacks", repeatable=False
    ),
    # "If this spell's blitz cost was paid, sacrifice the permanent this spell
    # becomes at the beginning of the next end step."
    "Blitz": KeywordSacrifice("CR 702.152a", "self", "delayed", repeatable=False),
    # "Whenever this creature attacks, create N 1/1 red Warrior creature tokens
    # ... Sacrifice them at the beginning of the next end step."
    "Mobilize": KeywordSacrifice(
        "CR 702.181a", "yours", "triggered:attacks", repeatable=True
    ),
    # "[Cost], Exile this card from your graveyard: For each opponent, create a
    # token that's a copy of this card ... Sacrifice them at the beginning of
    # the next end step."
    "Encore": KeywordSacrifice("CR 702.141a", "yours", "activated", repeatable=False),
}

#: The keyword rows whose sacrifice reaches only the tokens the keyword made:
#: a link that kills a creature token of yours, and never another creature.
KEYWORD_TOKEN_SACRIFICES: frozenset[str] = frozenset({"Mobilize", "Encore"})

#: A node phase left unparsed, by the concept the repo's recovery stage read off
#: its description -> route.
RECOVERED_ROUTES: dict[str, str] = {
    "destroy": "destroy",
    "sacrifice": "sacrifice",
    "deal_damage": "damage",
    "fight": "fight",
}

#: The routes on which the wider walk reads a recovered clause that names a
#: permanent other than a creature ("destroy target Aura attached to a
#: creature", "deals 3 damage to any target"): a destroy takes a permanent of
#: any type (CR 701.8a), damage to "any target" a creature, a planeswalker or
#: a battle (CR 115.4, 120.1).
_RECOVERED_WIDER: frozenset[str] = frozenset({"destroy", "damage"})

#: The wait events a sacrifice alone feeds: "Whenever you sacrifice …" and
#: exploit's "when this creature exploits a creature" (CR 702.110b: it exploits
#: a creature "when the controller of the exploit ability sacrifices a creature
#: as that ability resolves").
SACRIFICE_EVENTS: frozenset[str] = frozenset({"sacrificed", "exploited"})

#: The zone change a death is (CR 700.4), as ``reads.trigger_zone_changes`` spells it.
_DIES: tuple[str, str] = ("Battlefield", "Graveyard")


#: A filter controller (``You`` / ``Opponent``) or a concept scope (``you`` /
#: ``opponents``) as the side whose creature it is.
_SIDES: dict[str, str] = {
    "You": "yours",
    "Opponent": "theirs",
    # "Destroy all creatures target opponent controls" (Angrath, Minotaur
    # Pirate's -11); the defending player is another player (CR 506.2)
    "TargetOpponent": "theirs",
    "DefendingPlayer": "theirs",
    "you": "yours",
    "opponents": "theirs",
}


def _side(value: str | None, default: str) -> str:
    """``yours`` / ``theirs`` for a controller or a scope naming one, else
    ``default`` (``either`` for a link, ``any`` for a wait)."""
    return _SIDES.get(value or "", default)


@dataclass(frozen=True)
class DeathLink:
    """One way a card's text can make a creature die. Facts, never a verdict."""

    card: str
    route: str  # a ROUTES key
    rule: str
    #: Whether the route kills for sure (:data:`ROUTES`) and no other player
    #: decides whether it happens: the terms record's ``terms.decided`` turned
    #: over, with removal's departures from it (``legacy.DEATH``), on a route
    #: that is certain at all (on a damage, fight or shrink route another
    #: player's decision changes no fact).
    certain: bool
    whose: str  # self | yours | theirs | either
    reach: str  # one | all
    role: str  # effect | cost | static
    #: spell | activated | triggered:<event> | delayed | replacement | cost |
    #: on_resolution | static | state | granted:<kind>
    delivery: str
    repeatable: bool
    verb: str  # phase's effect tag, the keyword, or the modification
    #: ``True`` when the only creatures it can kill are tokens it made itself
    #: (mobilize's Warriors, encore's copies, a "created with [this]" cleanup,
    #: CR 607.2c: Tombstone Stairwell): no nontoken creature dies.
    tokens_only: bool = False
    #: The core types its instruction names ("destroy target artifact":
    #: ``("Artifact",)``; ``("Permanent",)`` any). A link that names a creature
    #: and nothing more says ``("Creature",)``; empty where the read can't type
    #: the permanent (a destroyed "it").
    types: tuple[str, ...] = ()
    #: Where the permanent goes: graveyard | exile | hand | library.
    to: str = "graveyard"
    #: Whether the permanent comes back: ``blink`` (the same ability returns
    #: it), ``until_leaves`` (the card returns what it exiled — Oblivion Ring),
    #: ``chapters`` (a later chapter of the Saga returns it), or ``""``.
    back: str = ""
    #: When a permanent the link exiles comes back (``reads.return_timing``):
    #: ``now`` (the same resolution — Cloudshift), ``<whose>:<step>`` at the
    #: beginning of a step a delayed triggered ability waits for (CR 603.7a:
    #: ``next:End`` — Flickerwisp, ``yours:Upkeep`` — Obzedat, Ghost Council),
    #: ``event`` on another event (Tawnos's Coffin), ``leaves`` when the card
    #: leaves the battlefield (``back`` ``until_leaves``, CR 610.3; for Synod
    #: Sanctum and Safe Haven the return is the card's own sacrificing
    #: ability and for Helvault its going to a graveyard: an exile or bounce
    #: of the card leaves the cards exiled); ``""`` where it does not come
    #: back. Read by nothing yet.
    returns: str = ""
    #: Whether the owner of the permanent an exile takes may cast that card again from
    #: exile (airbend, CR 701.65a; "its owner may play it"): the body goes and the card
    #: is kept, as by a return to hand, so whoever prices the removal prices it as one.
    #: Read by nothing in the repo yet.
    recast: bool = False
    #: Whether that permission is airbend's (``ExileWithAltCost``: "by paying {2}
    #: rather than paying its mana cost", CR 701.65a). A ``PlayFromExile`` ("its
    #: owner may play it", at its own cost) is not; phase types no free cast on it
    #: (Release to the Wind's "without paying its mana cost" is in no field).
    recast_paid: bool = False
    #: Why the owner of a permanent returned to their hand cannot cast it again at
    #: once: :data:`BAR_SOURCE` (the card's own static bars the opponents from casting
    #: what it returns), :data:`BAR_NEXT_TURN` (a clause phase parks, lasting until
    #: your next turn, follows the return), else ``""``.
    bar: str = ""
    #: Where in its owner's library a permanent put there goes (``reads.library_place``:
    #: ``top``, ``second``, ``bottom``, ``top_or_bottom`` as its owner likes,
    #: ``shuffled``, ...), ``""`` for any other move. Read by ``impact.kept_away`` and
    #: ``draw_impact.theirs_not_drawn``.
    place: str = ""
    #: Under whose control it comes back (``reads.return_control``): ``owner``
    #: (the return names its owner — CR 610.3c for an "until" return — or
    #: names no controller, which CR 110.2a puts under the ability's
    #: controller), ``you`` (Cloudshift), ``redistributed`` (Thieves'
    #: Auction), ``opponent`` (Sol'Kanar the Tainted: ``back`` ``""``, CR
    #: 110.2a); ``""`` where it does not come back. Read by the blink views
    #: and by :func:`kept_by_you`.
    under: str = ""
    #: Whether an exile until the card leaves gives what it took back to its owner's
    #: hand, not to the battlefield (read off the linked return: Fear of Abduction),
    #: so it has to be cast again. Read by the leave row's status.
    handed_back: bool = False
    #: Whether the return is asked of a permanent YOU controlled alone ("If you
    #: controlled it, return it to the battlefield"): an opponent's stays in exile. Read
    #: by :func:`kept_by_you`.
    back_if_yours: bool = False
    #: Whether what comes back is not the face that left (CR 712.11: a
    #: double-faced card put onto the battlefield enters front face up; CR
    #: 712.11a: "transformed", back face up): a return ``transformed``
    #: (Kytheon, Hero of Akros; the front-face Sagas), or the card's own back
    #: face returned front face up (The Argent Etchings), set with
    #: :attr:`back_face` by :func:`card_leave_links` (a tree's own
    #: :func:`leave_links` reads only the return's ``enter_transformed``).
    #: Read by nothing yet.
    transformed: bool = False
    #: Whether the instruction can name a creature (``filter_can_name_creature``).
    #: A death link always can; a wider link ("destroy target artifact") need not.
    creature: bool = True
    #: The fixed number the route works with: 3 damage, 2 for -2 toughness, or
    #: how many permanents each player sacrifices, or moves where each player
    #: picks one (``each_player`` on a move: one). ``None`` where the number
    #: is X or counted off the board, and on a route with no number.
    amount: int | None = None
    #: Whether the instruction happens only under a condition the ability
    #: states ("if you attacked this turn"): the terms record's view at the
    #: key of the instruction the link is built from (``terms.conditional``),
    #: with removal's departures from it (``legacy.DEATH``).
    conditional: bool = False
    #: Whether every condition it happens under is its controller's own to
    #: meet (``terms.own_condition``: a cost paid or a way the card was cast,
    #: raid's "if you attacked this turn", "if you do" after their own
    #: option), as ``conditional`` reads it: a fact, read for no value
    #: (``impact`` prices every condition at the one ``Board.conditional``).
    own_condition: bool = False
    #: The mana a trigger on the card's own arrival asks beside the cast for this
    #: effect ("you may pay {3}{B}. If you do, exile ..."), on the turn it comes; and
    #: the colours of that price the card's own mana cost does not ask.
    pays_beside: int = 0
    other_colours: tuple[str, ...] = ()
    #: Whether its controller may leave it undone in a use the numbers count
    #: (:func:`_avoidable`: ``terms.avoidable``'s "you may", optional, alternative or
    #: either-or cost and "unless you pay"; "up to one"; an additional cost with
    #: another way to pay it), as ``conditional`` never says: a "you may" of its
    #: controller's is no condition. A fact, read by ``labels.taken_from_you`` alone,
    #: and no part of what makes two links the same (``compare``): two shares can read
    #: it apart on one instruction ("unless that creature's controller has Blazing Salvo
    #: deal 5 damage to them": whose option), and no number may tell its links apart by
    #: it (``impact._read_by_share``).
    avoidable: bool = field(default=False, compare=False)
    #: Whether an "if you do" or "when you do" of the same ability waits on it, as
    #: the price of what follows (``terms.paid_on_resolution``; CR 118.12, 603.12):
    #: a mandatory instruction, or an option of its controller's that gives something
    #: up, however ``avoidable``. Read by ``labels.taken_from_you`` alone, and no part
    #: of equality, as ``avoidable`` is not.
    paid_on_resolution: bool = field(default=False, compare=False)
    #: Whether it only follows an option of its controller's that does a thing of its
    #: own ("you may search your library ... If you do, put this creature on the bottom
    #: of its owner's library": ``terms.follows_an_option``): taking the option brings
    #: it, however ``avoidable``. Read by ``labels.taken_from_you`` alone, and no part
    #: of equality, as ``avoidable`` is not.
    follows_option: bool = field(default=False, compare=False)
    #: For a casualty the card hands your spells (CR 702.153a), the row of what each
    #: asks (``data/ways_given.json``): of the casts that can pay, a counted share do.
    taken: str = ""
    #: The signature of the condition gating a ``conditional`` link
    #: (``terms.condition_leaf``, by ``boosts._condition``) and what it reads
    #: (``reads.condition_reads``, by ``boosts._condition_reads``): what
    #: ``quick_pass.admits`` keeps OUT by; read by no number, label or lane.
    condition: str = ""
    condition_reads: tuple[tuple[str, int], ...] = ()
    #: Whether a condition gating it asks for a cast from another zone than
    #: the hand (``terms.cast_elsewhere``: "if this spell was cast from a
    #: graveyard"), which the cast the number counts never is.
    cast_elsewhere: bool = False
    #: What else the permanent has to be, as its filter says, one token a
    #: narrowing (:func:`_narrowing`): ``NotColor:Black``, ``WithKeyword:Flying``,
    #: ``Cmc:LE:3``, ``Power:GE:4``, ``Token``, ``Tapped``, ``Subtype:Goblin``,
    #: ``Non:Artifact``. Empty: any permanent of its types.
    narrowed: tuple[str, ...] = ()
    #: Whether every player a sacrifice names makes it ("each opponent
    #: sacrifices a creature" — Grave Pact), not one chosen or watched player
    #: ("target opponent sacrifices" — Cruel Edict); and a move every player it
    #: names makes of a permanent they pick, whatever the verb ("Each player
    #: returns a creature they control to its owner's hand" — Curfew:
    #: ``reads.moved_by_each_scoped_player``), with ``amount`` how many each gives.
    each_player: bool = False
    #: Who has to give the permanent up where that player picks it or the
    #: text names it only by what it is (``reads.edict_giver``; CR 701.21a,
    #: 608.2d, 101.4): ``opponents`` (each opponent, or the opponent the text
    #: or its event names — "each opponent sacrifices a creature", Grave
    #: Pact), ``each`` (every player, you among them — "You and that player
    #: each sacrifice a creature", Infernal Offering), ``target`` (a player
    #: the ability targets — Diabolic Edict; "Target opponent exiles a
    #: creature they control", Strategic Betrayal), ``chosen`` (a player the
    #: controller picks without targeting them — the controller of the land
    #: Feast of Worms destroyed, Pir's Whim's foes). ``""`` where the
    #: permanent is the controller's own or someone else names it: a target,
    #: an "it", the card itself, what a "choose …, then sacrifice the rest"
    #: leaves. Read by ``labels.gives_up`` / ``labels.edicts``.
    giver: str = ""
    #: The mana an activated ability asks each time it is used ({T} alone: 0).
    #: ``None`` for a spell (its cost is the card's), a trigger, a static.
    mana: int | None = None
    #: For a link a delayed triggered ability delivers (``delivery`` is
    #: ``delayed``, CR 603.7), how the ability that creates it is delivered
    #: (``spell`` — Slave of Bolas; ``activated`` — Sneak Attack): it goes off
    #: as often as that one does. Empty for any other link.
    via: str = ""
    #: Whether the delayed triggered ability goes off on each event of its kind
    #: until it ends, not once ("Whenever a creature dies this turn, each
    #: creature other than Massacre Girl gets -1/-1" — Massacre Girl). Within
    #: the turn it was made: ``repeatable`` still says whether it is made again.
    refires: bool = False
    #: How many times one cast can make it happen: a mode of a modal spell
    #: that lets you choose the same mode more than once ("Choose three. You may
    #: choose the same mode more than once" — Fiery Confluence's "1 damage to
    #: each creature", three times; CR 700.2d: "as if that mode appeared that
    #: many times in sequence"). 1 for every other link.
    mode_times: int = 1
    #: For a link of a loyalty ability (CR 606.1), its loyalty cost (CR
    #: 606.4): +N, 0 or -N, and -1 for a -X. ``None`` for any other link.
    loyalty: int | None = None
    #: For a minus loyalty ability, the turns of the walker's best plus ability
    #: it waits before the walker can pay it (an ultimate costing more than its
    #: printed loyalty, CR 306.5b); 0 when it can be paid as the walker
    #: arrives, ``None`` when no plus ability ever gets it there.
    loyalty_wait: int | None = 0
    #: The option of a choice it is (``choices.Option``: a mode, CR 700.2a; one of a
    #: walker's loyalty abilities, CR 606.3), ``None`` for a part that happens
    #: whatever is chosen: a mark, which no number reads.
    option: Option | None = None
    #: The X shards in an activated ability's mana cost, which ``mana``
    #: counts 0 (CR 107.3k: X is chosen anew each activation).
    x: int = 0
    #: For a sacrifice, the types of the filter's arms that admit a permanent
    #: that is no creature ("sacrifices a permanent": ``("Permanent",)``; "a
    #: creature or planeswalker": ``("Planeswalker",)``), where an arm that
    #: names several types asks all of them ("an artifact creature" is a
    #: creature): what a player choosing the sacrifice can give up instead.
    spares: tuple[str, ...] = ()
    #: How many a sacrifice takes is a part of all there are: half of them, all but
    #: some, a pile (Pox Plague, Balancing Act); "any number" is its player's choice.
    of_all: bool = False
    #: "Half the creatures they control, rounded up": the player has to have so many for
    #: the first to go, and so many more for each further one, ``(1, 2)`` (``(2, 2)``
    #: rounded down); empty for a sacrifice of a printed number.
    goes_at: tuple[int, ...] = ()
    #: The oracle id of the card of a pick, where its own counts are read (``picks``).
    by_card: str = ""
    #: The whole offer a sacrifice is one way out of (``reads.given_as_offered``).
    instead: str = ""
    #: For a "keep some, sacrifice the rest", how many creatures each player
    #: keeps: one where the kept categories name a creature ("an artifact, a
    #: creature, an enchantment, and a land" — Cataclysm), the number kept of a
    #: creature filter ("chooses up to two creatures they control, then
    #: sacrifices the rest" — Archfiend of Depravity: 2), else 0.
    keeps: int = 0
    #: Whether ``keeps`` is one count for the whole board, chosen by the
    #: ability's controller alone of any player's, not one a player: "Choose
    #: up to one creature. Destroy the rest." (Duneblast: one), "Choose up to
    #: two creatures, then destroy the rest." (Mount Doom: two). The number
    #: reads the kept ones on the controller's own side, the stated reading
    #: of ``Not:chosen`` (``impact.Board.names``).
    kept_in_all: bool = False
    #: For a "keep some, sacrifice the rest" that bounds what each player
    #: keeps by total power and not by a count, the bound: "Each player
    #: chooses any number of creatures they control with total power 4 or
    #: less, then sacrifices all other creatures they control" (Slaughter the
    #: Strong, Destined Confrontation: 4; ``reads.total_power_kept``). ``None``
    #: for every other link. The number reads the measured loss
    #: (``impact.power_kept_pooled``, ``impact.power_kept_at``), not a kept
    #: count.
    keeps_power: int | None = None
    #: For an ability whose activation cost removes a counter from its own
    #: card ("Remove a +1/+1 counter from this creature: It deals 1 damage to
    #: any target" — Walking Ballista), or that gives one up as it resolves
    #: (``terms.counters_given``: "remove a hope counter from this
    #: enchantment. If you do" — Dawn of a New Age), how many uses the
    #: counters the card enters with pay for: a number, -1 for X ("enters
    #: with X +1/+1 counters"), or what they count where the board carries it
    #: ("a hope counter on it for each creature you control": ``creatures``,
    #: ``supplies.counted_counter_uses``); the fewer of the two where both. ``None`` for
    #: any other link, and where the card enters with none the read can see.
    counter_uses: Uses | None = None
    #: Whether a link that reaches all takes only one player's permanents
    #: ("Destroy all creatures target opponent controls" — Angrath, Minotaur
    #: Pirate; "each creature that player controls" — Balefire Dragon), not
    #: every player's on its side.
    one_player: bool = False
    #: Whether the ability can be activated only in a turn its card attacked
    #: (boast — Eradicator Valkyrie) or while it is attacking ("Activate only
    #: if this creature is attacking" — Ancient Hellkite).
    attacked: bool = False
    #: Whether the number the route works with is the X its ability's cost
    #: or the spell picks ("X damage to each creature" — Crypt Rats), the one
    #: number of no fixed size the whitelist reads; half of X, a count, a
    #: power are not.
    amount_x: bool = False
    #: How many targets one use chooses ("Destroy six target creatures" —
    #: Hex: 6), 1 for any other link (``reads.effect_target_count``).
    targets: int = 1
    #: Whether one use takes as many of the permanents it names as its
    #: controller picks, with no most (``reads.effect_takes_any_number``:
    #: "Exile any number of target creatures you control" — Eerie Interlude;
    #: "Exile any number of creatures you control" — Another Round; CR
    #: 601.2c): a count its controller chooses, where :attr:`reach` stays
    #: ``one`` and :attr:`targets` 1. Read by nothing yet.
    any_number: bool = False
    #: Whether it takes as many targets as you did something this turn, which no file
    #: holds and a turn may well hold none of (``reads.effect_targets_deeds``: "up to X
    #: other target creatures, where X is the number of Attractions you've visited").
    targets_deeds: bool = False
    #: Whether the permanent that leaves is a target the link's controller
    #: chose (CR 115.1; ``reads.effect_targets_object``; a clause phase left
    #: unparsed by the recovery stage's ``TARGET_OBJECT`` mark). Not
    #: :attr:`targets`, a count the number reads, 1 wherever the wrapper
    #: states none, target or not.
    targeted: bool = False
    #: Whether the link's ability targets a player who can be an opponent
    #: (``reads.targets_a_player``: "target opponent", "target player",
    #: "target player or planeswalker", or an object a targeted player
    #: controls; CR 115.1, 700.13: a crime). Every link of the ability's unit
    #: carries it. Read by nothing yet: the crimes page's slice reads it
    #: beside :attr:`targeted`.
    targets_player: bool = False
    #: Whether the link is made by a planeswalker's ultimate
    #: (``reads.is_ultimate``: a loyalty ability whose cost takes more loyalty
    #: than the card enters with, CR 306.5b, 606.4, so it needs turns of
    #: plussing first), as Commander Brackets' mass land denial reads it (Dan's
    #: decision of 2026-11-30): "Destroy up to three target creatures and/or
    #: other planeswalkers" on Sorin, Lord of Innistrad's [-6]. Every link of
    #: the ability's unit carries it, a delayed one it sets up included.
    ultimate: bool = False
    #: Whether the permanents it takes are only a rider on one object, as its
    #: filter says (``reads.sweep_rider``): ``same_name`` for the other
    #: permanents with the same name as the target ("Destroy target artifact
    #: and all other artifacts with the same name as that artifact" — Echoing
    #: Ruin), ``attached`` for those attached to one object or player ("Destroy
    #: all Equipment attached to that creature" — Turn to Slag; "all Auras
    #: attached to Hakim"; "all Curses attached to you" — Witchbane Orb).
    #: ``""`` otherwise: "all permanents attached to creatures" (End
    #: Hostilities) is attached to every creature.
    rider: str = ""
    #: Whether the creatures it takes are named by their combat with ONE
    #: object the ability names, whichever it is: its filter names them by
    #: their combat with the ability's source, its target or an earlier
    #: instruction's target (``reads.combat_with_one_object``: "each creature
    #: blocking it" — Battle-Scarred Goblin; "all creatures blocking or blocked
    #: by target creature" — Trial // Error; "destroy all creatures that were
    #: blocked by that creature this turn" — Glyph of Doom), or a clause phase
    #: left unparsed states such a relation (the recovery stage's mark "a
    #: combat relation", ``clause_grammar.stated_limits``: "it deals 2 damage
    #: to each creature blocking it" on an Equipment's creature —
    #: Trailblazer's Torch; on the trigger's own object — Ib Halfheart, Goblin
    #: Tactician; "for each creature that dealt damage to this creature this
    #: turn, destroy that creature" — Giant Albatross). Every attacking or
    #: blocking creature, whoever it fights (CR 508.1k, 509.1g), is not, on
    #: whatever ability: "Exile all attacking creatures target player
    #: controls" (Settle the Wreckage); "Whenever this creature becomes
    #: blocked, it deals 2 damage to each attacking creature and each blocking
    #: creature" (Goblin Swine-Rider).
    one_combat: bool = False
    #: Whether it sweeps (reach ``all``) creatures of a creature type the
    #: card's own text makes: every creature type its filter names is one a
    #: token the card creates has, or one the card hands an object
    #: (``reads.made_creature_types``): "When this creature leaves the
    #: battlefield, exile all Serf tokens" beside "create three 0/1 black Serf
    #: creature tokens" (Sengir Autocrat); "exile all Nightmares" beside "That
    #: creature is black and is a Nightmare in addition to its other creature
    #: types" (Chainer, Dementia Master); "destroy all Reflections. Then that
    #: player creates an X/X white Reflection creature token" (Pure
    #: Reflection). A cleanup of the card's own kind, though by its text it
    #: takes every such permanent from every source. A sweep of a type the
    #: card does not make is not: "Destroy all Goblins" (Tivadar's Crusade).
    own_kind: bool = False
    #: The core types of the arms of an ``Or`` target whose own narrowing
    #: :attr:`narrowed` drops (:func:`_arms_dropped`: ``_narrowing`` keeps what
    #: every arm asks, so an arm's own "nonbasic" is lost): "target artifact,
    #: enchantment, or nonbasic land an opponent controls" (Boseiju, Who
    #: Endures: ``("Land",)``); ``""`` for such an arm that names no core type.
    #: Read only by the count of noncreature removals (ADR-0070's amendment of
    #: that name), which leaves those arms unsized; the shared
    #: ``_narrowing`` is left alone (its fix moves 92 cards' links: the
    #: backlog).
    arms_dropped: tuple[str, ...] = ()
    #: Which test of the conservative rule's whitelist the link fails, in
    #: plain words: its cost (the record's payments the whitelist does not
    #: measure, :func:`use_record_facts`), its activation
    #: restrictions, its trigger (:func:`_event_blockers`), a condition, an
    #: instruction harming its own card (:func:`ability_blockers`), the card
    #: itself (:func:`card_blockers`: it doesn't untap, needs crew, levels or
    #: transforms), its delivery, amount and reading (:func:`_link_blockers`).
    #: Empty: every cost and limit is one the number reads. ``impact.uses``
    #: counts a link with anything here once (Dan's decision, 2026-11-29).
    unpriced: tuple[str, ...] = ()
    #: How many creatures of yours its activation cost sacrifices each use
    #: ("{2}{B}, Sacrifice a creature: …" — Shattergang Brothers: 1;
    #: :func:`creatures_sacrificed`, the use fact that owns it, read by the
    #: removal, card-draw and mana numbers; the record's plain-creature
    #: payments are the other side, read by none), and those it gives up as it
    #: resolves ("you may sacrifice another creature. When you do" — the
    #: record's ``terms.creatures_given``): the number counts no more uses
    #: than you have creatures to give.
    sacrifices: int = 0
    #: How many permanents of yours a sacrifice paid as a cost gives up each use
    #: ("Sacrifice two artifacts": 2), 1 for any other link and for an X.
    gives: int = field(default=1, compare=False)
    #: Whether what it sacrifices is the creature the same ability has just gained
    #: control of ("Gain control of target creature. ... Sacrifice it at the beginning
    #: of the next end step", Slave of Bolas): yours to give up as it goes (CR 701.21a,
    #: an outlet, ``labels.makes_you_sacrifice``), and a removal of whoever's it was.
    lent: bool = field(default=False, compare=False)
    #: What the arm of a sacrifice's choice that is no creature is narrowed to
    #: ("another creature or a Treasure": ``Subtype:Treasure``; "a token or a land",
    #: "another creature or a token": ``Token``), which :attr:`narrowed` (every
    #: arm's) does not hold.
    arm: tuple[str, ...] = field(default=(), compare=False)
    #: What else its activation cost spends each use (the record's measured
    #: payments, ``terms.supplies_spent``: :func:`use_record_facts`) and what
    #: it gives up as it resolves (``terms.supplies_given``), each a supply the
    #: number caps the uses by (:data:`supplies.SUPPLIES`): ``("graveyard", 2)`` for
    #: "Exile two cards from your graveyard" (Grim Lavamancer), ``("discard",
    #: 1)``, ``("life", 7)`` for "Pay 7 life" (Vona, Butcher of Magan),
    #: ``("lands", 1)`` for "Sacrifice a land" (Magma Vein), and ``("tapped",
    #: 2)`` for "Tap two untapped creatures you control" (Tradewind Rider).
    spends: tuple[tuple[str, int], ...] = ()
    #: For a step trigger, whose turns it goes off on: ``""`` its controller's
    #: own ("At the beginning of your upkeep"), ``"each"`` every player's
    #: ("At the beginning of each player's upkeep" — The Abyss: phase's
    #: trigger with no turn constraint), ``"opponents"`` each opponent's,
    #: ``"one"`` one player's, once a round ("At the beginning of enchanted
    #: player's upkeep" — Cruel Reality: ``reads.step_player``).
    turns: str = ""
    #: For a step trigger, the step (phase's ``phase``: ``Upkeep``, ``Draw``,
    #: ``PreCombatMain``, ``BeginCombat``, ``End``): on its controller's own
    #: turns (:attr:`turns` ``""``), one the cast turn has passed waits for
    #: the next turn (``impact.use_turns``); on other players' turns it comes
    #: after the cast and does not wait.
    step: str = ""
    #: Whether the trigger waits for a land of yours entering the battlefield
    #: and nothing more (:func:`watches_your_land_entering`): it goes off at
    #: the measured land-drop rate (``impact.Board.land_drop``).
    landfall: bool = False
    #: Whether the permanent it takes is the active player's ("destroy target
    #: nonartifact creature that player controls" on each player's upkeep —
    #: The Abyss; "each player who tapped a land for mana this turn", Desolation):
    #: each player's turn takes one of that player's.
    active_player: bool = False
    #: For a trigger on an event of the creature an Equipment is attached to
    #: ("Whenever equipped creature deals combat damage to a player" — Sword
    #: of Fire and Ice), the mana its equip ability asks: the card needs that
    #: creature, and the equip, before it goes off. ``None`` for any other link.
    hosted: int | None = None
    #: For a trigger on a permanent dying or being sacrificed, what else the
    #: watched permanent has to be, as :attr:`narrowed` spells it ("Whenever a
    #: nontoken creature you control dies" — Judith, the Scourge Diva:
    #: ``("NonToken",)``): the trigger goes off on that share of the events.
    watched: tuple[str, ...] = ()
    #: Whether a trigger on a sacrifice waits for creatures of a type the card's own
    #: tokens have (:func:`_watches_its_tokens`): it goes off no more often than the
    #: card makes them (``impact.bodies``).
    watched_made: bool = False
    #: For a trigger on a creature of yours dying (``"dies"``) or leaving the
    #: battlefield (``"leaves"``, CR 603.6c) — "Whenever a creature you
    #: control dies" (Grave Pact) —, the event whose measured rate it goes off
    #: at (``impact.Board.your_creatures_leaving``; :func:`_your_creatures`).
    #: ``""`` for any other trigger.
    rate_event: str | how_often.Event = ""
    #: For a trigger the card's own combat sets off, what it waits for
    #: (:data:`COMBAT_EVENTS`): an attack, a block, being blocked, being
    #: exerted, combat damage to a player or to a creature. ``""`` otherwise.
    combat: str = ""
    #: For a {T} ability of a card that doesn't untap during its controller's
    #: untap step (CR 502.3: an effect can keep a permanent from untapping),
    #: the event of its own trigger that untaps it ("Whenever a creature dies,
    #: untap this creature" — Goblin Sharpshooter): it goes off as often as
    #: that event.
    untapped_by: str = ""
    #: For a static that lowers toughness by the counters its own step
    #: trigger keeps putting on each creature (Toxrill, the Corrosive's slime
    #: counters: :func:`_fed_by_its_own_counters`), ``True``: the -N grows by
    #: one each time the trigger goes off, so it is read as a kill of no fixed
    #: size (``impact``).
    grows: bool = False
    #: The exclusive outcomes it sits in, outermost first
    #: (:class:`~links.outcomes.Branch`, the record's at its key: a die's row,
    #: a coin flip's win or loss, a vote's choice, a mode chosen at random, an
    #: "instead" and what it replaces, an "if" and its "otherwise"). ``()``
    #: for a link every use delivers. The removal number weighs the kinds of
    #: ``impact.WEIGHED`` (``impact._chance``, ``impact.outcomes_weighed``);
    #: its other kinds keep the best link of the ability.
    branch: tuple[Branch, ...] = ()
    #: Which printed instruction of its ability it was read from (``terms.place_of``):
    #: two links of one ability with two instructions both happen in the one use (CR
    #: 608.2c), two of one instruction are two readings of it ("any target"). No fact
    #: two links are compared by.
    instruction: str = field(default="", compare=False)
    #: The instruction that names the object it acts on (``terms.acts_on``): its own, or
    #: an earlier one's ("that creature"), so two instructions on one creature are known
    #: from two on two.
    acts_on: str = field(default="", compare=False)
    #: The counted share of what gates it (``gates.settled``: set by the number), read
    #: in place of the one condition value; ``None`` where no file answers.
    held_share: float | None = None
    #: Whether it takes one target of each opponent ("for each opponent, exile
    #: up to one target permanent that player controls" — King Solomon's Frogs:
    #: ``reads.effect_owner_targets_per_opponent``).
    per_opponent: bool = False
    #: Whether its damage is divided among its targets ("2 damage divided as
    #: you choose among one or two targets" — Arc Mage; CR 601.2d).
    divided: bool = False
    #: Whether its target is chosen at random ("any target chosen at random"
    #: — Goblin Test Pilot): ``"any"`` where a player can be chosen,
    #: ``"creature"`` where only a creature can, else ``""``.
    random_target: str = ""
    #: Which ability of the card it comes from (:func:`ability_key`): its
    #: face's name and the ability's key on that face. Links of one key are
    #: modes or halves of one ability, or uses of which only one can happen;
    #: links of separate keys can both happen in a game (``impact.impact``
    #: adds them; Dan's decision, 2026-11-30).
    ability: str = ""
    #: For a link that takes only creatures with a counter the card places
    #: itself, its own ability's key before it joined the placement's
    #: (:func:`_chained_to_placements`): where the two keys were one (both
    #: {T} abilities — Bounty Hunter), marking and taking alternate.
    chained: str = ""
    #: Whether its cost discards another card with the card's own name
    #: (grandeur — Skoa, Embermage; :func:`discards_its_namesake`), which a
    #: singleton deck cannot hold (CR 903.5b): ``impact`` counts it nothing on
    #: such a board.
    needs_copy: bool = False
    #: Whether its trigger is the card's own leaving the battlefield ("When
    #: Syr Vondam dies"; ``reads.is_self_leaves_trigger``): it goes off on the
    #: turn the card leaves, which ``impact`` reads the board of.
    own_death: bool = False
    #: Whether its ability works only from the graveyard
    #: (``reads.works_only_from_graveyard``: embalm, "exile this card from
    #: your graveyard"): it does not repeat, and on a permanent ``impact``
    #: counts it on the turns the card leaves, as an ``own_death`` link.
    graveyard: bool = False
    #: Whether its trigger goes off at a moment the card's controller picks
    #: (``impact.timed``), as a spell's is: its own enters trigger ("When
    #: Arbalest Engineers enters"; ``reads.is_self_enters_trigger``), its own
    #: cast trigger ("When you cast this spell" — Ulamog, the Ceaseless
    #: Hunger), a spell its controller casts that targets it (heroic), its
    #: mutating (CR 702.140d), a Saga's chapter I (CR 715.3a: it enters with
    #: its first lore counter), and its own turning face up (CR 702.37e,
    #: 116.2b: a special action any time its controller has priority),
    #: becoming monstrous
    #: (CR 701.37a, by its activated ability), exploiting (CR 702.110b: as its
    #: exploit trigger resolves) or being cycled (CR 702.29c: discarded to pay
    #: a cycling cost).
    own_moment: bool = False
    #: Whether its damage is dealt by a creature its controller chooses, as
    #: much as that creature's power ("Target creature you control deals
    #: damage equal to its power to target creature you don't control" —
    #: Bite Down; phase's ``DealDamage`` with ``damage_source: Target``): a
    #: bite, which needs a creature of yours able to deal it. Damage a
    #: creature deals to itself is none (:func:`_bites`: Cut Propulsion).
    bite: bool = False
    #: Whether its amount is an X its controller chooses (phase's ``Variable``:
    #: Toxic Deluge's "-X/-X, where X is the life paid"): as big as the board
    #: needs, where a count of a resource (energy paid, cards exiled) is capped.
    chosen_amount: bool = False
    #: The X a "If X is N or more" sweep needs (Martial Coup: 5; phase's
    #: ``QuantityCheck`` over ``CostXPaid``): the caster's choice, so no
    #: condition, and the cast that sweeps pays that X.
    x_needed: int = 0
    #: Whether its damage or -N/-N is a count of something its controller pays
    #: or has (energy paid, cards exiled, a sacrificed creature's power, the
    #: attacking creatures): not a fixed size, not an X they choose and not a
    #: bite's power; read as a kill of no fixed size once, and no board wipe
    #: (the fourth review: the bound is unread).
    counted_amount: bool = False
    #: What such an amount counts where the board carries the count
    #: (``mana._counts``: ``lands``, ``basic:Swamp``, ``creatures``,
    #: ``tribe``, ``devotion``, ``colours``): read AT that count
    #: (``mana_impact.count_on``, Dan's decisions of 2026-11-30), never once.
    counts: str = ""
    #: A size that is a count no key of :attr:`counts` says, of damage or -N/-N to
    #: one creature ("that much", another creature's power, "2 plus ..."): read as a
    #: kill of any size, and marked so (:func:`_counted_size`; ruling G691).
    any_size: bool = False
    #: What a size with no key of :attr:`counts` counts (``how_many.amount_key``: the
    #: key, how many times it), ``None`` where no file answers: read by a REPEATING
    #: source at the count on the turn of the use, ONE where nothing answers
    #: (``impact.with_count``); a kill made once stays one of any size (G727), but for
    #: the life you gained this turn (``having.GAINED``), which is none on most.
    amount_at: tuple[str, int] | None = None
    #: The least such a size can be by the words, 0 where it can be none (:mod:`least`):
    #: ONE stands for no other.
    amount_least: int = 0
    #: What the CREATURES an "or" of targets names have to be, where that is more than
    #: every arm asks (:func:`_creature_narrowing`: "target artifact, enchantment, or
    #: creature with flying" - Broken Wings): the removal number's narrowing;
    #: :attr:`narrowed` keeps what every arm asks. ``()`` where the two are one.
    creature_narrowed: tuple[str, ...] = ()
    #: Whether a use waits out summoning sickness (:func:`summoning_sick`):
    #: the number holds it back a turn after the cast (``impact.use_turns``).
    sick: bool = False
    #: Of a trigger on the card's own combat on a card only its own ability
    #: makes a creature, that ability's mana and use-rate kind
    #: (:func:`animated_by`): the trigger goes off on the turns it is used.
    animation: tuple[int, str] | None = None
    #: Of a use that waits, the cost of the card's other route onto the
    #: battlefield, which skips the wait (:func:`wait_skipped_by`), or ``""``:
    #: the numbers weigh the two routes (``impact.wait_routes``).
    skip_wait: str = ""
    #: Which measured use rate an activated ability takes
    #: (:func:`ability_use_kind`; ``impact.use_turns``).
    use_kind: str = ""
    #: The index of the tree's unit the link is read from (a tiered or modal
    #: spell's mode is its unit among the spell's units: ``cast_turn``).
    unit_index: int = -1
    #: Whether the use needs a creature of yours sacrificed, an additional
    #: or ability cost or an optional instruction before it
    #: (``_gives_up_a_creature``: Heart-Piercer Manticore, Fling).
    gives_up: bool = False
    #: Own turns the cast comes after the turn the arrival table is read
    #: from (a suspended card: the suspend cost's row, cast N turns later),
    #: set by the number's reading (``impact._readings``); 0 otherwise.
    cast_shift: int = 0
    #: That count's value where the number has read it for the card's cast
    #: turn (``impact.with_count``); 0 until then.
    count_size: float = 0.0
    #: Damage of the card's own power, printed in ``amount``: the counters its own lines
    #: gave it are added as it ends (``impact.with_count``).
    by_own_power: bool = False
    #: How much oftener than the board gives it a creature small enough stands there on
    #: the cast, for a spell held until one does: set by the number's reading
    #: (``impact._waits_for_its_size``); 1 for every other link.
    size_wait: float = 1.0
    #: What the trigger it comes by waits for, where an effect hands that trigger to a
    #: creature for one turn: ``draws.DrawLink.lent_waits``'s fact ("target attacking
    #: creature gains 'Whenever this creature deals combat damage to a player, destroy
    #: target artifact that player controls'").
    lent_waits: str = ""
    #: How often that trigger followed a use of its card, each time with its target
    #: there, where somebody counted it (``own_counts.followed_up``): set by the
    #: number's reading (``impact._with_its_count``).
    lent_followed: float | None = None
    #: Whether every mode of the modal spell holding it sweeps (a tiered spell
    #: whose every tier deals damage to each creature — Fire Magic): no mode
    #: share applies.
    every_mode_sweeps: bool = False
    #: The share of the casts that take this mode beside the others, for the card lets
    #: one cast take more than one (``impact.as_chosen``; 0 as the tree's own link).
    taken_beside: float = 0.0
    #: Whether the card's face holding it is a modal spell (phase's card-root
    #: modes, CR 700.2: Seeker's Folly), and whether the card has
    #: two faces (an omen, an adventure, a modal double-faced card; a token
    #: it makes is no face of it): the timed sweep's measured board was
    #: counted on neither, and is read for both (``impact._timed_sweep``).
    modal: bool = False
    faces: bool = False
    #: Whether it is on the back face of a card that turns over by its own
    #: abilities (CR 712.2; Sheoldred // The True Scriptures): reached only when
    #: the card transforms, which the number has no rate for.
    back_face: bool = False
    #: A Saga chapter's number (CR 715.2b), 0 for any other link: chapter N
    #: goes off N - 1 of your turns after the Saga enters (CR 715.3c: a lore
    #: counter at your precombat main phase), the turn whose board it reads.
    chapter: int = 0
    #: Whether it takes the creature the card is attached to (an Aura's
    #: enchanted creature, an Equipment's equipped one): every such link of an
    #: Aura takes the same creature, which leaves once.
    on_host: bool = False

    #: A fight whose other creature is an opponent's ("fights target creature you don't
    #: control", CR 701.14a): ``whose`` is ``either`` because a creature of YOURS deals
    #: and takes damage in it and may die, not because it may be aimed at your own.
    fights_theirs: bool = False

    #: The target may be a spell on the stack instead ("target spell or nonland
    #: permanent", "target creature or spell"): the link is the permanent's alone.
    or_spell: bool = False
    #: The effect that hands its ability out takes the creature type from its holder
    #: too ("Target creature becomes a Treasure artifact with '...' and loses all other
    #: card types"): the creature is gone whoever uses the ability.
    retyped: bool = False

    #: A bite of more than the creature's power ("deals twice that much damage
    #: instead" — Chocobo Kick, kicked): of no fixed size as any bite is, and it
    #: misses no creature for its size.
    over_power: bool = False

    #: Its target's size is checked after an earlier instruction of the same spell
    #: changed it ("Target creature gets -3/-0 until end of turn. Then if that
    #: creature's power is 0 or less, destroy it"): ``narrowed`` names the size the
    #: creature has before (:func:`_before_its_pump`), and that change makes the kill.
    pumped: bool = False

    #: Of a sweep: the toughness an earlier instruction of the same spell sets on one
    #: target creature each ("Up to one target creature has base power and toughness
    #: 1/1 until end of turn. Up to one other target creature has ... 4/4"): what the
    #: sweep takes besides, and what it spares.
    resized: tuple[int, ...] = ()

    #: Of a sweep: a creature of yours the spell targets deals the damage "to each other
    #: creature" (Waltz of Rage), and takes none.
    spares_dealer: bool = False

    #: The controller of the creature it hits may refuse the damage, for nothing ("That
    #: creature's controller may have this artifact deal 1 damage to it").
    they_may_refuse: bool = False

    #: One of TWO targets whose controllers differ ("two target creatures controlled by
    #: different players" — Run Away Together): with one opponent, one of yours goes
    #: whatever you choose. Read by ``labels.taken_from_you`` alone.
    one_each: bool = False

    #: Damage the targeted creature deals ITSELF, as much as its own power ("and X
    #: damage to itself, where X is its power" — Self-Destruct): it dies of it
    #: whichever creature it is. Read by ``labels.taken_from_you`` alone, and no
    #: part of equality, as ``avoidable`` is not.
    to_itself: bool = field(default=False, compare=False)

    #: Its ability's cost asks {C} (CR 107.4c: colourless mana alone pays it) and the
    #: card brings no source of it: used as often as such a cost was paid
    #: (``ways.colourless_share``).
    colourless: bool = False

    #: What a use gives up as it resolves, a token of yours ("you may sacrifice a token.
    #: When you do, exile target creature": its permanent types), so it takes nothing
    #: without one (``impact._token_of_yours``).
    bought_with: tuple[str, ...] = ()
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None
    #: Whether every cast the card's own copies made had what this link of a spell is
    #: aimed at (``own_casts.had_its_target``), on a board that reads them.
    cast_at: bool = False

    @property
    def past_indestructible(self) -> bool:
        """Whether the route still kills an indestructible creature
        (:data:`PAST_INDESTRUCTIBLE`, CR 702.12b)."""
        return self.route in PAST_INDESTRUCTIBLE


@dataclass(frozen=True)
class DeathWait:
    """One trigger of a card that waits for a creature dying or being sacrificed."""

    card: str
    event: str  # dies | sacrificed | exploited | leaves (unit_leave_waits)
    whose: str  # self | yours | theirs | any
    another: bool
    types: tuple[str, ...]
    #: The subtypes the watched creature has to have ("a nontoken Elemental"):
    #: any one of them. Empty: any creature.
    subtypes: tuple[str, ...] = ()
    #: ``True`` when it watches only tokens ("Whenever a creature token dies"),
    #: ``False`` when only nontokens, ``None`` either.
    tokens: bool | None = None
    #: What else the watched creature has to be, as the filter's own predicate
    #: tags ("a creature you control with a counter on it": ``Counters`` — The
    #: Swarmlord). A link kills a creature; whether that creature meets these
    #: is not a fact of the link, so a body made to die (a token, the card
    #: itself) is no supplier of a narrowed wait.
    narrowed: tuple[str, ...] = ()
    #: ``True`` when only the card's own act sets it off: "When this creature
    #: exploits a creature" (Sidisi's Faithful) fires on its own exploit
    #: ability's sacrifice alone (CR 702.110b).
    by_self: bool = False


def _death_link(
    tree: ConceptTree,
    route: str,
    *,
    whose: str,
    fights_theirs: bool = False,
    over_power: bool = False,
    pumped: bool = False,
    resized: tuple[int, ...] = (),
    spares_dealer: bool = False,
    they_may_refuse: bool = False,
    one_each: bool = False,
    to_itself: bool = False,
    reach: str,
    role: str,
    delivery: str,
    repeatable: bool,
    verb: str,
    rule: str | None = None,
    certain: bool = True,
    tokens_only: bool = False,
    types: tuple[str, ...] = (),
    to: str = "graveyard",
    back: str = "",
    returns: str = "",
    recast: bool = False,
    recast_paid: bool = False,
    bar: str = "",
    place: str = "",
    under: str = "",
    handed_back: bool = False,
    back_if_yours: bool = False,
    transformed: bool = False,
    creature: bool = True,
    amount: int | None = None,
    mana: int | None = None,
    conditional: bool = False,
    own_condition: bool = False,
    pays_beside: int = 0,
    other_colours: tuple[str, ...] = (),
    avoidable: bool = False,
    paid_on_resolution: bool = False,
    follows_option: bool = False,
    condition: str = "",
    condition_reads: tuple[tuple[str, int], ...] = (),
    cast_elsewhere: bool = False,
    each_player: bool = False,
    giver: str = "",
    narrowed: tuple[str, ...] = (),
    spares: tuple[str, ...] = (),
    of_all: bool = False,
    goes_at: tuple[int, ...] = (),
    keeps: int = 0,
    kept_in_all: bool = False,
    keeps_power: int | None = None,
    targets: int = 1,
    any_number: bool = False,
    targets_deeds: bool = False,
    targeted: bool = False,
    amount_x: bool = False,
    one_player: bool = False,
    active_player: bool = False,
    random_target: str = "",
    divided: bool = False,
    per_opponent: bool = False,
    on_host: bool = False,
    bite: bool = False,
    chosen_amount: bool = False,
    x_needed: int = 0,
    counted_amount: bool = False,
    counts: str = "",
    any_size: bool = False,
    by_own_power: bool = False,
    amount_at: tuple[str, int] | None = None,
    amount_least: int = 0,
    creature_narrowed: tuple[str, ...] = (),
    gives_up: bool = False,
    sacrifices: int = 0,
    gives: int = 1,
    lent: bool = False,
    arm: tuple[str, ...] = (),
    spends: tuple[tuple[str, int], ...] = (),
    counter_uses: Uses | None = None,
    branch: tuple[Branch, ...] = (),
    instruction: str = "",
    acts_on: str = "",
    rider: str = "",
    one_combat: bool = False,
    arms_dropped: tuple[str, ...] = (),
) -> DeathLink:
    """A link by ``route``: its rule and certainty from :data:`ROUTES` (a
    keyword row names its own rule); ``certain=False`` makes a certain route
    uncertain, never the reverse."""
    route_rule, route_certain = ROUTES[route]
    return DeathLink(
        card=tree.name,
        route=route,
        rule=rule or route_rule,
        certain=route_certain and certain,
        whose=whose,
        fights_theirs=fights_theirs,
        over_power=over_power,
        pumped=pumped,
        resized=resized,
        spares_dealer=spares_dealer,
        they_may_refuse=they_may_refuse,
        one_each=one_each,
        to_itself=to_itself,
        reach=reach,
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb=verb,
        tokens_only=tokens_only,
        types=types or (("Creature",) if creature else ()),
        to=to,
        back=back,
        returns=returns,
        recast=recast,
        recast_paid=recast_paid,
        bar=bar,
        place=place,
        under=under,
        handed_back=handed_back,
        back_if_yours=back_if_yours,
        transformed=transformed,
        creature=creature,
        amount=amount,
        mana=mana,
        conditional=conditional,
        own_condition=conditional and own_condition,
        pays_beside=pays_beside,
        other_colours=other_colours,
        avoidable=avoidable,
        paid_on_resolution=paid_on_resolution,
        follows_option=follows_option,
        condition=condition if conditional else "",
        condition_reads=condition_reads if conditional else (),
        cast_elsewhere=cast_elsewhere,
        each_player=each_player,
        giver=giver,
        narrowed=narrowed,
        spares=spares,
        of_all=of_all,
        goes_at=goes_at,
        keeps=keeps,
        kept_in_all=kept_in_all,
        keeps_power=keeps_power,
        targets=targets,
        any_number=any_number,
        targets_deeds=targets_deeds,
        targeted=targeted,
        amount_x=amount_x,
        one_player=one_player,
        active_player=active_player,
        random_target=random_target,
        divided=divided,
        per_opponent=per_opponent,
        on_host=on_host,
        bite=bite,
        chosen_amount=chosen_amount,
        x_needed=x_needed,
        counted_amount=counted_amount,
        counts=counts,
        any_size=any_size,
        by_own_power=by_own_power,
        amount_at=amount_at,
        amount_least=amount_least,
        creature_narrowed=creature_narrowed,
        gives_up=gives_up,
        sacrifices=sacrifices,
        gives=gives,
        lent=lent,
        arm=arm,
        spends=spends,
        counter_uses=counter_uses,
        branch=branch,
        instruction=instruction,
        acts_on=acts_on,
        rider=rider,
        one_combat=one_combat,
        arms_dropped=arms_dropped,
    )


#: The player a build of the links is for (``terms.Share``), named here so
#: the numbers, the labels and the need pages reach the record only through
#: the link modules.
Share = terms.Share


def _condition(unit: AbilityUnit, node: object) -> str:
    """``boosts._condition`` (the signature of the condition gating ``node``),
    read at call time: ``boosts`` imports this module."""
    from mtg_utils._analysis.links import boosts

    return boosts._condition(unit, node)  # noqa: SLF001


def _condition_reads(unit: AbilityUnit, node: object) -> tuple[tuple[str, int], ...]:
    """``boosts._condition_reads`` (what that condition reads), read at call
    time: ``boosts`` imports this module."""
    from mtg_utils._analysis.links import boosts

    return boosts._condition_reads(unit, node)  # noqa: SLF001


def _always_sacrifices(cost: object) -> bool:
    """Whether paying ``cost`` (phase's record of one) sacrifices a permanent whichever
    way it is paid: a ``Sacrifice``; a cost of parts one of which does; a choice
    (``Choice``, ``OneOf``) each of whose ways does ("sacrifice a creature or
    sacrifice a modified creature" — Lethal Throwdown)."""
    if not isinstance(cost, dict):
        return False
    ways = cost.get("costs") or cost.get("data") or ()
    ways = ways if isinstance(ways, list) else [ways]
    if cost.get("type") in ("Choice", "OneOf"):
        return bool(ways) and all(map(_always_sacrifices, ways))
    return cost.get("type") == "Sacrifice" or any(map(_always_sacrifices, ways))


def _cast_with_no_sacrifice(tree: ConceptTree) -> bool:
    """Whether the face can be cast with no permanent sacrificed to its additional cost
    (CR 601.2b), read off its phase record, whose ``additional_cost`` keeps the choice
    the tree's cost concepts lay flat: an optional one (``Optional``, ``Kicker``), or
    one with another way to pay it ("sacrifice a creature or pay {3}{B}" — Eaten
    Alive)."""
    name = tree.name.strip().casefold()
    return any(
        cost.get("type") in ("Optional", "Kicker") or not _always_sacrifices(cost)
        for rec in phase_records_for(tree.oracle_id)
        if str(rec.get("name") or "").strip().casefold() == name
        and isinstance(cost := rec.get("additional_cost"), dict)
    )


def _avoidable(found: terms.Site, read: dict, share: terms.Share | None) -> bool:
    """:attr:`DeathLink.avoidable`: the record's own answer (``terms.avoidable``), or
    what the record leaves out: a number of permanents that can be none ("up to one
    other target permanent", "any number of creatures": ``reads.
    effect_targets_optional``, a count ``UpTo``), or a cost of casting the spell the
    card can be cast without (:func:`_cast_with_no_sacrifice`)."""
    root, node = read.get("root"), read.get("node")
    if terms.avoidable(found, share=share):
        return True
    if node is not None and (
        tag_of(getattr(node, "count", None)) == "UpTo"
        or (root is not None and effect_targets_optional(root, node))
    ):
        return True
    paid = found.terms.payments.get(found.key)
    return (
        paid is not None and paid.when == "cast" and _cast_with_no_sacrifice(found.tree)
    )


def _record_facts(
    found: terms.Site | None, read: dict, *, share: terms.Share | None = None
) -> dict[str, Any]:
    """A leave link's condition, decider, resolving-cost and outcome facts
    (``conditional``, ``own_condition``, ``cast_elsewhere``, ``certain`` as
    ``decided`` turned over, ``sacrifices``, ``spends`` and ``counter_uses``
    given up as it resolves, ``branch``, a mode chosen at random among its
    outcomes): the terms record's at the key
    of the instruction it is built from (``links.terms``' views, the
    design's §4.3), with removal's departures from it
    (:func:`legacy.death_facts`, the rows of ``legacy.DEATH``), as keyword
    arguments of :func:`_death_link`. A link
    with no record at its key raises: it is a root the record's builder does
    not walk (the design check's change 8: every link has a record, no
    legacy path), and any default would be a fact read from nothing. No card
    of the whole pool hits it (``impact/terms-4/loose.py``). Read on
    ``share``, the player the build is for (:func:`leave_links`)."""
    if found is None:
        msg = f"a leave link ({read.get('via')}) with no terms record"
        raise LookupError(msg)
    facts = legacy.death_facts(legacy.DeathRead(site=found, **read), share=share)
    unit, node = read.get("unit"), read.get("node")
    known = unit is not None and node is not None
    return {
        "conditional": facts["conditional"],
        "own_condition": facts["own_condition"],
        **(_beside_the_cast(unit, node, waits=facts["conditional"]) if known else {}),
        "avoidable": _avoidable(found, read, share),
        "paid_on_resolution": terms.paid_on_resolution(found, share=share),
        "follows_option": terms.follows_an_option(found, share=share),
        # what the condition is, for the quick pass's OUT kinds (no value reads it)
        "condition": _condition(unit, node) if known else "",
        "condition_reads": _condition_reads(unit, node) if known else (),
        "cast_elsewhere": facts["cast_elsewhere"],
        "certain": not facts["decided"]
        or (unit is not None and moves_it_either_way(unit.node, node)),
        "sacrifices": facts["sacrifices"],
        "spends": facts["spends"],
        "counter_uses": facts["counter_uses"],
        "branch": facts["branch"],
        "instruction": terms.place_of(found.tree, node) if node is not None else "",
        "acts_on": terms.acts_on(found.tree, node) if node is not None else "",
    }


#: Filter predicates that say whose or where a permanent is, or that it is not
#: the card itself: read as their own facts, no narrowing of what it can be.
_NOT_NARROWING: frozenset[str] = frozenset(
    {"Another", "Owned", "InZone", "EnchantedBy", "EquippedBy", "AttachedTo"}
)


#: "Target creature other than enchanted creature", as a narrowing token.
ALL_BUT_ITS_HOST = "Not:host"
#: What names the creature the card itself is on.
_ON_ITS_HOST = frozenset({"EnchantedBy", "EquippedBy"})


def _spares_commanders(prop: object) -> bool:
    """Whether a filter predicate leaves out only the commanders ("except for
    commanders", "noncommander creature"): no narrowing. A limited game has none (CR
    903.3: a designation of a Commander deck's card); on Brawl and Commander it spares
    one permanent a player at most, and the numbers read the group whole there too
    (HIGH by it, digest G743 (7))."""
    return tag_of(prop) == "Not" and (
        tag_of(getattr(prop, "prop", None)) == "IsCommander"
    )


def _all_but_its_host(prop: object) -> bool:
    """Whether a filter predicate leaves out only the creature the card itself is on
    ("target creature other than enchanted creature"): one permanent, as "another" does,
    and no kind the rest must be."""
    return tag_of(prop) == "Not" and (
        tag_of(getattr(prop, "prop", None)) in _ON_ITS_HOST
    )


#: The narrowing of a creature by the kind it fought, and what its partner must be:
#: ``BlockPartner:HasSupertype:Legendary``.
PARTNER = "BlockPartner"


def _host_token(prop: object) -> str | None:
    """What an Aura or Equipment has to be on, where that leaves some of them out
    ("target Aura attached to a land" - Savaen Elves: ``AttachedTo:Land``; "to a
    creature you control" - Miracle Worker); ``None`` for "attached to a creature" or
    "to a permanent", which nearly every one is (stated), and for one object named
    before."""

    held = getattr(prop, "to", None) if tag_of(prop) == "AttachedTo" else None
    kind = getattr(held, "filter", None) if tag_of(held) == "Host" else None
    if tag_of(kind) != "Typed":
        return None
    asks = [*filter_core_types(kind), *_narrowing(kind)]
    if whose := getattr(kind, "controller", None):
        asks.append(whose if isinstance(whose, str) else tag_of(whose) or "")
    return (
        None
        if len(asks) == 1 and asks[0] in _HOSTS
        else ":".join(["AttachedTo", *asks])
    )


#: What nearly every Aura or Equipment on the battlefield is on.
_HOSTS = ("Creature", "Permanent")


#: The states in combat a "non" in front of them asks the other way round.
_IN_THE_FIGHT = frozenset({"Attacking", "Blocking"})


def _narrowing_token(prop: object) -> str:
    """One filter predicate as a token: its tag, with the colour, keyword or
    supertype it names, or the comparison it makes; a counter comparison with
    the counter's kind ("each nonland permanent without a fate counter on it"
    — Oblivion Stone: ``Counters:EQ:0:fate``)."""
    tag = tag_of(prop) or ""
    if isinstance(what := getattr(prop, "attacked", None), str):
        return f"{tag}{what}"  # a battle, and no other attacker (OUR slot)
    kind = partner_kind(prop)
    if kind is not None:
        # "that blocked or was blocked by a legendary creature this turn" (You Cannot
        # Pass!): what is asked of its partner, never of the creature itself
        return f"{PARTNER}:{'&'.join(_narrowing(kind))}"
    if tag == "Not" and tag_of(getattr(prop, "prop", None)) == "InTrackedSet":
        # "Choose up to one creature. Destroy the rest." (Duneblast): all but
        # the one its player chose (phase's ``Not{InTrackedSet}``)
        return "Not:chosen"
    if tag == "Not" and (state := tag_of(getattr(prop, "prop", None))) in _IN_THE_FIGHT:
        # "target nonattacking creature" (Alarum), its state now and no kind it is
        return f"Non:{state}"
    if _all_but_its_host(prop):
        return ALL_BUT_ITS_HOST
    if (
        tag == "SharesQuality"
        and getattr(prop, "reference", None) is None
        and getattr(prop, "relation", None) == "DoesNotShare"
    ):
        # "with different names" (Behold the Sinister Six!): a limit on the choice as a
        # whole, of no one card
        return f"NoTwoAlike:{getattr(prop, 'quality', '')}"
    if tag == "Total":
        # a bound over the targets together: ``TotalManaValue:LE:4``
        tag = f"Total{getattr(prop, 'property', '')}"
    if tag == "ManaValueParity":
        # "with even mana value" (Desecrate Reality): ``ManaValueParity:Even``;
        # a parity the player picks ("Choose odd or even" — Extinction Event):
        # ``ManaValueParity:Chosen``
        parity = getattr(prop, "parity", None)
        value = getattr(parity, "value", None)
        return f"{tag}:{value if tag_of(parity) == 'Fixed' else 'Chosen'}"
    for field_name in ("color", "value"):
        named = getattr(prop, field_name, None)
        if isinstance(named, str):
            return f"{tag}:{named}"
    comparator = getattr(prop, "comparator", None)
    number = getattr(getattr(prop, "value", None), "value", None)
    if number is None:
        number = getattr(getattr(prop, "count", None), "value", None)
    plain = getattr(prop, "count", None)
    if number is None and isinstance(plain, int):
        # a plain count ("that's one or more colors" — Ugin, the Spirit Dragon:
        # ``ColorCount{GE, count: 1}``)
        number = plain
    if isinstance(comparator, str) and not isinstance(number, int):
        # a comparison with the X the player picks ("Destroy target creature
        # with mana value X" — Disembowel): ``Cmc:EQ:X``; with a number
        # counted off the board ("mana value equal to the number of slime
        # counters" — Necroplasm): ``Cmc:EQ:counted``
        stat = getattr(prop, "stat", None)
        bound = getattr(prop, "value", None)
        qty = getattr(bound, "qty", None) or getattr(
            getattr(bound, "inner", None), "qty", None
        )
        picked = tag_of(qty) == "Variable" and getattr(qty, "name", None) == "X"
        # a bound its player picks: a number they choose ("Choose a number
        # between 0 and 10. Destroy all creatures with power greater than or
        # equal to the chosen number" — Expel the Interlopers), the power of
        # a creature they target (Fell the Mighty); one of a resource paid
        # as it resolves (Wrath of the Skies' energy: ``paid``)
        chosen = tag_of(qty) == "ChosenNumber"
        target = (
            tag_of(qty) == "Power" and tag_of(getattr(qty, "scope", None)) == "Target"
        )
        if target and getattr(bound, "offset", None) == 1 and comparator == "GE":
            # "power greater than that creature's power" (Fell the Mighty):
            # one more than it, or more
            comparator = "GT"
        value = (
            "X"
            if picked
            else "chosen"
            if chosen
            else "target"
            if target
            else "paid"
            if tag_of(qty) == "EventContextAmount"
            else "counted"
        )
        return f"{stat if isinstance(stat, str) else tag}:{comparator}:{value}"
    if isinstance(comparator, str) and isinstance(number, int):
        stat = getattr(prop, "stat", None)
        token = f"{stat if isinstance(stat, str) else tag}:{comparator}:{number}"
        kind = getattr(getattr(prop, "counters", None), "data", None)
        return f"{token}:{kind}" if isinstance(kind, str) else token
    return tag


def _arms(filt: object) -> list[object]:
    """The arms of an ``Or`` or an ``And``. Of "target nonland permanent or suspended
    card" (Venser's Diffusion) the permanent alone: the card in exile beside it is none,
    and narrows none (CR 702.62b); nor is a spell on the stack ("target spell or nonland
    permanent", Sink into Stupor). Arms that all lie in a graveyard stay (Dance of the
    Manse)."""
    arms = list_field(filt, "filters")
    here = [
        arm
        for arm in arms
        if all(
            getattr(prop, "zone", None) == "Battlefield"
            for prop in list_field(arm, "properties")
            if tag_of(prop) == "InZone"
        )
        and not any(tag_of(node) == "StackSpell" for node in iter_typed_nodes(arm))
    ]
    return here if here and tag_of(filt) == "Or" else arms


def _arms_dropped(filt: object) -> tuple[str, ...]:
    """The core types of the arms of an ``Or`` filter (at any depth) whose own
    narrowing :func:`_narrowing` drops in flattening it: an arm asking a token
    the flattened narrowing does not hold ("target artifact, enchantment, or
    nonbasic land": the land arm's ``NotSupertype:Basic``); ``""`` for such an
    arm that names no core type. ``()`` where nothing is dropped."""
    tag = tag_of(filt)
    if tag not in ("Or", "And"):
        return ()
    flat = set(_narrowing(filt))
    out: list[str] = []
    for arm in _arms(filt):
        own = set(_narrowing(arm))
        if tag == "Or" and own - flat:
            out.extend(filter_core_types(arm) or ("",))
        out.extend(_arms_dropped(arm))
    return tuple(dict.fromkeys(out))


def _narrowing(filt: object) -> tuple[str, ...]:
    """What else a filter asks of the permanent it names
    (:attr:`DeathLink.narrowed`): its predicates and its "non-" and subtype
    words. An ``Or`` narrows by what every arm asks, and where each arm asks
    something different, by one ``Either`` token naming each arm's ("target
    attacking or blocking creature" — Kjeldoran Javelineer:
    ``Either:Attacking|Blocking``). Arms apart in attacking and blocking keep that
    token beside what every arm asks ("attacking or blocking creature with power 3
    or less" - Puncturing Light)."""
    tag = tag_of(filt)
    if tag in ("Or", "And"):
        arms = [set(_narrowing(arm)) for arm in _arms(filt)]
        if not arms:
            return ()
        joined = set.intersection(*arms) if tag == "Or" else set.union(*arms)
        if tag == "Or" and not joined and all(arms):
            one = sorted({min(arm) for arm in arms})
            return (f"Either:{'|'.join(one)}",) if len(one) > 1 else tuple(one)
        if (
            tag == "Or"
            and all(arm - joined for arm in arms)
            and set().union(*arms) - joined == {"Attacking", "Blocking"}
        ):
            joined.add("Either:Attacking|Blocking")
        return tuple(sorted(joined))
    if tag != "Typed":
        return ()
    tokens = {
        _narrowing_token(prop)
        for prop in list_field(filt, "properties")
        if tag_of(prop) not in _NOT_NARROWING
        and not _spares_commanders(prop)
        # "destroy all OTHER creatures", than the tokens it just made (Martial Coup)
        and not (
            tag_of(prop) == "DistinctFrom"
            and tag_of(getattr(prop, "reference", None)) == "LastCreated"
        )
    }
    tokens.update(filter(None, map(_host_token, list_field(filt, "properties"))))
    words = getattr(filt, "type_filters", None) or ()
    for word in words:
        if isinstance(word, MirrorVariant):
            token = _type_word_token(word)
            if token:
                tokens.add(token)
    if "Creature" in words:
        # "target artifact creature" (Arcum Dagsson): one object of both
        # types, so a creature that is also the other type
        tokens.update(
            f"Type:{word}"
            for word in words
            if isinstance(word, str) and word in ("Artifact", "Enchantment", "Land")
        )
    return tuple(sorted(tokens))


def _creature_narrowing(filt: object) -> tuple[str, ...]:
    """What an "or" of targets asks of the CREATURES it names (at any depth), where that
    is more than :func:`_narrowing` keeps (:attr:`DeathLink.creature_narrowed`): what
    every arm that names a creature asks, and an ``Either`` of what they ask apart. An
    arm's "except ..." (a bare ``Not``) narrows nothing (Everything Comes to Dust), and
    arms apart only in attacking and blocking add no ``Either`` ("attacking or
    blocking creature" - Puncturing Light): the number reads that kind below
    "attacking" alone."""
    if tag_of(filt) != "Or":
        return ()

    def leaves(one: object) -> list[object]:
        if tag_of(one) != "Or":
            return [one]
        return [leaf for arm in list_field(one, "filters") for leaf in leaves(arm)]

    arms = [
        set(_narrowing(arm)) - {"Not"}
        for arm in leaves(filt)
        if filter_can_name_creature(arm, self_is_creature=False) is True
    ]
    if not arms:
        return ()
    joined = set.intersection(*arms)
    apart = sorted({min(arm - joined) for arm in arms if arm - joined})
    combat = set().union(*arms) - joined <= {"Attacking", "Blocking"}
    if len(arms) > 1 and all(arm - joined for arm in arms) and not combat:
        joined.add(f"Either:{'|'.join(apart)}")
    found = tuple(sorted(joined))
    return () if set(found) <= set(_narrowing(filt)) else found


def _type_word_token(word: MirrorVariant) -> str:
    """A filter's type word as a narrowing token: ``Subtype:Goblin``,
    ``Non:Land``; a list of subtypes any one of which will do ("an Assassin,
    Mercenary, Pirate, Rogue, or Warlock" — Rakish Crew: phase's ``AnyOf``) as
    one ``Subtype`` token naming each (``Subtype:Assassin|Mercenary|…``); ``""``
    for a list the token can't say, and for one with "creature" in it ("each
    permanent you control that's a creature or Vehicle" — Ao, the Dawn Sky): it
    leaves no creature out, and the numbers count creatures (LOW by the Vehicles)."""
    inner = word.inner
    if word.key == "AnyOf" and isinstance(inner, list) and "Creature" in inner:
        return ""
    if word.key == "AnyOf":
        names = [
            part.inner
            for part in (inner if isinstance(inner, list) else ())
            if isinstance(part, MirrorVariant)
            and part.key == "Subtype"
            and isinstance(part.inner, str)
        ]
        return f"Subtype:{'|'.join(names)}" if names else ""
    if isinstance(inner, MirrorVariant):
        inner = inner.inner
    return f"{word.key}:{inner}" if isinstance(inner, str) else ""


#: The filter controllers that name one player: a sweep of what that player
#: controls takes one player's permanents (:attr:`DeathLink.one_player`).
#: ``ParentTargetController`` is the controller of the object the ability
#: names ("all other creatures its controller controls with the same name as
#: that creature" — Declaration in Stone; "all other nonland permanents that
#: player controls with the same name as that permanent" — Deputy of
#: Detention): a permanent has one controller (CR 110.2).
_ONE_PLAYER: frozenset[str] = frozenset(
    {
        "TargetOpponent",
        "TargetPlayer",
        "ScopedPlayer",
        "DefendingPlayer",
        "TriggeringPlayer",
        "ParentTargetController",
        # the player a clause of the ability declares ("target player and each
        # creature that player controls" - Chandra, Flame's Fury)
        "DeclaredPlayer",
    }
)

#: The field that holds each numbered effect's number.
_AMOUNT_FIELDS: dict[str, str] = {
    "DealDamage": "amount",
    "DamageAll": "amount",
    "Pump": "toughness",
    "PumpAll": "toughness",
    "PutCounter": "count",
    "PutCounterAll": "count",
    "Sacrifice": "count",
}


def _amount(node: object) -> int | None:
    """The fixed number an instruction works with (:attr:`DeathLink.amount`)."""
    field = _AMOUNT_FIELDS.get(tag_of(node) or "")
    if field is None or not isinstance(node, TypedMirrorNode):
        return None
    return abs(amount_factor(node, field)) if has_fixed_count(node, field) else None


def _amount_is_x(node: object) -> bool:
    """Whether an instruction's number is the bare X (phase's ``Variable``
    ``X``), not a share of it or a count (:attr:`DeathLink.amount_x`)."""
    field = _AMOUNT_FIELDS.get(tag_of(node) or "")
    amount = getattr(node, field, None) if field else None
    qty = getattr(amount, "qty", None)
    return (
        tag_of(amount) == "Ref"
        and tag_of(qty) == "Variable"
        and getattr(qty, "name", None) == "X"
    )


def _card_amount(tree: ConceptTree, node: object) -> int | None:
    """:func:`_amount`, or the card's own printed power where the instruction
    deals damage equal to it ("This creature deals damage equal to its power
    to any target" — Spikeshot Goblin): phase's ``Power`` of the ``Source``,
    read off the tree's printed power (a fixed one only); a shrink of -X/-X where X is
    its power the same (Raffine's Silencer). LOW for a card its own text grows."""
    fixed = _amount(node)
    tag = tag_of(node)
    if fixed is not None or tag not in ("DealDamage", "DamageAll", "Pump", "PumpAll"):
        return fixed
    amount: Any = getattr(node, "amount", None)
    if tag in ("Pump", "PumpAll"):
        amount = getattr(getattr(node, "toughness", None), "value", None)
        if getattr(amount, "factor", None) != -1:
            return None
        amount = getattr(amount, "inner", None)
    qty = getattr(amount, "qty", None)
    if (
        tag_of(amount) == "Ref"
        and tag_of(qty) == "Power"
        and tag_of(getattr(qty, "scope", None)) == "Source"
        and isinstance(tree.power, int)
        and tree.power > 0
    ):
        return tree.power
    return None


def _static_amount(sdef: object) -> int | None:
    """The fixed toughness a continuous effect takes away, as a positive
    number; ``None`` where any part of it is counted."""
    values = [
        getattr(mod, "value", None)
        for mod in list_field(sdef, "modifications")
        if tag_of(mod) in ("AddToughness", "AddDynamicToughness")
    ]
    fixed = [value for value in values if isinstance(value, int)]
    return abs(sum(fixed)) if values and len(fixed) == len(values) else None


def _beside_the_cast(unit: AbilityUnit, node: object, *, waits: bool) -> dict[str, Any]:
    """:attr:`DeathLink.pays_beside` and :attr:`DeathLink.other_colours`, of the price
    paid before the instruction ``node`` that ``waits`` for it (``gates.paid_beside``),
    or of the one that keeps what it exiles (``gates.paid_to_keep``)."""
    returned = blink_return(unit.effects, tag_of(getattr(node, "target", None)))
    paid = gates.paid_to_keep(unit, returned) if returned is not None else None
    if paid is None and waits:
        paid = gates.paid_beside(unit, node)
    return (
        {}
        if paid is None
        else {"pays_beside": paid.mana, "other_colours": paid.colours}
    )


def ability_mana(cost: object) -> int:
    """The mana an activated ability's cost asks (CR 202.3's count, an X
    counting 0): its mana leaves' total, 0 for a cost with none ({T})."""
    return sum(
        cost_mana_value(getattr(leaf, "cost", None)) or 0
        for leaf in iter_cost_leaves(cost)
        if tag_of(leaf) == "Mana"
    )


class AbilityCost(NamedTuple):
    """What an activated ability's cost asks past its mana (:func:`ability_cost`)."""

    #: The loyalty cost: +N, 0, -N, -1 for a -X; ``None``: no loyalty ability:
    #: the owner of a loyalty ability's cost (``DeathLink.loyalty``). The
    #: terms record holds only a minus ability's payment, its count (CR 606.4:
    #: the cost is to put loyalty counters on the permanent or remove them;
    #: the record gives up only a removal), and no count for a -X, which is
    #: -1 here (15 leave links on 9 Commander-legal cards); no number reads
    #: the record's.
    loyalty: int | None = None
    #: Turns of plussing a minus ability waits; ``None``: never payable.
    loyalty_wait: int | None = 0
    #: X shards in its mana cost.
    x: int = 0
    #: Whether it can be activated only in a turn its card attacked (boast,
    #: CR 702.142a: "Activate only if this creature attacked this turn").
    attacked: bool = False


def ability_cost(tree: ConceptTree, unit: AbilityUnit) -> AbilityCost:
    """What an activated ability's cost asks past its mana: its loyalty cost,
    how many turns of the walker's best plus ability a minus cost waits
    before the walker can pay it (CR 306.5b: it enters with its printed
    loyalty), and the X shards in its mana cost."""
    loyalty: int | None = None
    x = 0
    loyalty_x = False
    for cnode in unit.costs:
        for leaf in iter_cost_leaves(cnode.node):
            cost = _loyalty_cost(leaf)
            if cost is not None:
                loyalty = cost
                loyalty_x = loyalty_is_x(leaf)
            elif tag_of(leaf) == "Mana":
                shards = getattr(getattr(leaf, "cost", None), "shards", None)
                if isinstance(shards, (list, tuple)):
                    x += sum(1 for shard in shards if shard == "X")
    wait: int | None = 0
    paid, ultimate = 1, True
    if loyalty is not None and loyalty < 0 and tree.card_loyalty:
        # A walker whose loyalty the face doesn't print (an X — Dakkon, Shadow
        # Slayer —, a back face that keeps the counters it transformed with —
        # Garruk, the Veil-Cursed —, one that enters with counters counted —
        # Jeska, Thrice Reborn) is read as able to pay a minus as it arrives.
        short = -loyalty - tree.card_loyalty
        costs = [
            cost
            for other in tree.units
            if other.kind == "Activated"
            for cnode in other.costs
            for leaf in iter_cost_leaves(cnode.node)
            if (cost := _loyalty_cost(leaf)) is not None
        ]
        plus = max([0, *costs])
        ultimate = loyalty <= min(costs, default=loyalty)
        if short <= 0 and not loyalty_x:
            paid = tree.card_loyalty // -loyalty
        if short > 0:
            wait = -(-short // plus) if plus > 0 else None
    attacked = any(
        tag_of(getattr(getattr(r, "data", None), "inner", None))
        in terms.ATTACK_RESTRICTIONS
        for r in list_field(unit.node, "activation_restrictions")
    )
    if loyalty is not None and loyalty < 0:
        loyalty = LoyaltyCost(loyalty, paid, ultimate=ultimate)
    return AbilityCost(loyalty=loyalty, loyalty_wait=wait, x=x, attacked=attacked)


def unit_delivery(unit: AbilityUnit, tree: ConceptTree) -> str:
    """How a unit's instructions are delivered."""
    if unit.origin == "trigger":
        return f"triggered:{unit.trigger_event or 'other'}"
    if unit.origin == "ability" and unit.kind == "Activated":
        return "activated"
    if unit.origin == "ability":
        spell = tree.is_type("Instant") or tree.is_type("Sorcery")
        return "spell" if spell else "on_resolution"
    return unit.origin


def _shrinks(tag: str, node: object) -> bool:
    """Whether a pump or a counter lowers toughness: a negative toughness
    (``reads.negative_pt_field``) or a -1/-1 counter."""
    if tag == "SwitchPT":
        return True
    if tag in ("Pump", "PumpAll"):
        return isinstance(node, TypedMirrorNode) and negative_pt_field(
            node, "toughness"
        )
    return isinstance(node, TypedMirrorNode) and counter_kind_any(node) == "M1M1"


def instructions(
    nodes: tuple[ConceptNode, ...],
) -> Iterator[tuple[ConceptNode, TypedMirrorNode]]:
    """Each concept node's typed instruction; a composite cost opened into its
    leaves ("{B}, Sacrifice a creature" is one ``Composite`` node)."""
    for cnode in nodes:
        if cnode.role == "cost":
            for leaf in iter_cost_leaves(cnode.node):
                yield cnode, leaf
        else:
            yield cnode, cnode.node


def host_side(tree: ConceptTree, affected: object) -> str | None:
    """Whose the creature an Equipment or Aura is attached to is, when the
    filter names it: an Equipment's is yours (CR 702.6a: equip attaches it to
    "target creature you control"; another effect or a change of control can
    move it, which this read doesn't follow); an Aura's is the side its printed
    enchant restriction names ("Enchant creature you control"), else ``None``
    (CR 303.4a: its target is defined by its enchant ability). ``affected``
    is a filter, or :data:`_ATTACHED` for the permanent the card is or was
    attached to."""
    attached = tag_of(affected) == "AttachedTo" or affected is _ATTACHED
    preds = set(filter_predicates(affected)) if affected is not _ATTACHED else set()
    if "EquippedBy" in preds or (attached and "Equipment" in tree.card_subtypes):
        return "yours"
    if "EnchantedBy" in preds or attached:
        return _SIDES.get(filter_controller(tree.card_enchant_filter) or "")
    return None


def _holder_side(
    tree: ConceptTree, holder: object, unit: AbilityUnit | None = None
) -> str:
    """Whose the permanent holding an ability the card hands out is: the card
    itself, or a token it made, yours; a filter's by :func:`host_side` (an
    Equipment's creature, an Aura's by its enchant restriction), yours where
    it names only permanents you own ("Commander creatures you own have …" —
    Cultist of the Absolute; :func:`_owned_by_you`, CR 110.2), else by the
    filter's controller, any player's where it names none ("All creatures
    have …")."""
    if tag_of(holder) not in _FILTERS or _owned_by_you(holder):
        return "yours"
    return host_side(tree, holder) or _side(filter_controller(holder, unit), "either")


#: A side read from a holder's point of view (the keys) as the card's
#: controller sees it, where the holder is another player's.
_ANOTHER_PLAYERS_VIEW: dict[str, str] = {"yours": "theirs", "theirs": "either"}


def _held_by(whose: str, holder: str) -> str:
    """``whose`` read as the holder's controller's (CR 109.5: "you" in an
    ability is its controller; CR 603.3a: a triggered ability's controller is
    its source's), as the card's controller sees it: unchanged where the
    holder is yours; any player's where it can be anyone's; where it is
    another player's, their own permanent is another player's to you and
    their opponents' anyone's (you among them)."""
    if holder == "yours" or whose == "self":
        return whose
    if holder == "either":
        return "either"
    return _ANOTHER_PLAYERS_VIEW.get(whose, whose)


def _holder_giver(
    tree: ConceptTree, holder: object, unit: AbilityUnit | None = None
) -> str:
    """Who gives a permanent up where an ability the card hands out has its
    own controller do it (``reads.edict_giver``'s ``holder``): the holder's
    controller (CR 109.5, 603.3a). The creature an Aura enchants is a
    permanent the Aura's controller targeted (CR 303.4a: "An Aura spell
    requires a target"), so its controller is ``chosen`` ("Enchanted creature
    has 'At the beginning of your upkeep, sacrifice a creature.'" — Inevitable
    End); a holder another player controls is theirs (``opponents``), any
    player's ``each``; yours, none."""
    side = _holder_side(tree, holder, unit)
    if (
        side == "either"
        and "Aura" in tree.card_subtypes
        and (tag_of(holder) == "AttachedTo" or names_attached_object(holder))
    ):
        return GIVER_CHOSEN
    return {"theirs": GIVER_OPPONENTS, "either": GIVER_EACH}.get(side, "")


def _itself(unit: AbilityUnit, node: object) -> object | None:
    """The card itself, where a trigger watches it, or asks about it, and nothing else
    an "it" could name: "When this creature deals combat damage to a player, return it
    to its owner's hand"; "if this creature didn't enter the battlefield this turn,
    return it"; "whenever Fortune attacks while saddled, ... exile it". The trigger
    names no other object (the creature it blocks), and nothing but a payment, or the
    wait it is handed to, goes before ``node`` in its line (a card put there, or chosen,
    is "that card")."""
    trigger = unit.node
    before = itertools.takewhile(
        lambda one: one is not node, (c.node for c in unit.effects)
    )
    if (
        unit.origin != "trigger"
        or list_field(getattr(trigger, "valid_target", None), "type_filters")
        or {tag_of(one) for one in before} - {"PayCost", "CreateDelayedTrigger"}
    ):
        return None
    watched = [getattr(trigger, at, None) for at in ("valid_card", "valid_source")]
    asked = getattr(trigger, "condition", None)
    named = [one for one in watched if one not in (None, MISSING)]
    if named and _watches_itself(unit):
        named = [n for n in iter_typed_nodes(named[0]) if tag_of(n) == "SelfRef"]
    named = named or [n for n in iter_typed_nodes(asked) if tag_of(n) == "SelfRef"]
    return named[0] if named and tag_of(named[0]) == "SelfRef" else None


def _link(
    tree: ConceptTree,
    node: TypedMirrorNode,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
    unit: AbilityUnit | None = None,
    root: object = None,
    cnode: ConceptNode | None = None,
    leaves: bool = False,
    holder: object = _THE_CARD,
    mana: int | None = None,
    made: _Made | None = None,
    share: terms.Share | None = None,
    granted: AbilityUnit | None = None,
) -> DeathLink | None:
    """The death link one instruction makes, if any; with ``leaves``, the link
    of any instruction that moves a permanent off the battlefield, whatever its
    type and wherever it goes (:func:`leave_links`). ``cnode`` is the tree's own
    reading of the node: its subject and scope stand in where the filter is a
    back-reference ("it") the filter read can't place, and an overlay stage's
    corrected scope (``reads.corrected_scope``) anywhere; ``root`` is the
    ability whose wrappers name who acts and who decides; ``made`` is what an
    earlier instruction of the same ability made or put onto the battlefield,
    which a reference to it names (:data:`_MADE_REFERENCES`). ``granted`` is
    the unit of a trigger the card hands out (``core.trigger_def_unit``), read
    only for which player its instruction names: who sacrifices and the player
    its combat damage was dealt to (its other reads keep no unit: the
    backlog)."""
    tag = tag_of(node) or ""
    routed = EFFECT_ROUTES.get(tag) or (LEAVE_ROUTES.get(tag) if leaves else None)
    if routed is None:
        return None
    route, reach = routed
    if route == "legend":
        return _legend_link(
            tree,
            node,
            role,
            delivery=delivery,
            repeatable=repeatable,
            unit=unit,
            share=share,
        )
    if route == "shrink" and not _shrinks(tag, node):
        return None
    target = getattr(node, "sacrifice_filter", None) or getattr(node, "target", None)
    recipient = getattr(node, "recipient", None)
    told = False  # its creature is a target chosen before it, or beside its sources
    if tag == "EachSourceDealsDamage" and tag_of(recipient) == "Shared":
        # "Each Wolf tapped this way deals damage equal to its power to target
        # creature" (Master of the Wild Hunt): many sources, one creature
        target, reach = getattr(recipient, "data", None), "one"
        if unit is not None and tag_of(target) in _IT:
            target = named_object(unit, node) or target
            told = True
    elif tag == "EachSourceDealsDamage" and tag_of(recipient) == "Itself":
        # "Each creature deals damage to itself equal to its power" (Solar Blaze): a
        # sweep of the sources
        target = getattr(node, "sources", None)
    elif tag == "EachDealsDamageEqualToPower":
        # "Up to two target creatures you control each deal damage equal to their power
        # to target creature" (Allies at Last): the targets it counts are the sources
        target, reach, told = recipient, "one", True
    if (
        made is not None
        and tag_of(target) in _MADE_REFERENCES
        and _names_the_made(made, tag, target)
    ):
        return _made_link(
            tree,
            node,
            made,
            route,
            reach,
            role,
            delivery=delivery,
            repeatable=repeatable,
            unit=unit,
            root=root,
            leaves=leaves,
            mana=mana,
            share=share,
        )
    group = (
        _chosen_before(unit, node)
        if unit is not None
        and root is not None
        and effect_owner_reads_chosen_group(root, node)
        else None
    )
    if group is None and unit is not None and tag_of(target) == "TrackedSet":
        # "Destroy up to one Equipment attached to that creature" (Light of
        # Judgment): phase types the choice as a ``ChooseObjectsIntoTrackedSet``
        # and the destroy as a mass verb over the set it fills: the objects
        # its player chose, of the choice's filter, no sweep
        group = chosen_filter(chosen_into_the_set(unit, node))
    if group is not None:
        # "Choose target creature you own … Return each chosen creature to
        # your hand" (The Eagles Are Coming!): phase types the return as a
        # mass verb over every creature that reads the group the choice made
        # (``reads_chosen_group``): the chosen targets, no sweep
        target = group
    looped = looped_population(unit, node)
    if looped is not None:
        # "For each creature, its controller sacrifices it unless they pay X
        # life" (Killing Wave): the "it" is each object of the population the
        # ability repeats over, every one of them
        target = looped
    population = (
        _population_before(unit, node)
        if unit is not None and tag_of(target) == "TrackedSet"
        else None
    )
    if population is not None:
        # "Each creature with mana value X or less loses all abilities until
        # end of turn. Destroy those creatures." (Day of Black Sun): "those"
        # are every creature the effect before it applies to
        target = population
    choice = (
        just_chosen(unit, node)
        if route in _ACTS_ON_THE_CHOSEN
        and unit is not None
        and tag_of(target) == "TrackedSet"
        else None
    )
    choosers = player_scope_tag(effect_wrapper_field(root, choice, "player_scope"))
    if choice is not None and choosers in (None, "Opponent"):
        # "Choose two target creatures controlled by different players. Return
        # those creatures to their owners' hands." (Run Away Together): "those"
        # are the objects the choice names, targets its player declares (CR
        # 601.2c), or one each opponent picks of their own ("Each opponent
        # chooses a creature …" — Summon: Valefor). Each player's own choice
        # (Planar Overlay's lands, one of each type) stays unread
        target, told = getattr(choice, "target", None), choosers is None
    target = _fought(unit, node, target)
    an_it = unit is not None and tag_of(target) in _IT
    if an_it:
        # "Target creature gets +2/+0 … deals 2 damage to that creature"
        # (Burning Cloak): the object the "it" names, where the chain says.
        target = named_object(unit, node) or target
        # "... at end of combat, exile it ..., then return those cards" (Fortune): the
        # exile the delayed trigger makes, never one before the wait (Towershell)
        before = itertools.takewhile(
            lambda one: one is not node, (c.node for c in unit.effects)
        )
        later = getattr(node, "destination", "") == "Exile" and any(
            tag_of(one) == "CreateDelayedTrigger" for one in before
        )
        if (tag == "Bounce" or later) and tag_of(target) in _IT:
            target = _itself(unit, node) or target
    target = _the_permanent_or_player(unit, node, target)
    held = False
    if (
        holder is not _THE_CARD
        and tag_of(target) == "SelfRef"
        and tag_of(holder) != "SelfRef"
    ):
        # "This" in an ability the card hands out is whatever holds it:
        # "Treasures you control have '{T}, Sacrifice this artifact: …'"
        # (Goldspan Dragon) sacrifices a Treasure, never the card. A holder
        # that is no filter (a token just made, an "it") the read can't type,
        # save a soulbond pair: the card and the creature paired with it,
        # each a creature you control (CR 702.95a: "for as long as both remain
        # creatures on the battlefield under your control"), read with the
        # card's own types on the holder's side ("each of those creatures has
        # '{1}{U}: Exile this creature, then return it …'" — Deadeye
        # Navigator).
        if tag_of(holder) != _SOULBOND_PAIR:
            if tag_of(holder) not in _FILTERS:
                return None
            target = holder
        held = True
    to = "graveyard"
    if route == "move":
        moved = _moves_to(tree, node, target, leaves=leaves, unit=unit)
        if moved is None:
            return None
        to = moved
    if route == "damage" and damage_target_names_a_player(target):
        # "deals 1 damage to target opponent" (Lotleth Giant): a player is
        # dealt the damage and loses that much life (CR 120.3a); no permanent
        # is, whatever else the tree's reading of the node names (the
        # creature cards its amount counts, the creature an "unless" asks for)
        return None
    hit = filter_can_name_creature(target, self_is_creature=tree.is_type("Creature"))
    if tag == "ChooseAndSacrificeRest" and "Creature" in list_field(node, "categories"):
        hit = True  # "sacrifices the rest" by card type (Cataclysm)
    if route == "fight" or (route == "shrink" and tag_of(target) in _BACK_REFERENCES):
        # Only creatures fight (CR 701.14a), and only a creature has a
        # toughness to lower (CR 208.1, 704.5f), whatever names it: flanking's
        # "the blocking creature gets -1/-1" (CR 702.25a) is typed as the
        # trigger's object.
        hit = True
    # The tree's scope for a filter with no controller, or for an "it", is a
    # default and no reading ("target legendary permanent"; "destroy that
    # creature"): only a scope an overlay stage corrected says whose.
    side = (corrected_scope(cnode) or "") if cnode is not None else ""
    event = (
        _event_object(tree, unit, target) if tag_of(target) in _EVENT_OBJECTS else None
    )
    if tag_of(target) == "TrackedSet" and event is None and unit is not None:
        # "Each player chooses a creature they control. Destroy the rest"
        # (Divine Reckoning): the set is of what the choice names, chosen or
        # left over (phase writes both as this set)
        event = _chosen_before(unit, node)
        if hit is None and event is not None:
            hit = filter_can_name_creature(event, self_is_creature=False)
    if hit is None and tag_of(target) in _EVENT_OBJECTS:
        # the trigger's own object, or an "it" no earlier clause names
        hit = _trigger_object_is_creature(tree, unit, node, target, event)
    if hit is None:  # a back-reference, or a filter that can't say
        hit = cnode is not None and "Creature" in cnode.subject
    if route in _CREATURE_ROUTES:
        types: tuple[str, ...] = ("Creature",)
    elif event is _A_CREATURE:
        types = ("Creature",)
    else:
        types = _named_types(tree, node, event or target, cnode)
        if hit and not types:
            types = ("Creature",)  # a creature type alone ("target Rebel")
    # CR 701.8a, 701.21a: only a permanent is destroyed or sacrificed, so an
    # "it" or "those" a wider link can't type still names one ("Destroy each
    # creature chosen this way" — Call to the Void).
    untyped_permanent = route in ("destroy", "sacrifice") and (
        tag_of(target) in _BACK_REFERENCES
    )
    if not hit and not (
        leaves and (types or untyped_permanent) and route not in _CREATURE_ROUTES
    ):
        # No creature: a death link names one, and so do damage, a fight and a
        # toughness reduction; a wider link needs a permanent to name.
        return None
    if reach == "one" and (
        looped is not None
        or population is not None
        or acts_on_a_group(node, unit)
        or sacrifices_every_match(node)
    ):
        reach = "all"
    if reach == "all" and (
        group is not None
        # "For each opponent, choose up to one target creature that player
        # controls. ~ deals X damage to each of those creatures" (Shellshock)
        or choice is not None
        or (looped is None and tag_of(getattr(node, "target", None)) == "ParentTarget")
        # "and all Equipment attached to that creature" (Eaten by Spiders):
        # what is attached to the target, no sweep; "all permanents attached
        # to creatures" (End Hostilities) is attached to every creature
        or _attached_to_an_earlier_object(target)
    ):
        # a mass verb over the targets chosen before it ("Choose any target,
        # then choose another target for each time this spell was kicked.
        # Comet Storm deals X damage to each of them"): the targets, no sweep, but
        # where any number of them may be chosen and each is paid for
        paid_each = unit is not None and every_one_chosen(unit, node) is not None
        reach = "all" if paid_each else "one"
    attached = ATTACHED_OBJECT_PREDICATES & set(filter_predicates(target))
    on_host = (
        tag_of(target) == "AttachedTo"
        or (bool(attached) and _attaches(tree))
        # "that player sacrifices that creature" (Lingering Death): the
        # enchanted creature, read through the Aura's enchant ability
        or (event is not None and event is tree.card_enchant_filter)
    )
    if on_host and reach == "all":
        # "Enchanted creature gets +2/-2" typed as a group (Flowstone
        # Embrace): the one creature the Aura or Equipment is on
        reach = "one"
    if on_host and "Aura" in tree.card_subtypes:
        # the Aura goes with the permanent it takes, once: it is put into
        # its owner's graveyard once the creature it enchants is gone (CR
        # 704.5m: an Aura attached to no object), or goes with it by its own
        # text ("return enchanted creature and all Auras attached to that
        # creature to their owners' hands" — Mark of Eviction)
        repeatable = False
    fights_theirs = False
    if held:
        # the holder's controller pays or acts, whoever that is
        whose = _holder_side(tree, holder, unit)
        if role == "effect" and delivery == "granted:activated":
            # an activated ability handed out to permanents that acts on its
            # holder itself: only that permanent's controller can activate it
            # (CR 602.2), so it leaves by its own controller's choice, never
            # by another player's, and is read as the card's controller's own
            # act on their own permanent, as a cost the holder's controller
            # pays is (Fallen Ideal, below): 'All Slivers have "Pay 2 life:
            # Return this permanent to its owner's hand."' (Hibernation
            # Sliver) removes nothing of an opponent's
            whose = "yours"
    elif tag_of(target) == "SelfRef":
        whose = "self"
    elif route == "sacrifice":
        whose = "yours" if role == "cost" else sacrificing_side(unit or granted, node)
        if whose == "yours" and unit is not None and an_it:
            whose = _sacrificed_it_side(
                unit, node, target, cnode.sacrificed_it if cnode else ""
            )
    elif route == "fight":
        # both creatures are dealt damage (CR 701.14a); a target that is one
        # of yours is yours ("fights another target creature you control" —
        # Golden Guardian)
        whose = _side(filter_controller(target, unit), "") or "either"
        if whose == "theirs":
            whose = "either"  # the creature of yours that fights it may die
            fights_theirs = True
    elif (scoped := chosen_by_a_scoped_player(root, node, target, unit)) is not None:
        # "each opponent chooses a creature they control and exiles it"
        # (Sothera, the Supervoid): phase writes the chooser's "they control"
        # as ``You`` under the wrapper's player scope
        whose = scoped
    elif _owned_by_you(target):
        # "Destroy target permanent you own" (Despotic Scepter): yours
        whose = "yours"
    else:
        whose = (
            _side(filter_controller(target, unit), "")
            or (
                event not in (None, _A_CREATURE) and _side(filter_controller(event), "")
            )
            or _it_side(unit, node, target)
            or _side(side, "either")
        )
    per_opponent = (
        root is not None
        and reach == "one"
        and (
            effect_owner_targets_per_opponent(root, node)
            or (an_it and chosen_per_opponent(root, target))
        )
    ) or (
        choice is not None
        and (choosers == "Opponent" or effect_owner_targets_per_opponent(root, choice))
    )
    if per_opponent and whose == "either":
        whose = "theirs"  # each target "that player controls", an opponent
    if whose == "either" and in_combat_with_the_source(target):
        # the creatures in combat with the card ("all creatures blocked by
        # this creature" — Wall of Nets) are another player's (CR 509.1a: the
        # defending player's creatures block the creatures attacking them)
        whose = "theirs"
    if whose == "either" and _met_by_yours(unit, node, target):
        whose = "theirs"
    if whose == "either" and (
        _the_watched_opponents(unit, target) or _none_of_yours(target)
    ):
        whose = "theirs"
    if whose == "either" and _your_creatures_by_what_they_did(unit, node, target):
        whose = "yours"
    if whose == "either" and _the_damaged_players(unit or granted, target):
        # "Whenever ~ deals combat damage to a player, choose target creature
        # that player controls. The player sacrifices that creature" (Ashling,
        # the Extinguisher): the player it damaged is the one it attacked, an
        # opponent (CR 506.2, 508.1b)
        whose = "theirs"
    if (
        whose == "either"
        and unit is not None
        and tag_of(target) in _EVENT_OBJECTS
        and (tag_of(_watched(unit)) == "AttachedTo" or _unattached_from(unit))
    ):
        # "Whenever equipped creature is dealt damage, destroy it" (Hot Soup):
        # the creature the Equipment or Aura is on (``host_side``), or was on
        # ("Whenever this Equipment becomes unattached from a permanent,
        # destroy that permanent" — Captain's Hook)
        whose = host_side(tree, _ATTACHED) or whose
    if holder is not _THE_CARD and not held and role == "effect":
        # "you" in an ability the card hands out is whoever holds it (CR
        # 109.5, 603.3a): "Enchanted creature has 'At the beginning of your
        # upkeep, sacrifice a creature'" (Inevitable End) is that creature's
        # controller's sacrifice, any player's where the Aura enchants any
        # creature. A cost the holder's controller pays (CR 602.2) is held as
        # the card's controller's: the number has no reading of a cost
        # another player may choose to pay, and would count it as removal
        # ("Enchanted creature has flying and 'Sacrifice a creature: …'" —
        # Fallen Ideal; the backlog).
        side = _holder_side(tree, holder, unit)
        # a spell that hands an attacker of either side "deals combat damage to a
        # player, destroy target artifact that player controls" (Dreadmaw's Ire) is
        # aimed at one of yours: the player it damages is an opponent (CR 506.2)
        if (
            (side, whose) == ("either", "theirs")
            and tree.is_type("Instant")
            and granted is not None
            and combat_damage_to(granted) == "player"
        ):
            side = "yours"
        whose = _held_by(whose, side)
    # who has to give the permanent up where that player picks it (an edict,
    # a forced move: ``reads.edict_giver``); a cost is the payer's own
    giver = (
        edict_giver(
            unit or granted,
            node,
            side=whose,
            root=root,
            target=target,
            one=reach == "one",
            move=route == "move",
            holder=_holder_giver(tree, holder, unit)
            if holder is not _THE_CARD and not held
            else "",
        )
        if role != "cost"
        else ""
    )
    narrowed = () if whose == "self" else _narrowing(event or target)
    if attached and not on_host:
        # "Destroy target enchanted creature" (Ramses Overdark) on a card that
        # is no Aura or Equipment: a creature some Aura or Equipment is on, a
        # narrowing the number has no share for
        narrowed = tuple(sorted({*narrowed, *(f"Attached:{p}" for p in attached)}))
    check = _target_check(root, node) if role == "effect" else None
    pumped = False
    if check is not None:
        # "Tap target permanent. If it's an artifact, destroy it" (Topple the
        # Statue): the instruction takes its target only when it matches the
        # check, so what it takes is what the check names, with no condition
        hit = filter_can_name_creature(check, self_is_creature=False) is True
        types = tuple(filter_core_types(check)) or types
        asked = _narrowing(check)
        before = _before_its_pump(asked, root, node)
        pumped = before != asked
        narrowed = tuple(sorted({*narrowed, *before}))
        if not hit and not leaves:
            return None
    # the active player's on each player's (or opponent's) turn: "destroy
    # target nonartifact creature that player controls" on each player's
    # upkeep (The Abyss), "that player chooses up to two creatures they
    # control, then sacrifices the rest" on each opponent's end step
    # (Archfiend of Depravity: phase's ``TriggeringPlayer``)
    active = (
        unit is not None
        and unit.trigger_event == "phase"
        and (
            (reach == "one" and filter_controller(target) == "ScopedPlayer")
            or (
                root is not None
                and (
                    effect_owner_player_scope(root, node) == "TriggeringPlayer"
                    # "each player who tapped a land for mana this turn": the one
                    # whose turn it is (stated; LOW, a land may be tapped on
                    # another's)
                    or effect_scope_deed(root, node) == "TapLandForMana"
                )
            )
        )
    )
    x_needed = x_needed_of(root, node) if root is not None else 0
    amount = _card_amount(tree, node)
    counted = (
        _amount_count(node, unit, root)
        if route in ("damage", "shrink")
        and amount is None
        and not (tag_of(node) == "DealDamage" and _dealt_by_one_named(node))
        # each creature's own power is no count of anything (Solar Blaze)
        and tag_of(getattr(node, "recipient", None)) != "Itself"
        else None
    )
    if reach == "one" and _one_damage_each(node):
        counted = "creatures"
    floor = _count_floor(root, node) if counted == "" else 0
    any_size = False
    if route in ("damage", "shrink") and amount is None and not counted and not floor:
        if _power_of_yours(node, reach):
            # as Nibelheim Aflame's, whose creature phase names another way
            counted = POWER_YOURS
        elif reach == "one" and granted is not None and _its_own_power(node):
            # "enchanted creature has '{T}: This creature deals damage equal to its
            # power ...'" (Burning Anger): the bearer's, a creature's mean power
            counted = "power:mean"
        else:
            size = _counted_size(node)
            if tag_of(getattr(node, "recipient", None)) == "Itself":
                size = None
            if reach == "one":
                any_size = size is not None
            elif tag_of(size) in ("Sum", "Offset"):
                counted = ""
    size_at = (amount is None and not counted and _counted_size(node)) or None
    amount_at = (
        _size_at(size_at, delivery, unit.node if unit is not None else None)
        if route in ("damage", "shrink")
        else None
    )
    if amount_at and amount_at[0].endswith(BASIC_TYPES) and amount_at[1] == 1:
        # "X is 1 plus the number of basic land types among lands you control": counted
        counted, any_size = amount_at[0], False
    # a move each player of an opponent or every-player scope makes of a
    # permanent they pick, read as the sacrifice form of the same sentence is
    # (``each_player``: "Each player returns a creature they control to its
    # owner's hand" — Curfew)
    moved_by_each = (
        route == "move"
        and role == "effect"
        and reach == "one"
        and not active
        and moved_by_each_scoped_player(root, node, target, unit)
    ) or (choice is not None and choosers == "Opponent")
    # what a player choosing the permanent can give up instead: an edict's,
    # and any move each player makes of a permanent they pick ("each player
    # returns a permanent they control to its owner's hand" — Words of Wind)
    picked = route == "sacrifice" or picked_on_resolution(node) or moved_by_each
    spares = _noncreature_arms(target) if picked else ()
    chosen = unit is not None and any(tag_of(c.node) == "Choose" for c in unit.effects)
    if (
        repeatable
        and not chosen  # "choose a color, then return all creatures of that
        # color" (Dromar, the Banisher): phase leaves the choice off the filter
        and _takes_itself(
            tree, route, reach, role, whose, target, narrowed, amount, held=held
        )
    ):
        # The sweep takes the card that makes it (Crypt Rats' "X damage to
        # each creature"): it goes off once, then the card is gone.
        repeatable = False
    if repeatable and _takes_its_host(tree, unit, reach, role, whose, target, narrowed):
        # "Whenever equipped creature deals combat damage to a player, destroy
        # all permanents other than Worldslayer": the creature that sets it
        # off goes too
        repeatable = False
    # what each player keeps of their own (Divine Reckoning, Cataclysm), or
    # what the controller alone keeps of the whole board (Duneblast)
    kept_each = (
        _creatures_kept(node)
        if tag == "ChooseAndSacrificeRest"
        else _creatures_each_keeps(root, node)
    )
    kept_in_all = (
        0
        if kept_each or tag == "ChooseAndSacrificeRest"
        else _creatures_kept_in_all(root, node)
    )
    link = _death_link(
        tree,
        route,
        whose=whose,
        fights_theirs=fights_theirs,
        over_power=_bites(tag, node) and _over_its_power(node),
        pumped=pumped,
        resized=_resized_before(root, node) if reach == "all" else (),
        spares_dealer=reach == "all" and _dealt_by_its_target(node),
        they_may_refuse=tag_of(getattr(node, "target", None)) in _IT
        and effect_wrapper_field(root, node, "optional") is True
        and effect_owner_player_scope(root, node) == "ParentObjectTargetController",
        one_each=whose == "either" and _of_different_players(root),
        reach=reach,
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb=tag,
        # "destroy all tokens created with this enchantment" (Tombstone
        # Stairwell): only the tokens the card's own ability made (CR 607.2c),
        # whoever controls them
        tokens_only=names_tokens_it_made(node, unit),
        types=types,
        to=to,
        **(_comes_back(tree, unit, node, root)._asdict() if to == "exile" else {}),
        recast=bool(permission := _owner_may_cast(unit, root) if to == "exile" else ""),
        recast_paid=permission == "ExileWithAltCost",
        bar=_cast_bar(tree, unit, node, root) if to == "hand" else "",
        place=_library_place(node, root) if to == "library" else "",
        creature=bool(hit),
        # a move by each player: one each, or as many as the sentence names
        # ("defending player exiles two permanents they control")
        amount=effect_target_count(root, node)
        if moved_by_each and amount is None
        else amount,
        mana=mana,
        **_record_facts(
            terms.site(tree, node),
            {
                "via": legacy.VIA_INSTRUCTION,
                "unit": unit,
                "root": root,
                "node": node,
                "role": role,
                "route": route,
                "hit": bool(hit),
                # the X it waits for, what its target has to be, a
                # condition every creature it names meets and an "instead"
                # that changes only an amount it reads no size from are
                # those facts', no condition
                "carries": frozenset(
                    fact
                    for fact, held in (
                        ("x_needed", bool(x_needed)),
                        ("narrowed", check is not None),
                        ("creature", bool(hit)),
                        ("amount", amount is None and counted is None),
                    )
                    if held
                ),
            },
            share=share,
        ),
        # the card itself, bound by phase to the ability's target ("sacrifice
        # this creature" — Heart Wolf), is no narrowing of what that target is
        narrowed=narrowed,
        arms_dropped=() if whose == "self" else _arms_dropped(event or target),
        rider=sweep_rider(target),
        one_combat=combat_with_one_object(event or target),
        spares=spares,
        of_all=bool(spares) and _a_part_of_all(getattr(node, "count", None)),
        goes_at=_goes_at(getattr(node, "count", None)) if tag == "Sacrifice" else (),
        gives=(_cost_count(getattr(node, "count", None)) or 1)
        if route == "sacrifice" and role == "cost"
        else 1,
        lent=route == "sacrifice" and an_it and _just_taken(unit, target),
        arm=_arm_narrowed(target) if route == "sacrifice" else (),
        amount_x=_amount_is_x(node),
        targets=_chosen_a_side(root, choice)
        if choice is not None
        else effect_target_count(root, node)
        if root is not None and reach == "one" and tag != "EachDealsDamageEqualToPower"
        else 1,
        any_number=root is not None
        and reach == "one"
        and tag != "EachDealsDamageEqualToPower"
        and effect_takes_any_number(root, node),
        targets_deeds=root is not None and effect_targets_deeds(root, node),
        # a target the controller chose; never the object an Aura or
        # Equipment is on (CR 115.1b), nor the card itself where phase binds
        # its "sacrifice this creature" to the ability's target (Heart Wolf:
        # ``ConceptNode.sacrificed_it``, read into ``whose`` above)
        targeted=not on_host
        and whose != "self"
        and root is not None
        and (
            told
            if choice is not None
            else told or effect_targets_object(root, node, unit, target)
        ),
        keeps=kept_each or kept_in_all,
        kept_in_all=bool(kept_in_all),
        keeps_power=_creature_power_kept(node),
        # "that player" under "each player …" (Living Death) is every player
        one_player=reach == "all"
        and filter_controller(target) in _ONE_PLAYER
        and not (
            root is not None
            and effect_owner_player_scope(root, node) in EACH_PLAYER_SCOPES
        ),
        giver=giver,
        each_player=moved_by_each
        or (
            route == "sacrifice"
            and role == "effect"
            and not active
            and (
                tag == "ChooseAndSacrificeRest"
                or effect_owner_player_scope(root, node) in EACH_PLAYER_SCOPES
            )
        ),
        active_player=active,
        bite=_bites(tag, node),
        to_itself=_deals_itself_its_power(tag, node),
        chosen_amount=any(
            tag_of(getattr(node, field, None)) == "Variable"
            for field in ("amount", "power", "toughness")
        ),
        x_needed=x_needed,
        gives_up=root is not None and _gives_up_a_creature(unit, root, node),
        counted_amount=counted == "" and not floor,
        counts=counted or (f"floor:{floor}" if floor else ""),
        any_size=any_size,
        by_own_power=amount is not None
        and granted is None
        and (_its_own_power(node) or _shrinks_by_its_own_power(node)),
        amount_at=amount_at,
        amount_least=_size_least(size_at, tree, unit, node, delivery),
        # a target's alone: what a player picks to give up is read by its own arms
        creature_narrowed=_creature_narrowing(event or target)
        if role == "effect" and route != "sacrifice" and whose != "self"
        else (),
        random_target=_random_target(root, node, target, hit=bool(hit)),
        divided=root is not None
        and route == "damage"
        and tag_of(effect_wrapper_field(root, node, "distribute")) == "Damage",
        per_opponent=per_opponent,
        on_host=on_host,
    )
    if tag == "EachSourceDealsDamage" and filter_subtypes(
        getattr(node, "sources", None)
    ):
        # it needs a creature of yours of a kind ("that's a Wolf or a Werewolf" —
        # Moonlight Hunt): its controller's own condition
        return replace(link, conditional=True, own_condition=True)
    return replace(link, or_spell=True) if _or_a_spell(target) else link


def _or_a_spell(target: object) -> bool:
    """Whether what a target may be is a spell too (on the stack, CR 112.1)."""
    arms = list_field(target, "filters") if tag_of(target) == "Or" else ()
    return any(tag_of(n) == "StackSpell" for arm in arms for n in iter_typed_nodes(arm))


def instruction_link(
    tree: ConceptTree,
    unit: AbilityUnit,
    cnode: ConceptNode,
    granted: GrantedTrigger | None = None,
) -> DeathLink | None:
    """The leave link the instruction ``cnode`` of ``unit`` makes, ``None``
    where it makes none, built by the builders :func:`leave_links` calls
    (:func:`_link`, or :func:`_recovered_link` for a clause phase left
    unparsed), so a reader that walks a tree's instructions (the edict walk,
    ``removal_tutors._tree_edict_answers``) reads who gives the permanent up
    (:attr:`DeathLink.giver`) and its types as the links do. It reads only
    the instruction itself, none of what :func:`death_links` adds from the
    unit around it (a made object, a share, a delayed condition, a restated
    "it", an ability's costs): on every card the bulk holds the walk's answers
    agree with the ``edict_makers`` key but on one ledger card (ADR-0070, "the
    edict walk reads the links"). ``granted`` is the trigger the card hands
    out that ``unit`` is the unit of (``ConceptTree.iter_units_with_grants``):
    read from its holder's side, as ``_granted_links`` reads it ("Enchanted
    creature has 'At the beginning of your upkeep, sacrifice a creature.'" —
    Inevitable End)."""
    if recovered_route(cnode) is not None and tag_of(cnode.node) == "Unimplemented":
        return _recovered_link(
            tree,
            unit,
            cnode,
            "effect",
            delivery=unit_delivery(unit, tree),
            repeatable=False,
            leaves=True,
        )
    if granted is not None:
        return _link(
            tree,
            cnode.node,
            "effect",
            delivery="granted:triggered",
            repeatable=False,
            root=getattr(granted.trigger, "execute", None),
            leaves=True,
            holder=granted.grantee,
            granted=unit,
        )
    return _link(
        tree,
        cnode.node,
        "effect",
        delivery=unit_delivery(unit, tree),
        repeatable=False,
        unit=unit,
        root=unit.node,
        cnode=cnode,
        leaves=True,
    )


#: What a choice before "that permanent or player" can name: a filter, or
#: "any target" (:data:`_DAMAGE_TARGET_TAGS`).
_ANY_TARGET_CHOICES: frozenset[str] = _FILTERS | frozenset(_DAMAGE_TARGET_TAGS)

#: A target arm naming a player: no permanent, so nothing an effect on it
#: makes leave the battlefield.
_PLAYER_ARMS: frozenset[str] = frozenset({"Player"})


def _the_permanent_or_player(
    unit: AbilityUnit | None, node: TypedMirrorNode, target: object
) -> object:
    """``target``, or where it is "that permanent or player" (phase's ``Or`` of
    an "it" and a player) the choice made before the instruction that "it"
    names: "Choose any target. Draw three cards, then discard a card. Blast
    of Genius deals damage equal to the discarded card's mana value to that
    permanent or player." (Blast of Genius; Erratic Explosion, Riddle of
    Lightning): any target (CR 115.4: "creatures, players, planeswalkers, or
    battles"), as "deals 3 damage to any target" reads. The player arm adds
    no permanent."""
    if unit is None or tag_of(target) != "Or":
        return target
    arms = {tag_of(arm) for arm in or_arms(target)}
    if not arms & _IT or not arms - _IT <= _PLAYER_ARMS:
        return target
    return _chosen_before(unit, node, _ANY_TARGET_CHOICES) or target


def _bites(tag: str, node: object) -> bool:
    """Whether an effect is a bite: damage a creature its controller chooses
    deals to another object (phase's ``DealDamage`` with ``damage_source:
    Target``: "Target creature you control deals damage equal to its power
    to target creature you don't control" — Bite Down). Damage that creature
    deals to itself (its ``target`` the ``ParentTarget``, the creature
    dealing it: "Target creature deals damage to itself equal to its power"
    — Cut Propulsion, Justice Strike, Repentance) is no bite: it needs no
    creature of yours. Every ``ParentTarget`` recipient of such damage at
    v0.133.0 is one of those (13 cards). Damage several creatures of yours each deal
    to one creature by their power (Allies at Last, Moonlight Hunt) is one bite."""
    if tag == "EachSourceDealsDamage":
        power = tag_of(getattr(getattr(node, "amount", None), "qty", None)) == "Power"
        return power and _your_sources(node)
    if tag == "EachDealsDamageEqualToPower":
        return _your_sources(node)
    return (
        tag == "DealDamage"
        and _dealt_by_one_named(node)
        and tag_of(getattr(node, "target", None)) != "ParentTarget"
    )


def _dealt_by_one_named(node: object) -> bool:
    """Whether a creature an earlier clause names deals the damage: the ability's
    target ("Target creature you control deals damage ..."), or one an earlier
    instruction acted on ("When you put a creature onto the battlefield this way, it
    deals damage equal to its power ..." — Vivien's Invocation: ``Referent``)."""
    source = getattr(node, "damage_source", None)
    return source == "Target" or getattr(source, "key", None) == "Referent"


def _deals_itself_its_power(tag: str, node: object) -> bool:
    """Whether a targeted creature deals damage to itself equal to its own power:
    phase's ``DealDamage`` by the target (``damage_source: Target``) back onto the
    first target (``ParentTarget``, or ``ParentTargetSlot`` 0), as much as its
    power."""
    target = getattr(node, "target", None)
    qty = getattr(getattr(node, "amount", None), "qty", None)
    return (
        tag == "DealDamage"
        and getattr(node, "damage_source", None) == "Target"
        and (
            tag_of(target) == "ParentTarget"
            or (
                tag_of(target) == "ParentTargetSlot" and not getattr(target, "index", 0)
            )
        )
        and tag_of(qty) == "Power"
        and tag_of(getattr(qty, "scope", None)) == "Target"
    )


def _as_a_bite(link: DeathLink) -> DeathLink:
    """A spell that deals one creature damage equal to the power of a creature of yours,
    whichever words name it ("the creature you chose or the card you revealed", "that
    card's power", "the greatest power among creatures you control"), is the bite spell
    whose creature deals it: measured as one, no count of its own."""
    bites = (
        (link.route, link.reach, link.delivery) == ("damage", "one", "spell")
        and link.counts == POWER_YOURS
        and link.targets == 1
        and not (link.branch or link.conditional)
    )
    return replace(link, bite=True, counts="") if bites else link


def _asks_colourless(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether an ability's cost asks {C} ("{2}{C}: Exile enchanted creature" — Utter
    Insignificance) of a card that makes none itself, a token of its own included
    (Spawn-Gang Commander's Eldrazi Spawn)."""
    asked = any(
        tag_of(leaf) == "Mana"
        and _COLOURLESS in list_field(getattr(leaf, "cost", None), "shards")
        for cnode in unit.costs
        for leaf in iter_cost_leaves(cnode.node)
    )
    return asked and not any(
        tag_of(node) == "Mana"
        and tag_of(getattr(node, "produced", None)) == _COLOURLESS
        for other in tree.units
        for node in iter_typed_nodes(other.node)
    )


#: Colourless mana, as phase names it in a cost and in what an ability makes.
_COLOURLESS = "Colorless"


def _over_its_power(node: object) -> bool:
    """Whether a bite deals more than the creature's power: phase's ``Multiply`` of it,
    or of "that much" (the unkicked clause's own damage), by more than 1."""
    amount = getattr(node, "amount", None)
    return tag_of(amount) == "Multiply" and int(getattr(amount, "factor", 0) or 0) > 1


def _of_different_players(root: object) -> bool:
    """Whether an ability takes exactly two targets controlled by different players
    (``reads.of_different_controllers`` over a ``multi_target`` of two)."""
    multi = getattr(root, "multi_target", None)
    most = getattr(getattr(multi, "max", None), "value", None)
    return (getattr(multi, "min", None), most) == (_BOTH, _BOTH) and any(
        of_different_controllers(rule)
        for rule in list_field(root, "target_constraints")
    )


#: The two targets of "two target creatures controlled by different players".
_BOTH = 2


def _met_by_yours(
    unit: AbilityUnit | None, node: TypedMirrorNode, target: object
) -> bool:
    """Whether what a trigger acts on is the creature its own event met: the one the
    card (or a creature of yours) dealt damage to ("Whenever this creature deals damage
    to a Goblin or Orc, destroy that creature" — East-Mark Cavalier), or the one
    blocking it or blocked by it, which phase types as the pump's ``Any`` ("the blocking
    creature gets -1/-1" — Order of the Alabaster Host). In combat another player
    controls it (CR 509.1a, 510.1c, 510.1d); out of combat it is yours only where you
    aim the damage there, so it is no loss."""
    if unit is None or unit.origin != "trigger":
        return False
    trig = unit.node
    if unit.trigger_event == "deals_damage":
        source = getattr(trig, "valid_source", None)
        return tag_of(target) == "EventTarget" and (
            tag_of(source) == "SelfRef" or filter_controller(source, unit) == "You"
        )
    if unit.trigger_event not in ("blocks", "becomes_blocked"):
        return False
    return (
        tag_of(node) == "Pump"
        and tag_of(target) == "Any"
        and tag_of(getattr(trig, "valid_card", None)) == "SelfRef"
        and tag_of(getattr(trig, "valid_target", None)) == "Typed"
    )


def _your_sources(node: object) -> bool:
    """Whether the creatures ``node``'s damage comes from are its controller's."""
    return filter_controller(getattr(node, "sources", None)) == "You"


def _one_damage_each(node: object) -> bool:
    """Whether each creature you control deals 1 damage to one creature (Case of the
    Gateway Express): as much damage as you have creatures."""
    sources, amount = getattr(node, "sources", None), getattr(node, "amount", None)
    return (
        tag_of(node) == "EachSourceDealsDamage"
        and (tag_of(amount), getattr(amount, "value", None)) == ("Fixed", 1)
        and _your_sources(node)
        and filter_core_types(sources) == ("Creature",)
        and not filter_subtypes(sources)
    )


def _the_damaged_players(unit: AbilityUnit | None, target: object) -> bool:
    """Whether a filter names the permanents of the player a trigger of the
    card's own combat damage to a player damaged (``TriggeringPlayer``)."""
    return (
        unit is not None
        and unit.origin == "trigger"
        and filter_controller(target) == "TriggeringPlayer"
        and combat_damage_to(unit) == "player"
        and tag_of(_watched(unit)) in (None, "SelfRef", "AttachedTo")
    )


def sacrificer_unread(card: dict, link: DeathLink) -> bool:
    """Whether the player who sacrifices for ``link`` is named only as the
    controller of the permanent the card's Aura face is attached to, on a
    face whose record holds no enchant restriction to say whose that
    permanent is. The shape: a trigger of the Aura that watches no object
    but the card, whose sacrifice of a permanent of phase's
    ``ParentTargetController`` follows no instruction naming an object
    (``reads.names_no_watched_object``), so "that player" can only be the
    enchanted permanent's controller (CR 303.4: "An Aura enters the
    battlefield attached to an object or player."), and the face carries no
    ``Enchant`` keyword
    (``ConceptTree.card_enchant_filter`` is ``None``). Strangling Grasp, at
    phase v0.133.0: "Enchant creature or planeswalker an opponent controls /
    At the beginning of your upkeep, enchanted permanent's controller
    sacrifices a nonland permanent of their choice", its enchant line
    dropped as on 66 other Aura faces. Its link reads either side, and
    :func:`impact.impact` does not read the pick on your side as yours
    (``test_an_unread_host_keeps_the_victims_share``, a retirement canary
    that fails once phase types the face's enchant restriction)."""
    if link.role != "effect" or link.route != "sacrifice" or link.unit_index < 0:
        return False
    for tree in trees_for(dict(card)):
        if tree.name != link.card or "Aura" not in tree.card_subtypes:
            continue
        if tree.card_enchant_filter is not None:
            return False
        if link.unit_index >= len(tree.units):
            return False
        unit = tree.units[link.unit_index]
        return unit.origin == "trigger" and any(
            tag_of(c.node) == "Sacrifice"
            and filter_controller(effect_filter(c.node)) == "ParentTargetController"
            and names_no_watched_object(unit, c.node)
            for c in unit.effects
        )
    return False


def _your_creatures_by_what_they_did(
    unit: AbilityUnit | None, node: object, target: object
) -> bool:
    """Whether a filter with no controller names only creatures of the card's
    controller by what they did: the creatures that saddled it (phase's
    ``SaddledSource``; CR 702.171a: saddle taps "other untapped creatures you
    control" — Rambling Possum's "return any number of creatures that saddled
    it this turn to their owner's hand") or crewed it (phase's
    ``CrewedThisTurn`` of the card itself; CR 702.122a: crew taps "other
    untapped creatures you control", and only the Vehicle's controller
    activates it, CR 602.2 — Golden Argosy's "exile each creature that crewed
    it this turn"), or an attacking creature in a
    trigger that goes off as its controller attacks (CR 508.1a: the active
    player attacks with creatures they control; ``attack_trigger_side`` —
    Scrappy Bruiser's "up to one target attacking creature … Return that
    creature to its owner's hand at end of combat")."""
    if unit is None or tag_of(target) != "Typed":
        return False
    properties = list_field(target, "properties")
    props = {tag_of(prop) for prop in properties}
    if "SaddledSource" in props or any(
        tag_of(prop) == "CrewedThisTurn"
        and getattr(prop, "relation", None) == "CrewedSource"
        for prop in properties
    ):
        return True
    if "Attacking" not in props:
        return False
    trig = effect_trigger_def(unit, node) or (
        unit.node if unit.origin == "trigger" else None
    )
    return attack_trigger_side(trig) == "you"


def _random_target(root: object, node: object, target: object, *, hit: bool) -> str:
    """``DeathLink.random_target``: ``"any"`` for "any target chosen at random"
    (Goblin Test Pilot: phase's ``Random`` selection on the wrapper), where a
    player can be chosen too, ``"creature"`` where the target is a creature,
    else ``""``."""
    if (
        root is None
        or tag_of(effect_wrapper_field(root, node, "target_selection_mode")) != "Random"
    ):
        return ""
    if tag_of(target) == "Any":
        return "any"
    return "creature" if hit else ""


def _creatures_kept(node: TypedMirrorNode) -> int:
    """How many creatures each player keeps under a "choose …, then sacrifice
    the rest" (:attr:`DeathLink.keeps`): the kept number of a creature choice
    ("up to two creatures" — Archfiend of Depravity), one where the kept
    categories name a creature (Cataclysm, Tragic Arrogance), else none."""
    if "Creature" in list_field(node, "categories"):
        return 1
    if not filter_can_name_creature(
        getattr(node, "choose_filter", None), self_is_creature=False
    ):
        return 0
    count = getattr(getattr(node, "keeper_constraint", None), "count", None)
    fixed = getattr(count, "max", count)
    value = getattr(fixed, "value", None)
    return value if isinstance(value, int) else 0


def _creature_power_kept(node: TypedMirrorNode) -> int | None:
    """The total power of creatures each player keeps under a "choose …, then
    sacrifice the rest" bounded by power (:attr:`DeathLink.keeps_power`,
    ``reads.total_power_kept``), where its choice can name a creature; else
    ``None``."""
    bound = total_power_kept(node)
    if bound is None or not filter_can_name_creature(
        getattr(node, "choose_filter", None), self_is_creature=False
    ):
        return None
    return bound


def _creatures_each_keeps(root: object, node: TypedMirrorNode) -> int:
    """How many creatures each player keeps where a mass instruction spares
    what each player chose of their own (``reads.kept_by_each_player``: "Each
    player chooses a creature they control. Destroy the rest." — Divine
    Reckoning: one): the number the choice takes, where it can name a
    creature; else none (Duneblast's choice is its controller's alone)."""
    choice = kept_by_each_player(root, node)
    if choice is None or not filter_can_name_creature(
        getattr(choice, "target", None), self_is_creature=False
    ):
        return 0
    return effect_target_count(root, choice)


def _creatures_kept_in_all(root: object, node: TypedMirrorNode) -> int:
    """How many creatures a mass instruction spares in all, where its
    controller alone chose them of any player's
    (``reads.kept_by_its_controller``: "Choose up to one creature. Destroy
    the rest." — Duneblast: one; Mount Doom: two): the most the choice takes,
    where it can name a creature and names no narrower kind; else none. A
    kept kind the board has no count of is not read ("Choose up to three
    Doctors. You may exile all other creatures." — The Day of the Doctor:
    only as many as there are Doctors are kept)."""
    choice = kept_by_its_controller(root, node)
    kept = getattr(choice, "filter", None)
    if (
        choice is None
        or not filter_can_name_creature(kept, self_is_creature=False)
        or _narrowing(kept)
    ):
        return 0
    most = getattr(choice, "max", None)
    return most if isinstance(most, int) and not isinstance(most, bool) else 0


def _goes_at(count: object) -> tuple[int, ...]:
    """:attr:`DeathLink.goes_at` of a sacrifice's ``count``; empty where the half is of
    more than creatures (Pox Plague's permanents): the rest is given up first."""
    inner = getattr(count, "inner", None)
    counted = tag_of(inner) == "Ref" and _a_part_of_all(count)
    each = getattr(count, "divisor", 0)
    if tag_of(count) != "DivideRounded" or not counted:
        return ()
    of = getattr(getattr(inner, "qty", None), "filter", None)
    if filter_core_types(of) != ("Creature",):
        return ()
    return (1 if str(getattr(count, "rounding", "")) == "Up" else each, each)


def _a_part_of_all(count: object) -> bool:
    """Whether a sacrifice's ``count`` is a part of the permanents there are: half of
    them (``DivideRounded``), all but some (``Difference``), as many as a pile holds."""
    while tag_of(count) in ("DivideRounded", "Difference"):
        inner = getattr(count, "inner", None)
        count = getattr(count, "left", None) if inner is None else inner
    return tag_of(count) == "Ref" and tag_of(getattr(count, "qty", None)) == (
        "ObjectCount"
    )


def _noncreature_arms(
    filt: object, *, untyped: tuple[str, ...] = ("Permanent",)
) -> tuple[str, ...]:
    """The types of a filter's arms that admit a permanent that is no
    creature: an arm whose types leave out ``Creature`` (``Permanent``,
    ``Enchantment``; an arm with no permanent type reads ``untyped``: on the
    battlefield a permanent), where one arm's several types are all asked of
    one object (an "artifact creature" is a creature)."""
    out: list[str] = []
    for arm in or_arms(filt):
        if tag_of(arm) != "Typed":
            continue
        # a subtype names its card type ("a Goblin" a creature; "a Vehicle"
        # an artifact — Momentum Breaker)
        kinds = _filter_types(arm)
        if "Creature" not in kinds:
            out.extend(kinds or untyped)
    return tuple(dict.fromkeys(out))


def _arm_narrowed(filt: object) -> tuple[str, ...]:
    """What the arms of a choice that are no creature are narrowed to
    (:attr:`DeathLink.arm`); empty for a filter that is no choice."""
    arms = [arm for arm in or_arms(filt) if tag_of(arm) == "Typed"]
    if len(arms) < 2:
        return ()
    others = [arm for arm in arms if "Creature" not in _filter_types(arm)]
    return tuple(
        dict.fromkeys(
            one
            for arm in others
            for one in (
                *(f"Subtype:{name}" for name in filter_subtypes(arm)),
                *(("Token",) if "Token" in filter_predicates(arm) else ()),
            )
        )
    )


def _attaches(tree: ConceptTree) -> bool:
    """Whether the card is an Aura, an Equipment or a Fortification, whose
    "enchanted" or "equipped" object is the one it is attached to (CR 301.5,
    303.4a)."""
    return bool({"Aura", "Equipment", "Fortification"} & set(tree.card_subtypes))


def _target_check(root: object, node: object) -> object | None:
    """The filter an instruction's target is checked against before it acts
    (phase's ``TargetMatchesFilter`` on the instruction's own wrapper): "If
    it's an artifact, destroy it" (Topple the Statue), "Destroy target
    creature if it has mana value 2 or less" (Fatal Push), the shared read of
    its own wrapper's condition (``reads.target_check``), which the terms
    record marks that condition by, so the link carries it as its narrowing
    and not also as a condition (``terms.carried``); ``None`` for any other
    instruction. A delayed triggered ability's first instruction takes the
    check the clause creating it makes of its object ("At the beginning of
    the next end step, destroy that creature if it attacked this turn." —
    Berserk: ``reads.delayed_object_check``), the same text read the same
    way."""
    if root is None:
        return None
    own = target_check(effect_wrapper_field(root, node, "condition"))
    return own if own is not None else delayed_object_check(root, node)


def _before_its_pump(
    asked: tuple[str, ...], root: object, node: object
) -> tuple[str, ...]:
    """What an instruction's check asks of its target's power and toughness, as the
    creature stands when the spell is cast: what earlier instructions of the same chain
    add to that target for the turn is taken off the bound ("Target creature gets -3/-0
    until end of turn. Then if that creature's power is 0 or less, destroy it" -
    Depressurize: a creature of power 3 or less; the instructions are followed in the
    order written, CR 608.2c, and the check reads the creature as it is then, 608.2h).
    ``asked`` itself where nothing fixed changes the target before."""
    parent = tag_of(getattr(node, "target", None)) == "ParentTarget"
    if not parent or not isinstance(root, TypedMirrorNode):
        return asked
    added = {"Power": 0, "Toughness": 0}
    for cnode in walk_effect_chain(root):
        if cnode.node is node:
            break
        if tag_of(cnode.node) == "Pump":
            for stat in added:
                by = getattr(getattr(cnode.node, stat.lower(), None), "value", None)
                added[stat] += by if isinstance(by, int) else 0
    out = []
    for token in asked:
        stat, _, bound = token.partition(":")
        comparator, _, number = bound.partition(":")
        moved = bool(added.get(stat)) and number.lstrip("-").isdigit()
        out.append(
            f"{stat}:{comparator}:{int(number) - added[stat]}" if moved else token
        )
    return tuple(out)


#: Damage counted by the greatest power among your creatures.
POWER_YOURS = "power:yours"
#: The counts an amount can be that the board reads: the X its player picks.
_READ_COUNTS = frozenset({"Variable", "CostXPaid"})


def _gives_up_a_creature(unit: AbilityUnit | None, root: object, node: object) -> bool:
    """Whether the creature a count picks is one its player gives up: a
    sacrifice in the ability's cost (an additional cost — Fling) or an
    instruction before it (Heart-Piercer Manticore's "you may sacrifice
    another creature")."""
    if unit is not None and any(
        tag_of(leaf) == "Sacrifice"
        for cnode in unit.costs
        for leaf in iter_cost_leaves(cnode.node)
    ):
        return True
    if not isinstance(root, TypedMirrorNode):
        return False
    for cnode in walk_effect_chain(root):
        if cnode.node is node:
            return False
        if tag_of(cnode.node) == "Sacrifice":
            return True
    return False


def _amount_count(
    node: object, unit: AbilityUnit | None = None, root: object = None
) -> str | None:
    """What an instruction's damage or -N/-N counts, where it is a count of
    something its controller pays or has (:func:`_resource_count`): the
    count the board carries (``mana._counts``: your lands or Swamps,
    creatures you control or of one type, devotion, the colours among your
    permanents for domain and converge — Dan's decisions of 2026-11-30), or
    ``""`` where the board has no figure for it (energy paid, cards exiled, a
    sacrificed creature's power: counted once, no wipe); ``None`` for no such
    count."""
    from mtg_utils._analysis.links.mana import _counts

    for field_name in ("amount", "toughness", "power"):
        field = getattr(node, field_name, None)
        if not _resource_count(field):
            continue
        ref = _count_ref(field)
        qty = getattr(ref, "qty", None)
        kind = tag_of(qty)
        scope = tag_of(getattr(qty, "scope", None))
        if kind == "Power" and scope in (
            "CostPaidObject",
            "Demonstrative",
            "Anaphoric",
        ):
            # the power of a creature its player picks: the greatest of
            # yours (Corpse Explosion's exiled creature card, Nibelheim
            # Aflame's target creature you control), unless the pick costs
            # them the creature, a sacrifice (Fling, Heart-Piercer
            # Manticore): a creature's mean power (``Board.power_at_most``;
            # the fifth and sixth reviews)
            return (
                "power:mean" if _gives_up_a_creature(unit, root, node) else POWER_YOURS
            )
        if kind == "Toughness" and scope in ("CostPaidObject", "Demonstrative"):
            # a sacrificed creature's toughness (Tip the Scales): a
            # creature's mean toughness (``Board.toughness_at_most``)
            return "toughness:mean"
        if kind == "FilteredTrackedSetSize" and _x_targets(root):
            # "Destroy X target Mountains. ... damage equal to the number of
            # Mountains put into a graveyard this way" (Volcanic Eruption):
            # the X paid in mana (``impact.with_x``), on the condition its
            # targets are there
            return "x-targets"
        if kind == "ObjectCount":
            filt = getattr(qty, "filter", None)
            props = {tag_of(x) for x in getattr(filt, "properties", None) or ()}
            if "Attacking" in props:
                # the attacking creatures (Cleaving Skyrider)
                return "attackers"
        return _counts(ref)
    return None


def _dealt_by_its_target(node: object) -> bool:
    """:attr:`DeathLink.spares_dealer` of a sweep ``node``."""
    return (
        tag_of(node) == "DamageAll"
        and getattr(node, "damage_source", None) == "Target"
        and any(
            tag_of(prop) == "Another"
            for prop in list_field(getattr(node, "target", None), "properties")
        )
    )


def _resized_before(root: object, node: object) -> tuple[int, ...]:
    """:attr:`DeathLink.resized` of a sweep ``node``."""
    if not isinstance(root, TypedMirrorNode):
        return ()
    before = [c.node for c in walk_effect_chain(root)]
    if not any(one is node for one in before):
        return ()
    return tuple(
        getattr(change, "value", 0)
        for one in before[: next(i for i, n in enumerate(before) if n is node)]
        if tag_of(getattr(one, "target", None)) == "Typed"
        for static in list_field(one, "static_abilities")
        for change in list_field(static, "modifications")
        if tag_of(change) == "SetToughness"
    )


def _power_of_yours(node: object, reach: str) -> bool:
    """Whether a sweep deals the power of a creature its player targets (Chandra's
    Ignition, "to each other creature": phase's ``Power`` of the ``Target``)."""
    qty = getattr(getattr(node, "amount", None), "qty", None)
    return (
        reach == "all"
        and tag_of(node) == "DamageAll"
        and tag_of(qty) == "Power"
        and tag_of(getattr(qty, "scope", None)) == "Target"
        and any(
            tag_of(prop) == "Another"
            for prop in list_field(getattr(node, "target", None), "properties")
        )
    )


#: The word of a granted ability whose loss its holder's controller may pay off
#: ("exile this creature unless you pay 2 life").
HOLDER_MAY_PAY = "an opponent's choice"


def _its_own_power(node: object) -> bool:
    """Whether an instruction deals damage equal to the power of the permanent whose
    ability it is (phase's ``Power`` of the ``Source``)."""
    qty = getattr(getattr(node, "amount", None), "qty", None)
    scope = tag_of(getattr(qty, "scope", None))
    return (tag_of(node), tag_of(qty), scope) == ("DealDamage", "Power", "Source")


def _shrinks_by_its_own_power(node: object) -> bool:
    """Whether an instruction gives -X/-X where X is the power of the permanent whose
    ability it is ("Sacrifice this creature: target creature gets -X/-X ...")."""
    qty = getattr(_counted_size(node), "qty", None)
    return (tag_of(node), tag_of(qty), tag_of(getattr(qty, "scope", None))) == (
        "Pump",
        "Power",
        "Source",
    )


def _counted_size(node: object) -> object:
    """An instruction's damage or -N/-N where its size is a count; ``None`` for a
    printed one, for an X its player chooses or pays, and for a bite, which keeps its
    own measured reading."""
    tag = tag_of(node)
    if tag is None or _bites(tag, node):
        return None
    for name in ("amount", "toughness", "power"):
        size: Any = getattr(node, name, None)
        while tag_of(size) in ("Quantity", "Multiply", "ClampMin"):
            size = getattr(size, "value" if tag_of(size) == "Quantity" else "inner")
        if size is None or tag_of(size) == "Fixed":
            continue
        part = size.inner if tag_of(size) in ("Offset", "DivideRounded") else size
        x = ("Variable", "CostXPaid")
        chosen = tag_of(part) in x or tag_of(getattr(part, "qty", None)) in x
        return None if chosen else size
    return None


def _size_at(size: object, delivery: str, trigger: object) -> tuple[str, int] | None:
    """:attr:`DeathLink.amount_at` of a counted size of the ability ``trigger``;
    ``None`` for no such size and for a count no file answers."""
    from mtg_utils._analysis.links import how_many

    if size is None:
        return None
    if tag_of(life_gained_by(getattr(size, "qty", None))) == "Controller":
        # "where X is the amount of life you gained this turn": nothing on most turns
        return (GAINED, 1)
    key, times = how_many.amount_key(size, (), delivery)
    key = how_many.of_its_own_hit(key, trigger)
    return (key, times or 1) if key else None


def _walker_size(
    tree: ConceptTree,
    node: object,
    unit: AbilityUnit | None,
    delivery: str,
    ability: object,
) -> tuple[str, int] | None:
    """:attr:`DeathLink.amount_at` of damage to a planeswalker or a battle, whose size
    the count by printed loyalty asks at each use: a count's key (:func:`_size_at`), one
    asked of what the instructions before it did among them ("equal to that card's mana
    value"); an X, by what pays it, mana (``how_many.PAID_X``) or the planeswalker's own
    loyalty; a printed number beside either ("X plus 2") as ``how_many.PLUS``. ``None``
    for a printed size and one nobody knows."""
    from mtg_utils._analysis.links import how_many

    size: Any = getattr(node, "amount", None)
    if _amount(node) is not None or _bites(tag_of(node) or "", node):
        return None
    if found := _size_at(_counted_size(node), delivery, ability):
        return found
    more = getattr(size, "offset", 0) if tag_of(size) == "Offset" else 0
    if more < 0:
        return None
    root = getattr(unit, "node", None)
    chain = walk_effect_chain(root) if isinstance(root, TypedMirrorNode) else ()
    before = tuple(
        itertools.takewhile(lambda n: n is not node, (step.node for step in chain))
    )
    said = size.inner if more else size
    key, times = how_many.amount_key(said, before, delivery)
    if key == how_many.X:
        key = _pays_the_x(tree, unit, delivery)
    if not key or (more and times != 1):
        return None
    return (f"{how_many.PLUS}{more}:{key}" if more else key), times


def _pays_the_x(tree: ConceptTree, unit: AbilityUnit | None, delivery: str) -> str:
    """The key of an X by what pays it: the ability's or the spell's mana (whether the
    spell's cost holds an ``{X}`` is the card's to say: :func:`_leave_links_at`), the
    loyalty a planeswalker gives up for it (at most what it came with); ``""`` for any
    other price ("collect evidence X")."""
    from mtg_utils._analysis.links import how_many

    if unit is None or delivery != "activated":
        return how_many.PAID_X if delivery == "spell" else ""
    asked = ability_cost(tree, unit)
    if asked.x:
        return how_many.PAID_X
    leaves = [leaf for cost in unit.costs for leaf in iter_cost_leaves(cost.node)]
    by_loyalty = any(_loyalty_cost(leaf) is not None for leaf in leaves)
    return how_many.OWN_LOYALTY if by_loyalty else ""


def _size_least(
    size: object, tree: ConceptTree, unit: AbilityUnit | None, node: object, how: str
) -> int:
    """:attr:`DeathLink.amount_least` of the counted ``size`` of the instruction
    ``node`` (0 for no such size), set off ``how``."""
    from mtg_utils._analysis.links.least import least_of

    if size is None or unit is None:
        return 0
    nodes: list[object] = [c.node for c in unit.effects]
    before = nodes[: nodes.index(node)] if node in nodes else []
    return least_of(size, tree, unit, how, tuple(before))


def _x_targets(root: object) -> bool:
    """Whether the ability's targets number X (phase's ``multi_target`` with
    a ``Variable`` X)."""
    multi = getattr(root, "multi_target", None)
    qty = getattr(getattr(multi, "max", None), "qty", None)
    return tag_of(qty) == "Variable" and getattr(qty, "name", None) == "X"


def _count_floor(root: object, node: object) -> int:
    """The least a count can be by the text before it in the same ability:
    the life a "gain N life" instruction before it gains, counted by "the
    life you gained this turn" (Essence Pulse), or the creature tokens an
    instruction before it makes, counted by "creatures you control" of a
    kind (Swarmyard Massacre's two Squirrels); 0 for none."""
    if root is None:
        return 0
    field = next(
        (
            getattr(node, name, None)
            for name in ("amount", "toughness", "power")
            if _resource_count(getattr(node, name, None))
        ),
        None,
    )
    qty = getattr(_count_ref(field), "qty", None)
    kind = tag_of(qty)
    floor = 0
    if not isinstance(root, TypedMirrorNode):
        return 0
    for cnode in walk_effect_chain(root):
        before = cnode.node
        if before is node:
            break
        tag = tag_of(before)
        if kind == "LifeGained" and tag == "GainLife":
            gained = getattr(getattr(before, "amount", None), "value", None)
            floor += gained if isinstance(gained, int) else 0
        if kind == "ObjectCount" and tag == "Token":
            filt = getattr(qty, "filter", None)
            if getattr(filt, "controller", None) == "You":
                count = getattr(getattr(before, "count", None), "value", None)
                floor += count if isinstance(count, int) else 0
    return floor


def _count_ref(field: object) -> object:
    """The ``Ref`` under a ``Quantity`` (and its ``Multiply`` by -1)."""
    if tag_of(field) == "Quantity":
        field = getattr(field, "value", None)
        if tag_of(field) == "Multiply":
            field = getattr(field, "inner", None)
    return field


def _resource_count(field: object) -> bool:
    """Whether an amount is counted off something its controller pays or has,
    which the board does not read (the fourth review): energy paid
    (``EventContextAmount`` — Territorial Aetherkite), the cards exiled or the
    lands destroyed this way (``FilteredTrackedSetSize`` — Specter of
    Mortality), a sacrificed creature's power (Fling, Heart-Piercer
    Manticore), creatures you control or the attacking ones (``ObjectCount``
    — Olivia's Wrath, Cleaving Skyrider). An X its player picks, the card's
    own or a target's power, and a count of every creature on the
    battlefield (Chain Reaction) are no such count."""
    field = _count_ref(field)
    if tag_of(field) != "Ref":
        return False
    qty = getattr(field, "qty", None)
    kind = tag_of(qty) or ""
    if kind in _READ_COUNTS:
        return False
    if kind in ("Power", "Toughness"):
        return tag_of(getattr(qty, "scope", None)) not in ("Source", "Target")
    if kind == "ObjectCount":
        filt = getattr(qty, "filter", None)
        props = {tag_of(p) for p in getattr(filt, "properties", None) or ()}
        return getattr(filt, "controller", None) == "You" or "Attacking" in props
    return True


def x_needed_of(root: object, node: object) -> int:
    """The X an instruction "if X is N or more" needs (a sweep's; a token's,
    ``bodies.BodyLink.x_needed``): the shared read of the instruction's own
    wrapper's condition (``reads.x_paid_needed``), which the terms record
    marks that condition by, so the link carries it as this fact and not
    also as a condition (``terms.carried``)."""
    return x_paid_needed(effect_wrapper_field(root, node, "condition"))


def _takes_itself(
    tree: ConceptTree,
    route: str,
    reach: str,
    role: str,
    whose: str,
    target: object,
    narrowed: tuple[str, ...],
    amount: int | None,
    *,
    held: bool,
) -> bool:
    """Whether a sweep the card makes takes the card itself, by what the
    sweep takes against what the card is: it reaches every permanent its
    filter names on every side (no controller: "each creature that player
    controls" — Balefire Dragon — is another player's), with no "other"
    (``Another``); the filter names one of the card's own types ("Destroy each
    artifact, creature, and enchantment" — Nevinyrral's Disk, an artifact) and
    every narrowing admits the card (one the read can't check against the card
    — a chosen colour, a combat state — leaves it out); and the route takes
    it: a destroy of a card without indestructible (CR 702.12b), a move that
    does not bring it back, damage or a -N/-N toughness a creature card's own
    toughness can't survive (Infected Vermin's "1 damage to each creature", a
    1/1; an X the player picks: Crypt Rats). Any permanent, creature or not."""
    if reach != "all" or role != "effect" or held or whose not in ("either", "yours"):
        return False
    if filter_controller(target) is not None or "Another" in _all_predicates(target):
        return False
    own = {kind for kind in PERMANENT_TYPES if tree.is_type(kind)}
    if not own or not (set(_filter_types(target)) & (own | {"Permanent"})):
        return False
    if not all(_card_meets(tree, token) for token in narrowed):
        return False
    if route == "destroy":
        return "Indestructible" not in tree.card_keywords
    if route == "move":
        return True
    if route in ("damage", "shrink"):
        if not tree.is_type("Creature"):
            return False
        if amount is None:
            return True
        toughness = tree.toughness
        return (
            toughness is not None
            and amount >= toughness
            and (route == "shrink" or "Indestructible" not in tree.card_keywords)
        )
    return False


def _takes_its_host(
    tree: ConceptTree,
    unit: AbilityUnit | None,
    reach: str,
    role: str,
    whose: str,
    target: object,
    narrowed: tuple[str, ...],
) -> bool:
    """Whether a sweep an Aura's or Equipment's trigger on its creature makes
    takes that creature too: the trigger watches the creature it is on, and
    the sweep reaches every creature or permanent on every side with no
    narrowing (its "other" is the card itself, not the creature)."""
    if unit is None or unit.origin != "trigger":
        return False
    if not {"Aura", "Equipment"} & set(tree.card_subtypes):
        return False
    watched = _watched(unit)
    on_host = tag_of(watched) == "AttachedTo" or bool(
        ATTACHED_OBJECT_PREDICATES & set(filter_predicates(watched))
    )
    return (
        on_host
        and reach == "all"
        and role == "effect"
        and whose in ("either", "yours")
        and filter_controller(target) is None
        and not narrowed
        and bool({"Creature", "Permanent"} & set(_filter_types(target)))
    )


def _all_predicates(filt: object) -> set[str]:
    """Every predicate tag of a filter's arms (``Another`` in any arm of an
    ``Or`` or ``And``)."""
    if tag_of(filt) in ("Or", "And"):
        return {p for arm in list_field(filt, "filters") for p in _all_predicates(arm)}
    return set(filter_predicates(filt))


#: The narrowing kinds that name a colour, checked given the card's colours.
_COLOUR_KINDS: frozenset[str] = frozenset({"HasColor", "NotColor", "ColorCount"})


def _compares(value: int, comparator: str, n: int) -> bool:
    """``value`` against ``n`` by a narrowing's comparator (``LE``, ``LT``,
    ``GE``, ``GT``, ``EQ``); ``False`` for any other."""
    return {
        "LE": value <= n,
        "LT": value < n,
        "GE": value >= n,
        "GT": value > n,
        "EQ": value == n,
    }.get(comparator, False)


def card_meets_narrowing(
    tree: ConceptTree,
    narrowed: tuple[str, ...],
    colors: tuple[str, ...] | None,
    *,
    types: bool = False,
) -> bool | None:
    """Whether the card itself (the face ``tree`` reads, of ``colors``, its
    record's colour letters) is what every narrowing token of a link asks
    (:func:`_card_check`): "a non-Elf creature" leaves out an Elf (Ruthless
    Winnower, an Elf Rogue), "a monocolored creature" a card of two colours
    (Defiler of Souls, {3}{B}{B}{R}; CR 105.2a: "A monocolored object is
    exactly one of the five colors."). ``None`` where a token is one the read
    can't check against the card (a combat state, a counted bound, a chosen
    colour, a colour with no colours given). With ``types`` it also checks a
    core type (``Type:Artifact``) and an ``Either`` token's arms (any one
    will do): the boost number's own-group read (slice B7a); the death reads
    keep today's reading without them."""
    checks = [_card_check(tree, token, colors, types=types) for token in narrowed]
    return None if None in checks else all(checks)


def _card_meets(
    tree: ConceptTree, token: str, colors: tuple[str, ...] | None = None
) -> bool:
    """Whether the card itself is what a narrowing token asks
    (:func:`_card_check`); ``False`` for a token the read can't check against
    the card."""
    return _card_check(tree, token, colors) is True


def _card_check(
    tree: ConceptTree,
    token: str,
    colors: tuple[str, ...] | None,
    *,
    types: bool = False,
) -> bool | None:
    """Whether the card itself is what a narrowing token asks (``Non:Land``,
    ``Subtype:Goblin|Orc``, ``Cmc:LE:3``, ``NonToken``; given the card's
    ``colors``, ``NotColor:Black``, ``ColorCount:EQ:1``; with ``types``,
    ``Type:Artifact`` and ``Either:Subtype:Vehicle|Type:Artifact``); ``None``
    for a token the read can't check against the card."""
    kind, _, rest = token.partition(":")
    if types and kind == "Type":
        return rest in tree.card_types
    if types and kind == "Either":
        arms = [_card_check(tree, arm, colors, types=types) for arm in rest.split("|")]
        return True if True in arms else None if None in arms else False
    if kind in _COLOUR_KINDS:
        if colors is None:
            return None
        words = {COLOR_WORDS.get(c, c) for c in colors}
        if kind == "HasColor":
            return rest in words
        if kind == "NotColor":
            return rest not in words
        comparator, _, number = rest.partition(":")
        if not number.isdigit():
            return None
        return _compares(len(words), comparator, int(number))
    words = {*tree.card_types, *tree.card_subtypes, *tree.card_supertypes}
    if kind == "Non":
        return rest not in words
    if kind == "Subtype":
        return bool(set(rest.split("|")) & set(tree.card_subtypes))
    if kind == "NonToken":
        return True
    if kind in ("WithKeyword", "WithoutKeyword"):
        has = rest in tree.card_keywords
        return has if kind == "WithKeyword" else not has
    if kind in ("HasSupertype", "NotSupertype"):
        has = rest in tree.card_supertypes
        return has if kind == "HasSupertype" else not has
    stat = {"Cmc": tree.cmc, "Power": tree.power, "Toughness": tree.toughness}
    if kind not in stat:
        return None
    comparator, _, number = rest.partition(":")
    value = stat[kind]
    if value is None or not number.lstrip("-").isdigit():
        return None
    return _compares(value, comparator, int(number))


class _Made(NamedTuple):
    """What an instruction made or put onto the battlefield under your control
    (:func:`_made_by`), for a later instruction of the same ability that names
    it (:data:`_MADE_REFERENCES`)."""

    types: tuple[str, ...]
    #: Whether it can be a creature.
    creature: bool
    #: Tokens the instruction created, rather than a card it moved.
    tokens: bool


#: The effects that make tokens a later instruction names: the token family's
#: verbs, read by the body links (``links.bodies``) and their outcomes' arms
#: (``bodies.body_arms_read``).
TOKEN_MAKERS: frozenset[str] = frozenset({"Token", "CopyTokenOf"})


def _made_by(
    tree: ConceptTree,
    node: TypedMirrorNode,
    holder: object = _THE_CARD,
    unit: AbilityUnit | None = None,
) -> _Made | None:
    """What ``node`` makes or puts onto the battlefield under your control, if
    anything: creature tokens ("Create three 1/1 red Human creature tokens" —
    Thatcher Revolt; a token copy of "target nonlegendary creature you control"
    — Kiki-Jiki, Mirror Breaker; of "this creature", the creature an Aura
    grants the ability to — Splinter Twin), or a card put onto the battlefield
    under your control ("Return enchanted creature card to the battlefield
    under your control" — Animate Dead; CR 110.2: a permanent's controller is
    the player under whose control it entered). Tokens another player creates
    and cards that enter under another player's control are not."""
    tag = tag_of(node)
    if tag in TOKEN_MAKERS:
        if tag_of(getattr(node, "owner", None)) not in (None, "Controller"):
            return None
        if tag == "Token":
            types = tuple(
                kind for kind in list_field(node, "types") if kind in PERMANENT_TYPES
            )
            return _Made(types, "Creature" in types, tokens=True)
        copied = copied_object(tree, node, holder, unit)
        named = _named_types(tree, node, copied, None)
        added = tuple(
            kind
            for mod in list_field(node, "additional_modifications")
            if tag_of(mod) == "AddType"
            and (kind := getattr(mod, "core_type", None)) in PERMANENT_TYPES
        )
        creature = filter_can_name_creature(
            copied, self_is_creature=tree.is_type("Creature")
        )
        types = tuple(dict.fromkeys((*named, *added)))
        # a copy of what the read can't type ("a token that's a copy of it"
        # for each artifact — Saheeli, the Gifted) is no creature it knows of
        return _Made(types, creature is True or "Creature" in types, tokens=True)
    origin = getattr(node, "origin", None)
    if (
        tag in ("ChangeZone", "ChangeZoneAll")
        and getattr(node, "destination", None) == "Battlefield"
        and origin != "Battlefield"
        # a card with no origin named comes from a zone off the battlefield
        # when it enters under your control ("You may put a creature card from
        # it onto the battlefield under your control" — Zara, Renegade
        # Recruiter: a move to the battlefield is no move from it)
        and (origin is not None or getattr(node, "enters_under", None) == "You")
    ):
        moved = _what_it_names(tree, unit, node, getattr(node, "target", None))
        if getattr(node, "enters_under", None) != "You" and (
            filter_controller(moved) != "You"
        ):
            return None
        if tag_of(moved) == "AttachedTo":
            moved = tree.card_enchant_filter
        creature = filter_can_name_creature(moved, self_is_creature=False)
        types = _named_types(tree, node, moved, None)
        return _Made(types, creature is not False and bool(types), tokens=False)
    return None


def given_up(tree: ConceptTree, node: object) -> bool:
    """A sacrifice that is the price of what follows (``terms.paid_on_resolution``)."""
    if tag_of(node) != "Sacrifice":
        return False
    at = terms.site(tree, node)
    return at is not None and terms.paid_on_resolution(at)


def copied_object(
    tree: ConceptTree,
    node: TypedMirrorNode,
    holder: object = _THE_CARD,
    unit: AbilityUnit | None = None,
) -> object:
    """The object a ``CopyTokenOf`` copies, where the ability says: its
    target, or what a reference in it names (:func:`_what_it_names`)."""
    copied = getattr(node, "target", None)
    if tag_of(copied) in (None, "None"):
        # "a token that's a copy of target attacking creature …" phase
        # writes on the copy's ``source_filter`` (Mirror-Style Master)
        copied = getattr(node, "source_filter", None)
    if tag_of(copied) == "AttachedTo" and tree.card_enchant_filter is not None:
        # "a copy of that creature", the enchanted one (Mirror Mockery):
        # what the Aura's enchant ability names (CR 303.4a)
        return tree.card_enchant_filter
    if tag_of(copied) == "SelfRef" and holder is not _THE_CARD:
        return holder
    named = _what_it_names(tree, unit, node, copied)
    return named if unit is None else _exiled_by_another(tree, unit, named)


#: The tag of "a card exiled with this": what an ability of the card exiled.
_EXILED_WITH_IT = "ExiledBySource"


def _exiled_by_another(tree: ConceptTree, unit: AbilityUnit, named: object) -> object:
    """``named``, or, where it says "the exiled card" of another ability of the card
    (CR 607.2a: linked to it), what that ability exiled: The Cloning of Shredder's
    second chapter copies the creature card its first one exiled."""
    if tag_of(named) != "TrackedSet" and not any(
        tag_of(arm) == _EXILED_WITH_IT for arm in iter_typed_nodes(named)
    ):
        return named
    exiled = (
        getattr(one.node, "target", None)
        for other in tree.units
        if other is not unit
        for one in other.effects
        if tag_of(one.node) == "ChangeZone"
        and getattr(one.node, "destination", None) == "Exile"
    )
    return next(exiled, named)


def makes_creature_tokens(
    tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode
) -> bool:
    """Whether a token instruction surely makes creature tokens you control
    (``bodies``): a ``Token`` whose types name a creature, or a token copy
    (``CopyTokenOf``; CR 707.2: a copy takes the copiable values of what it
    copies, its printed card types among them) that is a creature whatever is
    chosen — of the card itself where it is a creature (Homunculus Horde), of
    what a filter naming only creatures names ("a copy of that creature" —
    Ratadrabik of Urborg; "target creature card from your graveyard" —
    Séance), or with ``Creature`` added (CR 707.9b: a type the copy effect
    adds is part of the copiable values — Nexus of Becoming's "3/3 Golem
    artifact creature in addition to its other types"). A creature some other
    effect animated copies as what it is printed as (CR 707.2's Chimeric
    Staff), a case the read leaves aside. A copy of what may be no creature
    ("another target nonland permanent you control" — Extravagant
    Replication; "an artifact or creature" — Vesuvan Duplimancy; "target token
    you control") and one whose card types are set without ``Creature``
    (Shelob, Child of Ungoliant's Food) are not; nor are tokens another player
    creates ("each opponent creates": ``reads.opponents_carry_out``)."""
    tag = tag_of(node)
    if tag not in TOKEN_MAKERS or tag_of(getattr(node, "owner", None)) not in (
        None,
        "Controller",
    ):
        return False
    if opponents_carry_out(tree, unit, node):
        return False
    if tag == "Token":
        return "Creature" in list_field(node, "types")
    mods = list_field(node, "additional_modifications")
    set_types = [
        list_field(mod, "core_types") for mod in mods if tag_of(mod) == "SetCardTypes"
    ]
    if set_types:
        return "Creature" in set_types[-1]
    if any(
        tag_of(mod) == "AddType" and getattr(mod, "core_type", None) == "Creature"
        for mod in mods
    ):
        return True
    copied = copied_object(tree, node, unit=unit)
    if tag_of(copied) == "SelfRef":
        return tree.is_type("Creature")
    return tag_of(copied) in _FILTERS and all(
        filter_names_creatures(arm) for arm in or_arms(copied)
    )


def _what_it_names(
    tree: ConceptTree, unit: AbilityUnit | None, node: TypedMirrorNode, target: object
) -> object:
    """The filter a reference in ``node`` names, where the ability says: an
    "it" the chain's thread or an earlier choice gives an object ("exile
    target creature card … Create a token that's a copy of it" — Blastoneuron;
    "Choose X target creatures your opponents control. For each of them, create
    a token that's a copy of that creature" — Dominion Infiltration), what a
    trigger watched ("Whenever a nontoken Equipment you control enters, create a
    token that's a copy of it" — Firion, Wild Rose Warrior). Else ``target``."""
    if unit is None:
        return target
    if tag_of(target) in (*_IT, "TrackedSet"):
        found = named_object(unit, node)
        if tag_of(found) in _FILTERS:
            return found
        chosen = _chosen_before(unit, node)
        if chosen is not None:
            return chosen
        # "For each artifact you control, create a token that's a copy of it"
        # (Saheeli, the Gifted): the object the repeat counts
        for holder in iter_typed_nodes(unit.node):
            if getattr(holder, "effect", None) is node:
                counted = getattr(
                    getattr(getattr(holder, "repeat_for", None), "qty", None),
                    "filter",
                    None,
                )
                if tag_of(counted) in _FILTERS:
                    return counted
        # "exile target creature card … Create a token that's a copy of it"
        # (Blastoneuron): the last object an earlier instruction named; the
        # trigger's own object read below ("Whenever another nontoken creature
        # you control dies, exile it. If you do, create a token that's a copy
        # of that creature" — Hofri Ghostforge)
        earlier = None
        for cnode in unit.effects:
            if cnode.node is node:
                break
            named = getattr(cnode.node, "target", None)
            if tag_of(cnode.node) == "ChooseFromZone" and tag_of(node) == "CopyTokenOf":
                # "a copy of a card exiled with this Saga" (The Cloning of
                # Shredder): the one picked as the ability resolves
                named = getattr(cnode.node, "filter", None)
            if tag_of(named) in _FILTERS or tag_of(named) == "TriggeringSource":
                earlier = named
        if tag_of(earlier) in _FILTERS:
            return earlier
        if earlier is not None:
            target = earlier
    if tag_of(target) in _EVENT_OBJECTS:
        event = _event_object(tree, unit, target)
        if event not in (None, _A_CREATURE):
            return event
    return target


def _made_link(
    tree: ConceptTree,
    node: TypedMirrorNode,
    made: _Made,
    route: str,
    reach: str,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
    unit: AbilityUnit | None,
    root: object,
    leaves: bool,
    mana: int | None,
    share: terms.Share | None = None,
) -> DeathLink | None:
    """The link of an instruction on what the same ability just made or put
    onto the battlefield (:class:`_Made`): yours, of the types it was made
    with, and only those tokens where it made tokens ("Sacrifice it at the
    beginning of the next end step" — Kiki-Jiki, Mirror Breaker; "Exile that
    token at the beginning of the next end step" — Splinter Twin)."""
    tag = tag_of(node) or ""
    to = "graveyard"
    if route == "move":
        origin = getattr(node, "origin", None)
        destination = getattr(node, "destination", None) or _LEAVE_DESTINATIONS.get(tag)
        if origin not in (None, "Battlefield") or destination not in _OFF_BATTLEFIELD:
            return None
        to = destination.lower()
        if to != "graveyard" and not leaves:
            return None
    if not made.creature and (not leaves or route in _CREATURE_ROUTES):
        return None
    if reach == "one" and (
        acts_on_a_group(node, unit)
        or sacrifices_every_match(node)
        or tag_of(getattr(node, "target", None)) == "TrackedSet"  # "those tokens"
    ):
        reach = "all"
    return _death_link(
        tree,
        route,
        whose="yours",
        reach=reach,
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb=tag,
        tokens_only=made.tokens,
        types=("Creature",) if route in _CREATURE_ROUTES else made.types,
        to=to,
        place=library_place(node) if to == "library" else "",
        creature=made.creature,
        amount=_amount(node),
        mana=mana,
        **_record_facts(
            terms.site(tree, node),
            {
                "via": legacy.VIA_MADE,
                "unit": unit,
                "root": root,
                "node": node,
                "role": role,
                "route": route,
            },
            share=share,
        ),
    )


def watches_your_land_entering(unit: AbilityUnit) -> bool:
    """Whether a trigger waits for a land of yours entering the battlefield
    and nothing more ("Whenever a land you control enters" — Lotus Cobra;
    landfall, an ability word with no rules of its own, CR 207.2c): phase's
    ``ChangesZone`` to the battlefield of a ``Land`` its controller controls,
    with no narrowing past "another", no constraint on the event, from no
    named zone, under no "if" and working from the battlefield. A land an
    opponent controls, a land of a type, a second land in a turn (a
    constraint), a land entering "from exile" (phase's ``origin``: Faldorn,
    Dread Wolf Herald), a trigger with an "if" (``condition``: "enters
    tapped" — Tiller Engine; "seven or more lands" — Nissa, Vastwood Seer)
    and one that works from another zone (``trigger_zones``: Skyclave Shade's
    graveyard) are not it. The number rates it at the share of your turns on
    which you play a land (``impact.Board.land_drop``; Dan's decision,
    2026-11-30)."""
    if unit.origin != "trigger" or unit.trigger_event != "enters":
        return False
    node = unit.node
    if getattr(node, "destination", None) not in (None, "Battlefield"):
        return False
    if getattr(node, "constraint", None) is not None:
        return False
    if getattr(node, "origin", None) is not None:
        return False
    if getattr(node, "condition", None) is not None:
        return False
    if list_field(node, "trigger_zones") not in ([], ["Battlefield"]):
        return False
    watched = getattr(node, "valid_card", None)
    return (
        tag_of(watched) == "Typed"
        and list_field(watched, "type_filters") == ["Land"]
        and getattr(watched, "controller", None) == "You"
        and set(filter_predicates(watched)) <= {"Another"}
    )


def _watched(unit: AbilityUnit) -> object:
    """The object a trigger watches (the shared read,
    ``reads.trigger_watched``)."""
    return trigger_watched(unit.node)


def _event_object(
    tree: ConceptTree, unit: AbilityUnit | None, target: object
) -> object | None:
    """The filter of the object a trigger's event reference names
    (:data:`_EVENT_OBJECTS`): for ``EventTarget``, what the event happened to
    — the damaged creature a damage trigger names as its ``valid_target``
    ("Whenever a Sliver deals combat damage to a creature, destroy that
    creature" — Toxin Sliver), else the watched object; for the others, the
    watched object (:func:`_watched`). The object an Aura or Equipment is on
    (``AttachedTo``) is what the Aura's enchant ability allows (CR 303.4a:
    "Enchant land" — Kudzu) or a creature (:data:`_A_CREATURE`, CR 301.5). An
    Aura's "it" in a trigger on its enchanted permanent's controller ("At the
    beginning of the upkeep of enchanted land's controller, destroy that
    land" — Erosion: phase's ``ParentTargetController``) is that permanent.
    ``None`` where the trigger watches the card itself or nothing."""
    if unit is None or unit.origin != "trigger":
        return None
    trig = unit.node
    watched = None
    if tag_of(target) == "EventTarget":
        watched = getattr(trig, "valid_target", None)
        if tag_of(watched) not in _FILTERS:
            watched = None
    if watched is None:
        watched = _watched(unit)
    if (
        watched is None
        and tag_of(target) in _IT
        and tag_of(getattr(trig, "valid_target", None)) == "ParentTargetController"
    ) or _unattached_from(unit):
        watched = _ATTACHED
    if tag_of(watched) == "AttachedTo" or watched is _ATTACHED:
        if "Equipment" in tree.card_subtypes:
            return _A_CREATURE
        enchant = tree.card_enchant_filter
        return enchant if tag_of(enchant) in _FILTERS else None
    return watched if tag_of(watched) in _FILTERS else None


#: Stands in for an Aura's enchanted object where phase names it only through
#: its controller, or for the permanent the card was attached to
#: (:func:`_event_object`).
_ATTACHED: object = object()


def _unattached_from(unit: AbilityUnit | None) -> bool:
    """Whether a trigger watches the card itself becoming unattached ("Whenever
    this Equipment becomes unattached from a permanent, destroy that
    permanent" — Captain's Hook): its object is the permanent the card was
    attached to, an Equipment's a creature it equipped (CR 702.6a: "Attach to
    target creature you control"; CR 301.5)."""
    return (
        unit is not None
        and unit.origin == "trigger"
        and unit.trigger_event == "unattach"
        and tag_of(_watched(unit)) == "SelfRef"
    )


def _owned_by_you(filt: object) -> bool:
    """Whether a filter with no controller names only permanents you own
    (phase's ``Owned`` property of ``You``): a permanent you own is, but for
    one another player took, one you control (CR 110.2). Read through phase's
    combinators: an ``Or`` names only permanents you own where every arm does
    ("Return one or two target creatures and/or enchantments you own to your
    hand" — Get Out), an ``And`` where any arm does and no arm names another
    player's (each permanent it names meets every arm). "You own" is read as
    yours everywhere, though by the rules another player may control such a
    permanent (the owner's ruling of 2026-12-14, "Yours, everywhere": a
    rescue, not tempo removal)."""
    arms = list_field(filt, "filters")
    if tag_of(filt) == "Or":
        return bool(arms) and all(_owned_by_you(arm) for arm in arms)
    if tag_of(filt) == "And":
        return any(_owned_by_you(arm) for arm in arms) and all(
            filter_controller(arm) in (None, "You") for arm in arms
        )
    return (
        tag_of(filt) == "Typed"
        and filter_controller(filt) is None
        and any(
            tag_of(prop) == "Owned" and getattr(prop, "controller", None) == "You"
            for prop in list_field(filt, "properties")
        )
    )


def _fought(unit: AbilityUnit | None, node: TypedMirrorNode, target: object) -> object:
    """The creature a fight's subject fights, where both are "it": "Choose
    target creature you control and target creature you don't control. ...
    Then those creatures fight each other." (Blizzard Brawl; Joust, Tail
    Swipe, T'Pring, Never Parted): phase writes the fight between two "it"s
    after the two choices, the first the subject, the second the creature it
    fights (CR 701.14a: "Each of those creatures deals damage equal to its
    power to the other creature"), so the fight's target is the last choice
    before it, not the first the chain names. Else ``target``."""
    if (
        unit is None
        or tag_of(node) != "Fight"
        # "those creatures fight each other": both choices as one set (Longstalk Brawl)
        or tag_of(target) not in (*_IT, "TrackedSet")
        or tag_of(getattr(node, "subject", None)) not in _IT
    ):
        return target
    chosen = [
        getattr(c.node, "target", None)
        for c in unit.effects[
            : next(
                (i for i, c in enumerate(unit.effects) if c.node is node),
                len(unit.effects),
            )
        ]
        if tag_of(c.node) == "TargetOnly"
        and tag_of(getattr(c.node, "target", None)) in _FILTERS
    ]
    return chosen[-1] if len(chosen) >= 2 else target


def _population_before(unit: AbilityUnit, node: TypedMirrorNode) -> object | None:
    """The group the instruction just before ``node`` applies a continuous
    effect to (a ``GenericEffect`` whose one static's affected objects are a
    filter, no choice), which a "those" (``TrackedSet``) after it names, or
    ``None``."""
    before = None
    for cnode in unit.effects:
        if cnode.node is node:
            break
        before = cnode.node
    else:
        return None
    if tag_of(before) != "GenericEffect":
        return None
    affected = [
        getattr(sdef, "affected", None)
        for sdef in list_field(before, "static_abilities")
    ]
    if len(affected) != 1 or tag_of(affected[0]) not in _FILTERS:
        return None
    return affected[0]


def _attached_to_an_earlier_object(target: object) -> bool:
    """Whether a filter names permanents attached to an object an earlier
    instruction named ("all Equipment attached to that creature" — Eaten by
    Spiders: phase's ``AttachedTo{Host{ParentTarget}}``), not to any object
    of a type ("all permanents attached to creatures" — End Hostilities)."""
    return any(
        tag_of(prop) == "AttachedTo"
        and tag_of(to := getattr(prop, "to", None)) == "Host"
        and tag_of(getattr(to, "filter", None)) in _BACK_REFERENCES
        for arm in or_arms(target)
        for prop in list_field(arm, "properties")
    )


def _chosen_before(
    unit: AbilityUnit, node: TypedMirrorNode, tags: frozenset[str] = _FILTERS
) -> object | None:
    """The filter of the last choice (phase's ``TargetOnly``) before ``node`` in
    the ability, or ``None``; ``tags``: what a choice's target may be (a
    filter, or also "any target": :func:`_the_permanent_or_player`)."""
    chosen = None
    for cnode in unit.effects:
        if cnode.node is node:
            return chosen
        target = getattr(cnode.node, "target", None)
        if tag_of(cnode.node) == "TargetOnly" and tag_of(target) in tags:
            chosen = target
    return None


def _chosen_a_side(root: object, choice: TypedMirrorNode) -> int:
    """How many objects a choice takes from one player: its count of targets, or
    one where the rule over them says each has a different controller
    (``reads.of_different_controllers``: Run Away Together's two are one of theirs
    and one of yours in a game of two)."""
    if any(
        of_different_controllers(rule)
        for rule in effect_target_constraints(root, choice)
    ):
        return 1
    return effect_target_count(root, choice)


def _trigger_object_is_creature(
    tree: ConceptTree,
    unit: AbilityUnit | None,
    node: TypedMirrorNode,
    target: object,
    event: object | None,
) -> bool | None:
    """Whether the object that set a trigger off is a creature: the filter of
    what the event happened to or the trigger watches says ("Whenever a creature
    enters, this enchantment deals 2 damage to it" — Aether Flash; "When
    enchanted creature blocks, destroy it" — Dwindle) (``event``,
    :func:`_event_object`); a trigger watching the card names the creature in
    combat with it, or the card. ``None`` where neither says."""
    if unit is None or unit.origin != "trigger":
        return None
    if event is _A_CREATURE:
        return True
    if event is not None:
        return filter_can_name_creature(event, self_is_creature=False)
    if tag_of(_watched(unit)) == "SelfRef":
        other = object_recipient(unit, target, node) == "opponents"
        return other or tree.is_type("Creature")
    return None


def _just_taken(unit: AbilityUnit | None, target: object) -> bool:
    """Whether ``target`` is the permanent ``unit`` has gained control of."""
    taken = unit is not None and control_of_its_target(unit) is not None
    return taken and tag_of(target) in _FILTERS


def _sacrificed_it_side(
    unit: AbilityUnit, node: TypedMirrorNode, target: object, reading: str
) -> str:
    """Whose permanent a sacrificed "it" is, where the ability's structure
    names nobody who sacrifices (``sacrificing_side`` reads the ones it
    names). Phase writes three texts as this one node, and the recovery stage
    marks which (``ConceptNode.sacrificed_it``, ``reading`` here):

    * ``"controller"`` — the object's controller is told to sacrifice it, so
      the side is the named object's: either player's for "Target artifact
      creature's controller sacrifices it" (Arcum Dagsson), another player's
      for the creature in combat with the card (Basalt Golem);
    * ``"card"`` — the text names the card itself (Heart Wolf's "sacrifice
      this creature", bound by phase to the ability's target);
    * ``""`` — you are told to sacrifice it ("Sacrifice it at the beginning of
      the next end step" — Slave of Bolas), and a player sacrifices only a
      permanent they control (CR 701.21a), so it is yours or nothing."""
    if reading == "card":
        return "self"
    if reading != "controller":
        # but one the ability has just taken from its owner is gone for good, the
        # removal it is: "gain control of target creature until end of turn. ... if
        # this spell was kicked, sacrifice that creature at the beginning of the next
        # end step" (In Thrall to the Pit)
        taken = _just_taken(unit, target)
        return _side(filter_controller(target, unit), "either") if taken else "yours"
    if tag_of(target) in _FILTERS:
        return _side(filter_controller(target, unit), "either")
    return "theirs" if _it_side(unit, node, target) == "theirs" else "either"


def _it_side(unit: AbilityUnit | None, node: TypedMirrorNode, target: object) -> str:
    """Whose an "it" is, where the ability says (``boosts.object_recipient``):
    the creature in combat with the card is another player's ("Whenever this
    creature becomes blocked by a creature, destroy that creature" — Sylvan
    Basilisk, CR 509.1a), a trigger watching the card names the card, and one
    watching your permanents names yours ("Whenever a creature you control
    enters, … destroy that creature" — The Sibsig Ceremony). ``""`` where it
    doesn't: that read's "yours" takes in a filter with no controller.

    A filter of what the controller of the object the ability names controls
    ("each other creature that player controls": phase's
    ``ParentTargetController``) is that object's side: the ability's object
    target (``reads.root_target_filter``, which ``ParentTargetController``
    resolves through, read by its side as the terms record's object controller
    and the lanes read it): an opponent's where the target must be one an
    opponent controls ("Target creature an opponent controls deals damage
    equal to its power to each other creature that player controls" — Alpha
    Brawl), yours where it must be yours, ``""`` where it can be either's
    (Declaration in Stone's "target creature and all other creatures its
    controller controls"; CR 110.2: a permanent has one controller)."""
    if unit is None:
        return ""
    if filter_controller(target, unit) == "ParentTargetController":
        return _side(filter_controller_side(root_target_filter(unit)), "")
    if tag_of(target) not in _BACK_REFERENCES:
        return ""
    named = object_recipient(unit, target, node)
    if named == "opponents":
        return "theirs"
    if named == "self":
        return "self"
    if named == "yours" and unit.origin == "trigger":
        return _side(filter_controller(_watched(unit), unit), "").replace("theirs", "")
    return ""


def _the_watched_opponents(unit: AbilityUnit | None, target: object) -> bool:
    """Whether a filter names what the opponent a trigger watched controls: "deals
    noncombat damage to an opponent, ... target creature that player controls"
    (Fear of Burning Alive)."""
    return (
        unit is not None
        and filter_controller(target, unit) == "TriggeringPlayer"
        and triggering_player_side(unit) == "opponents"
    )


def _none_of_yours(target: object) -> bool:
    """Whether a filter leaves out every permanent you control: "each player
    chooses a creature you don't control" (Sadistic Shell Game: an ``And`` of the
    creature and a ``Not`` of a permanent of yours)."""
    if tag_of(target) != "And":
        return False
    return any(
        tag_of(arm) == "Not"
        and filter_controller(left_out := getattr(arm, "filter", None)) == "You"
        and filter_core_types(left_out) == ("Permanent",)
        and not filter_predicates(left_out)
        for arm in list_field(target, "filters")
    )


def _names_type(arm: object, kind: str) -> bool:
    """Whether a filter's arm names a card type, alone or as one of several ("any
    target that isn't a Dragon", Wrathful Red Dragon: ``AnyOf`` creature,
    planeswalker and battle; CR 115.4)."""
    return kind in filter_core_types(arm) or any(
        getattr(word, "key", None) == "AnyOf" and kind in list_field(word, "inner")
        for word in list_field(arm, "type_filters")
    )


def _counter_damage_links(
    tree: ConceptTree,
    node: TypedMirrorNode,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
    unit: AbilityUnit | None = None,
    mana: int | None = None,
    share: terms.Share | None = None,
    root: object = None,
) -> Iterator[DeathLink]:
    """The wider walk's links for damage that can be dealt to a planeswalker
    or a battle (:data:`DAMAGE_ROUTES`), one a type: "any target" (CR 115.4), a
    filter naming the type ("target player or planeswalker"), or the player or
    planeswalker a creature attacks. Whose it is comes from the arm naming the
    type: "target opponent or planeswalker" is any planeswalker. ``root`` is
    the ability an ability the card hands out is read from (its ``unit``'s
    otherwise)."""
    tag = tag_of(node) or ""
    if EFFECT_ROUTES.get(tag, ("", ""))[0] != "damage":
        return
    target = getattr(node, "target", None)
    if unit is not None and tag_of(target) in _IT:
        # "Choose target creature or planeswalker ... deals that much damage to that
        # permanent" (Galvanic Discharge): what the "it" names, as :func:`_link` reads
        target = named_object(unit, node) or target
    target = _the_permanent_or_player(unit, node, target)
    by_tag = _DAMAGE_TARGET_TAGS.get(tag_of(target) or "", ())
    # a mass verb over the targets chosen before it ("to each of them", Comet Storm)
    # is no sweep, as :func:`_link` reads it
    named = tag_of(getattr(node, "target", None)) == "ParentTarget"
    grouped = acts_on_a_group(node, unit) and not named
    reach = "all" if grouped else "one" if named else EFFECT_ROUTES[tag][1]
    # the ability is the one handed out where there is one (``root``)
    ability = root if root is not None else getattr(unit, "node", None)
    targeted = ability is not None and effect_targets_object(
        ability, node, unit, named_object(unit, node) if unit is not None else target
    )
    for kind, route in DAMAGE_ROUTES.items():
        arms = [arm for arm in or_arms(target) if _names_type(arm, kind)]
        if not arms and kind not in by_tag:
            continue
        yield _death_link(
            tree,
            route,
            whose="theirs"
            if arms and _the_watched_opponents(unit, arms[0])
            else _side(filter_controller(arms[0], unit), "either")
            if arms
            else _DAMAGE_TARGET_SIDES.get(tag_of(target) or "", "either"),
            reach=reach,
            role=role,
            delivery=delivery,
            repeatable=repeatable,
            verb=tag,
            types=(kind,),
            creature=False,
            amount=_amount(node),
            amount_at=_walker_size(tree, node, unit, delivery, ability),
            amount_least=_size_least(
                (_amount(node) is None and _counted_size(node)) or None,
                tree,
                unit,
                node,
                delivery,
            ),
            bite=_bites(tag, node),
            mana=mana,
            targeted=targeted,
            **_record_facts(
                terms.site(tree, node),
                {
                    "via": legacy.VIA_DAMAGE_TO,
                    "unit": unit,
                    "root": unit.node if unit is not None else None,
                    "node": node,
                    "role": role,
                    "route": route,
                },
                share=share,
            ),
        )


def _moves_to(
    tree: ConceptTree,
    node: TypedMirrorNode,
    target: object,
    *,
    leaves: bool,
    unit: AbilityUnit | None = None,
) -> str | None:
    """Where a move puts a permanent it takes off the battlefield, or ``None``
    when it is no such move. A death is the move the rules define it as (CR
    700.4), stated: battlefield to graveyard. The wider read also takes a move
    with no stated origin whose target is a permanent — phase marks a card in
    another zone with its zone (``InZone``) — to exile, a hand or a library,
    and never the return half of a blink (a back-reference). A trigger's own
    object is a permanent where the trigger watches one, as a destroy of it
    is read (:func:`_event_object`, :func:`_trigger_object_is_creature`):
    "Whenever a creature becomes the target of a spell or ability, return that
    creature to its owner's hand" (Cowardice); "Whenever this creature blocks
    a creature, return that creature to its owner's hand at end of combat"
    (Wall of Tears)."""
    origin = getattr(node, "origin", None)
    destination = getattr(node, "destination", None)
    if (origin, destination) == _DIES:
        return "graveyard"
    if not leaves:
        return None
    destination = destination or _LEAVE_DESTINATIONS.get(tag_of(node) or "")
    if origin not in (None, "Battlefield") or destination not in _OFF_BATTLEFIELD:
        return None
    if destination == "Graveyard" or not (
        _names_a_permanent(tree, target)
        or _an_event_permanent(tree, unit, node, target)
    ):
        return None
    return destination.lower()


#: The trigger events whose object is a permanent on the battlefield that the
#: event leaves there: a creature that becomes a target (Cowardice), a blocked
#: or blocking creature (Wall of Tears, Elven Warhounds), a land tapped for
#: mana (Storm Cauldron).
_EVENTS_ON_THE_BATTLEFIELD: frozenset[str] = frozenset(
    {"becomes_target", "blocks", "becomes_blocked", "tapsformana"}
)


def _library_place(node: TypedMirrorNode, root: object) -> str:
    """``reads.library_place``, and the owner's choice phase writes as an option and
    what follows where it is not taken ("Its owner may put it on top of their library.
    ... If they didn't ..., they put it on the bottom": Clash of Elements)."""
    place = library_place(node)
    if place == "top" and moves_it_either_way(root, node):
        return "top_or_bottom"
    return place


def _after_another_instruction(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether an instruction of ``unit`` other than the setting up of a
    delayed trigger comes before ``node``."""
    for cnode in unit.effects:
        if cnode.node is node:
            return False
        if tag_of(cnode.node) != "CreateDelayedTrigger":
            return True
    return False


def _an_event_permanent(
    tree: ConceptTree, unit: AbilityUnit | None, node: TypedMirrorNode, target: object
) -> bool:
    """Whether a trigger's reference to its event's object (``TriggeringSource``,
    ``EventTarget``, or an "it" no earlier instruction names) names a
    permanent: the filter of what the event happened to or the trigger
    watches names one (:func:`_event_object`), or the trigger watches the card
    and names the creature in combat with it
    (:func:`_trigger_object_is_creature`). Read only for a trigger whose event
    finds its object on the battlefield and leaves it there
    (:data:`_EVENTS_ON_THE_BATTLEFIELD`): an "it" after a death, a reveal or a
    cast names a card in another zone ("When ~ dies, exile it")."""
    if (
        unit is None
        or unit.origin != "trigger"
        or unit.trigger_event not in _EVENTS_ON_THE_BATTLEFIELD
        or tag_of(target) not in _EVENT_OBJECTS
    ):
        return False
    if tag_of(target) in _IT and (
        named_object(unit, node) is not None or _after_another_instruction(unit, node)
    ):
        # an "it" after an instruction of the ability's own names what that
        # instruction found ("look at the top five cards (...) put it into your
        # hand" — Whiskervale Forerunner)
        return False
    event = _event_object(tree, unit, target)
    if event is _A_CREATURE:
        return True
    if event is not None:
        return _names_a_permanent(tree, event)
    return _trigger_object_is_creature(tree, unit, node, target, None) is True


def _names_a_permanent(tree: ConceptTree, filt: object) -> bool:
    """Whether a move's target is a permanent on the battlefield: the card
    itself where it is a permanent, or a filter with a permanent type or a
    creature type and no other zone."""
    tag = tag_of(filt)
    if tag == "SelfRef":
        return any(tree.is_type(kind) for kind in PERMANENT_TYPES)
    if tag in ("Or", "And"):
        parts = [_names_a_permanent(tree, part) for part in list_field(filt, "filters")]
        return all(parts) if tag == "And" else any(parts)
    if tag != "Typed":
        return False
    zones = {
        getattr(prop, "zone", None)
        for prop in list_field(filt, "properties")
        if tag_of(prop) == "InZone"
    }
    if not zones <= {"Battlefield"}:
        return False
    return bool(_filter_types(filt))


def _names_tokens_of_any_type(filt: object) -> bool:
    """Whether a filter, or an arm of its ``Or``, names tokens and no type
    ("sacrifice a token or a land" — West Wind Avatar): a token on the
    battlefield is a permanent of whatever type it is (CR 110.1)."""
    return any(
        tag_of(arm) == "Typed"
        and not list_field(arm, "type_filters")
        and "Token" in filter_predicates(arm)
        for arm in or_arms(filt)
    )


def _filter_types(filt: object) -> list[str]:
    """The permanent types a filter names: its core types, and the type each
    subtype it names belongs to ("target Equipment" is an artifact, "target
    nontoken Rebel" a creature, "all Islands" lands — CR 205.3g-m)."""
    named = [kind for kind in filter_core_types(filt) if kind in PERMANENT_TYPES]
    if _names_tokens_of_any_type(filt):
        named.append("Permanent")
    for subtype in filter_subtypes(filt):
        kind = subtype_card_type(subtype)
        if kind is None and subtype.lower() in LAND_SUBTYPES:
            kind = "Land"
        if kind in PERMANENT_TYPES:
            named.append(kind)
    return named


def _named_types(
    tree: ConceptTree, node: TypedMirrorNode, target: object, cnode: ConceptNode | None
) -> tuple[str, ...]:
    """The permanent types an instruction names: its filter's core types, the
    card's own for the card itself, a keep-one sacrifice's categories, or — for
    a back-reference — the types the tree read for it."""
    if tag_of(target) == "SelfRef":
        named = [kind for kind in PERMANENT_TYPES if tree.is_type(kind)]
    else:
        named = _filter_types(target)
        if tag_of(node) == "ChooseAndSacrificeRest":
            named += list_field(node, "categories")
        if not named and cnode is not None:
            named = [kind for kind in PERMANENT_TYPES if kind in cnode.subject]
    return tuple(dict.fromkeys(kind for kind in named if kind in PERMANENT_TYPES))


def _excludes_legendary(filt: object) -> bool:
    """Whether every part of a copy's target filter rules out a legendary
    permanent ("target nonlegendary creature you control" — Kiki-Jiki, Mirror
    Breaker)."""
    tag = tag_of(filt)
    if tag in ("Or", "And"):
        parts = [_excludes_legendary(part) for part in list_field(filt, "filters")]
        return any(parts) if tag == "And" else bool(parts) and all(parts)
    return any(
        tag_of(prop) == "NotSupertype" and getattr(prop, "value", None) == "Legendary"
        for prop in list_field(filt, "properties")
    )


def _legend_link(
    tree: ConceptTree,
    node: TypedMirrorNode,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
    unit: AbilityUnit | None,
    share: terms.Share | None = None,
) -> DeathLink | None:
    """The legend rule's link (CR 704.5j) for a copy effect: you end up with two
    legendary creatures of one name, choose one, and the other is put into its
    owner's graveyard. Only where the copy can be of a legendary creature you
    control and stays legendary: not a copy "except it isn't legendary" (a
    ``RemoveSupertype`` among the copy's modifications — Helm of the Host,
    Spark Double), not a copy under a name of its own ("except his name is
    Taskmaster, Mercenary Mimic": the rule asks one name of the two), not a copy of a
    card that is on no battlefield (Shifting Woodland's "target permanent card in
    your graveyard": the card copied is no permanent beside it), not a target that
    has to be nonlegendary, not a creature an opponent has to control, and not a card
    whose own static switches the rule off (``reads.has_structural_legend_rule_off``
    — Sakashima of a Thousand Faces). A copy of the card itself needs the card to be
    legendary."""
    target = getattr(node, "target", None)
    if any(
        tag_of(mod) == "SetName"
        or (
            tag_of(mod) == "RemoveSupertype"
            and getattr(mod, "supertype", None) == "Legendary"
        )
        for mod in list_field(node, "additional_modifications")
    ):
        return None
    zones = filter_named_zones(target)
    if zones and "Battlefield" not in zones:
        return None
    if has_structural_legend_rule_off(tree) or _excludes_legendary(target):
        return None
    if tag_of(target) == "SelfRef":
        if not (tree.is_type("Creature") and "Legendary" in tree.card_supertypes):
            return None
    elif not filter_can_name_creature(
        target, self_is_creature=tree.is_type("Creature")
    ):
        return None
    if filter_controller(target, unit) == "Opponent":
        return None
    return _death_link(
        tree,
        "legend",
        whose="yours",
        reach="one",
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb=tag_of(node) or "",
        **_record_facts(
            terms.site(tree, node),
            {"via": legacy.VIA_LEGEND, "unit": unit, "node": node, "role": role},
            share=share,
        ),
        # CR 704.5j: only a legendary permanent dies to the legend rule, so a
        # copy of a creature the target only names (City of Death's "target
        # non-Saga token you control") takes one where that creature is
        # legendary; a copy of the card itself is checked above
        narrowed=()
        if tag_of(target) == "SelfRef"
        else tuple(sorted({*_narrowing(target), "HasSupertype:Legendary"})),
    )


def _recovered_link(
    tree: ConceptTree,
    unit: AbilityUnit,
    cnode: ConceptNode,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
    share: terms.Share | None = None,
    leaves: bool = False,
) -> DeathLink | None:
    """The link of a node phase left unparsed (``Unimplemented``), read off the
    recovery stage's concept, subject and scope for it; one that names no
    creature, or moves a permanent off the battlefield to another zone than
    a graveyard, is :func:`_recovered_wider_link`'s. A mass sacrifice is
    every player it names sacrificing ("each player sacrifices X creatures" —
    Gluttonous Hellkite; "each opponent sacrifices a non-Gorgon creature" —
    Pharika's Spawn): an edict of each of them, one link per player. A clause
    that follows a coin flip phase typed with no outcome is that flip's outcome
    ("each player flips a coin. Each player whose coin comes up tails
    sacrifices a creature" — Goblin Assassin; CR 705.2), so it happens only on
    the flip's result.

    The recovery's scope is whose turn of phrase the clause is (its actor),
    not whose permanent it takes: a sacrifice is its actor's, any other
    instruction takes either side's, an opponent's where the clause's scope
    or an earlier choice names one ("Target opponent chooses any number of
    creatures they control … destroy each of the chosen creatures that didn't
    attack" — Oracle en-Vec). A targeted destruction takes the first permanent
    it names ("Destroy target Aura attached to a creature you control" —
    Miracle Worker: an Aura)."""
    reading = cnode.subject
    route = recovered_route(cnode)
    if route is None:
        return None
    if "Creature" not in reading:
        if route == "fight":
            return _recovered_fight(
                tree,
                unit,
                cnode,
                role,
                delivery=delivery,
                repeatable=repeatable,
                share=share,
            )
        return _recovered_wider_link(
            tree,
            unit,
            cnode,
            role,
            route,
            delivery=delivery,
            repeatable=repeatable,
            leaves=leaves,
            share=share,
        )
    found = terms.site(tree, cnode.node)
    read = {
        "via": legacy.VIA_RECOVERED,
        "unit": unit,
        "node": cnode.node,
        "role": role,
        "route": route,
        "subject": tuple(reading),
    }
    if "Self" in reading and route == "sacrifice":
        # "sacrifice ~ unless you exile the top creature card of your
        # graveyard" (Circling Vultures): the card itself
        if not tree.is_type("Creature"):
            if "Equipment" not in tree.card_subtypes:
                return None
            # an Equipment's "sacrifice it" is the creature it equips, yours
            # (CR 701.21a: a player sacrifices a permanent they control):
            # "if equipped creature didn't deal combat damage to a creature
            # this turn, sacrifice it" (Thirsting Axe)
            return _death_link(
                tree,
                route,
                whose="yours",
                reach="one",
                role=role,
                delivery=delivery,
                repeatable=repeatable,
                verb="Unimplemented",
                **_record_facts(found, read, share=share),
            )
        return _death_link(
            tree,
            route,
            whose="self",
            reach="one",
            role=role,
            delivery=delivery,
            repeatable=repeatable,
            verb="Unimplemented",
            **_record_facts(found, read, share=share),
        )
    mass = "Mass" in reading
    if (
        route == "damage"
        and "Player" in reading
        and not ({"Targeted", "AnyTarget", "EachPermanent"} & set(reading))
    ):
        # "deal damage to the player equal to the number of creatures tapped
        # this way" (Angel's Trumpet): a player is dealt the damage, and the
        # creatures only count it. So also where the players are each
        # ("Searing Rays deals damage to each player equal to the number of
        # creatures of that color that player controls."; Mjölnir, Storm
        # Hammer's "each opponent equal to the number of tapped creatures that
        # opponent controls"; Olórin's Searing Light's "each opponent equal to
        # the power of the creature they exiled"): the "each" is the players
        # (``Mass``), and no creature is the verb's object unless the reading
        # names every permanent of a type as one (``EachPermanent``: "deal
        # damage (...) to that player and each creature that player controls"
        # — Incite Rebellion, a sweep)
        return None
    if "Targeted" in reading and not mass and route == "destroy":
        first = next((w for w in reading if _word_type(w)), None)
        if first is not None and _word_type(first) != "Creature":
            # "Destroy target Aura attached to a creature" (Devout Harpist):
            # an Aura, which the wider walk reads
            return _recovered_wider_link(
                tree,
                unit,
                cnode,
                role,
                route,
                delivery=delivery,
                repeatable=repeatable,
                leaves=leaves,
                share=share,
            )
    edict = mass and route == "sacrifice"
    chosen = opponent_chose_before(unit, cnode.node)
    if route == "sacrifice":
        whose = _side(cnode.scope, "either")
    elif cnode.scope == "opponents" or chosen:
        whose = "theirs"
    elif YOUR_TARGET in reading:
        # "~ deals damage to target creature you control equal to the damage
        # dealt to you this turn" (Simulacrum): the recovery's mark for a
        # target the clause qualifies as yours
        whose = "yours"
    else:
        whose = "either"
    # "Target opponent chooses any number of creatures they control … destroy
    # each of the chosen creatures that didn't attack" (Oracle en-Vec): the
    # opponent picks which of theirs it reaches, no sweep, and may pick none
    # (their decision: the record's, ``terms``)
    picked = picked_by_an_opponent(unit, cnode)
    swept = mass and not edict and not picked
    return _death_link(
        tree,
        route,
        whose=whose,
        reach="all" if swept else "one",
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb="Unimplemented",
        each_player=edict,
        giver=edict_giver(unit, cnode.node, side=whose),
        # the recovery stage's mark: the verb's own object is a target, and
        # not "each creature that player controls" beside it (Bonfire of the
        # Damned: the player or planeswalker is the target)
        targeted=TARGET_OBJECT in reading and not mass,
        **_record_facts(found, read, share=share),
        # "each creature that player … controls" after a target player
        # (Angrath, Minotaur Pirate's +2): one player's
        one_player=mass
        and not edict
        and "Targeted" in reading
        and bool(_PLAYER_MARKS & set(reading)),
    )


#: The recovery's marks for a player the clause names.
_PLAYER_MARKS: frozenset[str] = frozenset({"Player", "OtherPlayer"})


def _word_type(word: str) -> str | None:
    """The permanent type a reading's type word names (a subtype as its card
    type: "Aura" an enchantment), or ``None``."""
    if word in PERMANENT_TYPES:
        return word
    kind = subtype_card_type(word)
    return kind if kind in PERMANENT_TYPES else None


def recovered_route(cnode: ConceptNode) -> str | None:
    """The route a clause phase left unparsed takes, read off the recovery
    stage's concept (:data:`RECOVERED_ROUTES`), or ``None``. A clause the
    recovery read as an exile has no route yet (the backlog: its stated
    condition is not marked, ``recovery.mark_unread`` keying the exile family
    on phase's tag, and neither "that player" nor "for each other player" is
    in its reading)."""
    return RECOVERED_ROUTES.get(cnode.concept)


def _recovered_facts(
    tree: ConceptTree,
    unit: AbilityUnit,
    cnode: ConceptNode,
    role: str,
    route: str,
    share: terms.Share | None,
) -> dict[str, Any]:
    """The record's facts for a link of a clause phase left unparsed, on
    ``route`` (the read :func:`_recovered_link` takes)."""
    return _record_facts(
        terms.site(tree, cnode.node),
        {
            "via": legacy.VIA_RECOVERED,
            "unit": unit,
            "node": cnode.node,
            "role": role,
            "route": route,
            "subject": tuple(cnode.subject),
        },
        share=share,
    )


def _recovered_side(unit: AbilityUnit, cnode: ConceptNode) -> str:
    """Whose permanent a recovered clause the wider walk reads can take: an
    opponent's where its scope, an earlier choice by an opponent or its own
    words name one ("destroy target nonland permanent an opponent controls"
    — Argentum Masticore: the recovery's ``Theirs`` mark), yours where its
    target is qualified as yours (``YourTarget``), else either side's."""
    if (
        cnode.scope == "opponents"
        or "Theirs" in cnode.subject
        or opponent_chose_before(unit, cnode.node)
    ):
        return "theirs"
    # a target the clause qualifies as yours (the recovery's ``YourTarget``)
    return "yours" if YOUR_TARGET in cnode.subject else "either"


def _recovered_held(cnode: ConceptNode) -> bool:
    """Whether the wider walk holds a clause phase left unparsed (no link, as
    before it read the clause): one that opens on a trigger event of its own
    (the recovery stage's ``opens_on_event`` mark, read once from the clause
    when the tree was built), so what it does happens only as
    that event does, a condition neither the terms record nor the recovery
    stage marks, at a moment the unit's delivery does not give ("When this
    ability resolves for the third time this turn, ~ fights up to one target
    creature you don't control" — Gimli, Mournful Avenger; "Whenever you
    reveal a nonland card this way, ~ deals 3 damage to any target" —
    Keranos, God of Storms, read at cast; "When one or more counters are
    removed from ~ this way, it deals that much damage to any target" — Magma
    Pummeler, read at cast where its damage comes as it is dealt damage).
    The backlog: a reading of such an event."""
    return cnode.opens_on_event


def _recovered_amount(cnode: ConceptNode) -> int | None:
    """The damage a clause phase left unparsed deals, where it states a fixed
    amount (the recovery stage's ``stated_damage`` mark, read once from the
    clause when the tree was built: "~ deals 1 damage to any target"
    — Karn, Living Legacy's emblem), so the number reads the board's share of
    creatures with that toughness or less, as a typed ``DealDamage`` of that
    amount; ``None`` where its amount is an X or a count the grammar cannot
    place ("where X is the number of times ~ has mutated" — Porcuparrot, 0
    unless it has mutated), which the wider walk holds (no link) rather than
    read as a kill of any creature. Main's older recovered damage links
    (:func:`_recovered_link`'s) read no amount but a same-name rider's (Homing
    Lightning's 4, as the typed form's link carries one): the backlog."""
    return cnode.stated_damage


def _recovered_wider_link(
    tree: ConceptTree,
    unit: AbilityUnit,
    cnode: ConceptNode,
    role: str,
    route: str,
    *,
    delivery: str,
    repeatable: bool,
    leaves: bool,
    share: terms.Share | None,
) -> DeathLink | None:
    """The link of a clause phase left unparsed that the recovery stage read
    as damage to "any target" or a destroy of a permanent other than a
    creature. Damage to any target can be dealt to a creature (CR 115.4:
    "creatures, players, planeswalkers, or battles"): a creature link here,
    the planeswalker and the battle links :func:`_recovered_damage_to`'s. A
    destroyed permanent is of the types the clause names, the first only for
    a targeted one ("Destroy target Aura attached to a creature" — Devout
    Harpist: an Aura), and one that can be a creature is a death link too
    ("destroy target permanent unless its controller …" — Combustion Man; CR
    701.8a); one that cannot is the wider walk's alone. A destroy of every
    permanent of a type a row or the number reads that is no land is held
    (no link): what the clause spares is not in the reading ("If those
    permanents are exchanged this way, destroy all Auras attached to them" —
    Gauntlets of Chaos: the Auras on two permanents, read as every Aura). Only
    the routes in :data:`_RECOVERED_WIDER`; a clause it holds
    (:func:`_recovered_held`) has none, and damage only of the amount its
    clause states (:func:`_recovered_amount`)."""
    if route not in _RECOVERED_WIDER or _recovered_held(cnode):
        return None
    words = set(cnode.subject)
    amount = None
    if route == "damage":
        amount = _recovered_amount(cnode)
        if amount is None:
            return None
        hit = "AnyTarget" in words
        types: tuple[str, ...] = ("Creature",) if hit else ()
    else:
        named = [kind for w in cnode.subject if (kind := _word_type(w))]
        if "Targeted" in words and "EachObject" not in words:
            named = named[:1]
        types = tuple(dict.fromkeys(named))
        hit = bool({"Creature", "Permanent"} & set(types))
    if not types or not (hit or leaves):
        return None
    mass = route != "damage" and "EachObject" in words
    if mass and not set(types) <= {"Land"}:
        return None
    return _death_link(
        tree,
        route,
        whose=_recovered_side(unit, cnode),
        reach="all" if mass else "one",
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb="Unimplemented",
        types=types,
        creature=hit,
        amount=amount,
        # the recovery stage's mark, as :func:`_recovered_link` reads it: the
        # verb's own object is a target ("Destroy target Aura attached to a
        # creature"; "deals 3 damage to any target"), not every permanent of
        # a type
        targeted=TARGET_OBJECT in words and not mass,
        **_recovered_facts(tree, unit, cnode, role, route, share),
    )


def _recovered_fight(
    tree: ConceptTree,
    unit: AbilityUnit,
    cnode: ConceptNode,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
    share: terms.Share | None,
) -> DeathLink | None:
    """The link of a fight phase left unparsed whose recovered reading names
    no type: only creatures fight (CR 701.14a), so it names a creature
    whatever its words. Whose, off the clause's bare reading the recovery
    stage keeps on the node (``bare_reading``, ``recovery.read_clause`` read
    when the tree was built): a fight of "target creature you don't
    control" ("~ fights up to one target creature you don't control" — Gimli,
    Mournful Avenger) or of any other target is either side's, as a typed
    fight's is (both creatures are dealt damage); one that targets nothing and
    names no creature of another player fights objects of the ability's own,
    yours ("When you put a creature card onto the battlefield this way, it
    fights ~" — Hans Eriksson: the creature it put onto the battlefield and
    the card). A clause the wider walk holds (:func:`_recovered_held`) has
    none."""
    if _recovered_held(cnode):
        return None
    marks = cnode.bare_reading
    yours = not {"Theirs", "Targeted", "AnyTarget"} & set(marks)
    return _death_link(
        tree,
        "fight",
        whose="yours" if yours else "either",
        reach="one",
        role=role,
        delivery=delivery,
        repeatable=repeatable,
        verb="Unimplemented",
        types=("Creature",),
        # a fight's only objects are the two creatures (CR 701.14a), so a
        # clause that targets ("the clause targets": the grammar's
        # ``TARGETED`` mark) targets one of them, as a typed fight's target is
        # the creature fought
        targeted=TARGETED in marks,
        **_recovered_facts(tree, unit, cnode, role, "fight", share),
    )


def _recovered_target_half(
    link: DeathLink | None, cnode: ConceptNode
) -> DeathLink | None:
    """The targeted half of a recovered damage clause read as a mass one, which
    names one target creature beside each other creature it reaches ("deal 4
    damage to target creature and each other creature with the same name as
    that creature" — Homing Lightning; "deal 1 damage to target creature and
    each other creature with the same name" — Izzet Staticaster): the reach-one
    link of that creature, beside :func:`_recovered_link`'s reach-all one.
    Read only where the clause names no player, planeswalker or "any target",
    so the target is the creature ("target player or planeswalker and each
    creature that player controls" — Bonfire of the Damned: its target is
    :func:`_recovered_damage_to`'s). Of the amount its clause states
    (:func:`_recovered_amount`: Homing Lightning's 4), and none where it states
    none."""
    words = set(cnode.subject)
    amount = _recovered_amount(cnode)
    if (
        link is None
        or link.route != "damage"
        or link.reach != "all"
        or "Targeted" not in words
        or {"Player", "Planeswalker", "AnyTarget"} & words
        or amount is None
    ):
        return None
    # the creature the clause targets, where the recovery stage marks the
    # verb's own object a target (``TARGET_OBJECT``)
    return replace(
        link,
        reach="one",
        one_player=False,
        targeted=TARGET_OBJECT in words,
        amount=amount,
        # the targeted creature itself is no rider, nor narrowed to its own
        # name
        rider="",
        narrowed=(),
    )


def _recovered_damage_to(
    tree: ConceptTree,
    unit: AbilityUnit,
    cnode: ConceptNode,
    role: str,
    *,
    delivery: str,
    repeatable: bool,
    share: terms.Share | None,
) -> Iterator[DeathLink]:
    """The wider walk's links for a damage clause phase left unparsed that can
    be dealt to a planeswalker or a battle (:data:`DAMAGE_ROUTES`), one a
    type, as :func:`_counter_damage_links` reads a typed one: "any target"
    (CR 115.4) names both, and a targeted clause naming the type ("target
    player or planeswalker") that one; an untargeted one is no damage the
    reading can place ("If a source would deal damage to you or a planeswalker
    you control, prevent all but 1 of that damage" — Ajani Steadfast's
    emblem, a prevention). Each reaches one
    permanent: whether a mass clause's "each" names the planeswalkers or only
    the creatures beside them ("target player or planeswalker and each
    creature that player controls" — Bonfire of the Damned) is not in the
    reading, and no number or row reads these links. A clause the wider walk
    holds (:func:`_recovered_held`) has none, nor one whose clause states no
    amount (:func:`_recovered_amount`)."""
    words = set(cnode.subject)
    amount = _recovered_amount(cnode)
    if (
        recovered_route(cnode) != "damage"
        or "Targeted" not in words
        or _recovered_held(cnode)
        or amount is None
    ):
        return
    for kind, route in DAMAGE_ROUTES.items():
        if kind not in words and "AnyTarget" not in words:
            continue
        yield _death_link(
            tree,
            route,
            whose=_recovered_side(unit, cnode),
            reach="one",
            role=role,
            delivery=delivery,
            repeatable=repeatable,
            verb="Unimplemented",
            types=(kind,),
            creature=False,
            amount=amount,
            # the recovery stage's mark: the verb's own object is a target
            # ("deals 3 damage to any target"; "target player or planeswalker")
            targeted=TARGET_OBJECT in words,
            **_recovered_facts(tree, unit, cnode, role, route, share),
        )


def _static_links(
    tree: ConceptTree,
    unit: AbilityUnit,
    *,
    leaves: bool = False,
    share: terms.Share | None = None,
) -> Iterator[DeathLink]:
    """The links a static ability makes: a toughness reduction it applies (CR
    704.5f), and the abilities it grants ("... has '{T}: Destroy target black
    creature.'" — CR 113.1a: "Abilities can also be granted to objects by rules
    or effects")."""
    if unit.origin != "static":
        return
    for sdef in iter_static_defs(unit.node):
        affected = static_affected(sdef, unit)
        # A fixed -N or a counted -X ("Enchanted creature gets -1/-1 for each
        # Swamp you control" — Quag Sickness): ``reads.pt_mod_signs``.
        if pt_mod_signs(sdef)[1] < 0 and filter_can_name_creature(
            affected, self_is_creature=tree.is_type("Creature")
        ):
            link = _static_shrink(tree, affected, unit, sdef, share=share)
            if link.reach == "all" and _fed_by_its_own_counters(tree, sdef):
                link = replace(link, grows=True)
            yield link
        retyped = leaves and _retypes_its_host(tree, sdef, affected)
        if retyped:
            yield _retype_link(tree, affected, unit, sdef, share=share)
        for definition, kind, trigger in _grants(list_field(sdef, "modifications")):
            for link in _granted_links(
                tree,
                definition,
                kind,
                affected,
                leaves=leaves,
                trigger=trigger,
                share=share,
            ):
                # what the holder does to itself is no creature's end any more
                yield replace(link, creature=False) if retyped else link


def _retypes_its_host(tree: ConceptTree, sdef: object, affected: object) -> bool:
    """Whether a static of an Aura that may enchant a creature sets the card types of
    what it is on to others than creature, with no condition ("Enchanted permanent is
    a colorless land ... and loses all other card types" — Imprisoned in the Moon), not
    to a Vehicle, which crewing makes a creature again (CR 702.122a)."""
    enchant = tree.card_enchant_filter
    return (
        "Aura" in tree.card_subtypes
        # "nonland permanent" is an enchant ability phase leaves untyped
        and (
            enchant is None
            or bool(filter_can_name_creature(enchant, self_is_creature=False))
        )
        and bool(ATTACHED_OBJECT_PREDICATES & set(filter_predicates(affected)))
        and getattr(sdef, "condition", None) is None
        and _takes_the_creature_type(sdef)
    )


def _takes_the_creature_type(sdef: object) -> bool:
    """Whether a static sets the card types of what it is on to others than creature
    (CR 205.1a), not to a Vehicle, which crewing makes a creature again."""
    mods = list_field(sdef, "modifications")
    made = [
        list_field(mod, "core_types") for mod in mods if tag_of(mod) == "SetCardTypes"
    ]
    subtypes = {getattr(mod, "subtype", "") for mod in mods}
    return any("Creature" not in kinds for kinds in made) and "Vehicle" not in subtypes


def _retype_link(
    tree: ConceptTree,
    affected: object,
    unit: AbilityUnit,
    sdef: object,
    *,
    share: terms.Share | None = None,
) -> DeathLink:
    """The one creature such an Aura takes off the board (:data:`RETYPE`), or another
    kind its enchant ability names ("Enchant creature, land, or planeswalker" —
    Imprisoned in the Moon) that is not what it becomes: a planeswalker that is a land
    with no abilities is one no more (CR 205.1a), a land stays a land."""
    made = {
        kind
        for mod in list_field(sdef, "modifications")
        if tag_of(mod) == "SetCardTypes"
        for kind in list_field(mod, "core_types")
    }
    named = tuple(tree.card_enchant_core_types or ())
    # "Enchanted permanent ..." under an enchant ability phase leaves untyped
    # ("nonland permanent", Minimus Containment): the static's own word for its host,
    # and no land, which the line nobody read may leave out
    untyped = tree.card_enchant_filter is None
    if untyped:
        named = filter_core_types(affected)
    others = tuple(kind for kind in named if kind not in {"Creature", *made})
    return _death_link(
        tree,
        RETYPE,
        whose=host_side(tree, affected) or "either",
        reach="one",
        role="effect",
        delivery="static",
        repeatable=False,
        verb="SetCardTypes",
        types=("Permanent",) if "Permanent" in others else ("Creature", *others),
        narrowed=("Non:Land",) if untyped and "Permanent" in others else (),
        to="",
        creature=True,
        targeted=True,
        on_host=True,
        **_record_facts(
            terms.site(tree, sdef),
            {
                "via": legacy.VIA_STATIC,
                "unit": unit,
                "node": sdef,
                "role": "static",
                "carries": frozenset(),
            },
            share=share,
        ),
    )


def _fed_by_its_own_counters(tree: ConceptTree, sdef: object) -> bool:
    """Whether a static lowers each creature's toughness by the counters of
    one kind on it ("Creatures you don't control get -1/-1 for each slime
    counter on them" — Toxrill, the Corrosive: ``CountersOn{Recipient}``) and
    the card's own step trigger, with no condition, puts a counter of that
    kind on each creature ("At the beginning of each end step, put a slime
    counter on each creature you don't control"): each step the trigger goes
    off is one more -1/-1 on every creature there."""
    kinds = set()
    for mod in list_field(sdef, "modifications"):
        if tag_of(mod) != "AddDynamicToughness":
            continue
        for node in iter_typed_nodes(mod):
            kind = getattr(node, "counter_type", None)
            if (
                tag_of(node) == "CountersOn"
                and tag_of(getattr(node, "scope", None)) == "Recipient"
                and isinstance(kind, str)
            ):
                kinds.add(kind)
    if not kinds:
        return False
    return any(
        unit.trigger_event == "phase"
        and not _condition_blockers(unit)
        and any(
            tag_of(c.node) == "PutCounterAll"
            and getattr(c.node, "counter_type", None) in kinds
            for c in unit.effects
        )
        for unit in tree.iter_units("trigger")
    )


def _static_shrink(
    tree: ConceptTree,
    affected: object,
    unit: AbilityUnit,
    sdef: object,
    *,
    share: terms.Share | None = None,
) -> DeathLink:
    """A static toughness reduction's link: on the card itself, on the one
    creature an Aura or Equipment is attached to (:func:`host_side`), or on
    every creature its filter names."""
    is_self = tag_of(affected) == "SelfRef"
    one = is_self or bool(ATTACHED_OBJECT_PREDICATES & set(filter_predicates(affected)))
    # what the static's own condition asks of the creature it applies to is
    # what the creature it takes has to be (G91), no condition
    checked = _recipient_narrowing(sdef)
    narrowed = _narrowing(affected)
    if checked is not None:
        narrowed = tuple(sorted({*narrowed, *checked}))
    if is_self:
        whose = "self"
    else:
        whose = (one and host_side(tree, affected)) or _side(
            filter_controller(affected, unit), "either"
        )
    return _death_link(
        tree,
        "shrink",
        whose=whose,
        reach="one" if one else "all",
        role="static",
        delivery="static",
        repeatable=True,
        verb="AddToughness",
        amount=_static_amount(sdef),
        narrowed=narrowed,
        on_host=one and not is_self,
        **_record_facts(
            terms.site(tree, sdef),
            {
                "via": legacy.VIA_STATIC,
                "unit": unit,
                "node": sdef,
                "role": "static",
                "carries": frozenset({"narrowed"} if checked is not None else ()),
            },
            share=share,
        ),
    )


def _recipient_narrowing(sdef: object) -> tuple[str, ...] | None:
    """What a static ability's own condition asks of the creature it applies
    to, as narrowing tokens (``reads.recipient_check``, which the terms record
    marks the condition by): the filter's own tokens (:func:`_narrowing`), or,
    where the check is turned over ("Otherwise, it gets -2/-2" under the
    Vampire check — Gift of Fangs), the one kind it names turned over
    (:func:`_turned_over`). ``None`` where there is no such check or its
    filter gives no token: the link carries no narrowing and the condition
    stays one."""
    found = recipient_check(getattr(sdef, "condition", None))
    if found is None:
        return None
    filt, negated = found
    tokens = _turned_over(filt) if negated else _narrowing(filt)
    return tokens or None


def _turned_over(filt: object) -> tuple[str, ...]:
    """A filter that names one kind, turned over as the token of what is not
    that kind, spelled as a "non-" filter's own token is: a creature type
    (``Non:Vampire``, :func:`_type_word_token`), a card type other than
    creature (``Non:Enchantment``), a colour (``NotColor:Black``); ``()`` for
    any other filter."""
    words = list_field(filt, "type_filters")
    props = list_field(filt, "properties")
    if len(words) + len(props) != 1:
        return ()
    if words:
        word = words[0]
        if (
            isinstance(word, MirrorVariant)
            and word.key == "Subtype"
            and isinstance(word.inner, str)
        ):
            return (f"Non:{word.inner}",)
        if isinstance(word, str) and word != "Creature":
            return (f"Non:{word}",)
        return ()
    color = getattr(props[0], "color", None)
    if tag_of(props[0]) == "HasColor" and isinstance(color, str):
        return (f"NotColor:{color}",)
    return ()


def _grants(mods: list) -> Iterator[tuple[TypedMirrorNode, str, object]]:
    """Each ability a list of modifications grants, with its kind and, for a
    trigger, the trigger itself: a granted ability's definition
    (``GrantAbility``, its own kind) and a granted trigger's body
    (``GrantTrigger`` — "All Slivers have 'When this permanent enters, destroy
    target artifact or enchantment'": Harmonic Sliver)."""
    for mod in mods:
        definition = getattr(mod, "definition", None)
        if isinstance(definition, TypedMirrorNode):
            kind = getattr(definition, "kind", None)
            yield definition, kind if isinstance(kind, str) else "ability", None
        trigger = getattr(mod, "trigger", None)
        body = getattr(trigger, "execute", None)
        if isinstance(body, TypedMirrorNode):
            yield body, "Triggered", trigger


def _granted_repeats(kind: str, trigger: object, holder: object) -> bool:
    """Whether an ability granted to ``holder`` can go off again while the
    card stays: an activated ability can; a granted trigger can, except the
    holder's own entering or leaving when the holder is one object (an Aura's
    creature, a token just made). Granted to a group, each member that enters
    fires its own ("All Slivers have 'When this permanent enters, …'" —
    Harmonic Sliver, CR 603.2). A static or spell ability does not."""
    if kind == "Activated":
        return True
    if trigger is None:
        return False
    own_move = getattr(trigger, "mode", None) == "ChangesZone" and (
        tag_of(getattr(trigger, "valid_card", None)) == "SelfRef"
    )
    group = tag_of(holder) in _FILTERS and not (
        ATTACHED_OBJECT_PREDICATES & set(filter_predicates(holder))
    )
    return group or not own_move


def granted_use(
    tree: ConceptTree, definition: TypedMirrorNode, kind: str, holder: object
) -> tuple[str, bool] | None:
    """The measured use rate an activated ability an Aura or Equipment gives
    the permanent it is attached to takes (the seventh review: they kept no
    use kind): its cost's kind as the card's own would (``mana`` /
    ``mana_tap`` / a {T}-only cost on a creature host, ``tap_creature``, or
    on another, ``tap_noncreature`` / ``other_cost``), and whether the host,
    a creature, waits out summoning sickness for a {T} (CR 302.6). ``None``
    for any other grant (a group, a token, a trigger), which counts once."""
    if kind != "Activated":
        return None
    if not (ATTACHED_OBJECT_PREDICATES & set(filter_predicates(holder))):
        return None
    cost = getattr(definition, "cost", None)
    leaves = [tag_of(leaf) for leaf in iter_cost_leaves(cost)]
    taps = "Tap" in leaves
    creature_host = "Equipment" in tree.card_subtypes or (
        "Creature" in tuple(tree.card_enchant_core_types or ())
    )
    if ability_mana(cost):
        return ("mana_tap" if taps else "mana"), taps and creature_host
    if taps and all(t in ("Tap", "Mana") for t in leaves):
        return ("tap_creature" if creature_host else "tap_noncreature"), creature_host
    return ("other_cost_tap" if taps else "other_cost"), taps and creature_host


def _granted_links(
    tree: ConceptTree,
    definition: TypedMirrorNode,
    kind: str,
    holder: object,
    *,
    leaves: bool = False,
    repeatable: bool | None = None,
    trigger: object = None,
    share: terms.Share | None = None,
    made_by: str = "",
) -> Iterator[DeathLink]:
    """The links of an ability granted to ``holder`` (the filter it is granted
    to, or the node of the token that has it): each of its effects and its
    cost. It repeats as :func:`_granted_repeats` says, unless ``repeatable``
    says. ``made_by`` is the delivery of the ability that makes the token, for the
    token's trigger on its own arrival: it goes off as the token is made."""
    again = (
        _granted_repeats(kind, trigger, holder) if repeatable is None else repeatable
    )
    if any(
        tag_of(leaf) == "Sacrifice"
        and tag_of(getattr(leaf, "target", None)) == "GrantingObject"
        for leaf in iter_cost_leaves(getattr(definition, "cost", None))
    ):
        # "Equipped creature has '{W}, {T}, Sacrifice Citizen's Crowbar: ...'": the card
        # that hands the ability out goes with its first use
        again = False
    how = made_by or f"granted:{kind.lower()}"
    mana = (
        ability_mana(getattr(definition, "cost", None)) if kind == "Activated" else None
    )
    delayed = delayed_trigger_conditions(definition)
    # an ability on another permanent counts once (``_link_blockers``)
    words: tuple[str, ...] = ()
    if filter_controller(holder) != "You" and any(
        isinstance(getattr(n, "unless_pay", None), TypedMirrorNode)
        for n in (trigger, *iter_typed_nodes(definition))
    ):
        # "All creatures have 'At the beginning of your upkeep, sacrifice this
        # creature unless you pay 1 life'" (Vile Consumption): each holder's
        # controller decides
        words += (HOLDER_MAY_PAY,)
    made: _Made | None = None
    its_end = is_made_tokens_end(trigger, holder)
    used = granted_use(tree, definition, kind, holder)
    # a granted trigger's own unit, for which player its instructions name
    # (CR 603.3a: it is its holder's trigger, read as a printed one is):
    # "this creature has 'Whenever this creature deals combat damage to a
    # player, that player sacrifices a creature of their choice'" (Demon of
    # Wailing Agonies) is the damaged player's sacrifice, another player's
    trigger_unit = (
        trigger_def_unit(trigger) if isinstance(trigger, TypedMirrorNode) else None
    )
    for cnode in walk_effect_chain(definition):
        effect = cnode.node
        found: list[DeathLink] = []
        link = _link(
            tree,
            effect,
            "effect",
            delivery=how,
            repeatable=again,
            root=definition,
            leaves=leaves,
            holder=holder,
            mana=mana,
            made=made,
            share=share,
            granted=trigger_unit,
        )
        made = _next_made(tree, effect, made, holder)
        if link:
            found.append(link)
        if leaves:
            found.extend(
                _counter_damage_links(
                    tree,
                    effect,
                    "effect",
                    delivery=how,
                    repeatable=again,
                    mana=mana,
                    share=share,
                    root=definition,
                )
            )
        condition = delayed.get(id(effect))
        for link in found:
            link = _with_unpriced(link, words)  # noqa: PLW2901
            if used is not None and condition is None:
                kind_of_use, sick = used
                link = replace(link, use_kind=kind_of_use, sick=sick)  # noqa: PLW2901
            if its_end:
                link = replace(link, own_death=True)  # noqa: PLW2901
            yield link if condition is None else _as_delayed(link, condition, effect)
    for leaf in iter_cost_leaves(getattr(definition, "cost", None)):
        link = _link(
            tree,
            leaf,
            "cost",
            delivery=how,
            repeatable=again,
            leaves=leaves,
            holder=holder,
            mana=mana,
            share=share,
        )
        if link:
            yield _with_unpriced(link, words)


def _conferred_links(
    tree: ConceptTree,
    node: TypedMirrorNode,
    *,
    delivery: str,
    repeatable: bool,
    leaves: bool,
    unit: AbilityUnit | None = None,
    share: terms.Share | None = None,
) -> Iterator[DeathLink]:
    """The links of abilities an effect hands out: to objects for a while
    ("Until end of turn, all creatures gain '{T}: This creature deals damage
    equal to its power to target creature'" — Brawl's ``GenericEffect``), or
    to a token it makes ("a 1/1 red Devil creature token with 'When this token
    dies, it deals 1 damage to any target'" — Maestros Diabolist). Such an
    ability goes off again only when the effect that hands it out does, except
    a token's activated ability. What a token's ability does to the token
    itself (its own sacrifice cost) is not read: the read can't type a token
    just made (:func:`_link`'s ``holder``). A toughness reduction handed out
    the same way is a link of its own ("Target creature gets +1/-1 and gains
    haste until end of turn" — Flowstone Strike, CR 704.5f)."""
    token = tag_of(node) == "Token"
    if tag_of(node) == "CopyTokenOf":
        # "Create X tokens that are copies of target creature you control,
        # except they have 'When this token enters, it fights up to one
        # target creature you don't control.'" (Aggressive Biomancy): the
        # copy's own added ability, each token's (CR 707.9a: a copy effect's
        # exception becomes part of the copy's copiable values)
        for definition, kind, trigger in _grants(
            list_field(node, "additional_modifications")
        ):
            yield from _granted_links(
                tree,
                definition,
                kind,
                node,
                leaves=leaves,
                trigger=trigger,
                share=share,
            )
        return
    for word in list_field(node, "keywords") if token else ():
        # A keyword of the token whose own rule has its controller sacrifice
        # other creatures ("a 1/1 red and green Dragon creature token with
        # flying and devour 2" — Dragon Broodmother, CR 702.82a).
        keyword = word.key if isinstance(word, MirrorVariant) else word
        if (
            keyword in KEYWORD_SACRIFICES
            and KEYWORD_SACRIFICES[keyword].whose == "yours"
        ):
            yield _keyword_link(
                tree,
                keyword,
                delivery="granted:token",
                repeatable=repeatable,
                node=node,
                share=share,
            )
    for sdef in list_field(node, "static_abilities"):
        affected = getattr(sdef, "affected", None)
        group = tag_of(affected) in _FILTERS
        lowered = affected if group else getattr(node, "target", None)
        if (
            not token
            and (pt_mod_signs(sdef)[1] < 0 or _sets_toughness_to_nothing(sdef))
            and filter_can_name_creature(lowered, self_is_creature=False)
        ):
            yield _death_link(
                tree,
                "shrink",
                whose=_side(filter_controller(lowered, unit), "either"),
                reach="all" if group else "one",
                role="effect",
                delivery=delivery,
                repeatable=repeatable,
                verb="GenericEffect",
                types=("Creature",),
                amount=_static_amount(sdef),
                narrowed=_narrowing(lowered),
                targeted=not group
                and unit is not None
                and effect_targets_object(
                    unit.node, node, unit, named_object(unit, node)
                ),
                **_record_facts(
                    terms.site(tree, sdef),
                    {"via": legacy.VIA_HANDED_OUT, "unit": unit, "node": sdef},
                    share=share,
                ),
            )
        lent = not token and id(sdef) in lent_for_a_turn(node)
        made = legacy.chosen_at_random(tree, node) if token else ()
        retyped = not token and _takes_the_creature_type(sdef)
        for definition, kind, trigger in _grants(list_field(sdef, "modifications")):
            arrives = token and legacy.is_its_own_arrival(trigger)
            for link in _granted_links(
                tree,
                definition,
                kind,
                node if token else lowered,
                leaves=leaves,
                # a token's own ability goes off again as a granted one does
                repeatable=repeatable
                or (token and not arrives and _granted_repeats(kind, trigger, node)),
                made_by=delivery if arrives else "",
                trigger=trigger,
                share=share,
            ):
                yield replace(
                    link,
                    branch=made + link.branch,
                    retyped=retyped,
                    lent_waits=its_own_event(trigger) if lent else "",
                )


def _sets_toughness_to_nothing(sdef: object) -> bool:
    """Whether a continuous effect sets toughness to 0 or less: "Target
    creature has base power and toughness 0/0 until end of turn" (Multiply by
    Zero: phase's ``SetToughness`` 0, CR 613.4b, layer 7b), which puts a
    creature with nothing to raise its toughness into its owner's graveyard
    (CR 704.5f), as a toughness lowered to 0 does."""
    return any(
        tag_of(mod) == "SetToughness"
        and isinstance(value := getattr(mod, "value", None), int)
        and value <= 0
        for mod in list_field(sdef, "modifications")
    )


class _Return(NamedTuple):
    """How a permanent an exile takes comes back: the link's ``back``,
    ``returns``, ``under``, ``transformed``, ``handed_back`` and ``back_if_yours``
    (:func:`_comes_back`)."""

    back: str = ""
    returns: str = ""
    under: str = ""
    transformed: bool = False
    handed_back: bool = False
    back_if_yours: bool = False


#: Whose permanent a link can take that can be an opponent's.
_CAN_BE_THEIRS: frozenset[str] = frozenset({"theirs", "either"})


def its_holders_choice(link: DeathLink) -> bool:
    """Whether a permanent leaves as the price of an ability the card hands out to
    permanents that are not yours for sure ("Enchanted creature has '{2}, Sacrifice this
    creature: You gain 2 life.'"): only its controller can activate it (CR 602.2), so
    an opponent's goes when that opponent wants it to, and the card removes nothing,
    unless the same effect makes it no creature (``DeathLink.retyped``). So does one
    whose controller may refuse the damage (``DeathLink.they_may_refuse``)."""
    handed_out = link.delivery == "granted:activated" and link.role == "cost"
    chosen = link.they_may_refuse or (handed_out and not link.retyped)
    return chosen and link.whose in ("either", "theirs")


def kept_by_you(link: DeathLink) -> bool:
    """Whether a leave link exiles a permanent that can be an opponent's
    (``whose`` ``theirs`` or ``either``) and the same ability returns it (``back``
    ``blink``) but never to that opponent: under its own controller's control
    (``under`` ``you``: "Exile target creature ... put it onto the battlefield
    under your control", Housemeld), or only where you controlled it
    (:attr:`DeathLink.back_if_yours`: Unyielding Gatekeeper, whose exile of an
    opponent's permanent is for good). An opponent's permanent does not come back
    to its controller (CR 400.7: a new object; CR 110.2, 110.2a: it enters under
    the control of the player the effect names), so for it the link is no blink
    but removal (the coordinator's G122 (3), G66's test); a permanent of your own
    it takes comes back under your control, a blink as before. Read by the removal
    label (``labels.removes``), the two removal numbers (``impact`` and the one of
    permanents that are no creatures) and the count of blinks."""
    return (
        link.back == "blink"
        and (link.under == UNDER_YOU or link.back_if_yours)
        and link.whose in _CAN_BE_THEIRS
    )


def _owner_may_cast(unit: AbilityUnit | None, root: object) -> str:
    """The form of the permission by which the ability lets the owner of what it
    exiled cast the card again (:attr:`DeathLink.recast`), or ``""`` for none: a
    ``GrantCastingPermission`` whose grantee is the object's owner. Airbend's is
    ``ExileWithAltCost`` (CR 701.65a; :attr:`DeathLink.recast_paid`), "its owner may
    play it" ``PlayFromExile``; airbend's where both are granted."""
    if unit is not None:
        effects: Iterable[ConceptNode] = unit.effects
    elif isinstance(root, TypedMirrorNode):
        effects = walk_effect_chain(root)
    else:
        return ""
    forms = [
        tag_of(getattr(c.node, "permission", None)) or ""
        for c in effects
        if tag_of(c.node) == "GrantCastingPermission"
        and tag_of(getattr(c.node, "grantee", None)) == "ObjectOwner"
    ]
    if "ExileWithAltCost" in forms:
        return "ExileWithAltCost"
    return forms[0] if forms else ""


#: :attr:`DeathLink.bar`'s values.
BAR_SOURCE = "source"
BAR_NEXT_TURN = "next_turn"


def _cast_bar(
    tree: ConceptTree,
    unit: AbilityUnit | None,
    node: TypedMirrorNode,
    root: object,
) -> str:
    """:attr:`DeathLink.bar` of the return ``node``. The card's own static ("your
    opponents can't cast blue creature spells": ``CantBeCast`` on ``Opponents``
    whose filter names the types and properties the return takes) bars it while
    the card is out. A ban on casting spells of its name right after the return,
    lasting ``UntilNextTurnOf`` you ("That creature's owner can't cast spells with
    the same name ... until your next turn" — Reflector Mage), bars it for one
    round (typed since phase v0.148.0, parked before)."""
    if unit is None:
        return ""
    taken = getattr(node, "target", None)
    for other in tree.units:
        static = other.node
        affected = getattr(static, "affected", None)
        if (
            static_mode_tag(static) == "CantBeCast"
            and static_mode_field(static, "who") == "Opponents"
            and all(
                getattr(affected, field, None) == getattr(taken, field, MISSING)
                for field in ("type_filters", "properties")
            )
        ):
            return BAR_SOURCE
    for definition in iter_typed_nodes(root):
        if getattr(definition, "effect", None) is not node:
            continue
        after = getattr(definition, "sub_ability", None)
        lasts = getattr(after, "duration", None)
        if (
            _bars_its_name(getattr(after, "effect", None))
            and isinstance(lasts, MirrorVariant)
            and lasts.key == "UntilNextTurnOf"
        ):
            return BAR_NEXT_TURN
    return ""


def _bars_its_name(effect: object) -> bool:
    """Whether an instruction keeps the owner of what was just returned from casting
    spells of its name."""
    ban = getattr(effect, "restriction", None)
    activity = getattr(ban, "activity", None)
    return (
        tag_of(effect) == "AddRestriction"
        and tag_of(ban) == "ProhibitActivity"
        and tag_of(activity) == "CastSpells"
        and "SameNameAsParentTarget"
        in filter_predicates(getattr(activity, "spell_filter", None))
    )


#: ``DeathLink.back`` of what a Saga exiles and a later chapter of it returns.
CHAPTERS = "chapters"


def _chapters_away(tree: ConceptTree, unit: AbilityUnit | None) -> int:
    """How many chapters after ``unit`` its Saga returns what ``unit`` exiled ("Return
    the exiled card to the battlefield under its owner's control": The Princess Takes
    Flight); 0 where none does."""
    mine = chapter_number(unit.node) if unit is not None else 0
    if not mine:
        return 0
    for other in tree.units:
        theirs = chapter_number(other.node)
        if theirs <= mine:
            continue
        for effect in other.effects:
            node = effect.node
            if (
                tag_of(node) == "ChangeZone"
                and getattr(node, "destination", None) == "Battlefield"
                and tag_of(getattr(node, "target", None))
                in ("TrackedSet", "ExiledBySource")
            ):
                return theirs - mine
    return 0


def _comes_back(
    tree: ConceptTree,
    unit: AbilityUnit | None,
    node: TypedMirrorNode,
    root: object,
) -> _Return:
    """How a permanent an exile of ``unit`` takes returns: ``blink`` when the
    same ability puts what it exiled back onto the battlefield (Cloudshift's
    "then return that card", Flickerwisp's delayed return, Aetherling's
    "Exile this creature. Return it": ``reads.blink_return`` over
    ``reads.returns_what_it_took``, CR 400.7) to its controller (a return
    under an opponent's control is none: Sol'Kanar the Tainted, the
    coordinator's G124), ``until_leaves`` when the exile lasts until the card
    leaves the battlefield (CR 610.3; the shared
    ``reads.exiles_until_host_leaves`` reads both wordings: "until this leaves
    the battlefield" — Banishing Light, Banisher Priest — and the older pair
    of triggers — Oblivion Ring),
    else ``""``. An ability the card hands out has no unit: its own chain is
    read from ``root``, its definition ("each of those creatures has '{1}{U}:
    Exile this creature, then return it to the battlefield under your
    control'" — Deadeye Navigator).

    With it, the return's facts, read off the instruction that returns it:
    when (``reads.return_timing``; ``leaves`` for an exile until the card
    leaves), under whose control (``reads.return_control``: an exile until
    the card leaves without a return of its own, its owner's, CR 610.3c) and
    whether ``transformed`` (CR 712.11a), and whether it is asked of a permanent of
    yours alone (``back_if_yours``); a return under an opponent's control keeps them
    with ``back`` ``""``."""
    if unit is not None:
        effects: Iterable[ConceptNode] = unit.effects
    elif isinstance(root, TypedMirrorNode):
        effects = walk_effect_chain(root)
    else:
        return _Return()
    returned = blink_return(effects, tag_of(getattr(node, "target", None)))
    under = return_control(returned) if returned is not None else ""
    if returned is not None and under != UNDER_OPPONENT:
        whole = unit.node if unit is not None else root
        asked = target_check(effect_wrapper_field(whole, returned, "condition"))
        kept = gates.paid_to_keep(unit, returned) if unit is not None else None
        return _Return(
            "blink",
            return_timing(whole, node, returned),
            under,
            getattr(returned, "enter_transformed", None) is True,
            back_if_yours=filter_controller_side(asked) == "you" or kept is not None,
        )
    if unit is not None and exiles_until_host_leaves(tree, unit, node):
        linked = linked_return(tree, unit)
        return _Return(
            "until_leaves",
            RETURNS_LEAVES,
            UNDER_OWNER if linked is None else return_control(linked),
            getattr(linked, "enter_transformed", None) is True,
            getattr(linked, "destination", None) == "Hand",
        )
    away = _chapters_away(tree, unit)
    if away:
        return _Return(CHAPTERS, f"{CHAPTERS}:{away}", UNDER_OWNER)
    if returned is not None:
        return _Return(
            "",
            return_timing(unit.node if unit is not None else root, node, returned),
            under,
            getattr(returned, "enter_transformed", None) is True,
        )
    return _Return()


def _names_the_made(made: _Made, tag: str, target: object) -> bool:
    """Whether a reference names what the ability made (:class:`_Made`): the
    token it just created (``LastCreated``), "those tokens" or "those
    creatures" it returned (``TrackedSet`` — Thatcher Revolt, Wake the Dead),
    and an "it" only for a card it put onto the battlefield (Animate Dead):
    an "it" after a token is too often another object ("this creature deals 2
    damage to itself" after Goblin Kaboomist's Land Mine). A fight names two
    creatures (CR 701.14a: Ezuri's Predation's tokens fight the opponents'
    creatures), never only what was made."""
    if tag == "Fight":
        return False
    if tag_of(target) in _IT:
        return not made.tokens
    return True  # the token just made, or "those" it made or brought back


#: Instructions that keep what an earlier one made in view: they set up a
#: later instruction (a delayed trigger, an effect lasting a while) or act on
#: the made object itself, naming no new object.
_KEEPS_MADE: frozenset[str] = frozenset(
    {
        "CreateDelayedTrigger",
        "GenericEffect",
        "Attach",
        # an instruction that touches only a player names no object a later
        # "that token" could mean ("You get {E}{E}" — Satya, Aetherflux
        # Genius)
        "GainEnergy",
        "GainLife",
        "LoseLife",
        "Draw",
    }
)


def _next_made(
    tree: ConceptTree,
    node: TypedMirrorNode,
    made: _Made | None,
    holder: object = _THE_CARD,
    unit: AbilityUnit | None = None,
) -> _Made | None:
    """What a later reference names once ``node`` has resolved: what it made
    (:func:`_made_by`); still what was made before across an instruction that
    sets up a later one or acts on it (:data:`_KEEPS_MADE`, or one whose target
    is a reference to it); else nothing, since any other instruction (a choice,
    a clause phase left unparsed: "each player chooses an artifact, a creature,
    and a land" — Grenzo's Rebuttal) can be what a later reference names."""
    produced = _made_by(tree, node, holder, unit)
    if produced is not None:
        return produced
    if tag_of(node) in _KEEPS_MADE or (
        tag_of(getattr(node, "target", None)) in _MADE_REFERENCES
    ):
        return made
    return None


def _spent_counters(unit: AbilityUnit) -> Iterator[TypedMirrorNode]:
    """Every cost leaf of an activated ability that removes counters (of any
    kind but loyalty) from its own card ("Remove a +1/+1 counter from this
    creature"; "Remove two counters from this creature")."""
    for cnode in unit.costs:
        for leaf in iter_cost_leaves(cnode.node):
            if tag_of(leaf) != "RemoveCounter" or tag_of(
                getattr(leaf, "target", None)
            ) not in (None, "SelfRef"):
                continue
            if _loyalty_cost(leaf) is None:
                yield leaf


def _spent_counter(unit: AbilityUnit) -> object | None:
    """The first of :func:`_spent_counters`, or ``None``."""
    return next(_spent_counters(unit), None)


def removes_own_counters(tree: ConceptTree, kind: str) -> bool:
    """Whether a cost or an effect of the card's own removes counters of
    ``kind`` (phase's spelling, ``P1P1``), or of any kind ("Remove two
    counters from this creature"), from the card itself: a cost leaf of
    :func:`_spent_counters` (Triskelion's "Remove a +1/+1 counter from this
    creature: ...") or a ``RemoveCounter`` effect with no target or
    ``SelfRef``. Kinds by ``reads.counter_kind_any`` (both phase shapes)."""
    kinds = {kind.upper(), "ANY"}
    for unit in tree.units:
        if any(counter_kind_any(leaf) in kinds for leaf in _spent_counters(unit)):
            return True
        if any(
            tag_of(c.node) == "RemoveCounter"
            and tag_of(getattr(c.node, "target", None)) in (None, "SelfRef")
            and counter_kind_any(c.node) in kinds
            for c in unit.effects
        ):
            return True
    return False


# ---------------------------------------------------------------------------
# The conservative rule as a whitelist (Dan's decision, 2026-11-29: "an
# ability counts every turn only where every cost and limit of it is read
# (mana, tap, a sacrifice or counters it can count); anything else counts
# once"). Each test below names what the number reads; anything else is a
# word in ``DeathLink.unpriced`` saying which test failed, and ``impact.uses``
# counts such a link once.

#: The steps whose trigger the number counts once on each turn it goes off
#: on (``DeathLink.turns``): the ones every turn has, whatever happens in it
#: (CR 500.1: each phase "takes place every turn, even if nothing happens
#: during the phase"), the beginning of combat among them (CR 506.1). The end
#: of combat's trigger reaches the creatures that fought, which the number
#: reads only where they fought the card itself (:func:`_only_its_combatants`).
_RATED_STEPS: frozenset[str] = frozenset(
    {"Upkeep", "Draw", "End", "PreCombatMain", "PostCombatMain", "Main", "BeginCombat"}
)

#: The trigger events the number has a rate for (``impact.times``): a step
#: (:data:`_RATED_STEPS`), an attack, a permanent dying, being sacrificed or
#: entering.
_RATED_EVENTS: frozenset[str] = frozenset(
    {"phase", "attacks", "entersorattacks", "dies", "sacrificed", "enters"}
)

#: The events of the card's own combat the number rates (``DeathLink.combat``,
#: ``impact.combat_rate``): it blocks, it becomes blocked, either, it attacks
#: or blocks, it is exerted as it attacks (CR 701.43a: "you choose to have it
#: not untap during your next untap step"); and, read off a combat-damage
#: trigger, combat damage to a player or to a creature.
COMBAT_EVENTS: frozenset[str] = frozenset(
    {
        "becomes_blocked",
        "blocks",
        "blocksorbecomesblocked",
        "attacksorblocks",
        "exerted",
        "damage_player",
        "damage_creature",
    }
)

#: The activation restrictions the number reads: when in a turn it may be
#: used, any of which leaves it once a turn ("Activate only during your turn,
#: before attackers are declared" — King's Assassin; "only during combat"),
#: and a boast's attack (``DeathLink.attacked``).
_PRICED_RESTRICTIONS: frozenset[str] = frozenset(
    {
        "AsSorcery",
        "AsInstant",
        "OnlyOnceEachTurn",
        "MaxTimesEachTurn",
        "DuringYourTurn",
        "DuringYourUpkeep",
        "MatchesCardCastTiming",
        "BeforeAttackersDeclared",
        "BeforeCombatDamage",
        "DuringCombat",
    }
)


def _restriction_blockers(node: object, *, held: bool) -> tuple[str, ...]:
    """The activation restrictions the number does not read ("Activate only
    once", a condition on the game the record holds settled). One owner each
    (the owner's ruling of 2026-12-04 on activation restrictions): a timing
    leaves the ability once a turn and an attack is priced at the attack rate
    (``DeathLink.attacked``), neither a condition (:func:`terms
    .restriction_parts` gives none); a state is the record's condition, read
    by the condition value and, as the ability's ``held`` (its record holds
    an open restriction condition), by the count-once word that condition
    adds (``_link_blockers``' "a condition"), never by a second word here. A
    state the record holds met (``Condition.settled`` "always": the zone the
    ability works from; a counter the card's own choice as it enters places,
    ``terms.met_as_it_enters``; an object the ability's own cost taps,
    ``reads.met_by_its_cost``) is no condition and keeps this word, the use
    held once as before. One text keeps two such words on a level card: its
    level's restriction is the record's condition ("a condition") and the
    card levels (:func:`card_blockers`' "it levels"); both only hold the use
    once, and the condition value is read once, so the number is the same as
    with one."""
    out = []
    for restriction in list_field(node, "activation_restrictions"):
        tag = tag_of(restriction) or ""
        if tag in _PRICED_RESTRICTIONS:
            continue
        inner = terms.restriction_condition(restriction)
        if (
            inner is not MISSING
            and inner is not None
            and (held or not terms.restriction_parts(inner))
        ):
            continue
        out.append(f"the restriction {tag}")
    return tuple(out)


def _watched_tokens(watched: object) -> tuple[str, ...] | None:
    """What a death or sacrifice trigger's watched permanent has to be, as
    narrowing tokens (``DeathLink.watched``: "a nontoken creature you
    control" — Judith, the Scourge Diva: ``("NonToken",)``; "a permanent" —
    Mayhem Devil: ``()``), or ``None`` where the filter names what no token
    says: a type other than creature or permanent, an attached object, or a
    creature type, whose deaths are your creatures' at the type's counted
    share of them (``how_often.Event.of``; the coordinator's G781)."""
    if tag_of(watched) != "Typed":
        return None
    if set(filter_predicates(watched)) & (_NOT_NARROWING - {"Another", "Owned"}):
        return None
    words = list_field(watched, "type_filters")
    if not all(
        (isinstance(w, str) and w in ("Creature", "Permanent"))
        or isinstance(w, MirrorVariant)
        for w in words
    ):
        return None
    tokens = _narrowing(watched)
    unsaid = ("Type:", "Subtype:", "IsChosenCreatureType")
    return None if any(t.startswith(unsaid) for t in tokens) else tokens


def _made_subtypes(tree: ConceptTree) -> frozenset[str]:
    """The subtypes of the creature tokens the card's own abilities make."""
    return memo_on(
        tree,
        "_xw_made_subtypes",
        lambda t: frozenset(
            word
            for unit in t.units
            for c in unit.effects
            if tag_of(c.node) == "Token" and "Creature" in list_field(c.node, "types")
            for word in list_field(c.node, "types")
            if isinstance(word, str) and word != "Creature"
        ),
    )


def names_its_own_tokens(tree: ConceptTree, narrowed: tuple[str, ...]) -> bool:
    """Whether a link's narrowing names a creature type the card's own tokens
    have (:func:`_made_subtypes`): "sacrifice a Homunculus" on Puppet
    Conjurer, which makes Homunculus tokens; "sacrifice an Egg" on Palani's
    Hatcher, which makes Dinosaur Egg tokens."""
    made = _made_subtypes(tree)
    return any(
        name in made
        for token in narrowed
        if token.startswith("Subtype:")
        for name in token.partition(":")[2].split("|")
    )


def _watches_its_tokens(tree: ConceptTree, watched: object) -> bool:
    """Whether a watched filter names creature types the card's own tokens alone
    have."""
    kinds = {
        name
        for t in _narrowing(watched)
        if t.startswith("Subtype:")
        for name in t.partition(":")[2].split("|")
    }
    return bool(kinds) and kinds <= _made_subtypes(tree)


def combat_damage_to(unit: AbilityUnit) -> str | None:
    """What a combat-damage trigger's damage is dealt to: ``"player"`` ("deals
    combat damage to a player"), ``"creature"``, else ``None`` (damage of any
    kind, or to anything)."""
    if unit.trigger_event != "deals_damage" or (
        getattr(unit.node, "damage_kind", None) != "CombatOnly"
    ):
        return None
    hit = getattr(unit.node, "valid_target", None)
    if tag_of(hit) == "Player":
        return "player"
    if plain_creatures(hit):
        return "creature"
    return None


def _combat_event(tree: ConceptTree, unit: AbilityUnit) -> str:
    """The event of the card's own combat (or its Equipment's or Aura's
    creature's) a trigger waits for (:data:`COMBAT_EVENTS`), or ``""``."""
    watched = _watched(unit)
    # "this creature or equipped creature" (a reconfigure body): one of the two fights
    arms = (
        getattr(watched, "filters", (watched,))
        if tag_of(watched) == "Or"
        else (watched,)
    )
    own = all(
        tag_of(arm) in (None, "SelfRef")
        or (tag_of(arm) == "AttachedTo" and _carries_a_creature(tree))
        for arm in arms
    )
    if not own:
        return ""
    if unit.trigger_event == "deals_damage":
        hit = combat_damage_to(unit)
        return f"damage_{hit}" if hit else ""
    return unit.trigger_event if unit.trigger_event in COMBAT_EVENTS else ""


def _carries_a_creature(tree: ConceptTree) -> bool:
    """Whether the card is an Equipment, or an Aura that enchants a creature:
    its "equipped creature" or "enchanted creature" is one creature (CR 301.5,
    303.4a)."""
    if "Equipment" in tree.card_subtypes:
        return True
    enchant = tree.card_enchant_filter
    return (
        "Aura" in tree.card_subtypes
        and filter_can_name_creature(enchant, self_is_creature=False) is True
    )


def _only_its_combatants(unit: AbilityUnit) -> bool:
    """Whether every instruction of an end-of-combat trigger takes only the
    creatures in combat with the card ("At end of combat, exile all creatures
    blocked by this creature" — Wall of Nets): phase's ``CombatRelation`` on
    the card itself (``subject: Source``)."""
    targets = [getattr(c.node, "target", None) for c in unit.effects]
    return (
        bool(targets)
        and all(in_combat_with_the_source(t) for t in targets if tag_of(t) == "Typed")
        and all(tag_of(t) in ("Typed", "ExiledBySource") for t in targets)
    )


def _itself_or(watched: object) -> object:
    """A watched filter of the card or other permanents ("Whenever Butcher of
    Malakir or another creature you control dies": phase's ``Or`` of
    ``SelfRef`` and the filter) read as the filter's arm, the card one of the
    creatures it names; any other filter as it is."""
    if tag_of(watched) != "Or":
        return watched
    arms = [arm for arm in list_field(watched, "filters") if tag_of(arm) != "SelfRef"]
    if len(arms) == 1 and len(list_field(watched, "filters")) == 2:
        return arms[0]
    return watched


#: The word of an event of the one creature an Aura or Equipment is on.
ATTACHED_EVENT = "an enchanted or equipped object's event"


def _event_blockers(
    tree: ConceptTree, unit: AbilityUnit, rated: frozenset[str] = frozenset()
) -> tuple[str, ...]:
    """What of a trigger of the card itself the number has no rate for: an
    event other than :data:`_RATED_EVENTS` (and ``rated``, the events a
    number has a rate of its own for) and the card's own combat
    (:func:`_combat_event`), a step other than :data:`_RATED_STEPS`, an
    enchanted or equipped object's event other than its combat, a watched
    object narrower than "a creature" that no narrowing token says
    (:func:`_watched_tokens`)."""
    event = unit.trigger_event
    watched = _itself_or(_watched(unit))
    if event == "phase":
        step = getattr(unit.node, "phase", None)
        if step in _RATED_STEPS or (step == "EndCombat" and _only_its_combatants(unit)):
            return ()
        return (f"the step {step}",)
    if _combat_event(tree, unit):
        other = _combatant(unit)
        if other is not None and _watched_tokens(other) is None:
            return ("a combatant the rate does not read",)
        return ()
    if (
        event in ("attacks", "entersorattacks")
        and tag_of(watched) == "AttachedTo"
        and _carries_a_creature(tree)
    ):
        return ()
    if watches_your_land_entering(unit):
        return ()
    if event == "unlockdoor" and triggers_once_an_object(unit):
        # its own door, as the Room comes or as its price is paid
        return ()
    if event == "leaves" and _your_creatures(watched):
        # a creature of yours leaving: the measured leave rate
        return ()
    if event in rated:
        # the asking number rates the event with what it watches
        return ()
    if isinstance(event_facts(tree, unit).get("rate_event"), how_often.Event):
        # an event a row counts, and what it watches (:mod:`how_often`)
        return ()
    if event not in _RATED_EVENTS:
        return (f"the event {event}",)
    if tag_of(watched) == "AttachedTo":
        return (ATTACHED_EVENT,)
    if tag_of(watched) in (None, "SelfRef") or plain_creatures(watched):
        return ()
    if event in ("dies", "sacrificed") and _watched_tokens(watched) is not None:
        return ()
    return ("a watched object the rate does not read",)


def _harms_its_card(unit: AbilityUnit) -> bool:
    """Whether an instruction of the ability deals damage to the card itself
    (Psionic Entity's "and 3 damage to itself"), lowers its toughness (a
    -1/-1 counter on it — Serrated Biskelion) or has it fight (Polukranos,
    Unchained): the read does not follow the card's damage, so the ability
    may end the card."""
    return any(
        (
            tag_of(c.node) in ("DealDamage", "Pump", "PutCounter")
            and targets_the_card(c)
            and (
                tag_of(c.node) == "DealDamage"
                or (tag_of(c.node) == "Pump" and negative_pt_field(c.node, "toughness"))
                or (
                    tag_of(c.node) == "PutCounter"
                    and counter_kind_any(c.node) == "M1M1"
                )
            )
        )
        # it fights: the other creature deals it damage (CR 701.14a)
        or (
            tag_of(c.node) == "Fight"
            and tag_of(getattr(c.node, "subject", None)) == "SelfRef"
        )
        for c in unit.effects
    )


def _condition_blockers(unit: AbilityUnit) -> tuple[str, ...]:
    """A condition on the ability or its trigger itself (an intervening "if",
    CR 603.4). A condition on one instruction is that instruction's link's
    (``DeathLink.conditional``), and so is a payment another player decides
    (``certain``): "If they do, you create a Walker token" (Gisa's Favorite
    Shovel) holds back the token, not the sacrifice before it.

    A use fact, outside the terms record: the record files the ability's own
    condition on each instruction it gates, not on the ability, so the
    whitelist's word stays read here (4,072 abilities on 3,550
    Commander-legal cards carry it). A label its controller chose as the
    permanent entered is no condition (:func:`_chosen_as_it_entered`)."""
    own = getattr(unit.node, "condition", None)
    if (
        not isinstance(own, TypedMirrorNode)
        or _holds_when_cast(unit.node, own)
        or is_zone_fact(unit.node, own)
        or _chosen_as_it_entered(own)
    ):
        return ()
    if (
        tag_of(own) == "TargetMatchesFilter"
        and _target_check(unit.node, getattr(unit.node, "effect", None)) is not None
    ):
        return ()
    return ("a condition",)


def _chosen_as_it_entered(condition: object) -> bool:
    """Whether an ability's own condition is only the label its controller
    chose as the permanent entered ("As this enchantment enters, choose Khans
    or Dragons. • Dragons — Whenever a creature you control leaves the
    battlefield, …" — Outpost Siege: phase's ``ChosenLabelIs``), alone or
    with only other labels: a free choice, like a modal spell's mode (the
    owner's ruling of 2026-12-04, "A mode chosen as the permanent enters
    (...) is covered by the earlier ruling that such a mode is a free
    choice"), so no condition and no count-once word, as the record reads it
    (a :class:`terms.Choice`, never a :class:`terms.Condition`). With any
    other part (an "And" of the label and a state: Barrensteppe Siege's
    "Mardu — (...) if a creature died under your control this turn"), that
    part is still a condition. The choice of a Ring-bearer (CR 701.54a) is
    none: a condition in the record, and the word reads it."""
    parts = (
        list_field(condition, "conditions")
        if tag_of(condition) == "And"
        else [condition]
    )
    return bool(parts) and all(tag_of(p) in terms.MODE_AS_ENTERED for p in parts)


def _holds_when_cast(root: object, condition: object) -> bool:
    """Whether a condition of the ability ``root`` holds whenever the card is
    cast from the hand, as the number takes every card to be ("When ~
    enters, if you cast it" — King Solomon's Frogs; "if you cast it from
    your hand"; not "if this spell was cast from a graveyard"): the one
    shared read, ``reads.cast_held``, which asks it only of a condition on
    the card's own cast (``reads.casts_its_card``: not of a trigger watching
    another object — "Whenever a creature enters, if you cast it from your
    hand" — Wild Pair)."""
    return cast_held(root, condition) is True


def ability_blockers(
    tree: ConceptTree,
    unit: AbilityUnit,
    *,
    any_land_type: bool = False,
    rated: frozenset[str] = frozenset(),
) -> tuple[str, ...]:
    """What of one ability of the card itself keeps its links from counting
    every turn: its cost (the record's payments the whitelist does not
    measure, :func:`use_record_facts`), its activation restrictions
    (:func:`_restriction_blockers`), its trigger (:func:`_event_blockers`;
    an Equipment's trigger on its equipped creature also the word a condition
    gives, :func:`waits_for_its_carrier`), a condition
    (:func:`_condition_blockers`), an
    instruction that harms the card, and a limit the ability's text states
    that no node carries (``ConceptNode.unread``, the recovery stage's mark:
    a condition, a narrowing, a parked "Activate no more times each turn than
    the number of snow Swamps you control" — Withering Wisps).
    ``any_land_type``: the mana number's read of a land given up
    (``supplies.lands_only``); ``rated``: trigger events the asking number has a
    rate of its own for (the card-draw number's cast triggers)."""
    words: list[str] = []
    if unit.origin == "ability" and unit.kind == "Activated":
        words += use_record_facts(tree, unit, any_land_type=any_land_type)["cost_words"]
        words += _restriction_blockers(
            unit.node, held=terms.holds_restriction(tree, unit)
        )
    elif unit.origin == "trigger":
        words += _event_blockers(tree, unit, rated)
        if waits_for_its_carrier(tree, unit):
            # an Equipment's trigger on its creature needs a creature wearing
            # it (G73, by G51's reason): the word a condition gives, so the
            # one condition value under the count-once ceiling
            words.append(legacy.A_CONDITION)
    words += _condition_blockers(unit)
    if _harms_its_card(unit):
        words.append("it harms its own card")
    # a limit on the whole ability (a parked "Activate no more times each
    # turn …"); every other mark is its instruction's (``_with_unread``)
    words += ["the text states a limit" for c in unit.effects if "a limit" in c.unread]
    return tuple(dict.fromkeys(words))


#: The trigger events of the card itself that come at a moment its
#: controller picks (``DeathLink.own_moment``): it is cast, turned face up,
#: made monstrous or cycled.
_OWN_MOMENTS: frozenset[str] = frozenset(
    {
        "cast_spell",
        "spellcastorcopy",
        "turnfaceup",
        "becomemonstrous",
        "cycled",
        "mutates",
    }
)


def _at_its_own_moment(unit: AbilityUnit) -> bool:
    """Whether a trigger goes off at a moment the card's controller picks
    (``DeathLink.own_moment``)."""
    if is_self_enters_trigger(unit):
        return True
    if unit.origin != "trigger":
        return False
    if aimed.event_of(unit):
        # "Whenever you cast a spell that targets ~" (heroic, an ability word:
        # CR 207.2c, so read from its trigger): as often as such a spell comes
        # (``rate_event``), never once with the card's own cast
        return False
    if unit.trigger_event == "exploited":
        # "When ~ exploits a creature" (CR 702.110b: it exploits as its own
        # exploit ability resolves): the card is the source, the watched card
        # the creature sacrificed
        return tag_of(getattr(unit.node, "valid_source", None)) == "SelfRef"
    if unit.trigger_event == "unlockdoor":
        # its own door unlocked (CR 709.5d, 709.5e): as the Room is cast, or as its
        # controller pays for the other half
        return triggers_once_an_object(unit)
    if tag_of(getattr(unit.node, "valid_card", None)) != "SelfRef":
        return False
    if unit.trigger_event == "counter_added":
        # a Saga's chapter I goes off as it enters (CR 715.3a, 715.2b)
        return chapter_number(unit.node) == 1
    return unit.trigger_event in _OWN_MOMENTS


def event_facts(tree: ConceptTree, unit: AbilityUnit) -> dict[str, object]:
    """The facts of a trigger's event the number rates its links by: whether
    the ability works only from the graveyard (``graveyard``,
    ``reads.works_only_from_graveyard``: used once, after the card has left
    the battlefield), whether a use waits out summoning sickness (``sick``,
    :func:`summoning_sick`) and the cost of the card's route that skips that
    wait (``skip_wait``, :func:`wait_skipped_by`), whose
    turns a step trigger goes off on (``turns``: phase's trigger with no turn
    constraint goes off on every player's), the card's own combat event
    (``combat``), what a watched dying permanent has to be (``watched``), and
    an Equipment's equip mana where it waits for its creature's event
    (``hosted``)."""
    out: dict[str, object] = {}
    # the card-draw, mana and token links' random modes (a use fact); a leave
    # link's mode chosen at random is its ``branch``, the record's
    modes = _random_modes(unit)
    if modes:
        out["random_modes"] = modes
    if summoning_sick(tree, unit):
        out["sick"] = True
        skip = wait_skipped_by(tree, unit)
        if skip:
            # not a use fact (:data:`USE_FACTS`): the card-draw link reads it
            # off its unit (``draw_impact``)
            out["skip_wait"] = skip
    kind = ability_use_kind(tree, unit)
    if kind:
        out["use_kind"] = kind
    if works_only_from_graveyard(unit):
        out["graveyard"] = True
    if unit.origin != "trigger":
        return out
    if unit.trigger_event == "phase":
        constraint = getattr(unit.node, "constraint", None)
        out["turns"] = (
            _step_turns(tree, unit)
            if constraint is None
            else "opponents"
            if tag_of(constraint) == "OnlyDuringOpponentsTurn"
            else ""
        )
        step = getattr(unit.node, "phase", None)
        if isinstance(step, str):
            out["step"] = step
    if watches_your_land_entering(unit):
        out["landfall"] = True
    if is_self_leaves_trigger(unit):
        out["own_death"] = True
    if _at_its_own_moment(unit):
        out["own_moment"] = True
    chapter = chapter_number(unit.node)
    if unit.trigger_event == "counter_added" and chapter:
        out["chapter"] = chapter
    animation = animated_by(tree, unit)
    if animation is not None:
        out["animation"] = animation
    combat = _combat_event(tree, unit)
    if combat:
        out["combat"] = combat
        other = _combatant(unit)
        if other is not None:
            # "blocks or becomes blocked by a Vampire" (Wooden Stake): what the
            # other creature has to be
            out["watched"] = _watched_tokens(other) or ()
    watched = _itself_or(_watched(unit))
    if unit.trigger_event in ("dies", "leaves") and _your_creatures(watched):
        # "leaves the battlefield without dying": every leaving but the deaths
        lives = getattr(unit.node, "destination_constraint", None)
        alive = (
            tag_of(lives) == "NotEquals" and getattr(lives, "data", None) == "Graveyard"
        )
        out["rate_event"] = aimed.LEAVES_ALIVE if alive else unit.trigger_event
    if (unit.trigger_event in ("dies", "sacrificed") or "rate_event" in out) and tag_of(
        watched
    ) == "Typed":
        tokens = _watched_tokens(watched)
        if tokens:
            out["watched"] = tokens
        if unit.trigger_event == "sacrificed" and _watches_its_tokens(tree, watched):
            out["watched_made"] = True
    if tag_of(watched) == "AttachedTo" and "Equipment" in tree.card_subtypes:
        out["hosted"] = _equip_mana(tree)
    rated = set() if unit.trigger_event == ENTERS_OR_ATTACKS else out.keys() & _RATED_BY
    if not rated and unit.trigger_event != "phase":
        event = how_often.event_of(tree, unit)
        # an attack comes by its delivery, but one a counted kind has to make
        if event is not None and (unit.trigger_event != "attacks" or event.of):
            # its row counts what it watches (:attr:`how_often.Event.narrowed`)
            out["rate_event"] = event
            out.pop("watched", None)
    return out


#: What a trigger on your creatures' deaths asks where it names every one that is a
#: card: their count holds the card's own.
_ANY_CARD = ("NonToken",)


def with_its_own_death(
    facts: dict[str, object], tree: ConceptTree, unit: AbilityUnit
) -> dict[str, object]:
    """``facts`` (:func:`event_facts`) of a trigger on the deaths of your creatures of a
    kind the card itself is ("Whenever a creature you control with toughness 4 or
    greater dies" on a 3/4) with the event that holds both: its own death comes whole
    beside the kind's share of the others' (``fed.dies_itself``)."""
    from mtg_utils._analysis.links import fed

    if facts.get("watched") in (None, (), _ANY_CARD) or not fed.dies_itself(tree, unit):
        return facts
    event = how_often.event_of(tree, unit)
    if event is None or facts.get("rate_event") != unit.trigger_event:
        return facts
    kept = {name: fact for name, fact in facts.items() if name != "watched"}
    return {**kept, "rate_event": event}


#: The facts of an event with a rate of its own.
_RATED_BY = frozenset(
    {"rate_event", "combat", "landfall", "own_death", "own_moment", "chapter", "hosted"}
)


def waits_for_its_carrier(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether a trigger of an Equipment watches only the creature it equips
    ("Whenever equipped creature deals combat damage to a player" — Sword of
    Fire and Ice; "Whenever equipped creature dies" — Skullclamp; CR 301.5a):
    its event comes only while a creature wears it. The owner's ruling G73
    (2026-12-06), reaching G51's reading of an Equipment's carried ability:
    such a trigger, with a "may" or without, reads the one condition value
    under the count-once ceiling until an Equipment's carrier is read as a
    supply (:func:`ability_blockers`). Not a trigger that also watches the
    card itself ("Whenever this creature or equipped creature attacks" —
    Tanuki Transplanter, a creature while it is not attached by reconfigure,
    CR 702.151b): its own attack needs no carrier. Its equip mana is
    ``DeathLink.hosted`` either way (:func:`event_facts`)."""
    return (
        unit.origin == "trigger"
        and tag_of(_watched(unit)) == "AttachedTo"
        and "Equipment" in tree.card_subtypes
    )


def _step_turns(tree: ConceptTree, unit: AbilityUnit) -> str:
    """Whose turns a step trigger with no turn constraint goes off on
    (``DeathLink.turns``): every player's, unless its trigger names whose step
    it is (``reads.step_player``): your own (``""``: "the upkeep of enchanted
    creature's controller" on an "Enchant creature you control" Aura), one
    player's once a round (``"one"``: "enchanted player's upkeep" — Cruel
    Reality, Tenuous Truce) or each other player's (``"opponents"``: "each
    other player's draw step" — Well of Ideas)."""
    watched = step_player(tree, unit)
    if watched is None:
        return "each"
    if watched.side == "you":
        return ""
    return "one" if watched.one else "opponents"


def _your_creatures(watched: object) -> bool:
    """Whether a trigger's watched object is a creature of yours its filter
    names in words the board reads ("Whenever a creature you control dies";
    "another nontoken creature you control"): a ``Typed`` filter of
    creatures, yours, whose narrowing the board has a share for
    (:func:`_watched_tokens`). A permanent of yours, a creature of any
    player's, a creature type: no."""
    return (
        tag_of(watched) == "Typed"
        and list_field(watched, "type_filters") == ["Creature"]
        and filter_controller(watched) == "You"
        and _watched_tokens(watched) is not None
    )


def _combatant(unit: AbilityUnit) -> object | None:
    """The filter of the other creature in a combat trigger of the card's own
    ("Whenever this creature becomes blocked by a creature without flanking":
    phase's ``valid_target``), or ``None`` where it names none."""
    other = getattr(unit.node, "valid_target", None)
    return other if tag_of(other) == "Typed" else None


def _random_modes(unit: AbilityUnit) -> int:
    """How many modes a modal ability chooses one of at random (the shared
    read, ``reads.random_mode_count``: Umaro, Raging Yeti's three), 0 for any
    other ability."""
    return random_mode_count(unit.node)


def _equip_mana(tree: ConceptTree) -> int:
    """The mana the card's equip ability asks (CR 702.6a: "Attach this
    permanent to target creature you control"), 0 where it shows none."""
    for unit in tree.units:
        if (
            unit.kind == "Activated"
            and tag_of(getattr(unit.node, "ability_tag", None)) == "Equip"
        ):
            return ability_mana(getattr(unit.node, "cost", None))
    return 0


def _untapping_event(tree: ConceptTree) -> str:
    """The event of the card's own trigger that untaps it, where that trigger
    is one the number rates with nothing else to read ("Whenever a creature
    dies, untap this creature" — Goblin Sharpshooter: ``"dies"``), else
    ``""``."""
    for unit in tree.iter_units("trigger"):
        untaps = any(
            tag_of(c.node) == "SetTapState"
            and tag_of(getattr(c.node, "state", None)) == "Untap"
            and tag_of(getattr(c.node, "target", None)) == "SelfRef"
            for c in unit.effects
        )
        if (
            untaps
            and not _event_blockers(tree, unit)
            and not _condition_blockers(unit)
            and not event_facts(tree, unit).get("watched")
            and unit.trigger_event != "phase"
        ):
            return unit.trigger_event or ""
    return ""


def _doesnt_untap(tree: ConceptTree) -> bool:
    """Whether the card doesn't untap during its controller's untap step (a
    ``CantUntap`` static on itself)."""
    return any(
        static_mode_tag(unit.node) == "CantUntap"
        and tag_of(getattr(unit.node, "affected", None)) in (None, "SelfRef")
        for unit in tree.iter_units("static")
    )


def _taps_itself(unit: AbilityUnit) -> bool:
    """Whether an activated ability's cost taps the card ({T})."""
    return any(
        tag_of(leaf) == "Tap"
        and tag_of(getattr(leaf, "target", None)) in (None, "SelfRef")
        for cnode in unit.costs
        for leaf in iter_cost_leaves(cnode.node)
    )


def counter_uses(tree: ConceptTree, unit: AbilityUnit) -> Uses | None:
    """How many times an activated ability whose cost removes counters from
    the card itself can be paid out of the counters the card enters with
    (:func:`_counted_counter_uses`; ``DeathLink.counter_uses``), or, where it
    enters with none, out of what the card's own text makes of what a cost
    leaf spends (:func:`own_refill`); ``None`` for any other ability. The mana
    family reads it too (``ManaLink.counter_uses``: Noble's Purse's three coin
    counters)."""
    spent = _spent_counter(unit)
    uses = None if spent is None else _counted_counter_uses(tree, spent)
    if uses is not None:
        return uses
    return next(
        (
            found
            for cnode in unit.costs
            for leaf in iter_cost_leaves(cnode.node)
            if (found := own_refill(tree, leaf)) is not None
        ),
        None,
    )


def own_refill(tree: ConceptTree, leaf: object) -> Refill | None:
    """What the card's own text makes of what one activation cost leaf
    spends, where the board has a rate for every instruction that makes it:
    counters of the kind it removes from the card itself that the card's own
    trigger puts on it ("At the beginning of your upkeep, put a spore counter
    on this creature. Remove three spore counters from this creature: …" —
    Thorn Thallid), energy its own trigger gives ("When this creature enters,
    you get {E}{E}. {T}, Pay {E}: Add one mana of any color." — Servant of
    the Conduit), tokens it makes that the sacrifice it asks names ("When this
    creature enters, create three 1/1 red Goblin creature tokens. {1}{R},
    Sacrifice a Goblin: …" — Siege-Gang Commander). Such a cost is certain and
    only late (the owner's G85: "a cost a card supplies itself (its own
    counters, its own tokens, its own energy) reads as a DELAY, not a
    chance"; energy and tokens too, though other cards of the deck feed the
    same pool: the owner's "All three, as first ruled", withdrawing G90):
    :class:`supplies.Refill`. ``None`` (the count-once word stays)
    where any instruction of the card that makes it is not a trigger the
    board rates (:func:`_refill_event`), is under a condition, or makes an
    amount the read does not fix; where another activated ability of the card
    spends the same supply; or where the leaf's own amount is not fixed (an
    X, "all"). Read once a tree for every activation cost leaf
    (``reads.memo_on``), the leaf found by position."""
    table = memo_on(tree, "_xw_own_refills", _own_refills)
    return next((found for other, found in table if other is leaf), None)


def _own_refills(tree: ConceptTree) -> tuple[tuple[object, Refill | None], ...]:
    """Every activation cost leaf of the card with :func:`own_refill`'s
    answer, in the tree's order."""
    return tuple(
        (leaf, _read_refill(tree, leaf))
        for unit in tree.units
        if unit.origin == "ability" and unit.kind == "Activated"
        for cnode in unit.costs
        for leaf in iter_cost_leaves(cnode.node)
    )


def _read_refill(tree: ConceptTree, leaf: object) -> Refill | None:
    """:func:`own_refill`, read for one leaf. A cost of a fixed amount of energy is
    paid by the card's own energy or not at all (the owner's G85, decision 77): where
    no read says what the card gives, a refill that never pays (:attr:`Refill.never`);
    where the energy count holds the card, its counted curve."""
    found = _refill_made(tree, leaf)
    spent = _refill_spent(leaf)
    if tag_of(leaf) != "PayEnergy" or spent is None:
        return found
    counted = energy.counted(tree.oracle_id, spent[0])
    if found is None and not counted:
        # no read says how often: one happening pays one use (the count-once reading);
        # or what it gives waits on your other creatures (:func:`_others_needed`)
        if _happening_pays(tree, spent[0]):
            return None
        if _others_needed(tree, spent[0]) is not None:
            return None
    return (found or Refill(each=spent[0]))._replace(counted=counted)


def _happening_pays(tree: ConceptTree, each: int, *, unrated: bool = False) -> bool:
    """Whether one happening of the card's own text gives ``each`` energy at once, an
    amount that is at least the card's own printed power read as that power
    (:func:`_floored_energy`); with ``unrated``, a happening the board has no rate
    for: of its event (:func:`_refill_event` reads none, or a condition holds it) or
    of its amount (the floored one)."""
    for unit in tree.units:
        rated = (
            _refill_event(tree, unit) is not None
            and getattr(unit.node, "condition", None) is None
        )
        for c in unit.effects:
            given = _gives_energy(c.node)
            if given >= each and not (unrated and rated):
                return True
            if _floored_energy(tree, unit, c.node) >= each:
                return True
    return False


def _bare_creatures_of_yours(filt: object) -> bool:
    """Whether a filter is "creatures you control" and nothing narrower."""
    return (
        tag_of(filt) == "Typed"
        and getattr(filt, "controller", None) == "You"
        and list(getattr(filt, "type_filters", ())) == ["Creature"]
        and not getattr(filt, "properties", None)
    )


def _floored_energy(tree: ConceptTree, unit: AbilityUnit, node: object) -> int:
    """The least energy the card's own entering gives where the amount is "the
    greatest power among creatures you control": its printed power, itself being one
    of them (CR 107.14 for the energy); ``-1`` for anything else."""
    qty = getattr(getattr(node, "amount", None), "qty", None)
    if (
        tag_of(node) != "GainEnergy"
        or not is_self_enters_trigger(unit)
        or tag_of(qty) != "PropertyAggregate"
        or getattr(qty, "function", None) != "Max"
        or getattr(qty, "property", None) != "Power"
        or not _bare_creatures_of_yours(aggregate_filter(qty))
        or not isinstance(tree.power, int)
    ):
        return -1
    return tree.power


def _own_bodies(tree: ConceptTree, unit: AbilityUnit) -> int:
    """The creatures the card itself certainly has beside an amount its trigger
    counts: the fixed number of creature tokens the same trigger makes for you, and
    the card where it is a creature."""
    made = sum(
        max(_fixed_amount(getattr(c.node, "count", None)), 0)
        for c in unit.effects
        if tag_of(c.node) == "Token"
        and "Creature" in getattr(c.node, "types", ())
        and tag_of(getattr(c.node, "owner", None)) in (None, "Controller")
    )
    return made + tree.is_type("Creature")


def _others_needed(tree: ConceptTree, each: int) -> int | None:
    """How many creatures beside its own certain ones (:func:`_own_bodies`) you must
    control for the card's own entering to give ``each`` energy, where it gives
    "an amount of {E} equal to the number of creatures you control" (G557); ``None``
    for any other card."""
    for unit in tree.units:
        if not is_self_enters_trigger(unit) or getattr(unit.node, "condition", None):
            continue
        for c in unit.effects:
            qty = getattr(getattr(c.node, "amount", None), "qty", None)
            if (
                tag_of(c.node) == "GainEnergy"
                and tag_of(qty) == "ObjectCount"
                and _bare_creatures_of_yours(getattr(qty, "filter", None))
            ):
                return max(each - _own_bodies(tree, unit), 0)
    return None


def energy_others(tree: ConceptTree, unit: AbilityUnit) -> int | None:
    """:func:`_others_needed` for an activated ability that asks energy on a card
    nobody counted; ``None`` for any other ability."""
    if unit.origin != "ability" or unit.kind != "Activated":
        return None
    for cnode in unit.costs:
        for leaf in iter_cost_leaves(cnode.node):
            spent = _refill_spent(leaf)
            if (
                tag_of(leaf) == "PayEnergy"
                and spent is not None
                and not energy.counted(tree.oracle_id, spent[0])
                and _refill_made(tree, leaf) is None
            ):
                return _others_needed(tree, spent[0])
    return None


def energy_given(unit: AbilityUnit) -> int:
    """The fixed energy one firing of the ability gives its controller; 0 for none or
    an amount no read carries."""
    return sum(max(_gives_energy(c.node), 0) for c in unit.effects)


def energy_asked(unit: AbilityUnit) -> int:
    """The fixed energy one use of the ability asks; 0 for none. One price each amount:
    the modes of a choice repeat it in the tree (Voltstorm Angel)."""
    return sum(
        {
            spent[0]
            for node in unit.iter_typed()
            if tag_of(node) == "PayEnergy"
            and (spent := _refill_spent(node)) is not None
        }
    )


def one_event_energy(tree: ConceptTree) -> bool:
    """Whether an activated ability asks energy that one happening of an event no
    read rates pays for, on a card nobody counted: its count-once reading is the
    quick pass's, under its own word (``energy.ONE_EVENT``)."""
    return any(
        tag_of(leaf) == "PayEnergy"
        and (spent := _refill_spent(leaf)) is not None
        and own_refill(tree, leaf) is None
        and _happening_pays(tree, spent[0], unrated=True)
        for unit in tree.units
        if unit.origin == "ability" and unit.kind == "Activated"
        for cnode in unit.costs
        for leaf in iter_cost_leaves(cnode.node)
    )


def energy_curve(tree: ConceptTree, unit: AbilityUnit) -> str:
    """The curve of a TRIGGER that asks a fixed amount of energy as it resolves ("you
    may pay {E}. If you do, ..."): its card's own where the energy count holds it, else
    its event's (:data:`_PAID_EVENTS`) at the uses the energy its card gives as it
    enters pays for; ``""`` for any other unit, an amount left open, a card that gives
    none or that gives it on an event."""
    if unit.origin != "trigger":
        return ""
    asked = {
        spent[0]
        for node in unit.iter_typed()
        if tag_of(node) == "PayEnergy" and (spent := _refill_spent(node)) is not None
    }
    if len(asked) != 1:
        return ""
    each = asked.pop()
    another_attacks = (
        unit.trigger_event == "attacks" and tag_of(_watched(unit)) != "SelfRef"
    )
    if own := energy.counted(tree.oracle_id, each):
        return own
    given = [
        _gives_energy(c.node)
        for other in tree.units
        if _refill_event(tree, other) == ""
        and getattr(other.node, "condition", None) is None
        for c in other.effects
    ]
    if another_attacks or any(n < 0 for n in given):
        # an event's curve is of the card's own attack, never another's
        return ""
    step = event_facts(tree, unit).get("step")
    return energy.by_event(
        _PAID_EVENTS.get(str(step or unit.trigger_event), ""), sum(given) // each
    )


#: The card's own combat damage to a player, as :func:`_refill_event` names it.
_HITS_A_PLAYER = "combat:damage_player"
#: A trigger's step or event, as the energy count names the event of its curves.
_PAID_EVENTS: dict[str, str] = {"BeginCombat": "combat step", "attacks": "attacks"}


def _refill_made(tree: ConceptTree, leaf: object) -> Refill | None:
    """What the card's own text makes of one leaf's supply, on an event the board
    rates; ``None`` where it makes none, or an amount or an event no read carries."""
    spent = _refill_spent(leaf)
    if spent is None:
        return None
    each, makes = spent
    start = per = 0
    events: set[str | how_often.Event] = set()
    sick = False
    sources: list[object] = []
    for unit in tree.units:
        made = [(c.node, n) for c in unit.effects if (n := makes(c.node))]
        if not made or _feeds_itself(unit, [node for node, _n in made]):
            continue
        event = _refill_event(tree, unit)
        if event is None or getattr(unit.node, "condition", None) is not None:
            return None
        for node, fixed in made:
            amount = fixed
            if fixed < 0 and event == _HITS_A_PLAYER:
                amount = _that_many(tree, node)
            if amount < 0 or effect_conditional(unit.node, node):
                return None
            sources.append(node)
            if event == "":
                start += amount
            else:
                per += amount
                events.add(event)
                sick = sick or summoning_sick(tree, unit)
    if len(events) > 1 or (not events and start < each):
        return None
    for unit in tree.units:
        if unit.origin != "ability" or unit.kind != "Activated":
            continue
        for cnode in unit.costs:
            for other in iter_cost_leaves(cnode.node):
                found = None if other is leaf else _refill_spent(other)
                if found is None or not any(found[1](n) != 0 for n in sources):
                    continue
                # another ability spends the same supply: they share it, and where the
                # card comes with enough tokens for each, each has its own (stated)
                start -= found[0]
                if tag_of(leaf) != "Sacrifice" or events or start < each:
                    return None
    return Refill(
        each=each, start=start, per=per, event=next(iter(events), ""), sick=sick
    )


def _feeds_itself(unit: AbilityUnit, made: Sequence[object]) -> bool:
    """Whether an ability gives up a token of the kind it makes ("{3}{B}{B}, Sacrifice a
    Bat: Create two ... Bat creature tokens"): what it makes pays its own price again, a
    loop, followed once (G756; LOW)."""
    leaves = [one for cnode in unit.costs for one in iter_cost_leaves(cnode.node)]
    paid = [_refill_spent(one) for one in leaves if tag_of(one) == "Sacrifice"]
    return any(found[1](node) != 0 for found in paid if found for node in made)


def _fixed_spend(value: object) -> int | None:
    """A cost leaf's fixed amount, ``None`` for one it leaves open (an X,
    "all", "any number": ``supplies.OPEN_COUNTS``)."""
    found = _cost_count(value)
    return None if found is None or found in OPEN_COUNTS else found


def _refill_spent(leaf: object) -> tuple[int, Callable[[object], int]] | None:
    """What one activation cost leaf spends that the card's own text can make
    (:func:`own_refill`): how much each use spends (a fixed amount, else
    ``None``) and a read of an instruction giving how much of it the
    instruction makes (``0`` none, ``-1`` an amount it does not fix):
    counters of a named kind removed from the card itself (a +1/+1 counter, a
    spore counter; a loyalty cost is loyalty's), energy paid (CR 107.14),
    permanents sacrificed that its own tokens can be, named by their kind (a
    subtype in every arm: G89; a plain creature is priced by the creatures
    you have)."""
    tag = tag_of(leaf)
    target = getattr(leaf, "target", None)
    if tag == "RemoveCounter" and tag_of(target) in (None, "SelfRef"):
        named = getattr(leaf, "counter_type", None)
        kind = getattr(named, "data", named)
        each = _fixed_spend(getattr(leaf, "count", 1))
        if _loyalty_cost(leaf) is not None or not isinstance(kind, str) or not each:
            return None
        return each, lambda node: _puts_counters(node, kind)
    if tag == "PayEnergy":
        each = _fixed_spend(getattr(leaf, "amount", None))
        return None if not each else (each, _gives_energy)
    if (
        tag == "Sacrifice"
        and tag_of(target) not in (None, "SelfRef")
        and not plain_creatures(target)
        # a kind of token, not a card type: "Sacrifice a Goblin", never
        # "Sacrifice two artifacts" (Sai, Master Thopterist: the artifact
        # spells that make its Thopters are artifacts too; G85 keeps an
        # artifact at one use, the owner's delegated G89)
        and all(filter_subtypes(arm) for arm in or_arms(target))
    ):
        each = _fixed_spend(getattr(leaf, "count", 1))
        return None if not each else (each, lambda node: _makes_named(node, target))
    return None


def _fixed_amount(value: object) -> int:
    """An instruction's amount for :func:`_refill_spent`: the fixed number, or
    ``-1`` where it fixes none (a count, an X)."""
    found = _cost_count(value)
    return -1 if found is None else found


def _puts_counters(node: object, kind: str) -> int:
    """The counters of ``kind`` an instruction puts on the card itself."""
    if (
        tag_of(node) != "PutCounter"
        or tag_of(getattr(node, "target", None)) != "SelfRef"
        or getattr(node, "counter_type", None) != kind
    ):
        return 0
    return _fixed_amount(getattr(node, "count", None))


def _gives_energy(node: object) -> int:
    """The energy an instruction gives its controller ("you get {E}{E}{E}")."""
    if tag_of(node) != "GainEnergy":
        return 0
    return _fixed_amount(getattr(node, "amount", None))


def _that_many(tree: ConceptTree, node: object) -> int:
    """The energy a trigger on the card's own combat damage to a player gives as "that
    many": the damage dealt, its printed power (CR 510.1a); ``-1`` for another count
    or a power the card does not print."""
    amount = getattr(getattr(node, "amount", None), "qty", None)
    if tag_of(amount) != "EventContextAmount" or not isinstance(tree.power, int):
        return -1
    return tree.power


def _makes_named(node: object, named: object) -> int:
    """The tokens an instruction makes under your control that ``named`` (a
    sacrifice's filter) takes: each token's types read as the object's
    (``reads.filter_admits`` on a token of yours that is not the card)."""
    if tag_of(node) != "Token" or tag_of(getattr(node, "owner", None)) not in (
        None,
        "Controller",
    ):
        return 0
    if not _token_named(list_field(node, "types"), named):
        return 0
    return _fixed_amount(getattr(node, "count", None))


def _token_named(types: Iterable[object], named: object) -> bool:
    """Whether ``named`` (a sacrifice's filter) takes a token of yours of ``types``."""
    words = [w for w in types if isinstance(w, str)]
    facts = ObjectFacts(
        types=frozenset(w for w in words if w in PERMANENT_TYPES),
        subtypes=frozenset(w for w in words if w not in PERMANENT_TYPES),
        supertypes=frozenset(),
        colors=frozenset(),
    )
    token = LoggedObject(
        is_source=False, token=True, controller_side="you", owner_side="you"
    )
    return filter_admits(named, facts, token) is True


def _refill_event(tree: ConceptTree, unit: AbilityUnit) -> str | how_often.Event | None:
    """The rate the board has for a trigger of the card that makes what an
    activation cost spends (:attr:`supplies.Refill.event`): ``""`` its own
    entering as the card cast from the hand enters (once, as it arrives), a
    step of each of your own turns, a land of yours entering, its own combat
    (an attack: ``Board.attack_rate``; a combat event,
    ``Board.combat_rate``), a cast of yours as the one reader of events counts it
    (``how_often.event_of``, ruling G731); ``None`` for any other (an
    activated ability, a static, another event, a step of other players'
    turns, an ability that works only from the graveyard)."""
    if unit.origin != "trigger" or works_only_from_graveyard(unit):
        return None
    if is_self_enters_trigger(unit) and set_off_by_its_cast(unit):
        return ""
    facts = event_facts(tree, unit)
    step = facts.get("step")
    if (
        unit.trigger_event == "phase"
        and facts.get("turns") == ""
        and isinstance(step, str)
    ):
        return f"step:{step}"
    if facts.get("landfall"):
        return "landfall"
    combat = facts.get("combat")
    if (
        isinstance(combat, str)
        and combat
        and tag_of(_watched(unit)) in (None, "SelfRef")
    ):
        # the card's own combat; an Equipment's or Aura's creature's
        # (``_combat_event`` reads those too) only while it is attached, which
        # the rate does not read (G51, G73): held
        return f"combat:{combat}"
    if unit.trigger_event == "attacks" and tag_of(_watched(unit)) == "SelfRef":
        # the card's own attack, not "Whenever you attack" (Long-Range Sensor:
        # no object watched), whose rate is a player's, not the card's
        return "combat:attacks"
    return how_often.event_of(tree, unit) if cast_trigger_breadth(unit.node) else None


#: :func:`untapped_by` for an ability whose cost exerts the card ("{2}{W},
#: {T}, Exert this creature: …" — Angel of Condemnation).
EXERTED = "exerted"


def untapped_by(tree: ConceptTree, unit: AbilityUnit) -> str:
    """For a {T} ability of a card that doesn't untap during your untap step,
    the event of the card's own trigger that untaps it (:func:`_untapping_event`:
    ``DeathLink.untapped_by``, ``ManaLink.untapped_by``); :data:`EXERTED` for
    one whose cost exerts the card, which then doesn't untap during its
    controller's next untap step (CR 701.43a: "To exert a permanent, you
    choose to have it not untap during your next untap step"): the skipped
    untap is the cost (the owner's G74, exert's give-up "already priced by
    the number's exert reading"), so the use comes at most every other turn
    (``impact.EXERT_EVERY``); else ``""``."""
    activated = unit.origin == "ability" and unit.kind == "Activated"
    if activated and any(
        tag_of(leaf) == "Exert"
        for cnode in unit.costs
        for leaf in iter_cost_leaves(cnode.node)
    ):
        return EXERTED
    if activated and _taps_itself(unit) and _doesnt_untap(tree):
        return _untapping_event(tree)
    return ""


def card_blockers(tree: ConceptTree) -> tuple[str, ...]:
    """What of the card itself keeps every ability of it from counting every
    turn: it doesn't untap during your untap step (CR 502.3 lets an effect
    say so) unless its own trigger untaps it (:func:`_untapping_event`), it
    needs crew (CR 702.122a) or levels, it is sacrificed unless it champions
    another creature (CR 702.72a), it transforms (a day/night card, or an
    instruction that transforms it): the read follows none of these. Read
    once a tree."""
    return memo_on(tree, "_xw_card_blockers", _card_blockers)


def _card_blockers(tree: ConceptTree) -> tuple[str, ...]:
    out: list[str] = []
    if _doesnt_untap(tree) and not _untapping_event(tree):
        out.append("it doesn't untap")
    keywords = set(tree.card_keywords)
    if "Crew" in keywords:
        out.append("it needs crew")
    if keywords & {"LevelUp", "Level up", "Class"}:
        # beside a level's own restriction, which the record holds as a
        # condition ("a condition"): two words for one text, each only
        # holding the use once (:func:`_restriction_blockers`)
        out.append("it levels")
    if "Champion" in keywords:
        # "When this permanent enters, sacrifice it unless you exile another
        # [object] you control" (CR 702.72a): it stays only with one to exile
        out.append("it needs a creature to champion")
    if keywords & {"Vanishing", "Fading"}:
        # it leaves after its counters run out (CR 702.63a, 702.32a)
        out.append("its time is limited")
    if keywords & {"CumulativeUpkeep", "Echo"} or _kept_by_a_payment(tree):
        out.append("it asks an upkeep cost")
    if (
        keywords & {"Daybound", "Nightbound"}
        or _transforms_itself(tree)
        # a face no mana cost is printed on that is no land: the back of a
        # transforming or flipping card (Kuon's Essence), reached by a
        # condition the read does not follow
        or not (tree.has_printed_cost or tree.is_type("Land"))
    ):
        out.append(TRANSFORMS)
    return tuple(dict.fromkeys(out))


#: The conservative rule's word for a card that turns over.
TRANSFORMS = "it transforms"


def turning_counted(tree: ConceptTree, *, back: bool = False) -> ConceptTree:
    """A copy of ``tree`` read for one face at the counted share of the turns it is up
    (``links.faces``): the turn-over holds its abilities no more, every other word of
    :func:`card_blockers` does. ``tree`` itself, and all that reads it, is unchanged.
    ``back``: the face a card turns over to (:func:`played_as_a_land`)."""
    held = tuple(word for word in card_blockers(tree) if word != TRANSFORMS)
    copy = replace(tree)
    object.__setattr__(copy, "_xw_card_blockers", held)
    object.__setattr__(copy, "_xw_turned_to", back)
    return copy


def played_as_a_land(tree: ConceptTree) -> bool:
    """Whether ``tree`` is a land its controller plays as a land drop (CR 305.2): not
    the land a permanent turned over to, read as a face of its own (``links.faces``),
    which is one land more."""
    return tree.is_type("Land") and not getattr(tree, "_xw_turned_to", False)


def _kept_by_a_payment(tree: ConceptTree) -> bool:
    """Whether a step trigger of the card sacrifices it unless a payment is
    made ("At the beginning of your upkeep, sacrifice this creature unless you
    discard a card" — Masticore): the card stays only while it is paid."""
    return any(
        unit.trigger_event == "phase"
        and any(
            tag_of(c.node) == "Sacrifice"
            and tag_of(getattr(c.node, "target", None)) == "SelfRef"
            for c in unit.effects
        )
        and any(
            isinstance(getattr(n, "unless_pay", None), TypedMirrorNode)
            for n in iter_typed_nodes(unit.node)
        )
        for unit in tree.iter_units("trigger")
    )


def _transforms_itself(tree: ConceptTree) -> bool:
    """Whether an instruction of the card transforms or flips it."""
    return any(
        tag_of(c.node) in ("Transform", "Flip", "FlipPermanent")
        and tag_of(getattr(c.node, "target", None))
        in (None, "SelfRef", "TriggeringSource")
        for unit in tree.units
        for c in unit.effects
    )


def delivery_blockers(delivery: str, *, repeatable: bool) -> tuple[str, ...]:
    """What of a link's delivery keeps it from counting every turn, whatever
    family the link is of: an ability on another permanent or a token, a
    delayed trigger, a delivery with no rate here (the mana family's links
    read it too: ``links.mana``)."""
    kind = delivery.partition(":")[0]
    if kind == "granted":
        return ("an ability on another permanent or a token",)
    if delivery == "delayed":
        return ("a delayed trigger",)
    if kind not in ("activated", "triggered", "static") and repeatable:
        return (f"the delivery {delivery}",)
    return ()


def use_record_facts(
    tree: ConceptTree, unit: AbilityUnit, *, any_land_type: bool = False
) -> dict[str, Any]:
    """What the card's own activated ability's cost asks that the terms record
    holds: the supplies it spends (``cost_spends``, ``DeathLink.spends``: the
    removal and card-draw links') and the count-once whitelist's words for the
    cost leaves it does not price (``cost_words``: the record's unmeasured
    payments, ``supplies.cost_blockers``' standing, in the whitelist's words),
    read at the record of the ability (``links.terms``' views) with the
    departures of ``legacy.DEATH`` that name them (``any_land_type``: the mana
    number's read of a land given up, ``supplies.lands_only``). The creatures
    the cost sacrifices are not read here: :func:`creatures_sacrificed` owns
    them (the record's plain-creature payments are the other side, read by no
    number). A unit with no record raises, as :func:`_record_facts`."""
    found = terms.site(tree, unit.node)
    if found is None:
        msg = f"{tree.name}: an activated ability with no terms record"
        raise LookupError(msg)
    facts = legacy.use_facts(
        legacy.DeathRead(
            site=found,
            via=legacy.VIA_USE,
            unit=unit,
            root=unit.node,
            any_land_type=any_land_type,
        )
    )
    tapped = tapped_beside(tree, getattr(unit.node, "cost", None))
    words = facts["cost_words"]
    if tapped:
        # the creatures there to be tapped say how many uses a game can pay (``tapped``,
        # ``impact.paced``): the word would hold them to one
        words = tuple(word for word in words if word != cost_word("TapCreatures"))
    return {
        **facts,
        "cost_words": words,
        "cost_spends": add_spends(facts["cost_spends"], several(tree, unit), tapped),
    }


def several(tree: ConceptTree, unit: AbilityUnit) -> tuple[tuple[str, int], ...]:
    """What the ability's activation cost needs several of at once
    (``at_once.spends``), a price the card's own text pays for left to its delay
    (:func:`own_refill`) or there as the card comes (:func:`_comes_with`)."""
    return at_once.spends(
        getattr(unit.node, "cost", None),
        lambda leaf: own_refill(tree, leaf) or _comes_with(tree, leaf),
        lambda leaf: _made_beside(tree, unit, leaf),
    )


def _comes_with(tree: ConceptTree, leaf: object) -> bool | None:
    """Whether the card's own entering makes a sacrifice's whole price, whatever it
    names ("When Breya enters, create two 1/1 blue Thopter artifact creature tokens",
    "Sacrifice two artifacts"; a cast from the hand is what the count reads: Feasting
    Troll King's three Foods); ``None`` where it does not."""
    each = _fixed_spend(getattr(leaf, "count", 1))
    if tag_of(leaf) != "Sacrifice" or not each:
        return None
    made = sum(
        max(0, _makes_named(c.node, getattr(leaf, "target", None)))
        for unit in tree.units
        if _refill_event(tree, unit) == ""
        for c in unit.effects
        if tag_of(getattr(unit.node, "condition", None)) == "WasCast"
        or not effect_conditional(unit.node, c.node)
    )
    return True if made >= each else None


def _made_beside(tree: ConceptTree, unit: AbilityUnit, leaf: object) -> str | None:
    """How another ability of the card makes the kind a sacrifice names, as
    ``at_once.maker`` says how often, times how many: a token it creates, a Clue it
    investigates for (CR 701.16a), a token it adds to those created (Peregrin Took);
    ``""`` where nobody rates one of them, ``None`` where none does. A plain creature is
    priced by the creatures you have."""
    named = getattr(leaf, "target", None)
    if tag_of(leaf) != "Sacrifice" or plain_creatures(named):
        return None
    made: list[tuple[AbilityUnit, int]] = []
    for other in tree.units:
        if other is unit:
            continue
        for c in other.effects:
            count = _makes_named(c.node, named)
            clue = tag_of(c.node) == "Investigate" and _token_named(
                ("Artifact", "Clue"), named
            )
            if count != 0 or clue:
                made.append((other, count or 1))
        spec = getattr(other.node, "additional_token_spec", None)
        added = getattr(spec, "characteristics", None)
        if (
            other.origin == "replacement"
            and added is not None
            and _token_named(
                (*list_field(added, "core_types"), *list_field(added, "subtypes")),
                named,
            )
        ):
            made.append((other, 1))
    if not made:
        return None
    rated = [(at_once.maker(other), count) for other, count in made]
    if not all(how for how, _count in rated):
        return ""
    return "+".join(f"{one}x{count}" for how, count in rated for one in how.split("+"))


def _link_blockers(link: DeathLink) -> tuple[str, ...]:
    """What of one link's own delivery and reading keeps it from counting
    every turn: an ability on another permanent or a token, a delayed
    trigger, a delivery with no rate here; a clause phase left unparsed, a
    permanent the read can't type, a loss another player decides, a condition. That
    an amount is a count is no such word: it says how much, never how often."""
    out = list(delivery_blockers(link.delivery, repeatable=link.repeatable))
    if link.delivery == "granted:activated" and link.use_kind:
        # an ability an Aura or Equipment gives its host is used at its
        # cost's measured rate (``granted_use``), not counted once
        out = [w for w in out if w != "an ability on another permanent or a token"]
    if link.repeatable and link.route == "legend":
        # a copy dies to the legend rule only when you copy a legendary
        # creature of yours, a choice the read does not follow
        out.append("the legend rule")
    if link.verb == "Unimplemented":
        out.append("a recovered reading")
    if not link.types:
        out.append("an untyped object")
    if not link.certain and ROUTES[link.route][1]:
        out.append("an opponent's choice")
    if link.conditional:
        out.append("a condition")
    return tuple(out)


#: The narrowing token each limit the recovery stage marks as stated and
#: untyped (``ConceptNode.unread``) puts on a link: the creatures in combat
#: with the card (``impact.per_use`` reads it), a combat state, a quality the
#: number has no share for (``impact.Board.other_narrowing``).
#: The recovery stage's mark of a stated combat relation with ONE object
#: (``clause_grammar.stated_limits``' "combat relation": "blocking it",
#: "blocked by target", "that dealt damage to this creature"), which also
#: sets ``DeathLink.one_combat`` (:func:`_with_unread`).
_ONE_COMBAT_MARK = "a combat relation"
_UNREAD_NARROWINGS: dict[str, str] = {
    _ONE_COMBAT_MARK: "CombatRelation",
    "a combat state": "Blocking",
    "a chosen quality": "Unread",
    "a narrowing": "Unread",
}


def _with_unread(link: DeathLink, unread: tuple[str, ...]) -> DeathLink:
    """``link`` with the limits its ability's text states and no node carries
    (``ConceptNode.unread``): a narrowing (:data:`_UNREAD_NARROWINGS`), the
    creatures kept, whose, one player, the creatures in combat with one
    object (:data:`_ONE_COMBAT_MARK`: ``one_combat``, as the typed filter's
    ``reads.combat_with_one_object``). A stated condition is the record's
    (``terms.open_conditions`` reads the "a condition" mark, so
    ``conditional`` already holds it); its word is added here. The ability's
    words for them are its ``unpriced`` (:func:`ability_blockers`)."""
    tokens = {_UNREAD_NARROWINGS[w] for w in unread if w in _UNREAD_NARROWINGS}
    keeps = next(
        (int(w.split()[1]) for w in unread if w.startswith("keeps ")), link.keeps
    )
    words = tuple(
        f"the text states {w}"
        for w in unread
        if w in _UNREAD_NARROWINGS or w == "a condition"
    )
    if "yours" in unread and link.whose == "either":
        link = replace(link, whose="yours")
    return replace(
        _with_unpriced(link, words),
        keeps=keeps,
        # a stated "each player keeps N" is one a player
        kept_in_all=link.kept_in_all and keeps == link.keeps,
        narrowed=tuple(sorted({*link.narrowed, *tokens})),
        one_player=link.one_player or ("one player" in unread and link.reach == "all"),
        one_combat=link.one_combat or _ONE_COMBAT_MARK in unread,
    )


def _with_unpriced(link: DeathLink, words: tuple[str, ...]) -> DeathLink:
    """``link`` with ``words`` added to what it can't price."""
    joined = tuple(dict.fromkeys((*link.unpriced, *words)))
    return link if joined == link.unpriced else replace(link, unpriced=joined)


def creatures_sacrificed(cost: object) -> int:
    """How many creatures of yours a cost sacrifices (``DeathLink.sacrifices``).

    The ONE owner of an activation cost's creatures: the removal, card-draw
    and mana links carry it (:func:`unit_use_facts`, ``mana._unit_facts``)
    and their numbers read it. The terms record holds the same leaves as
    payments (``terms.creatures_paid``: its plain creatures), which no number
    reads, so no creature is counted twice. The two differ on 145 activated
    abilities of 140 Commander-legal cards (``impact/terms-4/outside.py``):
    a sacrifice named by a type or quality ("Sacrifice a Goblin creature" —
    Airdrop Condor) or an X ("Sacrifice X creatures" — Krav, the Unredeemed:
    ``costs.X_COST_VALUE`` here, no count in the record) is counted here; a
    filter the record files as a plain creature and this read does not
    ("Sacrifice one or more artifacts" — Radiant Lotus) is not. Before a
    number reads the record's payments, the two are settled together (the
    backlog). A plain creature of yours exiled from the battlefield as the
    cost ("Exile a creature you control: …" — Food Chain) is a creature given
    up as a sacrificed one is (the owner's ruling on an optional creature
    cost: a plain creature of yours given up is priced by your supply;
    ``supplies.exiles_your_creature``; ADR-0070's amendment "costs, part
    three")."""
    total = 0
    for leaf in iter_cost_leaves(cost):
        target = getattr(leaf, "target", None)
        if exiles_your_creature(leaf) or (
            tag_of(leaf) == "Sacrifice"
            and tag_of(target) != "SelfRef"
            and filter_can_name_creature(target, self_is_creature=False)
            and not _noncreature_arms(target)
        ):
            count = getattr(leaf, "count", 1)
            if not isinstance(count, int):
                count = 1
            elif count >= _UNBOUNDED_COUNT:
                # "Sacrifice X creatures" (Krav, the Unredeemed): phase's
                # largest u32 for the X, read as ``costs.X_COST_VALUE``
                count = int(X_COST_VALUE)
            total += count
    return total


def _mode_times(tree: ConceptTree, unit: AbilityUnit) -> int:
    """How many times one cast can choose the mode ``unit`` is
    (``ConceptTree.card_mode_times``, paired with the spell's abilities by
    position as phase writes the modes), 1 for any other unit."""
    abilities = [u for u in tree.units if u.origin == "ability"]
    times = tree.card_mode_times
    if len(times) != len(abilities) or unit not in abilities:
        return 1
    return times[abilities.index(unit)]


def _after_its_death(condition: object, node: TypedMirrorNode) -> bool:
    """Whether ``node`` is in a delayed trigger that waits for the object it
    names to die (phase's ``WhenDies`` on an "it", acting on the same "it"):
    by then that object is in a graveyard, no permanent."""
    return (
        tag_of(condition) == "WhenDies"
        and tag_of(getattr(condition, "filter", None)) in _IT
        and tag_of(getattr(node, "target", None)) in _IT
    )


def _delayed_watched_side(condition: object, node: object) -> str:
    """Whose the object of a delayed trigger's own event is, ``""`` where its filter
    does not say: "until end of turn, whenever a creature an opponent controls is
    dealt damage, destroy it" (Green Dragon) is theirs. The instruction's "it" names
    the delayed trigger's object (CR 603.7), not the object of the ability that makes
    it (CR 603.2): the card itself, on its own entering."""
    named = tag_of(getattr(node, "target", None))
    if tag_of(condition) != "WheneverEvent" or named not in _EVENT_OBJECTS - _IT:
        return ""
    trigger = getattr(condition, "trigger", None)
    watched = getattr(trigger, "valid_target", None) if named == "EventTarget" else None
    if tag_of(watched) not in _FILTERS:
        watched = getattr(trigger, "valid_card", None)
    if tag_of(watched) not in _FILTERS:
        return ""
    return _side(filter_controller(watched), "")


def _as_delayed(link: DeathLink, condition: object, node: object = None) -> DeathLink:
    """A link of an instruction inside a delayed triggered ability (CR 603.7):
    delivered by that ability (``delayed``), going off as often as the ability
    that creates it (``via``: Sneak Attack's sacrifice comes once per
    activation). A "whenever" trigger on a death goes off on each death until
    it ends (``refires`` — Massacre Girl's "Whenever a creature dies this
    turn"). One on another event than your own attack is an event the number
    has no rate for (``unpriced``): Vraska the Unseen's "whenever a creature
    deals combat damage to Vraska, destroy that creature" kills only what an
    opponent sends at her; Jaya, Fiery Negotiator's "Whenever you attack this
    turn" is yours to make happen."""
    trigger = getattr(condition, "trigger", None)
    whenever = tag_of(condition) == "WheneverEvent"
    death = (
        getattr(trigger, "origin", None),
        getattr(trigger, "destination", None),
    ) == _DIES
    mode = getattr(trigger, "mode", None)
    delayed = replace(
        link,
        delivery="delayed",
        via=link.delivery,
        refires=whenever and death,
        whose=_delayed_watched_side(condition, node) or link.whose,
    )
    if whenever and not death and mode != "YouAttack":
        # the number has no rate for that event (Dan's decision, 2026-11-29)
        return _with_unpriced(delayed, (f"the delayed event {mode}",))
    return delayed


def _way(link: DeathLink) -> DeathLink:
    """A link without its number, its condition and its outcome: what a
    restated "it" shares with the link it restates (:func:`_restates`)."""
    return replace(
        link,
        amount=None,
        conditional=False,
        own_condition=False,
        condition="",
        condition_reads=(),
        branch=(),
    )


def _restates(link: DeathLink, earlier: list[DeathLink]) -> bool:
    """Whether ``link``, built from an "it", restates one of the ``earlier``
    links: the same way (:func:`_way`) in the same outcome. An "it" in
    another arm of exclusive outcomes both sit in (``outcomes.other_arm``) is
    a link of its own, its number and condition its own: "Galvanic Blast
    deals 4 damage instead" never resolves with the 2 damage it replaces
    (CR 614.1a, 614.6), and its side is the side of the link it would
    restate (the same way)."""
    way = _way(link)
    return any(
        _way(other) == way and not other_arm(link.branch, other.branch)
        for other in earlier
    )


def discards_its_namesake(tree: ConceptTree, cost: object) -> bool:
    """Whether a cost discards another card with the card's own name
    ("Grandeur — Discard another card named Korlash, Heir to Blackblade";
    grandeur is an ability word, which has no rules meaning, CR 207.2c)."""
    own = tree.name.lower()
    return any(
        tag_of(leaf) == "Discard"
        and any(
            tag_of(prop) == "Named" and str(getattr(prop, "name", "")).lower() in own
            for prop in list_field(getattr(leaf, "filter", None), "properties")
        )
        for leaf in iter_cost_leaves(cost)
    )


#: The facts :func:`unit_use_facts` gives, by name: what a number's use count
#: (``impact.use_turns``, ``impact.paced``) reads of one ability.
USE_FACTS: tuple[str, ...] = (
    "step",
    "turns",
    "combat",
    "watched",
    "hosted",
    "landfall",
    "rate_event",
    "use_kind",
    "sick",
    "own_death",
    "own_moment",
    "loyalty",
    "loyalty_wait",
    "x",
    "attacked",
    "sacrifices",
    "spends",
    "counter_uses",
    "untapped_by",
    "needs_copy",
    "random_modes",
    "chapter",
    "graveyard",
    "animation",
)


def unit_use_facts(tree: ConceptTree, unit: AbilityUnit) -> dict[str, object]:
    """What a number's use count reads of one ability of the card, by the
    shared reads (the removal and mana numbers assemble their own, each a
    little differently: the mana number's spends read any land type): its
    trigger's event
    (:func:`event_facts`: its step, a Saga chapter's number, a mode chosen at
    random among how many), and for an activated ability its cost past its
    mana (:func:`ability_cost`), the creatures it sacrifices
    (:func:`creatures_sacrificed`), the supplies it spends (the record's,
    :func:`use_record_facts`), the counters it is paid from (:func:`counter_uses`),
    what untaps a card that doesn't untap (:func:`untapped_by`) and a second
    copy it discards (:func:`discards_its_namesake`). Only the keys of
    :data:`USE_FACTS`; the card-draw links carry them (``links.draws``).

    Shared with the card-draw links (and, through :func:`ability_blockers`
    and :func:`creatures_sacrificed`, the mana links): what is read off the
    terms record here (the supplies a cost spends, the whitelist's cost
    words) turns every family's facts the same way, and a departure of it is
    a row of ``legacy.USES`` naming the families it turns. On the
    Commander-legal pool no fact of any family moved
    (``impact/terms-4/linkfacts``)."""
    facts = {k: v for k, v in event_facts(tree, unit).items() if k in USE_FACTS}
    if unit.origin != "ability" or unit.kind != "Activated":
        return facts
    cost = getattr(unit.node, "cost", None)
    facts.update(ability_cost(tree, unit)._asdict())
    facts.update(
        sacrifices=creatures_sacrificed(cost),
        spends=use_record_facts(tree, unit)["cost_spends"],
        counter_uses=counter_uses(tree, unit),
        untapped_by=untapped_by(tree, unit),
        needs_copy=discards_its_namesake(tree, cost),
    )
    return facts


def ultimate_cost(tree: ConceptTree, unit: AbilityUnit) -> dict[str, Any]:
    """The loyalty cost and wait of an ability its walker cannot pay as it lands
    (:func:`ability_cost`), for a link that ability only brings about: an emblem's
    trigger, an ability it grants, a token's own. That link's unit delivers it
    another way than the loyalty ability does, but it starts no sooner than the
    ultimate is used. Empty for any other ability."""
    if unit.origin != "ability" or unit.kind != "Activated":
        return {}
    paid = ability_cost(tree, unit)
    if paid.loyalty is None or paid.loyalty_wait == 0:
        return {}
    return {"loyalty": paid.loyalty, "loyalty_wait": paid.loyalty_wait}


def line_key(tree: ConceptTree, index: int, unit: AbilityUnit) -> str:
    """:func:`ability_key` for a number that adds its links unit by unit: each further
    line of a spell with no modes under a key of its own (``spell:N``), so that every
    line is counted, as each is done when the spell resolves (CR 608.2c; Hymn of the
    Faller: "draw a card", then the void line's second)."""
    key = ability_key(tree, index, unit)
    if not terms.is_line(tree, unit):
        return key
    first = next(i for i, u in enumerate(tree.units) if terms.is_line(tree, u))
    return key if index == first else f"{key}:{index}"


def ability_key(tree: ConceptTree, index: int, unit: AbilityUnit) -> str:
    """Which ability of a face a unit's links count under (``DeathLink.ability``,
    ``mana.ManaLink.ability``; Dan's decision, 2026-11-30: links of separate
    abilities that can both happen in a game are added, the best of one
    ability's): the face's name and a key. Units the tree splits from what
    is one choice share a key: the modes of a spell ("Choose one —", tiered,
    "Choose two" — phase types each mode as a unit: ``spell``), the
    activated abilities that sacrifice or exile the card as they are paid,
    of which only one is ever used (``ends``), the abilities that work only
    from the graveyard and exile the card (``graveyard:ends``; one that works
    only from there keys ``graveyard:N``: used after the card's stay, never
    in place of it), and the activated abilities
    that tap the card, one use a turn between them (CR 107.5: a permanent
    that's already tapped can't be tapped again to pay the cost; ``tap``).
    A use of the card from the hand
    (cycling and its "When you cycle", channel, "Discard this card:")
    keys ``hand:N``: an alternative to casting it (``impact.sum_by_ability``
    takes the better of the hand's best and the rest). A trigger phase reads
    twice — its own event and, as another unit, one arm of it ("When this
    creature enters or the creature it haunts dies" and "the creature it
    haunts dies" — Orzhov Pontiff) — shares the wider unit's key."""
    name = tree.name
    event = unit.trigger_event or ""
    if unit.origin == "ability" and unit.kind == "Spell":
        return f"{name}|spell"
    from_hand = getattr(unit.node, "activation_zone", None) == "Hand"
    if (
        from_hand
        or event == "cycled"
        or (event == "discarded" and tag_of(_watched(unit)) == "SelfRef")
    ):
        return f"{name}|hand:{index}"
    if works_only_from_graveyard(unit):
        # used after the card's stay, not instead of it (the review of slice
        # 2a, finding 7): no key the battlefield's abilities have; two that
        # each exile the card are alternatives to each other (Soul of
        # Innistrad's graveyard return is added to its battlefield one)
        if removes_its_card(unit) is False:
            return f"{name}|graveyard:ends"
        return f"{name}|graveyard:{index}"
    if (
        unit.origin == "ability"
        and unit.kind == "Activated"
        and removes_its_card(unit) is False
    ):
        return f"{name}|ends"
    if unit.origin == "ability" and unit.kind == "Activated" and _is_loyalty(unit):
        # CR 606.3: one loyalty ability of a permanent a turn, each paid from
        # the one loyalty: its loyalty abilities are alternatives
        return f"{name}|loyalty"
    if (
        (unit.origin == "ability" and unit.kind == "Activated" and _taps_itself(unit))
        or _grants_itself_a_tap(tree, unit, only_itself=True)
        or _attacks_and_taps(tree, unit)
    ):
        # "A permanent that's already tapped can't be tapped again to pay the
        # cost" (CR 107.5): its {T} abilities, its own or ones it has by a
        # static of its own ("As long as this creature is modified, it has
        # '{T}: Add {G}{G}'" — Orochi Merge-Keeper), and a trigger on its own
        # attack (CR 508.1f: attacking taps it; not with vigilance, CR
        # 702.20b — Radha, Heir to Keld) are turn by turn one use
        return f"{name}|tap"
    if _grants_a_tap(unit):
        return f"{name}|granted-tap"
    if event == "counter_added" and "Saga" in tree.card_subtypes:
        # a Saga's chapter (CR 715.2b): each goes off once, in turn
        return f"{name}|chapter:{index}"
    if unit.origin == "trigger" and event:
        for other_index, other in enumerate(tree.units):
            wider = other.trigger_event or ""
            if other_index != index and wider.endswith(f"or{event}"):
                return ability_key(tree, other_index, other)
        if event in _LEAVE_EVENTS:
            # "When ~ dies or is put into exile" (Syr Vondam, Sunstar
            # Exemplar): phase types one trigger per destination, each with
            # the same instruction; the one object leaves once, by one of them.
            # Of the many that "whenever another creature you control dies or is
            # put into exile" watches some go each way: two events, two keys,
            # where a count of its own answers each
            for other_index, other in enumerate(tree.units[:index]):
                if (
                    other.origin == "trigger"
                    and (other.trigger_event or "") in _LEAVE_EVENTS
                    and repr(_watched(other)) == repr(_watched(unit))
                    and repr(getattr(other.node, "execute", None))
                    == repr(getattr(unit.node, "execute", None))
                    and (
                        tag_of(_watched(unit)) in _ONE_OBJECT
                        or how_often.one_count(tree, unit, other)
                    )
                ):
                    return ability_key(tree, other_index, other)
    return f"{name}|{index}"


#: The trigger events of an object leaving the battlefield, by destination.
_LEAVE_EVENTS: frozenset[str] = frozenset({"dies", "changes_zone", "leaves"})
#: What a trigger watches where that is one object: the card, or what it is attached to.
_ONE_OBJECT: frozenset[str] = frozenset({"SelfRef", "AttachedTo"})


def _is_loyalty(unit: AbilityUnit) -> bool:
    """Whether an activated ability's cost is loyalty (CR 606.4)."""
    return any(
        _loyalty_cost(leaf) is not None
        for cnode in unit.costs
        for leaf in iter_cost_leaves(cnode.node)
    )


def _attacks_and_taps(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether a trigger waits for the card itself to attack, which taps it
    (CR 508.1f) unless it has vigilance (CR 702.20b)."""
    return _own_attack_trigger(unit) and "Vigilance" not in tree.card_keywords


def _grants_a_tap(unit: AbilityUnit) -> bool:
    """Whether a static of the card gives another permanent an ability with
    {T} in its cost (an Aura's "Enchanted creature has '{T}: …'" —
    Lavamancer's Skill): each such permanent taps once a turn, so every such
    ability the card grants shares that one tap (CR 107.5)."""
    if unit.origin != "static":
        return False
    return any(
        tag_of(static_affected(sdef, unit)) != "SelfRef"
        and any(tag_of(n) == "Tap" for n in iter_typed_nodes(sdef))
        for sdef in iter_static_defs(unit.node)
    )


def ability_use_kind(
    tree: ConceptTree, unit: AbilityUnit, *, exert_is_cost: bool = False
) -> str:
    """:func:`_plain_use_kind`, under its own counted curve for an ability of a land
    whose cost is the land itself (``land_uses.kind``)."""
    plain = _plain_use_kind(tree, unit, exert_is_cost=exert_is_cost)
    return land_uses.kind(tree, unit, plain)


def _plain_use_kind(
    tree: ConceptTree, unit: AbilityUnit, *, exert_is_cost: bool
) -> str:
    """Which measured use rate an activated ability takes (E28 v5.1,
    ``impact/e28_use_grid.py``; Dan's rulings of 2026-11-30), read off its
    cost: ``mana`` for one with a mana cost (the grid by cost and mana left);
    with none, ``tap_creature`` / ``tap_defender`` / ``tap_noncreature`` for a
    {T}-only cost on a creature, a creature with defender (CR 702.3b: it
    can't attack) or a noncreature, and ``other_cost`` for any other cost
    (life, a sacrifice, a discard). ``""`` for what the measurement left out:
    no activated ability, a loyalty ability, an X in the cost, and a {T}-only
    ability of a land (its tap is also its mana: untested). Exerting the card
    is no other cost here: the numbers read its skipped untap on the plain
    tap's rate (``impact.skipped_untap``, :data:`EXERTED`; the delegated G88:
    "the exert part of the cost is left out when the ability's use kind is
    chosen"); with ``exert_is_cost`` it is one (the token count, which reads
    no skipped untap: ``links.bodies``)."""
    if unit.origin != "ability" or unit.kind != "Activated" or _is_loyalty(unit):
        return ""
    cost = getattr(unit.node, "cost", None)
    if ability_cost(tree, unit).x:
        return ""
    if ability_mana(cost):
        # a mana cost with {T}: the grid, at most one use a turn (CR 107.5); one that
        # asks all five colours under its own counted curve
        plain = "mana_tap" if _taps_itself(unit) else "mana"
        return five_colours.kind(tree, unit, plain)
    leaves = [
        tag_of(leaf) for cnode in unit.costs for leaf in iter_cost_leaves(cnode.node)
    ]
    priced = ("Mana", "Tap") if exert_is_cost else ("Mana", "Tap", "Exert")
    other = [t for t in leaves if t not in priced]
    if _taps_itself(unit) and not other:
        if tree.is_type("Creature"):
            return (
                "tap_defender" if "Defender" in tree.card_keywords else "tap_creature"
            )
        return "" if tree.is_type("Land") else "tap_noncreature"
    # another cost; with a {T} in it, at most one use a turn (CR 107.5)
    return "other_cost_tap" if _taps_itself(unit) else "other_cost"


def has_haste(tree: ConceptTree) -> bool:
    """Whether the card has haste (phase's keywords; CR 702.10c: its {T}
    abilities can be activated the turn it comes under your control)."""
    return "Haste" in tree.card_keywords


def summoning_sick(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether a use of ``unit`` waits out summoning sickness (CR 302.6: "A
    creature's activated ability with the tap symbol or the untap symbol in
    its activation cost can't be activated unless the creature has been
    under its controller's control continuously since their most recent turn
    began. A creature can't attack unless it has been under its controller's
    control continuously since their most recent turn began."): an activated
    ability of a creature card with {T} or {Q} in its cost (CR 107.6), its own
    or one a static of its own gives it, and every use that needs the card's
    own attack (:func:`needs_its_attack`), unless the card has haste (CR
    702.10b, 702.10c). Vigilance lifts no wait: it only keeps attacking from
    tapping the creature (CR 702.20b). A noncreature permanent's {T} ability
    does not wait, unless it may be used only while the permanent is a creature;
    nor does an Aura's or Equipment's trigger on the attack of
    the creature it is attached to (that creature need not have arrived with
    the card). The one read all three numbers and ``bodies`` take
    (``impact.sick_wait``), on the unit a link is read from; a keyword's own
    trigger is read by :func:`keyword_trigger_sick`."""
    if not _can_be_sick(tree):
        return False
    creature = tree.is_type("Creature")
    if needs_its_attack(tree, unit) or _asks_that_it_attacked(unit):
        # a Vehicle crewed becomes an artifact creature (CR 301.7, 702.122a),
        # so a use that needs its own attack waits too
        return True
    if not creature:
        # a Vehicle's {T} abilities are read as a noncreature's, but for one it may
        # use only as a creature (Flywheel Racer)
        from mtg_utils._analysis.links.mana import _only_as_a_creature

        if not _only_as_a_creature(unit):
            return False
    activated = unit.origin == "ability" and unit.kind == "Activated"
    return (activated and (_taps_itself(unit) or _untaps_itself(unit))) or (
        _grants_itself_a_tap(tree, unit)
    )


def _asks_that_it_attacked(unit: AbilityUnit) -> bool:
    """Whether a step's trigger asks that the card itself is tapped ("at the beginning
    of your second main phase, if this creature is tapped": survival): read as its
    attack (``gates``: the board's attack rate), so never on the turn it arrives."""
    condition = getattr(unit.node, "condition", None)
    return unit.trigger_event == "phase" and tag_of(condition) == "SourceIsTapped"


def _can_be_sick(tree: ConceptTree) -> bool:
    """Whether summoning sickness can hold the card back at all: a creature,
    a Vehicle (a creature once crewed, CR 301.7, 702.122a), or a card its own
    ability makes a creature (:func:`animated_by`), without haste (CR
    702.10b, 702.10c)."""
    if has_haste(tree):
        return False
    return attacks_as_printed(tree) or bool(_self_animations(tree))


def attacks_as_printed(tree: ConceptTree) -> bool:
    """Whether the card can attack by its printed types alone: a creature, or
    a Vehicle (CR 301.7: "Most Vehicles have a crew ability which allows them
    to become artifact creatures"; CR 702.122a: crewed, "This permanent
    becomes an artifact creature until end of turn"). A card its own ability
    makes a creature is not one (:func:`animated_by` reads those)."""
    return tree.is_type("Creature") or "Vehicle" in tree.card_subtypes


def _self_animations(tree: ConceptTree) -> tuple[AbilityUnit, ...]:
    """The card's own activated abilities that make the card itself a
    creature until end of turn (``reads.animates`` over a static of the
    ability's effect whose objects are the card: "{U}{R}: Until end of turn,
    this artifact becomes a 2/1 blue and red Elemental artifact creature." —
    Izzet Keyrune), on a card that is no creature and no Vehicle; memoized
    on the tree."""
    return memo_on(tree, "_xw_self_animations", _self_animations_walk)


def _self_animations_walk(tree: ConceptTree) -> tuple[AbilityUnit, ...]:
    if attacks_as_printed(tree):
        return ()
    return tuple(
        unit
        for unit in tree.units
        if unit.origin == "ability"
        and unit.kind == "Activated"
        and any(
            animates(sdef, unit.node, retype=False)
            and tag_of(static_affected(sdef, unit)) == "SelfRef"
            for effect in iter_typed_nodes(unit.node)
            if tag_of(effect) == "GenericEffect"
            and getattr(effect, "duration", None) == "UntilEndOfTurn"
            for sdef in iter_static_defs(effect)
        )
    )


def animated_by(tree: ConceptTree, unit: AbilityUnit) -> tuple[int, str] | None:
    """For a trigger that needs the card's own attack or combat
    (:func:`needs_its_attack`, :func:`_combat_event`) on a card that fights
    only once its own ability makes it a creature until end of turn
    (:func:`_self_animations`; CR 208.3: "A noncreature permanent has no
    power or toughness"), the mana and the measured use-rate kind
    (:func:`ability_use_kind`) of the cheapest such ability: the trigger goes
    off only on a turn that ability is used (``impact.use_turns``'
    ``animation``). ``None`` for any other trigger ("Whenever this land
    attacks, you may discard a card. If you do, draw a card." — Restless
    Vents; Izzet Keyrune's "Whenever this artifact deals combat damage to a
    player, you may draw a card. If you do, discard a card.")."""
    if unit.origin != "trigger" or not _self_animations(tree):
        return None
    if not (needs_its_attack(tree, unit) or _combat_event(tree, unit)):
        return None
    if tag_of(_watched(unit)) not in (None, "SelfRef"):
        return None
    uses = [
        (ability_mana(getattr(u.node, "cost", None)), ability_use_kind(tree, u))
        for u in _self_animations(tree)
    ]
    return min(uses) if uses else None


def handed_attack_facts(
    tree: ConceptTree, unit: AbilityUnit, trigger: object
) -> dict[str, object]:
    """The use facts of an attack trigger the card's own animation hands it
    ("becomes a 3/3 creature with … 'Whenever this creature attacks, …'"):
    the trigger goes off on the turns that ability is used
    (:func:`animated_by`'s reading) and waits out summoning sickness (CR
    302.6). Empty for any other handed-out ability."""
    if not isinstance(trigger, TypedMirrorNode) or unit not in _self_animations(tree):
        return {}
    watched = tag_of(trigger_watched(trigger))
    if trigger_def_event(trigger) != "attacks" or watched not in (None, "SelfRef"):
        return {}
    cost = ability_mana(getattr(unit.node, "cost", None))
    return {
        "animation": (cost, ability_use_kind(tree, unit)),
        "sick": _can_be_sick(tree),
        "delivery": "triggered:attacks",
    }


def keyword_trigger_sick(tree: ConceptTree, delivery: str) -> bool:
    """Whether a use of a trigger a keyword's own rule defines (a link read
    off the keyword, with no unit of its own: :data:`KEYWORD_SACRIFICES`,
    ``mana.KEYWORD_MANA``) waits out summoning sickness: one on the card's
    own attack (``triggered:attacks``: mobilize, CR 702.181a "Whenever this
    creature attacks, create N 1/1 red Warrior creature tokens"; firebending,
    CR 702.189a), as :func:`summoning_sick` reads a printed one."""
    return delivery == "triggered:attacks" and _can_be_sick(tree)


#: The events of the card's own attack phase types apart from ``attacks``
#: and :data:`COMBAT_EVENTS`, none of which can happen before the card has
#: attacked: "attacks and isn't blocked" (CR 509.3g: it "triggers if no
#: creatures are declared as blockers for that creature"), afflict's "becomes
#: blocked" (CR 702.130a: "Whenever this creature becomes blocked"), enlist
#: (CR 702.154a: "As this creature attacks, you may tap …"), and becoming
#: renowned (CR 702.112a: "When this creature deals combat damage to a
#: player, if it isn't renowned, … it becomes renowned").
_OWN_ATTACK_EVENTS: frozenset[str] = frozenset(
    {"attackerunblocked", "attackerblocked", "enlisted", "becomerenowned"}
)

#: Of the card's own combat events, those its combat damage to a player sets
#: off (``damage_player``; renown, CR 702.112a), which a card put onto the
#: battlefield attacking by its own ability can deal the turn it arrives
#: (:func:`_enters_attacking`).
_DAMAGE_TO_A_PLAYER: frozenset[str] = frozenset({"damage_player", "becomerenowned"})

#: The other ways to pay for a card (``ConceptTree.card_alt_costs``' kinds)
#: that put it onto the battlefield attacking by its own ability: ninjutsu (CR
#: 702.49a: "Put this card onto the battlefield from your hand tapped and
#: attacking"; commander ninjutsu, 702.49d) and sneak (CR 702.190b: "A
#: permanent spell whose sneak cost was paid enters the battlefield tapped
#: and attacking").
_ENTERS_ATTACKING: frozenset[str] = frozenset(
    {"ninjutsu", "commander ninjutsu", "sneak"}
)

#: What each of those routes costs past its mana (:func:`wait_skipped_by`):
#: CR 702.49a, "[Cost], Reveal this card from your hand, Return an unblocked
#: attacking creature you control to its owner's hand: Put this card onto the
#: battlefield from your hand tapped and attacking" (702.49d the same from the
#: command zone); CR 702.190a, sneak, "by paying [cost] and returning an
#: unblocked creature you control to its owner's hand rather than paying this
#: spell's mana cost". A cost the board does not price.
RETURNS_AN_UNBLOCKED_ATTACKER = "return:unblocked_attacker"


def _enters_attacking(tree: ConceptTree) -> bool:
    """Whether the card can be put onto the battlefield attacking by its own
    ability (:data:`_ENTERS_ATTACKING`). Such a creature is attacking (CR
    508.4) and, put there during the declare blockers step, unblocked (CR
    508.4d: it "enters the battlefield as an unblocked creature"), so it can
    deal combat damage to a player the turn it arrives; it never attacked
    (CR 508.4: "for the purposes of trigger events and effects, they never
    'attacked'"), so a trigger on its attack still waits (CR 508.3a: such
    abilities "won't trigger if a creature is put onto the battlefield
    attacking"). The route is not free: returning an unblocked attacker of
    yours is part of its cost (:data:`RETURNS_AN_UNBLOCKED_ATTACKER`), so it
    is a second route, weighed (:func:`wait_skipped_by`)."""
    return any(alt.kind in _ENTERS_ATTACKING for alt in tree.card_alt_costs)


def wait_skipped_by(tree: ConceptTree, unit: AbilityUnit) -> str:
    """The cost of the card's other route onto the battlefield that lets a use
    of ``unit`` skip the summoning-sickness wait, or ``""``: a trigger on the
    card's own combat damage to a player (:data:`_DAMAGE_TO_A_PLAYER`) of a
    card that can enter attacking by its own ability (:func:`_enters_attacking`:
    ninjutsu, commander ninjutsu, sneak) can go off the turn it arrives that
    way, at the cost of an unblocked attacker of yours returned to its
    owner's hand (:data:`RETURNS_AN_UNBLOCKED_ATTACKER`). The use still waits
    on the hard cast (:func:`summoning_sick`); the owner's ruling of
    2026-12-03 weighs the two routes as a kicker, the one the board does not
    price at its one condition value (``impact.wait_routes``). Nothing else
    of the route is read: its arrival is the card's own, the hard cast's
    (carried)."""
    if (
        _enters_attacking(tree)
        and _watches_its_own_combat(unit)
        and _own_combat_event(tree, unit) in _DAMAGE_TO_A_PLAYER
    ):
        return RETURNS_AN_UNBLOCKED_ATTACKER
    return ""


def _watches_its_own_combat(unit: AbilityUnit) -> bool:
    """Whether a unit is a trigger that watches the card itself (no watched
    object, or ``SelfRef``): not an Aura's or Equipment's creature
    (``AttachedTo``), nor another creature or player."""
    return unit.origin == "trigger" and tag_of(_watched(unit)) in (None, "SelfRef")


def _own_combat_event(tree: ConceptTree, unit: AbilityUnit) -> str:
    """The event of the card's own attack or combat a trigger watching the
    card waits for (:data:`_OWN_ATTACK_EVENTS`, else :func:`_combat_event`),
    or ``""``."""
    event = unit.trigger_event or ""
    return event if event in _OWN_ATTACK_EVENTS else _combat_event(tree, unit)


def needs_its_attack(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether a use of ``unit`` can come from the card's own attack and from
    nothing but its attack or its block: a trigger on its own attack
    ("Whenever this creature attacks", narrowed or not: "attacks while
    saddled"; mobilize's, :func:`_mobilize_trigger`), on another event of
    its own attack (:data:`_OWN_ATTACK_EVENTS`: it attacks and isn't
    blocked, afflict, enlist, renown), on an event of its
    own combat other than its block (:data:`COMBAT_EVENTS`: it becomes
    blocked, it is exerted, it deals combat damage to a player; and, set off
    by its block as well, it attacks or blocks, it blocks or becomes blocked,
    it deals combat damage to a creature: ``impact.Board.combat_rate``'s
    ``attacking`` keeps their block's share on the turn it arrives, CR 509.1a
    asking no time under its controller's control of a blocker), or an
    ability it can activate only in a turn it attacked or while it is
    attacking (boast, CR 702.142a: "Activate only if this creature attacked
    this turn"; ``AbilityCost.attacked``). Not a trigger on the attack of the
    creature an Aura or Equipment is attached to, nor on any other
    creature's or player's attack. Combat damage to a player on a card that
    can enter attacking by its own ability (ninjutsu, sneak) needs its
    attack on the hard cast; its other route is :func:`wait_skipped_by`."""
    if unit.origin == "ability" and unit.kind == "Activated":
        return ability_cost(tree, unit).attacked
    if unit.trigger_event == "attacks":
        return _own_attack_trigger(unit) or _mobilize_trigger(tree, unit)
    # an Aura's or Equipment's creature (``AttachedTo``) is not the card
    if not _watches_its_own_combat(unit):
        return False
    return _own_combat_event(tree, unit) not in ("", "blocks")


def _watches_itself(unit: AbilityUnit) -> bool:
    """Whether a trigger watches the card itself: ``SelfRef``, or the card
    narrowed further (an ``And`` with a ``SelfRef`` arm: "Whenever this
    creature attacks while saddled", CR 702.171b)."""
    watched = _watched(unit)
    if tag_of(watched) == "And":
        return any(tag_of(arm) == "SelfRef" for arm in list_field(watched, "filters"))
    return tag_of(watched) == "SelfRef"


def _own_attack_trigger(unit: AbilityUnit) -> bool:
    """Whether a trigger waits for the card itself to attack ("Whenever this
    creature attacks", or "attacks while saddled")."""
    return (
        unit.origin == "trigger"
        and unit.trigger_event == "attacks"
        and _watches_itself(unit)
    )


def _mobilize_trigger(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether a trigger is mobilize's own (CR 702.181a: "'Mobilize N' means
    'Whenever this creature attacks, create N 1/1 red Warrior creature tokens.
    Those tokens enter tapped and attacking. …'"), which phase types as an
    ``attacks`` trigger watching nothing, as it types "Whenever you attack".
    That one asks no attack of the card and does not wait; mobilize's waits
    for the card's own attack. Read off the card's Mobilize keyword and the
    trigger's own instruction: tokens that enter attacking."""
    return (
        "Mobilize" in tree.card_keywords
        and unit.origin == "trigger"
        and tag_of(_watched(unit)) is None
        and any(
            effect.concept == "make_token"
            and getattr(effect.node, "enters_attacking", False) is True
            for effect in unit.effects
        )
    )


def _untaps_itself(unit: AbilityUnit) -> bool:
    """Whether an activated ability's cost untaps the card ({Q}, CR 107.6:
    summoning-sick as {T} is, CR 302.6)."""
    return any(
        tag_of(leaf) == "Untap"
        and tag_of(getattr(leaf, "target", None)) in (None, "SelfRef")
        for cnode in unit.costs
        for leaf in iter_cost_leaves(cnode.node)
    )


def _grants_itself_a_tap(
    tree: ConceptTree, unit: AbilityUnit, *, only_itself: bool = False
) -> bool:
    """Whether a static of the card gives the card itself an ability with
    {T} in its cost: "it has '{T}: …'", or a grant to a group the card is
    in ("All Slivers have '{T}: Add one mana of any color'" on a Sliver —
    Gemhide Sliver; ``crosswalk.filter_takes_in_card``), never one that
    leaves the card out ("Other Elves you control have …"). The card's own
    copy is the creature's activated ability with the tap symbol in its cost
    that CR 302.6 holds back: an effect that adds an ability states that the
    object "has" it (CR 113.10). With ``only_itself``, the card alone
    ("it has"): the tap its own abilities share (:func:`ability_key`), since
    the group's other holders each tap their own."""
    if unit.origin != "static":
        return False
    for sdef in iter_static_defs(unit.node):
        if not any(tag_of(n) == "Tap" for n in iter_typed_nodes(sdef)):
            continue
        affected = static_affected(sdef, unit)
        if only_itself or isinstance(affected, str):
            if affected_tag(sdef, unit) == "SelfRef":
                return True
        elif filter_takes_in_card(affected, tree):
            return True
    return False


def goes_once_with_its_card(
    tree: ConceptTree, unit: AbilityUnit, node: object, *, tied: bool
) -> bool:
    """Whether a link of the instruction ``node`` of ``unit`` goes off once
    because its use ends the card: the one read the removal links and the
    token links make of it (ADR-0070's amendment "the token count, slice 4").

    Where the ability removes its own card (``reads.removes_its_card`` not
    ``None``: "Sacrifice Planar Collapse and destroy all creatures"; "{5},
    {T}, Exile Perilous Vault: Exile all nonland permanents"), nothing else
    the ability does comes again once the card is gone: a link goes off
    once where the removal is always, where the link is ``tied`` to it
    (itself under a condition, so under the removal's own: "At the
    beginning of your upkeep, if you control no Thopters other than this
    creature, return this creature to its owner's hand and create five"
    — Thopter Assembly, CR 603.4; for a leave link, the removal of the card
    itself), or where the instruction happens only with the removal
    (``reads.once_with_its_removal``: Coercive Portal's "destroy all nonland
    permanents" is in its carnage sacrifice's outcome; the others repeat).
    And a link of an instruction that happens only as its controller gives
    up the card itself for it as the ability resolves (``terms.ends_its_
    card``: "you may sacrifice it. If you do, destroy target creature and
    target land" — Goblin Grenadiers) goes off once, as one whose activation
    cost sacrifices the card. A card that leaves and comes back is a new
    object (CR 400.7), counted as another cast is."""
    gone = removes_its_card(unit)
    if gone is not None and (
        not gone or tied or id(node) in once_with_its_removal(unit)
    ):
        return True
    return terms.ends_its_card_at(tree, node)


def death_links(
    tree: ConceptTree,
    *,
    leaves: bool = False,
    share: terms.Share | None = None,
) -> list[DeathLink]:
    """Every way the card's own text can make a creature die (CR 700.4); with
    ``leaves``, every way it can make a permanent leave the battlefield
    (:func:`leave_links`: the death links are the slice of those that put a
    creature into a graveyard). A link repeats when its ability can go off
    again while the card stays on the battlefield (``reads.unit_repeats``, an
    "enters or attacks" trigger firing on each attack)."""
    links: list[DeathLink] = []
    for index, unit in enumerate(tree.units):
        mark = len(links)
        delivery = unit_delivery(unit, tree)
        repeatable = unit_repeats(unit, tree, attacks_again=True)
        mana = (
            ability_mana(getattr(unit.node, "cost", None))
            if delivery == "activated"
            else None
        )
        paid = ability_cost(tree, unit) if delivery == "activated" else None
        # "If a creature dealt damage this way would die this turn, exile it
        # instead" (Anger of the Gods): what the ability's effects would put
        # into a graveyard is exiled (CR 614.1a), so nothing it hits dies.
        instead = exiles_what_it_hits_instead(unit)
        delayed = delayed_trigger_conditions(unit.node)
        unit_links: list[DeathLink] = []
        # the instruction each of ``unit_links`` comes from, in step with it
        link_nodes: list[object] = []
        for role, nodes in (("effect", unit.effects), ("cost", unit.costs)):
            made: _Made | None = None
            for cnode, node in instructions(nodes):
                if cnode.concept == "devour" and tag_of(node) == "Unimplemented":
                    # a devour phase could not parse, read by the recovery
                    # stage ("Devour X, where X is …" — Thromok the Insatiable)
                    links.append(_keyword_link(tree, "Devour", share=share))
                    continue
                # the further links a recovered clause makes: its targeted
                # half, and the planeswalkers and battles its damage can reach
                extras: list[DeathLink] = []
                recovered = recovered_route(cnode) is not None
                if recovered and tag_of(node) == "Unimplemented":
                    # phase could not parse it; the recovery stage's reading
                    # stands in
                    link = _recovered_link(
                        tree,
                        unit,
                        cnode,
                        role,
                        delivery=delivery,
                        repeatable=repeatable,
                        share=share,
                        leaves=leaves,
                    )
                    extras = [
                        _with_unpriced(extra, ("a recovered reading",))
                        for extra in (
                            _recovered_target_half(link, cnode),
                            *(
                                _recovered_damage_to(
                                    tree,
                                    unit,
                                    cnode,
                                    role,
                                    delivery=delivery,
                                    repeatable=repeatable,
                                    share=share,
                                )
                                if leaves
                                else ()
                            ),
                        )
                        if extra is not None
                    ]
                    if link is not None:
                        link = _with_unpriced(link, ("a recovered reading",))
                else:
                    # A payment to keep the permanent comes due at your
                    # upkeep, not at the cast: each one for cumulative upkeep
                    # (Phyrexian Soulgorger's "Cumulative upkeep—Sacrifice a
                    # creature", CR 702.24a), the next one for echo (CR
                    # 702.30a).
                    at_upkeep = cnode.cost_surface in ("upkeep", "echo")
                    link = _link(
                        tree,
                        node,
                        role,
                        delivery="triggered:phase" if at_upkeep else delivery,
                        repeatable=repeatable or cnode.cost_surface == "upkeep",
                        unit=unit,
                        root=unit.node,
                        cnode=cnode,
                        leaves=leaves,
                        mana=mana,
                        made=made,
                        share=share,
                    )
                if link is not None and (offer := given_as_offered(unit.node, node)):
                    link = replace(link, instead=offer)
                if "a replacement" in cnode.unread:
                    # a replacement phase typed as an instruction takes
                    # nothing itself (CR 614.1a)
                    link = None
                    extras = []
                if link is not None and cnode.unread:
                    link = _with_unread(link, cnode.unread)
                if cnode.unread:
                    extras = [_with_unread(extra, cnode.unread) for extra in extras]
                if link is not None and "also a creature" in cnode.unread:
                    # the parked second object of the sacrifice ("and a
                    # nonartifact creature of their choice" — Perilous
                    # Predicament), read as any creature
                    links.append(replace(link, types=("Creature",), narrowed=()))
                made = _next_made(tree, node, made, unit=unit)
                node_links: list[DeathLink] = []
                again = tag_of(getattr(node, "target", None)) in _IT
                if link and not (again and _restates(link, [*links, *unit_links])):
                    # an "it" that restates the link before it is the same
                    # way, unless it sits in another arm of an exclusive
                    # outcome ("deals 4 damage instead" — Galvanic Blast)
                    node_links.append(link)
                    if own := _the_card_beside(tree, node, link):
                        node_links.append(own)
                node_links.extend(extras)
                if leaves:
                    node_links.extend(
                        struck
                        for struck in _counter_damage_links(
                            tree,
                            node,
                            role,
                            delivery=delivery,
                            repeatable=repeatable,
                            unit=unit,
                            mana=mana,
                            share=share,
                        )
                        if not (again and _restates(struck, [*links, *unit_links]))
                    )
                if role == "effect" and tag_of(node) in _CONFERRING:
                    node_links.extend(
                        _conferred_links(
                            tree,
                            node,
                            delivery=delivery,
                            repeatable=repeatable,
                            leaves=leaves,
                            unit=unit,
                            share=share,
                        )
                    )
                condition = delayed.get(id(node))
                if _after_its_death(condition, node):
                    # "When the creature dies this turn, exile the creature"
                    # (Whippoorwill): it has died (CR 700.4) and is moved out
                    # of a graveyard, off no battlefield
                    node_links = []
                if condition is not None:
                    node_links = [
                        _as_delayed(link, condition, node) for link in node_links
                    ]
                unit_links.extend(node_links)
                link_nodes.extend([node] * len(node_links))
        words = ability_blockers(tree, unit)
        sacrificed = (
            creatures_sacrificed(getattr(unit.node, "cost", None))
            if delivery == "activated"
            else 0
        )
        activated = delivery == "activated"
        spends = use_record_facts(tree, unit)["cost_spends"] if activated else ()
        namesake = activated and discards_its_namesake(
            tree, getattr(unit.node, "cost", None)
        )
        facts = event_facts(tree, unit)
        untaps = untapped_by(tree, unit)
        if untaps:
            facts = {**facts, "untapped_by": untaps}
        # a mode chosen at random is the record's, read on each link as it is
        # built (its ``branch``)
        unit_facts = {k: v for k, v in facts.items() if k != "random_modes"}
        own = (delivery, "delayed")
        unit_links = [
            replace(
                _with_unpriced(link, words),
                # a creature of yours given up as the ability resolves is a
                # cost, as one in an activation cost is (the owner's ruling of
                # 2026-12-02; ``terms.creatures_given``): an activated or
                # loyalty ability's links carry the cost's creatures and the
                # resolving ones ("[-2]: You may sacrifice a creature. When
                # you do, destroy …" — Grist, the Hunger Tide)
                sacrifices=sacrificed + link.sacrifices,
                # the supplies the activation cost spends and those given
                # up as the ability resolves (``terms.supplies_given``)
                spends=add_spends(spends, link.spends),
                needs_copy=namesake or link.needs_copy,
                **(unit_facts if link.delivery == delivery else {}),
            )
            if link.delivery in own
            else link
            for link in unit_links
        ]
        if paid is not None and paid != AbilityCost():
            # a delayed link the ability sets up is paid for by it too (Jaya,
            # Fiery Negotiator's -2: once a game, as its minus allows)
            unit_links = [
                replace(link, **paid._asdict())
                if "activated" in (link.delivery, link.via)
                else link
                for link in unit_links
            ]
        if delivery == "activated" and _asks_colourless(tree, unit):
            unit_links = [
                replace(link, colourless=True) if link.delivery == delivery else link
                for link in unit_links
            ]
        if delivery == "activated":
            uses = counter_uses(tree, unit)
            if uses is not None:
                # the counters its activation cost removes and those a cost
                # paid as it resolves removes (``terms.counters_given``)
                unit_links = [
                    replace(link, counter_uses=fewer_uses(uses, link.counter_uses))
                    if "activated" in (link.delivery, link.via)
                    else link
                    for link in unit_links
                ]
        # a link whose use ends the card goes off once
        # (:func:`goes_once_with_its_card`); the removal of the card itself
        # goes with its removal, as a conditional link does
        unit_links = [
            replace(
                _as_a_bite(link),
                repeatable=link.repeatable
                and not goes_once_with_its_card(
                    tree, unit, source, tied=link.conditional or link.whose == "self"
                ),
                option=option_of(tree, unit, node=source),
            )
            for link, source in zip(unit_links, link_nodes, strict=True)
        ]
        times = _mode_times(tree, unit)
        if times > 1:
            unit_links = [
                replace(link, mode_times=times)
                if link.delivery == "spell" and link.role == "effect"
                else link
                for link in unit_links
            ]
        for link in unit_links:
            if (
                instead is not None
                and link.role == "effect"
                and link.to == "graveyard"
                and (
                    not instead
                    or "Permanent" in instead
                    or bool(set(instead) & set(link.types))
                )
            ):
                if leaves:  # exiled instead: no death
                    links.append(replace(link, to="exile"))
            else:
                links.append(link)
        links.extend(_static_links(tree, unit, leaves=leaves, share=share))
        key = ability_key(tree, index, unit)
        if (
            "Aura" in tree.card_subtypes
            and len(links) > mark
            and all(link.on_host for link in links[mark:])
        ):
            # an ability of an Aura that takes only the creature it
            # enchants: that creature leaves once, by whichever of them
            key = f"{tree.name}|host"
        ultimate = is_ultimate(unit, tree)
        aimed = targets_a_player(unit)
        links[mark:] = [
            replace(
                five_colours.handed(link, tree, unit),
                ability=key,
                unit_index=index,
                ultimate=ultimate,
                targets_player=aimed,
            )
            for link in links[mark:]
        ]
    held = card_blockers(tree)
    links = [
        _with_unpriced(
            link, (*_link_blockers(link), *(held if link.repeatable else ()))
        )
        for link in links
    ]
    if "Overload" in tree.card_keywords:
        # 702.96a: cast for its overload cost, the spell's text has "each" for
        # every "target". Each link of the spell that reaches one permanent
        # has a second form that reaches all.
        links.extend(
            # "each" for "target" (CR 702.96a): no target
            replace(link, reach="all", verb="Overload", targeted=False)
            for link in list(links)
            if link.delivery == "spell"
            and link.role == "effect"
            and link.reach == "one"
        )
    for keyword in tree.card_keywords:
        row = KEYWORD_SACRIFICES.get(keyword)
        if row is None or _typed_as_a_node(row, links):
            continue
        if row.whose == "self" and not tree.is_type("Creature"):
            continue  # the permanent sacrificed is no creature
        link = _keyword_link(tree, keyword, share=share)
        if link.creature or leaves:
            # a keyword's own trigger on the card's attack waits as a printed
            # one does (mobilize, decayed)
            sick = keyword_trigger_sick(tree, link.delivery)
            links.append(replace(link, ability=f"{tree.name}|kw:{keyword}", sick=sick))
    for unit in tree.iter_units("static"):
        # A keyword the card gives spells you cast ("The first instant or
        # sorcery spell you cast each turn has casualty 2" — Anhelo, the
        # Painter; CR 113.1a: abilities "can also be granted to objects by
        # rules or effects"): its sacrifice is yours to make while the card
        # stays.
        keyword = cast_with_keyword_name(unit.node)
        if (
            keyword in KEYWORD_SACRIFICES
            and KEYWORD_SACRIFICES[keyword].whose == "yours"
            and filter_controller(getattr(unit.node, "affected", None)) != "Opponent"
        ):
            links.append(
                replace(
                    _keyword_link(
                        tree,
                        keyword,
                        delivery="granted:cost",
                        repeatable=True,
                        share=share,
                    ),
                    ability=f"{tree.name}|granted:{keyword}",
                    **_as_often_as_cast(unit.node, keyword),
                )
            )
    if tree.is_type("Creature") and "Saga" in tree.card_subtypes:
        # 704.5s: once a Saga's lore counters reach its final chapter number
        # and that chapter has left the stack, "that Saga's controller
        # sacrifices it" — a state-based action, so no effect node carries it.
        links.append(
            _death_link(
                tree,
                "sacrifice",
                rule="CR 704.5s + 701.21a + 700.4",
                whose="self",
                reach="one",
                role="effect",
                delivery="state",
                repeatable=False,
                verb="Saga",
                **_record_facts(
                    terms.rule_site(tree, "Saga"),
                    {"via": legacy.VIA_RULE, "route": "sacrifice"},
                    share=share,
                ),
            )
        )
        # it comes with the last chapter, on that chapter's turn (CR 715.4)
        links[-1] = replace(
            links[-1], ability=f"{tree.name}|saga", chapter=final_chapter(tree)
        )
    return _of_its_own_kind(tree, _chained_to_placements(tree, links))


def _the_card_beside(
    tree: ConceptTree, node: TypedMirrorNode, link: DeathLink
) -> DeathLink | None:
    """The card's own link beside ``link``, where one move takes the card itself
    along with, or instead of, what it targets (an ``Or`` one arm of which is the
    card): a blink of the card where the move comes back ("Exile Kaya or up to one
    target creature. Return that card ..." — Kaya, Ghost Assassin; CR 400.7), else a
    creature an activated ability gives up as a "Sacrifice this creature" cost does
    ("Shuffle this creature and target creature ..." — Floodpits Drowner)."""
    target = getattr(node, "target", None)
    if tag_of(node) != "ChangeZone" or tag_of(target) != "Or":
        return None
    for arm in list_field(target, "filters"):
        if tag_of(arm) != "SelfRef":
            continue
        own = replace(
            link,
            whose="self",
            types=_named_types(tree, node, arm, None),
            creature=tree.is_type("Creature"),
            narrowed=(),
            creature_narrowed=(),
            targeted=False,
        )
        if link.back == "blink":
            return own
        if link.delivery == "activated" and own.creature:
            return replace(own, role="cost", types=("Creature",), gives_up=True)
    return None


def _of_its_own_kind(tree: ConceptTree, links: list[DeathLink]) -> list[DeathLink]:
    """``links`` with ``own_kind`` set on each sweep of creatures whose filter
    names creature types, every one of which the card's own text makes
    (``reads.made_creature_types``)."""
    made = made_creature_types(tree)
    if not made:
        return links
    return [
        replace(link, own_kind=True) if _sweeps_its_own_kind(link, made) else link
        for link in links
    ]


def _sweeps_its_own_kind(link: DeathLink, made: frozenset[str]) -> bool:
    # a list any one of which will do ("Subtype:Assassin|Mercenary") is the
    # card's own kind only where it makes every one of them
    kinds = [
        kind
        for token in link.narrowed
        if token.startswith(_SUBTYPE_NARROWING)
        for kind in token.removeprefix(_SUBTYPE_NARROWING).split("|")
    ]
    return (
        link.reach == "all"
        and link.creature
        and bool(kinds)
        and all(kind in made for kind in kinds)
    )


#: The narrowing token a creature type of a link's filter takes
#: (``DeathLink.narrowed``: ``Subtype:Goblin``).
_SUBTYPE_NARROWING = "Subtype:"


def _chained_to_placements(
    tree: ConceptTree, links: list[DeathLink]
) -> list[DeathLink]:
    """A link that takes only a creature with a counter the card puts on
    creatures itself is one chain with the placement ("you may put a -1/-1
    counter on target creature" and "{B}, Sacrifice this creature: Destroy
    target creature that has a -1/-1 counter on it" — Banewhip Punisher): it
    shares the placement's ability key, so the two are not added (Dan's
    decision, 2026-11-30; ``impact.own_counters`` bounds the consumer by the
    placements)."""
    keys: dict[str, str] = {}
    for placement in counter_placements(tree):
        keys.setdefault(placement.kind, placement.ability)
        keys.setdefault("", placement.ability)
    if not keys:
        return links
    out = []
    for link in links:
        kinds = [
            token.split(":")[3] if token.count(":") >= 3 else ""
            for token in link.narrowed
            if token.startswith(("Counters:GE:1", "Counters:GT:0"))
        ]
        key = next((keys[k] for k in kinds if k in keys), None)
        out.append(replace(link, ability=key, chained=link.ability) if key else link)
    return out


def _as_often_as_cast(static: TypedMirrorNode, keyword: str) -> dict[str, Any]:
    """How often a sacrifice comes that a keyword handed to the spells you cast asks
    (CR 702.153a): at each cast of the kind it names, the first of a turn alone where it
    says so, and of a casualty the counted share that pay (:attr:`DeathLink.taken`)."""
    spells = getattr(static, "affected", None)
    power = cast_with_keyword_amount(static) if keyword == "Casualty" else None
    # "the first ... spell you cast each turn": while you have cast none
    cast = getattr(static, "condition", None)
    qty = getattr(getattr(cast, "lhs", None), "qty", None)
    none_yet = fixed_count(getattr(cast, "rhs", None)) == 0
    first = tag_of(qty) == "SpellsCast" and none_yet
    return {
        "rate_event": how_often.casts_of(filter_core_types(spells), (), nth=int(first)),
        "taken": f"Sacrifice:Creature:{power}" if power else "",
    }


def _keyword_link(
    tree: ConceptTree,
    keyword: str,
    *,
    delivery: str | None = None,
    repeatable: bool | None = None,
    node: object = None,
    share: terms.Share | None = None,
) -> DeathLink:
    """The sacrifice a keyword's own rule makes (:data:`KEYWORD_SACRIFICES`):
    on the card as printed, or — with ``delivery`` and ``repeatable`` stated
    — as the card hands the keyword out (to a spell you cast, to a token it
    makes). Its record is the keyword's (``terms.KEYWORD_TERMS``), or, for a
    keyword of a token the card makes (``node``, the instruction that makes
    it), that instruction's: the record holds no keyword of a token."""
    rule, whose, how, again = KEYWORD_SACRIFICES[keyword]
    types, creature = (
        _keyword_types(tree, keyword) if whose == "yours" else (("Creature",), True)
    )
    return _death_link(
        tree,
        "sacrifice",
        rule=f"{rule} + 701.21a + 700.4",
        whose=whose,
        reach="one",
        role="cost" if how == "cost" else "effect",
        delivery=delivery or how,
        repeatable=again if repeatable is None else repeatable,
        verb=keyword,
        tokens_only=keyword in KEYWORD_TOKEN_SACRIFICES,
        types=types,
        creature=creature,
        **_record_facts(
            terms.keyword_site(tree, keyword)
            if node is None
            else terms.site(tree, node),
            {"via": legacy.VIA_KEYWORD, "route": "sacrifice", "node": node},
            share=share,
        ),
    )


#: What bargain lets you sacrifice (CR 702.166a: "an artifact, enchantment, or
#: token"), as a sacrifice filter's types: a token is a permanent of any type.
_BARGAIN_TYPES: tuple[str, ...] = ("Artifact", "Enchantment", "Permanent")


def _keyword_types(tree: ConceptTree, keyword: str) -> tuple[tuple[str, ...], bool]:
    """The permanent types a keyword's sacrifice names, and whether it can be
    a creature: the quality the printed keyword states, each subtype as its
    card type ("artifact offering" — Blast-Furnace Hellkite, CR 702.48a;
    "devour Food" — CR 702.82c, a Food is an artifact, CR 205.3g; "Goblin
    offering" a creature), bargain's artifact, enchantment or token (CR
    702.166a), and a creature where the keyword names no quality (exploit,
    casualty, emerge, devour)."""
    if keyword == "Bargain":
        return _BARGAIN_TYPES, True
    words = dict(tree.card_keyword_types).get(keyword, ())
    types: list[str] = []
    for word in words:
        kind = word if word in PERMANENT_TYPES else subtype_card_type(word)
        if kind is None and word.lower() in LAND_SUBTYPES:
            kind = "Land"
        if kind in PERMANENT_TYPES:
            types.append(kind)
    if not types:
        return ("Creature",), True
    named = tuple(dict.fromkeys(types))
    return named, bool({"Creature", "Permanent"} & set(named))


def _typed_as_a_node(row: KeywordSacrifice, links: list[DeathLink]) -> bool:
    """Whether phase already typed a keyword's sacrifice as a node of the card,
    read as that node: a casualty, bargain, emerge or offering cost phase
    writes as the spell's own ``Sacrifice`` cost (Make Disappear, Torch the
    Tower), a devour as a replacement's ``Sacrifice`` effect (Feasting
    Hobbit). One sacrifice, never two links. The node has to sacrifice what
    the keyword does: the card itself for a ``self`` row, so Jaxis, the
    Troublemaker's delayed sacrifice of the token it made is not its blitz."""
    role = "cost" if row.delivery == "cost" else "effect"
    ways = {"cost": ("spell", "on_resolution")}.get(row.delivery, (row.delivery,))
    return any(
        link.route == "sacrifice"
        and link.verb == "Sacrifice"
        and link.role == role
        and link.whose == row.whose
        and not link.tokens_only
        and link.delivery in ways
        for link in links
    )


def unit_death_waits(tree: ConceptTree, unit: AbilityUnit) -> list[DeathWait]:
    """The waits of one trigger of the card: a creature dying, or a sacrifice
    (``sacrificed`` / ``exploited``, which a sacrifice alone feeds). A sacrifice
    wait is kept whatever it watches ("Whenever you sacrifice a permanent"):
    its ``types`` say what that is. Empty for any other unit."""
    if unit.origin != "trigger":
        return []
    trig = unit.node
    event = unit.trigger_event or ""
    clauses = list_field(trig, "zone_change_clauses")
    # One clause of several can watch a death (Syr Konrad, the Grim).
    dying = [
        getattr(clause, "valid_card", None)
        for clause, move in zip(clauses, trigger_zone_changes(trig), strict=False)
        if move == _DIES
    ]
    if dying:
        valids, event = dying, "dies"
    elif (
        event == "dies"
        or (
            getattr(trig, "origin", None),
            getattr(trig, "destination", None),
        )
        == _DIES
    ):
        valids, event = [getattr(trig, "valid_card", None)], "dies"
    elif event in SACRIFICE_EVENTS:
        valids = [getattr(trig, "valid_card", None)]
    else:
        return []
    waits: list[DeathWait] = []
    for valid in valids:
        if (
            event != "sacrificed"
            and filter_can_name_creature(
                valid, self_is_creature=tree.is_type("Creature")
            )
            is False
        ):
            continue
        waits.append(
            DeathWait(
                tree.name,
                event,
                *_wait_scope(tree, valid, unit),
                subtypes=filter_subtypes(valid),
                tokens=_watches_tokens(valid),
                narrowed=_wait_narrowing(valid),
                by_self=event == "exploited"
                and tag_of(getattr(trig, "valid_source", None)) == "SelfRef",
            )
        )
    return waits


def unit_leave_waits(tree: ConceptTree, unit: AbilityUnit) -> list[DeathWait]:
    """The wait of a trigger on a permanent leaving the battlefield for any
    zone (CR 603.6c; phase's ``LeavesBattlefield``), as a wait whose event is
    ``leaves``: every leave link of a matching type feeds it, a blink and a
    bounce as much as a death. Empty for any other unit; a "dies" trigger is
    :func:`unit_death_waits`'."""
    if unit.origin != "trigger" or unit.trigger_event != "leaves":
        return []
    valid = getattr(unit.node, "valid_card", None)
    return [
        DeathWait(
            tree.name,
            "leaves",
            *_wait_scope(tree, valid, unit),
            subtypes=filter_subtypes(valid),
            tokens=_watches_tokens(valid),
            narrowed=_wait_narrowing(valid),
        )
    ]


def death_waits(tree: ConceptTree) -> list[DeathWait]:
    """Every trigger of the card that waits for a creature dying, or for a
    sacrifice (:func:`unit_death_waits`)."""
    return [wait for unit in tree.units for wait in unit_death_waits(tree, unit)]


#: The predicates of a watched filter the wait's other facts already carry:
#: ``another``, ``tokens``, the attached host (``_wait_scope``), and ownership
#: (a creature you control is, but for a stolen one, a creature you own).
_READ_WAIT_PREDICATES: frozenset[str] = frozenset(
    {"Another", "Token", "NonToken", "Owned", "EquippedBy", "EnchantedBy"}
)


def _wait_narrowing(valid: object) -> tuple[str, ...]:
    """What else a watched filter asks of the creature, as a link's narrowing
    tokens (:func:`_narrowing`), less what the wait's other facts carry
    (:data:`_READ_WAIT_PREDICATES`, its ``subtypes``): "another non-Spirit
    creature you control" — Requiem Angel: ``Non:Spirit``; "a black creature"
    — Savra, Queen of the Golgari: ``HasColor:Black``."""
    # The card's own arm ("Whenever Jackdaw Savior or another creature you
    # control with flying dies") is the wait's ``self``, and asks nothing of
    # the other creatures.
    arms = [arm for arm in or_arms(valid) if tag_of(arm) != "SelfRef"]
    named = set.intersection(*(set(_narrowing(arm)) for arm in arms)) if arms else set()
    return tuple(
        token
        for token in sorted(named)
        if token.partition(":")[0] not in {*_READ_WAIT_PREDICATES, "Subtype"}
    )


def _watches_tokens(valid: object) -> bool | None:
    """``True`` when every part of the watched filter names only tokens, ``False``
    when every part names only nontokens, else ``None`` (the card itself, the
    creature an Aura or Equipment is on, a filter that says neither)."""
    if tag_of(valid) not in ("Typed", "Or", "And"):
        return None
    parts = list_field(valid, "filters") if tag_of(valid) in ("Or", "And") else [valid]
    marks = {
        ("Token" in preds) - ("NonToken" in preds)
        for part in parts
        for preds in (set(filter_predicates(part)),)
    }
    if marks == {1}:
        return True
    return False if marks == {-1} else None


def _wait_scope(
    tree: ConceptTree, valid: object, unit: AbilityUnit
) -> tuple[str, bool, tuple[str, ...]]:
    """Whose creature a wait watches, whether it says "another", and the core
    types it names."""
    tag = tag_of(valid)
    if tag is None:
        return "any", False, ()
    if tag == "SelfRef":
        return "self", False, ()
    if tag == "AttachedTo":  # the creature this Aura or Equipment is on
        return host_side(tree, valid) or "any", False, ("Creature",)
    parts = list_field(valid, "filters") if tag in ("Or", "And") else [valid]
    whose: set[str] = set()
    another = False
    types: list[str] = []
    for part in parts:
        if not isinstance(part, TypedMirrorNode):
            continue
        if tag_of(part) == "SelfRef":
            whose.add("self")
            continue
        whose.add(_side(filter_controller(part, unit), "any"))
        another |= "Another" in filter_predicates(part)
        types += filter_core_types(part)
    wide = whose - {"self"}
    if "any" in wide or len(wide) > 1:
        return "any", another, tuple(dict.fromkeys(types))
    return (wide.pop() if wide else "self"), another, tuple(dict.fromkeys(types))


def _types_meet(link: DeathLink, wait: DeathWait) -> bool:
    """Whether the permanent a link moves can be one a wait watches: either
    names any permanent or none, they share a type, or the wait watches a
    creature and the link can name one ("sacrifice a permanent" can be a
    creature; a Treasure can't)."""
    if "Creature" in wait.types and link.creature:
        return True
    if not link.types or not wait.types:
        return True
    named = {*link.types, *wait.types}
    return "Permanent" in named or bool(set(link.types) & set(wait.types))


def feeds(link: DeathLink, wait: DeathWait) -> bool:
    """Can this link make the permanent that wait watches leave the
    battlefield the way it waits for? ``yours`` / ``theirs`` are read from one
    player's seat: the card with the link and the card with the wait are in the
    same deck. Right by itself, for any link and any wait: a "dies" wait wants a
    creature put into a graveyard (CR 700.4), so an exile feeds none (Swords to
    Plowshares and Blood Artist); a sacrifice wait wants a sacrifice of what it
    names (a Treasure feeds no "Whenever you sacrifice a creature"); an
    "exploits" wait of the card's own wants its own exploit (CR 702.110b)."""
    if wait.event in SACRIFICE_EVENTS and link.route != "sacrifice":
        # A sacrifice is its own act, its controller moving the permanent (CR
        # 701.21a); destruction comes only from a "destroy" effect or the
        # lethal-damage and deathtouch state-based actions (CR 701.8b).
        return False
    if link.route == RETYPE:
        return False  # the permanent stays on the battlefield
    if wait.by_self and not (link.verb == "Exploit" and link.card == wait.card):
        return False
    if wait.event in ("dies", "sacrificed", "exploited") and link.to != "graveyard":
        return False
    if wait.event in ("dies", "exploited") and not link.creature:
        return False  # "dies" is a creature's (CR 700.4); exploit's a creature
    if not _types_meet(link, wait):
        return False
    if link.tokens_only and (wait.tokens is False or wait.whose == "self"):
        # Only a token the card made dies: no nontoken creature, and never the
        # card with the wait (CR 111.1: a token is not a card).
        return False
    if wait.whose == "any":
        return True
    if wait.whose in ("self", "yours"):  # one of your own has to die
        return link.whose in ("yours", "either", "self") and (
            wait.whose == "yours" or link.whose != "self"
        )
    return link.whose in ("theirs", "either")


def card_death_links(
    card: dict, share: terms.Share | None = None
) -> tuple[DeathLink, ...]:
    """:func:`death_links` over every face's tree of ``card``, built for
    ``share`` (:func:`card_leave_links`): one build where the share changes
    no record of the card's (``terms.reads_by_share``), and with none, the
    record as written."""
    return _DEATH_LINKS[_card_share(card, share)](card)


def _death_links_at(card: dict, share: terms.Share | None) -> tuple[DeathLink, ...]:
    return tuple(
        link
        for tree in trees_for(dict(card))
        for link in death_links(tree, share=_tree_share(tree, share))
    )


def _tree_share(tree: ConceptTree, share: terms.Share | None) -> terms.Share | None:
    """The share a tree's links are built for: ``share`` where it changes how
    a record of the tree reads (``terms.reads_by_share``), else none (the one
    build every share reads)."""
    return share if share is not None and terms.reads_by_share(tree) else None


def _card_share(card: dict, share: terms.Share | None) -> terms.Share | None:
    """:func:`_tree_share` for a card: ``share`` where it changes how a
    record of one of the card's trees reads, else none, so a card the share
    changes nowhere reads its one build."""
    if share is None or not any(
        terms.reads_by_share(tree) for tree in trees_for(dict(card))
    ):
        return None
    return share


def _per_share_reads(
    namespace: str, read: Callable[..., tuple[DeathLink, ...]]
) -> dict[terms.Share | None, Callable[[dict], tuple[DeathLink, ...]]]:
    """One card read of ``read`` per share, each in its own write-back
    namespace (``namespace`` for none, ``namespace:<share>`` for a share), so
    one share's build is never served for another's."""
    return {
        share: card_read(f"{namespace}:{share}" if share else namespace)(
            functools.partial(read, share=share)
        )
        for share in (None, *get_args(terms.Share))
    }


_DEATH_LINKS = _per_share_reads("death_links", _death_links_at)


@card_read("death_waits")
def card_death_waits(card: dict) -> tuple[DeathWait, ...]:
    """:func:`death_waits` over every face's tree of ``card``."""
    return tuple(wait for tree in trees_for(dict(card)) for wait in death_waits(tree))


#: The exclusive outcomes a condition picks between that the numbers weigh
#: only where every arm the record gives holds a link of the number's family
#: or nothing the family reads (``impact.unread_arms``): an "instead" and an
#: "if you don't" (either/or outcomes' S8).
ARMS_READ_KINDS: frozenset[str] = frozenset({"instead", "if_not"})

#: The verbs the leave family reads (:data:`EFFECT_ROUTES`,
#: :data:`LEAVE_ROUTES`) or leaves unread (:data:`UNREAD_DEATH_EFFECTS`,
#: :data:`UNREAD_LEAVE_EFFECTS`): every verb but those that never make a
#: permanent leave the battlefield (:data:`NO_LEAVE_EFFECTS`).
LEAVE_READ_VERBS: frozenset[str] = (
    frozenset(EFFECT_ROUTES)
    | frozenset(LEAVE_ROUTES)
    | frozenset(UNREAD_DEATH_EFFECTS)
    | frozenset(UNREAD_LEAVE_EFFECTS)
) - NO_LEAVE_EFFECTS


@card_read("outcome_arm_verbs")
def outcome_arm_verbs(card: dict) -> dict[GroupKey, dict[str, frozenset[str]]]:
    """For each "instead" and "if you don't" (:data:`ARMS_READ_KINDS`) of
    ``card``'s abilities, by its group (``outcomes.Branch.group``, the
    record's key), each arm the record gives and the verbs (phase's effect
    tags) of the instructions in it: what an arm holds whether or not a link
    of any family was built from it (Arrow Storm's "instead Arrow Storm deals
    5 damage to that permanent or player and the damage can't be prevented",
    which phase types as a ``ChooseOneOf`` of a ``DealDamage`` and an
    ``AddRestriction``, no leave link built from it). Read off the record's
    outcomes (``legacy.branches``), the one conversion every family's
    ``branch`` takes."""
    out: dict[GroupKey, dict[str, set[str]]] = {}
    for tree in trees_for(dict(card)):
        for unit in tree.units:
            for _cnode, node in instructions(unit.effects):
                site = terms.site(tree, node)
                if site is None:
                    continue
                for one in legacy.branches(site):
                    if one.kind in ARMS_READ_KINDS and one.group is not None:
                        arms = out.setdefault(one.group, {})
                        arms.setdefault(one.arm, set()).add(tag_of(node) or "")
    return {
        group: {arm: frozenset(verbs) for arm, verbs in arms.items()}
        for group, arms in out.items()
    }


#: A clause phase left unparsed: it may hold any family's verb, so every
#: family's arm read counts it as one it reads (:func:`arms_read`).
UNPARSED = "Unimplemented"


def arms_read(card: dict, verbs: frozenset[str]) -> dict[GroupKey, dict[str, bool]]:
    """For each "instead" and "if you don't" of ``card`` (its group), each arm
    the record gives (:func:`outcome_arm_verbs`) and whether it holds an
    instruction a family reads: one of its ``verbs``, or a clause phase left
    unparsed (:data:`UNPARSED`), which may be one. Each family's read of
    ``impact.unread_arms``, which holds a group where such an arm has no
    counted link (:func:`leave_arms_read`, ``mana.mana_arms_read``,
    ``bodies.body_arms_read``). The first arm of an "if you don't" that brings a card
    is the card number's, whose share the other arm is less (``gates.missed``)."""
    from mtg_utils._analysis.links.gates import drawn_first

    read = verbs | {UNPARSED}
    found = outcome_arm_verbs(card)
    drawn = drawn_first(card) if found else frozenset()
    return {
        group: {
            arm: bool(held & read) and not (arm == "rest" and group in drawn)
            for arm, held in arms.items()
        }
        for group, arms in found.items()
    }


def leave_arms_read(card: dict) -> dict[GroupKey, dict[str, bool]]:
    """:func:`arms_read` for the leave family (:data:`LEAVE_READ_VERBS`): an
    arm that holds only verbs that never make a permanent leave (Divine
    Smite's "phases out") is rightly worth nothing to the removal number
    (``impact.unread_arms``)."""
    return arms_read(card, LEAVE_READ_VERBS)


def leave_links(
    tree: ConceptTree, share: terms.Share | None = None
) -> tuple[DeathLink, ...]:
    """Every way the card's own text can make a permanent leave the battlefield:
    the death links, and every destroy, sacrifice, exile, return to hand and
    tuck of a permanent of any type. Each says what the permanent has to be
    (``types``, ``creature``), where it goes (``to``) and whether it comes back
    (``back``). Walked once a tree (``reads.memo_on``): the card read, the
    lanes that are views over the links and the ledger share it.

    Built for ``share``, the player the links are counted for (the table
    step's B1): each record's decider who may be the controller and is the
    instruction's own player reads as that player (``terms.resolved``), so
    ``certain``, ``conditional`` and the count-once words a link carries are
    the share's. A tree whose records the share changes nowhere
    (``terms.reads_by_share``) is built once, the build with no share; with
    none, the record as written (the lanes' and the removal labels' build;
    the removal and wipe rows read another player's). Each share's build is
    memoized under its own key."""
    built = _tree_share(tree, share)
    if built is not None:
        return memo_on(
            tree,
            f"_xw_leave_links:{built}",
            lambda t: tuple(death_links(t, leaves=True, share=built)),
        )
    return memo_on(
        tree, "_xw_leave_links", lambda t: tuple(death_links(t, leaves=True))
    )


def waits_on_an_unpaid_cost(card: dict, link: DeathLink) -> bool:
    """The card returns itself only while it has no counters, and the counters it
    comes with are a paid cost's ("if it was kicked, it enters with a counter";
    CR 702.33a): the paid cast never returns, and how often the cost is paid is
    not on the line, so no number sizes the return (G585)."""
    if (
        link.whose != "self"
        or link.condition != "HasCounters"
        or ("counter_cap", 0) not in link.condition_reads
    ):
        return False
    # a way to cast it has the kicker's condition settled: ask the printed card
    printed = dict(card)
    printed["oracle_id"] = split_id(str(card.get("oracle_id") or ""))[0]
    return any(
        tree.name == link.card
        and any(
            tag_of(getattr(unit.node, "condition", None))
            in ("CastViaKicker", "AdditionalCostPaid")
            and any(
                tag_of(c.node) == "PutCounter"
                and tag_of(getattr(c.node, "target", None)) == "SelfRef"
                for c in unit.effects
            )
            for unit in tree.iter_units("replacement")
        )
        for tree in trees_for(printed)
    )


def already_left(link: DeathLink) -> bool:
    """Whether a line takes the card itself after the event it waits on has: "when this
    creature dies, you may exile it" moves the CARD from the graveyard (CR 700.4,
    400.7): no creature leaves the battlefield by it."""
    return link.own_death and link.whose == "self"


def lowers_itself_by_choice(link: DeathLink) -> bool:
    """Whether the link is an activated change that lowers the card's OWN toughness
    ("{1}: this creature gets +1/-1 until end of turn"): its controller decides each
    activation (CR 602.2) and stops short of the last one (CR 704.5f). A counter another
    player may put on it (Oft-Nabbed Goat) is no such change."""
    return (
        link.route == "shrink"
        and link.verb == "Pump"
        and link.whose == "self"
        and link.role == "effect"
        and link.delivery == "activated"
    )


def counts_nothing_known(link: DeathLink) -> bool:
    """Whether how much, or how many, it does is a count no file holds and which is
    often none: a kind devoured, or what you did this turn."""
    return link.targets_deeds or sized_by_a_kind_devoured(link)


def sized_by_a_kind_devoured(link: DeathLink) -> bool:
    """Whether its damage counts the creatures of one kind the card devoured ("twice the
    number of Goblins it devoured"): often none, and no count of any other size."""
    return link.amount_at is not None and link.amount_at[0] == DEVOURED_KIND


def card_leave_links(
    card: dict, share: terms.Share | None = None
) -> tuple[DeathLink, ...]:
    """:func:`leave_links` over every face's tree of ``card``, built for
    ``share`` (one build where the share changes no record of the card's;
    with none, the record as written). Each share's build is a card read of
    its own (write-back namespaces ``leave_links``, ``leave_links:you``,
    ``leave_links:another``)."""
    links = _LEAVE_LINKS[_card_share(card, share)](card)
    own = set(str(card.get("mana_cost") or ""))
    if not any(own & set(link.other_colours) for link in links):
        return links
    return tuple(
        replace(
            link, other_colours=tuple(c for c in link.other_colours if c not in own)
        )
        for link in links
    )


def _leaves_nothing(link: DeathLink, tree: ConceptTree) -> bool:
    """Whether an instruction that names the card itself (``SelfRef``) takes no
    permanent off the battlefield:

    * an ability that works from the graveyard finds the card there ("Activate only if
      this card is in your graveyard: ... put this card on top of your library");
    * a replacement's own object is what the replaced event moves (CR 614.1a): another
      card ("If a creature an opponent controls would die, exile it instead"), the card
      as it enters, whose -1/-1 counters are on it from its first moment (CR 614.12:
      "enters with two -1/-1 counters on it") and size its body, or the card as it dies:
      the death never happens (CR 614.6: "If this creature would die, exile it
      instead"), and the one departure is what ended it."""
    if link.whose != "self" or link.role != "effect":
        return False
    if link.graveyard:
        return True
    if link.delivery != "replacement" or link.unit_index >= len(tree.units):
        return False
    root = tree.units[link.unit_index].node
    return (
        link.route == "shrink"
        or tag_of(getattr(root, "valid_card", None) or None) != "SelfRef"
        or getattr(root, "destination_zone", None) == "Graveyard"
    ) and replacement_event_tag(root) == "Moved"


def _back_only_again(card: dict) -> bool:
    """Whether the card turns over only as its second cast finds it, and is read as
    its first cast does."""
    oid, way = split_id(str(card.get("oracle_id") or ""))
    return way != FROM_THE_YARD and any(
        map(turns_from_the_yard, phase_records_for(oid))
    )


def _leave_links_at(card: dict, share: terms.Share | None) -> tuple[DeathLink, ...]:
    """:func:`card_leave_links` for one share. A repeatable link of the back
    face of a transforming card (CR 712.2: such a card turns over to its
    other face by its own abilities) counts once, as the front's transform
    does (``card_blockers``): Vance's Blasting Cannons turns into Spitfire
    Bastion, a land, on a third spell in a turn."""
    front = str(card.get("name") or "").split(" // ")[0]
    back_faces = card.get("layout") in _TRANSFORMING_LAYOUTS
    trees = trees_for(dict(card))
    # two faces of its own: a token the card makes has a tree of its own
    # among ``trees`` (Lithobraking's Lander) and is no face of the card
    faces = len(phase_face_names(str(card.get("oracle_id") or ""))) > 1
    out = []
    for tree in trees:
        # a modal spell: phase's card-root modes (CR 700.2), not a rider
        modal = bool(tree.card_modal_mode_descriptions)
        back = back_faces and tree.name != front
        links = tuple(
            lk for lk in leave_links(tree, share) if not _leaves_nothing(lk, tree)
        )
        if back and _back_only_again(card):
            # the back face is in play after the second cast alone: its own end is
            # that cast's
            links = tuple(lk for lk in links if lk.whose != "self")
        every = modal and sum(
            1 for lk in links if lk.reach == "all" and lk.creature
        ) >= len(tree.card_modal_mode_descriptions)
        x_cost = "{X}" in str(card.get("mana_cost") or "")
        for read in links:
            link = read
            if back and link.repeatable:
                link = _with_unpriced(link, ("it transforms",))
            if back:
                # reached only when the card transforms: no moment its
                # controller picks from the hand (a Saga chapter I there is
                # no cast)
                link = returned_front_face_up(
                    replace(link, back_face=True, own_moment=False)
                )
            if modal or faces:
                link = replace(link, modal=modal, faces=faces, every_mode_sweeps=every)
            if _an_unpaid_x(card, link):
                link = replace(link, amount_at=None)
            if x_cost and any(t.endswith(":paid") for t in link.narrowed):
                # a bound paid as it resolves from what the X cast bought
                # ("You get X {E}, then you may pay any amount of {E}" — Wrath
                # of the Skies): the X paid in mana (``impact.with_x``)
                link = replace(
                    link,
                    narrowed=tuple(
                        t[: -len("paid")] + "X" if t.endswith(":paid") else t
                        for t in link.narrowed
                    ),
                )
            out.append(link)
    return _bought_with_a_token(out)


def _an_unpaid_x(card: dict, link: DeathLink) -> bool:
    """Whether a spell's damage is an X its own face asks no mana for."""
    from mtg_utils._analysis.links import how_many
    from mtg_utils._analysis.links.token_counts import face_x

    by_x = link.amount_at is not None and link.amount_at[0].endswith(how_many.PAID_X)
    return by_x and link.delivery == "spell" and not face_x(card, link.card)[0]


def asks_a_token(link: DeathLink) -> bool:
    """Whether an effect asks YOU to sacrifice one token."""
    return (
        link.role == "effect"
        and link.verb == "Sacrifice"
        and link.reach == "one"
        and link.narrowed == ("Token",)
    )


def _bought_with_a_token(links: list[DeathLink]) -> tuple[DeathLink, ...]:
    """``links``, each "when you do" / "if you do" beside a token its ability asks for
    marked with it (:attr:`DeathLink.bought_with`)."""
    from mtg_utils._analysis.links.boosts import PAID_THEN

    prices = {
        lk.ability: lk.types for lk in links if lk.whose == "yours" and asks_a_token(lk)
    }
    return tuple(
        replace(lk, bought_with=prices[lk.ability])
        if lk.ability in prices and lk.condition in PAID_THEN
        else lk
        for lk in links
    )


_LEAVE_LINKS = _per_share_reads("leave_links", _leave_links_at)


class CounterPlacement(NamedTuple):
    """A counter the card's own text puts on a creature ("{T}: Put a bounty
    counter on target nonblack creature" — Bounty Hunter): what a link that
    waits on "a creature with a bounty counter on it" can take (``impact``,
    Dan's decision, 2026-11-30). ``whose`` is the creature's side
    (``yours`` / ``theirs`` / ``either``), ``reach`` ``all`` for every
    creature its filter names (``PutCounterAll``), else ``one``; the rest are
    how often the ability goes off, as a link's (``impact.times``)."""

    kind: str
    whose: str
    reach: str
    targets: int
    delivery: str
    repeatable: bool
    mana: int | None
    loyalty: int | None
    loyalty_wait: int | None
    x: int
    step: str
    turns: str
    landfall: bool
    #: Activated from the hand before the card is cast ("{B}, Reveal this
    #: card from your hand: Put a prey counter on target creature" —
    #: Tetzimoc, Primal Death).
    from_hand: bool
    #: The ability it comes from (:func:`ability_key`).
    ability: str = ""


def counter_placements(tree: ConceptTree) -> tuple[CounterPlacement, ...]:
    """Every counter the card's own abilities put on a creature
    (:class:`CounterPlacement`): a ``PutCounter`` on a target or chosen
    creature, a ``PutCounterAll`` on every creature its filter names. A
    placement the conservative rule cannot price counts once."""
    out: list[CounterPlacement] = []
    held = card_blockers(tree)
    for index, unit in enumerate(tree.units):
        delivery = unit_delivery(unit, tree)
        activated = delivery == "activated"
        paid = ability_cost(tree, unit) if activated else AbilityCost()
        event = event_facts(tree, unit)
        repeatable = (
            unit_repeats(unit, tree, attacks_again=True)
            and not ability_blockers(tree, unit)
            and not held
        )
        for _cnode, node in instructions(unit.effects):
            tag = tag_of(node)
            if tag not in ("PutCounter", "PutCounterAll"):
                continue
            kind = getattr(node, "counter_type", None)
            target = getattr(node, "target", None)
            chooser = node
            if tag_of(target) in _IT:
                # "tap target creature and put a stun counter on it" (Floodpits
                # Drowner): the counter goes on what the ability targeted
                target = root_target_filter(unit)
                chooser = next(
                    (
                        other
                        for _c, other in instructions(unit.effects)
                        if getattr(other, "target", None) is target
                    ),
                    node,
                )
            if not isinstance(kind, str) or tag_of(target) not in ("Typed", "Or"):
                continue
            if not filter_can_name_creature(target, self_is_creature=False):
                continue
            if any(t.startswith("Counters:") for t in _narrowing(target)):
                # a counter on creatures that already have one ("put a -1/-1
                # counter on each creature with a -1/-1 counter on it" —
                # Lockjaw Snapper) marks none that were not marked
                continue
            out.append(
                CounterPlacement(
                    kind=kind,
                    whose=_side(filter_controller(target, unit), "either"),
                    reach="all" if tag == "PutCounterAll" else "one",
                    targets=effect_target_count(unit.node, chooser),
                    delivery=delivery,
                    repeatable=repeatable,
                    mana=ability_mana(getattr(unit.node, "cost", None))
                    if activated
                    else None,
                    loyalty=paid.loyalty,
                    loyalty_wait=paid.loyalty_wait,
                    x=paid.x,
                    step=str(event.get("step", "")),
                    turns=str(event.get("turns", "")),
                    landfall=bool(event.get("landfall", False)),
                    from_hand=getattr(unit.node, "activation_zone", None) == "Hand",
                    ability=ability_key(tree, index, unit),
                )
            )
    return tuple(out)


def card_counter_placements(card: dict) -> tuple[CounterPlacement, ...]:
    """:func:`counter_placements` over every face's tree of ``card``."""
    return tuple(
        placement
        for tree in trees_for(dict(card))
        for placement in counter_placements(tree)
    )


#: The layouts whose second face is reached only by turning the card over.
_TRANSFORMING_LAYOUTS: frozenset[str] = frozenset({"transform", "flip", "meld"})


def returned_front_face_up(link: DeathLink) -> DeathLink:
    """A link of a transforming card's back face as the card reads it: the
    card's own back face put back with no "transformed" enters front face up
    (CR 712.11: "A double-faced card put onto the battlefield from a zone other
    than the stack enters the battlefield with its front face up by default"),
    so it returns as another face (``transformed`` turned over: The Argent
    Etchings' "Exile this Saga, then return it to the battlefield (front face
    up)")."""
    if link.whose == "self" and link.returns:
        return replace(link, transformed=not link.transformed)
    return link


def is_back_face(tree: ConceptTree) -> bool:
    """Whether ``tree`` is the face of a transforming card (CR 712.2; a flip
    card's flipped half, which "retains no memory of its status" once it
    leaves, CR 710.4) reached
    only by turning it over, read off the face's own phase record: a face past
    the first (``face_index``) of a card whose ``layout`` is one of
    :data:`_TRANSFORMING_LAYOUTS`. The per-tree reading of
    :func:`card_leave_links`' back face, for a reader that holds a tree and not
    the card (a signal lane: ``labels.blink_key_view_links``)."""
    name = tree.name.strip().casefold()
    return any(
        rec.get("layout") in _TRANSFORMING_LAYOUTS
        and rec.get("face_index") not in (None, 0)
        and str(rec.get("name") or "").strip().casefold() == name
        for rec in phase_records_for(tree.oracle_id)
    )
