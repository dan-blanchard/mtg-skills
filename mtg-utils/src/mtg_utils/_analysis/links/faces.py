"""Every number of a two-faced card, read a face at a time by the counted turning (the
coordinator's G522; ADR-0070's amendment "a two-faced card's lines by the counted
turning"; QUICK PASS, the rows of ``back_face.ROWS``).

A card that turns over is one permanent, one face up at a time (CR 712.2; CR 701.27c: it
becomes no new object): a line of its front holds on the turns the card is out and has
not turned, a line of its back on the turns it has. :func:`reads` gives the two faces
each as a card of its own with the board it is read on, as ``impact.cast_again`` does a
second cast, so every family reads them by its own rules and none changes: the front
arrives as the card does and stays while it has not turned (``impact.Face.turned``); the
back arrives on the turn it turns (:class:`TurnedOver`) and stays while it is up
(``impact.Face.out``). Both by ``back_face.turned``, the counted share at the end of
each own turn, so no turn is counted for both.

The conservative rule that a card which turns has no ability every turn (the owner's,
2026-11-29) is lifted on these reads alone (``deaths.turning_counted``): an upkeep cost,
"doesn't untap", levels and crew hold as before, and the tuner's own reads, which take
the card whole, see no change.

A PLANESWALKER behind comes by what its front waits for (``back_face.walker``) and stays
as one does. A card counted on its OWN CELL (``back_face.counted``) is read whatever
stands behind: a back that stays as any other, a back that leaves again by its comings
(:func:`_again_boards`), its front up again where the card says so; a land behind is one
land more, no land drop (``deaths.played_as_a_land``). Not read here, each with its word
as before: any other back that is no creature, a land in front, a card that turns only
by dying (``back_face.unread_back``); a modal double-faced card (CR 712.3: each face is
its own cast), but for one whose front turns itself over for mana ("{4}{W}{U}: Transform
King T'Challa": the back's own price), read as the front that turns, its back never cast
outright (LOW by those casts). A craft is read, on the counted chance of its material
(``back_face.material_chance``). This module holds no number but 0 and 1.

AN ADVENTURER AND AN OMEN CARD (CR 716, 721) never turn over: the card is cast as the
permanent or as the spell, two casts of two costs. Each half is read as a card of its
own on its own counted arrival (:func:`_halves`), so nothing here is a quick reading.
The halves ADD in every number: each arrival is a share of the SAME copies seen. An
Adventure exiles its card, which may be played from there (CR 716.3d); an Omen is
shuffled into the library (CR 721.3d), so few copies give both, and the two shares say
so themselves.

A PREPARATION CARD (CR 723) has no back: its inset "prepare spell" is a copy its
controller may cast while the permanent is prepared (CR 723.3a, 723.3c). Where the logs
hold how often an average copy's spell was cast (``own_counts.Own.prepared``), the
permanent and the spell are two faces and the spell stands on those casts, whatever
prepared it. Else a card that only enters prepared is read whole, the spell cast with
it, and one that a LINE prepares as two faces: the permanent as it is, and the spell on
the turns that line prepares it (:func:`_prepared`; QUICK PASS, the row
:data:`PREPARED`).

ANY OTHER SPLIT CARD is cast as one of its halves, and only that half is looked at for
what it costs (CR 709.3a, 709.3b): each is read as a card of its own cost
(:func:`_either`). Nobody counted which half is cast, so each stands at its FULL number,
as if every cast were it (the owner's decisions 122 and 125), and a number both halves
hold is the better one's, never the two added (:func:`joined`). Two halves cast at once
(fuse, CR 702.102a) are no more than that: LOW. An aftermath's second half waits in the
graveyard (CR 702.127a) and is not read here.

A ROOM (CR 709.5) is a split card whose halves share one permanent: each door is read at
its own cost, on the counted share of the casts it is the half of, and on the rest from
the turn its price is paid (:func:`_doors`)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cache
from itertools import pairwise
from typing import TYPE_CHECKING, Any, NamedTuple

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import effect_events as ee
from mtg_utils._analysis.links import (
    gates,
    having,
    how_often,
    nth_event,
    own_casts,
    own_counts,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.bodies import _event_asked
from mtg_utils._analysis.links.boost_impact import event_uses
from mtg_utils._analysis.links.boosts import BoostLink, _event_facts
from mtg_utils._analysis.links.cast_turn import _cost_value
from mtg_utils._analysis.links.creature_body import _back_tree, _front_tree
from mtg_utils._analysis.links.deaths import turning_counted
from mtg_utils._analysis.links.impact import (
    ON_CURVE,
    Again,
    Board,
    Face,
    Stays,
    _is_omen,
    _own_stay,
    _seen_casts,
    arrival_class,
    arrival_profiles,
    as_permanent,
    as_spell_half,
    is_split,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.life_impact import reading, uses
from mtg_utils._analysis.links.opened import prepares, rare_prepare
from mtg_utils._analysis.links.taps import _stated_condition
from mtg_utils._card_ir.crosswalk.cost_text import mana_value_of_cost
from mtg_utils._card_ir.crosswalk.reads import (
    effect_wrapper_field,
    says_not_prepared,
    tag_of,
)
from mtg_utils._card_ir.trees import (
    _without,
    build_trees,
    phase_records_for,
    seed_records,
    seed_trees,
    trees_for,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

Table = tuple[tuple[float, ...], ...]
FRONT, BACK = "front", "back"

#: What the parts of a face beside the front are called.
TURNED_PART = "turned over"
HALF_PART = "the spell half"
PREPARED_PART = "the prepared spell"
NTH_PART = "at its Nth counter"
DOOR_PART = "the second door"
#: The layout of a preparation card, and the quick pass's row of its spell.
PREPARE = "prepare"
PREPARED = "PS.1"
#: The quick pass's row of a Room's doors (:func:`_doors`), and the subtype.
ROOM_ROW = "R2W.doors.w4"
ROOM = "Room"
#: What the preparing line asks, by the counted cards of your graveyard.
PREPARED_ROW = "R2D.G9.c1"
#: ``boosts._event_facts``' row of a second card drawn in a turn.


@dataclass(frozen=True)
class FaceRead:
    """One face of a card: the ``card`` that face is by itself, the ``board`` its
    numbers are read on, its ``name``, whether it is the ``back``."""

    card: dict
    board: Board
    name: str
    back: bool
    #: what the back's parts are called
    part: str = TURNED_PART
    #: the place of the one line this is, where it is no face
    line: int | None = None
    #: one of the two halves of a card with an Adventure or an Omen, each at its own
    #: counted share of the same copies seen: they add
    half: bool = False
    #: one of the two ways to cast a split card, each at its full number: never added
    either: bool = False
    #: what its figures say of the count they are read on (``back_face.Turning.word``)
    word: str = ""


def joined(read: Sequence[FaceRead], got: Sequence[float]) -> float:
    """What the ``read`` faces of one card come to together, ``got`` one's each: added,
    or of a split card's two halves the better."""
    return max(got) if read[0].either else sum(got)


