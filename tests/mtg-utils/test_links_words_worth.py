"""The unread words of the life, mana, cost and protection numbers, each read by one
row (ADR-0070's amendment "the unread words of life, mana, cost and protection").
A range is the hand figure of the work order, a tenth either way."""

import pytest

from mtg_utils._analysis.links.cost_changes import card_cost_links
from mtg_utils._analysis.links.cost_impact import mana_saved, own_cut
from mtg_utils._analysis.links.impact import LIMITED, cast_turns, stays_as
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils._analysis.links.mana_use import mana_with_a_use
from mtg_utils._analysis.links.protection_impact import protected
from mtg_utils.testkit import test_card

DELIVERED = 0.95


def _arrives(card: dict, mv: int) -> float:
    """The share of the copies seen that are cast, by mana value (``data/arrival.json``)."""
    return sum(share for _turn, share in cast_turns(mv, LIMITED, stays_as(card)))


def _near(value: float, hand: float) -> bool:
    return 0.9 * hand <= value <= 1.1 * hand


@pytest.mark.parametrize(
    ("name", "saved", "mv", "chance"),
    [
        ("Ghostfire Slice", 2, 3, 0.30),  # a creature of two colours: counted (G709)
        ("Lashwhip Predator", 2, 6, 0.38),  # three creatures of theirs: their_spread
        ("Orysa, Tide Choreographer", 3, 5, 0.49),  # total toughness 10: a high bar
        ("Mental Modulation", 1, 2, 0.7),  # on your turn: the tree drops it
    ],
)
def test_a_cut_held_for_a_state_saves_its_mana_at_the_condition(
    name: str, saved: int, mv: int, chance: float
) -> None:
    card = test_card(name)
    cuts = [own_cut(card, x, LIMITED) for x in card_cost_links(card)]
    assert any(_near(c.value, saved * _arrives(card, mv) * chance) for c in cuts)


# invariant: the slice took the other case out (Cecil's loss has its size now)
def test_an_amount_of_life_nobody_holds_is_one() -> None:
    # your speed: ONE, once, as it is sacrificed
    card = test_card("Momentum Breaker")
    assert _near(life_moved(card, LIMITED).yours, _arrives(card, 2) * DELIVERED)


def test_an_attacks_count_of_creatures_with_counters() -> None:
    # .5 to .65 attacks a copy; the two lands its arrival earthbends, .6 to .8 of them
    # still there by then, and .3 to .6 of your other creatures with a counter: 1.7 to 2
    got = life_moved(test_card("Dai Li Agents"), LIMITED)
    assert 0.75 < got.yours < 1.35
    assert got.theirs == pytest.approx(got.yours)


# invariant: two mana that come as a creature enters are at the ritual's share, as before round 2
def test_mana_an_entering_creature_adds_under_a_condition() -> None:
    # Flamecache Gecko's {B}{R}: a two-drop's two mana at the ritual's share, 1.635
    # (q5b/hand.py), on the turns an opponent lost life: counted by turn (.35 over a
    # two-drop's), not the .7 (G698). Its player waits for that turn with a use in hand
    gecko = mana_with_a_use(test_card("Flamecache Gecko"), LIMITED).yours
    assert _near(gecko, 0.35 * 1.634778)
    # Burning-Tree Emissary's {R}{G} asks nothing: the same two mana on every arrival
    emissary = mana_with_a_use(test_card("Burning-Tree Emissary"), LIMITED).yours
    assert _near(gecko, 0.35 * emissary)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        (
            "Conduit of Storms",
            0.177,
            0.217,
        ),  # .42 x 1.48 attacks x .34 with a use x .95
        # one more {C} on each turn at max speed, .04 .20 .32 of turns 6, 9 and 12
        ("Muraganda Raceway", 0.3, 0.55),
        ("Scaled Herbalist", 0.4, 0.6),  # .7 of a static land play: # from the code
        ("Thranduil's Company", 0.023, 0.028),  # .30 x .085: another Elf, counted
        ("Sunken Citadel", 0.0, 0.0),  # mana for abilities of lands alone
        ("Terrain Generator", 0.0, 0.0),  # it taps itself for the put
        ("Branch of Vitu-Ghazi", 0.0, 0.0),  # {3} to turn it up for two mana
    ],
)
def test_the_mana_words(name: str, low: float, high: float) -> None:
    assert low <= mana_with_a_use(test_card(name), LIMITED).yours <= high


def test_a_symmetric_source_keeps_the_opponents_half_apart() -> None:
    got = mana_with_a_use(test_card("Mana Flare"), LIMITED)
    assert got.yours > 0
    assert got.theirs == pytest.approx(got.yours * LIMITED.opponents)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Ulrich's Kindred", 0.3, 0.5),  # an attacking Wolf: # from the code
        ("Elenda, Saint of Dusk", 1.35, 1.65),  # from instants: .5 of 3.0 (G709.4)
        # its arrival turn alone: half a round of the lasting keyword (row R2P.G10)
        ("Drownyard Behemoth", 0.3, 0.6),
    ],
)
def test_a_kind_or_a_quality_nobody_counts(name: str, low: float, high: float) -> None:
    assert low <= protected(test_card(name), LIMITED).yours <= high


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # {U} less, mana value 3, on a turn with a second spell (.22)
        ("Ertai's Scorn", (1, 3, 0.22)),
        # {2} less, mana value 6, at the condition
        ("Avenge", (2, 6, 0.7)),
        # {3} less, mana value 6, a high bar: the condition twice
        ("Hour of Revelation", (3, 6, 0.49)),
        # {2} less at 5 life or less, as counted by turn (G709.6): never at .49
        ("The End", (2, 4, 0.08)),
    ],
)
def test_an_own_cut_the_words_rows_now_read(name: str, hand: tuple) -> None:
    saved, mv, chance = hand
    card = test_card(name)
    got = mana_saved(card, LIMITED).own_arrival
    assert _near(got.value, saved * _arrives(card, mv) * chance)


def test_damage_for_each_treasure_the_card_made_itself() -> None:
    # .42 attacks a turn out x .95; by its age 0 to 5 it is out .76 .47 .30 .18 .10 .06
    # turns with .1, 1.05, 2, 2.9, 3.8 and 4.6 Treasures: 2.35
    got = life_moved(test_card("Smaug the Magnificent"), LIMITED)
    assert 0.42 * 2.05 * DELIVERED < got.aimed < 0.42 * 2.65 * DELIVERED


# invariant: an intensity starts at one, so its floor stays
def test_damage_the_card_counts_itself_is_one_each_attack() -> None:
    # its intensity starts at 1: .62 attacks a seen copy at mana value 3, .95
    got = life_moved(test_card("Bellowsbreath Ogre"), LIMITED)
    assert _near(got.aimed, 0.62 * DELIVERED)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Spiked Pit Trap", 0.32, 0.40),  # a Treasure beside the roll: # from the code
        ("Sunstar Expansionist", 0.007, 0.011),  # a Lander behind on lands, seldom
        # before turn 3 (.003 of turn 2): its {2} eats what a late one gives
    ],
)
def test_a_token_that_was_beside_or_behind_a_condition(
    name: str, low: float, high: float
) -> None:
    assert low <= mana_with_a_use(test_card(name), LIMITED).yours <= high
