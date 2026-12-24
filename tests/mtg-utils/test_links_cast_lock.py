"""The quick pass's batch A6 (ADR-0070's amendment "the quick pass: cast locks"): a static
"your opponents can't cast spells during your turn" (phase's ``CantCastDuring``) is a
protection link (``protection.CAST_LOCK``) whose number is EVENTS: each opponent's mean
casts on your own turns while the card is out (``data/own_cast_rates.json``
theirs/other/all, the arrival turn 0) times the opponents, quick pass, beside the points
and never added. "Only as a sorcery" reads the same window as a floor. Hand values:
``~/mtg/tuner-work/cause-graph/impact/quick-pass/a6/hand.py`` (``hand.txt``), from the
cast-rate file and ``impact.use_turns`` with no call to this slice's code. Ranges: 1%
either side."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils.testkit import test_card

LIMITED = im.BOARDS["limited"]
BRAWL = im.BOARDS["brawl"]
COMMANDER = im.BOARDS["commander"]


def _between(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.99, hand * 1.01))
    return lo <= value <= hi


def _lock(name: str) -> pr.ProtectionLink:
    (got,) = [
        x for x in pr.card_protection_links(test_card(name)) if x.verb == pr.CAST_LOCK
    ]
    return got


def test_a_cast_lock_link_carries_who_and_when():
    link = _lock("Kutzil, Malamet Exemplar")
    assert (link.protects, link.locks, link.window) == (
        "you",
        "Opponents",
        "DuringYourTurn",
    )
    assert link.stops == (pr.OPPOSING_CAST,)
    assert link.lasting == "static"
    assert not link.conditional


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # hand.txt: sum over own turns t of (weight out after arrival) x theirs/other
        # [t], times the opponents; the arrival turn counted, or the opponents left
        # out on Commander (0.138), both fall outside
        ("Voice of Victory", LIMITED, 0.16607),
        ("Voice of Victory", BRAWL, 0.15491),
        ("Voice of Victory", COMMANDER, 0.41509),
        ("Kutzil, Malamet Exemplar", LIMITED, 0.13513),
        ("Myrel, Shield of Argive", LIMITED, 0.11311),  # from the code
        ("Dragonlord Dromoka", LIMITED, 0.07012),  # from the code
        ("Dragonlord Dromoka", COMMANDER, 0.25415),
    ],
)
def test_a_cast_lock_on_your_turn_reads_the_opposing_casts_it_forbids(
    name, board, hand
):
    got = pi.protected(test_card(name), board)
    assert _between(got.locks, hand)


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        ("Teferi, Time Raveler", LIMITED, 0.15154),
        ("Teferi, Time Raveler", BRAWL, 0.08580),
        ("Teferi, Mage of Zhalfir", LIMITED, 0.09066),  # from the code
    ],
)
def test_a_sorcery_speed_lock_reads_your_turn_as_a_floor(name, board, hand):
    card = test_card(name)
    assert _between(pi.protected(card, board).locks, hand)
    assert pi.LOCK_FLOOR in pi.lock_words(_lock(name), board)


def test_a_cast_lock_is_never_added_to_the_points_or_the_answers_stopped():
    card = test_card("Kutzil, Malamet Exemplar")
    got = pi.protected(card, LIMITED)
    assert got.locks > 0
    assert got.yours == 0
    assert got.stops == 0


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # every player's casts during combat; every player's off their own turn
        ("Basandra, Battle Seraph", pi.LOCK_EVERYONE),
        ("City of Solitude", pi.LOCK_EVERYONE),
        # the opponents' casts during combat: a window the rates do not split
        ("Megatron, Tyrant // Megatron, Destructive Force", pi.LOCK_WINDOW),
    ],
)
def test_a_cast_lock_the_quick_pass_does_not_read_reads_0_with_its_word(name, word):
    card = test_card(name)
    link = _lock(name)
    part = pi.link_protected(link, card, LIMITED)
    assert (part.value, part.word) == (0.0, word)
    assert pi.protected(card, LIMITED).locks == 0


def test_a_lock_on_your_own_casts_another_face_or_a_condition_is_not_read():
    # the facts of a played card the snapshot lacks (Fires of Invention: who
    # Controller; Conqueror's Flail: attached; She-Hulk's back face), set on a real link
    link = _lock("Kutzil, Malamet Exemplar")
    assert pi.cast_lock_word(link) == ""
    assert pi.cast_lock_word(replace(link, locks="Controller")) == pi.LOCK_OWN
    assert pi.cast_lock_word(replace(link, conditional=True)) == pi.LOCK_CONDITIONAL
    assert pi.cast_lock_word(replace(link, back_face=True)) == pi.BACK_FACE


def test_the_coverage_row_and_the_readout_read_the_lock_as_quick_pass():
    card = test_card("Kutzil, Malamet Exemplar")
    (fam,) = [f for f in fm.FAMILIES if f.name == "protection"]
    rows = [row for link, row in fm.link_rows(fam, card) if link.verb == pr.CAST_LOCK]
    assert [(r["state"], r["input"]) for r in rows] == [("sized", fm.QUICK)]
    (fig,) = [
        f
        for f in fam.read(card, LIMITED, None)
        if f.part == "opposing casts a cast lock forbids"
    ]
    assert (fig.unit, fig.status) == (fm.ANSWERS_STOPPED, fm.QUICK)
    assert _between(fig.value, 0.13513)


# invariant: an UNSIZED cast lock (every player's: its sides unread) goes through the
# family's readout with a 0 figure, no status and the events part's own word alone
def test_an_unsized_lock_reads_no_figure_through_the_readout():
    card = test_card("Basandra, Battle Seraph")
    (fam,) = [f for f in fm.FAMILIES if f.name == "protection"]
    rows = [row for link, row in fm.link_rows(fam, card) if link.verb == pr.CAST_LOCK]
    assert [(r["state"], r["input"]) for r in rows] == [("unsized", "")]
    (fig,) = [
        f
        for f in fam.read(card, LIMITED, None)
        if f.part == "opposing casts a cast lock forbids"
    ]
    assert (fig.value, fig.status, fig.words) == (0, None, (pi.LOCK_INFO,))
