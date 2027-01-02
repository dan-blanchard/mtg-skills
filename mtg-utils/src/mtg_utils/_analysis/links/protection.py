"""The protection family: what a card's own text keeps from being answered, from
what, for how long and at what cost, as FACTS (slice P0; no number).

A link says for one keyword or save of one ability: WHAT IS PROTECTED (the card
itself, another permanent of yours it chooses, a group, the permanent an Aura or
Equipment is attached to, a spell, you), FROM WHAT as the kinds of answer the rules
say it stops (:data:`STOPS`, one fact per kind, so a later number reads "which causes
of a departure does this stop" from the link alone), HOW LONG (printed, a static
while its source stays, a one-shot, an activation, a trigger), AT WHAT COST (an
activation's mana, ward's tax the OPPONENT pays) and how it is delivered, in the
other families' words. The owner's decisions (2026-12-17, 37 to 40): every
protection number is UNSIZED until the measurement of how a creature's stay ends by
cause (M-P1) lands, so nothing here is sized and the coverage words say so; the
redirected removal is its own part later, so a link says whether it stops AIMED
answers and whose (:attr:`ProtectionLink.aimed_by`). Ward and the "becomes the
target" counters are protection, never opposing spells stopped (decision 5); so is
"can't be countered" (decision 16): their countering links stay in the countering
family as facts, read 0 with the word "protection: the protection family's".

Built only from the shared reads: the printed keywords (``ConceptTree.card_keywords``,
``card_protections``), ``crosswalk.protection.protective_grant_sites`` and
``protective_save_sites`` with their self arm (the board-protection lane and
``roles.protects`` read them without it, unchanged), the ``CantBeCountered`` static
mode (:func:`cant_be_countered_sites`) and ``countering.card_countering_links`` for
ward's tax and the becomes-target counters.

Which answers each keyword or save stops (``rules-lookup``, the rule each link
carries in :attr:`ProtectionLink.rule`):

==================  ======================================================  ==========
verb                stops                                                   rule
==================  ======================================================  ==========
hexproof            every aimed answer an opponent controls                 702.11b/c
shroud              every aimed answer, anyone's                            702.18a
ward                an opponent's aimed answer unless its tax is paid;      702.21a,
                    never one that can't be countered                       101.2
untargetable        aimed answers the shield names ("can't be the target")  101.2
counter_on_target   an aimed answer, countered as it targets; never one     701.6a,
                    that can't be countered                                 101.2
protection          aimed answers of the quality; its damage, any source;   702.16b/e/f
                    blocking by a creature of the quality
indestructible      destroy and lethal damage, combat's too (not exile,     702.12b
                    bounce, sacrifice: 701.21a, or -X/-X: 704.5f)
umbra armor         as indestructible, once (the Aura is destroyed)         702.89a
regenerate          as indestructible, the next one this turn (a static     701.19a/b/c
                    one each time); never a destruction that says it
                    can't be regenerated
phase_out           everything this turn                                    702.26b
prevent_damage      damage (aimed, a sweep's, combat's; to you); combat's   615.1
                    alone where it says combat damage; an untargeted one
                    (a Fog) shields every side: a group link, everyone's,
                    and a you link apart
life_floor          damage to you below 1 life                              614.1a
return              a move to the graveyard (destroy, damage, sacrifice)    614.1a
cant_be_countered   being countered (the ability works on the stack)        101.2,
                                                                            113.6g
==================  ======================================================  ==========

Nothing here rules a card in or out (ADR-0070), and nothing reads these links yet
but the coverage rows and the value readout (a family with no figure).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import how_many, own_limits, terms
from mtg_utils._analysis.links.boost_impact import _moves_on
from mtg_utils._analysis.links.boosts import boost_links
from mtg_utils._analysis.links.choices import (
    Option,
    of_its_half,
    option_of,
    whose_creature,
)
from mtg_utils._analysis.links.cost_changes import _spell_filter_facts
from mtg_utils._analysis.links.countering import (
    WARD,
    CounteringLink,
    countering_links,
    ward_cost,
)
from mtg_utils._analysis.links.deaths import ability_key, instructions
from mtg_utils._analysis.links.life import _unit_way
from mtg_utils._card_ir import unit_text
from mtg_utils._card_ir.crosswalk.protection import (
    SELF,
    SaveSite,
    names_you_too,
    protective_grant_sites,
    protective_save_sites,
    untargeted_prevention,
    whole_shield,
)
from mtg_utils._card_ir.crosswalk.reads import (
    ability_cost,
    condition_reads,
    counter_kind,
    effect_targets,
    effect_wrapper_field,
    filter_controller_side,
    fixed_count,
    iter_cost_leaves,
    iter_static_defs,
    iter_typed_nodes,
    memo_on,
    names_attached_object,
    normalised_keyword_name,
    static_mode_field,
    static_mode_tag,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import MISSING, MirrorVariant
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

# ── the kinds of answer a protection stops (the design's causes) ──────────────────
AIMED_DESTROY = "aimed destroy"
AIMED_DAMAGE = "aimed damage"
AIMED_EXILE = "aimed exile"
AIMED_BOUNCE = "aimed bounce"
AIMED_SHRINK = "aimed -X/-X"
SWEEP_DESTROY = "sweep: destroy"
SWEEP_DAMAGE = "sweep: damage"
SWEEP_OTHER = "sweep: exile, bounce or -X/-X"
EDICT = "edict"
COMBAT = "combat death"
COUNTERED = "countered"
AIMED_AT_YOU = "aimed at you"
DAMAGE_TO_YOU = "damage to you"
COMBAT_TO_YOU = "combat damage to you"
#: A spell an opponent would cast in a window a cast lock closes (CR 101.2: the
#: "can't" wins; the quick pass's batch A6).
OPPOSING_CAST = "an opposing spell cast in the locked window"

#: Every answer aimed at one permanent (CR 115.1: a targeted spell or ability).
AIMED: tuple[str, ...] = (
    AIMED_DESTROY,
    AIMED_DAMAGE,
    AIMED_EXILE,
    AIMED_BOUNCE,
    AIMED_SHRINK,
)
#: What destruction and lethal damage take (CR 702.12b, 704.5g).
DESTRUCTION: tuple[str, ...] = (
    AIMED_DESTROY,
    AIMED_DAMAGE,
    SWEEP_DESTROY,
    SWEEP_DAMAGE,
    COMBAT,
)
#: What damage takes (CR 615.1, 702.16e).
DAMAGE: tuple[str, ...] = (AIMED_DAMAGE, SWEEP_DAMAGE, COMBAT)

#: What a move to the graveyard from the battlefield takes (a returning death
#: shield's reach: not exile or bounce).
TO_THE_GRAVEYARD: tuple[str, ...] = (
    AIMED_DESTROY,
    AIMED_DAMAGE,
    AIMED_SHRINK,
    SWEEP_DESTROY,
    SWEEP_DAMAGE,
    EDICT,
    COMBAT,
)

#: The answers that pass a protection though they are of a kind it stops
#: (:attr:`ProtectionLink.passes`): one that can't be countered passes ward and a
#: becomes-target counter (CR 101.2: the "can't" wins; Long Goodbye's ruling: "This
#: includes by the ward ability"); a destruction that says it can't be regenerated
#: passes a regeneration shield (CR 701.19c).
UNCOUNTERABLE = "an answer that can't be countered"
UNREGENERABLE = "a destruction that says it can't be regenerated"
PASSES: dict[str, tuple[str, ...]] = {
    "ward": (UNCOUNTERABLE,),
    "counter_on_target": (UNCOUNTERABLE,),
    "regenerate": (UNREGENERABLE,),
}

#: verb -> (answers stopped for a permanent, answers stopped for you, rule).
STOPS: dict[str, tuple[tuple[str, ...], tuple[str, ...], str]] = {
    "hexproof": (AIMED, (AIMED_AT_YOU,), "CR 702.11b"),
    "shroud": (AIMED, (AIMED_AT_YOU,), "CR 702.18a"),
    "ward": (AIMED, (AIMED_AT_YOU,), "CR 702.21a, 101.2"),
    "untargetable": (AIMED, (AIMED_AT_YOU,), "CR 101.2"),
    "counter_on_target": (AIMED, (AIMED_AT_YOU,), "CR 701.6a, 101.2"),
    "protection": (
        (*AIMED, SWEEP_DAMAGE, COMBAT),
        (AIMED_AT_YOU, DAMAGE_TO_YOU),
        "CR 702.16b, 702.16e, 702.16f",
    ),
    "indestructible": (DESTRUCTION, (), "CR 702.12b"),
    "umbra armor": (DESTRUCTION, (), "CR 702.89a"),
    "regenerate": (DESTRUCTION, (), "CR 701.19a, 701.19c"),
    "shield counter": (DESTRUCTION, (), "CR 122.1c"),
    "phase_out": (
        (*AIMED, SWEEP_DESTROY, SWEEP_DAMAGE, SWEEP_OTHER, EDICT, COMBAT),
        (AIMED_AT_YOU, DAMAGE_TO_YOU),
        "CR 702.26b",
    ),
    "prevent_damage": (DAMAGE, (DAMAGE_TO_YOU,), "CR 615.1"),
    "life_floor": ((), (DAMAGE_TO_YOU,), "CR 614.1a"),
    "return": (
        TO_THE_GRAVEYARD,
        (),
        "CR 614.1a",
    ),
    "cant_be_countered": ((COUNTERED,), (), "CR 101.2, 113.6g"),
    # a static "[players] can't cast spells [during a window]" (phase's
    # ``CantCastDuring``): a continuous effect while its source stays (CR 604.2)
    # that the "can't" wins over every permission (CR 101.2)
    "cast_lock": ((), (OPPOSING_CAST,), "CR 101.2, 604.2"),
}
#: Whose aimed answers a verb stops (``""`` for a verb that stops none by aim).
AIMED_BY: dict[str, str] = {
    "hexproof": "opponents",
    "ward": "opponents",
    "shroud": "anyone",
    "untargetable": "anyone",
    "counter_on_target": "anyone",
    "protection": "anyone",
    "phase_out": "anyone",
}
#: The verbs that stop one answer and are gone (the Aura goes instead, CR
#: 702.89a; a regeneration shield is used, 701.19a), except a regeneration a
#: replacement of the card's own makes each time (CR 701.19b: "If ~ would be
#: destroyed, regenerate it" — Mossbridge Troll); a shield counter is removed
#: instead (122.1c), one an answer (:attr:`ProtectionLink.counters`).
ONCE: frozenset[str] = frozenset({"umbra armor", "regenerate", "shield counter"})

#: The printed keywords a link is built for, by their folded name
#: (``reads.normalised_keyword_name``); ward's comes from its countering link.
PRINTED: dict[str, str] = {
    "hexproof": "hexproof",
    "hexprooffrom": "hexproof",
    "shroud": "shroud",
    "indestructible": "indestructible",
    "protection": "protection",
    "totemarmor": "umbra armor",
    "umbraarmor": "umbra armor",
}

# ── the coverage words (decision 37; slice P1 sizes a body's own lasting keyword:
# the protection number, which reads :data:`OWN_BODY` as "to be sized") ───────────
UNSIZED = "unsized until M-P1 (decision 37)"
OWN_BODY = f"lasting, its own body: {UNSIZED}"
A_GRANT = "a grant: the grants' slice (P2)"
ONE_SHOT = "one shot: unsized until measured (M-P3)"
CANT_BE_COUNTERED = "can't be countered: the countered share (M-U)"
CAST_LOCK_WORD = "a cast lock: the opposing casts its window closes (A6)"
YOU = "you: what aims at a player is unread"
#: hexproof on a player that a static holds (CR 702.11c): its worth is learned (G503)
YOUR_HEXPROOF = "you: hexproof for you is learned"
PARKED = "parked clause: its ability holds a clause phase left unread"
WORDS: tuple[str, ...] = (
    PARKED,
    CAST_LOCK_WORD,
    YOU,
    YOUR_HEXPROOF,
    CANT_BE_COUNTERED,
    ONE_SHOT,
    A_GRANT,
    OWN_BODY,
)


@dataclass(frozen=True)
class ProtectionLink:
    """One keyword or save of one ability of a card: what it protects, from which
    answers, for how long and at what cost. Facts only; no verdict."""

    #: the face whose text it is
    card: str
    #: the keyword or save (:data:`STOPS`' keys)
    verb: str
    #: the rule that says what it stops (:data:`STOPS`)
    rule: str
    #: what is protected: ``self`` (the card itself), ``chosen`` (a permanent the
    #: ability chooses), ``group`` (your permanents or a narrowed group),
    #: ``attached`` (the bearer of the Aura or Equipment), ``spell`` (the card as a
    #: spell), ``spells`` (other spells), ``you`` (the player)
    protects: str
    #: whose permanents a group grant reaches: ``yours``, or ``everyone`` (a
    #: symmetric grant: its parts are kept apart later, decision 11)
    whose: str
    #: the kinds of answer it stops (:data:`AIMED` and the rest), for what it
    #: protects
    stops: tuple[str, ...]
    #: whose AIMED answers it stops: ``opponents``, ``anyone``, ``""`` for none
    #: (decision 38: the redirected removal is read off this)
    aimed_by: str
    #: protection's or a shield's quality, as phase writes it ("White",
    #: "Everything", "ChosenColor", "CardType:Artifact"); ``""`` for any
    quality: str
    #: ``printed`` (a keyword), ``static`` (while its source stays), ``one_shot``
    #: (a spell's: a reactive trick), ``activated``, ``triggered``
    lasting: str
    #: the delivery in the other families' words (``deaths.unit_delivery``;
    #: ``keyword`` for a printed keyword, ``loyalty``)
    delivery: str
    #: whether it can be used again (``reads.unit_repeats``; a lasting one is)
    repeatable: bool
    #: whether it ends after stopping one answer (:data:`ONCE`)
    once: bool = False
    #: the shield counters it enters with (CR 122.1c), one gone an answer; 0: none
    counters: int = 0
    #: the answers that pass it though they are of a kind it stops (:data:`PASSES`)
    passes: tuple[str, ...] = ()
    #: whether a condition gates it, and the condition's words (``terms``' leaves,
    #: else phase's condition tag)
    conditional: bool = False
    condition: str = ""
    #: An Aura with flash (CR 702.8a) that protects its bearer for the turn it enters
    #: alone ("as long as this Aura entered this turn"): a one-shot save as it is cast.
    as_it_lands: bool = False
    #: what the condition reads, off the typed tree (``reads.condition_reads``): the
    #: quick pass's OUT kinds, as (kind, number)
    condition_reads: tuple[tuple[str, int], ...] = ()
    #: an activated ability's mana each use, and whether it taps (decision 24
    #: prices it later); ``None`` where nothing is activated
    mana: int | None = None
    tap: bool = False
    #: whether each use gives something up past its mana and {T} (itself, another
    #: permanent, a card, life: ``reads.AbilityCost``)
    gives_up: bool = False
    #: whether what it gives up is its own card ("Sacrifice this creature": one use)
    gives_itself: bool = False
    #: whether all it gives up is counters off its own card ("Remove two +1/+1 counters
    #: from this creature: Regenerate it")
    gives_counters: bool = False
    #: the tax the OPPONENT pays to aim at it: ward's or a becomes-target
    #: counter's "unless" (phase's cost tag: ``Mana``, ``PayLife``, ...), its mana
    tax: str = ""
    tax_mana: int | None = None
    #: the countering link it cites (ward, a becomes-target counter), by ability
    countering: str = ""
    #: its ability holds a clause phase left unread (``Unimplemented``)
    parked: bool = False
    #: which ability of the face it is (``deaths.ability_key``), and its unit key
    #: (``<face>|<index>`` or ``<face>|kw:<Keyword>``)
    ability: str = ""
    unit: str = ""
    #: The option of a choice it is (``choices.Option``: a mode, CR 700.2a; one of a
    #: walker's loyalty abilities, CR 606.3), ``None`` for a part that happens
    #: whatever is chosen: a mark, which no number reads.
    option: Option | None = None
    #: What its condition asks where few games meet it (``own_limits.seldom``).
    seldom: str = ""
    #: printed on a face other than the card's front face
    #: a static's prevention of ALL damage to what it watches: ``all``, ``combat`` or
    #: ``noncombat`` (``whole_shield``), ``""`` for none
    shield: str = ""
    #: whether that shield leaves the card itself out
    others: bool = False
    back_face: bool = False
    #: on an equip (CR 702.6a): the unit of the static whose grant to the creature
    #: it is attached to this link copies (``boosts._bearer_copy``'s model: the
    #: same facts on the equip's unit, counted once on the static); ``""`` otherwise
    mirrors: str = ""
    #: a "can't be countered" for spells it names: their card types and narrowing
    #: tokens (``cost_changes._spell_filter_facts``, the cost links' read of a spell
    #: filter); empty for the card's own spell
    types: tuple[str, ...] = ()
    narrowed: tuple[str, ...] = ()
    #: a cast lock (``cast_lock``): whose casts it forbids, as phase's ``who``
    #: (``Opponents``, ``Controller``, ``AllPlayers``), and the window it closes,
    #: as phase's ``when`` (``DuringYourTurn``, ``NotSorcerySpeed``,
    #: ``NotDuringYourTurn``, ``DuringCombat``); ``""`` for any other link
    locks: str = ""
    window: str = ""
    #: Whether it is the text of an Aura token its ability makes (a Role's ward, CR
    #: 111.10m): it lasts while the token is on its creature, however the token came.
    token: bool = False
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None
    #: How many it names at most where a count says it, by its key (``how_many``: "up to
    #: X creatures you control, where X is the number of times this spell was kicked").
    most: str = ""


# ── the facts one site gives ───────────────────────────────────────────────────


def quality(param: object) -> str:
    """Protection's or hexproof-from's quality as phase writes it: a colour
    ("White"), a word ("Everything", "ChosenColor"), a nested quality
    ("EachColor:OutsideCommanderColorIdentity", "CardType:salamanders")."""
    if isinstance(param, MirrorVariant):
        inner = quality(param.inner)
        if param.key in ("Color", "Protection", "HexproofFrom"):
            return inner
        return f"{param.key}:{inner}" if inner else param.key
    if isinstance(param, str):
        return param
    if param is None or param is MISSING:
        return ""
    tag, inner = tag_of(param) or "", getattr(param, "data", None)
    if isinstance(inner, str):  # hexproof from: the quality under its kind
        return inner if tag == "Color" else f"{tag}:{inner}"
    return tag


def _lasting(delivery: str) -> str:
    if delivery == "keyword":
        return "printed"
    if delivery in ("static", "replacement"):
        return "static"
    if delivery in ("activated", "loyalty"):
        return "activated"
    if delivery.startswith("triggered"):
        return "triggered"
    return "one_shot"


def _condition(tree: ConceptTree, unit: AbilityUnit, node: object) -> tuple[bool, str]:
    """Whether a condition gates the protection, and its words: the record's open
    conditions (``links.terms``), else the static's own ``condition`` (phase's
    tag: "as long as it's untapped" is ``Not``)."""
    for at in (node, unit.node):
        found = terms.site(tree, at)
        if found is not None:
            conds = terms.open_conditions(found)
            if conds or terms.conditional(found):
                return True, ", ".join(c.leaf for c in conds)
            break
    cond = getattr(node, "condition", MISSING)
    if cond not in (None, MISSING):
        return True, tag_of(cond) or "a condition"
    return False, ""


def _condition_reads(unit: AbilityUnit, node: object) -> tuple[tuple[str, int], ...]:
    """What the condition gating the protection reads (``reads.condition_reads``):
    the static's own, the wrapper's or the unit's, the first found."""
    for cond in (
        getattr(node, "condition", None),
        effect_wrapper_field(unit.node, node, "condition"),
        getattr(unit.node, "condition", None),
    ):
        if cond is not None and cond is not MISSING:
            return condition_reads(cond)
    return ()


