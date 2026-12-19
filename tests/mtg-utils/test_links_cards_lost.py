"""The quick pass's draws batch (ADR-0070's amendment "the quick pass: an opponent's
cards lost"; the owner's decisions 74, 75 and 88; the coordinator's G263 offers 1, 2
and 8 (a)): a card a hand loses is a ``discard`` link of the card family, read in two
parts in cards never added (theirs: cards lost; yours: cards given up), QUICK PASS; and
an impulse whose permission names the exiled card itself is read by the existing
impulse reading. Hand values: ``~/mtg/tuner-work/cause-graph/impact/quick-pass/draws/
hand.py`` (``hand.txt``), computed without the slice's code."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._proof_kit import coverage as cv

BOARDS = {
    "limited": im.LIMITED,
    "brawl": im.BOARDS["brawl"],
    "commander": im.BOARDS["commander"],
}
DRAW = next(f for f in fm.FAMILIES if f.name == "draw")


def _card(name: str) -> dict:
    return testkit.test_card(name)


def _lost(name: str) -> list:
    return [link for link in card_draw_links(_card(name)) if link.route == "discard"]


def _near(value: float, hand: float) -> bool:
    """Two-sided: within 2% of the hand value."""
    return 0.98 * hand <= value <= 1.02 * hand


# ── the hand values (hand.py: limited, and three cards on Brawl and Commander) ──
@pytest.mark.parametrize(
    ("name", "board", "part", "hand"),
    [
        # 1 - (1 - 0.575 x noncreature share(t)) ** their_hand(t), one opponent
        ("Duress", "limited", "theirs", 0.374467),
        ("Duress", "brawl", "theirs", 0.343539),
        ("Duress", "commander", "theirs", 0.458787),
        # a target player read as one opponent; a nonland card: 1 - 0.425 ** h(t)
        ("Thoughtseize", "limited", "theirs", 0.660454),
        # min(2, their_hand(t)) on the cast turns
        ("Mind Rot", "limited", "theirs", 1.371282),
        # each opponent: three hands on Commander
        ("Burglar Rat", "limited", "theirs", 0.827726),
        ("Burglar Rat", "brawl", "theirs", 0.715303),
        ("Burglar Rat", "commander", "theirs", 2.202499),
        # a repeating trigger with no measured rate: counted once (at random, one)
        ("Hypnotic Specter", "limited", "theirs", 0.795368),
        # your own discard each upkeep, outside a gain: yours given up
        ("Rotting Regisaur", "limited", "yours", 1.401329),
        ("Rotting Regisaur", "brawl", "yours", 1.389566),
        ("Rotting Regisaur", "commander", "yours", 1.314666),
    ],
)
def test_the_cards_lost_equal_the_hand_values(name, board, part, hand):
    got = di.cards_lost(_card(name), BOARDS[board])
    assert _near(getattr(got, part), hand)
    other = "yours" if part == "theirs" else "theirs"
    assert getattr(got, other) == 0


@pytest.mark.parametrize(
    ("board", "theirs", "yours"),
    [
        # Rankle's Prank's mode "Each player discards two cards": opponents' hands
        # and your own hand by turn, two parts never added (a snapshot addition)
        ("limited", 1.31841, 1.402295),
        ("commander", 3.507277, 1.169092),
    ],
)
def test_each_players_discard_reads_both_parts_apart(board, theirs, yours):
    got = di.cards_lost(_card("Rankle's Prank"), BOARDS[board])
    assert _near(got.theirs, theirs)
    assert _near(got.yours, yours)


def test_the_exiled_card_is_read_once_when_a_later_permission_names_it():
    """Rashmi and Ragavan's "Then you may cast the exiled card without paying its
    mana cost if ... If you don't cast it this way, you may cast it this turn.":
    one card, one play link (the base's), never two (a snapshot addition)."""
    card = _card("Rashmi and Ragavan")
    plays = [link for link in card_draw_links(card) if link.route == "play"]
    assert [(link.window, link.free) for link in plays] == [("turn", False)]


def test_an_impulse_on_the_exiled_card_itself_is_a_card_gained():
    """Urza, Lord High Artificer's "{5}: Shuffle your library, then exile the top
    card. Until end of turn, you may play that card without paying its mana cost."
    (phase's ``TrackedSetFiltered`` of the exiled card): the existing impulse
    reading, a free play at the longer window's stated share (hand 0.113738)."""
    card = _card("Urza, Lord High Artificer")
    (play,) = [link for link in card_draw_links(card) if link.route == "play"]
    assert (play.window, play.free, play.from_zone) == ("turn", True, "Exile")
    assert _near(di.cards_gained(card, im.LIMITED), 0.113738)


# ── the facts ───────────────────────────────────────────────────────────────────
def test_a_revealed_hand_discard_is_one_opponents_chosen_card():
    (link,) = _lost("Duress")
    assert (link.whose, link.chooser, link.amount, link.one_player) == (
        "theirs",
        "you",
        1,
        True,
    )
    assert set(link.takes_filter) == {"noncreature", "nonland"}


def test_each_opponents_discard_names_no_one_player():
    (link,) = _lost("Burglar Rat")
    assert (link.whose, link.chooser, link.one_player) == ("theirs", "", False)


def test_a_random_discard_says_so():
    (link,) = _lost("Hypnotic Specter")
    assert link.discard_random


@pytest.mark.parametrize("name", ["Faithless Looting", "Wheel of Fortune"])
def test_a_discard_a_gain_carries_is_no_discard_link(name):
    """A loot's discards and a wheel's hand are that gain's ``discards`` / ``hand``
    (``draws._takes``): never a second reading."""
    assert _lost(name) == []


def test_an_exile_from_a_revealed_hand_is_a_card_lost_with_its_word():
    got = di.cards_lost(_card("Tidehollow Sculler"), im.LIMITED)
    assert got.theirs > 0
    assert di.EXILED in got.words


# ── unsized ─────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Collective Brutality", di.UNREAD_FILTER),
        ("Bottomless Pit", di.EVERY_PLAYERS_STEP),
    ],
)
def test_an_unread_discard_reads_zero_with_its_word(name, word):
    got = di.cards_lost(_card(name), im.LIMITED)
    assert (got.theirs, got.yours) == (0, 0)
    assert word in got.left


# ── the parts: never added, QUICK PASS, the coverage row ────────────────────────
def test_the_parts_are_never_added_and_the_gain_keeps_its_status():
    """Syphon Mind: "Each other player discards a card. You draw a card for each
    card discarded this way." Its draw stays the cards-gained figure with its own
    status; the opponents' discards are a part of their own, QUICK PASS."""
    card = _card("Syphon Mind")
    figures = {f.part: f for f in DRAW.read(card, im.LIMITED, None)}
    assert figures["yours"].value == di.cards_gained(card, im.LIMITED)
    assert figures["yours"].status == "stated"
    assert figures["theirs: cards lost"].value > 0
    assert figures["theirs: cards lost"].status == fm.QUICK == di.QUICK
    assert figures["theirs: cards lost"].unit == fm.CARDS_LOST


def test_a_target_player_is_read_as_one_opponent_with_its_word():
    figures = {f.part: f for f in DRAW.read(_card("Thoughtseize"), im.LIMITED, None)}
    assert di.TARGET_PLAYER in figures["theirs: cards lost"].words
    assert figures["yours"].value == 0


def test_a_discard_unit_is_covered_by_a_quick_pass_reading():
    (unit,) = cv.classify(fm.card_row(_card("Duress")))
    assert unit.cls == cv.A
    assert cv.covered_input([unit]) == fm.QUICK
