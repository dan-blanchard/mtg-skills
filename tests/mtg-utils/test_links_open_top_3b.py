"""Slice open-top-3b: mana, cards, life and what a card's own lines feed (ADR-0070's
amendment of 2026-12-31). Each range stands round a figure worked by hand from the
card's text and its own logged uses."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import how_many, life, mana_use
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout

LIMITED = BOARDS["limited"]
DRAWS, LIFE, MANA, TOKENS, YOURS = "card draw", "life", "mana", "tokens", "yours"
HAD_A_USE = "had a use"


def _figure(card: dict, family: str, part: str = "yours", board=LIMITED) -> float:
    return sum(
        one.value
        for read in card_readout(card, board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


def test_a_discarded_card_is_worth_a_card_of_your_hand():
    """Ninja's Blades: .79 hits, each the mana value of the card discarded, lands in:
    1.73, not the 3.01 of a nonland card; .79 x 1.73 x .95 = 1.3."""
    blades = testkit.test_card("Ninja's Blades")
    assert 1.1 < _figure(blades, LIFE, "theirs") < 1.5


# invariant: what a sacrifice gives up is a permanent, and no land is meant
def test_a_sacrificed_permanent_keeps_its_own_mean():
    """Imskir Iron-Eater sacrifices an artifact as its cost: the value it counts is a
    permanent's (``yours``), as before."""
    imskir = testkit.test_card("Imskir Iron-Eater")
    keys = {link.amount_key for link in life.card_life_links(imskir)}
    assert "n:value:yours" in keys


def test_a_gain_at_five_life_or_less_waits_for_that_life():
    """Phial of Galadriel doubles a gain while you have 5 life or less, on 0 of your
    third turns and .16 of your ninth: about .7 gains while it is out, a tenth of them
    then."""
    phial = testkit.test_card("Phial of Galadriel")
    assert 0.01 < _figure(phial, LIFE) < 0.1


def test_one_opponent_is_one_of_several_targets():
    """Drakuseth's 3 damage goes to OTHER targets than his 4: the one opponent takes
    one of them, .302 attacks x 4 x .95 = 1.15; two opponents take both."""
    drakuseth = testkit.test_card("Drakuseth, Maw of Flames")
    assert 1.05 < _figure(drakuseth, LIFE, "aimed") < 1.25
    commander = _figure(drakuseth, LIFE, "aimed", BOARDS["commander"])
    first, second = life.card_life_links(drakuseth)
    assert (first.other_target, second.other_target) == (False, True)
    assert 1.7 < commander < 2.4


def test_each_attacker_gains_the_life_it_was_handed():
    """Root Manipulation: .607 casts, 1.6 to 1.75 attackers on the turns it is cast, a
    life for each: about 1.0."""
    root = testkit.test_card("Root Manipulation")
    assert 0.85 < _figure(root, LIFE) < 1.25


# invariant: one creature bears what an Equipment hands out
def test_a_bearer_is_one_attacker():
    staff = testkit.test_card("White Mage's Staff")
    assert not any(link.holders for link in life.card_life_links(staff))


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # 1.61 made, 1.19 given to its Citizens: .42 at .67
        ("Stimulus Package", 0.2, 0.45),
        # turned over on .31 of the copies: .93 made, .73 given for cards
        ("Treasure Map // Treasure Cove", 0.1, 0.45),
        # .61 made, .40 given for Dragons, both our own: with the log's .37 it is .15
        ("Magda, the Hoardmaster", 0.1, 0.142),
        # .92 made, .40 given for counters, both logged
        ("Jolene, Plundering Pugilist", 0.27, 0.42),
    ],
)
def test_a_treasure_the_card_eats_itself_makes_no_mana(name, least, most):
    """Of the Treasures a card makes, those its own other lines give up are spent on no
    mana (CR 701.21a): made less given, both by one source (G809 (2))."""
    assert least < _figure(testkit.test_card(name), MANA, HAD_A_USE) < most


def test_the_line_alone_reads_what_the_card_leaves_too():
    """The proof kit's row reads Jolene's line by itself: less what she eats as well."""
    jolene = testkit.test_card("Jolene, Plundering Pugilist")
    (line,) = mana_use._made_of(jolene, "Treasure")
    assert 0.27 < mana_use.link_used(line, jolene, LIMITED)[0] < 0.42


