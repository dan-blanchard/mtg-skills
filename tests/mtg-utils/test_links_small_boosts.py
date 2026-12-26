"""Small boosts beside another effect (ADR-0070's amendment of that name; G748): real
cards through the registry's entry, each inside a range around the figure worked by hand
from its inputs, a copy seen on limited."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as f
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.boosts import card_boost_links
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
        # one power, or four with an outlaw of yours (.36 of the casts, .6 in OTJ): a
        # creature has 2.140 of the four
        ("Take the Fall", 1.23),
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


def test_a_card_drawn_under_a_condition_leaves_a_plain_shrink():
    """Chilling Trap, -4/-0 and "If you control a Wizard, draw a card": the card is not
    sure, so it is a plain shrink and keeps its "kept": the 3-4 band's .214 for two
    toughness or more, at Brawl's .648 casts over limited's .781, .178.
    Depower, whose draw is sure, stays learned."""
    got = _figures(testkit.test_card("Chilling Trap"), im.BRAWL)
    assert not got[LOWERED].value
    assert 0.165 <= got[KEPT].value <= 0.19
    sure = _figures(testkit.test_card("Depower"), im.BRAWL)
    assert sure[LOWERED].value
    assert not sure[KEPT].value


# invariant: a toughness lowered too is a shrink, never a power lowered
def test_a_shrink_of_both_beside_a_draw_is_no_power_lowered():
    """Afflict, "-1/-1 until end of turn. Draw a card": 0 power taken, no such line
    (with the toughness test out it reads one power a cast, about .7)."""
    card = testkit.test_card("Afflict")
    assert not _figures(card)[LOWERED].value
    assert not [
        line for line in learned_lines(card, im.LIMITED) if line.kind == "power-lowered"
    ]


# with no card drawn beside it the loss of power keeps its row (B6.5): three power or
# more fewer keep your creature as so much toughness does
@pytest.mark.parametrize("name", ["Deceive the Messenger", "Jace's Scrutiny"])
def test_a_power_lowered_with_no_draw_keeps_its_row(name):
    got = _figures(testkit.test_card(name))
    assert not got[LOWERED].value if LOWERED in got else True
    assert _near(got[KEPT].value, 0.214)


# invariant: a whole side's loss of power has a reading of its own (row B4.8)
def test_a_whole_sides_loss_of_power_keeps_its_points():
    got = _figures(testkit.test_card("Bewildering Blizzard"))
    assert not got[LOWERED].value if LOWERED in got else True
    assert _near(got["yours"].value, 0.744)


# -- a creature kept from combat damage for the turn -----------------------------------
def test_a_creature_its_spell_keeps_from_combat_damage_is_kept():
    """Fleeting Flight: the kept part of the evasion row for toughness (.233) beside the
    counter's points and the flying's life (.096); no creature killed."""
    card = testkit.test_card("Fleeting Flight")
    got = _figures(card)
    assert _near(got[KEPT].value, 0.2326)
    assert got[KEPT].status == "quick pass"
    assert _near(got["yours"].value, 1.236)
    assert _near(got["theirs, a trick's damage"].value, 0.096)
    assert not got["theirs, killed by a trick"].value
    assert not ac.classify(f.card_row(card, im.LIMITED))[0].silent


def test_the_same_with_no_counter_keeps_the_creature_too():
    got = _figures(testkit.test_card("Leap of Faith"))
    assert _near(got[KEPT].value, 0.2326)
    assert _near(got["theirs, a trick's damage"].value, 0.096)


# flying alone keeps nobody: the damage counted on +1 power and flying, and no more
def test_a_keyword_alone_keeps_no_creature():
    got = _figures(testkit.test_card("Jump"))
    assert _near(got["theirs, a trick's damage"].value, 0.096)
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
    round of two more power on the same 0/3 (.4 to .6 of a point by his turn out)."""
    got = _figures(testkit.test_card("Reckless Detective"))["yours"]
    assert 0.17 <= got.value <= 0.23
    assert got.status == "quick pass"
    assert _near(_uses("Reckless Detective"), _uses("Reckless Detective", "draw"))
    assert _near(_uses("Kor, Cause of Vengeance"), 0.657)


def test_life_paid_is_no_other_effect_of_the_boost_it_buys():
    """Arrogant Poet, "you may pay 2 life. If you do, it gains flying": nothing else
    comes of the 2 life, so how often it is paid is counted by nothing and the boost
    reads 0 (before: .188 points, as often as the life was paid). Reckless Detective's
    draw still says how often: .814 uses, about .2 points."""
    poet = testkit.test_card("Arrogant Poet")
    got = _figures(poet)["yours"]
    assert not got.value
    assert "M-T2 left it out" in got.words[0]
    detective = testkit.test_card("Reckless Detective")
    assert 0.17 <= _figures(detective)["yours"].value <= 0.23


# invariant: a Food for the Ogre's creature, which is no longer given up
def test_a_boost_that_a_permanent_alone_buys_is_bought_sometimes():
    """Provisions Merchant, "whenever this creature attacks, you may sacrifice a Food. If
    you do, attacking creatures get +1/+1 and gain trample": three tenths of the attacks,
    and one Food given up each time (what a Food is worth nobody has counted)."""
    name = "Provisions Merchant"
    assert 0.20 <= _uses(name) <= 0.30
    paid = f.figures_of(f.by_name("leave"), testkit.test_card(name), im.LIMITED, None)
    food = next(one for one in paid if one.part == "yours: paid token")
    assert _near(food.value, _uses(name))


