"""The mill family: a card's text puts cards from the top of a player's library
into that player's graveyard, as FACTS (ADR-0070's amendment "the mill events";
the owner's decision 76).

A link says for one ``Mill`` instruction of one ability: WHOSE library it mills
(:attr:`MillLink.side`: yours, the opponents', each player's, a target
player's), whether it reaches one player or every opponent, HOW MANY cards (a
printed number, or the kind of amount it is not), whether a later instruction
of the same ability takes from among the milled cards, and how it is
delivered, in the other families' words: the record and use facts every
family's link carries, by name (``boosts.BoostLink``'s, as ``taps.TapLink``
carries them), so the shared use machinery reads it. Nothing here rules a card
in or out (ADR-0070); its number is ``mill_impact.cards_milled``.

The rules (``rules-lookup``): "For a player to mill a number of cards, that
player puts that many cards from the top of their library into their
graveyard" (CR 701.17a): the player named mills their OWN library. "An effect
that refers to a milled card can find that card in the zone it moved to from
the library, as long as that zone is a public zone" (CR 701.17c): a later
"from among them" is :attr:`MillLink.then_takes`. Surveil is a look and a
choice (CR 701.25a), not a mill: phase types it ``Surveil``, and no link is
built for it.

Built only from the shared reads: whose library (``reads.mill_reaches_you``,
``reads.mill_reaches_opponent``, ``reads.effect_player_reach``), how many
(``reads.fixed_count``, ``reads.chosen_x_sign``, ``reads.ref_qty_tag``), the
milled set a later instruction takes from (``reads.milled_set``), a condition
and who decides (``taps._stated_condition``, ``taps._decided``: the terms
record), the record facts (``boosts._record_facts``) and the use facts
(``boosts._with_use_facts``). It reads no clause text, no ``.raw`` and no
``.description``; the lanes that read a mill (``lanes.counters_voltron``,
``lanes.graveyard_lifeloss``) are neither cloned nor called. Out of the family:
a mill paid as a cost (an ability's own payment: phase's cost leaf, no
destination), a ``Mill`` into another zone than the graveyard (Scroll Rack's
library and hand swap), surveil, and a look at the top cards with the rest put
into a graveyard (a ``Dig``: the draws family's selection).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import how_many
from mtg_utils._analysis.links.boosts import (
    BoostLink,
    _count_key,
    _record_facts,
    _with_use_facts,
)
from mtg_utils._analysis.links.choices import Option, option_of
from mtg_utils._analysis.links.creature_body import _buried
from mtg_utils._analysis.links.deaths import ability_key
from mtg_utils._analysis.links.draws import (
    cards_piled,
    cards_shown,
    shown_in_piles,
    take_arms,
    unchosen_to,
)
from mtg_utils._analysis.links.holds import asked
from mtg_utils._analysis.links.how_often import Event
from mtg_utils._analysis.links.life import _TURNED_LAYOUTS, _unit_way
from mtg_utils._analysis.links.outcomes import Branch
from mtg_utils._analysis.links.supplies import Uses
from mtg_utils._analysis.links.taps import _decided, _stated_condition
from mtg_utils._card_ir.crosswalk.reads import (
    ability_cost,
    chosen_x_sign,
    effect_player_reach,
    effect_wrapper_field,
    filter_core_types,
    fixed_count,
    granted_mills,
    iter_typed_nodes,
    list_field,
    memo_on,
    mill_reaches_opponent,
    mill_reaches_you,
    milled_set,
    opponents_carry_out,
    recipient_tag,
    ref_qty_tag,
    replacement_event_tag,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree
    from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode

# ── the verb and its rule ─────────────────────────────────────────────────────────
MILL = "mill"
RULE_MILL = "701.17a"

# ── how many cards (:attr:`MillLink.how_many`) ────────────────────────────────────
#: A printed number (:attr:`MillLink.count`).
FIXED = "fixed"
#: The X the spell or ability was cast or activated with (CR 107.3a).
X_AMOUNT = "x"
#: phase's X paid for the permanent's spell, which its enters ability reads.
_X_PAID = "CostXPaid"
#: Half a library (phase's ``DivideRounded``): :attr:`MillLink.parts`.
HALF = "half"
#: Every card a library shows until one of a kind, that one too
#: (:attr:`MillLink.until`; phase's ``RevealUntil``, CR 701.20a).
UNTIL = "RevealUntil"
RULE_REVEAL = "CR 701.20a"
#: Any other amount: a count of something, a multiple of another mill.
COUNTED = "counted"

#: The player reaches that mill every opponent's library (``reads
#: .effect_player_reach``): each opponent, a per-opponent loop, each player.
_EVERY_OPPONENT: frozenset[str] = frozenset({"opponents", "per_opponent", "each"})
#: The recipient tag of a mill whose player is the controller of the event's
#: object ("that permanent's controller mills": Mesmeric Orb) when no target of
#: the ability is that object (a countered spell's controller reads as a target
#: player's): neither you nor an opponent's scope, so whose library it is is not
#: read.
_EVENT_PLAYER = "ParentTargetController"
#: The destination of a mill (CR 701.17a); phase labels other moves ``Mill`` too.
_GRAVEYARD = "Graveyard"


#: A look at the top of a library (CR 701.20e), whose rest goes to a graveyard.
LOOK = "Dig"
RULE_LOOK = "CR 701.20e"
RULE_PILES = "CR 700.3"
#: Manifest dread: two cards looked at, one manifested, the other put into your
#: graveyard (CR 701.62a: phase writes it with no count): one card a use.
DREAD = "ManifestDread"
RULE_DREAD = "CR 701.62a"


@dataclass(frozen=True)
class MillLink:
    """One way a card's text mills a library. Facts, never a verdict."""

    card: str
    #: The rule of the verb (CR 701.17a).
    rule: str
    #: :data:`MILL`.
    verb: str
    #: Whose library: ``yours`` (``reads.mill_reaches_you`` alone), ``theirs``
    #: (``reads.mill_reaches_opponent`` alone), ``each`` (both, each player:
    #: ``reads.effect_player_reach`` ``each``), ``target_player`` (both, one
    #: player its controller picks or another instruction names), ``""`` (the
    #: reads place it on neither side).
    side: str = ""
    #: The opponents' part reaches one player's library, not every opponent's
    #: (``reads.effect_player_reach`` not each opponent, a per-opponent loop or
    #: each player).
    one_player: bool = False
    #: The cards milled a use where the number is printed (``reads.fixed_count``),
    #: else ``None``.
    count: int | None = None
    #: What a counted amount counts where a board or the card carries it (row CM.1):
    #: :data:`ITSELF`, :data:`POWER`, a graveyard's key, ``lands`` or ``creatures``.
    counts: str = ""
    #: :data:`FIXED`, :data:`X_AMOUNT`, :data:`HALF` or :data:`COUNTED`.
    how_many: str = FIXED
    #: Of a :data:`HALF`: how many parts the library is cut into, and whether the one
    #: milled is rounded up.
    parts: int = 0
    rounds_up: bool = False
    #: Of an :data:`UNTIL`: the card types the reveal stops at.
    until: tuple[str, ...] = ()
    #: For a look whose rest goes to your graveyard ("put the rest into your
    #: graveyard": a ``Dig``'s ``rest_destination``): the most cards it keeps and which
    #: they may be (``draws.take_arms``); 0 for a mill.
    keeps: int = 0
    keeps_kind: tuple[tuple[str, ...], ...] = ()
    #: A look at a counted number of cards ("look at the top X cards of your library,
    #: where X is the number of creatures you control"): what it counts and how many
    #: times it (``how_many.amount_key``), and, where it keeps a counted number of them
    #: ("look at twice X cards ... put X cards from among them into your hand"), what
    #: that counts.
    looks_at: tuple[str, int] | None = None
    keeps_at: tuple[str, int] | None = None
    #: The instruction is a replacement's (``If ... would ..., ... instead``).
    replacement: bool = False
    #: A later instruction of the ability takes from among the milled cards
    #: (``reads.milled_set``, CR 701.17c): the draws or enters family counts
    #: what it takes; the mill counts every card milled.
    then_takes: bool = False
    #: The mill's player is the controller of the event's object (the recipient
    #: ``ParentTargetController``): whose library is not read (``side`` ``""``).
    event_player: bool = False
    #: The mill is in an ability the card hands out (``reads.granted_mills``).
    granted: bool = False
    #: The mill's ability states a condition (``taps._stated_condition``).
    conditional: bool = False
    #: The ability unit (``<tree name>|<index>``) and its ability key
    #: (``deaths.ability_key``).
    unit: str = ""
    ability: str = ""
    #: On a face the card reaches only by transforming.
    back_face: bool = False
    #: spell | activated | loyalty | triggered:<event> | static | replacement
    #: (``life._unit_way``, the other families' vocabulary).
    delivery: str = ""
    #: Whether the ability can be used again (``life._unit_way``).
    repeatable: bool = False
    #: The mana an activated ability's cost asks each use.
    mana_in: int = 0
    # ── the removal number's names the shared machinery reads ──────────────────
    on_host: bool = False
    reach: str = "one"
    via: str = ""
    counted_amount: bool = False
    #: A use's amount in the life family's name (``life_impact.held_back`` reads
    #: it): one instruction a use (the cards milled are :attr:`count`).
    amount: int | None = 1
    # ── the use facts (``boosts.BoostLink``'s, by name; ``boosts._with_use_facts``)
    route: str = "mill"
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
    #: Which printed instruction of its ability it was read from (``terms.place_of``):
    #: two links of one ability with two instructions both happen in the one use (CR
    #: 608.2c), two of one instruction are two readings of it ("any target"). No fact
    #: two links are compared by.
    instruction: str = field(default="", compare=False)
    #: The instruction that names the object it acts on (``terms.acts_on``): its own, or
    #: an earlier one's ("that creature"), so two instructions on one creature are known
    #: from two on two.
    acts_on: str = field(default="", compare=False)
    #: For the arm of an "Otherwise, mill two cards": what the condition it hangs on
    #: asks (``holds.asked``), so this arm happens the rest of the time.
    otherwise: tuple[str, int, bool] | None = None
    tap: bool = False
    spends_itself: bool = False
    from_hand: bool = False
    mode: int | None = None
    cast: bool = False
    unpriced: tuple[str, ...] = ()
    step: str = ""
    turns: str = ""
    # ── the unit's own facts (``boosts._unit_facts``, set by name by the shared
    # walk); the count of mills reads none of them.
    sorcery_speed: bool = False
    once_a_turn: bool = False
    other_cost: bool = False
    loyalty_ability: bool = False
    gates: tuple[str, ...] = ()
    watch_narrowed: tuple[str, ...] = ()
    watch_subtype: bool = False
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
    #: The option of a choice it is (``choices.Option``: a mode, CR 700.2a; one of a
    #: walker's loyalty abilities, CR 606.3), ``None`` for a part that happens
    #: whatever is chosen: a mark, which no number reads.
    option: Option | None = None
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