@dataclass(frozen=True)
class TurnedOver(Again):
    """When a card's back face comes up: each own turn, the share of seen copies cast
    before (``first_cast``, by the front's arrival class ``cls``) that turn over on it
    (``new``: by cast turn, then own turns later)."""

    cls: str = ""
    new: Table = ()

    def first(self, mana_value: float) -> int:
        return self.first_cast.first(mana_value)

    def turns(
        self, mana_value: float, reaches: tuple[float, ...], cls: str = ""
    ) -> tuple[tuple[int, float], ...]:
        del cls  # the card arrives as its front does, whatever its back is
        out: dict[int, float] = {}
        for cast, share in self.first_cast.turns(mana_value, reaches, self.cls):
            for later, new in enumerate(self.new[cast] if cast < len(self.new) else ()):
                if new and cast + later < len(reaches):
                    out[cast + later] = out.get(cast + later, 0) + share * new
        return tuple(sorted(out.items()))


#: Each card's faces as cards, by oracle id, with the trees they were cut from.
_VIEWS: dict[str, tuple[tuple[ConceptTree, ...], tuple[dict, dict]]] = {}


def _views(card: dict, *, own_value: bool = False) -> tuple[dict, dict]:
    """The front and the back of ``card``, each a card of one face: its own name, type
    line, text and trees (the turn-over counted), the card's mana value (CR 202.3b), or
    each the mana value of its own cost (``own_value``: a card cast as either half)."""
    oid = str(card.get("oracle_id") or "")
    trees = trees_for(dict(card))
    held = _VIEWS.get(oid)
    if held is None or held[0] is not trees:
        back = _back_tree(card)
        cut = {
            FRONT: tuple(turning_counted(t) for t in trees if t is not back),
            BACK: tuple(turning_counted(t, back=True) for t in trees if t is back),
        }
        out = []
        for face, side in zip(card["card_faces"], (FRONT, BACK), strict=False):
            key = f"{oid}|{side}"
            seed_trees(key, cut[side])
            # every record: a reading that asks how many faces the card prints, or
            # what its cast costs, answers as for the whole card
            seed_records(key, phase_records_for(oid))
            value = card.get("cmc")
            if own_value:
                value = mana_value_of_cost(str(face.get("mana_cost") or "")) or 0
            out.append({**face, "oracle_id": key, "cmc": value, "layout": "normal"})
        held = _VIEWS[oid] = (trees, (out[0], out[1]))
    kept = {k: v for k, v in card.items() if k not in ("card_faces", *held[1][0])}
    return {**kept, **held[1][0]}, {**kept, **held[1][1]}


def front_alone(card: dict) -> dict:
    """The front of ``card`` as a card of its own: what a second cast of a card counted
    on its own cell reads, as the cell holds every coming of its back."""
    return _views(card)[0]


