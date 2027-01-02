"""The boost family: every way a card's own text changes a creature's body, as FACTS.

CR 122.1a: "A +X/+Y counter on a creature ... adds X to that object's power and Y to
that object's toughness. Similarly, -X/-Y counters subtract from power and
toughness." CR 122.1b: "A keyword counter on a permanent ... causes that object to
gain that keyword." CR 613.4c (layer 7c): "Effects and counters that modify power
and/or toughness (but don't set power and/or toughness to a specific number or
value) are applied." CR 613.1f (layer 6): "Ability-adding effects, keyword counters
... are applied." CR 611.2a: a continuous effect from a resolving spell or ability
"lasts as long as stated by the spell or ability creating it (such as 'until end of
turn')". CR 701.3a: to attach an Aura or Equipment "means to take it from where it
currently is and put it onto that object"; CR 702.6a: "Equip [cost]" means "[Cost]:
Attach this permanent to target creature you control. Activate only as a sorcery."
CR 614.1c: "[This permanent] enters with ..." is a replacement effect.

* :func:`boost_links` — one :class:`BoostLink` per instruction or static of one tree
  that changes a creature's power or toughness or grants it a keyword: WHAT (the
  amounts, fixed, X with its sign, counted, or multiplied by a doubling, CR 701.10b /
  701.10e; the counter kind and count; the keywords), HOW IT
  IS HELD (a counter, while the source stays, while attached, until end of turn,
  perpetual), WHO (the card, one creature it chooses, a group, the creature it is
  attached to, and whose: yours, theirs, each side's, either), and how it is
  DELIVERED (the vocabulary the other families use: ``deaths.unit_delivery``).
* :func:`left_out` — what is near a boost and is NOT one, each with its reason: a
  counter that changes no power or toughness, counters on a token the same ability
  makes, counters on a land the same ability animates, a noncreature's counter its own
  static counts, a granted mana ability, an Aura on a land.
* :func:`card_boost_links` / :func:`card_left_out` — the same over every face.

Facts, never a verdict (ADR-0070): no number reads these links yet, and no lane is
switched to them; the boost lanes (``lanes/boosts.py``) read the same shared walks
(``crosswalk.boosts``). A clause phase leaves unparsed is a link with
:attr:`BoostLink.parked` and no other fact: it is closed in the tree, never here.
"""

from __future__ import annotations

