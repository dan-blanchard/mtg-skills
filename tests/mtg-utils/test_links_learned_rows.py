"""Slice mend-learned-rows: a learned line is no worth counted elsewhere, carries its
option, and takes the share of its uses something is there for (ADR-0070's amendment of
the same name). Each range stands round a figure worked by hand."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import lock_impact
from mtg_utils._analysis.links.effect_events_impact import TRICKS_TARGET
from mtg_utils._analysis.links.families import KEPT_DOWN
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.learned import (
    COUNTED_KIND,
    UNCOUNTED_KIND,
    LearnedLine,
    learned_lines,
)
from mtg_utils._analysis.value_readout import card_readout

COUNTED = BOARDS["limited"]


def _lines(name: str, kind: str) -> list[LearnedLine]:
    lines = learned_lines(testkit.test_card(name), COUNTED)
    return [one for one in lines if one.kind == kind]


def _amounts(name: str, kind: str) -> list[float]:
    return [one.amount for one in _lines(name, kind)]


@pytest.mark.parametrize(
    "name",
    [
        # the Aura taps its creature and keeps it tapped: both taps are in the share
        "Bitter Chill",
        "Sleep with the Fishes",
        # it only keeps down a creature that is tapped already
        "Watery Grasp",
    ],
)
def test_the_taps_a_priced_lock_reads_are_not_learned_again(name):
    assert lock_impact.body_locked(testkit.test_card(name), COUNTED).value > 1
    assert _amounts(name, "taps") == []


def test_a_tap_no_lock_reads_is_learned():
    # an Aura on a creature of power 3 or less: no number holds that lock, so its tap and
    # its steps are learned
    events, steps = _amounts("Runner's Bane", "taps")
    assert 0.7 <= events <= 0.95
    assert 1.6 <= steps <= 2.8
    # a 1/1 without abilities is locked by that, not by the one tap as it comes
    (once,) = _amounts("Honest Work", "taps")
    assert 0.7 <= once <= 0.9
    # a stun counter and no Aura: nothing prices the creature it holds
    (held,) = _amounts("Cryogen Relic", "taps")
    assert 0.3 <= held <= 0.46


def test_a_bar_on_blocks_the_body_weighs_is_not_learned_again():
    assert _amounts("Rimrock Knight", "N1") == []
    # "can't block unless you control another Wolf or Werewolf": the body's share too
    assert _amounts("Howlpack Wolf", "N1") == []


def test_a_bar_no_body_weighs_is_learned():
    # "attacks each combat if able": the turns it is out, 3.0
    (red,) = _amounts("Red Herring", "N1")
    assert 2.5 <= red <= 3.5
    # "can't block creatures with power 2 or greater": the body keeps its blocks
    (zurgo,) = _amounts("Zurgo Bellstriker", "static:BlockRestriction/self")
    assert 3.2 <= zurgo <= 4.2


def _options(name: str, kind: str) -> list[int | None]:
    return [one.option and one.option.option for one in _lines(name, kind)]


def test_a_modes_learned_line_carries_its_option():
    # "choose one: a shield counter; or proliferate": each once at its full number
    assert _options("Proud Pack-Rhino", "PutCounter/shield") == [0]
    assert _options("Proud Pack-Rhino", "Proliferate") == [1]
    # "tap or untap target ...", on two lines
    assert _options("Sewer-veillance Cam", "taps") == [0, 0]
    assert _options("Sewer-veillance Cam", "Untap") == [1, 1]
    # energy has no link: the first of three modes gives it
    (energy,) = _lines("Inspired Inventor", "energy-left")
    assert energy.option is not None
    assert (energy.option.option, energy.option.printed) == (0, 3)
    assert 2.4 <= energy.amount <= 3.1


def test_an_option_of_another_line_is_not_taken():
    # the choice on the card is how its Spawn is used; the mill comes either way
    (milled,) = _lines("Malevolent Rumble", "mill")
    assert milled.option is None


def test_a_return_to_hand_waits_for_the_kind_it_names():
    # ".. up to one other target artifact you control": .80 casts, each with an artifact
    # beside it on .41 (turn 3) to .77 of the turns of its own set's decks
    (nobody,) = _amounts("Nobody", "own-return")
    assert 0.40 <= nobody <= 0.56
    # "another permanent" is always there
    (sentinel,) = _amounts("Stickytongue Sentinel", "own-return")
    assert 0.7 <= sentinel <= 0.9


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .82 casts, a creature of theirs with a counter on .17 (turn 3) to .33 (turn 6)
        ("Heartless Act", 0.18, 0.32),
        ("Purging Stormbrood // Absorb Essence", 0.10, 0.18),
        # .96 hits, late in the game; its log counts the offer, not what it found
        ("Etched Slith", 0.20, 0.32),
    ],
)
def test_counters_are_taken_where_a_creature_has_one(name, low, high):
    (taken,) = _amounts(name, "RemoveCounter/theirs")
    assert low <= taken <= high


def test_no_suspect_is_freed_where_none_is_likely():
    # "all suspected creatures are no longer suspected": .70 casts, seldom one there
    (freed,) = _amounts("Absolving Lammasu", "Unsuspect")
    assert 0.05 <= freed <= 0.1
    # the card itself: its own line says when
    (itself,) = _amounts("Frantic Scapegoat", "Unsuspect")
    assert 0.5 <= itself <= 0.8


def test_cant_transform_holds_nothing_on_the_one_creature_it_sits_on():
    # the lock is priced whole; hardly any creature it is laid on is one that transforms
    (bound,) = _lines("Bound by Moonsilver", "static:Other/CantTransform")
    assert bound.amount == 0
    assert bound.word
    # a bar on all their face-down creatures is no Aura's: its turns in force
    (karlov,) = _amounts("Karlov Watchdog", "static:CantBeTurnedFaceUp")
    assert 1.2 <= karlov <= 1.7


DOUBLED, HARD_TO_BLOCK = "static:DoubleTriggers", "static:CantBeBlockedByMoreThan"


@pytest.mark.parametrize(
    ("name", "kind", "word", "low", "high"),
    [
        # 1.99 turns, a creature of yours with a counter on .29 (turn 3) to .47 of them
        ("Michelangelo, Mutant BFF", HARD_TO_BLOCK, COUNTED_KIND, 0.7, 1.1),
        # 3.17 turns, a legendary creature on about .38 of turns 4 and later
        ("Annie Joins Up", DOUBLED, COUNTED_KIND, 0.9, 1.4),
        # 2.16, 1.81 and 2.04 turns at .7: a chosen type, colourless permanents, rooms
        ("Roaming Throne", DOUBLED, UNCOUNTED_KIND, 1.35, 1.65),
        ("Echoes of Eternity", DOUBLED, UNCOUNTED_KIND, 1.1, 1.45),
        ("Hama Pashar, Ruin Seeker", DOUBLED, UNCOUNTED_KIND, 1.25, 1.6),
    ],
)
def test_a_static_waits_for_what_it_speaks_of(name, kind, word, low, high):
    (one,) = _lines(name, kind)
    assert low <= one.amount <= high
    assert one.word == word


def test_a_static_that_speaks_of_its_own_card_waits_for_nothing():
    # power 2 or less: Delney is one; its turns in force, 2.35
    (delney,) = _lines("Delney, Streetwise Lookout", DOUBLED)
    assert 2.1 <= delney.amount <= 2.6
    assert delney.word == ""
    # "enchanted creature": the Aura has its creature
    (authority,) = _lines("Alpha Authority", HARD_TO_BLOCK)
    assert 2.3 <= authority.amount <= 2.9


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # 1.14 attacks by its log ("up to one target": logged without one), an Equipment
        # on .24 (turn 5) to .4 of the turns of its own set's decks
        ("Raubahn, Bull of Ala Mhigo", 0.32, 0.52),
        # 1.82 combats of the creature it enchants, "any number of target Equipment"
        ("Super-Soldier Serum", 0.28, 0.50),
    ],
)
def test_an_equipment_is_moved_where_you_have_one(name, low, high):
    (moved,) = _lines(name, "moves-equipment")
    assert low <= moved.amount <= high
    assert moved.word == COUNTED_KIND


def test_an_equipment_the_card_brings_or_its_log_holds_is_there():
    # it makes its own: 2.9 combats
    (talent,) = _lines("Blacksmith's Talent", "moves-equipment")
    assert 2.6 <= talent.amount <= 3.2
    assert talent.word == ""
    # "attach target Equipment you control": without one nothing is logged
    (vendor,) = _amounts("Weapons Vendor", "moves-equipment")
    assert 0.4 <= vendor <= 0.55
    # the one its own line puts onto the battlefield
    (snuffler,) = _amounts("Magnetic Snuffler", "moves-equipment")
    assert 0.14 <= snuffler <= 0.22


def test_the_line_of_a_bestowed_casting_is_not_learned():
    # bestowed it is worth no more than cast as a creature: that casting is counted,
    # and "enchanted creature attacks each combat" is the other's
    assert _amounts("Mogis's Warhound", "static:MustAttack/yours") == []
    # its own "attacks each combat" goes with the body that is counted: 2.9 turns
    (itself,) = _amounts("Mogis's Warhound", "N1")
    assert 2.5 <= itself <= 3.3
    # "other Goblin creatures you control attack each combat": no host, no bestow
    (others,) = _amounts("Goblin Rabblemaster", "static:MustAttack/yours")
    assert 2.2 <= others <= 3.1


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .67 and .75 casts, its target tapped on .42 of them
        ("Shore Up", 0.22, 0.34),
        ("Aim High", 0.25, 0.38),
        # an Aura that comes with flash: .67 x .42
        ("Airtight Alibi", 0.22, 0.34),
        # one or two targets: counted by the 1.46 an attack has tapped, no second share
        ("Fancy Footwork", 0.80, 1.10),
    ],
)
def test_a_trick_untaps_its_target_where_that_is_tapped(name, low, high):
    (untapped,) = _amounts(name, "Untap")
    assert low <= untapped <= high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .765 triggers by its log, its target tapped on .42 of them: .32
        ("Guac & Marshmallow Pizza", 0.26, 0.38),
        # .794 and .692 the same way, each coming onto the creature it boosts: .33, .29
        ("Super Suit", 0.27, 0.39),
        ("Galadhrim Bow", 0.23, 0.35),
        # .595 triggers, the untap what it is cast for: .25
        ("Little Bear", 0.20, 0.30),
    ],
)
def test_a_log_counts_the_uses_and_not_what_was_tapped(name, low, high):
    (untapped,) = _lines(name, "Untap")
    assert low <= untapped.amount <= high
    figures = [
        one
        for read in card_readout(testkit.test_card(name), COUNTED).families
        for one in read.figures
        if one.part == "Untap: yours"
    ]
    assert [TRICKS_TARGET in one.words for one in figures] == [True]


def test_an_aura_that_boosts_its_host_untaps_it_where_it_is_tapped():
    # "untap enchanted permanent", its +1/+2 in the line below: .69 casts x .42 = .29
    (silk,) = _amounts("Silken Strength", "Untap")
    assert 0.23 <= silk <= 0.35


# invariant: an untap of all of them is no trick's one target
def test_an_untap_of_all_of_them_counts_the_attackers_of_the_turn():
    (rampage,) = _amounts("Rustler Rampage", "Untap")
    assert 1.0 <= rampage <= 1.45


@pytest.mark.parametrize(
    ("name", "tapped", "kept"),
    [
        # .87 casts; the skipped step only with a creature of yours that has a counter: .4
        ("Celestial Regulator", (0.75, 0.95), (0.25, 0.45)),
        # two stun counters on the creature it taps
        ("Meat Locker // Drowned Diner", (0.75, 0.95), (1.5, 1.9)),
        # "it doesn't untap during its controller's next untap step"
        ("Crippling Chill", (0.7, 0.95), (0.7, 0.95)),
    ],
)
def test_the_untap_steps_a_tap_keeps_it_down_are_learned_beside_it(name, tapped, kept):
    events, steps = _amounts(name, "taps")
    assert tapped[0] <= events <= tapped[1]
    assert kept[0] <= steps <= kept[1]
    # they are the figure the card shows, and no other
    (shown,) = [
        one.value
        for read in card_readout(testkit.test_card(name), COUNTED).families
        for one in read.figures
        if one.unit == KEPT_DOWN and one.value
    ]
    assert steps == pytest.approx(shown)


def test_a_group_that_comes_tapped_keeps_its_one_row():
    (entered,) = _amounts("Authority of the Consuls", "taps")
    assert entered > 2


def test_an_attacker_is_tapped_already():
    """Restless Ridgeline attacks: "another target attacking creature gets +2/+0 until end
    of turn. Untap that creature": .2 attacks with a second attacker on the Brawl board,
    which reads no log of its own, each of them an untap."""
    (untapped,) = (
        one.amount
        for one in learned_lines(
            testkit.test_card("Restless Ridgeline"), BOARDS["brawl"]
        )
        if one.kind == "Untap"
    )
    assert 0.16 <= untapped <= 0.28


def test_a_tap_of_a_turned_face_says_what_its_log_counted():
    """Summon: Alexander's tap stands in the figure of its own face, and the count of the
    card's log is said there."""
    (tapped,) = (
        one
        for read in card_readout(
            testkit.test_card("Crystal Fragments // Summon: Alexander"), COUNTED
        ).families
        for one in read.figures
        if one.part == "turned over: theirs: tapped"
    )
    assert 0.1 <= tapped.value <= 0.16
    assert any(word.startswith("counted: ") for word in tapped.words)
