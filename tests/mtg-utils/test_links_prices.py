"""Prices no effect's number holds (``links/prices.py``; ADR-0070's amendment "every
price is charged by somebody"). Each range stands round a figure worked by hand: how
often the line is used, times the rent (or the counter's step) read off
``data/body_presence.json``'s curve by a script that calls nothing of the module."""

from __future__ import annotations

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import prices as asked
from mtg_utils._analysis.links.impact import BOARDS as COUNTED_BOARDS
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]
#: The cards by name (a literal each, for the snapshot's builder).
CARDS = {
    one["name"]: one
    for one in (
        test_card("Fortune, Loyal Steed"),
        test_card("Gloryheath Lynx"),
        test_card("Raff, Weatherlight Stalwart"),
        test_card("Balduvian Berserker"),
        test_card("Mister Hyde, Monster Within"),
        test_card("Mystic Remora"),
        test_card("Giant Beaver"),
        test_card("The Shire"),
        test_card("Secluded Starforge"),
        test_card("Scene of the Crime"),
        test_card("Murdock's Crusade"),
        test_card("Grizzly Bears"),
        test_card("Wickerfolk Indomitable"),
        test_card("Plaza of Heroes"),
        test_card("Mount Doom"),
        test_card("Treasure Dredger"),
        test_card("Ravenous Bloodseeker"),
        test_card("Noose Constrictor"),
        test_card("Treasure Vault"),
        test_card("Capenna Express"),
        test_card("Deep Analysis"),
        test_card("Silverquill, the Disputant"),
        test_card("Flare of Malice"),
        test_card("Flare of Duplication"),
        test_card("Goblin Glasswright"),
        test_card("My Precious"),
        test_card("Nexus of Becoming"),
        test_card("Gastal Thrillroller"),
        test_card("Caves of Koilos"),
        test_card("High-Society Hunter"),
        test_card("Forsworn Paladin"),
        test_card("Ronin, Shadow Stalker"),
        test_card("Haunted Screen"),
        test_card("Tenacious Underdog"),
        test_card("Dusk Mangler"),
        test_card("Abundant Maw"),
        test_card("Demonmail Hauberk"),
        test_card("Dark Knight's Greatsword"),
        test_card("Desolation Prowler"),
        test_card("The Gitrog, Ravenous Ride"),
        test_card("Caustic Bronco"),
        test_card("Stubborn Burrowfiend"),
        test_card("Archmage's Newt"),
        test_card("Maestros Ascendancy"),
        test_card("Koh, the Face Stealer"),
        test_card("Studious First-Year"),
        test_card("Life Matrix"),
        test_card("Ray Fillet, Man Ray"),
        test_card("Drake Hatcher"),
        test_card("Crystalline Crawler"),
        test_card("Triskelion"),
        test_card("Ulasht, the Hate Seed"),
        test_card("Dyadrine, Synthesis Amalgam"),
        test_card("Sanctuary Warden"),
        test_card("Warren Soultrader"),
        test_card("Warden of the Inner Sky"),
        test_card("Sunshot Militia"),
        test_card("Adaptive Gemguard"),
        test_card("Aziza, Mage Tower Captain"),
        test_card("Dragonbroods' Relic"),
        test_card("Unswerving Sloth"),
        test_card("Bridled Bighorn"),
        test_card("Autarch Mammoth"),
        test_card("Trained Arynx"),
        test_card("Great Hall of the Biblioplex"),
        test_card("Starting Town"),
    )
}

PREPARED_MANA = "the prepared spell: had a use"
FLASHBACK_LIFE = "second cast (flashback): life: yours"


def card(name: str) -> dict:
    """The card whose name, or whose front half's, is ``name``."""
    return next(
        one for full, one in CARDS.items() if name in (full, full.partition(" // ")[0])
    )


