"""Creature tokens a card makes: the bodies a death or sacrifice needs.

A first read of the "makes a creature" side of the object links (ADR-0070):
each token effect of a card that makes creature tokens for its controller,
with how many and how it is delivered, and what the instruction that makes
the tokens is subject to: the terms record's facts at its key (``links.terms``'
views, through ``links.legacy``'s :data:`~links.legacy.BODY`, which turns each
the token count does not read yet back to none). Facts, never a verdict.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.card_reads import card_read, of_part
from mtg_utils._analysis.links import (
    boosts,
    gates,
    having,
    holds,
    how_many,
    legacy,
    terms,
)
from mtg_utils._analysis.links.choices import (
    Option,
    aimed_at_yours,
    as_often,
    counters_or_body,
    is_given_up,
    option_of,
    whose_target,
)
from mtg_utils._analysis.links.deaths import (
    EXERTED,
    TOKEN_MAKERS,
    AbilityCost,
    _event_blockers,
    ability_cost,
    ability_key,
    ability_mana,
    ability_use_kind,
    arms_read,
    event_facts,
    goes_once_with_its_card,
    instructions,
    leave_links,
    makes_creature_tokens,
    unit_delivery,
    unit_use_facts,
    untapped_by,
    waits_for_its_carrier,
    x_needed_of,
)
from mtg_utils._analysis.links.draws import both_ends
from mtg_utils._analysis.links.how_often import Event, row_holds
from mtg_utils._analysis.links.life import _TURNED_LAYOUTS, _unit_way
from mtg_utils._analysis.links.supplies import add_spends, fewer_uses
from mtg_utils._analysis.links.token_counts import (
    ANY_DISCARDED,
    ARTIFACT_GONE,
    ATTACKED,
    COUNTED_AT_THE_END,
    DISCARDED,
    ENTERED,
    LEFT,
    OPPONENTS,
    OWN_COPIES,
    PLUS_COUNTER,
    SECOND_SPELL,
)
from mtg_utils._card_ir.crosswalk.reads import (
    PROTECTIVE_KEYWORDS,
    adds_creature_type,
    amount_factor,
    earthbend_effects,
    effect_is_delayed,
    effect_targets_x,
    effect_wrapper_field,
    entered_this_turn,
    every_one_chosen,
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_named_zones,
    filter_owned_controller,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    gating_wrappers,
    has_fixed_count,
    iter_cost_leaves,
    iter_typed_nodes,
    list_field,
    opponents_carry_out,
    replacement_event_tag,
    revealed_card_types,
    scope_of,
    since_your_last_turn,
    tag_of,
    token_creator_side,
    trigger_def_event,
    triggers_once_an_object,
    unit_repeats,
    waits_for_a_nth_counter,
    waits_on_the_named_death,
)
from mtg_utils._card_ir.mirror.runtime import MISSING, TypedMirrorNode
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.outcomes import Branch, GroupKey
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._analysis.links.supplies import Uses
    from mtg_utils._card_ir.crosswalk import AbilityUnit, ConceptTree


class PricedEvent(NamedTuple):
    """An event a file counts (``data/event_rates.json``: ``row``), ``anyones`` where
    either player's count, ``of_a_kind`` where only a card of a kind does ("whenever you
    discard a creature card")."""

    row: str
    anyones: bool = False
    of_a_kind: bool = False


@dataclass(frozen=True)
class BodyLink:
    """One way a card's text makes creature tokens for its controller."""

    card: str
    #: How many tokens one use makes; ``None`` where it is X or counted.
    count: int | None
    #: spell | activated | triggered:<event> | on_resolution | …, as a death
    #: link's delivery.
    delivery: str
    #: Whether a use can come again while the card stays on the battlefield
    #: (``reads.unit_repeats``), never where a use ends the card
    #: (``deaths.goes_once_with_its_card``, the removal links' read) nor on
    #: an event of the card's own the rules let happen to one object once
    #: (``reads.triggers_once_an_object``).
    repeatable: bool
    #: The mana an activated ability asks each use; ``None`` otherwise.
    mana: int | None
    #: What an activated ability's cost asks past its mana, as a death link
    #: says it (``deaths.ability_cost``): its loyalty cost, the turns a minus
    #: one waits, its X shards, a boast's attack.
    loyalty: int | None = None
    loyalty_wait: int | None = 0
    #: The option of a choice it is (``choices.Option``: a mode, CR 700.2a; one of a
    #: walker's loyalty abilities, CR 606.3), ``None`` for a part that happens
    #: whatever is chosen: a mark, which no number reads.
    option: Option | None = None
    x: int = 0
    attacked: bool = False
    #: For a trigger, the step it waits for, whose turns that step is on, and
    #: whether it waits for a land of yours entering, as a death link says
    #: them (``deaths.event_facts``): read by ``impact.use_turns`` through
    #: ``impact.own_turn_step``.
    step: str = ""
    turns: str = ""
    landfall: bool = False
    #: ``deaths.DeathLink.rate_event``: a trigger on a creature of yours
    #: dying or leaving, at the measured rate.
    rate_event: str | Event = ""
    #: Whether a use waits out summoning sickness (``deaths.summoning_sick``),
    #: and the event of the card's own combat its trigger waits for
    #: (``deaths.event_facts``): read together by ``impact.sick_wait``.
    sick: bool = False
    combat: str = ""
    #: ``deaths.DeathLink.skip_wait``.
    skip_wait: str = ""
    #: Which measured use rate an activated ability takes
    #: (``deaths.ability_use_kind``).
    use_kind: str = ""
    #: Whether its ability works only from the graveyard
    #: (``deaths.event_facts``' ``graveyard``: embalm, "exile this card from
    #: your graveyard", Bridge from Below's trigger): on a permanent,
    #: ``impact.bodies`` weighs it by the card having left
    #: (``impact.on_its_leaving``).
    graveyard: bool = False
    #: The X its caster pays that an "If X is N or more" on the instruction
    #: waits for (``deaths.x_needed_of``: "If X is 5 or more, create a token
    #: that's a copy of that creature" — Blue Sun's Twilight), 0 for none: the
    #: link carries the condition's words as this fact (``terms.carried``), so
    #: it reads no condition there, and ``impact.bodies`` reads its use at the
    #: cast that pays the X (the coordinator's G100: "an X the caster chooses
    #: (...) is the cast turn the X needs, as the removal number reads the
    #: same words").
    x_needed: int = 0
    #: What a counted amount asks (``terms.amount_asks``, the groups a
    #: condition's quantity takes: ``action_this_turn`` for "where X is the
    #: number of tokens you created this turn" — Thalisse, Reverent Medium),
    #: ``""`` for a fixed amount or one no table names.
    count_asks: str = ""
    #: Whether a step trigger of every player's turn (or each opponent's) is
    #: HELD at once a round in the token count (``impact.bodies``)
    #: (:func:`_held_once_a_round`): where its condition asks what happened
    #: this turn ("if you gained 4 or more life this turn" — Angelic Accord)
    #: or its amount counts this turn's events (Vren, the Relentless) or its
    #: target is asked something of this turn (Octomancer), by the owner's
    #: ruling of 2026-12-11, "Own turn only, until measured" (the target by
    #: the coordinator's G114); and
    #: where the count on each turn would read more than its text can make
    #: or count tokens that do not stay: a condition that asks about your own
    #: board, which the tokens it makes change ("if you control no Snakes" —
    #: Ophiomancer), a condition that the card is untapped on an ability that
    #: taps it (Reservoir Kraken), a wait on giving up something of yours as
    #: it resolves ("you may pay 4 life. If you do" — Elenda and Azor; "you
    #: may exile target creature card from your graveyard. If you do" —
    #: Séance), every token of yours leaving at a step by the card's own text
    #: (Tombstone Stairwell). The owner's G46 is built for every other such
    #: trigger.
    once_a_round: bool = False
    #: A Saga chapter's number (CR 715.2b; ``deaths.event_facts``, as
    #: ``DeathLink.chapter``), 0 for any other link: chapter N goes off N - 1
    #: of your turns after the Saga enters (CR 715.3c), in the games that
    #: reach that turn (``impact.at_chapter``, the removal and card-draw
    #: numbers' read). ``read_ahead``: the Saga has read ahead, so its
    #: controller may have it enter at a later chapter (CR 715.3b, 702.155a),
    #: which ``impact.at_chapter`` does not read: the token count keeps such
    #: a chapter at the Saga's arrival (held, as the backlog's question).
    chapter: int = 0
    read_ahead: bool = False
    #: A trigger on the card's own leaving (``deaths.event_facts``' ``own_death``):
    #: its tokens come on the turn the card leaves, in the games it does
    #: (``impact.on_its_leaving``, ``impact.leave_turns``), as every other family
    #: reads one; the leaving arm of a trigger on both ends too
    #: (:attr:`comes_and_goes`).
    own_death: bool = False
    #: Its trigger waits for the card to attack WHILE SADDLED (CR 702.171b), on the
    #: counted share of a Mount's attacks (``token_counts.saddled_share``).
    saddled: bool = False
    #: One arm of such a trigger ("When this artifact enters and when you sacrifice
    #: it", Carrot Cake; ``draws.both_ends``): one permanent does both, so the token
    #: count adds the two (``impact.ends_added``).
    comes_and_goes: bool = False
    #: What the creature of yours whose death it waits for has to be, as the removal
    #: links' narrowing tokens (``DeathLink.watched``: "a nontoken creature you control
    #: with a +1/+1 counter on it"), and whether the card itself puts a +1/+1 counter on
    #: a creature of yours (``token_counts.watched_share``).
    watched: tuple[str, ...] = ()
    puts_counters: bool = False
    #: Its line gives up the card itself first (a Saga's "sacrifice this Saga. If you
    #: do, create ..."): it comes once, whichever chapter it is.
    last_act: bool = False
    #: The ability unit it is built from (``<face>|<index>``), for the gates that read a
    #: line's own condition (``gates.unit_named``); no part of what makes two the same.
    line: str = field(default="", compare=False)
    #: Which ability of the card it counts under (``deaths.ability_key``, the key a
    #: ``DeathLink`` carries): the makers of separate abilities that both happen are
    #: added (``impact.makers_added``).
    ability: str = field(default="", compare=False)
    #: Its own death fires it too, whatever the others have to be ("this creature or
    #: another creature you control with mana value 4 or greater dies").
    itself_too: bool = False
    #: What the instruction that makes the tokens is subject to, the terms
    #: record's at its key (:func:`_record_facts`), each as the other families
    #: carry it: a condition gates it, every one the controller's own, one the
    #: counted cast never meets, the controller may decline it, another player
    #: decides it, the plain creatures of the controller's given up as it
    #: resolves, the exclusive outcomes it sits in. The token count
    #: (``impact.bodies``) reads them through the pieces the other numbers
    #: share: a condition or another player's decision at the one condition
    #: value, a cast elsewhere as none, the outcomes weighed, the creatures
    #: given up priced by supply; ``optional`` and ``own_condition`` are facts
    #: no number reads for a value. ``legacy.BODY`` turns each back to none
    #: where the token count does not read it yet. ``sacrifices`` adds to the
    #: creatures given up as it resolves those an activated ability's cost
    #: sacrifices (``deaths.creatures_sacrificed``, the one owner of an
    #: activation cost's creatures, through ``deaths.unit_use_facts``), as
    #: the removal and card-draw links add them.
    conditional: bool = False
    own_condition: bool = False
    cast_elsewhere: bool = False
    optional: bool = False
    opponent_decides: bool = False
    sacrifices: int = 0
    branch: tuple[Branch, ...] = ()
    #: The counted share of what gates it (``gates.settled``: set by the number), read
    #: in place of the one condition value; ``None`` where no file answers.
    held_share: float | None = None
    #: The unit its token is made in, as "face|index".
    made_in: str = field(default="", compare=False)
    #: How many uses its counters pay for: those an activated ability's cost
    #: removes (``deaths.counter_uses``, through ``deaths.unit_use_facts``:
    #: the counters the card enters with, or the card's own refill,
    #: ``deaths.own_refill``, a ``supplies.Refill``: its own counters, tokens
    #: of a kind it makes, its own energy, made by a trigger the board rates)
    #: and those a cost paid as it resolves removes (``terms.counters_given``),
    #: the fewer (``supplies.fewer_uses``), as the removal and card-draw links
    #: carry them. ``impact.bodies`` reads a refill as a delay (the owner's
    #: G85, "All three, as first ruled") and either as a bound on the uses,
    #: as the removal number does.
    counter_uses: Uses | None = None
    #: An Equipment's equip mana where its trigger watches the creature it
    #: equips (``deaths.event_facts``' ``hosted``), and the supplies the board
    #: measures that an activated ability's cost spends
    #: (``deaths.use_record_facts``' ``cost_spends``) and that a cost paid as
    #: it resolves gives up (``terms.supplies_given``), added
    #: (``supplies.add_spends``), the removal and card-draw links' facts:
    #: ``impact.bodies`` reads the share of turns the Equipment has a carrier
    #: and the share with other untapped creatures to tap (``"tapped"``), the
    #: measured shares, and every other supply (``impact.Board.supply``: the
    #: owner's COST ruling, a cost "priced by supply where the board measures
    #: it (...) wherever the card writes it"), as the removal number reads
    #: them.
    hosted: int | None = None
    spends: tuple[tuple[str, int], ...] = ()
    #: What a number that is not printed counts, and how many tokens each
    #: (:func:`number_by`: ``how_many``'s and ``having``'s keys, an ``{X}`` paid
    #: ``how_many.PAID_X``), ``""`` where nothing names it; what the condition of the
    #: tokens asks, as (the kind, at least how many, others than the card)
    #: (:func:`_gate_asks`), ``None`` for one no file could answer; the price its
    #: trigger asks first (``boosts.price_of``). Read by ``token_counts``.
    counts: str = ""
    count_times: int = 1
    #: The number, an ``{X}`` paid, made for EACH of X targets (Doppelgang: "For each of
    #: X target permanents, create X tokens"; ``reads.effect_targets_x``): X times X.
    each_of_x: bool = False
    asks: tuple[str, int, bool] | None = None
    price: str = ""
    #: The row that counts what its trigger waits for where that is the second, or a
    #: later one, of its kind in a turn, or your attack with any creature
    #: (``boosts.later_event_row``: "whenever you draw
    #: your second card each turn"), ``""`` for any other: such an event is as much a
    #: condition as an "if" is, and ``conditional`` does not say it. An enchantment or
    #: any other counted event is ``rate_event``'s (``how_often.Event``).
    later_event: str = ""
    #: Whether the maker's line carries a condition that is neither a timing word
    #: (:data:`TIMING_WORDS`: it says when the trigger can go off, not whether) nor a
    #: price (:attr:`price`); ``conditional`` says those too. Read by ``token_counts``.
    gated: bool = False
    #: The timing word on the line, for the second of an event in a turn: ``"their"``
    #: where it asks that the event's own player have the turn ("casts their second
    #: spell during their turn"), ``"other"`` for any other, ``""`` for none.
    on_turns: str = ""
    #: The use's own mark where it makes tokens by several instructions that all happen
    #: ("a Human, a Merfolk and a Goblin"): they add (``impact.ends_added``), "" for one
    #: maker alone, an arm of an outcome or an option of a choice.
    together: str = ""
    #: The one word the token count marks a link with, "a condition", where a
    #: condition or another player's decision gates the link, or it is an
    #: Equipment's trigger on its carrier (G51, G73)
    #: (:func:`_count_once_words`): the link reads the condition value, and a
    #: repeating one the value times its repeating reading at the stated rate
    #: (``impact.body_worth``). Where no file counts the condition it goes off
    #: ONCE (``token_counts.once_if_uncounted``: the owner's decision 220, which
    #: ended his ruling of 2026-12-09, "Condition value, no one-use cap"), a
    #: timing word and a price alone excepted (:attr:`gated`). Their words beyond a
    #: condition (an event the board has no rate for, the card's own limits, a
    #: delivery with no rate) are not read: the owner's ruling of 2026-12-08.
    unpriced: tuple[str, ...] = ()
    #: Why no file counts the event of a trigger, as the other links say it
    #: (``deaths._event_blockers``, "the event transforms"): it goes off at the stated
    #: rate where it is the card's only maker, and is no addend beside another
    #: (``impact.sum_key``: the card's alternative; G777 (2)).
    uncounted_event: tuple[str, ...] = ()
    #: What a trigger with a price waits for, where a file counts that event
    #: (:func:`_priced_event`): read at its count, never at the stated event rate.
    priced_event: PricedEvent | None = None
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None


