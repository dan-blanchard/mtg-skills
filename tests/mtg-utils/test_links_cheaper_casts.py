"""The card's own spell cast cheaper (batch B2 of the road to 90%; decision 155):
at a keyword's other cost, held for its target, by a count of the average deck's play."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_classes, cost_changes, cost_impact
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, cast_again

BOARDS = {"limited": LIMITED, "brawl": BRAWL}
#: sha256 of data/cheaper_casts.json, written by
#: ``impact/cheaper-casts/planner/cheaper_inputs.py`` from its counts, its block
#: ``asked`` by ``impact/mend-reads-2/write_asked.py``, ``by_card`` by
#: ``impact/judged-top-does/write_sneaked_by_card.py``.
SHARES_SHA256 = "35acd14547836ec85a9cb606347f064e7accb2897994fb94409e9c1a400030ae"


def _own_link(name: str) -> cost_changes.CostLink:
    (link,) = [
        link
        for link in cost_changes.card_cost_links(testkit.test_card(name))
        if link.what == "itself"
    ]
    return link


def test_the_counted_shares_are_the_scripts():
    raw = files("mtg_utils").joinpath("data/cheaper_casts.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHARES_SHA256


@pytest.mark.parametrize(
    ("name", "board", "gross", "used"),
    [
        ("Magnificent End", "limited", 1.2614, 0.4615),
        ("Magnificent End", "brawl", 0.8447, 0.3285),
        # in DMU and FDN: 1.1 times the pooled instants and sorceries
        ("Tolarian Terror", "limited", 0.7182, 0.1638),  # from the code
        ("Tolarian Terror", "brawl", 0.5058, 0.1205),
        ("Beastbond Outcaster", "limited", 0.40548, 0.14604),  # from the code
        ("Beastbond Outcaster", "brawl", 0.3157, 0.1148),
        ("Fiery Temper", "limited", 0.625, 0.2253),
        ("Fiery Temper", "brawl", 0.4875, 0.1802),
        ("Raphael's Technique", "limited", 0.2986, 0.0844),
        ("Raphael's Technique", "brawl", 0.1967, 0.0583),
        ("Light Up the Stage", "limited", 0.7851, 0.283),
        ("Light Up the Stage", "brawl", 0.6124, 0.2263),
        ("Brush Off", "limited", 1.0705, 0.3958),
        ("Brush Off", "brawl", 0.7589, 0.2942),
        ("Hollow Marauder", "limited", 0.76106, 0.1669),  # from the code
        ("Hollow Marauder", "brawl", 0.5867, 0.1303),
        ("Witchstalker Frenzy", "limited", 0.9269, 0.3268),
        ("Witchstalker Frenzy", "brawl", 0.6672, 0.2423),
        ("Deem Inferior", "limited", 0.6464, 0.2054),
        ("Deem Inferior", "brawl", 0.4908, 0.1645),
    ],
)
def test_a_cheaper_cast_by_hand(name: str, board: str, gross: float, used: float):
    """Each figure from the board's cast turns, the saved mana's use share and the
    counted share, by arithmetic (``impact/cheaper-casts/planner/hand.py``)."""
    got = cost_impact.mana_saved(testkit.test_card(name), BOARDS[board])
    assert got.own_arrival.value == pytest.approx(gross, abs=2e-4)
    assert got.own_arrival_used.value == pytest.approx(used, abs=2e-4)
    assert got.own_arrival.status == got.own_arrival_used.status == cost_impact.QUICK


@pytest.mark.parametrize(
    ("name", "why"),
    [
        # {2}{B}, sneak {1}{B}: one mana, and the creature returned costs two
        ("Oroku Saki, Shredder Rising", "the returned creature"),
        # {W}, sneak {3}{W}{W}: dearer
        ("Leonardo, Leader in Blue", "a dearer other cost"),
        # {1}{R}, plot {1}{R}
        ("Highway Robbery", "the same cost"),
    ],
)
def test_an_other_cost_that_saves_nothing_answers_zero(name: str, why: str):
    link = _own_link(name)
    assert cost_impact.link_status(link) == cost_impact.NOT_CHEAPER, why
    assert (link.amount or 0) >= 0
    assert (
        cost_impact.mana_saved(testkit.test_card(name), LIMITED).own_arrival.value == 0
    )
    assert cost_impact.NOT_CHEAPER in ability_classes.ZERO_ANSWERS


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("Magnificent End", "Tapped"),
        ("Brush Off", "spell"),
        ("Out of Air", "spell"),
        ("Run Over", "yours"),
        # "attacking or tapped": the first kind of TARGET_KINDS that fits
        ("Dire Downdraft", "Tapped"),
        # "with mana value 1", the one mana-value condition a share was counted on
        ("Roadside Blowout", "Cmc"),
    ],
)
def test_a_target_cuts_kind_has_a_share(name: str, kind: str):
    link = _own_link(name)
    assert link.target_kind == kind
    assert kind in cost_impact.cheaper_casts_input()["target"]


def test_a_target_of_no_counted_kind_keeps_its_word():
    link = replace(_own_link("Magnificent End"), target_kind="")
    assert cost_impact.link_status(link) == cost_impact.OWN_CUT_TARGET


@pytest.mark.parametrize(
    "name",
    [
        # "a creature card with mana value 3 or less": not the counted condition
        "No One Left Behind",
        "Revoke Demise",
        # "targets a spell or ability that targets a creature you control with ..."
        "Not of This World",
    ],
)
def test_a_target_no_share_was_counted_on_reads_nothing(name: str):
    link = _own_link(name)
    assert not link.target_kind
    assert cost_impact.link_status(link) == cost_impact.OWN_CUT_TARGET
    part = cost_impact.mana_saved(testkit.test_card(name), LIMITED).own_arrival
    assert not part.value


def test_an_x_in_the_other_cost_has_no_amount():
    """Madness {X}{R}: the saving is no number the card prints."""
    link = _own_link("Avacyn's Judgment")
    assert cost_impact.link_status(link) == cost_impact.NO_AMOUNT


def test_a_second_cast_takes_no_other_cost():
    """One alternative cost a cast (CR 118.9a): a second cast reads no saving."""
    again = cast_again(LIMITED, 2.0)
    part = cost_impact.own_cut(
        testkit.test_card("Fiery Temper"), _own_link("Fiery Temper"), again
    )
    assert (part.value, part.why) == (0, (cost_impact.OWN_CUT_SECOND_CAST,))


@pytest.mark.parametrize(
    ("name", "count"),
    [
        ("Tolarian Terror", cost_changes.GRAVEYARD_SPELLS),
        ("Hollow Marauder", cost_changes.GRAVEYARD_CREATURES),
        ("Huskburster Swarm", cost_changes.GRAVEYARD_CREATURES),
        # "each permanent card in your graveyard": the creatures alone are carried
        ("Diamond Weapon", cost_changes.GRAVEYARD_CREATURES),
        ("Witchstalker Frenzy", cost_changes.ATTACKING),
        ("Deem Inferior", cost_changes.DRAWN),
        # "for each creature attacking you": your opponents' attackers
        ("Sentry Bot", ""),
        # "each card type among cards in your graveyard": no count carries it
        ("Emrakul, the Promised End", ""),
    ],
)
def test_a_count_of_the_average_decks_play(name: str, count: str):
    assert _own_link(name).board_count == count


def test_a_keywords_row_names_its_unit():
    """Plot's and madness's typed units take the link; sneak keeps the keyword's key."""
    assert _own_link("Beastbond Outcaster").unit == "Beastbond Outcaster|0"
    assert _own_link("Fiery Temper").unit.startswith("Fiery Temper|")
    assert not _own_link("Raphael's Technique").unit


def test_every_other_cost_has_a_counted_share():
    assert set(cost_changes.OTHER_COSTS) == set(
        cost_impact.cheaper_casts_input()["keyword"]
    )
