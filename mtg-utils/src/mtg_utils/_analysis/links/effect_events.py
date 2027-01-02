"""THE GENERIC EVENTS: the effects of a card's text no family reads, one link an
effect, as facts (ADR-0070's amendment "the quick pass: the generic events family";
the owner's decision 82).

An effect of an ability or a spell whose kind the pinned table ``data/
effect_events.json`` takes IN (an extra turn, an extra combat, a spell copied, an
emblem, a goad, a vote, an untap of another permanent, a proliferate, counters
moved, a target changed, control exchanged, a fight-like group damage, a turn's
restriction ...) is one :class:`EffectEventLink`: which effect (phase's tag, the
coverage classes' E group name), whose (the player the shared reads say it
reaches), how many a use (the typed count), how it is delivered and what gates it.
The table's ``out`` block names, with a why a row, the kinds never read here: a
body made (the bodies batch's), fuel for the card's own ability (decision 84,
G263), a kind on the owner's no-value list, a kind another family's batch reads,
a wrapper that is no event of its own. A static or a replacement is never read
(decision 82: "a static no family reads", ``ability_classes``).

A UNIT NO OTHER FAMILY READS IS READ ONLY WHOLE (:attr:`EffectEventLink.whole`):
EVERY effect it types is an IN kind or a wrapper (the module's :data:`WRAPPERS`, a
move of the card itself: a spell's own "exile it", as Part the Waterveil's); one
typing anything else keeps its class (the risk the house must not run is an ability
called covered whose effect is unread, G281.3). BESIDE an effect another family
counts, an IN effect nobody answers for (``answers.unanswered``) is read by itself
(:attr:`EffectEventLink.alongside`; the amendment "events beside a counted effect"). A
permanent's line phase types as a spell's effect ("Combat damage can't be prevented",
Questing Beast) is a static by the rules (CR 604.1): no link. Which of these links a
number counts is the registry's (``families.effect_event_links``), never this walk's.

Facts only; no clause text (``test_links_read_the_tree_guard``). The use facts are
``boosts.BoostLink``'s, by name, filled by ``boosts._with_use_facts`` as the tap and
mill links carry them, so ``life_impact.uses`` reads the link as it is.
"""

from __future__ import annotations

import dataclasses
import functools
import json
from dataclasses import dataclass, replace
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import boosts, having, terms
from mtg_utils._analysis.links.bodies import copies_what_it_makes
from mtg_utils._analysis.links.boosts import (
    BoostLink,
    _condition,
    _condition_reads,
    _record_facts,
    _unit_asks,
    _with_use_facts,
    in_delayed_trigger,
    later_event_row,
)
from mtg_utils._analysis.links.choices import Option, as_often, on_the_stack, option_of
from mtg_utils._analysis.links.deaths import (
    _narrowing,
    _population_before,
    ability_key,
    ability_mana,
    energy_asked,
    energy_given,
    given_up,
)
from mtg_utils._analysis.links.draws import (
    _window,
    plotted_from_hand,
    repeated_amount,
    second_of,
    take_arms,
)
from mtg_utils._analysis.links.holds import CARD_WORDS
from mtg_utils._analysis.links.how_often import Event, placed_row
from mtg_utils._analysis.links.life import _TURNED_LAYOUTS, _unit_way
from mtg_utils._analysis.links.outcomes import Branch
from mtg_utils._analysis.links.supplies import Uses
from mtg_utils._analysis.links.taps import _decided, _may_pay, _stated_condition
from mtg_utils._card_ir.crosswalk.reads import (
    CHOSEN_PLAYER_SCOPE,
    FLIP_OUTCOME_FIELDS,
    ability_cost,
    chosen_x_sign,
    damage_from_toughness,
    earlier_clause,
    effect_actor_scope,
    effect_child_items,
    effect_may_take_fewer,
    effect_player_reach,
    effect_target_count,
    effect_targets_object,
    effect_wrapper_field,
    filter_can_name_creature,
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    flip_count,
    iter_static_defs,
    iter_typed_nodes,
    list_field,
    memo_on,
    ref_qty_tag,
    restriction_player_reach,
    search_filter_land_facts,
    settap_state,
    stack_object_kinds,
    static_mode_tag,
    tag_of,
    trigger_def_event,
    triggering_player_side,
    unit_copied_ability_kind,
    unpreventable,
    watched_activation,
)
from mtg_utils._card_ir.dropped_conditions import dropped_condition_units
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from mtg_utils._analysis.links.gates import Gate
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

# ── the table ─────────────────────────────────────────────────────────────────────


@functools.cache
def table() -> Mapping[str, Any]:
    """The pinned table (``data/effect_events.json``): ``in`` and ``out``, each kind
    with its why."""
    path = files("mtg_utils").joinpath("data/effect_events.json")
    return json.loads(path.read_text(encoding="utf-8"))


#: An untap of another permanent (``SetTapState`` ``Untap``, CR 701.26b), the
#: table's name for it; an untap of the card itself is not read here (G306: the
#: self untaps are their own slice).
UNTAP = "Untap"
#: phase's wrappers around an effect, no event of their own: the glue tags, a
#: delayed trigger (its own effects are read), an optional payment inside an effect
#: ("you may pay {1}. If you do, ..."): what it buys is read at the board's one
#: condition value where the "if you do" is read as a condition, like every other
#: "you may" (:attr:`EffectEventLink.pays`: HIGH by the payment), and the mana the
#: payments ask is charged (:attr:`EffectEventLink.asked`).
PAID = "PayCost"
WRAPPERS: frozenset[str] = frozenset(
    {"TargetOnly", "Shuffle", "", "CreateDelayedTrigger", PAID}
)
#: The tag of an effect that hands out a static (its mode names the kind).
GENERIC = "GenericEffect"
#: How many a use: a printed number (1 where none is typed), a group read as one,
#: X, a counted number.
FIXED = "fixed"
GROUP = "group"
X_AMOUNT = "x"
COUNTED = "counted"
#: "Copy it for each time you paid its replicate cost" (CR 702.56a): once is read.
EACH_PAYMENT = "each payment"
_X_PAID = "CostXPaid"
_SELF = "SelfRef"
_ITSELF = frozenset({"SelfRef", "OriginalSource"})
_REMOVING = frozenset({"DealDamage", "DamageAll", "Destroy", "DestroyAll"})
_ALL = "All"
_ONE_SHOT_TYPES = frozenset({"Instant", "Sorcery"})
_ATTACHED_TYPES = frozenset({"Aura", "Equipment"})
#: ``effect_player_reach``'s answers that reach every opponent.
_EVERY_OPPONENT = frozenset({"opponents", "per_opponent"})
_OPPONENTS = "opponents"
_TRIGGERING = "TriggeringPlayer"
#: The kinds whose own doubling or multiplying of the card ITSELF's counters is no
#: event (fuel for its own ability: decision 84, G263): named ``<tag>/self``.
_OWN_COUNTERS = frozenset({"MultiplyCounter", "Double"})
#: ``AddRestriction``'s reach (``reads.restriction_player_reach``) -> (side, one
#: player).
_RESTRICTION_SIDE: dict[str, tuple[str, bool]] = {
    "opponents": ("theirs", False),
    "target": ("target_player", True),
    "each": ("each", False),
    "you": ("yours", False),
}


