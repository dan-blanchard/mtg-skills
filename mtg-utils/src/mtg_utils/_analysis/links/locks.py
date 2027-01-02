"""The locks family: what a card's text does to another creature's ability to attack,
to block, or to keep its abilities, as FACTS (ADR-0070's amendment "the quick pass:
locked and blanked creatures"; the owner's decisions 67 and 88).

A link says, for one static a card holds: WHAT is restricted (:attr:`LockLink.what`:
attacking, blocking, both, or every ability: BLANKED), WHOM (the creature an Aura is
attached to, or a group; whose side), how it is HELD (an attachment, or a static on
a group while the source stays), whether a condition or a payment holds it, and how
it is delivered, in the other families' words (the record and use facts every
family's link carries, by name: ``boosts.BoostLink``'s), so the shared use machinery
reads it. Nothing here rules a card in or out (ADR-0070); its number is
``lock_impact.creatures_locked``.

The rules each kind carries in :attr:`LockLink.rule` (``rules-lookup``):

==========  ==========================================================  ========
what        what the rules say                                          rule
==========  ==========================================================  ========
attack      an attack restriction: a creature that can't attack         508.1c
block       a block restriction: a creature that can't block            509.1b
both        both restrictions                                           508.1c
abilities   an ability-removing effect applies in layer 6               613.1f
==========  ==========================================================  ========

Built only from the shared reads: the statics (``reads.iter_static_defs``,
``static_mode_tag``), whose and how many (``taps._object_facts``: the bearer by
``boosts._bearer_side``, a filter's controller by ``reads.controller_side``), a tax
on attacking (``crosswalk.protection._taxes_attacks_on_you``) and the use facts
(``boosts._with_use_facts``). It reads no clause text, no ``.raw`` and no
``.description``. Out of the family: a restriction on the card itself (the owner's
no-value list, N1), evasion ("can't be blocked"), goad and "attacks each combat if
able" (the generic events family's), "its activated abilities can't be activated",
and a one-shot's conferred lock ("target creature can't block this turn", "loses all
abilities until end of turn": the generic events family's and a later batch's).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import legacy, terms
from mtg_utils._analysis.links.boosts import (
    BoostLink,
    _with_use_facts,
    boost_links,
    exclusive_arms_of,
    on_the_other,
)
from mtg_utils._analysis.links.choices import Option, used_on_either, whose_creature
from mtg_utils._analysis.links.deaths import (
    RETYPE,
    _narrowing,
    ability_key,
    leave_links,
)
from mtg_utils._analysis.links.how_often import Event
from mtg_utils._analysis.links.life import _TURNED_LAYOUTS, _unit_way
from mtg_utils._analysis.links.outcomes import Branch
from mtg_utils._analysis.links.supplies import Uses
from mtg_utils._analysis.links.taps import (
    ATTACHED as KEPT_BY_ATTACHED,
)
from mtg_utils._analysis.links.taps import (
    KEEPS_DOWN,
    _names_creatures,
    _object_facts,
    _stolen,
    tap_links,
)
from mtg_utils._card_ir.crosswalk.protection import _taxes_attacks_on_you
from mtg_utils._card_ir.crosswalk.reads import (
    ability_cost,
    filter_core_types,
    iter_static_defs,
    list_field,
    memo_on,
    or_arms,
    static_mode_field,
    static_mode_tag,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Iterator

    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

# ── what is restricted, and its rule ──────────────────────────────────────────────
ATTACK = "attack"
BLOCK = "block"
BOTH = "both"
ABILITIES = "abilities"
#: A static on the bearer that locks nothing alone: its activated abilities can't be
#: activated (CR 602.5), or only its size, types, colours or name are set (batch B3).
RIDES = "rides a lock"
#: An Aura that keeps its creature from untapping and prints no lock: no event of
#: this family's (the taps family has it), the link its points are read by (CR
#: 502.3).
KEPT = "kept down"
#: The kinds of link that count no event here.
EVENTLESS: frozenset[str] = frozenset({RIDES, KEPT})
#: The static modes of a combat restriction, by :attr:`LockLink.what`.
_MODES: dict[str, str] = {
    "CantAttack": ATTACK,
    "CantBlock": BLOCK,
    "CantAttackOrBlock": BOTH,
}
#: phase's modification that removes every ability (CR 613.1f, layer 6).
_BLANK = "RemoveAllAbilities"
#: phase's static mode of "its activated abilities can't be activated".
_NOT_ACTIVATED = "CantBeActivated"
#: phase's modifications that change only what the bearer looks like (CR 613.1c to
#: 613.1e, 613.4b): what a lock leaves of it, no event of their own.
_LOOKS: frozenset[str] = frozenset(
    {
        "AddSubtype",
        "AddType",
        "RemoveAllSubtypes",
        "SetCardTypes",
        "SetColor",
        "SetPower",
        "SetTextName",
        "SetToughness",
    }
)
#: The keyword that keeps a creature from attacking (CR 702.3b).
_DEFENDER = "defender"
RULES: dict[str, str] = {
    ATTACK: "508.1c",
    BLOCK: "509.1b",
    BOTH: "508.1c",
    ABILITIES: "613.1f",
    RIDES: "602.5",
    KEPT: "502.3",
}

# ── how a lock is held (:attr:`LockLink.held`) ────────────────────────────────────
#: a static of the card on the creature it is attached to (an Aura's)
ATTACHED = "attached"
#: a static of the card on a group, while the card stays
STATIC = "static"


@dataclass(frozen=True)
class LockLink:
    """One way a card's text keeps another creature from attacking or blocking, or
    takes its abilities away. Facts, never a verdict."""

    card: str
    #: The rule of :attr:`what` (the module docstring's table).
    rule: str
    #: :data:`ATTACK`, :data:`BLOCK`, :data:`BOTH`, :data:`ABILITIES`,
    #: :data:`RIDES` or :data:`KEPT`.
    what: str
    #: :data:`ATTACHED` or :data:`STATIC`.
    held: str = ""
    #: ``bearer`` (the creature an Aura is attached to) or ``group`` (each a
    #: filter names).
    who: str = ""
    #: ``theirs``, ``yours``, ``either`` (one creature of either side: an Aura's
    #: "enchant creature"), ``each`` (a group of both sides), ``target_player``,
    #: ``""`` (a controller this read cannot place); the bearer's by
    #: ``boosts._bearer_side``.
    side: str = ""
    one_player: bool = False
    types: tuple[str, ...] = ()
    #: Whether an arm names creatures (``taps._object_facts``).
    creature: bool = False
    #: What else the creature arms ask (``deaths._narrowing``'s tokens).
    narrowed: tuple[str, ...] = ()
    #: The static's own condition holds it (a tax, a state): its phase tag.
    condition: str = ""
    #: The condition is "unless its controller pays" for attacking you (a tax).
    tax: bool = False
    #: The ability's stated condition, in the use facts' name (``boosts.
    #: _with_use_facts`` reads it); a static's own condition is :attr:`condition`.
    conditional: bool = False
    #: The creature an attached lock holds is one the same card takes control of
    #: (a ``ChangeController`` static: ``taps._stolen``).
    stolen: bool = False
    #: The same card's Aura also BOOSTS the creature it is attached to (a positive
    #: ``boosts`` link on the bearer: Vow of Duty): an Aura for your own creature.
    boosts_bearer: bool = False
    #: A blank whose card also ends the creature it holds: a ``deaths`` leave link
    #: on the host (Minimus Containment's Treasure sacrifice): the removal number's
    #: event, read there.
    ends_creature: bool = False
    #: What the card's statics leave of the creature an Aura is attached to
    #: (:func:`_leaves`): its power plus toughness where they set both (CR 613.4b),
    #: its power, whether it keeps the creature type (a ``SetCardTypes`` that names no
    #: ``Creature`` ends it: Imprisoned in the Moon) and whether it gains defender.
    left_size: int | None = None
    left_power: int | None = None
    left_creature: bool = True
    left_defender: bool = False
    unit: str = ""
    ability: str = ""
    back_face: bool = False
    #: spell | activated | loyalty | triggered:<event> | static | replacement.
    delivery: str = ""
    repeatable: bool = False
    mana_in: int = 0
    count: int = 1
    any_number: bool = False
    targeted: bool = False
    # ── the removal number's names for what ``impact.timed`` reads ──────────────
    on_host: bool = False
    #: The one of an Aura's two uses it is (``choices.whose_creature``): on a creature
    #: of an opponent's, where another line says what it does on yours.
    option: Option | None = None
    reach: str = "one"
    via: str = ""
    counted_amount: bool = False
    amount: int | None = 1
    # ── the use facts (``boosts.BoostLink``'s, by name; ``boosts._with_use_facts``)
    route: str = "lock"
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
    tap: bool = False
    spends_itself: bool = False
    from_hand: bool = False
    mode: int | None = None
    cast: bool = False
    unpriced: tuple[str, ...] = ()
    step: str = ""
    turns: str = ""
    sorcery_speed: bool = False
    once_a_turn: bool = False
    other_cost: bool = False
    loyalty_ability: bool = False
    gates: tuple[str, ...] = ()
    watch_narrowed: tuple[str, ...] = ()
    watch_subtype: bool = False
    #: The Aura's Enchant line asks more of the creature than being one
    #: (:func:`_host_narrowed`).
    host_narrowed: bool = False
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
    x: int = 0
    attacked: bool = False
    sacrifices: int = 0
    spends: tuple[tuple[str, int], ...] = ()
    counter_uses: Uses | None = None
    untapped_by: str = ""
    needs_copy: bool = False
    random_modes: int = 0
    chapter: int = 0
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None


def _spares_yours(static: object) -> bool:
    """Whether a static lets its creatures block only creatures that aren't yours
    ("Creatures with flying can't ... block creatures you control"): your opponents'
    alone block yours (CR 509.1a), so those can't block at all."""
    if static_mode_tag(static) != "BlockRestriction":
        return False
    blocked = static_mode_field(static, "filter")
    yours = getattr(blocked, "filter", None) if tag_of(blocked) == "Not" else None
    return (
        filter_core_types(yours) == ("Creature",)
        and getattr(yours, "controller", None) == "You"
        and not list_field(yours, "properties")
    )


