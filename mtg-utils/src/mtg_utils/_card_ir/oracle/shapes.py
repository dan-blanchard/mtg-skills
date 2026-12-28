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
        at="subject",
        node={"type": "EventTarget"},
        phase="ObjectScope::EventTarget, crates/phase-ast/src/types/ability.rs",
        card="Henry Wu, InGen Geneticist",
    ),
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
    Shape(
        at="replacement",
        node={
            "event": "AddCounter",
            "execute": None,
            "mode": {"type": "Mandatory"},
            "valid_card": None,
            "description": None,
            "condition": None,
            "quantity_modification": {"type": "Plus", "value": 1},
            "counter_match": {"type": "OfType", "data": "P1P1"},
            "valid_player": "You",
            "counter_replacement_subject": "Actor",
        },
        # a line of a card has counter_match, valid_player and
        # counter_replacement_subject: none an effect sets up for a while
        phase="Effect::AddTargetReplacement, crates/phase-ast/src/types/ability.rs",
        card="Prairie Dog",
    ),
    Shape(
        at="conditions",
        node={"type": "RevealedHasCardType", "card_types": ["Land"]},
        # no card of phase's has it inside an Or
        phase="AbilityCondition::RevealedHasCardType, "
        "crates/phase-ast/src/types/ability.rs",
        card="Invasion of Pyrulea",
    ),
    Shape(
        at="sub_ability",
        # phase's records have it on the branches of a choice (Bribe Taker)
        node={
            "kind": "Spell",
            "effect": {
                "type": "PutCounter",
                "counter_type": "P1P1",
                "count": {"type": "Fixed", "value": 1},
                "target": {"type": "ParentTarget"},
            },
            "cost": None,
            "sub_ability": None,
            "duration": None,
            "description": None,
            "target_prompt": None,
            "condition": None,
            "optional_targeting": False,
            "optional": False,
            "forward_result": False,
            "iteration_kind_binding": {"type": "RebindToIteratedKind"},
        },
        phase="AbilityDefinition::iteration_kind_binding, "
        "crates/phase-ast/src/types/ability.rs",
        card="Exotic Pets",
    ),
)
