"""What a condition asks is read at one counted chance in every family (reads-cond,
ruling G723). A range is a tenth round a hand figure: the base's reading at the one
condition value .7, over .7, times the counted share on the turns the card is cast."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import boosts, deaths, gates, life
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.body_presence import presence
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "family", "low", "high"),
    [
        # raid, on the asking cards' own casts (.74 .86 .88 .87 on turns 3 to 6)
        ("Mardu Hordechief", "tokens", 0.62, 0.76),  # .586 / .7 x .82
        ("Mardu Heart-Piercer", "removal", 0.41, 0.50),  # .375 / .7 x .85
        # another spell this turn, on a cast (.90)
        ("Loan Shark", "card draw", 0.60, 0.74),  # .524 / .7 x .90
        # another Hero of yours, by turn: near .43 as it is cast in MSH
        ("Hero in Training", "life", 0.61, 0.74),  # 1.113 / .7 x .43
    ],
)
def test_a_line_reads_its_conditions_counted_share(name, family, low, high):
    read = card_readout(testkit.test_card(name), im.LIMITED)
    figures = next(f.figures for f in read.families if f.family == family)
    assert low < figures[0].value < high


@pytest.mark.parametrize(
    "name", ["Brimstone Volley", "Galvanic Blast", "Plasma Bolt", "Arrow Storm"]
)
def test_an_instead_reads_the_same_in_removal_and_life(name):
    card = testkit.test_card(name)
    shares = {
        round(got, 6)
        for link in (*deaths.card_leave_links(card), *life.card_life_links(card))
        if (got := gates.share(link, card, im.LIMITED)) is not None
    }
    assert len(shares) == 1
    assert shares != {im.LIMITED.conditional}


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # an artifact of yours leaves on .02 .04 .06 .07 .08 .08 .09 of your turns 3 to 9
        # x .15 .22 .29 .33 .33 .29 .23 copies out since an earlier turn, and the tail:
        # .162, beside the .83 it gives up by its own ability (``fed``)
        ("Oni-Cult Anvil", 0.9, 1.09),
        # a nonland permanent, .09 .13 .18 .20 .21 .21 on turns 4 to 9 x .19 .22 .23
        # .22 .18 .14, and the tail
        ("Suki, Courageous Rescuer", 0.23, 0.285),
    ],
)
def test_during_your_turn_takes_the_events_own_turn_whole(name, low, high):
    """One trigger, one cut: your own turn's part of its event, never half of it."""
    assert low < im.bodies(testkit.test_card(name), im.LIMITED) < high


@pytest.mark.parametrize(
    ("name", "family", "low", "high"),
    [
        # exalted: .90 .71 .60 .53 .51 of the turns you attack on (turns 3 to 7) have one
        # attacker, never the .48 .63 of one creature's own attacks: .711 x .37
        ("Noble Hierarch", "boosts", 0.235, 0.29),
        # half a cast's turns: the trample a spell gives on your turn, .52 of its casts,
        # .352 and .52 x .890 (+3 power and trample)
        ("Stolen Vitality", "boosts", 0.76, 0.88),
        # life lost on either turn before an upkeep, .52 falling to .33: .42 of 2.23
        ("First Response", "tokens", 0.85, 1.04),
        # more lands than you on .43 of your turns, .5 of a card each, 2.2 turns out,
        # and lands alone: .425 of the deck over its .575 spells
        ("Verge Rangers", "card draw", 0.32, 0.39),
        # an offer not taken up is no condition of the turn's: both arms as before
        ("Covenant of Minds", "card draw", 2.02, 2.47),
    ],
)
def test_a_condition_is_looked_at_when_its_line_asks(name, family, low, high):
    read = card_readout(testkit.test_card(name), im.LIMITED)
    figures = next(f.figures for f in read.families if f.family == family)
    assert any(low < f.value < high for f in figures)


def test_the_card_that_attacks_brings_its_own_power():
    """Gnoll Hunter, 2/2, "if you attacked with creatures with total power 6 or greater":
    the others bring 4, two attackers of about 2.2 each: three attackers or more, of the
    attacks of one creature .26 on turn 5 (3 x .070 + .017 + .004 over .895)."""
    kind, least = gates.whose_attack(
        "your attack:attack_power",
        6,
        next(iter(boosts.card_boost_links(test_card("Gnoll Hunter")))),
        test_card("Gnoll Hunter"),
    )
    assert (kind, least) == ("its attack:attack_power", 4)
    gate = gates.Gate(kind, least)
    assert gates.when(gate, 2, im.LIMITED, "creature")(5) == pytest.approx(
        0.26, abs=0.015
    )


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # "as long as there are eight or more cards in an opponent's graveyard, this
        # creature can attack as though it didn't have defender": 12.4 at the one value
        ("Expedition Lookout", 10.5, 11.5),
    ],
)
def test_a_body_asks_the_one_reader(name, low, high):
    assert low < presence(test_card(name), im.LIMITED, "yours").value < high


def test_both_arms_are_read_on_their_own_turns():
    """Far Wanderings: one land put, or three with seven cards in the graveyard: by hand
    3.015 on limited (one land on every cast 2.590)."""
    assert mana_made(test_card("Far Wanderings"), im.LIMITED) == pytest.approx(
        3.015, abs=0.01
    )


def test_an_opponents_graveyard_is_not_yours():
    """Expedition Lookout asks for eight cards in an OPPONENT's graveyard: .0796 of the
    games that reach turn 8 (yours: .0935; ``graveyard_levels.json``)."""
    asked = gates.on_its_attack(test_card("Expedition Lookout"), im.LIMITED)
    assert asked is not None
    assert asked[0] == gates.LETS_IT_ATTACK
    assert asked[1](8) == pytest.approx(0.0796, abs=0.0005)


def test_one_of_two_things_is_either_of_them():
    """ "If you gained or lost life this turn" (Star Charter, at your end step): the
    chance of either, above each alone (taken as independent)."""
    gate = gates.Gate("any of:gained >= 1 or turn:you_lose_life >= 1")
    alone = [
        gates.when(gates.Gate(kind), 4, im.LIMITED, "creature")(6)
        for kind in ("gained", "turn:you_lose_life")
    ]
    either = gates.when(gate, 4, im.LIMITED, "creature")(6)
    assert either == pytest.approx(1 - (1 - alone[0]) * (1 - alone[1]))
    assert either > max(alone) + 0.01


# invariant: next-57 reads the price as paid at its resolution already
def test_permanents_paid_as_a_line_resolves_are_not_given_up_each_turn():
    """Scavenger's Talent, level 3: "At the beginning of your end step, you may sacrifice
    three other nonland permanents. If you do, return a creature card ...": a price paid
    as it resolves (CR 118.12), so no creature dies to it each end step for free: .59
    creature deaths on Commander, not 4.35."""
    talent = test_card("Scavenger's Talent")
    assert 0.45 < im.impact(talent, im.COMMANDER, "yours", dies=True)[0] < 0.75
