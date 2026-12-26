"""A card that can be cast FACE DOWN (morph, megamorph, disguise): its body is the
better of its two castings (the owner's decision 156; ADR-0070's amendment "face down,
and tapped"; QUICK PASS, row B5.1 of ``data/quick_pass.json``).

FACE UP: the printed body at the card's mana value (:func:`body_presence.presence`, as
for any creature). FACE DOWN: a 2/2 for {3} (CR 702.37a, 708.2a), arriving and staying
as any creature of mana value 3, that takes its printed body from the turn its turning
cost fits the mana you have (CR 702.37e, 702.168d; on the turn it is cast, the mana the
{3} leaves). Disguise's 2/2 has ward {2} (CR 702.168a): the copies ward's own figure
keeps (``protection_impact``: decision 87) while they are face down, on every later
turn as the body they then are. The mana that
turns it up is not charged. The castings are options of one choice
(``choices.CASTINGS``; decision 125): both points are kept (``Presence.castings``),
never added; an ability "when it enters" is the first's alone and one "when it is
turned face up" the second's alone.

A card that is NO CREATURE (a land, an Equipment) has the second casting's body alone:
the 2/2, on the turns until it is turned face up, and none after them.

ON A BOARD THAT READS OWN COUNTS (``own_counts``) the card's casts are counted, face up
or face down together: they are shared out between the two castings by turn
(:func:`castings`; the log itself tells a card that is no creature, ``Own.down``), each
is read on its share, and the card's body is both together. A
line of the printed card holds from the turn the card has its text (:func:`lines_on`),
and what is counted of "when it is turned face up" says when that is
(:func:`_turned_by`).

The other families' numbers read the printed body as before (``body_presence``). This
module holds no number but 0 and 1.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any

from mtg_utils._analysis.card_reads import PART, part_of, whole
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import choices, own_casts, own_counts
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.cast_turn import _cost_value
from mtg_utils._analysis.links.creature_body import CreatureBody, _front_tree, card_body
from mtg_utils._analysis.links.impact import (
    Board,
    _own_stay,
    arrival_class,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.protection import printed_ward
from mtg_utils._card_ir.trees import trees_for

#: The quick pass's row, and the breakdown's keys of a face-down casting.
ROW = "B5.1"
DOWN_SOURCE = "while face down"
WARD_SOURCE = "ward while face down"
#: The protection inputs' reading of a departure (``protection_impact.shares``).
_ATTRIBUTED = "attributed"
#: A turning cost of no mana that shows a card of a colour from your hand.
SHOWN = 0.0
_MEGAMORPH = "megamorph"
_DISGUISE = "disguise"


def turning(card: dict) -> tuple[str, float] | None:
    """(its keyword, the mana value that turns it face up, X as 0) of a card whose
    face-down casting is read, else ``None``: one with a mana turning cost that is no
    creature, or whose printed body has a presence and no counters as it enters (CR
    708.8: turned face up, they are never put on it)."""
    card = whole(card)
    tree = _front_tree(card)
    found = choices.turning_cost(tree) if tree is not None else None
    if found is None:
        return None
    body = card_body(card)
    if _has_a_body(body) and (bp.unread(body) or body.from_counters or body.counters):
        return None
    keyword, cost = found
    return keyword, _cost_value(cost) if cost else SHOWN


def _has_a_body(printed: CreatureBody) -> bool:
    """Whether the card is a creature (or a Vehicle) once it is face up."""
    return bp.unread(printed) != bp.NOT_A_CREATURE


def _rule() -> Mapping[str, Any]:
    return qp.row(ROW)["body"]


def _down() -> tuple[dict, CreatureBody]:
    """The card as it is cast face down (CR 702.37a), and its body."""
    rule = _rule()
    card = {
        "name": "",
        "mana_cost": f"{{{rule['mana']}}}",
        "cmc": rule["mana"],
        "type_line": "Creature",
        "oracle_text": "",
    }
    return card, CreatureBody(
        creature=True, power=rule["power"], toughness=rule["toughness"]
    )


def turned_up(cost: float, board: Board, turn: int, *, arrives: bool) -> float:
    """The share of copies whose turning cost fits on own turn ``turn``: the mana you
    have (``Board.your_mana``) split between the two whole amounts around its mean, less
    the casting's own on the turn it ``arrives``."""
    mana = board.on_turn(board.your_mana, turn) - (_rule()["mana"] if arrives else 0)
    return sum(
        share for level, share in bp.split_levels(max(0.0, mana)) if level >= cost
    )


