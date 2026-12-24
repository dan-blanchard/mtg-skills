"""Packet p2-cards-1 of the road's second round (rows R2D.G1.c1, R2D.G2.c1, R2D.G4.c1,
R2D.G9.c1, R2N.G4.c1, R2N.G9.c1 and R2E.G2.c1): counted looks, a card taken from the
cards looked at, puts of a kind of card, the arm of an "otherwise". A range is the hand
figure, a tenth either way: the share of the copies seen that are cast x .95 delivered x
the reading."""

import pytest

from mtg_utils._analysis.links.answers import typed
from mtg_utils._analysis.links.arriving_bodies import arrivals
from mtg_utils._analysis.links.draw_impact import cards_gained, theirs_gained
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.faces import reads
from mtg_utils._analysis.links.impact import LIMITED, bodies
from mtg_utils._analysis.links.mill_impact import cards_milled
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # the basic land types counted in its own set, each a filtered card at a quarter
        ("Voda Sea Scavenger", 0.52, 0.63),  # .837 x .95 x 2.89 x .25 = .575
        # three cards and as many filtered as the mean artifact is out, about one
        ("Cerebral Download", 1.95, 2.29),  # .674 x .95 x (3 + .25) = 2.08
        # a creature on top .34, else a filtered card: .46 landfalls x .95 x .51
        ("Territory Culler", 0.20, 0.25),
        ("Traveling Botanist", 0.42, 0.52),  # .871 x .95 x (.425 + .25 x .575) = .47
        ("Coiling Oracle", 0.43, 0.52),  # the other arm of a land put: unmoved
        ("Elven Farsight", 0.97, 1.19),  # after a scry the condition value: unmoved
        # two cards, and the plotted one: a nonland among three .92, played .75
        ("Make Your Own Luck", 1.55, 1.90),  # .674 x .95 x 2.69 = 1.725
        # one creature among five .88, played this turn at .5
        ("Feral Encounter", 0.29, 0.36),  # .782 x .95 x .44 = .326
        # your party is held by no file: itself, a Wizard, one card looked at
        ("Cascade Seer", 0.16, 0.20),  # .752 x .95 x .25 = .179
    ],
)
def test_cards_from_a_look(name: str, low: float, high: float) -> None:
    assert low <= cards_gained(test_card(name), LIMITED) <= high


def test_a_spell_exiled_from_as_many_cards_as_its_power_is_a_card_now_and_then() -> (
    None
):
    # .62 attacks x .95 x an instant or sorcery among two cards, .7 for its mana value
    assert 0 < cards_gained(test_card("Keldon Flamesage"), LIMITED) < 0.12


def test_the_one_opponent_who_draws_with_you_draws_as_many() -> None:
    song = test_card("Love Song of Night and Day")
    # .806 chapters x .95 x 2 = 1.53
    assert 1.38 <= theirs_gained(song, LIMITED) <= 1.68
    assert theirs_gained(test_card("Cerebral Download"), LIMITED) == 0


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .594 uses x .95 x an Equipment among the 24 to 27 cards left, by what its own
        # set plays: EOE .0145 of the nonland cards, .0084 of all, .20 = .113
        ("Honored Knight-Captain", 0.1, 0.125),
        # FIN .0936, .0538 of all, .75 = .42
        ("Godo, Bandit Warlord", 0.38, 0.47),
        # its end steps, each finding one of a mean of .04 (turn 4) to .29 (turn 9)
        # enchantment cards: .048 of FIN's spells are creatures too, .010 over all; the
        # sum over its turns out .324 x .95
        ("Yuna, Hope of Spira", 0.28, 0.34),
        # two cases moved from the arrivals quick pass's words, read by row R2N.G4.c1:
        # its uses x .95 x about two cards in the hand x an Equipment
        (
            "Stoneforge Mystic",
            0.0066,
            0.0082,
        ),  # .0071 of the nonland cards its own set (OTJ) plays, .0041 a card: .0074
        (
            "Glimpse the Core",
            0.004,
            0.009,
        ),  # a Cave: hardly ever there  ; the kind's share in the card's own sets (shapes-5)
        # .83 x .95 x .49 (two levels) x .11 noncreature permanent cards there
        ("Builder's Talent", 0.050, 0.067),
    ],
)
def test_a_put_of_a_kind_finds_it_as_often_as_a_deck_holds_it(
    name: str, low: float, high: float
) -> None:
    got = arrivals(test_card(name), LIMITED).yours_noncreature
    assert low <= got.value <= high
    assert got.status == "quick pass"


