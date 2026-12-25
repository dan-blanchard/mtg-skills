"""Where the ninth stack's slices met: real cards through the coverage row, each
figure the one the reader of the hand merges worked (``drafts/read-stack-9.md``)."""

import pytest

from mtg_utils._analysis.links import ability_classes, families
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils.testkit import test_card


def _row(name: str) -> dict:
    return families.card_row(test_card(name), LIMITED)


def _silent(row: dict) -> list:
    return [unit.silent for unit in ability_classes.classify(row) if unit.silent]


def _values(row: dict, family: str) -> list[float]:
    return [
        link["value"]
        for unit in row["units"]
        for link in unit["links"]
        if link["family"] == family and link["value"]
    ]


def test_a_gift_is_still_asked_of_a_card_that_must_pay():
    # every cast pays its additional cost, and "if the gift was promised" still
    # answers: the pump keeps its number, .497 on the .3718 of the casts that promise
    row = _row("Sazacap's Brew")
    assert _silent(row) == []
    assert _values(row, "boost") == [pytest.approx(0.185, abs=0.003)]


def test_counters_given_by_a_count_are_answered_for():
    # "earthbend X": the made body has its number by a count
    assert _silent(_row("Rockalanche")) == []


def test_an_affinity_for_a_noncreature_kind_counts_your_permanents():
    # Affinity for Food: any Food artifact of yours, tokens in (the board's
    # permanents' count), not the creatures that are Foods (body 16.5)
    row = _row("Banquet Guests")
    assert row["body"]["value"] == pytest.approx(
        16.534, abs=0.02
    )  # from the code  ; the curve by size, 2026-12-24
    assert _values(row, "protection") == [
        pytest.approx(0.9616, abs=0.003)
    ]  # the curve by size, 2026-12-24
