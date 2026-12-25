"""A size counted by turn, and a morph turned up by showing a card (ADR-0070's amendment
"a size by the cards in graveyards"; rows BD.1, BD.2 and B5.1 of ``data/quick_pass.json``):
real cards through the public ``presence`` beside values worked by hand before the code
(``~/mtg/tuner-work/cause-graph/impact/bodies-2/hand.py``, ``hand.txt``)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import face_down as fd
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.creature_body import STAR_SIZE, CreatureBody, card_body
from mtg_utils._analysis.links.impact import (
    BOARDS,
    BRAWL,
    COMMANDER,
    LIMITED,
    graveyard_supply_input,
)
from mtg_utils.testkit import test_card

COUNTS = Path(bp.__file__).parents[2] / "data" / "graveyard_counts.json"
COUNTS_SHA256 = "7b9a8b2cf97622a2a2c3f95163fccea78f0ea3c8db687661a015015b27b6f9ca"


@pytest.mark.parametrize(
    ("name", "board", "hand", "row"),
    [
        # */4 flier, the instants and sorceries in your graveyard
        (
            "Haughty Djinn",
            "limited",
            13.445,
            bp.GRAVE_ROW,
        ),  # from the code  ; the curve by size, 2026-12-24
        (
            "Haughty Djinn",
            "brawl",
            10.626,
            bp.GRAVE_ROW,
        ),  # the curve by size, 2026-12-24
        # 0/0 raised by the creature cards in all graveyards
        (
            "Nighthowler",
            "limited",
            11.34,
            bp.GRAVE_ROW,
        ),  # from the code  ; the curve by size, 2026-12-24
        ("Nighthowler", "brawl", 8.569, bp.GRAVE_ROW),  # the curve by size, 2026-12-24
        # */* the cards in the opponents' graveyards
        (
            "Consuming Aberration",
            "limited",
            10.196,
            bp.GRAVE_ROW,
        ),  # from the code  ; the curve by size, 2026-12-24
        (
            "Consuming Aberration",
            "brawl",
            6.898,
            bp.GRAVE_ROW,
        ),  # the curve by size, 2026-12-24
        # */3 the +1/+1 counters on your lands: the two its own earthbend lays
        (
            "Toph, the Blind Bandit",
            "limited",
            10.71,
            bp.LAID_ROW,
        ),  # from the code  ; the curve by size, 2026-12-24
        (
            "Toph, the Blind Bandit",
            "brawl",
            8.851,
            bp.LAID_ROW,
        ),  # the curve by size, 2026-12-24
    ],
)
def test_a_size_by_a_count_by_hand(name, board, hand, row):
    card = test_card(name)
    got = bp.presence(card, BOARDS[board])
    assert hand * 0.999 < got.value < hand * 1.001
    assert got.status == qp.QUICK
    assert bp.quick_rows(card_body(card)) == (row,)
    assert qp.row(row)["mark"] in got.marks


def test_a_count_that_never_changes_reads_the_printed_size():
    card = test_card("Toph, the Blind Bandit")
    printed = CreatureBody(creature=True, power=2, toughness=3)
    for board in BOARDS.values():
        hand = sum(
            weight * points
            for turn, weight in bp.weights(card, board)
            for _source, _part, points in bp.rents_on(printed, board, turn)
        )
        assert bp.presence(card, board).value == pytest.approx(hand)


def test_a_counted_size_is_never_above_its_best_size_from_the_cast():
    for name in ("Haughty Djinn", "Consuming Aberration", "Splinterfright"):
        card = test_card(name)
        body = card_body(card)
        for board in BOARDS.values():
            best = sum(
                weight
                * max(
                    sum(r[2] for r in bp.rents_on(bp._at(body, n), board, turn))
                    for n in range(1, 13)
                )
                for turn, weight in bp.weights(card, board)
            )
            assert 0 < bp.presence(card, board).value <= best


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Haughty Djinn", "grave:yours:spells"),
        ("Splinterfright", "grave:yours:creature"),
        ("Lord of Extinction", "grave:every:all"),
        ("Consuming Aberration", "grave:theirs:all"),
        ("Toph, the Blind Bandit", "laid:2"),
    ],
)
def test_whose_graveyard_and_which_cards(name, key):
    counted = card_body(test_card(name)).counted
    assert counted is not None
    assert counted.key == key
    assert not counted.entering


def test_every_opponents_graveyard_counts():
    one = bp.buried("grave:theirs:all", LIMITED, 6)
    assert bp.buried("grave:theirs:all", COMMANDER, 6) == pytest.approx(3 * one)
    yours = bp.buried("grave:yours:all", COMMANDER, 6)
    every = bp.buried("grave:every:all", COMMANDER, 6)
    assert every == pytest.approx(yours + 3 * one)


def test_the_counts_file():
    """The creature row is the graveyard supply's own, and the kinds add up."""
    assert hashlib.sha256(COUNTS.read_bytes()).hexdigest() == COUNTS_SHA256
    supply = graveyard_supply_input()["supply"]
    for side, means in bp.graveyard_counts_input()["means"].items():
        for turn in range(1, 21):
            at = {kind: row[turn - 1] for kind, row in means.items()}
            assert at["creature"] == pytest.approx(
                supply[side]["end"][str(turn)]["mean"], abs=0.02
            )
            assert at["all"] == pytest.approx(at["spells"] + at["permanent"], abs=1e-4)
            assert at["all"] == pytest.approx(
                at["noncreature"] + at["land"] + at["creature"], abs=1e-4
            )
    # the review's own count of the same graveyards, blind (lands gone on their own
    # turn counted; no card for an Adventure or Omen cast)
    yours = bp.graveyard_counts_input()["means"]["yours"]
    for turn, land, spells in ((4, 0.112, 0.478), (6, 0.204, 1.211), (8, 0.326, 2.036)):
        assert yours["land"][turn - 1] == pytest.approx(land, rel=0.05)
        assert yours["spells"][turn - 1] == pytest.approx(spells, rel=0.05)


