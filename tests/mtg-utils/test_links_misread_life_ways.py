"""Misread lines of the life number and of the ways a card is cast (amendment
"misread lines: whose life, a Role's end, an Adventure's two halves"). Each range is a
figure a tenth either way, on limited; one marked "from the code" was set after the
output was seen and is to be worked again by hand."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.choices import card_options
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "theirs"),
    [
        # 1 life x .93 delivered x the share of creatures cast on turn 2 that leave (.46)
        ("Witch's Mark", 0.44),  # from the code
        # the same Role two turns later (chapter III)
        ("The Witch's Vanity", 0.36),  # from the code
        # -2 life x .83 casts x .95 delivered x .1: the bearer's controller seldom
        # gives the creature up for it (row LA.3)
        ("Compulsory Rest", -0.158),
        # -3 life x .81 x .95
        ("Sugar Coat", -2.30),
        # 4 damage x .09 of their casts on your turn x 1.48 turns out x .95 (G709.3)
        ("Scytheclaw Raptor", 0.51),
        # 2 damage once (.87) x .95
        # an opponent's artifact given up at its own set's rate: 2 life x .423 x .95
        ("Vengeful Tracker", 0.803),
    ],
)
def test_whose_life_it_is(name: str, theirs: float) -> None:
    low, high = sorted((theirs * 0.9, theirs * 1.1))
    got = life_moved(test_card(name), LIMITED)
    assert low <= got.theirs <= high


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # a card as the creature comes in (.72 x .95 = .685), and scry 2 at its kept
        # share as the Adventure is cast, on other copies (.67 x .95 x .5 = .319)
        ("Bilbo Baggins, Burglar // Take a Glance", 1.00),  # from the code
        # a card as the creature comes in (.685), and a land kept on top (.16)
        ("Woodland Acolyte // Mend the Wilds", 0.84),  # from the code
    ],
)
def test_an_adventurer_gives_both_halves(name: str, hand: float) -> None:
    got = cards_gained(test_card(name), LIMITED)
    assert hand * 0.9 <= got <= hand * 1.1


@pytest.mark.parametrize("name", ["Girder Goons", "Mayhem Patrol", "Plasma Jockey"])
def test_blitz_is_learned(name: str) -> None:
    row = fm.card_row(test_card(name), LIMITED)
    kinds = [k for a in ac.classify(row) if a.keyword == "Blitz" for k in a.kinds]
    assert kinds == ["another cast"]


@pytest.mark.parametrize(
    ("name", "choice"),
    [
        ("Action News Crew", "hand"),
        ("Fowl Strike", "hand"),
        ("Ant-Man's Army", "0|either"),
    ],
)
def test_one_copy_gives_one_of_them(name: str, choice: str) -> None:
    assert f"{name}|{choice}" in {o.choice for o in card_options(test_card(name))}
