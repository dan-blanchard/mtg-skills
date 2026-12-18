"""`slice-kit repin` through a helper: a parametrized value asserted by a module-level
helper that is a pure comparison of its two arguments (tiny fake repos made here)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from mtg_utils._slice_kit import isolation, repin

REPO = Path(__file__).resolve().parents[2]
MARK = "repinned: board input moved"

HELPER_TESTS = '''
import pytest


def _between(value: float, hand: float) -> bool:
    """Inside 1% either side of the hand value."""
    return hand * 0.99 < value < hand * 1.01


def _sorted_between(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.995, hand * 1.005))
    return lo < value < hi


def _lookup(value, hand):
    return TABLE[hand] == value


TABLE = {1.0: 1.0}


def _all_between(got, hand):
    return all(_between(v, h) for v, h in zip(_events(got), hand, strict=True))


def _events(got):
    return got["kills"], got["kept"]


def _board_value(board):
    return {"limited": 6.7865, "brawl": 5.5}[board]


def _hand():
    return 2.0 * 1.25


@pytest.mark.parametrize(("board", "hand"), [("limited", 6.7865), ("brawl", 5.1859)])
def test_scalar_rows(board, hand):
    assert _between(_board_value(board), hand)


@pytest.mark.parametrize(("board", "hand"), [("brawl", (0.0958, 0.2075, 0.6824))])
def test_tuple_index(board, hand):
    assert _between(0.1, hand[0])
    assert _between(0.25, hand[1])
    assert _between(0.7, hand[2])


@pytest.mark.parametrize("unit", [2.0])
def test_factor_agrees(unit):
    assert _between(2.5, unit)
    assert _between(7.5, 3 * unit)


@pytest.mark.parametrize("unit", [2.0])
def test_factor_disagrees(unit):
    assert _between(2.5, unit)
    assert _between(9.0, 3 * unit)


@pytest.mark.parametrize("unit", [2.0])
def test_factor_alone(unit):
    assert _between(8.4, unit * 4)


@pytest.mark.parametrize(("board", "hand"), [("limited", 1.0), ("brawl", 1.0)])
def test_shared_with_a_passing_case(board, hand):
    assert _between({"limited": 1.0, "brawl": 3.0}[board], hand)


def test_negative_and_sorted():
    assert _sorted_between(-0.02, -0.0061)


def test_inline_literal_keeps_its_decimals():
    assert _between(4.123456, 3.9)


@pytest.mark.parametrize("hand", [(0.5, 0.25)])
def test_composite(hand):
    assert _all_between({"kills": 0.6, "kept": 0.25}, hand)


def test_scaled_literal():
    assert 2.5 * 0.99 < 3.0 < 2.5 * 1.01


@pytest.mark.parametrize("hand", [(1.0, 2.0)])
def test_scaled_loop_element(hand):
    for name, value in zip(("a", "b"), hand, strict=True):
        assert value * 0.995 < {"a": 1.0, "b": 2.5}[name] < value * 1.005


def test_expression_is_listed():
    assert _between(9.0, _hand())


def test_impure_helper_is_listed():
    assert _lookup(2.0, 1.0)


def test_passes():
    assert _between(1.0, 1.0)
'''


@pytest.fixture(autouse=True)
def _own_pytest(monkeypatch):
    monkeypatch.setattr(isolation, "PYTEST_OVERRIDE", [sys.executable, "-m", "pytest"])


def _run(tmp_path, text=HELPER_TESTS, rounds=3, *, dry_run=False):
    wt = tmp_path / "wt"
    (wt / "tests/mtg-utils").mkdir(parents=True)
    (wt / "mtg-utils").mkdir()
    (wt / "tests/mtg-utils/test_h.py").write_text(text)
    table = tmp_path / "t.tsv"
    repin.repin(
        REPO,
        str(wt),
        MARK,
        only=("test_h.py",),
        dry_run=dry_run,
        rounds=rounds,
        table=str(table),
        say=lambda _m: None,
    )
    new = (wt / "tests/mtg-utils/test_h.py").read_text()
    rows = [r.split("\t") for r in table.read_text().splitlines()[1:]]
    listed = {r[1]: r[-1] for r in rows if r[0] == "LISTED"}
    done = {r[1]: (r[4], r[5]) for r in rows if r[0] != "LISTED"}
    return new, listed, done


def test_a_scalar_row_is_rewritten_and_a_passing_row_is_untouched(tmp_path):
    new, _listed, done = _run(tmp_path)
    # the failing row: the helper's actual argument, the literal's 4 decimals kept
    assert f'("brawl", 5.5000)])  # {MARK}' in new
    assert done["test_scalar_rows[brawl-5.1859]"] == ("5.1859", "5.5000")
    # the passing row is not touched
    assert '("limited", 6.7865)' in new
    assert "test_scalar_rows[limited-6.7865]" not in done


def test_a_tuple_element_is_rewritten_by_the_subscript_the_call_used(tmp_path):
    new, _listed, _done = _run(tmp_path)
    row = next(ln for ln in new.splitlines() if '"brawl", (0.' in ln)
    # each element by its own index (one per round), each keeping its 4 decimals
    assert "(0.1000, 0.2500, 0.7000)" in row
    assert MARK in row


def test_an_expression_of_one_parameter_sets_the_parameter_from_the_actual(tmp_path):
    new, _listed, done = _run(tmp_path)
    # 3 * unit with 7.5 and the plain unit with 2.5 agree: unit = 2.5, one decimal kept
    assert (
        f'@pytest.mark.parametrize("unit", [2.5])  # {MARK}\ndef test_factor_agrees'
        in new
    )
    assert done["test_factor_agrees[2.0]"] == ("2.0", "2.5")
    # a lone `unit * 4` of 8.4: unit = 2.1
    assert (
        f'@pytest.mark.parametrize("unit", [2.1])  # {MARK}\ndef test_factor_alone'
        in new
    )
    assert done["test_factor_alone[2.0]"] == ("2.0", "2.1")


def test_a_literal_two_asserts_cannot_agree_on_is_listed_and_untouched(tmp_path):
    new, listed, _done = _run(tmp_path)
    assert "cannot agree" in listed["test_factor_disagrees[2.0]"]
    assert '@pytest.mark.parametrize("unit", [2.0])\ndef test_factor_disagrees' in new


def test_a_literal_that_feeds_a_passing_case_is_listed_not_split(tmp_path):
    new, listed, _done = _run(tmp_path)
    assert "shared" in listed["test_shared_with_a_passing_case[brawl-1.0]"]
    assert '[("limited", 1.0), ("brawl", 1.0)])\ndef test_shared' in new


def test_a_negative_value_and_a_sorted_range_helper(tmp_path):
    new, _listed, done = _run(tmp_path)
    assert "assert _sorted_between(-0.02, -0.0200)" in new
    assert done["test_negative_and_sorted"] == ("-0.0061", "-0.0200")


def test_a_literal_in_the_assert_keeps_its_decimals(tmp_path):
    new, _listed, _done = _run(tmp_path)
    # one decimal in, one decimal out: 4.1 is inside 1% of 4.123456, so no more digits
    assert f"assert _between(4.123456, 4.1)  # {MARK}" in new


def test_a_helper_over_a_tuple_rewrites_only_the_elements_that_fail(tmp_path):
    new, _listed, _done = _run(tmp_path)
    # 0.25 passes and stays; 0.5 -> 0.6 (one decimal kept)
    assert f'parametrize("hand", [(0.6, 0.25)])  # {MARK}' in new


def test_an_expression_or_an_impure_helper_is_listed_as_now(tmp_path):
    new, listed, _done = _run(tmp_path)
    assert "expression" in listed["test_expression_is_listed"]
    assert "pure comparison" in listed["test_impure_helper_is_listed"]
    assert "_between(9.0, _hand())" in new
    assert "_lookup(2.0, 1.0)" in new


def test_dry_run_writes_nothing(tmp_path):
    new, _listed, done = _run(tmp_path, dry_run=True)
    assert new == HELPER_TESTS
    assert done


def test_a_range_scaled_around_one_value_rewrites_that_value(tmp_path):
    new, _listed, done = _run(tmp_path)
    # both occurrences of the shared literal, one decimal kept
    assert f"assert 3.0 * 0.99 < 3.0 < 3.0 * 1.01  # {MARK}" in new
    assert done["test_scaled_literal"] == ("2.5", "3.0")
    # the loop's failing element only (the passing first one stays)
    assert f'parametrize("hand", [(1.0, 2.5)])  # {MARK}' in new


SMALL = """
import pytest


