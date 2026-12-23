"""The counters a card's own trigger has put on it at each death since it came
("Whenever one or more creatures die, put a rev counter on this Equipment"), as what
another line of the card counts (QUICK PASS, row :data:`ROW`).

A death of any creature comes on your turn and on the opponent's: one of yours at its
counted share of each (``data/event_rates.json``), one of theirs at the same shares read
from their side. The creatures the card's own arrival kills are counted once more."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import how_many
from mtg_utils._card_ir.crosswalk.reads import iter_typed_nodes, list_field, tag_of

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import ConceptTree

ROW = "R2B.G1.w3"
#: The key of the count, one of ``how_many``'s.
KEY = how_many.NEW + "deaths_since_it_came"


def counts_deaths(tree: ConceptTree) -> bool:
    """Whether a trigger of the card's puts one counter on it whenever creatures die,
    whosever they are and whatever kind."""
    for unit in tree.units:
        watched = getattr(unit.node, "valid_card", None)
        puts = [
            c.node
            for c in unit.effects
            if tag_of(c.node) == "PutCounter"
            and tag_of(getattr(c.node, "target", None)) == "SelfRef"
        ]
        if (
            unit.trigger_event == "dies"
            and puts
            and list_field(watched, "type_filters") == ["Creature"]
            and not list_field(watched, "properties")
            and getattr(watched, "controller", None) not in ("You", "Opponent")
        ):
            return True
    return False


def counted(tree: ConceptTree, unit: str, counts: str) -> str:
    """``counts`` of a line of ``tree``, or :data:`KEY` where what it counts are those
    counters (else ONE, the least any count is)."""
    index = unit.rpartition("|")[-1]
    if counts != how_many.SOME or not index.isdigit() or not counts_deaths(tree):
        return counts
    node = tree.units[int(index)].node
    own = any(tag_of(n) == "CountersOn" for n in iter_typed_nodes(node))
    return KEY if own else counts


def _a_round(turn: int) -> float:
    """How many of the two turns of the round of ``turn`` see a creature die."""
    from mtg_utils._analysis.links.boost_impact import event_rates

    shares = event_rates()["events"]["leaves_creature"]
    turns = [shares["own"]["share"], shares["after"]["share"]]
    none = math.prod(1 - float(row[min(turn, len(row)) - 1]) for row in turns)
    return len(turns) * (1 - none)


def levels(card: dict, board: Board, turn: int) -> how_many.Spread:
    """The counters on ``card`` on own turn ``turn``, over the turns it came on."""
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links.impact import impact

    casts = [(t, share) for t, share in bp.arrival_turns(card, board) if t <= turn]
    whole = math.fsum(share for _t, share in casts)
    if not whole:
        return ((0, 1.0),)
    since = math.fsum(
        share * math.fsum(_a_round(t) for t in range(came, turn))
        for came, share in casts
    )
    killed = impact(card, board, "theirs")[0] / bp.arrived(card, board)
    return bp.split_levels(since / whole + killed)
