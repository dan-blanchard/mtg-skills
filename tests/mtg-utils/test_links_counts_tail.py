"""Counts and conditions a file or the card itself answers (slice counts-tail,
ADR-0070's amendment "counts and conditions still unread"): the cards of a graveyard,
lands of a type, the card's own power, attackers, the chosen type, a cut for having a
kind. Real cards through the public entries, in ranges round figures worked by hand."""

from __future__ import annotations

import dataclasses
import hashlib
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import having
from mtg_utils._analysis.links.ability_boost_impact import ability_boosts
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.cost_impact import mana_saved
from mtg_utils._analysis.links.impact import BRAWL, LIMITED


def real_card(name: str) -> dict:
    return testkit.test_card(name)


def _worth(name: str, board) -> float:
    return sum(p.value for p in bi.boosted(real_card(name), board).parts)


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # hand 0.49 and 0.42: +3/+0 on the turns their graveyard holds eight or more
        (
            "Blackbloom Rogue // Blackbloom Bog",
            LIMITED,
            0.142,
            0.176,
        ),  # the step on the same creature, 2026-12-25
        (
            "Blackbloom Rogue // Blackbloom Bog",
            BRAWL,
            0.121,
            0.151,
        ),  # the step on the same creature, 2026-12-25
        # hand 3.27 and 2.93 for its Gates, and its keywords from two of them on
        (
            "Gatebreaker Ram",
            LIMITED,
            1.69,
            1.98,
        ),  # the step on the same creature, 2026-12-25
        # trample on one creature in five (Board.with_counter)
        (
            "Badgermole",
            LIMITED,
            0.235,
            0.392,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_static_reads_the_counted_chance(name, board, low, high):
    assert low < _worth(name, board) < high


def test_a_graveyards_threshold_is_never_worth_more_than_the_boost_always_held():
    card = real_card("Blackbloom Rogue // Blackbloom Bog")
    (link,) = [k for k in card_boost_links(card) if k.conditional]
    assert link.asks == ("graveyard:theirs:all", 8, False)
    always = bi.link_boosted(bi.answered(link), card, LIMITED).value
    assert 0 < bi.link_boosted(link, card, LIMITED).value < always / 5


def test_a_threshold_raises_a_body_of_any_size():
    card = real_card("Nightwhorl Hermit")
    (link,) = [k for k in card_boost_links(card) if k.conditional and k.power]
    always = bi.link_boosted(bi.answered(link), card, LIMITED).value
    assert 0 < bi.link_boosted(link, card, LIMITED).value < always


def test_a_pump_counts_the_permanent_cards_in_your_graveyard():
    card = real_card("Gran Pulse Ochu")
    (link,) = [k for k in card_boost_links(card) if k.power is None]
    assert (link.counts, link.count_per) == ("graveyard:yours:permanent", (1, 1))
    assert 0.2 < sum(p.value for p in ability_boosts(card, LIMITED).parts) < 0.6


def test_scavenge_places_as_many_counters_as_the_cards_own_power():
    """CR 702.97a: equal to the power of the card you exiled (Dreg Mangler, 3/3)."""
    card = real_card("Dreg Mangler")
    (link,) = [k for k in card_boost_links(card) if k.counter]
    assert link.counts == having.OWN_POWER
    three = dataclasses.replace(link, amount="fixed", count=3, counts="")
    assert bi.link_boosted(link, card, LIMITED).value == pytest.approx(
        bi.link_boosted(three, card, LIMITED).value
    )


def test_a_pump_by_its_own_toughness_reads_the_printed_one():
    card = real_card("Armored Armadillo")
    assert bi.stated_amount(having.OWN_TOUGHNESS, card) == 4
    assert (
        0.191 < sum(p.value for p in ability_boosts(card, LIMITED).parts) < 0.459
    )  # the step on the same creature, 2026-12-25


def test_the_attackers_are_counted_and_the_others_are_one_fewer():
    """Turn 5, where any creature attacks (``turn_counts.json``)."""
    some = having.counted(having.ATTACKING, 5)
    others = having.counted(having.OTHER_ATTACKERS, 5)
    mean = sum(n * p for n, p in some)
    assert mean == pytest.approx(having.attackers(5))
    assert sum(n * p for n, p in others) == pytest.approx(mean - 1)
    links = card_boost_links(real_card("Paladin Class"))
    assert having.OTHER_ATTACKERS in {k.counts for k in links}


@pytest.mark.parametrize(
    ("board", "low", "high"),
    # hand 0.047 and 0.012: two mana times the counted chance of a Vehicle (.02 to .04 of
    # turns 4 to 9 in MSH, for .13 to .28 over every set)
    [(LIMITED, 0.042, 0.053), (BRAWL, 0.008, 0.016)],
)
def test_a_cut_for_having_a_kind_reads_the_counted_chance(board, low, high):
    assert low < mana_saved(real_card("Truck Toss"), board).own_arrival.value < high


def test_the_chosen_type_is_a_share_of_the_same_anthem():
    """The mechanics on a real anthem's link, its group narrowed to the chosen type."""
    card = real_card("Glorious Anthem")
    (link,) = card_boost_links(card)
    chosen = dataclasses.replace(link, narrowed=("IsChosenCreatureType",))
    whole = bi.link_boosted(link, card, LIMITED).value
    assert 0.33 * whole < bi.link_boosted(chosen, card, LIMITED).value < 0.45 * whole
    there = bi.link_boosted(chosen, card, BRAWL)
    assert (there.value, there.word) == (0, bi.CHOSEN_UNCOUNTED)


# invariant: a parked X reads nothing, before and after
def test_an_amount_the_parser_left_an_x_stays_unread():
    # invariant: phase parks "cards in its controller's graveyard" as an X, and a word
    # that is not true is worse than a gap
    (part,) = bi.boosted(real_card("Disturbing Conversion"), LIMITED).parts
    assert (part.value, part.word) == (0.0, bi.COUNTED_WORD)


def test_the_graveyard_levels_keep_the_mean_already_pinned():
    """The new file's levels add up to ``graveyard_counts.json``'s means, turn 8."""
    means = {"all": 4.74, "permanent": 2.69, "land": 0.32, "spells": 2.05}
    for kind, mean in means.items():
        levels = having.counted(f"graveyard:yours:{kind}", 8)
        assert sum(p for _n, p in levels) == pytest.approx(1)
        assert sum(n * p for n, p in levels) == pytest.approx(mean, abs=0.01)


@pytest.mark.parametrize(
    ("name", "digest"),
    [
        (
            "graveyard_levels.json",
            "ef869a144ca28863210106fd556335abec96bd98f310006ec419e8c60de1c08b",
        ),
        (
            "kinds_of_land.json",
            "df9ad1d00656751c79ce27af6c1b1ae78245cac6d6501aec308ae3469d3a8ae8",
        ),
    ],
)
def test_the_counted_files_are_the_scripts_byte_for_byte(name, digest):
    path = files("mtg_utils").joinpath(f"data/{name}")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest


def test_counters_by_your_attackers_are_one_walk_never_above_the_same_always_placed():
    card = real_card("Rubblebelt Raiders")
    (link,) = [lk for lk in card_boost_links(card) if lk.counts == having.ATTACKING]
    for board in (LIMITED, BRAWL):
        got = bi.link_boosted(link, card, board).value
        most = bi.link_boosted(bi.at_level(link, 5), card, board).value
        assert 0.5 < got <= most + 1e-9


def test_a_land_types_share_is_limiteds_alone():
    card = real_card("Gatebreaker Ram")
    (link,) = [lk for lk in card_boost_links(card) if lk.counts]
    assert bi.link_boosted(link, card, LIMITED).value > 1
    part = bi.link_boosted(link, card, BRAWL)
    assert (part.value, part.word) == (0, bi.COUNT_KIND)