import dataclasses
import functools
import json
from collections import Counter
from dataclasses import dataclass, replace
from itertools import pairwise
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import (
    aimed,
    grown,
    having,
    holds,
    how_many,
    how_often,
    legacy,
    rare_conditions,
    terms,
)
from mtg_utils._analysis.links.choices import (
    Option,
    as_often,
    of_its_half,
    option_of,
    whose_creature,
)
from mtg_utils._analysis.links.deaths import (
    USE_FACTS,
    _narrowing,
    ability_blockers,
    ability_key,
    card_blockers,
    delivery_blockers,
    energy_curve,
    energy_others,
    host_side,
    removes_own_counters,
    unit_delivery,
    unit_use_facts,
)
from mtg_utils._analysis.links.deaths import ability_cost as walker_cost
from mtg_utils._analysis.links.deaths import ability_mana as walker_mana
from mtg_utils._analysis.links.holds import (
    buried_kind,
    filter_arms,
    kind_held,
    turn_asks,
)
from mtg_utils._analysis.links.how_often import Event
from mtg_utils._analysis.links.life import _TURNED_LAYOUTS, _unit_way
from mtg_utils._analysis.links.outcomes import Branch
from mtg_utils._analysis.links.supplies import (
    Refill,
    Uses,
    add_spends,
    counted_counter_uses,
    fewer_uses,
)
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.crosswalk.boosts import (
    MADE_TOKEN,
    boost_recipient,
    chosen_target,
    controller_reach,
    counter_pt,
    counter_raises,
    feeds_own_static,
    generic_effect_boosts,
    in_delayed_trigger,
    named_object,
    object_recipient,
)
from mtg_utils._card_ir.crosswalk.reads import (
    ABILITY_GRANT_MOD_TAGS,
    ANAPHORIC,
    OBJECT_FILTER_TAGS,
    PROTECTIVE_KEYWORDS,
    ability_cost,
    acts_on_a_group,
    at_instant_speed,
    attachment_kinds,
    attacking_player_side,
    bought_with_a_card,
    chosen_filter,
    chosen_x_sign,
    condition_reads,
    counter_keyword,
    counter_kind,
    counter_kind_any,
    damage_from_toughness,
    delayed_trigger_conditions,
    earthbend_effects,
    effect_arms,
    effect_owner_duration,
    effect_owner_rebinds_kind,
    effect_reflexive_condition,
    effect_target_count,
    effect_targets,
    effect_wrapper_field,
    entered_this_turn,
    filter_can_name_creature,
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_predicates,
    filter_subtypes,
    find_owner_wrapper,
    fixed_count,
    gating_wrappers,
    group_grant_statics,
    has_variable_target_count,
    iter_cost_leaves,
    iter_granted_triggers,
    iter_static_defs,
    iter_typed_nodes,
    list_field,
    memo_on,
    mod_keyword_name,
    names_a_targeted_player,
    names_attached_object,
    negative_pt_field,
    node_duration,
    normalised_keyword_name,
    permanents_given_up,
    pt_mod_signs,
    set_it_names,
    settap_state,
    static_mode_tag,
    tag_of,
    trigger_constraint_comparator,
    trigger_constraint_n,
    trigger_constraint_tag,
    trigger_counter_filter,
    trigger_def_event,
    trigger_gates,
    triggers_once_an_object,
    waits_for_a_nth_counter,
    watches_its_bearer_leave,
    watches_itself,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.paid_costs import ANY_NUMBER
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from mtg_utils._analysis.links.gates import Gate
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import (
        AbilityUnit,
        ConceptNode,
        ConceptTree,
    )
    from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode

#: The rules a link rests on (looked up with ``rules-lookup``).
#: The triggers of a Case that need no solving: it enters, or is turned face up.
UNSOLVED = ("triggered:enters", "triggered:turnfaceup")
#: phase's tag for an effect that hands out a static.
GENERIC = "GenericEffect"
RULE_COUNTER = "CR 122.1a"
RULE_KEYWORD_COUNTER = "CR 122.1b"
RULE_PT = "CR 613.4c"
RULE_KEYWORD = "CR 613.1f"
RULE_ATTACH = "CR 701.3a"
RULE_TOKEN = "CR 111.10"  # a predefined token's characteristics (a Role: 111.10m)
#: What names the creature the same ability made (phase's targets).
_MADE = frozenset({"LastCreated", "AmassedArmy"})
#: The effects that make a face-down 2/2 (CR 701.40a, 701.58a, 701.62a; 708.2a).
_FACE_DOWN = frozenset({"Manifest", "ManifestDread", "Cloak"})
_FACE_DOWN_SIZE = (2, 2)

#: How a boost is held (:attr:`BoostLink.held`).
COUNTER = "counter"  # stays with the creature (CR 122.1a)
STATIC = "static"  # while the source stays (a static; "for as long as")
ATTACHED = "attached"  # while the Aura or Equipment is attached
#: :attr:`BoostLink.moves` of what the card itself wears.
WORN = "worn"
TURN = "turn"  # until end of turn (CR 514.2)
NEXT_TURN = "next turn"  # until your next turn, or the next turn
PERPETUAL = "perpetual"  # a digital-only perpetual change
LASTING = "lasting"  # a resolving effect with no stated duration (CR 611.2a)
#: The tree gives no duration where one belongs: an effect a delayed triggered
#: ability does (CR 603.7: the delayed trigger's own life — "until your next turn,
#: whenever …" — is not its effect's; Harald Unites the Elves' "-1/-1 until end of
#: turn"), or a pump or doubling phase writes with none (enlist's "+X/+0 until end of
#: turn", CR 702.154a; phase writes a lasting change as ``Permanent``). No number
#: sizes it.
UNREAD = "unread"
#: Enlist's own trigger (CR 702.154a), its power added counted by the helper's.
ENLISTED = "triggered:enlisted"
#: phase's durations (``reads.node_duration``'s tags), by how the boost is held:
#: the turn (CR 514.2), by the next turn or step, while its source stays ("for as
#: long as"), or no end (CR 611.2a: "If no duration is stated, it lasts until the
#: end of the game"). Any other tag is kept as phase writes it.
_DURATIONS: dict[str, str] = {
    "UntilEndOfTurn": TURN,
    "UntilYourNextTurn": NEXT_TURN,
    "UntilNextTurn": NEXT_TURN,
    "UntilNextTurnOf": NEXT_TURN,
    "UntilControllersNextTurn": NEXT_TURN,
    "UntilEndOfNextTurnOf": NEXT_TURN,
    "UntilNextStepOf": NEXT_TURN,
    "UntilHostLeavesPlay": STATIC,
    "WhileHostOnBattlefield": STATIC,
    "WhileControllingHost": STATIC,
    "Permanent": LASTING,
}
ONE_TURN: frozenset[str] = frozenset({TURN, NEXT_TURN})

#: The P/T modifications (phase's tags) and the stat each changes.
_PT_MODS: dict[str, str] = {
    "AddPower": "power",
    "AddToughness": "toughness",
    "AddDynamicPower": "power",
    "AddDynamicToughness": "toughness",
}
#: The counter placements a boost link reads (``place_counter`` concepts).
_PLACEMENTS: frozenset[str] = frozenset(
    {"PutCounter", "PutCounterAll", "MoveCounters", "AddPendingETBCounters"}
)
_PUMPS: frozenset[str] = frozenset({"Pump", "PumpAll"})
#: Doubling power and toughness (CR 701.10b: "Doubling a creature's power and
#: toughness gives it +X/+Y, where X is its power and Y is its toughness"), and
#: doubling counters (CR 701.10e: "give that player or permanent as many of those
#: counters as that player or permanent already has").
_DOUBLE_PT: frozenset[str] = frozenset({"DoublePT", "DoublePTAll"})
_MULTIPLY_COUNTER = "MultiplyCounter"
RULE_DOUBLE_PT = "CR 701.10b"
RULE_DOUBLE_COUNTERS = "CR 701.10e"
#: A permanent of these subtypes can attach itself to a creature (CR 301.5: an
#: Equipment; CR 303.4: an Aura).
_ATTACHERS: frozenset[str] = frozenset({"Equipment", "Aura"})
#: How an amount is given where it multiplies what is there (:attr:`BoostLink.amount`).
MULTIPLIED = "multiplied"
#: The target tags that name an object by a description of their own, as
#: "target [something]" does (CR 115.1a), or "any target" (CR 115.4).
_TARGET_DESCRIPTIONS: frozenset[str] = OBJECT_FILTER_TAGS | {"Any"}
#: A variable number of targets is two or more (CR 601.2c's "up to two").
_VARIABLE_TARGETS = 2
_IT: frozenset[str] = frozenset({"ParentTarget", "ParentTargetSlot"})

# ── what is left out, and why (each pinned by a test) ─────────────────────────────
#: A counter that changes neither power nor toughness nor grants a keyword (charge,
#: loyalty, quest, time, stun ...): CR 122.1a covers +X/+Y counters only.
NOT_A_BODY_COUNTER = "a counter that changes no power or toughness (CR 122.1a)"
#: Counters on a token the same ability makes, where no one size is printed for it (an
#: army, a die, a choice of makers) or the counter raises nothing: left to the token's
#: count (``impact.bodies``). Any other is a boost of that token
#: (:attr:`BoostLink.on_made`): the count says one token, never its size.
TOKEN_COUNTERS = "counters on a token the same ability makes: the token count's"
#: A -1/-1 counter that can land on a creature of yours: the leave family's kill
#: (``deaths._shrinks``) or a drawback, never a boost.
MINUS_COUNTER = "a -1/-1 counter that can land on yours: the leave family's"
#: Counters on a land the same ability animates: earthbend's (Dan's ruling,
#: 2026-11-27), and the same shape written out (Nissa, Who Shakes the World's "Put
#: three +1/+1 counters on up to one target noncreature land you control … It
#: becomes a 0/0 Elemental creature"): the land's body is the counters
#: (:func:`animated_land`).
EARTHBEND = "counters on a land the same ability animates (earthbend's included)"
#: A counter on a noncreature card that its own static counts or is conditioned on
#: (Comforting Counsel's growth counters, Banner of Kinship's fellowship counters):
#: the static's link holds the boost; the counter changes no creature's body.
COUNTED_BY_ITS_STATIC = (
    "a counter on a noncreature that its own static counts: the static's link"
)
#: A placement of each kind already there (Quarry Hauler): no kind of its own.
EACH_KIND = "a counter of each kind already there: no kind of its own"
#: A mana ability granted to a creature or a land: the mana family's.
MANA_GRANT = "a mana ability granted: the mana family's"
#: A change or grant that lands on no creature: a card in a graveyard, a spell, a
#: noncreature, a player (``_no_creature``).
NO_CREATURE = "lands on no creature (a card, a spell, a noncreature, a player)"
#: An Aura whose enchant restriction is a land (Utopia Sprawl's mana, Ossification's
#: exile): no creature's body.
LAND_AURA = "an Aura on a land: no creature's body (the mana or the leave family's)"
#: Endure on another permanent than the card ("it endures X" on the creature that
#: entered): whose body takes the counters is unread (the quick pass, batch A1).
ENDURE_OTHER = "endure on another permanent: unread"

# ── the keyword actions and the keyword the quick pass reads (batch A1) ───────────
#: The keyword actions that put +1/+1 counters on the permanent itself, each with its
#: rule and the field holding its N: adapt (CR 701.46a: "If this permanent has no
#: +1/+1 counters on it, put N +1/+1 counters on it") and endure (CR 701.63a: "that
#: permanent's controller creates an N/N white Spirit creature token unless they put N
#: +1/+1 counters on that permanent": its counter arm; the token arm is unread).
SELF_COUNTER_ACTIONS: dict[str, tuple[str, str]] = {
    "Adapt": ("CR 701.46a", "count"),
    "Endure": ("CR 701.63a", "amount"),
    "Monstrosity": ("CR 701.37a", "count"),
    "Renown": ("CR 702.112a", "count"),
}
#: Adapt's verb: its counters go on only while the permanent has none (CR 701.46a), so
#: a second use does nothing while they stay: one use a game (:func:`_action_link`).
ADAPT = "Adapt"
#: Monstrosity's verb: once a permanent is monstrous a second use does nothing (CR
#: 701.37a).
MONSTROSITY = "Monstrosity"
#: Renown's: once the creature is renowned its trigger's condition fails (CR 702.112a).
RENOWN = "Renown"
#: The keyword actions that put one +1/+1 counter where the card they show or discard is
#: no land, each with its rule: explore (CR 701.44a: a land card revealed goes into the
#: hand, "Otherwise, that player puts a +1/+1 counter on the exploring permanent") and
#: connive (CR 701.50a: "If a nonland card is discarded this way, that player puts a
#: +1/+1 counter on the conniving permanent"). The share is the number's
#: alone (how often such a card is no land), never a condition on the link.
BY_A_CARD: dict[str, str] = {
    "Explore": "CR 701.44a",
    "ExploreAll": "CR 701.44a",
    "Connive": "CR 701.50a",
}
#: What names the creature an explore is told of: phase's ``Explore`` carries no object
#: of its own; the step before it does ("target creature you control explores").
_NAMED_BEFORE = "TargetOnly"
#: "If a creature you control would explore, instead you scry 1, then that creature
#: explores" (Twists and Turns; Leader, Super-Genius's connive): the counter is the
#: explore's that was coming anyway.
HANDED_ON = "an explore or a connive a replacement hands on: no counter of its own"
#: The +1/+1 counter, in phase's spelling.
P1P1 = "P1P1"
#: Prowess (CR 702.108a: "Whenever you cast a noncreature spell, this creature gets
#: +1/+1 until end of turn"): phase types it as the printed keyword alone, with no
#: trigger node, so its link is built from the keyword (:func:`_keyword_links`).
PROWESS = "Prowess"
RULE_PROWESS = "CR 702.108a"
#: Prowess's trigger event, as ``deaths.unit_delivery`` names a typed cast trigger's.
PROWESS_DELIVERY = "triggered:cast_spell"
_PROWESS = "prowess"


@dataclass(frozen=True)
class BoostLink:
    """One way a card's text changes a creature's power or toughness, or grants it a
    keyword. Facts, never a verdict."""

    card: str
    rule: str
    #: phase's tag of the instruction or modification site: ``PutCounter``,
    #: ``PutCounterAll``, ``MoveCounters``, ``AddPendingETBCounters``, ``Pump``,
    #: ``PumpAll``, ``GenericEffect``, ``Continuous`` (a static ability),
    #: ``Attach``, or a granted ability's (``GrantTrigger`` / ``GrantAbility``).
    verb: str
    #: The change to power and toughness: for a counter, what ONE counter adds
    #: (CR 122.1a); else the change itself. ``None`` where it is X or counted.
    power: int | None = 0
    toughness: int | None = 0
    #: How the amount (the counters' count, or the P/T change) is given: ``fixed``,
    #: ``x`` (the X its spell or ability was cast or activated with), ``counted``
    #: (a count of something), :data:`MULTIPLIED` (what is there, doubled or more:
    #: :attr:`factor`), ``""`` for none (a keyword grant alone).
    amount: str = ""
    #: Where :attr:`amount` is :data:`MULTIPLIED`: the factor (2 for a doubling, CR
    #: 701.10b / 701.10e); a doubled power gains its power (+X/+0), doubled counters
    #: as many again. ``0`` otherwise.
    factor: int = 0
    #: The counter kind in phase's spelling (``P1P1``, ``Flying``), ``""`` for none.
    counter: str = ""
    #: The sign of X in power and in toughness where the change is the X its spell
    #: or ability was cast or activated with (``reads.chosen_x_sign``): ``(-1, -1)``
    #: for "-X/-X" (Toxic Deluge), ``(1, 0)`` for "+X/+0"; ``0`` where that stat is
    #: no X. A shrink by X is a shrink.
    x_signs: tuple[int, int] = (0, 0)
    #: A counted change that lowers ("-1/-1 for each Desert"): phase's negative
    #: factor, which neither ``power`` nor ``toughness`` holds.
    lowered_count: bool = False
    #: How many counters, where :attr:`amount` is ``fixed``; else ``None``.
    count: int | None = None
    #: Where :attr:`amount` is ``counted``: what it counts where a board carries
    #: it (``mana._counts`` with ``others``: ``creatures``, ``creatures:others``,
    #: ``lands``, ``basic:<T>``, ``tribe``, ``theirs:<types>``, ``their_hand``,
    #: ``power:yours`` / ``power:all``, ``devotion``, ``colours``), read only
    #: where the amount is a plain reference to that count and nothing else
    #: changes the stat; ``""`` otherwise.
    counts: str = ""
    #: The change ONE of :attr:`counts` makes, (power, toughness): a counter's
    #: own (CR 122.1a), else 1 for each stat the count raises ("+1/+0 for each":
    #: ``(1, 0)``); ``(0, 0)`` where :attr:`counts` is ``""``.
    count_per: tuple[int, int] = (0, 0)
    #: Whether :attr:`counts` is the first of several counts a static adds up ("for each
    #: Artificer you control and each Artificer card in your graveyard"): a floor.
    first_of_a_sum: bool = False
    #: The keywords granted (folded: ``reads.normalised_keyword_name``), a keyword
    #: counter's included (CR 122.1b).
    keywords: tuple[str, ...] = ()
    #: How it is held: :data:`COUNTER`, :data:`STATIC`, :data:`ATTACHED`,
    #: :data:`TURN`, :data:`NEXT_TURN`, :data:`PERPETUAL`, :data:`LASTING`,
    #: :data:`UNREAD` (the tree gives none where one belongs: no number sizes it).
    held: str = ""
    #: phase's duration tag, ``""`` for none.
    duration: str = ""
    #: Who receives it: ``self`` (the card), ``one`` (one creature it names or
    #: chooses), ``group`` (each creature a filter names), ``bearer`` (the creature
    #: the Aura or Equipment is attached to), ``unknown`` (the tree names none).
    who: str = ""
    #: Whose: ``yours``, ``theirs`` (only an opponent's: a shrink or a gift),
    #: ``each`` (a group of both sides: Bad Moon; its parts kept apart),
    #: ``either`` (one creature of either side, its controller's pick),
    #: ``""`` unknown.
    side: str = ""
    #: What else the filter asks (``deaths._narrowing``'s tokens: ``Another``,
    #: ``Subtype:Human``, ``Token`` ...), as the tree gives it.
    narrowed: tuple[str, ...] = ()
    #: What the creature the card is attached to has to be ("as long as equipped
    #: creature is a Human"): the same tokens, on a ``bearer``'s line only.
    bearer_is: tuple[str, ...] = ()
    #: Whether the group leaves the card itself out ("Other creatures you control":
    #: phase's ``Another``; ``deaths._narrowing`` drops it).
    others: bool = False
    #: The one kind of a group whose filter names several creature types ("other
    #: Spiders, Boars, Bats ..."): ``Either:Subtype:...``, as ``having`` writes it;
    #: the link holds one of its arms. ``""`` for any other group.
    line_kind: str = ""
    #: Whether the one creature is chosen as a TARGET as the ability is put on the
    #: stack (``crosswalk.chosen_target``: never a choice made on resolution, an
    #: attached object, or an opponent's creature only); the owner's decision 32:
    #: a counter on "target creature you control" goes on an average creature.
    targeted: bool = False
    #: spell | activated | loyalty | triggered:<event> | static | replacement |
    #: on_resolution | keyword | granted:trigger | granted:ability
    #: (``deaths.unit_delivery``, the other families' vocabulary).
    delivery: str = ""
    #: Whether the ability can be used again (``life._unit_way``).
    repeatable: bool = False
    #: A replacement "enters with" counters (CR 614.1c): on the card itself, its
    #: OWN body's size (the body family's printed size never holds it).
    enters_with: bool = False
    #: For a doubling (:data:`MULTIPLIED`): the +1/+1 counters what it doubles came
    #: with, where the card itself makes that thing (an Incubator token, CR 701.53a).
    came_with: int = 0
    #: An ability the card hands out does it (Sunbond's "Enchanted creature has
    #: 'Whenever you gain life, put that many +1/+1 counters on this creature'").
    granted: bool = False
    #: What the trigger its line hands to the creature the card is on waits for
    #: (``life.LifeLink.given_event``), where the boost is that trigger's.
    given_event: Event | None = None
    #: That ability triggers as a counter is put on its holder and puts one more of the
    #: kind on it (:func:`_one_more`).
    one_more: bool = False
    #: For an ``Attach``: ``itself`` (the card attaches itself: equip, or its own
    #: trigger's "attach it to" — Embercleave, :func:`_attaches_itself`; its bearer
    #: boosts are copied onto this link from the card's own statics), ``another``
    #: (another Aura or Equipment, whose boosts are not this card's) or :data:`WORN`.
    moves: str = ""
    #: The kind of it (a key of ``having.PERMANENTS``) where that is one you must have
    #: ("target Equipment you control"); ``""`` for one the line puts in or its event
    #: names.
    moves_kind: str = ""
    #: An ``Attach`` onto a player ("attached to target opponent": a Curse, CR 303.4).
    onto_player: bool = False
    #: A static's condition, or a wrapper's ("as long as", an intervening if).
    conditional: bool = False
    #: That condition's signature (``terms.condition_leaf``: ``Not(SourceIsTapped)``),
    #: ``""`` with none: what the quick pass reads of its kind (``quick_pass.admits``).
    condition: str = ""
    #: What that condition reads, off the typed tree (``reads.condition_reads``:
    #: another zone, an opponent's state, a creature subtype, a high count, a cap,
    #: a keyword of an exiled card) and, of a static, its exclusive "otherwise"
    #: arm (:data:`EXCLUSIVE_ARM`): the quick pass's OUT kinds, as (kind, number).
    condition_reads: tuple[tuple[str, int], ...] = ()
    #: What that condition asks you to HAVE on the battlefield, where it asks that and
    #: nothing else: (the kind, how many, whether the card itself is left out), the
    #: kind as :mod:`having` names it; ``None`` for any other condition.
    asks: tuple[str, int, bool] | None = None
    #: The same of a condition on what the ability's own line has just done, which no
    #: board answers alone (``rare_conditions.of_its_own_line``).
    line_asks: tuple[str, int, bool] | None = None
    #: The kind whose second entering in a turn the effect waits for ("If this is the
    #: second time this ability has resolved this turn": ``draws.DrawLink.second_of``).
    second_of: str = ""
    #: The mana an activated ability's cost asks each use (an equip's).
    mana_in: int = 0
    #: An activated ability's ``{X}`` symbols and the rest of its mana (X counting
    #: 0); 0 where its cost holds no X.
    x_symbols: int = 0
    x_other: int = 0
    #: A clause phase left unparsed (a recovered node): no other fact is read.
    parked: bool = False
    #: The ability unit (``<tree name>|<index>``) and its ability key
    #: (``deaths.ability_key``).
    unit: str = ""
    ability: str = ""
    #: On a face the card reaches only by transforming.
    back_face: bool = False
    #: The card makes an Aura or Equipment token (a Role: CR 111.10m's Royal Role,
    #: "Enchanted creature gets +1/+1 and has ward {1}") whose OWN text does what it
    #: does to the creature it is attached to: no static of the CARD's, so every
    #: reader of the card's own statics leaves it (what it does: ``token``).
    token_unread: bool = False
    #: What such a token is, where its text is read (batch B4): ``Equipment`` (its
    #: statics are on phase's ``Token`` node), or the name of a token the rules define
    #: (``data/rule_tokens.json``, CR 111.10: a Role, a Mutagen); its P/T and keywords
    #: are the link's own. ``""``: unread.
    token: str = ""
    #: An Equipment token's own equip cost, and whether its maker attaches it.
    token_equip: int = 0
    token_attached: bool = False
    #: On an attach of the card itself to the creature the same ability makes: that
    #: creature's printed power and toughness (living weapon's 0/0, CR 702.92a; job
    #: select's 1/1, CR 702.182a; For Mirrodin!'s 2/2, CR 702.163a; an Army's counters,
    #: CR 701.47a; a face-down 2/2, CR 708.2a).
    first_bearer: tuple[int, int] | None = None
    #: The share of a die's rows that attach the card to it (CR 706.2); 1 with no die.
    bearer_chance: float = 1.0
    #: On +1/+1 counters put on the tokens the same ability just made (phase's
    #: ``LastCreated``): their printed power and toughness, and how many were made
    #: ("create a 0/0 ... Fractal creature token. Put three +1/+1 counters on it").
    on_made: tuple[int, int, int] | None = None
    #: On a grant: whether it names the tokens the same ability just made ("They gain
    #: haste until end of turn"), of whatever size and number; on a Role made for each
    #: of a group: whether the ability made a token first, which may be of the group.
    to_made: bool = False
    #: Whether that creature is made only if you pay (Elven Bow, Valkyrie's Sword).
    bearer_paid: bool = False
    #: A counter on the card itself where a cost or an effect of the card's own
    #: removes counters of that kind (or of any kind) from it
    #: (``deaths.removes_own_counters``: Triskelion's "Remove a +1/+1 counter from
    #: this creature: ..."): the same counters are spent and kept, so no number
    #: sizes their stay (G210).
    spends_own_counters: bool = False
    #: Whether every one of them is a number its ability's cost takes off
    #: (:func:`_taken_off_at_a_price`): ``prices`` charges those a use, so what a line
    #: puts on is read whole.
    counters_priced: bool = False
    #: An attachment's own boost whose granted ability sacrifices the attachment
    #: (Sunfire Torch): it ends with the one use.
    spent: bool = False
    # ── the ability's own facts (slice B4): what the units holding the link's
    # ability key say, the same on every link of that ability ─────────────────────
    #: The most creatures the ability targets: over each unit's effects whose
    #: target is an object by a description of its own (a filter or "any target",
    #: CR 115.1a, 115.4) and a target (``reads.effect_targets``), the count each
    #: chooses (``reads.effect_target_count``), at least two where the owning
    #: ability's count is variable (``reads.has_variable_target_count``: "up to
    #: two target creatures", CR 601.2c); the largest over the units holding the
    #: key; 0 where none targets.
    targets: int = 0
    #: The most creatures ONE effect of the ability's units chooses as targets
    #: (not added up).
    chosen_by_one: int = 0
    #: The creatures ONE placement, pump or grant is put on EACH of ("on each of up to
    #: two target creatures", "up to two target creatures each get +1/+0": Coordinated
    #: Assault), never the targets of its ability's other instructions
    #: (:attr:`targets`); 1 for any other link, and for counters divided
    #: among their targets (``distribute``, CR 601.2d: ``count`` is what they share).
    each_of: int = 1
    #: The effect tags (phase's) of the units holding the ability key, in order,
    #: once each: what else the ability does beside its boosts.
    unit_effects: tuple[str, ...] = ()
    #: The ability also prevents all combat damage that would be dealt to the one
    #: creature it acts on, for the turn (:func:`_unharmed`).
    unharmed: bool = False
    #: The ability asks energy (phase's ``PayEnergy``, CR 107.14): how often you have
    #: it no file says.
    pays_energy: bool = False
    #: The price a triggered ability asks before this instruction happens ("you may
    #: pay / discard / tap / sacrifice ... If you do / When you do"; CR 118.12,
    #: 603.12): ``mana``, ``card`` (any one card), ``permanent``, ``life``, ``tap``,
    #: ``energy``, ``compound`` for two kinds, another cost's own tag; ``""`` for none.
    price: str = ""
    #: The kind of creature a ``tap`` price taps ("tap another untapped Citizen you
    #: control"), its filter's narrowing joined as ``narrowed`` tokens are; ``""``
    #: for any other price or a kind the filter does not name.
    price_kind: str = ""
    #: The mana such a price asks ("you may pay {2}"); 0 for any other price.
    price_mana: int = 0
    #: A granted activated ability read as its holder's own (a number's rereading).
    handed: bool = False
    #: Its event is the card's OWN entering too ("Whenever this creature or another
    #: Human you control enters"): one use as it arrives, beside the counted others.
    event_itself: bool = False
    #: The counted curve of a trigger that asks energy (``deaths.energy_curve``): how
    #: often its own energy pays a use, by turn out; ``""`` where none is counted.
    energy: str = ""
    #: The creatures beside its own an energy ability needs out as the card enters
    #: (``deaths.energy_others``); ``None`` for any other ability.
    energy_others: int | None = None
    #: ``<which choice>:<which branch>`` of an instruction inside an "X or Y"
    #: (phase's ``ChooseOneOf``): one use does one branch; ``""`` outside one.
    either: str = ""
    #: How many of the tree's units hold the ability key: more than one for a
    #: modal spell's modes or a chained spell (phase writes them as several
    #: units under one key).
    key_units: int = 0
    #: Whether a ``SetTapState`` of the ability untaps: an ``Untap`` among the
    #: typed tags of the units holding the key, and no ``Tap``.
    untaps: bool = False
    #: Whether the ability hands its creature "whenever this creature attacks, untap
    #: target attacking creature" (or itself): the attacker stands untapped to block.
    untaps_attacker: bool = False
    #: Whether a unit holding the ability key SETS a base power or toughness (a
    #: ``SetPower`` / ``SetToughness`` among its typed tags): an animation, not a
    #: boost (CR 613.4b sets a value; a boost modifies one, CR 613.4c).
    sets_base: bool = False
    #: The base power and toughness a one-turn change, or a static on a group, gives a
    #: creature (CR 613.4b), printed numbers alone; ``None`` for every other change.
    base_set: tuple[int, int] | None = None
    #: The X paid for the ability is added to both numbers of :attr:`base_set` ("have
    #: base power and toughness X/X": 0/0 and X; "become equal to Sita Varma's power",
    #: X counters put on them first: her printed power and X).
    base_x: bool = False
    #: Whether a unit holding the ability key makes a creature LOSE ALL ABILITIES (a
    #: ``RemoveAllAbilities`` among its typed tags): what it takes away is unread
    #: (the quick pass, batch Q3).
    loses_abilities: bool = False
    # ── the unit's own facts (slice B5): what the use-rate run's population reads
    # of the unit that delivers the link ──────────────────────────────────────────
    #: An activated ability held to sorcery timing ("Activate only as a sorcery",
    #: CR 602.5d; ``reads.at_instant_speed``): it is never used on an opponent's
    #: turn.
    sorcery_speed: bool = False
    #: An activated ability with "Activate only once each turn" (an
    #: ``OnlyOnceEachTurn`` activation restriction): one use a turn, never stacked.
    once_a_turn: bool = False
    #: Its cost asks something past mana, {T} and loyalty (a sacrifice, a
    #: discard, life, tapping others, removing counters: the cost leaves' tags).
    other_cost: bool = False
    #: What solves the Case it is the solved ability of (CR 720.3a, phase's
    #: ``solve_condition`` on the face): what it counts and how many it asks; ``()``
    #: anywhere else, ``None`` read as solved.
    solved_by: tuple[str, int] | tuple[()] | None = ()
    #: Read as if the card, a Vehicle or a Spacecraft, were a creature (the share of its
    #: turns it is one is the reader's, ``awake_on``).
    awake: bool = False
    #: The permanents its cost gives up (``reads.permanents_given_up``): "{T},
    #: Sacrifice four Foods" is four.
    permanents_given: int = 0
    #: A loyalty ability: its cost puts on or removes loyalty counters (CR 606.4;
    #: a ``Loyalty`` cost leaf).
    loyalty_ability: bool = False
    #: A trigger's gates (``reads.trigger_gates``): what can keep it from
    #: triggering each time its event happens (an intervening "if", CR 603.4; an
    #: attack's target, ``attack_target_filter``; a parked residue); ``()`` for
    #: none or no trigger.
    gates: tuple[str, ...] = ()
    #: What a trigger's watched object must be beyond a creature you control
    #: (``deaths._narrowing`` of its ``valid_card``, less attacking and
    #: "another"): "a creature you control with base power and toughness 2/2".
    watch_narrowed: tuple[str, ...] = ()
    #: Whether the trigger's watched object names a creature SUBTYPE ("Whenever
    #: this creature or another Human you control enters", ``reads.filter_subtypes``
    #: of its ``valid_card``, whatever arm of an ``Or`` holds it).
    watch_subtype: bool = False
    #: How often the trigger's event happens: the row of ``data/event_rates.json``
    #: or ``cast:<kind>`` / ``theirs:<kind>`` / ``any:<kind>`` of
    #: ``data/own_cast_rates.json`` (your casts, an opponent's, any player's) that
    #: counts it (:func:`_event_facts`); ``""`` where neither holds it (decision
    #: 79's stated rate), :data:`NO_ROW` where the stated rate would be above what
    #: is counted (a third card or spell in a turn; a cast from another zone, or of
    #: a spell its caster does not own).
    event_row: str = ""
    #: One firing a turn at most: "only once each turn", and "one or more", whose
    #: turn limit is this lane's own reading (CR 603.2c: once each time it occurs).
    event_once: bool = False
    #: A named colour is all that narrows the casts: 1 (that colour) or 2 (either of
    #: two), read at the counted share of ``data/event_rates.json``; 0 for none.
    event_colours: int = 0
    #: The event happens on your own turn alone ("during your turn").
    event_own: bool = False
    #: The event happens on the opponent's turn alone ("during an opponent's turn").
    event_after: bool = False
    #: The event is narrower than its row ("that targets a creature").
    event_narrowed: bool = False
    #: The kind of creature the event is asked of, its share of your creatures counted
    #: (``how_often.Event.of``): the row is read at that share, never as narrowed.
    event_of: str = ""
    #: No token brings it (``how_often.Event.nontoken``).
    event_nontoken: bool = False
    # ── the use facts (slice B1): what the shared use machinery reads of the
    # ability (``life_impact.uses`` / ``reading``, ``impact.use_turns`` /
    # ``paced``), by name, as the enter and graveyard links carry them: the
    # unit's (``deaths.unit_use_facts``) on a link its own unit delivers, the
    # placement's record facts (``links.terms``, on the controller's share) and
    # the conservative rule's words (``unpriced``).
    route: str = "boost"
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
    combat: str = ""
    watched: tuple[str, ...] = ()
    hosted: int | None = None
    landfall: bool = False
    rate_event: str | Event = ""
    use_kind: str = ""
    sick: bool = False
    #: Placed past the turn's combat by a delayed trigger its ability sets up
    #: (:func:`_past_combat`; CR 603.7: "at the beginning of the next end step")
    delayed: bool = False
    #: Placed on a card the ability exiled until the card itself leaves, as that card
    #: comes back under your control ("when an exiled card enters under your control
    #: this way"): only a creature of your own you exiled does.
    on_its_return: bool = False
    #: The own turns a token's raise comes after the token (a Young Hero Role's first
    #: counter, at its creature's next attack: CR 111.10r).
    turns_later: int = 0
    #: The one keyword of "your choice of" several this link is read as, where the
    #: ability number reads the choice option by option; ``""`` everywhere else.
    picked: str = ""
    #: How the ability number reads its lifelink: "rent", or "life" (left out of the
    #: points beside it); ``""`` everywhere else.
    lifelink_as: str = ""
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
    #: A group that names your Vehicles beside its creatures ("Mounts and Vehicles you
    #: control"): ``narrowed`` keeps the creature arm, the number adds the Vehicles.
    vehicles: bool = False
    #: A group whose player is chosen as the card is cast ("creatures target player
    #: controls"): ``side`` is yours, its controller's best pick.
    of_a_chosen_player: bool = False
    #: The mana its card's own arrival asks beside the cast (``gates.beside``: set by
    #: the number).
    beside_cast: tuple[Gate, ...] = ()
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None


@dataclass(frozen=True)
class LeftOut:
    """A near-boost the family leaves out, with its reason."""

    card: str
    unit: str
    verb: str
    reason: str


# ── the facts ──────────────────────────────────────────────────────────────────────


def change_name(change: object) -> str:
    """The name a kind of continuous change has in the tables of kinds
    (``learned_lines.json``, ``effect_events.json``): phase's tag, and combat damage
    assigned by toughness (CR 510.1a) by the one name the tables hold, whichever way
    phase writes it (``reads.damage_from_toughness``)."""
    if damage_from_toughness(change):
        return "AssignDamageFromToughness"
    return tag_of(change) or ""


def _quantity(q: object) -> tuple[int | None, str]:
    """(value, how) of a phase quantity: a plain int or ``Fixed`` is ``fixed``; a
    named X or the X paid is ``x``; anything else present is ``counted``."""
    if isinstance(q, bool) or q is None or q is MISSING:
        return 0, ""
    if isinstance(q, int):
        return q, "fixed"
    value = getattr(q, "value", None)
    if tag_of(q) == "Fixed" and isinstance(value, int):
        return value, "fixed"
    inner = getattr(q, "qty", None) if tag_of(q) == "Ref" else None
    if tag_of(inner) == "CostXPaid" or (
        tag_of(q) == "Variable" and getattr(q, "value", None) in ("X", "-X")
    ):
        return None, "x"
    if tag_of(inner) == "Variable" and getattr(inner, "name", None) == "X":
        return None, "x"
    return None, "counted"


def _counted(stats: list[tuple[str, object]]) -> tuple[str, tuple[int, int]]:
    """(:attr:`BoostLink.counts`, :attr:`BoostLink.count_per`) of a P/T change
    given stat by stat (``power`` / ``toughness``, phase's quantity): the one
    thing every counted stat counts (``mana._counts``, "another" apart) and 1 a
    stat for each; ``("", (0, 0))`` where a stat counts something no board
    carries, two stats count different things, or a stat also moves by a fixed
    amount."""
    keys: set[str] = set()
    per = {"power": 0, "toughness": 0}
    for stat, q in stats:
        _value, how = _quantity(q)
        if how == "counted":
            key, times = _boost_count(q)
            keys.add(key)
            per[stat] += times
        elif how == "x":
            return "", (0, 0)
    # a loss of toughness is the removal number's, never a boost of less
    if len(keys) != 1 or "" in keys or per["toughness"] < 0:
        return "", (0, 0)
    return keys.pop(), (per["power"], per["toughness"])


#: The counts only the card's own play keeps (counters it gathers, what the same
#: instruction has just tapped, removed or looked at, your speed): ONE, the least the
#: text can mean once it counts anything (``how_many.SOME``).
_ITS_OWN_RECORD = frozenset(
    {
        "TrackedSetSize",
        "FilteredTrackedSetSize",
        "PreviousEffectAmount",
        "PreviousEffectCount",
        "CountersOnObjects",
        "PropertyAggregate",
        "PlayerCounter",
        "Speed",
        "ConvokedCreatureCount",
        "LifeGained",
    }
)


def _boost_count(q: object) -> tuple[str, int]:
    """:func:`_count_key`, and the counts a boost alone reads: a loss ("-X/-0") as a
    negative multiple, the count less a printed number, the first count of a sum (a
    floor) and :func:`_record_key`'s."""
    key, times = _count_key(q)
    node = cast("Any", q)
    tag = tag_of(q)
    if key:
        return key, times
    if tag == "Quantity":
        return _boost_count(node.value)
    if tag == "UpTo":
        return _boost_count(node.max)
    if tag == "Difference":
        sides = (tag_of(side.qty) == "Power" for side in (node.left, node.right))
        scopes = [
            _scope(getattr(side, "qty", None)) for side in (node.left, node.right)
        ]
        over = all(sides) and scopes == ["EventSource", "Source"]
        return (how_many.POWER_OVER, 1) if over else ("", 0)
    if tag == "Multiply":
        key, each = _boost_count(node.inner)
        qty = cast("Any", getattr(node.inner, "qty", None))
        if node.factor < 0 and tag_of(qty) == "GraveyardSize":
            # "-X/-0, where X is the cards in its controller's graveyard": a creature
            # you lower is an opponent's
            lowered = tag_of(qty.player) == "RecipientController"
            key, each = (f"{having.GRAVEYARD}theirs:all", 1) if lowered else (key, each)
        return key, node.factor * each if key else 0
    if tag == "Offset":
        key, each = _boost_count(node.inner)
        read = key.startswith(how_many.NEW) and each == 1
        return (f"{how_many.PLUS}{node.offset}:{key}", 1) if read else ("", 0)
    if tag == "Sum":
        return _boost_count(node.exprs[0])
    key = _record_key(node.qty) if tag == "Ref" else ""
    return key, 1 if key else 0


def _taken_from(unit: AbilityUnit, counts: str) -> str:
    """``counts``, or ONE only where you have the kind of permanent the unit takes its
    counters from ("a counter for each lore counter removed": a Saga)."""
    for node in iter_typed_nodes(unit.node) if counts == how_many.SOME else ():
        if tag_of(node) == "RemoveCounter":
            words = list_field(getattr(node, "target", None), "type_filters")
            named = [f"Subtype:{w.inner}" for w in words if getattr(w, "inner", None)]
            if len(named) == 1 and named[0] in how_many.board_counts()["permanents"]:
                return how_many.ANY_OF + named[0]
    return counts


def _before(unit: AbilityUnit, node: object) -> tuple[object, ...]:
    """The instructions of the unit that resolve before ``node``, in order."""
    nodes = [c.node for c in unit.effects]
    at = next((i for i, one in enumerate(nodes) if one is node), 0)
    return tuple(nodes[:at])


def _after_its_mill(unit: AbilityUnit, node: object, counts: str) -> str:
    """``counts`` of the creature cards in your graveyard, with the cards the same
    ability mills before it counts ("mill two cards, then put a +1/+1 counter on this
    creature for each artifact and/or creature card in your graveyard"): of two types,
    the creature cards alone of those already there (LOW)."""
    qty = cast("Any", getattr(getattr(node, "count", None), "qty", None))
    if tag_of(qty) != "ZoneCardCount" or qty.zone != "Graveyard":
        return counts
    kinds = tuple(map(str, qty.card_types))
    yours = (tag_of(qty.scope) or qty.scope) == "Controller"
    if not yours or "Creature" not in kinds or set(kinds) - {"Artifact", "Creature"}:
        return counts
    milled = [
        many
        for one in cast("tuple[Any, ...]", _before(unit, node))
        if tag_of(one) == "Mill" and tag_of(one.target) == "Controller"
        if (many := _fixed(getattr(one, "count", None)))
    ]
    if not milled:
        return counts or having.BURIED
    return f"{how_many.MILLED}{sum(milled)}:{how_many.ARMS.join(kinds)}"


def _record_key(qty: object) -> str:
    """The key of a count this turn, this cast or the card itself holds, ``""`` for
    any other."""
    q = cast("Any", qty)
    tag = tag_of(q)
    if tag in _ITS_OWN_RECORD:
        return how_many.SOME
    if tag == "CountersOn":
        return {"Source": how_many.SOME, "Recipient": how_many.ON_IT}.get(_scope(q), "")
    if tag == "ManaSpentToCast":
        spell = "" if q.scope == "SelfObject" else how_many.VALUE + how_many.SPELL
        if tag_of(q.metric) == "Total":
            return spell or how_many.SPENT
        kinds = list_field(getattr(q.metric, "source_filter", None), "type_filters")
        named = [str(k.inner) for k in kinds if getattr(k, "key", "") == "Subtype"]
        return f"{how_many.MANA_FROM}Subtype:{named[0]}" if named and not spell else ""
    if tag == "ObjectManaValue":
        event = _scope(q) == "EventSource"
        return how_many.VALUE + how_many.SPELL if event else ""
    if tag == "PlayerCount":
        return how_many.LOST_LIFE if tag_of(q.filter) == "OpponentLostLife" else ""
    if tag == "DistinctColorsAmong":
        filt = getattr(q.source, "filter", None)
        yours = filter_controller(filt) == "You" and not filter_predicates(filt)
        return "colours" if yours else ""
    if entered_this_turn(q):
        plain = filter_core_types(q.filter) == ("Land",)
        plain = plain and not filter_predicates(q.filter)
        yours = tag_of(q.player) == "Controller"
        return how_many.LAND_CAME if plain and yours else ""
    if tag == "ObjectCount":
        said = set(filter_predicates(q.filter))
        if {"Another", "Attacking"} <= said:
            return how_many.SOME
        where = {
            frozenset({"AttachedToSource"}): how_many.ANY_OF,
            frozenset({"AttachedToRecipient"}): how_many.ATTACHED_IT,
        }.get(frozenset(said))
        if where:
            kinds = [getattr(k, "inner", ()) for k in q.filter.type_filters]
            kinds = kinds[0] if kinds and isinstance(kinds[0], list) else kinds
            named = [f"Subtype:{getattr(k, 'inner', k)}" for k in kinds]
            held = how_many.board_counts()["permanents"]
            if named and all(k in held for k in named):
                return where + how_many.ARMS.join(named)
    return ""


def _count_key(q: object) -> tuple[str, int]:
    """(what a counted quantity counts, how many times): phase's wrapper of a pump's
    stat and a printed multiple ("+2/+2 for each") taken off, then the count the
    boards carry (``mana._counts``), or a kind of permanent of yours or the creature
    cards in your graveyard (``having``); ``("", 0)`` for any other, a negative
    multiple among them (a shrink)."""
    from mtg_utils._analysis.links.mana import _counts

    times = 1
    if tag_of(q) == "Quantity":
        q = getattr(q, "value", None)
    if tag_of(q) == "Multiply":
        times, q = getattr(q, "factor", 0), getattr(q, "inner", None)
        if times < 1:
            return "", 0
    larger = getattr(q, "inner", None) if tag_of(q) == "ClampMin" else q
    if tag_of(larger) == "Max":
        # "the greatest power and/or toughness among other creatures you control": the
        # larger of two counts is at least the one a board carries (LOW)
        read = [_count_key(one) for one in list_field(larger, "exprs")]
        key, each = next((one for one in read if one[0]), ("", 0))
        return key, times * each
    if beside := how_many.past_the_first(q):
        return beside, times
    more = getattr(q, "offset", 0) if tag_of(q) == "Offset" else 0
    if more > 0:
        key, each = _count_key(getattr(q, "inner", None))
        read = key.startswith(how_many.NEW) and each == 1
        return (f"{how_many.PLUS}{more}:{key}", times) if read else ("", 0)
    key = _counts(q, others=True)
    if key and key != "tribe":
        return key, times
    qty = cast("Any", getattr(q, "qty", None) if tag_of(q) == "Ref" else None)
    if found := _stated_count(qty) or buried_kind(qty):
        return found, times
    if tag_of(qty) == "ObjectCount" and tag_of(qty.filter) == "Or":
        # "each creature and/or artifact you control": the creatures alone (LOW)
        arms = [kind_held(arm) for arm in qty.filter.filters]
        for arm in arms if None not in arms else ():
            if arm and arm[0] == having.CREATURE:
                return "creatures:others" if arm[1] else "creatures", times
    if (new := how_many.key_of(qty)) in how_many.BEFORE_A_KIND:
        return new, times
    if tag_of(qty) == "ObjectCount" and (kept := kind_key(qty.filter)):
        return kept, times
    if (
        tag_of(qty) == "ZoneCardCount"
        and (qty.zone, tag_of(qty.scope) or qty.scope) == ("Graveyard", "Controller")
        and list(qty.card_types) == ["Creature"]
    ):
        return having.BURIED, times
    key = key or new
    return key, times if key else 0


def kind_key(filt: object) -> str:
    """The key of how many permanents of yours a filter names (``having.YOURS``: a kind
    of permanent, or creatures of a kind), ``""`` for any other."""
    kind = kind_held(filt)
    if not kind:
        return ""
    name, others = kind
    # an outlaw is one kind of five types, written "A|B|..." (CR 700.12)
    subtypes = {
        one
        for t in name.split(" & ")
        if t.startswith("Subtype:")
        for one in t.removeprefix("Subtype:").split("|")
    }
    counted_kind = name in having.PERMANENTS or name in having.kinds_of_land()["lands"]
    if counted_kind or not {t for t in subtypes if t.lower() not in CREATURE_TYPES}:
        return (having.OTHERS if others else having.YOURS) + name
    return ""


def _stated_count(qty: object) -> str:
    """The key of an amount the card itself states (its own power or toughness, the
    +1/+1 counters on it), or of your attacking creatures; ``""`` for any other."""
    q = cast("Any", qty)
    if tag_of(q) in ("Power", "Toughness"):
        own = {"Power": having.OWN_POWER, "Toughness": having.OWN_TOUGHNESS}
        return own[tag_of(q) or ""] if _scope(q) == "Source" else ""
    if tag_of(q) == "CountersOn":
        kind = getattr(q, "counter_type", None)
        mine = _scope(q) == "Source" and (tag_of(kind) or kind) == _P1P1
        return having.OWN_COUNTERS if mine else ""
    if tag_of(q) == "ObjectCount" and tag_of(q.filter) == "Typed":
        said = set(filter_predicates(q.filter))
        plain = filter_core_types(q.filter) == ("Creature",)
        if plain and "Attacking" in said and said <= {"Attacking", "Another"}:
            others = "Another" in said
            return having.OTHER_ATTACKERS if others else having.ATTACKING
    return ""


def _scope(qty: object) -> str:
    scope = getattr(qty, "scope", None)
    return str(tag_of(scope) or scope or "")


_P1P1 = "P1P1"


def _worst_how(*hows: str) -> str:
    for how in ("counted", "x", "fixed"):
        if how in hows:
            return how
    return ""


def _held(duration: str | None, *, perpetual: bool = False) -> str:
    if perpetual:
        return PERPETUAL
    if not duration:
        return LASTING
    return _DURATIONS.get(duration, duration)


def _held_of(
    unit: AbilityUnit,
    node: object,
    duration: str,
    *,
    perpetual: bool = False,
    timed: bool = False,
) -> str:
    """How an effect's change is held, :data:`UNREAD` where the tree gives no
    duration on a shape that states one: an effect of a delayed triggered ability
    (``crosswalk.in_delayed_trigger``), or a ``timed`` verb (a pump, a doubling)."""
    if not perpetual and not duration and (timed or in_delayed_trigger(unit, node)):
        return UNREAD
    return _held(duration, perpetual=perpetual)


def _recipient(unit: AbilityUnit, c: ConceptNode) -> str:
    """``crosswalk.boost_recipient``, but a creature that attacks you is another
    player's (CR 506.2: "the active player is the attacking player"; 508.1a):
    "Until your next turn, whenever a creature attacks you or Tasha, Unholy
    Archmage, put a -1/-1 counter on that creature". Read here, not in the shared
    walk, whose lanes read a raise to such an attacker (Crown of Doom) and whose
    death family reads the same object (Circle of Flame)."""
    found = boost_recipient(unit, c)
    target = tag_of(getattr(c.node, "target", None))
    if found in ("self", "opponents") or target not in _IT | {"TriggeringSource"}:
        return found
    trig = next(
        (
            getattr(getattr(d, "condition", None), "trigger", None)
            for d in iter_typed_nodes(unit.node)
            if tag_of(d) == "CreateDelayedTrigger"
            and any(n is c.node for n in iter_typed_nodes(getattr(d, "effect", None)))
        ),
        unit.node if unit.origin == "trigger" else None,
    )
    if (
        getattr(trig, "mode", None) == "Attacks"
        and tag_of(getattr(trig, "valid_target", None)) == "Controller"
    ):
        return "opponents"
    return found


def _side_of(filt: object, *, group: bool, attacking: bool = False) -> str:
    """Whose creatures a filter names: an uncontrolled group is each side's, an
    uncontrolled one creature either side's (``crosswalk.controller_reach`` for a
    controlled one). ``attacking``: a trigger on your own attacker, whose
    defending player is an opponent."""
    ctl = filter_controller(filt)
    if ctl is None:
        if attacking and "Attacking" in filter_predicates(filt):
            return "yours"  # only the active player's creatures attack (CR 508.1a)
        return "each" if group else "either"
    # in an attacker's own ability "defending player" is the one it attacks
    # (CR 508.5); a spell may be cast while that is you (Yare), so only your
    # attacker's trigger says whose
    theirs = controller_reach(ctl) == "opponents" or (
        attacking and ctl == "DefendingPlayer"
    )
    return "theirs" if theirs else "yours"


def _whom(
    tree: ConceptTree,
    unit: AbilityUnit,
    node: object,
    obj: object,
    recipient: str,
    *,
    group: bool,
) -> dict | None:
    """who / side / narrowed / targeted / enters_with of a boost on ``obj``;
    ``None`` where it lands on no creature (:func:`_no_creature`). A replacement's
    ``SelfRef`` that watches creatures ENTER over a filter is each entering one
    ("Nontoken creatures you control have riot": Rhythm of the Wild's ``Moved``
    event; ``crosswalk.object_recipient`` reads only the ``ChangeZone`` one)."""
    watched = getattr(unit.node, "valid_card", None)
    if (
        unit.origin == "replacement"
        and recipient == "self"
        and getattr(unit.node, "destination_zone", None) == "Battlefield"
        and tag_of(watched) in OBJECT_FILTER_TAGS
        and tag_of(watched) != "SelfRef"
    ):
        obj, recipient, group = watched, "yours", False
    if recipient != "self" and _no_creature(obj):
        return None
    if recipient == "self":
        return {"who": "self", "side": "yours"}
    if names_attached_object(obj):
        return {
            "who": "bearer",
            "side": _bearer_side(tree, obj),
            "bearer_is": tuple(t for t in _narrowing(obj) if t not in _ATTACHED_BY),
        }
    if recipient == "unknown" or tag_of(obj) not in OBJECT_FILTER_TAGS:
        side = {"yours": "yours", "opponents": "theirs"}.get(recipient, "")
        return {"who": "unknown" if recipient == "unknown" else "one", "side": side}
    target = getattr(node, "target", None)
    mine = attacking_player_side(unit) == "you"
    narrowed = _narrowed(obj)
    side = _side_of(obj, group=group, attacking=mine)
    # "whenever you attack" names no player of its own (phase's YouAttack)
    yours = mine or (
        getattr(unit.node, "mode", None) == "YouAttack"
        and attacking_player_side(unit) is None
    )
    if yours and side in ("either", "each") and "Attacking" in narrowed:
        side = "yours"  # only the active player's creatures attack (CR 508.1a)
    return {
        "who": "group" if group else "one",
        "side": side,
        "narrowed": narrowed,
        "others": "Another" in filter_predicates(obj),
        "targeted": not group and _targeted(unit, node, target),
        "vehicles": group and _names_vehicles(obj),
        "of_a_chosen_player": group and filter_controller(obj) == "TargetPlayer",
    }


def _names_vehicles(filt: object) -> bool:
    """Whether one arm of a choice of kinds is "Vehicles", beside a creature arm."""
    arms = list_field(filt, "filters") if tag_of(filt) == "Or" else ()
    named = ["Vehicle" in filter_subtypes(arm) for arm in arms]
    return any(named) and not all(named)


#: A base power that becomes another creature's (:func:`_its_power_link`).
TAKES_ITS_POWER = "Animate"
#: phase's scopes of "that creature's power", the one the trigger watched.
_ANOTHERS_POWER = frozenset({"CostPaidObject", "EventSource"})


def _its_power_link(
    unit: AbilityUnit, c: ConceptNode, base: BoostLink, out: list
) -> None:
    """A base power that becomes another's until end of turn (phase's ``Animate`` of the
    card itself, power alone: Belligerent Yearling), read as what that power has over
    the card's own, "+X/+0, where X is the difference" (``how_many.POWER_OVER``;
    CR 613.4b: the base is set; "you may", so never less than its own)."""
    node = c.node
    qty = getattr(getattr(node, "power", None), "value", None)
    qty = getattr(qty, "qty", None)
    own = tag_of(getattr(node, "target", None)) in ("None", "SelfRef", None)
    more = (getattr(node, f, MISSING) for f in ("toughness", "types", "keywords"))
    if (
        unit.origin != "trigger"
        or not own
        or any(m is not MISSING and m for m in more)
        or tag_of(qty) != "Power"
        or _scope(qty) not in _ANOTHERS_POWER
        or effect_wrapper_field(unit.node, node, "duration") != "UntilEndOfTurn"
    ):
        return
    out.append(
        replace(
            base,
            rule=RULE_PT,
            verb=TAKES_ITS_POWER,
            amount="counted",
            counts=how_many.POWER_OVER,
            count_per=(1, 0),
            held=TURN,
            duration="UntilEndOfTurn",
            who="self",
            side="yours",
        )
    )


def _targeted(unit: AbilityUnit, node: object, target: object) -> bool:
    """Whether the one creature is a target chosen as the ability is put on the
    stack, of either side (``crosswalk.chosen_target`` with ``any_side``), an "it"
    included that names the target of an earlier effect of the chain ("Put a
    +1/+1 counter on up to one target creature. It gains indestructible until end
    of turn" — Basri Ket), never a delayed trigger's "it"."""
    if chosen_target(unit, node, target, any_side=True) is not None:
        return True
    if tag_of(target) not in _IT or in_delayed_trigger(unit, node):
        return False
    named = named_object(unit, node)
    if named is None:
        return False
    earlier = next(
        (
            e
            for e in iter_typed_nodes(unit.node)
            if e is not node and getattr(e, "target", None) is named
        ),
        None,
    )
    return (
        earlier is not None
        and chosen_target(unit, earlier, named, any_side=True) is not None
    )


def animated_land(unit: AbilityUnit) -> frozenset[int]:
    """The ids of a unit's counter placements on a land and its effects that make
    a land a creature, when it has both: the counters are the animated land's
    body (:data:`EARTHBEND`; ``reads.earthbend_effects`` is the keyword action's
    own shape). An awaken's (CR 702.113a) is phase's earthbend without its return:
    the land made a creature first, its counters next."""
    nodes = [c.node for c in unit.effects]
    for land, put in pairwise(nodes):
        if (
            tag_of(land) == "Animate"
            and "Land" in filter_core_types(getattr(land, "target", None))
            and tag_of(put) == "PutCounter"
            and tag_of(getattr(put, "target", None)) == "ParentTarget"
        ):
            return frozenset({id(land), id(put)})
    placed = [
        c.node
        for c in unit.effects
        if tag_of(c.node) in _PLACEMENTS
        and "Land" in filter_core_types(getattr(c.node, "target", None))
    ]
    animated = [
        n
        for n in iter_typed_nodes(unit.node)
        if tag_of(n) == "GenericEffect"
        and any(
            tag_of(m) == "AddType" and getattr(m, "core_type", None) == "Creature"
            for st in getattr(n, "static_abilities", None) or ()
            for m in getattr(st, "modifications", None) or ()
        )
    ]
    if not (placed and animated):
        return frozenset()
    return frozenset(id(n) for n in placed + animated)


def _no_creature(obj: object) -> bool:
    """Whether a filter can name no creature on the battlefield: a card in a
    graveyard, hand or library ("target instant or sorcery card in your
    graveyard gains flashback" — Snapcaster Mage), a noncreature or a player
    ("you gain protection from everything" — The One Ring;
    ``reads.filter_can_name_creature``)."""
    if obj is None or names_attached_object(obj) or tag_of(obj) == "SelfRef":
        return False
    if set(filter_inzone_zones(obj)) - {"Battlefield"}:
        return True
    return filter_can_name_creature(obj, self_is_creature=True) is False


def _bearer_side(tree: ConceptTree, obj: object) -> str:
    """An Equipment's creature is yours (CR 702.6a); an Aura's is the side its
    enchant restriction names (``deaths.host_side``), else either side's."""
    side = host_side(tree, obj)
    return side or "either"


def _object(unit: AbilityUnit, node: object) -> object:
    """The filter an effect acts on: its target, or what its "it" names."""
    target = getattr(node, "target", None)
    if tag_of(target) in _IT:
        return named_object(unit, node)
    return target


def _mod_stats(mods: list) -> list[tuple[str, object]]:
    """Each P/T modification's stat and phase quantity, for :func:`_counted`."""
    return [
        (_PT_MODS[tag_of(mod) or ""], getattr(mod, "value", MISSING))
        for mod in mods
        if (tag_of(mod) or "") in _PT_MODS
    ]


def _pt_of_mods(mods: list) -> tuple[int | None, int | None, str, tuple[int, int]]:
    """(power, toughness, how, X's signs) of a static's P/T modifications."""
    got: dict[str, int | None] = {"power": 0, "toughness": 0}
    signs: dict[str, int] = {"power": 0, "toughness": 0}
    hows: list[str] = []
    for mod in mods:
        stat = _PT_MODS.get(tag_of(mod) or "")
        if stat is None:
            continue
        value, how = _quantity(getattr(mod, "value", MISSING))
        hows.append(how)
        signs[stat] = chosen_x_sign(mod, "value") or signs[stat]
        prev = got[stat]
        got[stat] = None if value is None or prev is None else prev + value
    return (
        got["power"],
        got["toughness"],
        _worst_how(*hows),
        (signs["power"], signs["toughness"]),
    )


def _names_creatures(filt: object) -> bool:
    """Whether a filter's own words name a creature ("target artifact or creature")."""
    return any(
        "Creature" in (getattr(arm, "type_filters", None) or ())
        for arm in filter_arms(filt)
    )


def _base_of_mods(
    mods: list,
    *,
    creature: bool = False,
    printed: tuple[int | None, int | None] = (None, None),
    affected: object = None,
) -> tuple[int, int] | None:
    """The (power, toughness) a creature's base becomes, both printed numbers;
    ``None`` where one is unset or counted, or where it makes a creature (but of a
    target that may be one already, ``creature``: the type adds nothing to it).
    ``printed``: a creature's own numbers, where only one of the two is set."""
    got = {tag_of(m): _quantity(getattr(m, "value", MISSING)) for m in mods}
    for name, own in zip(("SetPower", "SetToughness"), printed, strict=True):
        if own is not None and got.keys() & {"SetPower", "SetToughness"}:
            got.setdefault(name, (own, "fixed"))
    makes = any(
        getattr(m, "core_type", None) == "Creature"
        # "becomes a 4/4 Dragon creature" replaces the card types (CR 205.1a); of
        # creatures already ("loses all abilities and becomes a Frog") it makes none
        or (
            tag_of(m) == "SetCardTypes"
            and "Creature" in (getattr(m, "core_types", None) or ())
            and not _names_creatures(affected)
        )
        for m in mods
    )
    if makes and not creature:
        return None
    power, how_p = got.get("SetPower", (None, ""))
    toughness, how_t = got.get("SetToughness", (None, ""))
    if power is None or toughness is None or {how_p, how_t} != {"fixed"}:
        return None
    return power, toughness


def _adds_x(node: object) -> bool:
    """Whether a counter placement's count is the X of the ability's cost."""
    qty = getattr(getattr(node, "count", None), "qty", None)
    return getattr(qty, "name", None) == "X"


def _source_stat(value: object) -> str:
    """``Power`` / ``Toughness`` where a set size is the ability's own permanent's,
    ``X`` where it is the X its cost was paid with, ``""`` for any other amount."""
    qty = getattr(value, "qty", None) if tag_of(value) == "Ref" else None
    tag = tag_of(qty) or ""
    if tag == "CostXPaid":
        return "X"
    ours = tag_of(getattr(qty, "scope", None)) == "Source"
    return tag if ours and tag in ("Power", "Toughness") else ""


def base_of_its_own(
    tree: ConceptTree, unit: AbilityUnit, mods: list
) -> tuple[tuple[int, int], bool] | None:
    """(:attr:`BoostLink.base_set`, :attr:`BoostLink.base_x`) of a base size set to the
    X paid, or to the size of the permanent whose ability it is: its printed numbers,
    and X where the same ability first puts X +1/+1 counters on it. ``None`` for any
    other amount, a printed size that is a star, or a change that makes a creature."""
    if any(getattr(m, "core_type", None) == "Creature" for m in mods):
        return None
    got = {tag_of(m): _source_stat(getattr(m, "value", None)) for m in mods}
    asked = (got.get("SetPowerDynamic", ""), got.get("SetToughnessDynamic", ""))
    if asked == ("X", "X"):
        return (0, 0), True
    printed = {"Power": tree.power, "Toughness": tree.toughness}
    size = tuple(printed.get(stat) for stat in asked)
    if not all(isinstance(n, int) for n in size):
        return None
    grown = [
        c.node
        for c in unit.effects
        if tag_of(c.node) == "PutCounter"
        and tag_of(getattr(c.node, "target", None)) == "SelfRef"
    ]
    if not all(_adds_x(n) for n in grown):
        return None
    return cast("tuple[int, int]", size), bool(grown)


def _keywords_of_mods(mods: list) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            normalised_keyword_name(mod_keyword_name(mod) or "")
            for mod in mods
            if tag_of(mod) == "AddKeyword" and mod_keyword_name(mod)
        )
    )


