"""The tap links' fix round (review of the tap events): each reading on the real
card that showed the fault (``links/taps.py``, ``links/tap_impact.py``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import taps as tp
from mtg_utils.testkit import test_card


def _links(name: str) -> tuple[tp.TapLink, ...]:
    return tp.card_tap_links(test_card(name))


@pytest.mark.parametrize(
    "name",
    [
        "Aetherstorm Roc",
        "Blossombind",
        "Brine Elemental",
        "Captain America's Shield",
        "Capture Sphere",
        "Cryogen Relic",
        "Elite Scaleguard",
        "Empty City Ruse",
        "Frozen in Ice",
        "Hapatra, Vizier of Poisons",
        "Hidden Strings",
        "Karazikar, the Eye Tyrant",
        "Lost in the Maze",
        "Phyrexian Censor",
        "Strategic Intervention",
        "Teferi, Who Slows the Sunset",
        "The Wasp, Winsome Avenger",
        "Thunder Lasso",
        "Turnabout",
    ],
)
def test_the_fix_round_cards_read_as_real_cards(name):
    assert test_card(name)["name"] == name


def test_a_skipped_combat_phase_keeps_nothing_down():
    """Empty City Ruse skips combat phases, not the untap step: no kept-down link."""
    assert not [lk for lk in _links("Empty City Ruse") if lk.verb == tp.KEEPS_DOWN]


def test_a_skipped_untap_step_keeps_down():
    (link,) = _links("Brine Elemental")
    assert (link.verb, link.kept_by, link.kept) == (tp.KEEPS_DOWN, tp.SKIP, 1)
