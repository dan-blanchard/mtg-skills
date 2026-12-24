"""The shapes phase v0.148.0 renamed that no record can be written back to (the old
tag is gone from the mirror, so the strict load refuses it): each is learned by one
shared read. "Each other player" is in ``test_twohg_scan``, the reads' one user that
tells it from "each opponent"; what is written back is in ``test_shape_compat``."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links.impact import BOARDS, impact
from mtg_utils._card_ir.crosswalk import (
    PAID_LAND,
    could_produce,
    damage_from_toughness,
    life_gained_by,
    of_different_controllers,
    quantity_scope,
    tag_of,
)
from mtg_utils._card_ir.crosswalk.reads import filter_can_name_creature, unpreventable
from mtg_utils._card_ir.trees import _committed_schema, face_tree
from mtg_utils.testkit import test_card, test_phase_records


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


def _filters(name: str, tag: str) -> list:
    """The card's filters of one tag, a condition of the same name left out."""
    held = {"And": "filters", "Not": "filter"}[tag]
    return [n for n in _nodes(name) if tag_of(n) == tag and hasattr(n, held)]


def _names_a_creature(filt: object) -> bool | None:
    return filter_can_name_creature(filt, self_is_creature=False)


def test_a_creature_you_dont_control_is_a_creature():
    """ "each player chooses a creature you don't control" (Sadistic Shell Game): the
    Creature type beside ``Not`` your permanents, an arm that says nothing alone."""
    (both,) = _filters("Sadistic Shell Game", "And")
    assert [_names_a_creature(arm) for arm in both.filters] == [True, None]
    assert _names_a_creature(both) is True


# invariant: a wider reading of the arms would have moved seven copies of a card in exile
def test_a_card_exiled_with_the_source_is_no_creature_on_the_battlefield():
    """ "Put a creature card exiled this way onto the battlefield" (Anzrag's Rampage): the
    Creature type beside an arm that places the card in exile is left to the caller."""
    (exiled,) = _filters("Anzrag's Rampage", "And")
    assert _names_a_creature(exiled) is None


@pytest.mark.parametrize("board", BOARDS.values(), ids=BOARDS)
def test_a_chosen_creature_you_dont_control_is_removal(board):
    """ "Destroy the chosen creatures" (Sadistic Shell Game) is a sorcery's kill for five
    mana: a little less often cast than Path of Peace's for four."""
    plain, _ = impact(test_card("Path of Peace"), board, "theirs")
    chosen, _ = impact(test_card("Sadistic Shell Game"), board, "theirs")
    assert 0.85 * plain < chosen < plain


def test_what_a_not_leaves_out():
    """ "the rest" beside "all creature cards revealed this way" (Garruk, Caller of
    Beasts) is no creature, so a permanent that is ``Not`` a creature is none either;
    "creatures you control" left out (Champion of Lambholt) leaves the others'."""
    (rest,) = _filters("Garruk, Caller of Beasts", "Not")
    assert _names_a_creature(rest) is False
    (both,) = _filters("Sadistic Shell Game", "And")
    permanent = replace(both.filters[0], type_filters=["Permanent"])
    assert _names_a_creature(replace(both, filters=[permanent, rest])) is False
    (others,) = _filters("Champion of Lambholt", "Not")
    assert _names_a_creature(others) is None
