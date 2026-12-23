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

from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.links.supplies import loyalty_cost
from mtg_utils._card_ir.crosswalk.core import modal_choices, tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    is_self_enters_trigger,
    iter_cost_leaves,
    iter_typed_nodes,
    list_field,
    memo_on,
    owner_index,
    replacement_event_tag,
    settap_state,
    static_mode_tag,
    triggers_once_an_object,
    watches_itself,
)
from mtg_utils._card_ir.trees import phase_records_for, trees_for

if TYPE_CHECKING:
    from collections.abc import Iterator

    from mtg_utils._card_ir.crosswalk import AbilityUnit, ConceptTree
    from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode


class Option(NamedTuple):
    """One option of a choice (the module docstring)."""

    #: Which choice: ``<face>|modes`` (a modal spell's), ``<face>|loyalty`` (a walker's
    #: plus and zero abilities), ``<face>|<unit>`` (a modal ability's, by its unit; a
    #: minus ability's own), ``<face>|cast`` (its two castings, :data:`CASTINGS`).
    choice: str
    #: Which of its options, in printed order, from 0.
    option: int
    #: How many of them one use takes for its own cost alone.
    chosen: int
    #: How many are printed.
    printed: int


#: The choice of a card's two castings: ``<face>|cast``.
_CAST = "cast"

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


#: The two ways to cast a card with morph, megamorph or disguise (CR 702.37a, 702.168a),
#: in the order of their options.
CASTINGS = ("face up", "face down")
#: The suffix of the tree's row of a morph-family keyword's turning cost
#: (``cost_text.face_down_rows``).
_FACE_UP = " (face up)"
#: The trigger of a card's own turning face up.
_TURNED_UP = "turnfaceup"
#: The replacement's event of the same ("As this is turned face up, ...").
_TURNING_UP = "TurnFaceUp"
#: The static mode of "This spell can't be countered".
_UNCOUNTERABLE = "CantBeCountered"


#: ``card_alt_costs``' label of a cost that reveals a card from your hand.
_REVEALS = "Reveal "


def turning_cost(tree: ConceptTree) -> tuple[str, str] | None:
    """(its keyword, the mana that turns it face up) of a creature card that can be cast
    face down, ``""`` where it only reveals a card from your hand (Ruthless Ripper);
    ``None`` for any other card and any other cost ("Morph—Pay 5 life")."""
    if not tree.is_type("Creature"):
        return None
    return next(
        (
            (
                alt.kind.removesuffix(_FACE_UP),
                "" if str(alt.cost).startswith(_REVEALS) else str(alt.cost),
            )
            for alt in tree.card_alt_costs
            if alt.kind.endswith(_FACE_UP) and str(alt.cost).startswith(("{", _REVEALS))
        ),
        None,
    )


def whose_creature(tree: ConceptTree) -> Option:
    """The mark of what an Aura does on a creature of yours where its other use is on
    an opponent's ("as long as another player controls enchanted creature ...
    Otherwise, ..."): one cast is one of the two."""
    return Option(f"{tree.name}|whose", 1, 1, 2)


def is_casting(option: object) -> bool:
    """Whether ``option`` is one of a card's two castings (:data:`CASTINGS`)."""
    return isinstance(option, Option) and option.choice.endswith(f"|{_CAST}")


def _cast_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """A card cast face up or face down. The face-up casting alone has "when this
    creature enters" (CR 708.8: turned face up, it has already entered) and "this spell
    can't be countered" (cast face down it has no text: CR 702.37c, 708.4). The
    face-down casting alone has what happens when or as it is turned face up. Every
    other ability happens whatever is chosen."""
    if turning_cost(tree) is None:
        return
    up, down = (
        Option(f"{tree.name}|{_CAST}", at, 1, len(CASTINGS))
        for at in range(len(CASTINGS))
    )
    yield (_CAST, up.option), up
    yield (_CAST, down.option), down
    for unit in tree.units:
        option = _casting_of(unit, up, down)
        if option is not None:
            yield id(unit), option