@dataclass(frozen=True)
class EffectEventLink:
    """One effect of a card's text that no family reads, counted as an event.
    Facts, never a verdict."""

    card: str
    #: The effect's name: phase's tag (``GenericEffect/<its static's mode>`` for a
    #: handed-out static, :data:`UNTAP` for an untap), the coverage classes' E
    #: group name without its ``effect:``.
    verb: str
    #: Whom the line binds where the verb says it wrong (``learned_lines.json``'
    #: ``<verb>/<variant>``), else ``""``.
    variant: str = ""
    #: Whose: ``yours`` (no player reach: the controller's own effect, on an object
    #: or on itself), ``theirs`` (each opponent, a per-opponent loop, or the
    #: opponent a trigger names: ``reads.effect_player_reach`` /
    #: ``reads.effect_actor_scope``), ``each`` (each player), ``target_player``
    #: (a player its controller picks), ``""`` (a player the reads cannot place).
    side: str = ""
    #: The opponents' part reaches one player, not every opponent.
    one_player: bool = False
    #: Every effect its unit types is an IN kind or a wrapper (decision 82).
    whole: bool = True
    #: A handed-out rule the kind's name says wrong (the table's ``beside_out``: an
    #: extra land play, a creature kept from attacking): never read beside.
    misnamed: bool = False
    #: Read beside an effect of its unit another family counts (set by the registry,
    #: ``families.effect_event_links``): it never makes the unit counted by itself.
    alongside: bool = False
    #: How many a use (``reads.fixed_count`` of the effect's ``count``, the
    #: targets of an untap by ``reads.effect_target_count``; 1 where none is
    #: typed), ``None`` for X or a counted number.
    count: int | None = 1
    #: Its player may take fewer targets than ``count`` ("up to three", "one or two").
    fewer: bool = False
    #: An untap of target creatures: of no more than an attack has tapped.
    of_creatures: bool = False
    #: :data:`FIXED`, :data:`GROUP`, :data:`X_AMOUNT` or :data:`COUNTED`.
    how_many: str = FIXED
    #: Of an untap of every creature of a group (:func:`_group_untapped`): what else
    #: its creatures must be (``deaths._narrowing``; none: any creature), ``None`` for
    #: any other effect and for a group of lands; ``chosen``: on a turn its player
    #: picks or in an attack, not at a step or an event of its own.
    group: tuple[str, ...] | None = None
    chosen: bool = False
    #: The effect's ability states a condition (``taps._stated_condition``).
    conditional: bool = False
    #: The unit asks an optional payment for it (:data:`PAID`).
    pays: bool = False
    #: It waits for your next instant or sorcery that turn (a delayed trigger's copy,
    #: CR 603.7a), or for a target the board does not always hold (:func:`_picky`).
    waits: bool = False
    #: ... or for an ability you activate that turn: the ladder's row of it.
    awaits: str = ""
    picky: bool = False
    #: The key (``having.chance``) of the creature of yours such a target must be, where
    #: that is all it asks (Escape Tunnel's "power 2 or less"): a counted chance.
    picks: str = ""
    #: How long a card it names may be cast, its price to be paid, where that outlasts
    #: the ability (``draws._window``: "for as long as you control Hama, you may cast
    #: the exiled card"): a permission, no cast yet. ``""`` for a cast made at once.
    permitted: str = ""
    #: The mana those payments ask (``deaths.ability_mana``).
    asked: int = 0
    #: That condition's signature and typed reads (``boosts._condition``,
    #: ``boosts._condition_reads``): what ``quick_pass.admits`` reads.
    condition: str = ""
    condition_reads: tuple[tuple[str, int], ...] = ()
    #: What it asks you to have, where a file counts it (``boosts._unit_asks``).
    asks: tuple[str, int, bool] | None = None
    #: The kind that enters where the condition is the second time this ability has
    #: resolved this turn (``draws.DrawLink.second_of``).
    second_of: str = ""
    #: The ability unit (``<tree name>|<index>``) and its ability key.
    unit: str = ""
    ability: str = ""
    #: On a face the card reaches only by transforming.
    back_face: bool = False
    #: spell | activated | loyalty | triggered:<event> | static (``life._unit_way``).
    delivery: str = ""
    repeatable: bool = False
    mana_in: int = 0
    # ── the removal number's names the shared machinery reads ──────────────────
    on_host: bool = False
    reach: str = "one"
    via: str = ""
    counted_amount: bool = False
    #: A use's amount in the life family's name: one instruction a use (the events
    #: a use are :attr:`count`).
    amount: int | None = 1
    # ── the use facts (``boosts.BoostLink``'s, by name; ``boosts._with_use_facts``)
    route: str = "events"
    amount_kind: str = "fixed"
    board_count: str = ""
    rated_by: str = ""
    surface: str = ""
    whose: str = ""
    per_player: bool = False
    own_condition: bool = False
    cast_elsewhere: bool = False
    optional: bool = False
    opponent_decides: bool = False
    branch: tuple[Branch, ...] = ()
    #: Which printed instruction of its ability it was read from (``terms.place_of``):
    #: two links of one ability with two instructions both happen in the one use (CR
    #: 608.2c), two of one instruction are two readings of it ("any target"). No fact
    #: two links are compared by.
    instruction: str = dataclasses.field(default="", compare=False)
    #: The instruction that names the object it acts on (``terms.acts_on``): its own, or
    #: an earlier one's ("that creature"), so two instructions on one creature are known
    #: from two on two.
    acts_on: str = dataclasses.field(default="", compare=False)
    tap: bool = False
    spends_itself: bool = False
    from_hand: bool = False
    mode: int | None = None
    cast: bool = False
    unpriced: tuple[str, ...] = ()
    step: str = ""
    turns: str = ""
    #: The row that counts what its trigger waits for where that is the second, or a
    #: later one, of its kind in a turn (``boosts.later_event_row``).
    later_event: str = ""
    #: That event is any player's ("whenever a player casts their second spell").
    anyones_event: bool = False
    # ── the unit's own facts (``boosts._unit_facts``, set by name by the shared walk)
    sorcery_speed: bool = False
    once_a_turn: bool = False
    other_cost: bool = False
    loyalty_ability: bool = False
    gates: tuple[str, ...] = ()
    watch_narrowed: tuple[str, ...] = ()
    watch_subtype: bool = False
    combat: str = ""
    watched: tuple[str, ...] = ()
    hosted: int | None = None
    landfall: bool = False
    rate_event: str | Event = ""
    use_kind: str = ""
    sick: bool = False
    animation: tuple[int, str] | None = None
    own_death: bool = False
    own_moment: bool = False
    graveyard: bool = False
    loyalty: int | None = None
    loyalty_wait: int | None = 0
    #: phase dropped the condition of its ability (``_card_ir.dropped_conditions``).
    dropped_condition: bool = False
    #: The option of a choice it is (``choices.Option``: a mode, CR 700.2a; one of a
    #: walker's loyalty abilities, CR 606.3), ``None`` for a part that happens
    #: whatever is chosen: a mark, which no number reads.
    option: Option | None = None
    x: int = 0
    attacked: bool = False
    sacrifices: int = 0
    spends: tuple[tuple[str, int], ...] = ()
    counter_uses: Uses | None = None
    untapped_by: str = ""
    needs_copy: bool = False
    random_modes: int = 0
    chapter: int = 0
    #: "... unless you pay {E}", at each step of your turn: how many of its first
    #: firings the energy the card itself gives as it enters pays (CR 107.14), so that
    #: nothing happens; ``None`` where the line states no such price.
    paid_first: int | None = None
    #: The count of the cards of a kind in your graveyard its one target is picked from
    #: (``having.GRAVEYARD``), ``""`` for a kind narrowed or no file counts.
    picked_from: str = ""
    #: What the card it makes castable has to be, where that is a card exiled from your
    #: own hand (``draws.take_arms``: "a nonland card with mana value 3 or less"): the
    #: number asks how often the hand holds one.
    takes: tuple[tuple[str, ...], ...] = ()
    #: The mana its card's own arrival asks beside the cast (``gates.beside``: set by
    #: the number).
    beside_cast: tuple[Gate, ...] = ()
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None
    #: The instruction whose victims' controllers do this, each once ("destroy target
    #: land. Its controller may search their library", "for each land destroyed this
    #: way"): its place (``terms.place_of``), ``""`` for any other effect.
    done_to: str = dataclasses.field(default="", compare=False)


#: The instructions that put or remove counters, and the counters read only where the
#: card puts them on ITSELF by an effect (a stun counter, CR 122.1d; a loyalty
#: counter, CR 122.1e) or only on ANOTHER permanent (a shield counter, CR 122.1c: the
#: card's own is the protection family's).
COUNTER_TAGS = frozenset({"PutCounter", "RemoveCounter"})
_ON_ITSELF = frozenset({"stun", "loyalty"})
_ON_ANOTHER = "shield"
#: A lore counter put on a Saga of yours (CR 715.2b), charge counters put on a
#: Spacecraft or Planet of yours (its station's own, CR 702.184a).
_ON_YOURS = frozenset({"lore", "charge"})
#: "Put a loyalty counter on each planeswalker you control": each is one more use.
LOYALTY = "PutCounter/loyalty"
_WALKER = "Type:Planeswalker"
#: "Remove a lore counter from target Saga you control": its last chapter comes again.
SAGA_BACK = "RemoveCounter/lore"
#: "If an opponent protects it, remove a defense counter from it. Otherwise, put a
#: defense counter on it": one use is one counter on a battle, which way its protector
#: says (CR 310.4; at 0 a Siege is defeated, CR 310.7).
DEFENSE = "RemoveCounter/defense"
#: "Return target Spirit you control to its owner's hand": a permanent only you can
#: have, taken back to be saved or cast again (the Auras on it with it).
TAKEN_BACK = "Bounce/yours"
#: "Target Mount you control becomes saddled", "target Vehicle you control becomes an
#: artifact creature until end of turn": one turn's use of it that taps no crew (CR
#: 702.171b, 702.122a).
CREWLESS = "BecomeSaddled/another"
#: "Until end of turn, if you would put +1/+1 counters on a creature you control, put
#: that many plus one": one counter more, in a turn that puts any.
MORE_COUNTERS = "AddTargetReplacement/AddCounter"
#: The names a unit's instructions share for ONE event: the first says it.
_ONE_EVENT = frozenset({DEFENSE, TAKEN_BACK})


def _takes_back(unit: AbilityUnit, node: object) -> bool:
    """Whether a spell or an ability you activate returns to hand what only you can
    have, or the Auras on the one just taken, or a trigger does so as a gift: "you may",
    or "up to one". What a trigger makes you return ("return a land you control") is
    that line's price, and so is what a later line waits on ("you may return another
    creature you control. If you do, this creature gains indestructible")."""
    target = getattr(node, "target", None)
    if tag_of(target) != "Typed":
        return False
    then = getattr(effect_wrapper_field(unit.node, node, "sub_ability"), "condition", 0)
    if tag_of(then) in ("EffectOutcome", "WhenYouDo"):
        return False
    if unit.origin != "ability" and not (
        unit.origin == "trigger"
        and tag_of(then) != "ZoneChangedThisWay"
        and _may_return_none(unit, node)
    ):
        return False
    on_it = any(tag_of(one) == "AttachedTo" for one in iter_typed_nodes(target))
    alone = tag_of(node) == "Bounce" and not on_it
    return getattr(target, "controller", None) == "You" and (alone or on_it)


def _may_return_none(unit: AbilityUnit, node: object) -> bool:
    """Whether the player may have ``node`` return nothing: an offer ("you may") or no
    target asked ("up to one")."""
    several = effect_wrapper_field(unit.node, node, "multi_target")
    return bool(effect_wrapper_field(unit.node, node, "optional")) or (
        getattr(several, "min", None) == 0
    )


def _wakes_a_vehicle(unit: AbilityUnit, change: object) -> bool:
    """Whether ``change`` is of an effect that makes a Vehicle of yours a creature for
    the turn, at its own size, and does no more."""
    for effect in unit.effects:
        did = tuple(_changes(effect.node))
        if any(change is inner for inner in did):
            wakes = {getattr(one, "core_type", None) for one in did}
            aimed = filter_subtypes(getattr(effect.node, "target", None))
            return aimed == ("Vehicle",) and wakes == {"Artifact", "Creature"}
    return False


#: The counters that are an event each: a player's (the tenth poison counter loses the
#: game, CR 122.1f), a stun counter's untap that does not come (CR 122.1d). A number
#: counted off the board reads as one (LOW).
EACH_COUNTER = frozenset({"GivePlayerCounter", "PutCounter/stun"})


#: What an opponent gets of you, whatever it is: a promised gift (CR 702.174b), or "put
#: a +1/+1 counter on target creature an opponent controls" (no pump of yours).
THEIR_GIFT = "GiftDelivery"