def _record_facts(
    tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode
) -> dict[str, Any]:
    """The facts of the instruction that makes the tokens
    (:data:`legacy.BODY_DERIVED`): the terms record's at its key, with the
    token count's departures from it (:func:`legacy.body_facts`, the rows of
    ``legacy.BODY``), read on the controller's share (a body link counts the
    controller's tokens, ``deaths.makes_creature_tokens``), and the X its
    caster pays that it waits for (:attr:`BodyLink.x_needed`, whose words the
    record's conditions no longer count: ``terms.carried``). A link with no
    record at its key raises, as every family's does (the owner's ruling G50:
    "A link with no record fails loudly"): none on the whole bulk."""
    found = terms.site(tree, node)
    if found is None:
        msg = f"{tree.name}: a body link with no terms record"
        raise LookupError(msg)
    x_needed = x_needed_of(unit.node, node)
    facts = legacy.body_facts(
        legacy.BodyRead(
            found,
            unit,
            unit.node,
            node,
            carries=frozenset({"x_needed"}) if x_needed else frozenset(),
        ),
        share="you",
    )
    carried = waits_for_its_carrier(tree, unit)
    return {
        **facts,
        "unpriced": _count_once_words(facts, carried=carried),
        "x_needed": x_needed,
    }


#: The record's leaf (``terms.condition_leaf``) of a condition that the card
#: is untapped ("if this creature is untapped" — Reservoir Kraken).
UNTAPPED_LEAF = "Not(SourceIsTapped)"

#: The condition tags that only say when: ``terms.TIMING_RESTRICTIONS`` (the owner's
#: ruling of 2026-12-04, "one on timing is none") and "unless it is your turn".
TIMING_WORDS: frozenset[str] = terms.TIMING_RESTRICTIONS | {"UnlessYourTurn"}
#: The combinators a record's condition leaf is written with.
_JOINS = frozenset({"Not", "And", "Or", "Instead"})


def _timing_words(
    tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode, price: str
) -> tuple[bool, str]:
    """(:attr:`BodyLink.gated` for a link a condition gates, :attr:`BodyLink.on_turns`):
    gated unless every reason for the condition is a timing word or the price."""
    site = cast("terms.Site", terms.site(tree, node))
    words = [
        frozenset(re.findall(r"\w+(?:\[\w]*\])?", c.leaf)) - _JOINS
        for c in terms.open_conditions(site)
    ]
    other = any(not w <= TIMING_WORDS for w in words)
    other = other or (not price and terms.after_is_condition(site))
    timed = any(w <= TIMING_WORDS for w in words)
    on_turns = ""
    for cond in (*boosts._conditions(unit, node), *_limits(unit)):  # noqa: SLF001
        if cond is None or cond is MISSING:
            continue
        leaves = list(terms.condition_leaves(cond))
        if leaves and all(tag_of(x) in TIMING_WORDS for x in leaves):
            timed = True
            theirs = terms.condition_leaf(cond) == "DuringPlayersTurn" and (
                tag_of(getattr(leaves[0], "player", None)) == "TriggeringPlayer"
            )
            on_turns = "their" if theirs else "other"
        elif terms.condition_leaf(cond) not in boosts.PAID_THEN:
            other = True
    return other or not (price or timed), on_turns


def _held_once_a_round(
    tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode, count_asks: str
) -> bool:
    """Whether the token instruction ``node`` of ``unit`` is held at once a
    round where its step comes round on every player's turn
    (:attr:`BodyLink.once_a_round`), by the record at its key and the link's
    amount:

    - THIS TURN (the owner's ruling of 2026-12-11, "Own turn only, until
      measured", completing G46): the record's open condition asks what
      happened this turn (``Condition.asks`` ``action_this_turn``: "if a
      planeswalker entered the battlefield under your control this turn" —
      Oath of Liliana; "if you gained 4 or more life this turn" — Angelic
      Accord), or its amount counts this turn's events (``count_asks``
      ``action_this_turn``: "where X is the number of creatures that were
      exiled under your opponents' control this turn" — Vren, the
      Relentless), or it targets an object its filter asks something of
      this turn (:func:`_targets_this_turn`: "target creature token that
      entered the battlefield this turn" — Octomancer, the coordinator's
      G114): counted on your own turn only until how often it holds
      on other players' turns is measured (the measurement stage);
    - MORE THAN THE TEXT CAN MAKE (ADR-0070's amendment "the token count,
      slice 6"): an open condition that asks about your own board
      (``your_board``: "if you control no Snakes" — Ophiomancer; "if that
      player controls more creatures than you" — Keeper of the Accord), which
      the creature tokens it makes change; an open condition that the card
      is untapped on an ability that taps it (:func:`_taps_its_card`:
      Reservoir Kraken), which then stays tapped until its controller's untap
      step (CR 502.3), so it goes off once a round at most; a wait on giving
      up something of yours as it resolves (``After.what``): one no input
      measures (a creature card exiled from your graveyard — Séance) would
      have to come every turn, and a measured supply (4 life — Elenda and
      Azor) caps one turn's uses before the shared count multiplies them by
      the turns of the round (``impact.paced``, then ``impact.step_turns``,
      the removal number's order), so its cap would not hold;
    - TOKENS THAT DO NOT STAY: a repeatable leave link of the card's own, at
      a step, takes every token of yours (:func:`_its_tokens_leave`:
      Tombstone Stairwell's "At the beginning of each end step (...) destroy
      all tokens created with this enchantment"), which the token count does
      not read."""
    found = terms.site(tree, node)
    if found is None:
        return False
    conditions = found.record.conditions
    asks = {c.asks for c in conditions if c.settled == "open"}
    if (
        "action_this_turn" in asks
        or count_asks == "action_this_turn"
        or _targets_this_turn(unit)
    ):
        return True
    if "your_board" in asks:
        return True
    untapped = any(
        c.asks == "the_card" and c.settled == "open" and c.leaf == UNTAPPED_LEAF
        for c in conditions
    )
    if untapped and _taps_its_card(unit):
        return True
    after = found.record.after
    if after is not None and after.what:
        return True
    return _its_tokens_leave(tree)