def _casting_of(unit: AbilityUnit, up: Option, down: Option) -> Option | None:
    """The casting ``unit`` belongs to, ``None`` for one that both have."""
    if unit.origin == "trigger":
        if triggers_once_an_object(unit) and unit.trigger_event == _TURNED_UP:
            return down
        return up if is_self_enters_trigger(unit) else None
    if (
        unit.origin == "replacement"
        and replacement_event_tag(unit.node) == _TURNING_UP
        and watches_itself(unit.node)
    ):
        return down
    if (
        unit.origin == "static"
        and static_mode_tag(unit.node) == _UNCOUNTERABLE
        and tag_of(getattr(unit.node, "affected", None)) == "SelfRef"
    ):
        return up
    return None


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


def _either_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """ "Tap or untap target ..." (G581): the two branches are two options."""
    for index, unit in enumerate(tree.units):
        for node in iter_typed_nodes(unit.node):
            if tag_of(node) != "ChooseOneOf":
                continue
            effects = [getattr(b, "effect", None) for b in list_field(node, "branches")]
            states = sorted(
                str(settap_state(cast("Any", e)))
                for e in effects
                if tag_of(e) == "SetTapState"
            )
            tapping = len(effects) == len(states) and states == ["Tap", "Untap"]
            # "create a Food token or a Treasure token" (Ant-Man's Army); a fabricate's
            # +1/+1 counters or Servos (CR 702.123a)
            kinds = {tag_of(e) for e in effects}
            tokens = len(effects) > 1 and kinds in ({"Token"}, {"Token", "PutCounter"})
            if not (tapping or tokens):
                continue
            for at, effect in enumerate(effects):
                yield (
                    id(effect),
                    Option(f"{tree.name}|{index}|either", at, 1, len(effects)),
                )


def _entered_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """A choice made as the permanent enters ("choose Abzan or Mardu"): each ability its
    label opens (phase's ``ChosenLabelIs``) is one option."""
    named = [
        (unit, str(getattr(node, "label", "")))
        for unit in tree.units
        for node in iter_typed_nodes(unit.node)
        if tag_of(node) == "ChosenLabelIs"
    ]
    labels = tuple(dict.fromkeys(label for _unit, label in named))
    if len(labels) > 1:
        for unit, label in named:
            at = labels.index(label)
            yield id(unit), Option(f"{tree.name}|entered", at, 1, len(labels))


def _hand_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """An ability used from the hand by discarding the card itself (channel, CR 207.2c;
    reinforce, CR 702.77a): the other option of casting it, one copy never both. Not a
    cycling (it draws or searches): the card draw number holds that as the cast's
    alternative already."""
    for unit in tree.units:
        if tag_of(getattr(unit.node, "effect", None)) in ("Draw", "SearchLibrary"):
            continue
        if getattr(unit.node, "activation_zone", None) == "Hand" and any(
            tag_of(leaf) == "Discard"
            for leaf in iter_cost_leaves(getattr(unit.node, "cost", None))
        ):
            yield id(unit), Option(f"{tree.name}|hand", 1, 1, 2)


def additional_cost(tree: ConceptTree) -> dict[str, Any]:
    """The additional cost of the spell ``tree`` is a face of, as phase's face record
    holds it (``type``: ``Required``, ``Optional`` or ``Choice``, whose ``data`` are its
    arms); ``{}`` with none."""
    name = tree.name.strip().casefold()
    for rec in phase_records_for(tree.oracle_id):
        cost = rec.get("additional_cost")
        if str(rec.get("name") or "").strip().casefold() == name and isinstance(
            cost, dict
        ):
            return cost
    return {}


def _price_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """An additional cost that names two ways to pay it ("discard a card or pay 3
    life": the payer announces which, CR 601.2b): each payment is an option, in the
    order printed. The tree merges the payments onto the spell's unit last arm first."""
    cost = additional_cost(tree)
    if cost.get("type") != "Choice":
        return
    arms = [
        at
        for at, arm in enumerate(cost["data"])
        for _leaf in (arm.get("costs") or arm.get("data") or [arm])
    ]
    for unit in tree.units:
        paid = [c for c in unit.costs if not c.cost_surface]
        if len(paid) != len(arms):
            continue
        for at, concept in zip(reversed(arms), paid, strict=True):
            yield (
                id(concept.node),
                Option(f"{tree.name}|price", at, 1, len(cost["data"])),
            )