def _parts(name: str, board=LIMITED) -> dict[str, fm.Figure]:
    """The figures of ``name``'s prices, by part, as the readout hands them out."""
    read = vr.card_readout(card(name), board)
    assert not read.errors
    return {
        f.part: f
        for one in read.families
        for f in one.figures
        if one.family == fm.PRICES
    }


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # saddle 1 (CR 702.171a): .52 saddled attacks x 1.96, the rent of a 1/1
        ("Fortune, Loyal Steed", fm.CREATURES_TAPPED, -1.07, -0.97),
        # saddle 2: .594 x 3.51, the cheapest creatures of power 2
        ("Gloryheath Lynx", fm.CREATURES_TAPPED, -2.19, -1.98),
        # "if this creature isn't saddled": .82 attacks, .61 of them saddled, x 4.3, the
        # cheapest creatures of power 3
        ("Caustic Bronco", fm.CREATURES_TAPPED, -2.24, -2.02),
        # "tap two untapped creatures": Raff and one other, .565 cards drawn x 2.15,
        # their block alone (G789 (1))
        ("Raff, Weatherlight Stalwart", fm.CREATURES_TAPPED, -0.65, -0.54),
        # enlist (CR 702.154a): one that did not attack, its block: half of it
        (
            "Balduvian Berserker",
            fm.CREATURES_TAPPED,
            -0.250,
            -0.220,
        ),  # the step on the same creature, 2026-12-25
        # the counter his second mode takes: .364 draws x 1.61, a counter on a 2/2
        ("Mister Hyde, Monster Within", fm.COUNTERS_TAKEN, -0.62, -0.55),
        # {1}, {2}, {3} ... on the turns it is still out (CR 702.24a)
        ("Mystic Remora", fm.KEPT_BY_MANA, -3.2, -2.7),
    ],
)
def test_a_price_nobody_charged_is_charged(name, part, low, high):
    """Each at its own hand's figure, below 0, never netted."""
    got = _parts(name)
    assert set(got) == {part}
    assert low < got[part].value < high
    assert got[part].status == fm.QUICK


@pytest.mark.parametrize(
    ("name", "price"),
    [
        # it buys a creature away and back, read at the line's own count: .633 attacks
        # logged, each with its price of tapped creatures, 1.997
        ("Fortune, Loyal Steed", -1.265),
        # it buys a card, read at the line's own count: .747 logged x 3.435
        ("Gloryheath Lynx", -2.565),
    ],
)
def test_a_price_is_paid_as_often_as_what_it_buys_is_read(name, price):
    """On limited's board of the cards' own counts (G793)."""
    got = _parts(name, COUNTED_BOARDS["limited"])[fm.CREATURES_TAPPED]
    assert got.value == pytest.approx(price, abs=0.005)


@pytest.mark.parametrize("name", ["Giant Beaver", "Stubborn Burrowfiend"])
# invariant: held since prices-1; the helper's cards grew
def test_nobody_pays_more_points_than_the_line_brings(name):
    """Saddle 3 would cost Giant Beaver 2.1 points for a counter worth .56: it is
    saddled only where it pays, so never at more than the counter brings. Nor does
    anybody tap creatures for the two cards Stubborn Burrowfiend mills beside its
    growth."""
    read = vr.card_readout(card(name), LIMITED)
    points = {(o.family, f.part): f for o in read.families for f in o.figures}
    paid = points[fm.PRICES, fm.CREATURES_TAPPED]
    assert paid.value == pytest.approx(-points["boosts", "yours"].value)
    assert asked.CAPPED in paid.words[0]


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # a Food at the opponent's end of turn, by a creature that did not have to block
        ("The Shire", asked.AT_THEIR_END),
        # X artifacts: they do not fight
        ("Secluded Starforge", asked.IDLE_PAYS),
        # one mana of another colour, no net mana: it fixes, and nothing counts that
        ("Scene of the Crime", asked.OPEN),
        # teamwork (CR 702.194a): which creatures would have fought is not read
        ("Murdock's Crusade", asked.FOR_A_CAST),
        # saddled, the flashback it grants costs {0}: no number reads that flashback
        ("Archmage's Newt", asked.OPEN),
        # a creature for each spell cast from the graveyard
        ("Maestros Ascendancy", asked.A_CAST_ALLOWED),
    ],
)
# invariant: held since prices-1
def test_a_price_without_a_figure_says_why(name, word):
    read = vr.card_readout(card(name), LIMITED)
    assert not any(one.family == fm.PRICES for one in read.families)
    (said,) = read.prices
    assert said.endswith(f"({word})")


def test_a_card_that_asks_nothing_has_no_such_row():  # invariant: no price, no row
    assert "prices" not in {
        f.name for f in fm.CARD_FAMILIES if f.row(card("Grizzly Bears"), LIMITED)
    }


def _figure(name: str, family: str, part: str) -> fm.Figure | None:
    read = vr.card_readout(card(name), LIMITED)
    assert not read.errors
    held = {(one.family, f.part): f for one in read.families for f in one.figures}
    return held.get((family, part))


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # a life a mana, 2.84 mana a game: its other half, a pain land, reads the same
        ("Mount Doom", -2.99, -2.7),
        # a life a Treasure, 1.95 Treasures a game
        ("Treasure Dredger", -2.05, -1.85),
        # two life for two mana that only Equipment takes: .03 times a game
        ("Ronin, Shadow Stalker", -0.1, -0.03),
    ],
)
# invariant: held since prices-1
def test_life_for_mana_is_paid_as_often_as_the_mana_is_made(name, low, high):
    assert low < _figure(name, "life", "yours").value < high


