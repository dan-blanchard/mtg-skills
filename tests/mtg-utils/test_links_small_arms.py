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
from mtg_utils._analysis.links import paid
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]
LEAVE = fm.by_name("leave")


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


def test_the_land_a_bounce_land_returns_is_no_loss():
    # invariant: its mana makes both, and the draw number counts the card back
    removed = nc.permanents_removed(test_card("Arid Archway"), LIMITED)
    assert removed.yours.kinds.total == 0


def test_a_land_returned_each_end_step_is_counted():
    """Zell Dincht: a land each of its .7 delivered copies' three or so end steps."""
    removed = nc.permanents_removed(test_card("Zell Dincht"), LIMITED)
    assert 1.8 < removed.yours.kinds.land < 2.8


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


# --- a sacrifice beside another effect ------------------------------------------------


@pytest.mark.parametrize(
    ("name", "kind", "least", "most"),
    [
        # .78 casts by turn (.12 on 5 and on 6, .10 on 7, .07, .05, .03, .02 ...), no
        # card in hand on .01, .03, .07, .11, .14, .17, .18 of them, an artifact out on
        # half of those boards and more: .023
        ("Vision of Love", "artifact", 0.018, 0.028),
        # the same casts and hands, a land out on nearly every board: .043
        ("Highway Robbery", "land", 0.035, 0.050),
    ],
)
def test_a_permanent_or_a_card_paid_as_the_spell_resolves(name, kind, least, most):
    """ "You may sacrifice an artifact or discard a card. If you do, draw two cards" is
    one price paid one of two ways (CR 118.12), as Demand Answers' additional cost."""
    given = paid.given(test_card(name), LIMITED)
    assert set(given) == {kind}
    assert least < given[kind][0] < most
    assert _silent(name) == set()
    assert di.cards_gained(test_card(name), LIMITED) == pytest.approx(
        di.cards_gained(test_card("Demand Answers"), LIMITED)
    )


@pytest.mark.parametrize("name", ["Cycle of Renewal", "Larval Scoutlander"])
def test_a_land_the_lands_found_are_counted_without_is_no_second_loss(name):
    """ "Sacrifice a land. Search your library for up to two basic land cards": the mana
    number reads one land more, so the land given up is answered and not charged again."""
    assert _silent(name) == set()
    assert not paid.given(test_card(name), LIMITED)


def test_what_an_equipped_creature_gives_up_is_paid_as_often_as_it_kills():
    """Dire Blunderbuss: "you may sacrifice an artifact other than Dire Blunderbuss. When
    you do": .097 kills, .097 artifacts."""
    card = test_card("Dire Flail // Dire Blunderbuss")
    got = {(f.part, f.unit): f.value for f in fm.figures_of(LEAVE, card, LIMITED, None)}
    kills = got["turned over: theirs", fm.CREATURES_REMOVED]
    artifacts = got["turned over: yours: paid artifact", fm.NONCREATURE_REMOVED]
    assert 0.07 < artifacts < 0.12
    assert artifacts == pytest.approx(kills, rel=0.05)
    assert _silent(card["name"]) == set()


def test_a_permanent_an_opponent_gives_to_be_spared_the_life_is_answered():
    """Osseous Sticktwister: the life number reads the three arms of their choice."""
    assert _silent("Osseous Sticktwister") == set()


def test_the_price_an_aura_hands_out_with_its_card_stays_its_own():
    # invariant: "Sacrifice this artifact", an ability handed to artifacts, is no price
    # of the card that hands it out
    assert paid.given(test_card("Senator Peacock"), LIMITED) == {}


# --- an Army or an Incubator of a counted size ----------------------------------------


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # .73 arrivals (.19 on turn 5, .14, .11, .09, .06, .04 ...) x .665 (the payment,
        # and damage to spare), a 1/1 worth 6.4 on turn 5, 5.9, 5.2, 4.7: 2.7
        ("Bolg of the North", 2.2, 3.2),
        # the same arrivals x .95; an opponent's yard holds .7 of them on turn 5, 1.1 on
        # 6, 1.4 on 7, 1.8 on 8, and three milled cards are .16 each one more: an Army of
        # 1.2, 1.5, 1.9, 2.3, at 6.4 to 6.9 points a use: 4.7
        ("The Mouth of Sauron", 4.0, 5.5),
        # .67 casts x .95, 4.7 creatures on both boards on turn 6, 5.2 on 7, 5.6 on 8: a
        # 5/5 a turn later is worth about 12, less the games that end: 6.7
        ("Sunfall", 5.7, 7.6),
    ],
)
def test_a_counted_body_beside_what_it_counts(name, least, most):
    got = mb.made_bodies(test_card(name), LIMITED)
    assert least < got.value < most
    assert got.theirs == 0
    assert _silent(name) == set()


def test_the_army_of_the_killed_creatures_controller_is_theirs():
    """Azog, Moria's Ruin: .86 arrivals x .665, an Army as large as the creature that
    died (2.2 power): 11 to 13 points a use, an opponent's."""
    got = mb.made_bodies(test_card("Azog, Moria's Ruin"), LIMITED)
    assert got.value == 0
    assert -7.8 < got.theirs < -5.8
    assert _silent("Azog, Moria's Ruin") == set()
