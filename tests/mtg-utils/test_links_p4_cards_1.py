"""Puts asked in ways the graveyard supply holds no cell for, lands put from a mill or a
discard, and the card that comes back again (rows R2N.G4.c4 and R2N.step.c4)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import arriving_bodies as ab
from mtg_utils._analysis.links import asked_puts, families
from mtg_utils._analysis.links.arrivals_impact import link_arrivals
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_use import mana_with_a_use
from mtg_utils.testkit import test_card, test_card_ir


def _card(name: str) -> dict:
    test_card_ir(name)  # the trees, from the snapshot's own records
    return test_card(name)


def _creatures(name: str) -> float:
    return ab.arrivals(_card(name), LIMITED).events().yours_creature


# the hand figures, from impact/round-2/figures.md and the supply's cells
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .78 cast x .95 x a card at 4 or less there or coming (.45 on turn 5, .74 on 7,
        # .8 waited for) = .59; two at 2 or less, .16 on turn 7, .2 waited for = .15
        ("Lively Dirge", 0.67, 0.82),
        # .76 x .95 x one at 3 or less (.7) and two at 1 or less (next to none)
        ("Scout for Survivors", 0.48, 0.62),
        ("Patch Up", 0.48, 0.62),
        # it dies in .42 of its copies, another flier in .13; x .95 x a card under the
        # dead one's mana value (.4)
        ("Jackdaw Savior", 0.17, 0.25),
        # 2.3 end steps x life gained on .4 of them x a one-drop there (.12)
        ("Moseo, Vein's New Dean", 0.08, 0.13),
        # .42 attacks a turn x 1.9 turns x .5 a card at 3 or less x a dungeon's .122
        ("Barrowin of Clan Undurr", 0.036, 0.045),
        # .67 cast x .95 x a creature card there or coming (.9)
        ("Invasion of Tolvada // The Broken Sky", 0.5, 0.63),
        # it dies in .40 of its copies, x 1.135 for a four-drop with a trigger on its own
        # death, x .95 x another card of power 3 or less (.75) = .324
        ("Body Launderer", 0.28, 0.36),
        # .76 x .95 x one of the tenth that are gold among cards at 3 or less (.12)
        ("Obscura Charm", 0.07, 0.11),
    ],
)
def test_a_return_asked_in_other_ways(name, low, high):
    assert low <= _creatures(name) <= high


def _link(name: str, **asks: object):
    card = _card(name)
    return card, next(
        x
        for x in card_enter_links(card)
        if all(getattr(x, key) == value for key, value in asks.items())
    )


def test_a_total_brings_its_second_card():
    """One card under the total alone is fewer than "up to two" with it."""
    card, link = _link("Lively Dirge", verb="ChangeZone")
    row, arms = asked_puts.arms(link, card, LIMITED)
    assert row == asked_puts.ROW
    assert len(arms) == 2
    assert arms[0][0] == 1
    assert 0 < arms[1][0] < 0.5


def test_a_dungeon_is_seldom_done():
    """Without its condition the return would come eight times as often."""
    card, link = _link("Barrowin of Clan Undurr", verb="ChangeZone")
    with_it = link_arrivals(link, card, LIMITED).events.yours_creature
    free = replace(link, conditional=False, asks_for="", unpriced=())
    assert with_it * 8 < link_arrivals(free, card, LIMITED).events.yours_creature


def test_a_life_gain_opens_moseos_end_step():
    card, link = _link("Moseo, Vein's New Dean", verb="ChangeZone")
    row, arms = asked_puts.arms(link, card, LIMITED)
    free = replace(link, conditional=False, asks_for="")
    assert row == asked_puts.ROW
    assert arms[0][0] < 0.6 * asked_puts.arms(free, card, LIMITED)[1][0][0]


def test_a_condition_nobody_reads_stays_unread():
    card, link = _link("Barrowin of Clan Undurr", verb="ChangeZone")
    other = replace(link, asks_for="SomethingElse")
    assert asked_puts.arms(other, card, LIMITED) == ("", ())


def test_the_card_that_set_it_off_is_among_the_dead():
    """Jackdaw Savior watches itself beside your other fliers."""
    card, link = _link("Jackdaw Savior", verb="ChangeZone")
    assert link.itself_too
    others = replace(link, itself_too=False)
    both = link_arrivals(link, card, LIMITED).events.yours_creature
    assert both > 2.5 * link_arrivals(others, card, LIMITED).events.yours_creature


def test_milled_lands_are_the_mana_familys():
    """Two cards an attack (1.3 a copy), .42 of them lands, a mana each."""
    card = _card("Hedge Shredder")
    assert not [x for x in card_enter_links(card) if x.verb == "ChangeZone"]
    (land,) = [x for x in card_mana_links(card) if x.kind == "land"]
    assert land.if_it_is_one
    assert land.tapped
    assert 0.4 <= mana_with_a_use(card, LIMITED).yours <= 0.7


def test_a_discarded_land_is_no_arriving_creature():
    """Silvan Reveler: the kind stands on the condition."""
    card = _card("Silvan Reveler")
    assert _creatures("Silvan Reveler") == 0
    assert [x.kind for x in card_mana_links(card)] == ["land"]


def test_a_card_that_comes_back_again():
    """Nine-Lives Familiar returns from its next death too, once each for the others."""
    card, link = _link("Nine-Lives Familiar", itself=True)
    assert link.comes_again
    once = ab.link_arrived(
        replace(link, comes_again=False, own_death=True), card, LIMITED
    )
    more = ab.link_arrived(link, card, LIMITED)
    assert once.events.yours_creature < more.events.yours_creature
    assert more.events.yours_creature < 2 * once.events.yours_creature


def test_a_die_row_is_read_at_its_share():
    """Loathsome Troll: "20: Return this card to the battlefield tapped"."""
    card, link = _link("Loathsome Troll", itself=True)
    got = ab.link_arrived(link, card, LIMITED).events.yours_creature
    whole = ab.link_arrived(
        replace(link, branch=()), card, LIMITED
    ).events.yours_creature
    assert got == pytest.approx(whole / 20)


def test_a_creature_of_an_opponents_library():
    """Bribery: .7 cast x .95 x a creature card in a whole library (1)."""
    assert 0.6 <= _creatures("Bribery") <= 0.73


def test_the_rows_are_on_the_parts():
    for name, row in (
        ("Lively Dirge", asked_puts.ROW),
        ("Barrowin of Clan Undurr", asked_puts.DUNGEON_ROW),
    ):
        card = _card(name)
        parts = [link_arrivals(x, card, LIMITED) for x in card_enter_links(card)]
        assert any(row in str(p.inputs) for p in parts)
    assert families.FAMILIES
