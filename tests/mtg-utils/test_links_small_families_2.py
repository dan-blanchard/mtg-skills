"""The small families' open lines, second half (rows S2.1 and S2.2 of the quick pass):
protection or hexproof from a quality, and a counter held in play. Every value was worked
by hand before the code (the amendment names the scripts)."""

import dataclasses

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import counter_impact as ci
from mtg_utils._analysis.links import families as fa
from mtg_utils._analysis.links import paid
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.countering import card_countering_links
from mtg_utils._analysis.links.impact import BOARDS


def _near(got: float, hand: float) -> bool:
    return 0.98 * hand <= got <= 1.02 * hand


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # hexproof from each colour: every answer, as plain hexproof
        ("Breaker of Creation", 1.857, 1.012),
        # one colour, one answer in five; two colours, two in five
        ("Master of Waves", 0.535, 0.432),
        ("Ureni, the Song Unending", 2.385, 1.295),
    ],
)
def test_a_colour_is_its_share_of_the_answers(name, limited, brawl):
    card = testkit.test_card(name)
    for board, hand in (("limited", limited), ("brawl", brawl)):
        got = pi.protected(card, BOARDS[board])
        assert _near(got.yours, hand)
        assert got.status == qp.QUICK


def test_a_kind_hardly_any_answer_is_stops_none_and_says_quick():
    card = testkit.test_card("Resilient Roadrunner")
    got = pi.protected(card, BOARDS["limited"])
    assert (got.yours, got.words) == (0.0, (pi.NO_SUCH_ANSWER,))
    row = fa.card_row(card, BOARDS["limited"])
    keyword = [a for a in ac.classify(row) if pi.NO_SUCH_ANSWER in a.sub]
    assert [a.input for a in keyword] == [qp.QUICK]


# invariant: a quality no row holds keeps its word, and plain hexproof its own number
def test_the_other_qualities_and_plain_hexproof_stand():
    # a printed colour, for a turn, to one creature: neither lasting nor named in answer
    wizard = pi.protected(testkit.test_card("Goblin Wizard"), BOARDS["limited"])
    assert (wizard.yours, wizard.words) == (0.0, (pi.QUALITY,))
    tyrant = pi.protected(testkit.test_card("Carnage Tyrant"), BOARDS["limited"])
    assert _near(tyrant.yours, 2.499)  # from the code  ; the curve by size, 2026-12-24
    assert tyrant.status == "measured"


def _by_kind(board: str):
    """A board that reads no card's own counts."""
    return dataclasses.replace(BOARDS[board], own_counts=False)


def _given_up(card: dict, board: str) -> float:
    """What the card's payment gives up, as the readout counts it."""
    b, leave = _by_kind(board), fa.by_name("leave")
    (link,) = [k for k in paid._payments(card) if paid.is_payment(k)]
    own = leave.value(card, link, "yours", b, lambda _status: None)
    return paid.counted(card, b)(link, own)


@pytest.mark.parametrize(("board", "hand"), [("limited", 0.1008), ("brawl", 0.0934)])
# invariant: its kind's rate, asked of the board without the counts since they are read
def test_a_counter_held_in_play_stops_and_costs_as_often(board, hand):
    """By its kind's rate; its own count is ``test_links_own_uses_removal``'s."""
    card, kinds = testkit.test_card("Diversion Unit"), _by_kind(board)
    got = ci.spells_stopped(card, kinds)
    assert got.measured.value == 0  # it counters no permanent spell
    # close: a counter of mana value 2 stops .1000, one of 2 + 1 (its use) .1008
    assert abs(got.inferred.value - hand) <= 0.0004
    assert got.inferred.status == qp.QUICK
    assert _near(_given_up(card, board), hand)


@pytest.mark.parametrize(
    ("name", "word"), [("Unyaro Griffin", "LATER"), ("Ouphe Vandals", "ABILITIES")]
)
# invariant: the helper reads the board without the counts
def test_a_counter_no_stop_is_counted_for_gives_nothing_up(name, word):
    card = testkit.test_card(name)
    got = ci.spells_stopped(card, BOARDS["limited"])
    assert got.inferred.value == 0
    assert [w for w, _verb in got.left] == [getattr(ci, word)]
    assert _given_up(card, "limited") == 0


# invariant: a counter cast from the hand reads its own curve
def test_a_counterspell_stands():
    got = ci.spells_stopped(testkit.test_card("Essence Scatter"), BOARDS["limited"])
    assert _near(got.measured.value, 0.6579)


# invariant: a counter that does not give its permanent up is no counter held for one stop
def test_a_counter_on_a_permanent_that_stays_keeps_its_word():
    card = testkit.test_card("Ertai, Wizard Adept")  # "{2}{U}{U}, {T}: Counter ..."
    (link,) = card_countering_links(card)
    got = ci.spells_stopped(card, BOARDS["limited"])
    assert (got.measured.value, got.inferred.value) == (0, 0)
    assert [word for word, _verb in got.left] == [ci.LATER]
    assert ci.held_stops(card, link, BOARDS["limited"]) is None
