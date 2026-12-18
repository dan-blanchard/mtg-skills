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
    LIFTED_STATUS,
    MEASURED_OWN,
    MODE_COST,
    NOT_LIFTED_COST,
    NOT_LIFTED_PERMANENT,
    PROTECTION,
    Curve,
    counter_cost,
    lift,
    lift_cells,
    lifted_casts,
    model_known_answer,
    spells_stopped,
)
from mtg_utils._analysis.links.countering import card_countering_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, counter_input
from mtg_utils.testkit import test_card

_TOL = 1e-5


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


def test_permanent_is_outside_the_tolerance_and_not_lifted():
    """A2.1d: its pieces pool the flash cards with the later deliveries (+25.8%)."""
    rebuilt, measured = model_known_answer("PERMANENT")
    tolerance = counter_input()["meta"]["lift_tolerance"]["per_group_pooled"]
    assert rebuilt / measured - 1 > tolerance
    for board in (BRAWL, COMMANDER):
        got = spells_stopped(test_card("Hope-Ender Coatl"), board)
        assert got.measured.value == got.inferred.value == 0
        assert {w for w, _verb in got.left} == {NOT_LIFTED_PERMANENT}
    assert spells_stopped(test_card("Hope-Ender Coatl"), LIMITED).measured.value > 0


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


