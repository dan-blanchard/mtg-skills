"""A land given up for its own ability: how often and when (``links.land_uses``), and
the land it costs (``links.paid``)."""

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import land_uses, paid
from mtg_utils._analysis.links.deaths import ability_use_kind
from mtg_utils._analysis.links.gates import trees_for
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, bodies
from mtg_utils.testkit import test_card


def _figure(name: str, family: str, part: str) -> float:
    fam = fm.by_name(family)
    return sum(
        fig.value
        for fig in fm.figures_of(fam, dict(test_card(name)), LIMITED, None)
        if fig.part == part
    )


def test_the_counts_are_pinned():
    path = files("mtg_utils").joinpath("data/land_uses.json")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == "64076db458eac5754eb9a77124818688e415538ea32537b1bc44c52ced819046"


@pytest.mark.parametrize(
    ("use_kind", "counted"),
    [
        # impact/measure-land-abilities/cells.tsv: uses a copy seen
        ("land_given:0:mana_tap", 0.355),
        ("land_given:3:mana_tap", 0.240),
        ("land_given:5:mana_tap", 0.352),
        ("land_given:beside_fetch:other_cost_tap", 0.048),
    ],
)
def test_the_uses_by_turn_give_the_count_back(use_kind: str, counted: float):
    turns = dict(land_uses.uses(use_kind, LIMITED))
    assert sum(turns.values()) == pytest.approx(counted, abs=0.001)
    # given up late: few of them before own turn 6
    assert sum(n for turn, n in turns.items() if turn < 6) < counted / 8


# hand: the cell's uses a copy seen (.355, .240, .352) times what one use brings: .95 of
# a card where the library or the deck may hold none (the draw number's own factor);
# one land a use. The five-mana lands were .635 cards, the four-mana ones .654.
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        ("North Pole Gates", "draw", "yours", 0.21, 0.25),
        ("North Pole Gates", "leave", "yours: paid land", 0.22, 0.26),
        ("Hidden Nursery", "draw", "yours", 0.31, 0.37),
        ("Hidden Nursery", "leave", "yours: paid land", 0.32, 0.38),
        # two counters on a creature of yours: .240 x .9 (one is there) x 2
        ("Captivating Cave", "boost", "counters placed", 0.39, 0.48),
        ("Captivating Cave", "leave", "yours: paid land", 0.19, 0.24),
        ("Wild Roads", "leave", "yours: paid land", 0.32, 0.39),
        # the other way to end a land that fetches one: .048
        ("Escape Tunnel", "leave", "yours: paid land", 0.043, 0.053),
        # it destroys a land for its own, at once: counted .75
        ("Strip Mine", "leave", "yours: paid land", 0.67, 0.83),
        # a land comes for it: nothing is charged
        ("Evolving Wilds", "leave", "yours: paid land", 0.0, 0.0),
    ],
)
def test_a_land_given_up(name: str, family: str, part: str, low: float, high: float):
    assert low <= _figure(name, family, part) <= high


def test_a_token_for_a_land():
    """One Pilot a use, counted .32 to .40 a copy seen on its five lands."""
    assert 0.32 <= bodies(dict(test_card("Wild Roads")), LIMITED) <= 0.39


def test_no_land_goes_for_a_target_that_is_not_there():
    """ "Return target Bat, Lizard, Rat, or Squirrel card": as many lands as cards."""
    cards = _figure("Mudflat Village", "draw", "yours")
    assert 0 < cards < 0.3
    lands = _figure("Mudflat Village", "leave", "yours: paid land")
    assert lands == pytest.approx(cards, rel=0.1)


@pytest.mark.parametrize(
    ("name", "unit", "kind"),
    [
        # the fetch itself, a cycling from the hand and a creature's own sacrifice
        # keep their plain kinds
        ("Evolving Wilds", 0, "other_cost_tap"),
        ("Escape Tunnel", 0, "other_cost_tap"),
        ("Escape Tunnel", 1, "land_given:beside_fetch:other_cost_tap"),
        ("Hidden Nursery", 1, "land_given:5:mana_tap"),
        ("Night Market", 1, "mana"),
        ("Sakura-Tribe Elder", 0, "other_cost"),
        # a land for a land, at once (counted .75 a copy seen)
        ("Strip Mine", 1, "land_given:at_once:other_cost_tap"),
        # two ways share one end
        ("Mirrorpool", 1, "land_given:3+5:mana_tap"),
        ("Mirrorpool", 2, "land_given:5+3:mana_tap"),
    ],
)
def test_which_abilities(name: str, unit: int, kind: str):
    tree = trees_for(dict(test_card(name)))[0]
    assert ability_use_kind(tree, tree.units[unit]) == kind


def test_two_ways_share_one_end():
    ways = ("land_given:3+5:mana_tap", "land_given:5+3:mana_tap")
    both = sum(n for way in ways for _t, n in land_uses.uses(way, LIMITED))
    most = sum(n for _t, n in land_uses.uses("land_given:5:mana_tap", LIMITED))
    assert both == pytest.approx(most, abs=0.001)


def test_carried_on_the_other_boards():
    for board in (BRAWL, COMMANDER):
        card = dict(test_card("North Pole Gates"))
        turns = land_uses.uses("land_given:3:mana_tap", board)
        lands = paid.given(card, board)[paid.LAND][0]
        assert lands == pytest.approx(sum(n for _t, n in turns))
        assert 0.1 < lands < 0.5


# impact/e35a/cycling.SET.json, copies cycled a copy seen, land by land: Night Market
# .183, Jetmir's Garden .196, Capital City .253, the ten Landscapes .015 to .037,
# Hobbit Hole .063 (it finds a land)
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Night Market", 0.165, 0.202),
        ("Jetmir's Garden", 0.17, 0.215),
        ("Capital City", 0.228, 0.279),
        ("Tranquil Landscape", 0.015, 0.037),
        ("Hobbit Hole", 0.056, 0.069),
    ],
)
def test_a_land_cycled(name: str, low: float, high: float):
    assert low <= _figure(name, "draw", "yours") <= high
