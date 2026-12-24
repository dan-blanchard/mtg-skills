"""A spell that takes only a small creature is held until a small one is there (ADR-0070's
amendment "a small removal spell is held for its size"; ``data/general_inputs.json``'s
``waits_for_its_size``): the removal number of real cards against hand figures. A copy
seen = the share of such cards cast x the kill level x the chance a creature so small
stands there x the counted factor, the first three from the board's own tables."""

import dataclasses

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    _figure,
    card_per_use,
    impact,
)
from mtg_utils.testkit import test_card

#: How a figure may stand off its hand value; the plain reading is .13 to .15 below.
WITHIN = 0.01


def _creature_link(name: str):
    """The card's first link that takes a creature by damage or -N/-N."""
    return next(
        link
        for link in card_leave_links(test_card(name))
        if link.creature and link.route in ("damage", "shrink")
    )


# the chance one stands there: .742 at .54 of creatures of toughness 2 or less
@pytest.mark.parametrize(
    ("name", "hand"),
    [
        ("Shock", 0.7808 * 0.915 * 0.7422 * 1.15),
        ("Winter's Intervention", 0.7823 * 0.915 * 0.7422 * 1.15),
        ("Tome Blast", 0.7823 * 0.915 * 0.7422 * 1.15),
        ("Stab", 0.7905 * 0.915 * 0.7422 * 1.13),
        ("Savor", 0.7891 * 0.915 * 0.7422 * 1.13),
    ],
)
def test_a_spell_of_size_two_takes_what_was_counted(name, hand):
    """.610, .611, .611, .607 and .606 creatures a copy seen, where the plain chance
    gives .530 to .537."""
    got = impact(test_card(name), LIMITED, "theirs")[0]
    assert got == pytest.approx(hand, rel=WITHIN)


def test_the_factor_is_on_the_chance_that_one_is_there():
    """A cast of Shock takes .781 creatures (.915 x .742 x 1.15): on the share of ONE
    creature (.54 x 1.15 = .621) it would be .734, and the count is .80."""
    link = _creature_link("Shock")
    a_cast = card_per_use(test_card("Shock"), link, LIMITED, "theirs")
    assert a_cast == pytest.approx(0.915 * 0.7422 * 1.15, rel=WITHIN)


def test_a_chance_is_never_above_one():
    """Were nine creatures in ten of toughness 2 or less, one would be there on more than
    .95 of the casts: times 1.15 it is held at 1, and a cast takes the kill level."""
    small = dataclasses.replace(LIMITED, toughness_at_most=(0.0, 0.5, 0.9, 1.0))
    a_cast = card_per_use(test_card("Shock"), _creature_link("Shock"), small, "theirs")
    assert a_cast == pytest.approx(LIMITED.kill_level)


@pytest.mark.parametrize(
    "name",
    [
        "Sonic Shrieker",  # an enters trigger
        "Prodigal Sorcerer",  # an ability used again and again
        "Lightning Strike",  # a size of 3
        "Burst Lightning",  # 4 instead, kicked
        "Collective Brutality",  # a mode
        "Helicarrier Strike",  # an attacking or blocking creature
        "Righteous Blow",  # the same, and nothing beside
        "Twin Bolt",  # divided
        "Dual Shot",  # to each of two
        "Retribution",  # on the one of two targets its player keeps
        "Turn // Burn",  # one half of two
        "Bonecrusher Giant",  # an adventure
        "Guerrilla Tactics",  # a second removal, as it is discarded
        "Blooming Blast",  # a gift may be promised: two ways to cast it
        "Desert's Due",  # its size grows by your Deserts
        "Lethal Exploit",  # and by your modified creatures
        "Photon Blast Barrage",  # copied X times
        "Grapeshot",  # storm: copied for each spell before it
        "Flowstone Infusion",  # +2/-2: a trick too
    ],
)
def test_what_was_left_out_of_the_count_reads_no_factor(name):
    card = test_card(name)
    counted = im.held_for_its_size(card, _creature_link(name))
    # a size of 3 is of the kind, and has no figure
    assert not counted or name == "Lightning Strike"
    assert not counted or im.size_wait_read(_creature_link(name), LIMITED) == (
        1.0,
        False,
    )


# invariant: an enters trigger, a size of 3 and an "instead" keep the reading they had
@pytest.mark.parametrize(
    ("name", "hand"),
    [
        ("Sonic Shrieker", 0.7446 * 0.915 * 0.7422),
        ("Lightning Strike", 0.7823 * 0.915 * 0.9101),
    ],
)
def test_a_kill_outside_the_count_keeps_its_figure(name, hand):
    got = impact(test_card(name), LIMITED, "theirs")[0]
    assert got == pytest.approx(hand, rel=WITHIN)


# invariant: nobody counted Brawl or Commander, so nothing moves there
@pytest.mark.parametrize("board", [BRAWL, COMMANDER], ids=lambda b: b.name)
def test_brawl_and_commander_keep_the_plain_chance(board):
    link = _creature_link("Shock")
    there = board.timed_takes(
        (("theirs", board.players("theirs")),), board.toughness_at_most[2], 1
    )
    a_cast = card_per_use(test_card("Shock"), link, board, "theirs")
    assert a_cast == pytest.approx(board.kill_level * there)


# invariant: your own creatures are no target it waits for
def test_your_own_creatures_side_reads_no_factor():
    link = _creature_link("Shock")
    there = LIMITED.timed_takes((("yours", 1),), LIMITED.toughness_at_most[2], 1)
    a_cast = card_per_use(test_card("Shock"), link, LIMITED, "yours")
    assert a_cast == pytest.approx(there)


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        ("Playful Shove", 0.7823 * 0.915 * 0.4667 * 1.15),
        ("Locust Spray", 0.7905 * 0.915 * 0.4667 * 1.13),
    ],
)
def test_a_size_of_one_reads_the_next_sizes_figure_as_a_quick_pass(name, hand):
    """.384 and .382 creatures a copy seen (.334 and .338 before); the few cards counted
    took 1.22 and 1.39 of the number, so it reads low. Marked in the registry."""
    card = test_card(name)
    assert impact(card, LIMITED, "theirs")[0] == pytest.approx(hand, rel=WITHIN)
    got = fm.card_row(card, board=LIMITED)
    read = [
        link["input"]
        for unit in got["units"]
        for link in unit["links"]
        if link["family"] == "leave" and link["value"]
    ]
    assert qp.QUICK in read
    row = qp.row(fm.SMALLEST_ROW)
    assert qp.word_of(row)
    assert row["direction"] == "low"


# invariant: a size of 2 is counted, no quick pass
def test_a_size_of_two_is_no_quick_reading():
    assert im.size_wait_read(_creature_link("Shock"), LIMITED) == (1.15, False)


def test_the_input_is_the_recounts():
    """Two figures and what they are of: 1.154 on nine damage spells and 1.133 on three of
    -2/-2, over the plain kill spells' own 1.016."""
    held = _figure("waits_for_its_size")
    two = {route: sizes["2"] for route, sizes in held["by_route"].items()}
    assert {route: (one["value"], one["cards"]) for route, one in two.items()} == {
        "damage": (1.15, 9),
        "shrink": (1.13, 3),
    }
    for one in two.values():
        over = one["kills_a_cast"] / one["number_a_cast"] / 1.0157
        assert one["value"] == pytest.approx(over, abs=0.02)
    assert held["boards"]["limited"] == "measured"
    assert {held["boards"][b.name] for b in (BRAWL, COMMANDER)} == {"not counted"}
