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

Fix 2, built by G98 as revised: a carried wait on a give-up the board does not measure
reads the record's condition by the owner's COST ruling, unless it is of a kind G72 names
(a card of a named kind from your graveyard): "you may put it on the bottom of its
owner's library. If you do, reveal cards (...) You may cast that card" (Neera, Wild
Mage) reads the one condition value; Ardent Dustspeaker stays one use in full (G97).
DRAW L65 and L2e narrowed to it.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import legacy
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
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


# ── fix 2: a give-up no input measures reads the condition value ──────────────


def test_neeras_spell_put_on_the_bottom_is_a_condition():
    (cast,) = card_draw_links(test_card("Neera, Wild Mage"))
    assert (cast.conditional, cast.unpriced) == (True, ("a condition",))
    # Ardent Dustspeaker's graveyard card, a kind G72 names: held as before
    (play,) = card_draw_links(test_card("Ardent Dustspeaker"))
    assert (play.conditional, play.unpriced) == (False, (legacy.R6,))


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # "Whenever you cast a spell, you may put it on the bottom of its
        # owner's library. If you do, reveal cards (...) You may cast that card
        # without paying its mana cost. (...) This ability triggers only once
        # each turn.": once (the count-once ceiling: the reading with fewer
        # uses), 0.8264 uses on Commander (the number's own) x 0.95 x 0.70 x
        # 0.75 cards a use (the number's own); main 0.5888
        ("Neera, Wild Mage", "commander", 0.8264 * 0.95 * 0.70 * 0.75),
        ("Neera, Wild Mage", "brawl", 0.7358 * 0.95 * 0.70 * 0.75),
        ("Neera, Wild Mage", "limited", 0.5937 * 0.95 * 0.70 * 0.75),
        # G97: one use in full, main's
        ("Ardent Dustspeaker", "commander", 0.5529),
    ],
)
def test_fix_2_numbers(name, board, hand):
    assert cards_gained(test_card(name), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )
