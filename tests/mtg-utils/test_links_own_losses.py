"""The card's own losses and the best of its abilities (ADR-0070's amendment of that
title): real cards through the registry's entry, each within a range around a value
worked by hand."""

from types import SimpleNamespace

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import paid
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS as ALL_BOARDS
from mtg_utils._analysis.links.impact import LIMITED, as_it_ends, impact
from mtg_utils._card_ir.crosswalk.reads import MISSING, final_chapter
from mtg_utils.testkit import test_card

#: The limited board as it reads a KIND of card (its counts of single cards off): the
#: figures here are worked by hand from the kinds; a card's own count is
#: ``test_links_own_door.py``'s.
BOARDS = {**ALL_BOARDS, "limited": LIMITED}


def _figure(name: str, family: str, part: str, board: str = "limited") -> float:
    rows = [f for f in (*fm.FAMILIES, *fm.CARD_FAMILIES) if f.name == family]
    return sum(
        got.value
        for row in rows
        for got in fm.figures_of(row, test_card(name), BOARDS[board], None)
        if got.part == part
    )


def _body(name: str, board: str) -> float:
    """The card's own printed body, in points (``families``' card family ``body``;
    the family of the same name in ``FAMILIES`` counts creature tokens)."""
    (row,) = [f for f in fm.CARD_FAMILIES if f.name == "body"]
    return sum(
        got.value
        for got in fm.figures_of(row, test_card(name), BOARDS[board], None)
        if got.part == "yours"
    )


def _near(got: float, hand: float) -> bool:
    return abs(got - hand) <= 0.05 * max(1.0, abs(hand))


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # a card as it enters, and two more at its sacrifice: .79 + 1.31, .71 + 1.13
        ("Futurist Forge", "limited", 2.10),
        ("Futurist Forge", "brawl", 1.84),
        # a card at each of its two: .79 + .77
        ("Metalspinner's Puzzleknot", "limited", 1.56),
        # its own sacrifice draws: once an own use, .79 (.34 by leaving alone)
        ("Nutrient Block", "limited", 0.79),
        ("Terrarion", "limited", 0.79),
        ("Terrarion", "brawl", 0.74),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_what_comes_before_or_with_the_end_is_counted_beside_it(name, board, hand):
    assert _near(_figure(name, "draw", "yours", board), hand)


# invariant: a draw that repeats over the stay ends with the card: the better of the two
def test_a_repeating_use_stays_the_alternative_to_the_end():
    assert _near(_figure("Compulsion", "draw", "yours"), 0.79)


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # three lost as it enters, three gained as it is eaten
        ("Spicy Oatmeal Pizza", 0.0),
        # the plus's one life a card, 1.71 cards; the ultimate's loss stands apart
        ("Ob Nixilis Reignited", -1.71),
        ("Metalspinner's Puzzleknot", -1.56),
        # its own meal at 3 x .57, and its Food token's, .33 of them eaten in the
        # average deck of Eldraine where .70 of Clues are cracked: 3 x .27
        ("Tough Cookie", 2.52),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_a_loss_is_the_price_of_what_another_number_counts(name, hand):
    assert _near(_figure(name, "life", "yours"), hand)


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # its rents at the ends of two own turns (three chapters), three (four)
        ("Summon: Fenrir", "limited", 6.01),
        ("Summon: Fenrir", "brawl", 4.82),
        ("Summon: Anima", "limited", 7.62),
        # nine mana: cast on .377 of the copies seen, not .619, and two turns later: .568
        # of the turn ends it was out for (14.55), each a little less worth
        ("Summon: Bahamut", "limited", 7.85),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_a_saga_creature_is_out_until_its_last_chapter(name, board, hand):
    assert _near(_figure(name, "body", "yours", board), hand)


# invariant: the kinds' reading, which no card's own count moves
def test_a_saga_creatures_end_comes_with_its_last_chapter():
    fenrir = test_card("Summon: Fenrir")
    (end,) = [x for x in card_leave_links(fenrir) if x.delivery == "state"]
    assert end.chapter == 3
    # .837 casts, .65 of them reach the third chapter's turn
    assert _near(impact(fenrir, BOARDS["limited"], "yours")[0], 0.65)
    # its body's stay stops there: no second loss in the card's figures
    assert paid.counted(fenrir, BOARDS["limited"])(end, 0.65) == 0
    assert _figure("Summon: Fenrir", "leave", "yours") == 0


