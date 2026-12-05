"""Costs, part two (ADR-0070's amendment "costs, part two: a cost paid as an ability
resolves is priced as an activation cost is"): what each item puts on the links, and
each mover's number through the public entry on the real boards, inside a two-sided
range narrower than its move, around a value worked by hand from the card's text and
the boards' inputs.

Item 2: the creature given up as an activated or loyalty ability RESOLVES is on its
links beside the activation cost's (CR 118.12: "The action [do something] is a cost,
paid when the spell or ability resolves."), as it already was on a trigger's, a
spell's and a mana link (part one's review, finding 1). Every such ability of today's
bulk is used once a game (a minus loyalty ability, CR 606.3; an ability that
sacrifices its card), and a one-shot's uses are not capped by the creatures you have,
so no number moves: Grist, the Hunger Tide's kill still reads 0.7372 / 0.7642 / 0.7952
(``test_links_costs_part_one.py``).
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "verb"),
    [
        # "[-2]: You may sacrifice a creature. When you do, destroy target creature
        # or planeswalker."
        ("Grist, the Hunger Tide", "Destroy"),
        # "[-2]: Sacrifice a creature. When you do, Minsc & Boo deals X damage to any
        # target, where X is that creature's power."
        ("Minsc & Boo, Timeless Heroes", "DealDamage"),
    ],
)
def test_item_2_a_loyalty_abilitys_removal_carries_the_resolving_creature(name, verb):
    gated = [
        k
        for k in card_leave_links(test_card(name))
        if k.verb == verb and k.loyalty == -2
    ]
    assert gated
    assert all(k.sacrifices == 1 and k.delivery == "activated" for k in gated)


@pytest.mark.parametrize(
    ("name", "verb", "cost_creatures"),
    [
        # "[-1]: Sacrifice a creature. If you do, search your library for a creature
        # card ..."
        ("Garruk Relentless // Garruk, the Veil-Cursed", "SearchLibrary", 0),
        # "{2}, {T}, Sacrifice this artifact: You may sacrifice a creature. If you
        # do, return that card to the battlefield ... and you become the monarch."
        # (the cost's own sacrifice is the card itself, no creature of yours: the one
        # creature is the resolving one)
        ("Heart-Shaped Herb", "BecomeMonarch", 0),
    ],
)
def test_item_2_an_activated_abilitys_card_draw_carries_the_resolving_creature(
    name, verb, cost_creatures
):
    gated = [k for k in card_draw_links(test_card(name)) if k.verb == verb]
    assert gated
    assert all(k.sacrifices == cost_creatures + 1 for k in gated)
