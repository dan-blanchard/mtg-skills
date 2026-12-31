"""What ONE use of an ability or a spell does by several instructions is added (ADR-0070's
amendment "what one ability does at once is added"), and never more than there is to
take. Every range is worked by hand from the card's text and its instructions' own
figures on limited's board, before the code's figure was read."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.labels import sweeps_for_a_row
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card

LIMITED = im.LIMITED


def _figure(name: str, family: str, part: str) -> float:
    """One figure of the card's own readout; a part it does not show is 0."""
    return sum(
        figure.value
        for one in card_readout(test_card(name), LIMITED).families
        for figure in one.figures
        if one.family == family and figure.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # marks on ONE creature: a +1/+1 counter .73 and a trample counter .34
        ("Champion of Dusan", "boosts", "yours", 1.01, 1.12),
        # two +1/+1 counters 1.26 and a flying counter .95
        ("Kheru Goldkeeper", "boosts", "yours", 2.10, 2.32),
        # +1/+1 1.24, reach .76, deathtouch 1.40: no more than a creature with all three
        ("Gift of the Viper", "boosts", "yours", 2.70, 3.42),
        # one condition for both: two +1/+1 counters 1.79 and a lifelink counter .65
        ("Dust Animus", "boosts", "yours", 2.31, 2.56),
        # eleven counters, each on a condition of its own: the best one (double strike
        # 2.37) and the +1/+1 counter on Kathril 1.04
        ("Kathril, Aspect Warper", "boosts", "yours", 3.23, 3.58),
        # three targets, the second and third where as many creatures are out
        ("Incremental Growth", "boosts", "yours", 4.60, 5.65),
        # six damage .62, two at a creature TOKEN, there a third of the time: .1
        ("Conduct Electricity", "removal", "theirs", 0.65, 0.79),
        # -1/-1 on all .48, and the green and white ones of toughness 2 and 3
        ("Glistening Deluge", "removal", "theirs", 0.68, 0.81),
        # the blocking ones and the blocked ones: no creature is both
        ("Fight to the Death", "removal", "theirs", 0.85, 0.94),
        # surveil and a card .93, the void line's own card .36
        ("Hymn of the Faller", "card draw", "yours", 1.25, 1.31),
        # +1/+1 to the other attackers .23, trample to the red ones .03
        ("Tori D'Avenant, Fury Rider", "boosts", "yours", 0.243, 0.267),
        # an untap .31 of the Samurai and one of each other attacker of the same use
        ("Godo, Bandit Warlord", "effect events", "Untap: yours", 0.60, 0.64),
        # tap or untap a permanent, then another: .78, and .48 where a second is there
        ("Hidden Strings", "taps", "theirs: tapped", 1.15, 1.35),
        # cast from the graveyard: a counter on its target, and one on each OTHER creature
        # you control, never the target twice: 4.9 points a cast, .348 casts for .781
        (
            "Moment of Glory",
            "second cast",
            "second cast (flashback): boosts: yours",
            1.62,
            1.78,
        ),
    ],
)
def test_what_one_use_does_is_added(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(name, family, part) <= high


def test_a_combat_against_one_opponent_has_their_blockers_or_their_blocked() -> None:
    """Fight to the Death on Brawl: .68 blocked or .29 blocking a use, .61 uses: .42,
    under the wipe line of .75. Of three opponents one blocks while another's attackers
    are blocked: 2.46 and 1.03 there, added, and a wipe. (Limited, one opponent too, still
    adds them above: HIGH.)"""
    fight = test_card("Fight to the Death")
    assert 0.39 <= im.impact(fight, im.BRAWL, "theirs")[0] <= 0.45
    assert 2.25 <= im.impact(fight, im.COMMANDER, "theirs")[0] <= 2.50
    assert not sweeps_for_a_row(fight, im.BRAWL)
    assert sweeps_for_a_row(fight, im.COMMANDER)


def test_one_use_takes_several_kinds() -> None:
    """Urgent Necropsy: an artifact .27, a creature, an enchantment .26, a planeswalker
    .01: the kinds beside its creature."""
    kinds = ("artifact creature", "artifact", "enchantment", "planeswalker")
    took = sum(
        _figure("Urgent Necropsy", "removal", f"theirs: {kind}") for kind in kinds
    )
    assert 0.48 <= took <= 0.58


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # .308 kept by first strike with no toughness beside it, a second creature
        # attacking beside the first .404 of the time (.27 before the strike row was cut
        # by what the pump gives)
        ("Coordinated Assault", "yours, kept by a trick", 0.41, 0.45),
        # lifelink on up to one OTHER creature, never on the first: the 1.06 life of one that
        # is there, .404 of the time
        ("Rally Maneuver", "yours, a trick's lifelink", 0.40, 0.46),
        # +2/+2 .214, and +1/+1 .126 on up to one other, .404 of the time
        ("Mabel's Mettle", "yours, kept by a trick", 0.25, 0.28),
        # two counters on one creature; overloaded, on each
        ("Fangs of Kalonia", "yours", 3.48, 3.84),
        # one creature's doubling, a second with a counter .14 of the time: .27
        ("Bristly Bill, Spine Sower", "yours", 2.51, 2.56),
    ],
)
def test_a_second_creature_is_reached_where_it_is_there(
    name: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(name, "boosts", part) <= high


@pytest.mark.parametrize(
    ("name", "killed", "kept", "dealt"),
    [
        # "+3/+0 ... target creature gets +0/+3": both on one creature are a +3/+3, better
        # than one each (G794)
        ("Martial Glory", 0.093, 0.223, 0.662),
        # +2/+0 and first strike: .088, .308, .077; +0/+2 and lifelink on up to one OTHER
        # creature keeps .293 more where a second attacks, .404 of the time
        ("Rally Maneuver", 0.088, 0.426, 0.077),
        # a mode on "up to two target creatures": one creature's .088, .214, .352 x 1.404
        ("Rally the Monastery", 0.123, 0.301, 0.495),
        # the same of +2/+1, whose one toughness keeps .128
        ("Seize Opportunity", 0.123, 0.180, 0.495),
        # +2/+0, a pump of two: .093, -.077, .662 x 1.404
        ("Opera Love Song", 0.131, -0.108, 0.930),
    ],
)
def test_two_raises_and_two_targets_of_a_mode(
    name: str, killed: float, kept: float, dealt: float
) -> None:
    parts = (
        "theirs, killed by a trick",
        "yours, kept by a trick",
        "theirs, a trick's damage",
    )
    got = [_figure(name, "boosts", part) for part in parts]
    assert got == pytest.approx([killed, kept, dealt], abs=0.004)


@pytest.mark.parametrize(
    "name",
    [
        # "any target", and an "instead"
        "Burst Lightning",
        # -2/-2 and an additional -1/-1 on the one creature, which dies once
        "Desert's Due",
        # two abilities that each give the card up
        "Scrap Compactor",
        # the target and all others of its name: nobody counted how many there are
        "Bile Blight",
        # the second creature is of an opponent's choice
        "Diaochan, Artful Beauty",
    ],
)
# invariant: a choice, one creature and an uncounted share stay the better one
def test_what_does_not_both_happen_is_compared(name: str) -> None:
    card = test_card(name)
    # (a card with two ways to cast it is read on the one that is best alone: kicked)
    way, board = im.whole_way(card, LIMITED) or (card, LIMITED)
    each = [
        (im.card_link_impact(way, link, board, "theirs"), link.creature)
        for link in card_leave_links(way)
    ]
    assert len(each) > 1
    whole = _figure(name, "removal", "theirs")
    best = max(got for got, creature in each if creature)
    assert whole == pytest.approx(best, rel=0.001)
    assert whole < sum(got for got, _creature in each) * 0.999


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # two sweeps bought together: still the better one here
        ("Caught in the Crossfire", 0.95, 1.03),
        # choose one
        ("Sheoldred's Edict", 0.69, 0.76),
    ],
)
# invariant: a modal card reads as it did
def test_the_modes_of_one_spell_are_not_added_here(
    name: str, low: float, high: float
) -> None:
    assert low <= _figure(name, "removal", "theirs") <= high