def _protects(who: str, filt: object, *, chosen: bool) -> str:
    """What a grant or save reaches, by its filter."""
    if who == "player":
        return "you"
    if who == SELF:
        return "self"
    if filt is None:
        return "group"  # a shield naming no object: every one ("Prevent all combat
        # damage that would be dealt this turn" — Fog)
    tag = tag_of(filt)
    if tag == "AttachedTo" or names_attached_object(filt):
        return "attached"
    if chosen or tag not in ("Typed", "Or", "And"):
        return "chosen"
    return "group"


def _whose(filt: object, protects: str) -> str:
    """Whose permanents a group protection reaches: yours where its filter names
    only yours, else everyone's (a fog: every player's creatures)."""
    if protects != "group":
        return "yours"
    if filt is not None and filter_controller_side(filt) == "you":
        return "yours"
    return "everyone"


def _stops(verb: str, protects: str) -> tuple[str, ...]:
    on_permanent, on_you, _rule = STOPS[verb]
    return on_you if protects == "you" else on_permanent


def _counters_alone(unit: AbilityUnit) -> bool:
    """Whether all an ability's cost gives up is counters off its own card, beside its
    mana and {T}."""
    leaves = {
        id(leaf): leaf for cost in unit.costs for leaf in iter_cost_leaves(cost.node)
    }
    given = [leaf for leaf in leaves.values() if tag_of(leaf) not in ("Mana", "Tap")]
    return bool(given) and all(
        tag_of(leaf) == "RemoveCounter"
        and tag_of(getattr(leaf, "target", None)) in (None, "SelfRef")
        for leaf in given
    )


