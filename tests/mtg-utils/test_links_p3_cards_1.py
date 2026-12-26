"""Packet p3-cards-1 of the road's second round (rows R2D.theirs.c3, R2N.step.c3 and
R2D.G9.c3): what a line hands back or has an opponent draw, a card found by another
card's name, a price the card's own other ability makes. A range is the hand figure, a
tenth or so either way: the share of the copies seen that are cast x .95 delivered x the
reading."""

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import at_once
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.arriving_bodies import arrivals
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.draws import A_ROUND, OWN_TURNS, card_draw_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils.testkit import test_card

#: The classes of a line somebody reads: priced, learned, counted elsewhere, a zero.
READ = {"A", "W", "N", "G"}


def _figure(name: str, family: str, part: str) -> float:
    fam = next(f for f in fm.FAMILIES if f.name == family)
    got = fm.read_by_face(fam, test_card(name), LIMITED, None)
    return next((g.value for g in got if part in g.part), 0.0)


def _line(name: str, unit: int) -> ac.Ability:
    lines = ac.classify(fm.card_row(test_card(name), LIMITED))
    return next(a for a in lines if a.unit == unit)


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # your creature its cost exiled comes back as it leaves: .594 x .95 x the share
        # of six-mana creatures gone before the game ends, about .4
        ("Fear of Abduction", "draw", "yours", 0.20, 0.26),
        # a four-mana creature .400 gone x 1.135 for one with such a trigger x .95: one
        # card for the opponent
        ("Thought-Knot Seer", "draw", "cards gained", 0.386, 0.477),
        # two Spiders a making, .7 for the evidence, as it comes and on .42 of its turns:
        # twice by the turn after with .26, by the next with .37; .13 uses x .95 x (two
        # cards and two filtered)
        ("Izoni, Center of the Web", "draw", "yours", 0.26, 0.34),
        # .85 Foods a round, .87 cast: three made by the second turn .24, the third .46,
        # and a HISTORIC card there to return, which nobody counts: .7 of any card's
        ("Samwise Gamgee", "draw", "yours", 0.095, 0.125),
        # five mana, one Clue a turn: three by the third turn out, .18 of the copies seen
        # at .6, beside the Clues' own cards .764
        ("Tamiyo's Journal", "draw", "yours", 0.84, 0.98),
        # a Treasure on a quarter of its turns: two of them late in the game
        ("The Gold Saucer", "draw", "yours", 0.08, 0.12),
        # .07 uses x a creature card there .6
        ("Rat King, Verminister", "enters", "creature", 0.034, 0.045),
        # its price is paid no more often than the spell is copied: kept for max speed
        # (.05 .13 .19 .25 .28 of turns 6 to 10), ever while it is out for .08 of the
        # copies of turns 2 and 3, .10 of 4 and 5, .17 of 6 and 7, .25 and more later:
        # .11, with a spell to copy .083 (the logs: .29 a copy)
        ("Slick Imitator", "leave", "yours", 0.065, 0.105),
    ],
)
def test_a_figure_is_the_hand_figure(name, family, part, low, high) -> None:
    assert low <= _figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "unit"),
    [
        ("The Princess Takes Flight", 2),
        ("Jecht, Reluctant Guardian", 0),
        ("Fear of Abduction", 2),
        ("Thought-Knot Seer", 1),
        ("Forced Fruition", 0),
        ("Alania, Divergent Storm", 0),
        ("Say Its Name", 1),
        ("Agency Outfitter", 0),
        ("Not Dead After All", 0),
        ("Izoni, Center of the Web", 0),
        ("The Gold Saucer", 2),
        ("Peregrin Took", 0),
        ("Nemata, Primeval Warden", 1),
        ("Magda, the Hoardmaster", 0),
        ("Samwise Gamgee", 0),
        ("Tamiyo's Journal", 0),
    ],
)
def test_the_line_is_read(name, unit) -> None:  # invariant: Rat King left the list
    mine = _line(name, unit)
    assert mine.cls in READ
    assert not mine.silent


@pytest.mark.parametrize(
    ("name", "unit"),
    [
        ("Shilgengar, Sire of Famine", 1),  # as many Blood as a toughness: nobody rates
        ("Meandering Towershell", 0),  # exiled and back as it was
        ("Ral, Monsoon Mage", 0),  # the lost flip's damage stands beside the turning
    ],
)
def test_a_near_miss_stays_open(name, unit) -> None:
    assert _line(name, unit).cls not in READ


