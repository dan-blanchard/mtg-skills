"""What a made creature token IS: its size, its keywords and its own text, as facts
(ADR-0070's amendment "a made token has a size, and what it can do").

The token count (``bodies.BodyLink``, ``impact.bodies``) says how many tokens a card
makes and nothing of what they are. Here the same instructions, by the same walk
(``bodies.links_of``), carry the token as a FACE of its own (:func:`token_face`: phase
types a token's abilities on its ``Token`` node), so the readings of a creature card's
body (``creature_body.body_of``) and of its boosts (``boosts.boost_links``) read a
token's. A copy of a permanent you or a target choose (CR 707.2) has no size of its
own on the tree: it is an average creature of yours. Facts, never a verdict.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, replace
from typing import Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import how_many, token_counts
from mtg_utils._analysis.links.boosts import (
    COUNTER,
    BoostLink,
    _count_key,
    _fixed,
    boost_links,
)
from mtg_utils._analysis.links.choices import as_often
from mtg_utils._analysis.links.creature_body import (
    CREATURES_AND_ARTIFACTS,
    CreatureBody,
    body_of,
)
from mtg_utils._analysis.links.deaths import (
    ability_key,
    card_leave_links,
    copied_object,
    instructions,
    makes_creature_tokens,
)
from mtg_utils._card_ir.crosswalk.boosts import named_object
from mtg_utils._card_ir.crosswalk.core import (
    AbilityUnit,
    ConceptTree,
    trigger_def_unit,
    walk_effect_chain,
)
from mtg_utils._card_ir.crosswalk.reads import (
    filter_controller,
    filter_inzone_zones,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    has_fixed_count,
    list_field,
    node_duration,
    normalised_keyword_name,
    or_arms,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode
from mtg_utils._card_ir.trees import trees_for

#: What a token's size is read from: its own printed face, the card it copies (itself),
#: or an average creature of yours (a copy of a permanent chosen on the battlefield).
PRINTED, ITSELF, AVERAGE = "printed", "itself", "average"
_COPY = "CopyTokenOf"
_VEHICLE, _CREW = "Vehicle", "Crew"
_SETS = {"SetPower": "power", "SetToughness": "toughness"}
#: ``DeathLink.delivery`` of a clean-up a use sets for later the same turn ("at the
#: beginning of the next end step", "at end of combat").
_DELAYED = "delayed"


#: The greatest power among your creatures (``mana._counts``' key); the greatest
#: toughness is read by the same count (no file holds one: LOW, a creature's toughness
#: is as large as its power on average, or larger).
GREATEST = "power:yours"
_PLUS_COUNTER = "P1P1"
_SIDES = ("power", "toughness")

#: A copy of a chosen permanent has no size of its own.
_NO_BODY = CreatureBody()


@dataclass(frozen=True)
class TokenBodyLink(bl.BodyLink):
    """A token maker's link with what one of its tokens is."""

    #: The unit's key (``<face>|<index>``).
    unit: str = ""
    #: :data:`PRINTED`, :data:`ITSELF` or :data:`AVERAGE`.
    source: str = PRINTED
    #: The token's body (an :data:`AVERAGE` copy's has no size).
    body: CreatureBody = _NO_BODY
    #: Its types and subtypes, as printed on it.
    kinds: tuple[str, ...] = ()
    #: Its colours, phase's words ("White"); none for a colourless one.
    colours: tuple[str, ...] = ()
    #: The name of a legendary token: its controller keeps one of that name (CR 704.5j).
    one_of_a_name: str = ""
    #: The boosts of the token's own abilities.
    boosts: tuple[BoostLink, ...] = ()
    #: An ability of the token's own makes a creature token (Reef Worm's Fish).
    makes_more: bool = False
    #: The creature tokens those abilities make, each with what it is.
    then: tuple[TokenBodyLink, ...] = ()
    #: The same ability puts counters on it (``BoostLink.on_made``), which the boost
    #: number reads: a 0/0 lives by them (CR 704.5f).
    countered: bool = False
    #: What its size counts AS IT IS MADE ("an X/X, where X is ..."): ``how_many``'s and
    #: ``having``'s keys, an ``{X}`` paid ``how_many.PAID_X``, counters no file holds
    #: ``how_many.SOME``; how much each one counted adds to each side; and whether that
    #: size is +1/+1 counters the same ability puts on it (:func:`_laid`), on top of
    #: the size printed on it. A size that goes on counting is the body's own
    #: (``CreatureBody.counted``).
    sized_by: str = ""
    size_times: int = 1
    laid: bool = False
    #: The keywords the next sentence gives it for good, folded; they are in ``body``.
    taught: tuple[str, ...] = ()
    #: A static of the maker's own raises tokens of this kind ("Elementals you control
    #: get +1/+1"): a printed toughness of 0 lives by it (CR 704.5f).
    raised: bool = False
    #: The ability that makes it takes it away as the turn ends (``DeathLink.
    #: tokens_only``, delayed: mobilize, "Sacrifice it at the beginning of the next end
    #: step"), however often the ability is used.
    one_turn: bool = False
    #: It enters tapped: no block on the opponent's next turn (CR 509.1a), as a card
    #: that enters tapped (row B5.2). Not said of one that attacks as it enters on some
    #: casts alone (:attr:`sneaked`) or for its one turn.
    tapped: bool = False
    #: What must be there to copy: a token of yours the card does not make itself
    #: (:data:`A_TOKEN`) or makes (:data:`OWN_TOKEN`), the token whose own event sets
    #: the ability off (:data:`THE_EVENTS`: there whenever it goes off), a card in your
    #: graveyard (:data:`A_CARD`); ``""``: a creature on the battlefield, or the card.
    needs: str = ""
    #: The next sentence gives a copy of the card the +1/+1 counters the card has ("Put
    #: a +1/+1 counter on that token for each +1/+1 counter on this creature"): the copy
    #: is the card as it stands, which every reading takes with none (LOW).
    own_counters: bool = False
    #: The spell makes it attacking if its SNEAK cost was paid (CR 702.190a, 508.4):
    #: the blockers are declared by then, so it deals its damage unblocked.
    sneaked: bool = False
    #: It enters attacking, before blocks (CR 508.4), and stays after that turn.
    attacking: bool = False
    #: Read by another count of the card's as one of its tokens (``token_counts.
    #: own_tokens``): its own number then leaves the card's own tokens out (G756).
    followed: bool = False
    #: The same ability then takes away what its last use made ("Then exile all other
    #: Nightmare tokens you control"): one of them at a time.
    ends_the_last: bool = False
    #: The chapter of its own Saga that takes every token of its kind away ("III -
    #: Sacrifice all Reflections you control"), 0 for none.
    swept_at: int = 0
    #: Where its offer is paid, its line makes a copy of the creature the card is on in
    #: this token's place (Springheart Nantuko).
    or_a_copy: bool = False


