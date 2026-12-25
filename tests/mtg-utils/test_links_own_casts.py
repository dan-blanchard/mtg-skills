"""A counted card is cast as often, and when, as its own copies were
(``links.own_casts``; ADR-0070's amendment "a counted card is cast as its own copies
were"): the board every family is handed (``ways.card_ways``) on limited, against
``data/own_counts.json`` as it stands."""

import dataclasses

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links import ways
from mtg_utils._analysis.links.impact import BOARDS, BRAWL, LIMITED

COUNTED = BOARDS["limited"]


def _by_turn(card, board, value=None):
    """The casts of a seen copy by own turn, as every family reads them."""
    value = im.printed_value(card) if value is None else value
    return dict(im.cast_turns(value, board, im.stays_as(card)))


def _casts(card, board):
    """The same over all the ways to cast the card: they share out one cast."""
    out = {}
    for way, on in ways.card_ways(card, board):
        for turn, share in _by_turn(way, on).items():
            out[turn] = out.get(turn, 0) + share
    return out


def _of_the_file(card):
    return dict(enumerate(oc.of(card).casts, start=1))


# ── The neck ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Howler's Heavy", 0.18, 0.21),
        ("Snakeskin Veil", 0.68, 0.71),
        ("Lórien Revealed", 0.42, 0.45),
        ("Gorehorn Raider", 0.60, 0.80),
    ],
)
def test_a_counted_card_is_cast_as_its_own_copies_were(name, low, high):
    """How often, and on which own turn: the file's figure on each."""
    card = testkit.test_card(name)
    got, held = _casts(card, COUNTED), _of_the_file(card)
    assert low <= sum(got.values()) <= high
    assert {t: n for t, n in held.items() if n} == pytest.approx(got, abs=1e-9)


def test_a_card_of_few_copies_is_cast_when_its_kind_is():
    """Drill Too Deep, 2,550 copies: .68 of them cast, on the turns any instant of its
    mana value is."""
    card = testkit.test_card("Drill Too Deep")
    got, kind = _casts(card, COUNTED), _casts(card, LIMITED)
    assert 0.66 <= sum(got.values()) <= 0.70
    level = sum(oc.of(card).casts) / sum(kind.values())
    assert got == pytest.approx({t: n * level for t, n in kind.items()})
    assert not oc.of(card).by_turn


# invariant: no board but limited's own reads the counts
@pytest.mark.parametrize("board", [LIMITED, BRAWL], ids=["limited, off", "brawl"])
def test_a_board_without_the_counts_reads_the_kind(board):
    card = testkit.test_card("Snakeskin Veil")
    assert ways.as_cast(card, board) is board


# invariant: a card the file has not keeps its kind
def test_a_card_nobody_counted_reads_its_kind():
    card = testkit.test_card("Venerated Loxodon")
    assert _casts(card, COUNTED) == _casts(card, LIMITED)


def test_a_dearer_cast_comes_no_oftener_than_the_card():
    """An ability of Howler's Heavy read as a card of its own six mana: a six-mana
    creature's turns, at the level of a card cast .19 where its kind is cast .80."""
    card = testkit.test_card("Howler's Heavy")
    [(_way, on)] = ways.card_ways(card, COUNTED)
    got, kind = _by_turn(card, on, 6), _by_turn(card, LIMITED, 6)
    level = sum(_casts(card, COUNTED).values()) / sum(_casts(card, LIMITED).values())
    assert 0.2 < level < 0.3
    assert got == pytest.approx({t: n * level for t, n in kind.items()})


def test_the_body_comes_with_the_own_casts():
    """Howler's Heavy, a 3/4 cast .193 of the time where its kind is cast .795: worth
    about a quarter of what it was, a little less for it comes later."""
    card = testkit.test_card("Howler's Heavy")

    def worth(board):
        return sum(bp.presence(*way).value for way in ways.card_ways(card, board))

    assert 0.18 <= worth(COUNTED) / worth(LIMITED) <= 0.193 / 0.795


# invariant: another card's casts are never this one's
def test_a_second_card_on_the_board_keeps_its_kinds_casts():
    """The yardstick of a removal line is a plain kill spell's, whoever's board asks."""
    card = testkit.test_card("Howler's Heavy")
    [(_way, on)] = ways.card_ways(card, COUNTED)
    assert im.plain_kill(on) == im.plain_kill(LIMITED)


def test_a_face_that_only_turns_comes_no_oftener_than_the_card():
    """Arlinn Kord's back is read once, in the games that reach its turn: no more of
    them than cast the card."""
    card = testkit.test_card("Arlinn Kord // Arlinn, Embraced by the Moon")
    [(_way, on)] = ways.card_ways(card, COUNTED)
    ((_turn, share),) = im.transformed_once(im.printed_value(card), on)
    ((_same, before),) = im.transformed_once(im.printed_value(card), LIMITED)
    assert share == pytest.approx(sum(oc.of(card).casts))
    assert share < before


# invariant: the switch off is limited as it was
def test_the_switch_alone_decides():
    """The counted board with its switch off is limited as it was."""
    card = testkit.test_card("Howler's Heavy")
    off = dataclasses.replace(COUNTED, own_counts=False)
    assert _casts(card, off) == _casts(card, LIMITED)
