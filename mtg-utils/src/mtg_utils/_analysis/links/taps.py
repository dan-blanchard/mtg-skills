"""The taps family: what a card's text does to an opposing permanent's tapped state,
as FACTS (ADR-0070's amendment "the count of taps"; the owner's decision 67).

A link says for one instruction of one ability: WHAT it does (:attr:`TapLink.verb`:
it TAPS a permanent, it makes permanents ENTER TAPPED, or it KEEPS one DOWN through
an untap step with no tap of its own), WHOM (one permanent, a group, the permanent
an Aura is attached to, each entering one; whose side), how many, whether it is
kept down after the tap and by what (a "doesn't untap during its controller's next
untap step", stun counters, an Aura's lock), and how it is delivered, in the other
families' words: the record and use facts every family's link carries, by name
(``boosts.BoostLink``'s), so the shared use machinery reads it. Nothing here rules
a card in or out (ADR-0070); its number is ``tap_impact.permanents_tapped``.

The rules each verb carries in :attr:`TapLink.rule` (``rules-lookup``):

=============  ==========================================================  ========
verb           what the rules say it does                                  rule
=============  ==========================================================  ========
tap            to tap a permanent is to turn it sideways                   701.26a
keeps_down     a permanent that doesn't untap during its controller's      502.3,
               untap step; a stun counter replaces its next untap          122.1d
enters_tapped  a replacement: the permanent enters the battlefield tapped  614.1d
=============  ==========================================================  ========

Built only from the shared reads: the tap instruction (``reads.settap_state``), its
object (``boosts._object``: the target, or what an "it" names), whose (the
filter's controller by ``reads.controller_side``; an Aura's creature by
``deaths.host_side`` through ``boosts._bearer_side``), its count
(``reads.effect_target_count``, ``effect_takes_any_number``), its narrowing
(``deaths._narrowing``), a replacement's watched object (``valid_card``), the
statics (``reads.iter_static_defs``, ``static_mode_tag``), a rider's duration
(``reads.node_duration``) and the record facts (``boosts._record_facts``), the use
facts (``boosts._with_use_facts``). It reads no clause text, no ``.raw`` and no
``.description``; the lane that taps (``lanes.stax_and_tempo``) is neither cloned
nor called. Out of the family: a tap as a cost (an ability's own payment), the
card tapping itself, but for what follows in its line ("you may tap him. When you
do": :func:`_pays_with_itself`), its own "enters tapped" (another slice), and every
untap.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from itertools import takewhile
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import how_many, terms
from mtg_utils._analysis.links.boosts import (
    PAID_THEN,
    BoostLink,
    _bearer_side,
    _condition,
    _conditions,
    _object,
    _record_facts,
    _unit_asks,
    _with_use_facts,
)
from mtg_utils._analysis.links.choices import Option, option_of
from mtg_utils._analysis.links.deaths import (
    _narrowing,
    ability_key,
    ability_mana,
    granted_use,
)
from mtg_utils._analysis.links.how_often import Event
from mtg_utils._analysis.links.life import _TURNED_LAYOUTS, _unit_way
from mtg_utils._analysis.links.outcomes import Branch
from mtg_utils._analysis.links.supplies import Uses
from mtg_utils._card_ir.crosswalk.reads import (
    ability_cost,
    controller_side,
    counter_kind,
    effect_takes_any_number,
    effect_target_count,
    effect_targets_object,
    effect_targets_x,
    effect_wrapper_field,
    filter_can_name_creature,
    filter_controller,
    filter_core_types,
    fixed_count,
    granted_target_taps,
    iter_nested_granted_bodies,
    iter_static_defs,
    iter_typed_nodes,
    list_field,
    memo_on,
    names_attached_object,
    node_duration,
    or_arms,
    replacement_event_tag,
    settap_state,
    skipped_step,
    static_mode_tag,
    tag_of,
    trigger_def_event,
    trigger_turn_constraint,
    trigger_watched,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Sequence

    from mtg_utils._analysis.links.gates import Gate
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

# ── the verbs and their rules ─────────────────────────────────────────────────────
TAP = "tap"
ENTERS_TAPPED = "enters_tapped"
KEEPS_DOWN = "keeps_down"

#: How a creature handed the tap uses it (:attr:`TapLink.handed`).
AT_WILL = "an activated ability of the creature it is attached to"
ITS_ATTACK = "one attack of the creature handed it for a turn"
RULE_TAP = "701.26a"
RULE_KEPT = "502.3"
RULE_STUN = "122.1d"
RULE_ENTERS = "614.1d"

# ── how a tapped permanent is kept down (:attr:`TapLink.kept_by`) ─────────────────
#: "doesn't untap during its controller's next untap step" (one step)
NEXT_UNTAP = "next_untap"
#: "... for as long as you control <this>" (phase's ``WhileControllingHost``)
WHILE_CONTROLLED = "while_controlled"
#: stun counters (CR 122.1d: each replaces one untap)
STUN = "stun"
#: an Aura's "enchanted permanent doesn't untap"
ATTACHED = "attached"
#: a static that keeps a group down ("Creatures with power 3 or greater don't untap")
STATIC = "static"
#: a skipped untap step
SKIP = "skip"

#: The phase durations of a "doesn't untap" rider, by :attr:`TapLink.kept_by`.
_DURATIONS: dict[str, str] = {
    "UntilNextStepOf": NEXT_UNTAP,
    "WhileControllingHost": WHILE_CONTROLLED,
}
#: An "it" a rider acts on: the tapped object of the same ability.
#: ``TapLink.acts_on`` of "tap it", the event's own object (``terms.acts_on``).
EVENTS_OWN = terms.EVENTS_OWN
_IT: frozenset[str] = frozenset(
    {"ParentTarget", "ParentTargetSlot", "TrackedSet", "TrackedSetFiltered"}
)
#: The narrowing of a filter of tapped permanents (``_narrowing``).
_ALREADY_TAPPED = "Tapped"
#: phase's counter kind of a stun counter (``reads.counter_kind``).
_STUN_KIND = "stun"
#: The sides a filter's controller names (``reads.controller_side``).
_SIDES: dict[str | None, str] = {
    "you": "yours",
    "opponents": "theirs",
    "chosen": "target_player",
}
#: The step a skipped-step effect names when it skips the untap step
#: (``reads.skipped_step``; Empty City Ruse skips combat phases: no lock).
_UNTAP_STEP = "Untap"
#: A controller that is one player's board: a targeted player or opponent, or the
#: defending player ("refers to one specific defending player, not to all of the
#: defending players": the player the creature is attacking, CR 802.2a).
_ONE_PLAYER: frozenset[str] = frozenset(
    {"TargetPlayer", "TargetOpponent", "DefendingPlayer"}
)


class Rider(NamedTuple):
    """One instruction that keeps down what its ability taps."""

    #: Its untap steps, or how many of what :attr:`key` counts.
    steps: int
    #: What multiplies them: X paid in mana (:data:`X_PAID`), the key of a count
    #: (``how_many.key_of``; ONE where none answers), ``""`` for a printed number.
    key: str = ""
    #: It waits on a condition the tap does not state, and what that one asks
    #: (``boosts._unit_asks``).
    conditional: bool = False
    asks: tuple[str, int, bool] | None = None
    #: It is on a chosen few of the group its ability taps, as many as a payment nobody
    #: counts buys ("pay any amount of {E}. If you do, choose up to that many creatures
    #: tapped this way" — Suppression Ray): ONE, at the condition value.
    some: bool = False
    #: It holds for as long as you control the card: its steps are the card's own turns
    #: out after the tap (no Saga: it goes after its last chapter).
    while_out: bool = False
    #: It is on ONE of the several its ability taps, whichever you choose ("put a stun
    #: counter on one of them": the instruction's own ``multi_target`` of one).
    one: bool = False


def chooses_one_of_them(node: object) -> bool:
    """Whether ``node`` chooses one of the targets of the instruction before it."""
    among = getattr(node, "candidate_source", None)
    return (
        tag_of(node) == "ChooseFromZone"
        and "ParentTargets" in (among, tag_of(among))
        and getattr(node, "count", None) == 1
    )


def _one_of_several(unit: AbilityUnit, node: object) -> bool:
    """Whether the instruction ``node`` names its own number of the tapped, one, or one
    of them was chosen for it (phase's ``ChooseFromZone`` among the targets)."""
    before = [c.node for c in takewhile(lambda c: c.node is not node, unit.effects)]
    if before and chooses_one_of_them(before[-1]):
        return True
    several = effect_wrapper_field(unit.node, node, "multi_target")
    most = getattr(several, "max", None)
    return tag_of(most) == "Fixed" and getattr(most, "value", None) == 1


def _of_a_paid_few(unit: AbilityUnit) -> bool:
    """Whether an optional payment of any amount sets how many of the tapped are chosen
    (phase's ``multi_target`` of the event's own amount)."""
    return any(
        tag_of(getattr(getattr(multi, "max", None), "qty", None))
        == "EventContextAmount"
        for node in iter_typed_nodes(unit.node)
        if (multi := getattr(node, "multi_target", None)) is not None
    )


#: :attr:`Rider.key` of an X the spell pays for.
X_PAID = "x"


@dataclass(frozen=True)
class TapLink:
    """One way a card's text taps an opposing permanent, keeps one down or makes
    them enter tapped. Facts, never a verdict."""

    card: str
    #: The rule of the verb (the module docstring's table).
    rule: str
    #: :data:`TAP`, :data:`ENTERS_TAPPED` or :data:`KEEPS_DOWN`.
    verb: str
    #: The untap steps the permanent is kept down after this tap: 1 for a "next
    #: untap step" rider or a "while you control" one, the stun counters' fixed
    #: count, ``None`` where the count is X or counted, ``0`` for none.
    kept: int | None = 0
    #: :data:`NEXT_UNTAP`, :data:`WHILE_CONTROLLED`, :data:`STUN`,
    #: :data:`ATTACHED`, :data:`STATIC`, :data:`SKIP` or ``""``; several joined by
    #: ``+`` ("next_untap+stun").
    kept_by: str = ""
    #: What puts those steps on, one a rider (:class:`Rider`), each with the condition
    #: of its own the tap does not share.
    riders: tuple[Rider, ...] = ()
    #: ``one`` (one permanent it names), ``group`` (each a filter names: the
    #: instruction's scope ``All``), ``bearer`` (the permanent an Aura is
    #: attached to: ``reads.names_attached_object``), ``entering`` (each
    #: permanent a replacement watches enter), ``unknown`` (an "it" the tree names
    #: no object for: ``boosts._object`` gives none).
    who: str = ""
    #: ``theirs`` (an opponent's: Opponent / TargetOpponent / DefendingPlayer),
    #: ``yours``, ``either`` (one permanent of either side), ``each`` (a group of
    #: both sides), ``target_player`` (a target player's: ``reads.controller_side``
    #: ``chosen``), ``""`` (a controller this read cannot place: ``ScopedPlayer``,
    #: "enchanted player"); a bearer's by ``deaths.host_side``.
    side: str = ""
    #: The permanents named are one player's board: a target player's, a target
    #: opponent's or the defending player's (``TargetPlayer``, ``TargetOpponent``,
    #: ``DefendingPlayer``).
    one_player: bool = False
    #: The card types the filter names, each arm of an ``Or``
    #: (``reads.filter_core_types``).
    types: tuple[str, ...] = ()
    #: Whether an arm names creatures (a ``Creature`` or ``Permanent`` arm, or
    #: one naming no card type).
    creature: bool = False
    #: What else the creature arms ask (``deaths._narrowing``'s tokens).
    narrowed: tuple[str, ...] = ()
    #: How many it targets (``reads.effect_target_count``); "any number" is
    #: :attr:`any_number`.
    count: int = 1
    any_number: bool = False
    #: "tap X target creatures": X targets (``reads.effect_targets_x``); the number
    #: reads the X that is paid (:attr:`count` stays 1).
    x_targets: bool = False
    #: Whether the object is a target (``reads.effect_targets_object``).
    targeted: bool = False
    #: The tap is in an ability the card hands out (``reads.granted_target_taps``).
    granted: bool = False
    #: How the creature handed that ability uses it (:func:`_handed`): :data:`AT_WILL`
    #: or :data:`ITS_ATTACK`; ``""`` for any other.
    handed: str = ""
    #: The bearer it taps is one the same card takes control of (a
    #: ``ChangeController`` modification on the attached object).
    stolen: bool = False
    #: Stun counters put on tapped creatures beside the unit's own tap, which no
    #: number counts.
    already_tapped: bool = False
    #: The tap's ability states a condition (:func:`_stated_condition`).
    conditional: bool = False
    #: The ability unit (``<tree name>|<index>``) and its ability key
    #: (``deaths.ability_key``).
    unit: str = ""
    ability: str = ""
    #: On a face the card reaches only by transforming.
    back_face: bool = False
    #: spell | activated | loyalty | triggered:<event> | static | replacement
    #: (``life._unit_way``, the other families' vocabulary).
    delivery: str = ""
    #: Whether the ability can be used again (``life._unit_way``).
    repeatable: bool = False
    #: The mana an activated ability's cost asks each use.
    mana_in: int = 0
    # ── the removal number's names for what ``impact.timed`` reads ──────────────
    #: An Aura's tap of the creature it is put on (``who`` ``bearer``): timed,
    #: as the removal number's ``DeathLink.on_host``.
    on_host: bool = False
    #: ``all`` for a group, ``one`` else (``DeathLink.reach``).
    reach: str = "one"
    #: Another delivery the instruction comes by (``DeathLink.via``): none here.
    via: str = ""
    #: An amount counted off the board (``DeathLink.counted_amount``): none here.
    counted_amount: bool = False
    #: A use's amount in the life family's name (``life_impact.held_back`` reads
    #: it): one instruction a use, never counted off the board.
    amount: int | None = 1
    # ── the use facts (``boosts.BoostLink``'s, by name; ``boosts._with_use_facts``)
    route: str = "tap"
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
    instruction: str = field(default="", compare=False)
    #: The instruction that names the object it acts on (``terms.acts_on``): its own, or
    #: an earlier one's ("that creature"), so two instructions on one creature are known
    #: from two on two.
    acts_on: str = field(default="", compare=False)
    tap: bool = False
    spends_itself: bool = False
    from_hand: bool = False
    mode: int | None = None
    cast: bool = False
    unpriced: tuple[str, ...] = ()
    step: str = ""
    turns: str = ""
    # ── the unit's own facts, as the boost links carry them (``boosts._unit_facts``:
    # the shared walk sets them by name on every link a unit delivers). Facts only:
    # the count of taps reads none of them yet.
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
    #: The mana its card's own arrival asks beside the cast (``gates.beside``: set by
    #: the number).
    beside_cast: tuple[Gate, ...] = ()
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None


# ── the object a tap or a replacement names ──────────────────────────────────────
def _names_creatures(arm: object) -> bool:
    """Whether an arm can name a creature (``reads.filter_can_name_creature``: a
    "noncreature permanent" or an Equipment subtype does not); a filter the read
    cannot place alone (``None``) is read as a creature's, as every arm of no type
    was."""
    return filter_can_name_creature(arm, self_is_creature=False) is not False


def _side(
    arms: tuple[object, ...], unit: AbilityUnit, *, group: bool
) -> tuple[str, bool]:
    """(side, one_player) of the arms' controllers: every arm's one side, else
    ``""``; no controller at all is either side's one permanent or each side's
    group."""
    tags = [filter_controller(arm, unit) for arm in arms]
    one = any(t in _ONE_PLAYER for t in tags)
    if trigger_turn_constraint(unit.node) == "OnlyDuringOpponentsTurn":
        # "that player" of "each opponent's upkeep" is an opponent, that one alone
        one = one or "ScopedPlayer" in tags
        tags = ["Opponent" if t == "ScopedPlayer" else t for t in tags]
    if all(t is None for t in tags):
        return ("each" if group else "either"), False
    sides = {_SIDES.get(controller_side(t)) if t else None for t in tags}
    side = next(iter(sides)) if len(sides) == 1 else None
    return side or "", one


def _creatures_named(filt: object, arms: Sequence[object]) -> tuple[str, ...]:
    """What the creatures a filter names have to be. Of creatures of one kind or
    another ("red or green creature") the one ``Either:`` token the removal links
    write, never both kinds at once; of a filter with an arm that names no creature
    ("artifact or creature") the creature arm's own."""
    named = [arm for arm in arms if _names_creatures(arm)]
    if len(named) > 1 and len(named) == len(arms):
        return _narrowing(filt)
    return tuple(dict.fromkeys(token for arm in named for token in _narrowing(arm)))


def _object_facts(
    tree: ConceptTree, unit: AbilityUnit, obj: object, *, group: bool
) -> dict[str, Any]:
    """who / side / one_player / types / creature / narrowed of a filter."""
    arms = or_arms(obj)
    creature_arms = [arm for arm in arms if _names_creatures(arm)]
    narrowed = _creatures_named(obj, arms)
    types = tuple(dict.fromkeys(t for arm in arms for t in filter_core_types(arm)))
    if names_attached_object(obj):
        return {
            "who": "bearer",
            "side": _bearer_side(tree, obj),
            "on_host": True,
            "types": types,
            "creature": bool(creature_arms),
            "narrowed": tuple(t for t in narrowed if not t.startswith("EnchantedBy")),
        }
    side, one_player = _side(arms, unit, group=group)
    return {
        "who": "group" if group else "one",
        "reach": "all" if group else "one",
        "side": side,
        "one_player": one_player,
        "types": types,
        "creature": bool(creature_arms),
        "narrowed": narrowed,
    }


# ── what keeps a tapped permanent down ───────────────────────────────────────────
def _how_far(node: object) -> tuple[int, str]:
    """(steps, key) of a rider's stun counters (:class:`Rider`): "twice X" is two of
    the X paid; a count no file answers is ONE, a floor."""
    count = cast("Any", getattr(node, "count", None))
    fixed = fixed_count(count, up_to=False)
    if fixed is not None:
        return fixed, ""
    times = 1
    if tag_of(count) == "Multiply":
        times, count = count.factor, count.inner
    qty = getattr(count, "qty", None)
    if tag_of(qty) == "Variable" and getattr(qty, "name", None) == "X":
        return times, X_PAID
    counted = how_many.key_of(qty) or how_many.amount_key(count, (), "")[0]
    return times, counted or how_many.SOME


def _apart(one: tuple[Branch, ...], other: tuple[Branch, ...]) -> bool:
    """Whether two instructions sit in different outcomes of one die or coin."""
    return any(
        a.kind in ("die", "flip") and a.group == b.group and a.arm != b.arm
        for a in one
        for b in other
    )


def _untap_replaced(unit: AbilityUnit, node: object) -> str:
    """How long an effect's "that creature can't become untapped" keeps down what the
    ability tapped (phase's plain replacement of an untap put on the target, its
    duration on the instruction around it), ``""`` for any other effect."""
    stopped = getattr(node, "replacement", None)
    if (
        tag_of(node) != "AddTargetReplacement"
        or stopped is None
        or replacement_event_tag(stopped) != _UNTAP_EVENT
        or getattr(stopped, "execute", None) is not None
        or getattr(stopped, "condition", None) is not None
    ):
        return ""
    around = (n for n in iter_typed_nodes(unit.node) if _effect_of(n) is node)
    lasts = next((node_duration(n) for n in around), None)
    return _DURATIONS.get(lasts or "", "")


def _effect_of(node: object) -> object:
    return getattr(node, "effect", None)


def _asks_whose(unit: AbilityUnit, node: object) -> bool:
    """Whether all an instruction's condition asks is that an opponent controls the
    chosen permanent (Fear of Immobility's "If an opponent controls that creature"): met
    for every permanent of theirs, the side this number counts."""
    asked = next(
        (c for c in _conditions(unit, node) if c is not None and c is not MISSING), None
    )
    parts = list_field(asked, "conditions") if tag_of(asked) == "And" else [asked]
    whose = [part for part in parts if tag_of(part) == "TargetMatchesFilter"]
    others = {tag_of(part) for part in parts} - {"TargetMatchesFilter"}
    return (
        bool(whose)
        and others <= {"HasObjectTarget"}
        and all(map(_an_opponents, (getattr(part, "filter", None) for part in whose)))
    )


def _an_opponents(kind: object) -> bool:
    """Whether a filter names a permanent an opponent controls, and nothing else."""
    return (
        tag_of(kind) == "Typed"
        and getattr(kind, "controller", None) == "Opponent"
        and not list_field(kind, "type_filters")
        and not list_field(kind, "properties")
    )


def _riders(
    tree: ConceptTree, unit: AbilityUnit, tap: object
) -> tuple[tuple[Rider, ...], str, bool]:
    """(the riders on what ``tap`` taps, how they keep it down, whether a duration was
    left unread): a "doesn't untap" sub-effect on the tapped object (one step,
    :data:`_DURATIONS`) and stun counters put on it, one at a time or on each of the
    tapped set (``PutCounterAll``), in the tap's own outcome of a die."""
    out: list[Rider] = []
    by: list[str] = []
    unread = False
    arms = _record_facts(tree, tap).get("branch", ())
    shared = _condition(unit, tap)
    stays = "Saga" not in tree.card_subtypes
    for node in iter_typed_nodes(unit.node):
        tag = tag_of(node)
        if _apart(arms, _record_facts(tree, node).get("branch", ())):
            continue
        if tag == "GenericEffect":
            for static in getattr(node, "static_abilities", None) or ():
                if static_mode_tag(static) == "CantUntap" and (
                    tag_of(getattr(static, "affected", None)) in _IT
                ):
                    how = _DURATIONS.get(node_duration(node) or "", "")
                    by.append(how)
                    unread = unread or not how
                    asked = _condition(unit, node, static)
                    own = bool(asked) and asked != shared
                    reads = _unit_asks(unit, node, static) if own else None
                    held = stays and how == WHILE_CONTROLLED
                    out.append(Rider(1, "", own, reads, while_out=held))
        elif how := _untap_replaced(unit, node):
            by.append(how)
            out.append(Rider(1, while_out=stays and how == WHILE_CONTROLLED))
        elif (
            tag in ("PutCounter", "PutCounterAll")
            and counter_kind(node) == _STUN_KIND
            and tag_of(getattr(node, "target", None)) in _IT | {"Ref"}
        ):
            by.append(STUN)
            asked = _condition(unit, node)
            own = bool(asked) and asked != shared and not _asks_whose(unit, node)
            reads = _unit_asks(unit, node) if own else None
            some = _of_a_paid_few(unit)
            one = _one_of_several(unit, node)
            out.append(Rider(*_how_far(node), own or some, reads, some=some, one=one))
    return tuple(out), "+".join(dict.fromkeys(by)), unread


def _stolen(tree: ConceptTree) -> bool:
    """Whether the card takes control of the permanent it is attached to (a
    static's ``ChangeController`` on the attached object, or the same by a
    designation: ``ChangeControllerToDesignation``, "the monarch controls
    enchanted creature")."""
    return any(
        tag_of(mod) in ("ChangeController", "ChangeControllerToDesignation")
        and names_attached_object(getattr(static, "affected", None))
        for unit in tree.units
        for static in iter_static_defs(unit.node)
        for mod in getattr(static, "modifications", None) or ()
    )


# ── one unit ─────────────────────────────────────────────────────────────────────
def _base(tree: ConceptTree, index: int, unit: AbilityUnit) -> TapLink:
    way = _unit_way(tree, unit)
    paid = ability_cost(getattr(way.ability, "cost", None)) if way.ability else None
    return TapLink(
        card=tree.name,
        rule="",
        verb="",
        delivery=way.delivery,
        repeatable=way.repeatable,
        mana_in=paid.mana if paid else 0,
        unit=f"{tree.name}|{index}",
        ability=ability_key(tree, index, unit),
    )


def _tap_links(tree: ConceptTree, unit: AbilityUnit, base: TapLink) -> list[TapLink]:
    """The unit's taps of a permanent other than the card itself, each with the
    riders that keep it down."""
    granted = {id(node) for node in granted_target_taps(unit.node)}
    stolen = _stolen(tree)
    out: list[TapLink] = []
    for node in iter_typed_nodes(unit.node):
        if tag_of(node) != "SetTapState" or settap_state(node) != "Tap":
            continue
        target = getattr(node, "target", None)
        if tag_of(target) == "SelfRef":
            if _pays_with_itself(tree, unit, node):
                out.append(
                    replace(
                        base,
                        option=option_of(tree, unit, node=node),
                        rule=RULE_TAP,
                        verb=TAP,
                        who="self",
                        side="yours",
                        types=("Creature",),
                        creature=True,
                        **_record_facts(tree, node),
                    )
                )
            continue
        riders, kept_by, unread = _riders(tree, unit, node)
        counted = unread or any(rider.key for rider in riders)
        obj = _object(unit, node)
        group = tag_of(getattr(node, "scope", None)) == "All"
        if obj is None:
            if not kept_by:
                continue  # "tap it" of the card itself (no object, no rider)
            facts: dict[str, Any] = {"who": "unknown"}
        else:
            facts = _object_facts(tree, unit, obj, group=group)
        out.append(
            replace(
                base,
                option=option_of(tree, unit, node=node),
                rule=RULE_TAP,
                verb=TAP,
                kept=None if counted else sum(rider.steps for rider in riders),
                kept_by=kept_by,
                riders=() if unread else riders,
                count=effect_target_count(unit.node, node),
                any_number=effect_takes_any_number(unit.node, node),
                x_targets=effect_targets_x(unit.node, node),
                targeted=obj is not None
                and effect_targets_object(unit.node, node, unit, obj),
                granted=id(node) in granted,
                **(_handed(tree, unit, node) if id(node) in granted else {}),
                stolen=stolen and facts["who"] == "bearer",
                conditional=_stated_condition(tree, node),
                **facts,
                **{
                    **_record_facts(tree, node),
                    "opponent_decides": _decided(tree, node),
                },
            )
        )
    return out


def _pays_with_itself(tree: ConceptTree, unit: AbilityUnit, node: object) -> bool:
    """Whether the tap ``node`` of a creature card itself is one you may make for what
    follows ("you may tap him. When you do", CR 603.12; "you may tap it. If you do",
    118.12)."""
    may = effect_wrapper_field(unit.node, node, "optional") is True
    after = [c.node for c in unit.effects if c.node is not node]
    asks = any(_condition(unit, one, None) in PAID_THEN for one in after)
    return may and asks and tree.is_type("Creature")


def _handed(tree: ConceptTree, unit: AbilityUnit, node: object) -> dict[str, Any]:
    """How the tap ``node`` in an ability the card hands out is used: the activated
    ability of the creature an Equipment or an Aura is attached to (:data:`AT_WILL`:
    Wrench; its uses keep the word of an ability on another permanent, so the number
    counts it once), or the attack trigger a creature of yours has for one
    turn (:data:`ITS_ATTACK`: backup, CR 702.165a: Bola Slinger); ``{}`` for any
    other."""
    for sdef in iter_static_defs(unit.node):
        holder = getattr(sdef, "affected", None)
        for kind, body in iter_nested_granted_bodies(sdef):
            if not any(one is node for one in iter_typed_nodes(body)):
                continue
            if kind == "trigger":
                once = unit.origin == "trigger" and tag_of(holder) == "ParentTarget"
                its = tag_of(trigger_watched(body)) == "SelfRef"
                attack = its and trigger_def_event(body) == "attacks"
                return {"handed": ITS_ATTACK} if once and attack else {}
            use = granted_use(tree, body, str(getattr(body, "kind", "")), holder)
            if use is None:
                return {}
            return {
                "handed": AT_WILL,
                "delivery": "granted:activated",
                "repeatable": True,
                "mana_in": ability_mana(getattr(body, "cost", None)),
                "use_kind": use[0],
                "sick": use[1],
            }
    return {}


def _stated_condition(tree: ConceptTree, node: object) -> bool:
    """Whether a condition gates the tap, on the tap's own terms record
    (``terms.conditional``, as the other families read it): an open condition, or
    an "if you do" after an option or a payment ("you may pay {E}{E}. If you do,
    tap ...", Aetherstorm Roc)."""
    found = terms.site(tree, node)
    if found is None:
        return False
    rec = terms.resolved(found.record, "you")
    site = found if rec is found.record else replace(found, record=rec)
    return terms.conditional(site)


def _may_pay(tree: ConceptTree, node: object) -> bool:
    """Whether the instruction is the "if you do" of a payment its controller may
    decline: a condition here even where the board prices what is paid (Aziza's
    three tapped creatures)."""
    found = terms.site(tree, node)
    after = None if found is None else found.record.after
    return (
        after is not None
        and after.relation == "did"
        and after.waits_on == "payment"
        and after.decider == "you"
    )


def _decided(tree: ConceptTree, node: object) -> bool:
    """Whether another player decides whether the tap happens, on the tap's own
    record read on no share (``terms.decided``): the record facts above are read on
    the controller's share, where "they may tap that permanent" (a triggering
    opponent's option) reads as no other player's."""
    found = terms.site(tree, node)
    return found is not None and terms.decided(found)


def _entering_links(unit: AbilityUnit, base: TapLink) -> list[TapLink]:
    """A replacement that makes permanents other than the card enter tapped: its
    watched object (``valid_card``), executing a tap of the entering one."""
    watched = getattr(unit.node, "valid_card", None)
    if watched is None or tag_of(watched) == "SelfRef":
        return []
    if not replacement_event_tag(unit.node):
        return []
    taps = [
        node
        for node in iter_typed_nodes(unit.node)
        if tag_of(node) == "SetTapState" and settap_state(node) == "Tap"
    ]
    if not taps:
        return []
    arms = or_arms(watched)
    creature_arms = [arm for arm in arms if _names_creatures(arm)]
    side, one_player = _side(arms, unit, group=True)
    return [
        replace(
            base,
            rule=RULE_ENTERS,
            verb=ENTERS_TAPPED,
            who="entering",
            reach="all",
            side=side,
            one_player=one_player,
            types=tuple(
                dict.fromkeys(t for arm in arms for t in filter_core_types(arm))
            ),
            creature=bool(creature_arms),
            narrowed=_creatures_named(watched, arms),
        )
    ]


#: The event of a replacement that stops an untap ("can't become untapped").
_UNTAP_EVENT = "Untap"


def _untap_lock_links(
    tree: ConceptTree, unit: AbilityUnit, base: TapLink
) -> list[TapLink]:
    """A plain replacement of an untap on another permanent, with nothing to do
    instead (no ``execute``, no condition): "enchanted creature can't become
    untapped" (Frozen in Ice, Blossombind), kept down as an Aura's static lock is
    (:func:`_kept_links`)."""
    node = unit.node
    watched = getattr(node, "valid_card", None)
    if (
        replacement_event_tag(node) != _UNTAP_EVENT
        or watched is None
        or tag_of(watched) == "SelfRef"
        or getattr(node, "execute", None) is not None
        or getattr(node, "condition", None) is not None
    ):
        return []
    attached = names_attached_object(watched)
    return [
        replace(
            base,
            rule=RULE_KEPT,
            verb=KEEPS_DOWN,
            kept=None,
            kept_by=ATTACHED if attached else STATIC,
            stolen=attached and _stolen(tree),
            **_object_facts(tree, unit, watched, group=not attached),
        )
    ]


def _kept_links(
    tree: ConceptTree, unit: AbilityUnit, base: TapLink, taps: list[TapLink]
) -> list[TapLink]:
    """What keeps a permanent down with no tap of the unit's own: a top-level
    "doesn't untap" static on another permanent (an Aura's on its creature,
    :data:`ATTACHED`; else :data:`STATIC`), stun counters put on no tapped object,
    a skipped untap step."""
    out: list[TapLink] = []
    for static in iter_static_defs(unit.node):
        if static is not unit.node or static_mode_tag(static) != "CantUntap":
            continue
        affected = getattr(static, "affected", None)
        if affected is None or tag_of(affected) == "SelfRef":
            continue
        attached = names_attached_object(affected)
        facts = (
            _object_facts(tree, unit, affected, group=False)
            if attached
            else _object_facts(tree, unit, affected, group=True)
        )
        out.append(
            replace(
                base,
                rule=RULE_KEPT,
                verb=KEEPS_DOWN,
                kept=None,
                kept_by=ATTACHED if attached else STATIC,
                stolen=attached and _stolen(tree),
                **facts,
            )
        )
    for node in iter_typed_nodes(unit.node):
        tag = tag_of(node)
        stun = tag == "PutCounter" and counter_kind(node) == _STUN_KIND
        target = tag_of(getattr(node, "target", None))
        # a stun counter on the card itself is its own drawback (out)
        if taps:
            # beside a tap of the unit's own, the counters put on a creature that is
            # tapped already, which the tap's link does not hold
            obj = getattr(node, "target", None)
            stun = stun and tag_of(obj) == "Typed"
            stun = stun and _ALREADY_TAPPED in _object_facts(
                tree, unit, obj, group=False
            ).get("narrowed", ())
            if not stun:
                continue
        if stun and target not in _IT | {"Ref", "SelfRef"}:
            obj = getattr(node, "target", None)
            facts = (
                _object_facts(tree, unit, obj, group=False)
                if tag_of(obj) == "Typed"
                else {"who": "one"}
            )
            out.append(
                replace(
                    base,
                    option=option_of(tree, unit, node=node),
                    rule=RULE_STUN,
                    verb=KEEPS_DOWN,
                    kept=fixed_count(getattr(node, "count", None), up_to=False),
                    kept_by=STUN,
                    already_tapped=bool(taps),
                    **facts,
                )
            )
        elif tag == "SkipNextStep" and skipped_step(node) == _UNTAP_STEP:
            out.append(
                replace(
                    base,
                    option=option_of(tree, unit, node=node),
                    rule=RULE_KEPT,
                    verb=KEEPS_DOWN,
                    kept=1,
                    kept_by=SKIP,
                    who="one",
                )
            )
    return out


def _unit_links(tree: ConceptTree, index: int, unit: AbilityUnit) -> list[TapLink]:
    base = _base(tree, index, unit)
    if unit.origin == "replacement":
        return [*_entering_links(unit, base), *_untap_lock_links(tree, unit, base)]
    taps = _tap_links(tree, unit, base)
    return [*taps, *_kept_links(tree, unit, base, taps)]


def _tree_links(tree: ConceptTree) -> tuple[TapLink, ...]:
    links: list[TapLink] = []
    for index, unit in enumerate(tree.units):
        got = _unit_links(tree, index, unit)
        # the use facts and the conservative rule's words, as the boost links
        # carry them (one shared walk: ``boosts._with_use_facts`` reads the
        # use-fact fields by name, which a tap link carries)
        links += cast(
            "list[TapLink]",
            _with_use_facts(tree, unit, cast("list[BoostLink]", got)),
        )
    return tuple(links)


def tap_links(tree: ConceptTree) -> tuple[TapLink, ...]:
    """Every tap link one tree's text makes. Walked once a tree
    (``reads.memo_on``)."""
    return memo_on(tree, "_xw_tap_links", _tree_links)


@card_read("tap_links")
def card_tap_links(card: dict) -> tuple[TapLink, ...]:
    """:func:`tap_links` over every face's tree of ``card``; a link on a face the
    card reaches only by transforming says so (``back_face``, as the boost links)."""
    front = str(card.get("name") or "").split(" // ")[0]
    turned = card.get("layout") in _TURNED_LAYOUTS
    return tuple(
        replace(
            link,
            back_face=True,
            unpriced=tuple(dict.fromkeys((*link.unpriced, "it transforms first"))),
        )
        if turned and tree.name != front
        else link
        for tree in trees_for(dict(card))
        for link in tap_links(tree)
    )


__all__ = [
    "ATTACHED",
    "ENTERS_TAPPED",
    "KEEPS_DOWN",
    "NEXT_UNTAP",
    "SKIP",
    "STATIC",
    "STUN",
    "TAP",
    "WHILE_CONTROLLED",
    "TapLink",
    "card_tap_links",
    "tap_links",
]
