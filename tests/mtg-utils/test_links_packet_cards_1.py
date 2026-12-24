"""Packet cards-1 of the road's second round (rows R2D.G4, R2N.G4 and R2M.G4; CM.1): a
search, a put, a mill or a play the numbers left unread. A range is the hand figure, a
tenth either way: the share of the copies seen that are cast (``data/arrival.json``) x
.95 delivered x the reading."""

import pytest

from mtg_utils._analysis.links import families
from mtg_utils._analysis.links.arriving_bodies import arrivals
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import LIMITED, bodies
from mtg_utils._analysis.links.mana_use import mana_with_a_use
from mtg_utils._analysis.links.mill_impact import cards_milled
from mtg_utils._analysis.links.opened import as_read
from mtg_utils.testkit import test_card


# invariant: the search for the card's own name left this list (test_links_own_copies.py)
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Shield-Wall Sentinel", 0.47, 0.58),  # .789 x .95 x .7 = .525
        ("Fang-Druid Summoner", 0.47, 0.58),  # .789 x .95 x .7 = .525
        ("Recruiter of the Guard", 0.50, 0.61),  # .837 x .95 x .7 = .557
        # a kind the composition holds: .0848 of its set's spells, .837 x .95 x .74 = .589
        ("Transit Mage", 0.53, 0.65),
    ],
)
def test_a_search_nobody_counts_finds_its_card_at_the_condition_value(
    name: str, low: float, high: float
) -> None:
    assert low <= cards_gained(test_card(name), LIMITED) <= high


def test_another_copy_of_the_card_comes_with_its_own_body() -> None:
    # {2}{W} at the shared uses of a 1-mana creature's ability, each finding a copy as
    # often as counted (test_links_own_copies.py)
    got = arrivals(test_card("Magitek Infantry"), LIMITED)
    assert got.yours_creature.value > 0
    assert got.yours_creature.status == "quick pass"


def test_a_card_found_by_another_cards_name_is_seldom_in_the_deck() -> None:
    got = arrivals(test_card("Agency Outfitter"), LIMITED)
    assert got.yours_creature.value == 0
    # .594 x .95 x two names at the ladder's seldom, .1 (row R2N.step.c3)
    assert 0.10 <= got.yours_noncreature.value <= 0.125


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Coiling Oracle", 0.43, 0.52),  # .871 x .95 x .575 (no land on top) = .476
        ("Archdruid's Charm", 0.38, 0.46),  # .763 x .95 x .575 = .417
        ("Bortuk Bonerattle", 0.14, 0.18),  # .594 x .95 x .3 x a creature is there
    ],
)
def test_the_card_put_into_the_hand_otherwise(
    name: str, low: float, high: float
) -> None:
    assert low <= cards_gained(test_card(name), LIMITED) <= high


def test_a_land_put_if_the_card_looked_at_is_one() -> None:
    # .425 of the cards are lands: the same put after a sure search reads .917
    oracle = mana_with_a_use(test_card("Coiling Oracle"), LIMITED)
    sure = mana_with_a_use(test_card("Clifftop Lookout"), LIMITED)
    assert 0 < oracle.yours < 0.6 * sure.yours
    assert mana_with_a_use(test_card("Mobile Homestead"), LIMITED).yours > 0


def test_a_mount_puts_its_card_as_often_as_it_attacks_saddled() -> None:
    # .42 attacks a turn x .92 turns out x .95 x .608 saddled = .223, a creature's part
    # of a nonland permanent card .82 and the rest a noncreature's
    got = arrivals(test_card("Guardian Sunmare"), LIMITED)
    both = got.yours_creature.value + got.yours_noncreature.value
    assert 0.2 <= both <= 0.245
    assert got.yours_creature.value > 3 * got.yours_noncreature.value > 0


@pytest.mark.parametrize(
    ("name", "whose", "low", "high"),
    [
        # one use a cast, of a card of mana value 2 or less: under .781 x .95 = .742
        ("Jolted Awake", "yours", 0.3, 0.6),
        ("Shark Shredder, Killer Clone", "theirs", 0.2, 0.4),
        ("Chorale of the Void", "theirs", 0.5, 0.9),
    ],
)
def test_whose_graveyard_a_card_comes_from(
    name: str, whose: str, low: float, high: float
) -> None:
    card = test_card(name)
    (link,) = card_enter_links(card)
    assert link.zone_whose == whose
    assert low <= arrivals(card, LIMITED).yours_creature.value <= high