def _has_mana(node: object) -> bool:
    return any(tag_of(n) == "Mana" for n in iter_typed_nodes(node))


def _granted_growth(mod: object) -> Iterator[TypedMirrorNode]:
    """A granted ability's own P/T-raising counter placement or pump on the creature
    that has it (``SelfRef`` inside the grant is its holder; an explore names none)."""
    for n in iter_typed_nodes(mod):
        tag = tag_of(n)
        if tag == "Explore" or (tag == GENERIC and _handed_keywords(mod, n)):
            yield n
            continue
        if tag_of(getattr(n, "target", None)) != "SelfRef":
            continue
        if tag == "Connive":
            yield n
        if tag in _PUMPS or (tag == "PutCounter" and counter_raises(counter_kind(n))):
            yield n


def _handed_keywords(mod: object, node: object) -> tuple[str, ...]:
    """The keywords an activated ability ``mod`` hands out gives the creature that has
    it ("{1}, Sacrifice a permanent: This creature gains flying until end of turn");
    ``()`` for a trigger and for an effect that does anything else besides."""
    if tag_of(mod) != "GrantAbility":
        return ()
    words: list[str] = []
    for static in list_field(node, "static_abilities"):
        if tag_of(getattr(static, "affected", None)) != "SelfRef":
            return ()
        for change in list_field(static, "modifications"):
            word = normalised_keyword_name(str(getattr(change, "keyword", "")))
            if tag_of(change) != "AddKeyword" or not word:
                return ()
            words.append(word)
    return tuple(words)


def _vigilant(tree: ConceptTree, sdef: object) -> tuple[str, ...]:
    """Creatures untapped "during each other player's untap step" attack and can block
    all the same: read as VIGILANCE (CR 702.20b; the lane's own reading). Of creatures
    alone, and of the card itself where it has no {T} of its own: what else untaps
    (lands, artifacts, an ability used again) is read by nothing here."""
    if static_mode_tag(sdef) != UNTAPS_WITH_OTHERS:
        return ()
    whom = getattr(sdef, "affected", None)
    if tag_of(whom) == "SelfRef":
        costs = (ability_cost(getattr(u.node, "cost", None)) for u in tree.units)
        taps = any(cost.tap for cost in costs)
        return () if taps or "Creature" not in tree.card_types else (_VIGILANCE,)
    return (_VIGILANCE,) if tuple(filter_core_types(whom)) == ("Creature",) else ()


_VIGILANCE = "vigilance"
#: phase's mode of "untap ... during each other player's untap step".
UNTAPS_WITH_OTHERS = "UntapsDuringEachOtherPlayersUntapStep"