def castings(card: dict, board: Board) -> tuple[Board, Board] | None:
    """``board`` as ``card`` is cast face up and face down by its own copies
    (:func:`by_casting`), no fewer face down than were turned face up
    (:func:`_no_fewer`). ``None`` for a card never cast face down, or not counted
    there."""
    if (both := by_casting(card, board)) is None:
        return None
    up, down = _no_fewer(*both, _counted_turnings(card, board))
    on = replace(board, arrival=own_casts.kinds(board.arrival))
    return (
        own_casts.with_share(on, printed_value(whole(card)), up),
        own_casts.with_share(on, _down()[0]["cmc"], down),
    )


def by_casting(
    card: dict, board: Board
) -> tuple[tuple[float, ...], tuple[float, ...]] | None:
    """The card's own casts by own turn, face up and face down: the count shared out by
    turn between a card of its mana value and a creature of the 2/2's, the cheaper
    weighed by how readily its players cast it so (:func:`_readily`); as the log has
    them where it tells the two apart (``Own.down``)."""
    counted = own_counts.of(card) if board.own_counts and board.arrival.rows else None
    if counted is None or turning(card) is None:
        return None
    if counted.down:
        up = (n - down for n, down in zip(counted.casts, counted.down, strict=True))
        rest = (0.0,) * (len(board.reaches) - 1 - len(counted.casts))
        return (0.0, *up, *rest), (0.0, *counted.down, *rest)
    on = replace(board, arrival=own_casts.kinds(board.arrival))
    values = printed_value(whole(card)), _down()[0]["cmc"]
    classes = arrival_class(stays_as(whole(card))), arrival_class("creature")
    kinds = [
        own_casts.of_its_kind(on, value, cls)
        for value, cls in zip(values, classes, strict=True)
    ]
    cheap = int(values[1] < values[0])
    willing = _readily(counted, kinds[cheap], values[cheap], values[1 - cheap])
    kinds[cheap] = tuple(willing * n for n in kinds[cheap])
    up, down = own_casts.shared_out(counted, kinds, early=cheap)
    return up, down


def _readily(
    counted: own_counts.Own, kind: tuple[float, ...], cheap: float, dear: float
) -> float:
    """The card's casts over its ``kind``'s on the own turns whose lands pay for the
    ``cheap`` casting alone, 1 at most: how readily its players cast it so. 1 where no
    turn tells (both cost the same, or its casts are not known by turn)."""
    turns = range(math.ceil(cheap), min(math.ceil(dear), len(kind)))
    usual = sum(kind[turn] for turn in turns)
    if not counted.by_turn or not usual:
        return 1
    casts = (0, *counted.casts)
    return min(1, sum(casts[turn] for turn in turns if turn < len(casts)) / usual)


