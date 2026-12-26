"""Packet p3-bodies: Vehicles awake for good or with a counter, and the leftovers of the
bodies packets.

Each range is the hand figure a tenth either way, worked from limited's pinned figures
(the cast share of a seen copy, the turns out and the rents by kind of body)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import animated as an
from mtg_utils._analysis.links import answers, card_kinds, copy_again, learned
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import token_body_impact as tbi
from mtg_utils._analysis.links.bodies import card_made_body_links
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.countering import card_countering_links
from mtg_utils._analysis.links.creature_body import _front_tree
from mtg_utils._analysis.links.ways import as_cast

LIMITED = im.LIMITED


def _around(value: float) -> tuple[float, float]:
    return min(value * 0.9, value * 1.1), max(value * 0.9, value * 1.1)


@pytest.mark.parametrize(
    ("name", "kind", "hand"),
    [
        # crewed (a token's rent for each creature tapped); another Mount or Vehicle
        # .33 .39 .42 on turns 5, 7, 9: over the 1.8 turns out .39 of what it is worth
        # awake over crewed
        ("Spire Mechcycle", an.FOR_ANOTHER, 8.03),
        # .69 sacrifices x .95 x half of a 4/4 trampler's 7.4
        ("Phantom Train", an.GROWN, 3.34),
        # three creatures tapped (three small rents, 9) for half a flier's 5: never; its
        # crewed 2/3 alone
        ("Voyager Glidecar", an.GROWN, 6.36),
    ],
)
def test_a_vehicle_awake_without_its_crew(name: str, kind: str, hand: float) -> None:
    card = testkit.test_card(name)
    how = an.becomes(card)
    assert how is not None
    assert (how.kind, how.units) == (kind, how.units)
    assert how.units
    low, high = _around(hand)
    assert low < an.presence(card, LIMITED).value < high


def test_no_other_vehicle_to_tap_no_waking() -> None:
    card = testkit.test_card("Spire Mechcycle")
    how = an.becomes(card)
    assert how is not None
    assert how.taps == ("Mount", "Vehicle")
    shares = [an._standing(card, how, LIMITED, 5, turn) for turn in (5, 7, 9)]
    # 1 - (1 - .189)(1 - .183) on turn 5, and so on: never every copy
    assert shares == pytest.approx([0.337, 0.388, 0.417], abs=0.01)


def test_a_permanent_made_a_creature_is_no_mere_step() -> None:
    tree = _front_tree(testkit.test_card("Spire Mechcycle"))
    assert tree is not None
    unit = next(u for u in tree.units if u.origin == "ability")
    assert answers.WAKES in answers.typed(unit)
    # a counter's zero beside it answers for the counter alone
    zero = {"family": "boost", "verb": "PutCounter", "state": "zero"}
    assert answers.WAKES in answers.unanswered(answers.typed(unit), [zero])
    # a body whose size the line sets is answered for by that size
    sized = _front_tree(testkit.test_card("Restless Vents"))
    assert sized is not None
    assert all(answers.WAKES not in answers.typed(u) for u in sized.units)


def test_a_body_for_each_opponent() -> None:
    card = testkit.test_card("Slaughter Specialist")
    three = mb.made_bodies(card, im.COMMANDER).theirs
    one = mb.made_bodies(card, replace(im.COMMANDER, opponents=1)).theirs
    assert one < 0
    assert three == pytest.approx(im.COMMANDER.opponents * one)


def _again(name: str) -> dict[str, float]:
    got = fm._second_cast_read(testkit.test_card(name), LIMITED, None)
    head = f"{copy_again.HEAD}: "
    return {f.part.removeprefix(head): f.value for f in got if f.part.startswith(head)}


@pytest.mark.parametrize(
    ("name", "part", "hand"),
    [
        # .47 cast for four with its offspring x .95 x a small body made a medium one
        # (1.9 a round over 2.1 rounds) x .7 for a forage and .7 again for the second
        ("Bushy Bodyguard", "boosts: yours", 0.88),
        # .40 embalmed copies a card, each its own sacrifice and damage at the .72 kills
        # a cast of the card brings, on the .82 of the turns a six-mana embalm is paid that
        # another creature is there to give
        ("Heart-Piercer Manticore", "removal: theirs", 0.29 * 0.82),
        ("Heart-Piercer Manticore", "removal: yours: paid", 0.40 * 0.82),
    ],
)
def test_a_copy_of_the_card_has_its_lines_again(
    name: str, part: str, hand: float
) -> None:
    low, high = _around(hand)
    assert low < _again(name)[part] < high


def test_the_second_price_of_an_offspring_asks_its_condition_again() -> None:
    card = testkit.test_card("Bushy Bodyguard")
    ((_line, board, share),) = copy_again.lines(card, LIMITED)
    # every paid cast makes one copy: only the second forage is asked
    assert share == pytest.approx(board.conditional)
    # flying given to one creature asks no price: every copy's line in full
    ((_line, _board, plain),) = copy_again.lines(
        testkit.test_card("Finch Formation"), LIMITED
    )
    assert plain == pytest.approx(1)


def test_a_token_that_copies_another_creature_has_no_line_of_the_card_again() -> None:
    assert not copy_again.lines(testkit.test_card("Raise the Alarm"), LIMITED)
    assert not _again("Raise the Alarm")


def test_a_tokens_own_counter_is_in_the_tree() -> None:
    (counter,) = card_countering_links(testkit.test_card("Mage's Attendant"))
    assert (counter.delivery, counter.mana_in) == ("granted:token", 1)


def test_a_named_tokens_own_trigger_is_in_the_tree() -> None:
    weird = tbi.token_bodies(testkit.test_card("Ral and the Implicit Maze"), LIMITED)
    # chapter III is .44 of copies; a 2/2 there two turns, 3.0 a turn, less the turns
    # not reached: 2.4; its counters on it by row R2T.S3
    assert 2.1 < weird.body < 2.7
    assert "R2T.S3" in weird.rows


@pytest.mark.parametrize(
    ("name", "kind", "hand"),
    [
        # 1.35 Soldiers x 1.4 later turns out x .42 attacks a turn
        ("Fire Nation Attacks", "N9", 0.79),
        # .74 Pilots x 2.9 turns out
        ("Defend the Rider", "static:CrewContribution", 2.15),
    ],
)
def test_a_tokens_own_line_is_learned_at_its_own_turns(
    name: str, kind: str, hand: float
) -> None:
    lines = learned.learned_lines(testkit.test_card(name), LIMITED)
    (amount,) = [one.amount for one in lines if one.kind == kind]
    low, high = _around(hand)
    assert low < amount < high


# invariant: the plain card beside it is another, with no second half
def test_a_cast_only_on_a_turn_a_creature_died_waits_for_one() -> None:
    card = testkit.test_card("Grim Wanderer")
    board = as_cast(card, LIMITED)
    # either turn of a round as counted (``gates.died``), .26 on your own turn 5
    assert 0.3 < board.arrival.there[5] < 0.5
    # .871 cast on a curve; a copy that could be cast is held for a round that has one
    # (.06 .21 .33 .43 .49 .52 on turns 2 to 7) while the game goes on: .02 .07 .13 .15
    # .13 .10 .07 .04 ... cast on turns 2 to 9, about .77
    assert bp.arrived(card, LIMITED) == pytest.approx(0.871, abs=0.01)
    assert 0.70 < bp.arrived(card, board) < 0.84
    got = an.presence(card, board)
    assert got.status == "quick pass"
    # a 5/3's 15.0 on its own curve: about 2.1 of its 2.8 turns out, the early ones (a
    # large body's cheapest) lost: 13.4
    assert 12.0 < got.value < 14.8
    # a flash creature with no such line waits for nothing
    plain = testkit.test_card("Brineborn Cutthroat")
    assert as_cast(plain, LIMITED) is card_kinds.at_home(plain, LIMITED)


def test_counters_on_an_artifact_or_a_creature_are_two_options() -> None:
    card = testkit.test_card("Pizza Face, Gastromancer")
    (made,) = card_made_body_links(card)
    (laid,) = card_boost_links(card)
    assert made.option is not None
    assert laid.option is not None
    assert made.option.choice == laid.option.choice
    assert (laid.option.option, made.option.option) == (0, 1)
    # a 0/0 with three counters, once, at the first of his end steps that finds a
    # permanent of yours gone (which half it is, is the choice of the target): cast on
    # turn 5 he is out for 1, .62, .41, .24, .14 of the next, which find one .21, .26,
    # .30, .31, .32 of the time: .21 + .13 + .07 + .03 + .01 = .46 (.44 to .47 cast on
    # another), of .744 cast .33 makings x .95 x a 3/3's 14 = 4.5 (2.52 on the turn of
    # the cast alone); the logs list the trigger 1.10 times a copy
    assert made.base == 6
    low, high = _around(4.5)
    assert low < mb.made_bodies(card, LIMITED).value < high