def test_that_many_cards_milled_are_one_a_use() -> None:
    # 2.27 turns out x about 1.7 life lost a turn, as many cards (wave1-mends)
    lake = cards_milled(test_card("The Master of Lake-town"), LIMITED)
    assert 3.4 <= lake.theirs <= 4.2
    assert lake.yours == pytest.approx(lake.theirs)
    pakku = cards_milled(test_card("Master Pakku"), LIMITED)
    assert 0.8 <= pakku.theirs <= 1.0


def test_a_kicked_mill_is_no_that_many() -> None:
    # three for each time it was kicked is no "that many"
    assert cards_milled(test_card("Urborg Lhurgoyf"), LIMITED).left


def test_a_line_read_far_too_high_gives_no_number() -> None:
    # {10}{R}{G} once a game: the use grid's last band is seven mana, .6 uses (an open
    # line of data/open_lines.json); a land alone is put by the charm's condition
    redshift = arrivals(
        as_read(test_card("Redshift, Rocketeer Chief"), "arrivals"), LIMITED
    )
    assert redshift.yours_creature.value == 0
    charm = arrivals(test_card("Archdruid's Charm"), LIMITED)
    assert charm.yours_creature.value == 0


@pytest.mark.parametrize("name", ["Risen Reef", "Commander Spock", "Coiling Oracle"])
def test_a_land_by_its_condition_is_the_mana_familys_put(name: str) -> None:
    assert not card_enter_links(test_card(name))
    assert mana_with_a_use(test_card(name), LIMITED).yours > 0


def test_a_sorcery_that_animates_its_find_is_typed_by_what_it_finds() -> None:
    # "return it if it's an artifact creature card" of an artifact card found
    (link,) = card_enter_links(test_card("Brilliance Unleashed"))
    assert link.types == ("Artifact",)
    (link,) = card_enter_links(test_card("Zimone's Experiment"))
    assert link.types == ("Land",)


def test_another_copy_of_the_card_from_an_ability() -> None:
    # {4}{G}{G} and {T}: .104 uses a game x .95 x the counted .98 = .097 copies
    got = arrivals(test_card("Elvish Clancaller"), LIMITED)
    assert 0.088 <= got.yours_creature.value <= 0.106


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .830 as it enters + .830 as often as its {2} is paid = 1.66
        ("Carrot Cake", 1.5, 1.8),
        # .837 as it enters + .440 of the games a 2/1's leaving is seen in = 1.277
        ("Sanguine Evangelist", 1.15, 1.4),
        # its dying alone: .482 of the games it is seen in, x 1.145 for a one-drop with a
        # death trigger
        ("Doomed Traveler", 0.50, 0.61),
    ],
)
def test_the_two_ends_of_one_trigger_both_make_a_token(
    name: str, low: float, high: float
) -> None:
    assert low <= bodies(test_card(name), LIMITED) <= high


def test_five_colours_are_no_five_mana() -> None:
    card = test_card("Courier's Briefcase")
    # .13 uses a seen copy at the counted share (five_colours.json), three cards each
    assert 0.2 <= cards_gained(as_read(card, "draw"), LIMITED) <= 0.42
    assert mana_with_a_use(as_read(card, "mana"), LIMITED).yours > 0


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .738 x .95 x .75 of the cards you may cast that are cast = .526
        ("Abstruse Appropriation", 0.47, 0.58),
        # a creature of yours that leaves and comes back is no card gained
        ("Norin, Swift Survivalist", 0.0, 0.0),
        # 1.93 turns out x .055 of your discards a turn x .8 played (wave1-mends)
        (
            "Moonstone, Harsh Mistress",
            0.0505,
            0.0624,
        ),  # event counted (worked: Monument to Endurance, Bruse Tarl)
        # .781 x .95 x .75 x .7 for the gift it asks = .390
        ("Cruelclaw's Heist", 0.35, 0.43),
        # its owner may cast it, not you
        ("Release to the Wind", 0.0, 0.0),
    ],
)
def test_a_card_exiled_from_play_or_a_hand_that_you_may_play(
    name: str, low: float, high: float
) -> None:
    assert low <= cards_gained(test_card(name), LIMITED) <= high


@pytest.mark.parametrize("name", ["Discerning Financier", "Humble Defector"])
def test_a_permanent_given_to_an_opponent_is_an_event_of_its_own(name: str) -> None:
    verbs = {link.verb for link in families.effect_event_links(test_card(name))}
    assert "GiveControl" in verbs
