"""THE OPTIONS OF A CHOICE, as facts (the owner's decision 122 of 2026-12-21; ADR-0070's
amendment "a choice counts as its best option").

A card's text can print several things of which one use does some and not the others:
the modes of a modal spell or activated ability, chosen "as part of casting that spell
or activating that ability" (CR 700.2a), those of a modal triggered ability, chosen as
it is put on the stack (CR 700.2b), and the loyalty abilities of a planeswalker, of
which a player may activate one only "if no player has previously activated a loyalty
ability of that permanent that turn" (CR 606.3). Each such thing is an :class:`Option`:
which choice it belongs to, which of its options it is, how many of them one use takes
and how many are printed. A link carries it (``DeathLink.option`` and the other
families' links alike), so a reader can tell alternatives from effects that all happen:
``None`` is a part that happens whatever is chosen (a static or triggered ability of the
card, a spell's instruction outside its modes, a cost).

A mark is a FACT and moves no number: every option keeps its FULL number (never divided
by how many there are), and what a card is worth over its options is no family's to say.
The figures by option are ``value_readout.option_readouts``.

How many one use takes (:attr:`Option.chosen`) is what it takes for its own cost alone
(``core.modal_choices``): a kicker's, a condition's, a spree's, an escalate's or an
entwine cost's further modes are not in it, a lower end; a mode chosen at random is
chance, no choice (the links' ``random_modes``); a choice another player makes (CR
700.2e) is one its controller takes none of (0). A walker's plus and zero loyalty
abilities are the options of one choice a turn; each of its minus abilities, used once a
game (``impact.use_turns``), is a choice of its own with one option.

Not read: a face whose modes are not one spell unit each (Bind to Secrecy's rider beside
its two modes: :func:`spell_modes`), an "X or Y" within one instruction (phase's
``ChooseOneOf``: an outcome of the record), a word chosen as the permanent enters, two
faces of one card, two abilities that share the card's tap (CR 107.5)."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from mtg_utils._analysis.links.supplies import loyalty_cost
from mtg_utils._card_ir.crosswalk.core import modal_choices
from mtg_utils._card_ir.crosswalk.reads import (
    iter_cost_leaves,
    iter_typed_nodes,
    list_field,
    memo_on,
    owner_index,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Iterator

    from mtg_utils._card_ir.crosswalk import AbilityUnit, ConceptTree


class Option(NamedTuple):
    """One option of a choice (the module docstring)."""

    #: Which choice: ``<face>|modes`` (a modal spell's), ``<face>|loyalty`` (a walker's
    #: plus and zero abilities), ``<face>|<unit>`` (a modal ability's, by its unit; a
    #: minus ability's own).
    choice: str
    #: Which of its options, in printed order, from 0.
    option: int
    #: How many of them one use takes for its own cost alone.
    chosen: int
    #: How many are printed.
    printed: int


#: The keyword whose cost buys each mode past the first (CR 702.120a), which phase keeps
#: on the keyword and not on the modal.
_ESCALATE = "Escalate"


def loyalty_of(unit: AbilityUnit) -> int | None:
    """An activated ability's loyalty cost (CR 606.4: +N, 0, -N; -1 for a -X,
    ``supplies.loyalty_cost``), ``None`` for any other ability."""
    if unit.origin != "ability" or unit.kind != "Activated":
        return None
    return next(
        (
            cost
            for cnode in unit.costs
            for leaf in iter_cost_leaves(cnode.node)
            if (cost := loyalty_cost(leaf)) is not None
        ),
        None,
    )


def spell_modes(tree: ConceptTree) -> dict[int, int]:
    """id(unit) -> its mode, for a modal spell phase types as one spell unit per
    mode (Prismari Command): the face's card-root ``modal`` names its modes
    (``ConceptTree.card_modal_mode_descriptions``, CR 700.2), one a spell unit.
    Two spell units are no modes by themselves (Sphinx's Insight's addendum,
    Summoner's Pact's delayed upkeep payment)."""
    spells = [u for u in tree.units if u.origin == "ability" and u.kind == "Spell"]
    modes = tree.card_modal_mode_descriptions
    if len(spells) < 2 or len(modes) != len(spells):
        return {}
    return {id(u): i for i, u in enumerate(spells)}


def _spell_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    modes = spell_modes(tree)
    chosen = tree.card_modal_choices
    if not modes or chosen is None:
        return
    if _ESCALATE in tree.card_keywords:
        chosen = min(chosen, 1)
    for unit, mode in modes.items():
        yield unit, Option(f"{tree.name}|modes", mode, chosen, len(modes))


def _loyalty_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    costs = [(i, u, loyalty_of(u)) for i, u in enumerate(tree.units)]
    a_turn = [u for _i, u, cost in costs if cost is not None and cost >= 0]
    for at, unit in enumerate(a_turn):
        yield id(unit), Option(f"{tree.name}|loyalty", at, 1, len(a_turn))
    for index, unit, cost in costs:
        if cost is not None and cost < 0:
            yield id(unit), Option(f"{tree.name}|{index}", 0, 1, 1)


def _ability_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """A modal activated or triggered ability's: each mode by its place in the unit
    and by every node under it (``reads.owner_index``: the clause that chooses holds
    the ``modal``)."""
    for index, unit in enumerate(tree.units):
        nodes: dict[int, object] | None = None
        for wrapper, parent in owner_index(unit.node).mode_parents.items():
            chosen = modal_choices(getattr(parent, "modal", None))
            if chosen is None:
                continue
            if nodes is None:
                nodes = {id(n): n for n in iter_typed_nodes(unit.node)}
            modes = [id(m) for m in list_field(parent, "mode_abilities")]
            option = Option(
                f"{tree.name}|{index}", modes.index(wrapper), chosen, len(modes)
            )
            yield (id(unit), option.option), option
            for node in iter_typed_nodes(nodes.get(wrapper)):
                yield id(node), option


def _options(tree: ConceptTree) -> dict[object, Option]:
    """Every option of one face, keyed by its unit, its unit and mode, its nodes. Walked
    once a tree (``reads.memo_on``)."""
    return memo_on(
        tree,
        "_xw_options",
        lambda t: {
            **dict(_ability_options(t)),
            **dict(_loyalty_options(t)),
            **dict(_spell_options(t)),
        },
    )


def option_of(
    tree: ConceptTree,
    unit: AbilityUnit,
    *,
    mode: int | None = None,
    node: object = None,
) -> Option | None:
    """The option an instruction of ``unit`` is part of (its ``node``, or the ``mode``
    its link names), ``None`` for one that happens whatever is chosen."""
    table = _options(tree)
    for key in (id(node) if node is not None else None, (id(unit), mode), id(unit)):
        found = table.get(key)
        if found is not None:
            return found
    return None


def card_options(card: dict) -> tuple[Option, ...]:
    """Every option of every choice ``card`` prints, once each, in printed order: a mode
    no family reads among them."""
    return tuple(
        dict.fromkeys(
            option
            for tree in trees_for(dict(card))
            for option in sorted(_options(tree).values())
        )
    )
