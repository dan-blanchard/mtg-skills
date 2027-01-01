"""Life of "that player": the player an instruction before it names, the one a creature
of yours hits, and no player at all where "that permanent" is meant."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import card_kinds
from mtg_utils._analysis.links import life_impact as li
from mtg_utils._analysis.links.impact import BOARDS, LIMITED
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card


def _near(got, by_hand):
    low, high = sorted((by_hand * 0.97, by_hand * 1.03))
    return low <= got <= high


# invariant: Ninja's Blades is read at each hit since "a trigger handed to the creature it
# is on", whose slice left this row at one hit a copy; the other rows stand as they were
@pytest.mark.parametrize(
    ("name", "by_hand"),
    [
        # the player it makes sacrifice gains the toughness: casts x delivered x mean
        # toughness, a gain of theirs
        ("Devour Flesh", -0.7827 * 0.95 * 2.48),
        # two Thopters and the 1.42 artifacts you have beside them in DFT (.989 over every
        # set), at five mana
        ("Haunt the Network", 0.675 * 0.95 * 3.42),
        # each hit of the creature it is on: 2.07 own turns after the one it comes on (its
        # Hero is new that turn), .42 attacks a turn, .75 of them hits; the discarded card
        # is one of your hand, lands in: the nonland mean at .575 of a deck's cards
        ("Ninja's Blades", 2.07 * 0.42 * 0.75 * 0.95 * 3.008 * 0.575),
    ],
)
def test_that_player_by_hand(name, by_hand):
    card = test_card(name)
    got = li.life_moved(card, card_kinds.at_home(card, LIMITED))
    assert _near(got.theirs, by_hand)
    assert got.aimed == 0
    (family,) = (f for f in card_readout(card, LIMITED).families if f.family == "life")
    assert [f.value for f in family.figures if f.part == "theirs"] == [got.theirs]


@pytest.mark.parametrize("board", list(BOARDS.values()), ids=list(BOARDS))
def test_the_player_made_to_sacrifice_gains_on_every_board(board):
    got = li.life_moved(test_card("Devour Flesh"), board)
    assert got.theirs < 0 == got.yours == got.aimed


@pytest.mark.parametrize("board", list(BOARDS.values()), ids=list(BOARDS))
def test_damage_to_that_permanent_moves_no_life(board):
    # "instead it deals 3 damage to that permanent": never three life
    torch = test_card("Torch the Tower")
    assert card_life_links(torch) == ()
    got = li.life_moved(torch, board)
    assert (got.yours, got.theirs, got.everyone, got.aimed, got.left) == (
        0,
        0,
        0,
        0,
        (),
    )


# invariant: a player who is only targeted was life before, and a reading of "that
# permanent" that took every named target for one would lose it
def test_damage_to_a_player_only_targeted_is_life():
    # "choose another target player. The Lord of Pain deals damage ... to the chosen
    # player": what was only targeted is a player here, not a permanent
    links = card_life_links(test_card("The Lord of Pain"))
    assert {
        link.whose for link in links if link.delivery == "triggered:cast_spell"
    } == {
        "yours",
        "theirs",
    }


def test_damage_to_the_creature_only_targeted_moves_no_life():
    # "It deals damage equal to its power to itself"; its controller loses 2 beside it
    (link,) = card_life_links(test_card("Wisecrack"))
    assert (link.whose, link.amount) == ("controller_of", 2)


def test_that_player_of_a_spell_is_the_one_it_targets():
    # phase types it as an event's player, and a spell has no event
    (link,) = card_life_links(test_card("Structural Collapse"))
    assert (link.whose, link.amount) == ("chosen", 2)


def test_the_player_an_equipments_bearer_hits_is_an_opponent():
    sword = card_life_links(test_card("Sword of War and Peace"))
    assert {link.whose for link in sword if link.route == "damage"} == {"theirs"}


# invariant: nobody names the player, before or after
def test_a_player_nobody_names_keeps_the_word():
    # "unsized" stays where no instruction and no event says whose life it is
    vise = card_life_links(test_card("Black Vise"))
    assert [li.link_status(link) for link in vise] == [li.NO_SIDE]
    # "if target player has exactly 10 life, ~ deals 10 damage to that player": the
    # player phase has as the target since v0.155.0
    (rite,) = card_life_links(test_card("Hidetsugu's Second Rite"))
    assert (rite.whose, li.link_status(rite)) == ("chosen", "")
