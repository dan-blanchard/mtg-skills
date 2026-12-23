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

Fix 2: gift's delivery (CR 702.174b: "On an instant or sorcery spell, the second
ability represented by gift is 'If this spell's gift cost was paid, [effect].'") holds
the gift cost, the controller's own optional additional cost (CR 702.174a: "As an
additional cost to cast this spell, you may choose an opponent."), as the keyword's
own record does: an option of the controller's, no condition (``terms.
KEYWORD_DELIVERIES``). DRAW L19 and MANA L19 went; the delivery is the opponent's
gain, which no number reads, so no number moves.

Fix 3: a hideaway's link reads its record at the card's linked play (CR 607.2a;
``reads.linked_exile_uses``): that ability's own condition and option. Every play
condition of the shape is one the board cannot read, so it keeps the one condition
value DRAW L19b gave by the verb, and no number moves; L19b stays for the links whose
play the record does not link or whose play's only gate is its own trigger's event.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._card_ir.crosswalk.reads import iter_typed_nodes, tag_of
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

#: Narrower than every move below (the smallest, Swallowed by Leviathan's on
#: Commander, 0.285 to 0.407).
WITHIN = 0.005


def test_fix_1_the_delayed_draw_waits_on_the_casting_players_payment():
    """ "Whenever a player casts a spell, they may pay {1}. If the player does, they
    draw a card at the beginning of the next end step." (Horn of Plenty). The draw,
    in the delayed trigger's body, waits on the payment: each player's own option
    (the casting player's), aligned with the draw, which is that player's; a "pay"
    (``waits_on`` payment, G62's slice: no free option on your share)."""
    (tree,) = trees_for(test_card("Horn of Plenty"))
    body = ("execute", "sub_ability", "effect", "effect", "effect")
    rec = tm.terms(tree)[tm.TermsKey(tree.name, "trigger", 0, body)]
    assert rec.after == tm.After(
        on=tm.TermsKey(tree.name, "trigger", 0, ("execute", "effect")),
        relation="did",
        waits_on="payment",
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
        # (3 - 2 + 2 x 0.25) x 0.95 x 0.8568 = 1.2209 (before the hold's level; repinned after slice H)
        ("Compulsive Research", 0.6798, 0.9712),  # repinned: hold's level (slice H)
        # "Choose target spell. Surveil 2, then counter the chosen spell unless its
        # controller pays {1} for each card in your graveyard.": two filtered at a
        # quarter, 2 x 0.25 x 0.95 x 0.8568 = 0.4070 (before the hold's level; repinned after slice H)
        ("Swallowed by Leviathan", 0.2266, 0.3237),  # repinned: hold's level (slice H)
        # "When Wesley Crusher enters, choose two — (...) • Target player draws two
        # cards, then discards two cards.": two drawn, two taken and filtered at a
        # quarter, (2 - 2 + 2 x 0.25) x 0.95 x 0.8831 (the number's own uses of the
        # mode) = 0.4195 (before the hold's level; repinned after slice H)
        (
            "Wesley Crusher, Starfleet Cadet",
            0.2085,
            0.2978,
        ),  # repinned: hold's level (slice H)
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


@pytest.mark.parametrize(
    "name",
    [
        # "Gift a card (You may promise an opponent a gift as you cast this spell.
        # If you do, they draw a card before its other effects.)"
        "Peerless Recycling",
        # "Gift a Treasure (...)"
        "Blooming Blast",
        # a permanent's: "When this permanent enters, if its gift cost was paid"
        # (CR 702.174b)
        "Scrapshooter",
    ],
)
def test_fix_2_a_gift_delivery_holds_the_gift_cost_as_the_controllers_option(name):
    """The delivery's record holds the keyword's own option and payment, the
    keyword record's: the controller's "may", taken, and gift's payment; no
    wait, and no condition but the enters trigger's own "if its gift cost was paid"."""
    found = []
    for tree in trees_for(test_card(name)):
        keyword = tm.terms(tree)[tm.keyword_key(tree, "Gift")]
        for unit in tree.units:
            for node in iter_typed_nodes(unit.node):
                if tag_of(node) != "GiftDelivery":
                    continue
                site = tm.site(tree, node)
                assert site is not None
                found.append(site.record)
        for rec in found:
            assert set(keyword.decides) <= set(rec.decides)
            assert set(keyword.gives_up) <= set(rec.gives_up)
            assert rec.after is None
            assert {(c.asks, c.placed) for c in rec.conditions} <= {
                ("paid_or_cast", "intervening")
            }
    assert found


@pytest.mark.parametrize(
    ("name", "own_condition"),
    [
        # "{G}, {T}: You may play the exiled card without paying its mana cost if
        # creatures you control have total power 10 or greater."
        ("Mosswort Bridge", False),
        # "Whenever you cast a multicolored spell, create a Treasure token. Then
        # you may pay {W}{U}{B}{R}{G}. If you do, you may play the exiled card
        # without paying its mana cost.": the controller's own payment, and
        # since record fixes, part six, fix 3 the trigger's event, the
        # controller's own cast since part seven, fix 4
        # (terms.gated_by_its_trigger)
        ("Widespread Thieving", True),
    ],
)
def test_fix_3_a_hideaway_link_reads_its_linked_plays_record(name, own_condition):
    """The play's own condition gates the link, and its "you may" is the
    controller's option."""
    (link,) = [
        k for k in card_draw_links(test_card(name)) if k.verb == "HideawayConceal"
    ]
    assert (link.conditional, link.optional) == (True, True)
    assert link.own_condition is own_condition


def test_a_card_shuffled_from_the_hand_is_paid_as_a_discard():
    """Lat-Nam's Legacy ({1}{U}): "Shuffle a card from your hand into your
    library. If you do, draw two cards at the beginning of the next turn's
    upkeep." The "if you do" asks about the move of a card from the hand (the
    shuffle completes it: CR 701.24a), a mandatory instruction that gives a
    card up, priced like a discard by the spare cards the player holds (the
    owner's ruling G63 of 2026-12-06): a payment the board measures, so no
    condition (``terms.paid_mandatory``), and the delayed draw carries it as
    the supply it spends. DRAW L64, which held it with no wait, went."""
    (tree,) = trees_for(test_card("Lat-Nam's Legacy"))
    (draw,) = [
        node for node in iter_typed_nodes(tree.units[0].node) if tag_of(node) == "Draw"
    ]
    after = tm.site(tree, draw).record.after
    assert after is not None
    assert after.delayed
    assert (after.waits_on, after.what, after.supply) == (
        "mandatory",
        ("discard",),
        ("measured",),
    )
    assert tm.paid_mandatory(after)
    (link,) = card_draw_links(test_card("Lat-Nam's Legacy"))
    assert not link.conditional
    assert link.spends == (("discard", 1),)


@pytest.mark.parametrize(
    ("board", "cards"),
    [
        ("limited", 1.4863),
        ("brawl", 1.1651),  # repinned: hold's level (slice H)
        ("commander", 1.3000),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
)
def test_a_card_shuffled_from_the_hand_keeps_its_number(board, cards):
    """Lat-Nam's Legacy: the two cards at the next upkeep, no condition (G63:
    the shuffled card priced as a discard, a one-shot's spare card always
    there), times the delivered share 0.95 and the share of seen copies of a
    2-mana instant cast (limited 0.7823, Brawl 0.8131, Commander 0.8672):
    1.4863, 1.5448, 1.6476, main's (the shuffle read as a condition would give
    0.70 of them: 1.153 on Commander)."""
    got = cards_gained(test_card("Lat-Nam's Legacy"), BOARDS[board])
    assert cards - WITHIN < got < cards + WITHIN
