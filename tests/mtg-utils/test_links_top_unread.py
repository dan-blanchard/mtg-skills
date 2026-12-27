"""What the links and the card numbers make of lines our grammar reads
(``test_oracle_top_unread``): each figure worked by hand, on real cards."""

import pytest

from mtg_utils._analysis.links import gates, holds
from mtg_utils._analysis.links.boosts import card_boost_links, on_your_turn
from mtg_utils._analysis.links.cost_changes import card_cost_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.taps import card_tap_links
from mtg_utils._analysis.links.trick_impact import rider
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.crosswalk.reads import iter_cost_leaves, namesakes_given
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card, test_card_ir

LIMITED = BOARDS["limited"]


def _readout(name):
    test_card_ir(name)  # the trees, from the snapshot's own records
    return card_readout(test_card(name), LIMITED)


def _figure(name, family, part):
    return sum(
        figure.value
        for of in _readout(name).families
        for figure in of.figures
        if of.family == family and figure.part == part
    )


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # {2} off about 2.4 equips, on the turns you have a colorless creature: .10 on
        # turn 3, .35 on turn 5; at every equip it is 4.8
        ("Ghostfire Blade", 0.6, 1.3),
        # {1} off 1.7 uses, seven creatures of eight have power 3 or less
        ("Raft Security Officer", 1.2, 1.8),
    ],
)
def test_an_ability_costs_less_where_its_target_is_of_the_kind(name, low, high):
    assert low <= _figure(name, "cost changes", "abilities") <= high


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        # an equip ability aims at your own creature: you have one or you have not
        ("Ghostfire Blade", "Creature & ColorCount:EQ:0"),
        ("Raft Security Officer", "target:Creature & Power:LE:3"),
    ],
)
def test_what_an_ability_asks_of_its_target_is_counted(name, kind):
    card = test_card(name)
    (link,) = (lk for lk in card_cost_links(card) if lk.condition)
    tree, index = gates.unit_of(card, link)
    asked = tree.units[index].node.cost_reduction.condition
    named, least, _others = holds.turn_asks(asked)
    assert (named.removeprefix("target:"), least) == (kind.removeprefix("target:"), 1)
    past, there = gates.by_turn(link, card, LIMITED)
    assert not past.conditional
    chances = [there(turn) for turn in (3, 6)]
    of_yours = not kind.startswith("target:")
    assert (chances[0] < chances[1]) == of_yours


@pytest.mark.parametrize(
    ("name", "one"),
    [
        ("Aerith Rescue Mission", True),  # "on one of them"
        ("Out Cold", False),  # "on each of them"
    ],
)
def test_a_counter_on_one_of_the_tapped_holds_one(name, one):
    (link,) = card_tap_links(test_card(name))
    (rider,) = link.riders
    assert rider.one is one
    tapped, kept = (
        _figure(name, "taps", part) for part in ("theirs: tapped", "theirs: kept down")
    )
    assert (kept < 0.7 * tapped) == one
    assert "silent" not in str(_readout(name).not_read)


def test_what_one_payment_buys_is_no_rider():
    """Moku's "if you do" stands on both halves, his size and the team's haste, though
    phase's form has it on the first alone: neither is the other's extra."""
    links = card_boost_links(test_card("Moku, Meandering Drummer"))
    assert {link.price for link in links} == {"mana"}
    assert [link.conditional for link in links] == [True, False]
    assert not any(rider(link, test_card(link.card)) for link in links)


def test_a_cost_that_takes_other_copies_of_the_card_says_how_many():
    """Say Its Name: "this card and two other cards named Say Its Name", and of a card
    of another name none is its own copy."""
    (use,) = (lk for lk in card_enter_links(test_card("Say Its Name")) if lk.namesakes)
    assert use.namesakes == 2
    (tree,) = trees_for(test_card("Say Its Name"))
    leaves = [
        leaf
        for unit in tree.units
        for leaf in iter_cost_leaves(getattr(unit.node, "cost", None))
    ]
    given = [namesakes_given(leaf, "Say Its Name") for leaf in leaves]
    assert given == [0, 2]
    assert not any(namesakes_given(leaf, "Say My Name") for leaf in leaves)


def test_the_first_gain_of_your_turns_is_your_turns():
    """Phase has "the first time" as the trigger's limit and whose turn as its
    condition; where the first is not said, whose turn is the limit."""
    (cat, healer) = (
        next(u for u in tree.units if u.trigger_event == "life_gained")
        for name in ("Cat Collector", "Attended Healer")
        for tree in trees_for(test_card(name))
    )
    assert on_your_turn(cat.node)
    assert not on_your_turn(healer.node)
    # "if this card is in your graveyard and it's your turn" asks one thing more
    (tree,) = trees_for(test_card("Skyclave Shade"))
    (shade,) = (u for u in tree.units if u.origin == "trigger")
    assert not on_your_turn(shade.node)


def test_a_token_made_later_gives_its_mana_or_its_body():
    """Glimpse the Impossible: the Spawns come at the end step, for what you did not
    play, and each can be given up for {C} (Malevolent Rumble's, made at once)."""
    parts = {of.family for of in _readout("Glimpse the Impossible").families if of}
    assert {"mana", "tokens"} <= parts
    made = _figure("Glimpse the Impossible", "tokens", "yours")
    assert made == _figure("Glimpse the Impossible", "mana", "made")
