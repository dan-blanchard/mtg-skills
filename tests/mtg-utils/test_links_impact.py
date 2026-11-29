"""The impact number (``_analysis.links.impact``) on real cards (ADR-0056).
The tests pin what the arithmetic orders, never a number a constant sets."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links.deaths import (
    card_death_waits,
    card_leave_links,
    feeds,
)
from mtg_utils._analysis.links.impact import (
    COMMANDER,
    LIMITED,
    counted_links,
    impact,
    per_use,
    turns_out,
    uses,
)
from mtg_utils.testkit import test_card


def _theirs(name: str, *, dies: bool = True) -> float:
    return impact(test_card(name), COMMANDER, "theirs", dies=dies)[0]


def _yours(name: str) -> float:
    return impact(test_card(name), COMMANDER, "yours", dies=True)[0]


@pytest.mark.parametrize(
    ("more", "less"),
    [
        # every creature against one
        ("Wrath of God", "Doom Blade"),
        # one side's creatures small enough against one creature
        ("Massacre Wurm", "Doom Blade"),
        # each of your turns against once
        ("Royal Assassin", "Doom Blade"),
        # each opponent against one opponent
        ("Fleshbag Marauder", "Cruel Edict"),
        # a sweep each turn against a sweep once
        ("Pestilence", "Massacre Girl"),
        # 13 damage against 1 to each creature
        ("Blasphemous Act", "Massacre Girl"),
    ],
)
def test_more_creatures_dying_is_more_impact(more, less):
    assert _theirs(more) > _theirs(less) > 0


def test_a_one_sided_sweep_kills_none_of_yours():
    assert _yours("Massacre Wurm") == 0
    assert _yours("Wrath of God") > 0


def test_an_exile_is_no_death_and_is_a_leave():
    assert _theirs("Swords to Plowshares") == 0
    assert _theirs("Swords to Plowshares", dies=False) > 0


def test_your_own_outlet_kills_yours_and_none_of_theirs():
    """Viscera Seer sacrifices your creatures each turn, and no more of them
    than you ever have."""
    assert _theirs("Viscera Seer") == 0
    ever = COMMANDER.your_creatures + COMMANDER.arrivals * turns_out(1, COMMANDER)
    assert COMMANDER.turns / 2 < _yours("Viscera Seer") <= ever


def test_a_sweep_takes_the_creatures_that_are_there():
    (wrath,) = card_leave_links(test_card("Wrath of God"))
    assert per_use(wrath, LIMITED, "theirs") == pytest.approx(LIMITED.creatures)
    assert per_use(wrath, COMMANDER, "theirs") == pytest.approx(
        COMMANDER.opponents * COMMANDER.creatures
    )


def test_bigger_damage_kills_more_of_a_board():
    (act,) = card_leave_links(test_card("Blasphemous Act"))
    weak = replace(act, amount=1)
    assert per_use(act, COMMANDER, "theirs") > per_use(weak, COMMANDER, "theirs")


def test_an_ability_that_asks_more_mana_goes_off_less_often():
    sorcerer = next(
        link
        for link in card_leave_links(test_card("Prodigal Sorcerer"))
        if link.route == "damage"
    )
    dear = replace(sorcerer, mana=8)
    assert uses(sorcerer, 3, COMMANDER) == turns_out(3, COMMANDER)
    assert 0 < uses(dear, 3, COMMANDER) < uses(sorcerer, 3, COMMANDER)


def test_a_dearer_card_is_cast_in_fewer_games():
    """A one-shot goes off in the share of games that reach the turn it can
    be cast: nearly all for two mana, about half of limited's for nine."""
    (blade,) = card_leave_links(test_card("Doom Blade"))
    assert uses(blade, 2, LIMITED) == 1
    assert 0.4 < uses(blade, 9, LIMITED) < 0.7
    assert uses(blade, 40, LIMITED) == 0
    assert turns_out(2, LIMITED) > turns_out(6, LIMITED) > 0


def test_a_sacrifice_trigger_counts_no_destroy():
    """Mazirek, Kraul Death Priest waits for a sacrifice: Wrath of God destroys,
    Fleshbag Marauder makes each player sacrifice."""
    (wait,) = card_death_waits(test_card("Mazirek, Kraul Death Priest"))

    def fed(name: str) -> float:
        return impact(
            test_card(name), COMMANDER, "theirs", accepts=lambda link: feeds(link, wait)
        )[0]

    assert fed("Wrath of God") == 0
    assert fed("Fleshbag Marauder") > 0


def test_a_card_sacrifices_itself_once():
    """Sakura-Tribe Elder's "Sacrifice this creature" is one death however
    long the game runs."""
    assert _yours("Sakura-Tribe Elder") == 1


def test_a_modal_spell_whose_every_mode_removes_has_no_mode_share():
    """Fire Magic's three modes are three sizes of damage to each creature:
    whichever is chosen, creatures die. Seeker's Folly's other mode makes an
    opponent discard, so its sweep keeps the share."""
    assert {link.modes for link in counted_links(test_card("Fire Magic"))} == {0}
    assert {link.modes for link in counted_links(test_card("Seeker's Folly"))} == {2}