def _targets_this_turn(unit: AbilityUnit) -> bool:
    """Whether an instruction of ``unit`` targets an object its filter asks
    something of this turn (``terms.THIS_TURN_PROPERTIES`` among the target
    filter's predicates, ``reads.filter_predicates``): "create a token that's
    a copy of target creature token that entered the battlefield this turn"
    — Octomancer (the coordinator's G114: the owner's ruling of 2026-12-11
    reaches a "this turn" on the trigger's target)."""
    return any(
        terms.THIS_TURN_PROPERTIES.intersection(
            filter_predicates(getattr(node, "target", None))
        )
        for _cnode, node in instructions(unit.effects)
    )


def _taps_its_card(unit: AbilityUnit) -> bool:
    """Whether an instruction of ``unit`` taps the card itself ("tap this
    creature" — Reservoir Kraken: phase's ``SetTapState`` to ``Tap`` on
    ``SelfRef``; CR 701.26a)."""
    return any(
        tag_of(node) == "SetTapState"
        and tag_of(getattr(node, "state", None)) == "Tap"
        and tag_of(getattr(node, "target", None)) == "SelfRef"
        for _cnode, node in instructions(unit.effects)
    )


def _its_tokens_leave(tree: ConceptTree) -> bool:
    """Whether a repeatable leave link of the card's own, at a step, takes
    every token of yours (``deaths.leave_links`` on the controller's share:
    reach ``all``, narrowed to tokens alone, yours among the permanents it
    names): "At the beginning of each end step (...) destroy all tokens
    created with this enchantment" — Tombstone Stairwell)."""
    return any(
        link.repeatable
        and link.step
        and link.reach == "all"
        and link.narrowed == ("Token",)
        and link.whose in ("yours", "either")
        for link in leave_links(tree, "you")
    )


def _count_once_words(
    facts: Mapping[str, Any], *, carried: bool = False
) -> tuple[str, ...]:
    """The word that marks a body link with these record facts as read at
    the condition value (:attr:`BodyLink.unpriced`), named as the other
    numbers' count-once word is: "a condition" (``legacy.A_CONDITION``, the
    word the removal, mana and card-draw links carry for one) where a
    condition or another player's decision gates it (the owner's ruling "one
    value for every condition": "another player's choice" is one), or where
    it is an Equipment's trigger on the creature it equips (``carried``,
    ``deaths.waits_for_its_carrier``: the owner's G73, reaching G51, "the one
    condition value under the count-once ceiling", the word the shared
    whitelist ``deaths.ability_blockers`` gives the other numbers), and no
    other. The word alone gives the link the value (``impact._held_at_its_rate``
    in its repeating reading); a link a condition also gates reads the value
    once, the word adding none. In the token count it caps no use (the
    owner's ruling of 2026-12-09)."""
    gated = facts["conditional"] or facts["opponent_decides"]
    return (legacy.A_CONDITION,) if gated or carried else ()


def body_arms_read(card: dict) -> dict[GroupKey, dict[str, bool]]:
    """For each "instead" and "if you don't" of ``card`` (its group), each arm
    the record gives and whether it holds an instruction the token family
    reads (``deaths.arms_read`` over ``deaths.TOKEN_MAKERS``, a clause phase
    left unparsed among them, as the removal and mana families' reads
    count it): the token count's read of ``impact.unread_arms``."""
    return arms_read(card, TOKEN_MAKERS)


@card_read("body_links")
def card_body_links(card: dict) -> tuple[BodyLink, ...]:
    """Every token effect of the card that surely makes creature tokens you
    control (``deaths.makes_creature_tokens``: a ``Token`` with ``Creature``
    among its types, or a token copy that is a creature whatever it copies),
    with no other owner."""
    links = (link for tree in trees_for(dict(card)) for link in body_links(tree))
    return as_often(links, "count")


def token_makers(
    tree: ConceptTree, unit: AbilityUnit, *, at_its_nth: bool = False
) -> tuple[TypedMirrorNode, ...]:
    """The unit's instructions that make creature tokens of yours, in the built order:
    one body link each (:func:`body_links`; the coverage rows and the life number line
    their units up by it). None in a replacement of tokens: "you may instead create that
    many" makes the tokens that would have been made (CR 614.1a, 614.6), counted where
    the card that makes them is. None in a payoff at an Nth counter, but for the reader
    that reads one there (``at_its_nth``)."""
    waits = waits_for_a_nth_counter(unit) and not at_its_nth
    if replacement_event_tag(unit.node) == "CreateToken" or waits:
        return ()
    return tuple(
        node
        for _cnode, node in instructions(unit.effects)
        if makes_creature_tokens(tree, unit, node)
        or copies_its_own_token(tree, unit, node)
    )


def copies_its_own_token(
    tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode
) -> bool:
    """Whether a Saga's chapter copies "target token you control" after an earlier one
    made a creature token (Three Blind Mice), or an ability a token of the kind it makes
    itself (:func:`copies_what_it_makes`): that token is there to copy."""
    target = getattr(node, "target", None)
    if tag_of(node) != "CopyTokenOf" or filter_predicates(target) != ("Token",):
        return False
    if filter_core_types(target):
        return copies_what_it_makes(unit, node)
    return "Saga" in tree.card_subtypes and any(
        other is not unit and makes_creature_tokens(tree, other, one)
        for other in tree.units[: tree.units.index(unit)]
        for _cnode, one in instructions(other.effects)
    )


def copies_what_it_makes(unit: AbilityUnit, node: object) -> bool:
    """Whether an ability copies a token you control of card types that another of its
    instructions gives a creature token ("Create a 1/1 colorless Gnome artifact creature
    token", or "a token that's a copy of target artifact token you control": Oltec
    Matterweaver)."""
    target = getattr(node, "target", None)
    kinds = set(filter_core_types(target))
    if not kinds or filter_predicates(target) != ("Token",):
        return False
    return any(
        tag_of(one) == "Token"
        and {"Creature", *kinds} <= set(map(str, list_field(one, "types")))
        for _cnode, one in instructions(unit.effects)
    )


def body_links(tree: ConceptTree) -> tuple[BodyLink, ...]:
    """The body links of one face (:func:`card_body_links`), built afresh."""
    return tuple(link for _index, _node, link in links_of(tree, token_makers))


def links_of(
    tree: ConceptTree,
    makers: Callable[[ConceptTree, AbilityUnit], tuple[TypedMirrorNode, ...]],
) -> tuple[tuple[int, TypedMirrorNode, BodyLink], ...]:
    """(the unit's index, the instruction, its link) for each instruction ``makers``
    names in one face: the token count's (:func:`token_makers`), or another reading's
    of the same facts (``token_bodies``)."""
    out: list[tuple[int, TypedMirrorNode, BodyLink]] = []
    both = both_ends(tree)
    puts_counters = any(
        link.counter == PLUS_COUNTER and link.side == "yours" and link.who != "self"
        for link in boosts.boost_links(tree)
    )
    for index, unit in enumerate(tree.units):
        delivery = unit_delivery(unit, tree)
        paid = ability_cost(tree, unit) if delivery == "activated" else AbilityCost()
        last_act = any(
            tag_of(done) == "Sacrifice"
            and tag_of(getattr(done, "target", None)) == "SelfRef"
            for _cnode, done in instructions(unit.effects)
        )
        event = event_facts(tree, unit)
        # a trigger on an event of the card's own that the rules let happen
        # to one object once (its cast, its turning face up, its own door
        # unlocked, its cycling, its discard, its haunted creature dying)
        # goes off once a copy, as its enters trigger does
        repeats = unit_repeats(
            unit, tree, attacks_again=True
        ) and not triggers_once_an_object(unit)
        use: dict[str, Any] | None = None
        later = gains = ""
        for node in makers(tree, unit):
            if use is None:
                use = unit_use_facts(tree, unit)
                if delivery.startswith("triggered"):
                    later = boosts.later_event_row(tree, unit)
                    gains = "" if later else boosts.gained_row(unit)
                    later = later or gains
            facts = _record_facts(tree, unit, node)
            facts["branch"] = _asked_arms(unit, node, facts["branch"])
            # an activation cost's creatures beside those the record says it
            # gives up as it resolves, as the removal and card-draw links
            # add them (``draws._tree_links``)
            facts["sacrifices"] += use.get("sacrifices", 0)
            # the counters and supplies its activation cost spends beside
            # those the record says it gives up as it resolves
            # (``terms.counters_given``, ``terms.supplies_given``), as the
            # removal and card-draw links add them
            facts["counter_uses"] = fewer_uses(
                cast("Uses | None", use.get("counter_uses")), facts["counter_uses"]
            )
            facts["hosted"] = use.get("hosted")
            facts["spends"] = add_spends(
                cast("tuple[tuple[str, int], ...]", use.get("spends", ())),
                facts["spends"],
            )
            count_asks = (
                ""
                if has_fixed_count(node, "count")
                else terms.amount_asks(getattr(node, "count", None)) or ""
            )
            # held only where its step comes round on more than one turn of
            # the round
            facts["once_a_round"] = event.get("turns") in (
                "each",
                "opponents",
            ) and _held_once_a_round(tree, unit, node, count_asks)
            count, counts, times = _how_many(unit, node, tree.name)
            if how_many.their_dead_exiled(getattr(node, "count", None), tree):
                counts = how_many.THEIR_DEAD
            conditional = bool(facts["conditional"])
            price = boosts.price_of(unit, node) if conditional else ""
            priced = _priced_event(tree, unit) if price and not later else None
            gated, on_turns = (
                _timing_words(tree, unit, node, price) if conditional else (False, "")
            )
            if gains and boosts.on_your_turn(unit.node):
                on_turns = "own"
            link = BodyLink(
                made_in=f"{tree.name}|{index}",
                card=tree.name,
                count=count,
                delivery=delivery,
                # a use that ends the card goes off once, as a removal
                # link of the same instruction does
                # (``deaths.goes_once_with_its_card``)
                repeatable=repeats
                and not goes_once_with_its_card(
                    tree, unit, node, tied=bool(facts["conditional"])
                ),
                mana=(
                    ability_mana(getattr(unit.node, "cost", None))
                    if delivery == "activated"
                    else None
                ),
                **paid._asdict(),
                step=str(event.get("step", "")),
                turns=str(event.get("turns", "")),
                landfall=bool(event.get("landfall", False)),
                rate_event=cast("Any", event.get("rate_event", "")),
                sick=bool(event.get("sick", False)),
                skip_wait=str(event.get("skip_wait", "")),
                combat=str(event.get("combat", "")),
                # the token count reads no skipped untap, so an
                # exerting ability keeps exert as another cost
                # (``deaths.ability_use_kind``; the backlog)
                use_kind=(
                    ability_use_kind(tree, unit, exert_is_cost=True)
                    if untapped_by(tree, unit) == EXERTED
                    else str(event.get("use_kind", ""))
                ),
                graveyard=bool(event.get("graveyard", False)),
                own_death=bool(event.get("own_death", False))
                or (index in both and delivery != "triggered:enters"),
                watched=cast("tuple[str, ...]", event.get("watched", ()))
                if event.get("rate_event")
                else (),
                puts_counters=puts_counters,
                last_act=last_act,
                line=f"{tree.name}|{index}",
                ability=ability_key(tree, index, unit),
                itself_too=bool(event.get("rate_event") and event.get("watched"))
                and _watches_itself(unit),
                saddled=_asks_saddled(unit),
                comes_and_goes=index in both,
                chapter=cast("int", event.get("chapter", 0)),
                count_asks=count_asks,
                read_ahead="ReadAhead" in tree.card_keywords,
                option=option_of(tree, unit, node=node),
                counts=counts,
                count_times=times,
                each_of_x=counts == how_many.PAID_X
                and effect_targets_x(unit.node, node),
                asks=_gate_asks(unit, node) if conditional else None,
                price=price,
                later_event=later,
                gated=gated,
                on_turns=on_turns,
                priced_event=priced,
                # one line on its coming and its going is one maker, twice
                uncounted_event=()
                if row_holds(later) or priced or index in both
                else _uncounted_event(tree, index, unit, event),
                **facts,
            )
            out.append((index, node, link))
    return tuple(_made_together(tree, out))


