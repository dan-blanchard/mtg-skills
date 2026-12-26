"""Boosts nobody could size, read by the quick pass's generics (slice packet-boosts-1).

A HAND figure is worked from the board's inputs alone (casts and stays by turn, the counted
files), apart from the number under test: the slice's ``hand.py``. The tolerance is a tenth
where the hand figure uses the same shares by turn, a quarter where it uses a pooled one."""

import pytest

from mtg_utils._analysis.links.ability_boost_impact import ability_boosts
from mtg_utils._analysis.links.boost_impact import boosted
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._analysis.links.protection_impact import protected
from mtg_utils._analysis.links.takes_impact import creatures_taken
from mtg_utils.testkit import test_card


# invariant: held before too; Swift Warkite's haste is read as its put's one attack
@pytest.mark.parametrize(
    ("name", "entry", "part", "hand", "within"),
    [
        # out x a creature entering x an opponent lost life, turn by turn
        ("Gev, Scaled Scorch", boosted, "events", 0.723, 0.25),
        # .7 of the arrivals pay {1}, at the price of a mana held that turn
        ("Merry Bards", boosted, "asked", 0.308, 0.10),
        # cast x they have a creature x a kill's level
        ("Infernal Captor", creatures_taken, "events", 0.610, 0.25),
    ],
)
def test_a_reading_is_near_its_hand_figure(name, entry, part, hand, within):
    got = entry(test_card(name), LIMITED)
    assert getattr(got, part) == pytest.approx(hand, rel=within)
    assert got.status == "quick pass"


@pytest.mark.parametrize("name", ["Infernal Captor", "Systems Override"])
def test_an_artifact_or_creature_is_taken_as_a_creature(name):
    got = creatures_taken(test_card(name), LIMITED)
    assert got.life > 0
    assert not got.left


def test_a_permanent_taken_for_good_moves_a_body_each_way():
    got = creatures_taken(test_card("Agent of Treachery"), LIMITED)
    assert got.gone > 0
    assert got.gained > 0


def test_your_own_permanent_back_is_no_take():
    assert creatures_taken(test_card("Coveted Falcon"), LIMITED).events == 0


def test_an_aura_that_takes_power_grows_with_the_graveyard():
    aura = boosted(test_card("Spontaneous Mutation"), LIMITED)
    less = boosted(test_card("Song of Stupefaction"), LIMITED)
    assert 0 < less.yours < aura.yours  # permanent cards alone, a mana later


def test_a_shrink_on_the_creature_you_take_is_no_gain():
    assert boosted(test_card("Duskmourn's Domination"), LIMITED).yours == 0


def test_equipment_is_counted_on_limiteds_own_sets_alone():
    assert boosted(test_card("Bruenor Battlehammer"), LIMITED).yours > 0
    assert boosted(test_card("Bruenor Battlehammer"), BRAWL).yours == 0


@pytest.mark.parametrize("name", ["Vision Quest", "Rootwise Survivor"])
def test_haste_beside_an_unread_arrival_reads_nothing(name):
    """The creature stays (or is a land): its haste is not all the line does."""
    assert boosted(test_card(name), LIMITED).life == 0


def test_a_protective_grant_reads_the_share_its_narrowing_names():
    """Untapped Dragons are far fewer of your creatures than tapped ones."""
    dragons = protected(test_card("Dragonologist"), LIMITED)
    tapped = protected(test_card("Lost in the Maze"), LIMITED)
    assert dragons.status == tapped.status == "quick pass"
    assert 0 < dragons.yours < tapped.yours


@pytest.mark.parametrize("name", ["Ent-Draught Basin"])
def test_a_narrowing_nobody_counts_reads_nothing(name):
    """Face-down creatures; a creature of power X, whose X is the cost."""
    assert boosted(test_card(name), LIMITED).yours == 0


def test_a_rare_kind_is_read_at_its_own_chance_and_not_the_condition_value():
    """A Treasure is out on few turns: far under seven tenths of the haste."""
    got = ability_boosts(test_card("Jaded Sell-Sword"), LIMITED)
    assert 0 < got.life < 0.3


def test_a_completed_dungeon_is_counted_by_turn():
    """Not four rooms at .7 each (1.376): done on .10 of its turns, the late ones, by
    hand .67 turn by turn (``counts3-c/table.tsv``)."""
    parts = boosted(test_card("Cloister Gargoyle"), LIMITED).parts
    assert all(row != "R2B.G3" for part in parts for row, _status in part.inputs)
    assert (
        0.368 < sum(part.value for part in parts) < 0.442
    )  # the step on the same creature, 2026-12-25


def test_an_auras_gift_and_an_equipments_trigger_are_its_creatures():
    """ "Whenever you cast a noncreature spell, this creature gets +2/+0 until end of
    turn", handed to the equipped creature: read while the Rapier is on one."""
    assert ability_boosts(test_card("Dragon Mantle"), LIMITED).yours > 0
    # 1.19 casts of yours while it is on one, each half a round of .52 for two power
    assert 0.28 < ability_boosts(test_card("Red Mage's Rapier"), LIMITED).yours < 0.34
