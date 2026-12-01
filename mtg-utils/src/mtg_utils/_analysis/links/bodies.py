"""Creature tokens a card makes: the bodies a death or sacrifice needs.

A first read of the "makes a creature" side of the object links (ADR-0070):
each token effect of a card that makes creature tokens for its controller,
with how many and how it is delivered. Facts, never a verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links.deaths import (
    AbilityCost,
    ability_cost,
    ability_mana,
    event_facts,
    instructions,
    unit_delivery,
)
from mtg_utils._card_ir.crosswalk.reads import (
    amount_factor,
    has_fixed_count,
    list_field,
    tag_of,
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
    #: Whether a use waits out summoning sickness (``deaths.summoning_sick``).
    sick: bool = False
    #: Which measured use rate an activated ability takes
    #: (``deaths.ability_use_kind``).
    use_kind: str = ""


@card_read("body_links")
def card_body_links(card: dict) -> tuple[BodyLink, ...]:
    """Every token effect of the card that makes creature tokens you control
    (``Token`` with ``Creature`` among its types and no other owner)."""
    out: list[BodyLink] = []
    for tree in trees_for(dict(card)):
        for unit in tree.units:
            delivery = unit_delivery(unit, tree)
            paid = (
                ability_cost(tree, unit) if delivery == "activated" else AbilityCost()
            )
            event = event_facts(tree, unit)
            for _cnode, node in instructions(unit.effects):
                if tag_of(node) != "Token" or "Creature" not in list_field(
                    node, "types"
                ):
                    continue
                if tag_of(getattr(node, "owner", None)) not in (None, "Controller"):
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
                        use_kind=str(event.get("use_kind", "")),
                    )
                )
    return tuple(out)
