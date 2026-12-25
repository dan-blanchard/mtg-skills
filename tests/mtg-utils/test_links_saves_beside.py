"""What stands beside a save (ADR-0070's amendment "saves, and keywords for a turn"):
a raise or a keyword on the creature a counted save protects is in that save's figure.
Real cards through the public entry: the card's row, its classes, its readout."""

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import answers, boosts, save_impact, trick_impact
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _words(card: dict) -> dict[str, str]:
    """The card's open effects, each with the word it has in place of a figure."""
    row = card_row(card, LIMITED)
    assert not row["errors"]
    return {
        name: words
        for a in ac.classify(row)
        for name, words in zip(a.silent, a.silent_words, strict=True)
    }


def _figures(card: dict, family: str) -> dict[tuple[str, str], float]:
    """The ``family``'s figures of ``card`` on limited, by part and unit."""
    readout = card_readout(card, LIMITED)
    assert not readout.errors
    return {
        (fig.part, fig.unit): fig.value
        for row in readout.families
        if row.family == family
        for fig in row.figures
    }


def _by_unit(card: dict, family: str) -> dict[str, float]:
    """The same by unit alone, for a family with one part a unit."""
    return {unit: value for (_part, unit), value in _figures(card, family).items()}


@pytest.mark.parametrize(
    "card",
    [
        test_card("Biosynthic Burst"),  # a counter, then trample and reach
        test_card("Maximum Overdrive"),
        test_card("Saved by the Shell"),
        test_card("Lightfoot Technique"),
        test_card("Masterful Flourish"),  # +1/+0 beside indestructible
        test_card("Mizzium Skin"),
        test_card("Water Wings"),  # a base size of 4/4
        test_card("Horrid Vigor"),  # deathtouch beside indestructible
        test_card("Battle-Rage Blessing"),
        test_card("Alesha's Legacy"),
    ],
    ids=lambda v: v["name"],
)
def test_the_save_counted_what_stands_beside_it(card):
    """The run's rows counted these cards whole: nothing of them stays open."""
    assert _words(card) == {}


@pytest.mark.parametrize(
    "card",
    [
        test_card("Warg Tactics"),  # a mode: a counter, then trample and hexproof
        test_card("Moment of Valor"),  # a mode: +1/+0 and indestructible
        test_card("Duty Beyond Death"),  # its cast gives up a creature
        test_card("Fleeting Reflection"),  # it becomes a copy of another
        test_card("Agonasaur Rex"),  # as it is cycled
    ],
    ids=lambda v: v["name"],
)
def test_a_save_read_at_the_same_row_holds_what_stands_beside_it(card):
    assert _words(card) == {}


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # by hand: the row "a lasting boost, destruction" keeps .0215 a seen copy; the
        # turns with a creature to give up are .92 of its casts
        (test_card("Duty Beyond Death"), 0.018, 0.021),
        # the row "a keyword alone, aimed answers" keeps .0349
        (test_card("Fleeting Reflection"), 0.033, 0.037),
        # .0215 a seen copy over .680 casts, and .332 cyclings: .0105
        (test_card("Agonasaur Rex"), 0.0095, 0.0115),
    ],
    ids=lambda v: v["name"] if isinstance(v, dict) else "",
)
def test_a_save_past_its_price_or_by_a_cycling_reads_the_row(card, low, high):
    assert low < _by_unit(card, "protection")[save_impact.KEPT_UNIT] < high


@pytest.mark.parametrize(
    "card",
    [
        test_card("Lotusguard Disciple"),  # lifelink beside, LOW by the save's own row
        test_card("Hercules, Prince of Power"),
        test_card("Ezrim, Agency Chief"),  # one of three keywords
        test_card("Spider-Man, To the Rescue"),  # tapped for it
    ],
    ids=lambda v: v["name"],
)
def test_a_line_with_a_save_s_figure_is_the_protection_number_s(card):
    assert _words(card) == {}


# invariant: open before and after: the protection number itself has only a word
@pytest.mark.parametrize(
    "card",
    [
        test_card("Odric, Lunarch Marshal"),
        test_card("Doors of Durin"),
        test_card("Captain Marvel, Earth's Protector"),  # a counter it has no link of
    ],
    ids=lambda v: v["name"],
)
def test_a_save_with_only_a_word_carries_nothing(card):
    assert any(boosts.PROTECTION_WORD in word for word in _words(card).values())


# invariant: what a cast gives up is no removal, an ability it hands out is one
def test_a_save_beside_a_removal_keeps_its_word():
    """Legolas's Quick Reflexes hands out "it deals damage equal to its power"."""
    card = test_card("Legolas's Quick Reflexes")
    assert not any(
        value
        for unit, value in _by_unit(card, "protection").items()
        if unit == save_impact.KEPT_UNIT
    )
    assert any(save_impact.WITH_LEAVE in word for word in _words(card).values())


# invariant: the meter alone hears it, the figures are the save's as before
def test_the_save_s_own_figures_stand():
    """Horrid Vigor, by hand off the row "keyword alone, destruction": .052 creatures
    kept and .094 killed a seen copy; the boost family adds none of its own."""
    kept = _by_unit(test_card("Horrid Vigor"), "protection")
    assert 0.050 < kept[save_impact.KEPT_UNIT] < 0.054
    assert 0.091 < kept[save_impact.KILLS_UNIT] < 0.097
    assert not any(_figures(test_card("Horrid Vigor"), "boosts").values())


# invariant: open before and after
def test_a_raise_with_no_save_beside_it_stays_open():
    assert trick_impact.NOT_ALONE in _words(test_card("Ent's Fury")).values()


def test_the_word_needs_the_save_s_figure():
    """On another creature than the one the save protects the same word answers for
    nothing (without the save's figure: ``test_links_word_answers.py``)."""
    row = card_row(test_card("Horrid Vigor"), LIMITED)
    links = [lk for u in row["units"] for lk in u["links"]]
    boost = next(lk for lk in links if lk["why"] == trick_impact.KEYWORD_ONLY)
    assert boost.pop(answers.ON_THE_SAVED)
    assert any(a.silent for a in ac.classify(row))


def test_a_group_s_keyword_is_none_of_one_creature_s_save():
    """Faith's Shield: "target permanent you control gains protection ..."; at 5 or less
    life "you and each permanent you control": the row counted one creature's save."""
    card = test_card("Faith's Shield")
    held = {
        link.who: save_impact.holds_beside(link, card)
        for link in card_boost_links(card)
    }
    assert held == {"one": True, "group": False}


def test_a_cycled_save_is_as_often_as_the_card_is_cycled():
    """Agonasaur Rex on Brawl, where no line has its own count: the cycled share of its
    cast turns, by hand .0349 a seen copy's kept creatures times about .28."""
    kept = save_impact.saves(test_card("Agonasaur Rex"), BOARDS["brawl"]).kept
    assert 0.007 < kept < 0.013


def test_a_sorcery_s_indestructible_holds_nothing_beside_it():
    """Angelfire Ignition gives five keywords, indestructible among them, at sorcery
    speed: no answer is met with it, so the counted row says nothing of the others."""
    card = test_card("Angelfire Ignition")
    links = [link for link in card_boost_links(card) if link.held == "turn"]
    assert links
    assert not any(save_impact.holds_beside(link, card) for link in links)