def _side(unit: AbilityUnit, node: TypedMirrorNode) -> tuple[str, bool]:
    """(side, one_player) of a mill by the shared reads (the module docstring)."""
    you = mill_reaches_you(unit, node)
    them = mill_reaches_opponent(unit, node)
    reach = effect_player_reach(unit.node, node)
    one = reach not in _EVERY_OPPONENT
    if (
        tag_of(getattr(node, "target", None)) == "TriggeringPlayer"
        and tag_of(getattr(unit.node, "valid_target", None)) == "Player"
        and getattr(unit.node, "mode", None) == "LifeLost"
    ):
        # "Whenever a player loses life, that player mills that many cards" (The
        # Master of Lake-town): you when it is you, an opponent when it is one
        return "each", True
    if you and them:
        return ("each", False) if reach == "each" else ("target_player", True)
    if them:
        return "theirs", one
    return ("yours", False) if you else ("", False)


def _has_targeting_parent(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether an instruction of ``unit`` that carries a target of its own has
    ``node`` in its ``sub_ability`` chain: the mill's "its controller" then
    resolves to what that instruction targets (Didn't Say Please's countered
    spell), not to the object of a trigger's event."""
    for parent in iter_typed_nodes(unit.node):
        sub = getattr(parent, "sub_ability", None)
        effect = getattr(parent, "effect", None)
        if sub is None or effect is None or getattr(effect, "target", None) is None:
            continue
        if any(inner is node for inner in iter_typed_nodes(sub)):
            return True
    return False


def _how_many(node: TypedMirrorNode) -> tuple[int | None, str]:
    """(count, how_many) of a mill's ``count``."""
    count = getattr(node, "count", None)
    fixed = fixed_count(count, up_to=False)
    if fixed is not None:
        return fixed, FIXED
    if chosen_x_sign(node, "count") == 1 or ref_qty_tag(node, "count") == _X_PAID:
        return None, X_AMOUNT
    if tag_of(count) == "DivideRounded":
        return None, HALF
    return None, COUNTED


def _a_part(node: TypedMirrorNode) -> dict[str, Any]:
    """Into how many parts a mill cuts the library ("half their library, rounded
    down"), and which way it rounds."""
    count = getattr(node, "count", None)
    of = getattr(getattr(count, "inner", None), "qty", None)
    if tag_of(count) != "DivideRounded" or getattr(of, "zone", None) != "Library":
        return {}
    return {
        "parts": getattr(count, "divisor", 0),
        "rounds_up": getattr(count, "rounding", None) == "Up",
    }


def _all_to_the_graveyard(node: object) -> bool:
    """Whether a reveal "until they reveal a land card" puts every card it showed, the
    last one too, into the graveyard: a mill of a length the library decides."""
    return tag_of(node) == UNTIL and {
        getattr(node, "kept_destination", None),
        getattr(node, "rest_destination", None),
    } == {_GRAVEYARD}


def _reveals(
    tree: ConceptTree, unit: AbilityUnit, base: MillLink, nodes: list[Any]
) -> list[MillLink]:
    """The reveals of each opponent's library that end in that player's graveyard
    (:func:`_all_to_the_graveyard`)."""
    wrapper = getattr(unit.node, "execute", None) or unit.node
    each = getattr(wrapper, "player_scope", None)
    theirs = (each if isinstance(each, str) else tag_of(each)) == "Opponent"
    return [
        replace(
            base,
            verb=UNTIL,
            rule=RULE_REVEAL,
            option=option_of(tree, unit, node=node),
            side="theirs" if theirs else "",
            how_many=UNTIL,
            until=filter_core_types(getattr(node, "filter", None)),
            conditional=_stated_condition(tree, node),
            **{
                **_record_facts(tree, node),
                "opponent_decides": _decided(tree, node),
            },
        )
        for node in nodes
        if _all_to_the_graveyard(node)
    ]


#: The card itself, the one creature a narrowed count is sure of (Coral Colony).
ITSELF = "itself"
#: The card's own printed power (Veteran Ice Climber).
POWER = "power"
#: The graveyard of the player the mill names (Riverchurn Monument).
THEIR_GRAVE = "grave:target:all"
_ON_THE_BOARD = frozenset({"lands", "creatures"})


#: The counts of :mod:`how_many` a mill reads: "that many", your hand, a power.
_HOW_MANY = frozenset({how_many.SOME, how_many.HAND, how_many.POWER})


def _counts_what(tree: ConceptTree, node: TypedMirrorNode) -> str:
    """What a counted mill counts, ``""`` where nothing carries it."""
    count = getattr(node, "count", None)
    qty = getattr(count, "qty", None) if tag_of(count) == "Ref" else None
    tag = tag_of(qty)
    if tag == "Power" and tag_of(getattr(qty, "scope", None)) == "Source":
        return POWER
    if tag == "TargetZoneCardCount" and getattr(qty, "zone", None) == _GRAVEYARD:
        return THEIR_GRAVE
    if tag == "ObjectCount" and _counts_itself(tree, getattr(qty, "filter", None)):
        return ITSELF
    if buried := _buried(qty):
        return buried
    key, times = _count_key(count)
    if times == 1 and key in _ON_THE_BOARD:
        return key
    if (asked := how_many.key_of(qty)) in _HOW_MANY:
        return asked
    # "the number of Lesson cards in your graveyard": a kind no file counts there
    named = tag == "ZoneCardCount" and getattr(qty, "scope", None) == "Controller"
    zone = getattr(qty, "zone", None)
    return how_many.SOME if named and zone == _GRAVEYARD else ""


def _counts_itself(tree: ConceptTree, filt: object) -> bool:
    """Whether a count of your creatures with one keyword takes the card itself: it
    prints that keyword and is a creature."""
    held = list_field(filt, "properties")
    return (
        getattr(filt, "controller", None) == "You"
        and list_field(filt, "type_filters") == ["Creature"]
        and len(held) == 1
        and tag_of(held[0]) == "WithKeyword"
        and str(getattr(held[0], "value", "")) in tree.card_keywords
        and tree.is_type("Creature")
    )


def _base(tree: ConceptTree, index: int, unit: AbilityUnit) -> MillLink:
    way = _unit_way(tree, unit)
    paid = ability_cost(getattr(way.ability, "cost", None)) if way.ability else None
    return MillLink(
        card=tree.name,
        rule=RULE_MILL,
        verb=MILL,
        delivery=way.delivery,
        repeatable=way.repeatable,
        mana_in=paid.mana if paid else 0,
        unit=f"{tree.name}|{index}",
        ability=ability_key(tree, index, unit),
    )


def _manifests(tree: ConceptTree, unit: AbilityUnit, node: object) -> dict[str, Any]:
    """Who manifests dread and how often: the library is the manifesting player's
    (the wrapper's ``player_scope``: "the exiled card's owner manifests dread" is an
    opponent's, as is the removed permanent's or countered spell's controller), one
    card a time, X or a count where the wrapper repeats it
    ("Manifest dread X times")."""
    theirs = opponents_carry_out(tree, unit, node)
    times = effect_wrapper_field(unit.node, node, "repeat_for")
    once = times in (None, MISSING)
    qty = getattr(times, "qty", None)
    x = tag_of(qty) == "Variable" and getattr(qty, "name", None) == "X"
    return {
        "side": "theirs" if theirs else "yours",
        "one_player": theirs,
        "count": 1 if once else None,
        "how_many": FIXED if once else (X_AMOUNT if x else COUNTED),
    }


def _as_it_enters(unit: AbilityUnit, link: MillLink) -> MillLink:
    """ "As this creature enters, if it was kicked, mill four cards": a replacement of
    the card's OWN entering (CR 614.1c) comes once a cast, as its arrival trigger would;
    any other replacement as it is."""
    root = unit.node
    entering = link.replacement and replacement_event_tag(root) == "Moved"
    if not entering or tag_of(getattr(root, "valid_card", None)) != "SelfRef":
        return link
    return replace(
        link,
        replacement=False,
        repeatable=False,
        delivery="triggered:enters",
        own_moment=True,
    )


def _unit_links(tree: ConceptTree, index: int, unit: AbilityUnit) -> list[MillLink]:
    """The unit's mills into a graveyard: none paid as a cost (a cost's ``Mill``
    leaf), none into another zone."""
    paid = {id(node) for c in unit.costs for node in iter_typed_nodes(c.node)}
    nodes = list(iter_typed_nodes(unit.node))
    granted = {id(node) for node in granted_mills(unit.node)}
    taken = {id(milled_set(unit.node, node)) for node in nodes} - {id(None)}
    base = _base(tree, index, unit)
    out: list[MillLink] = []
    for node in nodes:
        if tag_of(node) != "Mill" or id(node) in paid:
            continue
        if getattr(node, "destination", None) != _GRAVEYARD:
            continue
        side, one_player = _side(unit, node)
        event_player = recipient_tag(node) == _EVENT_PLAYER and not (
            _has_targeting_parent(unit, node)
        )
        if event_player:
            side, one_player = "", False
        count, how_many = _how_many(node)
        out.append(
            replace(
                base,
                option=option_of(tree, unit, node=node),
                side=side,
                one_player=one_player,
                event_player=event_player,
                count=count,
                how_many=how_many,
                **_a_part(node),
                counts=_counts_what(tree, node) if how_many == COUNTED else "",
                granted=id(node) in granted,
                replacement=unit.origin == "replacement",
                then_takes=id(node) in taken,
                conditional=_stated_condition(tree, node),
                otherwise=_otherwise(unit, node),
                **{
                    **_record_facts(tree, node),
                    "opponent_decides": _decided(tree, node),
                },
            )
        )
    out += [
        replace(
            base,
            verb=DREAD,
            rule=RULE_DREAD,
            option=option_of(tree, unit, node=node),
            **_manifests(tree, unit, node),
            replacement=unit.origin == "replacement",
            conditional=_stated_condition(tree, node),
            **{
                **_record_facts(tree, node),
                "opponent_decides": _decided(tree, node),
            },
        )
        for node in nodes
        if tag_of(node) == DREAD and id(node) not in paid
    ]
    looks = [node for node in nodes if _leaves_the_rest(node) and id(node) not in paid]
    if looks:
        # an "instead" looks at the same cards: the plain one states no condition
        node = next((n for n in looks if not _stated_condition(tree, n)), looks[0])
        count, how_many = _how_many(node)
        kept = getattr(node, "keep_count", None)
        out.append(
            replace(
                base,
                verb=LOOK,
                rule=RULE_LOOK,
                option=option_of(tree, unit, node=node),
                side="yours",
                count=count,
                how_many=how_many,
                keeps=kept if isinstance(kept, int) else 1,
                keeps_kind=take_arms(getattr(node, "filter", None)),
                looks_at=_at(unit, node, "count", base.delivery)
                if count is None
                else None,
                keeps_at=_at(unit, node, "keep_count_expr", base.delivery),
                replacement=unit.origin == "replacement",
                conditional=_stated_condition(tree, node),
                otherwise=_otherwise(unit, node),
                **{
                    **_record_facts(tree, node),
                    "opponent_decides": _decided(tree, node),
                },
            )
        )
    out += _piles(tree, unit, base, nodes)
    out += _reveals(tree, unit, base, [n for n in nodes if id(n) not in paid])
    return [_as_it_enters(unit, link) for link in out]


def _piles(
    tree: ConceptTree, unit: AbilityUnit, base: MillLink, nodes: list
) -> list[MillLink]:
    """The cards of the top of your library split into two piles, the one not taken put
    into your graveyard (CR 700.3): a look that keeps the smaller half, as the draw
    family reads the pile taken (``how_many.pile_kept``). In phase's older form
    (``draws.shown_in_piles``) the look itself holds how many."""
    look = shown_in_piles(unit)
    split = [
        (node, cards_shown(node)) if node is look else (node, cards_piled(node))
        for node in nodes
        if node is look or unchosen_to(node) == _GRAVEYARD
    ]
    return [
        replace(
            base,
            verb=LOOK,
            rule=RULE_PILES,
            option=option_of(tree, unit, node=node),
            side="yours",
            count=many,
            how_many=FIXED,
            keeps=how_many.pile_kept(many),
            conditional=_stated_condition(tree, node),
            **_record_facts(tree, node),
        )
        for node, many in split
        if many
    ]


def _otherwise(unit: AbilityUnit, node: object) -> tuple[str, int, bool] | None:
    """:attr:`MillLink.otherwise`: what the condition asks whose "Otherwise" arm holds
    ``node`` (phase's ``else_ability`` beside it), "" where nobody counts it."""
    from mtg_utils._analysis.links.bodies import _event_asked

    for one in unit.iter_typed():
        other = getattr(one, "else_ability", None)
        if other in (None, MISSING):
            continue
        if any(inner is node for inner in iter_typed_nodes(other)):
            gate = getattr(one, "condition", None)
            return _event_asked(gate) or asked(gate) or ("", 1, False)
    return None


def _at(
    unit: AbilityUnit, node: object, field: str, delivery: str
) -> tuple[str, int] | None:
    """What the count in a look's ``field`` counts, and how many times it, where a file
    of ``how_many`` answers it; ``None`` for a printed number."""
    nodes: list[object] = [c.node for c in unit.effects]
    before = tuple(nodes[: nodes.index(node)]) if node in nodes else ()
    count = getattr(node, field, None)
    key, times = how_many.amount_key(count, before, delivery)
    if key == how_many.SOME or key.startswith(how_many.EXCESS):
        return None
    return (key, times or 1) if key else None


def _leaves_the_rest(node: TypedMirrorNode) -> bool:
    """Whether an instruction looks at the top of your library and puts what it does not
    keep into your graveyard (Gurmag Nightwatch)."""
    return (
        tag_of(node) == LOOK
        and getattr(node, "rest_destination", None) == _GRAVEYARD
        and tag_of(getattr(node, "player", None)) == "Controller"
    )


def _tree_links(tree: ConceptTree) -> tuple[MillLink, ...]:
    links: list[MillLink] = []
    for index, unit in enumerate(tree.units):
        got = _unit_links(tree, index, unit)
        # the use facts and the conservative rule's words, as the tap links
        # carry them (one shared walk: ``boosts._with_use_facts`` reads the
        # use-fact fields by name, which a mill link carries)
        links += cast(
            "list[MillLink]",
            _with_use_facts(tree, unit, cast("list[BoostLink]", got)),
        )
    return tuple(links)


def mill_links(tree: ConceptTree) -> tuple[MillLink, ...]:
    """Every mill link one tree's text makes. Walked once a tree
    (``reads.memo_on``)."""
    return memo_on(tree, "_xw_mill_links", _tree_links)


@card_read("mill_links")
def card_mill_links(card: dict) -> tuple[MillLink, ...]:
    """:func:`mill_links` over every face's tree of ``card``; a link on a face the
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
        for link in mill_links(tree)
    )


__all__ = [
    "COUNTED",
    "FIXED",
    "HALF",
    "MILL",
    "RULE_MILL",
    "UNTIL",
    "X_AMOUNT",
    "MillLink",
    "card_mill_links",
    "mill_links",
]
