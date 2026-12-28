"""The leftovers of the boosts: a card that is another creature for good, a craft whose
back is no creature, conditions of two parts, a mode's pump, counters a noncreature
hands on, a Vehicle's own haste, and a Role on another small creature.

Every range is about a tenth to a quarter either way of a figure worked by hand from
the pinned figures of limited and the card (the sums: impact/p3-boosts-1/table.tsv)."""

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import animated as an
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import faces as fc
from mtg_utils._analysis.links import new_shape as ns
from mtg_utils._analysis.links import rare_conditions as rc
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.creature_body import _front_tree
from mtg_utils._analysis.links.impact import LIMITED


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Emergent Haunting", 4.79, 5.96),  # the curve by size, 2026-12-24
        ("Corrupted Shapeshifter", 11.37, 13.86),  # the curve by size, 2026-12-24
        ("Tenth District Hero", 13.50, 16.50),
        ("Kellan, Planar Trailblazer", 13.00, 16.00),
        ("Frodo, Sauron's Bane", 12.90, 15.80),
        ("Case of the Gorgon's Kiss", 4.70, 5.90),
        (
            "Dancing Sword",
            2.41,
            4.13,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_another_body_for_good_is_near_its_hand_figure(name, low, high):
    got = an.presence(testkit.test_card(name), LIMITED)
    assert low <= got.value <= high
    assert got.status == "quick pass"


def test_a_second_step_waits_for_the_mana_and_the_evidence_of_the_first():
    card = testkit.test_card("Tenth District Hero")
    first, second = (step for step, _b in ns.bodies(card, _front_tree(card)))
    assert (first.mana, first.prices) == (2, 1)
    assert (second.mana, second.prices) == (5, 2)
    # its other creatures' indestructible is read by nothing: that unit stays open
    assert an.becomes(card).units == (first.unit,)


def test_evidence_nobody_counts_weighs_the_condition_value():
    card = testkit.test_card("Tenth District Hero")
    step = ns.bodies(card, _front_tree(card))[0][0]
    free = ns.share_at(replace(step, prices=0), card, LIMITED)(3, 6)
    assert free > 0
    assert ns.share_at(step, card, LIMITED)(3, 6) == pytest.approx(0.7 * free)


def test_the_turn_it_is_cast_from_hand_has_a_spell():
    card = testkit.test_card("Emergent Haunting")
    ((step, _body),) = ns.bodies(card, _front_tree(card))
    share = ns.share_at(step, card, LIMITED)
    assert share(3, 3) == 0
    # about one turn in six has no spell of yours (1.07 casts less .22 seconds)
    assert 0.12 <= share(4, 5) <= 0.20


def test_a_creature_that_is_no_other_body_reads_its_printed_one():
    for name in ("Fynn, the Fangbearer", "Arcbound Mouser"):
        card = testkit.test_card(name)
        assert ns.bodies(card, _front_tree(card)) == []


def test_a_craft_whose_back_is_no_creature_counts_once_crafted():
    card = testkit.test_card("Lodestone Needle // Guidestone Compass")
    how = bf.crafted_thing(card)
    assert (how.kind, how.mana) == (bf.CRAFT, 3)
    assert bf.way(card) is None
    # an artifact to exile beside it and three mana: far under every turn it is out
    assert 0.0 < bf.turned(how, LIMITED, 5, 7, 2) < 0.4
    # each face is read on its own turns: the Compass's explore a few turns in ten
    front, back = fc.reads(card, LIMITED)
    assert (front.back, back.back) == (False, True)
    whole = bi.boosted(card, LIMITED).yours
    turned = bi.boosted(back.card, back.board).yours
    assert 0.0 < turned < 0.5 * whole


@pytest.mark.parametrize(
    ("name", "unit", "field", "low", "high"),
    [
        ("Howling Galefang", 0, "life", 0.40, 0.55),
        (
            "Bloodfire Enforcers",
            0,
            "value",
            0.338,
            0.508,
        ),  # the step on the same creature, 2026-12-25
        (
            "Blood Baron of Vizkopa",
            0,
            "value",
            0.147,
            0.318,
        ),  # the step on the same creature, 2026-12-25
        ("Bloodghast", 2, "life", 0.08, 0.15),
        ("Mobile Homestead", 1, "life", 0.13, 0.24),
        (
            "Spiteful Hexmage",
            0,
            "value",
            -2.00,
            -0.999,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_conditional_boost_is_near_its_hand_figure(name, unit, field, low, high):
    card = testkit.test_card(name)
    parts = [
        bi.link_boosted(link, card, LIMITED)
        for link in bi.card_boost_links(card)
        if link.unit == f"{name}|{unit}"
    ]
    assert low <= sum(getattr(part, field) for part in parts) <= high


@pytest.mark.parametrize(
    ("key", "number", "turn", "low", "high"),
    [
        # two instants or sorceries .20 on turn 5, .47 on turn 7, x .7
        (rc.BOTH_SPELLS, 2, 5, 0.12, 0.15),
        (rc.BOTH_SPELLS, 2, 7, 0.30, 0.36),
        (rc.ADVENTURE, 1, 6, 0.30, 0.30),
    ],
)
def test_a_condition_of_parts_is_its_counted_part_times_the_step(
    key, number, turn, low, high
):
    assert low <= rc.chance(key, number, LIMITED)(turn) <= high


def test_thirty_life_of_yours_is_a_tenth_of_their_ten():
    much, theirs = (
        rc.chance(key, 10, LIMITED)(8) for key in (rc.MUCH_LIFE, rc.THEIR_LIFE)
    )
    assert much == pytest.approx(theirs / 10)


@pytest.mark.parametrize(
    ("name", "unit", "kills", "kept", "damage"),
    [
        ("Metamorphic Blast", 0, (0.04, 0.05), (0.13, 0.24), (0.0, 0.0)),
        ("Violent Urge", 1, (0.0, 0.0), (0.0, 0.0), (0.01, 0.6)),
    ],
)
def test_a_mode_read_in_a_measured_tricks_form(name, unit, kills, kept, damage):
    card = testkit.test_card(name)
    (link,) = (k for k in bi.card_boost_links(card) if k.unit == f"{name}|{unit}")
    got = tr.link_trick(link, card, LIMITED)
    for value, (low, high) in zip(
        (got.kills, got.kept, got.damage), (kills, kept, damage), strict=True
    ):
        assert low <= value <= high


def test_a_lowered_base_reads_each_side_as_the_other():
    """Metamorphic Blast's "base power and toughness 0/1": the power the creature
    loses is toughness for yours (kept, two and more: .214), the toughness it loses is
    your power (one: half the counted two, .044). Swapped it would keep .128."""
    card = testkit.test_card("Metamorphic Blast")
    (link,) = (k for k in bi.card_boost_links(card) if k.unit == "Metamorphic Blast|0")
    got = tr.link_trick(link, card, LIMITED)
    assert got.kept == pytest.approx(0.21404, abs=1e-4)
    assert got.kills == pytest.approx(0.087841 / 2, abs=1e-4)


@pytest.mark.parametrize(
    ("name", "unit", "word"),
    [
        ("You Come to a River", 1, tr.SMALL_PUMP),
        ("Power Depot", 4, bi.HANDED_ON),
    ],
)
def test_a_zero_answer_names_what_carries_the_line(name, unit, word):
    card = testkit.test_card(name)
    (link,) = (k for k in bi.card_boost_links(card) if k.unit == f"{name}|{unit}")
    got = tr if link.held == "turn" else bi
    read = (got.link_trick if got is tr else got.link_boosted)(link, card, LIMITED)
    assert read.word == word
    assert word in ac.ZERO_ANSWERS


def test_counters_on_a_noncreature_nothing_moves_stay_unread():
    card = testkit.test_card("Idol of False Gods")
    words = {bi.link_boosted(k, card, LIMITED).word for k in bi.card_boost_links(card)}
    assert bi.NO_CREATURE in words


def test_the_raids_damage_goes_where_the_four_would():
    card = testkit.test_card("Arrow Storm")
    tree = _front_tree(card)
    (unit,) = tree.units
    # the third effect: "the damage can't be prevented"
    dealt = [getattr(c.node, "amount", None) for c in unit.effects]
    assert sorted(amount.value for amount in dealt if amount) == [4, 5]


def _ability(name, unit):
    card = testkit.test_card(name)
    (link,) = (k for k in bi.card_boost_links(card) if k.unit == f"{name}|{unit}")
    return link, card


# invariant: the older hand ranges; Rampaging Geoderm's stands in the test below
@pytest.mark.parametrize(
    ("name", "unit", "low", "high"),
    [
        ("Item Shopkeep", 0, 0.035, 0.070),
        ("Dáin Ironfoot", 1, 0.50, 0.85),
        ("Fire-Rim Form", 0, 0.067, 0.112),
        ("Super Speed", 0, 0.066, 0.110),
        (
            "Adventuring Gear",
            1,
            0.420,
            0.612,
        ),  # the step on the same creature, 2026-12-25
        ("Hand of Vecna", 2, 1.28, 2.09),  # the step on the same creature, 2026-12-25
        (
            "Triton Wavebreaker",
            0,
            0.307,
            0.509,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_boost_of_the_wearer_is_near_its_hand_figure(name, unit, low, high):
    link, card = _ability(name, unit)
    got = ab.link_ability_boost(link, card, LIMITED)
    assert low <= got.value <= high
    assert got.status == "quick pass"


def test_a_boost_with_a_counter_instead_on_a_battle_is_near_its_hand_figure():
    """ "Target attacking creature gets +1/+1 until end of turn. If it's attacking a
    battle, put a +1/+1 counter on it instead": the line's one hand figure, now that
    both halves are on the card: the boost of a turn is the larger part of it, and
    never both of one attack."""
    card = testkit.test_card("Rampaging Geoderm")
    (turn,) = (k for k in bi.card_boost_links(card) if k.held == "turn")
    boost = ab.link_ability_boost(turn, card, LIMITED)
    (line,) = (
        one.value
        for family in value_readout.card_readout(card, LIMITED).families
        for one in family.figures
        if (family.family, one.unit) == ("boosts", "points of win chance")
    )
    assert 0.48 <= line <= 0.80
    assert line / 2 < boost.value < line
    assert boost.status == "quick pass"


def test_the_wearer_on_another_card_waits_for_an_equipment_of_yours():
    """An Equipment is out on .10 to .22 of the turns 3 to 7; Dáin brings his own."""
    link, card = _ability("Item Shopkeep", 0)
    easy, kind = bi.on_the_wearer(link, card)
    assert kind == "Subtype:Equipment"
    always = ab.link_ability_boost(easy, card, LIMITED).value
    assert 0.10 * always < ab.link_ability_boost(link, card, LIMITED).value
    assert ab.link_ability_boost(link, card, LIMITED).value < 0.30 * always
    assert bi.on_the_wearer(*_ability("Dáin Ironfoot", 1))[1] == ""


def test_a_counter_on_the_wearer_is_no_one_turn_boost():
    link, card = _ability("Tarrian's Soulcleaver", 1)
    assert bi.on_the_wearer(link, card) is None
    assert bi.link_boosted(link, card, LIMITED).word == bi.BEARER


def test_the_third_level_asks_two_levels_and_your_turn():
    link, card = _ability("Blacksmith's Talent", 4)
    always = replace(link, conditional=False, condition="", unpriced=())
    full = bi.link_boosted(always, card, LIMITED)
    got = bi.link_boosted(link, card, LIMITED)
    # level 3 as counted (.004 .09 .18 .24 on turns 3, 5, 7, 9), half of each round;
    # a Class still out five turns on .86 of the time where a one-drop is .50 (1.6 to
    # 2.1 times .85 by the turn it is cast)
    assert 1.10 <= got.value <= 1.47  # the step on the same creature, 2026-12-25
    assert got.value < 0.25 * full.value
    # one of your creatures wears the Sword, not all of them
    every = replace(always, narrowed=())
    assert full.value < 0.8 * bi.link_boosted(every, card, LIMITED).value


@pytest.mark.parametrize(
    ("name", "unit", "low", "high"),
    [
        ("Vengeant Earth", 0, 0.070, 0.110),
        ("Return of the Wildspeaker", 1, 0.050, 0.084),
    ],
)
def test_a_spells_pump_kills_as_the_runs_row(name, unit, low, high):
    link, card = _ability(name, unit)
    assert low <= tr.link_trick(link, card, LIMITED).kills <= high


def test_all_but_one_kind_reaches_that_share_of_your_creatures():
    link, _card = _ability("Return of the Wildspeaker", 1)
    assert 0.65 < tr._all_but(link) < 0.80
    assert tr._all_but(replace(link, narrowed=())) is None
    assert tr._all_but(replace(link, narrowed=("Human",))) is None