def _what(static: object) -> str:
    """What a static restricts: its combat mode, or every ability where it
    removes them; ``""`` for anything else."""
    mode = static_mode_tag(static) or ""
    if mode in _MODES:
        return _MODES[mode]
    if _spares_yours(static):
        return BLOCK
    mods = getattr(static, "modifications", None)
    if isinstance(mods, (list, tuple)) and any(tag_of(m) == _BLANK for m in mods):
        return ABILITIES
    return ""


def _rides(static: object) -> bool:
    """Whether a static on the bearer is one that locks nothing alone
    (:data:`RIDES`)."""
    if static_mode_tag(static) == _NOT_ACTIVATED:
        return True
    mods = getattr(static, "modifications", None)
    return (
        isinstance(mods, (list, tuple))
        and bool(mods)
        and all(tag_of(m) in _LOOKS for m in mods)
    )


def _on_its_host(tree: ConceptTree) -> Iterator[object]:
    """What the card's unconditional statics do to the creature it is attached to."""
    for unit in tree.units:
        for static in iter_static_defs(unit.node):
            affected = getattr(static, "affected", None)
            if (
                static is not unit.node
                or affected is None
                or getattr(static, "condition", None) is not None
                or _object_facts(tree, unit, affected, group=True)["who"] != "bearer"
            ):
                continue
            yield from getattr(static, "modifications", None) or ()


