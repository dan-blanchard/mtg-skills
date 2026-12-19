"""The quick pass's batch A1 (ADR-0070's amendment "the quick pass: prowess and the
counter verbs"): a printed prowess read from its keyword at your noncreature casts a
turn (row A1.1), adapt's counters on itself once a game (stated, the counter
reading), endure's counter arm on itself (row A1.2). Real cards through the public
entries on the real boards, inside two-sided ranges around the hand values of
``~/mtg/tuner-work/cause-graph/impact/quick-pass/a1/hand.py`` (``hand.txt``)."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BOARDS

BOARD_NAMES = ("limited", "brawl", "commander")


def _within(value: float, hand: float, share: float = 0.01) -> bool:
    lo, hi = sorted((hand * (1 - share), hand * (1 + share)))
    return lo < value < hi


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        ("Monastery Swiftspear", (1.029784, 0.891081, 0.797448)),
        ("Monastery Mentor", (0.944830, 0.856650, 0.813263)),
        ("Abbot of Keral Keep", (1.009449, 0.922760, 0.843170)),
    ],
)
def test_a_printed_prowess_reads_your_noncreature_casts(name, hand):
    """Its own body's +1/+1 for half a round at each of your noncreature casts, your
    turns' and the opponent's (row A1.1): the hand value within 1%, quick pass."""
    card = testkit.test_card(name)
    for board, want in zip(BOARD_NAMES, hand, strict=True):
        got = ab.ability_boosts(card, BOARDS[board])
        assert _within(got.yours, want), (name, board, got.yours, want)
        assert got.status == qp.QUICK
        (part,) = [p for p in got.parts if p.value]
        assert ab.CASTS_EACH in part.marks
        assert (ab.PROWESS_CASTS, "measured" if board == "limited" else "carried") in (
            part.inputs
        )


def test_prowess_is_a_link_built_from_its_keyword():
    """phase types prowess as the keyword alone: the link is keyed on its keyword
    row (CR 702.108a), one turn, on itself, and the row is covered."""
    card = testkit.test_card("Monastery Swiftspear")
    (link,) = [lk for lk in bo.card_boost_links(card) if lk.verb == bo.PROWESS]
    assert link.unit == "Monastery Swiftspear|kw:Prowess"
    assert (link.rule, link.held, link.who, link.side) == (
        bo.RULE_PROWESS,
        bo.TURN,
        "self",
        "yours",
    )
    assert ab.use_rule(link) == ab.PROWESS_RULE
    rows = [a for a in ac.classify(fm.card_row(card)) if a.keyword == "Prowess"]
    assert [a.cls for a in rows] == ["A"]


# invariant: a GRANTED prowess stays unsized on the base too (odd offer 1)
def test_a_granted_prowess_stays_unsized():
    card = testkit.test_card("Narset, Enlightened Exile")
    got = bi.boosted(card, BOARDS["limited"])
    assert got.yours == 0
    assert bi.NO_COLUMN in got.words


def test_adapt_puts_its_counters_once():
    """Adapt N (CR 701.46a: no counters while it has them): the counter reading on
    itself at its first use only, stated."""
    card = testkit.test_card("Incubation Druid")
    (link,) = [lk for lk in bo.card_boost_links(card) if lk.verb == "Adapt"]
    assert (link.count, link.held, link.who, link.repeatable) == (
        3,
        bo.COUNTER,
        "self",
        False,
    )
    for board, want in zip(BOARD_NAMES, (5.774075, 4.166424, 4.635262), strict=True):
        got = bi.boosted(card, BOARDS[board])
        assert _within(got.yours, want), (board, got.yours, want)
        assert got.status == bi.STATED


def test_endure_reads_its_counter_arm_on_itself():
    """Endure N on itself (CR 701.63a): its counter arm, quick pass (row A1.2)."""
    card = testkit.test_card("Fortress Kin-Guard")
    for board, want in zip(BOARD_NAMES, (3.577808, 3.066969, 3.026008), strict=True):
        got = bi.boosted(card, BOARDS[board])
        assert _within(got.yours, want), (board, got.yours, want)
        assert got.status == qp.QUICK


def test_endure_on_another_permanent_is_left_out():
    """ "It endures X" on the creature that entered: no link, its reason kept."""
    card = testkit.test_card("Warden of the Grove")
    assert not [lk for lk in bo.card_boost_links(card) if lk.verb == "Endure"]
    assert [g.reason for g in bo.card_left_out(card) if g.verb == "Endure"] == [
        bo.ENDURE_OTHER
    ]


def test_the_rows_name_their_words():
    assert qp.word_of(qp.row(ab.PROWESS_RULE)) == ab.PROWESS_CASTS
    assert qp.row_for(qp.BOOST, bi.ENDURE_ARM)["id"] == "A1.2"


@pytest.mark.parametrize(
    "name",
    [
        "Stormcatch Mentor",
        "Pompous Battlemage",
        "Variable Chaser",
        "Elsha, Threefold Master",
    ],
)
def test_a_prowess_that_stacks_across_a_band_is_not_a_zero_answer(name):
    """One cast crosses no band but two in a turn would: the stacked casts are
    unread (the base's REPEATS_UNREAD case), a word NOT in the zero answers, so
    the unit is not covered."""
    card = testkit.test_card(name)
    for board in BOARD_NAMES:
        got = ab.ability_boosts(card, BOARDS[board])
        words = {p.word for p in got.parts if p.word}
        assert ab.PROWESS_STACKS in words, (name, board, words)
        assert not words & ac.ZERO_ANSWERS, (name, board, words)
    rows = [a for a in ac.classify(fm.card_row(card)) if a.keyword == "Prowess"]
    assert rows
    assert all(a.cls != "A" for a in rows), [a.cls for a in rows]


def test_a_top_band_prowess_keeps_its_zero_answer():
    """Two casts gain a top-band body nothing either: a true zero answer."""
    card = testkit.test_card("Thor Odinson")
    got = ab.ability_boosts(card, BOARDS["limited"])
    words = {p.word for p in got.parts if p.word}
    assert ab.PROWESS_STACKS not in words
    assert words & ac.ZERO_ANSWERS, words