def test_the_other_cards_of_that_name_have_only_a_word() -> None:
    """Rat King returns one creature card, which has its figure, "and all other cards
    with the same name", which nobody counts: the line stays open for them."""
    mine = _line("Rat King, Verminister", 0)
    assert mine.cls in READ
    assert mine.silent == ("ChangeZone/Battlefield",)
    assert "SameName" in mine.silent_words[0]


def test_the_chapter_that_returns_what_an_earlier_one_exiled_puts_no_card() -> None:
    assert not card_enter_links(test_card("The Princess Takes Flight"))
    # a chapter that takes a card from a graveyard is a put of its own
    assert card_enter_links(test_card("The Eldest Reborn"))


def test_a_spell_that_exiles_itself_is_no_blink() -> None:
    puts = card_enter_links(test_card("Eldritch Evolution"))
    assert puts
    assert not any(one.own_blink for one in puts)
    assert any(o.own_blink for o in card_enter_links(test_card("Ral, Monsoon Mage")))


def test_a_card_found_by_name_is_seldom_there_and_three_copies_almost_never() -> None:
    outfitter = arrivals(test_card("Agency Outfitter"), LIMITED)
    # .594 x .95 x two names at .1
    assert 0.10 <= outfitter.yours_noncreature.value <= 0.125
    assert outfitter.presence.value == 0
    named = arrivals(test_card("Say Its Name"), LIMITED)
    # a use a game at most x .1 x a second copy seen .029, twice
    assert 0 < named.yours_noncreature.value < 0.0001


def test_a_role_on_the_returned_creature_is_in_its_body() -> None:
    plain = arrivals(test_card("Supernatural Stamina"), LIMITED)
    role = arrivals(test_card("Not Dead After All"), LIMITED)
    assert role.yours_creature.value == plain.yours_creature.value
    more = (role.presence.value - plain.presence.value) / role.yours_creature.value
    # one +1/+1 for the rest of the game on your average creature: about two points
    assert 1.6 <= more <= 2.6


def test_a_role_and_a_gift_another_family_reads_are_not_read_twice() -> None:
    # its own Role is in the size of the body it puts there, and no boost link beside it
    puts = card_enter_links(test_card("Return Triumphant"))
    assert [one.role for one in puts] == [1]
    assert not card_boost_links(test_card("Return Triumphant"))
    # a promised gift is no draw of theirs alone
    gifts = card_draw_links(test_card("Long River's Pull"))
    assert not any(di.theirs_alone(one) for one in gifts)


def test_the_own_maker_is_rated_by_what_it_asks() -> None:
    def price(name: str) -> str:
        links = card_draw_links(test_card(name))
        return next(k for one in links for k, _n in one.spends if at_once.OWN in k)

    assert price("Izoni, Center of the Web").endswith("arrival?x2+attack?x2")
    assert price("Tamiyo's Journal").endswith("stepx1")
    # an ability used for mana that wins half its flips makes one in two uses
    assert price("The Gold Saucer").endswith("mana/x1")
    # what the card has made grows with the turns it is out
    kind = price("Tamiyo's Journal")
    held = [
        sum(share for n, share in at_once._own_made(kind, 3, LIMITED, turn, 5) if n)
        for turn in (5, 6, 7, 8)
    ]
    assert held[0] == 0
    assert held == sorted(held)
    assert 0.5 <= held[3] <= 0.65  # three of a Poisson count at three: .58


def test_a_return_of_what_went_this_turn_at_your_own_turn_alone_reads_less() -> None:
    nurse = test_card("Night Nurse, Healer of Heroes")
    link = next(one for one in card_draw_links(nurse) if one.this_turn)
    assert link.this_turn == A_ROUND  # she has flash: either turn of the round
    alone = replace(link, this_turn=OWN_TURNS)
    both = di.link_draws(link, nurse, LIMITED).gained
    # a creature of yours goes on your own turn .045 to .20, on theirs .15 to .30
    assert 0.2 <= di.link_draws(alone, nurse, LIMITED).gained / both <= 0.6
