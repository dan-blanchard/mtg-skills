"""Record fixes, part one (ADR-0070's amendment "record fixes, part one: a delayed
trigger's wait, a gift's delivery, hideaway's key"): what each fix puts in the terms
record, and each mover's number through the public entry on the real boards, inside a
two-sided range narrower than its move, around a value worked by hand from the card's
text and the boards' inputs (a comment that quotes the number's own intermediate says
so).

Fix 1: an "if [a player] does" on the clause that creates a delayed triggered ability
reaches the ability's body (CR 603.7a: "Delayed triggered abilities are created during
the resolution of spells or abilities"; ``reads.gating_wrappers(..., delayed=True)``,
``terms.After.delayed``). DRAW L45b and L20 went; the waits the rulings do not settle
stay behind DRAW and DEATH L64.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

#: Narrower than every move below (the smallest, Swallowed by Leviathan's on
#: Commander, 0.285 to 0.407).
WITHIN = 0.005


def test_fix_1_the_delayed_draw_waits_on_the_casting_players_payment():
    """ "Whenever a player casts a spell, they may pay {1}. If the player does, they
    draw a card at the beginning of the next end step." (Horn of Plenty). The draw,
    in the delayed trigger's body, waits on the payment: each player's own option
    (the casting player's), aligned with the draw, which is that player's."""
    (tree,) = trees_for(test_card("Horn of Plenty"))
    body = ("execute", "sub_ability", "effect", "effect", "effect")
    rec = tm.terms(tree)[tm.TermsKey(tree.name, "trigger", 0, body)]
    assert rec.after == tm.After(
        on=tm.TermsKey(tree.name, "trigger", 0, ("execute", "effect")),
        relation="did",
        waits_on="free_option",
        what=(),
        supply=(),
        decider="each_player",
        aligned=True,
        delayed=True,
    )
    (draw,) = card_draw_links(test_card("Horn of Plenty"))
    # counted on the controller's share (the draw is theirs when they cast): their
    # own condition, no option and no other player's decision
    assert (draw.whose, draw.conditional, draw.own_condition) == ("each", True, True)
    assert (draw.optional, draw.opponent_decides) == (False, False)


@pytest.mark.parametrize(
    ("name", "before", "hand"),
    [
        # "Target player draws three cards. Then that player discards two cards
        # unless they discard a land card.": three drawn, two taken, the two taken
        # filtered at the stated quarter, times the delivered share 0.95 and the
        # share of seen copies cast, 0.8568 (the number's own uses):
        # (3 - 2 + 2 x 0.25) x 0.95 x 0.8568 = 1.2209
        ("Compulsive Research", 0.8547, 1.2209),
        # "Choose target spell. Surveil 2, then counter the chosen spell unless its
        # controller pays {1} for each card in your graveyard.": two filtered at a
        # quarter, 2 x 0.25 x 0.95 x 0.8568 = 0.4070
        ("Swallowed by Leviathan", 0.2849, 0.4070),
        # "When Wesley Crusher enters, choose two — (...) • Target player draws two
        # cards, then discards two cards.": two drawn, two taken and filtered at a
        # quarter, (2 - 2 + 2 x 0.25) x 0.95 x 0.8831 (the number's own uses of the
        # mode) = 0.4195
        ("Wesley Crusher, Starfleet Cadet", 0.2936, 0.4195),
    ],
)
def test_fix_1_another_players_payment_in_another_sentence_decides_nothing(
    name, before, hand
):
    """L20 read every instruction of a unit holding another player's payment as
    that player's decision; the "unless" gates its own sentence alone (the owner's
    ruling "a condition gates what its sentence says it gates"), so these read no
    condition value now (``before`` was the hand value times 0.70)."""
    got = cards_gained(test_card(name), BOARDS["commander"])
    assert hand - WITHIN < got < hand + WITHIN
    assert abs(before - hand * 0.70) < WITHIN
