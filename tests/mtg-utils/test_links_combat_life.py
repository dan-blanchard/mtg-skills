"""Life on a creature's own combat damage (ADR-0070's amendment "figures where a card had
only a word: life on combat damage"): the public entry on real cards, each beside a value
worked by hand from the board's own inputs (attacks a round .42, not blocked .75, so .315
a round; the share of a use that works .95)."""

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import life_impact as li
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import BOARDS, LIMITED
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card


def _between(got, by_hand):
    low, high = sorted((by_hand * 0.96, by_hand * 1.04))
    return low <= got <= high


@pytest.mark.parametrize(
    ("name", "part", "by_hand"),
    [
        # three mana: out for 1.475 of your turns after the one it is cast on, .796 with
        # it; seven casts in ten by sneak, attacking at once:
        # (1.475 x .3 + 2.271 x .7) x .315 x .95
        ("Oroku Saki, Shredder Rising", "yours", -0.608),
        # four mana, no way round the wait: 1.173 x .315 x .95
        ("Barbed Servitor", "yours", -0.351),
        # two mana: 1.939 x .315 x .95, one life each way
        ("Krydle of Baldur's Gate", "yours", 0.580),
        ("Krydle of Baldur's Gate", "theirs", 0.580),
    ],
)
def test_a_point_a_hit_by_hand(name, part, by_hand):
    assert _between(getattr(li.life_moved(test_card(name), LIMITED), part), by_hand)


def test_half_their_life_is_more_than_a_point():
    # .441 hits x half a life total of about 15 on those turns
    got = li.life_moved(test_card("Unstoppable Slasher"), LIMITED).theirs
    assert 0.441 * 5.5 <= got <= 0.441 * 9


@pytest.mark.parametrize("board", list(BOARDS.values()), ids=list(BOARDS))
def test_two_halves_of_one_trigger_come_equally_often(board):
    # "you draw a card and lose 1 life": as many points as cards, sneak or none
    for name in ("Oroku Saki, Shredder Rising", "Barbed Servitor"):
        card = test_card(name)
        lost = -li.life_moved(card, board).yours
        assert lost > 0
        assert lost == pytest.approx(cards_gained(card, board), rel=1e-6)


def test_its_uses_by_turn_are_the_ones_its_value_adds_up():
    card = test_card("Oroku Saki, Shredder Rising")
    (link,) = card_life_links(card)
    uses = sum(n for _turn, n in li.card_use_turns(link, card, LIMITED))
    assert uses * 0.95 == pytest.approx(-li.life_moved(card, LIMITED).yours, rel=1e-3)


def test_an_equipments_bearer_hits_as_often_for_life_as_for_the_card():
    card = test_card("Sword of Fire and Ice")
    got = li.life_moved(card, LIMITED).aimed
    assert got == pytest.approx(2 * cards_gained(card, LIMITED), rel=1e-6)


def test_the_readout_says_the_figure():
    read = card_readout(test_card("Oroku Saki, Shredder Rising"), LIMITED)
    life = next(f for f in read.families if f.family == "life")
    assert any(g.part == "yours" and _between(g.value, -0.608) for g in life.figures)


# invariant: a keyword's life counts the damage itself, and stays with the body's number
def test_lifelink_keeps_its_word():
    card = test_card("Vampire Nighthawk")
    assert [li.link_status(link) for link in card_life_links(card)] == [li.COMBAT]
    assert li.life_moved(card, LIMITED).yours == 0


def test_a_condition_no_reader_answers_keeps_a_word():
    # the same trigger under a condition ("if you control five or more Ninjas"): a word,
    # never the one condition value
    card = test_card("Oroku Saki, Shredder Rising")
    (link,) = card_life_links(card)
    assert li.condition_word(link, card, LIMITED) == ""
    asks = replace(link, conditional=True)
    assert li.condition_word(asks, card, LIMITED) == li.COMBAT_ASKS
    assert li.link_moved(asks, card, LIMITED) == li.Life()
