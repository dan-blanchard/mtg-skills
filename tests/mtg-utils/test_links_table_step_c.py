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
