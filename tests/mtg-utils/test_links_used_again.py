"""Cards used again, counted mills and two lines another number carries (ADR-0070's
amendment "spells cast from a graveyard, counted mills"): each figure through the
public entry on real cards, inside a range around a value worked by hand."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import arrivals_impact, arriving_bodies, families
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._analysis.links.mill_impact import COUNTED_AMOUNT, cards_milled
from mtg_utils.testkit import test_card


def _subs(record: dict) -> set[str]:
    return {a.group for a in ac.classify(families.card_row(record, LIMITED))}


def _class(record: dict) -> str:
    return ac.card_class(ac.classify(families.card_row(record, LIMITED)))


# by hand: the share of seen copies cast (0.838 at three mana, 0.594 at six on limited;
# 0.654 and 0.425 on Brawl) x the chance the graveyard it names holds an instant or
# sorcery as that turn starts (Quistis "a graveyard": yours and each opponent's;
# Waverider yours, its bound of 4 unread) x 0.95 delivered x 0.5 this turn, 0.75 free
@pytest.mark.parametrize(
    ("name", "board", "cards"),
    [
        ("Quistis Trepe", LIMITED, 0.216),
        ("Quistis Trepe", BRAWL, 0.143),
        ("Daring Waverider", LIMITED, 0.287),
        ("Daring Waverider", BRAWL, 0.189),
    ],
)
def test_a_spell_cast_from_a_graveyard_is_a_card_gained(name, board, cards):
    got = di.cards_gained(test_card(name), board)
    assert cards - 0.005 < got < cards + 0.005
    # never above the card returned to the hand, which waits for any later turn
    assert got < di.cards_gained(test_card("Archaeomancer"), board)


def test_a_free_cast_saves_its_mana_beside_the_card():
    # by hand: 0.287 casts x 2.35, the mean of the spells at mana value 4 or less (2.70
    # without the bound: 0.77)
    assert 0.65 < di.free_mana(test_card("Daring Waverider"), LIMITED) < 0.70
    # Quistis's spell is paid for
    assert di.free_mana(test_card("Quistis Trepe"), LIMITED) == 0


# by hand: the front's loot alone (0.188); the -3 is on a planeswalker
def test_a_cast_on_a_planeswalker_behind_reads_once_he_has_turned():
    card = test_card("Jace, Vryn's Prodigy")
    assert 0.183 < di.cards_gained(card, LIMITED) < 0.193
    row = families.card_row(card, LIMITED)
    assert not [u for u in row["units"] if u.get("open") and not row["errors"]]


# invariant: a creature card (Zul Ashur) and an exiled spell its owner casts (Spell
# Queller) are not this kind, before and after
@pytest.mark.parametrize("name", ["Zul Ashur, Lich Lord", "Spell Queller"])
def test_other_casts_from_a_zone_are_no_card_gained(name):
    assert not [x for x in card_draw_links(test_card(name)) if x.route == "play"]


# by hand: uses over a game (0.48, 0.81, 0.79, 0.69 a seen copy) x one defender, its
# printed power 1, 5.3 lands, 3.3 cards in one opponent's graveyard
@pytest.mark.parametrize(
    ("name", "side", "low", "high"),
    [
        ("Coral Colony", "theirs", 0.42, 0.54),
        ("Veteran Ice Climber", "theirs", 0.72, 0.9),
        ("Lasyd Prowler", "yours", 3.6, 4.7),
        ("Riverchurn Monument", "theirs", 2.0, 2.6),
    ],
)
def test_a_counted_mill_reads_the_count_carried(name, side, low, high):
    got = cards_milled(test_card(name), LIMITED)
    assert low < getattr(got, side) < high
    assert getattr(got, f"{side}_status") == families.QUICK


# invariant: a life total is no "that many" (row CM.1 reads Lessons as ONE)
def test_a_count_nobody_carries_stays_unsized():
    got = cards_milled(test_card("Space-Time Anomaly"), LIMITED)
    assert got.theirs == 0
    assert COUNTED_AMOUNT in {word for word, _side in got.left}


def test_the_return_of_the_exiled_card_is_the_removals():
    want = f"{ac.EXILE_ENDS} {ac.filed_name(ac.EXILE_ENDS)}"
    for name in ("Journey to Nowhere", "Fiend Hunter"):
        assert want in _subs(test_card(name))
        assert _class(test_card(name)).startswith("covered")


# invariant: Fear of Abduction's removal does not read that the card comes back
def test_a_return_the_removal_does_not_read_is_no_end_of_its_exile():
    assert f"{ac.EXILE_ENDS} {ac.filed_name(ac.EXILE_ENDS)}" not in _subs(
        test_card("Fear of Abduction")
    )
    # the creature its own cost exiled comes back to your hand: a card, by the draws
    assert _class(test_card("Fear of Abduction")) == "covered"


# invariant: what the Geistcatcher exiles is what you sacrificed, so no removal's
# link says it ends when the card leaves
def test_a_return_of_your_own_cards_is_not_the_removals():
    assert f"{ac.EXILE_ENDS} {ac.filed_name(ac.EXILE_ENDS)}" not in _subs(
        test_card("Prowling Geistcatcher")
    )
    assert _class(test_card("Prowling Geistcatcher")) == "partly"


def test_a_creature_its_aura_turns_into_a_treasure_is_the_removals():
    assert _class(test_card("Minimus Containment")).startswith("covered")
    # the removal number counts it on the static's own line (removal leftovers,
    # reading 2), so the line is no longer counted elsewhere
    assert _subs(test_card("Minimus Containment")) == {"A"}


# by hand: one return at the counted "paid" share (0.838) of the leaving copies that
# have the mana by the turn after they leave: 0.268 / 0.158 at four mana
@pytest.mark.parametrize(
    ("name", "board", "returns", "points"),
    [
        ("Hundred-Battle Veteran", LIMITED, 0.268, 2.67),
        ("Hundred-Battle Veteran", BRAWL, 0.158, 1.55),  # the curve by size, 2026-12-24
        ("Wickerfolk Indomitable", LIMITED, 0.268, 2.98),
        ("Tenacious Underdog", LIMITED, 0.327, 1.486),
        # its condition ("a non-Zombie creature died this turn") holds 0.7
        ("Undead Sprinter", LIMITED, 0.229, 2.30),  # the curve by size, 2026-12-24
        ("Undead Sprinter", BRAWL, 0.183, 1.883),  # the curve by size, 2026-12-24
    ],
)
def test_a_card_cast_from_its_graveyard_arrives_again(name, board, returns, points):
    got = arriving_bodies.arrivals(test_card(name), board)
    assert returns - 0.005 < got.yours_creature.value < returns + 0.005
    assert points - 0.05 < got.presence.value < points + 0.05


def test_the_extra_cost_of_a_return_is_its_price():
    cards, life, word = arriving_bodies.price(
        test_card("Rona, Sheoldred's Faithful"), LIMITED
    )
    assert 0.53 < cards < 0.55
    assert not life
    assert not word
    cards, life, word = arriving_bodies.price(
        test_card("Wickerfolk Indomitable"), LIMITED
    )
    assert 0.53 < life < 0.55
    assert not cards
    assert word == arriving_bodies.GIVES_PERMANENT


# invariant: cards exiled from the graveyard are a price nobody counts, a bestow
# cast is no creature arriving, and a cast from exile is no cast from the graveyard
@pytest.mark.parametrize(
    "name", ["Demilich", "Detective's Phoenix", "Khan, Vengeful Heart"]
)
def test_an_uncounted_cast_from_the_graveyard_is_no_return(name):
    links = card_enter_links(test_card(name))
    assert not [x for x in links if x.route == "cast"]


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Agency Outfitter", arrivals_impact.NAMED_COPY),
        ("Say Its Name", arrivals_impact.NAMED_COPY),
        ("Loxodon Smiter", arrivals_impact.ITS_DISCARD),
    ],
)
def test_a_put_nobody_counts_says_what_is_uncounted(name, word):
    card = test_card(name)
    (link,) = card_enter_links(card)
    assert arrivals_impact.left_word(link) == word
    assert arrivals_impact.arrivals(card, LIMITED).yours_creature.value == 0


def test_a_condition_a_file_counts_is_read_from_it():
    """Gravecrawler asks a Zombie: the counted chance (``having``), never the pooled
    condition value (0.24 returns)."""
    got = arriving_bodies.arrivals(test_card("Gravecrawler"), LIMITED)
    assert 0.046 < got.yours_creature.value < 0.056


def test_a_free_cast_under_a_bound_nobody_reads_saves_no_mana():
    """The bound is the X its caster pays."""
    assert di.free_mana(test_card("Finale of Promise"), LIMITED) == 0


# by hand: 1.76 points with its first turn's rent halved as it enters tapped (2.33 as
# if it entered untapped)
def test_a_return_that_enters_tapped_loses_part_of_its_first_turn():
    got = arriving_bodies.arrivals(test_card("Ebondeath, Dracolich"), LIMITED)
    assert 2.13 < got.presence.value < 2.26  # the curve by size, 2026-12-24


# by hand: the mana of each return at the cast's cost, times the returns: Gravecrawler's
# condition is counted (0.020), Undead Sprinter's holds the pooled 0.7 (0.191; 0.27
# without it)
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [("Gravecrawler", 0.018, 0.022), ("Undead Sprinter", 0.185, 0.197)],
)
def test_the_mana_of_a_return_is_asked_only_as_far_as_it_is_made(name, low, high):
    mana, cards = arriving_bodies.asked(test_card(name), LIMITED)
    assert low < mana < high
    assert not cards
