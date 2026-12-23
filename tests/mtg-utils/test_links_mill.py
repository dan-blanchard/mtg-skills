"""The mill links (``links/mill.py``; ADR-0070's amendment "the mill events", the
owner's decision 76, the coordinator's G255): whose library a card's text mills,
how many cards, and how, as facts read from the typed tree by the shared reads;
on real cards."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import mill as ml
from mtg_utils.testkit import test_card


def _links(name: str) -> tuple[ml.MillLink, ...]:
    return ml.card_mill_links(test_card(name))


def test_a_mill_of_your_own_library():
    """Stitcher's Supplier ("When this creature enters or dies, mill three
    cards"): two abilities, each milling three of your cards (CR 701.17a)."""
    links = _links("Stitcher's Supplier")
    assert [(lk.side, lk.count, lk.how_many, lk.delivery) for lk in links] == [
        ("yours", 3, ml.FIXED, "triggered:enters"),
        ("yours", 3, ml.FIXED, "triggered:dies"),
    ]
    assert {lk.rule for lk in links} == {"701.17a"}


@pytest.mark.parametrize(
    ("name", "side", "one_player", "count"),
    [
        # "each opponent mills two cards": every opponent's library
        ("Overwhelmed Apprentice", "theirs", False, 2),
        # "Target player mills ten cards": one library, which can be yours
        ("Glimpse the Unthinkable", "target_player", True, 10),
        # "Each player mills ten cards"
        ("Breach the Multiverse", "each", False, 10),
        # "that player mills ten cards": the player the equipped creature hit
        ("Sword of Body and Mind", "theirs", True, 10),
        # "defending player mills ten cards" (CR 802.2a: one player)
        ("Nemesis of Reason", "theirs", True, 10),
    ],
)
def test_whose_library_is_read_by_the_shared_reads(name, side, one_player, count):
    (link,) = _links(name)
    assert (link.side, link.one_player, link.count) == (side, one_player, count)


# invariant: these three build no mill link on either tree (Satyr Wayfinder does now, row LR.1)
@pytest.mark.parametrize(
    "name",
    [
        "Millikin",  # "{T}, Mill a card: Add {C}": a mill paid as a cost
        "Scroll Rack",  # phase's ``Mill`` into the hand: no mill (CR 701.17a)
        "Consider",  # surveil is a look and a choice (CR 701.25a)
    ],
)
def test_no_link_for_what_is_not_a_milling_effect(name):
    assert _links(name) == ()


def test_a_mill_whose_cards_are_taken_from_says_so():
    """Dredger's Insight ("mill four cards. You may put an artifact, creature, or
    land card from among the milled cards into your hand": CR 701.17c) carries
    ``then_takes``; Acolyte of Affliction's return reads the whole graveyard."""
    (insight,) = _links("Dredger's Insight")
    assert (insight.count, insight.then_takes) == (4, True)
    (acolyte,) = _links("Acolyte of Affliction")
    assert (acolyte.count, acolyte.then_takes) == (2, False)


@pytest.mark.parametrize(
    ("name", "amounts"),
    [
        ("Dread Summons", [(None, ml.X_AMOUNT)]),  # "Each player mills X cards"
        # "Each opponent mills eight cards. If this spell was kicked, instead each
        # opponent mills half their library, rounded up."
        ("Maddening Cacophony", [(None, ml.HALF), (8, ml.FIXED)]),
        # "you mill X cards, where X is the number of influence counters"
        ("Palantír of Orthanc", [(None, ml.COUNTED)]),
    ],
)
def test_an_amount_that_is_not_printed_says_what_it_is(name, amounts):
    assert [(lk.count, lk.how_many) for lk in _links(name)] == amounts


def test_a_replacement_s_mill_says_so():
    """Life from the Loam's dredge 3 (a replacement of a draw: CR 614.1a, "instead")."""
    (link,) = _links("Life from the Loam")
    assert (link.replacement, link.count, link.side) == (True, 3, "yours")


def test_the_links_carry_the_use_facts():
    """The shared walk fills the use facts by name: Ruin Crab's landfall trigger
    repeats; Syr Konrad's ability is activated, paid {1}{B} each use."""
    (crab,) = _links("Ruin Crab")
    assert (crab.landfall, crab.repeatable) == (True, True)
    (konrad,) = _links("Syr Konrad, the Grim")
    assert (konrad.delivery, konrad.repeatable, konrad.mana_in) == (
        "activated",
        True,
        2,
    )