#: The kinds of :attr:`TokenBodyLink.needs`.
A_TOKEN, OWN_TOKEN, A_CARD = "a token", "a token of its own", "a card"
THE_EVENTS = "the event's token"
#: The kinds that copy a token: a 1/1, what a text that gives no size makes.
TOKENS_COPIED = frozenset({A_TOKEN, OWN_TOKEN, THE_EVENTS})


def _given_for_good(unit: AbilityUnit) -> tuple[str, ...]:
    """The keywords the sentence after a unit's one token maker gives the token for good
    ("It has flying, lifelink, and ...": phase's ``Permanent`` grant to the object just
    made); none where it makes several kinds, a turn's grant left to the boosts."""
    nodes = list(unit.iter_typed())
    if sum(tag_of(n) == "Token" for n in nodes) != 1:
        return ()
    return tuple(
        str(getattr(mod, "keyword", ""))
        for grant in nodes
        if tag_of(grant) == "GenericEffect"
        and node_duration(grant) == "Permanent"
        and tag_of(getattr(grant, "target", None)) == "LastCreated"
        for static in list_field(grant, "static_abilities")
        for mod in list_field(static, "modifications")
        if tag_of(mod) == "AddKeyword" and isinstance(getattr(mod, "keyword", 0), str)
    )


