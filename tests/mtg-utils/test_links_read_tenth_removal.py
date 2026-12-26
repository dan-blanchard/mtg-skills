"""What the read-through's tenth found on removal and taps: a trigger on the card's
own cast is added to its other abilities; "red or green" is one narrowing, not two; a price in counters you may not have opens
the line."""

import pytest

from mtg_utils._analysis.links import impact, opened, tap_impact, taps
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.ways import as_cast
from mtg_utils.testkit import test_card


# invariant: the total is both links', each read by the row its card is cast by
@pytest.mark.parametrize("board", [impact.LIMITED, impact.BRAWL])
def test_when_you_cast_this_spell_is_added_to_the_attack(board):
    one = test_card("Cityscape Leveler")
    each = [
        impact.card_link_impact(one, link, as_cast(one, board), "theirs")
        for link in card_leave_links(one)
        if link.whose == "either"
    ]
    assert len(each) == 2
    total = impact.impact(one, board, "theirs")[0]
    assert sum(each) * 0.99 < total < sum(each) * 1.01
    assert total > 1.3 * max(each)


def test_a_whenever_you_cast_trigger_is_counted():
    """Of a kind and dear: as often as a spell of mana value 6 or more, x .7."""
    links = card_leave_links(test_card("Kozilek's Return"))
    assert not any(impact._unrated_trigger(link) for link in links)


def test_red_or_green_is_one_narrowing():
    one = test_card("Tidebinder Mage")
    links = taps.card_tap_links(one)
    assert {link.narrowed for link in links} == {
        ("Either:HasColor:Green|HasColor:Red",)
    }
    assert tap_impact.permanents_tapped(one, impact.LIMITED).tapped > 0.4


@pytest.mark.parametrize("board", [impact.LIMITED, impact.BRAWL, impact.COMMANDER])
def test_counters_it_may_not_have_leave_the_removal_unsized(board):
    one = test_card("Retribution of the Ancients")
    assert impact.impact(one, board, "theirs") == (0.0, None)
    words = opened.open_lines(one)
    assert [line.word for line in words.values()] == ["counters it may not have"]