def _static_links(
    tree: ConceptTree, unit: AbilityUnit, base: BoostLink, out: list, gone: list
) -> None:
    """A static ability's P/T changes and keyword grants, per arm of its
    ``affected`` filter, and the growth it hands out."""
    exclusive = _exclusive_arms(tree)
    for sdef in iter_static_defs(unit.node):
        if getattr(sdef, "characteristic_defining", None) is True:
            continue  # a characteristic-defining ability SETS (CR 613.4b)
        mods = list(getattr(sdef, "modifications", None) or ())
        power, toughness, how, x_signs = _pt_of_mods(mods)
        counts, count_per = _counted(_mod_stats(mods))
        keywords = _keywords_of_mods(mods) or _vigilant(tree, sdef)
        given = getattr(sdef, "condition", None)
        # "as long as it was cast" (The Tarrasque): every copy a hand casts
        conditional = given not in (None, MISSING) and tag_of(given) != "WasCast"
        condition = (
            terms.condition_leaf(getattr(sdef, "condition", None))
            if conditional
            else ""
        )
        reads = (
            (
                *condition_reads(getattr(sdef, "condition", None)),
                *(((EXCLUSIVE_ARM, 0),) if condition in exclusive else ()),
            )
            if conditional
            else ()
        )
        asks = turn_asks(getattr(sdef, "condition", None)) if conditional else None
        affected = getattr(sdef, "affected", None)
        arm_of = condition in exclusive and names_attached_object(affected)
        if arm_of and asks is None:
            asks = _arm_asks(given)
        if arm_of and "Aura" in tree.card_subtypes and asks:
            # one cast is one of the two: the creature it goes on is a choice
            base = replace(base, option=whose_creature(tree))
        if arm_of and "Aura" in tree.card_subtypes and on_the_other(given):
            sets = base_size(mods)
            if sets is not None:
                out.append(
                    replace(
                        base,
                        rule=RULE_PT,
                        verb="Continuous",
                        held=ATTACHED,
                        who="bearer",
                        side="theirs",
                        base_set=sets,
                        option=whose_creature(tree, yours=False),
                    )
                )
        for mod in mods:
            if tag_of(mod) in ABILITY_GRANT_MOD_TAGS and _has_mana(mod):
                gone.append(
                    LeftOut(base.card, base.unit, tag_of(mod) or "", MANA_GRANT)
                )
        line = _line_kind(tree, affected)
        beside = vehicles = _names_vehicles(affected)
        for arm in filter_arms(affected):
            whom = _arm_whom(tree, arm)
            if whom is None and beside:
                continue  # "and Vehicles": on the creature arm's link
            if whom is not None and whom["who"] == "group":
                whom, vehicles = {**whom, "vehicles": vehicles}, False
            if whom is None:
                gone.append(LeftOut(base.card, base.unit, "Continuous", NO_CREATURE))
                continue
            if whom["who"] == "self" and keywords == (_PROWESS,) and _a_creature(sdef):
                # "as long as this permanent is a creature, it has prowess"
                out.append(_prowess_link(tree, base.unit))
                continue
            if power or toughness or how in ("x", "counted") or keywords:
                held = ATTACHED if whom["who"] == "bearer" else STATIC
                out.append(
                    replace(
                        base,
                        rule=RULE_PT if (power or toughness or how) else RULE_KEYWORD,
                        verb="Continuous",
                        power=power,
                        toughness=toughness,
                        amount=how,
                        counts=counts,
                        count_per=count_per,
                        first_of_a_sum=bool(counts)
                        and any(tag_of(q) == "Sum" for _s, q in _mod_stats(mods)),
                        x_signs=x_signs,
                        lowered_count=-1 in pt_mod_signs(sdef),
                        keywords=keywords,
                        held=held,
                        conditional=conditional,
                        condition=condition if conditional else "",
                        condition_reads=reads,
                        asks=asks,
                        line_kind=line,
                        spent=held == ATTACHED and _spends_granter(mods),
                        base_set=_base_of_mods(mods, affected=affected)
                        if whom["who"] == "group"
                        else None,
                        **whom,
                    )
                )
            for mod in mods:
                if tag_of(mod) not in ABILITY_GRANT_MOD_TAGS:
                    continue
                event = how_often.of_another(
                    tree,
                    None,
                    getattr(mod, "trigger", None),
                    borne=whom["who"] == "bearer",
                    theirs=whom["side"] == "theirs",
                )
                for n in _granted_growth(mod):
                    given = _granted_link(base, mod, n, whom, conditional=conditional)
                    out.append(replace(given, given_event=event))


def _line_kind(tree: ConceptTree, affected: object) -> str:
    """The one kind of an ``Or`` filter whose arms are groups of yours, each
    narrowed to one creature type (a creature of any of them, once); ``""`` for any
    other filter."""
    kinds = set()
    for arm in filter_arms(affected):
        whom = _arm_whom(tree, arm) or {}
        narrowed = whom.get("narrowed", ())
        if whom.get("side") != "yours" or len(narrowed) != 1:
            return ""
        if not narrowed[0].startswith("Subtype:"):
            return ""
        kinds.add(narrowed[0])
    return f"Either:{'|'.join(sorted(kinds))}" if len(kinds) > 1 else ""


#: A static condition that is the other arm of an "otherwise" beside it: one
#: static's ``X`` and another's ``Not(X)`` (never both met).
EXCLUSIVE_ARM = "exclusive_arm"


def _arm_asks(cond: object) -> tuple[str, int, bool] | None:
    """What one arm of an "otherwise" pair asks of the creature it is attached to
    (``having.TARGET``: you pick the creature)."""
    if tag_of(cond) != "RecipientMatchesFilter":
        return None
    held = kind_held(getattr(cond, "filter", None), anyones=True)
    return (having.TARGET + held[0], 1, False) if held else None


def on_the_other(cond: object) -> bool:
    """Whether a condition is met by a creature that is NOT of a kind ("Otherwise, ..."
    after "as long as it's a Human"): the arm an Aura's caster puts on a creature of an
    opponent's."""
    return (
        tag_of(cond) == "Not"
        and tag_of(getattr(cond, "condition", None)) == "RecipientMatchesFilter"
    )


def base_size(mods: list) -> tuple[int, int] | None:
    """The base power and toughness, printed numbers alone, that modifications set and
    do nothing else (CR 613.4b)."""
    sets = {tag_of(m): getattr(m, "value", None) for m in mods}
    size = (sets.get("SetPower"), sets.get("SetToughness"))
    if set(sets) != {"SetPower", "SetToughness"} or not all(
        isinstance(n, int) for n in size
    ):
        return None
    return cast("tuple[int, int]", size)


def exclusive_arms_of(tree: ConceptTree) -> frozenset[str]:
    """:func:`_exclusive_arms`, for the locks."""
    return _exclusive_arms(tree)


def _exclusive_arms(tree: ConceptTree) -> frozenset[str]:
    """The signatures (``terms.condition_leaf``) of the conditions of the card's
    statics that another of its statics holds the opposite of."""
    sigs = {
        terms.condition_leaf(c)
        for unit in tree.units
        for sdef in iter_static_defs(unit.node)
        if (c := getattr(sdef, "condition", None)) not in (None, MISSING)
    }
    return frozenset(
        s
        for s in sigs
        if f"Not({s})" in sigs or (s.startswith("Not(") and s[4:-1] in sigs)
    )


#: The filter's own words for "the creature this is attached to": no narrowing.
_ATTACHED_BY = frozenset({"EquippedBy", "EnchantedBy", "AttachedTo", "HasAttachment"})


def _arm_whom(tree: ConceptTree, arm: object) -> dict | None:
    if _no_creature(arm):
        return None
    if tag_of(arm) == "SelfRef":
        return {"who": "self", "side": "yours"}
    if names_attached_object(arm) or tag_of(arm) == "AttachedTo":
        return {
            "who": "bearer",
            "side": _bearer_side(tree, arm),
            "bearer_is": tuple(t for t in _narrowing(arm) if t not in _ATTACHED_BY),
        }
    if tag_of(arm) in OBJECT_FILTER_TAGS:
        return {
            "who": "group",
            "side": _side_of(arm, group=True),
            "narrowed": _narrowed(arm),
            "others": "Another" in filter_predicates(arm),
        }
    return {"who": "unknown", "side": ""}


def _taken_off_at_a_price(tree: ConceptTree, kind: str) -> bool:
    """Whether the counters of ``kind`` a card takes off itself are all costs of its
    abilities that say how many ("Remove two +1/+1 counters from this creature: ..."),
    none an effect of its own (:func:`deaths.removes_own_counters`)."""
    taken = [
        one for one in terms.terms(tree).payments.values() if one.what == "own_counters"
    ]
    return all(
        one.count is not None and one.when == "activation" for one in taken
    ) and not any(
        tag_of(effect.node) == "RemoveCounter"
        and tag_of(getattr(effect.node, "target", None)) in (None, "SelfRef")
        and counter_kind_any(effect.node) in (kind.upper(), "ANY")
        for unit in tree.units
        for effect in unit.effects
    )


def _spends_granter(mods: list) -> bool:
    """Whether a trigger the static grants, on the bearer's own attack, sacrifices
    the permanent that grants it (Sunfire Torch's "whenever this creature attacks,
    you may sacrifice Sunfire Torch"). An activated ability, or a trigger on
    another event, is used when it pays (G688)."""
    return any(
        tag_of(n) == "Sacrifice"
        and tag_of(getattr(n, "target", None)) == "GrantingObject"
        for mod in mods
        if tag_of(mod) in ABILITY_GRANT_MOD_TAGS and _on_own_attack(mod)
        for n in iter_typed_nodes(mod)
    )


def _on_own_attack(mod: object) -> bool:
    """Whether a granted trigger is the bearer's own attack."""
    trig = getattr(mod, "trigger", None)
    return (
        getattr(trig, "mode", None) == "Attacks"
        and tag_of(getattr(trig, "valid_card", None)) == "SelfRef"
    )


def _granted_link(
    base: BoostLink, mod: object, n: TypedMirrorNode, whom: dict, *, conditional: bool
) -> BoostLink:
    """A growth an ability the card hands out makes on its holder."""
    tag = tag_of(n) or ""
    if tag == "PutCounter" or tag in BY_A_CARD:
        kind = P1P1 if tag in BY_A_CARD else counter_kind(n)
        given = getattr(n, "count", MISSING)
        count, how = (1, "fixed") if tag == "Explore" else _quantity(given)
        power, toughness = counter_pt(kind)
        return replace(
            base,
            rule=BY_A_CARD.get(tag, RULE_COUNTER),
            verb=tag_of(n) or "",
            power=power,
            toughness=toughness,
            amount=how,
            counter=kind,
            count=count,
            held=COUNTER,
            granted=True,
            one_more=_one_more(mod, kind),
            delivery=_granted_delivery(mod),
            conditional=conditional,
            **whom,
        )
    power, toughness, how, x_signs = _pump_pt(n)
    # the duration on the wrapper whose ``effect`` the pump is (Nurturing
    # Presence's granted trigger's ``execute``: "it gets +1/+1 until end of turn")
    owner = next(
        (w for w in iter_typed_nodes(mod) if getattr(w, "effect", None) is n), None
    )
    duration = node_duration(n) or node_duration(owner) or ""
    asked_of = getattr(getattr(mod, "definition", None), "cost", None)
    # a cost of mana alone: one with {T} or a sacrifice stays unread
    mana = ability_cost(asked_of).mana if tag_of(asked_of) == "Mana" else 0
    if tag == GENERIC:
        # a keyword's: its mana, and that it asks something besides
        return replace(
            base,
            rule=RULE_KEYWORD,
            verb=tag,
            keywords=_handed_keywords(mod, n),
            held=UNREAD if not duration else _held(duration),
            duration=duration,
            granted=True,
            mana_in=ability_cost(asked_of).mana,
            other_cost=tag_of(asked_of) != "Mana",
            delivery=_granted_delivery(mod),
            conditional=conditional,
            **whom,
        )
    return replace(
        base,
        rule=RULE_PT,
        verb=tag_of(n) or "",
        power=power,
        toughness=toughness,
        amount=how,
        x_signs=x_signs,
        lowered_count=_counts_down(n),
        held=UNREAD if not duration else _held(duration),
        duration=duration,
        granted=True,
        mana_in=mana,
        delivery=_granted_delivery(mod),
        conditional=conditional,
        **whom,
    )


def _one_more(mod: object, kind: str) -> bool:
    """Whether a trigger handed out answers a counter of ``kind`` put on its holder
    (CR 122.6) with a counter of ``kind``: one more counter each time one is put."""
    trig = getattr(mod, "trigger", None)
    return (
        str(getattr(trig, "mode", "")) == "CounterAdded"
        and tag_of(getattr(trig, "valid_card", None)) == "SelfRef"
        and trigger_counter_filter(cast("Any", trig))[0] == kind
    )


def _granted_delivery(mod: object) -> str:
    return "granted:trigger" if "Trigger" in (tag_of(mod) or "") else "granted:ability"


def _counts_down(node: TypedMirrorNode) -> bool:
    """Whether a pump's counted power or toughness is a negative one."""
    return any(negative_pt_field(node, field) for field in ("power", "toughness"))


def _pump_pt(
    node: TypedMirrorNode,
) -> tuple[int | None, int | None, str, tuple[int, int]]:
    """(power, toughness, how, X's signs) of a pump: "-X/-X" keeps its sign."""
    out: list[int | None] = []
    hows: list[str] = []
    signs: list[int] = []
    for field in ("power", "toughness"):
        q = getattr(node, field, MISSING)
        sign = chosen_x_sign(node, field) if q is not MISSING else None
        signs.append(sign or 0)
        if sign is not None:
            out.append(None)
            hows.append("x")
            continue
        value, how = _quantity(q)
        out.append(value)
        hows.append(how)
    return out[0], out[1], _worst_how(*hows), (signs[0], signs[1])


def _one_a_card(unit: AbilityUnit, count: object) -> bool:
    """Whether a trigger on your discards puts THAT MANY counters: one a card, so the
    count of cards discarded a turn is the count of its uses."""
    return (
        tag_of(getattr(count, "qty", None)) == "EventContextAmount"
        and trigger_def_event(unit.node) == _DISCARDED
    )


def _entering_counters(node: object) -> TypedMirrorNode | None:
    """The counters the creature spell just cast enters with ("that creature enters
    with an additional +1/+1 counter on it" — Summon: Fenrir, Torgal, A Fine Hound), or
    ``None``: a replacement put on that one object as it moves to the battlefield."""
    replaced = getattr(node, "replacement", None)
    put = getattr(getattr(replaced, "execute", None), "effect", None)
    entering = (
        tag_of(node) == "AddTargetReplacement"
        and tag_of(getattr(replaced, "valid_card", None)) == "SpecificObject"
        and getattr(replaced, "destination_zone", None) == "Battlefield"
    )
    return put if entering and tag_of(put) == "PutCounter" else None


#: phase's word for a delayed trigger that goes off once ("when you next cast ...").
_NEXT_EVENT = "WhenNextEvent"


def _of_the_next_creature(unit: AbilityUnit, node: object) -> bool:
    """Whether ``node`` waits for "when you next cast a creature spell this turn"
    (CR 603.7a), set up before it."""
    condition = delayed_trigger_conditions(unit.node).get(id(node))
    watched = getattr(condition, "trigger", None)
    return (
        tag_of(condition) == _NEXT_EVENT
        and str(getattr(watched, "mode", "")) == "SpellCast"
        and filter_core_types(getattr(watched, "valid_card", None)) == ("Creature",)
    )


def _of_a_lone_attack(unit: AbilityUnit, node: object) -> bool:
    """Whether ``node`` waits for "whenever a creature you control attacks alone this
    turn" (CR 603.7a, 506.5), set up before it."""
    waits = delayed_trigger_conditions(unit.node).get(id(node))
    return having.waits_on_a_lone_attack(getattr(waits, "trigger", None))


#: A counter that gives the creature an Equipment is attached to +1/+0 (CR 122.1j), and
#: that Equipment as :mod:`having` names it.
_HONE = "hone"
RULE_HONE = "CR 122.1j"
_AN_EQUIPMENT = "Subtype:Equipment"


def _equipment_of_yours(target: object) -> bool:
    """Whether a counter goes on the Equipment you control, each of them or one."""
    return filter_controller(target) == "You" and "Equipment" in filter_subtypes(target)


def _placement_link(
    tree: ConceptTree,
    unit: AbilityUnit,
    c: ConceptNode,
    base: BoostLink,
    out: list,
    gone: list,
) -> None:
    node = c.node
    tag = tag_of(node) or ""
    entering = _entering_counters(node)
    if base.delivery.startswith("triggered:") and _of_the_next_creature(unit, node):
        # it waits for a creature spell of yours that very turn; what you activate or
        # cast yourself you keep for such a turn
        base = replace(base, condition=_NEXT_EVENT)
    put = node if entering is None else entering
    kind = counter_kind(put)

    def leave(reason: str) -> None:
        gone.append(LeftOut(base.card, base.unit, tag, reason))

    if id(node) in earthbend_effects(unit) | animated_land(unit):
        leave(EARTHBEND)
        return
    if tag != "MoveCounters" and effect_owner_rebinds_kind(unit.node, node):
        leave(EACH_KIND)
        return
    target = getattr(node, "target", None)
    keyword = counter_keyword(kind)
    power, toughness = counter_pt(kind)
    made = None
    if tag_of(target) == "LastCreated" or named_object(unit, node) is MADE_TOKEN:
        size = _made_bearer(unit, node, target)
        many = _made_number(unit, node)
        if size is None or many is None or tag != "PutCounter" or power <= 0:
            leave(TOKEN_COUNTERS)
            return
        made = (*size, many)
    recipient = _recipient(unit, c) if entering is None else "yours"
    hones = kind == _HONE and _equipment_of_yours(target)
    if hones:
        power, toughness = 1, 0
    if not (power > 0 or toughness > 0 or keyword):
        if power < 0 or toughness < 0:
            if recipient != "opponents":
                leave(MINUS_COUNTER)
                return
        elif not feeds_own_static(unit, tree, c):
            leave(NOT_A_BODY_COUNTER)
            return
        elif recipient == "self" and "Creature" not in tree.card_types:
            leave(COUNTED_BY_ITS_STATIC)
            return
            # a counter its own static turns into P/T (Rose Tyler): a body change
            # through that static, read as the counter it is
    count, how = _quantity(getattr(put, "count", MISSING))
    counts = ""
    times = 0
    if how == "counted":
        counts, times = _boost_count(getattr(put, "count", MISSING))
        counts = _taken_from(unit, counts)
        counts = _after_its_mill(unit, node, counts)
        taken = how_many.of_the_taken(
            getattr(put, "count", MISSING), _before(unit, node)
        )
        counts, times = taken if taken[0] else (counts, times)
        counts = how_many.of_the_paid(counts, _before(unit, node), base.delivery)
        times = times or int(bool(counts))
        if _one_a_card(unit, getattr(put, "count", MISSING)):
            count, how, counts, times = 1, "fixed", "", 0
    enters = unit.origin == "replacement"
    obj = _object(unit, node) if entering is None else None
    if enters and recipient != "self":
        # "each other creature you control enters with an additional +1/+1
        # counter" (Metallic Mimic): each entering creature the replacement watches
        obj = getattr(unit.node, "valid_card", None)
    whom = _whom(tree, unit, node, obj, recipient, group=acts_on_a_group(node, unit))
    if whom and _of_a_lone_attack(unit, node):
        whom |= {"narrowed": (*whom.get("narrowed", ()), "AttackingAlone")}
    asks, conditional = _unit_asks(unit, node), _conditional(unit, node)
    if base.condition == _NEXT_EVENT:
        asks, conditional = (f"{having.ENTERS}NonToken", 1, False), True
    if hones and asks is None and not conditional:
        whom = {"who": "one", "side": "yours"}
        if tag == "PutCounterAll" and count == 1:
            # "on each Equipment you control": as many as you have, the creature with
            # one more each
            count, how, times = None, "counted", 1
            counts = f"{how_many.PERMANENT}{_AN_EQUIPMENT}"
        else:
            # the creature the Equipment is on, where you have one
            asks, conditional = (_AN_EQUIPMENT, 1, False), True
    if whom is None:
        leave(NO_CREATURE)
        return
    out.append(
        replace(
            base,
            rule=RULE_HONE
            if hones
            else RULE_KEYWORD_COUNTER
            if keyword
            else RULE_COUNTER,
            verb=tag,
            power=power,
            toughness=toughness,
            amount=how or ("fixed" if tag == "MoveCounters" else ""),
            counter=kind,
            count=count,
            counts=counts,
            count_per=(power * times, toughness * times),
            keywords=(normalised_keyword_name(keyword),) if keyword else (),
            held=COUNTER,
            enters_with=enters,
            delayed=_past_combat(unit, node),
            on_its_return=_on_its_return(unit, node),
            conditional=conditional,
            condition=_condition(unit, node),
            price=price_of(unit, node),
            price_kind=price_kind_of(unit),
            condition_reads=_condition_reads(unit, node),
            asks=asks,
            line_asks=_line_asks(unit, node),
            on_made=made,
            each_of=_each_of(unit, c.node),
            **whom,
            **_record_facts(tree, node),
        )
    )


#: A delayed trigger that waits for a later step of the turn, a turn to come, or an
#: exiled card's return (Lagrella: as she leaves, CR 610.3)
_LATER_STEP = ("AtNextPhase", "AtNextPhaseForPlayer", "WhenEntersBattlefield")


def _past_combat(unit: AbilityUnit, node: object) -> bool:
    """Whether a delayed trigger (CR 603.7) puts a counter on past the turn's combat
    damage: at a later step, or as damage is dealt. One that waits for an attack or a
    cast comes before it."""
    if not in_delayed_trigger(unit, node):
        return False
    waits = delayed_trigger_conditions(unit.node).get(id(node))
    event = getattr(waits, "trigger", None)
    return tag_of(waits) in _LATER_STEP or (
        event is not None and trigger_def_event(event) == "deals_damage"
    )


def _record_facts(tree: ConceptTree, node: object) -> dict[str, Any]:
    """A placement's record facts (``links.terms``' views, on the controller's
    share), as the enter and graveyard links read them; none where the
    instruction has no record (a replacement's "enters with")."""
    found = terms.site(tree, node)
    if found is None:
        return {}
    rec = terms.resolved(found.record, "you")
    site = found if rec is found.record else dataclasses.replace(found, record=rec)
    return {
        "own_condition": terms.own_condition(site),
        "cast_elsewhere": terms.cast_elsewhere(site),
        "optional": terms.optional(site),
        "opponent_decides": terms.decided(site),
        "sacrifices": terms.creatures_given(site),
        "spends": terms.supplies_given(site),
        "counter_uses": terms.counters_given(site),
        "branch": legacy.branches(site),
        "instruction": terms.place_of(tree, node),
        "acts_on": terms.acts_on(tree, node),
    }


#: A cost leaf's tag -> the kind of price it is (:attr:`BoostLink.price`).
_PRICE_KINDS: Mapping[str, str] = {
    "Mana": "mana",
    "PayLife": "life",
    "PayEnergy": "energy",
    "TapCreatures": "tap",
    "Discard": "card",
    "Sacrifice": "permanent",
}


