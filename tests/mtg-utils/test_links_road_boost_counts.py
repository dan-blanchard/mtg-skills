"""Boosts by a count and by a narrowing, read from counts already held (ADR-0070's
amendment 'boosts by a count and a narrowing'): real cards through the public entry."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts, having, opened
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card

BEAR_SPIDER_WOLF = "Either:Subtype:Bear|Subtype:Spider|Subtype:Wolf"


def _part(name: str, unit: int, board=LIMITED) -> bi.Part:
    parts = bi.boosted(test_card(name), board).parts
    return next(p for p in parts if p.unit.endswith(f"|{unit}"))


def _use(name: str, unit: int, board=LIMITED) -> bi.Part:
    parts = ab.ability_boosts(test_card(name), board).parts
    return next(p for p in parts if p.unit.endswith(f"|{unit}"))


def test_a_choice_of_types_is_its_types_apart() -> None:
    # by hand, turn 6: 1 - (1 - .035861)(1 - .027038)(1 - .083151) = .1399
    there = having.creatures(BEAR_SPIDER_WOLF, 1, LIMITED, 6, out=False, itself=False)
    assert there == pytest.approx(0.1399, abs=0.0005)
    # a choice a file counts as one kind keeps its own count
    assert having.type_arms("Either:Subtype:Goblin|Subtype:Orc") == ()
    assert having.type_arms("Either:Subtype:Equipment|Subtype:Wolf") == ()


def test_a_pick_among_types_is_read_where_one_is_there() -> None:
    got = _part("Mirkwood", 1)
    assert got.status == "quick pass"
    # below a pick of any creature: one of the three is seldom there (# from the code)
    # .184 as if given up the first turn it can be: the counted .24 (data/land_uses.json)
    # x two counters x the .14 of those late turns with one of the three
    assert got.events == pytest.approx(0.067, rel=0.1)


def test_a_share_of_a_choice_of_types_is_their_sum() -> None:
    # by hand, turn 6: .003831 + .005283 + .006723 = .015837
    got = having.creature_share(BEAR_SPIDER_WOLF, 6, LIMITED)
    assert got == pytest.approx(0.015837, abs=0.00001)


def test_each_new_creature_of_four_types_is_counted_by_its_entering() -> None:
    got = _part("Oakhollow Village", 2)
    assert got.status == "quick pass"
    # # from the code
    assert got.events == pytest.approx(0.363, rel=0.1)


def test_the_chosen_colour_is_half_of_your_creatures() -> None:
    card = test_card("Heraldic Banner")
    link = next(lk for lk in boosts.card_boost_links(card) if lk.narrowed)
    whole = bi.link_boosted(bi.replace(link, narrowed=()), card, LIMITED)
    assert _part("Heraldic Banner", 1).value == pytest.approx(whole.value / 2)


def test_a_card_that_brings_its_own_aura_counts_it() -> None:
    # Syr Armont's Role is there beside the average deck's Auras: the anthem over one
    # creature at the least, never over all of them (1.95 # from the code; 1.45 on
    # its Role alone)
    card = test_card("Syr Armont, the Redeemer")
    link = next(lk for lk in boosts.card_boost_links(card) if lk.narrowed)
    whole = bi.link_boosted(bi.replace(link, narrowed=()), card, LIMITED)
    got = _part("Syr Armont, the Redeemer", 1).value
    assert got == pytest.approx(
        1.29, abs=0.1
    )  # the step on the same creature, 2026-12-25
    assert got < whole.value


def test_tapped_creatures_are_your_attackers_of_the_turn() -> None:
    # Augusta 1.32 on the turns with an attack; x the .39 to .59 of turns that have one
    # (wave1-mends)
    got = bi.boosted(
        test_card("Plargg, Dean of Chaos // Augusta, Dean of Order"), LIMITED
    )
    tapped, untapped = (p.value for p in got.parts if p.value)
    assert tapped == pytest.approx(
        0.398, abs=0.06
    )  # the step on the same creature, 2026-12-25
    # her other line, "untapped creatures ... +0/+1", at the rest of them: read since
    # packet-boosts-1 (row R2B.G4)
    assert got.yours == pytest.approx(tapped + untapped, rel=1e-9)
    assert 0 < tapped < untapped


def test_attacking_and_tapped_narrowings_read_the_attackers() -> None:
    got = bi.boosted(test_card("Saryth, the Viper's Fang"), LIMITED).yours
    assert got == pytest.approx(
        0.93, abs=0.08
    )  # the step on the same creature, 2026-12-25


def test_the_rows_of_an_unlock_and_a_chosen_colour_are_on_their_parts() -> None:
    for card in (test_card("Heraldic Banner"), test_card("Caged Sun")):
        parts = bi.boosted(card, LIMITED).parts
        assert any(("R7.2", "quick pass") in p.inputs for p in parts)
    parts = ab.ability_boosts(test_card("Erratic Apparition"), LIMITED).parts
    assert any(("R7.1", "quick pass") in p.inputs for p in parts)


def test_a_doubled_power_is_a_pump_by_its_own_power() -> None:
    # Tifa Lockhart, a 1/2: "double Tifa Lockhart's power" is +1/+0 (CR 701.10b)
    link = next(
        lk for lk in boosts.card_boost_links(test_card("Tifa Lockhart")) if lk.factor
    )
    assert (link.amount, link.counts, link.count_per) == (
        "counted",
        having.OWN_POWER,
        (1, 0),
    )


def test_a_team_doubled_reads_your_average_creatures_power() -> None:
    got = _use("Unnatural Growth", 0)
    assert got.status == "quick pass"
    assert got.value > 0


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_an_eerie_card_is_read_at_its_room_half_too(board) -> None:
    # "whenever you fully unlock a Room": a turn after a counted Room came (row R7.1);
    # ranges # from the code (.064 limited, .060 Brawl)
    card = test_card("Erratic Apparition")
    links = [lk for lk in boosts.card_boost_links(card) if lk.event_row]
    assert boosts.UNLOCKS in {lk.event_row for lk in links}
    parts = [
        p
        for p in ab.ability_boosts(card, board).parts
        if p.status == "quick pass" and p.value > 0
    ]
    assert len(parts) == 2
    assert 0.02 < min(p.value for p in parts) < 0.1


def test_the_two_events_of_an_eerie_line_add() -> None:
    # an enchantment entering and a Room unlocked are two events
    for card, want, life in (
        # counted: an enchantment .740, a Room .039 (worked: Gremlin Tamer)
        (
            test_card("Erratic Apparition"),
            0.2394,
            0.0,
        ),  # the step on the same creature, 2026-12-25
        # counted: an enchantment .740, a Room .039 (worked: Gremlin Tamer)
        (test_card("Cult Healer"), 0.0, 0.512),
        # counted: an enchantment .740, a Room .039 (worked: Gremlin Tamer)
        (test_card("Dashing Bloodsucker"), 0.1177, 0.615),  # from the code
    ):
        got = ab.ability_boosts(card, LIMITED)
        assert got.yours == pytest.approx(want, abs=0.005)
        # its lifelink: .58 uses x .42 attacks x .7 x 3 power (Cult Healer), x 4
        assert got.drained == pytest.approx(life, abs=0.03)


# invariant: the other card this read (War-Trained Slasher) has a figure now
def test_a_line_the_condition_reader_cannot_answer_is_opened() -> None:
    # a doubling of every Dragon, himself one of them: read without him
    assert opened.open_lines(test_card("Thrakkus the Butcher"))


def test_a_back_face_read_by_its_turning_is_not_opened() -> None:
    aang = test_card("Aang, Swift Savior // Aang and La, Ocean's Fury")
    assert not opened.open_lines(aang)
    got = fm.figures_of(fm.by_name("boost"), aang, LIMITED, None)
    turned = {f.part: f.value for f in got}
    # its attack finds itself and the others that attack tapped
    assert 0.42 < turned["turned over: yours"] < 0.70
