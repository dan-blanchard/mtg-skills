"""Small boosts beside another effect (ADR-0070's amendment of that name; G748): real
cards through the registry's entry, each inside a range around the figure worked by hand
from its inputs, a copy seen on limited."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as f
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.learned import learned_lines

LOWERED = "theirs, power lowered beside a card drawn"
KEPT = "yours, kept by a trick"


def _figures(card: dict, board: im.Board = im.LIMITED) -> dict[str, f.Figure]:
    return {
        one.part: one for one in f.figures_of(f.by_name("boost"), card, board, None)
    }


def _near(value: float, by_hand: float) -> bool:
    return abs(value - by_hand) <= 0.05 * abs(by_hand)


# -- a power lowered for the turn beside a card drawn ---------------------------------
@pytest.mark.parametrize(
    ("name", "by_hand"),
    [
        # .742 casts that resolve (its draw reads the same), one power, which .967 of
        # creatures have
        ("Fleeting Distraction", 0.717),
        ("Timely Interference", 0.717),
        # one power, or four with an outlaw of yours (.36 of the casts): a creature has
        # 2.140 of the four
        ("Take the Fall", 1.03),
        # four, .725 casts: the raise's "kept" is gone
        ("Depower", 1.55),
    ],
)
def test_a_power_lowered_beside_a_draw_is_learned_by_the_power_it_takes(name, by_hand):
    card = testkit.test_card(name)
    got = _figures(card)
    assert _near(got[LOWERED].value, by_hand), got[LOWERED]
    assert got[LOWERED].status == "quick pass"
    assert not got[KEPT].value
    (one,) = [
        line for line in learned_lines(card, im.LIMITED) if line.kind == "power-lowered"
    ]
    assert (one.group, one.side) == ("limits", "benefit")
    assert one.amount == pytest.approx(got[LOWERED].value)
    (line, *_) = ac.classify(f.card_row(card, im.LIMITED))
    assert line.cls == ac.A
    assert not line.worth
    assert not line.silent


# invariant: with no card drawn beside it the loss of power keeps its row (B6.5)
@pytest.mark.parametrize("name", ["Deceive the Messenger", "Jace's Scrutiny"])
def test_a_power_lowered_with_no_draw_keeps_its_row(name):
    got = _figures(testkit.test_card(name))
    assert not got[LOWERED].value if LOWERED in got else True
    assert _near(got[KEPT].value, 0.182)


# invariant: a whole side's loss of power has a reading of its own (row B4.8)
def test_a_whole_sides_loss_of_power_keeps_its_points():
    got = _figures(testkit.test_card("Bewildering Blizzard"))
    assert not got[LOWERED].value if LOWERED in got else True
    assert _near(got["yours"].value, 0.671)


# -- a creature kept from combat damage for the turn -----------------------------------
def test_a_creature_its_spell_keeps_from_combat_damage_is_kept():
    """Fleeting Flight: the kept part of the evasion row (.231) beside what the card
    read before: the counter's points and the flying's life; no creature killed."""
    card = testkit.test_card("Fleeting Flight")
    got = _figures(card)
    assert _near(got[KEPT].value, 0.231)
    assert got[KEPT].status == "quick pass"
    assert _near(got["yours"].value, 1.695)
    assert _near(got["theirs, a trick's damage"].value, 0.846)
    assert not got["theirs, killed by a trick"].value
    assert not ac.classify(f.card_row(card, im.LIMITED))[0].silent


def test_the_same_with_no_counter_keeps_the_creature_too():
    got = _figures(testkit.test_card("Leap of Faith"))
    assert _near(got[KEPT].value, 0.231)
    assert _near(got["theirs, a trick's damage"].value, 0.846)


# invariant: flying alone keeps nobody: its row's damage and no more
def test_a_keyword_alone_keeps_no_creature():
    got = _figures(testkit.test_card("Jump"))
    assert _near(got["theirs, a trick's damage"].value, 0.846)
    assert not got[KEPT].value


# -- one payment on a trigger that buys a boost ----------------------------------------
def _uses(name: str, family: str = "boost") -> float:
    fam = f.by_name(family)
    card = testkit.test_card(name)
    side = fam.sides[0]
    links = fam.counted(card, side)
    found = [f.times_used(fam, card, lk, side, im.LIMITED) for lk in links]
    return max(n or 0 for n in found)


def test_a_boost_beside_a_draw_comes_as_often_as_the_draw():
    """Reckless Detective, 0/3: "you may sacrifice an artifact or discard a card. If you
    do, draw a card and this creature gets +2/+0": his draw's .814 uses, each half a
    round of a 0/3's step to a 2/3 (.71 to .74 of a point over his turns out)."""
    got = _figures(testkit.test_card("Reckless Detective"))["yours"]
    assert 0.55 <= got.value <= 0.63
    assert got.status == "quick pass"
    assert _near(_uses("Reckless Detective"), _uses("Reckless Detective", "draw"))
    assert _near(_uses("Kor, Cause of Vengeance"), 0.657)


