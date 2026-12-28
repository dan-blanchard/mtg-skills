"""OUR SLOTS: the facts cards print that phase's type definitions have no place for.

A row a slot: its name, the nodes our rules write, and how phase's records are searched
for it. It reads no card and writes nothing. The long texts of each slot, as phase would
declare it, stand under its name on the page
``docs/plans/phase-upstream-issues/our-own-slots.md``; a test holds the two together.
``mirror/build.py`` reads the nodes beside phase's records, and stops when a search
finds one there: then phase says it itself, the rule writes phase's form and the row
goes.

After a change here: ``build-card-ir-substrate``.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Node:
    """``node`` as it stands under the field ``at``: a whole example, one for every
    field it is written under. A bare word has none, the mirror takes any word."""

    at: str
    node: dict


@dataclass(frozen=True)
class Look:
    """One search for a slot in phase's records. ``says`` alone: the name anywhere, as a
    tag, a key or a bare word. ``at``: only under that field, and ``of``: only on a node
    with that tag or under that key. Without ``says`` the field itself is looked for,
    and with ``holds_node`` a node in it, where phase has a number or a bare word."""

    says: str = ""
    at: str = ""
    of: str = ""
    holds_node: bool = False


@dataclass(frozen=True)
class Slot:
    name: str
    looks: tuple[Look, ...]
    nodes: tuple[Node, ...] = ()


def _deed(kind: str, *nodes: Node) -> Slot:
    """A deed of a player's: counted, asked of an instruction, or an event's."""
    return Slot(
        name=f"PlayerActionKind::{kind}",
        looks=(
            Look(says=kind, at="action", of="PlayerActionsThisTurn"),
            Look(says=kind, at="action", of="PerformedActionThisWay"),
            Look(says=kind, at="player_actions"),
        ),
        nodes=nodes,
    )


SLOTS: tuple[Slot, ...] = (
    Slot(
        name="QuantityRef::DevouredCount",
        looks=(Look(says="DevouredCount"),),
        nodes=(
            Node(at="qty", node={"type": "DevouredCount"}),
            Node(
                at="qty",
                node={
                    "type": "DevouredCount",
                    "filter": {
                        "type": "Typed",
                        "type_filters": [{"Subtype": "Goblin"}],
                        "controller": None,
                        "properties": [],
                    },
                },
            ),
        ),
    ),
    Slot(
        name="QuantityRef::BattlefieldEntriesThisTurn.window",
        looks=(Look(at="window", of="BattlefieldEntriesThisTurn"),),
        nodes=(
            Node(
                at="qty",
                node={
                    "type": "BattlefieldEntriesThisTurn",
                    "player": {"type": "Controller"},
                    "filter": {
                        "type": "Typed",
                        "type_filters": ["Creature"],
                        "controller": None,
                        "properties": [{"type": "Another"}],
                    },
                    "window": "LastTurn",
                },
            ),
        ),
    ),
    Slot(
        name="CombatRelationSubject::AnyMatching",
        looks=(Look(says="AnyMatching"),),
        nodes=(
            Node(
                at="properties",
                node={
                    "type": "CombatRelation",
                    "relation": {
                        "BlockPairing": {"direction": "Either", "scope": "ThisTurn"}
                    },
                    "subject": {
                        "AnyMatching": {
                            "type": "Typed",
                            "type_filters": [{"Subtype": "Zombie"}],
                            "controller": None,
                            "properties": [],
                        }
                    },
                },
            ),
        ),
    ),
    Slot(
        name="CastVariantPaid::Madness",
        looks=(
            Look(says="Madness", at="variant", of="CastVariantPaid"),
            Look(says="Madness", at="variant", of="CastVariantPaidPersistent"),
            Look(says="Madness", at="variant", of="CastVariantPaidInstead"),
        ),
    ),
    Slot(
        name="FilterProp::DoubleFaced",
        looks=(Look(says="DoubleFaced"),),
        nodes=(
            Node(at="properties", node={"type": "DoubleFaced"}),
            Node(
                at="conditions",
                node={
                    "type": "RevealedHasCardType",
                    "card_types": [],
                    "additional_filter": {"type": "DoubleFaced"},
                },
            ),
        ),
    ),
    Slot(
        name="Effect::LookAtFaceDown",
        looks=(Look(says="LookAtFaceDown"),),
        nodes=(
            Node(
                at="effect",
                node={
                    "type": "LookAtFaceDown",
                    "target": {
                        "type": "Typed",
                        "type_filters": ["Creature"],
                        "controller": None,
                        "properties": [{"type": "FaceDown"}],
                    },
                },
            ),
        ),
    ),
    Slot(
        name="QuantityRef::UnlockedDoorCount",
        looks=(Look(says="UnlockedDoorCount"),),
        nodes=(
            Node(
                at="qty",
                node={
                    "type": "UnlockedDoorCount",
                    "filter": {
                        "type": "Typed",
                        "type_filters": [{"Subtype": "Room"}],
                        "controller": "You",
                        "properties": [],
                    },
                },
            ),
        ),
    ),
    _deed("VisitAttraction"),
    _deed(
        "TapLandForMana",
        Node(
            at="attr",
            node={
                "type": "PlayerActionsThisTurn",
                "player": {"type": "ScopedPlayer"},
                "action": "TapLandForMana",
            },
        ),
    ),
    _deed("TurnFaceUp"),
    Slot(
        name="TurnWindow::SinceYourLastTurnEnded",
        looks=(Look(says="SinceYourLastTurnEnded"),),
    ),
    Slot(
        name="TurnWindow::SinceYourLastTurnBegan",
        looks=(Look(says="SinceYourLastTurnBegan"),),
    ),
    Slot(
        name="TriggerDefinition.tap_cause",
        looks=(Look(at="tap_cause", holds_node=True),),
        nodes=(
            Node(
                at="triggers",
                node={
                    "mode": "Taps",
                    "execute": None,
                    "valid_card": {"type": "SelfRef"},
                    "origin": None,
                    "destination": None,
                    "trigger_zones": ["Battlefield"],
                    "phase": None,
                    "optional": False,
                    "damage_kind": "Any",
                    "secondary": False,
                    "valid_target": None,
                    "valid_source": None,
                    "description": None,
                    "constraint": None,
                    "condition": None,
                    "batched": False,
                    "tap_cause": {
                        "type": "CostPayment",
                        "kind": {"type": "TapCreatures", "origin": "Teamwork"},
                    },
                },
            ),
        ),
    ),
    Slot(
        name="FilterProp::AttackedThisTurn.attacked",
        looks=(Look(at="attacked", of="AttackedThisTurn"),),
        nodes=(
            Node(
                at="properties",
                node={"type": "AttackedThisTurn", "attacked": "Battle"},
            ),
        ),
    ),
    Slot(
        name="FilterProp::ActivatedThisTurn",
        looks=(Look(says="ActivatedThisTurn"),),
        nodes=(Node(at="properties", node={"type": "ActivatedThisTurn"}),),
    ),
    Slot(
        name="FilterProp::Attacking.attacked",
        looks=(Look(at="attacked", of="Attacking"),),
        nodes=(
            Node(at="properties", node={"type": "Attacking", "attacked": "Battle"}),
        ),
    ),
    Slot(
        name="TriggerCondition::SourceIsSolved",
        looks=(
            Look(says="SourceIsSolved", at="condition", of="triggers"),
            Look(says="SourceIsSolved", at="condition", of="trigger"),
        ),
        # the same node is phase's own on a static ability since its main of 2026-12-26
        # (#12853); v0.148.0 has it nowhere, and the mirror learns both from this one
        nodes=(Node(at="condition", node={"type": "SourceIsSolved"}),),
    ),
    Slot(
        name="TriggerCondition::FirstTimeObjectCountersAddedThisTurn.counters",
        looks=(Look(at="counters", of="FirstTimeObjectCountersAddedThisTurn"),),
        nodes=(
            Node(
                at="condition",
                node={
                    "type": "FirstTimeObjectCountersAddedThisTurn",
                    "counters": {"type": "OfType", "data": "P1P1"},
                },
            ),
        ),
    ),
    # its one card stays unread, nothing writes it yet
    Slot(name="TurnWindow::OwnLastTurn", looks=(Look(says="OwnLastTurn"),)),
    Slot(
        name="WardCost::NonMana",
        looks=(Look(says="NonMana", at="Ward"),),
        nodes=(
            Node(
                at="Ward",
                node={
                    "type": "NonMana",
                    "data": {
                        "type": "OneOf",
                        "costs": [
                            {
                                "type": "Discard",
                                "count": {"type": "Fixed", "value": 1},
                                "filter": None,
                                "random": False,
                                "self_ref": False,
                            },
                            {
                                "type": "Mana",
                                "cost": {"type": "Cost", "shards": [], "generic": 2},
                            },
                        ],
                    },
                },
            ),
            Node(
                at="Ward",
                node={
                    "type": "NonMana",
                    "data": {"type": "CollectEvidence", "amount": 4},
                },
            ),
        ),
    ),
    # phase has the pair of Mana and NonMana on ten keywords, and a bare mana cost here
    Slot(
        name="Keyword::Warp.NonMana",
        looks=(Look(says="NonMana", at="Warp"),),
        nodes=(
            Node(
                at="Warp",
                node={
                    "type": "NonMana",
                    "data": {
                        "type": "Composite",
                        "costs": [
                            {
                                "type": "Mana",
                                "cost": {
                                    "type": "Cost",
                                    "shards": ["Black"],
                                    "generic": 0,
                                },
                            },
                            {
                                "type": "PayLife",
                                "amount": {"type": "Fixed", "value": 2},
                            },
                        ],
                    },
                },
            ),
        ),
    ),
    Slot(
        name="CostReduction.shards_per",
        looks=(Look(at="shards_per"),),
        nodes=(
            Node(
                at="cost_reduction",
                node={
                    "amount_per": 4,
                    "shards_per": ["Black"],
                    "count": {"type": "Fixed", "value": 1},
                    "condition": {
                        "type": "QuantityComparison",
                        "lhs": {
                            "type": "Ref",
                            "qty": {
                                "type": "CardsDrawnThisTurn",
                                "player": {"type": "Controller"},
                            },
                        },
                        "comparator": "GE",
                        "rhs": {"type": "Fixed", "value": 3},
                    },
                },
            ),
        ),
    ),
    Slot(
        name="StaticMode::ActivateAsThoughUnactivated",
        looks=(Look(says="ActivateAsThoughUnactivated"),),
        nodes=(
            Node(
                at="mode",
                node={"ActivateAsThoughUnactivated": {"tag": {"type": "Exhaust"}}},
            ),
        ),
    ),
    Slot(
        name="QuantityRef::AbilitiesActivatedThisTurn",
        looks=(Look(says="AbilitiesActivatedThisTurn"),),
        nodes=(
            Node(
                at="qty",
                node={
                    "type": "AbilitiesActivatedThisTurn",
                    "player": {"type": "Controller"},
                    "tag": {"type": "Exhaust"},
                },
            ),
        ),
    ),
)

#: The instructions among them. A table that classes every effect of phase's
#: (``mirror.EFFECT_VARIANTS``) classes these beside them.
OUR_EFFECTS: frozenset[str] = frozenset(
    node.node["type"] for slot in SLOTS for node in slot.nodes if node.at == "effect"
)
