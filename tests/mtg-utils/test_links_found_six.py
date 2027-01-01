"""Slice mend-found-six: what a blind check of 600 cards found in six of them (ADR-0070's
amendment of 2027-01-01). Each range stands round a figure worked by hand from the
card's text and its logged casts."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import errs
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.crosswalk.reads import done_either_way, iter_typed_nodes
from mtg_utils._card_ir.trees import trees_for

LIMITED = BOARDS["limited"]


def _figure(card: dict, family: str, part: str = "yours", board=LIMITED) -> float:
    return sum(
        one.value
        for read in card_readout(card, board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


# ── M1: a card of a kind in your graveyard, and an act both arms give ──────────


def test_an_artifact_card_in_the_graveyard_may_be_a_creature():
    """Tune Up: .62 casts, an artifact card of its set's decks there on .4 to .5 of
    them: about .25; the noncreature permanents of every type said .12."""
    tune_up = testkit.test_card("Tune Up")
    assert 0.20 < _figure(tune_up, "arrivals", "yours noncreature") < 0.31


# invariant: a repeated put of the kind was read by it before
def test_a_repeated_put_of_the_kind_stays():
    engine = testkit.test_card("Salvation Engine")
    assert 0.20 < _figure(engine, "arrivals", "yours noncreature") < 0.24


def test_the_card_comes_back_in_both_arms():
    """Brilliance Unleashed returns the artifact card if it is a creature card and
    returns it otherwise too: .61 casts x .5 there x .95 = .29."""
    brilliance = testkit.test_card("Brilliance Unleashed")
    (put,) = card_enter_links(brilliance)
    assert (put.conditional, put.branch) == (False, ())
    assert 0.24 < _figure(brilliance, "arrivals", "yours creature") < 0.33


def _otherwise(name: str) -> list[bool]:
    """``done_either_way`` of each instruction of the card with an "otherwise"."""
    return [
        done_either_way(unit.node, node.effect)
        for tree in trees_for(testkit.test_card(name))
        for unit in tree.units
        for node in iter_typed_nodes(unit.node)
        if isinstance(getattr(node, "effect", None), object)
        and hasattr(getattr(node, "else_ability", None), "effect")
    ]


@pytest.mark.parametrize(
    "name",
    [
        "Bortuk Bonerattle",  # onto the battlefield, otherwise into your hand
        "Flow State",  # one card, or two
        "Accumulate Wisdom",  # one card, or each
        "Check for Traps",  # they lose the life, or you do
    ],
)
def test_another_zone_amount_or_player_is_another_instruction(name):
    assert _otherwise(name)
    assert not any(_otherwise(name))


def test_the_same_instruction_in_both_arms_is_done_either_way():
    assert any(_otherwise("Brilliance Unleashed"))


# ── M3: one {T} a round ────────────────────────────────────────────────────────

BODY = "creature body"


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # 2.51 turns out, 1.77 of them tapped for energy, a tap or a card (its log); what
        # is left of 1.79 crewed turns is .74, at 3.2 points each: 2.4
        ("Bespoke Battlewagon", 1.8, 3.0),
        # 2.43 of 3.31 turns exile two cards; .84 of 2.84 crewed turns at 2.1: 1.8
        ("Unlicensed Hearse", 1.2, 2.3),
        # 1.23 of 3.45 turns make a mana that had a use; 2.2 of 3.03 at 1.9: 4.1
        ("Veloheart Bike", 3.4, 4.8),
        # 1.12 of 2.55 turns hand out its lifelink; 1.4 of 2.1 crewed turns at 3.6: 5.1
        ("Apocalypse Runner", 4.2, 6.0),
    ],
)
def test_a_vehicle_tapped_for_itself_is_not_crewed_that_turn(name, low, high):
    vehicle = testkit.test_card(name)
    assert low < _figure(vehicle, BODY) < high
    assert errs.of_its_taps(vehicle) == (errs.A_TAP_TAKEN_OFF,)


def _body_words(name: str) -> str:
    (figure,) = (
        one
        for read in card_readout(testkit.test_card(name), LIMITED).families
        if read.family == BODY
        for one in read.figures
        if one.part == "yours"
    )
    return "; ".join(figure.words)


def test_a_vehicle_with_vigilance_keeps_its_turns():
    """Cargo Ship attacks untapped and pays {T} after: 11.3 as it was, and the block it
    then misses is said."""
    ship = testkit.test_card("Cargo Ship")
    assert 10.8 < _figure(ship, BODY) < 11.8
    assert errs.ITS_TAPS.why in _body_words("Cargo Ship")


# invariant: a Vehicle with no {T} of its own is no other than it was
def test_a_vehicle_without_a_tap_of_its_own_stays():
    copter = testkit.test_card("Smuggler's Copter")
    assert errs.of_its_taps(copter) == ()


def test_a_creature_with_a_tap_of_its_own_keeps_its_figure_and_says_so():
    """Raft Security Officer taps for its own ability on 1.73 turns: 11.8 points, its
    whole body's, and the word which way that errs."""
    officer = testkit.test_card("Raft Security Officer")
    assert 11.3 < _figure(officer, BODY) < 12.3
    assert "HIGH (CR 107.5)" in _body_words("Raft Security Officer")


# invariant: what gives itself up is tapped for no later turn, and no {T} says nothing
@pytest.mark.parametrize("name", ["Gingerbrute", "Grizzly Bears"])
def test_no_word_where_no_turn_is_lost_to_a_tap(name):
    assert errs.ITS_TAPS.why not in _body_words(name)
