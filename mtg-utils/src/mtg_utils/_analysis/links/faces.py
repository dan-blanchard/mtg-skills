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

Not read here, each with its word as before: a back that is no creature, a land
in front, a card that turns only by dying (``back_face.unread_back``); a modal
double-faced card (CR 712.3: each face is its own cast). A craft is read, on the counted
chance of its material (``back_face.material_chance``). This module holds no number but
0 and 1.

A PREPARATION CARD (CR 723) has no back: its inset "prepare spell" is a copy its
controller may cast while the permanent is prepared (CR 723.3a, 723.3c). A card that
only enters prepared is read whole, the spell cast with it. One that a LINE prepares is
read as two faces: the permanent as it is, and the spell on the turns that line prepares
it (:func:`_prepared`; QUICK PASS, the row :data:`PREPARED`)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cache
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import effect_events as ee
from mtg_utils._analysis.links import having, nth_event
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.bodies import _event_asked
from mtg_utils._analysis.links.boost_impact import event_uses
from mtg_utils._analysis.links.boosts import (
    NO_ROW,
    UNCOUNTED,
    BoostLink,
    _event_facts,
)
from mtg_utils._analysis.links.cast_turn import _cost_value
from mtg_utils._analysis.links.creature_body import _back_tree, _front_tree
from mtg_utils._analysis.links.deaths import turning_counted
from mtg_utils._analysis.links.impact import (
    ON_CURVE,
    Again,
    Board,
    Face,
    Stays,
    _own_stay,
    arrival_class,
    arrival_profiles,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.life_impact import reading, uses
from mtg_utils._analysis.links.opened import prepares, rare_prepare
from mtg_utils._analysis.links.taps import _stated_condition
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
    from collections.abc import Callable

    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

Table = tuple[tuple[float, ...], ...]
FRONT, BACK = "front", "back"

#: What the parts of a face beside the front are called.
TURNED_PART = "turned over"
PREPARED_PART = "the prepared spell"
NTH_PART = "at its Nth counter"
#: The layout of a preparation card, and the quick pass's row of its spell.
PREPARE = "prepare"
PREPARED = "PS.1"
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


def _views(card: dict) -> tuple[dict, dict]:
    """The front and the back of ``card``, each a card of one face: its own name, type
    line, text and trees (the turn-over counted), the card's mana value (CR 202.3b)."""
    oid = str(card.get("oracle_id") or "")
    trees = trees_for(dict(card))
    held = _VIEWS.get(oid)
    if held is None or held[0] is not trees:
        back = _back_tree(card)
        cut = {
            FRONT: tuple(turning_counted(t) for t in trees if t is not back),
            BACK: tuple(turning_counted(t) for t in trees if t is back),
        }
        out = []
        for face, side in zip(card["card_faces"], (FRONT, BACK), strict=False):
            key = f"{oid}|{side}"
            seed_trees(key, cut[side])
            # every record: a reading that asks how many faces the card prints, or
            # what its cast costs, answers as for the whole card
            seed_records(key, phase_records_for(oid))
            out.append(
                {**face, "oracle_id": key, "cmc": card.get("cmc"), "layout": "normal"}
            )
        held = _VIEWS[oid] = (trees, (out[0], out[1]))
    kept = {k: v for k, v in card.items() if k not in ("card_faces", *held[1][0])}
    return {**kept, **held[1][0]}, {**kept, **held[1][1]}


@cache
def _boards(
    how: bf.Turning, board: Board, value: float, stays: Stays, *, of_casts: bool
) -> tuple[Board, Board]:
    """``board`` for the front's lines and for the back's (``of_casts``: the
    counted share is of every cast, the back's own stay inside it)."""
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
                if t > at:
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
    return (
        replace(board, face=Face(turned=tuple(turned))),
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


def _counted_event(tree: ConceptTree, unit: AbilityUnit) -> BoostLink | None:
    """The trigger of ``unit`` on an event ``event_rates.json`` counts, as the boost
    family reads it (``boosts._event_facts``: its row), ``None`` for any other line."""
    if unit.origin != "trigger":
        return None
    facts = _event_facts(tree, unit)
    if facts["event_row"] in ("", NO_ROW, UNCOUNTED):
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
    """A preparation card a line of its own prepares: the permanent, and its spell on
    the turns the line prepares it, once your lands pay for both; empty for one that
    only enters prepared. A line under a condition prepares it once at most, at the
    board's one condition value (one a file counts by turn, :func:`_counted_share`: as
    often as it holds), but the card not being prepared is no condition
    (``reads.says_not_prepared``); an event a file counts goes off at its counted
    rate; a line past the second of a turn leaves the spell out. What waits for the
    lands is one spell: no more casts on that turn than copies cast (CR 723.3a).
    The cast with its own arrival is kept as it was."""
    tree, spell = _front_tree(whole(card)), card["card_faces"][1]
    if tree is None or _back_tree(card) is None:
        return ()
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
    front, back = _views(card)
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
    told = tuple((t, n * held) for t, n in sorted(casts.items()) if n)
    arrival = Prepared(
        name=f"prepared: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        cost=value,
        cast=told,
    )
    back = {**back, "keywords": []}
    return (
        FaceRead(front, board, str(front["name"]), back=False),
        FaceRead(
            back,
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


def reads(card: dict, board: Board) -> tuple[FaceRead, ...]:
    """The faces of ``card`` by the counted turning, front first; empty for a card the
    turning is not counted for, and on a board with no arrival table (on curve)."""
    if not board.arrival.rows or board.arrival is ON_CURVE:
        return ()
    if not (card.get("card_faces") or ())[1:]:
        return _nth(card, board)
    if card.get("layout") == "modal_dfc":
        return ()
    if card.get("layout") == PREPARE:
        return _prepared(card, board)
    whole_card = whole(card)
    how = (
        bf.way(whole_card) or bf.siege_back(whole_card) or bf.crafted_thing(whole_card)
    )
    if how is None or _front_tree(whole(card)) is None:
        return ()
    front, back = _boards(
        how, board, printed_value(card), stays_as(card), of_casts=bf.of_every_cast(how)
    )
    views = _views(card)
    return (
        FaceRead(views[0], front, str(views[0]["name"]), back=False),
        FaceRead(views[1], back, str(views[1]["name"]), back=True),
    )
