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

A mark is a FACT: every option keeps its FULL number (never divided by how many there
are). How many of them one use takes together, and a family's figure over them, is
:mod:`taken_together`'s; what a card is worth over options that do different things is
no family's to say. The figures by option are ``value_readout.option_readouts``.

How many one use takes (:attr:`Option.chosen`) is what it takes for its own cost alone
(``core.modal_choices``): a kicker's, a spree's, an escalate's or an entwine cost's
further modes are not in it, each a way to cast the card (``ways``). What a stated
condition adds, what a mode takes of a budget and a mode taken once in a game stand
beside it (:attr:`Option.more`, ``budget``, ``once``); a mode chosen at random is
chance, no choice (the links' ``random_modes``); a choice another player makes (CR
700.2e) is one its controller takes none of (0). A walker's plus and zero loyalty
abilities are the options of one choice a turn; each of its minus abilities, used once a
game (``impact.use_turns``), is a choice of its own with one option.

A card of which one half or face is ever cast is such a choice too: a split card (CR
709.3; not a Room, whose two doors both open, nor one with fuse or aftermath, whose two
halves can both be cast), an omen card (CR 721.3: the Omen is shuffled away as it
resolves, 721.3d; one CAST is one of them, but its two figures stand at counted shares
of the same copies and add: ``faces.reads``) and a card one of whose faces is a land
you play in place of the other. Every link of a half carries the half's option
(:func:`halves`), but one inside a choice of its own, which keeps that one; the body,
the flash and the second cast are the first half's. An Adventure is no such card: both
of it are cast (CR 716.3d).