@pytest.mark.parametrize(
    ("name", "family", "part"),
    [
        # +2/-2 on a 1/3 that gains nothing by it, a card each time
        ("Ravenous Bloodseeker", "card draw", "yours: cards given up"),
        # 2X mana and the land for X Treasures; mana and a life for one
        ("Treasure Vault", "removal", "yours: paid land"),
        ("Forsworn Paladin", "life", "yours"),
    ],
)
# invariant: held since prices-1
def test_nobody_pays_for_nothing(name, family, part):
    """What the payment buys reads 0 and 0 is the answer: it is not made, and says so."""
    assert _figure(name, family, part) is None
    said = asked.no_figure_says(card(name), LIMITED)
    assert any(asked.NOTHING_BOUGHT in one for one in said)


# invariant: "not paid" must never reach a price that feeds a line of the card itself
def test_a_creature_whose_death_draws_a_card_is_paid_for():
    """High-Society Hunter gives up a creature for a counter on itself (a 5/3 flier), and
    the creature draws a card by its other line, counted at those uses."""
    assert 0.3 < _figure("High-Society Hunter", "removal", "yours: paid").value < 0.37


# invariant: held since prices-1
def test_a_vehicle_woken_by_a_payment_is_paid_for():
    """Capenna Express's Treasure buys what its body counts, a turn without a crew:
    a price with a gain beside it stands, and says what it bought."""
    paid = _figure("Capenna Express", "removal", "yours: paid token")
    assert 0.6 < paid.value < 0.8
    assert "a creature without its crew" in paid.words[0]


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # a card exiled from the hand for each of 1.02 tokens (.95 of them drawn for)
        ("Nexus of Becoming", "card draw", "yours: cards given up", 0.9, 1.03),
        # .27 casts from the graveyard, an artifact or creature each
        ("Wickerfolk Indomitable", "arrivals", "a return's permanents", -0.29, -0.25),
        # .03 saves of a legendary creature in its own sets' decks, the land each time
        ("Plaza of Heroes", fm.PRICES, fm.LAND_EXILED, -0.034, -0.022),
    ],
)
# invariant: held since prices-1
def test_a_card_a_permanent_or_a_land_given_for_it_is_charged(
    name, family, part, low, high
):
    assert low < _figure(name, family, part).value < high


# invariant: held since prices-1
def test_a_vehicles_return_is_paid_for_as_often_as_it_returns():
    """Gastal Thrillroller is no creature as it comes back: its line's discard read 0."""
    thrillroller = card("Gastal Thrillroller")
    (link,) = di.lost_links(thrillroller)
    back = _figure("Gastal Thrillroller", "arrivals", "yours noncreature").value
    assert di.link_lost(thrillroller, link, LIMITED).yours == pytest.approx(
        back, rel=0.1
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # its first cast asks no life; the flashback's .485 casts pay 3 each: 1.46
        ("Deep Analysis", "second cast", FLASHBACK_LIFE, -1.53, -1.39),
        # cast from the hand for {1}{B}: the .328 blitzes pay 2 life each
        ("Tenacious Underdog", "arrivals", "a return's life", -0.72, -0.59),
        # .915 instants and sorceries of its own set's decks while he stays, .4217 of them
        # pay the casualty
        ("Silverquill, the Disputant", "removal", "yours: paid", 0.33, 0.45),
        # .517 first equips and .276 after its creature left, 2 life each; on the base 0
        ("My Precious", "life", "yours", -1.75, -1.43),
        # it comes attached: .513 later equips, 3 life each
        ("Dark Knight's Greatsword", "life", "yours", -1.7, -1.38),
        # .651 first and .384 later, a creature each; on the base .73
        ("Demonmail Hauberk", "removal", "yours: paid", 0.93, 1.14),
        # .873 Treasures of .76 of a mana that has a use, each less the {R} its copy
        # asked (.74 to .3 of a mana by the turn), none where that is more
        ("Goblin Glasswright", "mana", "had a use", 0.1, 0.25),
        # .29 lands by turn 2, 2.3 mana that had a use less the copy's {1}{G} (.74
        # each), .13 on turn 3 (.48) and .08 on turn 4 (.21): .31; on the base 1.21
        ("Studious First-Year", "mana", PREPARED_MANA, 0.27, 0.36),
    ],
)
# invariant: held since prices-1
def test_a_price_stands_on_the_line_that_asks_it(name, family, part, low, high):
    figure = _figure(name, family, part)
    assert figure is not None
    assert low < figure.value < high


