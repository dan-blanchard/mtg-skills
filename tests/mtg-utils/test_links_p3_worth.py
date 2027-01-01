"""The packet p3-worth: a body its own text ends or holds back, a creature that can't
block, an Aura's own armor beside its lock, conditions few games meet, who has nothing
to sacrifice, and the rounds a life gain makes a token on. The ranges are worked by hand
from the pinned figures (rents by turn x turns out), a tenth to a fifth either way."""

import pytest

from mtg_utils._analysis.links import creature_body as cb
from mtg_utils._analysis.links import grown
from mtg_utils._analysis.links import own_limits as ol
from mtg_utils._analysis.links import own_sizes as os_
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.body_presence import presence
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.cost_impact import mana_saved
from mtg_utils._analysis.links.draw_impact import cards_lost
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, bodies, cast_again
from mtg_utils._analysis.links.protection_impact import protected
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "low", "high", "row"),
    [
        # 7/5 for three, two ends of its turns: (.79 + .55) x about 6.3
        ("Dreamtide Whale", 10.3, 13.3, ol.ENDS_ROW),  # the curve by size, 2026-12-24
        # 4/4 for three, one round: .79 x about 5.7
        ("Mardu Blazebringer", 4.0, 5.2, ol.ENDS_ROW),
        # cast from the hand it is sacrificed as it enters
        ("Phlage, Titan of Fire's Fury", 0.0, 0.0, ol.ENDS_ROW),
        # 6/6 with reach for five, every other fight: 1.61 x (5.4 + .45) / 2
        ("Sab-Sunen, Luxa Embodied", 4.2, 5.3, ol.LIFTS_ROW),
        # 4/4 for three on the turns of six other lands, about half of 15
        ("Topiary Stomper", 6.6, 9.0, ol.LIFTS_ROW),
        # eight permanent cards in a graveyard: .00 on turn 7, .10 on turn 11
        ("The Ancient One", 0.1, 0.9, ol.LIFTS_ROW),
        # a tenth of a 3/3 with reach and trample for two: 2.77 x 5
        ("Technodrome", 1.1, 1.6, ol.STEP_ROW),
        # attacks only in extra turns: a tenth less of a 4/4 flier's fights
        ("Medomai the Ageless", 9.0, 12.5, ol.STEP_ROW),
        # "your choice of a 3/3 creature with flying ...": a 3/3 flier for four
        (
            "Corrupted Shapeshifter",
            11.3,
            13.9,
            os_.CHOICE_ROW,
        ),  # the curve by size, 2026-12-24
        # the greatest mana value there: about 2 on turn 3, 3.2 on turn 5, 4 on turn 7
        ("Monstrous War-Leech", 8.9, 12.0, os_.ROW),
        # two cards a round, crewed by two: a 3/3 on turn 5, a 7/7 on turn 7, 13.9 at a
        # crew of a token's rents; its {T} taps it on .57 of the turns, so it is crewed
        # on .43 of them for .9: 6.6
        ("Unlicensed Hearse", 5.9, 7.4, os_.ROW),
        # 7/7 flier less 3.4 to 2.4 cards in hand: 1.93 x about 8.5
        ("Stingerback Terror", 14.5, 18.5, "B1.2"),
    ],
)
def test_a_body_its_own_text_limits(name, low, high, row):
    got = presence(test_card(name), LIMITED)
    assert low <= got.value <= high, got.value
    assert got.status == qp.QUICK
    assert any(row in mark for mark in got.marks), got.marks


def test_a_sacrifice_its_controller_chooses_ends_no_body():
    for name in ("Dragon Whelp", "Tellah, Great Sage", "Rotisserie Elemental"):
        body = cb.card_body(test_card(name))
        assert (body.unread, body.ends) == ("", None), name
    # an echo unpaid is no such choice, and nobody counted it
    assert cb.card_body(test_card("Karmic Guide")).unread == cb.SACRIFICES_ITSELF


def test_the_escaped_cast_keeps_its_body():
    titan = test_card("Phlage, Titan of Fire's Fury")
    assert presence(titan, LIMITED).value == 0
    assert presence(titan, cast_again(LIMITED, 4)).value > 3