# -- a price worth more than the boost it buys -----------------------------------------
def _given_up(name: str, board: im.Board) -> float:
    """Everything of yours a card's lines give up, and the life it loses you."""
    card = testkit.test_card(name)
    return sum(
        abs(one.value or 0)
        for family in ("leave", "draw", "life")
        for one in f.figures_of(f.by_name(family), card, board, None)
        if "paid" in one.part or "given up" in one.part or (one.value or 0) < 0
    )


@pytest.mark.parametrize(
    "name",
    [
        # a use's points against the least its price is worth: +1/+1 .25, a card 6.4
        "Noose Constrictor",
        # +2/+0 .24; a creature on seven of ten, 3.8 (a 1/1 token of that turn)
        "Comet Crawler",
        # the same for +2/+2
        "Brawl-Bash Ogre",
        # +1/+0 .11, a point of life 1.4
        "Cutthroat Contender",
        # flying .31, a card
        "Olivia's Dragoon",
        # +2/+2 .48, two life 2.8
        "Desolation Prowler",
    ],
)
def test_a_boost_worth_less_than_its_price_is_not_bought(name):
    boost = f.by_name("boost")
    for board in (im.LIMITED, im.BRAWL):
        card = testkit.test_card(name)
        words = [boost.why(card, lk, board) for lk in boost.counted(card, None)]
        assert words == [ab.ABOVE_ITS_WORTH]
        assert _figures(card, board)["yours"].value == 0
        assert not _given_up(name, board)
        # 0 is the line's answer: nothing of it is unread
        assert all(line.cls == ac.A for line in ac.classify(f.card_row(card, board)))


def test_a_boost_worth_less_than_its_price_leaves_the_other_line_its_own():
    """Nemata, Primeval Warden: "{G}, Sacrifice a Saproling: +2/+2" is not used; "{1}{B},
    Sacrifice two Saprolings: Draw a card" is, .058 times, two creatures each."""
    card = testkit.test_card("Nemata, Primeval Warden")
    pump = _figures(card)["yours"]
    assert (pump.value, pump.words) == (0, (ab.ABOVE_ITS_WORTH,))
    paid = {o.part: o for o in f.figures_of(f.by_name("leave"), card, im.LIMITED, None)}
    assert 0.10 <= paid["yours: paid"].value <= 0.13


# invariant: a price that buys more than one turn of a boost stands
@pytest.mark.parametrize(
    ("name", "low", "high", "given"),
    [
        # a counter for a creature, and the creature's death draws a card
        ("High-Society Hunter", 0.39, 0.48, 0.32),
        # two counters for an artifact, whose worth nobody has counted
        ("Gearbane Orangutan", 1.7, 2.0, 0.56),
        # a counter and menace for a turn, for a creature or an artifact
        ("Vito's Inquisitor", 0.75, 0.83, 0.52),
        # a counter for a card: it lasts, and the card may be a spare land
        ("Psychic Frog", 1.45, 1.6, 0.78),
    ],
)
def test_a_price_that_buys_more_than_a_turn_stands(name, low, high, given):
    got = _figures(testkit.test_card(name))["yours"].value
    assert low <= got <= high
    assert _near(_given_up(name, im.LIMITED), given)


def test_a_permanent_put_back_in_your_hand_as_a_price_is_no_creature_lost():
    """Mirkwood Nurturer, "return up to one other target permanent you control to its
    owner's hand. If you do, put a +1/+1 counter on this creature": a land is played
    again. .558 counters of 1.65 each."""
    card = testkit.test_card("Mirkwood Nurturer")
    assert 0.85 <= _figures(card)["yours"].value <= 1.0
    assert not _given_up("Mirkwood Nurturer", im.LIMITED)


def test_as_it_enters_or_is_turned_face_up_puts_its_counters_once():
    """Crowd-Control Warden, 4/4, "As this creature enters or is turned face up, put X
    +1/+1 counters on it, where X is the number of other creatures you control": cast
    face down it enters with no text (CR 708.3), so each casting puts them once, 1.43
    counters of 1.42 each."""
    card = testkit.test_card("Crowd-Control Warden")
    got = _figures(card)
    assert 1.9 <= got["yours"].value <= 2.15
    assert 1.35 <= got["counters placed"].value <= 1.5
    castings = {link.option.option for link in card_boost_links(card)}
    assert castings == {0, 1}


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Skyline Scout", "a price on its trigger"),
        ("Arrogant Poet", "M-T2 left it out"),
    ],
)
def test_a_price_nobody_counts_keeps_its_word(name, word):
    """Skyline Scout, "you may pay {1}{W}. If you do, it gains flying", and Arrogant
    Poet, the same for 2 life: nothing else comes of the price, so no figure and the
    word. (Poet read .188 before; Scout, a price of mana, already held.)"""
    got = _figures(testkit.test_card(name))["yours"]
    assert not got.value
    assert word in got.words[0]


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


# invariant: a creature that may be tapped already (Guild Summit's Gates are counted by
# the draw they bring, ``test_links_popular_gaps``)
@pytest.mark.parametrize("name", ["Arena"])
def test_a_tapped_price_that_names_no_untapped_creature_keeps_its_word(name):
    card = testkit.test_card(name)
    fam = f.by_name("taps")
    assert not any(one.value for one in f.figures_of(fam, card, im.LIMITED, None))


# invariant: "untapped Vampires you control" is a kind no board counts, no plain price
@pytest.mark.parametrize("name", ["Urge to Feed", "Minas Tirith Garrison"])
def test_a_tap_of_one_kind_of_untapped_creature_is_no_price_of_any(name):
    """Any number of untapped Vampires (Humans) you control: read as a creature tapped as
    a price it would count any creature of yours, so it keeps its word."""
    card = testkit.test_card(name)
    got = f.figures_of(f.by_name("taps"), card, im.LIMITED, None)
    assert not any(one.value for one in got)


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
