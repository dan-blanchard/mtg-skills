"""Protection or hexproof from a quality, given to an Equipment's bearer or to a group:
the quality's share of the AIMED answers at the bearer's own exposure, as a plain
hexproof is read there (ADR-0070, the amendment "saves, and keywords for a turn";
CR 702.11d, 702.16b).
"""

from __future__ import annotations

import hashlib
from importlib.resources import files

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
        # by hand: 1.45 were it every answer x .77 (instants .51, sorceries .26)
        ("Sword of Wealth and Power", 1.02, 1.20),
        # by hand: 1.17 were it every answer x .09 (what aims from a creature)
        ("Spirit Mantle", 0.09, 0.13),
        # "hexproof from each of its colors", one colour: 2.26 x .2
        ("Tam, Mindful First-Year", 0.40, 0.50),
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


@pytest.mark.parametrize(
    "name",
    [
        "Mace of Disruption",  # Demons and Devils
        "Gor Muldrak, Amphinologist",  # Salamanders
        "Riders of Gavony",  # creatures of the chosen type
    ],
)
def test_a_creature_type_is_a_quality_hardly_any_answer_has(name):
    """A given 0, said with its word, never the one condition value's .7 of them all."""
    assert _yours(name) == 0
    words = {part.word for part in pi.protected(test_card(name), LIMITED).parts}
    assert pi.NO_SUCH_ANSWER in words


# invariant: its fights are in a body's own protection from creatures
def test_a_body_s_own_protection_from_creatures_is_no_share_of_the_answers():
    """Beloved Chaplain: at the one condition value, as it was, not .09 of it."""
    assert 2.3 < _yours("Beloved Chaplain") < 2.8


def test_the_shares_of_the_card_types_are_of_one_whole():
    """``answers_by_type.json``, byte for byte; by another count instants .51, sorceries
    .25, creatures .10, enchantments .07, artifacts .05; a card of two types is in
    both."""
    raw = files("mtg_utils").joinpath("data/answers_by_type.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "a97a78b01bd8695dc4aa2683ed07f5d73f3038e2244cf9455375c876a823999d"
    )
    share = pi.answers_by_type_input()["share"]
    assert 0.48 < share["CardType:instants"] < 0.54
    assert 0.22 < share["CardType:sorceries"] < 0.28
    assert 0.08 < share["CardType:creatures"] < 0.12
    assert 1.0 <= sum(share.values()) < 1.1