@cache
def _boards(
    how: bf.Turning,
    board: Board,
    value: float,
    stays: Stays,
    *,
    of_casts: bool,
    behind: Stays = "",
) -> tuple[Board, Board]:
    """``board`` for the front's lines and for the back's (``of_casts``: the
    counted share is of every cast, the back's own stay inside it; ``behind``: what
    the back stays as, where that is another stay than the front's)."""
    turns = range(len(board.reaches))
    turned: list[tuple[float, ...]] = []
    new: list[tuple[float, ...]] = []
    out: dict[int, dict[int, float]] = {}
    arrived: dict[int, float] = {}
    shares = dict(board.arrival.turns(value, board.reaches, arrival_class(stays)))
    for cast in turns:
        own = [_own_stay(board, stays, t - cast, cast, value) for t in turns[cast:]]
        up = [bf.turned(how, board, cast, t, value) for t in turns[cast:]]
        if of_casts:
            turned.append(
                tuple(min(1, u / s) if s else 1 for u, s in zip(up, own, strict=True))
            )
            own = [1.0] * len(own)
        else:
            turned.append(tuple(up))
        come = tuple(
            s * max(0, u - before)
            for s, u, before in zip(own, up, [0, *up], strict=False)
        )
        new.append(come)
        for at, share in enumerate(come):
            weight = shares.get(cast, 0) * share
            if not weight:
                continue
            arrived[cast + at] = arrived.get(cast + at, 0) + weight
            still = weight
            row = out.setdefault(cast + at, {})
            for t in range(at, len(up)):
                if behind:
                    still = weight * _own_stay(board, behind, t - at, cast + at, value)
                elif t > at:
                    still *= own[t] / own[t - 1] if own[t - 1] else 0
                    still *= min(1, up[t] / up[t - 1]) if up[t - 1] else 0
                row[t - at] = row.get(t - at, 0) + still
    stay = tuple(
        tuple(share / arrived[u] for _k, share in sorted(out[u].items()))
        if u in out
        else ()
        for u in turns
    )
    turning = TurnedOver(
        name=f"turned over: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        cls=arrival_class(stays),
        new=tuple(new),
    )
    counted = how.cell or how.crafted
    comes = tuple(new) if counted else ()
    row = how.row if counted else ""
    return (
        replace(board, face=Face(turned=tuple(turned), comes=comes, row=row)),
        replace(board, arrival=turning, face=Face(out=stay)),
    )


@dataclass(frozen=True)
class Prepared(Again):
    """When the copy of a card's prepare spell is cast (CR 723.3c): the casts by turn,
    counted before (``cast``), as shares of the games that reach the turn; past one
    where a line prepares the card again."""

    cast: tuple[tuple[int, float], ...] = ()

    def first(self, mana_value: float) -> int:
        return self.cast[0][0] if self.cast else self.first_cast.first(mana_value)

    def turns(
        self, mana_value: float, reaches: tuple[float, ...], cls: str = ""
    ) -> tuple[tuple[int, float], ...]:
        del (
            mana_value,
            reaches,
            cls,
        )  # counted already, by the permanent it is cast from
        return self.cast


def copy_mana(card: dict, face: str, board: Board) -> float:
    """The mana the copy of ``card``'s prepare spell is cast for (CR 723.3c), where
    ``face`` is that spell: it buys the copy alone, as an activation's mana does, and
    is no part of the card's own cost. 0 for any other face."""
    if card.get("layout") == PREPARE:
        spell = card["card_faces"][1]
    elif type(board.arrival) is Prepared:
        spell = card  # one face read apart (:func:`_views`)
    else:
        return 0.0
    return (
        _cost_value(str(spell.get("mana_cost") or "")) if spell["name"] == face else 0
    )


def _counted_event(tree: ConceptTree, unit: AbilityUnit) -> BoostLink | None:
    """The trigger of ``unit`` on an event ``event_rates.json`` counts, as the boost
    family reads it (``boosts._event_facts``: its row), ``None`` for any other line."""
    if unit.origin != "trigger":
        return None
    facts = _event_facts(tree, unit)
    if not how_often.row_holds(facts["event_row"]):
        return None
    return BoostLink(card=tree.name, rule="", verb="", **facts)


def _at_each_event(
    link: BoostLink, value: float, board: Board, stays: Stays
) -> tuple[tuple[int, float], ...]:
    """The counted events of ``link`` over the turns the card is out, as
    ``(turn, events)`` per seen copy: on the turn it arrives the opponent's turn
    alone (``boost_impact``'s rule)."""
    out: dict[int, float] = {}
    for arrived, weights in arrival_profiles(value, board, stays):
        for turn, weight in weights:
            own, after = event_uses(link, board, turn, stacks=True)
            out[turn] = out.get(turn, 0) + weight * (
                after + (own if turn > arrived else 0)
            )
    return tuple(sorted(out.items()))


