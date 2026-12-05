"""Record fixes, part two (ADR-0070's amendment "record fixes, part two: eight one-card
gaps in the record"): what each fix puts in the terms record, read on a real card of
the row it lets go, and each mover's number through the public entry on the real
boards, inside a two-sided range around a value worked by hand from the card's text
and the boards' inputs.

Fix 1: the choice of a Ring-bearer is made as the Ring tempts (CR 701.54a: "Each time
the Ring tempts you, choose a creature you control."), not as the permanent entered: an
intervening "if" on it is a condition (CR 603.4), and "Whenever you choose a creature as
your Ring-bearer" is its trigger's event. DRAW L12b went.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    "name", ["Galadriel of Lothlórien", "Gandalf, Friend of the Shire"]
)
def test_fix_1_a_ring_bearer_chosen_is_a_condition_not_a_mode(name):
    """ "Whenever the Ring tempts you, if you chose a creature other than Galadriel
    as your Ring-bearer, scry 3." (Galadriel of Lothlórien; Gandalf, Friend of the
    Shire's "..., draw a card."). The intervening "if" is a condition of the game's
    on the choice the tempting made, not a mode chosen as the permanent entered; the
    instruction holds it."""
    tree = next(t for t in trees_for(test_card(name)) if t.name == name)
    rec = tm.terms(tree)[tm.TermsKey(tree.name, "trigger", 0, ("execute", "effect"))]
    assert rec.conditions == (
        tm.Condition(
            "target_or_event", "ChoseOtherRingBearer", "game", "intervening", "open"
        ),
    )
    assert not any(c.kind == "mode_as_entered" for c in rec.choice)


def test_fix_1_choosing_a_ring_bearer_is_the_trigger_s_event():
    """ "Whenever you choose a creature as your Ring-bearer, you may pay 2 life. If
    you do, draw a card." (Call of the Ring). The choice is the event the trigger
    watches, no intervening "if": the record holds no condition for it, and the
    event's qualifier keeps the condition value by DRAW L48 (the owner's ruling
    G48), as it did by L12b."""
    tree = trees_for(test_card("Call of the Ring"))[0]
    rec = tm.terms(tree)[tm.TermsKey(tree.name, "trigger", 1, ())]
    assert rec.conditions == ()
    assert not rec.choice
    (draw,) = card_draw_links(test_card("Call of the Ring"))
    assert (draw.conditional, draw.own_condition) == (True, False)
    assert "L12b" not in {dep.flag for dep in legacy.DRAW}
