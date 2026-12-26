"""Link code reads the tree, never a clause's text (ADR-0070's amendment of that name).

What the links read of a clause phase left unparsed is read ONCE by the recovery stage,
when the tree is built, and kept on the node (``ConceptNode.opens_on_event``,
``stated_damage``, ``discard_count``, ``unless_discard``, ``bare_reading``) or, for a
cost phase could not parse, beside it (``crosswalk.core.UNPARSED_COST_ATTR``). Each test
pins one card's mark and the link fact that reads it; each fails with the mark removed.
"""

from __future__ import annotations

from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._card_ir import recovery
from mtg_utils._card_ir.crosswalk import iter_nested_granted_effect_concepts
from mtg_utils._card_ir.crosswalk.core import (
    iter_cost_leaves,
    tag_of,
    unparsed_cost_reading,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _recovered(name: str, token: str):
    """Every node of ``name``'s trees the recovery stage read as ``token``, with
    the unit it sits in (``None`` for a granted body's)."""
    out = []
    for tree in trees_for(test_card(name)):
        for unit in tree.units:
            out.extend((unit, c) for c in unit.effects if c.recovered_by == token)
            out.extend(
                (None, c)
                for c in iter_nested_granted_effect_concepts(unit.node)
                if c.recovered_by == token
            )
    return out


def _unimplemented(links):
    return [link for link in links if link.verb == "Unimplemented"]


def test_a_stated_amount_is_the_nodes():
    # "This emblem deals 1 damage to any target": the amount the recovery read
    (node,) = [c for _u, c in _recovered("Karn, Living Legacy", "damage")]
    assert node.stated_damage == 1
    links = _unimplemented(card_leave_links(test_card("Karn, Living Legacy")))
    assert links
    assert {link.amount for link in links} == {1}


def test_a_clause_opening_on_its_own_event_is_marked_and_held():
    # "Whenever you reveal a nonland card this way, Keranos deals 3 damage to
    # any target": the recovered clause opens on an event of its own, so the
    # wider walk holds it (no link)
    nodes = [c for _u, c in _recovered("Keranos, God of Storms", "damage")]
    assert nodes
    assert all(c.opens_on_event for c in nodes)
    assert all(c.stated_damage == 3 for c in nodes)
    assert not _unimplemented(card_leave_links(test_card("Keranos, God of Storms")))


def test_a_fights_bare_reading_is_the_nodes():
    # "that creature fights up to one target creature you don't control": a
    # target of another player's (either side's fight, CR 701.14a), targeted
    nodes = [c for _u, c in _recovered("Tolsimir, Friend to Wolves", "fight")]
    assert nodes
    assert all({"Theirs", "Targeted"} <= set(c.bare_reading) for c in nodes)
    links = _unimplemented(card_leave_links(test_card("Tolsimir, Friend to Wolves")))
    assert links
    assert {(link.route, link.whose, link.targeted) for link in links} == {
        ("fight", "either", True)
    }


def test_an_unparsed_cost_is_read_off_the_tree():
    # "Remove a +1/+1 counter or a charge counter from a permanent you
    # control": counters of another permanent of yours
    (tree,) = trees_for(test_card("Ion Storm"))
    reads = [
        unparsed_cost_reading(leaf)
        for unit in tree.units
        for c in unit.costs
        for leaf in iter_cost_leaves(c.node)
        if tag_of(leaf) == "Unimplemented"
    ]
    assert reads == [("other_counters", "RemoveCounter")]
    (pay,) = [p for p in tm.terms(tree).payments.values() if p.what != "mana"]
    assert (pay.what, pay.leaf) == ("other_counters", "RemoveCounter")


def test_a_parked_discards_count_is_the_nodes():
    # "Draw three cards, then discard one of them"
    ((unit, node),) = _recovered("Soldevi Sage", "discard")
    assert node.discard_count == 1
    assert recovery.parked_discard(unit, node.node) == 1


# invariant: the recovery's read as it was, shown on a card phase still parks
def test_a_parked_discards_unless_is_the_nodes():
    # "Then discard a card unless you waterbend {2}": the controller's own option,
    # declined (the coordinator's G110 as revised)
    ((unit, node),) = _recovered("Waterbending Lesson", "discard")
    assert node.unless_discard is not None
    assert recovery.escaped_discard(unit, node.node) == (1, "declined")


def test_the_build_never_takes_the_empty_table_return():
    # ``apply_unimplemented_recovery`` returns before ``mark_unparsed_costs``
    # only for an empty table; the tree build passes none, so reads ALLOWLIST
    assert recovery.ALLOWLIST
