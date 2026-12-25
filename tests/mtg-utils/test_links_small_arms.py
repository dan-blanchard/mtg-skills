"""The small arms: an effect beside a counted one that had only a word (ADR-0070's
amendment "the small arms beside another effect"). Each range is worked by hand from the
card's text and the number's own inputs; the sums stand in the comments."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _silent(name):
    """The effects of the card nobody answers for."""
    row = fm.card_row(test_card(name), LIMITED)
    assert not row["errors"]
    return {one for a in ac.classify(row) for one in a.silent}


# --- a face-down 2/2 beside a removal or a return -------------------------------------


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # Manifest Dread's 9.02 one mana later: x .90 (the casts of a three-mana spell
        # at the stock of a small body of that turn, 6.26 over 6.95) = 8.1
        ("Unnerving Grasp", 7.7, 8.7),
        ("Under the Skin", 7.7, 8.7),
        # .17 uses of a six-mana ability, a 2/2 of turn 8 to 10 (6.4 x 9.02 / 6.95)
        ("Stay Hidden, Stay Silent", 1.2, 1.7),
    ],
)
def test_a_face_down_body_beside_a_removal_is_yours(name, least, most):
    """CR 701.62a: "manifest dread" is of YOUR library where no other player is named."""
    (link,) = bl.card_made_body_links(test_card(name))
    assert (link.theirs, link.other_player) == (False, False)
    got = mb.made_bodies(test_card(name), LIMITED)
    assert least < got.value < most
    assert got.theirs == 0
    assert "ManifestDread" not in _silent(name)


@pytest.mark.parametrize("name", ["Unwanted Remake", "Reality Shift"])
def test_a_body_its_controller_gets_stays_theirs(name):
    # invariant: the tree names the other player
    got = mb.made_bodies(test_card(name), LIMITED)
    assert got.value == 0
    assert got.theirs < 0


# --- a permanent of yours taken back to your hand -------------------------------------


def test_an_artifact_of_yours_taken_back_is_counted_as_one_aimed_at_your_own():
    """Nobody: the casts of a three-mana creature by turn (.26 on turn 3, .12, .11, .09,
    .08, ...) times the boards with an artifact by then (.13, .19, .24, .27, .29, ...):
    .188. Nobody holds the creature back till an artifact is there."""
    got = nc.permanents_removed(test_card("Nobody"), LIMITED)
    assert 0.17 < got.yours.kinds.artifact + got.yours.creatures.artifact < 0.205
    assert got.theirs.kinds.total == got.theirs.creatures.total == 0
    assert _silent("Nobody") == set()


def test_a_permanent_given_up_as_a_price_is_not_counted_twice():
    # invariant: "you may return another ... If you do": the price's own part holds it
    got = nc.permanents_removed(test_card("Stockpiling Celebrant"), LIMITED)
    assert got.yours.kinds.total == got.yours.creatures.total == 0


# --- the arm that replaces the other --------------------------------------------------


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # .75 uses find a permanent card of 3 or less on .645 of the copies seen (its
        # hand arm's .563 over .873), a Mount is there on .127: at most .082, and the
        # creature cards among them alone are read
        ("Shepherd of the Clouds", 0.04, 0.083),
        # the hand arm's .183 over .532 times the .468 of its casts that sneak: at most
        # .161; the yard's own cards, taken once each, hold it lower
        ("Karai, Future of the Foot", 0.09, 0.162),
    ],
)
def test_the_battlefield_arm_is_its_share_of_the_return(name, least, most):
    """CR 614.6: the replaced move never happens, so the card comes from the yard."""
    (link,) = card_enter_links(test_card(name))
    assert link.from_zone == "graveyard"
    got = ar.arrivals(test_card(name), LIMITED)
    assert least < got.yours_creature.value < most
    assert got.presence.value > 5 * got.yours_creature.value
    assert _silent(name) == set()


def test_a_hero_put_from_the_hand_is_counted_by_its_sets_hands():
    """Origin of the Avengers, chapter II: .70 uses (from turn 3 on), a hand of about
    five cards, .575 of them no land, .302 x .655 of those a Hero under four mana: .57 a
    use, less where the hand is spent: .35."""
    got = ar.arrivals(test_card("Origin of the Avengers"), LIMITED)
    assert 0.29 < got.yours_creature.value < 0.40
    assert _silent("Origin of the Avengers") == set()


def test_one_card_of_each_graveyard():
    """Breach the Multiverse: .526 casts, most on turns 7 to 9, a creature card in .88
    or more of each of the two yards then: .93 (its own ten cards milled left out)."""
    got = ar.arrivals(test_card("Breach the Multiverse"), LIMITED)
    assert 0.88 < got.yours_creature.value < 1.05
    assert _silent("Breach the Multiverse") == set()


def test_a_die_that_returns_the_card_to_hand():
    """Loathsome Troll: half of the rolls (10 to 19 of 20) of the .34 uses its four mana
    has from the graveyard, a twentieth of them the battlefield."""
    got = di.cards_gained(test_card("Loathsome Troll"), LIMITED)
    assert 0.12 < got < 0.20
    assert "Bounce" not in _silent("Loathsome Troll")
