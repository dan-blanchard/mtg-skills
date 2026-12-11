"""Creature tokens a card makes: the bodies a death or sacrifice needs.

A first read of the "makes a creature" side of the object links (ADR-0070):
each token effect of a card that makes creature tokens for its controller,
with how many and how it is delivered, and what the instruction that makes
the tokens is subject to: the terms record's facts at its key (``links.terms``'
views, through ``links.legacy``'s :data:`~links.legacy.BODY`, which turns each
the token count does not read yet back to none). Facts, never a verdict.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import legacy, terms
from mtg_utils._analysis.links.deaths import (
    EXERTED,
    TOKEN_MAKERS,
    AbilityCost,
    ability_cost,
    ability_mana,
    ability_use_kind,
    arms_read,
    event_facts,
    goes_once_with_its_card,
    instructions,
    makes_creature_tokens,
    unit_delivery,
    unit_use_facts,
    untapped_by,
    waits_for_its_carrier,
    x_needed_of,
)
from mtg_utils._analysis.links.supplies import add_spends, fewer_uses
from mtg_utils._card_ir.crosswalk.reads import (
    amount_factor,
    has_fixed_count,
    triggers_once_an_object,
    unit_repeats,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.outcomes import Branch, GroupKey
    from mtg_utils._analysis.links.supplies import Uses
    from mtg_utils._card_ir.crosswalk import AbilityUnit, ConceptTree
    from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode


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
    rate_event: str = ""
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
    #: Whether a step trigger of every player's turn (or each opponent's) is
    #: HELD at once a round in the token count (``impact.bodies``), where it
    #: would read more than its text can make on the board's turns
    #: (:func:`_held_once_a_round`): a condition that asks about your own
    #: board, which the tokens it makes change ("if you control no Snakes" —
    #: Ophiomancer), or a wait on giving up something of yours as it resolves
    #: ("you may pay 4 life. If you do" — Elenda and Azor; "you may exile
    #: target creature card from your graveyard. If you do" — Séance). The
    #: owner's G46 is built for every other such trigger.
    once_a_round: bool = False
    #: A Saga chapter's number (CR 714.2b; ``deaths.event_facts``, as
    #: ``DeathLink.chapter``), 0 for any other link: chapter N goes off N - 1
    #: of your turns after the Saga enters (CR 714.3c), in the games that
    #: reach that turn (``impact.at_chapter``, the removal and card-draw
    #: numbers' read). ``read_ahead``: the Saga has read ahead, so its
    #: controller may have it enter at a later chapter (CR 714.3b, 702.155a),
    #: which ``impact.at_chapter`` does not read: the token count keeps such
    #: a chapter at the Saga's arrival (held, as the backlog's question).
    chapter: int = 0
    read_ahead: bool = False
    #: Never set: ``bodies`` reads no trigger on the card's own leaving apart,
    #: and such a token maker counts at the cast (``impact.on_its_leaving``
    #: reads the field every link family carries).
    own_death: bool = False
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
    #: The one word the token count marks a link with, "a condition", where a
    #: condition or another player's decision gates the link, or it is an
    #: Equipment's trigger on its carrier (G51, G73)
    #: (:func:`_count_once_words`): the link reads the condition value, and a
    #: repeating one the value times its repeating reading at the stated rate
    #: (``impact.body_worth``). For the token count it holds no use to once:
    #: the owner's ruling of 2026-12-09, "Condition value, no one-use cap",
    #: departs for tokens from the count-once ceiling the other numbers keep
    #: on the same word. Their words beyond a condition (an event the board
    #: has no rate for, the card's own limits, a delivery with no rate) are
    #: not read: the owner's ruling of 2026-12-08.
    unpriced: tuple[str, ...] = ()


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
        "once_a_round": _held_once_a_round(found),
    }


def _held_once_a_round(found: terms.Site) -> bool:
    """Whether the token instruction at ``found`` is held at once a round
    where its step comes round on every player's turn
    (:attr:`BodyLink.once_a_round`): the record's open condition asks about
    your own board (``Condition.asks`` ``your_board``: "if you control no
    Snakes" — Ophiomancer; "if that player controls more creatures than you"
    — Keeper of the Accord), which the creature tokens it makes change, so
    the reading on every turn counts tokens its own last token keeps from
    coming; or it waits on giving up something of yours as it resolves
    (``After.what``): one no input measures (a creature card exiled from your
    graveyard — Séance) would have to come every turn, and a measured supply
    (4 life — Elenda and Azor) caps one turn's uses before the shared count
    multiplies them by the turns of the round (``impact.paced``, then
    ``impact.step_turns``, the removal number's order), so its cap would not
    hold. Held for the coordinator (ADR-0070's amendment "the token count,
    slice 6")."""
    record = found.record
    board = any(
        c.asks == "your_board" and c.settled == "open" for c in record.conditions
    )
    after = record.after
    return board or (after is not None and bool(after.what))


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
    return tuple(link for tree in trees_for(dict(card)) for link in body_links(tree))


def body_links(tree: ConceptTree) -> tuple[BodyLink, ...]:
    """The body links of one face (:func:`card_body_links`), built afresh."""
    out: list[BodyLink] = []
    for unit in tree.units:
        delivery = unit_delivery(unit, tree)
        paid = ability_cost(tree, unit) if delivery == "activated" else AbilityCost()
        event = event_facts(tree, unit)
        # a trigger on an event of the card's own that the rules let happen
        # to one object once (its cast, its turning face up, its own door
        # unlocked, its cycling, its discard, its haunted creature dying)
        # goes off once a copy, as its enters trigger does
        repeats = unit_repeats(
            unit, tree, attacks_again=True
        ) and not triggers_once_an_object(unit)
        use: dict[str, Any] | None = None
        for _cnode, node in instructions(unit.effects):
            if not makes_creature_tokens(tree, unit, node):
                continue
            if use is None:
                use = unit_use_facts(tree, unit)
            facts = _record_facts(tree, unit, node)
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
            # held only where its step comes round on more than one turn of
            # the round
            facts["once_a_round"] = facts["once_a_round"] and event.get("turns") in (
                "each",
                "opponents",
            )
            out.append(
                BodyLink(
                    card=tree.name,
                    count=(
                        amount_factor(node, "count")
                        if has_fixed_count(node, "count")
                        else None
                    ),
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
                    rate_event=str(event.get("rate_event", "")),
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
                    chapter=int(cast("int", event.get("chapter", 0))),
                    read_ahead="ReadAhead" in tree.card_keywords,
                    **facts,
                )
            )
    return tuple(out)
