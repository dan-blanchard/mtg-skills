"""OUR SHAPES: the nodes our rules write that no record of phase's shows yet.

The mirror a record is loaded into is generated from phase's own records
(``mirror/build.py``). A node phase's TYPES allow and none of its cards has would be
refused there, and the card would lose its whole tree. Each such node stands here once,
as an example in the place it is written, with the phase type it is of. A fact phase's
types have no place for is no shape: those stand in ``oracle/slots.py``.
``mirror/build.py`` reads the examples beside phase's records; it stops when phase
writes a shape itself, so that it goes. ``test_oracle_shapes.py`` fails for a shape no
real card's record uses.

After a change here: ``build-card-ir-substrate``.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Shape:
    """``node`` as it stands under the field ``at``; ``phase``: the type that allows it
    and its file; ``card``: one that needs it."""

    at: str
    node: dict
    phase: str
    card: str


SHAPES: tuple[Shape, ...] = (
    Shape(
        at="conditions",
        node={
            "type": "HasCounters",
            "counters": {"type": "OfType", "data": "flying"},
            "minimum": 0,
            "maximum": 0,
        },
        phase="TriggerCondition::HasCounters { counters, minimum, maximum }, "
        "crates/phase-ast/src/types/ability.rs; inside And { conditions } no card of "
        "phase's has a maximum",
        card="Inventive Wingsmith",
    ),
    Shape(
        at="filters",
        node={"type": "LastRevealed"},
        phase="TargetFilter::LastRevealed, crates/phase-ast/src/types/ability.rs; "
        "inside And { filters }, among the cards shown and of a kind, no card of "
        "phase's has it",
        card="Niv-Mizzet Reborn",
    ),
)