def host_lessened(tree: ConceptTree) -> tuple[int, bool]:
    """How much power and toughness together those statics take off that creature ("gets
    -3/-0": 3; 0 where they give as much), and whether it loses its abilities."""
    mods = [(tag_of(mod), getattr(mod, "value", None)) for mod in _on_its_host(tree)]
    given = sum(
        value
        for tag, value in mods
        if tag in ("AddPower", "AddToughness") and isinstance(value, int)
    )
    return max(0, -given), any(tag == "RemoveAllAbilities" for tag, _v in mods)


def _leaves(tree: ConceptTree) -> dict[str, Any]:
    """What the card's unconditional statics leave of the creature it is attached to
    (:attr:`LockLink.left_size` and its three companions)."""
    power = toughness = None
    creature, defender = True, False
    for mod in _on_its_host(tree):
        tag, value = tag_of(mod), getattr(mod, "value", None)
        if tag == "SetPower" and isinstance(value, int):
            power = value
        elif tag == "SetToughness" and isinstance(value, int):
            toughness = value
        elif tag == "SetCardTypes":
            creature = "Creature" in list_field(mod, "core_types")
        elif tag == "AddKeyword":
            named = str(getattr(mod, "keyword", "")).lower()
            defender = defender or named == _DEFENDER
    return {
        "left_size": (
            None if power is None or toughness is None else power + toughness
        ),
        "left_power": power,
        "left_creature": creature,
        "left_defender": defender,
    }


