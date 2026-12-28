"""A LINE THAT COUNTS ITS OWN USES: "put a +1/+1 counter on Savanti Romero. Then you
draw X cards and lose X life, where X is the number of counters on Savanti Romero", "put
a burden counter on The One Ring, then draw a card for each burden counter on it". Its
first use counts the counter it puts, each later one what the uses before it put too.

:func:`of_line` reads the shape off the tree, :func:`grown` turns a family's uses by own
turn into what those uses count: over the copies that came on each turn (``impact.
arrival_profiles``), the uses of the turns before, at the line's own rate a turn out.
Uses are taken as independent from turn to turn; a counter another card puts is not
seen (LOW).

This module holds no number but 0 and 1.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.reads import fixed_count, iter_typed_nodes
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board, Stays

    type Profile = tuple[tuple[int, float], ...]


class Growth(NamedTuple):
    """How many a line's ``first`` use counts, and how many more ``each`` later one."""

    first: int
    each: int


def _counts_it(node: object, kind: str) -> bool:
    """Whether a node's amount is the counters of a ``kind``, or all, on the card."""
    for name in ("count", "amount"):
        qty = getattr(getattr(node, name, None), "qty", None)
        if tag_of(qty) != "CountersOn":
            continue
        scope, asked = getattr(qty, "scope", None), getattr(qty, "counter_type", None)
        if (tag_of(scope) or scope) == "Source":
            return not isinstance(asked, str) or asked == kind
    return False


def _moves(node: object, kind: str) -> bool:
    """Whether a node puts counters of a ``kind`` on the card itself or takes them."""
    if tag_of(node) not in ("PutCounter", "RemoveCounter"):
        return False
    ours = tag_of(getattr(node, "target", None)) == "SelfRef"
    return ours and getattr(node, "counter_type", None) == kind


def of_line(card: dict, line: str) -> Growth | None:
    """The growth of the unit ``line`` names (``<face>|<index>``): it puts a printed
    number of counters on its own card, an amount of its own counts them, and nothing
    else of the card's puts or takes any."""
    from mtg_utils._analysis.links.deaths import instructions

    face, _, index = line.rpartition("|")
    tree = next((t for t in trees_for(dict(card)) if t.name == face), None)
    if tree is None or not index.isdigit() or int(index) >= len(tree.units):
        return None
    # its instructions as they are carried out
    nodes = [node for _cnode, node in instructions(tree.units[int(index)].effects)]
    for at, node in enumerate(nodes):
        kind = getattr(node, "counter_type", None)
        if tag_of(node) != "PutCounter" or not isinstance(kind, str):
            continue
        reads = [n for n, other in enumerate(nodes) if _counts_it(other, kind)]
        put = fixed_count(getattr(node, "count", None))
        moved = [
            other
            for unit in tree.units
            for other in iter_typed_nodes(unit.node)
            if _moves(other, kind)
        ]
        if reads and put and moved == [node]:
            return Growth(put if min(reads) > at else 0, put)
    return None


def grown(
    profile: Profile, growth: Growth, mana_value: float, board: Board, stays: Stays
) -> Profile:
    """``profile`` ((own turn, uses)) as what those uses count."""
    from mtg_utils._analysis.links.impact import arrival_profiles

    copies = [
        (came, tuple(w)) for came, w in arrival_profiles(mana_value, board, stays)
    ]
    out: dict[int, float] = {}
    for _came, turns in copies:
        for turn, weight in turns:
            out[turn] = out.get(turn, 0.0) + weight
    used = dict(profile)

    def rate(turn: int) -> float:
        return used.get(turn, 0.0) / out[turn] if out.get(turn) else 0.0

    held: dict[int, float] = {}
    for came, turns in copies:
        for turn, weight in turns:
            before = sum(rate(t) for t in range(came, turn))
            held[turn] = held.get(turn, 0.0) + weight * (
                growth.first + growth.each * before
            )
    return tuple(
        (turn, n * held[turn] / out[turn] if out.get(turn) else n)
        for turn, n in profile
    )


def put_before(
    uses: Profile, mana_value: float, board: Board, stays: Stays
) -> dict[int, float]:
    """By own turn, how many counters the uses of the turns before it had put on the
    copy that uses on it, one a use."""
    used = dict(uses)
    return {
        turn: n / used[turn]
        for turn, n in grown(uses, Growth(0, 1), mana_value, board, stays)
        if used[turn]
    }


__all__ = ["Growth", "grown", "of_line", "put_before"]
