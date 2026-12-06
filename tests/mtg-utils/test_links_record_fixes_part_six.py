"""Record fixes, part six (ADR-0070's amendment "record fixes, part six: a misread exile,
a ruled cost, and six more one-card gaps"): what each fix puts in the terms record or a
shared read, read on a real card of the row it lets go or narrows, and each mover's
number through the public entry on the real boards, inside a two-sided range around a
value worked by hand from the card's text and the boards' inputs (where a piece is the
number's own, the comment says so).

Fix 1: an "it" after a pick of a card out of a revealed hand names the card picked
(``boosts.PICKED_CARD``, the shared anaphora walk), never the object an earlier
instruction named: "you may remove a menace counter from it. When you do, that player
reveals their hand and you choose a nonland card from it. Exile that card." (Biting-Palm
Ninja) exiles a card from a hand, so the card has no leave link.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS, impact
from mtg_utils._card_ir.crosswalk.boosts import PICKED_CARD, named_object
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

# ── fix 1: the card picked out of a revealed hand ──────────────────────────────


def test_an_it_after_a_hand_pick_names_the_card_picked():
    (tree,) = trees_for(test_card("Biting-Palm Ninja"))
    (unit,) = [u for u in tree.units if u.origin == "trigger"]
    (exile,) = [c.node for c in unit.effects if tag_of(c.node) == "ChangeZone"]
    assert named_object(unit, exile) is PICKED_CARD


def test_a_card_exiled_from_a_hand_is_no_leave_link():
    assert card_leave_links(test_card("Biting-Palm Ninja")) == ()


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
def test_biting_palm_ninja_takes_no_creature_of_yours(board):
    # main 0.640 / 0.813 / 0.772 of your creatures: the Ninja exiling itself
    assert impact(test_card("Biting-Palm Ninja"), BOARDS[board], "yours")[
        0
    ] == pytest.approx(0.0, abs=1e-9)