def _between(value: float, hand: float) -> bool:
    return hand * 0.99 < value < hand * 1.01
"""


def test_a_parametrize_list_another_test_also_reads_is_listed_not_rewritten(tmp_path):
    text = (
        SMALL
        + """
CASES = [(1.0, 1.0), (2.0, 2.0)]


@pytest.mark.parametrize(("got", "hand"), CASES)
def test_a(got, hand):
    assert _between({1.0: 5.0, 2.0: 2.0}[got], hand)


@pytest.mark.parametrize(("got", "hand"), CASES)
def test_b(got, hand):
    assert _between(got, hand)
"""
    )
    new, listed, done = _run(tmp_path, text)
    assert "shared with another test" in listed["test_a[1.0-1.0]"]
    assert new == text
    assert not done


def test_a_row_whose_value_feeds_an_assert_that_was_not_checked_is_listed(tmp_path):
    text = (
        SMALL
        + """
@pytest.mark.parametrize("unit", [2.0])
def test_later_local(unit):
    assert _between(2.5, unit)
    later = 9.0
    assert _between(later, 3 * unit)


@pytest.mark.parametrize("unit", [2.0])
def test_other_form(unit):
    assert _between(2.5, unit)
    assert unit == pytest.approx(2.0)
"""
    )
    new, listed, done = _run(tmp_path, text)
    assert new == text
    assert not done
    for name in ("test_later_local[2.0]", "test_other_form[2.0]"):
        assert "another assert on this value was not checked" in listed[name]


def test_the_helpers_body_tells_which_argument_is_the_expected_one(tmp_path):
    text = """
import pytest


def _rev(expected, got):
    return expected * 0.99 < got < expected * 1.01


def _same(a, b):
    return abs(a - b) < 0.01


@pytest.mark.parametrize("hand", [2.0])
def test_first_is_expected(hand):
    assert _rev(hand, 2.5)


def test_inline_literals():
    assert _rev(3.0, 2.5)


def test_body_cannot_say():
    assert _same(1.0, 2.0)
"""
    new, listed, _done = _run(tmp_path, text)
    # the actual (second argument) is never rewritten; the expected one follows it
    assert "assert _rev(hand, 2.5)" in new
    assert f'parametrize("hand", [2.5])  # {MARK}' in new
    assert f"assert _rev(2.5, 2.5)  # {MARK}" in new
    assert (
        "which argument of _same is the expected one" in listed["test_body_cannot_say"]
    )
    assert "assert _same(1.0, 2.0)" in new
