"""Slice open-top-2a: what a line gives the second time it resolves, the spells beside a
creature's own cast, uses the log counted apart (ADR-0070's amendment of the same name).
Each range stands round a figure worked by hand."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import gates, having, holds
from mtg_utils._analysis.links.creature_body import CreatureBody
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]
POINTS, COUNTERS = "yours", "counters placed"


def _figures(name: str, family: str, board: str = "limited") -> dict[str, float]:
    return {
        one.part: one.value
        for read in card_readout(test_card(name), BOARDS[board]).families
        if read.family == family
        for one in read.figures
    }


def test_what_a_line_confers_the_second_time_comes_beside_the_first():
    """ "Can't block" for each creature that comes, 1.06, and "attacks if able" for the
    turn's second, .29: both happen on that one."""
    (events,) = _figures("Sizzling Soloist", "effect events").values()
    assert 1.20 <= events <= 1.45


# invariant: one sentence phase types as several is one event
@pytest.mark.parametrize(
    ("name", "low", "high"), [("Mutable Pupa", 1.2, 1.6), ("Abeyance", 0.6, 0.9)]
)
def test_a_sentence_in_several_parts_is_one_event(name, low, high):
    (events,) = _figures(name, "effect events").values()
    assert low <= events <= high


def test_a_creature_paid_for_that_turn_finds_the_spells_its_mana_leaves():
    """.721 casts by turn x a second spell beside a creature, .34 on turn 5 to .46 on
    turn 8, none while its own four mana are all there is: .267 x 2 counters."""
    got = _figures("Effortless Master", "boosts")
    assert 0.48 <= got[COUNTERS] <= 0.60
    assert 0.65 <= got[POINTS] <= 0.90
    asks = gates.Gate(f"{holds.EVENT}spells", least=2, when=gates.WITH_ITS_CAST)
    at = gates.when(asks, 4, LIMITED, None)
    assert [at(4), at(6) > 0.2] == [0.0, True]


# invariant: a plotted card waits for such a turn, as counted; on limited its own line's
# count is read, on a board that has none the count of the cards that ask
def test_a_plotted_card_waits_for_its_second_spell():
    assert _figures("Loan Shark", "card draw")[POINTS] >= 0.6
    assert _figures("Loan Shark", "card draw", "brawl")[POINTS] >= 0.35


def test_two_sizes_the_log_counted_apart_are_added():
    """{3} on .44 of the copies, .36 points, and {6} on .27, .38: .74."""
    got = _figures("Reptil, Dinomorpher", "boosts")
    assert 0.62 <= got[POINTS] <= 0.86
    assert -1.3 <= got["abilities' mana"] <= -0.85


def test_an_attack_finds_every_attacker_tapped():
    """A counter on each tapped creature as it attacks: .278 attacks x the 2.4 attackers
    one of them sees (its own log: 2.82) = .68; of the mean turn's, .26."""
    got = _figures("Aang, Swift Savior // Aang and La, Ocean's Fury", "boosts")
    assert 0.55 <= got["turned over: counters placed"] <= 0.80
    assert 0.90 <= got["turned over: yours"] <= 1.35


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # 1.393 end steps x 1.75 attackers (its own log: 1.86), no four each time
        (
            "Invasion of Segovia // Caetus, Sea Tyrant of Segovia",
            "turned over: Untap: yours",
            2.0,
            2.9,
        ),
        # .66 casts x the lesser of two and the attackers, 1.46
        ("Fancy Footwork", "Untap: yours", 0.80, 1.10),
    ],
)
def test_up_to_so_many_creatures_are_those_an_attack_tapped(name, part, low, high):
    assert low <= _figures(name, "effect events")[part] <= high


# invariant: lands are tapped for mana, no attack taps them
def test_an_untap_of_lands_asks_no_attack():
    assert (
        1.3 <= _figures("Pore Over the Pages", "effect events")["Untap: yours"] <= 1.6
    )


def test_the_creatures_an_attack_has_tapped():
    """Turn 8: of a turn with an attack 1.76, as one attacker sees them 2.44, no more
    than two 1.46."""
    assert having.tapped_by_your_attack(8) == pytest.approx(1.76, abs=0.02)
    assert having.tapped_by_your_attack(8, itself=True) == pytest.approx(2.44, abs=0.02)
    assert having.tapped_by_your_attack(8, 2) == pytest.approx(1.46, abs=0.02)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .42 of its .51 casts follow At the Door, which made 3.3 Dwarves the turn before
        ("An Unexpected Party // At the Door", 2.3, 3.0),
        # Train Troops' two Knights beside the 2.9 creatures its attack finds
        ("Imodane's Recruiter // Train Troops", 0.31, 0.42),
    ],
)
def test_a_permanent_finds_the_tokens_its_adventure_made(name, low, high):
    assert low <= _figures(name, "boosts")[POINTS] <= high