def counters_or_body(
    unit: AbilityUnit,
) -> tuple[TypedMirrorNode, TypedMirrorNode, int] | None:
    """The two halves of "put three +1/+1 counters on target artifact or creature. If
    it isn't a creature, it becomes a 0/0 creature": the counters' node, the making's
    node, and the size (power plus toughness) the counters give it; ``None`` for any
    other line. Which of the two happens is the choice of the target."""
    nodes = [c.node for c in unit.effects]
    if len(nodes) != 2 or tag_of(nodes[0]) != "PutCounter":
        return None
    laid, made = nodes
    kinds = {
        str(kind)
        for one in list_field(getattr(laid, "target", None), "filters")
        for kind in list_field(one, "type_filters")
    }
    count = getattr(getattr(laid, "count", None), "value", None)
    if (
        kinds != {"Artifact", "Creature"}
        or getattr(laid, "counter_type", None) != "P1P1"
        or not isinstance(count, int)
        or tag_of(getattr(made, "target", None)) != "ParentTarget"
        or not any(
            getattr(mod, "core_type", None) == "Creature"
            for static in list_field(made, "static_abilities")
            for mod in list_field(static, "modifications")
        )
    ):
        return None
    return laid, made, count + count


def _target_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """The two halves of :func:`counters_or_body`, an option each."""
    for index, unit in enumerate(tree.units):
        found = counters_or_body(unit)
        if found is not None:
            halves = found[:2]
            for at, node in enumerate(halves):
                yield (
                    id(node),
                    Option(f"{tree.name}|{index}", at, 1, len(halves)),
                )


#: The choice of whose permanent a target is, where a rider asks that it was yours:
#: ``<face>|<unit>|target``, 0 an opponent's, 1 yours.
_WHOSE = "target"


def _asks_yours(condition: object) -> bool:
    """Whether all a condition asks is that the chosen permanent is (was) yours."""
    if tag_of(condition) == "And":
        parts = list_field(condition, "conditions")
    else:
        parts = [condition]
    asked = [part for part in parts if tag_of(part) != "HasObjectTarget"]
    filt = getattr(asked[0], "filter", None) if len(asked) == 1 else None
    return (
        tag_of(asked[0] if asked else None) == "TargetMatchesFilter"
        and getattr(filt, "controller", None) == "You"
        and not list_field(filt, "properties")
    )


def _whose_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """ "Return target permanent to its owner's hand. If you controlled that permanent,
    draw a card": one use takes an opponent's permanent, or one of yours and what the
    rider gives. The two exclude each other: the instructions that aim at a permanent
    whoever's it is are the first option, what the rider gives the second."""
    for index, unit in enumerate(tree.units):
        nodes = list(iter_typed_nodes(unit.node))
        riders = {
            id(getattr(node, "effect", None))
            for node in nodes
            if getattr(node, "effect", None) is not None
            and _asks_yours(getattr(node, "condition", None))
        }
        if not riders:
            continue
        choice = f"{tree.name}|{index}|{_WHOSE}"
        for concept in unit.effects:
            target = getattr(concept.node, "target", None)
            if id(concept.node) in riders:
                yield id(concept.node), Option(choice, 1, 1, 2)
            elif (
                tag_of(target) == "Typed"
                and getattr(target, "controller", None) is None
            ) or tag_of(target) == "ParentTarget":
                yield id(concept.node), Option(choice, 0, 1, 2)


def aimed_at_yours(option: object) -> bool:
    """Whether what a link does asks its target to be yours (:func:`_whose_options`):
    the choice of the target, no condition."""
    return (
        isinstance(option, Option)
        and option.choice.endswith(f"|{_WHOSE}")
        and option.option == 1
    )


def _options(tree: ConceptTree) -> dict[object, Option]:
    """Every option of one face, keyed by its unit, its unit and mode, its nodes. Walked
    once a tree (``reads.memo_on``)."""
    return memo_on(
        tree,
        "_xw_options",
        lambda t: {
            **dict(_whose_options(t)),
            **dict(_cast_options(t)),
            **dict(_hand_options(t)),
            **dict(_ability_options(t)),
            **dict(_loyalty_options(t)),
            **dict(_spell_options(t)),
            **dict(_either_options(t)),
            **dict(_entered_options(t)),
            **dict(_price_options(t)),
            **dict(_target_options(t)),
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
