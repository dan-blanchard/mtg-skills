"""THE LEARNED LINES of one card (decisions 159 to 170): each line with no worth of its
own yet, its kind, group, side and measure, and the AMOUNT the refit reads, per seen
copy. The refit's export calls it; nothing else does.

The amount is the turns in force (the turns the card is out, times the board's one
condition value where the line states a condition), one a card, or the family's own
events.
"""

from __future__ import annotations

from dataclasses import dataclass

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links.impact import Board


@dataclass(frozen=True)
class LearnedLine:
    kind: str
    group: str
    side: str
    measure: str
    amount: float


def _events(
    card: dict, board: Board, row: dict, a: ac.Ability, kind: str
) -> tuple[float, ...]:
    """The amounts of one events kind of an ability, one a unit of measure."""
    if kind == "N9":  # the uses of the card's combat-only mana: its attacks
        return (
            sum(
                uses
                for link in mi.card_mana_links(card)
                if link.lasts == "combat"
                for _turn, uses in mi.card_use_turns(link, card, board)
            ),
        )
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
    return tuple(apart.values())


def learned_lines(card: dict, board: Board) -> tuple[LearnedLine, ...]:
    """One line per (ability, kind), and one per unit of measure within it."""
    row = fm.card_row(card, board)
    out = []
    for a in ac.classify(row):
        for key in a.kinds:
            kind = ac.LEARNED[key]
            if kind.measure == "turns":
                amounts = (
                    row["in_force"] * (row["condition"] if a.conditional else 1.0),
                )
            elif kind.measure == "a card":
                amounts = (1.0,)
            else:
                amounts = _events(card, board, row, a, key)
            out += [
                LearnedLine(key, kind.group, kind.side, kind.measure, amount)
                for amount in amounts
            ]
    return tuple(out)