#: what the clauses of an instruction's sentence say of whether, by whom and how often
#: it is followed: "if X is 10 or more, also create", "each opponent may", "for each
#: opponent who does"
_FOLLOWED = ("condition", "optional", "player_scope", "repeat_for")


def _chosen(link: BodyLink) -> bool:
    """Whether a use makes the token only where it is chosen: what a token made can be
    given up for (``choices.is_given_up``) is no choice of whether it is made."""
    return link.option is not None and not is_given_up(link.option)


def _made_together(
    tree: ConceptTree, found: list[tuple[int, TypedMirrorNode, BodyLink]]
) -> Iterator[tuple[int, TypedMirrorNode, BodyLink]]:
    """``found`` with the links of one use that all happen (no arm of an outcome, no
    option of a choice, the same condition, players and times on each:
    :data:`_FOLLOWED`) marked as made together (:attr:`BodyLink.together`)."""

    def use(index: int, node: object, link: BodyLink) -> tuple[object, ...]:
        chain = gating_wrappers(tree.units[index].node, node)
        said = tuple(
            (one, value, id(wrapper) in chain.otherwise_of)
            for wrapper in chain.wrappers
            for one in _FOLLOWED
            if (value := getattr(wrapper, one, None)) not in (None, MISSING, False)
        )
        return (index, link.conditional, link.asks, said)

    plain = [
        use(index, node, link)
        for index, node, link in found
        if not (link.branch or _chosen(link))
    ]
    for index, node, link in found:
        at = use(index, node, link)
        if link.branch or _chosen(link) or plain.count(at) < 2:
            yield index, node, link
        else:
            yield index, node, replace(link, together=f"{index}|{plain.index(at)}")


def _asked_arms(
    unit: AbilityUnit, node: object, branch: Iterable[Branch]
) -> tuple[Branch, ...]:
    """``branch`` with what "If it's a land card, create ... Otherwise, ..." asks the
    card it looked at: the two arms share that one card, as the "otherwise" arm's
    draw reads it (``draws._steps``)."""
    asks = revealed_card_types(effect_wrapper_field(unit.node, node, "condition"))
    return tuple(
        arm._replace(asks=asks) if asks and arm.arm == "taken" else arm
        for arm in branch
    )


def _asks_saddled(unit: AbilityUnit) -> bool:
    return "IsSaddled" in filter_predicates(getattr(unit.node, "valid_card", None))


def _uncounted_event(
    tree: ConceptTree, index: int, unit: AbilityUnit, event: Mapping[str, object]
) -> tuple[str, ...]:
    """:attr:`BodyLink.uncounted_event` of ``unit``, whose facts are ``event``'s. None
    for what a copy brings by the way it goes: its own cast, and its own discard or
    cycling, which the count holds against the cast (``hand:``, ``impact.sum_key``). Nor
    for its attack while saddled, whose share of its attacks is counted
    (:attr:`BodyLink.saddled`), nor for the back's "when this transforms into" itself:
    the turning ``faces.reads`` counts, where a front's is a return nobody counted. A
    back has no mana cost (CR 202.1b)."""
    if unit.origin != "trigger" or _asks_saddled(unit):
        return ()
    if unit.trigger_event == "transformed" and not tree.has_printed_cost:
        return ()
    if unit.trigger_event == "cast_spell" and event.get("own_moment"):
        return ()
    if ability_key(tree, index, unit).partition("|")[2].startswith("hand:"):
        return ()
    comes = event.get("rate_event")
    if isinstance(comes, Event) and not row_holds(comes.row):
        # "whenever you cast a spell from your graveyard": a stated rate, no count
        return (f"the event {unit.trigger_event}",)
    return _event_blockers(tree, unit)


def _priced_event(tree: ConceptTree, unit: AbilityUnit) -> PricedEvent | None:
    """The counted event a trigger waits for: your discards, or an artifact put into a
    graveyard from the battlefield, any player's too; ``None`` for any other."""
    if unit.origin != "trigger":
        return None
    facts = boosts._event_facts(tree, unit)  # noqa: SLF001
    if facts["event_row"] == DISCARDED:
        return PricedEvent(DISCARDED, of_a_kind=bool(facts["event_narrowed"]))
    watched = getattr(unit.node, "valid_card", None)
    if (
        trigger_def_event(cast("Any", unit.node)) == "dies"
        and tuple(filter_core_types(watched)) == ("Artifact",)
        and not filter_predicates(watched)
    ):
        whose = getattr(watched, "controller", None)
        return PricedEvent(ARTIFACT_GONE, anyones=whose is None)
    return None


def _own_copies(qty: object, name: str) -> bool:
    """A count of the OTHER permanents named ``name``, the card's own name: its
    other copies."""
    filt = getattr(qty, "filter", None)
    if tag_of(qty) != "ObjectCount" or "Another" not in filter_predicates(filt):
        return False
    return any(
        tag_of(p) == "Named" and str(getattr(p, "name", "")).lower() == name.lower()
        for p in list_field(filt, "properties")
    )


def _how_many(
    unit: AbilityUnit, node: TypedMirrorNode, name: str
) -> tuple[int | None, str, int]:
    """(how many tokens one use of a maker makes, ``None`` for a number no text
    prints; what that number counts; how many times each). "For each creature you
    control, create a token" makes its printed number for each of a group
    (:func:`_for_each`); a counted number for each of one is nobody's count."""
    printed = amount_factor(node, "count") if has_fixed_count(node, "count") else None
    each = _for_each(unit, node, name)
    if each is None:
        if printed is not None:
            dying = how_many.each_that_dies(unit.node, node)
            return (None, dying, printed) if dying else (printed, "", 1)
        if tag_of(getattr(getattr(node, "count", None), "qty", None)) == _MOVED and (
            chosen := every_one_chosen(unit, node)
        ):
            sides = filter_controller(chosen), filter_owned_controller(chosen)
            if "You" in sides and filter_core_types(chosen) == ("Creature",):
                # every creature of yours there is: HIGH, one may be worth more kept
                return None, _YOUR_CREATURES, 1
        return (None, *number_by(node, name))
    (key, times), repeat = each
    if printed is None:
        return None, "", 1
    fixed = _fixed_repeat(repeat)
    return (None, key, times * printed) if fixed is None else (printed * fixed, "", 1)


def _for_each(
    unit: AbilityUnit, node: TypedMirrorNode, name: str
) -> tuple[tuple[str, int], object] | None:
    """What a maker is done once for each of, as :func:`number_by` says it, with the
    number itself: the count phase sets beside the instruction (``repeat_for``), or the
    group a copy with no target copies every one of (``source_filter``: "for each
    nontoken creature you control, create a token that's a copy of that creature").
    ``None`` for an instruction done once."""
    repeat = effect_wrapper_field(unit.node, node, "repeat_for")
    if repeat is not None:
        return number_by(node, name, repeat), repeat
    group = getattr(node, "source_filter", None)
    if tag_of(getattr(node, "target", None)) != "None" or tag_of(group) is None:
        return None
    cards = filter_core_types(group), filter_inzone_zones(group)
    if cards == (("Creature",), ("Graveyard",)):
        mine = filter_owned_controller(group) == "You"
        return (having.BURIED if mine else "", 1), None
    return (boosts.kind_key(group), 1), None


def number_by(node: object, name: str, number: object = None) -> tuple[str, int]:
    """(what a maker's counted number counts, how many times each): an ``{X}`` its
    cost asks (CR 107.3), each opponent, a deed no file counts, or what
    ``boosts._count_key`` names. ``number``: the count to read, else the node's own."""
    amount, times = number or getattr(node, "count", None), 1
    whole = amount
    if tag_of(amount) == "Quantity":
        amount = getattr(amount, "value", None)
    if tag_of(amount) == "Multiply":
        times, amount = getattr(amount, "factor", 1), getattr(amount, "inner", None)
    qty = getattr(amount, "qty", None)
    if tag_of(qty) == "CostXPaid" or (
        tag_of(qty) == "Variable" and getattr(qty, "name", "") == "X"
    ):
        return how_many.PAID_X, times
    if tag_of(qty) == "PlayerCount" and _names(getattr(qty, "filter", None)):
        return OPPONENTS, times
    if _own_copies(qty, name):
        return OWN_COPIES, times
    if tag_of(qty) == "PlayerActionsThisTurn":
        return how_many.DEEDS, times
    key, times = boosts._count_key(whole)  # noqa: SLF001
    return (key, times) if key else ("", 1)


def _names(players: object) -> bool:
    """Whether a player filter is each opponent, with nothing else asked."""
    return (tag_of(players) or players) == "Opponent"


def _gate_asks(unit: AbilityUnit, node: object) -> tuple[str, int, bool] | None:
    """What the condition of ``node`` asks (:attr:`BodyLink.asks`)."""
    for cond in (*boosts._conditions(unit, node), *_limits(unit)):  # noqa: SLF001
        if cond is None or cond is MISSING:
            continue
        if terms.condition_leaf(cond) in boosts.PAID_THEN:
            # "you may pay {1}. If you do": what the line before it waits for
            continue
        return what_is_asked(cond)
    return None


def what_is_asked(cond: object) -> tuple[str, int, bool] | None:
    """What a condition asks (:attr:`BodyLink.asks`), by the one reader
    (``holds.turn_asks``); what it names nothing for, of the counts a file holds by turn
    (:func:`_event_asked`: cards discarded, cards in your hand)."""
    return holds.turn_asks(cond) or _event_asked(cond)


def _limits(unit: AbilityUnit) -> tuple[object, ...]:
    """The one condition an activated ability's "activate only if" states (CR
    602.5b), ``()`` with none or more than one."""
    limits = (
        getattr(limit, "data", None)
        for limit in list_field(unit.node, "activation_restrictions")
    )
    said = [
        cast("Any", lim).inner
        for lim in limits
        if getattr(lim, "key", "") == "condition"
    ]
    return tuple(said) if len(said) == 1 else ()


def _event_asked(cond: object) -> tuple[str, int, bool] | None:
    """At least N of a count a file holds by turn, or an event of this turn that one
    counts; ``None`` for any other condition, one negated or joined to another."""
    leaves = list(terms.condition_leaves(cond))
    if len(leaves) != 1 or getattr(leaves[0], "comparator", "") != "GE":
        return None
    lhs = getattr(leaves[0], "lhs", None)
    qty, least = getattr(lhs, "qty", None), fixed_count(getattr(leaves[0], "rhs", None))
    known = tag_of(leaves[0]) == terms.condition_leaf(cond).split("[")[0]
    if not least or not known or since_your_last_turn(qty):
        return None
    key, times = boosts._count_key(lhs)  # noqa: SLF001
    if times == 1 and key in COUNTED_AT_THE_END:
        return key, least, False
    scope, player = getattr(qty, "scope", None), getattr(qty, "player", None)
    mine = "Controller" in (tag_of(scope) or scope, tag_of(player) or player)
    filt = getattr(qty, "filter", None)
    if not mine and tag_of(qty) not in (
        "ZoneChangeCountThisTurn",
        "CardsDiscardedThisTurn",
    ):
        return None
    if tag_of(qty) == "CardsDiscardedThisTurn" and least == 1:
        if tag_of(player) == "Controller":
            return DISCARDED, 1, False
        return (ANY_DISCARDED, 1, False) if tag_of(player) == "AllPlayers" else None
    if tag_of(qty) == "SpellsCast":
        return (
            (SECOND_SPELL, 1, False) if filt in (None, MISSING) and least == 2 else None
        )
    if least != 1:
        return None
    if tag_of(qty) == "AttackedThisTurn":
        return ATTACKED, 1, False
    words = list_field(filt, "type_filters") if not filter_predicates(filt) else []
    if entered_this_turn(qty) and len(words) == 1:
        row = ENTERED.get(str(words[0]))
        return (row, 1, False) if row else None
    if tag_of(qty) != "ZoneChangeCountThisTurn" or filter_controller(filt) != "You":
        return None
    left = str(getattr(qty, "from_", "")) == "Battlefield"
    anywhere = getattr(qty, "to", None) in (None, MISSING)
    return (LEFT, 1, False) if left and anywhere and words == ["Permanent"] else None


