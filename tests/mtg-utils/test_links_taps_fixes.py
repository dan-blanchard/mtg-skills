"""The tap links' fix round (review of the tap events): each reading on the real
card that showed the fault (``links/taps.py``, ``links/tap_impact.py``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import tap_impact as ta
from mtg_utils._analysis.links import taps as tp
from mtg_utils.testkit import test_card


BOARDS = (im.BOARDS["limited"], im.BOARDS["brawl"], im.BOARDS["commander"])
#: the hand values' tolerance (the fix round's ``hand_fix.py``: four decimals)
TOL = 0.0005


def _parts(name: str, board: im.Board) -> ta.Tapped:
    return ta.permanents_tapped(test_card(name), board)


def _links(name: str) -> tuple[tp.TapLink, ...]:
    return tp.card_tap_links(test_card(name))


@pytest.mark.parametrize(
    "name",
    [
        "Aetherstorm Roc",
        "Blossombind",
        "Brine Elemental",
        "Captain America's Shield",
        "Capture Sphere",
        "Cryogen Relic",
        "Elite Scaleguard",
        "Empty City Ruse",
        "Frozen in Ice",
        "Hapatra, the Desert Frost",
        "Hidden Strings",
        "Karazikar, the Eye Tyrant",
        "Lost in the Maze",
        "Phyrexian Censor",
        "Strategic Intervention",
        "Teferi, Who Slows the Sunset",
        "The Wasp, Winsome Avenger",
        "Thunder Lasso",
        "Turnabout",
    ],
)
def test_the_fix_round_cards_read_as_real_cards(name):
    assert test_card(name)["name"] == name


def test_a_skipped_combat_phase_keeps_nothing_down():
    """Empty City Ruse skips combat phases, not the untap step: no kept-down link."""
    assert not [lk for lk in _links("Empty City Ruse") if lk.verb == tp.KEEPS_DOWN]


def test_a_skipped_untap_step_keeps_down():
    (link,) = _links("Brine Elemental")
    assert (link.verb, link.kept_by, link.kept) == (tp.KEEPS_DOWN, tp.SKIP, 1)


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # tapped = kept (one stun counter): ``fix-round/hand_fix.py``
        ("Hapatra, the Desert Frost", (0.7885, 0.5785, 0.6269)),
        ("Lost in the Maze", (0.6687, 0.5121, 0.5927)),
    ],
)
def test_a_stun_counter_on_each_of_the_tapped_set_keeps_it_down(name, hand):
    """Hapatra and Lost in the Maze put the stun counter with ``PutCounterAll`` on
    the tapped set: one kept-down step (CR 122.1d) of each tap, as a single-target
    stun's."""
    (link,) = [lk for lk in _links(name) if lk.verb == tp.TAP]
    assert (link.kept, link.kept_by) == (1, tp.STUN)
    for board, want in zip(BOARDS, hand, strict=True):
        got = _parts(name, board)
        assert got.tapped == pytest.approx(want, abs=TOL)
        assert got.kept == pytest.approx(want, abs=TOL)
        assert got.kept_status == "stated"


def test_x_targets_read_as_one_with_their_word():
    """Lost in the Maze taps X target creatures: one target (a floor), the word on
    every board, the tapped part stated (``fix-round/hand_fix.py``: 0.6687 of one)."""
    (link,) = [lk for lk in _links("Lost in the Maze") if lk.verb == tp.TAP]
    assert (link.x_targets, link.count, link.any_number) == (True, 1, False)
    assert not any(lk.x_targets for lk in _links("Hapatra, the Desert Frost"))
    for board, want in zip(BOARDS, (0.6687, 0.5121, 0.5927), strict=True):
        got = _parts("Lost in the Maze", board)
        assert got.tapped == pytest.approx(want, abs=TOL)
        assert ta.X_TARGETS in got.words
        assert got.tapped_status == "stated"


def test_a_condition_the_tap_waits_on_is_read_from_the_terms_record():
    """Aetherstorm Roc: "you may pay {E}{E}. If you do, ... tap up to one target
    creature defending player controls": the tap is conditional (``terms.conditional``,
    an "if you do" after a payment), so its use is held to one (the count-once
    ceiling takes the reading with fewer uses), at the board's condition value, and
    the limited figure is STATED, not measured. Hand values:
    ``fix-round/hand_fix.py`` (every opponent's board: fix 6 reads one)."""
    (link,) = _links("Aetherstorm Roc")
    assert link.conditional
    for board, want in zip(BOARDS, (0.2776, 0.1828, 0.2968), strict=True):
        got = _parts("Aetherstorm Roc", board)
        assert got.tapped == pytest.approx(want, abs=TOL)
        assert got.tapped_status == "stated"
        assert f"{ta.COUNTED_ONCE}: a condition" in got.words
