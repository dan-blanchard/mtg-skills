"""The board-wipe row's boundaries (ADR-0070's amendment "the board-wipe row: a
planeswalker's ultimate and a rider are no board wipe"), on real cards
(ADR-0056): the owner's rulings of 2026-12-13."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS, side_share
from mtg_utils._analysis.links.labels import (
    sweeps,
    sweeps_for_a_row,
    sweeps_for_the_row,
)
from mtg_utils.testkit import test_card
from mtg_utils.theme_presets import _sweep_label_concept


def _sweep_links(name: str):
    return [
        link
        for link in card_leave_links(test_card(name), side_share("theirs"))
        if sweeps(link)
    ]


@pytest.mark.parametrize(
    "name",
    [
        "Liliana, Death's Majesty",  # [-7]: Destroy all non-Zombie creatures
        "Elspeth Tirel",  # [-5]: Destroy all other permanents except lands and tokens
    ],
)
def test_a_planeswalkers_ultimate_is_out_of_the_wipe_row(name):
    """The card stays in the label (its ultimate is a sweep), and is out of
    the row on every measured board and out of its search's preset."""
    links = _sweep_links(name)
    assert links
    assert all(link.ultimate for link in links)
    assert not any(sweeps_for_the_row(link) for link in links)
    for board in BOARDS.values():
        assert not sweeps_for_a_row(test_card(name), board)
    assert not _sweep_label_concept(test_card(name))


def test_another_sweep_of_a_planeswalker_still_counts():
    """Liliana, Dreadhorde General's [-4] "Each player sacrifices two creatures
    of their choice" is no ultimate (loyalty 6) and keeps her in the row; her
    [-9] is one."""
    links = _sweep_links("Liliana, Dreadhorde General")
    assert {link.ultimate for link in links} == {True, False}
    assert any(sweeps_for_the_row(link) for link in links)
    for board in BOARDS.values():
        assert sweeps_for_a_row(test_card("Liliana, Dreadhorde General"), board)
    assert _sweep_label_concept(test_card("Liliana, Dreadhorde General"))


def test_a_sweep_that_is_no_ultimate_is_in_the_row():
    for board in BOARDS.values():
        assert sweeps_for_a_row(test_card("Wrath of God"), board)
    assert _sweep_label_concept(test_card("Wrath of God"))