def _given_up(unit: AbilityUnit) -> int:
    """How many cards of your graveyard the line exiles before it prepares the card
    ("you may exile eight cards from your graveyard. If you do, ..."), 0 for none."""
    for earlier in unit.effects:
        node = earlier.node
        if tag_of(node) == "BecomePrepared":
            break
        zones = (getattr(node, "origin", None), getattr(node, "destination", None))
        if tag_of(node) == "ChangeZone" and zones == ("Graveyard", "Exile"):
            most = effect_wrapper_field(unit.node, node, "multi_target")
            return int(getattr(most, "min", None) or 0)
    return 0


def _counted_share(unit: AbilityUnit, node: object) -> Callable[[int], float] | None:
    """How often what the line asks before it prepares the card is there, by own turn:
    three creature cards in your graveyard, or the eight cards of it the line gives
    up; ``None`` where no file counts it (row R2D.G9.c1)."""
    if cards := _given_up(unit):
        asked = (f"{having.GRAVEYARD}yours:all", cards, False)
    else:
        asked = _event_asked(effect_wrapper_field(unit.node, node, "condition"))
    if asked is None:
        return None
    key, least, _others = asked
    if key == having.BURIED:
        return lambda turn: sum(n for k, n in having.buried(turn) if k >= least)
    if key.startswith(having.GRAVEYARD):
        if having.buried_at_least(key, least, 1) is None:
            return None
        return lambda turn: having.buried_at_least(key, least, turn) or 0.0
    return None


def _as_often(
    used: tuple[tuple[int, float], ...],
    there: Callable[[int], float],
    *,
    stock: bool,
) -> tuple[tuple[int, float], ...]:
    """``used`` at the counted share of its turns; a line that gives the cards up
    (``stock``) finds them again no more often than they come to be there."""
    held, out, done = qp.factor(qp.row(PREPARED_ROW)), [], 0.0
    for turn, count in used:
        made = count * there(turn) * held
        made = min(made, max(0.0, there(turn) - done)) if stock else made
        done += made
        out.append((turn, made))
    return tuple(out)


def _prepared(card: dict, board: Board) -> tuple[FaceRead, ...]:
    """A preparation card: the permanent, and its spell on the casts the logs count
    (``own_counts.Own.prepared``: they hold what prepared it, the mana and the wish).
    Where nobody counted them, one a line of its own prepares, on the turns the line
    does, once your lands pay for both; empty for one that only enters prepared. A line
    under a condition prepares it once at most, at the board's one condition value (one
    a file counts by turn, :func:`_counted_share`: as often as it holds), but the card
    not being prepared is no condition (``reads.says_not_prepared``); an event a file
    counts goes off at its counted rate; a line past the second of a turn leaves the
    spell out. What waits for the lands is one spell: no more casts on that turn than
    copies cast (CR 723.3a). The cast with its own arrival is kept as it was."""
    tree, spell = _front_tree(whole(card)), card["card_faces"][1]
    if tree is None or _back_tree(card) is None:
        return ()
    front, back = _views(card)
    counted = own_counts.of(card) if board.own_counts else None
    if counted is not None and counted.prepared:
        logged = {t: n for t, n in enumerate(counted.prepared, start=1) if n}
        return _beside(front, back, board, logged)
    lines = [
        (i, node, unit.origin == "replacement")
        for i, unit in enumerate(tree.units)
        if (node := prepares(unit)) is not None
    ]
    if all(entering for _i, _node, entering in lines):
        return ()
    value, stays = printed_value(card), stays_as(card)
    arrives = board.arrival.turns(value, board.reaches, arrival_class(stays))
    # an arrival's share is of the games that reach its turn (``impact.Again``); the
    # uses of a line are of every seen copy
    seen = sum(share * board.reaches[turn] for turn, share in arrives)
    both = board.arrival.first(value + _cost_value(str(spell.get("mana_cost") or "")))
    if rare_prepare(card):
        return (FaceRead(front, board, str(front["name"]), back=False),)
    casts: dict[int, float] = {}
    #: per seen copy, what the line's uses leave on the first turn the lands pay
    waiting = 0.0
    for index, node, entering in lines:
        if entering:
            for turn, share in arrives:
                casts[turn] = casts.get(turn, 0) + share
            continue
        unit = tree.units[index]
        plain: Any = ee.plain_use(tree, index)
        designation = says_not_prepared(getattr(unit.node, "condition", None))
        gated = not designation and _stated_condition(tree, node)
        if gated or designation:
            # the condition is applied here, once
            plain = replace(
                plain,
                unpriced=tuple(w for w in plain.unpriced if w != "a condition"),
            )
        event = _counted_event(tree, unit)
        used = (
            uses(reading(plain, card, board), value, board, stays)
            if event is None
            else _at_each_event(event, value, board, stays)
        )
        there = _counted_share(unit, node)
        if there is not None:
            used = _as_often(used, there, stock=_given_up(unit) > 0)
        held = 1.0
        if gated and there is None:
            total = sum(count for _turn, count in used)
            held = board.conditional * (min(1, seen / total) if total else 0)
        for turn, count in used:
            at = max(turn, both)
            if at < len(board.reaches) and board.reaches[turn]:
                share = count * held / board.reaches[turn]
                if at == both:
                    waiting += share * board.reaches[at]
                else:
                    casts[at] = casts.get(at, 0) + share
    if waiting:
        casts[both] = casts.get(both, 0) + min(waiting, seen) / board.reaches[both]
    held = qp.factor(qp.row(PREPARED))
    return _beside(
        front, back, board, {t: n * held * board.reaches[t] for t, n in casts.items()}
    )


