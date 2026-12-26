""" "Activate only if ..." is asked like any other condition of a line, once, on the turns
the ability can be used (ADR-0070's amendment of 2026-12-25, a condition is asked once):
real cards on limited's board, each worked by hand. The three lands' shares were counted in
the logged decks of the card's own set that play it, on the turns the land lies there with
the mana."""

import pytest
from test_links_left_numbers import _figure

from mtg_utils._analysis.links import errs
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # {4}, {T}: Draw a card, .46 uses with the mana to spare (.03 on turn 5, .06 on
        # turns 7 to 9). A creature with toughness 4 or greater lies there .38 .44 .49
        # .51 .54 of turns 5 to 9: .24 uses, .22 cards (the logs: .56 uses at most, its
        # use rate not counted here: LOW)
        (test_card("Baxter Building"), 0.18, 0.56),
        # {1}{U}, {T}: Scry 2, .73 uses. A legendary creature .33 .44 .48 .51 .53 of
        # turns 4 to 8: .36 uses, each worth just under half a card: .17
        (test_card("Rivendell"), 0.13, 0.19),
        # {1}{W}, {T}: Draw a card, .73 uses. The player waits for a turn that allows
        # it: two or more attackers are there on some turn of .47 of games: .34 cards
        # (two or more attackers on .18 to .38 of turns 4 to 8, turn by turn: .17)
        (test_card("Minas Tirith"), 0.28, 0.45),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_a_land_that_asks_for_a_state_draws_on_the_turns_it_is_there(card, low, high):
    assert low < _figure(card, "card draw", "yours") < high


def test_a_sacrifice_waits_for_the_turn_it_may_be_made():
    """ "Max speed - {1}{B}, Sacrifice this enchantment: Search your library for a card":
    .81 copies come to have the mana. Three turns with a loss of the opponent's lie
    behind it by .03 .08 .15 .22 .28 .34 of turns 6 to 11; a copy ready on turn 4 is out
    for .74 .60 .46 .33 .22 .14 of them, so .14 are ever used, .17 of one ready on turn
    6, .24 on turn 8, .33 later: .16 in all (.06 on the turn of the mana alone). LOW: no
    other card's engines are counted; the logs say .47."""
    hour = test_card("Hour of Victory")
    assert 0.12 < _figure(hour, "card draw", "yours") < 0.19


def test_an_ability_used_only_once_is_kept_for_its_condition():
    """ "{1}{U}: Put a +1/+1 counter on this creature and draw a card. Activate only if
    there are seven or more cards in your graveyard and only once": seven lie there on
    .02 .08 .19 .34 .49 .61 of turns 6 to 11: ever while it is out for .09 of the copies
    of turns 2 and 3, .13 of 4 and 5, .22 of 6 and 7, .4 of 8 and 9: .17 of the .87 cast
    (.07 on the turn of the mana alone; the logs: .31 at most)."""
    shucker = test_card("Thought Shucker")
    assert 0.13 < _figure(shucker, "card draw", "yours") < 0.21


def test_what_no_file_counts_is_said_to_read_high():
    """ "Activate only if a Bird, Frog, Otter, or Rat entered the battlefield under your
    control this turn": nobody counts those four, so the general value stands, HIGH; a
    creature with toughness 4 or greater, or power 4 or greater, is counted and says no
    such word, but LOW: how often such a land is used at all is not counted."""
    village, building = test_card("Lilypad Village"), test_card("Baxter Building")
    (surveils,), (draws,) = card_draw_links(village), card_draw_links(building)
    assert errs.TO_USE in errs.of_link(surveils, village, BOARDS["limited"])
    assert errs.TO_USE.way == errs.HIGH
    assert errs.TO_USE not in errs.of_link(draws, building, BOARDS["limited"])
    for land in (building, test_card("Bonders' Enclave")):
        (link,) = card_draw_links(land)
        found = {e.row: e.way for e in errs.of_link(link, land, BOARDS["limited"])}
        assert found["R2E.large_creature.j2"] == errs.LOW


# invariant: a line that makes mana is taken turn by turn
def test_a_treasure_behind_an_activate_only_if_is_taken_turn_by_turn():
    """ "{T}: Create a Treasure token. Activate only if you've cast an instant or sorcery
    spell this turn": .54 mana that had a use, the turn's own share on each turn; held
    for the first such turn, as a card is, it would read .85, over its ceiling."""
    sanar = test_card("Sanar, Unfinished Genius // Wild Idea")
    assert 0.45 < _figure(sanar, "mana", "had a use") < 0.65