# invariant: held since prices-1
def test_the_first_cast_pays_no_flashback_life():
    """CR 702.34a: the flashback cost is paid by the cast from the graveyard alone."""
    assert _figure("Deep Analysis", "life", "yours") is None


@pytest.mark.parametrize(
    ("name", "mana"),
    # a creature in place of {2}{B}{B}, {1}{R}{R}, and of three of the {8}
    [("Flare of Malice", 4), ("Flare of Duplication", 3), ("Abundant Maw", 3)],
)
# invariant: held since prices-1
def test_a_creature_given_in_place_of_mana_is_a_price_and_saves_the_mana(name, mana):
    """CR 118.9: no removal aimed at your own, and nothing on the cast that pays mana;
    the way that gives it (.68 of the seen copies) says what it gives and saves."""
    parts = {
        f.part
        for one in vr.card_readout(card(name), LIMITED).families
        for f in one.figures
        if one.family == "removal"
    }
    assert not parts & {fm.AIMED_AT_YOUR_OWN, "yours: paid"}
    never, give = vr.way_readouts(card(name), LIMITED)
    assert never.gives is None
    assert never.saves is None
    assert give.gives is not None
    assert 0.6 < give.gives.value < 0.75
    assert give.saves is not None
    assert give.saves.unit == fm.MANA_SAVED
    assert give.saves.value == pytest.approx(mana * give.gives.value)


# invariant: held since prices-1
def test_one_cast_pays_one_arm():
    """ "Sacrifice a creature, discard a card, or pay 4 life": the life is charged, so
    no creature is given up beside it."""
    parts = {
        f.part
        for one in vr.card_readout(card("Dusk Mangler"), LIMITED).families
        for f in one.figures
        if one.family == "removal"
    }
    assert parts == {"theirs"}


# invariant: held since prices-1
def test_life_for_what_no_number_reads_is_open():
    read = vr.card_readout(card("Koh, the Face Stealer"), LIMITED)
    assert any(asked.OPEN in word for word in read.prices)


@pytest.mark.parametrize("board", ["limited", "commander", "brawl"])
def test_a_counter_cost_handed_out_is_read_without_a_price(board):
    """Life Matrix: the ability it hands out asks a counter taken off, one leaf."""
    read = vr.card_readout(card("Life Matrix"), BOARDS[board])
    assert not read.errors
    assert not [
        f for one in read.families if one.family == fm.PRICES for f in one.figures
    ]


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # its log (SOS, 15,427 games with one out): .265 more own turns that lose 1 life
        # than without it, in 4.6 own turns out (a painland .59 in 6.2: its colour pays
        # for more than instants and sorceries)
        ("Great Hall of the Biblioplex", -0.3, -0.2),
        # {W} or {B} is free: half of .97 (the ladder's even step)
        ("Haunted Screen", -0.6, -0.38),
        # {C} is free and a deck's other lands make the colour: its log (FIN, 12,704
        # games with one out) has .506 more own turns that lose 1 life than without it
        ("Starting Town", -0.56, -0.45),
    ],
)
def test_life_for_mana_is_paid_only_where_that_mana_is_spent(name, low, high):
    figure = _figure(name, "life", "yours")
    assert figure is not None
    assert low < figure.value < high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # what the Sheep and Elephant bodies are worth (1.29 and 1.41 points)
        ("Bridled Bighorn", -1.33, -1.25),
        ("Autarch Mammoth", -1.45, -1.37),
        # first strike alone (.13 points): the scry beside it does not lift the hold
        ("Trained Arynx", -0.18, -0.09),
    ],
)
def test_a_saddling_is_held_to_the_points_it_brings(name, low, high):
    assert low < sum(f.value for f in _parts(name).values()) < high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # three others there on some turns of each game, asked on every turn they are
        # (.23 uses, .13 when the line was held to one a game), and no more than the .4
        # points bought
        ("Warden of the Inner Sky", -0.48, -0.36),
        # .48 uses, one other, its block alone: in its own set's decks an artifact pays
        # instead on .4 (turn 2) to .75 (turn 5) of those turns
        ("Sunshot Militia", -0.4, -0.26),
        # two others (.34 uses), their block: .75 and .44 of them artifacts there
        ("Adaptive Gemguard", -0.31, -0.2),
        # two others for a copy, their block: .65 instants and sorceries of its own set
        ("Aziza, Mage Tower Captain", -1.5, -1.1),
        ("Raff, Weatherlight Stalwart", -0.7, -0.48),
        # one creature a mana that had a use (.86), its block
        ("Dragonbroods' Relic", -1.1, -0.85),
        # saddle 4, untapped again: half of the 2.04
        ("Unswerving Sloth", -1.15, -0.9),
    ],
)
# invariant: three hands were drawn anew for the sets' own decks, read since the line
# before; what one use does at once moves none of them
def test_others_tapped_cost_what_they_lose_on_the_turns_they_are_there(name, low, high):
    assert low < sum(f.value for f in _parts(name).values()) < high