def _on_your_walkers(node: object) -> bool:
    """Whether loyalty counters go on planeswalkers of yours, one or each of them."""
    target = getattr(node, "target", None)
    return (
        getattr(node, "counter_type", None) == "loyalty"
        and tag_of(target) == "Typed"
        and getattr(target, "controller", None) == "You"
        and filter_core_types(target) == ("Planeswalker",)
    )


def _counter_name(tag: str, node: object, *, alone: bool) -> str:
    """A counter's instruction by the counter and whose permanent it is on: the
    names the table takes in, else the bare tag (its ``out`` row)."""
    target = getattr(node, "target", None)
    itself = tag_of(target) == _SELF
    if not itself and getattr(node, "counter_type", None) == "defense":
        return DEFENSE
    if tag == "RemoveCounter":
        if alone and not itself and getattr(node, "counter_type", None) == "lore":
            return SAGA_BACK
        yours = getattr(target, "controller", None) == "You"
        typed = tag_of(target) == "Typed"
        return f"{tag}/theirs" if typed and not yours else tag
    kind = getattr(node, "counter_type", None)
    if kind == "P1P1" and getattr(target, "controller", None) == "Opponent":
        return THEIR_GIFT
    if alone and not itself and kind in _ON_YOURS:
        return f"{tag}/{kind}"
    if (itself and kind in _ON_ITSELF) or (not itself and kind == _ON_ANOTHER):
        return f"{tag}/{kind}"
    return tag


#: "It loses all abilities for as long as this creature remains on the battlefield", of
#: a creature the ability names (CR 613.1f), and nothing else of it changed.
BLANKED = "GenericEffect/RemoveAllAbilities/while-it-stays"
#: "Up to one target creature an opponent controls loses all abilities and has base
#: power and toughness 2/2 until your next turn": one of theirs weak on their next turn.
BLANKED_A_ROUND = "GenericEffect/RemoveAllAbilities/a-round"
_BLANKS = "RemoveAllAbilities"


def _blanks_a_round(unit: AbilityUnit, node: object) -> bool:
    """Whether the effect takes the abilities of an opposing creature until your next
    turn, whatever size it is given with them."""
    lasts = effect_wrapper_field(unit.node, node, "duration")
    target = getattr(node, "target", None)
    return (
        "UntilNextTurnOf" in (tag_of(lasts), getattr(lasts, "key", None))
        and filter_controller(target) == "Opponent"
        and any(
            tag_of(mod) == _BLANKS
            for sdef in list_field(node, "static_abilities")
            for mod in list_field(sdef, "modifications")
        )
    )


def _size_of_the_blanked(unit: AbilityUnit, node: object) -> bool:
    """Whether the effect gives its size to what the same line has just taken the
    abilities of until your next turn ("if it's a creature, it also has base power and
    toughness 2/2"): :data:`BLANKED_A_ROUND` is both."""
    changes = {tag_of(change) for change in _changes(node)}
    before = (c.node for c in unit.effects if c.node is not node)
    return (
        bool(changes)
        and changes <= boosts.SETS_BASE
        and tag_of(getattr(node, "target", None)) == "ParentTarget"
        and any(_blanks_a_round(unit, one) for one in before)
    )


def _blanks_while_it_stays(unit: AbilityUnit, node: object) -> bool:
    """Whether a lasting effect takes the abilities of a creature another player may
    control while the card stays; the card's own returned creature is none ("a creature
    card from your graveyard ... has no abilities": Xu-Ifit)."""
    mods = [
        tag_of(mod)
        for sdef in list_field(node, "static_abilities")
        for mod in list_field(sdef, "modifications")
    ]
    lasts = effect_wrapper_field(unit.node, node, "duration")
    return mods == [_BLANKS] and lasts == "WhileHostOnBattlefield"


# ── one effect ────────────────────────────────────────────────────────────────────
#: "Copy target activated or triggered ability" (Echo, Perceptive Prodigy), "whenever
#: you activate an ability ..., copy it": phase's ``CopySpell`` of an ability, no spell.
ABILITY_COPIED = "CopySpell/ability"


def _awaited(unit: AbilityUnit, node: object) -> str:
    """The ladder's row (``how_often.LADDER_ROW``) of the activation the delayed trigger
    around ``node`` waits for ("when you next activate an exhaust ability this turn"),
    or ""."""
    watched = watched_activation(unit) if in_delayed_trigger(unit, node) else None
    return "" if watched is None else placed_row(trigger_def_event(watched))


def event_name(unit: AbilityUnit, node: object) -> str:
    """The effect's name (:attr:`EffectEventLink.verb`), as the coverage classes'
    E group names it; an untap of the card itself is ``SetTapState`` (not read)."""
    tag = tag_of(node) or ""
    if tag == GENERIC:
        if _blanks_a_round(unit, node):
            return BLANKED_A_ROUND
        own = own_changes(unit)
        statics = [c.node for c in unit.statics if id(c.node) not in own]
        return change_name(unit, statics[0]) if statics and tag_of(statics[0]) else tag
    if tag == "CopyTokenOf" and _copies_no_creature(node):
        # "a copy of target artifact token you control" beside a mode that makes an
        # artifact creature: that body's copy (Oltec Matterweaver)
        return tag if copies_what_it_makes(unit, node) else COPY_OF_NO_CREATURE
    if tag == "CopyTokenOf" and tag_of(getattr(node, "target", None)) == _SELF:
        return COPY_OF_ITSELF
    if tag in _OWN_COUNTERS and tag_of(getattr(node, "target", None)) == _SELF:
        return f"{tag}/self"
    if tag == "PutCounterAll" and _on_your_walkers(node):
        return LOYALTY
    if tag in COUNTER_TAGS:
        # beside another effect ("remove a lore counter from each of any number of
        # Sagas. Put a +1/+1 counter on it for each") the counters are that one's fuel
        return _counter_name(tag, node, alone=len(unit.effects) == 1)
    if tag in ("Bounce", "BounceAll") and _takes_back(unit, node):
        return TAKEN_BACK
    if tag == "BecomeSaddled" and tag_of(getattr(node, "target", None)) == "Typed":
        return CREWLESS
    if tag == "SetTapState":
        state = settap_state(cast("Any", node))
        if state != UNTAP and _back_on_itself(unit, node):
            return TAPS_ITSELF
        if tag_of(getattr(node, "target", None)) == _SELF:
            return f"{tag}/{state}"
        return UNTAP if state == UNTAP else tag
    if tag == TARGET_REPLACEMENT and _damage_changed(node):
        return DAMAGE_CHANGED
    if tag == TARGET_REPLACEMENT and _adds_to_your_counters(node):
        return MORE_COUNTERS
    if _their_cards_named(node):
        return NAMED_SEARCH
    if _their_land(node):
        return THEIR_SEARCH
    if tag == "SearchLibrary" and _buried(unit, node):
        return ENTOMBED
    if tag == "Transform" and _turns_another(unit, node):
        return TURNED
    if _slows(node):
        return SLOWED
    if tag == "RevealHand" and _only_seen(unit, node):
        return HAND_SEEN
    if _returns_a_spell(unit, node):
        return SPELL_RETURNED
    if tag == "ExileTop" and _their_cards_gone(unit, node):
        return THEIR_TOP
    if tag == "CopySpell" and unit_copied_ability_kind(unit, node) is not None:
        return ABILITY_COPIED
    if tag == "CastFromZone" and _as_though_flash(unit, node):
        return AT_INSTANT_SPEED
    if tag == "BecomePrepared" and tag_of(getattr(node, "target", None)) != "SelfRef":
        # another creature prepared again: its player may cast a copy of its spell (CR
        # 723.3a, 723.3c), whichever that is
        return "CopySpell"
    if plotted_from_hand(unit, node) is not None or _cast_again(unit, node):
        return "CastFromZone"
    return tag


def _cast_again(unit: AbilityUnit, node: object) -> bool:
    """Whether ``node`` lets you cast the creature of yours its trigger watches, which
    the ability has just exiled ("Whenever a creature you control becomes blocked, you
    may exile it. You may play that card from exile this turn."): one card cast from
    exile, at its own cost (CR 601.3)."""
    if tag_of(node) != "GrantCastingPermission":
        return False
    if tag_of(getattr(node, "permission", None)) != "PlayFromExile":
        return False
    watched = getattr(unit.node, "valid_card", None)
    return filter_controller(watched) == "You" and any(
        tag_of(c.node) == "ChangeZone"
        and str(getattr(c.node, "destination", "")) == "Exile"
        and tag_of(getattr(c.node, "target", None)) in _OF_THE_TRIGGER
        for c in unit.effects
    )


def _adds_to_your_counters(node: object) -> bool:
    """Whether a turn's replacement adds to the counters put on creatures of yours
    (Prairie Dog)."""
    of_it = getattr(node, "replacement", None)
    changed = getattr(of_it, "quantity_modification", None)
    return getattr(of_it, "event", None) == "AddCounter" and tag_of(changed) == "Plus"


def _damage_changed(node: object) -> bool:
    """Whether a replacement an effect sets up changes how much damage is dealt (Taii
    Wakeen's "that much plus X", Lightning's double), not what enters."""
    made = getattr(node, "replacement", None)
    return getattr(made, "event", None) == "DamageDone" and getattr(
        made, "damage_modification", None
    ) not in (None, MISSING)


def _their_cards_named(node: object) -> bool:
    """A search for the cards of one chosen name in another player's graveyard, hand
    and library (Ancient Vendetta): no library of yours is searched."""
    if tag_of(node) != "SearchLibrary":
        return False
    filt = getattr(node, "filter", None)
    arms = list_field(filt, "filters") or [filt]
    player = getattr(node, "target_player", None)
    return any(tag_of(arm) == "HasChosenName" for arm in arms) and (
        tag_of(player) == "Typed" and getattr(player, "controller", None) != "You"
    )


#: An opponent's hand looked at, and nothing taken from it.
HAND_SEEN = "RevealHand/seen"


def _only_seen(unit: AbilityUnit, node: object) -> bool:
    """Whether a reveal of another player's hand is all its ability does (Dragon's Eye
    Savants): a discard, an exile or a cast from that hand is what any other is for."""
    ours = tag_of(getattr(node, "target", None)) == "Controller"
    return not ours and all(c.node is node for c in unit.effects)


