"""The counterspell number LIFTED to Brawl and Commander (ADR-0070's amendment "the
counterspell number lifted"; the design ``drafts/design-counter-and-arrivals-numbers.md``
A2.1, A2.1b, A2.1d, slice C2): limited's read times the model's ratio of a board to
limited, for the groups whose model meets its known answer. Real cards only
(``mtg_utils.testkit``); every value through the public ``spells_stopped`` on the real
boards, inside a two-sided range around a value computed by hand from the inputs file
and the boards' reaches alone (``~/mtg/tuner-work/cause-graph/impact/counter-number-c2/
hand_lift.py``, ``hand-lift.txt``)."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.cast_turn import cost_feature
from mtg_utils._analysis.links.counter_impact import (
    lift_cells,
    model_known_answer,
)
from mtg_utils._analysis.links.impact import counter_input
from mtg_utils.testkit import test_card

# ── the model's known answer on its own ground ────────────────────────────────


@pytest.mark.parametrize(
    ("group", "rebuilt", "measured"),
    [
        # without mv 4's cell, Brush Off's and Out of Air's cost reductions
        # (with it 0.602709 / 0.596696, +1.0%: the builder's of slice C1,
        # known-answer-4-candidates.txt)
        ("HARD", 0.609885, 0.598966),
        # the faces fix moved NARROWED's pooled curve (0.6195 before it)
        ("NARROWED", 0.665017, 0.625952),
        # C1's 0.6665 / 0.6244
        ("SOFT", 0.666492, 0.624410),
        # without Artistic Refusal's convoke cell (A2.1d; -12.1% with it)
        ("MODAL", 0.523432, 0.536204),
    ],
)
def test_the_models_known_answer_pooled_by_group(group, rebuilt, measured):
    got_rebuilt, got_measured = model_known_answer(group)
    assert rebuilt - 1e-4 < got_rebuilt < rebuilt + 1e-4
    assert measured - 1e-4 < got_measured < measured + 1e-4
    tolerance = counter_input()["meta"]["lift_tolerance"]["per_group_pooled"]
    assert abs(got_rebuilt / got_measured - 1) <= tolerance


def test_permanent_is_outside_the_tolerance():
    """A2.1d: its pieces pool the flash cards with the later deliveries (+25.8%)."""
    rebuilt, measured = model_known_answer("PERMANENT")
    tolerance = counter_input()["meta"]["lift_tolerance"]["per_group_pooled"]
    assert rebuilt / measured - 1 > tolerance


@pytest.mark.parametrize(
    ("group", "name", "feature"),
    [
        # "Convoke": MODAL mv 6's one card
        ("MODAL", "Artistic Refusal", "paid by other means: convoke"),
        # "This spell costs {1}{U} less to cast if it targets an instant or
        # sorcery spell.": HARD mv 4's two cards
        ("HARD", "Brush Off", "a cost reduction of its own"),
        # "This spell costs {2} less to cast if it targets a creature spell."
        ("HARD", "Out of Air", "a cost reduction of its own"),
    ],
)
def test_a_left_out_cell_is_its_cost_feature_cards(group, name, feature):
    """The known answer leaves out a cell every card of which is a not-lifted one,
    and no other (the design's A2.1d)."""
    left = lift_cells()["left_out"]
    assert {(g, len(cells)) for g, cells in left.items()} == {("MODAL", 1), ("HARD", 1)}
    ((mv, cell),) = left[group].items()
    assert name in cell["cards"]
    assert counter_input()["groups"][group]["by_mv"][mv]["cards"] == len(cell["cards"])
    assert cost_feature(test_card(name)) == feature


def test_the_lift_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/counter_lift.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "e083857b8c3de91992a03b4367848fdd477b627779e88f040970b594352e6430"
    )
