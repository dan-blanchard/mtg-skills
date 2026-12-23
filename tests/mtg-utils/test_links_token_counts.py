"""How many tokens a card makes (ADR-0070's amendment of that name): the counted
numbers, an X paid, and a repeating maker's condition, through the public entries on
real cards; the hand values are the work order's (``impact/token-counts/hand.py``)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from mtg_utils._analysis.links import having, how_many, token_counts
from mtg_utils._analysis.links.answers import NO_RATE, OWN_COPIES
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    bodies,
    body_worth,
)
from mtg_utils._analysis.links.token_body_impact import token_bodies
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Secure the Wastes", (3.4, 3.8), (2.8, 3.4)),
        ("Avenger of Zendikar", (3.6, 4.0), (1.9, 2.6)),
    ],
)
def test_a_counted_number_is_its_mean_on_the_turn(name, limited, brawl):
    card = test_card(name)
    assert limited[0] < bodies(card, LIMITED) < limited[1]
    assert brawl[0] < bodies(card, BRAWL) < brawl[1]
    assert token_bodies(card, LIMITED).body > 4 * bodies(card, LIMITED)


def test_two_for_each_x_and_a_token_for_each_opponent():
    plain, twice = test_card("Secure the Wastes"), test_card("Pest Infestation")
    # {X}{X}{G}: half the X, two tokens for each
    assert bodies(twice, LIMITED) == pytest.approx(bodies(plain, LIMITED), rel=0.35)
    adeline = test_card("Adeline, Resplendent Cathar")
    assert bodies(adeline, COMMANDER) > 2 * bodies(adeline, LIMITED)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Xerex Strobe-Knight", 0.10, 0.18),
        ("Hidden Stockpile", 1.08, 1.18),
    ],
)
def test_a_repeating_condition_a_file_counts(name, low, high):
    assert low < bodies(test_card(name), LIMITED) < high


def test_an_uncounted_condition_reads_one_use_and_keeps_its_count():
    card = test_card("The Book of Exalted Deeds")  # three or more life in a turn
    got = token_bodies(card, LIMITED)
    assert 7.8 < got.body < 8.8
    assert "TK.4" in got.rows
    assert not got.left
    assert bodies(card, LIMITED) == pytest.approx(2.02, abs=0.01)
    angel = token_bodies(test_card("Resplendent Angel"), LIMITED)
    assert 12.8 < angel.body < 13.8


def test_one_use_is_never_more_than_the_repeating_reading():
    card = test_card("Eomer of the Riddermark")
    (link,) = card_body_links(card)
    read = token_counts.as_read(card, link, LIMITED)
    assert body_worth(card, read, LIMITED) <= body_worth(card, link, LIMITED)


@pytest.mark.parametrize("name", ["Hangarback Walker", "Hooded Hydra"])
def test_a_number_nothing_counts_reads_one(name):
    card = test_card(name)
    got = token_bodies(card, LIMITED)
    assert 7.7 < got.body < 9.4
    assert "TK.5" in got.rows
    assert not got.left
    assert 0.8 < bodies(card, LIMITED) < 0.9


def test_the_cards_own_other_copies_read_nothing():
    card = test_card("Hare Apparent")
    (link,) = card_body_links(card)
    assert link.counts == token_counts.OWN_COPIES
    got = token_bodies(card, LIMITED)
    assert (got.body, got.left) == (0.0, (OWN_COPIES,))


@pytest.mark.parametrize("name", ["Death-Priest of Myrkul", "Kavaron Harrier"])
def test_a_price_nobody_counts_is_unread(name):
    got = token_bodies(test_card(name), LIMITED)
    assert (got.body, got.left) == (0.0, (NO_RATE,))


@pytest.mark.parametrize(
    ("name", "count"),
    [("Honden of Life's Web", 1.15), ("Go-Shintai of Shared Purpose", 1.35)],
)
def test_a_permanent_counts_itself_among_what_it_counts(name, count):
    assert bodies(test_card(name), LIMITED) >= count


def test_an_arm_of_a_choice_keeps_its_own_reading():
    card = test_card("Scouring Swarm")
    assert bodies(card, LIMITED) == pytest.approx(1.14, abs=0.01)
    assert bodies(card, COMMANDER) == pytest.approx(1.0345, abs=0.005)
    assert 7.6 < token_bodies(card, LIMITED).body < 8.4


@pytest.mark.parametrize(
    "name",
    ["Ocelot Pride", "Of Herbs and Stewed Rabbit", "Ob Nixilis, the Ascended"],
)
def test_a_supply_of_the_cards_own_is_not_the_average_decks(name):
    card = test_card(name)
    (link,) = card_body_links(card)
    assert token_counts.holds(card, link, LIMITED) is None
    assert token_counts.number_on(card, link, LIMITED) is None


# each end step, so the opponent's turns count too
def test_each_players_step_adds_both_turns():
    assert bodies(test_card("Crested Sunmare"), LIMITED) == pytest.approx(
        0.21, abs=0.005
    )


def test_krenko_counts_itself():
    assert bodies(test_card("Krenko, Mob Boss"), LIMITED) > 0.50


def test_a_creature_that_died_is_counted_where_it_was():
    card = test_card("Denethor, Ruling Steward")
    assert bodies(card, LIMITED) == pytest.approx(0.29, abs=0.005)


# invariant: a printed number, with no condition or on a counted event, is not moved
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Hordeling Outburst", 2.288, 1.785),
        ("Bitterblossom", 2.33, 2.27),
        ("Rampaging Baloths", 0.343, 0.349),
    ],
)
def test_a_printed_number_is_unmoved(name, limited, brawl):
    card = test_card(name)
    assert bodies(card, LIMITED) == pytest.approx(limited, abs=0.006)
    assert bodies(card, BRAWL) == pytest.approx(brawl, abs=0.006)


def test_three_on_every_turn_is_three_fixed_tokens(monkeypatch):
    card = test_card("Secure the Wastes")
    monkeypatch.setattr(how_many, "x_paid", lambda *_a: ((3, 1.0),))
    three = bodies(card, LIMITED)
    monkeypatch.setattr(how_many, "x_paid", lambda *_a: ((1, 1.0),))
    assert three == pytest.approx(3 * bodies(card, LIMITED), rel=1e-12)


def test_what_the_links_say():
    (made,) = card_body_links(test_card("Secure the Wastes"))
    assert (made.counts, made.count_times) == (how_many.PAID_X, 1)
    asks = {
        "Xerex Strobe-Knight": (token_counts.SECOND_SPELL, 1, False),
        "Ob Nixilis, the Ascended": (having.GAINED, 1, False),
        "The Book of Exalted Deeds": None,
    }
    for name, want in asks.items():
        assert [link.asks for link in card_body_links(test_card(name))] == [want]


# invariant: the module holds no figure of its own
def test_the_module_types_in_no_number():
    tree = ast.parse(Path(token_counts.__file__).read_text(encoding="utf-8"))
    numbers = {
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float)
    }
    assert numbers <= {0, 1}
