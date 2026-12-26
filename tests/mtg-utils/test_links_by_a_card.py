"""The +1/+1 counter an explore, a connive or a Map puts where its card is no land
(CR 701.44a, 701.50a, 111.10s): ``boosts.BY_A_CARD``, ``boost_impact._by_a_card``
(ADR-0070's amendment 'the counter an explore and a connive place')."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._analysis.links.quick_pass import QUICK
from mtg_utils.testkit import test_card

VERBS = ("Explore", "ExploreAll", "Connive")


def _links(name: str) -> list[boosts.BoostLink]:
    """The card's links of a counter by a card, a Map's too."""
    return [
        link
        for link in boosts.card_boost_links(test_card(name))
        if link.verb in VERBS or link.token == "Map"
    ]


def _part(name: str, board) -> bi.Part:
    (link,) = _links(name)
    return bi.link_boosted(link, test_card(name), board)


def test_the_file_is_the_scripts() -> None:
    """``impact/read-tenth-C/rederive/write_input.py``'s output, to the byte."""
    raw = files("mtg_utils.data").joinpath("connive.json").read_bytes()
    digest = "6f981e43edcd25dfa34ec2f5f658485e650c3bf9914c993a72153f243bb03df8"
    assert hashlib.sha256(raw).hexdigest() == digest


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # one counter outright 1.514 points / 0.828 counters (Brawl 1.335 / 0.715),
        # where the card revealed is no land: 1 - 0.425 of them
        (
            "Merfolk Branchwalker",
            (0.871, 0.476),
            (0.768, 0.411),  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        # the same body and turn, a nonland discard counted at the share 0.617
        (
            "Raffine's Informant",
            (0.934, 0.510),
            (0.823, 0.441),  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        # an instant's, on a creature of yours: outright 1.757 / 0.678 (1.004 / 0.388),
        # at the share 0.617
        ("Unstable Experiment", (1.083, 0.418), (0.619, 0.239)),
        # a Map: a turn later, cracked at 0.698, no land at 0.575
        (
            "Waterwind Scout",
            (0.525, 0.319),
            (0.423, 0.249),  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        # a counter that repeats on the card's own body: the uses that place none stay
        # in the walk (thinned uses by hand: 1.101 and 1.135, at 0.95)
        (
            "Hypnotic Grifter",
            (0.491, 0.318),
            (0.522, 0.336),  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        # either player's second spell: .43 of yours and .54 of an opponent's over its
        # turns x .95, at the share 0.617
        (
            "Ledger Shredder",
            (1.111, 0.564),
            (1.013, 0.515),  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_the_counter_is_placed_where_the_card_is_no_land(name, limited, brawl) -> None:
    for board, (points, counters) in ((LIMITED, limited), (BRAWL, brawl)):
        part = _part(name, board)
        assert part.value == pytest.approx(points, rel=0.02)
        assert part.events == pytest.approx(counters, rel=0.03)
        assert part.status == QUICK
        assert bi.NONLAND_SHARE in dict(part.inputs)


def test_two_explores_are_two_chances() -> None:
    """Jadelight Ranger explores, then explores again: one counter at 2 x 0.575 x
    0.425, two at 0.575 squared: 1.15 counters where one explore places 0.575."""
    (link,) = _links("Jadelight Ranger")
    assert link.count == 2
    once = bi.link_boosted(
        boosts.replace(link, count=1), test_card("Jadelight Ranger"), LIMITED
    )
    both = _part("Jadelight Ranger", LIMITED)
    assert both.events == pytest.approx(2 * once.events)
    assert once.value < both.value < 2 * once.value


@pytest.mark.parametrize(
    ("name", "who", "side"),
    [
        ("Merfolk Branchwalker", "self", "yours"),
        ("Unstable Experiment", "one", "yours"),
        # only your creatures attack on your attack (CR 508.1a, road-boost-conditions)
        ("Raffine, Scheming Seer", "one", "yours"),
        ("Glowcap Lantern", "bearer", "yours"),
        ("Hakbal of the Surging Soul", "group", "yours"),
        ("Defossilize", "one", "yours"),  # the creature it returned
        ("Miner's Guidewing", "one", "yours"),  # the step before names the creature
    ],
)
def test_who_takes_the_counter(name, who, side) -> None:
    (link,) = _links(name)
    assert (link.who, link.side, link.counter) == (who, side, "P1P1")


# invariant: read since "a trigger handed to the creature it is on"; this test was not
def test_a_granted_explore_places_its_counter_at_each_attack() -> None:
    """Glowcap Lantern is on a creature for 2.06 own turns after the one it comes on, and
    on that one for .50 of the copies, beside a creature that may attack at once: .42
    attacks a turn, 1.07 explores, .575 of them no land: .62 counters."""
    part = _part("Glowcap Lantern", LIMITED)
    assert 0.59 < part.events < 0.65
    assert part.word == ""


# invariant: the word that test held, for a holder nobody reads yet
def test_a_counter_every_creature_of_yours_is_given_has_its_word() -> None:
    """Mephidross Vampire: each creature you control has "Whenever this creature deals
    damage to a creature, put a +1/+1 counter on this creature"."""
    name = "Mephidross Vampire"
    (link,) = boosts.card_boost_links(test_card(name))
    assert bi.link_boosted(link, test_card(name), LIMITED).word == bi.GRANTED


# invariant: no link on either tree; a Map's row must not take the opponents' Maps
def test_the_map_another_player_gets_is_theirs() -> None:
    assert not _links("Get Lost")


def test_a_replacement_hands_the_counter_on() -> None:
    """Leader, Super-Genius: "instead you draw a card, then that creature connives": the
    counter of that connive is the connive's own. Its combat trigger is one link."""
    name = "Leader, Super-Genius"
    assert len(_links(name)) == 1
    gone = [one.reason for one in boosts.card_left_out(test_card(name))]
    assert boosts.HANDED_ON in gone


def _silent(name: str) -> set[str]:
    row = card_row(test_card(name), LIMITED)
    return {said for ability in ac.classify(row) for said in ability.silent}


def test_a_counter_nobody_reads_opens_its_line() -> None:
    """Topography Tracker's "instead it explores, then it explores again": what the
    replacement adds has no link, so the draw's link no longer answers for it."""
    assert _silent("Topography Tracker") == {"Explore/counter"}


# invariant: a line whose counter has its link stays read, as it was with the draw alone
@pytest.mark.parametrize("name", ["Merfolk Branchwalker", "Raffine's Informant"])
def test_a_counter_with_its_link_is_answered_for(name) -> None:
    assert not _silent(name)


# invariant: a counter placed outright asks for no card, on both trees
def test_a_counter_placed_outright_stays_as_it_was() -> None:
    card = test_card("Afterburner Expert")
    assert bi.boosted(card, LIMITED).yours == pytest.approx(
        2.2547,
        rel=0.001,  # the step on the same creature, 2026-12-25
    )  # from the code