def _owner_may_cast_it(node: object) -> bool:
    """Whether an instruction lets an object's OWNER cast it ("Its owner may cast it for
    {2}", "It becomes plotted")."""
    return (
        tag_of(node) == "GrantCastingPermission"
        and tag_of(getattr(node, "grantee", None)) == "ObjectOwner"
    )


def _returns_a_spell(unit: AbilityUnit, node: object) -> bool:
    """Whether ``node`` sends a spell (on the stack, CR 112.1) back to its owner, who
    may cast it again: into a hand, or into exile with leave to cast it from there
    (airbend, CR 701.65a: for {2}). Of "target spell or nonland permanent" the spell
    alone: the permanent is a leave link's."""
    if "spell" not in stack_object_kinds(getattr(node, "target", None)):
        return False
    tag = tag_of(node)
    handed = any(_owner_may_cast_it(c.node) for c in unit.effects)
    return tag == "Bounce" or (tag == "ChangeZone" and handed)


#: "Its controller may search their library": the controller of what the line removes.
_ITS_CONTROLLER = "ParentTargetController"
_PARENT = "ParentTarget"
#: "It": the object the ability's trigger names.
_OF_THE_TRIGGER = frozenset({_PARENT, "TriggeringSource"})
NAMED_SEARCH = "SearchLibrary/named"
#: A replacement an effect sets up, and the kind one that changes damage is.
TARGET_REPLACEMENT = "AddTargetReplacement"
DAMAGE_CHANGED = "AddTargetReplacement/damage"
THEIR_SEARCH = "SearchLibrary/theirs"
SPELL_RETURNED = "Bounce/spell"
THEIR_TOP = "ExileTop/theirs"
TAPS_ITSELF = "SetTapState/itself"
AT_INSTANT_SPEED = "CastFromZone/flash"
_CASTS = frozenset({"CastFromZone", "GrantCastingPermission"})
#: "Search your library for a card, put it into your graveyard" (CR 701.23a).
ENTOMBED = "SearchLibrary/graveyard"
#: "Transform target Incubator token you control" (CR 701.27a): not the card itself.
TURNED = "Transform/other"
#: "Reduce that opponent's speed by 1" (CR 702.179c counts a speed up; a card down).
SLOWED = "ChangeSpeed/theirs"
_MOVES = frozenset({"ChangeZone", "ChangeZoneAll"})
#: "Target instant or sorcery card in your graveyard gains flashback until end of turn":
#: no creature's keyword, a card you may cast once more this turn (CR 702.34a).
GRAVEYARD_CAST = "GenericEffect/AddKeyword/graveyard"
#: "Create a token that's a copy of target artifact you control": no body.
COPY_OF_NO_CREATURE = "CopyTokenOf/noncreature"
#: "Create a token that's a copy of this Equipment": the card's own copy, an event
#: where the card is no body (a creature's or a Vehicle's is the token body's).
COPY_OF_ITSELF = "CopyTokenOf/self"
_KEYWORD_ADDED = f"{GENERIC}/AddKeyword"
#: An ability handed to a permanent by a one-shot: the event is the hand-out, whatever
#: its text does.
HANDS_OUT = frozenset({f"{GENERIC}/GrantTrigger", f"{GENERIC}/GrantAbility"})


def _in_a_graveyard(node: object) -> bool:
    """Whether what a one-shot hands its keyword to is a card in a graveyard: its own
    target, or the cards its static names."""
    of = [getattr(node, "target", None)]
    of += [getattr(d, "affected", None) for d in iter_static_defs(node)]
    return any("Graveyard" in filter_inzone_zones(filt) for filt in of)


def _copies_no_creature(node: object) -> bool:
    """Whether a copy token is of a permanent the text says is an artifact, an
    enchantment or a land, never a creature card's body."""
    kinds = {str(kind) for kind in filter_core_types(getattr(node, "target", None))}
    return bool(kinds) and kinds <= {"Artifact", "Enchantment", "Land"}


def change_name(unit: AbilityUnit, change: object) -> str:
    """One change of a static a one-shot of ``unit`` hands out, by its name in the
    table: a keyword given to a card in a graveyard is :data:`GRAVEYARD_CAST`."""
    name = f"{GENERIC}/{boosts.change_name(change)}"
    if _wakes_a_vehicle(unit, change):
        return CREWLESS
    if name == _KEYWORD_ADDED and any(
        tag_of(c.node) == GENERIC
        and any(change is inner for inner in _changes(c.node))
        and _in_a_graveyard(c.node)
        for c in unit.effects
    ):
        return GRAVEYARD_CAST
    if name == f"{GENERIC}/{_BLANKS}" and any(
        _blanks_while_it_stays(unit, c.node) for c in unit.effects
    ):
        return BLANKED
    if name == f"{GENERIC}/{_BLANKS}" and any(
        _blanks_a_round(unit, c.node) for c in unit.effects
    ):
        return BLANKED_A_ROUND
    return name


def _slows(node: object) -> bool:
    """Whether a change of speed is down: an opponent's, whoever has a use for it."""
    return (
        tag_of(node) == "ChangeSpeed"
        and tag_of(getattr(node, "direction", None)) == "Decrease"
    )


def _buries(node: object) -> bool:
    """The put of a card a search found into the graveyard, or of the rest of them."""
    return (
        tag_of(node) in _MOVES
        and getattr(node, "destination", None) == "Graveyard"
        and (
            getattr(node, "origin", None) == "Library"
            or tag_of(getattr(node, "target", None)) == "TrackedSet"
        )
    )


def _buried(unit: AbilityUnit, node: object) -> bool:
    """Whether every card the search ``node`` finds goes to your graveyard ("Buried
    Alive"): a line that puts some of them elsewhere (Gifts Ungiven) is the draws'."""
    if tag_of(getattr(node, "target_player", None)) not in (None, "Controller"):
        return False
    moves = [c.node for c in unit.effects if tag_of(c.node) in _MOVES]
    return bool(moves) and all(_buries(move) for move in moves)


def _turns_another(unit: AbilityUnit, node: object) -> bool:
    """Whether a "transform" names another permanent of yours: one its target asks you
    to control, or the permanent a trigger on others watches."""
    target = getattr(node, "target", None)
    if tag_of(target) == "TriggeringSource":
        target = getattr(unit.node, "valid_card", None)
    return tag_of(target) == "Typed" and getattr(target, "controller", None) == "You"


def _brings_its_kind(tree: ConceptTree) -> bool:
    """Whether the card itself makes the Incubator token its line turns over."""
    return any(tag_of(c.node) == "Incubate" for u in tree.units for c in u.effects)


def _their_land(node: object) -> bool:
    """Whether the controller of what the line removes searches for a land and nothing
    else. Arcum Dagsson's "that player" is you: your own artifact is the price."""
    if tag_of(node) != "SearchLibrary":
        return False
    if tag_of(getattr(node, "target_player", None)) != _ITS_CONTROLLER:
        return False
    facts = search_filter_land_facts(getattr(node, "filter", None))
    return facts is not None and facts[1]


def _done_to(tree: ConceptTree, unit: AbilityUnit, node: object) -> str:
    """:attr:`EffectEventLink.done_to`: the instruction before ``node`` where the player
    who acts is the controller of what it took, one permanent each; ``""`` for "that
    many" cards found in one search (Settle the Wreckage: one, LOW)."""
    if tag_of(getattr(node, "target_player", None)) != _ITS_CONTROLLER:
        return ""
    if fixed_count(getattr(node, "count", None), up_to=True) is None:
        return ""
    return terms.place_of(tree, earlier_clause(unit.node, node))


def _back_on_itself(unit: AbilityUnit, node: object) -> bool:
    """Whether a "tap it" points back at the card itself, to which the line hands
    something first, and no instruction of the line picks a target ("This creature
    gains indestructible until end of turn. Tap it.")."""
    if tag_of(getattr(node, "target", None)) != _SELF:
        return False
    others = [c.node for c in unit.effects if c.node is not node]
    handed = [d for n in others if tag_of(n) == GENERIC for d in iter_static_defs(n)]
    return (
        bool(handed)
        and all(tag_of(getattr(d, "affected", None)) == _SELF for d in handed)
        and all(
            tag_of(getattr(n, "target", None)) in (None, "", _SELF, _PARENT)
            for n in others
        )
    )


def _their_cards_gone(unit: AbilityUnit, node: object) -> bool:
    """Whether the top cards exiled are an opponent's and nobody may cast them."""
    if any(tag_of(c.node) in _CASTS for c in unit.effects):
        return False
    return _side(unit, node)[0] == "theirs"


def _as_though_flash(unit: AbilityUnit, node: object) -> bool:
    """Whether a spell's own line lets the spell itself be cast at instant speed
    ("You may cast this spell as though it had flash if ..."): phase types a cast
    with no card named, before every other instruction of the spell."""
    return (
        unit.origin == "ability"
        and unit.kind == "Spell"
        and tag_of(getattr(node, "target", None)) == "Any"
        and bool(unit.effects)
        and unit.effects[0].node is node
        and len(unit.effects) > 1
    )


def _loses_defender(static: object) -> bool:
    """A creature that loses defender (CR 702.3b): it may attack, as one that "can
    attack as though it didn't have defender" may."""
    return any(
        tag_of(change) == "RemoveKeyword"
        and str(getattr(change, "keyword", None)) == "Defender"
        for change in getattr(static, "modifications", None) or ()
    )


def _changes(root: object) -> Iterator[object]:
    """Every change the statics under ``root`` make."""
    for static in iter_static_defs(root):
        yield from getattr(static, "modifications", None) or ()