# invariant: one "instead" printed as two statics is one outcome of two arms
def test_the_arms_of_two_units_are_one_outcome() -> None:
    assert 0.55 <= _figure("Precipitous Drop", "removal", "theirs") <= 0.59


# invariant: a removal of attackers alone reads the share of creatures that attack
def test_a_removal_of_one_side_of_combat_reads_as_it_did() -> None:
    assert 0.19 <= _figure("Ride Down", "removal", "theirs") <= 0.23
    # its own copies' casts had the blocker they were cast at (CR 601.2c)
    readout = card_readout(test_card("Ride Down"), im.BOARDS["limited"])
    counted = [
        f for one in readout.families if one.family == "removal" for f in one.figures
    ]
    assert 0.5 <= sum(f.value or 0 for f in counted if f.part == "theirs") <= 0.6


# invariant: an ability's second target was read already, once ("up to two target
# creatures each get +2/+2 and gain trample": Quickbeam)
def test_an_abilitys_second_target_is_added_once() -> None:
    assert 0.72 <= _figure("Quickbeam, Upstart Ent", "boosts", "yours") <= 0.80


# invariant: a creature given up and the removal it pays for, aimed at one of yours,
# are two readings: the better one (a price is one price)
def test_a_price_is_not_added_to_what_it_pays_for() -> None:
    took = im.impact(test_card("Grist, the Hunger Tide"), LIMITED, "yours")[0]
    assert 0.87 <= took <= 0.95


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # "-2/-2 to all ... instead only to your opponents'": one sweep either way
        ("Golden Demise", "removal", "theirs", 0.90, 1.00),
        # "X damage ... X plus 1 instead", a sentence phase left unread
        ("Light Up the Night", "removal", "theirs", 0.64, 0.73),
        # what each Sliver sacrifices is the price of the destroyed permanent
        ("Necrotic Sliver", "removal", "theirs", 0.73, 0.81),
        # its second line hits an opponent's creatures alone
        ("Seismic Wave", "removal", "yours, if aimed at your own", 0.56, 0.62),
        # it doubles the counters on each GAMMA creature: on itself, for sure
        ("Hulk, Strongest There Is", "boosts", "yours", 3.00, 3.31),
        # twelve keywords, each only if the creature that entered has it
        ("Mutable Pupa", "effect events", "ApplyPerpetual: yours", 1.35, 1.49),
        # what each opponent MAY do, and "for each opponent who does"
        ("Tempt with Glory", "boosts", "yours", 3.05, 3.36),
        # two abilities it hands out share the bearer's tap
        ("Wolfhunter's Quiver", "removal", "theirs", 0.32, 0.36),
        # a second artifact nobody counted
        ("Relic Crush", "removal", "theirs: artifact", 0.19, 0.22),
        # each attacking creature OR each blocking one
        # (.67 casts, 1.7 attackers that turn, .55 of them small enough)
        ("Lava Storm", "removal", "theirs", 0.56, 0.68),
        # the second creature only where its owner would rather not lose 5 life
        ("This Is How It Ends", "removal", "theirs", 0.60, 0.66),
        # one prohibition printed as two
        ("Abeyance", "effect events", "AddRestriction: theirs", 0.74, 0.82),
    ],
)
# invariant: a second line that is no second thing done adds nothing
def test_what_only_looks_like_a_second_thing_is_not_added(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(name, family, part) <= high


def test_the_permanents_of_a_chosen_opponent_are_theirs() -> None:
    """Intellectual Offering untaps yours, and that player's (both were read as yours):
    .66 casts, and on each side the 1.8 creatures that attacked, the opponent's mirrored
    (G724 (2)): 1.2 a side."""
    for side in ("yours", "theirs"):
        untaps = _figure("Intellectual Offering", "effect events", f"Untap: {side}")
        assert 1.14 <= untaps <= 1.26


# invariant: a pump and a fight name two creatures, one of them pumped
def test_a_second_target_of_another_instruction_is_no_second_pump() -> None:
    (pump,) = (link for link in card_boost_links(test_card("Clear Shot")) if link.power)
    assert (pump.targets, pump.each_of) == (2, 1)