def price_of(unit: AbilityUnit, node: object) -> str:
    """:attr:`BoostLink.price` of the instruction ``node``: it sits under a wrapper
    that asks whether you paid (:data:`PAID_THEN`), in a trigger whose payment is a
    ``PayCost``'s cost leaves or an optional discard or sacrifice."""
    if unit.origin != "trigger":
        return ""
    nodes = tuple(iter_typed_nodes(unit.node))
    paid_first = any(
        (cond := getattr(wrap, "condition", None)) not in (None, MISSING)
        and terms.condition_leaf(cond) in PAID_THEN
        and any(inside is node for inside in iter_typed_nodes(wrap))
        for wrap in nodes
    )
    if not paid_first:
        return ""
    kinds: list[str] = []
    for made in nodes:
        tag = tag_of(made) or ""
        if tag == "PayCost":
            leaves = iter_cost_leaves(getattr(made, "cost", None))
            kinds += [
                _PRICE_KINDS.get(t, t.lower()) for n in leaves if (t := tag_of(n))
            ]
        elif tag in ("Discard", "Sacrifice") and effect_wrapper_field(
            unit.node, made, "optional"
        ):
            any_one = tag == "Sacrifice" or bought_with_a_card(unit.node, node)
            kinds.append(_PRICE_KINDS[tag] if any_one else "cards of a kind")
    found = tuple(dict.fromkeys(kinds))
    return found[0] if len(found) == 1 else "compound" if found else ""


def price_mana_of(unit: AbilityUnit) -> int:
    """:attr:`BoostLink.price_mana`: the mana of a trigger's own payment."""
    paid = [n for n in iter_typed_nodes(unit.node) if tag_of(n) == "PayCost"]
    if unit.origin != "trigger" or len(paid) != 1:
        return 0
    return ability_cost(getattr(paid[0], "cost", None)).mana


def price_kind_of(unit: AbilityUnit) -> str:
    """:attr:`BoostLink.price_kind`: the one kind of ANOTHER creature of yours a
    trigger's tap price names, one of them; ``""`` for any other payment."""
    if unit.origin != "trigger":
        return ""
    found = [
        filt
        for made in iter_typed_nodes(unit.node)
        if tag_of(made) == "PayCost"
        for leaf in iter_cost_leaves(getattr(made, "cost", None))
        if tag_of(leaf) == "TapCreatures"
        and getattr(getattr(leaf, "requirement", None), "count", None) == 1
        and (filt := getattr(leaf, "filter", None)) is not None
        and _side_of(filt, group=True) == "yours"
        and _is_other(filt)
    ]
    kinds = {tuple(t for t in _narrowing(f) if t != "Untapped") for f in found}
    return " & ".join(kinds.pop()) if len(kinds) == 1 else ""


#: "enchanted" and "equipped" are one tag whose ``kind`` tells them apart.
_WEARS = "HasAttachment"


def _narrowed(filt: object) -> tuple[str, ...]:
    """``deaths._narrowing``'s tokens with two facts it drops: the KIND of attachment
    ("enchanted": ``HasAttachment:Aura``; "equipped": ``HasAttachment:Equipment``), and
    of a choice whose arms share a token the one each arm adds ("each Frog, Rabbit,
    Raccoon, or Squirrel you control that entered this turn": Oakhollow Village)."""
    tokens = _narrowing(filt)
    if _WEARS in tokens and len(kinds := attachment_kinds(filt)) == 1:
        tokens = tuple(f"{t}:{min(kinds)}" if t == _WEARS else t for t in tokens)
    if tag_of(filt) == "Or" and tokens and not tokens[0].startswith("Either:"):
        rest = [set(_narrowing(a)) - set(tokens) for a in list_field(filt, "filters")]
        if all(rest) and len(own := sorted({min(arm) for arm in rest})) > 1:
            tokens = (f"Either:{'|'.join(own)}", *tokens)
    return tokens


def _is_other(filt: object) -> bool:
    return any(tag_of(p) == "Another" for p in getattr(filt, "properties", ()) or ())


def _beside_itself(watched: object) -> object | None:
    """The other arm of "this creature or another Human you control" (phase's ``Or`` of
    the source and one typed "another"); ``None`` for any other watched object."""
    arms = getattr(watched, "filters", None) if tag_of(watched) == "Or" else None
    others = [a for a in arms or () if tag_of(a) != "SelfRef"]
    one = len(others) == 1 and len(arms or ()) == 1 + len(others)
    return others[0] if one and _is_other(others[0]) else None


def _conditional(unit: AbilityUnit, node: object, static: object = None) -> bool:
    """Whether the wrapper that owns ``node``, the trigger or the reflexive clause it
    sits inside states a condition, or the ``static`` it confers its own."""
    return any(cond not in (None, MISSING) for cond in _conditions(unit, node, static))


def _conditions(
    unit: AbilityUnit, node: object, static: object = None
) -> tuple[object, ...]:
    """The conditions that gate ``node``, nearest first: that of the ``static`` an
    effect confers ("If five or more mana was spent to cast that spell, it also gains
    double strike": phase writes it on the static), its owning wrapper's, the
    trigger's, the reflexive clause it sits inside (``reads.
    effect_reflexive_condition``: a later sentence of "When you do, if ...");
    ``None`` for each that is unset. An instruction further down an "instead"
    ("instead put a +1/+1 counter on it and it gets +1/+1") has the "instead"'s. A
    spell's first condition is its first sentence's: "Put a +1/+1 counter on target
    creature you control if its power is 4 or greater. Then that creature gets +1/+1"
    raises it whatever its power."""
    past = unit.origin == "ability" and gating_wrappers(unit.node, node).crossed
    return (
        getattr(static, "condition", None),
        effect_wrapper_field(unit.node, node, "condition"),
        _of_its_instead(unit, node),
        None if past else getattr(unit.node, "condition", None),
        effect_reflexive_condition(unit.node, node),
        _restriction(unit),
    )


def _of_its_instead(unit: AbilityUnit, node: object) -> object | None:
    """The condition of the "instead" ``node`` is a part of (``reads.effect_arms``)."""
    arms = effect_arms(unit.node).get(id(node), ())
    taken = [a.group for a in arms if (a.kind, a.arm) == ("instead", "taken")]
    return getattr(taken[-1], "condition", None) if taken else None


def _restriction(unit: AbilityUnit) -> object | None:
    """The condition an activated ability's "Activate only if ..." states (CR 602.5:
    phase's ``RequiresCondition``), ``None`` with none."""
    for r in list_field(unit.node, "activation_restrictions"):
        if tag_of(r) == "RequiresCondition":
            data = getattr(r, "data", None)
            return getattr(data, "inner", data)
    return None


def _condition_reads(
    unit: AbilityUnit, node: object, static: object = None
) -> tuple[tuple[str, int], ...]:
    """What the same condition reads (``reads.condition_reads``), ``()`` with none."""
    for cond in _conditions(unit, node, static):
        if cond is not None and cond is not MISSING:
            return condition_reads(cond)
    return ()


def _unit_asks(
    unit: AbilityUnit, node: object, static: object = None
) -> tuple[str, int, bool] | None:
    """What the same condition asks you to have (:func:`asked`)."""
    for cond in _conditions(unit, node, static):
        if cond is not None and cond is not MISSING:
            return turn_asks(cond)
    if unit.origin != "trigger":
        return None
    return rare_conditions.attacks_a_battle(unit.node)


def _line_asks(unit: AbilityUnit, node: object) -> tuple[str, int, bool] | None:
    """:attr:`BoostLink.line_asks` of the placement ``node``."""
    before = [one.node for one in unit.effects]
    at = next((i for i, one in enumerate(before) if one is node), 0)
    may = at > 0 and effect_wrapper_field(unit.node, before[at - 1], "optional") is True
    cond = effect_wrapper_field(unit.node, node, "condition")
    if cond in (None, MISSING):
        return None
    return rare_conditions.of_its_own_line(cond, before[:at], may=may)


def _condition(unit: AbilityUnit, node: object, static: object = None) -> str:
    """The signature (``terms.condition_leaf``) of the condition
    :func:`_conditional` finds, the nearest first; ``""`` with none."""
    for cond in _conditions(unit, node, static):
        if cond is not None and cond is not MISSING:
            return terms.condition_leaf(cond)
    return ""


def _pump_held(unit: AbilityUnit, c: ConceptNode, duration: str, delivery: str) -> str:
    """How a pump is held (:func:`_held_of`): the turn where phase drops the duration
    of enlist's (CR 702.154a, "until end of turn") or of a spell's own pump (a lasting
    one is ``Permanent`` in the tree)."""
    held = _held_of(unit, c.node, duration, perpetual=c.perpetual, timed=True)
    dropped = held == UNREAD and not in_delayed_trigger(unit, c.node)
    return TURN if dropped and delivery in (ENLISTED, "spell") else held


def _named_before(unit: AbilityUnit, c: ConceptNode) -> object | None:
    """The instruction before ``c`` in its ability that names the object ``c``'s "it" is
    ("Target creature gets +2/+2 ... instead put a +1/+1 counter on it and it gets
    +1/+1"); ``None`` where the tree names none ("If target creature has toughness 5 or
    greater, it gets +4/-4": the target is in the condition's words alone)."""
    named = None
    for one in unit.effects:
        if one.node is c.node:
            break
        if tag_of(getattr(one.node, "target", None)) in OBJECT_FILTER_TAGS:
            named = one.node
    return named


def _whom_it_names(
    tree: ConceptTree, unit: AbilityUnit, first: object | None
) -> dict | None:
    """:func:`_whom` of an "it" phase writes on the card itself and our overlay marks
    (``reads.ANAPHORIC``): the object of ``first`` (:func:`_named_before`), and unknown
    where none is named, never the spell, which is no creature on the battlefield."""
    if first is None:
        return {"who": "unknown", "side": ""}
    target = getattr(first, "target", None)
    side = object_recipient(unit, target, first)
    return _whom(tree, unit, first, target, side, group=acts_on_a_group(first, unit))


def _pump_link(
    tree: ConceptTree,
    unit: AbilityUnit,
    c: ConceptNode,
    base: BoostLink,
    out: list,
    gone: list,
) -> None:
    node = c.node
    power, toughness, how, x_signs = _pump_pt(node)
    counts, count_per = _counted(
        [(f, getattr(node, f, MISSING)) for f in ("power", "toughness")]
    )
    duration = effect_owner_duration(unit.node, node) or node_duration(node) or ""
    if ANAPHORIC in c.subject:
        first = _named_before(unit, c)
        whom = _whom_it_names(tree, unit, first)
        if first is not None:
            base = replace(base, acts_on=terms.acts_on(tree, first))
    else:
        whom = _whom(
            tree,
            unit,
            node,
            _object(unit, node),
            _recipient(unit, c),
            group=acts_on_a_group(node, unit),
        )
    if whom is None:
        gone.append(LeftOut(base.card, base.unit, tag_of(node) or "", NO_CREATURE))
        return
    out.append(
        replace(
            base,
            rule=RULE_PT,
            verb=tag_of(node) or "",
            power=power,
            toughness=toughness,
            amount=how,
            counts=counts,
            count_per=count_per,
            x_signs=x_signs,
            lowered_count=_counts_down(node),
            held=_pump_held(unit, c, duration, base.delivery),
            duration=duration,
            conditional=_conditional(unit, node),
            condition=_condition(unit, node),
            price=price_of(unit, node),
            price_kind=price_kind_of(unit),
            condition_reads=_condition_reads(unit, node),
            asks=_unit_asks(unit, node),
            **whom,
        )
    )


def _group_before(unit: AbilityUnit, node: object) -> object | None:
    """The filter of the effect just before ``node`` where it acted on every creature
    of it on the battlefield ("creatures you control get +2/+1; those creatures also
    gain trample"), ``None`` where it acted on one, on cards of another zone
    ("return all artifact cards from your graveyard ... they gain haste") or names
    none."""
    before = None
    for c in unit.effects:
        if c.node is node:
            break
        target = getattr(c.node, "target", None)
        if tag_of(target) in OBJECT_FILTER_TAGS:
            origin = getattr(c.node, "origin", None)
            there = origin in (None, MISSING, "Battlefield")
            all_of = (tag_of(c.node) or "").endswith("All")
            before = target if all_of and there else None
    return before


def _turned_before(unit: AbilityUnit, node: object) -> object | None:
    """The filter of the target the effect just before ``node`` transforms, ``None``
    where it transforms the card itself or does something else."""
    before = None
    for c in unit.effects:
        if c.node is node:
            break
        target = getattr(c.node, "target", None)
        turned = tag_of(c.node) == "Transform" and tag_of(target) != "SelfRef"
        before = target if turned and tag_of(target) in OBJECT_FILTER_TAGS else None
    return before


def _incubated(tree: ConceptTree) -> int:
    """The +1/+1 counters on the Incubator token the card's own line makes (CR 701.53a);
    0 where none of its lines states a number."""
    return max(
        (
            _quantity(getattr(c.node, "count", None))[0] or 0
            for unit in tree.units
            for c in unit.effects
            if tag_of(c.node) == "Incubate"
        ),
        default=0,
    )


def _chosen_kind(unit: AbilityUnit) -> object | None:
    """The filter of the choice heading ``unit``'s chain (phase's ``TargetOnly``)
    where it narrows the creature: "target Mouse you control gains your choice of
    ...", whose keyword phase puts on the "it" (Manifold Mouse). ``None`` for any
    other head."""
    head = getattr(getattr(unit.node, "execute", unit.node), "effect", None)
    found = getattr(head, "target", None) if tag_of(head) == "TargetOnly" else None
    return found if found is not None and _narrowed(found) else None


def _removed_to_do_it(tree: ConceptTree, unit: AbilityUnit) -> Uses | None:
    """The uses the card's own counters pay for where the trigger may remove one and
    does the rest only "when you do" or "if you do" ("you may remove an oil counter
    from this creature. When you do, ..."): the reading of counters a cost removes
    (``supplies.counted_counter_uses``; CR 118.12: the action is a cost)."""
    if unit.origin != "trigger":
        return None
    nodes = tuple(iter_typed_nodes(unit.node))
    then = any(
        (cond := getattr(n, "condition", None)) not in (None, MISSING)
        and terms.condition_leaf(cond) in PAID_THEN
        for n in nodes
    )
    paid = [
        n
        for n in nodes
        if then
        and tag_of(n) == "RemoveCounter"
        and tag_of(getattr(n, "target", None)) == "SelfRef"
        and effect_wrapper_field(unit.node, n, "optional")
    ]
    return fewer_uses(*(counted_counter_uses(tree, n) for n in paid))


def _made_for_a_turn(
    unit: AbilityUnit, node: object, base: BoostLink
) -> tuple[int, int, int] | None:
    """:attr:`BoostLink.on_made` of an ability's one-turn grant to the tokens it just
    made ("They gain menace and haste until end of turn"); ``None`` for a spell's, which
    the trick number reads, and where the tokens' size or number is not printed."""
    target = getattr(node, "target", None)
    if tag_of(target) != "LastCreated" or base.delivery == "spell":
        return None
    size, many = _made_bearer(unit, node, target), _made_number(unit, node)
    return None if size is None or many is None else (*size, many)


def _generic_links(
    tree: ConceptTree, unit: AbilityUnit, base: BoostLink, out: list, gone: list
) -> None:
    """The statics a resolving ``GenericEffect`` confers: P/T and keywords, for
    its duration (``crosswalk.generic_effect_boosts`` with every static)."""
    for recipient, node, st in generic_effect_boosts(unit, raises_only=False):
        mods = list(getattr(st, "modifications", None) or ())
        power, toughness, how, x_signs = _pt_of_mods(mods)
        counts, count_per = _counted(_mod_stats(mods))
        keywords = _keywords_of_mods(mods)
        duration = node_duration(node) or ""
        held = _held_of(unit, node, duration)
        own = getattr(node, "target", None)
        itself = tree.is_type("Creature") and tag_of(own) in (None, *_IT, "SelfRef")
        itself = itself and tag_of(getattr(st, "affected", None)) == "SelfRef"
        printed = (tree.power, tree.toughness) if itself else (None, None)
        base_set = (
            _base_of_mods(
                mods,
                creature=itself or _names_creatures(own),
                printed=printed,
                affected=getattr(st, "affected", None),
            )
            if held == TURN
            else None
        )
        base_x = False
        if held == TURN and base_set is None:
            own_size = base_of_its_own(tree, unit, mods)
            base_set, base_x = own_size or (None, False)
        if not (power or toughness or how in ("x", "counted") or keywords or base_set):
            continue
        if id(node) in animated_land(unit):
            gone.append(LeftOut(base.card, base.unit, "GenericEffect", EARTHBEND))
            continue
        affected = getattr(st, "affected", None)
        tracked = group_grant_statics(unit.node, unit).get(id(st))
        reach = recipient
        if tag_of(tracked) in OBJECT_FILTER_TAGS:
            # "those creatures gain flying" after a placement on each creature you
            # control (Elspeth, Storm Slayer): that group, its side the filter's
            obj, group, reach = tracked, True, "group"
        elif (chosen := set_it_names(unit, st, affected)) is not None:
            # "Choose any number of creatures with different powers. Each of them gets
            # +X/+X": every creature of that set
            obj, group, reach = chosen_filter(chosen), True, "group"
        elif tag_of(affected) in _IT:
            obj = own if own is not None and tag_of(own) not in _IT else None
            obj = obj if obj is not None else named_object(unit, node)
            pumped = _group_before(unit, node) if obj is None else None
            obj, group = pumped or obj, pumped is not None
            obj = obj if obj is not None else _chosen_kind(unit)
        else:
            obj, group = affected, tag_of(affected) != "SelfRef"
        whom = _whom(tree, unit, node, obj, reach, group=group)
        if whom is None:
            gone.append(LeftOut(base.card, base.unit, "GenericEffect", NO_CREATURE))
            continue
        out.append(
            replace(
                base,
                on_made=_made_for_a_turn(unit, node, base) if held == TURN else None,
                to_made="LastCreated" in (tag_of(own), tag_of(affected)),
                rule=RULE_PT if (power or toughness or how) else RULE_KEYWORD,
                verb="GenericEffect",
                power=power,
                toughness=toughness,
                amount=how,
                counts=counts,
                count_per=count_per,
                x_signs=x_signs,
                lowered_count=-1 in pt_mod_signs(st),
                keywords=keywords,
                held=held,
                duration=duration,
                base_set=base_set,
                base_x=base_x,
                conditional=_conditional(unit, node, st),
                condition=_condition(unit, node, st),
                second_of=_second_of(unit, node),
                instruction=terms.place_of(tree, node),
                either=_branch_of(unit, node),
                branch=_die_row(tree, node),
                acts_on=terms.acts_on(tree, node, affected),
                each_of=_each_of(unit, node),
                price=price_of(unit, node),
                price_kind=price_kind_of(unit),
                condition_reads=_condition_reads(unit, node, st),
                asks=_unit_asks(unit, node, st),
                option=option_of(tree, unit, node=node),
                **whom,
            )
        )


def _attach_link(
    tree: ConceptTree,
    unit: AbilityUnit,
    c: ConceptNode,
    base: BoostLink,
    out: list,
    gone: list,
) -> None:
    node = c.node
    target = getattr(node, "target", None)
    itself = getattr(node, "attachment", MISSING) in (MISSING, None) or (
        tag_of(getattr(node, "attachment", None)) == "SelfRef"
    )
    if not itself and _attaches_itself(tree, unit, node):
        itself = True
    if itself and _attaches_what_it_puts(tree, unit, node):
        itself = False
    recipient = "yours" if tag_of(target) in OBJECT_FILTER_TAGS else "unknown"
    whom = _whom(tree, unit, node, target, recipient, group=False)
    if whom is None:
        gone.append(LeftOut(base.card, base.unit, "Attach", NO_CREATURE))
        return
    if itself and _onto_a_newcomer(tree, unit, target):
        whom = {**whom, "who": "one", "side": "yours"}
    out.append(
        replace(
            base,
            rule=RULE_ATTACH,
            verb="Attach",
            held=ATTACHED,
            moves="itself" if itself else _moved(node),
            moves_kind="" if itself else _moved_kind(node),
            onto_player=names_a_targeted_player(target),
            first_bearer=_made_bearer(unit, node, target) if itself else None,
            bearer_chance=_die_share(unit, node) if itself else 1.0,
            bearer_paid=itself and _made_for_a_cost(unit, node, target),
            # (of the card's own attach the statics it carries say what they ask)
            conditional=not itself and _conditional(unit, node),
            condition="" if itself else _condition(unit, node),
            condition_reads=() if itself else _condition_reads(unit, node),
            **whom,
        )
    )


def _moved(node: object) -> str:
    """:data:`WORN` for an ``Attach`` of what the card itself wears ("an Equipment that
    was attached to Zack Fair"), ``another`` for one of any other attachment."""
    held = filter_predicates(getattr(node, "attachment", None))
    return WORN if "AttachedToSource" in held else "another"


def _moved_kind(node: object) -> str:
    """:attr:`BoostLink.moves_kind` of an ``Attach``."""
    moved = getattr(node, "attachment", None)
    if tag_of(moved) != "Typed" or getattr(moved, "controller", None) != "You":
        return ""
    kinds = _narrowing(moved)
    return kinds[0] if len(kinds) == 1 and kinds[0] in having.PERMANENTS else ""


def _onto_a_newcomer(tree: ConceptTree, unit: AbilityUnit, target: object) -> bool:
    """Whether an Equipment's trigger puts it on a creature of yours that has just come:
    the one it watches enter ("Whenever a Ninja you control enters, you may attach this
    Equipment to it") or the token it makes at another moment than its own arrival
    ("Whenever you cast your second spell each turn, create a 1/1 ... You may attach
    this Equipment to it"). What it brings as it arrives is its first bearer's
    (:func:`_made_bearer`)."""
    if "Equipment" not in tree.card_subtypes or unit.origin != "trigger":
        return False
    watched = getattr(unit.node, "valid_card", None)
    if tag_of(watched) == "SelfRef":
        return False
    if tag_of(target) in _MADE:
        return _made_before(unit, None)
    return tag_of(target) == "TriggeringSource" and filter_controller(watched) == "You"


def _fixed(q: object) -> int | None:
    """A fixed amount (phase's ``Fixed``, its 0 left out), ``None`` for any other."""
    count, how = _quantity(q)
    return (count or 0) if how == "fixed" else None


def _made_bearer(
    unit: AbilityUnit, node: object, target: object
) -> tuple[int, int] | None:
    """The printed size of the creature the ability makes and attaches the card to
    (:attr:`BoostLink.first_bearer`): the one creature it made before the attach
    (phase's ``LastCreated`` / ``AmassedArmy``), ``None`` where a die, a choice or an
    amount decides it."""
    if tag_of(target) not in _MADE:
        return None
    nodes = [c.node for c in unit.effects]
    at = next((i for i, n in enumerate(nodes) if n is node), 0)
    if any(tag_of(n) == "RollDie" for n in nodes) and _die_share(unit, node) == 1:
        return None  # the die decides something else of it
    for made in reversed(nodes[:at]):
        tag = tag_of(made)
        if tag == "Amass":
            n = _fixed(getattr(made, "count", None))
            return None if n is None else (n, n)
        if tag in _FACE_DOWN:
            return _FACE_DOWN_SIZE
        if tag == "Token" and "Creature" in (getattr(made, "types", None) or ()):
            p, t = (_fixed(getattr(made, k, None)) for k in ("power", "toughness"))
            return None if p is None or t is None else (p, t)
    return None