def own_changes(unit: AbilityUnit) -> frozenset[int]:
    """The changes of ``unit``'s statics that are no event of their own, by id: an
    Aura's swap of its own enchant ability (Animate Dead), and "loses
    indestructible" on what the same line damages or destroys (the removal's: G581)."""
    removes = any(tag_of(c.node) in _REMOVING for c in unit.effects)
    out: set[int] = set()
    for static in iter_static_defs(unit.node):
        affected = getattr(static, "affected", None)
        itself = tag_of(affected) in _ITSELF
        theirs = not itself and getattr(affected, "controller", None) != "You"
        for change in getattr(static, "modifications", None) or ():
            keyword = getattr(change, "keyword", None)
            rebound = itself and getattr(keyword, "key", None) == "Enchant"
            removed = (
                removes
                and theirs
                and tag_of(change) == "RemoveKeyword"
                and str(keyword) == "Indestructible"
            )
            if rebound or removed:
                out.add(id(change))
    return frozenset(out)


def _own_only(unit: AbilityUnit, node: object) -> bool:
    """A handed-out static whose every change is one of :func:`own_changes`."""
    if tag_of(node) != GENERIC:
        return False
    changes = [id(change) for change in _changes(node)]
    return bool(changes) and set(changes) <= own_changes(unit)


def effect_names(unit: AbilityUnit, node: object) -> tuple[str, ...]:
    """The names of one instruction, once a kind: :func:`event_name`, or, for a
    static it hands out, one for each kind of change of its own statics ("gets +1/+0
    and can't be blocked" is a size and a rule), as ``answers.typed`` names them."""
    if tag_of(node) != GENERIC:
        return (event_name(unit, node),)
    own = own_changes(unit)
    changes = [change for change in _changes(node) if id(change) not in own]
    return tuple(dict.fromkeys(change_name(unit, c) for c in changes if tag_of(c)))


def _on_yours(unit: AbilityUnit, node: object) -> bool:
    """Whether a rule a line hands to "that creature" binds one it has just put under
    your control: a token it made, a card it returned. A creature it TOOK is the takes
    family's (``TakeLink.fights``)."""
    if tag_of(node) != GENERIC:
        return False
    bound = {tag_of(getattr(d, "affected", None)) for d in iter_static_defs(node)}
    before = []
    for c in unit.effects:
        if c.node is node:
            break
        before.append(c.node)
    if bound == {"LastCreated"}:
        return any(
            tag_of(n) == "Token"
            and tag_of(getattr(n, "owner", None)) in (None, "", "Controller")
            for n in before
        )
    return bound == {_PARENT} and any(
        tag_of(n) == "ChangeZone"
        and str(getattr(n, "destination", "")) == "Battlefield"
        for n in before
    )


def _hand_size_alone(static: object) -> bool:
    return static_mode_tag(static) == "NoMaximumHandSize"


def _misnamed(unit: AbilityUnit, node: object) -> bool:
    """Whether a static ``node`` hands out has a mode of the table's ``beside_out``,
    on a creature the line does not say is yours (:func:`_on_yours`); or an emblem says
    "you have no maximum hand size" (CR 402.2) and nothing else, a crumb beside another
    effect and no emblem's worth (Spirit Water Revival)."""
    if tag_of(node) == "CreateEmblem":
        statics = list_field(node, "statics")
        return bool(statics) and all(map(_hand_size_alone, statics))
    if tag_of(node) != GENERIC or _on_yours(unit, node):
        return False
    return any(mode in table()["beside_out"] for mode in _modes(node))


def _wrapper(node: object) -> bool:
    """A wrapper (:data:`WRAPPERS`), the empty head phase gives a modal line (its modes
    are instructions of their own), or a move of the card itself (a ``ChangeZone``
    whose target is the card: a spell's own "exile it")."""
    tag = tag_of(node) or ""
    if tag in WRAPPERS or (tag == GENERIC and not any(iter_static_defs(node))):
        return True
    return tag == "ChangeZone" and tag_of(getattr(node, "target", None)) == _SELF


#: A finality counter (CR 122.1h: "if it would die, exile it instead").
_FINALITY = "finality"


def cast_rider(unit: AbilityUnit, node: object) -> bool:
    """Whether ``node`` only says where the card the line lets you cast goes afterwards:
    "if that spell would be put into a graveyard, exile it instead" (or put it on the
    bottom of a library), or the finality counter it enters with."""
    before = []
    for c in unit.effects:
        if c.node is node:
            break
        before.append(tag_of(c.node))
    if "CastFromZone" not in before:
        return False
    tag = tag_of(node)
    if tag == "AddPendingETBCounters":
        return str(getattr(node, "counter_type", "")).lower() == _FINALITY
    return tag_of(getattr(node, "target", None)) == _PARENT and (
        tag == "PutAtLibraryPosition"
        or (tag == "ChangeZone" and getattr(node, "destination", None) == "Exile")
    )


def _step(unit: AbilityUnit, node: object) -> bool:
    """A step of the line's other effect: a choice something beside it reads, or the
    exile of the cards a search for a chosen name finds."""
    tag = tag_of(node)
    if tag == "Choose":
        return len(unit.effects) > 1
    if cast_rider(unit, node):
        return True
    if any(plotted_from_hand(unit, c.node) is node for c in unit.effects):
        return True
    if _size_of_the_blanked(unit, node):
        return True
    if _owner_may_cast_it(node):
        # the leave to cast it again of a spell sent back to its owner
        return any(_returns_a_spell(unit, c.node) for c in unit.effects)
    return (
        tag == "ChangeZone"
        and tag_of(getattr(node, "target", None)) == "Any"
        and any(_their_cards_named(c.node) for c in unit.effects)
    )


def _hit_in_combat(unit: AbilityUnit, node: object) -> bool:
    """ "That player" of a creature of yours dealing combat damage to a player."""
    trigger = unit.node
    source = getattr(trigger, "valid_source", None)
    return (
        unit.origin == "trigger"
        and getattr(trigger, "mode", None) == "DamageDone"
        and getattr(trigger, "damage_kind", None) == "CombatOnly"
        and tag_of(getattr(trigger, "valid_target", None)) == "Player"
        and tag_of(getattr(node, "target", None)) == _TRIGGERING
        and (
            getattr(source, "controller", None) == "You"
            # the card itself, for the damage its own hit doubles from then on
            or (tag_of(source) == _SELF and event_name(unit, node) == DAMAGE_CHANGED)
        )
    )


def _handed_copy(unit: AbilityUnit, node: object) -> bool:
    """A spell's "may copy this spell" under no condition (the Chain cycle, Barroom
    Brawl): the player who may is another. A copy of your own waits on a condition
    (Sevinne's Reclamation, CR 707.10)."""
    if not (
        tag_of(node) == "CopySpell"
        and unit.origin == "ability"
        and unit.kind == "Spell"
        and tag_of(getattr(node, "target", None)) == _SELF
    ):
        return False
    return any(
        getattr(wrapper, "effect", None) is node
        and getattr(wrapper, "optional", None) is True
        and getattr(wrapper, "condition", MISSING) in (MISSING, None)
        for wrapper in iter_typed_nodes(unit.node)
    )


def _any_players_untapped(node: object) -> bool:
    """ "Untap all creatures target player controls": all of a player you choose."""
    return (
        tag_of(node) == "SetTapState"
        and settap_state(cast("Any", node)) == UNTAP
        and tag_of(getattr(node, "scope", None)) == _ALL
        and filter_controller(getattr(node, "target", None)) == "TargetPlayer"
    )


def _typed_player(unit: AbilityUnit, node: object) -> tuple[str, bool] | None:
    """(side, one_player) of an effect whose player is typed off its ``target``:
    a restriction's own ``affected_players`` (``reads.restriction_player_reach``), the
    chosen opponent of a copy (``copier``: demonstrate, CR 702.144a), a handed-out
    static's "that player" (``TriggeringPlayer``); ``None`` where the effect names no
    such slot (the record's docstring)."""
    if tag_of(node) == "GiftDelivery" or _their_land(node) or _their_cards_named(node):
        return "theirs", True  # the one opponent chosen (CR 702.174a); the finder
    if _slows(node):
        return "theirs", True  # the controller of what the line bounces
    if (
        tag_of(node) in COUNTER_TAGS
        and _counter_name(str(tag_of(node)), node, alone=False) == THEIR_GIFT
    ):
        return "theirs", True  # the creature's controller
    if filter_controller(getattr(node, "target", None)) == CHOSEN_PLAYER_SCOPE:
        # "choose an opponent. Untap ... all nonland permanents that player controls"
        return "theirs", True
    if _any_players_untapped(node):
        return "yours", False  # you choose the player, and untap your own
    if tag_of(node) == "RevealHand" and _only_seen(unit, node):
        return "theirs", True  # one player's hand, never yours
    if unpreventable(node):
        return "theirs", True  # what a preventer could have stopped (CR 615.12)
    if _hit_in_combat(unit, node):
        return "theirs", True  # the player your creature attacked (CR 510.1b)
    reach = restriction_player_reach(node)
    if reach is not None:
        return _RESTRICTION_SIDE.get(reach, ("", False))
    if getattr(node, "copier", None) == "Opponent":
        return "theirs", True
    if _handed_copy(unit, node):
        return "", False  # another player's copy, and the tree types no copier
    watched = getattr(unit.node, "valid_card", None)
    if (
        tag_of(node) == "CopySpell"
        and unit.origin == "trigger"
        and getattr(unit.node, "mode", None) == "SpellCast"
        and getattr(unit.node, "valid_target", MISSING) in (MISSING, None)
        and tag_of(watched) != _SELF
    ):
        # "Whenever a player casts ..., that player copies it": the caster is any
        # player and the tree types no copier
        return "", False
    if tag_of(node) == GENERIC and any(
        tag_of(getattr(d, "affected", None)) == _TRIGGERING
        for d in iter_static_defs(node)
    ):
        side = triggering_player_side(unit)
        if side == _OPPONENTS:
            return "theirs", True
        return ("yours", False) if side == "you" else ("", False)
    return None