def _beside(
    front: dict, back: dict, board: Board, casts: Mapping[int, float]
) -> tuple[FaceRead, ...]:
    """The permanent on ``board`` and its prepare spell on its own ``casts``, by own
    turn, a seen copy."""
    arrival = Prepared(
        name=f"prepared: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        cost=printed_value(front),
        cast=tuple((t, n / board.reaches[t]) for t, n in sorted(casts.items()) if n),
    )
    return (
        FaceRead(front, board, str(front["name"]), back=False),
        FaceRead(
            {**back, "keywords": []},
            replace(board, arrival=arrival),
            str(back["name"]),
            back=True,
            part=PREPARED_PART,
        ),
    )


#: Each card's two parts at an Nth counter, by oracle id, with the trees they were cut
#: from.
_NTHS: dict[str, tuple[tuple[ConceptTree, ...], tuple[dict, dict]]] = {}


def _nth_views(card: dict, ti: int, index: int) -> tuple[dict, dict]:
    """``card`` without the line at the place ``index`` of its tree ``ti``, and the line
    alone, each a card: the line as a trigger on its card entering, for the turn the Nth
    counter comes is the turn it arrives (:func:`_nth`)."""
    oid = str(card.get("oracle_id") or "")
    trees = trees_for(dict(card))
    held = _NTHS.get(oid)
    if held is None or held[0] is not trees:
        line = trees[ti].units[index]
        records = [dict(rec) for rec in phase_records_for(oid)]
        for rec in records:
            if rec.get("name") == trees[ti].name:
                enters = dict(rec["triggers"][line.index])
                enters.pop("counter_filter", None)
                enters.update(mode="ChangesZone", destination="Battlefield")
                rec["triggers"] = [
                    enters if n == line.index else t
                    for n, t in enumerate(rec["triggers"])
                ]
        places = [(i, n) for i, t in enumerate(trees) for n, _u in enumerate(t.units)]
        taken = ",".join(f"{i}.{n}" for i, n in places if (i, n) != (ti, index))
        alone = build_trees(oid, records)
        cut = {
            FRONT: _without(trees, f"{ti}.{index}"),
            BACK: _without(alone, taken) if taken else alone,
        }
        out = []
        for side in (FRONT, BACK):
            key = f"{oid}|nth {side}"
            seed_trees(key, cut[side])
            seed_records(
                key, tuple(records) if side == BACK else phase_records_for(oid)
            )
            out.append({**card, "oracle_id": key})
        held = _NTHS[oid] = (trees, (out[0], out[1]))
    return {**card, **held[1][0]}, {**card, **held[1][1]}


def _dearer(card: dict, board: Board) -> tuple[FaceRead, ...]:
    """A permanent that enters prepared with a spell that asks MORE mana than it does
    (CR 723.3c), each face on its own casts: the spell on the first turn from the
    permanent's own arrival on that the lands pay for it, while the permanent is still
    there. Empty for a spell that costs no more, which is cast with its permanent."""
    spell = card["card_faces"][1]
    cost, value = _cost_value(str(spell.get("mana_cost") or "")), printed_value(card)
    if cost <= value or _back_tree(card) is None:
        return ()
    front, back = _views(card)
    casts: dict[int, float] = {}
    stays = stays_as(card)
    alone, both = (board.arrival.first(v) for v in (cost, value + cost))
    shares = board.arrival.turns(value, board.reaches, arrival_class(stays))
    for turn, share in shares:
        at = turn if turn >= both else max(turn + 1, alone)
        if at < len(board.reaches):
            still = _own_stay(board, stays, at - turn, turn, value)
            casts[at] = casts.get(at, 0) + share * still
    arrival = Prepared(
        name=f"beside: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        cost=value,
        cast=tuple(sorted(casts.items())),
    )
    return (
        FaceRead(front, board, str(front["name"]), back=False),
        FaceRead(
            {**back, "keywords": []},
            replace(board, arrival=arrival),
            str(back["name"]),
            back=True,
            part=PREPARED_PART,
        ),
    )


