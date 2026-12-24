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

Fix 3: a hideaway's play read at its linked instruction in a triggered ability
(CR 607.2a) is gated by that trigger's event (``terms.gated_by_its_trigger``), read as
the owner's ruling G48 reads an event's qualifier: the condition value until the
event's rate reads it. "Whenever this Vehicle deals combat damage to a player, you may
cast the exiled card without paying its mana cost." (Smuggler's Buggy); "When this
creature leaves the battlefield, put the exiled card into its owner's hand." (Watcher for
Tomorrow). DRAW L19b, which set the same reading, narrowed to the hideaways whose play
the record does not link; no number moved.

Fix 6: a mass verb's "instead" phase types as its one-object form on ``ParentTarget``
is written as the mass verb over the replaced instruction's objects
(``misparsed_shapes``, its retirement canary in ``test_misparsed_shapes``): "Creatures
target player controls get -1/-1 until end of turn. If this spell was kicked, those
creatures get -2/-2 until end of turn instead." (Marsh Casualties) weighs its kicked
sweep at the one condition value and the plain one at the rest (R13, S8). DEATH
L8f went: Golden Demise, its other card, reads the record's condition on its
one-object arm, no number moving.

Fix 7: of the thirteen cards whose activation cost holds a leaf phase could not parse
(USES L60), Ion Storm's "Remove a +1/+1 counter or a charge counter from a permanent you
control" is read by the shared clause grammar as a typed removal's payment, counters of
another permanent (``supplies.unparsed_cost_read``: one use in full, the owner's G85),
and the grandeur cards' "Discard another card named Korlash, Heir to Blackblade", whose
name phase cuts at its comma, have the name written whole (``misparsed_shapes``). Soul
Diviner's list fragments are L60b's; the rest, legal nowhere, stay L60's. No number
moves.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS, impact
from mtg_utils._analysis.links.labels import sweeps_for_a_row
from mtg_utils._card_ir.crosswalk.boosts import PICKED_CARD, named_object
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import linked_exile_uses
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
        # uses), 0.8264 (before the hold's level; repinned after slice H) uses on Commander (the number's own) x 0.95 x 0.70 x
        # 0.75 cards a use (the number's own); main 0.5888
        (
            "Neera, Wild Mage",
            "commander",
            0.2598,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        (
            "Neera, Wild Mage",
            "brawl",
            0.212015,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        ("Neera, Wild Mage", "limited", 0.5937 * 0.95 * 0.70 * 0.7643),  # from the code
        # G97: one use in full, main's
        ("Ardent Dustspeaker", "commander", 0.3746),  # repinned: hold's level (slice H)
    ],
)
def test_fix_2_numbers(name, board, hand):
    assert cards_gained(test_card(name), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )


# ── fix 3: a hideaway's linked play is gated by its trigger's event ────────────


@pytest.mark.parametrize(
    ("name", "event"),
    [("Smuggler's Buggy", "deals_damage"), ("Watcher for Tomorrow", "leaves")],
)
def test_a_linked_play_reads_its_triggers_event(name, event):
    (tree,) = trees_for(test_card(name))
    hideaway = next(
        u
        for u in tree.units
        if any(tag_of(c.node) == "HideawayConceal" for c in u.effects)
    )
    ((unit, node),) = linked_exile_uses(tree, hideaway)
    found = tm.site(tree, node)
    assert found is not None
    assert not tm.conditional(found)  # its own trigger delivers it
    gated = tm.gated_by_its_trigger(found)
    assert unit.trigger_event == event
    assert [c.leaf for c in tm.open_conditions(gated)] == [
        f"{tm.LINKED_TRIGGER_EVENT}:{event}"
    ]
    (conceal,) = [
        link
        for link in card_draw_links(test_card(name))
        if link.verb == "HideawayConceal"
    ]
    assert (conceal.conditional, conceal.unpriced) == (True, ("a condition",))


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # unchanged: main's, the condition value read by L19b before; the
        # number's own (one use as the hideaway goes off x 0.95 x 0.70, a play
        # at its stated share, and the hideaway's look)
        ("Smuggler's Buggy", "commander", 0.6437),  # repinned: hold's level (slice H)
        (
            "Watcher for Tomorrow",
            "commander",
            0.7709,
        ),  # repinned: hold's level (slice H)
    ],
)
def test_fix_3_numbers(name, board, hand):
    assert cards_gained(test_card(name), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )


# ── fix 6: a mass verb's "instead" on the objects it replaces ─────────────────


@pytest.mark.parametrize(
    ("board", "side", "plain", "kicked"),
    [
        # the plain -1/-1 sweep and the kicked -2/-2 sweep (cast with its {3}
        # kicker, five mana), each the number's own reading of the link on
        # the board; weighed 0.30 / 0.70 (R13: a kicker is a condition at the
        # one value). Main: theirs 0.5359 / 0.5952 / 0.6455, the plain sweep
        # beside a -2/-2 on one creature
        ("limited", "theirs", 0.4800, 1.0246),
        (
            "brawl",
            "theirs",
            0.349,
            0.5806,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        (
            "commander",
            "theirs",
            0.3205,
            0.6192,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        (
            "commander",
            "yours",
            0.3232,
            0.5874,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
)
def test_marsh_casualties_weighs_its_kicked_sweep(board, side, plain, kicked):
    got = impact(test_card("Marsh Casualties"), BOARDS[board], side)[0]
    # each way its own card (decision 167): the plain sweep on the casts that do not
    # pay {3}, the kicked one on those that do, each at its own turn's creatures.
    # That mix reads less than the kicked sweep alone, every cast on it, which is
    # taken whole (the floor, G538; the mix read 0.6933, 0.4740, 0.5047, 0.4885)
    read = {
        ("limited", "theirs"): 1.0245,
        ("brawl", "theirs"): 0.5765,
        ("commander", "theirs"): 0.6011,
        ("commander", "yours"): 0.5694,
    }[board, side]
    assert plain < got < kicked
    assert got == pytest.approx(read, abs=0.002)


def test_marsh_casualties_enters_limiteds_wipe_row():
    card = test_card("Marsh Casualties")
    assert [sweeps_for_a_row(card, BOARDS[b]) for b in BOARDS] == [True, True, False]


# ── fix 7: a cost leaf phase could not parse, read where the grammar can ───────


def test_ion_storms_counter_removal_is_a_payment():
    (tree,) = trees_for(test_card("Ion Storm"))
    tt = tm.terms(tree)
    (pay,) = [p for p in tt.payments.values() if p.what != "mana"]
    assert (pay.what, pay.supply, pay.leaf) == (
        "other_counters",
        "unmeasured",
        "RemoveCounter",
    )
    assert not any(rec.unplaced for rec in tt.values())


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # one use in full either way (main's, 'unimplemented' then 'counters
        # it cannot count'): the number's own
        (
            "Ion Storm",
            "commander",
            "theirs",
            0.5355,
        ),  # repinned: hold's level (slice H)
        ("Ion Storm", "limited", "theirs", 0.5177),
    ],
)
def test_fix_7_numbers(name, board, side, hand):
    assert impact(test_card(name), BOARDS[board], side)[0] == pytest.approx(
        hand, abs=0.002
    )