def test_a_put_of_a_creature_of_a_kind_finds_one_as_often_as_it_is_there() -> None:
    def put(name: str) -> float:
        return arrivals(test_card(name), LIMITED).yours_creature.value

    # .615 x .95 x one of a mean of .63 Angel or Human cards .47 = .277
    assert 0.25 <= put("Bruna, the Fading Light") <= 0.305
    # .83 x .95 x one of a mean of .3 to 1.9 over its turns, .45, x .7 energy = .25
    assert 0.22 <= put("Chthonian Nightmare") <= 0.28
    # .738 x .95 x a creature or artifact card there .67 = .47
    assert 0.42 <= put("Fix What's Broken") <= 0.52


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # upkeeps with three creature cards buried: .02 at own turn 5, .18 at 7, .45
        # at 9; the shares of its turns out give .38 (at the condition value once .59)
        ("Grave Researcher // Reanimate", 0.34, 0.42),
        # its arrival .72, and an attack with eight cards buried (.09 at turn 8, .34 at
        # 10) .1 more; at the condition value once it read 1.12
        ("Emeritus of Ideation // Ancestral Recall", 0.74, 0.90),
        # nobody counts "more creatures than you": .7 x .837, unmoved
        ("Emeritus of Truce // Swords to Plowshares", 0.53, 0.64),
    ],
)
def test_a_prepared_spell_is_cast_as_often_as_its_line_holds(
    name: str, low: float, high: float
) -> None:
    (spell,) = [read for read in reads(test_card(name), LIMITED) if read.back]
    cast = spell.board.arrival.turns(0, LIMITED.reaches)
    assert low <= sum(n * LIMITED.reaches[turn] for turn, n in cast) <= high


def test_a_class_level_is_paid_for_and_comes_later() -> None:
    # two levels at .7 each, on fuller graveyards: about half of the .355 it was,
    # on the turns a Class stays (mends-a)
    got = arrivals(test_card("Cleric Class"), LIMITED).yours_creature.value
    assert 0.24 <= got <= 0.31


def test_a_vehicle_card_is_taken_beside_a_creature_card() -> None:
    (link,) = card_enter_links(test_card("Broodheart Engine"))
    assert link.beside == ("Subtype:Vehicle",)
    got = arrivals(test_card("Broodheart Engine"), LIMITED).yours_creature.value
    assert 0.41 <= got <= 0.45  # .408 with creature cards alone


def test_the_two_arms_share_the_counted_graveyard() -> None:
    troopers = test_card("HYDRA Troopers")
    # two creature cards buried on .25 of its turns: a token .837 x .25 = .21, else
    # two cards milled .837 x .95 x .75 x 2 = 1.19
    assert 0.19 <= bodies(troopers, LIMITED) <= 0.24
    assert 1.07 <= cards_milled(troopers, LIMITED).yours <= 1.31


@pytest.mark.parametrize("name", ["Lamplight Phoenix", "Ancient Adamantoise"])
def test_a_cards_own_exile_as_it_dies_is_a_step_of_its_line(name: str) -> None:
    names = [
        n for tree in trees_for(test_card(name)) for u in tree.units for n in typed(u)
    ]
    assert "ChangeZone/Exile" not in names


def test_a_free_cast_spells_exile_is_a_step() -> None:
    def names(name: str) -> list[str]:
        trees = trees_for(test_card(name))
        return [n for tree in trees for unit in tree.units for n in typed(unit)]

    assert "ChangeZone/Exile" not in names("Flotsam // Jetsam")


def test_a_removals_exile_is_an_exile() -> None:
    trees = trees_for(test_card("Swords to Plowshares"))
    assert "ChangeZone/Exile" in [
        n for tree in trees for unit in tree.units for n in typed(unit)
    ]