def _die_share(unit: AbilityUnit, node: object) -> float:
    """The share of a die's results that do ``node`` (its row's numbers over its
    sides), 1.0 where no die's row holds it."""
    for c in unit.effects:
        if tag_of(c.node) != "RollDie":
            continue
        rows = [
            r
            for r in getattr(c.node, "results", None) or ()
            if any(n is node for n in iter_typed_nodes(r))
        ]
        if rows:
            sides = getattr(c.node, "sides", None) or 1
            return sum(r.max - r.min + 1 for r in rows) / sides
    return 1.0


def _made_before(unit: AbilityUnit, node: object) -> bool:
    """Whether the ability makes a creature token before ``node`` (``None``: at all)."""
    nodes = [c.node for c in unit.effects]
    at = next((i for i, n in enumerate(nodes) if n is node), len(nodes))
    return any(
        tag_of(n) == "Token" and "Creature" in (getattr(n, "types", None) or ())
        for n in nodes[:at]
    )


def _made_number(unit: AbilityUnit, node: object) -> int | None:
    """How many tokens the last maker before ``node`` in the ability makes, ``None``
    for a counted number."""
    nodes = [c.node for c in unit.effects]
    at = next((i for i, n in enumerate(nodes) if n is node), 0)
    makers = [n for n in nodes[:at] if tag_of(n) == "Token"]
    return _fixed(getattr(makers[-1], "count", None)) if makers else None


def _made_for_a_cost(unit: AbilityUnit, node: object, target: object) -> bool:
    """Whether a payment (phase's ``PayCost``) comes before the attach to a made
    creature in the same ability ("you may pay {2}. If you do, create ...")."""
    if tag_of(target) not in _MADE:
        return False
    nodes = [c.node for c in unit.effects]
    at = next((i for i, n in enumerate(nodes) if n is node), 0)
    return any(tag_of(n) == "PayCost" for n in nodes[:at])


@functools.cache
def rule_tokens() -> Mapping[str, Any]:
    """The tokens the rules define that change a creature (``data/rule_tokens.json``,
    CR 111.10), by phase's token name: one row a token."""
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/rule_tokens.json")
    return json.loads(path.read_text(encoding="utf-8"))["tokens"]


def _token_link(
    tree: ConceptTree, unit: AbilityUnit, node: object, base: BoostLink
) -> BoostLink | None:
    """The link of a token that acts on a creature by its own text: an Equipment
    token's statics (phase's ``static_abilities``), a Role's or a Mutagen's by its row
    of :func:`rule_tokens`; one whose text nothing gives stays ``token_unread`` alone.
    ``None``: a token of another kind."""
    types = set(getattr(node, "types", None) or ())
    row = rule_tokens().get(str(getattr(node, "name", "") or ""))
    if not (_ATTACHERS & types) and row is None:
        return None
    made = replace(
        base,
        rule=RULE_TOKEN,
        verb="Token",
        conditional=_conditional(unit, node),
        condition=_condition(unit, node),
        condition_reads=_condition_reads(unit, node),
        price=price_of(unit, node),
        price_mana=price_mana_of(unit),
        held=ATTACHED,
        who="bearer",
        token_unread=True,
    )
    count, how = _quantity(getattr(node, "count", None))
    if "Equipment" in types:
        return (
            _equipment_token(unit, node, made) if (count, how) == (1, "fixed") else made
        )
    sets = (row or {}).get("base")
    small = cast("tuple[int, int]", tuple(sets)) if sets else None
    if row is None or ("power" not in row and small is None):
        return made  # its text sets or grants what no reading here sizes
    known = {
        "rule": row["rule"],
        "token": str(getattr(node, "name", "")),
        "power": row.get("power", 0),
        "toughness": row.get("toughness", 0),
        "sets_base": small is not None,
        "base_set": small,
        "amount": how,
        "count": count,
        "keywords": tuple(row.get("keywords", ())),
        "turns_later": int(row.get("turns_later", 0)),
    }
    if row["held"] == COUNTER:
        if tag_of(getattr(node, "owner", None)) not in (None, "Controller"):
            return None  # another player's: their creature explores (Get Lost)
        return replace(made, **known, held=COUNTER, who="one", side="yours")
    onto = getattr(node, "attach_to", None)
    itself = tag_of(onto) == "SelfRef" or (
        # "attached to it": the card itself, where nothing earlier names another
        tag_of(onto) in _IT
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
        and not any(
            tag_of(getattr(c.node, "target", None)) in OBJECT_FILTER_TAGS
            or "Creature" in (getattr(c.node, "types", None) or ())
            for c in unit.effects
        )
    )
    recipient = "self" if itself else "yours"
    each = _done_for_each(unit, node) if tag_of(onto) == "ParentTarget" else None
    if each is not None:
        onto = each  # "for each creature your opponents control, ... that creature"
    elif not itself and (named := named_object(unit, node)) is not None:
        # "attached to it": the object the chain's target thread names
        onto = named
        if set(filter_inzone_zones(cast("Any", onto))) - {"Battlefield"}:
            return None  # a card it puts there: in that body's size (``enters.role``)
    if not itself and tag_of(onto) not in OBJECT_FILTER_TAGS:
        return made
    whom = _whom(tree, unit, node, onto, recipient, group=each is not None)
    # "create a Rat token. Then for each Rat you control, create a Role attached to it"
    known["to_made"] = each is not None and _made_before(unit, node)
    return None if whom is None else replace(made, **{**known, **whom})


def _done_for_each(unit: AbilityUnit, node: object) -> object | None:
    """The objects an effect is done once for each of (phase's ``repeat_for`` of an
    ``ObjectCount``, on the ability or on the effect's own clause), as their filter;
    ``None`` where it is done once."""
    repeats = getattr(unit.node, "repeat_for", None)
    if repeats in (None, MISSING):
        repeats = effect_wrapper_field(unit.node, node, "repeat_for")
    counted = getattr(repeats, "qty", None)
    return (
        getattr(counted, "filter", None) if tag_of(counted) == "ObjectCount" else None
    )


def _equipment_token(unit: AbilityUnit, node: object, made: BoostLink) -> BoostLink:
    """An Equipment token's one static on the equipped creature, its equip cost and
    where its maker attaches it; ``made`` where its statics raise nothing fixed."""
    got, equip = None, 0
    for sdef in getattr(node, "static_abilities", None) or ():
        mods = list(getattr(sdef, "modifications", None) or ())
        if tag_of(getattr(sdef, "affected", None)) == "SelfRef":
            for mod in mods:
                granted = getattr(mod, "definition", None)
                if tag_of(getattr(granted, "effect", None)) == "Attach":
                    equip = ability_cost(getattr(granted, "cost", None)).mana
            continue
        if getattr(sdef, "condition", None) not in (None, MISSING) or got:
            return made
        power, toughness, how, _x = _pt_of_mods(mods)
        if how in ("", "fixed"):
            got = (power or 0, toughness or 0, _keywords_of_mods(mods))
    if got is None or not any(got) or not equip:
        return made
    onto = [
        tag_of(getattr(c.node, "target", None))
        for c in unit.effects
        if tag_of(c.node) == "Attach"
        and tag_of(getattr(c.node, "attachment", None)) == "LastCreated"
    ]
    return replace(
        made,
        token="Equipment",
        amount="fixed",
        count=1,
        power=got[0],
        toughness=got[1],
        keywords=got[2],
        who="self" if onto and onto[0] == "SelfRef" else "one",
        side="yours",
        token_equip=equip,
        token_attached=bool(onto),
    )


def _attaches_itself(tree: ConceptTree, unit: AbilityUnit, node: object) -> bool:
    """Whether an ``Attach`` whose attachment is an "it" attaches the card itself:
    an Equipment or Aura (CR 301.5, 303.4) whose trigger watches the card itself
    and opens with the attach, so no earlier object names the "it" ("When
    Embercleave enters, attach it to target creature you control"; Concealed
    Weapon's "When this Equipment is turned face up")."""
    return (
        tag_of(getattr(node, "attachment", None)) in _IT | {"TriggeringSource"}
        and bool(_ATTACHERS & set(tree.card_subtypes))
        and unit.origin == "trigger"
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
        and bool(unit.effects)
        and unit.effects[0].node is node
    )


def _attaches_what_it_puts(tree: ConceptTree, unit: AbilityUnit, node: object) -> bool:
    """Whether an ``Attach`` that names no attachment is of the card the instruction
    before it puts onto the battlefield, on a face that can't be attached itself (CR
    301.5, 303.4): "Return target Equipment card from your graveyard to the battlefield
    attached to a creature you control"."""
    if _ATTACHERS & set(tree.card_subtypes):
        return False
    done = [effect.node for effect in unit.effects]
    at = next((i for i, one in enumerate(done) if one is node), 0)
    before = done[at - 1] if at else None
    return (
        tag_of(before) == "ChangeZone"
        and getattr(before, "destination", None) == "Battlefield"
        and tag_of(getattr(before, "target", None)) in OBJECT_FILTER_TAGS
    )


def _double_link(
    tree: ConceptTree,
    unit: AbilityUnit,
    c: ConceptNode,
    base: BoostLink,
    out: list,
    gone: list,
) -> None:
    """A doubling: of power and / or toughness (``DoublePT`` / ``DoublePTAll``, its
    ``mode``; CR 701.10b: "that creature gets +X/+0, where X is that creature's
    power"), held as a pump is; or of the counters of one kind on a permanent
    (``MultiplyCounter``; CR 701.10e), held as counters. The amount is what is
    there, multiplied (:data:`MULTIPLIED`, :attr:`BoostLink.factor`)."""
    node = c.node
    tag = tag_of(node) or ""
    recipient = _recipient(unit, c)
    kind = keyword = ""
    doubled: dict[str, Any] = {"amount": MULTIPLIED}
    if tag == _MULTIPLY_COUNTER:
        kind = counter_kind(node)
        keyword = counter_keyword(kind) or ""
        power, toughness = counter_pt(kind)
        reason = ""
        if not (power or toughness or keyword):
            reason = NOT_A_BODY_COUNTER
        elif (power < 0 or toughness < 0) and recipient != "opponents":
            reason = MINUS_COUNTER
        if reason:
            gone.append(LeftOut(base.card, base.unit, tag, reason))
            return
        factor = getattr(node, "multiplier", None)
        rule, held, duration = RULE_DOUBLE_COUNTERS, COUNTER, ""
    else:
        mode = str(getattr(node, "mode", "") or "")
        power = None if "Power" in mode else 0
        toughness = None if "Toughness" in mode else 0
        factor = getattr(node, "factor", None)
        duration = effect_owner_duration(unit.node, node) or node_duration(node) or ""
        held = _held_of(unit, node, duration, perpetual=c.perpetual, timed=True)
        rule = RULE_DOUBLE_PT
        if held == TURN and isinstance(factor, int) and factor > 1:
            # "+X/+0, where X is that creature's power" (CR 701.10b): a pump counted
            # by the creature's own power, its printed one on itself, your average
            # creature's on another (LOW: what it gained is unread)
            of_itself = recipient == "self"
            doubled = {
                "amount": "counted",
                "counts": having.OWN_POWER if of_itself else how_many.POWER,
                "count_per": (
                    (factor - 1) * (power is None),
                    (factor - 1) * (toughness is None),
                ),
            }
    obj, group = _object(unit, node), acts_on_a_group(node, unit)
    if recipient == "unknown" and tag_of(getattr(node, "target", None)) in _IT:
        # "double the number of counters on each creature that had one put on it this
        # way" after a placement on every creature (Fangs of Kalonia, overloaded)
        before = _group_before(unit, node)
        if before is not None:
            obj, group, recipient = before, True, "group"
    whom = _whom(tree, unit, node, obj, recipient, group=group)
    if recipient == "self" and (turned := _turned_before(unit, node)) is not None:
        # "transform target Incubator token you control. Double the number of +1/+1
        # counters on it": that token, a creature now (CR 701.53a), not the card, which
        # phase types (``test_a_transformed_target_canary``)
        whom = {
            "who": "one",
            "side": _side_of(turned, group=False),
            "targeted": True,
            "came_with": _incubated(tree),
        }
    if whom is None:
        gone.append(LeftOut(base.card, base.unit, tag, NO_CREATURE))
        return
    out.append(
        replace(
            base,
            rule=rule,
            verb=tag,
            power=power,
            toughness=toughness,
            factor=factor if isinstance(factor, int) else 0,
            counter=kind,
            keywords=(normalised_keyword_name(keyword),) if keyword else (),
            held=held,
            duration=duration,
            conditional=_conditional(unit, node),
            condition=_condition(unit, node),
            price=price_of(unit, node),
            price_kind=price_kind_of(unit),
            condition_reads=_condition_reads(unit, node),
            asks=_unit_asks(unit, node),
            **doubled,
            **whom,
        )
    )


def _parked_link(base: BoostLink, c: ConceptNode) -> BoostLink:
    return replace(base, verb=tag_of(c.node) or c.concept, parked=True, who="unknown")


def _unit_links(
    tree: ConceptTree, index: int, unit: AbilityUnit
) -> tuple[list[BoostLink], list[LeftOut]]:
    way = _unit_way(tree, unit)
    paid = ability_cost(getattr(way.ability, "cost", None)) if way.ability else None
    base = BoostLink(
        card=tree.name,
        rule="",
        verb="",
        delivery=unit_delivery(unit, tree)
        if unit.origin != "replacement"
        else "replacement",
        repeatable=way.repeatable,
        mana_in=paid.mana if paid else 0,
        x_symbols=walker_cost(tree, unit).x if way.ability else 0,
        x_other=walker_mana(getattr(way.ability, "cost", None)) if way.ability else 0,
        unit=f"{tree.name}|{index}",
        ability=ability_key(tree, index, unit),
    )
    out: list[BoostLink] = []
    gone: list[LeftOut] = []
    if unit.origin == "static":
        base = replace(base, option=option_of(tree, unit))
        _static_links(tree, unit, base, out, gone)
        return out, gone
    for at, c in enumerate(unit.effects):
        tag = tag_of(c.node) or ""
        base = replace(
            base,
            instruction=terms.place_of(tree, c.node) or f"{unit.origin}|{index}|{at}",
            acts_on=terms.acts_on(tree, c.node) or f"{unit.origin}|{index}|{at}",
            option=option_of(tree, unit, node=c.node),
            either=_branch_of(unit, c.node),
        )
        if c.concept == "place_counter":
            if c.recovered_by:
                out.append(_parked_link(base, c))
            elif tag in _PLACEMENTS:
                _placement_link(tree, unit, c, base, out, gone)
        elif _entering_counters(c.node) is not None:
            _placement_link(tree, unit, c, base, out, gone)
        elif c.concept == "pump" and tag in _PUMPS | {"ApplyPerpetual"}:
            if c.recovered_by:
                out.append(_parked_link(base, c))
            else:
                each = replace(base, each_of=_each_of(unit, c.node))
                _pump_link(tree, unit, c, each, out, gone)
        elif tag == "Attach":
            _attach_link(tree, unit, c, base, out, gone)
        elif tag == "Token" and (token := _token_link(tree, unit, c.node, base)):
            out.append(token)
        elif tag in _DOUBLE_PT or tag == _MULTIPLY_COUNTER:
            if c.recovered_by:
                out.append(_parked_link(base, c))
            else:
                _double_link(tree, unit, c, base, out, gone)
        elif tag in SELF_COUNTER_ACTIONS and not c.recovered_by:
            _action_link(unit, c, base, out, gone)
        elif tag in BY_A_CARD and not c.recovered_by:
            _by_a_card_link(tree, unit, c, base, out, gone)
        elif tag == "ChangeZone" and not c.recovered_by:
            out.extend(_returned_links(tree, unit, c, base))
        elif tag == "Animate" and not c.recovered_by:
            _its_power_link(unit, c, base, out)
    _generic_links(tree, unit, base, out, gone)
    return out, gone


def _action_link(
    unit: AbilityUnit,
    c: ConceptNode,
    base: BoostLink,
    out: list,
    gone: list,
) -> None:
    """A keyword action's +1/+1 counters on the permanent itself
    (:data:`SELF_COUNTER_ACTIONS`): adapt's N, or endure's counter arm on itself;
    endure on another permanent is left out (:data:`ENDURE_OTHER`). Adapt's link is
    not repeatable: a second use puts nothing while its counters stay (CR 701.46a)."""
    node = c.node
    tag = tag_of(node) or ""
    rule, field = SELF_COUNTER_ACTIONS[tag]
    subject = getattr(node, "subject", MISSING)
    if subject is not MISSING and tag_of(subject) != "SelfRef":
        gone.append(LeftOut(base.card, base.unit, tag, ENDURE_OTHER))
        return
    count, how = _quantity(getattr(node, field, MISSING))
    power, toughness = counter_pt(P1P1)
    out.append(
        replace(
            base,
            rule=rule,
            verb=tag,
            power=power,
            toughness=toughness,
            amount=how,
            counter=P1P1,
            count=count,
            held=COUNTER,
            who="self",
            side="yours",
            repeatable=base.repeatable and tag not in (ADAPT, MONSTROSITY, RENOWN),
            conditional=_conditional(unit, node),
            condition=_condition(unit, node),
            price=price_of(unit, node),
            price_kind=price_kind_of(unit),
            condition_reads=_condition_reads(unit, node),
            asks=_unit_asks(unit, node),
        )
    )


def _explorer(unit: AbilityUnit, c: ConceptNode) -> ConceptNode | None:
    """The step that says which creature explores or connives: a connive's own, an
    explore's by the last step before it that names a creature (:data:`_NAMED_BEFORE`)
    or puts one onto the battlefield ("That creature explores": Defossilize); ``None``:
    the card itself."""
    if tag_of(c.node) == "Connive":
        return c
    before = list(unit.effects)[: next(i for i, e in enumerate(unit.effects) if e is c)]
    return next(
        (
            e
            for e in reversed(before)
            if tag_of(e.node) == _NAMED_BEFORE
            or getattr(e.node, "destination", None) == "Battlefield"
        ),
        None,
    )


def _by_a_card_whom(
    tree: ConceptTree, unit: AbilityUnit, c: ConceptNode
) -> dict | None:
    """who / side / narrowed / targeted of the creature that explores or connives
    (:func:`_whom`); ``None`` where it is no creature."""
    if tag_of(c.node) == "ExploreAll":
        who = getattr(c.node, "filter", None)
        return _whom(tree, unit, c.node, who, "yours", group=True)
    step = _explorer(unit, c)
    itself = step is None or tag_of(getattr(step.node, "target", None)) == "SelfRef"
    if itself or step is None:
        body = "Creature" in tree.card_types or "Vehicle" in tree.card_subtypes
        return {"who": "self", "side": "yours"} if body else None
    if tag_of(step.node) not in (_NAMED_BEFORE, "Connive"):
        return {"who": "one", "side": "yours"}  # the creature the step before returned
    obj = _object(unit, step.node)
    group = acts_on_a_group(step.node, unit)
    return _whom(tree, unit, step.node, obj, _recipient(unit, step), group=group)


def _by_a_card_link(
    tree: ConceptTree,
    unit: AbilityUnit,
    c: ConceptNode,
    base: BoostLink,
    out: list,
    gone: list,
) -> None:
    """The +1/+1 counter an explore or a connive puts on its creature where the card it
    shows or discards is no land (:data:`BY_A_CARD`), as a placed counter's link;
    ``count``: how many cards one use looks at or discards for it (connive N; "it
    explores, then it explores again" is one link of two), each its own chance."""
    node = c.node
    tag = tag_of(node) or ""
    if unit.origin == "replacement":
        gone.append(LeftOut(base.card, base.unit, tag, HANDED_ON))
        return
    whom = _by_a_card_whom(tree, unit, c)
    if whom is None:
        gone.append(LeftOut(base.card, base.unit, tag, NO_CREATURE))
        return
    last = out[-1] if out else None
    if last and last.verb == tag == "Explore" and last.count and last.either == "":
        out[-1] = replace(last, count=last.count + 1)
        return
    many = getattr(node, "count", MISSING)
    if tag != "Connive":
        many = effect_wrapper_field(unit.node, node, "repeat_for")
    count, how = _quantity(many) if many not in (None, MISSING) else (1, "fixed")
    counts, times = _count_key(many) if how == "counted" else ("", 0)
    power, toughness = counter_pt(P1P1)
    out.append(
        replace(
            base,
            rule=BY_A_CARD[tag],
            verb=tag,
            power=power,
            toughness=toughness,
            amount=how,
            counter=P1P1,
            count=count,
            counts=counts,
            count_per=(power * times, toughness * times),
            held=COUNTER,
            conditional=_conditional(unit, node),
            condition=_condition(unit, node),
            price=price_of(unit, node),
            price_kind=price_kind_of(unit),
            condition_reads=_condition_reads(unit, node),
            asks=_unit_asks(unit, node),
            each_of=_each_of(unit, c.node),
            **whom,
        )
    )


def _keyword_links(tree: ConceptTree) -> list[BoostLink]:
    """A printed prowess's link (:data:`PROWESS`), keyed on its keyword row
    (``<face>|kw:<keyword>``): +1/+1 on the card itself until end of turn (CR
    514.2's cleanup ends it), each time you cast a noncreature spell (CR 702.108a).
    Printed twice it is one link of +2/+2: each instance triggers on the same cast (CR
    702.108b; Gitaxian Spellstalker)."""
    out: list[BoostLink] = []
    for kw, times in Counter(map(str, tree.card_keywords)).items():
        if normalised_keyword_name(kw) != normalised_keyword_name(PROWESS):
            continue
        out.append(_prowess_link(tree, f"{tree.name}|kw:{kw}", times))
    return out


def _prowess_link(tree: ConceptTree, key: str, times: int = 1) -> BoostLink:
    return BoostLink(
        card=tree.name,
        rule=RULE_PROWESS,
        verb=PROWESS,
        power=times,
        toughness=times,
        amount="fixed",
        held=TURN,
        who="self",
        side="yours",
        delivery=PROWESS_DELIVERY,
        repeatable=True,
        unit=key,
        ability=key,
    )


def _a_creature(sdef: object) -> bool:
    """Whether a static's condition asks only that its source is a creature."""
    cond = getattr(sdef, "condition", None)
    filt = getattr(cond, "filter", None)
    return (
        tag_of(cond) == "SourceMatchesFilter"
        and set(filter_core_types(filt)) == {"Creature"}
        and not filter_predicates(filt)
    )


def _bearer_copy(links: list[BoostLink]) -> list[BoostLink]:
    """An equip's link carries the card's own bearer boosts (what attaching it
    moves), copied from its statics' links: the same facts, never a second boost
    (:attr:`BoostLink.moves`)."""
    bearer = [lk for lk in links if lk.who == "bearer" and lk.verb == "Continuous"]
    if not bearer:
        return links
    power = sum(lk.power or 0 for lk in bearer)
    toughness = sum(lk.toughness or 0 for lk in bearer)
    how = _worst_how(*(lk.amount for lk in bearer))
    keywords = tuple(dict.fromkeys(k for lk in bearer for k in lk.keywords))
    return [
        replace(lk, power=power, toughness=toughness, amount=how, keywords=keywords)
        if lk.verb == "Attach" and lk.moves == "itself"
        else lk
        for lk in links
    ]