def token_face(
    tree: ConceptTree, node: TypedMirrorNode, for_good: tuple[str, ...] = ()
) -> ConceptTree:
    """The token a ``Token`` instruction makes, as a face: its types, size and keywords
    (its own and those the next sentence gives it ``for_good``),
    each ability it is given a unit of its own (CR 111.3), its statics as they stand."""
    units: list[AbilityUnit] = []
    for static in list_field(node, "static_abilities"):
        if not isinstance(static, TypedMirrorNode):
            continue
        given = False
        for mod in list_field(static, "modifications"):
            ability, trigger = (
                getattr(mod, name, None) for name in ("definition", "trigger")
            )
            if isinstance(trigger, TypedMirrorNode):
                units.append(trigger_def_unit(trigger, len(units)))
                given = True
            elif tag_of(mod) == "GrantAbility" and isinstance(ability, TypedMirrorNode):
                units.append(
                    AbilityUnit(
                        origin="ability",
                        index=len(units),
                        node=ability,
                        kind=getattr(ability, "kind", None),
                        trigger_event=None,
                        effects=tuple(walk_effect_chain(ability)),
                        costs=(),
                        statics=(),
                    )
                )
                given = True
        if not given:
            units.append(
                AbilityUnit("static", len(units), static, None, None, (), (), ())
            )
    types = [str(name) for name in list_field(node, "types")]
    crew = _crew(node)
    return ConceptTree(
        name=f"{tree.name}'s token",
        oracle_id="",
        units=tuple(units),
        card_types=("Creature",) if crew is None else ("Artifact",),
        card_subtypes=tuple(name for name in types if name != "Creature"),
        power=_fixed(getattr(node, "power", None)),
        toughness=_fixed(getattr(node, "toughness", None)),
        card_keywords=tuple(
            k if isinstance(k, str) else str(tag_of(k))
            for k in (*list_field(node, "keywords"), *for_good)
        ),
        card_keyword_amounts=() if crew is None else ((_CREW, crew),),
    )


def _crew(node: TypedMirrorNode) -> int | None:
    """The crew number of a Vehicle token that is no creature until crewed (CR 301.7,
    702.122a: "a 3/2 colorless Vehicle artifact token with crew 1"), else ``None``."""
    types = list_field(node, "types")
    if tag_of(node) != "Token" or _VEHICLE not in types or "Creature" in types:
        return None
    for keyword in list_field(node, "keywords"):
        if getattr(keyword, "key", None) == _CREW:
            power = getattr(getattr(keyword, "inner", None), "power", None)
            return power if isinstance(power, int) else None
    return None