def _base(
    tree: ConceptTree, index: int, unit: AbilityUnit, node: object
) -> dict[str, Any]:
    """The facts every link of one unit shares."""
    way = _unit_way(tree, unit)
    conditional, condition = _condition(tree, unit, node)
    own = getattr(node, "condition", None) or getattr(unit.node, "condition", None)
    if tag_of(own) == "WasCast" and unit.origin == "static":
        # "as long as you cast it": every copy a hand casts
        conditional, condition = False, ""
    facts: dict[str, Any] = {
        "seldom": own_limits.seldom(own) if conditional else "",
        "card": tree.name,
        "delivery": way.delivery,
        "lasting": _lasting(way.delivery),
        "repeatable": way.repeatable,
        "conditional": conditional,
        "condition": condition,
        "condition_reads": _condition_reads(unit, node) if conditional else (),
        "parked": bool(unit_text.parked_clauses(unit)),
        "ability": ability_key(tree, index, unit),
        "unit": f"{tree.name}|{index}",
        "option": option_of(tree, unit, node=node),
    }
    if way.delivery in ("activated", "loyalty"):
        paid = getattr(unit.node, "cost", None)
        cost = ability_cost(paid)
        facts.update(
            mana=cost.mana,
            tap=cost.tap,
            gives_itself=cost.spends_itself,
            gives_counters=_counters_alone(unit),
            gives_up=cost.spends_itself
            or cost.needs_other
            or any(tag_of(leaf) in _PAID_LIFE for leaf in iter_cost_leaves(paid)),
        )
    return facts


