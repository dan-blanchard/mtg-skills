"""THE LEARNED LINES of one card (decisions 159 to 170): each line with no worth of its
own yet, its kind, group, side and measure, and the AMOUNT the refit reads, per seen
copy. The refit's export calls it; nothing else does.

The amount is the turns in force (the turns the card is out, times the board's one
condition value where the line states a condition), one a card, or the family's own
events.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import faces as fc
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import Board, printed_value, stays_as
from mtg_utils._analysis.links.life_impact import reading, uses
from mtg_utils._analysis.links.ways import as_cast

if TYPE_CHECKING:
    from mtg_utils._analysis.links.life import LifeLink
    from mtg_utils._analysis.links.mana import ManaLink


@dataclass(frozen=True)
class LearnedLine:
    kind: str
    group: str
    side: str
    measure: str
    amount: float


def _boost_uses(card: dict, board: Board, a: ac.Ability, kind: str) -> float:
    """The uses over a game of the ability's boost links whose word files ``kind``."""
    boosts = next(f for f in fm.FAMILIES if f.name == "boost")
    total = 0.0
    for link, got in fm.link_rows(boosts, card, board):
        if link.unit != f"{a.face}|{a.unit}":
            continue
        if ac.NO_VALUE_LINKS.get(got["why"]) != kind:
            continue
        read = reading(cast("LifeLink", link), card, board)
        each = uses(read, printed_value(card), board, stays_as(card))
        total = max(total, sum(count for _turn, count in each))
    return total


def _mana_uses(link: ManaLink, card: dict, board: Board) -> float:
    """The uses over a game of one mana link, its condition lifted where it states one
    (the caller's one condition value reads it)."""
    read = qp.lifted(link) if link.conditional else link
    return sum(count for _turn, count in mi.card_use_turns(read, card, board))


def _events(
    card: dict, board: Board, row: dict, a: ac.Ability, kind: str
) -> tuple[float, ...]:
    """The amounts of one events kind of an ability, one a unit of measure."""
    if kind == "N9":  # the uses of the card's combat-only mana: its attacks
        attacks = sum(
            _mana_uses(link, card, board)
            for link in mi.card_mana_links(card)
            if link.lasts == "combat"
        )
        return (attacks * (row["condition"] if a.conditional else 1.0),)
    if kind == "narrow-mana":  # the uses of the ability's own mana: one {T} a turn
        mine = {
            u["ability"]
            for u in row["units"]
            if (u["face"], u["unit"]) == (a.face, a.unit)
        }
        made = max(
            (
                _mana_uses(link, card, board)
                for link in mi.card_mana_links(card)
                if str(link.ability or "").replace("|alt:", "|") in mine
                and mu.card_link_word(link, card) in (mu.ABILITIES, mu.NO_ROW)
            ),
            default=0.0,
        )
        return (made * (row["condition"] if a.conditional else 1.0),)
    marked = kind in ac.ledger_kinds(row, a)
    if a.cls == ac.W and not marked:  # filed by a boost link's word: its uses
        return (_boost_uses(card, board, a, kind),)
    rows = [
        lk
        for u in row["units" if a.unit >= 0 else "keywords"]
        if u["face"] == a.face
        and (u["unit"] == a.unit if a.unit >= 0 else u["keyword"] == a.keyword)
        for lk in u["links"]
    ]
    events = ac.learned_table()["events"]
    apart: dict[str, float] = {}
    for lk in rows:
        if lk.get("worth") is not False:
            continue
        for name, unit, amount in lk["learned"]:
            if events.get(name) == kind:
                apart[unit] = apart.get(unit, 0.0) + amount
    if not apart and marked:
        # a clause phase left parked: no link, the ability's own uses
        each = ei.unit_uses(card, a.face, a.unit, board)
        return (each * (row["condition"] if a.conditional else 1.0),)
    return tuple(apart.values())


def learned_lines(card: dict, board: Board) -> tuple[LearnedLine, ...]:
    """One line per (ability, kind), and one per unit of measure within it."""
    board = as_cast(card, board)
    row = fm.card_row(card, board)
    # a card that turns over: each line on its own face's turns (``faces.reads``)
    faces = {face.name: (face.card, face.board) for face in fc.reads(card, board)}
    out = []
    for a in ac.classify(row):
        its_card, its_board = faces.get(a.face, (card, board))
        in_force = row["in_force_by_face"].get(a.face, row["in_force"])
        for key in a.kinds:
            kind = ac.LEARNED[key]
            if kind.measure == "turns":
                amounts = (in_force * (row["condition"] if a.conditional else 1.0),)
            elif kind.measure == "a card":
                amounts = (row["condition"] if a.conditional else 1.0,)
            else:
                amounts = _events(its_card, its_board, row, a, key)
            out += [
                LearnedLine(key, kind.group, kind.side, kind.measure, amount)
                for amount in amounts
            ]
    return tuple(out)