_USE_FIELDS: frozenset[str] = frozenset(USE_FACTS)
#: A loyalty ability's cost leaf (CR 606.4).
_LOYALTY_COST = "Loyalty"
#: The cost leaves a use pays in its own right: mana, {T}, loyalty (CR 602.1a).
_PAID_COSTS: frozenset[str] = frozenset({"Mana", "Tap", _LOYALTY_COST})


#: The event a "that many" counter reads one a card (:func:`_one_a_card`).
_DISCARDED = "discarded"

#: phase's tag for "Activate only once each turn" (an ``activation_restrictions``
#: entry; ``deaths._PRICED_RESTRICTIONS`` lists it among the timings).
_ONCE_A_TURN = "OnlyOnceEachTurn"


def _unit_facts(tree: ConceptTree, unit: AbilityUnit) -> dict[str, Any]:
    """The unit's own facts every link it delivers carries
    (:attr:`BoostLink.sorcery_speed`, ``other_cost``, ``loyalty_ability``,
    ``gates``)."""
    activated = unit.origin == "ability" and unit.kind == "Activated"
    tags = {tag_of(leaf) for c in unit.costs for leaf in iter_cost_leaves(c.node)}
    return {
        "sorcery_speed": activated and not at_instant_speed(tree, unit),
        "once_a_turn": activated
        and any(
            tag_of(r) == _ONCE_A_TURN
            for r in list_field(unit.node, "activation_restrictions")
        ),
        "other_cost": bool(tags - _PAID_COSTS),
        "loyalty_ability": _LOYALTY_COST in tags,
        "gates": trigger_gates(unit.node) if unit.origin == "trigger" else (),
        "watch_narrowed": _watch_narrowed(unit) if unit.origin == "trigger" else (),
        "watch_subtype": unit.origin == "trigger"
        and bool(filter_subtypes(getattr(unit.node, "valid_card", None))),
    }


#: The trigger events the cast file counts (magecraft's "cast or copy" reads the
#: casts: a copy is in no table).
_CAST_EVENTS = ("cast_spell", "spellcastorcopy")
#: A wait's side -> the row's prefix in :attr:`BoostLink.event_row`.
_CAST_ROWS = {"yours": "cast", "theirs": "theirs", "any": "any"}
#: No row holds the event, and the stated rate is above a commoner event's count.
NO_ROW = "none"
#: Casts no file counts and the average deck hardly makes: a kicked spell; a cast
#: from another zone or of a spell you do not own that the card gives no permission
#: for, and a spell with {X} in its cost.
KICKED = "kicked"
UNCOUNTED = "uncounted"
#: A base set on a cast of a spell the trigger does not name (the tree has no
#: ``valid_card``): a narrower event's filter may be missing ("both white and
#: black", a colour pair), so it is not read as any cast.
UNNAMED = "unnamed"
#: The words that stand where no row holds a trigger's event (``how_often.row_holds``).
NOBODY_COUNTED = frozenset({"", NO_ROW, KICKED, UNCOUNTED, UNNAMED})
_PERMISSIONS = frozenset({"GrantCastingPermission", "CastFromZone"})
#: (a trigger's event, the watched permanent's types) -> the row of
#: ``data/event_rates.json`` that counts it on your side.
_EVENT_ROWS: dict[tuple[str, tuple[str, ...]], str] = {
    ("life_gained", ()): "gained",
    ("drawn", ()): "drawn",
    ("enters", ("Creature",)): "enters_creature",
    ("enters", ("Artifact",)): "enters_artifact",
    ("enters", ("Enchantment",)): "enters_enchantment",
    ("dies", ("Artifact",)): "leaves_artifact",
    ("dies", ("Enchantment",)): "leaves_enchantment",
    ("sacrificed", ("Artifact",)): "gave_artifact",
}


#: "Whenever you attack": your own turns on which any creature of yours attacks
#: (``token_counts.ATTACKED``), never one creature's attack rate.
YOU_ATTACK = "attacked"


#: "Whenever a creature attacks you": the opposing creatures that attack you on the
#: opponent's turn after yours (``turn_events``), never the card's own attack.
ATTACKED_YOU = "attacked_you"


def attacks_you(trig: object) -> bool:
    """Whether a trigger waits for creatures to attack you: by phase's attacked player,
    the trigger's controller (CR 508.3a), and no creature of the card's own."""
    return (
        getattr(trig, "mode", None) == "Attacks"
        and isinstance(getattr(trig, "attack_target_filter", None), str)
        and tag_of(getattr(trig, "valid_target", None)) == "Controller"
        and tag_of(getattr(trig, "valid_card", None)) == "Typed"
        and filter_controller(cast("Any", trig).valid_card) != "You"
        and getattr(trig, "condition", None) in (None, MISSING)
    )


def _attacked_later(trig: object) -> bool:
    """Whether what a trigger does is to watch for creatures that attack you, until your
    next turn ("until your next turn, whenever a creature attacks you, ...")."""
    effect = getattr(getattr(trig, "execute", None), "effect", None)
    if tag_of(effect) != "CreateDelayedTrigger":
        return False
    return attacks_you(getattr(getattr(effect, "condition", None), "trigger", None))


def _you_attack(trig: object) -> bool:
    """Whether a trigger waits for you to attack with any creature at all: no kind of
    creature, no number of them, no condition beside."""
    asked = ("valid_card", "valid_source", "valid_target", "condition", "constraint")
    return getattr(trig, "mode", None) == "YouAttack" and not any(
        getattr(trig, name, None) is not None for name in asked
    )


def _second_of(unit: AbilityUnit, node: object) -> str:
    """:attr:`BoostLink.second_of`, as the draw links read it."""
    from mtg_utils._analysis.links import draws

    return draws.second_of(unit, node)


def later_event_row(tree: ConceptTree, unit: AbilityUnit) -> str:
    """The row that counts what a trigger waits for where it is the SECOND, or a later
    one, of its kind in a turn ("whenever you draw your second card each turn"), or
    your attack with any creature (:data:`YOU_ATTACK`):
    :data:`NO_ROW` where none does, ``""`` for any other trigger."""
    trig = cast("Any", unit.node)
    if _you_attack(trig):
        return YOU_ATTACK
    if not (trigger_constraint_tag(trig) or "").startswith("Nth"):
        return ""
    if (trigger_constraint_n(trig) or 0) < _SECOND:
        return ""  # the first of a turn: an event held to one a turn, no condition
    return _event_facts(tree, unit)["event_row"] or NO_ROW


def on_your_turn(trig: Any) -> bool:  # noqa: ANN401 - a typed trigger
    """Whether your turn is all a trigger asks beside its event, as its limit or as its
    condition (phase has the first where the limit says "the first time")."""
    limit, asked = trigger_constraint_tag(trig), getattr(trig, "condition", MISSING)
    if asked in (None, MISSING):
        return limit == "OnlyDuringYourTurn"
    return tag_of(asked) != "And" and holds.whose_turn(asked) == holds.YOUR_TURN


def gained_row(unit: AbilityUnit) -> str:
    """The row that counts "whenever you gain life", with no other condition than that
    it is your turn (the first gain of a turn too: two in one are seldom); ``""`` for
    any other trigger."""
    trig = cast("Any", unit.node)
    yours = tag_of(getattr(trig, "valid_target", None)) == "Controller"
    plain = getattr(trig, "condition", MISSING) in (None, MISSING)
    plain = plain or on_your_turn(trig)
    return "gained" if unit.trigger_event == "life_gained" and yours and plain else ""


#: "except the first one they draw in each of their draw steps".
_PAST_FIRST = "ExceptFirstDrawInDrawStep"
#: The events of a player's, whose row counts yours.
_PLAYER_EVENTS = frozenset({"life_gained", "drawn"})


#: phase's narrowing of a spell or a permanent to the legendary ones.
_LEGENDARY = frozenset({"HasSupertype:Legendary"})


def _event_facts(tree: ConceptTree, unit: AbilityUnit) -> dict[str, Any]:
    """:func:`event_read`'s facts, the fields a link holds."""
    return event_read(tree, unit)[0]


def event_read(tree: ConceptTree, unit: AbilityUnit) -> tuple[dict[str, Any], bool]:
    """How often a trigger's event happens (:attr:`BoostLink.event_row`,
    ``event_once``, ``event_narrowed``, ``event_after``), read from the typed
    trigger: the event it names, never wider or narrower where a row holds it."""
    from mtg_utils._analysis.links import fed
    from mtg_utils._analysis.links.cost_impact import (
        kind_of,
        least_kind,
        own_cast_rates_input,
    )
    from mtg_utils._analysis.links.waits import unit_cast_waits

    trig = cast("Any", unit.node)
    limit, nth = trigger_constraint_tag(trig) or "", trigger_constraint_n(trig) or 0
    theirs = how_often.whose_event(trig) == "theirs"
    whose = holds.whose_turn(getattr(trig, "condition", None), theirs=theirs)
    colours = 0
    once = limit == "OncePerTurn" or bool(getattr(trig, "batched", False))
    event, watched = trigger_def_event(trig), getattr(trig, "valid_card", None)
    types = tuple(t for t in filter_core_types(watched) if t != "Permanent")
    narrowed = bool(_watch_narrowed(unit))
    row, known = _EVENT_ROWS.get((event, types), ""), []
    if how_often.or_a_kind(watched) or how_often.enters_face_down(event, watched):
        # "another Villain and/or artifact": two arms, each with its own row; "a
        # face-down creature": a step of its own, no share of every creature
        row = ""
    if waits := unit_cast_waits(tree, 0, unit, _CAST_EVENTS):
        wait = waits[0]
        kinds = tuple(t for t in wait.types if t != "Card")
        kind = kind_of(kinds, wait.narrowed)
        if kind and not kind.startswith("non:"):
            # one colour alone is no row of the file
            kind = kind if kind in own_cast_rates_input()["yours"]["own"] else ""
        if not (kind or kinds):
            kind = how_often.kind_and_value(wait.narrowed)
        narrowed = not kind
        kind = kind or least_kind(kinds, (*wait.narrowed, *_least_of_its_values(trig)))
        arms = [
            arm
            for token in _watch_narrowed(unit)
            for arm in token.removeprefix("Either:").split("|")
        ]
        #: "a noncreature or Dragon spell": the first arm, whichever way the filter
        #: writes the two (one token for both, or one each)
        noncreature = "Non:Creature" in arms and (not kind or wait.subtypes)
        if noncreature:
            kind = "noncreature"
        row = f"{_CAST_ROWS[wait.whose]}:{kind}" if kind else ""
        tokens = _watch_narrowed(unit)
        #: what the row is read from; the rest of the spell's words narrow it
        known = [*wait.narrowed, *(f"Subtype:{one}" for one in wait.subtypes)]
        known += ["Non:Creature"] if noncreature else []
        # "a spell of the chosen color" (Diamond Mare) is one colour as a named one is
        one_colour = len(tokens) == 1 and (
            _colour_count(tokens[0]) or int(tokens[0] == "IsChosenColor")
        )
        if not kinds and one_colour:
            colours = one_colour
            row, narrowed = f"{_CAST_ROWS[wait.whose]}:all", False
            known += tokens
        legendary = next((t for t in wait.narrowed if t in _LEGENDARY), "")
        if legendary and not kinds and wait.whose == "yours":
            row, narrowed = how_often.row_of_a_cast(legendary), False
        if wait.subtypes:
            # "a Lesson spell": that kind alone; "a noncreature or Dragon spell": beside
            # the other arm's, where that asks nothing more ("a creature spell with
            # doctor's companion": LOW)
            bare = [
                arm for arm in how_often.arms_of(watched) if not filter_subtypes(arm)
            ]
            two = (
                tag_of(watched) == "Or"
                and row
                and (noncreature or kinds)
                and not (bare and all(how_often.asks_more(arm, known) for arm in bare))
            )
            beside = row if two else ""
            row = how_often.of_a_kind_cast(wait.subtypes, wait.whose, beside)
            narrowed = bool(wait.narrowed) and not beside
            dear = least_kind((), [t for t in wait.narrowed if t.startswith("Cmc:GE")])
            if narrowed and dear.startswith("mv_ge"):
                # "an Eldrazi spell with mana value 7 or greater": the dear ones are
                # the rarer, and no token of the kind is one
                row = f"{_CAST_ROWS[wait.whose]}:{dear}"
        # a condition or a modal narrowing on top of another player's casts, or of
        # "a modal spell", is answered by no row
        kept = theirs and whose
        if "Modal" in wait.narrowed or (
            wait.whose != "yours" and wait.conditional and not kept
        ):
            row = ""
        if wait.origin or wait.owner:
            row = NO_ROW
        if limit.startswith("Nth"):
            # "your second spell", or each one after your first (counted as the
            # turns with a second spell: a floor)
            later = nth == 1 and trigger_constraint_comparator(trig) == "GT"
            plain = (nth == _SECOND or later) and not (kinds or wait.narrowed)
            # "your first instant or sorcery spell each turn": a turn with a cast of
            # the kind, once: the event is that first cast
            named = bool(kinds or wait.subtypes)
            first = nth == 1 and not later and named and row and not narrowed
            once = once or bool(first)
            # any other place in the turn: the turns with that many of the kind
            one_kind = narrowed or wait.subtypes
            many = "" if one_kind else how_often.nth_spell(wait.whose, kind, nth)
            second = how_often.of_players("second_spell", wait.whose)
            row = row if first else second if plain else many or NO_ROW
            narrowed = False
        both = (trig, getattr(trig, "execute", None))
        paid = {tag_of(getattr(one, "condition", None)) for one in both}
        if "WasKicked" in wait.narrowed or "AdditionalCostPaid" in paid:
            row = KICKED
        elif "HasXInManaCost" in wait.narrowed or (
            (wait.origin or wait.owner) and not _gives_a_cast(tree)
        ):
            row = UNCOUNTED
        if _of_both_colours(unit):
            row, narrowed = NO_ROW, False
    elif event == "drawn" and limit.startswith("Nth"):
        who = how_often.whose_event(trig)
        so_many = how_often.nth_draw(nth) if nth > _SECOND else ""
        row = "second_draw" if nth == _SECOND else so_many
        row = how_often.of_players(row, who) or NO_ROW
    elif event == "drawn" and tag_of(getattr(trig, "condition", None)) == _PAST_FIRST:
        # each draw past the step's own: the turns with a second one, a floor
        row = how_often.of_players("second_draw", how_often.whose_event(trig))
    elif event == "discarded":
        row = how_often.of_players("discarded", how_often.whose_event(trig))
        narrowed = narrowed or any(t != "Card" for t in types)
        # "that many" of "one or more": one a card, so the cards' count, not the turns'
        once = once and not any(
            _one_a_card(unit, getattr(c.node, "count", None)) for c in unit.effects
        )
    elif event in _PLAYER_EVENTS:
        row = how_often.of_players(row, how_often.whose_event(trig))
        if event == "drawn" and theirs and whose == holds.YOUR_TURN:
            row = NO_ROW  # what an opponent draws on your turn no file counts
    elif watches_its_bearer_leave(unit, tree):
        row = ""  # one object's leaving, no population's
    elif event == "leaves" and not types and _side_of(watched, group=True) == "each":
        row = "leaves_any"
    elif row and _side_of(watched, group=True) != "yours":
        row = ""
    if event == "enters" and (other := _beside_itself(watched)) is not None:
        # "Whenever this creature or another Human you control enters": the others'
        # entering, counted by kind, beside its own arrival (``event_itself``)
        watched = other
        types = tuple(t for t in filter_core_types(other) if t != "Permanent")
        kinds_named = tuple(t for t in _narrowing(other) if t not in _WATCH_PLAIN)
        # "another non-Human creature": a share of them, where no row counts the kind
        narrowed = narrowed or bool(kinds_named)
    elif (other := _beside_itself(watched)) is not None:
        # "this creature or another creature you control with power 4 or greater dies":
        # what the other arm asks (``_narrowing`` keeps what BOTH arms ask: nothing)
        kinds_named = tuple(t for t in _narrowing(other) if t not in _WATCH_PLAIN)
        narrowed = narrowed or bool(kinds_named)
    elif event in _BY_A_KIND:
        kinds_named = kinds_watched(unit) or _watch_narrowed(unit)
        narrowed = narrowed or bool(kinds_named)
    else:
        kinds_named = _watch_narrowed(unit)
    kind = having.ENTERS + " & ".join(kinds_named)
    if not having.enters(kind):
        # "your first Human creature spell": Humans are counted, nontoken ones apart
        # are not (HIGH by the tokens)
        nontoken = [t for t in kinds_named if t != "NonToken"]
        kind = having.ENTERS + " & ".join(nontoken)
    if at := aimed.event_of(unit):
        # a spell of yours aimed at a creature: its own count, never a share of .7
        row, narrowed = how_often.beside_the_aimed(watched, at), False
    if event == _FULLY_UNLOCK:
        row, narrowed = UNLOCKS, False  # the event names its one kind, a Room
    if attacks_you(trig) or _attacked_later(trig):
        row = ATTACKED_YOU
    if (
        event == "enters"
        and types in ((), ("Creature",))
        and having.enters(kind)
        and _side_of(watched, group=True) == "yours"
    ):
        # a kind of creature whose entering is counted: never a share assumed of it
        row, narrowed = kind, False
    if row and event == "enters" and _LEGENDARY & set(kinds_named):
        row = ""  # the legendary ones have a count of their own
    zone = getattr(trig, "origin", None) if event == "enters" else None
    if isinstance(zone, str) and not watches_itself(trig):
        # "enters from your graveyard" is a step of its own, on your side alone: never
        # every such permanent's entering, nor the card's own from the stack
        given = zone == "Graveyard" or _gives_a_cast(tree)
        row, narrowed = how_often.entered_from(zone) if given else UNCOUNTED, False
    if not (row or event in _CAST_EVENTS or watches_its_bearer_leave(unit, tree)):
        # an event this family's table does not name, as every family reads it
        others = _beside_itself(watched) or watched
        row = how_often.widened(tree, unit, others)
        narrowed = narrowed and not how_often.names(row, kinds_named)
    of = how_often.asked_kind(row, kinds_named) if narrowed and not waits else None
    # a deck that casts the card plays its colour (CR 202.2): every deck's share of
    # that colour is not its share
    own_colour = bool(of) and _names_its_colour(tree, of)
    of = None if own_colour else of
    # "an attacking Elf is put into your graveyard": on your own turn (HIGH: by the
    # others that die there)
    attacking = row.startswith(how_often.DYING) and all(
        "Attacking" in filter_predicates(arm)
        for arm in how_often.arms_of(_watched_by(unit))
    )
    if row in _FOUGHT and fed.fights_unread(tree, kinds_named):
        # no count of the average deck's creatures holds what its lines bring: an attack
        # by it is read as the card's own, by the delivery
        row, of = "" if row == how_often.ATTACKERS else row, None
    if row and (of is not None or not (narrowed or how_often.is_placed(row))):
        # what the row was not read from is a narrowing still, never let go in silence
        seen = known if waits else [*kinds_named, *_watch_narrowed(unit)]
        seen += [
            *how_often.held_by(row, watched),
            *(["Attacking"] if attacking else []),
        ]
        narrowed = how_often.let_go(_watched_by(unit), trig, seen) or (
            row.startswith(how_often.COMBAT) and how_often.asked_of_the_other(trig)
        )
    facts = {
        "event_row": row,
        "event_itself": row == how_often.ENTERS_OR_ATTACKS
        or (
            event == "enters"
            and bool(row)
            and not isinstance(zone, str)
            and watches_itself(trig, among_others=True)
        ),
        "event_colours": colours,
        "event_own": limit == "OnlyDuringYourTurn"
        or whose == holds.YOUR_TURN
        or attacking,
        "event_once": once,
        "event_narrowed": narrowed,
        "event_of": of or "",
        "event_nontoken": bool(waits) or "NonToken" in kinds_named,
        "event_after": limit == "OnlyDuringOpponentsTurn"
        or whose == holds.NOT + holds.YOUR_TURN,
    }
    return facts, own_colour


def _names_its_colour(tree: ConceptTree, kind: str) -> bool:
    """Whether a counted ``kind`` names a colour the card itself is."""
    named = kind.replace(having.AND, "|").removeprefix("Either:").split("|")
    return any(f"HasColor:{one}" in named for one in tree.card_colours)


def _gives_a_cast(tree: ConceptTree) -> bool:
    """Whether a line of the card lets you play a card from another zone."""
    return any(
        tag_of(effect.node) in _PERMISSIONS
        for unit in tree.units
        for effect in unit.effects
    )


#: "Whenever you fully unlock a Room" (CR 709.5i): the event's row of its own.
_FULLY_UNLOCK, UNLOCKS = "fullyunlock", "unlocks"


def _of_both_colours(unit: AbilityUnit) -> bool:
    """Whether a cast trigger asks a spell of two named colours at once ("that's both
    white and black": Nightsky Mimic), which no file counts."""
    return sum(one.startswith("HasColor:") for one in _watch_narrowed(unit)) >= _SECOND


def _colour_count(token: str) -> int:
    """1 for a narrowing to one named colour, 2 for either of two; else 0."""
    arms = token.removeprefix("Either:").split("|")
    named = all(arm.startswith("HasColor:") for arm in arms)
    return len(arms) if named and len(arms) <= _SECOND else 0


#: "your second card / spell each turn".
_SECOND = 2

#: The rows of an attack or a hit by a creature of a kind.
_FOUGHT = frozenset({how_often.HITS, YOU_ATTACK, how_often.ATTACKERS})

#: The events a creature type's counted share is read of (G764, G781).
_BY_A_KIND = frozenset({"dies", "leaves", "attacks", "deals_damage"})

#: A watched attacker's predicates the attack rows already hold.
_WATCH_PLAIN = frozenset({"Attacking", "Another"})


def _least_of_its_values(trig: object) -> tuple[str, ...]:
    """The least mana value a cast trigger's spell may have, where its filter names each
    ("a creature spell with mana value 4, 5, or 6"), as the token of "that much or
    greater": HIGH by the dearer ones."""
    for node in iter_typed_nodes(getattr(trig, "valid_card", None)):
        asked = list_field(node, "props") if tag_of(node) == "AnyOf" else []
        ways = [(tag_of(one), str(getattr(one, "comparator", ""))) for one in asked]
        if ways and set(ways) == {("Cmc", "EQ")}:
            each = [getattr(getattr(one, "value", None), "value", 0) for one in asked]
            return (f"Cmc:GE:{min(each)}",)
    return ()


def _watch_narrowed(unit: AbilityUnit) -> tuple[str, ...]:
    """The trigger's watched object's narrowing (:attr:`BoostLink.watch_narrowed`): a
    damage trigger watches the damage's source ("a Vampire you control deals combat
    damage to a player")."""
    watched = _watched_by(unit)
    if watched is None:
        return ()
    return tuple(t for t in _narrowing(watched) if t not in _WATCH_PLAIN)


def kinds_watched(unit: AbilityUnit) -> tuple[str, ...]:
    """:func:`_watch_narrowed` of the permanents a trigger watches beside its own card
    ("this creature or another Goblin you control"): what several arms of an "or" all
    ask, and what they differ by: one creature type each as either of them ("another
    nontoken Elf or Berserker"), anything else as it stands; nothing where one arm asks
    no more than all do."""
    watched = _watched_by(unit)
    if tag_of(watched) != "Or":
        return _watch_narrowed(unit)
    each = [
        [token for token in _narrowing(arm) if token not in _WATCH_PLAIN]
        for arm in how_often.arms_of(watched)
    ]
    shared = [t for t in each[0] if all(t in arm for arm in each)] if each else []
    apart = [[t for t in arm if t not in shared] for arm in each]
    if not all(apart):
        return tuple(shared)
    named = [t for arm in apart for t in arm]
    if len(named) == len(apart) and all(having.is_creature_type(t) for t in named):
        return (*shared, "Either:" + "|".join(named))
    return (*shared, *dict.fromkeys(named))


