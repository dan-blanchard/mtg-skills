"""Protection or hexproof from a quality, given to an Equipment's bearer or to a group:
the quality's share of the AIMED answers at the bearer's own exposure, as a plain
hexproof is read there (ADR-0070, the amendment "saves, and keywords for a turn";
CR 702.11d, 702.16b).
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fa
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _yours(name: str) -> float:
    return pi.protected(test_card(name), LIMITED).yours


def _open(name: str) -> set[str]:
    rows = ac.classify(fa.card_row(test_card(name), LIMITED))
    return {row.sub for row in rows if pi.QUALITY in row.sub}


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # by hand: Swiftfoot Boots' 1.594 x two colours of five x .9 (one mana dearer)
        ("Sword of Fire and Ice", 0.50, 0.65),
        # by hand: 1.594 x .83 (all but multicoloured and colourless) x .97
        ("Dragonfire Blade", 1.10, 1.40),
        # by hand: .071 answers stopped, 8 to 10 points a creature that lives
        ("Akroma's Memorial", 0.55, 0.95),
        # by hand: 1.1 legendary creatures, one turn, one colour: at most .06
        ("Éowyn, Fearless Knight", 0.01, 0.06),
    ],
)
def test_a_given_quality_is_its_share_of_the_aimed_answers(name, low, high):
    assert low < _yours(name) < high
    assert _open(name) == set()


def test_two_colours_are_between_a_tenth_and_a_half_of_plain_hexproof():
    boots = _yours("Swiftfoot Boots")
    assert boots / 10 < _yours("Sword of Fire and Ice") < boots / 2


def test_the_equip_line_says_the_static_s_figure():
    """Both of the Sword's qualities and both of its lines name one unit's figure."""
    card = test_card("Sword of Sinew and Steel")
    parts = pi.protected(card, LIMITED).parts
    assert len({round(part.value, 9) for part in parts if part.value}) == 1
    assert _open(card["name"]) == set()


# invariant: a plain hexproof and a quality on the card's own creature stand
@pytest.mark.parametrize(
    ("name", "figure"), [("Swiftfoot Boots", 1.594), ("Breaker of Creation", 1.857)]
)
def test_what_is_given_whole_or_kept_stands(name, figure):
    assert _yours(name) == pytest.approx(figure, abs=0.01)


# invariant: a printed colour an ability gives ONE creature keeps its word
def test_one_creature_s_printed_colour_for_a_turn_keeps_its_word():
    assert _yours("Goblin Wizard") == 0
    assert _open("Goblin Wizard")