# invariant: the kinds' reading, which no card's own count moves
def test_its_own_end_is_read_as_often_as_what_it_buys_is_counted():
    board = BOARDS["limited"]
    from mtg_utils._analysis.links.draws import card_draw_links
    from mtg_utils._analysis.links.life import card_life_links

    (dies,) = [x for x in card_draw_links(test_card("Nutrient Block")) if x.own_death]
    assert as_it_ends(test_card("Nutrient Block"), dies, board).ends_itself > 0.9
    # Haywire Mite's exile finds a target in .52 of its .90 casts: about
    # the share that dies anyway, so its life hardly moves
    (gain,) = [x for x in card_life_links(test_card("Haywire Mite")) if x.own_death]
    assert 0.2 < as_it_ends(test_card("Haywire Mite"), gain, board).ends_itself < 0.7
    assert _near(_figure("Haywire Mite", "life", "yours"), 0.98)


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # a front face that is no Saga stays as any creature does, though its
        # back face, a Saga creature, sorts before it by name
        ("Dion, Bahamut's Dominant // Bahamut, Warden of Light", "limited", 11.66),
        ("Dion, Bahamut's Dominant // Bahamut, Warden of Light", "brawl", 9.06),
        ("Jecht, Reluctant Guardian // Braska's Final Aeon", "limited", 13.21),
        ("Jecht, Reluctant Guardian // Braska's Final Aeon", "brawl", 10.26),
        ("Terra, Magical Adept // Esper Terra", "limited", 14.26),
        ("Terra, Magical Adept // Esper Terra", "brawl", 11.78),
    ],
)
# the front face's whole body (the curve by size, 2026-12-24); only the back face is a Saga
# invariant: the kinds' reading, which no card's own count moves
def test_a_saga_back_face_does_not_end_the_front_body(name, board, hand):
    assert _near(_body(name, board), hand)


# a front face that is a Saga creature still ends (the curve by size, 2026-12-24)
# eight mana on limited: .445 of the copies seen are cast, .685 of the turn ends (it was 6.07)
@pytest.mark.parametrize(("board", "hand"), [("limited", 4.625), ("brawl", 3.31)])
# invariant: the kinds' reading, which no card's own count moves
def test_a_saga_creature_of_five_chapters_reads_its_stay(board, hand):
    assert _near(_body("Summon: Knights of Round", board), hand)


# invariant: a payment of 50 life is opened, so the life is the triggers' alone: one for
# each spell cast while it is out (1.87 / 1.63) x .95. A floor: the second spell of a
# turn gives two (2.40 / 2.09 by hand)
@pytest.mark.parametrize(("board", "hand"), [("limited", 1.772), ("brawl", 1.553)])
def test_a_payment_of_life_it_may_not_have_is_left_open(board, hand):
    got = _figure("Aetherflux Reservoir", "life", "yours", board)
    assert abs(got - hand) <= 0.02
    assert _figure("Aetherflux Reservoir", "life", "aimed", board) == 0


def test_a_chapter_number_phase_leaves_missing_is_no_chapter():
    units = tuple(
        SimpleNamespace(node=SimpleNamespace(saga_chapter=number))
        for number in (MISSING, 3)
    )
    assert final_chapter(SimpleNamespace(name="Test Saga Dummy", units=units)) == 3


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # the card drawn and the lands fetched stand beside its own death
        ("Yavimaya Elder", "draw", "yours", 2.29, 2.49),
        # the dearest of the four taps' prices, the heaviest loss
        ("Staff of Compleation", "life", "yours", -3.51, -3.31),
        # a gain with no rate is added to the loss, not weighed against it: 2 life for each
        # of the .67 uses of what it buys (never the .96 of the attacks), 1.25 gained by
        # its extort, asked at each of 1.9 spells cast beside it
        ("The Kingpin of Crime", "life", "yours", -0.2, 0.02),
        # mana read at its own end
        ("Heaped Harvest", "mana", "had a use", 1.18, 1.28),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_the_readings_the_review_broke(name, family, part, low, high):
    assert low <= _figure(name, family, part) <= high
