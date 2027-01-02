"""A creature of yours phased out is out of every answer's reach until your next turn
(CR 702.26b; ADR-0070, the amendment "saves, and keywords for a turn"): at instant
speed the counted row of the instants that stop an aimed answer; before the spell's own
sweep one creature for each time it was kicked. An opponent's is away for one round.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import deaths
from mtg_utils._analysis.links import families as fa
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import phased_impact as ph
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import save_impact as si
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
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
        # by hand: the row "a lasting boost, aimed answers" keeps .0611 a seen copy, the
        # fight it is taken out of too, at about 8.7 a creature
        ("Slip Out the Back", (0.058, 0.064), (0.50, 0.57)),
        # by hand: .081 casts kicked once and .011 twice (the mana of two on .019, both
        # colours on .587 of those), a second creature there on about .85 of them, .95
        # delivered: .086; about 6 points a creature on turns 8 to 10
        ("Temporal Firestorm", (0.083, 0.092), (0.42, 0.65)),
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


def _removed(name: str) -> float:
    read = card_readout(test_card(name), LIMITED)
    return sum(
        figure.value
        for family in read.families
        if family.family == "removal"
        for figure in family.figures
        if (figure.part, figure.unit) == ("theirs", fa.CREATURES_REMOVED)
    )


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # by hand: about .9 creatures a game, less the .29 black ones it exiles, for one
        # round of the 4 to 5 a creature has left: .13
        ("Divine Smite", 0.07, 0.22),
        # one of three options, whole: .9 for one round of 4 to 5
        ("Sapphire Charm", 0.10, 0.30),
    ],
)
def test_theirs_phased_out_is_away_for_one_round(name, low, high):
    card = test_card(name)
    (link,) = ph.phased_links(card)
    assert low < ph.link_away(card, link, LIMITED) < high
    # beside what the same spell takes for good, never in place of it
    for_good = im.impact(card, LIMITED, "theirs")[0]
    assert _removed(name) == pytest.approx(for_good + ph.away(card, LIMITED))
    assert "PhaseOut" not in _open(name)


def test_a_round_is_less_than_a_removal_for_good():
    (link,) = ph.phased_links(test_card("Divine Smite"))
    assert 0.10 < im.kept_away(test_card("Divine Smite"), link, LIMITED) < 0.40


# invariant: whoever reads what makes a creature leave finds none that is phased out
@pytest.mark.parametrize("name", ["Divine Smite", "Sapphire Charm"])
def test_the_leave_links_hold_no_phasing(name):
    links = deaths.card_leave_links(test_card(name))
    assert all(link.verb != "PhaseOut" for link in links)


# "target creature" is anybody's: read as your save, never as theirs too
@pytest.mark.parametrize(
    "name", ["Slip Out the Back", "Clever Concealment", "Reality Ripple"]
)
def test_yours_phased_out_takes_nothing_of_theirs(name):
    assert ph.phased_links(test_card(name)) == ()
    assert _removed(name) == 0


# invariant: a body that phases itself out by an ability, and one another phases, stand
def test_the_abilities_that_phase_out_stand():
    assert _protection("Blink Dog")[fa.WIN_POINTS] == pytest.approx(0.95, abs=0.01)
    assert _protection("Guardian of Faith") == {}