def _watched_by(unit: AbilityUnit) -> object:
    """The object a trigger watches: its card, else the source of the damage."""
    watched = getattr(unit.node, "valid_card", None)
    if watched in (None, MISSING):
        watched = getattr(unit.node, "valid_source", None)
    return watched


def _by_what_it_taps(unit: AbilityUnit, link: BoostLink) -> BoostLink:
    """A one-turn "+X/+0" whose X is how many untapped artifacts of yours its cost taps
    ("Tap X untapped artifacts you control"), as a count of your artifacts: tapping all
    of them is free but for what they would do untapped (HIGH)."""
    if link.amount != "x" or link.held != TURN:
        return link
    cost = getattr(unit.node, "cost", None)
    for part in list_field(cost, "costs") or [cost]:
        asked = getattr(part, "requirement", None)
        filt = getattr(part, "filter", None)
        if tag_of(part) != "TapCreatures" or getattr(asked, "count", 0) != ANY_NUMBER:
            continue
        if list(getattr(filt, "type_filters", None) or ()) != ["Artifact"]:
            continue
        return replace(
            link,
            amount="counted",
            counts=f"{having.YOURS}Type:Artifact",
            count_per=link.x_signs,
            x_signs=(0, 0),
        )
    return link


def _with_use_facts(
    tree: ConceptTree, unit: AbilityUnit, links: list[BoostLink]
) -> list[BoostLink]:
    """Each link of one unit with its unit's use facts where its own unit
    delivers it, and the conservative rule's words, as the enter and graveyard
    links carry them (``enters._tree_links``)."""
    own = _unit_way(tree, unit).delivery
    blockers = list(ability_blockers(tree, unit))
    facts = {k: v for k, v in unit_use_facts(tree, unit).items() if k in _USE_FIELDS}
    once = triggers_once_an_object(unit, own_moves=True)
    held = set(card_blockers(tree))
    own_facts = _unit_facts(tree, unit)
    # what a use costs in loyalty, and the turns of plus an ultimate waits for (CR
    # 306.5b, 606.4): the removal family's own reading, on the ability's own links
    walker = walker_cost(tree, unit)
    paid: dict[str, Any] = {
        "loyalty": walker.loyalty,
        "loyalty_wait": walker.loyalty_wait,
    }
    out: list[BoostLink] = []
    for link in links:
        delivery = "activated" if link.delivery == "loyalty" else link.delivery
        words = list(delivery_blockers(delivery, repeatable=link.repeatable))
        if link.delivery == own:
            words = [*blockers, *words]
            used = facts
            if "sacrifices" in facts:
                used = {
                    **facts,
                    "sacrifices": cast("int", facts["sacrifices"]) + link.sacrifices,
                    "spends": add_spends(
                        cast("tuple[tuple[str, int], ...]", facts["spends"]),
                        link.spends,
                    ),
                    "counter_uses": fewer_uses(
                        cast("Uses | None", facts["counter_uses"]),
                        link.counter_uses,
                    ),
                }
            link = replace(link, **used)  # type: ignore[arg-type]  # noqa: PLW2901
            link = _by_what_it_taps(unit, link)  # noqa: PLW2901
            if (given := _removed_to_do_it(tree, unit)) is not None:
                link = replace(  # noqa: PLW2901
                    link, counter_uses=fewer_uses(link.counter_uses, given)
                )
        if link.conditional:
            words.append(legacy.A_CONDITION)
        repeatable = link.repeatable and not link.spends_itself
        if (once and link.delivery == own) or (
            repeatable and held - {"it asks an upkeep cost", "it needs crew"}
        ):
            repeatable = False
        out.append(
            replace(
                link,
                repeatable=repeatable,
                cast=unit.origin == "ability" and unit.kind == "Spell",
                from_hand="|hand:" in link.ability,
                unpriced=tuple(dict.fromkeys(words)),
                **{
                    **own_facts,
                    "other_cost": own_facts["other_cost"] or link.other_cost,
                },
                **(paid if delivery == "activated" else {}),
            )
        )
    return out


def of_a_solved_case(unit: AbilityUnit) -> bool:
    """Whether ``unit`` is what a Case has once it is solved, a static ability as a
    trigger or a replacement: its line asks that, alone or beside another thing (CR
    702.169b, 702.169c)."""
    asked = terms.condition_leaves(getattr(unit.node, "condition", None))
    # (a replacement's stands inside "only if", ``OnlyIfStatic``)
    return any(
        holds.IS_SOLVED in (tag_of(leaf), tag_of(getattr(leaf, "condition", None)))
        for leaf in asked
    )


def solves(tree: ConceptTree) -> tuple[str, int] | tuple[()]:
    """What solves a Case (CR 720.3a): (what it counts, how many); ``()`` for a card
    that has none, or whose words phase and our parser leave."""
    asked = getattr(tree.solve_condition, "condition", None)
    qty = getattr(getattr(asked, "lhs", None), "qty", None)
    least = fixed_count(getattr(asked, "rhs", None))
    return (str(tag_of(qty) or ""), least or 0) if asked else ()


#: The placement a counter a card returns with is read as.
_PLACED = "PutCounter"


def _returned_links(
    tree: ConceptTree, unit: AbilityUnit, c: ConceptNode, base: BoostLink
) -> Iterator[BoostLink]:
    """The counters a creature of yours comes back with once the same line has exiled
    it ("return it to the battlefield under its owner's control with a +1/+1 counter on
    it"): a counter on the creature the exile chose, one a use. A creature that comes
    from anywhere else is an arrival's body (``arriving_bodies``)."""
    given = list_field(c.node, "enter_with_counters")
    gone = next(
        (
            one
            for one in unit.effects
            if tag_of(one.node) == "ChangeZone"
            and getattr(one.node, "destination", None) == "Exile"
            and tag_of(getattr(one.node, "target", None)) == "Typed"
            and _side_of(cast("Any", one.node).target, group=False)
            in ("yours", "either")
        ),
        None,
    )
    back = tag_of(getattr(c.node, "target", None)) in ("TrackedSet", "ParentTarget")
    if not given or gone is None or not back:
        return
    chosen = _object(unit, gone.node)
    whom = _whom(tree, unit, gone.node, chosen, _recipient(unit, gone), group=False)
    for kind, many in given if whom is not None else ():
        (power, toughness), word = counter_pt(kind), counter_keyword(kind)
        count, how = _quantity(many)
        if power <= 0 and toughness <= 0 and not word:
            continue
        yield replace(
            base,
            rule=RULE_KEYWORD_COUNTER if word else RULE_COUNTER,
            verb=_PLACED,
            power=power,
            toughness=toughness,
            amount=how or "fixed",
            counter=kind,
            count=count,
            keywords=(normalised_keyword_name(word),) if word else (),
            held=COUNTER,
            conditional=_conditional(unit, c.node),
            condition=_condition(unit, c.node),
            price=price_of(unit, c.node),
            price_kind=price_kind_of(unit),
            condition_reads=_condition_reads(unit, c.node),
            **cast("Any", whom),
        )


def _on_its_return(unit: AbilityUnit, node: object) -> bool:
    """:attr:`BoostLink.on_its_return` (CR 603.7, 610.3)."""
    if "UntilHostLeavesPlay" not in {
        str(getattr(n, "duration", "")) for n in iter_typed_nodes(unit.node)
    }:
        return False
    waits = delayed_trigger_conditions(unit.node).get(id(node))
    return tag_of(waits) == "WhenEntersBattlefield"


def _targets_of(unit: AbilityUnit, node: object) -> int:
    """The creatures one effect of ``unit`` targets, at least two where its ability's
    count is variable; 0 where it targets none."""
    if tag_of(getattr(node, "target", None)) not in _TARGET_DESCRIPTIONS:
        return 0
    if not effect_targets(unit.node, node, unit):
        return 0
    count = effect_target_count(unit.node, node)
    if has_variable_target_count(find_owner_wrapper(unit.node, node)):
        count = max(count, _VARIABLE_TARGETS)
    return count


def _each_of(unit: AbilityUnit, node: object) -> int:
    """:attr:`BoostLink.each_of` of a placement, a pump or a grant."""
    if tag_of(effect_wrapper_field(unit.node, node, "distribute")) == "Counters":
        return 1
    most = getattr(effect_wrapper_field(unit.node, node, "multi_target"), "max", None)
    if tag_of(most) not in (None, "", "Fixed"):
        # "each of up to X": X unread, so the first alone (low)
        return 1
    return max(1, _targets_of(unit, node))


def _unit_targets(tree: ConceptTree, unit: AbilityUnit, *, most: bool = False) -> int:
    """The creatures one unit targets (:attr:`BoostLink.targets`): its effects'
    target counts added, each at least two where its ability's count is
    variable. Of the options of one choice only as many count as are chosen
    (CR 700.2a): "choose one" of two one-target modes targets one creature."""
    total = 0
    modes: dict[Option, int] = {}
    for c in unit.effects:
        count = _targets_of(unit, c.node)
        option = option_of(tree, unit, node=c.node)
        if most:
            total = max(total, count)
        elif option is None:
            total += count
        else:
            modes[option] = modes.get(option, 0) + count
    if modes:
        chosen = max(option.chosen for option in modes)
        total += sum(sorted(modes.values(), reverse=True)[:chosen])
    return total


#: phase's tags for an effect that SETS base power or toughness (the ability-boost
#: run's animation, read from the unit's deep tags).
SETS_BASE: frozenset[str] = frozenset({"SetPower", "SetToughness", "SetPowerToughness"})


#: The conditions phase gives "you may pay ... If you do" and "When you do".
PAID_THEN: frozenset[str] = frozenset(
    {"EffectOutcome[OptionalEffectPerformed]", "WhenYouDo"}
)


def _paid_as_counted(link: BoostLink) -> BoostLink:
    """A link whose trigger's energy is counted has no "If you do" left to weigh: the
    count holds only the uses that were paid (CR 118.12). Another condition stays."""
    if not link.energy or link.condition not in PAID_THEN:
        return link
    paid = Refill(each=1, counted=link.energy)
    return replace(link, conditional=False, condition="", counter_uses=paid)


def _untaps_attacker(unit: AbilityUnit) -> bool:
    """Whether a trigger ``unit`` grants untaps an attacking creature of the attack it
    waits for, the creature that holds it among them (CR 508.1f, 701.26b), or the
    creature that holds it as it deals its combat damage (CR 510.2)."""
    for granted in iter_granted_triggers(unit):
        trigger = cast("Any", granted.trigger)
        effect = getattr(getattr(trigger, "execute", None), "effect", None)
        if (
            tag_of(effect) != "SetTapState"
            or str(settap_state(cast("Any", effect))) != "Untap"
        ):
            continue
        target, event = getattr(effect, "target", None), trigger_def_event(trigger)
        if (
            event == "deals_damage"
            and getattr(trigger, "damage_kind", None) == "CombatOnly"
            and tag_of(getattr(trigger, "valid_source", None)) == "SelfRef"
            and tag_of(target) == "SelfRef"
        ):
            return True
        held = tag_of(getattr(trigger, "valid_card", None)) == "SelfRef"
        if event != "attacks" or not held:
            continue
        if tag_of(target) == "SelfRef" or "Attacking" in filter_predicates(target):
            return True
    return False


def _unharmed(unit: AbilityUnit) -> bool:
    """Whether the ability prevents ALL combat damage (CR 615.1) that any source would
    deal to the one creature an earlier instruction of it acts on ("It gains flying
    until end of turn. Prevent all combat damage that would be dealt to it this
    turn")."""
    return any(
        tag_of(node) == "PreventDamage"
        and getattr(node, "amount", None) == "All"
        and getattr(node, "scope", None) in ("CombatDamage", "AllDamage")
        and tag_of(getattr(node, "target", None)) == "ParentTarget"
        and getattr(node, "damage_source_filter", MISSING) in (None, MISSING)
        for node in (c.node for c in unit.effects)
    )


def _key_facts(tree: ConceptTree, keys: list[str], key: str) -> dict[str, Any]:
    """The facts of the units holding the ability key ``key``
    (:attr:`BoostLink.targets`, ``unit_effects``, ``key_units``, ``untaps``)."""
    held = [u for u, k in zip(tree.units, keys, strict=True) if k == key]
    tags = {t for u in held for n in u.iter_typed() if (t := tag_of(n))}
    return {
        "targets": max((_unit_targets(tree, u) for u in held), default=0),
        "chosen_by_one": max(
            (_unit_targets(tree, u, most=True) for u in held), default=0
        ),
        "permanents_given": max(
            (sum(permanents_given_up(c.node) for c in u.costs) for u in held),
            default=0,
        ),
        "unit_effects": tuple(
            dict.fromkeys(tag_of(c.node) or "" for u in held for c in u.effects)
        ),
        "key_units": len(held),
        "unharmed": any(_unharmed(u) for u in held),
        "untaps": "Untap" in tags and "Tap" not in tags,
        "untaps_attacker": any(_untaps_attacker(u) for u in held),
        "sets_base": bool(tags & SETS_BASE),
        "loses_abilities": "RemoveAllAbilities" in tags,
        "pays_energy": "PayEnergy" in tags,
        "energy": next(filter(None, (energy_curve(tree, u) for u in held)), ""),
        "energy_others": next(
            (n for u in held if (n := energy_others(tree, u)) is not None), None
        ),
    }


def _die_row(tree: ConceptTree, node: object) -> tuple[Branch, ...]:
    """The row of a die's results table the instruction ``node`` stands in (CR 706.3),
    with the share of the faces it covers; none outside one."""
    found = terms.site(tree, node)
    rows = legacy.branches(found) if found is not None else ()
    return tuple(one for one in rows if one.kind == "die")


def _branch_of(unit: AbilityUnit, node: object) -> str:
    """:attr:`BoostLink.either` of the instruction ``node``."""
    for at, choice in enumerate(iter_typed_nodes(unit.node)):
        if tag_of(choice) != "ChooseOneOf":
            continue
        for branch, one in enumerate(getattr(choice, "branches", ())):
            if any(inside is node for inside in iter_typed_nodes(one)):
                return f"{at}:{branch}"
    return ""


def _same_instruction_uncounted(tree: ConceptTree, unit: AbilityUnit) -> str:
    """:data:`UNCOUNTED` for a trigger on an event no row holds whose
    instruction is that of a sibling trigger on an uncounted cast: the other half
    of one printed line ("cast a spell from your graveyard or activate ...")."""
    node = cast("Any", unit.node)
    for one in tree.units:
        if one is unit or one.origin != "trigger":
            continue
        twin = cast("Any", one.node)
        if (
            getattr(twin, "execute", None) == node.execute
            and _event_facts(tree, one)["event_row"] == UNCOUNTED
        ):
            return UNCOUNTED
    return ""


def _tree_read(tree: ConceptTree) -> tuple[tuple[BoostLink, ...], tuple[LeftOut, ...]]:
    links: list[BoostLink] = []
    gone: list[LeftOut] = []
    for index, unit in enumerate(tree.units):
        if waits_for_a_nth_counter(unit):
            continue
        got, left = _unit_links(tree, index, unit)
        got = _with_use_facts(tree, unit, got)
        if of_a_solved_case(unit) and (by := solves(tree)):
            got = [replace(link, solved_by=by) for link in got]
        # the event's count is a boost link's alone: effect events, mill and taps
        # run their own link classes through the walk above
        if got and unit.origin == "trigger":
            event = _event_facts(tree, unit)
            unnamed = (
                str(event["event_row"]).endswith(":all")
                and getattr(unit.node, "valid_card", None) is None
            )
            if (unnamed or _of_both_colours(unit)) and any(
                link.base_set for link in got
            ):
                event = {**event, "event_row": UNNAMED}
            got = [replace(link, **event) for link in got]
            other = (
                "" if event["event_row"] else _same_instruction_uncounted(tree, unit)
            )
            if other:
                got = [replace(link, event_row=other) for link in got]
        links += got
        gone += left
    keys = [ability_key(tree, i, u) for i, u in enumerate(tree.units)]
    facts = {
        key: _key_facts(tree, keys, key)
        for key in dict.fromkeys(link.ability for link in links)
    }
    links = [_paid_as_counted(replace(link, **facts[link.ability])) for link in links]
    links = [
        replace(
            link,
            spends_own_counters=True,
            counters_priced=_taken_off_at_a_price(tree, link.counter),
        )
        if link.who == "self"
        and link.held == COUNTER
        and link.counter
        and removes_own_counters(tree, link.counter)
        else link
        for link in links
    ]
    links += _keyword_links(tree)
    if "Land" in filter_core_types(tree.card_enchant_filter):
        gone += [
            LeftOut(tree.name, f"{tree.name}|{i}", "Enchant", LAND_AURA)
            for i, _unit in enumerate(tree.units)
            if not any(lk.unit == f"{tree.name}|{i}" for lk in links)
        ]
    return tuple(_bearer_copy(links)), tuple(gone)


def _read(tree: ConceptTree) -> tuple[tuple[BoostLink, ...], tuple[LeftOut, ...]]:
    return memo_on(tree, "_xw_boost_links", _tree_read)


def boost_links(tree: ConceptTree) -> tuple[BoostLink, ...]:
    """Every boost one tree's text makes. Walked once a tree (``reads.memo_on``)."""
    return tuple(
        _held_kind(
            replace(link, counts=grown.counted(tree, link.unit, link.counts))
            if link.counts == how_many.SOME
            else link,
            tree,
        )
        for link in _read(tree)[0]
    )


def _held_kind(link: BoostLink, tree: ConceptTree) -> BoostLink:
    """ "Whenever a Mount or Vehicle you control attacks, put a counter on it" on a card
    that is neither: it asks that you have one, at the counted chance of each own turn
    (:func:`having.chance`), beside the attack's own rate."""
    kind = link.watch_narrowed[0] if len(link.watch_narrowed) == 1 else ""
    own = {f"Subtype:{one}" for one in tree.card_subtypes}
    if (
        not link.watch_subtype
        or (link.held, link.who, link.delivery) != (COUNTER, "one", "triggered:attacks")
        or link.conditional
        or own & set(kind.removeprefix("Either:").split("|"))
    ):
        return link
    return replace(
        link, conditional=True, asks=(kind, 1, False), unpriced=("a condition",)
    )


def left_out(tree: ConceptTree) -> tuple[LeftOut, ...]:
    """What one tree's text does near a boost that is no boost, each with its
    reason."""
    return _read(tree)[1]


def _mode_as_often(link: BoostLink) -> BoostLink:
    """``link`` of a mode one use may take more than once (``choices.as_often``): that
    many counters, or that much of a pump's power and toughness, on one creature."""
    fields = ("count",) if link.count is not None else ("power", "toughness")
    return as_often((link,), *fields)[0]


@card_read("boost_links")
def card_boost_links(card: dict) -> tuple[BoostLink, ...]:
    """:func:`boost_links` over every face's tree of ``card``; a link on a face the
    card reaches only by transforming says so (``back_face``)."""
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
        for link in map(_mode_as_often, of_its_half(tree, boost_links(tree)))
    )


def card_left_out(card: dict) -> tuple[LeftOut, ...]:
    """:func:`left_out` over every face's tree of ``card``."""
    return tuple(g for tree in trees_for(dict(card)) for g in left_out(tree))


# ── the coverage word of a link (the family has no number) ────────────────────────
#: The family's words by kind; a coverage row reads "boost: <word>".
PARKED_WORD = "parked clause"
SHRINK_WORD = "a shrink (opposing bodies are read by nothing yet)"
PROTECTION_WORD = "protection: its own slice"
HASTE_WORD = "haste (the arrival attack)"
ONE_TURN_WORD = "one turn (unsized until measured)"
HELD_UNREAD_WORD = "held unread (no number sizes it)"
TOKEN_WORD = "a token's, unread"
ENTERS_WORD = "enters with counters (its own body)"
COUNTERS_WORD = "counters"
ATTACHED_WORD = "attached"
KEYWORD_WORD = "keyword"
ANTHEM_WORD = "anthem"
SELF_STATIC_WORD = "a static on itself"
PERPETUAL_WORD = "perpetual"
OTHER_WORD = "other"


def _lowers(link: BoostLink) -> bool:
    return (link.power or 0) < 0 or (link.toughness or 0) < 0 or min(link.x_signs) < 0


def _raises(link: BoostLink) -> bool:
    x_down = min(link.x_signs) < 0 and max(link.x_signs) <= 0
    return (
        (link.power or 0) > 0
        or (link.toughness or 0) > 0
        or (
            link.amount in ("x", "counted", MULTIPLIED)
            and not link.counter
            and not x_down
        )
        or (bool(link.counter) and not _lowers(link) and not link.keywords)
    )


def lands_on_yours(link: BoostLink) -> bool:
    """Whether the one creature of either side a link names is one of yours: what it
    gets helps it, so its player aims it there, as the boost number reads it."""
    return (
        link.who == "one"
        and link.side == "either"
        and _raises(link)
        and not _lowers(link)
    )


def folded_keywords(link: BoostLink) -> frozenset[str]:
    """The link's granted keywords, every hexproof variant ("hexproof from ...")
    folded to ``hexproof`` (a protective keyword, ``PROTECTIVE_KEYWORDS``)."""
    return frozenset(
        {k for k in link.keywords if not k.startswith("hexproof")}
        | {"hexproof" for k in link.keywords if k.startswith("hexproof")}
    )


def link_word(link: BoostLink) -> str:
    """The family's word for a link, by kind (the coverage rows' ``why``): a
    link the number does not size reads its kind (a counter link the number
    leaves unsized reads the number's own word)."""
    kws = folded_keywords(link)
    if link.parked:
        return PARKED_WORD
    if link.token_unread:
        return TOKEN_WORD
    if link.side == "theirs" and _lowers(link):
        return SHRINK_WORD
    if not _raises(link) and kws:
        if kws <= PROTECTIVE_KEYWORDS:
            return PROTECTION_WORD
        if "haste" in kws and kws <= PROTECTIVE_KEYWORDS | {"haste"}:
            return HASTE_WORD
    if link.held == UNREAD:
        return HELD_UNREAD_WORD
    if link.held in ONE_TURN:
        return ONE_TURN_WORD
    if link.held == COUNTER:
        return ENTERS_WORD if link.enters_with and link.who == "self" else COUNTERS_WORD
    if link.who == "bearer" or link.verb == "Attach":
        return ATTACHED_WORD
    if not _raises(link) and kws:
        return KEYWORD_WORD
    if link.held == STATIC and link.who == "group":
        return ANTHEM_WORD
    if link.held == STATIC and link.who == "self":
        return SELF_STATIC_WORD
    if link.held == PERPETUAL:
        return PERPETUAL_WORD
    return OTHER_WORD


__all__ = [
    "BoostLink",
    "LeftOut",
    "boost_links",
    "card_boost_links",
    "card_left_out",
    "folded_keywords",
    "left_out",
    "link_word",
]
