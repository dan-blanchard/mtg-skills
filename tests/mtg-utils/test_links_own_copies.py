"""Copies of the card's own name left in your library as a line looks for one, counted
look by look in limited's games (``data/kinds_in_decks.json``, ``named``; ADR-0070's
amendment "the counts of batch 3: land types, dungeons, doors, copies and backs")."""

from __future__ import annotations

import pytest

from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links.arrivals_impact import NAMED_COPY, arrivals
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils.testkit import test_card


def test_each_line_finds_as_many_copies_as_counted():
    """By hand, from the counts and the shared uses of each line."""
    # cast in .837 of the copies seen, .95 of its chance, 1.54 copies left on the mean
    # (the games themselves: 1.28 found for a copy not itself found)
    assert cards_gained(test_card("Gathering Throng"), LIMITED) == pytest.approx(
        1.225, abs=0.03
    )
    # .465 hits a game x .95: the first look at .89, a second at .51, .80 between them
    assert cards_gained(test_card("Tempest Hawk"), LIMITED) == pytest.approx(
        0.353, abs=0.015
    )
    # .515 uses a game, .98 at the first look and .95 at the second (the games: .53)
    got = arrivals(test_card("Magitek Infantry"), LIMITED)
    assert got.yours_creature.value == pytest.approx(0.501, abs=0.01)


@pytest.mark.parametrize(
    ("row", "before", "asks", "found"),
    [
        (ck.EVERY_COPY, 0, 0, 1.5402),
        (ck.EVERY_COPY, 0, 1, 1),  # never more than it asks
        (ck.ONE_COPY, 1, 1, 0.5067),
        (ck.ONE_COPY, 0.5, 1, 0.69785),  # between two looks, the line between them
        (ck.PAID_COPY, 2, 1, 0.8074),
        (ck.PAID_COPY, 7.4, 1, 0.8074),  # the last look counted, from then on
    ],
)
def test_the_share_by_look(row, before, asks, found):
    card = test_card("Magitek Infantry")
    assert ck.own_copies(row, before, asks, card, LIMITED) == pytest.approx(found)


@pytest.mark.parametrize("board", [BRAWL, COMMANDER])
def test_a_singleton_deck_holds_no_second_copy(board):
    """CR 903.5b; "a deck can have any number of" is read off the card."""
    for name in ("Gathering Throng", "Magitek Infantry"):
        assert ck.own_copies(ck.EVERY_COPY, 0, 0, test_card(name), board) == 0
    throng = test_card("Gathering Throng")
    assert cards_gained(throng, board) == 0
    assert arrivals(test_card("Magitek Infantry"), board).yours_creature.value == 0
    draw = next(f for f in families.FAMILIES if f.name == "draw")
    ((_link, row),) = families.link_rows(draw, throng, board)
    assert row["why"] == ck.NO_SECOND_COPY
    assert cards_gained(test_card("Tempest Hawk"), board) > 0
    # the 0 is the line's own answer: no line of either card is left unread
    for name in ("Gathering Throng", "Magitek Infantry"):
        assert value_readout.card_readout(test_card(name), board).not_read == ()


def test_the_card_itself_is_no_second_copy():
    """Rekindling Phoenix returns itself from the graveyard: a singleton deck has it."""
    enters = next(f for f in families.FAMILIES if f.name == "enters")
    ((link, row),) = families.link_rows(enters, test_card("Rekindling Phoenix"), BRAWL)
    assert link.own_name
    assert row["why"] == NAMED_COPY


def test_only_its_own_name_is_another_copy():
    def own(name):
        links = card_draw_links(test_card(name))
        return [lk.own_name for lk in links if lk.verb == "SearchLibrary"]

    assert own("Gathering Throng") == own("Tempest Hawk") == [True]
    # a card that names none, and one that names two others
    assert own("Shield-Wall Sentinel") == [False]
    links = card_enter_links(test_card("Agency Outfitter"))
    assert [lk.own_name for lk in links] == [False]