# ── bodies made that are no token (the quick pass, batch A5) ───────────────────
#: A made body's kinds: an earthbend's land creature (CR 701.66a: "Target land you
#: control becomes a 0/0 land creature with haste in addition to its other types.
#: Put N +1/+1 counters on it."), and a card put onto the battlefield as a FACE-DOWN
#: 2/2 creature (manifest CR 701.40a, manifest dread CR 701.62a: one of the top two
#: cards, cloak CR 701.58a: with ward {2}).
EARTHBEND = "earthbend"
#: A noncreature permanent of yours an effect, or an Aura of yours on it, makes a
#: creature of a printed size (CR 613.1d, 613.4b).
ANIMATED = "a permanent of yours made a creature"
#: How long it is one (:attr:`MadeBodyLink.lasts`).
FOR_A_TURN = "for a turn"
FOR_A_ROUND = "for a round"
FACE_DOWN = "face down"
#: Three more that no token count reads (batch B3): an AMASS's Army (CR 701.47a: "If
#: you don't control an Army creature, create a 0/0 black [subtype] Army creature
#: token. Choose an Army creature you control. Put N +1/+1 counters on that
#: creature."), an INCUBATE's Phyrexian (CR 701.53a, 111.10i: an Incubator artifact
#: token with N +1/+1 counters and "{2}: Transform this token", its back face a 0/0
#: artifact creature), and a creature TOKEN a target player creates ("Target player
#: creates a 6/5": the token count reads your own instructions alone,
#: ``deaths.makes_creature_tokens``).
AMASS = "amass"
INCUBATE = "incubate"
PLAYER_TOKEN = "a target player's token"
#: An ENDURE's Spirit (CR 701.63a: "creates an N/N white Spirit creature token unless
#: they put N +1/+1 counters on that permanent"): the one option, the counters (a boost
#: link's) the other (``choices.option_of``).
ENDURE = "endure"
#: phase's tags of the three keyword actions, and the field each counts its N in.
COUNTED_BODY_TAGS: dict[str, str] = {
    "Amass": AMASS,
    "Incubate": INCUBATE,
    "Endure": ENDURE,
}
_N_FIELD: dict[str, str] = {"Endure": "amount"}
#: The flying class of a body as the body file's kinds name it (``FLIES``), read off a
#: token's printed keywords; a body whose maker prints none is "neither".
FLIES: tuple[str, ...] = ("flying", "reach")
NEITHER = "neither"

#: phase's effect tags that put a face-down 2/2 onto the battlefield.
FACE_DOWN_TAGS: frozenset[str] = frozenset({"Manifest", "ManifestDread", "Cloak"})

#: The delivery of a trigger on a permanent entering the battlefield.
ENTERS = "triggered:enters"

#: phase's effect that fills a tracked set with permanents the player chooses
#: (a filter no zone names is the battlefield's).
CHOOSES_PERMANENTS = "ChooseObjectsIntoTrackedSet"


@dataclass(frozen=True)
class MadeBodyLink:
    """One way a card's text makes a creature the token count does not read: a land it
    animates for good by an earthbend, a card it puts onto the battlefield face down,
    an amass's Army, an incubate's Phyrexian, a token a target player creates.
    Facts, never a verdict; the number is ``made_body_impact``'s."""

    card: str
    #: The coverage unit: "<face>|<index>" (``families.card_row``'s key).
    unit: str
    #: :data:`EARTHBEND`, :data:`FACE_DOWN`, :data:`AMASS`, :data:`INCUBATE` or
    #: :data:`PLAYER_TOKEN`.
    kind: str
    #: Bodies one use makes; ``None`` where it is X or counted (manifest dread
    #: manifests one card, CR 701.62a).
    count: int | None
    #: An earthbend's, an amass's or an incubate's +1/+1 counters (its N), ``None``
    #: where X or counted; 0 for a face-down body and a target player's token.
    counters: int | None
    #: The printed power and toughness an earthbend's ``Animate`` sets (0/0) or a
    #: target player's token prints, added (``None`` where the token's is X); 0 for a
    #: face-down body (its 2/2 is the rule's, the table's row), an Army and an
    #: Incubator's back face (0/0, CR 701.47a, 111.10i).
    base: int | None
    #: spell | activated | triggered:<event>, as a death link's delivery.
    delivery: str
    #: ``deaths.event_facts``: a trigger on the card's own entering or cast, one
    #: that works from the graveyard, one on the card's own leaving.
    own_moment: bool = False
    graveyard: bool = False
    own_death: bool = False
    #: The tree is not the card's first face (a back face, an adventure's spell).
    back_face: bool = False
    #: What a counted N counts (``boosts._count_key``'s key) and how many counters
    #: each one of it is; ``""`` where N is printed or nothing names the count.
    counts: str = ""
    count_times: int = 1
    #: The counters it gets beside its N where the spell that set the line off is of a
    #: kind ("if that spell is a Lesson, put an additional +1/+1 counter on that land"):
    #: (how many, the kind).
    more: tuple[int, str] = (0, "")
    #: What a counted number of bodies counts (:attr:`count` is ``None``): the ``{X}``
    #: paid (``how_many.PAID_X``) or as many as the use aimed at (:data:`AIMED_AT`),
    #: ``""`` where nothing names it.
    number_by: str = ""
    #: Its trigger watches the card itself beside others narrower than it ("this
    #: creature or another creature you control with power 4 or greater dies"), or as
    #: one that enters: the card's own death, or arrival, fires it too.
    itself_too: bool = False
    #: The instruction sits in a delayed trigger the use creates, and happens on a turn
    #: nobody read ("at the beginning of the next end step": :func:`_later`).
    delayed: bool = False
    #: A face-down body put under another player's control or a target player's
    #: (phase's recipient: the ``target`` of the face-down instruction, neither
    #: none nor ``Controller``: "its controller manifests", "target player"), unless
    #: the instruction says it enters under YOUR control (``enters_under: You``:
    #: "the top card of that player's library ... under your control", Etrata,
    #: Cybership: the target is whose library, not whose body).
    other_player: bool = False
    #: An opponent's body: a target or each opponent's token, the exiled card's owner's,
    #: the removed permanent's controller's ("Its controller creates a 3/3").
    theirs: bool = False
    #: Each opponent gets one ("each opponent creates", "each player creates").
    each: bool = False
    #: The same ability transforms the Incubator it makes: a body at once, its {2} not
    #: asked.
    turned: bool = False
    #: The face-down cards are permanents already on the battlefield (a tracked set
    #: of chosen permanents no zone filters): no new body is gained.
    from_battlefield: bool = False
    #: What the instruction is subject to, the terms record's at its key, as the
    #: token count's links carry them (:func:`_record_facts`): read by
    #: ``life_impact.chance``.
    conditional: bool = False
    #: It happens only where another player pays an earlier instruction's "unless":
    #: what their choice leaves (``terms.paid_to_escape``).
    in_place: bool = False
    cast_elsewhere: bool = False
    opponent_decides: bool = False
    branch: tuple[Branch, ...] = ()
    #: The option of a choice it is (``choices.Option``: a mode, CR 700.2a; one of a
    #: walker's loyalty abilities, CR 606.3), ``None`` for a part that happens
    #: whatever is chosen: a mark, which no number reads.
    option: Option | None = None
    #: The counters are X, X the power of the card itself ("amass Goblins X, where X
    #: is this creature's power").
    own_power: bool = False
    #: The body's flying class (:data:`FLIES`, else :data:`NEITHER`): a token's
    #: printed keywords.
    fly: str = NEITHER
    #: Whether the token is printed with a keyword that keeps it out longer (hexproof,
    #: indestructible: ``reads.PROTECTIVE_KEYWORDS``): a word, which no number reads.
    kept: bool = field(default=False, compare=False)
    #: How long an animated body is a creature: :data:`FOR_A_TURN` (until end of
    #: turn), :data:`FOR_A_ROUND` (until your next turn), ``""`` for good, or for as
    #: long as something holds.
    lasts: str = ""
    #: What an animated body asks you to hold to be made: ``"Artifact"`` where its
    #: target or bearer is an artifact of yours and no text of the card makes one.
    asks: str = ""
    #: The card itself, no creature till this ability makes it one for a turn (a land
    #: that fights, CR 613.1d): it taps as it attacks, so it makes no mana that turn.
    itself: bool = False
    #: Such a permanent that taps for no mana: its attack gives up none.
    idle: bool = False
    #: The power plus toughness of the creature token its attack makes (Den of the
    #: Bugbear), 0 for none.
    brings: int = 0
    #: The +1/+1 counters it puts on itself as it attacks (Raging Ravine), 0 for none:
    #: they stay on it, so its k-th attack is k of them larger (CR 122.1a).
    grows: int = 0
    #: The ability exiles a land card from your graveyard at each use (Hostile
    #: Desert): the k-th use asks k of them there.
    buried: bool = False
    #: An animation a land of yours entering sets off only with this many lands or
    #: more (0 for none).
    lands_gate: int = 0
    #: The effects of its unit that are this body's own (``answers``' names).
    body_effects: tuple[str, ...] = ()
    #: When and how often it is used: the use facts every family's links carry, in the
    #: boost family's record (``boosts._with_use_facts``, one shared walk), read by
    #: ``life_impact.uses`` by name.
    use: boosts.BoostLink | None = None
    #: The level of its Class the body's trigger asks (CR 717.2), 0 for none.
    class_level: int = 0
    #: A text of the card makes an artifact token, one of the artifacts its own
    #: condition asks for (``use.asks``).
    makes_artifact: bool = False
    #: What its whole line waits for, by own turn (``gates``).
    waits_for: tuple[gates.Gate, ...] = ()
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None


def _more_for_a_kind(unit: AbilityUnit, put: object) -> tuple[int, str]:
    """:attr:`MadeBodyLink.more`: the printed +1/+1 counters another placement on the
    body ``put`` lays them on, under no condition but what the spell that set the line
    off is."""
    for one in iter_typed_nodes(unit.node):
        node, asked = getattr(one, "effect", None), getattr(one, "condition", None)
        if (
            not isinstance(node, TypedMirrorNode)
            or tag_of(node) != "PutCounter"
            or node is put
            or getattr(node, "counter_type", None) != "P1P1"
            or tag_of(getattr(node, "target", None)) != "ParentTarget"
            or tag_of(asked) != "TargetMatchesFilter"
            or tag_of(getattr(asked, "subject", None)) != "EventSource"
            or not has_fixed_count(node, "count")
        ):
            continue
        kinds = filter_subtypes(getattr(asked, "filter", None))
        if len(kinds) == 1:
            return amount_factor(node, "count"), kinds[0]
    return 0, ""


