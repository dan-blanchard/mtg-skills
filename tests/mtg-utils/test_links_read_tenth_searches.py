"""Searches for a kind, returns of a kind and the rest of a look (ADR-0070's amendment
"searches, looks and returns that need their card"): rows SL.1, RK.1, RM.1 and LR.1."""

from __future__ import annotations

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import opened as op
from mtg_utils._analysis.links.arrivals_impact import arrivals
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._analysis.links.mill import card_mill_links
from mtg_utils._analysis.links.mill_impact import cards_milled
from mtg_utils.testkit import test_card


def _gained(name: str, board: object) -> float:
    """The card draw row's cards for you, the front face's and every way of casting
    it, as the readout prints them."""
    read = vr.card_readout(test_card(name), board)
    assert not read.errors
    (got,) = [
        figure.value
        for family in read.families
        if family.family == "card draw"
        for figure in family.figures
        if figure.part == "yours"
    ]
    return got


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # one cast, no search before it: uses x delivered 0.7246 x the mean share of
        # the libraries it may be cast into: planeswalkers are .0097 of the spells of its
        # set (PIO), .0056 of a deck, 1 - .9944 ** 26 = .136: 0.099
        (
            "Call the Gatewatch",
            LIMITED,
            0.0941,
            0.104,
        ),
        # once, on its arrival: the same reading, two mana values of artifact, .0848 of
        # DFT's spells: .837 x .95 x (1 - .9512 ** 27) = 0.589
        (
            "Transit Mage",
            LIMITED,
            0.562,
            0.620,
        ),
        # .57 uses x (1 - .9944 ** 86) = .38
        ("Call the Gatewatch", BRAWL, 0.20, 0.23),
        # a legendary card, a use a turn, each taking one. Were every use to find as
        # the first does (turns 5 to 10, libraries of 28 to 23 cards; .1648 of TLA's
        # spells are legends: 0.92) it would read 0.95 x 0.478 uses x 0.92 = 0.418;
        # the earlier finds counted out leave it below that
        (
            "Captain Sisay",
            LIMITED,
            0.365,
            0.417,
        ),
        # 0.795 x (a land there the turn before, or one of the three milled: 0.83)
        ("Pothole Mole", LIMITED, 0.6, 0.72),
        ("Pothole Mole", BRAWL, 0.45, 0.58),
        # "a creature or planeswalker card" after its own mill reads the creature
        # card's row
        ("Takenuma, Abandoned Mire", LIMITED, 0.559, 0.579),
        ("Takenuma, Abandoned Mire", BRAWL, 0.59, 0.61),
        # "a basic land card and a Shrine card": one of each
        ("Aang's Journey", LIMITED, 0.749, 0.769),
        ("Aang's Journey", BRAWL, 0.609, 0.629),
    ],
)
def test_a_search_or_a_return_needs_its_card(
    name: str, board: object, low: float, high: float
) -> None:
    assert low < _gained(name, board) < high


# invariant: any card may be found, so the search is as sure as it was
def test_a_search_for_any_card_does_not_move() -> None:
    assert 0.68 < di.cards_gained(test_card("Diabolic Tutor"), LIMITED) < 0.72


def test_the_kind_is_on_the_link() -> None:
    (mage,) = set(card_draw_links(test_card("Transit Mage")))
    assert mage.takes == (("types:Artifact", "mv=4|5"),)
    (sought,) = card_draw_links(test_card("Call the Gatewatch"))
    assert sought.takes == (("types:Planeswalker",),)
    (back,) = card_draw_links(test_card("Pothole Mole"))
    assert (back.grave_kind, back.mills_first) == ("land", 3)
    # "a creature or planeswalker card" is the creature card's kind (the figure
    # alone does not tell: a planeswalker card is too rare to move it)
    (either,) = card_draw_links(test_card("Takenuma, Abandoned Mire"))
    assert (either.grave_kind, either.mills_first) == ("creature", 3)


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # no waiting read: the kind's share of what the graveyard holds
        ("Lotus-Eye Mystics", LIMITED, 0.045, 0.049),
        ("Lotus-Eye Mystics", BRAWL, 0.0255, 0.0285),
    ],
)
def test_a_narrow_kind_is_seldom_found(
    name: str, board: object, low: float, high: float
) -> None:
    assert low < di.cards_gained(test_card(name), board) < high