def test_the_tokens_a_cards_own_payments_set_off_are_there():
    """.52 forages x the other Squirrels: .3 of the average deck's and her own .6 to .75,
    whose Foods her forages took."""
    assert 0.45 <= _figures("Camellia, the Seedmiser", "boosts")[COUNTERS] <= 0.9


def test_what_is_paid_is_what_is_placed():
    """ "Pay life equal to its power. If you do, put that many +1/+1 counters on it":
    .94 payments x a creature's 2.2 power, on both sides of the bargain."""
    placed = _figures("Madame Null, Power Broker", "boosts")
    paid = _figures("Madame Null, Power Broker", "life")[POINTS]
    assert placed[COUNTERS] == pytest.approx(-paid, rel=0.05)
    assert 1.8 <= placed[COUNTERS] <= 2.4
    assert 2.6 <= placed[POINTS] <= 3.5


def test_a_lone_attack_a_chapter_waits_for_is_what_its_line_has_left():
    """Its line's .67 hold chapter III, .40 to .43 (chapter II's .50 a turn on), and the
    lone attacks: .24 to .27 x 3 counters."""
    assert 0.55 <= _figures("The Last Ronin", "boosts")[COUNTERS] <= 0.85


def test_a_locked_door_asks_a_room_of_yours():
    """.74 arrivals x a Room of yours out then, .36 on turn 5 to .51 on turn 8, x a door
    of it still locked."""
    (unlocks,) = _figures("Ghostly Dancers", "effect events").values()
    assert 0.20 <= unlocks <= 0.35


def test_flying_a_sorcery_gives_is_for_the_attack():
    """.49 casts x what an attack with +1/+0 and flying deals more: .9 x 3.2, less the
    .42 x .68 x 2.2 it deals anyway."""
    got = _figures("Honorbound Page // Forum's Favor", "boosts")
    (life,) = (n for part, n in got.items() if "a trick's damage" in part)
    assert 0.8 <= life <= 1.6


# invariant: a raise with no evasion stays on the cell counted for its power
def test_a_sorcerys_raise_alone_keeps_its_cell():
    got = _figures("Compelled Duel", "boosts")
    assert 0.5 <= got["theirs, a trick's damage"] <= 0.9


@pytest.mark.parametrize(
    ("name", "low", "high", "beside"),
    [
        # .95 uses x the turns with an attack x .7 dealt x 2.2 power; indestructible is
        # the protection number's
        ("Lotusguard Disciple", 0.6, 1.2, 0.0),
        # .58 uses x .7 x its own 5 power, the best of its three options alone
        ("Ezrim, Agency Chief", 1.6, 2.6, 0.0),
        # its spells x its own attack rate x .7 x 2; prowess keeps its points
        ("Seeker of the Way", 0.25, 0.6, 0.29),
    ],
)
def test_a_lifelink_an_ability_gives_for_the_turn_is_life(name, low, high, beside):
    got = _figures(name, "boosts")
    assert low <= got["yours, a trick's lifelink"] <= high
    assert got.get(POINTS, 0.0) == pytest.approx(beside, abs=0.06)


def test_toughness_alone_is_worth_the_powers_it_then_survives():
    """Eight points save what the first does 1.6 times on a body of toughness 3 (powers
    3, 4, 5 ... on .21, .07, .03) to 3.3 times on one of 1: 9.7 points x .32 + 1 for
    vigilance."""
    got = _figures("Captain America's Shield", "boosts")
    assert 3.4 <= got[POINTS] <= 6.0


# invariant: a point of toughness beside a point of power keeps its measured step
def test_toughness_beside_power_keeps_its_step():
    alone = [bi.risen(2, "neither", (0, n), "", 7) for n in (1, 3)]
    beside = [bi.risen(2, "neither", (1, n), "", 7) for n in (0, 3)]
    assert alone[0] < alone[1] < 3 * alone[0] * 0.95
    assert beside[1] - beside[0] == pytest.approx(3 * alone[0], rel=0.05)
    # nor does the toughness of a larger boost, on its way to a size a keyword wants
    way = bi.risen(4, "neither", (2, 2), "", 7, keywords=lambda n, _fly: 9.0 * (n == 6))
    assert way == pytest.approx(9 + bp.step_at("yours", "neither", 4, 0, 2, 7))


def test_a_creatures_own_toughness_alone_is_read_so_too():
    """A 2/2 made 2/5: powers of 3, 4 and 5 on .21, .07 and .03 of the creatures, of 2
    on .38: 1.8 times the first point, not three."""
    bears = CreatureBody(creature=True, power=2, toughness=2)
    one, three = (bi.body_risen(bears, (0, n), "", 7) for n in (1, 3))
    assert 1.5 * one <= three <= 1.95 * one