def card_made_body_links(card: dict) -> tuple[MadeBodyLink, ...]:
    """Every body the card's text makes that is no token
    (:class:`MadeBodyLink`)."""
    front = str(card.get("name") or "").split(" // ")[0]
    turned = card.get("layout") in _TURNED_LAYOUTS
    x_spell = "{X}" in str(card.get("mana_cost") or "")
    return of_part(
        card,
        tuple(
            link
            for tree in trees_for(dict(card))
            for link in made_body_links(
                tree, back_face=turned and tree.name != front, x_spell=x_spell
            )
        ),
    )


def made_body_links(
    tree: ConceptTree, *, back_face: bool = False, x_spell: bool = False
) -> tuple[MadeBodyLink, ...]:
    """The made-body links of one face (:func:`card_made_body_links`): a spell whose
    mana cost holds {X} (``x_spell``) makes a counted number of bodies (phase drops
    "X times")."""
    out: list[MadeBodyLink] = []
    for index, unit in enumerate(tree.units):
        out += _counted_bodies(tree, index, unit, back_face=back_face)
        out += _animated_bodies(tree, index, unit, back_face=back_face)
        # an awaken's land is an earthbend's without its return
        bend = earthbend_effects(unit) or boosts.animated_land(unit)
        found = [
            node
            for _cnode, node in instructions(unit.effects)
            if tag_of(node) in FACE_DOWN_TAGS
            or (tag_of(node) == "Animate" and id(node) in bend)
        ]
        if not found:
            continue
        event = event_facts(tree, unit)
        chosen = [
            other
            for _c, other in instructions(unit.effects)
            if tag_of(other) == CHOOSES_PERMANENTS
        ]
        delivery = unit_delivery(unit, tree)
        for node in found:
            facts = _record_facts(tree, unit, node)
            counts, times = "", 1
            if tag_of(node) == "Animate":
                put = next(
                    (
                        other
                        for _c, other in instructions(unit.effects)
                        if tag_of(other) == "PutCounter" and id(other) in bend
                    ),
                    None,
                )
                kind, count = EARTHBEND, 1
                if put is not None and not has_fixed_count(put, "count"):
                    counts, times = _counted_by(put)
                counters = (
                    amount_factor(put, "count")
                    if put is not None and has_fixed_count(put, "count")
                    else None
                )
                base = sum(
                    int(getattr(getattr(node, side, None), "value", 0) or 0)
                    for side in ("power", "toughness")
                )
                more = _more_for_a_kind(unit, put)
            else:
                more = (0, "")
                kind, counters, base = FACE_DOWN, 0, 0
                # manifest dread manifests one card (CR 701.62a); phase writes
                # it with no count
                count = (
                    1
                    if tag_of(node) == "ManifestDread"
                    else amount_factor(node, "count")
                    if has_fixed_count(node, "count")
                    else None
                )
            whose = _face_down_whose(tree, unit, node) if kind == FACE_DOWN else YOURS
            by_x = x_spell and delivery == "spell"
            if by_x:
                count = None
                # "then put X +1/+1 counters on each of those creatures"
                counts = next(
                    (
                        number_by(other, "")[0]
                        for _c, other in instructions(unit.effects)
                        if tag_of(other) == "PutCounterAll"
                        and tag_of(getattr(other, "target", None)) == "TrackedSet"
                    ),
                    "",
                )
            use = _use(tree, index, unit, facts, back_face=back_face)
            found = _died_first(unit, node, use)
            # "unless they pay. If they do": one choice of theirs, no condition
            in_place = terms.paid_to_escape(terms.site(tree, node))
            out.append(
                MadeBodyLink(
                    card=tree.name,
                    unit=f"{tree.name}|{index}",
                    option=option_of(tree, unit, node=node),
                    counts=counts,
                    count_times=times,
                    more=more,
                    number_by=how_many.PAID_X if by_x else "",
                    kind=kind,
                    count=count,
                    counters=counters,
                    base=base,
                    delivery=delivery,
                    own_moment=bool(event.get("own_moment", False)),
                    graveyard=bool(event.get("graveyard", False)),
                    own_death=bool(event.get("own_death", False)),
                    back_face=back_face,
                    delayed=_later(unit, node),
                    other_player=whose == ELSEWHERE,
                    theirs=whose == THEIRS,
                    from_battlefield=kind == FACE_DOWN
                    and tag_of(getattr(node, "object_source", None)) == "TrackedSet"
                    and any(
                        not set(filter_named_zones(getattr(c, "filter", None)))
                        - {"Battlefield"}
                        for c in chosen
                    ),
                    conditional=bool(facts["conditional"]) and not (found or in_place),
                    in_place=in_place,
                    waits_for=found,
                    cast_elsewhere=bool(facts["cast_elsewhere"]),
                    opponent_decides=bool(facts["opponent_decides"]),
                    branch=tuple(facts["branch"]),
                    use=use,
                )
            )
    return tuple(out)


#: Whose a made body is: yours, an opponent's, or another player's nobody reads.
YOURS, THEIRS, ELSEWHERE = "yours", "theirs", "elsewhere"
_REMOVED_ONES = frozenset({"ParentTargetController", "ParentTargetOwner"})
#: :attr:`MadeBodyLink.number_by` of a token for EACH permanent the same use has just
#: aimed at ("destroy up to three ... For each of those permanents, its controller
#: creates a 3/3 ...").
AIMED_AT = "n:aimed at"
#: "Each player creates" (the token count reads your own of them).
_EACH_PLAYER = "All"
#: phase's count of what an earlier instruction moved ("returned ... this way").
_MOVED = "FilteredTrackedSetSize"
#: The key of your creatures, as ``token_counts.levels`` asks the board for them.
_YOUR_CREATURES = "creatures"


def _face_down_whose(tree: ConceptTree, unit: AbilityUnit, node: object) -> str:
    """Whose a face-down card is."""
    if opponents_carry_out(tree, unit, node):
        return THEIRS
    target = tag_of(getattr(node, "target", None))
    if target in (None, "Controller") or getattr(node, "enters_under", None) == "You":
        return YOURS
    return THEIRS if target in _REMOVED_ONES else ELSEWHERE


def _token_whose(tree: ConceptTree, unit: AbilityUnit, node: object) -> str:
    """Whose a creature token the count does not read is: a target player's is yours
    (you name yourself); a removed permanent's controller is an opponent (you aim at
    theirs); "its controller" of anything else that happens is nobody's side."""
    if opponents_carry_out(tree, unit, node) or scope_of(unit, node) == _EACH_PLAYER:
        return THEIRS
    side = token_creator_side(unit, node)
    removed = tag_of(getattr(node, "owner", None)) in _REMOVED_ONES
    if side == "chosen" or (side == "you" and not removed):
        return YOURS
    return THEIRS if side == "opponents" or (side == "any" and removed) else ELSEWHERE


def _keyword_whose(tree: ConceptTree, unit: AbilityUnit, node: object) -> str:
    """Whose Army or Incubator it is."""
    if opponents_carry_out(tree, unit, node):
        return THEIRS
    player = tag_of(getattr(node, "player", None))
    if player in _REMOVED_ONES:
        return THEIRS  # the killed creature's controller: you aim at theirs
    return YOURS if player in (None, "Controller") else ELSEWHERE


def _for_each_of_those(repeat: object, before: Sequence[object]) -> bool:
    """Whether an instruction is done for each of the permanents the one just before it
    was aimed at and removed (phase's ``TrackedSetSize``)."""
    last = before[-1] if before else None
    return tag_of(getattr(repeat, "qty", None)) == "TrackedSetSize" and (
        tag_of(last) == "Destroy"
        or (
            tag_of(last) == "ChangeZone"
            and getattr(last, "origin", "") == "Battlefield"
        )
    )


def _sum_of_values(amount: object) -> bool:
    """Whether a token's size is the mana value of the card this one exiled."""
    qty = getattr(getattr(amount, "value", None), "qty", None)
    return (
        tag_of(qty) == "PropertyAggregate"
        and getattr(qty, "property", "") == "ManaValue"
        and any(tag_of(n) == "ExiledBySource" for n in iter_typed_nodes(qty))
    )


def _turns_it(tree: ConceptTree, unit: AbilityUnit, node: object) -> bool:
    """Whether the instructions after an incubate, in its own mode, transform the
    Incubator (one of yours for the one it makes, or all of them)."""
    option = option_of(tree, unit, node=node)
    after = False
    for _cnode, other in instructions(unit.effects):
        if other is node:
            after = True
        elif (
            after
            and tag_of(other) in ("Transform", "TransformAll")
            and option_of(tree, unit, node=other) == option
            and "Incubator" in filter_subtypes(getattr(other, "target", None))
        ):
            return True
    return False