def _of_itself(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether a copy is of the card, named by an "it" of the card's own attack
    ("Whenever this creature attacks, create a ... token that's a copy of it"), with no
    object named before, or by its own event ("when this creature dies")."""
    if tag_of(getattr(unit.node, "valid_card", None)) != "SelfRef":
        return False
    named = tag_of(getattr(node, "target", None))
    # "when this creature dies, create a token that's a copy of it": the event's card
    return named == "TriggeringSource" or (
        named == "ParentTarget"
        and unit.trigger_event == "attacks"
        and named_object(unit, node) is None
    )


def _with_its_counters(unit: AbilityUnit) -> bool:
    return any(
        tag_of(cnode.node) == "PutCounter"
        and tag_of(getattr(cnode.node, "target", None)) == "LastCreated"
        and tag_of(qty := getattr(getattr(cnode.node, "count", None), "qty", None))
        == "CountersOn"
        and tag_of(getattr(qty, "scope", None)) == "Source"
        for cnode in unit.effects
    )


def _a_share_of_its_counters(node: TypedMirrorNode) -> int:
    """How many counters of the card make one of its copy's, where the copy enters
    with a part of them, rounded down ("with half that many +1/+1 counters on it");
    else 0."""
    for mod in list_field(node, "additional_modifications"):
        count = getattr(mod, "count", None)
        if (
            tag_of(mod) == "AddCounterOnEnter"
            and tag_of(count) == "DivideRounded"
            and getattr(count, "rounding", None) == "Down"
        ):
            return int(getattr(count, "divisor", 0))
    return 0


def _arms(tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode) -> list[object]:
    """What a copy names, its ``Or``'s arms apart (``deaths.copied_object``)."""
    return list(or_arms(copied_object(tree, node, unit=unit)))


def _needs(tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode) -> str:
    """What must be there to copy that no count of the copies asks
    (:attr:`TokenBodyLink.needs`)."""
    arms = _arms(tree, unit, node)
    if any("Graveyard" in filter_inzone_zones(arm) for arm in arms):
        # a copy the count reads keeps the count's own terms
        return "" if makes_creature_tokens(tree, unit, node) else A_CARD
    if not bl.copies_its_own_token(tree, unit, node) and not any(
        "Token" in filter_predicates(arm) and not list_field(arm, "type_filters")
        for arm in arms
    ):
        return ""
    if tag_of(getattr(node, "target", None)) == "TriggeringSource":
        # "whenever one or more tokens your opponents control enter, ... a copy of it"
        return THE_EVENTS
    # a card that makes its own (Three Blind Mice's first chapter) brings it
    brought = any(
        tag_of(made) == "Token"
        for other in tree.units
        for made in bl.token_makers(tree, other)
    )
    return OWN_TOKEN if brought else A_TOKEN


def _copied_body(
    card: dict, tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode
) -> tuple[str, CreatureBody]:
    """A copy's body: the size its "except" sets (CR 707.9b), else the card's own
    where it copies itself, else an average creature's."""
    itself = tag_of(getattr(node, "target", None)) == "SelfRef" or _of_itself(
        unit, node
    )
    if _needs(tree, unit, node) in TOKENS_COPIED:
        # "a copy of target token you control": what a text that gives no size makes
        return PRINTED, CreatureBody(creature=True, power=1, toughness=1)
    body = body_of(card, tree) if itself else CreatureBody()
    if (one_for := _a_share_of_its_counters(node)) and body.counted is not None:
        body = replace(body, counted=replace(body.counted, one_for=one_for))
    sets = {
        _SETS[str(tag_of(mod))]: getattr(mod, "value", None)
        for mod in list_field(node, "additional_modifications")
        if tag_of(mod) in _SETS
    }
    if len(sets) == len(_SETS) and all(isinstance(v, int) for v in sets.values()):
        body = replace(body, creature=True, unread="", counted=None, counters=0, **sets)
        # "except it's a 1/1 ... and it has flying" (The Jolly Balloon Man)
        given = "Flying" in list_field(node, "extra_keywords")
        body = replace(body, flying=body.flying or given)
        return (ITSELF if itself else PRINTED), body
    return (ITSELF if itself else AVERAGE), body


def _size_of(node: TypedMirrorNode) -> tuple[str, int]:
    """(what a token's counted size counts, how much each adds), ``("", 1)`` for a
    printed one, one whose two sides differ or one nothing names."""
    power, toughness = (_counted(getattr(node, s, None)) for s in _SIDES)
    return power if power[0] and power == toughness else ("", 1)


def _counted(amount: object) -> tuple[str, int]:
    """(what one side of a token's size counts, how much each adds)."""
    value = getattr(amount, "value", None) if tag_of(amount) == "Quantity" else amount
    qty = getattr(value, "qty", None)
    if tag_of(qty) == "CostXPaid" or (
        tag_of(qty) == "Variable" and getattr(qty, "name", "") == "X"
    ):
        return how_many.PAID_X, 1
    if tag_of(qty) == "CountersOn":
        return how_many.SOME, 1  # the counters on the card that makes it
    if tag_of(qty) == "PropertyAggregate":
        source = getattr(qty, "source", None)
        if how_many.greatest_toughness(qty):
            return GREATEST, 1
        if getattr(qty, "property", "") == "Power" and tag_of(source) == "TrackedSet":
            return how_many.POWER, 1  # "their total power": one of them, a floor
    return _count_key(amount)


def _laid(
    unit: AbilityUnit, node: TypedMirrorNode, stated: str = ""
) -> tuple[str, int, bool]:
    """(what counts, how many each, whether it is read) of the +1/+1 counters the same
    ability puts on the token it makes, after it is made: "Put six +1/+1 counters on
    it", "put this creature's counters on that token", or on every creature of its kind
    (:func:`_names_its_kind`). A printed number is ``("",
    number, True)``, none ``("", 0, False)``. ``stated``: what the boost link says the
    number counts."""
    nodes = [one for _cnode, one in instructions(unit.effects)]
    at = next((i for i, one in enumerate(nodes) if one is node), len(nodes))
    for i, other in enumerate(nodes[at:], at):
        tag, target = tag_of(other), getattr(other, "target", None)
        on_it = tag_of(target) == "LastCreated"
        every = tag == "PutCounterAll" and _names_its_kind(node, target)
        if not every and (tag not in ("PutCounter", "MoveCounters") or not on_it):
            continue
        if tag == "MoveCounters":
            return how_many.SOME, 1, True
        if getattr(other, "counter_type", None) != _PLUS_COUNTER:
            continue
        count = getattr(other, "count", None)
        if has_fixed_count(other, "count"):
            return "", fixed_count(count) or 0, True
        if own := _of_this_line(nodes, i):
            return own, 1, True
        key, times = bl.number_by(other, "")
        if key or stated:
            return key or stated, times or 1, True
        # a count nobody holds: one, or the two of "two plus the number of ...", and
        # the counters stay unread
        least = getattr(count, "offset", 0) if tag_of(count) == "Offset" else 0
        return "", max(least, 1), False
    return "", 0, False


def _kinds_of(node: TypedMirrorNode) -> tuple[str, ...]:
    """The types and subtypes a made token is known to have: those printed on it, and of
    a copy those its "except" gives it ("except it's a 5/5 black Demon", CR 707.9b)."""
    return (
        *map(str, list_field(node, "types")),
        *(
            str(getattr(mod, "subtype", ""))
            for mod in list_field(node, "additional_modifications")
            if tag_of(mod) == "AddSubtype"
        ),
    )


def _names_its_kind(node: TypedMirrorNode, target: object) -> bool:
    """Whether a group is every creature of yours of a type the token ``node`` has, and
    nothing else ("create X 0/0 Fractal creature tokens, then put X +1/+1 counters on
    each Fractal you control"): the tokens just made are of it."""
    asked = filter_subtypes(target)
    return (
        filter_controller(target) == "You"
        and not filter_predicates(target)
        and len(asked) == len(list_field(target, "type_filters")) > 0
        and set(asked) <= set(map(str, list_field(node, "types")))
    )


def _of_this_line(nodes: list[TypedMirrorNode], at: int) -> str:
    """The key of a number of counters the token's own ability holds: the counters on
    the card where each use adds one after it counts them ("... for each invasion
    counter on this enchantment, then put an invasion counter on this enchantment"), the
    permanents of yours your opponents have, one more at each gift the ability makes, or
    the cards of a pile another player chose; ``""`` for any other."""
    qty = cast("Any", getattr(getattr(nodes[at], "count", None), "qty", None))
    tag = tag_of(qty)
    if tag == "CountersOn" and tag_of(qty.scope) == "Source":
        adds = any(
            tag_of(later) == "PutCounter"
            and tag_of(getattr(later, "target", None)) == "SelfRef"
            and getattr(later, "counter_type", None) == qty.counter_type
            and has_fixed_count(later, "count")
            and fixed_count(cast("Any", later).count) == 1
            for later in nodes[at + 1 :]
        )
        return how_many.EARLIER_USES if adds else ""
    before = {tag_of(one): one for one in nodes[:at]}
    if tag == "ObjectCount" and "GiveControl" in before:
        mine = "Owned" in filter_predicates(qty.filter)
        held = mine and filter_controller(qty.filter) == "Opponent"
        return how_many.OWN_USES if held else ""
    if tag == "FilteredTrackedSetSize" and qty.destination == "Graveyard":
        shown, split = before.get("RevealTop"), before.get("ChooseFromZone")
        whole = getattr(shown, "count", None)
        if getattr(split, "chooser", None) == "Opponent" and isinstance(whole, int):
            return f"{how_many.HALF_OF}{whole}"
    return ""


def _raised(tree: ConceptTree, node: TypedMirrorNode) -> bool:
    """:attr:`TokenBodyLink.raised`: an unconditional static of the maker's own that
    raises the toughness of a group of your creatures the token is one of."""
    kinds = {f"Subtype:{name}" for name in list_field(node, "types")}
    return any(
        link.held == "static"
        and link.who == "group"
        and link.side == "yours"
        and (link.toughness or 0) > 0
        and not link.conditional
        and set(link.narrowed) <= kinds
        for link in boost_links(tree)
    )


def _token_nodes(tree: ConceptTree, unit: AbilityUnit) -> tuple[TypedMirrorNode, ...]:
    """The count's makers, and what it leaves out: the copies whose original may be no
    creature ("target artifact, creature, or land"), never one whose types are set; and
    a Vehicle with a crew (:func:`_crew`)."""
    counted = bl.token_makers(tree, unit)
    return tuple(
        node
        for _cnode, node in instructions(unit.effects)
        if any(node is one for one in counted)
        or _crew(node) is not None
        or (
            tag_of(node) == _COPY
            # "target player creates a token" (Echocasting Symposium): you
            and tag_of(getattr(node, "owner", None)) in (None, "Controller", "Player")
            and _may_be_a_creature(tree, unit, node)
        )
    )


def _may_be_a_creature(
    tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode
) -> bool:
    if any(
        tag_of(mod) == "SetCardTypes"
        for mod in list_field(node, "additional_modifications")
    ):
        return False
    if _of_itself(unit, node):
        return tree.is_type("Creature")
    if _needs(tree, unit, node) in TOKENS_COPIED:
        return True
    return any(
        {"Creature", "Permanent"} & {str(t) for t in list_field(arm, "type_filters")}
        for arm in _arms(tree, unit, node)
    )


def _sneaked(unit: AbilityUnit, node: object) -> bool:
    """Whether ``node`` is a spell's token that enters attacking where its sneak cost
    was paid (:attr:`TokenBodyLink.sneaked`)."""
    paid = getattr(unit.node, "condition", None)
    return (
        getattr(node, "enters_attacking", False) is True
        and tag_of(paid) == "CastVariantPaid"
        and getattr(paid, "variant", None) == "Sneak"
    )


def _is_the_card(unit: AbilityUnit) -> bool:
    """Whether a trigger's one condition is that the card itself is no token ("when this
    creature enters, if it isn't a token"): the card always meets it."""
    held = getattr(unit.node, "condition", None)
    asked = getattr(held, "filter", None)
    return (
        tag_of(held) == "ZoneChangeObjectMatchesFilter"
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
        and filter_predicates(asked) == ("NonToken",)
        and list(list_field(asked, "type_filters")) == ["Permanent"]
    )


def token_links(card: dict, tree: ConceptTree) -> tuple[TokenBodyLink, ...]:
    """The token makers of one face with their tokens."""
    out: list[TokenBodyLink] = []
    placed = [link for link in boost_links(tree) if link.on_made is not None]
    # a printed number of counters is the boost number's; one that something counts is
    # the token's own size
    counted = {
        link.unit: link.counts
        for link in placed
        if link.held == COUNTER and link.amount != "fixed"
    }
    grown = {link.unit for link in placed} - set(counted)
    leaving = card_leave_links(card, "you")
    cleaned = {
        link.ability
        for link in leaving
        if link.tokens_only and link.delivery == _DELAYED
    }
    swept = [link for link in leaving if token_counts.sweeps_its_own(link)]
    for index, node, made in bl.links_of(tree, _token_nodes):
        unit = f"{tree.name}|{index}"
        boosts: tuple[BoostLink, ...] = ()
        for_good: tuple[str, ...] = ()
        then: tuple[TokenBodyLink, ...] = ()
        if tag_of(node) == _COPY:
            source, body = _copied_body(card, tree, tree.units[index], node)
        else:
            for_good = _given_for_good(tree.units[index])
            face = token_face(tree, node, for_good)
            source, body = PRINTED, body_of({}, face)
            boosts = boost_links(face)
            then = token_links(card, face)
            counted_as = body.counted
            if (
                counted_as is not None
                and counted_as.key == CREATURES_AND_ARTIFACTS
                and tree.is_type("Artifact")
                and not tree.is_type("Creature")
            ):
                body = replace(body, counted=replace(counted_as, beside=1))
        key, times, laid = "", 1, False
        by_count = unit in counted
        if (
            source == PRINTED
            and unit not in grown
            and (by_count or body.toughness == 0)
        ):
            key, times, read = _laid(tree.units[index], node, counted.get(unit, ""))
            read = read and token_counts.held(card, made, key)
            laid = bool(key or times) and (read or not by_count)
            if laid and not key:
                sides = {s: (getattr(body, s) or 0) + times for s in _SIDES}
                body = replace(body, unread="", **cast("Any", sides))
            key, times = (key, times) if laid and key else ("", 1)
        elif source == PRINTED and body.size is None and body.counted is None:
            key, times = _size_of(node)
        if _is_the_card(tree.units[index]):
            words = tuple(w for w in made.unpriced if w != "a condition")
            made = replace(made, conditional=False, gated=False, unpriced=words)  # noqa: PLW2901
        key_of = ability_key(tree, index, tree.units[index])
        gone = key_of in cleaned
        sneaked = _sneaked(tree.units[index], node)
        at_once = getattr(node, "enters_attacking", False) is True
        out.append(
            TokenBodyLink(
                **{f.name: getattr(made, f.name) for f in fields(bl.BodyLink)},
                unit=unit,
                source=source,
                body=body,
                kinds=_kinds_of(node),
                colours=tuple(str(name) for name in list_field(node, "colors")),
                one_of_a_name=str(getattr(node, "name", ""))
                if "Legendary" in list_field(node, "supertypes")
                else "",
                boosts=boosts,
                makes_more=bool(then),
                then=then,
                countered=unit in grown or (by_count and not laid),
                sized_by=key,
                size_times=times,
                laid=laid,
                taught=tuple(map(normalised_keyword_name, for_good)),
                raised=body.toughness == 0 and _raised(tree, node),
                own_counters=source == ITSELF and _with_its_counters(tree.units[index]),
                needs=_needs(tree, tree.units[index], node)
                if tag_of(node) == _COPY
                else "",
                one_turn=gone,
                tapped=getattr(node, "tapped", False) is True
                and not (at_once and (sneaked or gone)),
                sneaked=sneaked,
                attacking=at_once and not (sneaked or gone),
                or_a_copy=any(
                    tag_of(one) == _COPY
                    and tag_of(getattr(one, "target", None)) == "AttachedTo"
                    for _c, one in instructions(tree.units[index].effects)
                ),
                ends_the_last=made.repeatable
                and any(link.ability == key_of for link in swept),
                swept_at=max(
                    (link.chapter for link in swept if link.chapter > made.chapter > 0),
                    default=0,
                ),
            )
        )
    return tuple(out)


@card_read("token_body_links")
def card_token_body_links(card: dict) -> tuple[TokenBodyLink, ...]:
    """Every creature token the card makes for you, with what it is."""
    links = (link for tree in trees_for(dict(card)) for link in token_links(card, tree))
    return as_often(links, "count")
