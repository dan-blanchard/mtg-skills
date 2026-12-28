"""The creature on the BACK FACE of a double-faced card (batch BB; ADR-0070's amendment
"the creature on the back face"; QUICK PASS, rows BB.1 to BB.7 of
``data/quick_pass.json``).

A card with two faces is one card, never two bodies at once (CR 701.27a; one that
transforms is no new object, CR 701.27c, one exiled to return is): on the
turns it stands turned over the back's rents REPLACE the front's; the two are never both
there. How often it stands so is COUNTED in the games (``data/back_faces.json``: the
face up at the end of each own turn, no result read), one curve for each KIND of
turning, and within it the card's OWN share where it was played often enough (its row of
the kind's ``by_card``; ruling G758: a card's own count before the pooled one). The
kinds: paid for with mana, by own turns since your mana fits the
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

A card whose turning no kind holds, but which was played often enough to be counted
alone, has its OWN CELL (``cards``; :func:`counted`; rows C3E.stays and C3E.again), read
on that one card and on no other. A back that stays has its share by own turns after the
cast, as a kind has. A back that LEAVES AGAIN (a Saga after its last chapter, the land a
dead god came back as) has the first comings of its casts, and the front is up again or
not as the card's own words say (:func:`stands`).

Unread, and still owed: a back with a drawback or a size no board carries, craft (CR
702.167a), an instant or sorcery in front, a land in front, and a card that turns only
by dying (the creature comes back: an arrival, not a share of the front's stay), but for
those with a cell of their own. The
other families' numbers read the front's
body as before. This module holds no number but 0 and 1.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import cache, lru_cache
from importlib.resources import files
from itertools import pairwise
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.card_reads import card_read, whole
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import face_down as fd
from mtg_utils._analysis.links import having, nth_event, own_counts, walker_turns
from mtg_utils._analysis.links import quick_pass as qp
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
    Stays,
    _own_stay,
    arrival_class,
    arrival_profiles,
    from_turn,
    printed_value,
    returns_input,
    stays_as,
)
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._analysis.links.terms import MISSING, restriction_condition
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    final_chapter,
    iter_cost_leaves,
    iter_typed_nodes,
    list_field,
)
from mtg_utils._card_ir.paid_costs import split_id

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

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
#: A creature's back that is no creature, returned transformed as the front dies
#: (:func:`died_back`).
DIED = "died"
#: A card's OWN counted cell (``data/back_faces.json``, ``cards``), for a turning no
#: kind above holds: a back that stays, and one that leaves again (a Saga after its last
#: chapter, the land a dead god came back as, once it turns).
STAYS, AGAIN = "own cell: stays", "own cell: leaves again"

#: A planeswalker behind, by what its front's own line waits for (``walker_turns``).
WALKER = "walker"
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
ROWS[DIED] = "R2E.died.o4"
ROWS[STAYS], ROWS[AGAIN] = "C3E.stays", "C3E.again"


ROWS[WALKER] = walker_turns.ROW
#: The row of a craft counted on its own card: the arrivals number's (one reading).
CRAFTED_ROW = "AB.5"
#: Beside the back of a Siege read on the curve of all such Sieges.
POOLED_SIEGE = "too few casts of this Siege are counted: the curve of all such Sieges"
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
class Again:
    """How a back leaves again: a Saga's after its last of ``chapters`` (0: no Saga);
    whether the front ``dies`` to turn (else it is exiled, or was a spell), or was in
    the graveyard before (``buried``: it turns no front that stands), whether it
    ``returns`` as the back leaves, and the ``mana`` that asks; whether a ``creature``
    stands behind (it leaves as your creatures do, where no ``gone`` was counted)."""

    chapters: int = 0
    creature: bool = False
    dies: bool = False
    buried: bool = False
    returns: bool = False
    mana: int = 0


@dataclass(frozen=True)
class Turning:
    """What turns a card to its back face: the ``kind``, the ``mana`` its cost asks with
    each Phyrexian symbol paid in ``life`` (the count of symbols), whether that cost
    ``taps`` the card, and whether its controller chooses to turn it. ``cell``: the
    oracle id of a card read on its own counted cell; ``again``: how the back of such a
    card leaves again; ``card``: the oracle id of a card whose own share of its kind's
    turning is counted (a craft's: its own returns, ``material`` in the count);
    ``uses``: how often a copy paid for it by own turn, from the first
    (:func:`times_paid`), for a card that ``stays`` as that kind."""

    kind: str
    mana: int = 0
    taps: bool = False
    life: int = 0
    chosen: bool = False
    material: Material | None = None
    nth: nth_event.Nth | None = None
    comes: walker_turns.Comes | None = None
    cell: str = ""
    again: Again | None = None
    card: str = ""
    uses: own_counts.Curve = ()
    stays: Stays = ""

    @property
    def crafted(self) -> bool:
        """A craft whose comings are counted on the card itself (``returns.json``)."""
        return self.kind == CRAFT and bool(self.card)

    @property
    def row(self) -> str:
        """The quick pass's row of this turning."""
        return CRAFTED_ROW if self.crafted else ROWS[self.kind]

    @property
    def word(self) -> str:
        """What its lines say beside their figures, "" for nothing."""
        pooled = self.kind in (SIEGE_STAYS, SIEGE_ONCE) and not self.card
        return POOLED_SIEGE if pooled else ""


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


def comes_in_transformed(node: object) -> bool:
    """Whether an instruction puts its card onto the battlefield with its other face up
    ("return it to the battlefield transformed")."""
    return getattr(node, "enter_transformed", None) is True


def turns_over(unit: AbilityUnit) -> bool:
    """Whether an ability turns its own card over: transforms it, or returns it to the
    battlefield transformed."""
    return any(
        (
            tag_of(c.node) == "Transform"
            and tag_of(getattr(c.node, "target", None)) in _ITSELF
        )
        or comes_in_transformed(c.node)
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
    """The mana, {T} and Phyrexian symbols an ability's cost holds, or what you may pay
    as it resolves (kind unset), a cut of it for each thing you have read at ONE
    (LOW)."""
    leaves = _cost_leaves(unit)
    for step in unit.effects:
        if tag_of(step.node) == "PayCost":
            leaves += iter_cost_leaves(getattr(step.node, "cost", None))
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
        if turns_over(unit)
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
        if turns_over(unit)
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
            if turns_over(unit) and not _from_the_graveyard(unit) and _asks(unit).mana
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
    back's lines count from the turn it is crafted (``faces.reads``) as a creature's do,
    by its craft's own counted uses where they are logged (Clay-Fired Bricks: .54 a
    copy, where seven mana and an artifact on time are .10); a creature in front and an
    unread back keep their own answers."""
    front, behind = _front_tree(card), _back_tree(card)
    if front is None or behind is None or "Craft" not in front.card_keywords:
        return None
    creature = behind.is_type("Creature") or front.is_type("Creature")
    if creature or back_body(card).crew is not None:
        return None
    how = _craft_of(card, front)
    if how is None:
        return None
    crafts = next(n for n, unit in enumerate(front.units) if turns_over(unit))
    # a craft's own count holds the chance of its material (G758), whatever its mark
    counted = own_counts.use(card, f"{front.name}|{crafts}")
    uses = () if counted is None else counted.uses
    return replace(_by_its_own(how, card), uses=uses, stays=stays_as(card))


@card_read("back_face_way")
def way(card: dict) -> Turning | None:
    """What turns ``card`` to a creature on its back, whether or not a body is read,
    by the card's own counted share where the games hold it (:func:`_share`): ``None``
    where the back is no creature (the games count none), or the way is not read
    (:func:`unread_back`; an instant or sorcery in front). A craft is read, on the
    counted chance of its material (:func:`material_chance`)."""
    how, front = _way(card), _front_tree(card)
    if how is None or front is None:
        return None
    turns = [n for n, unit in enumerate(front.units) if turns_over(unit)]
    how = _by_its_own(how, card)
    return replace(how, uses=times_paid(card, front, turns), stays=stays_as(card))


def times_paid(card: dict, tree: ConceptTree, units: Sequence[int]) -> own_counts.Curve:
    """How often an average copy of ``card`` paid for the ability at ``units`` of
    ``tree``, by own turn from the first, by its line's own count, which only a board
    that reads those (``Board.own_counts``) may read: nothing where it has none, asks
    what else there is, or is not paid for. So is a trigger on its own attack that turns
    it over where its controller likes ("Whenever Vincent Valentine attacks, you may
    transform it"): every use counted is a turning. Where the ability's own count only
    bounds it, the back's trigger on that very turning says how often it was
    (:func:`_turnings_seen`)."""
    if len(units) != 1:
        return ()
    unit = tree.units[units[0]]
    if unit.kind != "Activated" and not (
        unit.trigger_event == "attacks" and _chosen(unit)
    ):
        return ()
    counted = own_counts.use(card, f"{tree.name}|{units[0]}")
    if counted is None or not counted.holds:
        return _turnings_seen(card)
    return tuple(count * counted.taken for count in counted.uses)


def _turnings_seen(card: dict) -> own_counts.Curve:
    """By own turn from the first, how often an average copy of ``card`` was logged
    turning over, by the trigger on its back that waits for just that ("When this
    creature transforms into Demon-Possessed Witch"): the destroyed creature and the
    turned body are one event at one count (G793). ``()`` where it has none that
    holds."""
    back = _back_tree(card)
    if back is None:
        return ()
    for index, unit in enumerate(back.units):
        itself = tag_of(getattr(unit.node, "valid_source", None)) == "SelfRef"
        if unit.trigger_event != "transformed" or not itself:
            continue
        seen = own_counts.use(card, f"{back.name}|{index}")
        if seen is not None and seen.holds:
            return seen.uses
    return ()


def is_turned_at_its_count(card: dict, unit: str) -> bool:
    """Whether the ability ``unit`` turns the card over and its own count says how
    often."""
    face, _bar, index = unit.rpartition("|")
    front = _front_tree(card)
    if front is None or front.name != face or not index.isdigit():
        return False
    turns = turns_over(front.units[int(index)])
    return turns and bool(times_paid(card, front, [int(index)]))


def paid_said(card: dict, how: Turning | None, board: Board) -> tuple[str, ...]:
    """What a readout says of the counted payments for ``how``, ``()`` for none read."""
    if how is None or how.kind == AGAIN or not _is_counted(how, board):
        return ()
    return (own_counts.said_paid(card, how.uses),)


def payments(how: Turning, board: Board) -> float | None:
    """The counted payments for ``how`` over a game, each at the price of a mana that
    had a use on its turn, ``None`` where ``board`` reads none: every payment, whatever
    became of the copy on that turn."""
    if not _is_counted(how, board):
        return None
    return sum(n * tapped_price_on(t, "use") for t, n in enumerate(how.uses, 1))


def _is_counted(how: Turning, board: Board) -> bool:
    """Whether ``board`` reads how often the card itself paid for its turning."""
    return board.own_counts and any(how.uses)


@cache
def _by_its_uses(
    how: Turning, board: Board, mana_value: float
) -> Mapping[int, tuple[float, ...]]:
    """By the own turn a copy is cast on, the share of such copies that have paid, by
    the end of each own turn from it on: the counted uses of a turn are of the copies
    out on it that have not paid before, each of them as likely (stated), and once a
    copy (LOW on a late turn that counts more of them than our stay leaves out)."""
    paid: dict[int, float] = {}
    out: dict[int, list[float]] = {}
    here = {
        cast: dict(profile)
        for cast, profile in arrival_profiles(mana_value, board, how.stays)
    }
    for turn in range(len(board.reaches)):
        there = {cast: row[turn] for cast, row in here.items() if turn in row}
        free = sum(weight * (1 - paid.get(cast, 0.0)) for cast, weight in there.items())
        used = how.uses[turn - 1] if 0 < turn <= len(how.uses) else 0.0
        pays = min(1.0, used / free) if free else 0.0
        for cast in there:
            before = paid.get(cast, 0.0)
            paid[cast] = before + pays * (1 - before)
            out.setdefault(cast, []).append(paid[cast])
    return {cast: tuple(shares) for cast, shares in out.items()}


def _by_its_own(how: Turning, card: dict) -> Turning:
    """``how`` read by the count of ``card`` itself where its kind holds one (G758): a
    craft's own returns hold the chance of its material, so nothing asks it again."""
    own = split_id(str(card.get("oracle_id") or ""))[0]
    if own not in _by_card(how.kind):
        return how
    return replace(how, card=own, material=None if how.kind == CRAFT else how.material)


def _way(card: dict) -> Turning | None:
    """:func:`way`, by its kind alone."""
    front, behind = _front_tree(card), _back_tree(card)
    if front is None or behind is None:
        return None
    if not behind.is_type("Creature") and back_body(card).crew is None:
        return None
    if (own := counted(card)) is not None:
        return own
    if unread_back(card):
        return None
    if front.is_type("Land"):
        return _given(front)
    turns = [
        unit
        for unit in front.units
        if turns_over(unit) and not _from_the_graveyard(unit)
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


def _cell(oracle_id: str) -> Mapping[str, Any] | None:
    """The own counted cell of the card with that oracle id."""
    return back_faces_input()["cards"].get(oracle_id)


def counted(card: dict) -> Turning | None:
    """The turning of a card counted on its own cell (:data:`STAYS`, :data:`AGAIN`),
    with the mana its front asks for it: for that one card alone. A card whose own words
    say on which turn it turns needs no count (``nth_event.at_your_end_steps``).
    ``None`` for any other."""
    own = split_id(str(card.get("oracle_id") or ""))[0]
    front, behind, cell = _front_tree(card), _back_tree(card), _cell(own)
    if front is None or behind is None:
        return None
    turns = [unit for unit in front.units if turns_over(unit)]
    if cell is None:
        ends = (nth_event.at_your_end_steps(front, unit) for unit in turns)
        nth = next(filter(None, ends), None)
        return None if nth is None else Turning(NTH, nth=nth)
    asks = (one for one in map(_asks, turns) if one.mana or one.life)
    how = replace(next(asks, Turning(STAYS)), kind=STAYS, cell=own)
    if "share" in cell:
        return how
    back_again = [unit for unit in behind.units if _shows_its_front(unit)]
    return replace(
        how,
        kind=AGAIN,
        again=Again(
            chapters=final_chapter(behind),
            creature=behind.is_type("Creature"),
            dies=any(_as_it_dies(unit) for unit in turns),
            buried=any(_from_the_graveyard(unit) for unit in turns),
            returns=bool(back_again),
            mana=max((_asks(unit).mana for unit in back_again), default=0),
        ),
    )


def _shows_its_front(unit: AbilityUnit) -> bool:
    """Whether a back's ability puts its front up again: it transforms, or it is exiled
    and returned with nothing said of its face (its front, CR 712.11)."""
    return any(
        tag_of(getattr(c.node, "target", None)) in _ITSELF
        and (
            tag_of(c.node) == "Transform"
            or (
                tag_of(c.node) == "ChangeZone"
                and getattr(c.node, "destination", None) == "Battlefield"
                and getattr(c.node, "enter_transformed", None) is not True
            )
        )
        for c in unit.effects
    )


def _as_it_dies(unit: AbilityUnit) -> bool:
    return (
        unit.trigger_event == "dies"
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
    )


def chapters_reached(how: Turning) -> tuple[float, ...]:
    """Of the comings of a Saga behind counted on its own card, the share that gets to
    each chapter; empty for any other back."""
    cell = _cell(how.cell)
    return tuple(cell.get("chapters", ())) if cell is not None else ()


def back_stays(
    how: Turning, board: Board, turn: int, later: int, *, body: bool = False
) -> float:
    """The share of the backs that leave again (:data:`AGAIN`) and came on own turn
    ``turn`` still there ``later`` own turns after, of the games that reach that turn:
    a Saga as often as its comings were counted to get to that turn's chapter (a game
    in which it came ends sooner than the board's: G760), to its last, on which its
    ``body`` is gone (CR 715.4); else less those counted ``gone`` each turn, a creature
    with no such count by the board's own stay."""
    again, cell = how.again, _cell(how.cell)
    if again is None or cell is None:
        return 0.0
    if again.chapters:
        if later >= again.chapters - body:
            return 0.0
        still = board.reaches[turn + later]
        reached = float(cell["chapters"][later]) * board.reaches[turn]
        return min(1.0, reached / still) if still else 0.0
    gone = float(cell["gone"])
    if again.creature and not gone:
        return _own_stay(board, "creature", later, turn)
    return (1 - gone) ** later


@dataclass(frozen=True)
class Stands:
    """A copy cast on one own turn whose back leaves again, by own turns after, of the
    games that reach the turn: its ``front`` up at the end, the backs that ``come`` on
    the turn, the fronts that ``return`` on it."""

    front: tuple[float, ...]
    come: tuple[float, ...]
    back: tuple[float, ...]


@cache
def stands(how: Turning, board: Board, cast: int, value: float, stays: Stays) -> Stands:
    """The faces of a copy cast on own turn ``cast``, by the first comings counted on
    the card itself (``came``). A front that is exiled to turn is off from then on; one
    that dies to turn leaves as a creature of its mana value does, and at least as many
    of them as come turned over on the turn: one copy stands on one face; one that comes
    back out of the graveyard had left before. A front that comes back (the card's own
    words) stays as such a creature does, and a god that dies again is a land again, at
    the share of your creatures' departures that are deaths."""
    cell, again = _cell(how.cell), how.again
    if cell is None or again is None:
        return Stands((), (), ())
    came, leaves = cell["came"], board.your_creatures_leaving
    front, come, back = [], [], []
    first, returned, up, before = 1.0, 0.0, 0.0, 1.0
    for later in range(len(board.reaches) - cast):
        own = _own_stay(board, stays, later, cast, value)
        kept, before = (own / before if before else 0.0), own
        gone = up * float(cell["gone"])
        if again.chapters:
            came_then, last = later - again.chapters + 1, again.chapters - 1
            # the Sagas whose last chapter this turn is, as many as get to it
            gone = (
                come[came_then] * back_stays(how, board, cast + came_then, last)
                if came_then >= 0
                else 0.0
            )
        new = float(came[later]) if later < len(came) else 0.0
        if again.dies:
            first = max(0.0, min(first * kept, first - new))
            turn = cast + later
            some = leaves("leaves", turn)
            deaths = min(1.0, leaves("dies", turn) / some) if some else 0.0
            new += returned * (1 - kept) * deaths
        else:
            first = max(0.0, first * kept - (0.0 if again.buried else new))
        comes_back = gone if again.returns else 0.0
        returned = returned * kept + comes_back
        up += new - gone
        front.append(first + returned)
        come.append(new)
        back.append(comes_back)
    return Stands(tuple(front), tuple(come), tuple(back))


def counted_thing(card: dict) -> Turning | None:
    """:func:`counted` for a back that is NO creature: its lines are read on its counted
    turns (``faces.reads``), and it has no body."""
    return None if way(card) is not None else counted(card)


def siege_back(card: dict) -> Turning | None:
    """The turning of a Siege whose back is no creature: defeated, exiled and cast
    transformed (CR 310.12b), by the counted share of ALL its casts whose back stands,
    or, for a back that does its part once, whose back has been cast by then: the
    Siege's own casts where they are enough, else every such Siege's. ``None`` for any
    other card, and for a planeswalker behind (its loyalty uses are its own)."""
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
    return _by_its_own(Turning(SIEGE_ONCE if once else SIEGE_STAYS), card)


def died_back(card: dict) -> Turning | None:
    """The turning of a creature that returns transformed as it dies to a back that is
    no creature (an Equipment, a Curse): on the turns the front dies, whatever kills it
    (:data:`ROWS`' :data:`DIED`). ``None`` for any other card, for a creature behind
    (its body is :func:`way`'s), a planeswalker (its loyalty uses are its own) and a
    land (it would read as your land drop, and it is one more)."""
    front, behind = _front_tree(card), _back_tree(card)
    if front is None or behind is None or not front.is_type("Creature"):
        return None
    if any(behind.is_type(kind) for kind in ("Creature", "Planeswalker", "Land")):
        return None
    itself = any(
        unit.trigger_event == "dies"
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
        and turns_over(unit)
        and not _under_a_condition(unit)
        for unit in front.units
    )
    return Turning(DIED) if itself else None


@card_read("walker_behind")
def walker(card: dict) -> Turning | None:
    """What turns ``card`` to the planeswalker on its back: the wait its front prints
    (``walker_turns``), or a Siege's defeat, by the counted share of all its casts whose
    back has been cast by then. It arrives anew and stays as a planeswalker does.
    ``None`` for any other back, a planeswalker in front, and a wait not read."""
    front, behind = _front_tree(card), _back_tree(card)
    if front is None or behind is None or not behind.is_type("Planeswalker"):
        return None
    if front.is_type("Planeswalker"):
        return None
    if "Siege" in front.card_subtypes:
        return _by_its_own(Turning(SIEGE_ONCE), card)
    waits = (walker_turns.comes(front, u) for u in front.units if turns_over(u))
    how = next(filter(None, waits), None)
    return None if how is None else Turning(WALKER, comes=how)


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
        if turns_over(unit)
        for c in unit.effects
    )


def of_every_cast(how: Turning) -> bool:
    """Whether the kind's share is of all casts, the back's own stay inside it (not
    inside a :attr:`Turning.crafted` one's: it counts the comings, :func:`stays_behind`
    says how long they stay)."""
    if how.kind == AGAIN or how.crafted:
        return True
    if how.kind in (NTH, WALKER, STAYS):
        return False
    kind = _CURVES.get(how.kind, how.kind)
    return back_faces_input()["kinds"][kind]["of"] == "every cast"


def stays_behind(how: Turning, card: dict) -> Stays:
    """What the back stays as, where the turning counts its comings alone: a crafted
    card is a new object (CR 400.7), here from its first turn on. "" for any other."""
    behind = _back_tree(card)
    if not how.crafted or behind is None:
        return ""
    return "creature" if behind.is_type("Creature") else "other"


def back(card: dict) -> CreatureBody | None:
    """The body on the back face, where this module reads it."""
    card = whole(card)
    return back_body(card) if turning(card) is not None else None


def _at(curve: Sequence[float], turns: int) -> float:
    """``curve`` at ``turns`` own turns, the last cell for every later one."""
    return float(curve[min(turns, len(curve) - 1)])


def _by_card(kind: str) -> Mapping[str, Any]:
    """The shares of a kind counted a card at a time, by oracle id."""
    if kind == CRAFT:
        return returns_input()["kinds"][CRAFT]["by_card"]
    row = back_faces_input()["kinds"].get(_CURVES.get(kind, kind), {})
    return row.get("by_card", {})


def _share(how: Turning, turns: int) -> float:
    """The counted share at ``turns`` own turns: the card's own (``Turning.card``)
    before its kind's, pooled over all the cards of it (G698, G758)."""
    if own := _by_card(how.kind).get(how.card):
        return _at(own["share"], turns)
    kind = _CURVES.get(how.kind, how.kind)
    return _at(back_faces_input()["kinds"][kind]["share"], turns)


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


def _crafted_by(how: Turning, board: Board, cast: int, turn: int) -> float:
    """Of ALL the copies cast on own turn ``cast``, the share crafted by the end of own
    turn ``turn``, by the card's own count (``returns.json``, ``craft``): its counted
    first returns over the chances your mana gives it from the turn after the cast on,
    each come the counted ``wait`` later; its materials and its artifact's own stay are
    in the count."""
    row = returns_input()["kinds"][CRAFT]
    turns = range(cast + 1, turn - int(row["wait"]) + 1)
    lands = (board.on_turn(board.your_mana, at) for at in turns)
    fits = max((bp.share_at_least(mana, how.mana) for mana in lands), default=0.0)
    return float(row["by_card"][how.card]["share"]) * fits


def turned(
    how: Turning, board: Board, cast: int, turn: int, mana_value: float
) -> float:
    """The share of the copies cast on own turn ``cast`` and still out at the end of own
    turn ``turn`` that stand turned over (of all of them, :func:`of_every_cast`; a craft
    counted on its own card: come by then, :func:`_crafted_by`). Paid for: by own turns
    since the mana you have first fits the cost (``Board.your_mana``, split between the
    two whole amounts around its mean), less the card's own on the turn it is cast; a
    cost with {T} waits a turn (CR 302.6). By the card's own uses where no share of it
    is counted (:func:`_by_its_uses`)."""
    if how.nth is not None:
        row = back_faces_input()["kinds"][NTH]
        if (how.nth.least, how.nth.event) == (row["least"], row["event"]):
            return _share(how, turn - cast)
        return how.nth.by(board, cast, turn)
    if how.comes is not None:
        return how.comes.by(board, cast, turn)
    if how.kind == AGAIN:
        # below 0 where fronts that came back stand beside those that never turned
        own = _own_stay(board, "creature", turn - cast, cast, mana_value)
        up = stands(how, board, cast, mana_value, "creature").front[turn - cast]
        return 1 - up / own if own else 0.0
    if (cell := _cell(how.cell)) is not None:
        return _at(cell["share"], turn - cast)
    if how.crafted:
        return _crafted_by(how, board, cast, turn)
    paid = _CURVES.get(how.kind, how.kind) == PAID
    if (paid or how.kind == OWN) and _is_counted(how, board) and not how.card:
        shares = _by_its_uses(how, board, mana_value).get(cast)
        return _at(shares, turn - cast) if shares else 0.0
    if not paid:
        return _share(how, turn - cast)
    return since_paid(
        how.mana,
        lambda turns: _share(how, turns),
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
    """What the back's rents bring over the front's while it stands turned over: less
    than nothing where no creature stands there (:func:`walker`,
    :func:`counted_thing`). One that comes back out of the graveyard takes no turn of
    the front's: the back's rents alone, from its comings."""
    front, behind = card_body(card), back_body(card)
    if how.again is not None and how.again.buried:
        return _behind_again(card, how, behind, board)
    stands_there = behind.creature or behind.crew is not None
    total = 0.0
    for cast, profile in bp.profiles(card, board):
        for turn, weight in profile:
            stands = _points(behind, board, turn) if stands_there else 0.0
            gain = stands - _points(front, board, turn)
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


def said_over(
    body: CreatureBody,
    bare: CreatureBody,
    profile: Sequence[tuple[int, float]],
    board: Board,
) -> dict[int, float]:
    """By own turn of ``profile`` (the turns a copy is out, with their weights): what
    ``body`` is worth from that turn to the end over what the same body without its
    words (``bare``) is. Over all the turns left, never one: a single turn's rent may
    stand near 0 (own turn 1), and a share of it says nothing."""
    out, whole, plain = {}, 0.0, 0.0
    for turn, weight in reversed(profile):
        whole += weight * _points(body, board, turn)
        plain += weight * _points(bare, board, turn)
        out[turn] = whole / plain if plain else 1
    return out


def from_then_on(card: dict, how: Turning, body: CreatureBody, board: Board) -> float:
    """A land's body from the turn its price is paid: each new share of the copies that
    have paid is one more creature from that turn on, with a creature's stay and not a
    land's (it may die from then on), its keywords' rents in the same share."""
    plain = replace(body, keywords=frozenset(), flying=False, reach=False)
    usual, total = bp.usual(body), 0.0
    flies = body.flying or body.reach  # its class's stock is its own already
    for cast_on, profile in bp.profiles(card, board):
        words, before = said_over(body, plain, profile, board), 0.0
        for turn, weight in profile:
            now = turned(how, board, cast_on, turn, printed_value(card))
            new, before = max(0.0, now - before), now
            whole_stay = bp.stock_of("yours", usual, turn)
            total += weight * new * whole_stay * (1 if flies else words[turn])
    return total


def _behind(card: dict, how: Turning, board: Board) -> float:
    """The back's rents alone, for a card whose front is no creature: its casts times
    the counted share of all casts with the back out."""
    behind = back_body(card)
    if how.kind == GIVEN:
        return from_then_on(card, how, behind, board)
    if how.crafted:
        return _behind_crafted(card, how, behind, board)
    if how.kind == AGAIN:
        return _behind_again(card, how, behind, board)
    if not of_every_cast(how):
        return sum(
            weight
            * turned(how, board, cast, turn, printed_value(card))
            * _points(behind, board, turn)
            for cast, profile in bp.profiles(card, board)
            for turn, weight in profile
        )
    return sum(
        weight * _share(how, turn - cast) * _points(behind, board, turn)
        for cast, profile in _stock(card, board)
        for turn, weight in profile
    )


def _behind_again(
    card: dict, how: Turning, behind: CreatureBody, board: Board
) -> float:
    """The rents of a creature that comes back as the other face of a spell or of a card
    in the graveyard: from the turn it comes, as long as such a back stays."""
    value, stays = printed_value(card), stays_as(card)
    total = 0.0
    for cast, profile in _stock(card, board):
        come = stands(how, board, cast, value, stays).come
        for turn, weight in profile:
            up = sum(
                new * back_stays(how, board, at, turn - at, body=True)
                for at, new in enumerate(come[: turn - cast + 1], cast)
            )
            total += weight * up * _points(behind, board, turn)
    return total


def _crafted_on(card: dict, how: Turning, board: Board) -> dict[int, float]:
    """The comings of a crafted back (:attr:`Turning.crafted`) by own turn, per seen
    copy: the arrivals number's (``impact.comings``)."""
    out: dict[int, float] = {}
    cls, reaches = arrival_class(stays_as(card)), board.reaches
    for cast, share in board.arrival.turns(printed_value(card), reaches, cls):
        by = [_crafted_by(how, board, cast, turn) for turn in range(cast, len(reaches))]
        for turn, (before, now) in enumerate(pairwise((0.0, *by)), cast):
            out[turn] = out.get(turn, 0.0) + share * (now - before) * reaches[turn]
    return out


def _behind_crafted(
    card: dict, how: Turning, behind: CreatureBody, board: Board
) -> float:
    """The rents of a crafted creature from the turn it comes, as every card that comes
    back itself (``arriving_bodies.body_worth``): it stays as a creature of its mana
    value does, the front's (CR 202.3b)."""
    on, stays, value = bp.read_on(board), stays_behind(how, card), printed_value(card)
    return sum(
        weight * _points(behind, board, turn)
        for at, came in _crafted_on(card, how, board).items()
        if at < len(on.reaches) and on.reaches[at] > 0
        for turn, weight in from_turn(at, on, stays, 0, value, came / on.reaches[at])
    )


def _asked_again(card: dict, how: Turning, board: Board) -> Asked:
    """:func:`asked` for a back that leaves again: each coming's price, and the back's
    own for turning again."""
    value, stays = printed_value(card), stays_as(card)
    used = 0.0
    for cast, profile in _stock(card, board):
        faces = stands(how, board, cast, value, stays)
        for turn, weight in profile:
            mana = how.mana * faces.come[turn - cast]
            if how.again is not None:
                mana += how.again.mana * faces.back[turn - cast]
            used += weight * mana * tapped_price_on(turn, "use")
    return Asked(used, 0)


def turnings(card: dict, how: Turning, board: Board) -> tuple[tuple[int, float], ...]:
    """Each new share of the copies turned over, on its own turn, once a copy."""
    casts = (
        bp.profiles(card, board)
        if card_body(card).creature or not of_every_cast(how)
        else _stock(card, board)
    )
    value = printed_value(card)
    out: list[tuple[int, float]] = []
    for cast, profile in casts:
        before = 0.0
        for turn, weight in profile:
            now = turned(how, board, cast, turn, value)
            out.append((turn, weight * max(0.0, now - before)))
            before = now
    return tuple(out)


def asked(card: dict, board: Board) -> Asked:
    """What the turnings ask over a game: each new share turned, once."""
    card = whole(card)
    how = turning(card) or counted_thing(card)
    if how is not None and how.kind == AGAIN:
        return _asked_again(card, how, board)
    if how is not None and how.crafted:
        come = _crafted_on(card, how, board).items()
        return Asked(how.mana * sum(x * tapped_price_on(t, "use") for t, x in come), 0)
    if how is None or not (how.mana or how.life):
        return Asked(0, 0)
    symbol = back_faces_input()["rules"]["phyrexian_life"]
    if (spent := payments(how, board)) is not None:
        return Asked(how.mana * spent, how.life * symbol * sum(how.uses))
    come = turnings(card, how, board)
    used = sum(new * tapped_price_on(turn, "use") for turn, new in come)
    paid = sum(new for _turn, new in come)
    return Asked(how.mana * used, how.life * symbol * paid)


def presence(card: dict, board: Board) -> bp.Presence:
    """The body of ``card``: with a creature on its back the card's two faces as one
    permanent, or the back alone where the front is no creature; any other card's as
    ``face_down.presence`` reads it."""
    got = fd.presence(card, board)
    card = whole(card)
    how = turning(card)
    if how is None and (walks := walker(card)) and walks.comes and got.value:
        how = walks  # its front's body is gone from the turn the planeswalker comes
    if how is None and got.value:
        how = counted_thing(card)  # gone too while a back that is no creature stands
    if how is None:
        return got
    if word := unread_on(how, board):
        return replace(got, marks=(*got.marks, word))
    row = qp.row(how.row)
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
