"""The small mends of round 4 on the joined version (ADR-0070's amendment "two kickers
of two colours", and the batches' own amendments of 2026-12-31 and 2027-01-01)."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import errs, families, how_many, ways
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


def _words(name: str, family: str, part: str, board: str = "limited") -> list[str]:
    return [
        word
        for read in card_readout(testkit.test_card(name), BOARDS[board]).families
        if read.family == family
        for one in read.figures
        if one.part == part
        for word in one.words
        if word.startswith(("LOW", "HIGH", "STATED"))
    ]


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


# invariant: 4b's figure, which no test held before
def test_the_cards_a_loss_on_your_turn_draws():
    """Kefka, Ruler of Ruin: .113 losses a copy in its own log, all after it turned
    over, of 2.2 life (an average creature's hit) to 5 (its own): .30 cards. Our hits
    bring .074 of them, and a log that other cards set off lifts no reading."""
    name = "Kefka, Court Mage // Kefka, Ruler of Ruin"
    assert 0.15 < _figure(name, "card draw", "turned over: yours") < 0.40


def test_a_removal_as_large_as_your_gain_says_it_is_low():
    """Gumdrop Poisoner is cast on the turn of a gain, at a creature that small."""
    (theirs,) = _words("Gumdrop Poisoner // Tempt with Treats", "removal", "theirs")
    assert theirs.startswith("LOW")
    assert "its player waits for it" in theirs


def test_a_removal_as_large_as_your_gain_is_no_kill_of_any_size(monkeypatch):
    """Its figure asks the gain's own size and never the row of "a kill of any size",
    which says HIGH."""
    card = testkit.test_card("Gumdrop Poisoner // Tempt with Treats")
    asked, row = [], families.qp.row

    def noted(name):
        asked.append(name)
        return row(name)

    monkeypatch.setattr(families.qp, "row", noted)
    (link,) = card_leave_links(card)
    leave = next(one for one in families.FAMILIES if one.name == "leave")
    assert leave.value(card, link, "theirs", COUNTED, asked.append) > 0
    assert families.QUICK in asked
    assert families.ANY_SIZE_ROW not in asked


def test_a_token_that_fights_beside_another_alone_says_it_is_high():
    """Toby's 4/4 "can't attack or block alone" and has the presence of one that can."""
    said = _words("Toby, Beastie Befriender", "creature tokens' bodies", "yours")
    assert [one for one in said if one.startswith("HIGH")]
    # invariant: a token with no such words says nothing of it
    said = _words("Elder Gargaroth", "creature tokens' bodies", "yours")
    assert not [one for one in said if "alone" in one]


@pytest.mark.parametrize("board", ["brawl", "commander"])
def test_what_a_rooms_other_door_brings_is_stated_where_no_log_is_counted(board):
    """Unholy Annex: how often your Demon is there is counted on limited's log alone."""
    name = "Unholy Annex // Ritual Chamber"
    (said,) = _words(name, "life", "theirs", board)
    assert said.startswith("STATED")
    assert "nobody counted it" in said
    # invariant: limited reads its own log
    assert not [
        one for one in _words(name, "life", "theirs") if one.startswith("STATED")
    ]


# invariant: one sentence or two, each static keeps its own part of the creature
@pytest.mark.parametrize("name", ["Spectral Grasp", "Pacifism"])
def test_two_statics_that_stop_two_things_keep_both_parts(name):
    """Spectral Grasp, "can't attack you ..." and "can't block creatures you control" in
    two sentences, and Pacifism in one: the creature is kept from both, .83 a copy."""
    for part in ("theirs: kept from attacking", "theirs: kept from blocking"):
        assert 0.75 < _figure(name, "locks", part) < 0.9