#: The rule of a regeneration a static ability makes (each time, CR 701.19b).
STATIC_REGENERATION = "CR 701.19b, 701.19c"

#: The rule a verb's player form has where it is its own subrule.
YOU_RULES: dict[str, str] = {"hexproof": "CR 702.11c"}


def _link(verb: str, protects: str, whose: str, **facts: Any) -> ProtectionLink:  # noqa: ANN401 — the link's own fields
    rule = YOU_RULES.get(verb, "") if protects == "you" else ""
    # a replacement's own regeneration acts each time (CR 701.19b)
    each_time = verb == "regenerate" and facts.get("delivery") == "replacement"
    return ProtectionLink(
        verb=verb,
        rule=rule or (STATIC_REGENERATION if each_time else STOPS[verb][2]),
        protects=protects,
        whose=whose,
        stops=_stops(verb, protects),
        aimed_by=AIMED_BY.get(verb, ""),
        once=verb in ONCE and not each_time,
        passes=PASSES.get(verb, ()),
        **facts,
    )


#: "Players can't cast spells or activate abilities that aren't mana abilities" while
#: it is on the stack.
_SPLIT_SECOND = "splitsecond"


def _keyword_links(tree: ConceptTree) -> list[ProtectionLink]:
    """The printed protective keywords (ward's from its countering link): each
    once a face, protection and hexproof-from once a quality."""
    qualities: dict[str, list[str]] = {}
    for name, param in tree.card_protections:
        qualities.setdefault(normalised_keyword_name(name), []).append(quality(param))
    out: list[ProtectionLink] = []
    seen: set[str] = set()
    umbra_on_aura = "Aura" in tree.card_subtypes
    for name in tree.card_keywords:
        folded = normalised_keyword_name(name)
        if folded.replace(" ", "") == _SPLIT_SECOND and folded not in seen:
            # no spell or ability answers it (CR 702.61a), a counterspell among them
            seen.add(folded)
            key = f"{tree.name}|kw:{name}"
            out.append(
                _link(
                    "cant_be_countered",
                    "spell",
                    "yours",
                    card=tree.name,
                    quality="",
                    lasting="static",
                    delivery="keyword",
                    repeatable=False,
                    ability=key,
                    unit=key,
                )
            )
            continue
        verb = PRINTED.get(folded)
        if verb is None or folded in seen:
            continue
        seen.add(folded)
        protects = "attached" if verb == "umbra armor" and umbra_on_aura else "self"
        key = f"{tree.name}|kw:{name}"
        for q in qualities.get(folded) or [""]:
            out.append(
                _link(
                    verb,
                    protects,
                    "yours",
                    card=tree.name,
                    quality=q,
                    lasting="printed",
                    delivery="keyword",
                    repeatable=True,
                    ability=key,
                    unit=key,
                )
            )
    return out