def test_the_wolves_it_makes_let_it_attack():
    company = cb.card_body(test_card("Chief Warg's Company"))
    lifts = company.unless.lifts
    # none as it comes, one a turn later, both likely there on the third
    chances = [ol.met(lifts, LIMITED, 5 + age, age) for age in (0, 1, 2, 3)]
    assert chances == sorted(chances)
    # (at one: another card's Wolf beside its own)
    assert chances[1] < 0.08
    assert chances[2] > 0.4


def test_cant_block_loses_what_a_defender_loses():
    ghost = presence(test_card("Bloodghast"), LIMITED)
    # a small body's defender rent: -2.1 on turn 3, -.3 from turn 5 on
    assert (
        -3.85 <= ghost.sources["it can't block"] <= -2.43
    )  # the curve by size, 2026-12-24
    # one that blocks only fliers keeps the counted fifth of its blocks: it never
    # reads below a body that can't block at all
    faerie = presence(test_card("Brazen Borrower // Petty Theft"), LIMITED)
    lost = faerie.sources["it can block only creatures with flying"]
    assert -2.48 <= lost <= -1.24  # the curve by size, 2026-12-24


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # an opponent's planeswalker on about one turn in a hundred
        ("Syr Ginger, the Meal Ender", 0.004, 0.03),
        # hexproof's share, unpaid as a mana ward, on the condition's .7
        ("Iymrith, Desert Doom", 0.1, 0.3),
        # Hyena Umbra's armor (1.8), one mana dearer
        ("Dog Umbra", 1.4, 2.2),
    ],
)
def test_a_save_under_its_own_condition(name, low, high):
    got = protected(test_card(name), LIMITED).yours
    assert low <= got <= high, got


def test_a_discard_for_who_has_no_creature():
    # .782 cast x .95 x no creature on .61 to .12 of turns 2 to 7
    got = cards_lost(test_card("Momentum Breaker"), LIMITED).theirs
    assert 0.15 <= got <= 0.26, got


def test_the_first_life_gain_of_your_turns():
    # .09 on turn 3 to .17 on turn 7 over 2.6 turns (the curve of the turns with a gain)
    # are .37, and its own Food's .7 x .87, less where it left first
    got = bodies(test_card("Cat Collector"), LIMITED)
    assert 0.76 <= got <= 1.0, got


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # {1} off every spell of your turns, 1.9 turns x .91, a quarter of them two
        ("Temur Battlecrier", 1.35, 1.65),
        # a 1/3: {1} off Auras and Equipment, which nobody counts: 1.475 later turns at
        # the ladder's "seldom" (.1) = .148 (ruling G731)
        ("Golden-Tail Trainer", 0.115, 0.14),
        # speed 1 to 4 off noncreature spells, 1.1 turns x (.57 x .35 + .43 x .6)
        ("Samut, the Driving Force", 0.39, 0.5),
        # a blue mana off the turn's first instant or sorcery
        ("Eluge, the Shoreless Sea", 0.35, 0.48),
        # one turn in ten something is there to count
        ("Rowan, Scion of War", 0.02, 0.08),
        ("Will, Scion of Peace", 0.02, 0.08),
    ],
)
def test_a_cut_by_a_count(name, low, high):
    got = mana_saved(test_card(name), LIMITED).yours
    assert low <= got.value <= high, got.value
    assert got.status == qp.QUICK
    assert "R2C.G1.w3" in got.why


def test_the_counters_of_every_death_since_it_came():
    # .72 deaths a round on turn 5, .79 on turn 6: 1.2 rounds in, and the .8 its own
    # arrival kills
    saw = test_card("Chainsaw")
    mean = [sum(n * s for n, s in grown.levels(saw, LIMITED, t)) for t in (3, 6, 8)]
    assert mean == sorted(mean)
    assert 1.6 <= mean[1] <= 2.4, mean
    (_attach, held) = card_boost_links(saw)
    assert held.counts == grown.KEY


def test_brawl_reads_the_same_kinds():
    assert presence(test_card("Dreamtide Whale"), BRAWL).value > 0