# ── the hand values ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "board", "measured", "inferred", "mark"),
    [
        # "Counter target spell." {U}{U}: HARD, its own curve and inflow;
        # Commander lambda 0.853987 / 0.653825 = 1.306141, casts 0.936 of 0.999
        ("Counterspell", COMMANDER, 0.601981, 0.191775, "+1.8%"),
        # Brawl: one opponent, its longer games only (lambda 1.011987)
        (
            "Counterspell",
            BRAWL,
            0.439645,
            0.135546,
            "+1.8%",
        ),  # repinned: Brawl length 8.225 (slice L)
        # "Counter target creature spell." {1}{U}: NARROWED, its own curve;
        # Commander casts 0.9985 of the cap 0.9994, not capped
        ("Essence Scatter", COMMANDER, 0.890602, 0.038530, "+6.2%"),
        (
            "Essence Scatter",
            BRAWL,
            0.627407,
            0.027448,
            "+6.2%",
        ),  # repinned: Brawl length 8.225 (slice L)
        # "Counter target spell unless its controller pays {3}." {1}{U}: SOFT
        # mv 2's supported cell, the cell's inflow (lambda 1.289267)
        ("Mana Leak", COMMANDER, 0.634383, 0.127251, "+6.7%"),
        (
            "Mana Leak",
            BRAWL,
            0.475858,
            0.092809,
            "+6.7%",
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_the_lifted_read_by_hand(name, board, measured, inferred, mark):
    got = spells_stopped(test_card(name), board)
    assert measured - _TOL < got.measured.value < measured + _TOL
    assert inferred - _TOL < got.inferred.value < inferred + _TOL
    assert got.measured.status == got.inferred.status == LIFTED_STATUS
    assert f"lifted: model off by {mark} on limited" in got.measured.why
    assert got.stated.value == 0
    # limited's read is the lift's base, unchanged
    below = spells_stopped(test_card(name), LIMITED).measured.value < got.measured.value
    assert below == (
        board is COMMANDER
    )  # repinned: Brawl length 8.225 (slice L): Brawl's read now falls under limited's


@pytest.mark.parametrize(
    ("name", "measured", "inferred"),
    [
        # lambda with one opponent a round 1.0969 (against 1.3061 with three)
        ("Counterspell", 0.505545, 0.170798),
        # lambda 1.1041 (against 1.3537)
        ("Essence Scatter", 0.726379, 0.032620),
    ],
)
def test_the_lower_end_is_the_one_opponent_reading(name, measured, inferred):
    """The owner's decision 26: beside each lifted part, INFO, the same part with ONE
    opponent a round on the board's own timing (hand values: ``fix-round/
    hand_fix.py``, ``hand-fix.txt``): below the figure on Commander, the figure
    itself where the board has one opponent (Brawl), none where nothing is lifted
    (limited)."""
    card = test_card(name)
    got = spells_stopped(card, COMMANDER)
    assert got.measured.lower_end is not None
    assert got.inferred.lower_end is not None
    assert measured - _TOL < got.measured.lower_end < measured + _TOL
    assert inferred - _TOL < got.inferred.lower_end < inferred + _TOL
    assert got.measured.lower_end < got.measured.value
    assert got.inferred.lower_end < got.inferred.value
    brawl = spells_stopped(card, BRAWL)
    assert brawl.measured.lower_end == brawl.measured.value
    assert brawl.inferred.lower_end == brawl.inferred.value
    limited = spells_stopped(card, LIMITED)
    assert limited.measured.lower_end is limited.inferred.lower_end is None


def test_the_limited_read_is_not_lifted():
    got = spells_stopped(test_card("Counterspell"), LIMITED)
    assert got.measured.status == MEASURED_OWN
    assert not any(m.startswith("lifted") for m in got.measured.why)


# ── what is not lifted, with its word ──────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "feature"),
    [
        # "You may return an Island you control to its owner's hand rather than
        # pay this spell's mana cost."
        ("Daze", "an alternative cost"),
        # "You may sacrifice a nontoken blue creature rather than pay this
        # spell's mana cost."
        ("Flare of Denial", "an alternative cost"),
        # "Foretell {1}{U}"
        ("Saw It Coming", "an alternative cost of fewer mana: foretell"),
        # "This spell costs {2} less to cast if it targets a blue spell."
        ("Mystical Dispute", "a cost reduction of its own"),
    ],
)
def test_a_card_whose_first_castable_turn_is_not_its_mana_value(name, feature):
    card = test_card(name)
    assert cost_feature(card) == feature
    assert spells_stopped(card, LIMITED).measured.value > 0
    for board in (BRAWL, COMMANDER):
        got = spells_stopped(card, board)
        assert got.measured.value == got.inferred.value == 0
        assert {w for w, _verb in got.left} == {NOT_LIFTED_COST}


@pytest.mark.parametrize(
    ("board", "measured", "inferred"),
    [
        # "Spree" + "{1}{U} — Counter target spell." on {U}: the counter mode's
        # whole cost 3, MODAL's inflow at 3 (lambda 1.009570; 1.011738 at its own)
        (BRAWL, 0.305397, 0.110129),  # repinned: Brawl length 8.225 (slice L)
        # lambda 1.402506 (1.357741 at its own inflow: 0.435400 + 0.164932)
        (COMMANDER, 0.435933, 0.162764),
    ],
)
def test_a_spree_counter_is_lifted_at_its_counter_modes_whole_cost(
    board, measured, inferred
):
    """G198 (spree, CR 702.172a: the mode's cost is an additional cost): the copies
    become castable as a counter at the mode's whole cost, read by structure
    (``card_modal_mode_costs``); the lift reads its group's inflow there, its casts
    still its own. Hand values: ``fix-round/hand_fix.py``, ``hand-fix.txt``."""
    card = test_card("Three Steps Ahead")
    (link,) = [link for link in card_countering_links(card) if link.mode is not None]
    assert counter_cost(card, link) == 3
    assert cost_feature(card) == ""
    got = spells_stopped(card, board)
    assert measured - _TOL < got.measured.value < measured + _TOL
    assert inferred - _TOL < got.inferred.value < inferred + _TOL
    assert f"{MODE_COST}: 3" in got.measured.why
    limited = spells_stopped(card, LIMITED)
    assert 0.320680 - _TOL < limited.measured.value < 0.320680 + _TOL
    assert not any(m.startswith(MODE_COST) for m in limited.measured.why)


@pytest.mark.parametrize("name", ["Counterspell", "Counterflux", "Mana Leak"])
def test_no_cost_feature(name):
    """Counterflux's overload costs more than its mana value."""
    assert cost_feature(test_card(name)) == ""


@pytest.mark.parametrize("board", [BRAWL, COMMANDER])
def test_ward_stays_protection(board):
    # "Ward {2}" (CR 702.21a)
    got = spells_stopped(test_card("Tolarian Terror"), board)
    assert got.measured.value == got.inferred.value == 0
    assert {w for w, _verb in got.left} == {PROTECTION}


# ── the cap (mechanics only) ──────────────────────────────────────────────────


def test_the_cap_scales_both_terms_down_together():
    """Casts past ``1 - never_castable`` scale down together, their ratio kept."""
    turns = {str(t): 0.5 for t in range(1, 3)}
    curve = Curve(turns, {"1": 0.1}, "own", MEASURED_OWN, (), turns, 0.2)
    opp, own, capped = lifted_casts("HARD", curve, COMMANDER)
    assert capped
    assert 0.8 - _TOL < opp + own < 0.8 + _TOL
    ratio = 1.0 * lift("HARD", curve, COMMANDER) / 0.1
    assert ratio - _TOL < opp / own < ratio + _TOL
    assert not lifted_casts("HARD", Curve({}, {}, "own", MEASURED_OWN), COMMANDER)[2]
