"""An opponent's creature TAKEN: the facts (ADR-0070's amendment "a creature taken").

A creature changes its controller by an instruction ("gain control of target
creature": phase's ``GainControl``) or by a static of an Aura on the creature it
enchants ("you control enchanted creature": ``ChangeController``, CR 613.1b, layer
2). It leaves nobody's battlefield (CR 700.4 calls only a graveyard "dies"), so no
death link reads it. The one walk reads the tree: how long you hold it
(:attr:`TakeLink.lasts`), whether it can fight for you (:attr:`TakeLink.fights`),
whether it can attack at once (:attr:`TakeLink.hasty`, CR 302.6) and the size an
Aura sets it to. It reads no clause text. The use facts are a mill link's, by
inheritance: one list of fields, no third copy. Out: a swap (``ExchangeControl``:
learned), a permanent given away (``GiveControl``), every creature at once
(``GainControlAll``).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links.boosts import (
    BoostLink,
    _record_facts,
    _with_use_facts,
)
from mtg_utils._analysis.links.choices import option_of
from mtg_utils._analysis.links.deaths import ability_key
from mtg_utils._analysis.links.life import _unit_way
from mtg_utils._analysis.links.locks import _leaves, host_lessened
from mtg_utils._analysis.links.mill import MillLink
from mtg_utils._analysis.links.taps import _object_facts, _stated_condition
from mtg_utils._card_ir.crosswalk.boosts import named_object
from mtg_utils._card_ir.crosswalk.reads import (
    ability_cost,
    bars_the_fight,
    effect_target_count,
    effect_wrapper_field,
    filter_predicates,
    final_chapter,
    fixed_count,
    iter_static_defs,
    iter_typed_nodes,
    list_field,
    memo_on,
    static_modes,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

RULE = "613.1b"
#: :attr:`TakeLink.lasts`: for good; while an Aura stays on it; while you control the
#: card (or it stays on the battlefield); until this turn ends; anything else.
FOR_GOOD, WHILE_AURA, WHILE_HOST, ONE_TURN, UNREAD = (
    "for good",
    "aura",
    "host",
    "one turn",
    "unread",
)
_LASTS: dict[str, str] = {
    "WhileControllingHost": WHILE_HOST,
    "WhileHostOnBattlefield": WHILE_HOST,
    "UntilEndOfTurn": ONE_TURN,
}


@dataclass(frozen=True)
class TakeLink(MillLink):
    """One way a card's text takes an opponent's creature. Facts, never a verdict."""

    #: How long you hold it (:data:`FOR_GOOD` and its kin).
    lasts: str = UNREAD
    #: The final chapter of a Saga that takes it, 0 for any other card: on its own turn
    #: the Saga is sacrificed (CR 715.4).
    last_chapter: int = 0
    #: Whether it can attack or block for you: the card does not forbid both, nor
    #: keep it tapped (Tractor Beam, Possession Engine).
    fights: bool = True
    #: Whether the same ability gives it haste (CR 302.6, 702.10b).
    hasty: bool = False
    #: Power plus toughness where the card sets them, else ``None``.
    left_size: int | None = None
    #: How much power and toughness together the card takes off it for good, and whether
    #: it loses its abilities (``locks.host_lessened``: "gets -3/-0 and loses all
    #: abilities").
    less: int = 0
    blank: bool = False
    #: Whether what is taken is a creature, and only that.
    creature: bool = True
    #: The narrowing of whom it takes (``taps._narrowing``'s tokens).
    narrowed: tuple[str, ...] = ()
    #: Where the power it may take is told against the card's own: how much more than
    #: that power it may be ("with lesser power": one less).
    over_own: int | None = None
    #: The mana value that all the creatures one use takes may have together ("up to two
    #: target creatures with total mana value 6 or less"); ``None`` where none is said.
    total: int | None = None
    #: The power that bound prints itself: the counters its own line has just put on an
    #: Army ("power less than or equal to the amassed Army's power").
    army: int | None = None


def _modes(node: object) -> set[str]:
    """The static modes the statics under ``node`` set."""
    return set(static_modes(node))


def _barred(modes: set[str]) -> bool:
    return bars_the_fight(modes)


def _enchants_a_creature(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether the creature is what the Aura's Enchant line names (Steal Artifact:
    an artifact; Confiscate: any permanent). A line phase drops ("Enchant creature or
    Spacecraft", Tractor Beam) leaves no filter and reads as a creature."""
    host = tree.card_enchant_filter
    return host is None or _object_facts(tree, unit, host, group=False)["types"] == (
        "Creature",
    )


def _gives_haste(unit: AbilityUnit) -> bool:
    """Whether the unit gives the creature it takes haste."""
    return any(
        tag_of(node) == "AddKeyword" and str(getattr(node, "keyword", "")) == "Haste"
        for node in iter_typed_nodes(unit.node)
    )


#: What a comparison leaves over the figure it is made with.
_OVER: dict[str, int] = {"LE": 0, "LT": -1}
#: The card itself, as the source of an ability; phase writes an enters trigger's
#: "creature with lesser power" as the object a cost was paid with.
_ITSELF = frozenset({"Source", "CostPaidObject"})