def _is_other_arm(tree: ConceptTree, static: object) -> bool:
    """Whether a static of an Aura is the "otherwise" of an arm that boosts ("+2/+2 as
    long as it's a Human. Otherwise, it can't attack or block"): its caster puts it on a
    creature of an opponent's that meets it, so its condition is met by the choice."""
    cond = getattr(static, "condition", None)
    return (
        "Aura" in tree.card_subtypes
        and on_the_other(cond)
        and terms.condition_leaf(cond) in exclusive_arms_of(tree)
    )


def _condition_facts(static: object, *, met: bool = False) -> dict[str, Any]:
    cond = None if met else getattr(static, "condition", None)
    tag = tag_of(cond) or ""
    return {"condition": tag, "tax": bool(tag) and _taxes_attacks_on_you(cond)}


def _base(tree: ConceptTree, index: int, unit: AbilityUnit) -> LockLink:
    way = _unit_way(tree, unit)
    paid = ability_cost(getattr(way.ability, "cost", None)) if way.ability else None
    return LockLink(
        card=tree.name,
        rule="",
        what="",
        delivery=way.delivery,
        repeatable=way.repeatable,
        mana_in=paid.mana if paid else 0,
        option=whose_creature(tree, yours=False) if used_on_either(tree) else None,
        unit=f"{tree.name}|{index}",
        ability=ability_key(tree, index, unit),
    )


def _static_links(
    tree: ConceptTree, unit: AbilityUnit, base: LockLink
) -> list[LockLink]:
    """The unit's own statics that lock or blank another creature: on the one it
    is attached to (:data:`ATTACHED`), or on a group (:data:`STATIC`)."""
    out: list[LockLink] = []
    for static in iter_static_defs(unit.node):
        what = _what(static) if static is unit.node else ""
        if not what and static is unit.node and _rides(static):
            what = RIDES
        affected = getattr(static, "affected", None)
        if not what or affected is None or tag_of(affected) == "SelfRef":
            continue
        facts = _object_facts(tree, unit, affected, group=True)
        if what == RIDES and facts["who"] != "bearer":
            continue
        # "can't attack you" binds the opponents' creatures alone: the creatures
        # that may attack are the active player's (CR 506.2, 508.1a), so your own
        # never attack you
        other = _is_other_arm(tree, static)
        arm = base.option
        if other and facts["who"] == "bearer":
            facts["side"] = "theirs"
            # one cast is this arm or the boost's, as an Aura's two uses are
            arm = whose_creature(tree, yours=False)
        if facts["side"] == "each" and (
            isinstance(getattr(static, "attack_defended", None), str)
            or _spares_yours(static)
        ):
            facts["side"] = "theirs"
        out.append(
            replace(
                base,
                option=arm,
                rule=RULES[what],
                what=what,
                held=ATTACHED if facts["who"] == "bearer" else STATIC,
                stolen=facts["who"] == "bearer" and _stolen(tree),
                **facts,
                **_condition_facts(static, met=other),
            )
        )
    return out


def _opponent_ends_it(tree: ConceptTree) -> bool:
    """Whether an activated ability of the card destroys the card itself and only
    the opponents may activate it (Detention Vortex's "{3}: Destroy this Aura. Only
    your opponents may activate this ability": ``activator_filter`` Opponent)."""
    return any(
        getattr(node, "kind", None) == "Activated"
        and tag_of(getattr(node, "activator_filter", None)) == "Opponent"
        and tag_of(getattr(node, "effect", None)) == "Destroy"
        and tag_of(getattr(getattr(node, "effect", None), "target", None)) == "SelfRef"
        for node in (unit.node for unit in tree.units)
    )


def _boosts_bearer(tree: ConceptTree) -> bool:
    """Whether the card's own boosts links add to the power or toughness of the
    creature it is attached to (``boosts.boost_links``: held ATTACHED, on the
    bearer, positive)."""
    return any(
        link.held == ATTACHED
        and link.who == "bearer"
        and ((link.power or 0) > 0 or (link.toughness or 0) > 0)
        for link in boost_links(tree)
    )