def _side(unit: AbilityUnit, node: object) -> tuple[str, bool]:
    """(side, one_player) by the shared player reads (the record's docstring)."""
    typed = _typed_player(unit, node)
    if typed is not None:
        return typed
    reach = effect_player_reach(unit.node, cast("Any", node))
    if reach in _EVERY_OPPONENT:
        return "theirs", False
    if reach == "each":
        return "each", False
    if reach == "target":
        return "target_player", True
    actor = effect_actor_scope(unit, node)
    if actor == _OPPONENTS:
        return "theirs", reach == "scoped"
    if reach == "scoped" or actor is not None:
        return "", False
    if tag_of(getattr(node, "target", None)) == _TRIGGERING:
        # a trigger's "that player" on the effect's own target: the player the
        # trigger watches (``reads.triggering_player_side``), else unread
        side = triggering_player_side(unit)
        if side == _OPPONENTS:
            return "theirs", True
        return ("yours", False) if side == "you" else ("", False)
    return "yours", False


#: Rules that bind your own creature against you.
_DRAWBACK_MODES = frozenset({"CantAttack", "CantBlock", "MustAttack"})


def _modes(node: object) -> list[str]:
    """The modes of the rules a static ``node`` hands out."""
    found = [
        getattr(change, "mode", None)
        for static in iter_static_defs(node)
        for change in getattr(static, "modifications", None) or ()
    ]
    return [str(getattr(m, "key", m)) for m in found]


_RULES_MODES = frozenset({"CanAttackWithDefender", "MayLookAtFaceDown"})


#: A rule in quotes handed out ("gains 'this creature can't be blocked'"), and the modes
#: of it that say how a creature may fight.
HANDED_RULE = "GenericEffect/GrantStaticAbility"
_FIGHT_MODES = frozenset(
    {
        "BlockRestriction",
        "CantAttack",
        "CantAttackOrBlock",
        "CantBeBlocked",
        "CantBeBlockedBy",
        "CantBeBlockedByMoreThan",
        "CantBlock",
    }
)


def _handed_rule(node: object) -> str:
    """What a rule handed out in quotes says, by its own mode: ``limits`` (how a
    creature may fight), ``toughness`` (damage dealt by toughness), ``""`` for a
    permission to cast and anything else."""
    for static in iter_static_defs(node):
        for mod in getattr(static, "modifications", None) or ():
            if tag_of(mod) != "GrantStaticAbility":
                continue
            mode = getattr(mod.definition, "mode", None)
            if str(getattr(mode, "key", mode)) in _FIGHT_MODES:
                return "limits"
            changes = getattr(mod.definition, "modifications", None) or ()
            if any(damage_from_toughness(c) for c in changes):
                return "toughness"
    return ""


#: The variant of a trigger handed out by which the player its bearer's combat damage
#: hits loses the game (CR 104.3e): it happens only as often as such a hit.
LOSES = "loses"


def _hits_a_player(trigger: object) -> bool:
    """Whether a trigger is of a creature's combat damage to a player."""
    return (
        getattr(trigger, "mode", None) == "DamageDone"
        and getattr(trigger, "damage_kind", None) == "CombatOnly"
        and tag_of(getattr(trigger, "valid_target", None)) == "Player"
    )


def _forbids(node: object) -> str:
    """What a restriction for a while keeps players from, where it is not casting
    spells: ``attack`` ("that player can't attack you or planeswalkers you control":
    Sandswirl Wanderglyph), ``activate`` where it binds every player, you too ("during
    that turn, power-up abilities can't be activated": Kang the Conqueror), else
    ``""``."""
    activity = tag_of(getattr(getattr(node, "restriction", None), "activity", None))
    if activity == "Attack":
        return "attack"
    everyone = restriction_player_reach(node) == "each"
    return "activate" if activity == "ActivateAbilities" and everyone else ""


def _variant(tree: ConceptTree, node: object, side: str) -> str:
    """Whom a handed-out static or trigger, a player counter or a blight binds."""
    tag = tag_of(node)
    if tag == "BlightEffect":
        # its -1/-1 counters go on a creature of the player who blights
        return "yours" if side == "yours" else ""
    if tag == "GivePlayerCounter":
        kind = str(getattr(node, "counter_kind", ""))
        return "fuel" if side == "yours" and kind == "Experience" else ""
    if unpreventable(node):
        return "prevent"
    if tag == "AddRestriction":
        return _forbids(node)
    if tag != "GenericEffect":
        return ""
    for static in getattr(node, "static_abilities", None) or ():
        mode = getattr(static, "mode", None)
        word = str(getattr(mode, "key", mode))
        if word == "CantUntap":
            # your own equipped creature's: a drawback
            own = "Equipment" in tree.card_subtypes
            triggering = tag_of(getattr(static, "affected", None)) == "TriggeringSource"
            return "yours" if own and triggering else "untap"
        if word in _RULES_MODES or _loses_defender(static):
            return "rules"
        if word == "StepEndUnspentMana":
            return "spend"
        if any(
            static_mode_tag(mod) == "CantBeActivated"
            for mod in list_field(static, "modifications")
        ):
            # "its activated abilities can't be activated" (Braided Net)
            return "activated"
        if word == "CantGainLife":
            # "your life total can't change" binds you, no opponent (Flare of Fortitude)
            bound = getattr(getattr(static, "affected", None), "controller", None)
            return "" if bound == "You" else "life"
        for mod in getattr(static, "modifications", None) or ():
            trigger = getattr(mod, "trigger", None)
            effect = getattr(getattr(trigger, "execute", None), "effect", None)
            if tag_of(effect) == "LoseTheGame" and _hits_a_player(trigger):
                return LOSES
            if (
                tag_of(effect) == "ChangeZone"
                and str(getattr(effect, "destination", "")) == "Exile"
                and tag_of(getattr(effect, "target", None))
                in ("SelfRef", "TriggeringSource")
            ):
                return "yours"
    return ""


#: The instructions phase types over every object of a filter, which a "those" or a
#: "them" of the untap after them names.
_ON_ALL = frozenset({"PumpAll", "PutCounterAll", "GainControlAll"})
_THOSE = frozenset({"TrackedSet", "ParentTarget"})
#: Events that come on turns nobody picks for the untap's sake: a step, a spell cast,
#: a permanent that enters.
_BY_ITSELF = frozenset({"triggered:phase", "triggered:cast_spell", "triggered:enters"})


def _group_untapped(unit: AbilityUnit, node: object) -> object | None:
    """The filter of the group an untap untaps every one of: its own ("untap all
    creatures you control"), or that of the instruction just before it ("put a +1/+1
    counter on each creature you control. Untap those creatures"); ``None`` for an
    untap of targets, of one permanent, and for any other effect."""
    if tag_of(node) != "SetTapState" or settap_state(cast("Any", node)) != UNTAP:
        return None
    target = getattr(node, "target", None)
    if tag_of(getattr(node, "scope", None)) == _ALL:
        return target
    if tag_of(target) not in _THOSE:
        return None
    before = None
    for one in unit.effects:
        if one.node is node:
            break
        before = one.node
    if tag_of(before) in _ON_ALL:
        return getattr(before, "target", None)
    return _population_before(unit, cast("Any", node))


def _combats_added(tree: ConceptTree, unit: AbilityUnit, node: object) -> int:
    """How often "at the beginning of each combat this turn" (a delayed trigger, CR
    603.7a) finds an attack behind it: once for each combat phase the same card adds
    (CR 500.8); 1 for an effect that waits for no such step."""
    for wait in unit.effects:
        event = getattr(getattr(wait.node, "condition", None), "trigger", None)
        if (
            tag_of(wait.node) == "CreateDelayedTrigger"
            and str(getattr(event, "phase", "")) == "BeginCombat"
            and any(node is inner for inner in iter_typed_nodes(wait.node))
        ):
            added = [
                fixed_count(getattr(c.node, "count", None), up_to=False) or 1
                for u in tree.units
                for c in u.effects
                if tag_of(c.node) == "AdditionalPhase"
                and str(getattr(getattr(c.node, "segment", None), "data", ""))
                == "Combat"
            ]
            return max(1, sum(added))
    return 1


#: The token of a group that leaves the card itself out, which no kind says.
OTHERS = "Another"


def _group_facts(unit: AbilityUnit, node: object, delivery: str) -> dict[str, Any]:
    """``group`` and ``chosen`` of an untap of a group of creatures (:data:`OTHERS`:
    every one but the card itself); nothing for any other effect."""
    group = _group_untapped(unit, node)
    if group is None or not filter_can_name_creature(group, self_is_creature=False):
        return {}
    picked = delivery not in _BY_ITSELF or in_delayed_trigger(unit, node)
    but_itself = (OTHERS,) if OTHERS in filter_predicates(group) else ()
    return {"group": (*but_itself, *_narrowing(group)), "chosen": picked}


def _creature_untapped(node: object) -> bool:
    """Whether ``node`` untaps target creatures, no permanent of another type."""
    return (
        tag_of(node) == "SetTapState"
        and settap_state(cast("Any", node)) == UNTAP
        and tag_of(getattr(node, "scope", None)) != _ALL
        and set(filter_core_types(getattr(node, "target", None))) == {"Creature"}
    )


def _count_of(unit: AbilityUnit, node: object) -> tuple[int | None, str]:
    """(count, how_many) of one effect a use, before any repeat."""
    tag = tag_of(node)
    if event_name(unit, node) in EACH_COUNTER:
        return fixed_count(getattr(node, "count", None)) or 1, FIXED
    if event_name(unit, node) == DEFENSE:
        # "remove three defense counters": a use moves each one (CR 310.4)
        return fixed_count(getattr(node, "count", None)) or 1, FIXED
    if tag in table()["resolution"] or tag in COUNTER_TAGS:
        # its ``count`` is counters, not a number of events: one a resolution
        return 1, FIXED
    if tag in ("SetTapState", "Transform"):
        if tag_of(getattr(node, "scope", None)) == _ALL:
            return 1, GROUP
        return effect_target_count(unit.node, node), FIXED
    count = getattr(node, "count", MISSING)
    if count is MISSING or count is None:
        # "two target creatures can't be blocked": an event for each it takes
        return effect_target_count(unit.node, node), FIXED
    # "up to three creature cards" of your own library: you find them
    fixed = fixed_count(count, up_to=tag == "SearchLibrary")
    if fixed is not None:
        return fixed, FIXED
    typed = cast("Any", node)
    if chosen_x_sign(typed, "count") == 1 or ref_qty_tag(typed, "count") == _X_PAID:
        return None, X_AMOUNT
    return None, COUNTED


