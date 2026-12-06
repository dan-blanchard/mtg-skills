"""Creature tokens a card makes: the bodies a death or sacrifice needs.

A first read of the "makes a creature" side of the object links (ADR-0070):
each token effect of a card that makes creature tokens for its controller,
with how many and how it is delivered. Facts, never a verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links.deaths import (
    EXERTED,
    AbilityCost,
    ability_cost,
    ability_mana,
    ability_use_kind,
    event_facts,
    instructions,
    makes_creature_tokens,
    unit_delivery,
    untapped_by,
)
from mtg_utils._card_ir.crosswalk.reads import (
    amount_factor,
    has_fixed_count,
    unit_repeats,
)
from mtg_utils._card_ir.trees import trees_for


@dataclass(frozen=True)
class BodyLink:
    """One way a card's text makes creature tokens for its controller."""

    card: str
    #: How many tokens one use makes; ``None`` where it is X or counted.
    count: int | None
    #: spell | activated | triggered:<event> | on_resolution | …, as a death
    #: link's delivery.
    delivery: str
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
    #: Never set: ``bodies`` reads no trigger on the card's own leaving apart,
    #: and such a token maker counts at the cast (``impact.on_its_leaving``
    #: reads the field every link family carries).
    own_death: bool = False


@card_read("body_links")
def card_body_links(card: dict) -> tuple[BodyLink, ...]:
    """Every token effect of the card that surely makes creature tokens you
    control (``deaths.makes_creature_tokens``: a ``Token`` with ``Creature``
    among its types, or a token copy that is a creature whatever it copies),
    with no other owner."""
    out: list[BodyLink] = []
    for tree in trees_for(dict(card)):
        for unit in tree.units:
            delivery = unit_delivery(unit, tree)
            paid = (
                ability_cost(tree, unit) if delivery == "activated" else AbilityCost()
            )
            event = event_facts(tree, unit)
            for _cnode, node in instructions(unit.effects):
                if not makes_creature_tokens(tree, unit, node):
                    continue
                out.append(
                    BodyLink(
                        card=tree.name,
                        count=(
                            amount_factor(node, "count")
                            if has_fixed_count(node, "count")
                            else None
                        ),
                        delivery=delivery,
                        repeatable=unit_repeats(unit, tree, attacks_again=True),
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
                    )
                )
    return tuple(out)
