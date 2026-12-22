"""A creature card that can be cast FACE DOWN (morph, megamorph, disguise): its body is
the better of its two castings (the owner's decision 156; ADR-0070's amendment "face
down, and tapped"; QUICK PASS, row B5.1 of ``data/quick_pass.json``).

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

The other families' numbers read the printed body as before (``body_presence``). This
module holds no number but 0 and 1.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from mtg_utils._analysis.card_reads import PART, whole
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import choices
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.cast_turn import _cost_value
from mtg_utils._analysis.links.creature_body import CreatureBody, _front_tree, card_body
from mtg_utils._analysis.links.impact import Board
from mtg_utils._analysis.links.protection import printed_ward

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
    face-down casting is read, else ``None``: a creature with a mana turning cost whose
    printed body has a presence and no counters as it enters (CR 708.8: turned face up,
    they are never put on it)."""
    card = whole(card)
    tree = _front_tree(card)
    found = choices.turning_cost(tree) if tree is not None else None
    if found is None:
        return None
    body = card_body(card)
    if bp.unread(body) or body.from_counters or body.counters:
        return None
    keyword, cost = found
    return keyword, _cost_value(cost) if cost else SHOWN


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


def _face_down(card: dict, board: Board, keyword: str, cost: float) -> bp.Presence:
    printed = card_body(card)
    if keyword == _MEGAMORPH:  # CR 702.37b: a +1/+1 counter as it is turned face up
        printed = replace(
            printed,
            power=(printed.power or 0) + 1,
            toughness=(printed.toughness or 0) + 1,
        )
    down, body = _down()

    def share(cast: int, turn: int) -> float:
        if cost == SHOWN:  # whether you hold a card of the colour: the one condition
            return board.conditional
        return turned_up(cost, board, turn, arrives=turn == cast)

    def on_turn(turn: int, up: float) -> list[tuple[str, str, float]]:
        waiting = bp.rents_on(body, board, turn)
        return [
            *((DOWN_SOURCE, part, points * (1 - up)) for _s, part, points in waiting),
            *((s, part, points * up) for s, part, points in rents(turn) if up),
        ]

    def rents(turn: int) -> list[tuple[str, str, float]]:
        return bp.rents_on(printed, board, turn)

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
        kind=bp.kind_of(printed),
        parts=parts,
        marks=tuple(marks),
        sources=sources,
        casting=choices.CASTINGS[1],
    )


def presence(card: dict, board: Board) -> bp.Presence:
    """The body of ``card``: for one that can be cast face down (:func:`turning`) the
    better of its two castings, both kept in :attr:`Presence.castings`; read for one of
    them (``card_reads.part_of``), that casting's alone; any other card's printed
    body."""
    option = card.get(PART)
    card = whole(card)
    up = bp.presence(card, board)
    turns = turning(card)
    if turns is None:
        return up
    readings = (
        replace(up, casting=choices.CASTINGS[0]),
        _face_down(card, board, *turns),
    )
    points = dict(
        zip(choices.CASTINGS, (reading.value for reading in readings), strict=True)
    )
    if isinstance(option, choices.Option) and choices.is_casting(option):
        got = readings[option.option]
    else:
        up, down = readings
        same = math.isclose(up.value, down.value)
        got = down if down.value > up.value and not same else up
    return replace(got, castings=points)
