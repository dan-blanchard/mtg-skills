"""The table step, phase C (ADR-0070's amendment "the table step, phase C, part
one"): the rows the owner ruled on, deleted one decision at a time, each moving
per-card numbers. For each mover, its number through the public entry
(``mana_made``, ``impact``, ``cards_gained``) on the three real boards, inside
a two-sided range narrower than its move, around a value worked by hand in the
comment from the card's oracle text and the board's inputs (the per-turn
inputs printed by ``~/mtg/tuner-work/cause-graph/impact/table-c1/probe.py``,
its outputs beside it). Each deleted row's own test, the record's answer on a
real card of the row, is in ``test_links_legacy.py``
(``test_a_deleted_rows_card_reads_the_record``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils.testkit import test_card

#: The half-width of the range around a hand value: well inside every move
#: below (the smallest, Aurora Shifter's, is 0.067 on Commander).
WITHIN = 0.002


# ── C1: a condition gates what its sentence says (MANA L7g) ────────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Recross the Paths ({2}{G} sorcery): "Reveal cards from the top of your
        # library until you reveal a land card. Put that card onto the
        # battlefield and the rest on the bottom of your library in any order.
        # Clash with an opponent. If you win, return Recross the Paths to its
        # owner's hand." One land put onto the battlefield untapped, once, on
        # the turn the sorcery is cast: the sum over turns t of the share of
        # seen copies cast on t times the land's mana from t on (one a turn
        # for each later turn it stays, ``Board.survives_land``). The clash's
        # "if you win" opens the last sentence and gates the return alone (CR
        # 608.2c: "The controller of the spell or ability follows its
        # instructions in the order written"), so the land is no longer read
        # at the condition value: it was 0.70 of each figure (2.347, 2.726,
        # 3.295).
        # Limited: 0.0914 x 6.884 + 0.0907 x 5.920 + 0.1139 x 5.017
        #   + 0.1185 x 4.248 + 0.1046 x 3.669 + 0.0813 x 3.271 + 0.0577 x 3.007
        #   + 0.0386 x 2.832 + 0.0248 x 2.721 + ... (turns 1, 2 and 12 to 20)
        #   = 3.352
        (LIMITED, 3.352),
        # Brawl: 0.0105 x 8.075 + 0.1005 x 7.083 + 0.0985 x 6.120
        #   + 0.1212 x 5.258 + 0.1211 x 4.595 + 0.0977 x 4.313 + ... = 3.895
        (BRAWL, 3.895),
        # Commander: 0.0175 x 9.437 + 0.0933 x 8.454 + 0.0909 x 7.462
        #   + 0.1143 x 6.469 + 0.1200 x 5.593 + 0.1091 x 4.867 + 0.0900 x 4.284
        #   + 0.0677 x 3.911 + 0.0531 x 3.480 + ... = 4.707
        (COMMANDER, 4.707),
    ],
    ids=["limited", "brawl", "commander"],
)
def test_c1_the_clash_gates_only_the_return(board, hand):
    assert mana_made(test_card("Recross the Paths"), board) == pytest.approx(
        hand, abs=WITHIN
    )


# ── C4: a free decline is no condition (MANA L7d) ──────────────────────────────


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Vaan, Street Thief: "Whenever one or more Scouts, Pirates, and/or
        # Rogues you control deal combat damage to a player, exile the top card
        # of that player's library. You may cast it. If you don't, create a
        # Treasure token." The "if you don't" follows the controller's own free
        # option, so the Treasure is no condition's (it was 0.70 of each figure:
        # 0.586, 0.613, 0.631). The trigger's event has no measured rate, so it
        # counts once, in the share of games that reach each turn after the
        # 3-drop arrives; a Treasure is one mana once.
        # Limited: 0.0012 + 0.2557 + 0.1160 + 0.1052 + 0.0946 + 0.0793 + 0.0609
        #   + 0.0436 + 0.0297 + 0.0193 + ... = 0.837 uses, x 1 mana = 0.837
        ("Vaan, Street Thief", LIMITED, 0.837),
        # Brawl: 0.0519 + 0.2454 + 0.1373 + 0.1081 + 0.0866 + 0.0644 + ... = 0.876
        ("Vaan, Street Thief", BRAWL, 0.876),
        # Commander: 0.0866 + 0.2082 + 0.1212 + 0.0988 + 0.0835 + 0.0704 + ...
        #   = 0.901
        ("Vaan, Street Thief", COMMANDER, 0.901),
        # Kellan, the Kid: "Whenever you cast a spell from anywhere other than
        # your hand, you may cast a permanent spell with equal or lesser mana
        # value from your hand without paying its mana cost. If you don't, you
        # may put a land card from your hand onto the battlefield." The land
        # put from the hand after the controller's own declined cast is no
        # condition's (it was 0.70 of each figure: 0.466, 0.530, 0.536): a land
        # played early, worth the share of that turn a spare land is in hand
        # times its mana over the turns the number counts (``_early_land``),
        # once, by turn.
        # Limited: 0.0012 x 1.799 + 0.2557 x 1.419 + 0.1160 x 1.006
        #   + 0.1052 x 0.671 + 0.0946 x 0.441 + 0.0793 x 0.310 + ... = 0.666
        ("Kellan, the Kid", LIMITED, 0.666),
        # Brawl: 0.0519 x 1.800 + 0.2454 x 1.419 + 0.1373 x 1.002
        #   + 0.1081 x 0.665 + 0.0866 x 0.429 + ... = 0.757
        ("Kellan, the Kid", BRAWL, 0.757),
        # Commander: 0.0866 x 1.799 + 0.2082 x 1.423 + 0.1212 x 1.015
        #   + 0.0988 x 0.682 + 0.0835 x 0.455 + 0.0704 x 0.325 + ... = 0.766
        ("Kellan, the Kid", COMMANDER, 0.766),
    ],
    ids=lambda v: getattr(v, "name", None) or str(v),
)
def test_c4_after_a_free_decline_no_condition(name, board, hand):
    assert mana_made(test_card(name), board) == pytest.approx(hand, abs=WITHIN)
