"""The shapes phase v0.148.0 renamed that no record can be written back to (the old
tag is gone from the mirror, so the strict load refuses it): each is learned by one
shared read. "Each other player" is in ``test_twohg_scan``, the reads' one user that
tells it from "each opponent"; what is written back is in ``test_shape_compat``."""

from __future__ import annotations

import pytest

from mtg_utils._card_ir.crosswalk import (
    PAID_LAND,
    could_produce,
    damage_from_toughness,
    life_gained_by,
    of_different_controllers,
    quantity_scope,
    tag_of,
)
from mtg_utils._card_ir.crosswalk.reads import unpreventable
from mtg_utils._card_ir.trees import _committed_schema, face_tree
from mtg_utils.testkit import test_phase_records


def _nodes(name: str) -> list:
    schema = _committed_schema()
    assert schema is not None
    trees = [face_tree(r, schema, oracle_id="") for r in test_phase_records(name)]
    return [n for t in trees if t is not None for n in t.iter_typed()]


@pytest.mark.parametrize(
    ("name", "whose"),
    [
        ("Reflecting Pool", "you"),  # "any type that a land you control could produce"
        ("Exotic Orchard", "opponents"),  # "… a land an opponent controls …"
        ("Squandered Resources", PAID_LAND),  # "… the sacrificed land could produce"
        ("Arcane Signet", None),  # "any color in your commander's color identity"
    ],
)
def test_whose_lands_could_produce_it(name, whose):
    (mana,) = [n for n in _nodes(name) if tag_of(n) == "Mana"]
    assert could_produce(mana) == whose


def test_life_gained_this_turn_names_its_player():
    """ "Add an amount of {C} equal to the amount of life you gained this turn"."""
    counts = [n for n in _nodes("Accomplished Alchemist") if life_gained_by(n)]
    assert counts
    assert {quantity_scope(n) for n in counts} == {"you"}


def test_damage_from_toughness():
    """Doran's creatures assign damage by toughness; Loot, the Anomaly names none."""
    assert any(damage_from_toughness(n) for n in _nodes("Doran, the Siege Tower"))
    loot = _nodes("Loot, the Anomaly")
    assert any(tag_of(n) == "AssignDamageFrom" for n in loot)
    assert not any(damage_from_toughness(n) for n in loot)


@pytest.mark.parametrize(
    ("name", "different"),
    [
        ("Run Away Together", True),  # "controlled by different players"
        ("Barrin's Spite", False),  # "controlled by the same player"
    ],
)
def test_targets_of_different_controllers(name, different):
    held = [getattr(n, "target_constraints", None) for n in _nodes(name)]
    rules = [rule for h in held if isinstance(h, list) for rule in h]
    assert rules
    assert any(of_different_controllers(rule) for rule in rules) is different


def test_a_static_that_disables_prevention():
    """ "Combat damage that would be dealt by creatures you control can't be
    prevented" (Questing Beast) is a static's mode."""
    assert any(unpreventable(n) for n in _nodes("Questing Beast"))
    assert not any(unpreventable(n) for n in _nodes("Doran, the Siege Tower"))