def _how_many(
    unit: AbilityUnit, node: object, repeated: frozenset[int] = frozenset()
) -> tuple[int | None, str]:
    """(count, how_many) of one effect a use: its typed count, times the repeat its
    ability wrapper types (``repeat_for``: replicate's "for each time its cost was
    paid", "X times", "for each ...", CR 702.56a: ``draws.repeated_amount``, the
    shared read), and counted where the effect sits in the outcome of a flip of
    more than one coin ("for each heads", ``repeated``)."""
    count, how_many = _count_of(unit, node)
    if id(node) in repeated:
        return None, COUNTED
    if count is None or _copies_each_of_them(unit, node):
        return count, how_many
    times = getattr(effect_wrapper_field(unit.node, node, "repeat_for"), "qty", None)
    if tag_of(times) == "AdditionalCostPaymentCountFor":
        return count, EACH_PAYMENT
    amount, kind, _counts = repeated_amount(unit.node, node, count, "fixed", "")
    if kind == "fixed" and (later := _set_up_by(unit, node)) is not None:
        # "when you next cast ... this turn, copy it twice": the wait is repeated
        amount, kind, _counts = repeated_amount(unit.node, later, amount, kind, "")
    if kind == "fixed":
        return amount, how_many
    return None, X_AMOUNT if kind == "x" else COUNTED


def _set_up_by(unit: AbilityUnit, node: object) -> object | None:
    """The instruction that sets up the delayed trigger ``node`` is done by (CR 603.7),
    ``None`` for one done as the ability resolves."""
    if not in_delayed_trigger(unit, node):
        return None
    return next(
        (
            later
            for later in unit.iter_typed()
            if tag_of(later) == "CreateDelayedTrigger"
            and any(inner is node for inner in iter_typed_nodes(later))
        ),
        None,
    )


def _copies_each_of_them(unit: AbilityUnit, node: object) -> bool:
    """Whether a copy is repeated once for each spell or ability it names: "Copy any
    number of target instant and/or sorcery spells" (Display of Power), "copy all
    spells you control" (Ulalek, Fused Atrocity): one instruction over a group, read
    as a group's is, and no count of another thing."""
    if tag_of(node) != "CopySpell":
        return False
    times = effect_wrapper_field(unit.node, node, "repeat_for")
    of = getattr(getattr(times, "qty", None), "filter", None)
    kinds = {tag_of(of), *(tag_of(f) for f in list_field(of, "filters"))}
    return bool(kinds & {"ParentTarget", "StackSpell", "StackAbility"})


def _below(node: object) -> Iterator[object]:
    """Every ability wrapper and instruction under an effect by the shared effect
    walk (``reads.effect_child_items``), a coin flip's own drawbacks kept: its
    outcomes, a vote's, a choice's."""
    for _field, _index, child in effect_child_items(node, drawbacks=True):
        yield child
        yield from _below(child)


def _flip_repeated(unit: AbilityUnit, nodes: Sequence[object]) -> frozenset[int]:
    """The instructions in an outcome of a flip of more than one coin (or until a
    loss): each happens once for each coin that way."""
    out: set[int] = set()
    for flip in nodes:
        if tag_of(flip) != "FlipCoins" or flip_count(unit.node, flip) == 1:
            continue
        for field, _index, child in effect_child_items(flip, drawbacks=True):
            if field in FLIP_OUTCOME_FIELDS:
                out.add(id(child))
                out.update(id(x) for x in _below(child))
    return frozenset(out)


#: "Lock or unlock a door of a Room" (CR 709.5): a door of one Room of yours.
DOOR_LOCK = "SetRoomDoorLock"
#: The effects whose one target is read here: a held spell's targets (a spell of an
#: opponent's sent back) are chosen as the spell is.
#: A permanent of yours of one kind, counted as the board holds it.
OF_A_KIND = frozenset(
    {TURNED, SAGA_BACK, DOOR_LOCK, *(f"PutCounter/{c}" for c in _ON_YOURS)}
)
#: One given to an opponent, of a kind the board holds as it holds any creature of one.
_GIVEN = "GiveControl"
_PICKS = frozenset({"CopySpell", ABILITY_COPIED, UNTAP, _GIVEN}) | OF_A_KIND
#: A permanent of yours taken back to your hand, and the counters taken off a permanent
#: that is not yours: each waits for one of its kind (:func:`_picks`).
_TAKEN_BACK, COUNTERS_OFF = "Bounce/yours", "RemoveCounter/theirs"
#: :attr:`EffectEventLink.picks` of an opponent's creature with a counter on it.
WITH_COUNTER = "theirs:with a counter"
_ON_THE_STACK = frozenset({"StackSpell", "StackAbility"})
_ANY_KIND = frozenset({"Non:Land", "Another"})
#: Between the subtypes one target may be of (:func:`_picks`).
ANY_OF = "|"


def _picky(unit: AbilityUnit, node: object, name: str) -> bool:
    """Whether the effect's own target is one the board does not always hold: a spell
    or an ability on the stack to copy, a spell of one target, a Room, a creature of
    a kind or a size, a card in your graveyard to cast, or a cast that asks a price of
    its own beside the card's mana (CR 601.2b)."""
    if name == GRAVEYARD_CAST:
        return True  # a card of the kind to cast again
    target = getattr(node, "target", None)
    if name == LOYALTY:
        return _on_your_walkers(node)
    if name == "CastFromZone":
        return "Graveyard" in filter_inzone_zones(target) or any(
            getattr(node, asked, None) not in (None, MISSING)
            for asked in ("additional_cost", "alt_ability_cost")
        )
    if name.startswith(GENERIC):
        bound = [getattr(d, "affected", None) for d in iter_static_defs(node)]
        if tag_of(target) not in ("Typed", "Or", "And"):
            target = bound[0] if len(bound) == 1 else None
    elif name == "ChangeTargets":
        return "HasSingleTarget" in _narrowing(target)
    elif name in (_TAKEN_BACK, COUNTERS_OFF):
        aims = effect_targets_object(unit.node, node, unit, target)
        return aims and bool(_picks(node, name))
    elif name not in _PICKS:
        return False
    if any(tag_of(arm) in _ON_THE_STACK for arm in iter_typed_nodes(target)):
        return True
    if target is None or not effect_targets_object(unit.node, node, unit, target):
        return False
    return bool(set(_narrowing(target)) - _ANY_KIND)


def _made_here(tree: ConceptTree, node: object, name: str) -> bool:
    """Whether what a line gives an opponent is a token the card itself makes
    (Discerning Financier's Treasure): the average deck's count is none of it."""
    kinds = set(filter_subtypes(getattr(node, "target", None)))
    return name == _GIVEN and any(
        tag_of(one) == "Token" and kinds & set(list_field(one, "types"))
        for unit in tree.units
        for one in iter_typed_nodes(unit.node)
    )


def _picks(node: object, name: str) -> str:
    """The subtypes of the one permanent of yours the effect names, or the key of the
    creature of one size a "can't be blocked" for a turn asks for
    (:attr:`EffectEventLink.picks`), the one noncreature kind a return to your hand
    names, or a creature with a counter to take; ``""`` for any other target (a kind the
    card may be itself: Walking Bulwark's defender)."""
    target = getattr(node, "target", None)
    if name == LOYALTY:
        return _WALKER
    if name == COUNTERS_OFF:
        return WITH_COUNTER
    if name == _TAKEN_BACK:
        types = filter_core_types(target)
        kind = f"Type:{types[0]}" if len(types) == 1 else ""
        return kind if kind in having.PERMANENTS else ""
    if name in OF_A_KIND or name == _GIVEN:
        arms = list_field(target, "filters") or (target,)
        kinds = [k for arm in arms for k in _narrowing(arm)]
        return ANY_OF.join(k for k in kinds if k.startswith("Subtype:"))
    if not name.startswith(GENERIC) or filter_core_types(target) != ("Creature",):
        return ""
    kinds = [kind for kind in _narrowing(target) if kind not in _ANY_KIND]
    size = len(kinds) == 1 and kinds[0].startswith(("Power:", "Toughness:"))
    return f"Creature & {kinds[0]}" if size else ""


def _permitted(node: object, name: str) -> str:
    """:attr:`EffectEventLink.permitted` of an instruction."""
    lasts = getattr(node, "duration", None)
    if name != "CastFromZone" or lasts in (None, MISSING):
        return ""
    free = getattr(node, "without_paying_mana_cost", False) is True
    at_once = getattr(node, "driver", None) not in (None, MISSING)
    return "" if free or at_once else _window(lasts)


def _picked_from(node: object) -> str:
    """:attr:`EffectEventLink.picked_from` of an instruction that makes a card in your
    graveyard castable."""
    target = getattr(node, "target", None)
    kind = CARD_WORDS.get(tuple(sorted(filter_core_types(target))))
    narrowed = set(_narrowing(target)) - {"Or"}
    return f"{having.GRAVEYARD}yours:{kind}" if kind and not narrowed else ""


def _ends_what_it_asks(unit: AbilityUnit) -> bool:
    """Whether the ability asks that the permanent be suspected and ends that itself
    ("if this creature is suspected, you may suspect one of the other creatures. If you
    do, this creature is no longer suspected"): once a copy at most, for a creature is
    suspected until an ability ends that (CR 701.60a), and nothing here suspects it
    again."""
    asked = getattr(getattr(unit.node, "condition", None), "filter", None)
    return "Suspected" in filter_predicates(asked) and any(
        tag_of(c.node) == "Unsuspect"
        and tag_of(getattr(c.node, "target", None)) == _SELF
        for c in unit.effects
    )


def _base(tree: ConceptTree, index: int, unit: AbilityUnit) -> EffectEventLink:
    way = _unit_way(tree, unit)
    paid = ability_cost(getattr(way.ability, "cost", None)) if way.ability else None
    return EffectEventLink(
        card=tree.name,
        verb="",
        delivery=way.delivery,
        repeatable=way.repeatable and not _ends_what_it_asks(unit),
        mana_in=paid.mana if paid else 0,
        unit=f"{tree.name}|{index}",
        ability=ability_key(tree, index, unit),
        later_event=later_event_row(tree, unit) if unit.origin == "trigger" else "",
        anyones_event=unit.origin == "trigger"
        and getattr(unit.node, "valid_target", None) in (None, MISSING),
    )


