"""Whom a condition is asked of, and one chance a question (mend-reads-2, ruling G757).
Every range stands round a figure worked by hand from the counted tables, before the
code was asked."""

import pytest

from mtg_utils._analysis.links import boosts, draws, gates, how_many, how_often
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.cost_impact import mana_saved
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card


def share_of_the_arm(card, verb):
    """The chance of the condition that ``verb``'s instruction stands on."""
    link = next(
        one for one in boosts.card_boost_links(card) if one.verb == verb and one.asks
    )
    return gates.share(link, card, im.LIMITED)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # "it" is your creature, not the one it deals damage to: a Mount of yours on
        # .148 .186 .189 .191 of turns 3 to 6, never the .05 a creature is one
        ("Throw from the Saddle", 0.16, 0.20),
        # ... nor the one it fights: power 4 on .074 .137 .233 .304 .348 .378 .398
        ("Ent's Fury", 0.23, 0.285),
        # "target creature", and a counter goes on yours: another Hero beside it on
        # .394 .432 .454 .468 .481 of turns 5 to 9
        ("Wakandan Royal Guard", 0.39, 0.475),
    ],
)
def test_it_is_the_target_the_conditions_own_instruction_names(name, low, high):
    assert low < share_of_the_arm(test_card(name), "PutCounter") < high


def figure(name, family, part=""):
    """The first figure of ``family`` (of ``part``, where named) for a real card."""
    read = card_readout(test_card(name), im.LIMITED)
    figures = next(one.figures for one in read.families if one.family == family)
    return next(one.value for one in figures if part in one.part)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # it died: a Human beside it on .177 .343 .397 .419 of turns 3, 5, 7 and 9
        ("Elder Cathar", 0.28, 0.39),
        # "another target creature": a Bear beside it, .012 to .028
        ("Little Bear", 0.015, 0.03),
        # 4/4, "target creature gets +1/+1 ... if that creature has power 4 or greater":
        # it may aim at itself
        ("Strider, Ranger of the North", 0.99, 1.01),
    ],
)
def test_the_card_is_one_of_them_only_where_it_can_be_the_target(name, low, high):
    card = test_card(name)
    link = next(one for one in boosts.card_boost_links(card) if one.asks)
    assert low < gates.share(link, card, im.LIMITED) < high


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .553 deaths, another creature there on .62 of them: one counter each, and one
        # more on the .46 of those where a Human stands: .34 + .16. (.66 was .34 and both
        # of the Human's two; its own log, read elsewhere, has .62: this one is LOW)
        ("Elder Cathar", "boosts", "counters placed", 0.44, 0.6),
        # turned over on turn 7 or later, another legendary creature beside it on .26 .28
        # .29 of those turns: .37 cards x .3, never a card each time by naming itself (its
        # own share of turning over, .51 and .73 for the .30 and .46 of its kind); in FIN
        # on .34 .37 .40 of them
        ("Venat, Heart of Hydaelyn", "card draw", "turned over", 0.13, 0.165),
    ],
)
def test_what_a_dead_or_unnamed_card_brings(name, family, part, low, high):
    assert low < figure(name, family, part) < high


def test_another_artifact_is_one_beside_the_card_that_asks():
    """Magitek Infantry is an artifact and out: another beside a creature card of yours
    on .115 .385 .493 .541 of turns 2, 4, 6 and 8, over its turns out .385; the turns
    of an average deck with two are .27."""
    card = test_card("Magitek Infantry")
    link = next(one for one in boosts.card_boost_links(card) if one.asks)
    assert 0.35 < gates.share(link, card, im.LIMITED) < 0.42


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # four card types in the graveyard on .004 .108 .397 of turns 3, 5 and 7: .36 of
        # a cast's turns, {2} on .738 casts; at the one condition value 1.03
        ("Drag to the Roots", "own_arrival", 0.48, 0.58),
        ("Dusk Feaster", "own_arrival", 0.51, 0.63),
        # a second card drawn this turn, .17
        ("Gwaihir the Windlord", "own_arrival", 0.18, 0.22),
        # a nonland permanent left this turn, .53 as such cards are cast
        ("Temporal Intervention", "own_arrival", 0.72, 0.88),
        # an artifact given up this turn: .40 of its own casts were paid the cheaper way
        ("Suspicious Detonation", "own_arrival", 0.72, 0.88),
        # three Lessons in the graveyard on .008 .062 .172 of turns 4, 6 and 8: .076 on
        # your own turns and the instants of the turns after them
        ("Gran-Gran", "yours", 0.076, 0.125),
        # a legendary creature beside it on .234 .28 .304 of turns 6, 8 and 10, over
        # .18 uses of {2}; in LTR on .27 to .34
        ("Esquire of the King", "abilities", 0.11, 0.135),
        # a Class's level 2 on .235 .523 .697 of turns 3, 5 and 7
        # (BLB casts .83 of the average deck's noncreature spells from turn 5)
        ("Artist's Talent", "yours", 0.67, 0.82),
    ],
)
def test_a_cut_asks_the_one_reader(name, part, low, high):
    """The mana a cost change saves, at the chance that what it waits for is there."""
    saved = getattr(mana_saved(test_card(name), im.LIMITED), part)
    assert low < saved.value < high