def _nth(card: dict, board: Board) -> tuple[FaceRead, ...]:
    """A card with a line that waits for the Nth counter on it, as two: what it does
    besides, while the line has not sacrificed it, and the line, once, on the turns the
    counter comes (``nth_event``; QUICK PASS); empty for any other card."""
    for ti, tree in enumerate(trees_for(card)):
        found = nth_event.counter_line(tree)
        if found is None:
            continue
        index, nth = found
        front, back = _nth_views(card, ti, index)
        how = bf.Turning(bf.NTH, nth=nth)
        until, then = _boards(
            how, board, printed_value(card), stays_as(card), of_casts=False
        )
        gone = nth_event.ends_itself(tree.units[index])
        return (
            FaceRead(front, until if gone else board, tree.name, back=False),
            FaceRead(back, then, tree.name, back=True, part=NTH_PART, line=index),
        )
    return ()


@cache
def _again_boards(
    how: bf.Turning, board: Board, value: float, stays: Stays
) -> tuple[Board, Board]:
    """:func:`_boards` for a back that leaves again, counted on the card itself
    (``back_face.stands``, ``back_stays``)."""
    turns = range(len(board.reaches))
    turned, come, out = [], [], []
    for cast in turns:
        faces = bf.stands(how, board, cast, value, stays)
        come.append(faces.come)
        if stays == "creature":
            turned.append(
                tuple(bf.turned(how, board, cast, t, value) for t in turns[cast:])
            )
        out.append(
            tuple(bf.back_stays(how, board, cast, t - cast) for t in turns[cast:])
        )
    return (
        replace(
            board,
            face=Face(turned=tuple(turned), comes=tuple(come), row=how.row),
        ),
        replace(
            board,
            arrival=TurnedOver(
                name=f"turned over: {board.arrival.name}",
                rows=board.arrival.rows,
                first_cast=board.arrival,
                cls=arrival_class(stays),
                new=tuple(come),
            ),
            face=Face(out=tuple(out), chapters=bf.chapters_reached(how)),
        ),
    )


def _died(card: dict, board: Board) -> tuple[FaceRead, ...]:
    """A creature that returns transformed as it dies to a back that is no creature
    (``back_face.died_back``): the front on its own stay, and the back from the turn the
    front dies, as long as a permanent of its own kind stays. A turn's deaths are the
    front's departures at the share of your creatures' that are deaths."""
    value, views = printed_value(card), _views(card)
    stays = stays_as(views[1])
    turns, leaves = range(len(board.reaches)), board.your_creatures_leaving
    new, out = [], []
    for cast in turns:
        own = [
            _own_stay(board, "creature", t - cast, cast, value) for t in turns[cast:]
        ]
        gone = [max(0.0, a - b) for a, b in pairwise([1.0, *own])]
        # what leaves in the round after own turn t is back on own turn t
        new.append(
            tuple(
                left * min(1.0, leaves("dies", t) / leaves("leaves", t))
                if leaves("leaves", t)
                else 0.0
                for t, left in zip(turns[cast:], gone, strict=True)
            )
        )
        out.append(
            tuple(_own_stay(board, stays, t - cast, cast, value) for t in turns[cast:])
        )
    back = TurnedOver(
        name=f"died: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        cls=arrival_class("creature"),
        new=tuple(new),
    )
    return (
        FaceRead(views[0], board, str(views[0]["name"]), back=False),
        FaceRead(
            views[1],
            replace(board, arrival=back, face=Face(out=tuple(out))),
            str(views[1]["name"]),
            back=True,
        ),
    )


def _halves(card: dict, board: Board) -> tuple[FaceRead, ...]:
    """A permanent with an Adventure or an Omen, each half a card of its own cost: the
    permanent as such permanents are counted to come out (``impact.as_permanent``), the
    spell as such halves are (``impact.as_spell_half``); on limited's counted board both
    by the card's own casts (``own_casts.halves``)."""
    if _back_tree(card) is None:
        return ()
    permanent, spell = _views(card, own_value=True)
    came, said = own_casts.halves(card, board) or (
        as_permanent(card, board),
        as_spell_half(card, board),
    )
    if card.get("layout") == "adventure" and not _is_omen(card):
        permanent, spell = (
            {**permanent, gates.SPELL_HALF: spell},
            {**spell, gates.OTHER_HALF: permanent},
        )
    return (
        FaceRead(
            permanent,
            came,
            str(permanent["name"]),
            back=False,
            half=True,
        ),
        FaceRead(
            spell,
            said,
            str(spell["name"]),
            back=True,
            part=HALF_PART,
            half=True,
        ),
    )


def _either(card: dict, board: Board) -> tuple[FaceRead, ...]:
    """A split card, each half a card of its own cost. Only the chosen half is cast (CR
    709.3a): two options of one cast, each at its full number, on no more casts than the
    card's own copies were seen to make as either half (``ways.as_cast``)."""
    from mtg_utils._analysis.links.ways import as_cast

    if _back_tree(card) is None or _front_tree(card) is None:
        return ()
    return tuple(
        FaceRead(
            half,
            as_cast(half, board),
            str(half["name"]),
            back=False,
            half=True,
            either=True,
        )
        for half in _views(card, own_value=True)
    )


#: Each Room's two doors as cards, by oracle id, with the trees they were cut from.
_DOORS: dict[str, tuple[tuple[ConceptTree, ...], tuple[dict, dict]]] = {}