def _on_a_token(unit: AbilityUnit, held: object) -> bool:
    """Whether ``held`` is part of the text of a token the unit makes."""
    return any(
        tag_of(made) == "Token" and any(n is held for n in iter_typed_nodes(made))
        for made in unit.iter_typed()
    )


def _grant_links(tree: ConceptTree) -> list[ProtectionLink]:
    """The protective keywords and targeting shields the card's abilities give,
    the card itself included (the self arm)."""
    index = {id(u): i for i, u in enumerate(tree.units)}
    out: list[ProtectionLink] = []
    for site in protective_grant_sites(tree, self_arm=True):
        if any(
            site.node is held for held in iter_static_defs(site.unit.node, emblem=True)
        ):
            # an emblem's own static (CR 114.4), the rest of the game: the emblem's
            continue
        i = index[id(site.unit)]
        protects = _protects(site.who, site.affected, chosen=site.chosen)
        facts = _base(tree, i, site.unit, site.node)
        aimed_by = AIMED_BY.get(site.keyword, "")
        q = ""
        tax, tax_mana = "", None
        if site.keyword == "ward" and site.mod is not None:
            kw = getattr(site.mod, "keyword", None)
            if isinstance(kw, MirrorVariant):
                tax, tax_mana = ward_cost(kw.inner)
        elif site.aimed_by:  # a targeting shield, its facts read by the crosswalk
            q, aimed_by = site.quality, site.aimed_by
            if site.conditional:
                facts.update(conditional=True, condition="unless")
        elif isinstance(kw := getattr(site.mod, "keyword", None), MirrorVariant):
            q = quality(kw)  # protection from, hexproof from
        if (
            site.keyword == "umbra armor"
            and "Aura" in tree.card_subtypes
            and tag_of(site.affected) == "SelfRef"
        ):
            # an Aura's own armor, "as long as you control" the creature it is on (its
            # other use is on theirs): as a printed one on a creature of yours
            protects = "attached"
            facts.update(delivery="keyword", conditional=False, condition="")
            facts.update(condition_reads=(), option=whose_creature(tree))
        link = _link(
            site.keyword,
            protects,
            _whose(site.affected, protects),
            quality=q,
            tax=tax,
            tax_mana=tax_mana,
            token=protects == "attached" and _on_a_token(site.unit, site.node),
            **facts,
        )
        out.append(replace(link, aimed_by=aimed_by) if link.stops else link)
        if protects == "group" and names_you_too(tree, site.affected):
            # "You and permanents you control gain hexproof" (Surge of
            # Salvation): you are protected too, a part of its own
            you = _link(site.keyword, "you", "yours", quality=q, **facts)
            out.append(replace(you, aimed_by=aimed_by) if you.stops else you)
    return out


