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

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import how_many
from mtg_utils._analysis.links.boosts import BoostLink, _count_key, _fixed, boost_links
from mtg_utils._analysis.links.creature_body import CreatureBody, body_of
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
    iter_typed_nodes,
    trigger_def_unit,
    walk_effect_chain,
)
from mtg_utils._card_ir.crosswalk.reads import (
    filter_inzone_zones,
    filter_predicates,
    fixed_count,
    has_fixed_count,
    list_field,
    node_duration,
    or_arms,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode
from mtg_utils._card_ir.trees import trees_for

#: What a token's size is read from: its own printed face, the card it copies (itself),
#: or an average creature of yours (a copy of a permanent chosen on the battlefield).
PRINTED, ITSELF, AVERAGE = "printed", "itself", "average"
_COPY = "CopyTokenOf"
#: "A card exiled with this Saga": what another ability of the card exiled.
_EXILED_WITH_IT = "ExiledBySource"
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
    #: The boosts of the token's own abilities.
    boosts: tuple[BoostLink, ...] = ()
    #: The same ability puts counters on it (``BoostLink.on_made``), which the boost
    #: number reads: a 0/0 lives by them (CR 704.5f).
    countered: bool = False
    #: What its size counts AS IT IS MADE ("an X/X, where X is ..."): ``how_many``'s and
    #: ``having``'s keys, an ``{X}`` paid ``how_many.PAID_X``, counters no file holds
    #: ``how_many.SOME``; how much each one counted adds to each side; and whether that
    #: size is +1/+1 counters the same ability puts on it (:func:`_laid`). A size
    #: that goes on counting is the body's own (``CreatureBody.counted``).
    sized_by: str = ""
    size_times: int = 1
    laid: bool = False
    #: A static of the maker's own raises tokens of this kind ("Elementals you control
    #: get +1/+1"): a printed toughness of 0 lives by it (CR 704.5f).
    raised: bool = False
    #: The ability that makes it takes it away as the turn ends (``DeathLink.
    #: tokens_only``, delayed: mobilize, "Sacrifice it at the beginning of the next end
    #: step"), however often the ability is used.
    one_turn: bool = False
    #: It enters tapped and not attacking: no block on the opponent's next turn (CR
    #: 509.1a), as a card that enters tapped (row B5.2).
    tapped: bool = False
    #: What must be there to copy: a token of yours the card does not make itself
    #: (:data:`A_TOKEN`) or makes (:data:`OWN_TOKEN`), a card in your graveyard
    #: (:data:`A_CARD`); ``""``: a creature on the battlefield, or the card.
    needs: str = ""
    #: The next sentence gives a copy of the card the +1/+1 counters the card has ("Put
    #: a +1/+1 counter on that token for each +1/+1 counter on this creature"): the copy
    #: is the card as it stands, which every reading takes with none (LOW).
    own_counters: bool = False


#: The kinds of :attr:`TokenBodyLink.needs`.
A_TOKEN, OWN_TOKEN, A_CARD = "a token", "a token of its own", "a card"
_TOKENS_OF_YOURS = frozenset({A_TOKEN, OWN_TOKEN})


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
    return ConceptTree(
        name=f"{tree.name}'s token",
        oracle_id="",
        units=tuple(units),
        card_types=("Creature",),
        card_subtypes=tuple(name for name in types if name != "Creature"),
        power=_fixed(getattr(node, "power", None)),
        toughness=_fixed(getattr(node, "toughness", None)),
        card_keywords=tuple(
            k if isinstance(k, str) else str(tag_of(k))
            for k in (*list_field(node, "keywords"), *for_good)
        ),
    )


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


def _arms(tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode) -> list[object]:
    """What a copy names, its ``Or``'s arms apart (``deaths.copied_object``); of "the
    exiled card" of another ability of the card, what that ability exiled."""
    copied = copied_object(tree, node, unit=unit)
    if tag_of(copied) == "TrackedSet" or any(
        tag_of(arm) == _EXILED_WITH_IT for arm in iter_typed_nodes(copied)
    ):
        copied = next(
            (
                getattr(cnode.node, "target", None)
                for other in tree.units
                if other is not unit
                for cnode in other.effects
                if tag_of(cnode.node) == "ChangeZone"
                and getattr(cnode.node, "destination", None) == "Exile"
            ),
            copied,
        )
    return list(or_arms(copied))


def _needs(tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode) -> str:
    """What must be there to copy that no count of the copies asks
    (:attr:`TokenBodyLink.needs`)."""
    arms = _arms(tree, unit, node)
    if any("Graveyard" in filter_inzone_zones(arm) for arm in arms):
        # a copy the count reads keeps the count's own terms
        return "" if makes_creature_tokens(tree, unit, node) else A_CARD
    if not any(
        "Token" in filter_predicates(arm) and not list_field(arm, "type_filters")
        for arm in arms
    ):
        return ""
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
    if _needs(tree, unit, node) in _TOKENS_OF_YOURS:
        # "a copy of target token you control": what a text that gives no size makes
        return PRINTED, CreatureBody(creature=True, power=1, toughness=1)
    body = body_of(card, tree) if itself else CreatureBody()
    sets = {
        _SETS[str(tag_of(mod))]: getattr(mod, "value", None)
        for mod in list_field(node, "additional_modifications")
        if tag_of(mod) in _SETS
    }
    if len(sets) == len(_SETS) and all(isinstance(v, int) for v in sets.values()):
        body = replace(body, creature=True, unread="", counted=None, counters=0, **sets)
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


def _laid(unit: AbilityUnit, node: TypedMirrorNode) -> tuple[str, int]:
    """(what counts, how many each) of the +1/+1 counters the same ability puts on the
    0/0 it makes, after it is made: "Put six +1/+1 counters on it", "put this
    creature's counters on that token". A printed number is ``("", number)``, none
    ``("", 0)``."""
    after = False
    for _cnode, other in instructions(unit.effects):
        if other is node:
            after = True
        tag, target = tag_of(other), getattr(other, "target", None)
        if not after or tag not in ("PutCounter", "MoveCounters"):
            continue
        on_it = tag_of(target) == "LastCreated"
        if tag == "MoveCounters" and on_it:
            return how_many.SOME, 1
        if not on_it or getattr(other, "counter_type", None) != _PLUS_COUNTER:
            continue
        if has_fixed_count(other, "count"):
            return "", fixed_count(getattr(other, "count", None)) or 0
        return bl.number_by(other, "")
    return "", 0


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
    """The count's makers, and the copies it leaves out because what they copy may be no
    creature ("target artifact, creature, or land"): never one whose types are set."""
    counted = bl.token_makers(tree, unit)
    return tuple(
        node
        for _cnode, node in instructions(unit.effects)
        if any(node is one for one in counted)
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
    if _needs(tree, unit, node) in _TOKENS_OF_YOURS:
        return True
    return any(
        {"Creature", "Permanent"} & {str(t) for t in list_field(arm, "type_filters")}
        for arm in _arms(tree, unit, node)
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
    grown = {link.unit for link in boost_links(tree) if link.on_made is not None}
    cleaned = {
        link.ability
        for link in card_leave_links(card, "you")
        if link.tokens_only and link.delivery == _DELAYED
    }
    for index, node, made in bl.links_of(tree, _token_nodes):
        unit = f"{tree.name}|{index}"
        boosts: tuple[BoostLink, ...] = ()
        if tag_of(node) == _COPY:
            source, body = _copied_body(card, tree, tree.units[index], node)
        else:
            face = token_face(tree, node, _given_for_good(tree.units[index]))
            source, body = PRINTED, body_of({}, face)
            boosts = boost_links(face)
        key, times, laid = "", 1, False
        if source == PRINTED and body.toughness == 0 and unit not in grown:
            key, times = _laid(tree.units[index], node)
            laid = bool(key or times)
            if laid and not key:
                body = replace(body, unread="", power=times, toughness=times)
            times = times if key else 1
        elif source == PRINTED and body.size is None and body.counted is None:
            key, times = _size_of(node)
        if _is_the_card(tree.units[index]):
            words = tuple(w for w in made.unpriced if w != "a condition")
            made = replace(made, conditional=False, gated=False, unpriced=words)  # noqa: PLW2901
        out.append(
            TokenBodyLink(
                **{f.name: getattr(made, f.name) for f in fields(bl.BodyLink)},
                unit=unit,
                source=source,
                body=body,
                kinds=tuple(str(name) for name in list_field(node, "types")),
                boosts=boosts,
                countered=unit in grown,
                sized_by=key,
                size_times=times,
                laid=laid,
                raised=body.toughness == 0 and _raised(tree, node),
                own_counters=source == ITSELF and _with_its_counters(tree.units[index]),
                needs=_needs(tree, tree.units[index], node)
                if tag_of(node) == _COPY
                else "",
                one_turn=ability_key(tree, index, tree.units[index]) in cleaned,
                tapped=getattr(node, "tapped", False) is True
                and getattr(node, "enters_attacking", False) is not True,
            )
        )
    return tuple(out)


@card_read("token_body_links")
def card_token_body_links(card: dict) -> tuple[TokenBodyLink, ...]:
    """Every creature token the card makes for you, with what it is."""
    return tuple(
        link for tree in trees_for(dict(card)) for link in token_links(card, tree)
    )