def _later(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether a delayed trigger makes the body on another turn than the use. "When it
    dies this turn, manifest dread" is the use's own turn, under a condition the terms
    hold (``terms.DIES_LATER``)."""
    return effect_is_delayed(unit.node, node) and not waits_on_the_named_death(
        unit.node, node
    )


def _died_first(
    unit: AbilityUnit, node: object, use: boosts.BoostLink
) -> tuple[gates.Gate, ...]:
    """That a creature died this turn, where the line waits for it (``gates.died``)."""
    asked = _gate_asks(unit, node)
    if asked is None or asked[0] not in gates.DIED:
        return ()
    return (gates.Gate(asked[0], asked[1], when=gates.moment(use)),)


def _use(
    tree: ConceptTree,
    index: int,
    unit: AbilityUnit,
    facts: Mapping[str, Any],
    *,
    back_face: bool,
) -> boosts.BoostLink:
    """The unit's use facts (:attr:`MadeBodyLink.use`), as the tap and lock links'
    base record takes them."""
    way = _unit_way(tree, unit)
    link = boosts.BoostLink(
        card=tree.name,
        rule="",
        verb="",
        delivery=way.delivery,
        repeatable=way.repeatable,
        mana_in=ability_mana(getattr(unit.node, "cost", None)) or 0,
        unit=f"{tree.name}|{index}",
        ability=ability_key(tree, index, unit),
        conditional=bool(facts["conditional"]),
        back_face=back_face,
    )
    # one shared walk, as the tap and lock links take it
    (used,) = boosts._with_use_facts(tree, unit, [link])  # noqa: SLF001
    event = (
        boosts._event_facts(tree, unit)  # noqa: SLF001
        if unit.origin == "trigger"
        else {}
    )
    return replace(used, back_face=back_face, **event)


def unit_use(
    tree: ConceptTree, index: int, unit: AbilityUnit, node: TypedMirrorNode
) -> boosts.BoostLink:
    """The use facts of the instruction ``node`` of a front face's unit, for a body's
    own reading (``animated``'s Vehicle woken another way)."""
    return _use(tree, index, unit, _record_facts(tree, unit, node), back_face=False)


def _is_x(amount: object) -> bool:
    """Whether an amount is the ``{X}`` a cost asks (CR 107.3)."""
    if tag_of(amount) == "Quantity":
        amount = getattr(amount, "value", None)
    qty = getattr(amount, "qty", amount)
    return tag_of(qty) == "CostXPaid" or (
        tag_of(qty) == "Variable" and getattr(qty, "name", "") == "X"
    )


def _counters_by(
    node: object, field: str = "count", before: Sequence[object] = ()
) -> tuple[str, int]:
    """(what an amass's, incubate's or endure's counted N counts, how many times each):
    an ``{X}`` paid, the mana value of the spell its trigger names, "that many" of an
    event (one, a floor), what the instructions ``before`` it have just done
    (``how_many.just_done``), or what :func:`number_by` names."""
    amount = getattr(node, field, None)
    qty = getattr(amount, "qty", None)
    if _is_x(amount):
        return how_many.PAID_X, 1
    if tag_of(qty) == "EventContextAmount":
        return how_many.SOME, 1
    if (
        tag_of(qty) == "ObjectManaValue"
        and tag_of(getattr(qty, "scope", None)) == "EventSource"
    ):
        return how_many.VALUE + how_many.SPELL, 1
    if done := how_many.just_done(qty, before):
        return done, 1
    if (
        tag_of(qty) == "CountersOn"
        and tag_of(getattr(qty, "scope", None)) == "Source"
        and getattr(qty, "counter_type", None) in (None, MISSING)
    ):
        # "the number of counters on this creature": its +1/+1 counters and any other
        return having.OWN_COUNTERS, 1
    return _counted_by(node, field)


def _watches_itself(unit: AbilityUnit) -> bool:
    """Whether a trigger's watched object is the card itself or another."""
    watched = getattr(unit.node, "valid_card", None)
    return tag_of(watched) == "Or" and any(
        tag_of(arm) == "SelfRef" for arm in list_field(watched, "filters")
    )


def _own_power(node: object) -> bool:
    """Whether an amass's or incubate's count is the power of the card itself."""
    qty = getattr(getattr(node, "count", None), "qty", None)
    return tag_of(qty) == "Power" and tag_of(getattr(qty, "scope", None)) == "Source"


def _printed(node: object, side: str) -> int | None:
    """A token's printed power or toughness, ``None`` where it is no fixed number."""
    amount = getattr(node, side, None)
    value = getattr(amount, "value", None)
    return value if tag_of(amount) == "Fixed" and isinstance(value, int) else None


def _fixed_repeat(repeat: object) -> int | None:
    """A ``repeat_for``'s fixed number, ``None`` where it is counted."""
    value = getattr(repeat, "value", None)
    return value if tag_of(repeat) == "Fixed" and isinstance(value, int) else None


def _counted_by(put: object, field: str = "count") -> tuple[str, int]:
    """(what an instruction's counted ``field`` counts, how many times each):
    ``boosts._count_key``, ``""`` where nothing names it."""
    key, times = boosts._count_key(getattr(put, field, None))  # noqa: SLF001
    return (key, times) if key else ("", 1)


def _set_size(static: object) -> int | None:
    """The power plus toughness a static sets on what it makes a creature, ``None``
    where it makes none or sets no fixed one."""
    if not adds_creature_type(static):
        return None
    mods = list_field(static, "modifications")
    sides = {tag_of(mod): getattr(mod, "value", None) for mod in mods}
    power, toughness = sides.get("SetPower"), sides.get("SetToughness")
    if not isinstance(power, int) or not isinstance(toughness, int):
        return None
    return power + toughness


def _lasts(duration: object) -> str:
    """How long an effect of that ``duration`` lasts (:attr:`MadeBodyLink.lasts`)."""
    if duration == "UntilEndOfTurn":
        return FOR_A_TURN
    held = str(getattr(duration, "key", None) or tag_of(duration) or duration)
    return "" if held in ("Permanent", "ForAsLongAs") else FOR_A_ROUND


def _yours_and_no_creature(target: object) -> bool:
    """Whether an animated permanent is another one, yours, and no creature yet: a
    noncreature artifact, an artifact token, a land."""
    return getattr(target, "controller", None) == "You" and _no_creature(target)


def _no_creature(target: object) -> bool:
    """Whether a target is of kinds that name no creature."""
    kinds = list_field(target, "type_filters")
    return tag_of(target) == "Typed" and bool(kinds) and "Creature" not in kinds


def _makes_artifacts(tree: ConceptTree) -> bool:
    """Whether a text of the card creates an artifact token of its own."""
    return any(
        tag_of(node) == "Investigate"
        or (tag_of(node) == "Token" and "Artifact" in list_field(node, "types"))
        for unit in tree.units
        for _cnode, node in instructions(unit.effects)
    )


def _until_the_next_end_step(unit: AbilityUnit) -> bool:
    """Whether the unit has what it made sacrificed by a delayed trigger."""
    return any(
        tag_of(node) == "CreateDelayedTrigger"
        and any(tag_of(inner) == "Sacrifice" for inner in iter_typed_nodes(node))
        for node in iter_typed_nodes(unit.node)
    )


def _lands_gate(unit: AbilityUnit) -> int:
    """The lands a trigger on a land entering asks you to control, 0 for none."""
    condition = getattr(unit.node, "condition", None)
    if (
        tag_of(condition) != "QuantityComparison"
        or getattr(condition, "comparator", None) != "GE"
    ):
        return 0
    qty = getattr(getattr(condition, "lhs", None), "qty", None)
    counted = getattr(qty, "filter", None)
    if (
        tag_of(qty) != "ObjectCount"
        or list_field(counted, "type_filters") != ["Land"]
        or getattr(counted, "controller", None) != "You"
    ):
        return 0
    return int(getattr(getattr(condition, "rhs", None), "value", 0))


def _lands_fly(tree: ConceptTree) -> bool:
    """Whether a static of the card's own gives your land creatures flying."""
    return any(
        unit.origin == "static"
        and set(list_field(getattr(unit.node, "affected", None), "type_filters"))
        == {"Creature", "Land"}
        and any(
            tag_of(mod) == "AddKeyword"
            and str(getattr(mod, "keyword", "")).lower() == "flying"
            for mod in list_field(unit.node, "modifications")
        )
        for unit in tree.units
    )


def made_into(
    tree: ConceptTree, unit: AbilityUnit
) -> tuple[list[tuple[TypedMirrorNode, object, str, object]], list]:
    """The lines of ``unit`` that turn a permanent of yours into something else, a
    creature among them: ``(instruction, static, how long it lasts, what it is laid
    on)`` each; and those of them that turn the card itself."""
    found: list[tuple[TypedMirrorNode, object, str, object]] = []
    if unit.origin == "static":
        on = getattr(unit.node, "affected", None)
        if (
            any(tag_of(p) == "EnchantedBy" for p in list_field(on, "properties"))
            and "Creature" not in list_field(on, "type_filters")
            and getattr(unit.node, "condition", None) is None
        ):
            found.append((unit.node, unit.node, "", on))
    else:
        for _cnode, node in instructions(unit.effects):
            if tag_of(node) == "GenericEffect" and _yours_and_no_creature(
                getattr(node, "target", None)
            ):
                lasts = _lasts(getattr(node, "duration", None))
                if _until_the_next_end_step(unit):
                    lasts = FOR_A_TURN
                found += [
                    (node, static, lasts, getattr(node, "target", None))
                    for static in list_field(node, "static_abilities")
                ]
        found += _with_counters_put(unit)
    either = counters_or_body(unit)
    if either is not None:
        # the artifact half of "target artifact or creature": the counters of the same
        # line are its size, and one artifact is made a creature once
        _laid, node, _size = either
        found += [
            (node, static, "", None) for static in list_field(node, "static_abilities")
        ]
    itself = _animates_itself(tree, unit)
    found += [(node, static, FOR_A_TURN, None) for node, static in itself]
    return found, itself


def _animated_bodies(
    tree: ConceptTree, index: int, unit: AbilityUnit, *, back_face: bool
) -> list[MadeBodyLink]:
    """The permanents of yours the unit makes creatures of a printed size
    (:data:`ANIMATED`): a land, an artifact, by an effect ("target land you control
    becomes a 3/3"), or the artifact an Aura of yours is on while it stays there."""
    found, itself = made_into(tree, unit)
    either = counters_or_body(unit)
    out: list[MadeBodyLink] = []
    for node, static, lasts, target in found:
        mods = list_field(static, "modifications")
        size = _set_size(static)
        by_x = size is None and bool(itself) and _sized_by_x(mods)
        by_count = "" if size is not None or by_x else _sized_by_a_count(mods)
        if size is None and not (by_x or by_count):
            continue
        event = event_facts(tree, unit)
        facts = _record_facts(tree, unit, node)
        words = {
            str(getattr(mod, "keyword", "")).lower()
            for mod in mods
            if tag_of(mod) == "AddKeyword"
        }
        # an Aura's bearer is a creature from the Aura's own cast
        attached = unit.origin == "static"
        level = _class_level(unit)
        kinds = list_field(target, "type_filters")
        own = event.get("own_moment", False)
        enters = not attached and unit_delivery(unit, tree) == "triggered:enters"
        fly = next((f for f in FLIES if f in words), NEITHER)
        if fly == NEITHER and "Land" in kinds and _lands_fly(tree):
            fly = FLIES[0]
        gate = _lands_gate(unit) if enters and not own else 0
        brings = _token_it_brings(mods) if itself else 0
        grows = _counters_as_it_attacks(mods) if itself else 0
        out.append(
            MadeBodyLink(
                card=tree.name,
                unit=f"{tree.name}|{index}",
                option=option_of(tree, unit, node=node),
                kind=ANIMATED,
                count=1,
                counters=_put_on(unit, node),
                base=(size or 0) + (either[2] if either is not None else 0),
                counts=how_many.PAID_X if by_x else by_count,
                delivery="spell" if attached else unit_delivery(unit, tree),
                own_moment=bool(event.get("own_moment", False)),
                graveyard=bool(event.get("graveyard", False)),
                own_death=bool(event.get("own_death", False)),
                back_face=back_face,
                delayed=not attached and _later(unit, node),
                fly=fly,
                asks="Artifact"
                if "Artifact" in kinds and not _makes_artifacts(tree)
                else "",
                lands_gate=gate,
                # the gate's lands are counted by the uses, never charged twice
                conditional=bool(facts["conditional"]) and not gate and not level,
                cast_elsewhere=bool(facts["cast_elsewhere"]),
                opponent_decides=bool(facts["opponent_decides"]),
                branch=tuple(facts["branch"]),
                lasts=lasts,
                itself=bool(itself),
                idle=bool(itself) and not _taps_for_mana(tree),
                brings=brings,
                grows=grows,
                buried=bool(itself) and _asks_a_buried_land(unit),
                body_effects=()
                if attached
                else (
                    *(f"GenericEffect/{boosts.change_name(mod)}" for mod in mods),
                    *(("Token",) if brings else ()),
                    *(("PutCounter/size",) if grows or _put_on(unit, node) else ()),
                ),
                class_level=level,
                makes_artifact=_makes_artifacts(tree),
                use=_at_its_level(
                    replace(
                        (_use if either is None else _once)(
                            tree, index, unit, facts, back_face=back_face
                        ),
                        asks=boosts._unit_asks(unit, node),  # noqa: SLF001
                    ),
                    level,
                ),
            )
        )
    return out


def _once(
    tree: ConceptTree,
    index: int,
    unit: AbilityUnit,
    facts: dict[str, Any],
    *,
    back_face: bool,
) -> boosts.BoostLink:
    """The use of a line whose body is made once, however often the line goes off."""
    use = _use(tree, index, unit, facts, back_face=back_face)
    return replace(use, repeatable=False)


def _counters_first(unit: AbilityUnit, node: object) -> TypedMirrorNode | None:
    """The instruction that put +1/+1 counters on the noncreature permanent of yours
    that ``node`` makes a creature ("put four +1/+1 counters on target noncreature
    artifact. It becomes a 0/0 Bird creature"): ``None`` where none did."""
    laid = [getattr(node, "target", None)]
    if laid[0] in (None, MISSING):
        # no aim of its own: its changes say whom they are for ("That land becomes")
        statics = list_field(node, "static_abilities")
        laid = [getattr(static, "affected", None) for static in statics]
    if {tag_of(on) for on in laid} != {"ParentTarget"}:
        return None
    before = None
    for _cnode, other in instructions(unit.effects):
        if other is node:
            return before
        if tag_of(other) == "PutCounter":
            on = getattr(other, "target", None)
            before = (
                other
                if getattr(other, "counter_type", None) == "P1P1"
                and has_fixed_count(other, "count")
                # whoever's it may be, the counters go on yours
                and getattr(on, "controller", None) in ("You", None)
                and _no_creature(on)
                else None
            )
    return None


def _aim(node: object) -> object:
    return getattr(node, "target", None)


def _put_on(unit: AbilityUnit, node: object) -> int:
    """The counters of :func:`_counters_first`, 0 where there are none."""
    put = _counters_first(unit, node)
    return (amount_factor(put, "count") or 0) if put is not None else 0


def _with_counters_put(
    unit: AbilityUnit,
) -> list[tuple[TypedMirrorNode, object, str, object]]:
    """(instruction, static, how long, target) of each permanent of yours that gets
    its counters first and is made a creature by the next instruction."""
    return [
        (node, static, _lasts(getattr(node, "duration", None)), _aim(put))
        for _cnode, node in instructions(unit.effects)
        if tag_of(node) == "GenericEffect"
        and (put := _counters_first(unit, node)) is not None
        for static in list_field(node, "static_abilities")
    ]


def _at_its_level(use: boosts.BoostLink, level: int) -> boosts.BoostLink:
    """A Class's use facts without its level's condition: the level is a turn and a
    price of its own (read as an arrival's), no condition beside it."""
    if not level:
        return use
    return replace(
        use,
        conditional=False,
        gates=tuple(g for g in use.gates if g != "condition"),
        unpriced=tuple(w for w in use.unpriced if w != "a condition"),
    )


def _class_level(unit: AbilityUnit) -> int:
    """The level of its Class a trigger asks (CR 717.2), 0 where it asks none."""
    held = getattr(unit.node, "condition", None)
    if tag_of(held) != "ClassLevelGE":
        return 0
    return int(getattr(held, "level", None) or 0)


def _sized_by_a_count(mods: Sequence[object]) -> str:
    """What the power and the toughness of a creature made for good each count, as one
    of its own abilities says it ("becomes a creature with 'This creature's power and
    toughness are each equal to the number of lands you control'": Druid Class), as the
    turn it is made has them (LOW: they grow); ``""`` for any other."""
    if not any(getattr(mod, "core_type", None) == "Creature" for mod in mods):
        return ""
    keys = {
        tag_of(set_): _counted_by(set_, "value")
        for mod in mods
        if tag_of(mod) == "GrantStaticAbility"
        for set_ in list_field(getattr(mod, "definition", None), "modifications")
    }
    power, toughness = (keys.get(f"SetDynamic{s}", ("", 0)) for s in _SIDES)
    return power[0] if power == toughness and power[1] == 1 else ""


#: The two numbers of a size, as phase's changes name them.
_SIDES = ("Power", "Toughness")


def _sized_by_x(mods: Sequence[object]) -> bool:
    """Whether the changes set both base power and toughness to the X paid for them
    ("becomes an X/X Hydra creature")."""
    by = {
        tag_of(mod)
        for mod in mods
        if tag_of(getattr(getattr(mod, "value", None), "qty", None)) == "CostXPaid"
    }
    return by == {"SetPowerDynamic", "SetToughnessDynamic"}


def _taps_for_mana(tree: ConceptTree) -> bool:
    """A land, or an artifact with a mana ability that leaves it where it is."""
    return "Land" in tree.card_types or any(
        any(tag_of(c.node) == "Mana" for c in unit.effects)
        and not any(
            tag_of(leaf) == "Sacrifice"
            for leaf in iter_cost_leaves(getattr(unit.node, "cost", None))
        )
        for unit in tree.units
        if unit.origin == "ability"
    )


def _animates_itself(
    tree: ConceptTree, unit: AbilityUnit
) -> list[tuple[TypedMirrorNode, object]]:
    """The statics by which a land's or an artifact's own activated ability makes that
    permanent a creature until end of turn ("{3}{R}: Until end of turn, this land
    becomes a 3/2"), or a planeswalker's own ("[+1]: Until end of turn, Gideon becomes a
    5/5"), each with its effect. A creature already has its own body, and a Vehicle its
    crew's (``animated.WOKEN``)."""
    if "Creature" in tree.card_types or "Vehicle" in tree.card_subtypes:
        return []
    if not {"Land", "Artifact", "Planeswalker"} & set(tree.card_types):
        return []
    if unit.origin != "ability":
        return []
    return [
        (node, static)
        for _cnode, node in instructions(unit.effects)
        if tag_of(node) == "GenericEffect"
        and _lasts(getattr(node, "duration", None)) == FOR_A_TURN
        for static in list_field(node, "static_abilities")
        if tag_of(getattr(static, "affected", None)) == "SelfRef"
    ]


def _type_filters(node: object) -> Sequence[str]:
    return getattr(getattr(node, "filter", None), "type_filters", None) or ()


def _asks_a_buried_land(unit: AbilityUnit) -> bool:
    """Whether ``unit``'s cost exiles a land card from your graveyard."""
    return any(
        tag_of(node) == "Exile"
        and getattr(node, "zone", None) == "Graveyard"
        and "Land" in _type_filters(node)
        for node in iter_typed_nodes(getattr(unit.node, "cost", None))
    )


def _counters_as_it_attacks(mods: Sequence[object]) -> int:
    """The +1/+1 counters a trigger handed to it puts on it whenever it attacks."""
    given = (getattr(m, "trigger", None) for m in mods if tag_of(m) == "GrantTrigger")
    return sum(
        fixed_count(getattr(node, "count", None)) or 0
        for trigger in given
        if getattr(trigger, "mode", None) == "Attacks"
        for node in iter_typed_nodes(trigger)
        if tag_of(node) == "PutCounter"
        and getattr(node, "counter_type", None) == "P1P1"
        and tag_of(getattr(node, "target", None)) == "SelfRef"
    )


def _token_it_brings(mods: Sequence[object]) -> int:
    """The power plus toughness of the one creature token the animated body's own attack
    makes, 0 where it makes none of a printed size."""
    for mod in mods:
        trigger = getattr(mod, "trigger", None)
        if getattr(trigger, "mode", None) != "Attacks":
            continue
        made = getattr(getattr(trigger, "execute", None), "effect", None)
        sides = [
            getattr(getattr(made, side, None), "value", None)
            for side in ("power", "toughness", "count")
        ]
        if tag_of(made) == "Token" and all(isinstance(n, int) for n in sides):
            power, toughness, count = cast("list[int]", sides)
            return power + toughness if count == 1 else 0
    return 0


def _counted_bodies(
    tree: ConceptTree, index: int, unit: AbilityUnit, *, back_face: bool
) -> list[MadeBodyLink]:
    """The unit's amasses, incubates, endures and creature tokens a player other than
    "you" creates (:data:`AMASS`, :data:`INCUBATE`, :data:`ENDURE`,
    :data:`PLAYER_TOKEN`). A token the token
    count reads (``makes_creature_tokens``: yours) is never read here: one body, one
    family."""
    out: list[MadeBodyLink] = []
    event: Mapping[str, Any] = {}
    nodes = [node for _cnode, node in instructions(unit.effects)]
    for at, node in enumerate(nodes):
        tag = tag_of(node) or ""
        token = (
            tag == "Token"
            and "Creature" in list_field(node, "types")
            and (
                not makes_creature_tokens(tree, unit, node)
                or scope_of(unit, node) == _EACH_PLAYER
            )
        )
        if tag not in COUNTED_BODY_TAGS and not token:
            continue
        event = event or event_facts(tree, unit)
        facts = _record_facts(tree, unit, node)
        field = _N_FIELD.get(tag, "count")
        fixed = amount_factor(node, field) if has_fixed_count(node, field) else None
        size = (_printed(node, "power"), _printed(node, "toughness")) if token else ()
        words = {str(k).lower() for k in list_field(node, "keywords")} if token else ()
        # "Incubate 2 twice" is two bodies; "3 X times" a counted number
        repeat = effect_wrapper_field(unit.node, node, "repeat_for")
        incubators = 1 if repeat is None or tag != "Incubate" else _fixed_repeat(repeat)
        counted = not token and fixed is None
        counts, times = _counters_by(node, field, nodes[:at]) if counted else ("", 1)
        use = _use(tree, index, unit, facts, back_face=back_face)
        found = _died_first(unit, node, use)
        # "unless they pay. If they do": one choice of theirs, no condition
        in_place = terms.paid_to_escape(terms.site(tree, node))
        named = getattr(node, "count", None) if token else getattr(repeat, "qty", None)
        whose = (_token_whose if token else _keyword_whose)(tree, unit, node)
        base = None if None in size else sum(cast("tuple[int, ...]", size))
        if token and base is None and _sum_of_values(getattr(node, "power", None)):
            # an X/X of the exiled card's mana value: a spell's mean one
            base, counts = 0, how_many.VALUE + how_many.SPELL
        maker = tag_of(getattr(node, "owner" if token else "player", None))
        aimed = option_of(tree, unit, node=node, body=True)
        either = maker in _REMOVED_ONES and aimed is None
        link = MadeBodyLink(
            card=tree.name,
            unit=f"{tree.name}|{index}",
            option=aimed,
            counts=counts,
            count_times=times,
            number_by=how_many.PAID_X
            if _is_x(named)
            else AIMED_AT
            if token and whose == THEIRS and _for_each_of_those(repeat, nodes[:at])
            else "",
            itself_too=_watches_itself(unit)
            and (use.delivery == ENTERS or bool(use.watched and use.rate_event)),
            kind=PLAYER_TOKEN if token else COUNTED_BODY_TAGS[tag],
            count=fixed if token else incubators,
            counters=None if token and counts else 0 if token else fixed,
            base=base,
            delivery=unit_delivery(unit, tree),
            own_moment=bool(event.get("own_moment", False)),
            graveyard=bool(event.get("graveyard", False)),
            own_death=bool(event.get("own_death", False)),
            back_face=back_face,
            delayed=_later(unit, node),
            other_player=whose == ELSEWHERE,
            theirs=whose == THEIRS,
            each=scope_of(unit, node) in ("Opponent", _EACH_PLAYER),
            turned=tag == "Incubate" and _turns_it(tree, unit, node),
            own_power=not token and _own_power(node),
            fly=next((f for f in FLIES if f in words), NEITHER),
            kept=bool(PROTECTIVE_KEYWORDS.intersection(words)),
            conditional=bool(facts["conditional"]) and not (found or in_place),
            in_place=in_place,
            waits_for=found,
            cast_elsewhere=bool(facts["cast_elsewhere"]),
            opponent_decides=bool(facts["opponent_decides"]),
            branch=tuple(facts["branch"]),
            use=use,
        )
        # "its controller amasses": theirs where theirs is aimed at, else yours
        out += [
            replace(link, option=one, theirs=not aimed_at_yours(one))
            for one in (whose_target(tree, index) if either else ())
        ] or [link]
    return out
