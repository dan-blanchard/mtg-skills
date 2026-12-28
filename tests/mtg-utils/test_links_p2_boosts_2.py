"""Packet boosts-2 of the road's second round: fourteen lines of the boost family read
rightly (``data/quick_pass.json``'s rows ``R2B.*.p2``). Each range is a figure worked by
hand from limited's pinned figures, a tenth or so either way."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.boosts import BoostLink, card_boost_links
from mtg_utils._analysis.links.impact import LIMITED

BOOSTS, EVENTS, MANA = "boosts", "effect events", "mana"


def _figure(name: str, family: str, part: str) -> float:
    read = vr.card_readout(testkit.test_card(name), LIMITED)
    return sum(
        f.value
        for fam in read.families
        if fam.family == family
        for f in fam.figures
        if f.part.startswith(part)
    )


def _links(name: str) -> tuple[BoostLink, ...]:
    return card_boost_links(testkit.test_card(name))


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # +1/+0 (1.38 before) and vigilance: a two-mana artifact's 2.3 to 3.1 turns out,
        # worn from the first, at a rent of .6 x .95
        (
            "Sage's Nouliths",
            BOOSTS,
            "yours",
            1.47,
            1.81,
        ),  # the step on the same creature, 2026-12-25
        # a two-drop's 1.94 turns x .165 second draws a turn x .95
        ("Jaded Analyst", EVENTS, "GenericEffect/RemoveKeyword", 0.27, 0.33),
        # any player's second spell: 1.0 turn (vanishing) x (.22 + .22) x .84 cast share
        ("Dreamtide Whale", EVENTS, "Proliferate", 0.19, 0.25),
        # one use of (4.85 -> 7.05 and trample) for half a round, x .871 x .95 x .483
        (
            "Aloe Alchemist",
            BOOSTS,
            "yours",
            0.174,
            0.245,
        ),  # the step on the same creature, 2026-12-25
        # 2.28 turns x .062 casts of yours aimed at it x 2.3 creatures x .8 points = .26,
        # x 1.12 in PIO
        (
            "Anax and Cymede",
            BOOSTS,
            "yours",
            0.158,
            0.192,
        ),  # the step on the same creature, 2026-12-25
        # two creatures and a half, +2/+2 and trample, half a round, once
        (
            "Decimator of the Provinces",
            BOOSTS,
            "yours",
            1.06,
            1.42,
        ),  # the step on the same creature, 2026-12-25
        # 3.86 for its own two counters; 2.12 turns after its first x .42 x .7 x .95 =
        # .59 more at 2.7 points
        (
            "Case of the Trampled Garden",
            BOOSTS,
            "yours",
            3.24,
            3.97,
        ),  # the step on the same creature, 2026-12-25
        # 2.33 turns after its first x 1.6 (flying, double strike and vigilance, half a
        # round of the best creature) x .7^5 x .95
        (
            "Case of the Shattered Pact",
            BOOSTS,
            "yours",
            0.441,
            0.541,
        ),  # the step on the same creature, 2026-12-25
        # the first of its .47 uses suspects it, and the .31 later than turn 6 follow
        # an earlier one a third of the time: .1 counters at 3.2 points
        (
            "Repeat Offender",
            BOOSTS,
            "yours",
            0.121,
            0.154,
        ),  # the step on the same creature, 2026-12-25
        # ... and those suspect nothing: .47 - .12
        ("Repeat Offender", EVENTS, "Suspect", 0.32, 0.4),
        # one mode of two alone: flying on one creature, half a round, at 1.48 turns
        # x .16 second draws: .2 uses at .35
        (
            "Graviton, Fundamental Force",
            BOOSTS,
            "yours",
            0.0711,
            0.0948,
        ),  # the step on the same creature, 2026-12-25
        # 1.84 Slivers x 2.6 rounds (2.1 out and the turn they come: made at an upkeep,
        # they attack at once) x double strike's 1.75 on a small body x .95 = 8.0
        # 1.8 Slivers x 2.8 turns x the Hivepool's own .75 there x 1.5 (shapes-4: 8.0
        # read it as out for as long as they are)
        (
            "Thrumming Hivepool",
            BOOSTS,
            "yours",
            3.61,
            4.69,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_the_figures(name, family, part, low, high):
    assert low <= _figure(name, family, part) <= high


def test_one_target_of_a_choice_of_two():
    # "choose one": -1/-1 on one creature, or one destroyed (CR 700.2a)
    (shrink,) = [lk for lk in _links("Downwind Ambusher") if lk.verb == "Pump"]
    assert shrink.targets == 1


def test_an_untap_of_lands_is_no_vigilance():
    assert not any(lk.untaps_attacker for lk in _links("Bear Umbra"))


def test_counters_on_a_creature_of_your_own_it_exiled():
    # she exiles an opponent's creature: nothing of yours comes back
    assert _figure("Lagrella, the Magpie", BOOSTS, "yours") == 0
    (link,) = _links("Lagrella, the Magpie")
    assert link.on_its_return


def test_a_target_players_land_is_yours():
    # the search of a {3}{G} spell: less than a two-mana one's, for fewer turns
    late, early = (
        _figure("Fertilid's Favor", MANA, "had a use"),
        _figure("Rampant Growth", MANA, "had a use"),
    )
    assert 0.6 * early <= late <= 0.8 * early


# invariant: the price keeps a use to be paid for, now under each kind given
def test_a_handed_abilitys_price_is_paid_as_often_as_it_is_used():
    # "{1}, Sacrifice a permanent: gains flying": the +2/+2 beside it buys nothing
    (flying,) = [lk for lk in _links("Lunarch Mantle") if lk.granted]
    assert flying.keywords == ("flying",)
    assert flying.other_cost
    read = vr.card_readout(testkit.test_card("Lunarch Mantle"), LIMITED)
    paid = [
        f
        for fam in read.families
        for f in fam.figures
        if f.part.startswith("yours: paid")
    ]
    assert paid
    assert not any("nothing it buys" in word for f in paid for word in f.words)


def test_a_fabricates_counter_or_servo_are_two_options():
    options = {lk.option.option for lk in _links("Marionette Apprentice") if lk.option}
    assert options == {0}


def test_each_option_of_a_modal_ability_is_read_alone():
    # "+2/+0, or menace and haste": not both in one use
    card = testkit.test_card("Ferocification")
    values = {
        lk.option.option: ab.link_ability_boost(lk, card, LIMITED).value
        for lk in card_boost_links(card)
    }
    assert len(set(values.values())) == 2
    assert ab.ability_boosts(card, LIMITED).yours == pytest.approx(max(values.values()))


def test_an_arm_of_an_instead_is_not_the_arm_of_an_otherwise():
    # "if exactly three colors of mana were spent": far rarer than the one value (the
    # ladder's "seldom", .1)
    card = testkit.test_card("Paragon of Modernity")
    (counter,) = (lk for lk in card_boost_links(card) if lk.held == bi.COUNTER)
    read = bi.link_boosted(counter, card, LIMITED).value
    always = bi.link_boosted(bi.answered(counter), card, LIMITED).value
    # a second counter on one body is worth a little less than the first
    assert 0.1 * always < read < 0.13 * always


# invariant: the figure stands though the line says "Solved" now (weighed twice, it falls)
def test_the_case_reads_what_solves_it():
    card = testkit.test_card("Case of the Shattered Pact")
    (link,) = card_boost_links(card)
    assert link.solved_by == ("DistinctColorsAmong", 5)
    always = bi.solved(link)
    assert always is not None
    free = ab.link_ability_boost(always, card, LIMITED, lifted=True).value
    assert free == pytest.approx(3.65, abs=0.05)
    asked = ab.link_ability_boost(link, card, LIMITED).value
    # once a colour, and never on the turn it comes (it is solved at an end step)
    assert 0.7 * free < asked / qp.factor(qp.row(bi.FURTHER_ROW)) ** 5 < 0.95 * free