def _its_army(unit: AbilityUnit, target: object) -> int | None:
    """:attr:`TakeLink.army` of the object ``target`` names: the fixed number of
    counters the same ability amasses (CR 701.47a: on a 0/0, where no Army was)."""
    asked = [p for p in list_field(target, "properties") if tag_of(p) == "PtComparison"]
    if len(asked) != 1:
        return None
    qty = getattr(getattr(asked[0], "value", None), "qty", None)
    small = getattr(asked[0], "comparator", None) == "LE"
    if not small or tag_of(getattr(qty, "scope", None)) != "AmassedArmy":
        return None
    made = [
        fixed_count(getattr(c.node, "count", None))
        for c in unit.effects
        if tag_of(c.node) == "Amass"
    ]
    return made[0] if len(made) == 1 else None


def _how_many(unit: AbilityUnit, node: object) -> tuple[int, int | None]:
    """How many creatures one use of ``node`` takes at most, and their total mana value
    (:attr:`TakeLink.total`); one alone under any other bound on them together."""
    many = effect_target_count(unit.node, node)
    bounds: Any = effect_wrapper_field(unit.node, node, "target_constraints")
    if not (many > 1 and isinstance(bounds, (list, tuple)) and bounds):
        return many, None
    most = fixed_count(bounds[0].value) if tag_of(bounds[0]) == "Total" else None
    read = len(bounds) == 1 and most is not None
    if not read or (bounds[0].property, bounds[0].comparator) != ("ManaValue", "LE"):
        return 1, None
    return many, most


def _over_own(target: object) -> int | None:
    """:attr:`TakeLink.over_own` of the filter ``target``."""
    for asked in list_field(target, "properties"):
        over = _OVER.get(str(getattr(asked, "comparator", "")))
        if getattr(asked, "stat", None) != "Power" or over is None:
            continue
        value: Any = getattr(asked, "value", None)
        if tag_of(value) == "Offset":
            over, value = over + value.offset, value.inner
        own: Any = getattr(value, "qty", None)
        if tag_of(own) == "Power" and tag_of(own.scope) in _ITSELF:
            return over
    return None


def _unit_links(tree: ConceptTree, index: int, unit: AbilityUnit) -> list[TakeLink]:
    way = _unit_way(tree, unit)
    paid = ability_cost(getattr(way.ability, "cost", None)) if way.ability else None
    base = TakeLink(
        card=tree.name,
        rule=RULE,
        verb="GainControl",
        side="theirs",
        one_player=True,
        count=1,
        delivery=way.delivery,
        repeatable=way.repeatable,
        mana_in=paid.mana if paid else 0,
        unit=f"{tree.name}|{index}",
        ability=ability_key(tree, index, unit),
    )
    out: list[TakeLink] = []
    # an emblem's own trigger is the emblem's (Dack Fayden: the event is the emblem)
    emblems = {
        id(node)
        for made in iter_typed_nodes(unit.node)
        if tag_of(made) == "CreateEmblem"
        for node in iter_typed_nodes(made)
    }
    for node in iter_typed_nodes(unit.node):
        if tag_of(node) != "GainControl" or id(node) in emblems:
            continue
        target = getattr(node, "target", None)
        held = effect_wrapper_field(unit.node, node, "duration")
        if tag_of(target) == "ParentTarget":
            target = named_object(unit, node) or target
        facts = _object_facts(tree, unit, target, group=False)
        # "target artifact or creature", "target permanent": the creature is the better
        # take of what it may name (a choice at its best option)
        # (not "permanent you own but don't control": yours, back again)
        any_kind = facts["creature"] or facts["types"] == ("Permanent",)
        any_kind = any_kind and "Owned" not in filter_predicates(target)
        count, total = _how_many(unit, node)
        out.append(
            replace(
                base,
                count=count,
                total=total,
                option=option_of(tree, unit, node=node),
                lasts=FOR_GOOD
                if held is None
                else _LASTS.get(tag_of(held) or str(held), UNREAD),
                last_chapter=final_chapter(tree),
                fights=not _barred(_modes(unit.node)),
                hasty=_gives_haste(unit),
                creature=tag_of(target) in ("Typed", "Or") and any_kind,
                narrowed=tuple(facts["narrowed"]),
                over_own=_over_own(target),
                army=_its_army(unit, target),
                conditional=_stated_condition(tree, node),
                **_record_facts(tree, node),
            )
        )
    if any(
        tag_of(mod) == "ChangeController"
        for static in iter_static_defs(unit.node)
        for mod in list_field(static, "modifications")
    ):
        everywhere = {m for u in tree.units for m in _modes(u.node)}
        less, blank = host_lessened(tree)
        out.append(
            replace(
                base,
                verb="ChangeController",
                lasts=WHILE_AURA,
                fights=not _barred(everywhere),
                creature=_enchants_a_creature(tree, unit),
                left_size=_leaves(tree)["left_size"],
                less=less,
                blank=blank,
            )
        )
    return out


def _tree_links(tree: ConceptTree) -> tuple[TakeLink, ...]:
    links: list[TakeLink] = []
    for index, unit in enumerate(tree.units):
        got = _unit_links(tree, index, unit)
        links += cast(
            "list[TakeLink]",
            _with_use_facts(tree, unit, cast("list[BoostLink]", got)),
        )
    return tuple(links)


def take_links(tree: ConceptTree) -> tuple[TakeLink, ...]:
    """Every take one tree's text makes, walked once a tree (``reads.memo_on``)."""
    return memo_on(tree, "_xw_take_links", _tree_links)


@card_read("take_links")
def card_take_links(card: dict) -> tuple[TakeLink, ...]:
    """:func:`take_links` over ``card``'s front face; a take on another face builds
    no link (its arrival is unread)."""
    front = str(card.get("name") or "").split(" // ")[0]
    return tuple(
        link
        for tree in trees_for(card)
        if tree.name == front
        for link in take_links(tree)
    )
