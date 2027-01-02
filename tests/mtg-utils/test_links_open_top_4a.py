"""Slice open-top-4a: tokens, returns, removal and taps (ADR-0070's amendment of the same
name). Each range stands round a figure worked by hand on limited's counted board, from
the card's text, its own log and the board's rows."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import (
    deaths,
    token_bodies,
    token_body_impact,
    token_counts,
)
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout

COUNTED = BOARDS["limited"]
BODIES = "creature tokens' bodies"
REMOVAL = "removal"


def _figure(name: str, family: str, part: str = "yours", board=COUNTED) -> float:
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


def test_a_copy_of_the_token_that_entered_asks_for_no_token_of_yours():
    """Kambal copies the opponent's token as it enters: .348 logged triggers, each a
    tapped 1/1 of about 3.7 points: 1.3."""
    card = testkit.test_card("Kambal, Profiteering Mayor")
    (link,) = token_bodies.card_token_body_links(card)
    assert link.needs == token_bodies.THE_EVENTS
    assert 1.0 <= _figure(card["name"], BODIES) <= 1.5


# invariant: a copy of a token you must have already is asked for as before
@pytest.mark.parametrize("name", ["Caretaker's Talent"])
def test_a_copy_of_a_token_of_yours_still_asks_for_one(name):
    (link,) = token_bodies.card_token_body_links(testkit.test_card(name))
    assert link.needs == token_bodies.A_TOKEN


def test_each_permanent_destroyed_gives_its_controller_an_angel():
    """Soul of Emancipation's .51 casts destroy .9 of their creatures, and each leaves a
    3/3 flier of theirs, about 16 points a piece: 14.5; one Angel a cast would be 8."""
    name = "Soul of Emancipation"
    assert 0.7 <= _figure(name, REMOVAL, "theirs") <= 1.0
    assert -17.0 <= _figure(name, "bodies made (no token)", "theirs") <= -11.0


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # X is the life gained this turn: a gain on about .6 of such casts, a Food's 3
        # kills four in five: .67 of any size x .6 x .8 = .32
        ("Gumdrop Poisoner", 0.22, 0.42),
        # X is its power as it is given up: .238 logged uses, a 1/1 with about one
        # counter by then: two kills half to two thirds: .15
        ("Stalactite Stalker", 0.125, 0.20),
    ],
)
def test_a_size_that_is_mostly_small_kills_what_it_can(name, low, high):
    assert low <= _figure(name, REMOVAL, "theirs") <= high


def test_a_tap_held_for_as_long_as_the_card_stays_counts_each_turn_left_once():
    """Shipbreaker Kraken: .36 creatures tapped, mostly on turns 8 to 11, each down for the
    untap steps left of such a game while it stays, about .9: .33; the turn's own reach
    taken off twice left .13."""
    down = _figure("Shipbreaker Kraken", "taps", "theirs: kept down")
    assert 0.30 <= down <= 0.42


def test_a_return_paid_with_evidence_waits_for_the_graveyard():
    """Lamplight Phoenix dies .552 times a copy (its log); evidence 4 is there on .12 of
    turn 5, .36, .63, .83 of turn 8: .35 returns."""
    assert 0.30 <= _figure("Lamplight Phoenix", "arrivals", "yours creature") <= 0.42


# invariant: a return that asks no payment comes with every death its log counts
@pytest.mark.parametrize(
    ("name", "low"), [("Infernal Vessel", 0.55), ("Young Wolf", 0.38)]
)
def test_a_return_that_asks_nothing_is_as_it_was(name, low):
    assert _figure(name, "arrivals", "yours creature") >= low


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # 1.23 end steps with a prime number of lands (its log): one Primo at a time (CR
        # 704.5j), so about .8 of the turns of Primos side by side, 18.7 points: 15
        ("Zimone, All-Questioning", 11.5, 15.5),
        # .62 logged uses, each of which exiles the Nightmare before it, about .16 of them
        # a copy with most of their turns to come: 5.4 side by side, so 4.3
        ("Abyssal Harvester", 3.7, 4.8),
    ],
)
def test_a_token_that_ends_the_last_one_is_there_alone(name, low, high):
    assert low <= _figure(name, BODIES) <= high


def test_the_chapter_that_takes_its_tokens_away_ends_their_turns():
    """The Apprentice's Folly: a Reflection of chapter I holds two rounds, one of II one
    (III sacrifices them all): .65 x 6 and .27 x 3.5 points, where staying as other
    tokens do they held 7.6."""
    assert 4.0 <= _figure("The Apprentice's Folly", BODIES) <= 5.4


def test_a_maker_that_asks_for_none_there_ends_no_token():
    """Rufus Shinra makes Darkstar only where you control none: what it made stays."""
    card = testkit.test_card("Rufus Shinra")
    (made,) = token_bodies.card_token_body_links(card)
    assert not token_counts.one_at_a_time(made)


def test_a_card_that_doubles_your_tokens_doubles_its_own():
    """Elspeth, Storm Slayer: .94 logged +1s, two Soldiers each (CR 614.1a): 1.9 of 4.4
    points."""
    assert 1.7 <= _figure("Elspeth, Storm Slayer", "tokens") <= 2.0
    assert 7.5 <= _figure("Elspeth, Storm Slayer", BODIES) <= 9.1


# invariant: what its own line makes in place of a token is no second token
def test_a_replacement_that_changes_the_kind_multiplies_none():
    card = testkit.test_card("Moonlit Meditation")
    made = token_bodies.card_token_body_links(card)
    assert all(token_counts.its_own_times(card, one) == 1 for one in made)


def test_what_a_creature_hit_deals_back_kills_it_only_at_its_size():
    """Polukranos is 5/5 and more as it becomes monstrous (.35 logged), and a creature
    its X kills seldom has power 5."""
    assert 0 < _figure("Polukranos, World Eater", REMOVAL) <= 0.08
    assert 0.25 <= _figure("Polukranos, World Eater", REMOVAL, "theirs") <= 0.4


def test_a_mount_that_exiles_itself_at_end_of_combat_enters_again():
    """Fortune, Loyal Steed: .63 attacks while saddled, each of which brings back Fortune
    and .8 of a saddler: 1.1 re-entries."""
    assert 1.0 <= _figure("Fortune, Loyal Steed", REMOVAL, "yours: re-entered") <= 1.2


# invariant: the "it" a delayed trigger exiles is what the line returned
@pytest.mark.parametrize("name", ["Whip of Erebos"])
def test_what_a_delayed_trigger_exiles_is_the_card_returned(name):
    links = deaths.card_leave_links(testkit.test_card(name), "you")
    assert [one.whose for one in links if one.to == "exile"] == ["yours"]


# invariant: a walker that paid 2 of her 3 loyalty makes no second one the turn after
def test_a_walker_that_paid_loyalty_for_a_token_ends_it_on_no_next_turn():
    card = testkit.test_card("Nissa, Vastwood Seer // Nissa, Sage Animist")
    named = [m for m in token_bodies.card_token_body_links(card) if m.one_of_a_name]
    assert named
    assert not any(map(token_counts.one_at_a_time, named))


def test_a_copy_made_where_a_price_is_paid_is_said():
    """Springheart Nantuko: 2.2 tokens read as the 1/1 each; a bestowed one may make a
    copy of its bearer, which the figure leaves out and says so."""
    card = testkit.test_card("Springheart Nantuko")
    assert token_body_impact.token_bodies(card, COUNTED).said == (
        token_body_impact.OR_A_COPY,
    )
    others = testkit.test_card("Caretaker's Talent")
    assert token_body_impact.OR_A_COPY not in (
        token_body_impact.token_bodies(others, COUNTED).said
    )


# invariant: a creature that exiles itself BEFORE the wait is away for a round, which no
# number of its body reads, so its exile stays a word and no re-entry
def test_an_exile_before_the_wait_is_not_read_as_one_after_it():
    links = deaths.card_leave_links(testkit.test_card("Meandering Towershell"), "you")
    assert [one for one in links if one.to == "exile"] == []


def test_a_token_its_own_line_takes_away_is_no_creature_removed():
    """The Nightmare an Abyssal Harvester exiles for the next is off its own token's
    turns, and no creature of the average deck's (G777 (3): one price, one family)."""
    assert _figure("Abyssal Harvester", REMOVAL) == 0


# invariant: the words alone are new
def test_a_rooms_other_door_makes_the_demon_this_one_asks_for():
    """Unholy Annex: 2.195 logged end steps, the Ritual Chamber's Demon (.81 a copy) out
    on .9 of those 2.2, a share of .41: 1.7 drained and as much gained, 2.5 lost on
    the other 1.3."""
    name = "Unholy Annex // Ritual Chamber"
    assert 1.3 <= _figure(name, "life", "theirs") <= 1.9
    assert -1.8 <= _figure(name, "life") <= -0.7