def is_room(card: dict) -> bool:
    halves = card.get("card_faces") or ()
    return len(halves) > 1 and all(
        ROOM in str(half.get("type_line") or "") for half in halves
    )


def _door_views(card: dict) -> tuple[dict, dict]:
    """A Room's two halves, each a card of one face at its OWN mana cost (CR 709.3b:
    a split card on the stack is the half being cast alone), the door
    opened first in front: the cheaper, the left one of two alike."""
    oid = str(card.get("oracle_id") or "")
    trees = trees_for(dict(card))
    held = _DOORS.get(oid)
    if held is None or held[0] is not trees:
        priced = [
            {**half, "cmc": _cost_value(str(half.get("mana_cost") or ""))}
            for half in card["card_faces"]
        ]
        out = []
        for half in sorted(priced, key=lambda one: one["cmc"]):
            key = f"{oid}|door {half['name']}"
            seed_trees(key, tuple(t for t in trees if t.name == half["name"]))
            # its own record alone: a door is no card of two faces
            seed_records(
                key,
                tuple(r for r in phase_records_for(oid) if r["name"] == half["name"]),
            )
            out.append({**half, "oracle_id": key, "layout": "normal"})
        held = _DOORS[oid] = (trees, (out[0], out[1]))
    kept = {k: v for k, v in card.items() if k not in ("card_faces", *held[1][0])}
    return {**kept, **held[1][0]}, {**kept, **held[1][1]}


@dataclass(frozen=True)
class DoorOpens(Prepared):
    """When one door of a Room opens (:func:`_doors`): the shares by turn, counted
    before. What a turn's lands pay is asked of the board's own arrival."""

    def first(self, mana_value: float) -> int:
        return self.first_cast.first(mana_value)


@dataclass(frozen=True)
class DoorStays(Face):
    """The stay of a door that opens both ways (:func:`_door_board`): the card's own
    where the Room came with it open (``came``: that share of the opens on each own
    turn), ``out`` where the Room had come before."""

    came: tuple[float, ...] = ()

    def _of_both(self, own: float, paid: float, arrived: int) -> float:
        came = self.came[arrived]
        return came * own + (1 - came) * paid

    def stay(self, own: float, arrived: int, later: int) -> float:
        return self._of_both(own, super().stay(own, arrived, later), arrived)

    def used(self, own: float, arrived: int, later: int) -> float:
        return self._of_both(own, super().used(own, arrived, later), arrived)

    def left(self, gone: float, arrived: int, later: int) -> float:
        return self._of_both(gone, super().left(gone, arrived, later), arrived)


def door_first(card: dict, first: dict, second: dict) -> tuple[float, float]:
    """The share of a Room's casts that cast each of its doors, the cheaper first
    (``data/back_faces.json``, ``door_first``): the card's own counted share
    (``by_room``), else the share pooled over the counted Rooms. Two doors of one price
    are not counted: the left one is read as the one cast."""
    if first["cmc"] == second["cmc"]:
        return 1, 0
    counted = bf.back_faces_input()["door_first"]
    cheaper = float(counted["by_room"].get(card.get("name"), counted)["share"])
    return cheaper, 1 - cheaper


@cache
def _door_board(
    board: Board, own: float, stays: Stays, cast: float, second: tuple[Board, float]
) -> Board:
    """``board`` for the door of price ``own`` of a Room: open from the turn the Room
    comes where this half is the one cast (the share ``cast`` of its casts on
    ``board``), else from the turn its price is paid after the other half was (CR
    709.5d, 709.5e): ``second``, the board that half is cast on, and its price; then as
    long as the Room stays."""
    theirs, other = second
    outright = dict(board.arrival.turns(own, board.reaches, arrival_class(stays)))
    how = bf.Turning(bf.PAID, mana=int(own), chosen=True)
    _until, paid = _boards(how, theirs, other, stays, of_casts=False)
    later = dict(paid.arrival.turns(other, board.reaches))
    opens, came = [], []
    for at in range(len(board.reaches)):
        with_room, after = cast * outright.get(at, 0), (1 - cast) * later.get(at, 0)
        opened = with_room + after
        came.append(with_room / opened if opened else 1.0)
        if opened:
            opens.append((at, opened))
    arrival = DoorOpens(
        name=f"a door: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        cast=tuple(opens),
    )
    stay = DoorStays(out=paid.face.out if paid.face else (), came=tuple(came))
    return replace(board, arrival=arrival, face=stay)


class OtherDoor(NamedTuple):
    """The other door of a Room, by a door that stays open beside it (CR 709.5)."""

    card: dict
    board: Board
    #: Of the times it opens, those that find the door that asks open already.
    after: float
    #: Of the times the door that asks opens, those that find this one open already.
    before: float = 0.0