def _save_links(tree: ConceptTree) -> list[ProtectionLink]:
    """The saves the card performs or grants (regeneration, phasing out, damage
    prevention, a life floor, a returning death shield), its own included."""
    index = {id(u): i for i, u in enumerate(tree.units)}
    out: list[ProtectionLink] = []
    for site in protective_save_sites(tree, self_arm=True):
        i = index[id(site.unit)]
        # a save's own ``target`` is a chosen target where it holds one
        # (``reads.effect_targets``: "Regenerate each creature you control" is
        # typed as "Regenerate target creature", told apart by its population mark)
        # A shield says itself when it is for every one its filter names ("prevent all
        # damage that would be dealt to creatures you control this turn").
        every = tag_of(getattr(site.node, "recipient_scope", None)) == "All"
        chosen = (
            not every
            and site.filt is getattr(site.node, "target", None)
            and effect_targets(site.unit.node, site.node, site.unit)
        )
        protects = _protects(site.who, site.filt, chosen=chosen)
        facts = _base(tree, i, site.unit, site.node)
        link = _link(
            site.kind, protects, _whose(site.filt, protects), quality="", **facts
        )
        if protects == "chosen":
            link = replace(link, most=_most(site.unit, site.node))
        out.append(_combat_only(_shielded(link, site), site.node))
        if protects == "group" and untargeted_prevention(site.node):
            # a Fog shields every player too: its damage-to-you part, apart
            # (a symmetric effect keeps its parts apart: whose ``everyone``)
            you = _link(site.kind, "you", "everyone", quality="", **facts)
            out.append(_combat_only(you, site.node))
    return out


def _most(unit: AbilityUnit, node: object) -> str:
    """The key of the count that says how many a save names at most: the instruction's
    own ``multi_target``, or that of the choice it takes them from ("Choose up to X
    creatures ... Those permanents phase out"); ``""`` for a number or none."""
    multi = effect_wrapper_field(unit.node, node, "multi_target")
    if multi in (None, MISSING):
        multi = getattr(unit.node, "multi_target", None)
    bound = getattr(multi, "max", None)
    if bound in (None, MISSING) or tag_of(bound) == "Fixed":
        return ""
    return how_many.amount_key(bound, (), "")[0]


#: the answers each scope of a whole shield stops (``whole_shield``)
_SHIELD_STOPS: dict[str, tuple[str, ...]] = {
    "all": DAMAGE,
    "combat": (COMBAT,),
    "noncombat": (AIMED_DAMAGE, SWEEP_DAMAGE),
}


def _shielded(link: ProtectionLink, site: SaveSite) -> ProtectionLink:
    """A static's own whole shield, marked with what it prevents and whether it
    leaves the card itself out ("other creatures you control")."""
    node = site.node
    static = site.unit.origin == "replacement" and node is site.unit.node
    shield = whole_shield(node) if static else ""
    if not shield or link.protects not in ("self", "group"):
        return link
    others = any(
        tag_of(prop) == "Another"
        for prop in getattr(getattr(node, "valid_card", None), "properties", None) or ()
    )
    return replace(link, shield=shield, others=others, stops=_SHIELD_STOPS[shield])


def _shield_links(tree: ConceptTree) -> list[ProtectionLink]:
    """The shield counters the card enters with ("~ enters with a shield counter on
    it": CR 122.1c, 614.1c): a replacement of its own entering that puts a fixed
    count of them on itself."""
    out: list[ProtectionLink] = []
    for index, unit in enumerate(tree.units):
        if getattr(unit.node, "event", None) != _ENTERING:
            continue
        for _cnode, node in instructions(unit.effects):
            count = fixed_count(getattr(node, "count", None))
            if (
                tag_of(node) == "PutCounter"
                and counter_kind(node).casefold() == _SHIELD_KIND
                and tag_of(getattr(node, "target", None)) == "SelfRef"
                and count
            ):
                facts = _base(tree, index, unit, node)
                facts.update(lasting="static", counters=count)
                out.append(
                    _link("shield counter", "self", "yours", quality="", **facts)
                )
    return out


