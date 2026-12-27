"""What it takes to WAKE a permanent that becomes a creature, where that is no plain
mana (rows R2T.S2.b3 and S3.b3 of ``data/quick_pass.json``): another permanent of a kind
tapped once, at the counted chance of having one; and a Vehicle woken until end of turn
by a line that also lays a counter on it. Read by :mod:`animated`; no number but 0 and
1 here."""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import having
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import filter_subtypes

if TYPE_CHECKING:
    from mtg_utils._analysis.links.creature_body import CreatureBody
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit

ANOTHER = "R2T.S2.b3"
GROWN = "R2T.S3.b3"


def tapped_kinds(unit: AbilityUnit) -> tuple[str, ...]:
    """The kinds of the ONE other permanent of yours an ability's whole cost taps
    ("Tap another untapped Mount or Vehicle you control"), empty for any other cost."""
    leaves = bf._cost_leaves(unit)  # noqa: SLF001
    if len(leaves) != 1 or tag_of(leaves[0]) != "TapCreatures":
        return ()
    asked = getattr(leaves[0], "requirement", None)
    if getattr(asked, "count", None) != 1:
        return ()
    return tuple(filter_subtypes(getattr(leaves[0], "filter", None)))


def another_share(kinds: Sequence[str], board: Board, turn: int) -> float:
    """The share of copies out on own turn ``turn`` beside another permanent of one of
    ``kinds``, tapped for the waking by then: each kind's own chance, taken apart."""
    none = 1.0
    for kind in kinds:
        one = having.chance(f"Subtype:{kind}", 1, board, turn, out=False, itself=False)
        none *= 1 - (one or 0)
    return 1 - none


def tapped_creatures(unit: AbilityUnit) -> int:
    """How many other creatures of yours the use taps, 0 where its cost is another."""
    return sum(
        int(getattr(getattr(leaf, "requirement", None), "count", 0) or 0)
        for leaf in bf._cost_leaves(unit)  # noqa: SLF001
        if tag_of(leaf) == "TapCreatures"
    )


def brought(
    awake: CreatureBody,
    unit: AbilityUnit,
    used: Mapping[int, float],
    weights: Sequence[tuple[int, float]],
    crewed: Callable[[int, int], float],
    counters: int,
    board: Board,
) -> float:
    """What a waking with ``counters`` +1/+1 counters brings a Vehicle over a game: each
    use half a round of the body it is then (all the counters laid by earlier uses on
    it, whole ones alone) over what it is worth ``crewed`` that turn with the same
    counters (what those add is the boost number's), less the creatures the use taps,
    never below 0."""
    half, taps = qp.factor(qp.row(GROWN)), tapped_creatures(unit)
    total = laid = 0.0
    for turn, weight in weights:
        share = min(weight, used.get(turn, 0.0))
        if taps:
            share = min(share, weight * board.at_least("yours", taps, turn))
        laid += share / weight * counters if weight else 0
        grown = math.floor(laid)
        body = replace(
            awake,
            power=(awake.power or 0) + grown,
            toughness=(awake.toughness or 0) + grown,
        )
        whole = sum(
            points
            for _source, _part, points in bp._rents(  # noqa: SLF001
                "yours", body, turn, 0.0, board.conditional
            )
        )
        price = taps * bp._plain_rent("yours", 1, turn)  # noqa: SLF001
        total += share * max(0.0, half * (whole - crewed(turn, grown)) - price)
    return total


__all__ = [
    "ANOTHER",
    "GROWN",
    "another_share",
    "brought",
    "tapped_creatures",
    "tapped_kinds",
]
