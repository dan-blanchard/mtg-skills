"""A counter on EACH of several targets, a loyalty ability's own uses, and counters one a
card discarded, on real cards, against figures worked by hand (the slice boosts-tail)."""

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

BOARDS = (LIMITED, BRAWL)


def counters(card: dict) -> list:
    return [lk for lk in card_boost_links(card) if lk.held == bi.COUNTER]


@pytest.mark.parametrize(
    ("board", "hand"), [(LIMITED, 5.680), (BRAWL, 2.743)], ids=["limited", "brawl"]
)
def test_each_of_up_to_two_targets_reads_the_second_where_one_is_out(board, hand):
    card = test_card("Ajani, Adversary of Tyrants")
    assert bi.boosted(card, board).yours == pytest.approx(hand, rel=0.02)


def test_a_counter_on_each_target_is_told_from_counters_divided_among_them():
    # CR 601.2d: "distribute two counters among one or two" shares its count
    assert [
        lk.each_of for lk in counters(test_card("Ajani, Adversary of Tyrants"))
    ] == [2]
    assert [
        lk.each_of for lk in counters(test_card("Elusive Otter // Grove's Bounty"))
    ] == [1]
    assert {
        lk.chosen_by_one
        for lk in counters(test_card("Elusive Otter // Grove's Bounty"))
    } == {2}


@pytest.mark.parametrize(
    ("board", "hand"), [(LIMITED, 4.078), (BRAWL, 2.503)], ids=["limited", "brawl"]
)
def test_a_minus_is_used_as_counted_and_not_each_turn(board, hand):
    minus = next(
        p for p in bi.boosted(test_card("Ajani Steadfast"), board).parts if p.value
    )
    assert minus.value == pytest.approx(hand, rel=0.02)


def test_an_ultimate_waits_for_the_plus_turns_that_pay_for_it():
    # 6 loyalty on a walker of 3 with a +2: two turns of plus (CR 306.5b)
    card = test_card("Garruk, Wrath of the Wilds")
    link = next(lk for lk in card_boost_links(card) if (lk.loyalty or 0) < 0)
    assert (link.loyalty, link.loyalty_wait) == (-6, 2)
    late, _once = bi._profile(link, card, LIMITED, [])
    soon, _once = bi._profile(replace(link, loyalty_wait=0), card, LIMITED, [])
    assert 0 < sum(w for _t, w in late) < sum(w for _t, w in soon) < 1


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_plus_that_boosts_for_a_turn_is_read_each_turn_out(board):
    parts = ab.ability_boosts(test_card("Ajani Steadfast"), board).parts
    plus = next(p for p in parts if p.value)
    assert plus.uses > 1
    assert (qp.row(ab.LOYALTY_RULE)["id"], qp.QUICK) in plus.inputs


def test_that_many_counters_a_discard_read_one_a_card():
    """ "Put that many +1/+1 counters": one a card discarded; on another event the
    amount is no count of its uses. (Real nodes of two cards, joined.)"""

    def placing(name):
        return next(
            (unit, getattr(c.node, "count", None))
            for tree in trees_for(test_card(name))
            for unit in tree.units
            for c in unit.effects
            if unit.origin == "trigger" and c.concept == "place_counter"
        )

    discard, one = placing("Surly Badgersaur")
    life, that_many = placing("Kavu Predator")
    assert bo._one_a_card(discard, that_many)
    assert not bo._one_a_card(discard, one)
    assert not bo._one_a_card(life, that_many)


def test_increments_trigger_carries_the_printed_keyword():
    """The keyword's line is the counters' of its own trigger (CR 702.191a), told by
    the mana spent against the card's own power and toughness."""

    def carried(name):
        return ac._carriers(
            card_row(test_card(name))["units"], {(name, ac.norm("Increment"))}
        )

    assert carried("Ambitious Augmenter")
    # a counter where the mana spent meets a fixed number is no increment
    assert not carried("Blazing Bomb")


def test_a_second_pick_of_a_kind_is_read_too():
    card = test_card("Cleopatra, Exiled Pharaoh")
    link = counters(card)[0]
    one = bi.link_boosted(replace(link, each_of=1), card, LIMITED).value
    assert link.each_of == 2
    assert bi.link_boosted(link, card, LIMITED).value > one > 0


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # two OTHER targets: a second one beside the creature itself needs three out
        ("Felidar Savior", 1.814, 1.087),
        # the creature that died is no target of its own trigger
        ("Jet, Freedom Fighter", 0.697, 0.281),  # from the code
        # "one or more ... that many": the cards discarded, not the turns with one
        ("Scrounging Skyray", 0.257, 0.241),
        # "each of up to X target creatures": X unread, one read
        (
            "Elrond, Master of Healing",
            0.165,
            0.167,
        ),  # event counted (worked: Bark-Knuckle Boxer, Elrond)
    ],
)
def test_what_a_placement_reaches(name, limited, brawl):
    card = test_card(name)
    assert bi.boosted(card, LIMITED).yours == pytest.approx(limited, rel=0.02)
    assert bi.boosted(card, BRAWL).yours == pytest.approx(brawl, rel=0.02)


@pytest.mark.parametrize(
    ("board", "hand"), [(LIMITED, 1.170), (BRAWL, 0.546)], ids=["limited", "brawl"]
)
def test_a_plus_reads_the_combat_of_the_turn_it_is_used_on(board, hand):
    # the creatures there before your turn fight in it (CR 302.6); the lifelink is life
    parts = ab.ability_boosts(test_card("Ajani Steadfast"), board).parts
    assert sum(p.value for p in parts) == pytest.approx(hand, rel=0.02)