def _combat_only(link: ProtectionLink, node: object) -> ProtectionLink:
    """A prevention of COMBAT damage only (phase's ``scope`` ``CombatDamage``:
    "Prevent all combat damage that would be dealt this turn" — Fog) stops
    combat's damage alone, to a permanent or to you."""
    if link.verb != "prevent_damage" or getattr(node, "scope", None) != (
        "CombatDamage"
    ):
        return link
    return replace(
        link, stops=(COMBAT_TO_YOU,) if link.protects == "you" else (COMBAT,)
    )


def cant_be_countered_sites(
    tree: ConceptTree,
) -> list[tuple[AbilityUnit, object, str]]:
    """``(unit, static def, reach)`` for every "can't be countered" the card's
    text sets (the ``CantBeCountered`` static mode, CR 101.2: "can't" wins):
    ``spell`` for the card itself ("This spell can't be countered" — Supreme
    Verdict), ``spells`` for spells it names ("Green spells you control can't be
    countered" — Allosaurus Shepherd), ``theirs`` for only an opponent's."""
    out: list[tuple[AbilityUnit, object, str]] = []
    for unit in tree.units:
        for n in iter_typed_nodes(unit.node):
            affected = getattr(n, "affected", MISSING)
            if static_mode_tag(n) != "CantBeCountered" or affected in (None, MISSING):
                continue  # the static def names what it reaches, not its wrapper
            if tag_of(affected) == "SelfRef" and unit.origin == "static":
                reach = "spell"
            elif filter_controller_side(affected) == "opponents":
                reach = "theirs"
            else:
                reach = "spells"
            out.append((unit, n, reach))
    return out


def _cast_by_you(affected: object) -> bool:
    """A spell filter naming the spells you cast this turn ("Creature spells you cast
    this turn": phase's ``CastThisTurn`` property with ``caster`` "You", the filter's
    controller left open)."""
    return any(
        tag_of(n) == "CastThisTurn" and getattr(n, "caster", None) == "You"
        for n in iter_typed_nodes(affected)
    )


def _uncounterable_links(tree: ConceptTree) -> list[ProtectionLink]:
    index = {id(u): i for i, u in enumerate(tree.units)}
    out: list[ProtectionLink] = []
    for unit, node, reach in cant_be_countered_sites(tree):
        if reach == "theirs":
            continue
        facts = _base(tree, index[id(unit)], unit, node)
        affected = getattr(node, "affected", None)
        whose = (
            "yours"
            if reach == "spell"
            or filter_controller_side(affected) == "you"
            or _cast_by_you(affected)
            else "everyone"
        )
        narrowed, types = (
            _spell_filter_facts(affected) if reach == "spells" else ((), ())
        )
        out.append(
            _link(
                "cant_be_countered",
                reach,
                whose,
                quality="",
                types=types,
                narrowed=narrowed,
                **facts,
            )
        )
    return out


#: phase's event of a card's own entering replacement, and its shield counter.
_ENTERING = "Moved"
_SHIELD_KIND = "shield"
#: a cost leaf that pays life (Adanto Vanguard's "Pay 4 life").
_PAID_LIFE: frozenset[str] = frozenset({"PayLife", "LoseLife"})

#: The verb of a cast lock (:data:`STOPS`).
CAST_LOCK = "cast_lock"
#: Phase's static mode for "[players] can't cast spells [during a window]".
_CAST_LOCK_MODE = "CantCastDuring"


def _cast_lock_links(tree: ConceptTree) -> list[ProtectionLink]:
    """Each static of the card's own that closes a window to players' casts
    (phase's ``CantCastDuring``: Grand Abolisher's "during your turn, your
    opponents can't cast spells"), its ``who`` and ``when`` as facts; the number
    reads which (its ``cast_lock_word``)."""
    out: list[ProtectionLink] = []
    for index, unit in enumerate(tree.units):
        if unit.origin != "static" or static_mode_tag(unit.node) != _CAST_LOCK_MODE:
            continue
        facts = _base(tree, index, unit, unit.node)
        out.append(
            _link(
                CAST_LOCK,
                "you",
                "yours",
                quality="",
                locks=str(static_mode_field(unit.node, "who") or ""),
                window=str(static_mode_field(unit.node, "when") or ""),
                **facts,
            )
        )
    return out


def _countering_links(tree: ConceptTree) -> list[ProtectionLink]:
    """Ward printed on the card, and the becomes-target counters, cited from
    their countering links (a granted ward is a grant: :func:`_grant_links`)."""
    out: list[ProtectionLink] = []
    for c in countering_links(tree):
        if c.verb == WARD and c.delivery == "keyword":
            out.append(_ward(tree, c))
        elif c.verb != WARD and c.targeting and c.targeting != "theirs":
            out.append(_on_target(tree, c))
    return out


def _ward(tree: ConceptTree, c: CounteringLink) -> ProtectionLink:
    return _link(
        "ward",
        "self",
        "yours",
        card=tree.name,
        quality="",
        lasting="printed",
        delivery="keyword",
        repeatable=True,
        tax=c.unless_cost,
        tax_mana=c.unless_mana,
        countering=c.ability,
        ability=c.ability,
        unit=c.unit,
    )