A creature token that sacrifices itself for mana (an Eldrazi Spawn) is a choice as well:
it stays a body, or it is given up and is mana (CR 111.10 does not name it, its own
ability does). The body's links are the first option, the mana's the second
(:func:`is_given_up`), where no other choice holds the token (Warping Wail's mode).
Endure is one too: +1/+1 counters or a token (:func:`_endure_options`); so are an offer
of yours that opens its line and what comes "if you don't"
(:func:`_if_you_dont_options`).

Not read: a face whose modes are not one spell unit each (Bind to Secrecy's rider beside
its two modes: :func:`spell_modes`), an "X or Y" within one instruction (phase's
``ChooseOneOf``: an outcome of the record), a word chosen as the permanent enters, two
creature faces of one card (each can become the other), two abilities that share the
card's tap (CR 107.5)."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.links.fed import spends_itself
from mtg_utils._analysis.links.supplies import loyalty_cost
from mtg_utils._card_ir.crosswalk.core import (
    ModeLimits,
    modal_choices,
    mode_limits,
    tag_of,
)
from mtg_utils._card_ir.crosswalk.reads import (
    effect_wrapper_field,
    filter_core_types,
    is_self_enters_trigger,
    iter_cost_leaves,
    iter_nested_granted_bodies,
    iter_typed_nodes,
    list_field,
    memo_on,
    owner_index,
    replacement_event_tag,
    settap_state,
    stack_object_kinds,
    static_mode_tag,
    triggers_once_an_object,
    watches_itself,
)
from mtg_utils._card_ir.trees import phase_records_for, trees_for

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping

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
    #: How many one use takes where a stated condition holds ("if you control a Wizard
    #: as you cast this spell, you may choose two instead"), 0 with none.
    more: int = 0
    #: What one use may spend on modes that may be taken more than once, and what this
    #: one takes of it ("up to five {P} worth of modes", CR 700.2i; "choose three. You
    #: may choose the same mode more than once": three, one each), 0 where none may.
    budget: int = 0
    price: int = 0
    #: Whether each mode is taken once in a game, one after another over the ability's
    #: uses ("choose one that hasn't been chosen").
    once: bool = False

    @property
    def times(self) -> int:
        """How often one use may take this option: its figures are read at so many (CR
        700.2d: "as if that mode appeared that many times in sequence")."""
        return max(1, self.budget // self.price) if self.price else 1


#: The choice of how an additional cost is paid: ``<face>|price``.
PRICE = "price"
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
TURNED_UP = "turnfaceup"
#: The replacement's event of the same ("As this is turned face up, ...").
_TURNING_UP = "TurnFaceUp"
#: ... and of its own entering ("As this creature enters, ...").
_MOVING = "Moved"
#: The static mode of "This spell can't be countered".
_UNCOUNTERABLE = "CantBeCountered"


#: ``card_alt_costs``' label of a cost that reveals a card from your hand.
_REVEALS = "Reveal "


def turning_cost(tree: ConceptTree) -> tuple[str, str] | None:
    """(its keyword, the mana that turns it face up) of a card that can be cast face
    down, a creature or not (a land, an Equipment: CR 702.37a says "this card"), ``""``
    where it only reveals a card from your hand (Ruthless Ripper); ``None`` for any
    other card and any other cost ("Morph—Pay 5 life")."""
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


def whose_creature(tree: ConceptTree, *, yours: bool = True) -> Option:
    """The mark of what an Aura does on a creature of yours where its other use is on
    an opponent's ("as long as another player controls enchanted creature ...
    Otherwise, ..."), or (``yours`` false) of that other use: one cast is one of the
    two."""
    return Option(f"{tree.name}|whose", int(yours), 1, 2)


def _enchanted_of(filt: object, whose: str) -> bool:
    """Whether a filter names the creature the card enchants while ``whose`` it is."""
    return getattr(filt, "controller", None) == whose and any(
        tag_of(prop) == "EnchantedBy" for prop in list_field(filt, "properties")
    )


def used_on_either(tree: ConceptTree) -> bool:
    """Whether ``tree`` is an Aura with one line for a creature of an opponent's and
    another for one of yours (:func:`whose_creature`)."""
    if "Aura" not in tree.card_subtypes:
        return False
    nodes = [unit.node for unit in tree.units if unit.origin == "static"]
    asked = [getattr(getattr(n, "condition", None), "filter", None) for n in nodes]
    return any(_enchanted_of(f, "You") for f in asked) and any(
        _enchanted_of(getattr(n, "affected", None), "Opponent") for n in nodes
    )


def _aura_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """An Aura's two uses (:func:`used_on_either`), the opponent's creature first."""
    if used_on_either(tree):
        for yours in (False, True):
            yield f"whose:{yours}", whose_creature(tree, yours=yours)


def is_whose(option: object) -> bool:
    """Whether ``option`` is one of an Aura's two uses (:func:`whose_creature`)."""
    return isinstance(option, Option) and option.choice.endswith("|whose")


def is_casting(option: object) -> bool:
    """Whether ``option`` is one of a card's two castings (:data:`CASTINGS`)."""
    return isinstance(option, Option) and option.choice.endswith(f"|{_CAST}")


def casting_of(option: object) -> int | None:
    """Which of a card's two castings (:data:`CASTINGS`) alone has what ``option``
    marks, ``None`` for what both have."""
    return cast("Option", option).option if is_casting(option) else None


def _cast_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """A card cast face up or face down. The face-up casting alone has "when" or
    "as this creature enters" (CR 708.8: turned face up, it has already entered; face
    down it entered with no text, CR 708.3) and "this spell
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
        if triggers_once_an_object(unit) and unit.trigger_event == TURNED_UP:
            return down
        return up if is_self_enters_trigger(unit) else None
    if unit.origin == "replacement" and watches_itself(unit.node):
        event = replacement_event_tag(unit.node)
        if event == _TURNING_UP:
            return down
        zone = getattr(unit.node, "destination_zone", None)
        # as it enters: cast face down it has no text then (CR 708.3, 708.8)
        return up if event == _MOVING and zone == "Battlefield" else None
    if (
        unit.origin == "static"
        and static_mode_tag(unit.node) == _UNCOUNTERABLE
        and tag_of(getattr(unit.node, "affected", None)) == "SelfRef"
    ):
        return up
    return None


def unit_castings(tree: ConceptTree) -> tuple[int | None, ...]:
    """Of each unit of a face-down card, which casting alone has it (:data:`CASTINGS`),
    ``None`` for one that both have; ``()`` for a card never cast face down."""
    made = dict(_cast_options(tree))
    if not made:
        return ()
    ends = made[_CAST, 0], made[_CAST, 1]
    return tuple(
        None if (one := _casting_of(unit, *ends)) is None else one.option
        for unit in tree.units
    )


def held_by_casting(tree: ConceptTree) -> tuple[frozenset, ...]:
    """The options of the lines a face-up copy has and of those a turned-up one has
    (:data:`CASTINGS`), ``None`` among both for a line of no option: a choice a line
    prints goes with its line. ``()`` where no line is one casting's alone."""
    castings = unit_castings(tree)
    if not any(one is not None for one in castings):
        return ()
    made = dict(_cast_options(tree))
    held: list[set] = [{None, made[_CAST, 0]}, {None, made[_CAST, 1]}]
    for unit, casting in zip(tree.units, castings, strict=True):
        alone = _options(replace(tree, units=(unit,)))
        named = {option for option in alone.values() if not is_casting(option)}
        for at in (0, 1) if casting is None else (casting,):
            held[at] |= named
    return tuple(map(frozenset, held))


#: The choice of the half or face a card is cast as (:func:`halves`).
_HALF = "half"
#: The keywords whose card casts both its halves (CR 702.102a, 702.127a).
_BOTH_CAST = frozenset({"Fuse", "Aftermath"})


def halves(oid: str) -> tuple[tuple[str, Option], ...]:
    """(a half's name, its option) of a card of which one half is ever cast (the module
    docstring), in printed order; ``()`` for any other card."""
    # phase holds some faces twice, once with no layout (Scavenger Regent)
    held: dict[str, dict] = {}
    for rec in phase_records_for(oid):
        if rec.get("layout") or rec["name"] not in held:
            held[rec["name"]] = rec
    recs = sorted(held.values(), key=lambda rec: rec.get("face_index") or 0)
    if len(recs) < 2:
        return ()
    kinds = [rec.get("card_type") or {} for rec in recs]
    types = {t for kind in kinds for t in kind.get("core_types") or ()}
    subtypes = {t for kind in kinds for t in kind.get("subtypes") or ()}
    keywords = {k for rec in recs for k in rec.get("keywords") or () if type(k) is str}
    layout = next((r["layout"] for r in recs if r.get("layout")), None)
    one_cast = (
        (layout == "split" and "Room" not in subtypes and not keywords & _BOTH_CAST)
        or (layout == "adventure" and "Omen" in subtypes)
        or (layout == "modal_dfc" and "Land" in types)
    )
    if not one_cast:
        return ()
    choice = f"{recs[0]['name']}|{_HALF}"
    # what a half may do to a spell is one option more (:func:`_stack_options`)
    printed = len(recs) + any(
        any(_beside_a_spell(tree)) for tree in trees_for({"oracle_id": oid})
    )
    return tuple(
        (str(rec["name"]), Option(choice, at, 1, printed))
        for at, rec in enumerate(recs)
    )


#: What a creature token that sacrifices itself for mana is used as:
#: ``<face>|<unit>|given up``, 0 its body, 1 its mana.
_GIVEN_UP = "given up"


def is_given_up(option: object) -> bool:
    """Whether ``option`` is one of the two uses of a creature token that can be
    sacrificed for mana (the module docstring): made whatever is chosen, no mode."""
    return isinstance(option, Option) and option.choice.endswith(f"|{_GIVEN_UP}")


def _gives_itself_for_mana(node: object) -> bool:
    """Whether what ``node`` hands out holds "Sacrifice this creature: Add ..."."""
    return any(
        kind == "ability"
        and spends_itself(body)
        and tag_of(getattr(body, "effect", None)) == "Mana"
        for kind, body in iter_nested_granted_bodies(node)
    )


def _given_up_options(
    tree: ConceptTree, held: Mapping[object, Option]
) -> Iterator[tuple[object, Option]]:
    """The two uses of the creature tokens a unit makes, the ability their own or handed
    to them by the unit's next sentence ("Those tokens have ..."). ``held``: the other
    choices of the face, any of which keeps its mark."""
    if _HALF in held:
        return
    for index, unit in enumerate(tree.units):
        nodes = list(iter_typed_nodes(unit.node))
        made = [
            node
            for node in nodes
            if tag_of(node) == "Token" and "Creature" in list_field(node, "types")
        ]
        if id(unit) in held or not made:
            continue
        later = any(
            tag_of(getattr(node, "affected", None)) == "LastCreated"
            and _gives_itself_for_mana(node)
            for node in nodes
        )
        body, mana = (
            Option(f"{tree.name}|{index}|{_GIVEN_UP}", n, 1, 2) for n in (0, 1)
        )
        for node in made:
            if later or _gives_itself_for_mana(node):
                yield (_GIVEN_UP, id(node)), body
                yield (_GIVEN_UP, id(unit)), mana


#: What a use does to a spell where its target may be a permanent as well (CR 112.1):
#: ``<face>|on the stack``.
_STACK = "on the stack"


def _beside_a_spell(tree: ConceptTree) -> Iterator[tuple[AbilityUnit, object]]:
    """(the unit, the node) of each target that takes a spell or a permanent."""
    for unit in tree.units:
        for node in iter_typed_nodes(unit.node):
            target = getattr(node, "target", None)
            arms = list_field(target, "filters") if tag_of(target) == "Or" else ()
            spells = [arm for arm in arms if stack_object_kinds(arm)]
            if 0 < len(spells) < len(arms):
                yield unit, node


def _stack_options(
    tree: ConceptTree, held: Mapping[object, Option]
) -> Iterator[tuple[object, Option]]:
    """ "Return target spell or nonland permanent to its owner's hand": the spell, the
    target's second option beside the permanent's figure, which bears no mark. A half
    (:func:`halves`) has one option more for it: Sink into Stupor returns a permanent,
    returns a spell or is played as its land. ``held``: the other choices of the face;
    a mode keeps its own mark."""
    half = held.get(_HALF)
    modes = {key[0] for key in held if isinstance(key, tuple)}
    for unit, node in _beside_a_spell(tree):
        if id(unit) in held or id(unit) in modes or id(node) in held:
            continue
        yield (
            (_STACK, id(node)),
            half._replace(option=half.printed - 1)
            if half
            else Option(f"{tree.name}|{_STACK}", 1, 1, 2),
        )


def on_the_stack(
    tree: ConceptTree, node: object, held: Option | None = None
) -> Option | None:
    """The option of what ``node`` does to a spell (:func:`_stack_options`); ``held``,
    the option of the whole instruction, where it takes spells alone or is a mode."""
    return _options(tree).get((_STACK, id(node)), held)


def own_choice(option: Option | None) -> Option | None:
    """``option`` where it is the line's own choice (a mode, a walker's ability, a
    casting): the half of a split or modal card a line is printed on (:func:`halves`)
    is no mode of a modal spell, nor is what a token made is used for
    (:func:`is_given_up`)."""
    if option is None or option.choice.endswith(f"|{_HALF}") or is_given_up(option):
        return None
    return option


def another_option(one: object, other: object) -> bool:
    """Whether two links are two options of one choice: no use does both for that."""
    first, second = (own_choice(getattr(lk, "option", None)) for lk in (one, other))
    if first is None or second is None:
        return False
    return first.choice == second.choice and first.option != second.option


def of_its_half[L: Any](tree: ConceptTree, links: Iterable[L]) -> tuple[L, ...]:
    """The ``links`` of one face, those with no option of their own marked with the
    face's half (:func:`halves`): a keyword's and a land's entry have no unit to ask."""
    half = dict(halves(tree.oracle_id)).get(tree.name)
    if half is None:
        return tuple(links)
    return tuple(
        replace(link, option=half) if link.option is None else link for link in links
    )


def as_often[L: Any](links: Iterable[L], *fields: str) -> tuple[L, ...]:
    """``links``, each of a mode one use may take more than once read at as many as the
    use can buy of it (:attr:`Option.times`): its whole-number ``fields`` that many
    times ("{P} - Create a 1/1 white Rabbit creature token", five times). One whose
    amount is counted stays as one instruction: LOW."""

    def often(link: L) -> L:
        option = getattr(link, "option", None)
        if option is None or option.times == 1:
            return link
        held = {name: getattr(link, name) for name in fields}
        more = {k: n * option.times for k, n in held.items() if isinstance(n, int)}
        return replace(link, **more)

    return tuple(often(link) for link in links)


def first_half(card: dict) -> Option | None:
    """The option of ``card``'s first half, which its printed body, its flash and its
    second cast belong to; ``None`` for a card with no such choice."""
    found = halves(str(card.get("oracle_id") or ""))
    return found[0][1] if found else None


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
        plain = Option(f"{tree.name}|{_MODES}", mode, chosen, len(modes))
        yield unit, _limited(plain, tree.card_mode_limits)


#: The choice of a modal spell's modes: ``<face>|modes``.
_MODES = "modes"


def _limited(option: Option, limits: ModeLimits) -> Option:
    """``option`` with what its text says beside the count (``core.mode_limits``)."""
    return option._replace(
        more=limits.more if limits.more > option.chosen else 0,
        budget=limits.budget,
        price=limits.prices[option.option] if limits.budget else 0,
        once=limits.once,
    )


def raised_when(tree: ConceptTree, option: Option) -> object:
    """The condition on which one use takes :attr:`Option.more` of the options of
    ``option``'s choice, ``None`` for a choice of another face or with none."""
    face, _, which = option.choice.rpartition("|")
    if face != tree.name or not option.more:
        return None
    if which == _MODES:
        return tree.card_mode_limits.when
    for node in iter_typed_nodes(tree.units[int(which)].node):
        limits = mode_limits(getattr(node, "modal", None))
        if limits.more:
            return limits.when
    return None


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
            plain = Option(
                f"{tree.name}|{index}", modes.index(wrapper), chosen, len(modes)
            )
            modal = cast("Any", getattr(parent, "modal", None))
            option = _limited(plain, mode_limits(modal))
            if tag_of(getattr(modal, "dynamic_max_choices", None)):
                # "choose up to X" (Bumi, King of Three Trials; Hawkeye, Master
                # Marksman's one for each {1}): up to all it prints in one use, on a
                # count of its own that :func:`raised_when` does not name
                option = option._replace(more=min(modal.max_choices, len(modes)))
            yield (id(unit), option.option), option
            for node in iter_typed_nodes(nodes.get(wrapper)):
                yield id(node), option


def _grants_a_keyword(effect: object) -> bool:
    """Whether an instruction gives a keyword and nothing else."""
    changes = [
        tag_of(change)
        for static in list_field(effect, "static_abilities")
        for change in list_field(static, "modifications")
    ]
    return bool(changes) and set(changes) == {"AddKeyword"}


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
            # "gains your choice of double strike or lifelink" (Practiced Offense); an
            # ability's own reads the best of them (``BoostLink.picked``)
            spell = unit.origin == "ability" and unit.kind == "Spell"
            keywords = spell and all(map(_grants_a_keyword, effects))
            if not (tapping or tokens or keywords):
                continue
            for at, effect in enumerate(effects):
                arm = Option(f"{tree.name}|{index}|either", at, 1, len(effects))
                yield id(effect), arm
                # the save a keyword is ("lifelink or indestructible": Orcish Medicine)
                # is read at its static, not at the effect that holds it
                for static in list_field(effect, "static_abilities"):
                    yield id(static), arm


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
                Option(f"{tree.name}|{PRICE}", at, 1, len(cost["data"])),
            )


def _gives(leaves: Iterable[object]) -> tuple[str, ...] | None:
    """What one way to pay gives up beside mana and a tap: ``having.FOR_MANA`` where
    that is all it asks, ``having.LIFE``, ``having.CARD``, the core types of the
    permanent sacrificed; ``None`` for anything else, or more than one of them."""
    from mtg_utils._analysis.links import having

    given = [n for n in leaves if tag_of(n) not in ("Mana", "Tap", "Cost")]
    if not given:
        return having.FOR_MANA
    if len(given) > 1:
        return None
    paid = given[0]
    if tag_of(paid) == "Sacrifice":
        return tuple(sorted(filter_core_types(getattr(paid, "target", None)))) or None
    one = {"PayLife": having.LIFE, "Discard": having.CARD}.get(tag_of(paid) or "")
    return (one,) if one else None


def _ways_to_pay(tree: ConceptTree, unit: AbilityUnit) -> list[list[object]]:
    """The leaves of each way to pay the one price of ``unit`` that names several, in
    printed order: an ability's cost (CR 602.2b), a spell's additional cost (CR 601.2b),
    or what you may do as it resolves ("you may sacrifice an artifact or discard a
    card. If you do, ...", CR 608.2d)."""
    cost = getattr(unit.node, "cost", None)
    if tag_of(cost) == "OneOf":
        return [list(iter_cost_leaves(arm)) for arm in list_field(cost, "costs")]
    arms: dict[int, list[object]] = {}
    for concept in unit.costs:
        option = _options(tree).get(id(concept.node))
        if option is not None and option.choice == f"{tree.name}|{PRICE}":
            arms.setdefault(option.option, []).append(concept.node)
    if arms:
        return [arms[at] for at in sorted(arms)]
    for node in iter_typed_nodes(unit.node):
        paid = getattr(node, "cost", None) if tag_of(node) == "PayCost" else None
        if tag_of(paid) == "OneOf":
            return [list(iter_cost_leaves(arm)) for arm in list_field(paid, "costs")]
        if tag_of(node) == "ChooseOneOf":
            branches = list_field(node, "branches")
            return [[getattr(branch, "effect", None)] for branch in branches]
    return []


def price_arms(tree: ConceptTree, unit: AbilityUnit) -> tuple[tuple[str, ...], ...]:
    """What each way to pay the one price of ``unit`` gives up ("discard a card or pay
    3 life": :func:`_gives`), in printed order: one of them is paid, once
    (``having.other_arm``). ``()`` for a price that names no other way, or one of whose
    ways gives up anything else."""
    arms = [_gives(way) for way in _ways_to_pay(tree, unit)]
    read = [arm for arm in arms if arm is not None]
    return tuple(read) if len(read) == len(arms) > 1 else ()


#: Endure's two arms in the table: the counters on the permanent, the Spirit token.
_ENDURED = "endured"


def _endure_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """Endure N (CR 701.63a: its controller "creates an N/N white Spirit creature token
    unless they put N +1/+1 counters on that permanent"): the counters are the first
    option, the token the second."""
    for index, unit in enumerate(tree.units):
        for node in iter_typed_nodes(unit.node):
            if tag_of(node) == "Endure":
                arms = (False, True)
                for at, body in enumerate(arms):
                    yield (
                        (_ENDURED, id(node), body),
                        Option(f"{tree.name}|{index}|endure", at, 1, len(arms)),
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
    whoever's it is are the first option, what the rider gives the second. What happens
    as the card is turned face up is its face-down casting's alone
    (:func:`_cast_options`): a link names one choice, and that one stands."""
    castings = dict(_cast_options(tree))
    for index, unit in enumerate(tree.units):
        if id(unit) in castings:
            continue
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


def whose_target(tree: ConceptTree, index: int) -> tuple[Option, ...]:
    """The two options of whose permanent the target of ``tree``'s unit ``index`` is
    (:func:`_whose_options`), an opponent's first; none where no rider asks it."""
    choice = f"{tree.name}|{index}|{_WHOSE}"
    return tuple(
        sorted({one for one in _options(tree).values() if one.choice == choice})
    )


_IF_NOT = "if you don't"
#: What an offer brings you: a card put onto the battlefield, a spell cast.
_BRINGS = frozenset({"ChangeZone", "CastFromZone"})


def _if_you_dont_options(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """ "You may put a Hero creature card from your hand onto the battlefield. If you
    don't, draw a card": the offer is the first option, what comes where it is not taken
    up the second (ruling G722 (1)). Only an offer of YOURS that opens its line: one
    after a look at a card has that card's kind for its reason, a share and no
    choice."""
    for index, unit in enumerate(tree.units):
        nodes = [concept.node for concept in unit.effects[: 1 + 1]]
        if len(nodes) <= 1 or tag_of(nodes[0]) not in _BRINGS:
            continue
        may, whose, asked = (
            effect_wrapper_field(unit.node, node, name)
            for node, name in (
                (nodes[0], "optional"),
                (nodes[0], "optional_player"),
                (nodes[1], "condition"),
            )
        )
        outcome = getattr(asked, "condition", None) if tag_of(asked) == "Not" else None
        if (
            may is True
            and tag_of(whose) in (None, "Controller")
            and tag_of(outcome) == "EffectOutcome"
            and getattr(outcome, "signal", "") == "OptionalEffectPerformed"
        ):
            for at, node in enumerate(nodes):
                yield (
                    id(node),
                    Option(f"{tree.name}|{index}|{_IF_NOT}", at, 1, len(nodes)),
                )


def offered(tree: ConceptTree, node: object) -> Option | None:
    """The option an instruction is of an offer of yours and what comes "if you don't"
    (:func:`_if_you_dont_options`); ``None`` outside one."""
    found = _options(tree).get(id(node))
    return found if found and found.choice.endswith(f"|{_IF_NOT}") else None


def aimed_at_yours(option: object) -> bool:
    """Whether what a link does asks its target to be yours (:func:`_whose_options`):
    the choice of the target, no condition."""
    return (
        isinstance(option, Option)
        and option.choice.endswith(f"|{_WHOSE}")
        and option.option == 1
    )


def _half_option(tree: ConceptTree) -> Iterator[tuple[object, Option]]:
    """The face as one of two halves of which one is ever cast (:func:`halves`)."""
    for name, option in halves(tree.oracle_id):
        if name == tree.name:
            yield _HALF, option


def _options(tree: ConceptTree) -> dict[object, Option]:
    """Every option of one face, keyed by its unit, its unit and mode, its nodes. Walked
    once a tree (``reads.memo_on``)."""

    def walked(t: ConceptTree) -> dict[object, Option]:
        held = {
            **dict(_whose_options(t)),
            **dict(_if_you_dont_options(t)),
            **dict(_aura_options(t)),
            **dict(_cast_options(t)),
            **dict(_hand_options(t)),
            **dict(_ability_options(t)),
            **dict(_loyalty_options(t)),
            **dict(_spell_options(t)),
            **dict(_either_options(t)),
            **dict(_entered_options(t)),
            **dict(_price_options(t)),
            **dict(_target_options(t)),
            **dict(_endure_options(t)),
            **dict(_half_option(t)),
        }
        return {
            **dict(_given_up_options(t, held)),
            **dict(_stack_options(t, held)),
            **held,
        }

    return memo_on(tree, "_xw_options", walked)


def option_of(
    tree: ConceptTree,
    unit: AbilityUnit,
    *,
    mode: int | None = None,
    node: object = None,
    given_up: bool = False,
    body: bool = False,
) -> Option | None:
    """The option an instruction of ``unit`` is part of (its ``node``, or the ``mode``
    its link names), ``None`` for one that happens whatever is chosen. ``given_up``: the
    mana of a creature token sacrificed for it; ``body``: the token of an endure, whose
    counters are its other option (inside a choice of its own, that one stands)."""
    table = _options(tree)
    for key in (id(node) if node is not None else None, (id(unit), mode), id(unit)):
        found = table.get(key)
        if found is not None:
            return found
    endured = table.get((_ENDURED, id(node), body))
    used = (_GIVEN_UP, id(unit if given_up else node))
    return table.get(_HALF) or endured or table.get(used)


def card_options(card: dict) -> tuple[Option, ...]:
    """Every option of every choice ``card`` prints, once each, in printed order: a mode
    no family reads among them."""
    return tuple(
        dict.fromkeys(
            (
                *(option for _name, option in halves(str(card.get("oracle_id") or ""))),
                *(
                    option
                    for tree in trees_for(dict(card))
                    for option in sorted(_options(tree).values())
                ),
            )
        )
    )