def _host_narrowed(tree: ConceptTree) -> bool:
    """Whether the card's Enchant filter narrows the creature beyond "creature" or
    who controls it: every creature arm asks something ("nonland permanent" asks
    nothing of a creature), or phase gives no filter for a line that does."""
    enchant = tree.card_enchant_filter
    if enchant is None:
        return tree.card_enchant_unread
    arms = [arm for arm in or_arms(enchant) if _names_creatures(arm)]
    return bool(arms) and all(set(_narrowing(arm)) - {"Non:Land"} for arm in arms)


def _kept_links(tree: ConceptTree) -> list[LockLink]:
    """The link of a card whose Aura keeps an opposing creature from untapping by
    an unconditional static (:data:`KEPT`), at most one."""
    for tap in tap_links(tree):
        if (
            tap.verb != KEEPS_DOWN
            or tap.kept_by != KEPT_BY_ATTACHED
            or not tap.creature
            or tap.stolen
            or tap.side == "yours"
            or legacy.A_CONDITION in tap.unpriced
        ):
            continue
        index = int(tap.unit.rsplit("|", 1)[1])
        unit = tree.units[index]
        link = replace(
            _base(tree, index, unit),
            rule=RULES[KEPT],
            what=KEPT,
            held=ATTACHED,
            who="bearer",
            side=tap.side,
            types=tap.types,
            creature=True,
            narrowed=tap.narrowed,
            on_host=True,
        )
        return cast(
            "list[LockLink]",
            _with_use_facts(tree, unit, cast("list[BoostLink]", [link])),
        )
    return []


def _tree_links(tree: ConceptTree) -> tuple[LockLink, ...]:
    links: list[LockLink] = []
    boosts = _boosts_bearer(tree)
    # the removal number's event: a retyping Aura's own link
    ends = any(link.on_host and link.route == RETYPE for link in leave_links(tree))
    opponent_ends = _opponent_ends_it(tree)
    leaves = _leaves(tree)
    for index, unit in enumerate(tree.units):
        base = _base(tree, index, unit)
        got = _static_links(tree, unit, base)
        # the use facts and the conservative rule's words, as the tap links carry
        # them (one shared walk: ``boosts._with_use_facts`` reads them by name)
        for link in cast(
            "list[LockLink]",
            _with_use_facts(tree, unit, cast("list[BoostLink]", got)),
        ):
            attached = link.held == ATTACHED
            links.append(
                replace(
                    link,
                    boosts_bearer=attached
                    and boosts
                    and not (link.side == "theirs" and _is_other_arm(tree, unit.node)),
                    ends_creature=attached and link.what == ABILITIES and ends,
                    opponent_decides=link.opponent_decides
                    or (attached and opponent_ends),
                    **(leaves if attached else {}),
                )
            )
    # a static that locks nothing alone is a link only beside a lock or a keep-down
    locked = any(link.held == ATTACHED and link.what != RIDES for link in links) or any(
        link.verb == KEEPS_DOWN and link.kept_by == KEPT_BY_ATTACHED
        for link in tap_links(tree)
    )
    links = [link for link in links if locked or link.what != RIDES]
    if not any(link.held == ATTACHED for link in links):
        links += _kept_links(tree)
    narrowed = _host_narrowed(tree)
    return tuple(
        replace(link, host_narrowed=narrowed) if link.held == ATTACHED else link
        for link in links
    )


def lock_links(tree: ConceptTree) -> tuple[LockLink, ...]:
    """Every lock link one tree's text makes. Walked once a tree
    (``reads.memo_on``)."""
    return memo_on(tree, "_xw_lock_links", _tree_links)


@card_read("lock_links")
def card_lock_links(card: dict) -> tuple[LockLink, ...]:
    """:func:`lock_links` over every face's tree of ``card``; a link on a face the
    card reaches only by transforming says so (``back_face``, as the tap links)."""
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
        for link in lock_links(tree)
    )


__all__ = [
    "ABILITIES",
    "ATTACHED",
    "ATTACK",
    "BLOCK",
    "BOTH",
    "EVENTLESS",
    "KEPT",
    "RIDES",
    "RULES",
    "STATIC",
    "LockLink",
    "card_lock_links",
    "lock_links",
]