def test_a_card_that_dies_is_one_of_the_deaths_it_counts():
    """Inga Rune-Eyes, "when this creature dies, draw three cards if three or more
    creatures died this turn": a turn with three deaths is seen by three of the dying,
    .023 .166 .272 .317 on turns 3, 5, 7 and 9, about .21 (by the turns alone .093)."""
    (link,) = [
        link
        for link in draws.card_draw_links(test_card("Inga Rune-Eyes"))
        if link.conditional
    ]
    share = gates.share(link, test_card("Inga Rune-Eyes"), im.LIMITED)
    assert 0.18 < share < 0.24
    three = gates.died(how_many.DIED_ANY, 3, 7, gates.AS_IT_DIES)
    assert three == pytest.approx(0.272, abs=0.003)


@pytest.mark.parametrize(("turn", "part"), [(5, 0.282), (7, 0.338), (9, 0.366)])
def test_your_creatures_die_on_your_own_turn_less_than_half_the_time(turn, part):
    """Jenova, Ancient Calamity, "whenever a Mutant you control dies during your turn":
    of your creatures that leave in a round, those that leave on your own turn: the
    event's own half (G781), asked by no gate a second time."""
    card = test_card("Jenova, Ancient Calamity")
    (link,) = draws.card_draw_links(card)
    event = link.rate_event
    assert (event.of, event.own) == ("Subtype:Mutant", True)
    yours, theirs = how_often.sides(event.row, im.LIMITED, turn)
    assert yours / (yours + theirs) == pytest.approx(part, abs=0.002)
    assert how_often.on_turn(event, im.LIMITED, turn)[1] == 0
    assert gates.share(link, card, im.LIMITED) in (None, 1.0)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # four permanent cards in your graveyard as a six drop is cast, .247: .044 of an
        # artifact (at the one condition value .124)
        ("Council of Echoes", 0.040, 0.048),
        # seven cards in your graveyard as a three drop is cast, .102
        ("Tidecaller Mentor", 0.023, 0.029),
        # you descended this turn, .29 of each of the 3.6 end steps it is out (.039 of an
        # artifact a time)
        ("Zoyowa Lava-Tongue", 0.13, 0.153),
    ],
)
def test_both_counts_of_a_line_read_one_chance(name, low, high):
    """The noncreature permanents a line removes wait for what its creatures wait for."""
    got = figure(name, "removal", "theirs: artifact, alternative to its creature")
    assert low < got < high


def test_a_stun_counter_on_your_own_turn_asks_whose_turn_it_is():
    """Rapier Wit: "Tap target creature. If it's your turn, put a stun counter on it." An
    instant is cast on its player's own turn .46 .55 .55 .54 of the time (turns 3, 5, 7
    and 9): of .78 creatures tapped, .43 skip an untap step."""
    tapped = figure("Rapier Wit", "taps", "tapped")
    kept_down = figure("Rapier Wit", "taps", "kept down")
    assert 0.50 < kept_down / tapped < 0.60


@pytest.mark.parametrize(
    ("name", "family", "low", "high"),
    [
        # hexproof during your turn stops what would take your Mounts on your own turn:
        # .28 .34 .37 of a round's leavings (turns 5, 7 and 9), on the .18 Mounts beside
        # her on turn 6 (she is a Human) and her set's .02 Vehicles, .08 points
        ("Miriam, Herd Whisperer", "protection", 0.07, 0.10),
        # ... indestructible, on its own body: 1.35 points (at the one value 2.78)
        ("Zurgo Helmsmasher", "protection", 1.2, 1.5),
        # two creatures of yours dead this turn, .008 .019 .024 of turns 5, 7 and 9
        ("Gimli, Mournful Avenger", "protection", 0.03, 0.10),
        # a Class's level 2, .63 of its turns out
        ("Druid Class", "mana", 0.38, 0.44),
        # void, .55 as a four drop is cast, and an instant or sorcery card of mana value 2
        # or less lies there on .36 of those turns: .20
        ("Roving Actuator", "graveyard", 0.15, 0.25),
        # an attacker is still tapped in the second main phase, .42 of turns, and each
        # such turn brings one: 1.48 turns after the one it came x .42 x .95 = .59 (the
        # logs: .59 a copy), each a 2/2 at 10.7
        ("Defiant Survivor", "bodies made (no token)", 5.7, 7.0),
    ],
)
def test_every_family_asks_the_one_reader(name, family, low, high):
    """Families that read a condition at the one value (.70) where a file counts it."""
    assert low < figure(name, family) < high


def test_a_spell_of_eight_mana_is_rarer_than_the_condition_value_says():
    """Ultros, "if at least eight mana was spent to cast it": casts of six mana or more
    are .083 of your casts on turn 7, .43 of those of five or more; that fall twice more
    is .015 (.040 at .70 a mana). In FIN, its own set, six mana or more are .10 of the casts
    for .09 and the fall to it .53 for .45: eight counters are worth .22 points."""
    seven = gates.when(gates.Gate(gates.holds.SPENT_ON_IT, 8), 2.0, im.LIMITED, "")
    assert seven(7) == pytest.approx(0.015, abs=0.002)
    assert 0.20 < figure("Ultros, Obnoxious Octopus", "boosts", "yours") < 0.25