def test_a_search_for_a_kind_no_file_holds_reads_at_the_condition_value() -> None:
    # row R2D.G4: sized since 2026-12-23 (its cast share x .95 x .7)
    card = test_card("Fang-Druid Summoner")
    (link,) = card_draw_links(card)
    assert di.milled_word(link) == ""
    assert 0.47 < di.cards_gained(card, LIMITED) < 0.58


def test_up_to_two_creatures_are_two() -> None:
    card = test_card("Defense of the Heart")
    assert 0.62 < arrivals(card, LIMITED).yours_creature.value < 0.73
    assert 0.5 < arrivals(card, BRAWL).yours_creature.value < 0.59


@pytest.mark.parametrize(
    "name",
    ["Mind Roots", "Falco Spara, Pactweaver"],
)
def test_a_line_read_wrongly_is_open(name: str) -> None:
    words = {line.word for line in op.open_lines(test_card(name)).values()}
    assert len(words) == 1
    assert next(iter(words)) in {
        op.DISCARDED_KIND,
        (
            "a cast off your library that takes a counter off a creature each time: "
            "the counters are uncounted"
        ),
    }


@pytest.mark.parametrize(
    ("name", "looked"),
    # "put the rest into your graveyard" (read no link before row LR.1)
    [("Gurmag Nightwatch", 3), ("Satyr Wayfinder", 4)],
)
def test_a_look_that_keeps_one_mills_the_rest(name: str, looked: int) -> None:
    (link,) = card_mill_links(test_card(name))
    assert (link.verb, link.count, link.keeps, link.side) == (
        "Dig",
        looked,
        1,
        "yours",
    )


def test_the_rest_of_a_look_goes_to_your_graveyard() -> None:
    card = test_card("Malevolent Rumble")
    (link,) = card_mill_links(card)
    assert (link.verb, link.count, link.keeps, link.side) == ("Dig", 4, 1, "yours")
    # four looked at, one kept nearly always, a cast 0.78 of the time
    assert 2.1 < cards_milled(card, LIMITED).yours < 2.6


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # two subtypes joined by "or" that the file does not hold together are added
        # (Aura .0341 + Equipment .0474), never read as a kind no set plays
        ("Spectral Steel", LIMITED, 0.038, 0.05),
        (
            "Invasion of Theros // Ephara, Ever-Sheltering",
            LIMITED,
            0.333,  # MOM's .0295 + .0096 Gods, .0225 of a deck: .76 x .46 among 27
            0.367,
        ),
        # "target outlaw card" is not any card: it waits for its kind
        ("Charred Graverobber", LIMITED, 0.164, 0.184),
        ("Charred Graverobber", BRAWL, 0.098, 0.118),
    ],
)
def test_subtypes_joined_by_or_are_added(
    name: str, board: object, low: float, high: float
) -> None:
    assert low < _gained(name, board) < high


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # four looked at, a land card kept by the chance there is one
        ("Satyr Wayfinder", LIMITED, 2.70, 2.72),
        ("Satyr Wayfinder", BRAWL, 2.33, 2.35),
        # the plain look keeps one; its Spell mastery arm (two, conditional) is not
        # the one read
        ("Gather the Pack", LIMITED, 3.07, 3.37),
    ],
)
def test_the_plain_look_is_what_is_milled(
    name: str, board: object, low: float, high: float
) -> None:
    assert low < cards_milled(test_card(name), board).yours < high
