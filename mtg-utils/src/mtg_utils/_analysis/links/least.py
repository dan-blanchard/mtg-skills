"""THE LEAST A COUNTED AMOUNT CAN BE, by the words alone (ruling G795 (4)).

An amount no file holds is read at ONE, a floor, only where its least IS one: "that
much" of the event that sets the ability off, a count the card itself is one of, "two
plus ...". "For each card discarded this way" can be none, and is read as nothing with
a word. :func:`least_of` says which, for every family that has such a floor (the life,
the cards, the damage of a source that repeats); what it cannot tell is none: a reading
too low, never one too high.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    _iter_typed_nodes,
    effect_wrapper_field,
    filter_controller,
    filter_core_types,
    filter_predicates,
    list_field,
    since_your_last_turn,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from mtg_utils._card_ir.crosswalk import AbilityUnit, ConceptTree


class _Said(NamedTuple):
    """Where a count stands: its card, its ability, how that is set off, and the
    instructions of the ability before it."""

    tree: ConceptTree
    unit: AbilityUnit
    delivery: str
    before: tuple[object, ...]


#: The deliveries no event with an amount sets off: "that many" is then what an
#: instruction before it was done to, "any number" of them ("discard any number of
#: cards, then draw that many cards": Cavalier of Flame).
_NO_AMOUNT = frozenset(
    {"spell", "activated", "loyalty", "triggered:enters", "triggered:phase"}
)
#: What the battlefield is called where an ability names the zone it works from.
_OUT = "Battlefield"


def least_of(
    count: object,
    tree: ConceptTree,
    unit: AbilityUnit,
    delivery: str,
    before: tuple[object, ...] = (),
) -> int:
    """The least the amount ``count`` comes to when its instruction is followed, 0 where
    it can be none. ``before``: the instructions that resolve before it."""
    least = _least(count, _Said(tree, unit, delivery, before))
    return 0 if least <= 0 else int(least)


def _least(count: object, said: _Said) -> float:
    node = cast("Any", count)
    tag = tag_of(node)
    if tag == "Fixed":
        return node.value
    if tag == "Ref":
        return _counted(node.qty, said)
    if tag == "Sum":
        return sum(_least(part, said) for part in list_field(node, "exprs"))
    if tag == "Max":
        return max(_least(part, said) for part in list_field(node, "exprs"))
    if tag == "Difference":
        return int(_asked_for(node, said))
    inner = getattr(node, "inner", None)
    if inner is None:
        return 0
    least = _least(inner, said)
    if tag == "Offset":
        return least + node.offset
    if tag == "Multiply":
        # "four minus the number of ...": no count is too great for it
        return least * node.factor if node.factor > 0 else -math.inf
    if tag == "ClampMin":
        return max(least, node.minimum)
    if tag == "DivideRounded" and least > 0:
        up = str(node.rounding) == "Up"
        return (math.ceil if up else math.floor)(least / node.divisor)
    return 0


def _asked_for(difference: Any, said: _Said) -> bool:  # noqa: ANN401
    """Whether the ability asks that there be one: "if that player has more cards in
    hand than you, draw cards equal to the difference"."""
    two = [getattr(side, "qty", None) for side in (difference.left, difference.right)]
    return None not in two and any(
        str(n.comparator) == "GT"
        and [getattr(n.lhs, "qty", None), getattr(n.rhs, "qty", None)] == two
        for n in cast("Any", _iter_typed_nodes(cast("Any", said.unit.node)))
        if tag_of(n) == "QuantityCheck"
    )


def _counted(qty: object, said: _Said) -> int:
    """The least of a bare quantity: ONE or none."""
    q = cast("Any", qty)
    if since_your_last_turn(q):
        return 0
    read = _READS.get(tag_of(q) or "")
    return int(read(q, said)) if read is not None else 0


def of_an_event(delivery: str) -> bool:
    """Whether "that many" is the amount of the event that sets the ability off, one or
    more; not what an instruction before it was done to (:data:`_NO_AMOUNT`)."""
    return delivery not in _NO_AMOUNT


def _of_the_event(_q: Any, said: _Said) -> bool:  # noqa: ANN401
    """(... nor "any number of cards" an instruction before it moved: Neheb, Dreadhorde
    Champion's "discard any number of cards. If you do, draw that many cards")"""
    chosen = any(tag_of(getattr(n, "count", None)) == "UpTo" for n in said.before)
    return of_an_event(said.delivery) and not chosen