def _no_fewer(
    up: tuple[float, ...], down: tuple[float, ...], turnings: Mapping[int, float]
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """``up`` and ``down`` with so many of the casts read as face up moved over, the
    latest first, that by no turn more copies were turned face up than cast face down
    (CR 702.37e: only a face-down permanent is turned face up)."""
    ups, downs = list(up), list(down)
    turned = 0.0
    for turn in range(len(downs)):
        turned += turnings.get(turn, 0)
        for at in range(turn, 0, -1):
            moved = min(ups[at], max(0, turned - sum(downs[: turn + 1])))
            ups[at] -= moved
            downs[at] += moved
    return tuple(ups), tuple(downs)


def _casts_of(board: Board) -> tuple[float, ...]:
    """The own casts of one of :func:`castings`' boards, by own turn."""
    arrival = board.arrival
    return arrival.casts if isinstance(arrival, own_casts.OwnCasts) else ()


def _counted_turnings(card: dict, board: Board) -> dict[int, float]:
    """How often an average copy of ``card`` was turned face up on each own turn, where
    a line of its own waits for just that; empty where none was counted."""
    for tree in trees_for(whole(card)):
        for index, unit in enumerate(tree.units):
            if unit.origin != "trigger" or unit.trigger_event != choices.TURNED_UP:
                continue
            use = own_counts.use(card, f"{tree.name}|{index}")
            if board.own_counts and use is not None and use.holds:
                return dict(enumerate(use.uses, start=1))
    return {}


#: By the own turn a copy is cast face down and an own turn, the share turned up by it.
Turned = Callable[[int, int], float]


def _turned_by(card: dict, board: Board, cost: float) -> Turned:
    """How many of the copies cast face down on one own turn are face up on another: the
    counted turnings so far over the counted casts so far, one share for every cast,
    where the card's own line tells; else those whose turning cost its player's mana
    pays (:func:`turned_up`), or the one condition value where it only shows a card of a
    colour."""
    both = castings(card, board)
    turnings = _counted_turnings(card, board) if both else {}
    if not both or not turnings:
        if cost == SHOWN:
            return lambda _cast, _turn: board.conditional
        return lambda cast, turn: turned_up(cost, board, turn, arrives=turn == cast)
    down = _casts_of(both[1])

    def share(_cast: int, turn: int) -> float:
        came = sum(down[: turn + 1])
        up = sum(n for on, n in turnings.items() if on <= turn)
        return min(1, up / came) if came else 0

    return share


def lines_on(card: dict, board: Board) -> Board | None:
    """``board`` for the lines ``card`` prints, on the turns its own copies came to have
    them: cast face up, and turned face up later; read for one casting
    (``card_reads.part_of``) that one's turns alone. ``None`` where :func:`castings` has
    nothing."""
    both, turns = castings(card, board), turning(card)
    if both is None or turns is None:
        return None
    up, down = both
    option = choices.casting_of(card.get(PART))
    if counted := _counted_turnings(card, board):
        # counted as turned up: each was still there, its game still going
        turned = tuple(counted.get(turn, 0) for turn in range(len(down.reaches)))
    else:
        turned = _turnings(_turned_by(card, board, turns[1]), down)
    if option is None:
        value = printed_value(whole(card))
        on = replace(up, arrival=own_casts.kinds(up.arrival))
        return own_casts.with_share(on, value, _casts_of(up), turned)
    if option == choices.CASTINGS.index("face up"):
        return up
    on = replace(up, arrival=own_casts.kinds(up.arrival))
    return own_casts.with_share(on, printed_value(whole(card)), turned)


def line_reads(card: dict, board: Board) -> tuple[tuple[dict, Board], ...]:
    """The lines of a card counted cast face up or face down, as its face-up copies and
    its turned-up ones have them, each on those copies' own turns: "when it enters" on
    the face-up casts alone (CR 708.8), "when it is turned face up" on the copies turned
    up alone (CR 702.37e), every other line on both. The two are different copies of
    one count, so they add. ``()`` for a card read for one part, one not counted and
    one with no line of one casting."""
    if PART in card or castings(card, board) is None:
        return ()
    tree = _front_tree(card)
    held = choices.held_by_casting(tree) if tree is not None else ()
    if tree is None or not held:
        return ()
    alone = [
        on
        for one in choices.card_options(card)
        if choices.is_casting(one)
        and (on := lines_on(part_of(card, one), board)) is not None
    ]
    # a line both castings have has one count, the whole copy's: the face-up reading
    # takes it (``own_counts.once``)
    up, turned = alone
    both = own_counts.held_where(card, tree, choices.unit_castings(tree))
    turned = replace(turned, read_before=turned.read_before | both)
    return tuple(
        (part_of(card, options), on)
        for options, on in zip(held, (up, turned), strict=True)
    )


def unit_reads(
    card: dict, board: Board
) -> dict[tuple[str, object], tuple[dict, Board]]:
    """By (face, unit), the card and board each line of one casting alone is read on
    (:func:`line_reads`)."""
    lines = line_reads(card, board)
    tree = _front_tree(card) if lines else None
    if tree is None:
        return {}
    return {
        (tree.name, f"{tree.name}|{index}"): lines[casting]
        for index, casting in enumerate(choices.unit_castings(tree))
        if casting is not None
    }


def _turnings(share: Turned, down: Board) -> tuple[float, ...]:
    """By own turn, the copies cast face down (``down``) that are turned face up on it,
    still there as a creature of their mana value is."""
    value = _down()[0]["cmc"]
    out = [0.0] * len(down.reaches)
    for cast, copies in enumerate(_casts_of(down)):
        before = 0.0
        for turn in range(cast, len(out)) if copies else ():
            up = max(before, share(cast, turn))
            still = _own_stay(down, "creature", turn - cast, cast, value)
            goes_on = down.reaches[turn] / (down.reaches[cast] or 1)
            out[turn] += copies * (up - before) * still * goes_on
            before = up
    return tuple(out)


def _face_down(card: dict, board: Board, keyword: str, cost: float) -> bp.Presence:
    printed = card_body(card)
    stands = _has_a_body(printed)
    if stands and keyword == _MEGAMORPH:
        # CR 702.37b: a +1/+1 counter as it is turned face up
        printed = replace(
            printed,
            power=(printed.power or 0) + 1,
            toughness=(printed.toughness or 0) + 1,
        )
    down, body = _down()
    share = _turned_by(card, board, cost)

    def on_turn(turn: int, up: float) -> list[tuple[str, str, float]]:
        waiting = bp.rents_on(body, board, turn)
        return [
            *((DOWN_SOURCE, part, points * (1 - up)) for _s, part, points in waiting),
            *((s, part, points * up) for s, part, points in rents(turn) if up),
        ]

    def rents(turn: int) -> list[tuple[str, str, float]]:
        return bp.rents_on(printed, board, turn) if stands else []

    rows = [
        (source, part, points * weight)
        for cast, profile in bp.profiles(down, board)
        for turn, weight in profile
        for source, part, points in on_turn(turn, share(cast, turn))
    ]
    if keyword == _DISGUISE:
        ward = printed_ward(_rule()["ward"])
        kept = pi.shares((ward,), str(bp.kind_of(body)), _ATTRIBUTED)
        stay = pi.kept_stay(down, board, kept, lambda c, t: 1 - share(c, t))
        rows += [
            (WARD_SOURCE, part, points * (held - weight))
            for (turn, weight), (_t, held) in zip(stay.base, stay.kept, strict=True)
            for _source, part, points in on_turn(turn, share(0, turn))
        ]
    parts, sources = bp.tally(rows)
    row = qp.row(ROW)
    marks = [str(bp.body_presence_input()["meta"]["label"]), "gross", str(row["mark"])]
    if bp.read_on(board) is not board:
        marks.append(bp.CARRIED_WORTH_MARK)
    return bp.Presence(
        value=sum(parts.values()),
        status=str(row["status"]),
        kind=bp.kind_of(printed if stands else body),
        parts=parts,
        marks=tuple(marks),
        sources=sources,
        casting=choices.CASTINGS[1],
    )


def _together(up: bp.Presence, down: bp.Presence) -> bp.Presence:
    """Two castings that share out the card's counted casts, as one body: the second's
    alone where the card is no creature."""
    if up.unread:
        return replace(down, casting="")

    def added(*held: Mapping[str, float] | None) -> dict[str, float]:
        out: dict[str, float] = {}
        for one in held:
            for key, points in (one or {}).items():
                out[key] = out.get(key, 0) + points
        return out

    return replace(
        up,
        value=up.value + down.value,
        status=down.status,
        parts=added(up.parts, down.parts),
        sources=added(up.sources, down.sources),
        marks=tuple(dict.fromkeys((*up.marks, *down.marks))),
        casting="",
    )


def presence(card: dict, board: Board) -> bp.Presence:
    """The body of ``card``: for one that can be cast face down (:func:`turning`) the
    better of its two castings, or both together where its own casts say how often each
    is made (:func:`castings`), both kept in :attr:`Presence.castings`; read for one of
    them (``card_reads.part_of``), that casting's alone; any other card's printed
    body."""
    option = card.get(PART)
    card = whole(card)
    both = castings(card, board)
    face_up, face_down = both or (board, board)
    up = bp.presence(card, face_up)
    turns = turning(card)
    if turns is None:
        return up
    readings = (
        replace(up, casting=choices.CASTINGS[0]),
        _face_down(card, face_down, *turns),
    )
    points = dict(
        zip(choices.CASTINGS, (reading.value for reading in readings), strict=True)
    )
    if isinstance(option, choices.Option) and choices.is_casting(option):
        got = readings[option.option]
    elif both:
        got = _together(*readings)
    else:
        up, down = readings
        same = math.isclose(up.value, down.value)
        got = down if down.value > up.value and not same else up
    return replace(got, castings=points)