def _by_option(name: str, family: str) -> list[float]:
    """The sum of ``family``'s figures of ``name``, whatever is chosen first."""
    return [
        sum(
            f.value for one in got.families if one.family == family for f in one.figures
        )
        for got in vr.option_readouts(card(name), LIMITED)
    ]


def test_a_price_stands_under_the_option_that_asks_it():
    # "Remove a counter from a creature you control": the second mode's alone
    whatever, first, second = _by_option("Mister Hyde, Monster Within", fm.PRICES)
    assert (whatever, first) == (0, 0)
    assert -0.64 < second < -0.53


def test_the_option_that_gives_a_creature_reads_it():
    # Dusk Mangler's first way to pay: a creature of yours, .62 of one
    assert 0.55 < _by_option("Dusk Mangler", "removal")[1] < 0.69


def test_one_use_has_one_rate():
    # "Pay 1 life, Sacrifice another creature": the life and the creature, .78 each
    life = _figure("Warren Soultrader", "life", "yours")
    creature = _figure("Warren Soultrader", "removal", "yours: paid")
    assert life is not None
    assert creature is not None
    assert -0.9 < life.value < -0.68
    assert abs(life.value + creature.value) < 0.02


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # three counters on a 1/1: one of them, .45 times x 1.45
        ("Triskelion", -0.71, -0.59),
        # and the counter for mana only where the mana had a use
        ("Crystalline Crawler", -1.4, -1.1),
        # a 0/0 with its counters: the one taken off was on it, and nothing is left
        ("Ulasht, the Hate Seed", -4.6, -3.7),
        # one from each of two creatures
        ("Dyadrine, Synthesis Amalgam", -2.75, -2.2),
    ],
)
def test_a_counter_taken_off_steps_down_from_the_size_it_has(name, low, high):
    assert low < sum(f.value for f in _parts(name).values()) < high


def test_a_counter_of_another_kind_is_no_step_of_size():
    # "enters with two shield counters": no +1/+1 counter is taken off
    assert not _parts("Sanctuary Warden")


def test_a_creature_given_up_is_not_charged_for_its_tap_too():
    # "you may sacrifice a creature that saddled it": the permanent, once
    assert not _parts("The Gitrog, Ravenous Ride")
    assert _figure("The Gitrog, Ravenous Ride", "removal", "yours: paid") is not None


def test_a_blitz_sacrifice_is_not_charged_on_the_cast_from_the_hand():
    assert (
        _figure("Tenacious Underdog", "removal", "yours, if aimed at your own") is None
    )


# invariant: the base adds the counter; a mutation that drops it turns this red
def test_a_counter_taken_off_a_body_with_none_printed_was_on_it():
    # "remove a counter from a creature you control": one size down from one up
    assert -0.57 < sum(f.value for f in _parts("Ray Fillet, Man Ray").values()) < -0.46


# invariant: the base reads no other kind; a mutation that does turns this red
def test_an_incubation_counter_is_no_step_of_size():
    assert not _parts("Drake Hatcher")


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # "Sacrifice another permanent: Attach this Aura to target creature": .18 logged
        # uses a copy, a permanent each; its .815 casts bought one each before the
        # boosts read their counts
        (test_card("Bound by Moonsilver"), 0.17, 0.195),
        # "{1}, Sacrifice this creature: Create a Young Hero Role token": .36 logged uses
        # of its .978 casts
        (test_card("Embereth Veteran"), 0.34, 0.37),
    ],
)
def test_what_a_line_is_paid_with_is_paid_as_often_as_it_bought(card, low, high):
    """A price reads its line's own count where a number of what it buys does, as a
    boost's and an attachment's do (G793)."""
    readout = vr.card_readout(card, COUNTED_BOARDS["limited"])
    paid = [
        figure.value or 0
        for one in readout.families
        if one.family == "removal"
        for figure in one.figures
        if figure.part.startswith("yours: paid")
    ]
    assert low < sum(paid) < high
