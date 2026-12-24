"""A static or a one-turn cut of your spells by a COUNT ("cost {1} less for each ...",
"cost {X} less, where X is ..."): the levels the count stands at over the turns the card
is out, each read as the fixed cut of that size (``cost_impact``; QUICK PASS, row
:data:`ROW`).

What answers for the count: the card's own printed power; your speed, one more for
each own turn since it came that an opponent lost life (the counted share by turn, CR
702.179); your creatures of a power or more, itself among them; the power of the
creature it is attached to, where you have one; a gain of life on your turn, at its
counted rate; a loss of life of yours, seldom; the cards an opponent drew, one on
their own turn, which its player waits for; and ONE for any other, the least the count
is worth once it counts at all."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import replace
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import having, how_many, turn_events
from mtg_utils._analysis.links import quick_pass as qp

if TYPE_CHECKING:
    from collections.abc import Callable

    from mtg_utils._analysis.links.cost_changes import CostLink
    from mtg_utils._analysis.links.impact import Board

#: The table's row.
ROW = "R2C.G1.w3"
_POWER_AT_LEAST = "ObjectCount:You:Creature:Power:GE:"
_FIRST_OF_A_TURN = "NthSpellThisTurn"
#: The table's row of a spell of your hand cast for nothing
#: (``cost_changes.WHOLE_COST``).
FREE_ROW = "R2C.free.e9"
_WHOLE_COST = "ManaCost"
_TWO_COLOURS = "AnyOf"


def is_read(link: CostLink) -> bool:
    """Whether ``link`` is a cut of your spells by a count this module reads."""
    return (
        bool(link.counts)
        and link.amount_kind == "counted"
        and (
            link.direction == "reduce"
            and link.whose == "yours"
            and link.what == "spells"
        )
    )


def is_free(link: CostLink) -> bool:
    """Whether ``link`` lets spells of the hand be cast without paying their cost."""
    return link.counts == _WHOLE_COST


def freed(link: CostLink) -> CostLink:
    """A free cast as the greatest cut your casts were measured for (LOW: the coloured
    mana, and a cost past that cut, are saved too)."""
    from mtg_utils._analysis.links.cost_impact import own_cast_rates_input

    return at(link, max(own_cast_rates_input()["meta"]["saves"]))


def at(link: CostLink, level: int) -> CostLink:
    """``link`` as the fixed cut it is where the count stands at ``level``: each one of
    it cuts the printed amount or its coloured symbols (reads both as mana). The first
    spell of a turn is read as every spell of the kind (two of a kind in one turn are
    few), and "black and/or red" as every spell: the card's own two colours."""
    dropped = {_FIRST_OF_A_TURN, _TWO_COLOURS}
    return replace(
        link,
        amount=level * (int(link.amount or 0) or len(link.shards) or 1),
        amount_kind="fixed",
        counts="",
        shards=(),
        narrowed=tuple(t for t in link.narrowed if t not in dropped),
        conditional=link.conditional and link.condition != _FIRST_OF_A_TURN,
    )


def levels(card: dict, link: CostLink, board: Board) -> dict[int, float]:
    """The share of the card's turns out the count of ``link`` stands at each number,
    capped at the greatest cut the casts were measured for (LOW past it)."""
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links.cost_impact import own_cast_rates_input

    count = _counter(card, link.counts, board)
    top = max(own_cast_rates_input()["meta"]["saves"])
    top //= at(link, 1).amount or 1
    out: dict[int, float] = defaultdict(float)
    whole = 0.0
    for cast, stay in bp.profiles(card, board):
        for turn, weight in stay:
            whole += weight
            for number, share in count(cast, turn):
                out[min(number, top)] += weight * share
    return {n: share / whole for n, share in sorted(out.items())} if whole else {}


def _counter(
    card: dict, counts: str, board: Board
) -> Callable[[int, int], how_many.Spread]:
    """The count's levels on own turn ``turn`` of a copy cast on ``cast``."""
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links.impact import _figure

    def sometimes(share: float) -> how_many.Spread:
        return ((0, 1 - share), (1, share))

    if counts == "Power":
        own = bp.card_body(card).power or 0
        return lambda _cast, _turn: ((own, 1.0),)
    if counts == "Speed":
        return lambda cast, turn: bp.split_levels(_speed(cast, turn, board))
    if counts.startswith(_POWER_AT_LEAST):
        bar = int(counts.removeprefix(_POWER_AT_LEAST))
        own = (bp.card_body(card).power or 0) >= bar
        share = 1 - board.power_at_most[min(bar, len(board.power_at_most)) - 1]
        return lambda _cast, turn: bp.split_levels(own + share * _others(board, turn))
    if counts == "PropertyAggregate:Sum:Power":  # of the creature it is attached to
        return lambda _cast, turn: tuple(
            (level, share * worn)
            for level, share in bp.split_levels(board.mean_power())
            for worn in (board.at_least("yours", 1, turn),)
        )
    if counts == "LifeGained":
        return lambda _cast, turn: sometimes(_gain(turn))
    if counts == "LifeLost":
        return lambda _cast, _turn: sometimes(qp.step("seldom"))
    if counts == "CardsDrawnThisTurn":
        waits = float(_figure("condition", "value"))
        return lambda _cast, _turn: sometimes(waits)
    return lambda _cast, _turn: ((1, 1.0),)


def _speed(cast: int, turn: int, board: Board) -> float:
    """Your speed as you cast spells on own turn ``turn``: ONE as the card comes and one
    more for each earlier turn of yours an opponent lost life (never past the greatest
    cut read, which is the greatest speed too)."""
    return 1 + math.fsum(how_many.their_loss(1, board, t) for t in range(cast, turn))


def _others(board: Board, turn: int) -> float:
    """Your creatures beside the card itself on own turn ``turn``."""
    spread = board.spread("yours", turn, out=True)
    return math.fsum((n - 1) * share for n, share in spread if n)


def _gain(turn: int) -> float:
    """How often you gain life on own turn ``turn``."""
    return turn_events.per_turn(having.GAINED, turn)
