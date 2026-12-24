"""Answers, the second half (ADR-0070's amendment "answers, the second half"; batch B7b):
a mana use that makes no more than it asks is a zero answer (class 43's lands gaining
a mana ability, class 39's one-shot artifacts, class 57's Treasure makers), a counted or
shared one that reads nothing says so, and a Lander token (CR 111.10u) reads as a land
put on your next turn less the 2 mana it asks. Hand values are worked in each test;
``Rampant Growth`` (0.744) is the Lander's sister."""

import pytest

from mtg_utils._analysis.links import families
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card


def _used(name, board=LIMITED):
    return mu.mana_with_a_use(test_card(name), board).yours


def _words(name):
    row = families.card_row(test_card(name))
    return {
        link["why"]
        for holder in [*row["units"], *row["keywords"]]
        for link in holder["links"]
        if link["family"] == "mana" and link["why"]
    }


@pytest.mark.parametrize(
    "name",
    [
        "Spara's Adjudicators",
        "Glamorous Outlaw",
        "Omni-Cheese Pizza",
        "Terrarion",
        "Halo Scarab",
        "Stark Industries Executive",
        "Forsworn Paladin",
    ],
)
def test_a_use_that_makes_no_more_than_it_asks_answers_zero(name):
    words = _words(name)
    assert mu.NO_NET in words
    assert not {mu.SYMMETRIC, mu.ONE_SHOT} & words
    for board in (LIMITED, BRAWL):
        assert _used(name, board) == 0


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Scapeshift", "COUNTED_NOTHING"),
    ],
)
# invariant: a counted put that is not a zero keeps its word
def test_a_use_that_is_not_a_zero_keeps_a_true_word(name, word):
    words = _words(name)
    assert getattr(mu, word) in words
    assert mu.NO_NET not in words


def test_a_lander_is_a_land_put_a_turn_later_that_asks_two():
    # cast on turn t, used on t+1 (2 mana at the forced share, about 0.61 each on
    # turn 4), tapping from t+2: Rampant Growth's 0.744 less the turn and the asked
    # mana leaves 0.054 on limited and 0.019 on Brawl (hand_lander.py)
    assert 0.045 < _used("Galactic Wayfarer") < 0.065 < _used("Rampant Growth")
    assert 0.015 < _used("Galactic Wayfarer", BRAWL) < 0.023
    got = mu.mana_with_a_use(test_card("Galactic Wayfarer"), LIMITED)
    assert got.status == "quick pass"
    # a card one dearer reaches fewer turns: Kav Landseeker 0.005
    assert 0.003 < _used("Kav Landseeker") < 0.007


def test_a_lander_under_a_condition_or_made_again():
    # made when the creature dies, later: under Kav's sister and above nothing
    assert 0 < _used("Beamsaw Prospector") < _used("Galactic Wayfarer")
    # a creature cast on turn 4 becomes tapped as it attacks, from turn 5 on, where the
    # land a Lander finds (1.03 mana that has a use) no longer pays for its {2} (1.09)
    assert 0 < _used("Seedship Agrarian") < 0.0015


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # a spell's own {G} is its cast's, not the Lander's: cast on turn t, used
        # on t+1, about 0.056 on limited and 0.032 on Brawl (the review's hand1.py)
        ("Sami's Curiosity", (0.045, 0.065), (0.026, 0.038)),
        ("Lithobraking", (0.015, 0.024), (0.004, 0.006)),
        ("Scrounge for Eternity", (0.015, 0.024), (0.004, 0.006)),
        # the same Lander bought by their payment: times what their one choice
        # leaves (.3), not the one condition value
        ("Divert Disaster", (0.012, 0.017), (0.006, 0.009)),
    ],
)
def test_a_spells_lander_never_charges_the_spells_own_cost(name, low, high):
    assert low[0] < _used(name) < low[1]
    assert high[0] < _used(name, BRAWL) < high[1]


def test_a_spells_treasure_is_not_netted_against_the_spell():
    # {X}{R}{R} buys the damage; a Treasure for each Desert mana spent is a count
    # nothing reads, not a zero
    assert not {mu.NO_NET, mu.BESIDE_ANOTHER} & _words("Cataclysmic Prospecting")
