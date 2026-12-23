"""The creature on the BACK FACE of a double-faced card (batch BB; ADR-0070's amendment
"the creature on the back face"; QUICK PASS, rows BB.1 to BB.7 of
``data/quick_pass.json``).

A card with two faces is one card, never two bodies at once (CR 701.27a; one that
transforms is no new object, CR 701.27c, one exiled to return is): on the
turns it stands turned over the back's rents REPLACE the front's; the two are never both
there. How often it stands so is COUNTED in the games (``data/back_faces.json``: the
face up at the end of each own turn, no result read), one curve for each KIND of
turning, never a card's own: paid for with mana, by own turns since your mana fits the
cost (the board's own mana, so each board has its own turn); night; the card's own
trigger or count; a back that is a Saga, which leaves its face again. A card whose
front is no creature (a Siege defeated, CR 310.12b; a Saga's last chapter; another
permanent) has the back's body alone, on the counted share of ALL its casts: that count
holds the back's own stay. A turning its controller pays for never takes the body below
the front's where its controller chooses the turning.

The mana a turning asks (where its cost holds mana, with anything else beside it) is
its own negative figure, never added to the points (``asked``): the mana times each new
share turned, at the price of a mana that had a use (``mana_impact.tapped_price_on``),
as an Equipment's equips are charged; a Phyrexian symbol is paid in life (CR 107.4f),
a figure of its own. The back's size and keywords are read by the front's own reads
(``creature_body.back_body``).

Unread, and still owed: a back with a drawback or a size no board carries, craft (CR
702.167a), an instant or sorcery in front, a land in front, and a card that turns only
by dying (the creature comes back: an arrival, not a share of the front's stay). The
other families' numbers read the front's
body as before. This module holds no number but 0 and 1.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from functools import lru_cache
from importlib.resources import files
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.card_reads import card_read, whole
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import face_down as fd
from mtg_utils._analysis.links import having, nth_event
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.arrivals_impact import stock
from mtg_utils._analysis.links.creature_body import (
    CreatureBody,
    _back_tree,
    _front_tree,
    back_body,
    card_body,
)
from mtg_utils._analysis.links.deaths import unit_use_facts
from mtg_utils._analysis.links.impact import (
    Board,
    arrival_class,
    from_turn,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._analysis.links.terms import MISSING, restriction_condition
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    iter_cost_leaves,
    iter_typed_nodes,
    list_field,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

#: What turns a card over, each a curve of ``data/back_faces.json``.
PAID = "paid"
NIGHT = "night"
OWN = "own"
SIEGE = "siege"
CHAPTER = "chapter"
PERMANENT = "permanent"
SAGA_BACK = "saga_back"
#: Turned over by crafting (CR 702.167a): a price of mana and materials, read on the
#: paid kind's counted curve.
CRAFT = "craft"
#: A land turned over by an ability that asks mana and creatures of yours given up
#: (Westvale Abbey): the paid kind's curve, from the turn you have that many of them.
GIVEN = "given"
_CURVES = {CRAFT: PAID, GIVEN: PAID}
#: Turned over by the Nth of an event (``nth_event``): by the event's rate, or its own
#: counted curve where the file holds one for as many of that event.
NTH = "nth"
#: A Siege's back that is no creature (:func:`siege_back`): one that stays, and one that
#: does what it does once (a sorcery, a permanent that spends itself).
SIEGE_STAYS, SIEGE_ONCE = "siege_stays", "siege_once"
#: The zero answer of haste on a back the card turns to where it stands
#: (:func:`turns_where_it_stands`).
HASTE_TURNED = "haste on a card turned over where it stands: it came on an earlier turn"
#: Why a crafted back is unread: no file counts what it exiles beside itself.
NO_MATERIAL = "how often you have its craft's materials is not counted"
#: Each kind's row of the quick pass.
ROWS = {
    PAID: "BB.1",
    NIGHT: "BB.2",
    OWN: "BB.3",
    SIEGE: "BB.4",
    CHAPTER: "BB.5",
    PERMANENT: "BB.6",
    SAGA_BACK: "BB.7",
}
#: Why a back that is a creature is still unread, where there is a word for it.
ROWS[CRAFT] = "BC.4"
ROWS[GIVEN] = "R2T.G3.e3"
ROWS[NTH] = nth_event.ROW
ROWS[SIEGE_STAYS] = ROWS[SIEGE_ONCE] = "R2E.siege.s3"
RETURNS = "returns"
LAND_FRONT = "land front"
#: The breakdown's key of what the back adds to the front's body.
BACK_SOURCE = "once it has turned over"
_ITSELF = (None, "", "SelfRef", "ParentTarget")
_PHYREXIAN = "Phyrexian"


@dataclass(frozen=True)
class Material:
    """What a craft exiles beside the card (CR 702.167a): ``count`` or more of ``kind``
    (``having``'s name; ``""`` where the text names none it holds), for a card of
    ``colours``; ``given``: a cost's creatures given up, on the battlefield alone."""

    kind: str
    count: int
    colours: tuple[str, ...] = ()
    given: bool = False


@dataclass(frozen=True)
class Turning:
    """What turns a card to its back face: the ``kind``, the ``mana`` its cost asks with
    each Phyrexian symbol paid in ``life`` (the count of symbols), whether that cost
    ``taps`` the card, and whether its controller chooses to turn it."""

    kind: str
    mana: int = 0
    taps: bool = False
    life: int = 0
    chosen: bool = False
    material: Material | None = None
    nth: nth_event.Nth | None = None


@dataclass(frozen=True)
class Asked:
    """What a card's turnings ask over a game: the ``mana`` that had a use and the
    ``life`` paid for its Phyrexian symbols."""

    mana: float
    life: float


@lru_cache(maxsize=1)
def back_faces_input() -> Mapping[str, Any]:
    """The counted shares (``data/back_faces.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/back-faces/inputs.py``)."""
    path = files("mtg_utils").joinpath("data", "back_faces.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _turns_over(unit: AbilityUnit) -> bool:
    """Whether an ability turns its own card over: transforms it, or returns it to the
    battlefield transformed."""
    return any(
        (
            tag_of(c.node) == "Transform"
            and tag_of(getattr(c.node, "target", None)) in _ITSELF
        )
        or getattr(c.node, "enter_transformed", None) is True
        for c in unit.effects
    )


def _from_the_graveyard(unit: AbilityUnit) -> bool:
    """An ability its card uses in the graveyard: what it brings back is a new object
    (CR 400.7), an arrival (``arriving_bodies.OTHER_FACE``), not a turn of the front."""
    return getattr(unit.node, "activation_zone", None) == "Graveyard"


def _at_night(unit: AbilityUnit) -> bool:
    """A trigger on how many spells were cast last turn."""
    condition = getattr(unit.node, "condition", None)
    return condition is not None and any(
        tag_of(n) == "SpellsCast" and getattr(n, "window", None) == "LastTurn"
        for n in iter_typed_nodes(condition)
    )


def _cost_leaves(unit: AbilityUnit) -> list[object]:
    return list(iter_cost_leaves(getattr(unit.node, "cost", None)))


def _asks(unit: AbilityUnit) -> Turning:
    """The mana, {T} and Phyrexian symbols an ability's cost holds (kind unset), a cut
    of it for each thing you have read at ONE (LOW)."""
    leaves = _cost_leaves(unit)
    mana = life = 0
    for cost in (getattr(leaf, "cost", None) for leaf in leaves):
        if tag_of(cost) != "Cost":
            continue
        mana += int(getattr(cost, "generic", 0))
        shards: Iterable[object] = getattr(cost, "shards", ()) or ()
        for shard in shards:
            if str(shard).startswith(_PHYREXIAN):
                life += 1
            else:
                mana += 1
    taps = any(tag_of(leaf) == "Tap" for leaf in leaves)
    cut = getattr(unit.node, "cost_reduction", None)
    if cut is not None and tag_of(getattr(cut, "condition", None)) is None:
        mana = max(0, mana - int(getattr(cut, "amount_per", 0)))
    return Turning(OWN, mana, taps, life)


def _under_a_condition(unit: AbilityUnit) -> bool:
    """An "activate only if", or a condition of its own on the way to the turning."""
    held = getattr(unit.node, "activation_restrictions", None)
    if isinstance(held, (list, tuple)) and any(
        restriction_condition(one) is not MISSING for one in held
    ):
        return True
    return any(
        tag_of(getattr(node, "condition", None)) is not None
        for node in iter_typed_nodes(unit.node)
    )


def _paid(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """An ability whose whole cost is mana, with or without {T}, and that nothing else
    holds back."""
    tags = {str(tag_of(leaf)) for leaf in _cost_leaves(unit)}
    if "Mana" not in tags or tags - {"Mana", "Tap"}:
        return False
    return not (
        unit_use_facts(tree, unit).get("conditional") or _under_a_condition(unit)
    )


def _gives_creatures(unit: AbilityUnit) -> Turning | None:
    """The turning of a land whose cost is mana, its own {T}, life and a number of
    creatures given up, under no other condition; the land's own mana, given up with
    the {T}, is one of its price."""
    leaves = {str(tag_of(leaf)): leaf for leaf in _cost_leaves(unit)}
    given = getattr(leaves.get("Sacrifice"), "target", None)
    count = getattr(leaves.get("Sacrifice"), "count", None)
    if (
        "Mana" not in leaves
        or set(leaves) - {"Mana", "Tap", "PayLife", "Sacrifice"}
        or list_field(given, "type_filters") != [having.CREATURE]
        or not isinstance(count, int)
        or _under_a_condition(unit)
    ):
        return None
    asks = _asks(unit)
    return replace(
        asks,
        kind=GIVEN,
        mana=asks.mana + asks.taps,
        chosen=True,
        material=Material(having.CREATURE, count, given=True),
    )


def _for_mana(front: ConceptTree, unit: AbilityUnit) -> Turning | None:
    """The turning of a land whose whole cost is mana and its own {T}, one more mana."""
    asks = _asks(unit)
    mana = asks.mana + asks.taps
    paid = _paid(front, unit)
    return replace(asks, kind=PAID, mana=mana, chosen=True) if paid else None


def _given(front: ConceptTree) -> Turning | None:
    found = (
        _gives_creatures(unit) or _for_mana(front, unit)
        for unit in front.units
        if _turns_over(unit)
    )
    return next(filter(None, found), None)


def _chosen(unit: AbilityUnit) -> bool:
    """An activated ability, or a trigger its controller may decline."""
    return unit.origin == "ability" or any(
        getattr(node, "optional", None) is True for node in iter_typed_nodes(unit.node)
    )


def unread_back(card: dict) -> str:
    """Why a creature on a back face is left unread, where there is a word for it."""
    front = _front_tree(whole(card))
    if front is None:
        return ""
    if front.is_type("Land") and _given(front) is None:
        return LAND_FRONT
    if any(
        unit_use_facts(front, unit).get("own_death")
        for unit in front.units
        if _turns_over(unit)
    ):
        return RETURNS
    return ""


@card_read("back_face_turning")
def turning(card: dict) -> Turning | None:
    """What turns ``card`` to a creature on its back whose body is read, ``None`` where
    nothing does (:func:`way`), or the back or a creature in front has no body here."""
    body, how = card_body(card), way(card)
    if how is None or bp.unread(back_body(card)):
        return None
    front = _front_tree(card)
    creature = front is not None and front.is_type("Creature")
    if creature is not body.creature or bp.unread(body) is creature:
        return None
    return how


def _craft_of(card: dict, front: ConceptTree) -> Turning | None:
    """The craft of ``front`` (CR 702.167a), its mana and its material's chance."""
    crafts = next(
        (
            unit
            for unit in front.units
            if _turns_over(unit) and not _from_the_graveyard(unit) and _asks(unit).mana
        ),
        None,
    )
    if crafts is None:
        return None
    return replace(
        _asks(crafts), kind=CRAFT, chosen=True, material=_material(card, crafts)
    )


def crafted_thing(card: dict) -> Turning | None:
    """The craft of a card whose back is NO creature (:func:`way` reads none): its
    back's lines count from the turn it is crafted (``faces.reads``) as a creature's do;
    a creature in front and an unread back keep their own answers."""
    front, behind = _front_tree(card), _back_tree(card)
    if front is None or behind is None or "Craft" not in front.card_keywords:
        return None
    creature = behind.is_type("Creature") or front.is_type("Creature")
    if creature or back_body(card).crew is not None:
        return None
    return _craft_of(card, front)


@card_read("back_face_way")
def way(card: dict) -> Turning | None:
    """What turns ``card`` to a creature on its back, whether or not a body is read:
    ``None`` where the back is no creature (the games count none), or the way is not
    read (:func:`unread_back`; an instant or sorcery in front). A craft is read, on the
    counted chance of its material (:func:`material_chance`)."""
    front, behind = _front_tree(card), _back_tree(card)
    if front is None or behind is None:
        return None
    if not behind.is_type("Creature") and back_body(card).crew is None:
        return None
    if unread_back(card):
        return None
    if front.is_type("Land"):
        return _given(front)
    turns = [
        unit
        for unit in front.units
        if _turns_over(unit) and not _from_the_graveyard(unit)
    ]
    daybound = "Daybound" in front.card_keywords
    costed = [_asks(unit) for unit in turns]
    asks = next((one for one in costed if one.mana or one.life), Turning(OWN))
    asks = replace(asks, chosen=any(_chosen(unit) for unit in turns))
    if front.is_type("Creature"):
        if not turns and not daybound:
            return None
        if "Saga" in behind.card_subtypes:
            return replace(asks, kind=SAGA_BACK)
        if daybound or any(_at_night(unit) for unit in turns):
            return replace(asks, kind=NIGHT)
        for unit in turns:
            if _paid(front, unit):
                return replace(_asks(unit), kind=PAID, chosen=True)
            if (nth := nth_event.turning(front, unit)) is not None:
                return replace(asks, kind=NTH, nth=nth)
        return asks
    if "Craft" in front.card_keywords:
        return _craft_of(card, front)
    if "Siege" in front.card_subtypes:
        return replace(asks, kind=SIEGE)
    if not turns or front.is_type("Instant") or front.is_type("Sorcery"):
        return None
    return replace(asks, kind=CHAPTER if "Saga" in front.card_subtypes else PERMANENT)


def siege_back(card: dict) -> Turning | None:
    """The turning of a Siege whose back is no creature: defeated, exiled and cast
    transformed (CR 310.12b), by the counted share of ALL its casts whose back stands,
    or, for a back that does its part once, whose back has been cast by then. ``None``
    for any other card, and for a planeswalker behind (its loyalty uses are its own)."""
    front, behind = _front_tree(card), _back_tree(card)
    if front is None or behind is None or "Siege" not in front.card_subtypes:
        return None
    if way(card) is not None or behind.is_type("Planeswalker"):
        return None
    once = (
        behind.is_type("Instant")
        or behind.is_type("Sorcery")
        or any(
            tag_of(leaf) == "Sacrifice"
            and tag_of(getattr(leaf, "target", None)) == "SelfRef"
            for unit in behind.units
            for leaf in _cost_leaves(unit)
        )
    )
    return Turning(SIEGE_ONCE if once else SIEGE_STAYS)


def turns_where_it_stands(card: dict) -> bool:
    """Whether the card transforms on the battlefield, where it came a turn or more
    before: a haste behind adds nothing to it (CR 302.6: the player has "controlled the
    permanent continuously since their most recent turn began"). A card that leaves and
    returns turned over (a craft, a Saga, a Siege) comes anew."""
    front, how = _front_tree(whole(card)), way(card)
    if front is None or how is None or how.kind not in (PAID, NIGHT, OWN, GIVEN, NTH):
        return False
    return not any(
        getattr(c.node, "enter_transformed", None) is True
        for unit in front.units
        if _turns_over(unit)
        for c in unit.effects
    )


def of_every_cast(how: Turning) -> bool:
    """Whether the kind's share is of all casts, the back's own stay inside it."""
    if how.kind == NTH:
        return False
    kind = _CURVES.get(how.kind, how.kind)
    return back_faces_input()["kinds"][kind]["of"] == "every cast"


def back(card: dict) -> CreatureBody | None:
    """The body on the back face, where this module reads it."""
    card = whole(card)
    return back_body(card) if turning(card) is not None else None


def _share(kind: str, turns: int) -> float:
    """The counted share at ``turns`` own turns, the last cell for every later one."""
    curve = back_faces_input()["kinds"][kind]["share"]
    return float(curve[min(turns, len(curve) - 1)])


def _material(card: dict, unit: AbilityUnit) -> Material:
    """What the craft of ``unit`` exiles beside ``card``."""
    colours = tuple(card.get("color_identity") or ())
    for leaf in _cost_leaves(unit):
        if tag_of(leaf) != "ExileMaterials":
            continue
        wanted = getattr(leaf, "materials", None)
        arms = list_field(wanted, "filters") or [wanted]
        kinds = {
            word
            if isinstance(word, str)
            else f"{getattr(word, 'key', '')}:{getattr(word, 'inner', '')}"
            for arm in arms
            for word in list_field(arm, "type_filters")
        } - {"Permanent", "Card"}
        count = getattr(getattr(leaf, "count", None), "count", None)
        if len(kinds) == 1 and isinstance(count, int):
            return Material(kinds.pop(), count, colours)
    return Material("", 1, colours)


def material_chance(material: Material, board: Board, turn: int) -> float | None:
    """The counted chance that you have ``material`` on own turn ``turn``: on the
    battlefield, a creature card in your graveyard beside it (the two apart, stated);
    ``None`` where no file holds the kind on that board. LOW for an artifact card in a
    graveyard, which none counts."""
    kind, least = material.kind, material.count
    turn = max(turn, 1)
    if material.given:
        return having.chance(kind, least, board, turn, out=False, itself=False)
    if kind == having.CREATURE:
        buried = having.counted(f"{having.GRAVEYARD}yours:creature", turn)
        return sum(
            p * q
            for n, p in board.spread("yours", turn, out=False)
            for m, q in buried
            if n + m >= least
        )
    if kind == "Artifact":
        kind = f"Type:{kind}"
    if got := having.own_basics(
        having.BASIC + kind.removeprefix("Subtype:"), material.colours, turn, board
    ):
        return sum(share for n, share in got if n >= least)
    return having.chance(kind, least, board, turn, out=False, itself=False)


def unread_on(how: Turning, board: Board) -> str:
    """Why a turning is unread on ``board`` alone (:data:`NO_MATERIAL`)."""
    if how.material is None or material_chance(how.material, board, 1) is not None:
        return ""
    return NO_MATERIAL


def turned(
    how: Turning, board: Board, cast: int, turn: int, mana_value: float
) -> float:
    """The share of the copies cast on own turn ``cast`` and still out at the end of own
    turn ``turn`` that stand turned over. Paid for: by own turns since the mana you have
    first fits the cost (``Board.your_mana``, split between the two whole amounts around
    its mean), less the card's own on the turn it is cast; a cost with {T} waits a turn
    (CR 302.6)."""
    if how.nth is not None:
        row = back_faces_input()["kinds"][NTH]
        if (how.nth.least, how.nth.event) == (row["least"], row["event"]):
            return _share(NTH, turn - cast)
        return how.nth.by(board, cast, turn)
    if _CURVES.get(how.kind, how.kind) != PAID:
        return _share(how.kind, turn - cast)
    return since_paid(
        how.mana,
        lambda turns: _share(PAID, turns),
        board,
        range(cast + 1 if how.taps else cast, turn + 1),
        lambda at: mana_value if at == cast else 0.0,
        lambda at: (
            1.0
            if how.material is None
            else material_chance(how.material, board, at) or 0.0
        ),
    )


def since_paid(
    price: int,
    curve: Callable[[int], float],
    board: Board,
    turns: range,
    less: Callable[[int], float],
    ready: Callable[[int], float] = lambda _at: 1.0,
) -> float:
    """What ``curve`` says at the last of the own ``turns``, by how many of them had the
    mana for ``price`` (the turn's own less ``less``), what else it needs ``ready``: a
    copy enters the curve on the first turn it could pay."""
    out = before = 0.0
    for at in turns:
        mana = board.on_turn(board.your_mana, at) - less(at)
        fits = max(before, bp.share_at_least(mana, price) * ready(at))
        out += (fits - before) * curve(turns[-1] - at + 1)
        before = fits
    return out


def _points(body: CreatureBody, board: Board, turn: int) -> float:
    if body.crew is not None and not body.creature:
        # a Vehicle on the back is worth what it is crewed
        rows = bp._crewed("yours", body, body.crew, board, turn, 0.0)  # noqa: SLF001
        return sum(points for _source, _part, points in rows)
    return sum(points for _source, _part, points in bp.rents_on(body, board, turn))


def _gained(card: dict, how: Turning, board: Board) -> float:
    """What the back's rents bring over the front's while it stands turned over."""
    front, behind = card_body(card), back_body(card)
    total = 0.0
    for cast, profile in bp.profiles(card, board):
        for turn, weight in profile:
            gain = _points(behind, board, turn) - _points(front, board, turn)
            if how.chosen:
                gain = max(0.0, gain)
            total += weight * turned(how, board, cast, turn, printed_value(card)) * gain
    return total


def _stock(card: dict, board: Board) -> list[tuple[int, list[tuple[int, float]]]]:
    """Each seen copy's casts by own turn for a card whose front is no creature, on the
    turns the games reach (the worth's own board's)."""
    on = bp.read_on(board)
    value, cls = printed_value(card), arrival_class(stays_as(card))
    return [
        (
            cast,
            list(
                from_turn(
                    cast,
                    on,
                    "",
                    share=share * board.reaches[cast] / on.reaches[cast],
                )
            ),
        )
        for cast, share in board.arrival.turns(value, board.reaches, cls)
        if cast < len(on.reaches) and on.reaches[cast] > 0
    ]


def from_then_on(card: dict, how: Turning, body: CreatureBody, board: Board) -> float:
    """A land's body from the turn its price is paid: each new share of the copies that
    have paid is one more creature from that turn on, with a creature's stay and not a
    land's (it may die from then on), its keywords' rents in the same share."""
    plain = replace(body, keywords=frozenset(), flying=False, reach=False)
    kind, total = str(bp.kind_of(body)), 0.0
    for cast_on, profile in bp.profiles(card, board):
        before = 0.0
        for turn, weight in profile:
            now = turned(how, board, cast_on, turn, printed_value(card))
            new, before = max(0.0, now - before), now
            bare = _points(plain, board, turn)
            words = _points(body, board, turn) / bare if bare else 1
            flies = body.flying or body.reach  # its kind's stock is its own already
            total += weight * new * stock(kind, turn) * (1 if flies else words)
    return total


def _behind(card: dict, how: Turning, board: Board) -> float:
    """The back's rents alone, for a card whose front is no creature: its casts times
    the counted share of all casts with the back out."""
    behind = back_body(card)
    if how.kind == GIVEN:
        return from_then_on(card, how, behind, board)
    if not of_every_cast(how):
        return sum(
            weight
            * turned(how, board, cast, turn, printed_value(card))
            * _points(behind, board, turn)
            for cast, profile in bp.profiles(card, board)
            for turn, weight in profile
        )
    return sum(
        weight * _share(how.kind, turn - cast) * _points(behind, board, turn)
        for cast, profile in _stock(card, board)
        for turn, weight in profile
    )


def asked(card: dict, board: Board) -> Asked:
    """What the turnings ask over a game: each new share turned, once."""
    card = whole(card)
    how = turning(card)
    if how is None or not (how.mana or how.life):
        return Asked(0, 0)
    casts = (
        bp.profiles(card, board)
        if card_body(card).creature or not of_every_cast(how)
        else _stock(card, board)
    )
    value, used, paid = printed_value(card), 0.0, 0.0
    for cast, profile in casts:
        before = 0.0
        for turn, weight in profile:
            now = turned(how, board, cast, turn, value)
            new = weight * max(0.0, now - before)
            used += new * tapped_price_on(turn, "use")
            paid += new
            before = now
    rules = back_faces_input()["rules"]
    return Asked(how.mana * used, how.life * rules["phyrexian_life"] * paid)


def presence(card: dict, board: Board) -> bp.Presence:
    """The body of ``card``: with a creature on its back the card's two faces as one
    permanent, or the back alone where the front is no creature; any other card's as
    ``face_down.presence`` reads it."""
    got = fd.presence(card, board)
    card = whole(card)
    how = turning(card)
    if how is None:
        return got
    if word := unread_on(how, board):
        return replace(got, marks=(*got.marks, word))
    row = qp.row(ROWS[how.kind])
    marks = [str(row["mark"])]
    if card_body(card).creature:
        points = _gained(card, how, board)
    else:
        points = _behind(card, how, board)
        got = bp.Presence(0, str(row["status"]), kind=bp.kind_of(back_body(card)))
        marks.append(str(bp.body_presence_input()["meta"]["label"]))
        if bp.read_on(board) is not board:
            marks.append(bp.CARRIED_WORTH_MARK)
    parts, sources = dict(got.parts or {}), dict(got.sources or {})
    parts[bp.STATED] = parts.get(bp.STATED, 0) + points
    sources[BACK_SOURCE] = points
    return replace(
        got,
        value=got.value + points,
        status=str(row["status"]),
        parts=parts,
        sources=sources,
        marks=(*got.marks, *marks),
    )
