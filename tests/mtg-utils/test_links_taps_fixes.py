"""The tap links' fix round (review of the tap events): each reading on the real
card that showed the fault (``links/taps.py``, ``links/tap_impact.py``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import tap_impact as ta
from mtg_utils._analysis.links import taps as tp
from mtg_utils.testkit import test_card

# (the kinds' reading; a card's own count is ``test_links_own_door.py``'s)
BOARDS = (im.LIMITED, im.BOARDS["brawl"], im.BOARDS["commander"])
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
        ("Hapatra, the Desert Frost", (0.7953, 0.5785, 0.6269)),  # from the code
    ],
)
# invariant: the kinds' reading, which no card's own count moves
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


# invariant: the kinds' reading, which no card's own count moves
def test_x_targets_are_the_x_that_is_paid_with_their_word():
    """Lost in the Maze taps X target creatures, X the mana its turn's lands leave (3 or
    4 on the turns it comes) and no more than are there: about two for each of its .67,
    .51 and .59 casts, where one was read."""
    (link,) = [lk for lk in _links("Lost in the Maze") if lk.verb == tp.TAP]
    assert (link.x_targets, link.count, link.any_number) == (True, 1, False)
    assert not any(lk.x_targets for lk in _links("Hapatra, the Desert Frost"))
    for board, casts in zip(BOARDS, (0.6699, 0.5121, 0.5927), strict=True):
        got = _parts("Lost in the Maze", board)
        assert 1.6 * casts < got.tapped < 4 * casts
        assert got.kept == pytest.approx(got.tapped)  # each stunned once
        assert ta.X_TARGETS in got.words
        assert got.tapped_status == "stated"


# invariant: the kinds' reading, which no card's own count moves
def test_a_condition_the_tap_waits_on_is_read_from_the_terms_record():
    """Aetherstorm Roc: "you may pay {E}{E}. If you do, ... tap up to one target
    creature defending player controls": the tap is conditional (``terms.conditional``,
    an "if you do" after a payment), so its use is held to one (the count-once
    ceiling takes the reading with fewer uses), at the board's condition value, and
    the limited figure is STATED, not measured. Hand values:
    ``fix-round/hand_fix.py`` (Commander reads ONE opponent's board: the defending
    player's)."""
    (link,) = _links("Aetherstorm Roc")
    assert link.conditional
    for board, want in zip(
        BOARDS, (0.2802, 0.1828, 0.2356), strict=True
    ):  # from the code
        got = _parts("Aetherstorm Roc", board)
        assert got.tapped == pytest.approx(want, abs=TOL)
        assert got.tapped_status == "stated"
        assert f"{ta.COUNTED_ONCE}: a condition" in got.words


DEFENDING = (
    "Aetherstorm Roc",
    "Captain America's Shield",
    "Elite Scaleguard",
    "Karazikar, the Eye Tyrant",
    "Strategic Intervention",
    "The Wasp, Winsome Avenger",
    "Thunder Lasso",
)


@pytest.mark.parametrize("name", DEFENDING)
# invariant: the kinds' reading, which no card's own count moves
def test_a_defending_players_creature_is_one_players_board(name):
    """ "Defending player" refers to ONE specific defending player (CR 802.2a), the
    controller phase types ``DefendingPlayer``: the link says so and Commander reads
    one opponent's board, not three."""
    (link,) = [lk for lk in _links(name) if lk.verb == tp.TAP]
    assert (link.side, link.one_player) == ("theirs", True)
    wide = tp.TapLink(**{**vars(link), "one_player": False})
    board = BOARDS[2]
    one = ta.link_tapped(test_card(name), link, board).tapped
    every = ta.link_tapped(test_card(name), wide, board).tapped
    assert 0.0 < one < every


# invariant: the kinds' reading, which no card's own count moves
def test_a_defending_player_is_one_board_by_hand_on_commander():
    """Aetherstorm Roc on Commander: ``fix-round/hand_fix.py`` 0.2356, the reading
    over every opponent's board (0.2968) no longer."""
    got = _parts("Aetherstorm Roc", BOARDS[2])
    assert got.tapped == pytest.approx(0.2356, abs=TOL)


# invariant: the kinds' reading, which no card's own count moves
def test_a_stun_counter_on_a_target_that_is_already_tapped_reads_the_tapped_share():
    """Cryogen Relic puts a stun counter on "up to one target TAPPED creature" (CR
    122.1d: one kept-down step IF a tapped target exists): the link carries the
    side, the type and the narrowing, and each use finds a tapped creature as any
    timed "target tapped creature" does (batch B3: each tapped 0.42)."""
    (link,) = [lk for lk in _links("Cryogen Relic") if lk.verb == tp.KEEPS_DOWN]
    assert (link.kept_by, link.kept, link.side, link.types, link.narrowed) == (
        tp.STUN,
        1,
        "either",
        ("Creature",),
        ("Tapped",),
    )
    for board in BOARDS:
        got = _parts("Cryogen Relic", board)
        found = board.timed_takes((("theirs", board.opponents),), 0.42, 1)
        assert (got.tapped, got.entered) == (0.0, 0.0)
        assert 0 < got.kept < found
        assert ta.TARGET_TAPPED not in {word for word, _verb in got.left}
        assert ta.UNTAPPED_UNREAD not in {word for word, _verb in got.left}


def test_the_arms_and_the_creature_read_are_the_shared_ones():
    """No clone of ``reads.or_arms`` or ``reads.filter_can_name_creature`` in the
    taps module, and an arm that names no creature (Nature's Will's lands) is not
    read as a creature's."""
    from mtg_utils._card_ir.crosswalk import reads

    assert tp.or_arms is reads.or_arms
    assert tp.filter_can_name_creature is reads.filter_can_name_creature
    assert not hasattr(tp, "_arms")
    assert not [lk for lk in _links("Nature's Will") if lk.creature]


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # (tapped, kept) per board: ``fix-round/hand_fix.py``
        (
            "Frozen in Ice",
            ((0.8056, 2.1186), (0.6724, 1.7820), (0.7176, 2.4206)),  # from the code
        ),
        ("Blossombind", ((0.8300, 2.3344), (0.7828, 2.2729), (0.8171, 2.9223))),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_an_aura_that_makes_its_creature_unable_to_untap_is_a_lock(name, hand):
    """The tree types "can't become untapped" as a replacement of the enchanted
    creature's untap with nothing instead: a lock link as Capture Sphere's static,
    its kept-down steps the Aura's turns out after its cast."""
    (lock,) = [lk for lk in _links(name) if lk.verb == tp.KEEPS_DOWN]
    assert (lock.kept_by, lock.who, lock.rule) == (tp.ATTACHED, "bearer", "502.3")
    for board, (tapped, kept) in zip(BOARDS, hand, strict=True):
        got = _parts(name, board)
        assert got.tapped == pytest.approx(tapped, abs=TOL)
        assert got.kept == pytest.approx(kept, abs=TOL)
        assert ta.UNTAPPED_UNREAD not in {word for word, _verb in got.left}


def test_only_an_untap_replacement_with_nothing_instead_is_a_lock():
    """Blossombind's second replacement (no counters) is no tap link."""
    assert len([lk for lk in _links("Blossombind") if lk.verb == tp.KEEPS_DOWN]) == 1


# invariant: the kinds' reading, which no card's own count moves
def test_a_narrowed_entry_is_priced_by_the_boards_share_of_what_it_names():
    """Phyrexian Censor ("Non-Phyrexian creatures enter tapped"): every opponent's
    creature arrivals x the share the narrowing names (``Board.names``: one minus the
    board's one-creature-type share) x the card's turns out. The reviewer's mutation
    that read the share as 1 survived a test of ``> 0``: the hand values
    (``fix-round/hand_fix.py``) pin it. Statuses: STATED (a narrowing) on every
    board."""
    for board, want in zip(
        BOARDS, (1.2134, 1.4276, 6.4864), strict=True
    ):  # from the code
        got = _parts("Phyrexian Censor", board)
        assert got.entered == pytest.approx(want, abs=TOL)
        assert got.entered_status == "stated"
        assert (got.tapped, got.kept) == (0.0, 0.0)


# invariant: the kinds' reading, which no card's own count moves
def test_a_lock_under_a_condition_is_unsized_with_its_word():
    """Winter's Rest ("As long as you control another snow permanent, enchanted
    creature doesn't untap during its controller's untap step"): the lock holds only
    under a condition no input reads, so KEPT DOWN is 0 with its word, never the
    Aura's full stay (the verification's fault: the same figure as an unconditional
    lock, with no word); its enters tap is still counted."""
    (lock,) = [lk for lk in _links("Winter's Rest") if lk.verb == tp.KEEPS_DOWN]
    assert "a condition" in lock.unpriced
    for board in BOARDS:
        got = _parts("Winter's Rest", board)
        assert got.kept == 0.0
        assert got.tapped > 0
        assert ta.CONDITIONAL_LOCK in {word for word, _verb in got.left}