def test_a_boost_that_a_permanent_alone_buys_is_bought_sometimes():
    """Brawl-Bash Ogre, "you may sacrifice another creature. If you do, this creature gets
    +2/+2": three tenths of its attacks, and one creature given up each time."""
    card = testkit.test_card("Brawl-Bash Ogre")
    assert 0.24 <= _uses("Brawl-Bash Ogre") <= 0.30
    paid = {o.part: o for o in f.figures_of(f.by_name("leave"), card, im.LIMITED, None)}
    assert _near(paid["yours: paid"].value, _uses("Brawl-Bash Ogre"))


def test_a_boost_that_brings_nothing_is_not_paid_for():
    """Comet Crawler, 2/3: +2/+0 lifts it across no step of a body's worth, a zero of the
    family's own, and nobody gives up a permanent for it."""
    card = testkit.test_card("Comet Crawler")
    assert not _figures(card)["yours"].value
    assert not ac.classify(f.card_row(card, im.LIMITED))[0].silent
    paid = f.figures_of(f.by_name("leave"), card, im.LIMITED, None)
    assert not any(one.value for one in paid)


# invariant: a price with neither a second effect nor a permanent keeps its word
def test_a_price_nobody_counts_keeps_its_word():
    card = testkit.test_card("Miasma Demon")
    assert not _figures(card)["yours"].value


# -- a creature of yours tapped for what the line does ---------------------------------
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # one a cast, .78 casts a copy seen
        ("Coordinated Clobbering", 0.74, 0.82),
        # .814 attacks a copy, another creature of yours there on .70 to .77 of them
        ("Orphans of the Wheat", 0.54, 0.66),
    ],
)
def test_a_creature_of_yours_tapped_as_a_price_is_an_event_of_its_own(name, low, high):
    card = testkit.test_card(name)
    fam = f.by_name("taps")
    got = {one.part: one for one in f.figures_of(fam, card, im.LIMITED, None)}
    paid = got["yours: tapped as a price"]
    assert low <= paid.value <= high
    assert paid.status == "quick pass"
    assert not any(one.value for part, one in got.items() if part.startswith("theirs"))
    (line,) = [
        one
        for one in learned_lines(card, im.LIMITED)
        if one.kind in ("taps", "SetTapState/Tap")
    ]
    assert line.side == "drawback"


# invariant: a kind no board counts (Gates), and a creature that may be tapped already
@pytest.mark.parametrize("name", ["Guild Summit", "Arena"])
def test_a_tapped_price_that_names_no_untapped_creature_keeps_its_word(name):
    card = testkit.test_card(name)
    fam = f.by_name("taps")
    assert not any(one.value for one in f.figures_of(fam, card, im.LIMITED, None))


# -- a counter of a spell chosen before it ---------------------------------------------
def test_a_counter_of_the_spell_chosen_before_it_is_read():
    """Swallowed by Leviathan, "Choose target spell. Surveil 2, then counter the chosen
    spell unless its controller pays {1} for each card in your graveyard": the soft
    counters' stops of a card of three mana, as Convolute's (.44 and .12)."""
    card = testkit.test_card("Swallowed by Leviathan")
    fam = f.by_name("countering")
    got = {one.part: one for one in f.figures_of(fam, card, im.LIMITED, None)}
    assert 0.40 <= got["measured"].value <= 0.52
    assert 0.09 <= got["inferred"].value <= 0.13
    like = testkit.test_card("Convolute")
    unmoved = {one.part: one for one in f.figures_of(fam, like, im.LIMITED, None)}
    assert _near(unmoved["measured"].value, 0.441)


# invariant: counters a payment buys are read at the condition value, and so is it
def test_a_price_of_a_lasting_boost_keeps_its_own_share():
    """Selfcraft Mechan, "you may sacrifice an artifact. When you do, put a +1/+1 counter
    on target creature": .55 of an artifact, the condition value of its .79 arrivals."""
    card = testkit.test_card("Selfcraft Mechan")
    paid = {o.part: o for o in f.figures_of(f.by_name("leave"), card, im.LIMITED, None)}
    assert _near(paid["yours: paid artifact"].value, 0.552)
