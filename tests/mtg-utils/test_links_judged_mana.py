"""The judged sample's mana cards: a card reads its OWN sets' decks, a Saga's mana comes
at its chapter, a line's condition holds for each of its effects, a copy that keeps its
own name meets no legend rule, and a bar on attacking is counted once.

Each range stands round a figure worked by hand from limited's pinned inputs, about a
tenth either way.
"""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import card_kinds, learned, mana_use
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, Board
from mtg_utils._analysis.value_readout import card_readout


def figure(name: str, family: str, part: str, board: Board = LIMITED) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # ITS OWN SETS' DECKS. Mana for instants and sorceries alone: .458 of SOS's
        # nonland cards for .275 over all, 1.7 times the pooled .38
        ("Abstract Paintmage", "mana", "had a use", 0.61, 0.75),
        # .417 of LTR's: 1.5 times the pooled .19
        ("Pelargir Survivor", "mana", "had a use", 0.27, 0.33),
        # artifacts alone: .286 of DFT's for .104
        ("Guidelight Optimizer", "mana", "had a use", 0.23, 0.29),
        # a Dragon shown from the hand, .038 of AFR's nonland cards: tapped most of the time
        ("Temple of the Dragon Queen", "mana", "tapped entry", -0.31, -0.23),
        # A SAGA'S MANA AT ITS CHAPTER, not on the turn the Saga comes
        # (III and IV come wanted or not: 1.2 uses x the share of one more mana spent on
        # own turns 6 and 7, .36 to .28; at a ritual's share, .93, until 2026-12-26)
        ("Summon: G.F. Ifrit", "mana", "had a use", 0.32, 0.43),
        # A LINE'S CONDITION HOLDS FOR EACH OF ITS EFFECTS: the land shown of the top
        # card, and delirium for the use
        ("Wickerfolk Thresher", "mana", "had a use", 0.018, 0.024),
        # a land that gives nothing with no coloured permanent out (CR 106.5)
        ("Meteor Crater", "mana", "tapped entry", -0.35, -0.28),
        # three mana beside a tutor, on the turns the graveyard holds two spells
        ("Dark Petition", "mana", "had a use", 0.28, 0.35),
        # a mode of a spell is picked only on the turns it gains
        ("Jeska's Will", "mana", "had a use", 0.31, 0.39),
        # what a static hands to a kind of land asks that you have one
        ("Forgotten Monument", "life", "yours", -0.28, -0.22),
    ],
)
def test_reads_the_hand_figure(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high


@pytest.mark.parametrize(
    "name",
    [
        "Shifting Woodland",
        "Taskmaster, Mercenary Mimic",
        "Superior Spider-Man",
        "Gogo, Mysterious Mime",
    ],
)
def test_a_copy_with_its_own_name_meets_no_legend_rule(name: str) -> None:
    """CR 704.5j asks for the same name: a copy that keeps its own, or of a card in a
    graveyard, puts nothing of yours there."""
    assert figure(name, "removal", "yours, if aimed at your own") == 0


@pytest.mark.parametrize("name", ["Tiger-Dillo", "Topiary Stomper"])
def test_a_bar_on_attacking_is_the_bodys_alone(name: str) -> None:
    kinds = [
        one.kind for one in learned.learned_lines(testkit.test_card(name), LIMITED)
    ]
    assert "N1" not in kinds
    assert figure(name, "creature body", "yours") > 0


# invariant: a body with no figure weighs nothing by its bar
def test_a_bar_the_body_does_not_weigh_stays_a_learned_line() -> None:
    card = testkit.test_card("Sab-Sunen, Luxa Embodied")
    assert "N1" in [one.kind for one in learned.learned_lines(card, LIMITED)]


def test_only_limited_reads_a_cards_own_sets() -> None:
    card = testkit.test_card("Abstract Paintmage")
    home = card_kinds.at_home(card, LIMITED)
    assert dict(home.sets) == {"SOS": 1.0}
    for board in (BRAWL, COMMANDER):
        assert card_kinds.at_home(card, board) is board
    # and where a reader has the card's name alone
    assert card_kinds.asker("Kastral, the Windcrested", LIMITED)
    assert not card_kinds.asker("Kastral, the Windcrested", BRAWL)


# invariant: every card's sets are in the file by set now, and a reader that asked them by
# the card's name alone moved its Brawl figure
def test_a_name_in_a_set_moves_nothing_on_brawl() -> None:
    # its own body hits on .315 of the later turns, another Bird (half of the others'
    # hits, G800) on more: .048 at the average deck's share of Birds
    assert (
        0.055
        < figure("Kastral, the Windcrested", "arrivals", "yours creature", BRAWL)
        < 0.065
    )


# invariant: the draw read so before the land arm waited for delirium too, and one that
# took the two apart read .17
def test_the_arm_after_a_missed_offer_shares_the_lines_condition() -> None:
    """ "If you don't": one less the land's share of the turns delirium holds, not of
    every turn."""
    assert 0.115 < figure("Wickerfolk Thresher", "card draw", "yours") < 0.14


def test_a_copy_of_its_own_size_is_the_body_it_prints() -> None:
    """ "Except it's a 4/4 black Zombie" (CR 707.9b): no loss of a creature of yours to
    the legend rule, and the line is read with the body."""
    name = "Invasion of Amonkhet // Lazotep Convert"
    assert figure(name, "removal", "turned over: yours, if aimed at your own") == 0
    assert card_readout(testkit.test_card(name), LIMITED).not_read == ()


def test_the_counts_by_set_are_the_ones_measured() -> None:
    """``impact/judged-mana/by-set/make_out.py``'s output (2026-12-25)."""
    raw = files("mtg_utils").joinpath("data/kinds_in_play_by_set.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "e0ec4fb246ca78549fcb5d2df0efb50a1f849d414d7c4163880a5f7c2b3d22d0"
    )


def test_the_share_of_spells_is_the_sets_own() -> None:
    home = card_kinds.at_home(testkit.test_card("Abstract Paintmage"), LIMITED)
    kinds = ("instant_sorcery",)
    assert mana_use.kind_share(kinds, 5, home) > mana_use.kind_share(kinds, 5, LIMITED)