# invariant: what the logs hold of both on the same copies is their own difference
def test_the_logs_own_difference_stands_where_they_hold_both():
    """Professional Face-Breaker made at least 1.46 Treasures a copy and gave up .81 at
    most: .65 left, at the .7 used, is no less than what is read."""
    breaker = testkit.test_card("Professional Face-Breaker")
    assert 0.42 < _figure(breaker, MANA, HAD_A_USE) < 0.46
    assert 0.6 < mana_use._logged_left(breaker, "Treasure", LIMITED) < 0.7


# invariant: a card that eats none of its own keeps them all
def test_a_treasure_nobody_eats_is_all_mana():
    prosperous = testkit.test_card("Prosperous Innkeeper")
    assert mana_use.given_up_of(prosperous, "Treasure", LIMITED) == 0


def test_a_creature_exiled_for_you_to_cast_again_is_a_spell_cast_from_exile():
    """Appa, Steadfast Guardian airbends your own permanents (CR 701.65a) and makes an
    Ally for each spell you cast from exile: .73 arrivals, about one creature taken
    along each, .85 of them cast again."""
    appa = testkit.test_card("Appa, Steadfast Guardian")
    assert 0.55 < _figure(appa, TOKENS, YOURS) < 0.8


def test_cards_for_the_pumped_creatures_death_wait_for_it():
    """Desperate Measures draws two when the creature it pumps dies under YOUR control
    this turn (CR 603.7a): .78 casts, .206 of such creatures of yours lost that turn,
    two cards each: at least .32; at the .414 it kills of yours, no more than .83."""
    measures = testkit.test_card("Desperate Measures")
    assert 0.3 < _figure(measures, DRAWS) < 0.75


def test_a_modes_life_waits_for_the_modes_target():
    """Thorin's Last Stand gains 2 life beside an artifact or enchantment destroyed; a
    mode with no target can't be chosen (CR 700.2a): .46 casts, .64 of them find one."""
    stand = testkit.test_card("Thorin's Last Stand")
    assert 0.5 < _figure(stand, LIFE) < 0.7


def test_any_number_cast_from_among_cards_exiled_up_to_a_total():
    """Improvisation Capstone exiles cards until their mana values come to four: 1.78
    nonland cards on average, .50 uses, and its free casts with them."""
    capstone = testkit.test_card("Improvisation Capstone")
    assert 0.7 < _figure(capstone, DRAWS) < 1.1
    one = how_many.amount_on("n:until_value:1", None, {}, LIMITED, 5)
    four = how_many.amount_on("n:until_value:4", None, {}, LIMITED, 5)
    assert one == pytest.approx(1, abs=0.05)
    assert 1.6 < four < 1.95


def test_a_save_at_an_attack_alone_waits_for_it():
    """Luke Cage is indestructible as he attacks ALONE: .33 of his attacks over his
    turns, where the one condition value read .7."""
    cage = testkit.test_card("Luke Cage, Power Man")
    assert 0.2 < _figure(cage, "protection") < 0.38


# invariant: a save whose trigger asks nothing is read at every event
def test_a_save_with_no_condition_keeps_its_figure():
    boxer = testkit.test_card("Bark-Knuckle Boxer")
    assert 0.73 < _figure(boxer, "protection") < 0.83


# invariant: limited alone is read closely; the other boards still answer
@pytest.mark.parametrize(
    "name",
    [
        "Appa, Steadfast Guardian",
        "Curator of Sun's Creation",
        "Desperate Measures",
        "Drakuseth, Maw of Flames",
        "Hand of Vecna",
        "Hawkeye, Master Marksman",
        "Improvisation Capstone",
        "Luke Cage, Power Man",
        "Mu Yanling, Wind Rider",
        "Ninja's Blades",
        "Phial of Galadriel",
        "Root Manipulation",
        "Stimulus Package",
        "Thorin's Last Stand",
        "Treasure Map // Treasure Cove",
    ],
)
def test_every_board_reads_each_card(name):
    card = testkit.test_card(name)
    for board in BOARDS.values():
        assert not card_readout(card, board).errors
