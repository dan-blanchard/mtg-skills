"""Slice open-top-3a: removal, tokens and what a line asks (ADR-0070's amendment of the
same name). Each range stands round a figure worked by hand on limited's counted board,
from the card's text, its own log and the board's rows."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import gates, holds, noncreature_impact
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS, _smallest_first
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.trees import trees_for

COUNTED = BOARDS["limited"]


def _figure(name: str, family: str, part: str = "yours", board=COUNTED) -> float:
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


# invariant: each range stands round the card's own share, which this code read already
@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # .576 uses of chapter I (its log), as any sweep at six mana: 2.95 each
        ("The Rise of Sozin", "theirs", 1.50, 1.90),
        # the card's own casts of the Adventure, .383 (`casts_half`), x 2.6 of theirs
        # x the .27 that -1/-1 kills: .27
        ("Cleave Shadows", "theirs", 0.22, 0.31),
        # the card's own casts of the Omen in one-copy games, .290, X = 4 on turn 7:
        # x 2.6 of theirs is .75
        ("Exude Toxin", "theirs", 0.64, 0.86),
        # .290 x 1.9 of yours is .55, of which sweeps of its kind were counted to take
        # .47 of our reading: .26
        ("Exude Toxin", "yours", 0.22, 0.30),
        # .588 casts, both modes: every creature
        ("Invasion of Fiora", "theirs", 1.50, 1.95),
    ],
)
def test_a_sweep_that_comes_with_its_faces_own_cast_waits_for_a_board(
    name, part, low, high
):
    assert low <= _figure(name, "removal", part) <= high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .62 uses, two damage at the first and three at the next
        ("Rust Harvester", 0.33, 0.45),
        # the mean power it was used at in its log: 2.78, its backup counters in it
        ("Voldaren Thrillseeker", 0.55, 0.70),
    ],
)
def test_a_line_deals_its_cards_power_as_it_stands_by_then(name, low, high):
    assert low <= _figure(name, "removal", "theirs") <= high


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # .96 casts; a Human wore it as it died on .33 to .42 of them, not .7
        ("Avacyn's Collar", "yours", 0.28, 0.45),
        ("Slayer's Plate", "yours", 0.25, 0.40),
        # 1.95 rounds after its own x (.1 blocks + .42 attacks x .25) x the .8 it kills,
        # and .83 rounds of its arrival x .1 x .8
        ("Wight", "yours", 0.25, 0.45),
        # 1.03 turns a copy is turned over, a creature spell on .65 of them
        (
            "Thousand Moons Smithy // Barracks of the Thousand",
            "turned over: yours",
            0.40,
            0.70,
        ),
    ],
)
def test_a_token_comes_as_often_as_what_its_line_asks(name, part, low, high):
    assert low <= _figure(name, "tokens", part) <= high


def test_a_death_the_card_brought_about_itself_counts_for_a_counter_too():
    # Zurgo's own log has .56 at the least; any creature's death at .7 made it .93
    assert 0.45 <= _figure("Zurgo Helmsmasher", "boosts", "counters placed") <= 0.65


# invariant: a card that shoots keeps what it had
def test_a_card_that_shoots_is_not_asked_for_its_fights_alone():
    # one damage a turn for some two turns and a half, a kill or the last point of one
    # three times in ten, and its fights' .1: about .8
    assert 0.45 <= _figure("Hawkeye, Avenging Archer", "card draw", "yours") <= 0.95


@pytest.mark.parametrize(
    "name", ["Sharp-Eyed Rookie", "Gruff Triplets", "Vaultborn Tyrant"]
)
def test_what_is_no_kind_of_creature_is_asked_as_before(name):
    """A power compared and "if it isn't a token" name no subtype."""
    asked = [
        holds.turn_asks(cond)
        for tree in trees_for(testkit.test_card(name))
        for unit in tree.units
        for cond in gates.conditions_of_the_line(unit)
    ]
    assert asked
    assert not any(got and got[0].startswith(holds.THAT_ONE) for got in asked)


def test_a_token_leaves_the_next_one_as_it_dies():
    # .5 Fish of 10 points; .37 of those made on turn 6 die, .45 on turn 5: a Whale of 17
    # for each, a fifth of those a Kraken of 21
    assert 0.60 <= _figure("Reef Worm", "tokens", "yours") <= 0.90
    assert 7.0 <= _figure("Reef Worm", "creature tokens' bodies", "yours") <= 11.0


@pytest.mark.parametrize("family", ["card draw", "life"])
def test_its_own_role_answers_an_enchanted_creature(family):
    # 2.2 draw steps, .9 creatures to put it on, that one there on .7 of them; a use is
    # a card and a life, and no more than the 1.64 its log has
    assert 1.10 <= abs(_figure("Lord Skitter's Blessing", family, "yours")) <= 1.64


def test_a_card_with_no_role_of_its_own_asks_as_before():
    assert _figure("Concord with the Kami", "card draw", "yours") < 0.60


@pytest.mark.parametrize(
    ("family", "part"), [("mana", "had a use"), ("removal", "yours: paid")]
)
def test_a_price_of_another_goblin_waits_for_one(family, part):
    # another Goblin is there on .05 to .09 of the turns: .08 to .2 uses over its stay
    assert 0.08 <= _figure("Bolg's Company", family, part) <= 0.25


def test_a_price_its_own_text_makes_is_asked_as_before():
    """Wick makes the Snail it gives up; Eldrazi Ravager waits for two Eldrazi."""

    def asked(name):
        card = testkit.test_card(name)
        read = [gates.on(one, card) for one in card_draw_links(card)]
        return [gate.kind for one in read for gate in one.waits_for]

    assert asked("Eldrazi Ravager") == ["Subtype:Eldrazi"]
    assert card_draw_links(testkit.test_card("Wick, the Whorled Mind"))
    assert asked("Wick, the Whorled Mind") == []


def test_a_counted_damage_it_divides_kills_the_smallest_first():
    # .5 arrivals, 6.4 lands: 1.8 of the 2.5 creatures there, not two at three each
    assert 0.75 <= _figure("Ureni, the Song Unending", "removal", "theirs") <= 1.10


def test_smallest_first_by_hand():
    """Sizes 1, 2 and 3 a third each; 3 damage at two creatures: both die where they are
    1 and 1 or 1 and 2 (3 of 9 cases), else one; dealt to one of them, one. With only
    one it may be dealt to, one."""
    kills = _smallest_first((0.0, 1 / 3, 2 / 3, 1.0), 1.0, 3, 3)
    assert kills(2) == pytest.approx(1 + 3 / 9)
    assert kills(1) == pytest.approx(1.0)
    assert kills(0) == 0
    halved = _smallest_first((0.0, 1 / 3, 2 / 3, 1.0), 0.5, 3, 3)
    assert halved(1) == pytest.approx(0.5)


def test_a_return_brings_the_counter_it_is_said_to():
    # .23 returns of a 3/3, not of a 2/2 (2.36 points)
    sprinter = "yours, the arrivals' presence"
    assert 2.80 <= _figure("Undead Sprinter", "arrivals", sprinter) <= 3.50


def test_a_token_for_each_aura_on_it_waits_for_one():
    # 2.07 combats, an Aura or Equipment of yours on .18 (turn 3) to .4 (turn 9) of them
    name = "Valduk, Keeper of the Flame"
    assert 0.50 <= _figure(name, "tokens", "yours") <= 1.00


def test_a_token_that_lives_by_its_maker_leaves_with_it():
    # 2.16 tokens at 6.3 points as 2/1s with a stay of their own; the Master is still
    # there on .7 of those turns, by their worth
    points = _figure("Master of Waves", "creature tokens' bodies", "yours")
    assert 8.8 <= points <= 11.0


@pytest.mark.parametrize(
    ("name", "says"),
    [
        ("Devourer of Destiny", True),  # a permanent of one or more colours
        ("Consuming Sinkhole", False),  # a land creature is a creature
        ("Assassin's Trophy", False),  # its other kinds are counted
    ],
)
def test_a_removal_says_when_its_creatures_stand_alone(name, says):
    got = card_readout(testkit.test_card(name), COUNTED).families
    (theirs,) = [
        figure
        for row in got
        if row.family == "removal"
        for figure in row.figures
        if figure.part == "theirs"
    ]
    assert (noncreature_impact.CREATURES_ALONE in theirs.words) is says


def test_a_lines_own_count_holds_that_its_price_was_there():
    # .184 logged returns x .95 (a land now and then) beside .498 cyclings x .6: the two
    # Eldrazi are not asked for again
    assert 0.44 <= _figure("Eldrazi Ravager", "card draw", "yours") <= 0.52


def test_two_creatures_within_a_total_are_both_taken():
    # .876 chapters x .915 x (1 and .47: a second one, of three mana at most; of any size
    # it would be .61, 1.29 in all)
    taken = _figure("The Super Hero Civil War", "creatures taken", "theirs: taken")
    assert 1.05 <= taken <= 1.25