def _unit_links(
    tree: ConceptTree, index: int, unit: AbilityUnit
) -> list[EffectEventLink]:
    """The unit's IN effects, one link each (the module docstring), each saying
    whether its unit is read whole; none for a static, a replacement or a permanent's
    line typed as a spell's effect."""
    if unit.origin not in ("ability", "trigger"):
        return []
    if (
        unit.origin == "ability"
        and unit.kind == "Spell"
        and not _ONE_SHOT_TYPES & set(tree.card_types)
    ):
        return []
    took = table()["in"]
    nodes = [
        c.node
        for c in unit.effects
        if not (_wrapper(c.node) or _own_only(unit, c.node) or _step(unit, c.node))
    ]
    # a permanent of yours given up for the rest as it resolves ("you may sacrifice an
    # artifact. If you do, copy that spell"): a price, its own leave link's
    given = [node for node in nodes if given_up(tree, node)]
    if len(given) < len(nodes):
        nodes = [node for node in nodes if node not in given]
    if any(event_name(unit, n) == ENTOMBED for n in nodes):
        nodes = [n for n in nodes if not _buries(n)]  # the search's own tail
    # an Aura's or Equipment's "tap it" is its creature's, typed as the card's own
    # (Ray of Frost): whom it taps is unread
    unread = {
        id(node)
        for node in nodes
        if _ATTACHED_TYPES & set(tree.card_subtypes)
        and tag_of(node) == "SetTapState"
        and tag_of(getattr(node, "target", None)) == _SELF
    }
    # their cards exiled for you to play by another ability of the card (Lobelia,
    # Defender of Bag End): cards for you, the draws' number, no limit on them
    if any(tag_of(c.node) in _CASTS for u in tree.units for c in u.effects):
        unread |= {id(n) for n in nodes if event_name(unit, n) == THEIR_TOP}
    # read whole: an instruction nested under an IN one (a coin flip's outcomes, a
    # vote's) is tested as the top ones are
    whole = (
        not unread
        and all(event_name(unit, node) in took for node in nodes)
        and all(
            _wrapper(inner) or _own_only(unit, inner) or event_name(unit, inner) in took
            for node in nodes
            for inner in _below(node)
        )
    )
    if tree.is_type("Creature") or "Vehicle" in tree.card_subtypes:
        nodes = [n for n in nodes if event_name(unit, n) != COPY_OF_ITSELF]
    named = [
        (node, name)
        for node in nodes
        for name in ((event_name(unit, node),) if whole else effect_names(unit, node))
        if name in took and id(node) not in unread
    ]
    # a defense counter off or on, by who protects the battle; a permanent taken back
    # and the Auras on it: one event
    both = [node for node, name in named if name in _ONE_EVENT][1:]
    named = [(node, name) for node, name in named if node not in both]
    repeated = _flip_repeated(unit, nodes)
    base = _base(tree, index, unit)
    out: list[EffectEventLink] = []
    for node, name in named:
        side, one_player = _side(unit, node)
        count, how_many = _how_many(unit, node, repeated)
        if name in (THEIR_SEARCH, NAMED_SEARCH):
            count, how_many = 1, FIXED  # "that many" lands read as one (G602): LOW
        untapped = _group_facts(unit, node, base.delivery)
        if untapped:
            count, how_many = _combats_added(tree, unit, node), GROUP
        option = option_of(tree, unit, node=node)
        if name == SPELL_RETURNED:
            option = on_the_stack(tree, node, option)
        out.append(
            replace(
                base,
                option=option,
                verb=name,
                whole=whole,
                misnamed=_misnamed(unit, node),
                variant=_handed_rule(node)
                if name == HANDED_RULE
                else "yours"
                if _on_yours(unit, node)
                and tag_of(node) == GENERIC
                and set(_modes(node)) & _DRAWBACK_MODES
                else _variant(tree, node, side),
                side=side,
                one_player=one_player,
                count=count,
                fewer=how_many == FIXED
                and (count or 1) > 1
                and effect_may_take_fewer(unit.node, node),
                of_creatures=_creature_untapped(node),
                how_many=how_many,
                waits=name == "CopySpell" and in_delayed_trigger(unit, node),
                awaits=_awaited(unit, node) if name == ABILITY_COPIED else "",
                picked_from=_picked_from(node) if name == GRAVEYARD_CAST else "",
                picky=(
                    picky := _picky(unit, node, name)
                    and not _made_here(tree, node, name)
                    and not (name == TURNED and _brings_its_kind(tree))
                ),
                picks=_picks(node, name) if picky else "",
                permitted=_permitted(node, name),
                pays=bool(given) or any(tag_of(c.node) == PAID for c in unit.effects),
                asked=sum(
                    ability_mana(getattr(c.node, "cost", None))
                    for c in unit.effects
                    if tag_of(c.node) == PAID
                ),
                paid_first=_paid_first(tree, unit),
                takes=take_arms(getattr(plotted_from_hand(unit, node), "target", None)),
                done_to=_done_to(tree, unit, node) if name == THEIR_SEARCH else "",
                conditional=_stated_condition(tree, node) or _may_pay(tree, node),
                condition=_condition(unit, node),
                condition_reads=_condition_reads(unit, node),
                asks=_unit_asks(unit, node),
                second_of=second_of(unit, node),
                **{
                    **_record_facts(tree, node),
                    **untapped,
                    # a land found is the finder's gain: they say yes
                    "opponent_decides": name != THEIR_SEARCH and _decided(tree, node),
                },
            )
        )
        if name == DEFENSE and both:
            out[-1] = replace(
                out[-1],
                conditional=False,
                condition="",
                condition_reads=(),
                asks=None,
                branch=(),
            )
    return out


def _paid_first(tree: ConceptTree, unit: AbilityUnit) -> int | None:
    """The firings of a step's "unless you pay {E}" that the card's own entering pays
    (:attr:`EffectEventLink.paid_first`); energy other cards give is in none (decision
    77)."""
    unless = getattr(unit.node, "unless_pay", None)
    ours = tag_of(getattr(unless, "payer", None)) == "Controller"
    if not ours or tag_of(getattr(unless, "cost", None)) != "PayEnergy":
        return None
    asked = energy_asked(unit)
    given = sum(energy_given(u) for u in tree.units if u.trigger_event == "enters")
    return given // asked if asked else None


def _tree_links(tree: ConceptTree) -> tuple[EffectEventLink, ...]:
    links: list[EffectEventLink] = []
    for index, unit in enumerate(tree.units):
        got = _unit_links(tree, index, unit)
        # the use facts and the conservative rule's words, as the tap and mill
        # links carry them (one shared walk, by field name)
        links += cast(
            "list[EffectEventLink]",
            _with_use_facts(tree, unit, cast("list[BoostLink]", got)),
        )
    return (*links, *_storm(tree))


#: Storm: a spell copied once for each other spell cast before it that turn (CR
#: 702.40a).
STORM = "Storm"


def _storm(tree: ConceptTree) -> Iterator[EffectEventLink]:
    """The copies a spell with storm makes of itself as it is cast: its keyword's link,
    how many the turn's other spells (``effect_events_impact._each``)."""
    if STORM in tree.card_keywords:
        yield EffectEventLink(
            card=tree.name,
            verb=STORM,
            delivery="triggered:cast_spell",
            repeatable=False,
            side="yours",
            count=1,
            how_many=FIXED,
            whole=True,
            mana_in=tree.cmc,
            unit=f"{tree.name}|kw:{STORM}",
            ability=f"{tree.name}|kw:{STORM}",
            cast=True,
        )


def effect_event_links(tree: ConceptTree) -> tuple[EffectEventLink, ...]:
    """Every generic event link one tree's text makes. Walked once a tree
    (``reads.memo_on``)."""
    return memo_on(tree, "_xw_effect_event_links", _tree_links)


def plain_use(tree: ConceptTree, index: int, said: object = None) -> EffectEventLink:
    """A link that says nothing but when and how often the unit at ``index`` is used
    (its trigger, its cost, its timing), for the energy a line's uses pay
    (``effect_events_impact.unit_uses``): no family lists it. With ``said``, one of its
    instructions, how often it does that: the condition or the payment it hangs on
    beside."""
    unit = tree.units[index]
    link = replace(_base(tree, index, unit), side="yours")
    if said is not None and (_stated_condition(tree, said) or _may_pay(tree, said)):
        link = replace(link, conditional=True, asks=_unit_asks(unit, said))
    got = _with_use_facts(tree, unit, cast("list[BoostLink]", [link]))
    return cast("EffectEventLink", next(iter(got)))


@card_read("effect_event_links")
def card_effect_event_links(card: dict) -> tuple[EffectEventLink, ...]:
    """:func:`effect_event_links` over every face's tree of ``card``; a link on a
    face the card reaches only by transforming says so (``back_face``, as the tap
    and mill links). Which of them a number counts is the registry's."""
    front = str(card.get("name") or "").split(" // ")[0]
    turned = card.get("layout") in _TURNED_LAYOUTS
    found = []
    for tree in trees_for(dict(card)):
        dropped = dropped_condition_units(card, tree, table()["open"])
        units = {f"{tree.name}|{index}" for index in dropped}
        found += [
            (
                tree,
                replace(link, dropped_condition=True) if link.unit in units else link,
            )
            for link in as_often(effect_event_links(tree), "count")
        ]
    return tuple(
        replace(
            link,
            back_face=True,
            unpriced=tuple(dict.fromkeys((*link.unpriced, "it transforms first"))),
        )
        if turned and tree.name != front
        else link
        for tree, link in found
    )


__all__ = [
    "COUNTED",
    "FIXED",
    "GENERIC",
    "GROUP",
    "UNTAP",
    "WRAPPERS",
    "X_AMOUNT",
    "EffectEventLink",
    "card_effect_event_links",
    "effect_event_links",
    "effect_names",
    "event_name",
    "plain_use",
    "table",
]
