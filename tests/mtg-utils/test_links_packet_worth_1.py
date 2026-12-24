"""The mends of the road's second round, packet worth-1: life, mana, cost, protection.
A range is a hand figure worked from limited's pinned figures, a tenth either way (the
arithmetic beside it), unless the comment says otherwise."""

import pytest

from mtg_utils._analysis.links.choices import card_options
from mtg_utils._analysis.links.cost_impact import mana_saved
from mtg_utils._analysis.links.draw_impact import cards_lost
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_use import mana_with_a_use
from mtg_utils._analysis.links.protection_impact import protected
from mtg_utils._analysis.links.ways import must_pay
from mtg_utils.testkit import test_card


def _near(value: float, hand: float) -> bool:
    return 0.9 * hand <= value <= 1.1 * hand


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # {B}{R} at .94 used, .871 cast, an opponent's loss .35 over a two-drop's turns
        ("Flamecache Gecko", 2 * 0.94 * 0.871 * 0.35),
        # {R}{R}{R} read to two, .789 cast, .482 over a four-drop's turns
        ("Famished Foragers", 2 * 0.94 * 0.789 * 0.482),
        # one Treasure .68 used, .782 cast, .75 of such creatures die that turn
        ("Fake Your Own Death", 0.68 * 0.782 * 0.75),
        # it reads each player's lands no more; a land's own mana in other colours: none
        ("Rakish Revelers", 0),
        # a spell's own mana beside its damage: .674 cast, 1.1 of three mana used
        ("Narset's Rebuke", 0.674 * 1.1),
    ],
)
def test_mana_that_had_a_use(name: str, hand: float) -> None:
    got = mana_with_a_use(test_card(name), LIMITED)
    assert _near(got.yours, hand) if hand else got.yours == 0
    assert got.theirs == 0


def test_a_targeted_holder_is_the_one_you_choose() -> None:
    (link,) = card_mana_links(test_card("Rakish Revelers"))
    assert (link.whose, link.chosen) == ("either", True)
    # a static over every land is still each player's
    assert {x.whose for x in card_mana_links(test_card("Toxicrene"))} == {"each"}


@pytest.mark.parametrize(
    ("name", "side", "hand"),
    [
        # 5.47 life over the Aura's stay, on the third of casts its -2/-2 does not kill
        ("Stab Wound", "theirs", 5.47 * 0.32),
        # .763 cast, .95 delivered, ONE past the creature (a counted amount)
        ("Gandalf's Sanction", "theirs", 0.763 * 0.95),
        # .763 cast, .95: four damage past a mean toughness of 2.3 among what it kills
        ("Flame Spill", "theirs", 0.763 * 0.95 * 1.7),
        # 2.77 turns out, .146 gains a round in the sets that ask, one more life each, .95
        ("Knight of Dawn's Light", "yours", 2.77 * 0.146 * 0.95),
        # 2.23 turns, .177 on its later ones: ONE doubled adds one
        ("The Wind Crystal", "yours", 2.23 * 0.177 * 0.95),
    ],
)
def test_life(name: str, side: str, hand: float) -> None:
    assert _near(getattr(life_moved(test_card(name), LIMITED), side), hand)


def test_an_aura_that_kills_nothing_keeps_its_drain() -> None:
    # no shrink of its own: the upkeep loss over the Aura's whole stay
    whole = life_moved(test_card("Stab Wound"), LIMITED).theirs
    assert life_moved(test_card("Contaminated Bond"), LIMITED).theirs != whole
    assert life_moved(test_card("Lava Axe"), LIMITED).theirs > 3


def test_a_price_that_is_a_choice_is_two_options() -> None:
    card = test_card("Bitter Triumph")
    assert [(x.option, x.printed) for x in card_options(card)] == [(0, 2), (1, 2)]
    # one price, paid once: the life at .782 cast, and no card beside it
    assert _near(-life_moved(card, LIMITED).yours, 3 * 0.782)
    assert cards_lost(card, LIMITED).yours == 0
    # a cost every cast pays is no choice
    assert not card_options(test_card("Village Rites"))


def test_forage_or_a_mana_is_the_graveyard_or_the_mana() -> None:
    must = must_pay(test_card("Feed the Cycle"))
    assert must is not None
    assert (must.mana, must.graveyard) == (1, 3)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # its own {3}{R}{G} on the copies cast with eight lands out (.09 of those seen)
        ("Hulk, Gamma Goliath", 0.41, 0.50),
        # {3} less at .7 five times over (.17), about .16 uses of a four-mana ability
        ("Sewer Crocodile", 0.07, 0.10),
        # nine mana is hardly ever there: a creature card or two off it
        ("Nemesis of Mortals", 0.01, 0.05),
    ],
)
def test_an_abilitys_own_cut(name: str, low: float, high: float) -> None:
    got = mana_saved(test_card(name), LIMITED)
    assert low <= got.abilities.value <= high
    assert 0 < got.abilities_used.value <= got.abilities.value


def test_a_keyword_for_the_turn_it_entered_is_a_part_of_the_lasting_one() -> None:
    for name in ("Crew Captain", "Drownyard Behemoth"):
        assert 0 < protected(test_card(name), LIMITED).yours < 1
    # the same keyword for good is worth several times as much
    assert protected(test_card("Darksteel Myr"), LIMITED).yours > 2