def _doors(card: dict, board: Board) -> tuple[FaceRead, ...]:
    """A Room as two (CR 709.5; QUICK PASS, the row :data:`ROOM_ROW`): one half is cast
    and its door opens as the Room comes; the other half's cost, paid as a sorcery on a
    later turn, unlocks its own (CR 709.5e), and the first stays open. Which half is
    cast is counted (:func:`door_first`), so each door opens both ways, one arrival
    (:func:`_door_board`): as an enchantment of its own price on the casts it is the
    half of, and on the rest on the turns its price is paid, on the paid curve counted
    on cards that turn over for mana, carried."""

    def casts_of(door: dict, on: Board) -> float:
        kind = arrival_class(stays_as(door))
        return _seen_casts(
            on.arrival.turns(printed_value(door), on.reaches, kind), on.reaches
        )

    pair = _door_views(card)
    shares = door_first(card, *pair)
    casts = _own_doors(card, board, pair, shares) or (board, board)
    boards = [
        _door_board(on, door["cmc"], stays_as(door), cast, (theirs, other["cmc"]))
        for door, on, cast, theirs, other in zip(
            pair, casts, shares, reversed(casts), reversed(pair), strict=True
        )
    ]
    others = []
    for door, on, cast, opens in zip(pair, casts, shares, boards, strict=True):
        every = casts_of(door, opens)
        as_cast = cast * casts_of(door, on)
        after = max(0.0, 1 - as_cast / every) if every else 0.0
        others.append(OtherDoor(door, opens, after))
    first, second = others
    others = [
        first._replace(before=second.after),
        second._replace(before=first.after),
    ]
    return tuple(
        FaceRead(
            {**door, gates.OTHER_DOOR: other},
            on,
            str(door["name"]),
            back=back,
            part=DOOR_PART if back else TURNED_PART,
        )
        for door, on, other, back in zip(
            pair, boards, reversed(others), (False, True), strict=True
        )
    )


def _own_doors(
    card: dict, board: Board, pair: tuple[dict, dict], shares: tuple[float, float]
) -> tuple[Board, Board] | None:
    """``board`` as each half of a Room is cast by the card's own copies, the first
    door's first: the Room's casts shared out by turn between a permanent of each price,
    at the counted share of that half (:func:`door_first`), and each board's casts over
    that share again, for :func:`_door_board` takes it. ``None`` where nobody counted
    the card."""
    counted = own_counts.of(card) if board.own_counts else None
    if counted is None:
        return None
    on = replace(board, arrival=own_casts.kinds(board.arrival))
    kinds = [
        own_casts.of_its_kind(on, door["cmc"], arrival_class(stays_as(door)))
        for door in pair
    ]
    halves = own_casts.shared_out(
        counted,
        [
            tuple(n * share for n in kind)
            for kind, share in zip(kinds, shares, strict=True)
        ],
    )
    first, second = (
        own_casts.with_share(
            on, door["cmc"], tuple(n / share if share else 0 for n in half)
        )
        for door, half, share in zip(pair, halves, shares, strict=True)
    )
    return first, second


def reads(card: dict, board: Board) -> tuple[FaceRead, ...]:
    """The faces of ``card`` by the counted turning, front first; empty for a card the
    turning is not counted for, and on a board with no arrival table (on curve)."""
    if card.get("layout") == "adventure":
        return _halves(card, board)
    if is_split(card):
        return _either(card, board)
    if not board.arrival.rows or board.arrival is ON_CURVE:
        return ()
    if not (card.get("card_faces") or ())[1:]:
        return _nth(card, board)
    if card.get("layout") == "modal_dfc" and bf.way(whole(card)) is None:
        return ()
    if card.get("layout") == PREPARE:
        return _prepared(card, board) or _dearer(card, board)
    if is_room(card):
        return _doors(card, board)
    whole_card = whole(card)
    if bf.died_back(whole_card) is not None:
        return _died(card, board)
    walks = bf.walker(whole_card)
    how = (
        bf.counted(whole_card)
        or bf.way(whole_card)
        or bf.siege_back(whole_card)
        or bf.crafted_thing(whole_card)
        or walks
    )
    tree = _front_tree(whole_card)
    if how is None or tree is None:
        return ()
    if how.kind == bf.AGAIN:
        front, back = _again_boards(how, board, printed_value(card), stays_as(card))
    else:
        front, back = _boards(
            how,
            board,
            printed_value(card),
            stays_as(card),
            of_casts=bf.of_every_cast(how),
            behind="planeswalker" if walks else bf.stays_behind(how, whole_card),
        )
    views = _views(card)
    if front.face is not None and not (how.nth is not None and how.nth.ends):
        # (what turns at an end step by rule holds from the turn after it already)
        lines = tuple(
            f"{tree.name}|{place}"
            for place, unit in enumerate(tree.units)
            if bf.turns_over(unit)
        )
        front = replace(front, face=replace(front.face, lines=lines))
    return (
        FaceRead(views[0], front, str(views[0]["name"]), back=False),
        FaceRead(views[1], back, str(views[1]["name"]), back=True, word=how.word),
    )