def printed_ward(mana: int) -> ProtectionLink:
    """Ward {mana} as a creature prints it, on no card: a face-down disguise
    creature's (CR 702.168a), read by ``links.face_down`` alone."""
    return _link(
        "ward",
        "self",
        "yours",
        card="",
        quality="",
        lasting="printed",
        delivery="keyword",
        repeatable=True,
        tax="Mana",
        tax_mana=mana,
    )


def _on_target(tree: ConceptTree, c: CounteringLink) -> ProtectionLink:
    """A "when it becomes the target, counter that" trigger: the card's own
    (``targeting`` ``self``), one it grants (``holder``: the group or bearer its
    static names), on your permanents (``yours``), on you (``you``), on any."""
    _face, _, idx = c.unit.partition("|")
    unit = tree.units[int(idx)] if idx.isdigit() else None
    protects, whose = "self", "yours"
    if c.targeting == "you":
        protects = "you"
    elif c.targeting in ("yours", "any"):
        protects, whose = "group", "yours" if c.targeting == "yours" else "everyone"
    elif c.targeting == "holder" and unit is not None:
        affected = getattr(unit.node, "affected", None)
        protects = _protects("permanent", affected, chosen=False)
        whose = _whose(affected, protects)
    facts: dict[str, Any] = {"card": tree.name, "quality": ""}
    if unit is not None:
        facts.update(_base(tree, int(idx), unit, unit.node))
    else:
        facts.update(
            lasting="printed", delivery="keyword", repeatable=True, unit=c.unit
        )
    link = _link(
        "counter_on_target",
        protects,
        whose,
        tax=c.unless_cost,
        tax_mana=c.unless_mana,
        countering=c.ability,
        **facts,
    )
    # it fires on every targeting while its source stays: lasting, like ward
    lasting = "static" if link.lasting == "triggered" else link.lasting
    aimed_by = "opponents" if c.whose == "theirs" else "anyone"
    return replace(link, aimed_by=aimed_by, lasting=lasting)


def _equip_mirrors(
    tree: ConceptTree, links: list[ProtectionLink]
) -> list[ProtectionLink]:
    """Each equip of the card itself (``boost_impact._moves_on``: an attach that
    moves the card onto one creature of yours) carries every lasting grant of the
    card to the creature it is attached to: a copy of the static's link on the
    equip's ability and unit, its use facts the equip's (``mirrors``: the static's
    unit; ``boosts._bearer_copy``'s model)."""
    grants = [
        lk for lk in links if lk.protects == "attached" and lk.lasting == "static"
    ]
    if not grants:
        return []
    return [
        replace(
            lk,
            ability=eq.ability,
            unit=eq.unit,
            delivery=eq.delivery,
            repeatable=eq.repeatable,
            mana=eq.mana_in,
            mirrors=lk.unit,
        )
        for eq in boost_links(tree)
        if _moves_on(eq)
        for lk in grants
    ]


def _tree_links(tree: ConceptTree) -> tuple[ProtectionLink, ...]:
    links = [
        *_keyword_links(tree),
        *_countering_links(tree),
        *_grant_links(tree),
        *_save_links(tree),
        *_shield_links(tree),
        *_uncounterable_links(tree),
        *_cast_lock_links(tree),
    ]
    return (*links, *_equip_mirrors(tree, links))


def protection_links(tree: ConceptTree) -> tuple[ProtectionLink, ...]:
    """Every protection one tree's text gives. Walked once a tree
    (``reads.memo_on``)."""
    return memo_on(tree, "_xw_protection_links", _tree_links)


@card_read("protection_links")
def card_protection_links(card: dict) -> tuple[ProtectionLink, ...]:
    """:func:`protection_links` over every face's tree of ``card``; a link printed on
    a face other than the front (the one the body family reads), whatever the card's
    layout, says so (``back_face``): the link's own face name against the front's."""
    front = str(card.get("name") or "").split(" // ")[0]
    return tuple(
        replace(link, back_face=True) if tree.name != front else link
        for tree in trees_for(dict(card))
        for link in of_its_half(tree, _landing(tree, protection_links(tree)))
    )


def _landing(
    tree: ConceptTree, links: tuple[ProtectionLink, ...]
) -> tuple[ProtectionLink, ...]:
    """``links`` with :attr:`ProtectionLink.as_it_lands` said."""
    if "Flash" not in tree.card_keywords:
        return links
    return tuple(
        replace(
            lk,
            as_it_lands=lk.protects == "attached"
            and lk.lasting == "static"
            and lk.condition == "SourceEnteredThisTurn",
        )
        for lk in links
    )


def link_word(link: ProtectionLink) -> str:
    """The coverage word of a link: every one is unsized (decision 37), each by
    its kind (:data:`WORDS`)."""
    if link.parked:
        return PARKED
    if link.verb == CAST_LOCK:
        return CAST_LOCK_WORD
    if link.protects == "you":
        learned = link.verb == "hexproof" and link.lasting == "static"
        return YOUR_HEXPROOF if learned else YOU
    if link.verb == "cant_be_countered":
        return CANT_BE_COUNTERED
    if link.token:
        return A_GRANT
    if link.lasting in ("one_shot", "activated", "triggered") or link.as_it_lands:
        return ONE_SHOT
    if link.protects == "self":
        return OWN_BODY
    return A_GRANT
