"""How many basic land types stand among your lands (domain, CR 305.6): counted by own
turn in the decks of the sets that print the cards that ask (``data/board_counts.json``,
``basic_types``; ADR-0070's amendment "the counts of batch 3: land types, dungeons,
doors, copies and backs")."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import cost_changes, how_many
from mtg_utils._analysis.links.cost_impact import mana_saved
from mtg_utils._analysis.links.impact import BOARDS, LIMITED, impact
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils.testkit import test_card


def _mean(card: str, turn: int) -> float:
    return sum(n * share for n, share in how_many.basic_types({"name": card}, turn))


def test_the_sets_that_play_the_card_answer():
    # Dominaria United holds 2.91 on turn 5; the plain sets 2.12 (2.17, 2.14, 2.04)
    assert _mean("Meria's Outrider", 5) == pytest.approx(2.907, abs=0.01)
    assert _mean("Tribal Flames", 5) == pytest.approx(2.115, abs=0.01)
    # .72 of Leyline Binding's copies are Dominaria United's, .28 Thunder Junction's
    assert _mean("Leyline Binding", 5) == pytest.approx(2.69, abs=0.01)
    assert _mean("Meria's Outrider", 0) == 0


def test_an_arrival_deals_as_much_as_there_are_types():
    # by hand: .6934 uses a copy seen x 3.049 types on its cast turns = 2.114
    card = test_card("Meria's Outrider")
    assert 2.04 < life_moved(card, LIMITED).theirs < 2.19


def test_one_plus_the_types_is_a_size():
    """Drag to the Bottom: -X/-X, one plus the types: about four, read as a size and
    no more as a count nobody has a figure for."""
    card = test_card("Drag to the Bottom")
    assert 1.75 < impact(card, LIMITED, "theirs")[0] < 1.90


def test_a_body_as_large_as_the_types():
    """Matca Rioters is of no counted set: its size on turn 5 is the plain sets' count,
    one type as often as .10 and three or more as often as .22."""
    from mtg_utils._analysis.links.creature_body import card_body

    body = card_body(test_card("Matca Rioters"))
    assert body is not None
    assert body.counted is not None
    levels = dict(bp._size_levels(body.counted, LIMITED, 5))
    assert levels == dict(how_many.basic_types({"name": "Matca Rioters"}, 5))
    assert 0.05 < levels[1] < 0.15
    assert levels[2] > 0.6


# invariant: the base already asks by the card's name; no test held it (review M1)
def test_a_body_sized_by_the_types_asks_for_its_own_set():
    """Nishoba Brawler is a Dominaria United card: 2.91 types on turn 5 (its set's
    count), where a body that forgot its own name would read the plain sets' 2.12."""
    from mtg_utils._analysis.links.creature_body import card_body

    body = card_body(test_card("Nishoba Brawler"))
    assert body is not None
    assert body.counted is not None
    levels = bp._size_levels(body.counted, LIMITED, 5)
    assert sum(n * share for n, share in levels) == pytest.approx(2.907, abs=0.01)


def test_every_board_reads_the_count():
    card = test_card("Meria's Outrider")
    for board in BOARDS.values():
        one = life_moved(card, board).theirs
        assert one > 0
        got = how_many.levels_of(
            how_many.BASIC_TYPES, card, board, 5, out=False, itself=False
        )
        assert got == how_many.basic_types(card, 5)


def test_an_abilitys_own_cut_reads_the_types():
    """Jodah's Codex: by hand 3.25 types on the turns it is used x .188 uses = .61."""
    card = test_card("Jodah's Codex")
    (cut,) = (
        link
        for link in cost_changes.card_cost_links(card)
        if link.verb == "AbilityCostReduction"
    )
    assert cut.board_count == how_many.BASIC_TYPES
    assert 0.56 < mana_saved(card, LIMITED).abilities.value < 0.66