def _printed(node: object) -> int:
    """The number an instruction says of what it does, 0 where it says none."""
    many: Any = getattr(node, "count", None) or getattr(node, "amount", None)
    many = getattr(many, "value", None) if tag_of(many) == "Fixed" else many
    return many if isinstance(many, int) else 0


def _last(said: _Said, *tags: str) -> bool:
    """Whether the instruction just before is one of ``tags``, of a printed number."""
    last = said.before[-1] if said.before else None
    return tag_of(last) in tags and _printed(last) > 0


def _this_way(_q: Any, said: _Said) -> bool:  # noqa: ANN401
    """What the instruction just before did: "each opponent draws a card, then you draw
    a card for each card drawn this way", "loses 1 life and you gain that much life"."""
    return _last(said, "Draw", "LoseLife", "DealDamage")


def _players(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """ "... for each opponent who drew a card this way"."""
    done = tag_of(getattr(q, "filter", None)) == "PerformedActionThisWay"
    return done and _this_way(q, said)


def _speed(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """Your speed starts at 1 with "Start your engines!" (CR 702.179a)."""
    return tag_of(q.player) == "Controller" and (
        "StartYourEngines" in said.tree.card_keywords
    )


def _intensity(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """A printed starting intensity is one or more, and so is one just raised ("cards
    you own named ~ intensify. Then ..."; a digital mechanic, in no rule)."""
    raised = any(tag_of(node) == "Intensify" for node in said.before)
    starts = "StartingIntensity" in said.tree.card_keywords
    return tag_of(q.scope) == "Source" and (starts or raised)


def _counters(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """The counters on an object an instruction just before put one on, that the ability
    asks to have had one ("if it had one or more -1/-1 counters on it", "whenever a
    creature with counters on it dies"), or that entered with one and loses none."""
    kind = q.counter_type
    asked = cast("Any", getattr(said.unit.node, "condition", None))
    if tag_of(asked) in ("HadCounters", "HasCounters"):
        return getattr(asked, "counter_type", None) == kind
    own, its = tag_of(q.scope) == "Source", tag_of(q.scope) == "EventSource"
    watched = getattr(said.unit.node, "valid_card", None)
    if (own or its) and not _names_itself(watched) and "Counters" in _asks(watched):
        return True
    if own and _enters_with(said.tree, kind):
        return True
    return any(
        tag_of(node) == "PutCounter"
        and node.counter_type == kind
        and tag_of(node.count) == "Fixed"
        and (tag_of(node.target) == "SelfRef") == own
        for node in cast("Any", said.before)
    )


def _asks(filt: object) -> set[str]:
    return (
        set(filter_predicates(cast("Any", filt))) if tag_of(filt) == "Typed" else set()
    )


def _enters_with(tree: ConceptTree, kind: object) -> bool:
    """Whether the card enters with a printed number of counters and says nothing that
    takes one off."""
    nodes = [
        n for unit in tree.units for n in _iter_typed_nodes(cast("Any", unit.node))
    ]
    if any("RemoveCounter" in (tag_of(n) or "") for n in nodes):
        return False
    return any(
        tag_of(c.node) == "PutCounter"
        and cast("Any", c.node).counter_type == kind
        and _names_itself(cast("Any", c.node).target)
        and _printed(c.node) > 0
        for unit in tree.units
        if unit.origin == "replacement"
        for c in unit.effects
    )


def _done(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """What you did this turn, set off by your doing it ("the number of Attractions
    you've visited this turn (including this one)": Storybook Ride)."""
    this_one = said.delivery == f"triggered:{str(q.action).lower()}"
    return tag_of(q.player) == "Controller" and this_one


def _discarded(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """ "Discard a card: draw a card for each card you've discarded this turn"."""
    return tag_of(q.player) == "Controller" and any(
        tag_of(node) == "Discard" and tag_of(node.count) == "Fixed"
        for cost in said.unit.costs
        for node in cast("Any", _iter_typed_nodes(cost.node))
    )


def _is_out(said: _Said) -> bool:
    """Whether the card itself is on the battlefield as its ability counts: one of its
    own, not set off by its own end nor paid for with the card."""
    node = cast("Any", said.unit.node)
    where = [getattr(node, "activation_zone", None), *list_field(node, "trigger_zones")]
    if any(zone != _OUT for zone in where if isinstance(zone, str)):
        return False
    if said.delivery.startswith("triggered:"):
        watched = getattr(node, "valid_card", None)
        ends = said.delivery in ("triggered:dies", "triggered:leaves")
        return not ends or not _names_itself(watched)
    paid = (n for cost in said.unit.costs for n in _iter_typed_nodes(cost.node))
    return said.delivery in ("activated", "loyalty", "static") and not any(
        tag_of(n) in ("Sacrifice", "Exile") and _names_itself(n)
        for n in cast("Any", paid)
    )


def _names_itself(node: object) -> bool:
    return any(tag_of(n) == "SelfRef" for n in _iter_typed_nodes(cast("Any", node)))


def _properties(filt: object, tag: str) -> list[Any]:
    return [p for p in list_field(filt, "properties") if tag_of(p) == tag]


def _is_one(filt: object, said: _Said) -> bool:
    """Whether the card itself is what ``filt`` asks, all of it (a state it may not be
    in, another permanent, one attached to something: not)."""
    from mtg_utils._analysis.links.boosts import _narrowed
    from mtg_utils._analysis.links.deaths import card_meets_narrowing

    tree = said.tree
    if tag_of(filt) == "Or":
        return any(_is_one(arm, said) for arm in list_field(filt, "filters"))
    if tag_of(filt) != "Typed" or filter_controller(filt) not in (None, "You"):
        return False
    # an Aura on a player is one of those attached to that player (Curse of Thirst)
    worn = {"AttachedToPlayer"} if "Aura" in tree.card_subtypes else set()
    asks = {a for a in filter_predicates(filt) if a not in worn}
    if asks & {"Another", "InZone"} or any(a.startswith("AttachedTo") for a in asks):
        return False
    names = {str(p.name).lower() for p in _properties(filt, "Named")}
    met = {"Named"} if names == {tree.name.lower()} else set()
    if any(tag_of(n) == "PutCounter" and _names_itself(n) for n in said.before):
        met.add("Counters:GE:1")
    if said.delivery == "triggered:attacks":
        met.add("Attacking")
    tokens = [t for t in _narrowed(filt) if t not in met]
    kinds = set(filter_core_types(filt)) - {"Permanent"}
    return kinds <= set(tree.card_types) and bool(
        card_meets_narrowing(tree, tuple(tokens), tree.card_colours, types=True)
    )


def _just_made(filt: object, said: _Said) -> bool:
    """Whether tokens of yours the ability made just before are of the kind ``filt``."""
    if not _asks(filt) <= {"Token"} or filter_controller(filt) not in (None, "You"):
        return False
    kinds = set(filter_core_types(filt)) - {"Permanent"}
    made = [n for n in said.before if tag_of(n) == "Token" and _printed(n) > 0]
    return any(kinds <= set(n.types) and _yours(n, said) for n in cast("Any", made))


def _yours(token: Any, said: _Said) -> bool:  # noqa: ANN401
    """Whether you are among those who make it ("you and that player each create")."""
    scope = effect_wrapper_field(said.unit.node, token, "player_scope")
    whose = [tag_of(token.owner), *(tag_of(n) for n in list_field(scope, "filters"))]
    return "Controller" in whose


def _of_a_kind(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """A count of permanents the card is one of, or a token just made; of attackers, as
    somebody attacks."""
    filt = q.filter
    if _just_made(filt, said):
        return True
    if (
        said.delivery == "triggered:attacks"
        and filter_predicates(filt) == ("Attacking",)
        and filter_core_types(filt) == ("Creature",)
    ):
        return True
    return _is_out(said) and _is_one(filt, said)


def _colours(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """The colors among permanents the card is one of, where it has one itself."""
    among = getattr(q.source, "filter", None)
    return bool(said.tree.card_colours) and _is_out(said) and _is_one(among, said)


def _greatest(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """The greatest power or toughness among creatures the card is one of."""
    own = getattr(said.tree, str(q.property).lower(), None) or 0
    among = getattr(q.source, "filter", None)
    most = str(q.function) == "Max" and own > 0
    return most and _is_out(said) and _is_one(among, said)


def _party(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """Your party, where the card is a creature of it (CR 700.8)."""
    from mtg_utils._analysis.links.how_many import PARTY_TYPES

    one = bool(set(PARTY_TYPES) & set(said.tree.card_subtypes))
    return tag_of(q.player) == "Controller" and _is_out(said) and one


def _put_away(q: Any, said: _Said) -> bool:  # noqa: ANN401
    """The creatures of a kind that died this turn, as the card itself dies one or its
    ability destroys one just before ("destroy target creature. Then draw a card for
    each creature that died this turn")."""
    if any(tag_of(n) == "Destroy" for n in said.before):
        return filter_core_types(q.filter) == ("Creature",) and not (
            _asks(q.filter) or filter_controller(q.filter)
        )
    own = said.delivery == "triggered:dies" and _names_itself(
        getattr(said.unit.node, "valid_card", None)
    )
    died = str(q.from_) == _OUT
    return own and died and _is_one(q.filter, said)


#: What shows a printed number of cards, and the instructions that take none of them.
_SHOWS = ("RevealTop", "ExileTop", "Dig")
_TAKES_NONE = frozenset(
    {"Choose", "RevealChosenNumbers", "DealDamage", "Token", "CreateDelayedTrigger"}
)


def least_moved(
    node: Any,  # noqa: ANN401
    tree: ConceptTree,
    unit: AbilityUnit,
    before: tuple[object, ...],
) -> int:
    """ONE where the set of cards ``node`` moves whole has a card by the words: the card
    set aside as this one came ("return the exiled card to its owner's hand"), or what
    is left of a printed number shown ("exile one of them and put the other into your
    hand"). "All land cards revealed this way" can be none."""
    of, among = tag_of(node.target), getattr(node.target, "filter", None)
    if of == "ExiledBySource":
        return int(_set_aside(tree))
    if of == "TrackedSetFiltered" and (_asks(among) or not _any_card(among)):
        return 0
    each = any(effect_wrapper_field(unit.node, n, "repeat_for") for n in before)
    left = 0 if each else _left(before)
    return int(of in ("TrackedSet", "TrackedSetFiltered") and left > 0)


def _any_card(filt: object) -> bool:
    return tag_of(filt) == "Any" or list_field(filt, "type_filters") == ["Card"]


def _left(before: tuple[object, ...]) -> int:
    """The cards left of a printed number shown, each taker taking its most."""
    left = 0
    for node in cast("Any", before):
        tag = tag_of(node) or ""
        if tag in _SHOWS:
            left = _printed(node) - (getattr(node, "keep_count", None) or 0)
        elif tag == "ChooseFromZone":  # "put the chosen cards into your hand"
            left = 0 if getattr(node, "up_to", False) else _printed(node)
        elif tag in ("ChangeZone", "PutAtLibraryPosition"):
            left -= max(_printed(node), 1)
        elif tag not in _TAKES_NONE:
            return 0
    return left


def _set_aside(tree: ConceptTree) -> bool:
    """Whether the card sets a card aside as it is cast or enters. (Whether one was
    there to be set aside is a chance the number has, and no amount.)"""
    from mtg_utils._analysis.links.choices import additional_cost

    asked = additional_cost(tree)
    if asked.get("type") == "Required" and asked["data"].get("action") == "ExileChosen":
        return True
    return any(
        _exiles_one(node, unit)
        for unit in tree.units
        if unit.origin == "trigger"
        and str(getattr(unit.node, "destination", "")) == _OUT
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
        for node in (c.node for c in unit.effects)
    )


def _exiles_one(node: Any, unit: AbilityUnit) -> bool:  # noqa: ANN401
    if effect_wrapper_field(unit.node, node, "multi_target") is not None:
        return False  # "up to one target ..."
    if tag_of(node) == "ExileTop":
        return _printed(node) > 0
    if tag_of(node) == "Dig" and not (getattr(node, "keep_count", None) or 0):
        return False
    return tag_of(node) in ("ChangeZone", "Dig") and str(node.destination) == "Exile"


#: What reads the least of each quantity phase names; any other can be none.
_READS: Mapping[str, Callable[[Any, _Said], int]] = {
    "EventContextAmount": lambda q, said: _of_the_event(q, said) or _this_way(q, said),
    "EventContextPlayerCount": _of_the_event,
    "PreviousEffectAmount": _this_way,
    "PlayerCount": _players,
    # "for each of those cards", the number of them printed
    "TrackedSetSize": lambda _q, said: _last(said, "RevealTop"),
    "Speed": _speed,
    "Intensity": _intensity,
    "CountersOn": _counters,
    # "each player discards a card. ... for each card type among" them: one card has one
    "DistinctCardTypes": lambda _q, said: _last(said, "Discard"),
    "CardsDiscardedThisTurn": _discarded,
    "PlayerActionsThisTurn": _done,
    # a creature on the battlefield has a toughness of one or more (CR 704.5f)
    "Toughness": lambda _q, _said: 1,
    "ObjectCount": _of_a_kind,
    "ObjectCountDistinct": _of_a_kind,
    "DistinctColorsAmong": _colours,
    "PropertyAggregate": _greatest,
    "PartySize": _party,
    "ZoneChangeCountThisTurn": _put_away,
}