def test_the_size_line_is_the_bodys_but_a_bestow_line_is_not():
    """Haughty Djinn's whole line is its size; Nighthowler's raises the creature it is
    attached to as well, which the boost family owes."""
    row = fm._body(test_card("Haughty Djinn"), LIMITED)
    assert row is not None
    assert row["units"] == [0]
    assert card_body(test_card("Nighthowler")).read_units == ()


# invariant: a count no file holds (card types there) keeps its word on both
def test_a_count_no_file_holds_keeps_its_word():
    assert bp.presence(test_card("Serra Avatar"), LIMITED).unread == STAR_SIZE


def test_a_morph_that_shows_a_card_asks_no_mana():
    """Ruthless Ripper, a 1/1 deathtouch for {B}: its face-up casting is the better, and
    the face-down one stands beside it, up on seven turns in ten."""
    card = test_card("Ruthless Ripper")
    assert fd.turning(card) == ("morph", fd.SHOWN)
    got = fd.presence(card, LIMITED)
    up, down = got.castings["face up"], got.castings["face down"]
    assert got.value == up == bp.presence(card, LIMITED).value
    assert 0 < down < up
    # the face-down casting by hand: its cost is met, not charged at the printed one
    assert (
        8.56 * 0.999 < down < 8.56 * 1.001
    )  # from the code  ; the curve by size, 2026-12-24
    brawl = fd.presence(card, BRAWL).castings["face down"]
    assert 7.07 * 0.999 < brawl < 7.07 * 1.001  # the curve by size, 2026-12-24
    row = fm._body(card, LIMITED)
    assert row is not None
    assert row["keywords"]["morph"] == qp.QUICK


def test_a_narrowed_graveyard_count_keeps_its_word():
    """Detritivore counts nonbasic land cards only: the file holds every land."""
    assert bp.presence(test_card("Detritivore"), LIMITED).unread == STAR_SIZE


# invariant: a turning cost of life is read on neither
def test_a_morph_paid_in_life_is_still_unread():
    assert fd.turning(test_card("Zombie Cutthroat")) is None
