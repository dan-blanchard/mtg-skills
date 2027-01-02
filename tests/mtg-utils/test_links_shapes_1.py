"""Eight shapes a judged sample found read wrongly, each mended in its shared function.

Each range stands round a figure worked by hand from limited's pinned inputs (the casts a
seen copy makes by mana value, the stay, ``event_rates`` / ``turn_counts``, the counted
shares), about a tenth either way.
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import paid
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.value_readout import card_readout


def figure(name: str, family: str, part: str) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), LIMITED).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # ITS OWN DEATH: a two-drop is cast .87 and leaves in .47 of the games
        # (stay.json), 1.2 times that with a death trigger (own_death_leaves.json); its
        # trigger kills .39 of what it may
        ("Front Porch Sentries", "removal", "theirs", 0.195, 0.237),
        # -X/-X, X its power: .43 logged deaths, a 1/1 on .41 of them and a 2/2 by the
        # connive's counter on .59: a creature that small is there .46 and .8 of the time
        ("Raffine's Silencer", "removal", "theirs", 0.25, 0.32),
        # A TOKEN'S OWN DEATH: .43 Imps, about .35 of them die in time, 2 damage; MKM
        # casts .78 of the average deck's instants and sorceries
        (
            "Judith, Carnage Connoisseur",
            "life",
            "theirs",
            0.212,
            0.26,
        ),  # casts counted (G731; worked: Archmage of Runes)
        # .76 Devils made, .43 of them die: beside the spell's own damage of .725
        ("Make Mischief", "life", "aimed", 0.96, 1.16),
        # a spell's own cost: a land where no artifact (.25) or enchantment is there
        ("Angelic Purge", "removal", "yours: paid land", 0.42, 0.52),
        ("Angelic Purge", "removal", "yours: paid artifact", 0.17, 0.22),
        ("Angelic Purge", "removal", "yours: paid", 0.0, 0.0),
        ("Deadly Dispute", "removal", "yours: paid artifact", 0.17, 0.22),
        ("Deadly Dispute", "removal", "yours: paid", 0.49, 0.60),
        # "you may sacrifice an artifact. When you do": .79 arrivals x .7
        ("Selfcraft Mechan", "removal", "yours: paid artifact", 0.50, 0.61),
        # a look for one kind: .704 found, 1.08 there, a quarter for the rest
        ("Frontier Seeker", "card draw", "yours", 0.60, 0.73),
        ("Floriferous Vinewall", "card draw", "yours", 1.01, 1.24),
        # two creature cards in your graveyard: .05 .17 .33 .50 on turns 4 to 7
        (
            "Undercover Skrull",
            "boosts",
            "yours",
            0.983,
            1.20,
        ),  # the step on the same creature, 2026-12-25
        # the second Ally of a turn: .1 of turns, 1.9 turns out and the arrival's
        ("South Pole Voyager", "card draw", "yours", 0.20, 0.30),
        ("Harvestrite Host", "card draw", "yours", 0.12, 0.17),
        # a permanent every cast takes back to your hand: a land, once a cast (.87);
        # one the card's own entering takes back is the effect's, no price
        ("Fear of Isolation", "removal", "yours: paid", 0.79, 0.95),
        ("Kor Skyfisher", "removal", "yours: paid", 0.0, 0.0),
    ],
)
def test_the_mended_readings(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= figure(name, family, part) <= high


def test_a_price_another_way_of_casting_asks_stays_with_that_way() -> None:
    # bargain is charged on the casts that pay it, never as the spell's own cost
    assert not paid.given(testkit.test_card("Candy Grapple"), LIMITED)


def test_what_an_if_you_do_waits_on_is_paid_as_often_as_what_it_buys() -> None:
    # the card and the counter come at the condition value, so the artifact does too
    mechan = testkit.test_card("Selfcraft Mechan")
    price = next(one for one in paid._payments(mechan) if one.paid_on_resolution)
    assert paid.bought(mechan, price, LIMITED).chance == LIMITED.conditional


def test_a_look_that_takes_any_card_counts_every_card_passed_over() -> None:
    # Impulse looks at four and keeps any one: a card and three quarters a cast
    assert 1.2 <= figure("Impulse", "card draw", "yours") <= 1.45
