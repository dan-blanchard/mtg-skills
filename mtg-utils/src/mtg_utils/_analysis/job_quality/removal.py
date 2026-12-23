"""Removal — how well a card does single-target permanent removal (the
``interaction`` role's removal half; sweepers are the board-wipe job), and
since 2026-10-31 whether a card counters a spell at all.

Fitted on the 2,598 noncreature, non-planeswalker cards whose main job is
single-target removal: cross-validated Spearman 0.40 against play-rate; the
precon guides' removal adds sit at the 79th percentile of their color identity's
removal by this read (95th by play-rate — the rest is card age and reprints).
A free alternative cost (Snuff Out, Deadly Rollick) costs nothing. Too weak to
order candidates; it GATES them (``JobRead.orders``).

A counterspell is read as an answer too (``_counter_answers``): the read saw only
removal, so a counterspell could replace another counterspell but never a removal
spell the read scored — Fierce Guardianship, Swan Song and Arcane Denial sat in
the top fifteen of five held-out decks' interaction pages and failed the job gate
(2026-10-31). Its features are the shared ones (cost, instant, unconditional
when it counters any spell); none were fitted on counterspells, so it is a
membership read there, as the interaction job's read is anyway.

Since ADR-0070's amendment "the interaction job read reads the links" (the
owner's ruling of 2026-12-12) a removal answer is a link of the derived links'
removal view the template's rows count (``labels.removes_for_the_row``: a
permanent an opponent controls leaves, by an effect, not straight back, by no
planeswalker's ultimate), no sweep; what it takes, where it goes, whether a
player must give it up and on what condition are the link's facts. A
counterspell stays a hand-written read of the card's trees
(:func:`_counter_answers`): no permanent leaves.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from mtg_utils._analysis.job_quality._common import (
    ENTERS,
    KILL_SIZE,
    activation_mana,
    cast_cost,
    free_cast,
    land_back,
    unit_kind,
    unpriced,
    weighed,
)
from mtg_utils._analysis.links.labels import (
    a_shrink_left_out,
    kills_one_by_its_route,
    removal_links,
    removes_for_the_row,
)
from mtg_utils._analysis.signal_trees import signal_trees_for
from mtg_utils._card_ir.crosswalk import (
    PERMANENT_CARD_TYPES,
    at_instant_speed,
    is_self_sacrifice,
    iter_cost_leaves,
    tag_of,
)
from mtg_utils._card_ir.crosswalk.reads import (
    filter_inzone_zones,
    iter_typed_nodes,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Sequence

    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._card_ir.crosswalk import AbilityUnit, ConceptTree

#: Removal whose condition phase drops whole, leaving no condition node and no
#: filter predicate (v0.104.0): Winnow destroys its target only "if another
#: permanent with the same name is on the battlefield", so it reads as the
#: conditional answer it is. Gated on the drop — a unit that carries a condition
#: reads it itself — and retired by ``test_winnow_condition_dropped_canary`` once
#: phase types the clause. The only commander-legal card of its shape (census
#: 2026-10-24: "with the same name" over every card the read scores).
_CONDITION_DROPPED = frozenset({"Winnow"})


@dataclass(frozen=True)
class _Answer:
    """One removal effect: how it removes, what it reaches, under what terms."""

    # exile | destroy | tuck | edict | sacrifice | damage | shrink | fight |
    # bounce | counter
    mode: str
    breadth: int  # how many permanent types it can answer (0-6)
    # a condition, a restriction on the target other than its card type, or a
    # fight or bite (:func:`_names_a_condition`, :func:`_needs_your_creature`)
    conditional: bool
    amount: int | None  # damage dealt / toughness taken away; None = not a sized effect
    kind: str  # spell | etb | activated | activated_sac | trigger | granted | static
    instant: bool  # usable in response (``crosswalk.at_instant_speed``)
    act_mana: int | None  # an activated ability's mana cost
    # a sacrifice each opponent must make (not one target player): one another
    # player may decline reads none (the owner's ruling of 2026-12-12)
    edict_each: bool
    opp_only: bool  # it can take only an opponent's permanent
    until_leaves: bool  # an exile that lasts until the card leaves (CR 610.3)
    creatures: bool = False  # it can answer a creature


def _breadth(types: frozenset[str]) -> int:
    """How many permanent card types (CR 110.4) ``types`` names, a
    ``Permanent`` naming all of them."""
    reach = set(types)
    if "Permanent" in reach:
        reach |= PERMANENT_CARD_TYPES
    return len(reach & PERMANENT_CARD_TYPES)


#: The routes of one damage instruction: a creature dealt lethal damage, a
#: planeswalker's loyalty and a battle's defense (CR 120.3c, 120.3h). Damage
#: to "any target" (CR 115.4) is one link of each, so they are one answer.
_DAMAGE_ROUTES = frozenset({"damage", "loyalty", "defense"})

#: A link's narrowing tokens that are no condition (``deaths._type_word_token``):
#: a "non-" word ("nonland permanent": ``Non:Land``; "non-Fox creature":
#: ``Non:Fox``) and a second card type of one object ("target artifact
#: creature": ``Type:Artifact``). A "non-" word naming a subtype mostly leaves
#: out the card itself or its own kind (Werefox Bodyguard's "other target
#: non-Fox creature"): neither the coordinator's G144 (2) nor (3) places it,
#: so it stays as the read took it before.
_NO_CONDITION_WORDS = ("Non:", "Type:")


def _names_a_condition(token: str) -> bool:
    """Whether a narrowing token (:attr:`DeathLink.narrowed`) restricts WHAT
    can be taken by something other than its card type, a condition (the
    coordinator's G144 (2)): a subtype ("target Wall", "target attacking or
    blocking Dragon": ``Subtype:…``), a colour, a keyword or quality, a
    mana-value or power bound, a supertype. A card type is breadth
    (:data:`_NO_CONDITION_WORDS`). Whose the permanent is ("you don't
    control", "another") is no narrowing token (``deaths._NOT_NARROWING``,
    the filter's controller) and no condition (G144 (3))."""
    return not token.startswith(_NO_CONDITION_WORDS)


def _needs_your_creature(link: DeathLink) -> bool:
    """Whether a link removes only by a creature's power (a fight or a bite),
    usually but not always its controller's: a fight
    (route ``fight``, CR 701.14a) or a bite (``DeathLink.bite``: damage a
    creature deals equal to its power). Neither is an unconditional answer:
    it kills only where that creature is there and big enough (the
    coordinator's G144 (1); the removal number reads both below a kill)."""
    return link.route == "fight" or link.bite


def _mode(link: DeathLink) -> str:
    """How the link removes, by its route and where the permanent goes."""
    if link.route in _DAMAGE_ROUTES:
        return "damage"
    if link.route == "sacrifice":
        return "edict" if link.giver else "sacrifice"
    if link.route == "move":
        return {"exile": "exile", "library": "tuck", "hand": "bounce"}.get(
            link.to, "destroy"
        )
    return link.route  # destroy | fight | shrink


def _sweeps(link: DeathLink) -> bool:
    """Whether a removal link is a sweep the read leaves to the board-wipe job,
    as the walk left out phase's mass tags (``DestroyAll``, ``ChangeZoneAll``,
    ``ChooseAndSacrificeRest`` …): it reaches every
    permanent its filter names (``reach`` all), or every player it names gives
    up what the text leaves them no pick of ("Each player chooses ... then
    sacrifices the rest" — Global Ruin, phase's ``ChooseAndSacrificeRest``:
    ``each_player`` with no ``giver``). An edict on each player, who picks the
    permanent, is an answer (Grave Pact: ``edict_each``). A move each player
    makes is one each of them picked (``DeathLink.each_player`` on a move), so
    it is an answer with or without a named giver (Summon: Valefor)."""
    return link.reach == "all" or (
        link.each_player and not link.giver and link.route != "move"
    )


def _hands_out_its_own_sacrifice(link: DeathLink) -> bool:
    """Whether a removal link is a sacrifice a triggered ability the card hands
    out makes its holder give up itself, as no single answer: a tax or a
    drawback a static hands to the permanents it names ("All artifacts have
    'At the beginning of your upkeep, sacrifice this artifact unless you pay
    ...'"), on any side (the coordinator's G140 (4)). Read off the link's
    facts alone: the route ``sacrifice``; ``delivery`` ``granted:triggered``
    (a granted ability, ``deaths._granted_links``, of the triggered kind);
    no ``giver`` (no player picks the permanent: the ability's "this" is its
    holder); not ``targeted``; not ``on_host`` (an Aura's grant to the one
    creature it enchants stays an answer); at any ``whose``. A granted
    sacrifice a player picks (an edict, with a ``giver``) stays an answer,
    and so does a granted destroy."""
    return (
        link.route == "sacrifice"
        and link.delivery == "granted:triggered"
        and not link.giver
        and not link.targeted
        and not link.on_host
    )


def _answer_links(card: dict, trees: Sequence[ConceptTree]) -> list[list[DeathLink]]:
    """The card's removal answers on the links, each a list of the links of one
    instruction: a removal link the template's rows count
    (``labels.removes_for_the_row``: no planeswalker's ultimate, the
    coordinator's G118) that is no sweep (:func:`_sweeps`: the board-wipe
    job's), no sacrifice a granted trigger makes its holder give up itself
    (:func:`_hands_out_its_own_sacrifice`: a tax or drawback handed to a
    population) and no shrink the owner left out (``labels.a_shrink_left_out``: a
    switch of power and toughness or a buff's drawback, as the ``removal``
    preset's toughness arm reads it; the coordinator's G140 (3)). The
    damage links of one instruction (:data:`_DAMAGE_ROUTES`: "any target" is a
    creature's, a planeswalker's and a battle's) are one answer, and none
    where no link of them takes a permanent outright by its route
    (``labels.kills_one_by_its_route``, the ``removal`` key's own test): damage
    that can only remove a planeswalker, which the owner took out of the key
    (2026-12-12; the coordinator's G140 (2): Lava Axe)."""
    face = {tree.name: tree for tree in trees}
    answers: list[list[DeathLink]] = []
    damage: dict[tuple, list[DeathLink]] = {}
    for link in removal_links(card):
        tree = face.get(link.card)
        if (
            not removes_for_the_row(link)
            or _sweeps(link)
            or _hands_out_its_own_sacrifice(link)
            or (tree is not None and a_shrink_left_out(tree, link))
        ):
            continue
        if link.route not in _DAMAGE_ROUTES:
            answers.append([link])
            continue
        key = (
            link.card,
            link.ability,
            link.delivery,
            link.verb,
            link.amount,
            link.targeted,
            link.whose,
            link.narrowed,
            link.conditional,
            link.branch,
        )
        if key not in damage:
            damage[key] = []
            answers.append(damage[key])
        damage[key].append(link)
    return [
        links
        for links in answers
        if links[0].route not in _DAMAGE_ROUTES
        or any(kills_one_by_its_route(link) for link in links)
    ]


def _ability_units(tree: ConceptTree, link: DeathLink) -> list[AbilityUnit]:
    """The unit of ``tree`` the link is read from: ``DeathLink.unit_index``,
    the index of the unit whose walk built it (``deaths.death_links`` sets it
    on every link that walk makes, a delayed or granted one it sets up
    included, over the same ``trees_for`` tree). It is exact where two
    abilities share a key and an instruction, where the ability key and the
    instruction's verb are not: Trigon of Corruption's two {T} abilities both
    put a counter, and only one removes a charge counter to do it. A link no
    unit's walk built (a keyword's or a rule's own: index -1) has none."""
    if 0 <= link.unit_index < len(tree.units):
        return [tree.units[link.unit_index]]
    return []


def _unit_kind(unit: AbilityUnit) -> str:
    """The base kind (``_common.unit_kind``), with ``activated_sac`` for an
    activation that asks a non-mana cost beyond tapping (a sacrifice, a life
    payment, a discard): the one-shot or conditional shape (Goblin Firebomb,
    Aetherflux)."""
    kind = unit_kind(unit)
    if kind == "activated":
        leaves = {tag_of(n) for n in iter_cost_leaves(getattr(unit.node, "cost", None))}
        return "activated" if leaves <= {"Mana", "Tap", "Untap"} else "activated_sac"
    return kind


def _activation_kind(units: Sequence[AbilityUnit]) -> str:
    """An activated ability's kind (:func:`_unit_kind`): ``activated`` where
    one of its units asks only mana and tapping, ``activated_sac`` where each
    asks more."""
    kinds = {_unit_kind(unit) for unit in units if unit.kind == "Activated"}
    return "activated_sac" if kinds and "activated" not in kinds else "activated"


def _delivery_kind(link: DeathLink, units: Sequence[AbilityUnit]) -> str:
    """The answer's kind off the link's delivery (``via`` for a delayed
    trigger: the ability that creates it)."""
    delivery = link.via or link.delivery
    if delivery in ("spell", "on_resolution"):
        return "spell"
    if delivery == "activated":
        return _activation_kind(units)
    if delivery.startswith("triggered:"):
        return "etb" if delivery.removeprefix("triggered:") in ENTERS else "trigger"
    if delivery.startswith("granted:"):
        return "granted"
    return "static"


def _answer(
    card: dict, trees: Sequence[ConceptTree], links: list[DeathLink]
) -> _Answer:
    """One answer off the links of one instruction (:func:`_answer_links`)."""
    link = links[0]
    tree = next((t for t in trees if t.name == link.card), None)
    units = _ability_units(tree, link) if tree is not None else []
    kind = _delivery_kind(link, units)
    if kind.startswith("activated"):
        instant = (
            tree is None or not units or any(at_instant_speed(tree, u) for u in units)
        )
    else:
        instant = tree is not None and at_instant_speed(tree, None)
    types = frozenset(t for lk in links for t in lk.types)
    return _Answer(
        mode=_mode(link),
        breadth=_breadth(types),
        conditional=link.conditional
        or link.cast_elsewhere
        or _needs_your_creature(link)
        or any(_names_a_condition(t) for t in link.narrowed)
        or card.get("name") in _CONDITION_DROPPED,
        amount=link.amount,
        kind=kind,
        instant=instant,
        act_mana=link.mana if kind.startswith("activated") else None,
        edict_each=link.route == "sacrifice"
        and bool(link.giver)
        and link.each_player
        and link.certain,
        opp_only=link.whose == "theirs",
        until_leaves=link.back == "until_leaves",
        creatures=any(lk.creature for lk in links),
    )


def _answers(card: dict) -> list[_Answer]:
    """The card's answers: its removal on the links (:func:`_answer_links`),
    and, hand-written, the spells it counters (:func:`_counter_answers`)."""
    trees = trees_for(card, bulk=card)
    out = [_answer(card, trees, links) for links in _answer_links(card, trees)]
    out.extend(_counter_answers(signal_trees_for(card, bulk=card)))
    return out


def _counters_a_spell(target: object) -> tuple[bool, bool]:
    """Whether a ``Counter`` effect's target reaches a SPELL on the stack (a
    ``StackSpell`` filter, or a card in the Stack zone — Disallow's "spell,
    activated ability, or triggered ability"), and whether it names a class of
    spells (Negate's noncreature, Essence Scatter's creature, Swan Song's three
    types). A counter of an ability alone (Stifle) reaches no spell."""
    spell = named = False
    for n in iter_typed_nodes(target):
        tag = tag_of(n)
        if tag == "StackSpell" or (
            tag == "Typed" and "Stack" in filter_inzone_zones(n)
        ):
            spell = True
        if tag == "Typed" and getattr(n, "type_filters", None):
            named = True
    return spell, named


def _counter_answers(trees: Sequence[ConceptTree]) -> list[_Answer]:
    """A counterspell's answers: one per ``Counter`` effect that reaches a spell
    (:func:`_counters_a_spell`). Breadth 0 (it answers no permanent type);
    conditional when it counters a class of spells or its unit carries a
    condition. An "unless its controller pays" (Mana Leak) is not read: the
    interaction read gates, and a soft counter is still a counterspell."""
    out: list[_Answer] = []
    for tree in trees:
        for unit in tree.units:
            for c in unit.effect_concepts("counter_spell"):
                if tag_of(c.node) != "Counter":
                    continue
                spell, named = _counters_a_spell(getattr(c.node, "target", None))
                if not spell:
                    continue
                out.append(
                    _Answer(
                        mode="counter",
                        breadth=0,
                        conditional=named
                        or getattr(unit.node, "condition", None) is not None,
                        amount=None,
                        kind=_unit_kind(unit),
                        instant=at_instant_speed(tree, unit),
                        act_mana=activation_mana(unit),
                        edict_each=False,
                        opp_only=False,
                        until_leaves=False,
                    )
                )
    return out


#: Removal's weights, log10 play-rate per unit (ridge fit, 2026-10-19, rounded;
#: the land-back bonus capped — 33 cards fitted +1.15).
WEIGHTS: dict[str, float] = {
    "breadth": 0.06,  # per permanent type it can answer
    "unconditional": 0.15,  # no filter predicate, mana-value bound or condition
    "cheap": 0.20,  # costs 2 or less
    "three": 0.13,  # costs 3
    "instant": 0.09,  # an instant, flash, or an activated ability
    "cheap_instant_unconditional": 0.07,
    "small": -0.18,  # damage or a shrink under ``KILL_SIZE``
    "exile": 0.07,
    "edict_each": 0.35,  # each opponent sacrifices
    "etb": 0.16,  # rides a permanent entering (a body or an O-Ring)
    "land_back": 0.40,  # a modal double-faced card whose back is a land
    "activated_sac": -0.37,  # repeatable only at a sacrifice or a life payment
    "opp_only": 0.04,
    # Hand-set (ADR-0060's 2026-10-20 amendment), not fitted: an exile that lasts
    # until the card leaves ends when the card goes on its own. An Aura is put
    # into its owner's graveyard once the creature it enchants leaves (CR
    # 704.5m), so Sheltered by Ghosts' exile is as safe as your creature; a
    # card that sacrifices itself on a trigger (Static Prison's each-turn energy
    # payment) gives its exile back within a few turns. Play-rate scored both
    # like Cast Out (0.86, top of the read).
    "aura_host": -0.3,
    "self_sacrifice": -0.5,
}


def _spell_sacrifices(trees: Sequence[ConceptTree]) -> bool:
    """Whether every spell unit of the card asks a sacrifice as its cost:
    Fling's and Bone Splinters' "As an additional cost to cast this spell,
    sacrifice a creature" — a card and a body for one answer, the same
    price as an activation's sacrifice (``activated_sac``). Fling read as
    free any-target removal and replaced Palace Jailer in Riders of Rohan
    (2026-11-02)."""
    spells = [
        unit
        for tree in trees
        for unit in tree.units
        if unit.origin == "ability" and unit.kind == "Spell"
    ]
    # Only a cost every cast pays: a sacrifice paid by choice in place of the
    # mana cost (Fireblast's Mountains, the Flares) or as a keyword's cost
    # (Lava Dart's flashback) leaves the card castable for mana alone
    # (``ConceptNode.cost_surface``).
    return bool(spells) and all(
        any(
            cn.concept == "sacrifice" and not cn.cost_surface
            for cn in (unit.costs or ())
        )
        for unit in spells
    )


def _aura(trees: Sequence[ConceptTree]) -> bool:
    """The card is an Aura: it leaves when its host does (CR 704.5m)."""
    return any("Aura" in tree.card_subtypes for tree in trees)


def _sacrifices_itself(trees: Sequence[ConceptTree]) -> bool:
    """A trigger of the card's own sacrifices it (Static Prison)."""
    return any(
        unit.origin == "trigger"
        and is_self_sacrifice(getattr(unit.node, "execute", None))
        for tree in trees
        for unit in tree.units
    )


def _removal_cost(card: dict, answers: list[_Answer]) -> float:
    """The mana the removal costs: none for a card its alternative cost lets you
    cast for no mana (``_common.free_cast`` — Deadly Rollick under a commander,
    Snuff Out's 4 life), else the card's cast cost (``_common.cast_cost``), or
    one activation's mana when the answer is only an activated ability's (a
    card with no mana cost keeps its fixed cost)."""
    if free_cast(card):
        return 0.0
    cost = cast_cost(card)
    if unpriced(card):
        return cost
    acts = [a.act_mana for a in answers if a.act_mana is not None]
    if acts and not any(a.kind in ("spell", "etb") for a in answers):
        cost = float(min(acts))
    if answers and all(a.kind == "granted" for a in answers):
        # An Equipment's removal is the ability it grants, so it costs the
        # equip too: Thornbite Staff's ping needs "Equip {4}" and read as
        # two-mana removal, cheaper than Fiend Hunter (Riders of Rohan,
        # 2026-11-02).
        cost += _equip_cost(card)
    return cost


def _equip_cost(card: dict) -> float:
    """The mana of the card's cheapest equip activation (an ``Attach``
    activated ability), 0 when it has none."""
    costs = [
        activation_mana(unit) or 0
        for tree in signal_trees_for(card, bulk=card)
        for unit in tree.units
        if unit.kind == "Activated" and unit.has_effect("attach")
    ]
    return float(min(costs)) if costs else 0.0


def deploy_cost(card: dict) -> float | None:
    """What deploying the card's removal costs (:func:`_removal_cost`),
    ``None`` when the read sees no removal."""
    answers = _answers(card)
    return _removal_cost(card, answers) if answers else None


def answers_creatures(card: dict) -> bool | None:
    """Whether the card's removal can answer a creature (``None`` when the
    read sees no removal): Lethal Scheme's "target creature or planeswalker"
    can, Return to Nature's artifact, enchantment or graveyard card cannot
    (Sultai Arisen, 2026-11-02)."""
    answers = _answers(card)
    if not answers or any(a.mode == "counter" for a in answers):
        return None  # a counterspell answers a creature spell on the stack
    return any(a.creatures for a in answers)


def features(card: dict) -> dict[str, float] | None:
    """The removal read's features for ``card``, or ``None`` when it has no
    single-target removal and counters no spell (a sweeper is the board-wipe
    job). Where the card has several answers the read is its best one's: the
    answer whose features score highest (``_common.weighed`` with
    :data:`WEIGHTS`, the read's own score), so a kicked or conditional broad
    arm does not hide a stronger unconditional one (the coordinator's G140
    (1): Tear Asunder's unconditional artifact-or-enchantment exile over its
    kicked exile of any nonland permanent). Answers that score the same keep
    the order the read gave them before: the broadest, then one that removes
    outright, then an unconditional one, then the first."""
    answers = _answers(card)
    if not answers:
        return None
    cost = _removal_cost(card, answers)
    kinds = {a.kind for a in answers}
    trees_all = signal_trees_for(card, bulk=card)

    def scored(best: _Answer) -> dict[str, float]:
        return _features(card, answers, best, cost, kinds, trees_all)

    best = max(
        answers,
        key=lambda a: (
            weighed(WEIGHTS, scored(a)),
            a.breadth,
            a.mode in ("exile", "destroy", "tuck", "edict", "sacrifice"),
            not a.conditional,
        ),
    )
    return scored(best)


def _features(
    card: dict,
    answers: list[_Answer],
    best: _Answer,
    cost: float,
    kinds: set[str],
    trees_all: Sequence[ConceptTree],
) -> dict[str, float]:
    """The read's features with ``best`` as the card's answer (:func:`features`):
    what it answers, on what condition, how big and how fast are ``best``'s;
    its cost, its kinds and the rest are the card's."""
    # The one instant-speed read (``crosswalk.at_instant_speed``): an activation
    # held to sorcery timing (Ulvenwald Tracker's fight) is no longer "instant",
    # as every activation was before the three reads were folded (2026-10-31).
    instant = best.instant
    unconditional = not best.conditional
    # The link's fixed amount (``DeathLink.amount``): an X or a count is none,
    # and reads as a kill.
    small = (
        best.mode in ("damage", "shrink")
        and best.amount is not None
        and best.amount < KILL_SIZE
    )
    trees = trees_all if best.until_leaves else ()
    return {
        "breadth": float(min(best.breadth, 4)),
        "unconditional": float(unconditional),
        "cheap": float(cost <= 2),
        "three": float(2 < cost <= 3),
        "instant": float(instant),
        "cheap_instant_unconditional": float(cost <= 2 and instant and unconditional),
        "small": float(small),
        "exile": float(any(a.mode == "exile" for a in answers)),
        "edict_each": float(any(a.edict_each for a in answers)),
        "etb": float("etb" in kinds),
        "land_back": float(land_back(card)),
        "activated_sac": float(
            ("activated_sac" in kinds and not kinds & {"spell", "etb", "activated"})
            or _spell_sacrifices(trees_all)
        ),
        "opp_only": float(best.opp_only),
        "aura_host": float(_aura(trees)),
        "self_sacrifice": float(_sacrifices_itself(trees)),
    }
