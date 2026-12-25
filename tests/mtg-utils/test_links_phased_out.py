"""A creature of yours phased out is out of every answer's reach until your next turn
(CR 702.26b; ADR-0070, the amendment "saves, and keywords for a turn"): at instant
speed the counted row of the instants that stop an aimed answer; before the spell's own
sweep one creature for each time it was kicked.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fa
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import save_impact as si
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _protection(name: str) -> dict[str, float]:
    read = card_readout(test_card(name), LIMITED)
    assert not read.errors
    return {
        figure.unit: figure.value
        for family in read.families
        if family.family == "protection"
        for figure in family.figures
        if figure.value
    }


def _open(name: str) -> dict[str, str]:
    rows = ac.classify(fa.card_row(test_card(name), LIMITED))
    return {
        effect: word
        for row in rows
        for effect, word in zip(row.silent, row.silent_words, strict=True)
    }


@pytest.mark.parametrize(
    ("name", "kept", "points"),
    [
        # by hand: the row "a lasting boost, aimed answers" keeps .0438 a seen copy, at
        # about 8.7 a creature
        ("Slip Out the Back", (0.040, 0.048), (0.34, 0.42)),
        # by hand: .062 casts kicked once and .019 kicked twice, a creature there each
        # time: .10; about 6 points a creature on turns 8 to 10
        ("Temporal Firestorm", (0.075, 0.105), (0.42, 0.65)),
    ],
)
def test_yours_phased_out_is_kept(name, kept, points):
    got = _protection(name)
    assert kept[0] < got[si.KEPT_UNIT] < kept[1]
    assert points[0] < got[fa.WIN_POINTS] < points[1]
    assert _open(name) == {}


def test_what_is_phased_out_kills_nothing_in_the_fight_it_leaves():
    """Clever Concealment reads the row of a keyword alone, whose counted creatures
    also killed what they fought."""
    got = si.saves(test_card("Clever Concealment"), LIMITED)
    assert 0.03 < got.kept < 0.04
    assert (got.kills, got.life, got.damage) == (0, 0, 0)


def test_a_sweep_s_own_save_says_how_many_it_names():
    (link,) = pr.card_protection_links(test_card("Temporal Firestorm"))
    assert link.most
    assert si.from_its_sweep(link, test_card("Temporal Firestorm"))
    (link,) = pr.card_protection_links(test_card("Slip Out the Back"))
    assert not si.from_its_sweep(link, test_card("Slip Out the Back"))


# invariant: a body that phases itself out by an ability, and one another phases, stand
def test_the_abilities_that_phase_out_stand():
    assert _protection("Blink Dog")[fa.WIN_POINTS] == pytest.approx(0.95, abs=0.01)
    assert _protection("Guardian of Faith") == {}
