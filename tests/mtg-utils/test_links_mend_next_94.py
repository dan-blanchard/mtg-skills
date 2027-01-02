"""The small mends of round 4 on the joined version (ADR-0070's amendment "two kickers
of two colours", and the batches' own amendments of 2026-12-31 and 2027-01-01)."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import errs, how_many, ways
from mtg_utils._analysis.links.cost_changes import card_cost_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.graveyard_moves import card_graveyard_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.value_readout import card_readout

COUNTED = BOARDS["limited"]
ANGEL = "Archangel of Wrath"


def _figure(name: str, family: str, part: str = "yours") -> float:
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), COUNTED).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


# ── Two kickers of two colours ───────────────────────────────────────────────


@pytest.mark.parametrize(
    ("turn", "both"),
    [
        # DMU's turn 5: two, three, four and five types on .372 .364 .185 .063 of the
        # turns, one of them white: (2 x .364 + 6 x .185 + 12 x .063) over
        # 3 x (.372 + 2 x .364 + 3 x .185 + 4 x .063)
        (5, 0.453),
        (8, 0.535),
    ],
)
def test_both_kicker_colours_stand_by_the_types_counted_in_the_set(turn, both):
    got = ways._all_of_them(testkit.test_card(ANGEL), turn, 2)
    assert both - 0.002 < got < both + 0.002


def test_one_named_type_is_a_quarter_of_the_others_there():
    """.25 x (.372 + 2 x .364 + 3 x .185 + 4 x .063) on turn 5."""
    card = testkit.test_card(ANGEL)
    assert how_many.named_types(card, 5, 1) == pytest.approx(0.477, abs=0.001)
    assert how_many.named_types(card, 5, 2) == pytest.approx(0.216, abs=0.001)


def test_a_set_whose_land_types_nobody_counted_keeps_the_stated_step():
    """Wastescape Battlemage is played in a set of no such count."""
    card = testkit.test_card("Wastescape Battlemage")
    assert how_many.named_types(card, 5, 1) is None
    assert ways._all_of_them(card, 5, 2) == pytest.approx(0.3)


def test_the_stated_step_says_that_it_is_stated(monkeypatch):
    card = testkit.test_card(ANGEL)
    twice = next(n for n in card_leave_links(card) if n.ability.endswith("|2"))
    assert errs.TWO_COLOURS_MORE in errs.of_link(twice, card, COUNTED)
    monkeypatch.setattr(how_many, "named_types", lambda *_asked: None)
    said = errs.of_link(twice, card, COUNTED)
    assert errs.TWO_COLOURS_STATED in said
    assert errs.TWO_COLOURS_MORE not in said


# ── Which way a figure errs ──────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "links", "word"),
    [
        ("The Bath Song", card_graveyard_links, errs.ALL_THAT_LIE_THERE),
        ("Quintorius Kand", card_graveyard_links, errs.ALL_THAT_LIE_THERE),
        ("Curator of Sun's Creation", card_cost_links, errs.NO_BOUND_TAKEN),
        ("Bloodthirsty Conqueror", card_life_links, errs.HITS_ALONE),
        ("Kefka, Court Mage // Kefka, Ruler of Ruin", card_draw_links, errs.HITS_ALONE),
    ],
)
def test_a_number_taken_at_its_most_or_short_says_so(name, links, word):
    card = testkit.test_card(name)
    said = [errs.of_link(link, card, COUNTED) for link in links(card)]
    assert [word in one for one in said].count(True) == 1


# invariant: a printed number, a printed bound and a counted loss carry none of them
@pytest.mark.parametrize(
    ("name", "links"),
    [
        ("Tymaret, Chosen from Death", card_graveyard_links),
        ("Geological Appraiser", card_cost_links),
        ("Valgavoth, Harrower of Souls", card_draw_links),
    ],
)
def test_what_is_printed_or_counted_needs_no_such_word(name, links):
    card = testkit.test_card(name)
    words = {errs.ALL_THAT_LIE_THERE, errs.NO_BOUND_TAKEN, errs.HITS_ALONE}
    assert links(card)
    assert not any(words & {*errs.of_link(one, card, COUNTED)} for one in links(card))


# ── An opponent's loss on your turn ──────────────────────────────────────────


def test_the_cards_a_loss_on_your_turn_draws():
    """Kefka, Ruler of Ruin: .113 losses a copy in its own log, all after it turned
    over, of 2.2 life (an average creature's hit) to 5 (its own): .30 cards. Our hits
    bring .074 of them, and a log that other cards set off lifts no reading."""
    name = "Kefka, Court Mage // Kefka, Ruler of Ruin"
    assert 0.15 < _figure(name, "card draw", "turned over: yours") < 0.40
