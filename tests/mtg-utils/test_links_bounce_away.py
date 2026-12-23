"""A creature its owner may cast again (ADR-0070's amendment "a creature returned to its
owner's hand"): `impact.kept_away` over `data/bounce_away.json`. Every figure was worked
by hand on the base's code (`impact/bounce-away/hand.txt`)."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path

import pytest

from mtg_utils._analysis.links import families, impact
from mtg_utils._analysis.links.deaths import (
    BAR_NEXT_TURN,
    BAR_SOURCE,
    card_leave_links,
)
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.labels import creature_removals, removes_for_a_row
from mtg_utils.testkit import test_card

FILE = Path(impact.__file__).parents[2] / "data" / "bounce_away.json"
FILE_SHA256 = "5cf819d6dbabb1c759d491b8698242e63369dabbad03cf31ac428033d4faadd1"


@pytest.mark.parametrize(
    ("name", "limited", "brawl", "commander"),
    [
        ("Unsummon", 0.369, 0.288, 0.339),
        ("Man-o'-War", 0.379, 0.287, 0.310),
        ("Tolarian Geyser", 0.376, 0.276, 0.324),
        # every attacker, every creature: each at the same share
        ("Aetherize", 0.434, 0.252, 0.364),
        ("Evacuation", 1.027, 0.466, 2.339),
        # airbend: cast again from exile for {2}, so sooner
        ("Airbending Lesson", 0.302, 0.221, 0.259),
        ("Aang, Swift Savior", 0.310, 0.237, 0.254),
    ],
)
def test_a_creature_its_owner_may_cast_again_counts_the_turns_it_is_away(
    name: str, limited: float, brawl: float, commander: float
) -> None:
    card = test_card(name)
    for board, hand in ((LIMITED, limited), (BRAWL, brawl), (COMMANDER, commander)):
        got = impact.impact(card, board, "theirs")[0]
        assert hand - 0.005 <= got <= hand + 0.005
        assert creature_removals(card, board) == pytest.approx(got)


# invariant: a kill, an exile until the card leaves and a tuck are what they were
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Swords to Plowshares", 0.723, 0.579),
        ("Banisher Priest", 0.529, 0.437),
        ("Banishing Light", 0.698, 0.581),
        ("Griptide", 0.684, 0.474),
    ],
)
def test_what_is_not_given_back_to_be_cast_does_not_move(
    name: str, limited: float, brawl: float
) -> None:
    card = test_card(name)
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        assert impact.impact(card, board, "theirs")[0] == pytest.approx(hand, abs=0.002)


def test_a_bounce_stands_under_an_exile_of_the_same_cost() -> None:
    """The review of `exile-until`, finding 6: Tolarian Geyser stood over Banishing Light."""
    bounce, exile = test_card("Tolarian Geyser"), test_card("Banishing Light")
    for board in (LIMITED, BRAWL, COMMANDER):
        assert creature_removals(bounce, board) < creature_removals(exile, board)


def test_the_removal_row_on_each_board() -> None:
    """A bounce is over a fifth of a plain kill (limited, Brawl) and under half of one
    (Commander) at three mana."""
    card = test_card("Man-o'-War")
    assert removes_for_a_row(card, LIMITED)
    assert removes_for_a_row(card, BRAWL)
    assert not removes_for_a_row(card, COMMANDER)


# invariant: the event "a creature leaves" happens whole, and so does your own side
def test_an_event_and_your_own_side_are_counted_whole() -> None:
    card = test_card("Man-o'-War")
    left = impact.impact(card, LIMITED, "theirs", blinks=True)[0]
    assert left == pytest.approx(0.766, abs=0.001)
    assert impact.impact(test_card("Evacuation"), LIMITED, "yours")[0] > 1


def test_a_later_bounce_keeps_the_creature_away_longer() -> None:
    (link,) = card_leave_links(test_card("Unsummon"))
    early, middle, late = (
        impact._away_until_cast_again(link, turn) for turn in (4, 7, 8)
    )
    assert early is not None
    assert middle is not None
    assert late is not None
    assert early[3] < middle[3] < late[3]


def test_the_registrys_link_row_reads_the_same_share() -> None:
    card = test_card("Man-o'-War")
    (link,) = card_leave_links(card)
    for board, said in ((LIMITED, []), (BRAWL, ["carried"])):
        notes: list[str] = []
        row = families._leave_value(card, link, "theirs", board, notes.append)
        assert row == pytest.approx(impact.impact(card, board, "theirs")[0])
        assert notes == said


def test_the_counts_are_the_pinned_file() -> None:
    assert hashlib.sha256(FILE.read_bytes()).hexdigest() == FILE_SHA256
    away = impact.bounce_away_input()["away"]
    # one round on, about half are back; airbend's owner pays {2}
    assert away["hand"][1][1] == pytest.approx(0.485, abs=0.0005)
    assert away["recast"][1][1] == pytest.approx(0.304, abs=0.0005)


@pytest.mark.parametrize(
    ("name", "airbend"),
    [
        ("Airbending Lesson", True),
        # "its owner may play it" at its own cost: the hand curve, stated
        ("Extraordinary Journey", False),
        # "without paying its mana cost" is in no field of the tree
        ("Release to the Wind", False),
    ],
)
def test_only_airbend_reads_its_own_curve(name: str, *, airbend: bool) -> None:
    card = test_card(name)
    link = next(x for x in card_leave_links(card) if x.recast)
    assert link.recast_paid is airbend
    turn = impact._away_until_cast_again(link, 5)
    assert (
        turn == impact.bounce_away_input()["away"]["recast" if airbend else "hand"][1]
    )
    notes: list[str] = []
    families._leave_value(card, link, "theirs", BRAWL, notes.append)
    assert notes == (["carried"] if airbend else ["stated"])


def test_the_cards_own_static_keeps_what_it_returns_from_being_cast() -> None:
    card = test_card("Llawan, Cephalid Empress")
    (link,) = card_leave_links(card)
    assert link.bar == BAR_SOURCE
    until = impact._away_until_it_leaves(card, LIMITED)
    assert until is not None
    assert impact.kept_away(card, link, LIMITED) > impact.kept_away(
        card, replace(link, bar=""), LIMITED
    )
    notes: list[str] = []
    families._leave_value(card, link, "theirs", LIMITED, notes.append)
    assert notes == ["stated"]


# phase parks "can't cast spells with the same name ... until your next turn"; once it
# types the ban, the hand curve one round later is the reading
@pytest.mark.retirement_canary
def test_a_ban_phase_parks_leaves_the_return_read_whole() -> None:
    card = test_card("Reflector Mage")
    link = next(x for x in card_leave_links(card) if x.to == "hand")
    assert link.bar == BAR_NEXT_TURN
    assert impact.kept_away(card, link, COMMANDER) == 1.0
    notes: list[str] = []
    families._leave_value(card, link, "theirs", LIMITED, notes.append)
    assert notes == ["stated"]
    assert families._leave_inputs(card, link, LIMITED).startswith("stated: its owner")


def test_a_kind_the_count_does_not_hold_is_stated_on_limited() -> None:
    card = test_card("Otawara, Soaring City")
    link = next(x for x in card_leave_links(card) if x.to == "hand")
    notes: list[str] = []
    families._leave_value(card, link, "theirs", LIMITED, notes.append)
    assert notes == ["stated"]
