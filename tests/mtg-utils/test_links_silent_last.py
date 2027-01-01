"""The second effects nobody read, by who answers for each (ADR-0070's amendment "the
last second effects"): real cards, each at the uses its plain sister is cast."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.answers import typed
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

_THEIRS = "SearchLibrary/theirs"
_YOURS = "GenericEffect/AddStaticMode/yours"


def _learned(card, board):
    return {line.kind: line.amount for line in learned_lines(card, board)}


def _silent(card):
    rows = ac.classify(fm.card_row(card, LIMITED))
    return {name for a in rows for name in a.silent}


@pytest.mark.parametrize(
    ("card", "kind", "limited", "brawl"),
    [
        # an instant or sorcery of mana value 1 is cast .781 / .648 times a seen copy,
        # its Fish promised on .5767 of them
        (test_card("Longstalk Brawl"), "GiftDelivery", 0.450, 0.374),
        # a gifted card and a gifted Treasure are the same drawback (G607): .782 / .613
        # casts, promised on .4576 and .4198
        (test_card("Peerless Recycling"), "GiftDelivery", 0.358, 0.281),
        (test_card("Blooming Blast"), "GiftDelivery", 0.328, 0.257),
        # one search for each creature of theirs it exiles, not one a cast
        (test_card("Path to Exile"), _THEIRS, 0.723, 0.579),
        # one of mana value 3: .763 / .595, a Food on .3189
        (test_card("Nocturnal Hunger"), "GiftDelivery", 0.243, 0.190),
        # two energy a cast, and none of its own abilities spends it
        (test_card("Tune the Narrative"), "energy-left", 1.562, 1.297),
        # three cards of an opponent's library at a creature's arrival
        (test_card("Malboro"), "ExileTop/theirs", 1.815, 1.275),  # from the code
    ],
)
def test_a_second_effect_is_learned_at_its_uses(card, kind, limited, brawl):
    assert _learned(card, LIMITED)[kind] == pytest.approx(limited, abs=0.002)
    assert _learned(card, BRAWL)[kind] == pytest.approx(brawl, abs=0.002)
    assert not _silent(card)


def test_that_many_lands_are_read_as_one():
    card = test_card("Settle the Wreckage")
    assert 0.5 < _learned(card, LIMITED)[_THEIRS] < 0.8
    assert not _silent(card)


@pytest.mark.parametrize(
    "card",
    [
        test_card("Airbending Lesson"),  # the exile is a return: the leave family's
        test_card("Sunfire Torch"),  # "sacrifice Sunfire Torch": its own card
        test_card("Armored Kincaller"),  # a card of your own hand shown
        test_card("Beanstalk Wurm"),  # an extra land play: the mana family's
        # what it takes can't attack or block: the takes' number gains you no body
        test_card("Possession Engine"),
    ],
)
def test_an_effect_another_family_or_a_step_answers(card):
    assert not _silent(card)
    assert not _learned(card, LIMITED)


@pytest.mark.parametrize(
    ("card", "kind"),
    [
        (test_card("Popular Egotist"), "SetTapState/Tap"),
        (test_card("Howlsquad Heavy"), _YOURS),
    ],
)
def test_a_price_on_your_own_creature_is_a_drawback(card, kind):
    lines = [x for x in learned_lines(card, LIMITED) if x.kind == kind]
    assert [x.side for x in lines] == ["drawback"]
    assert lines[0].amount > 0


def test_a_spell_with_flash_under_a_condition_reads_the_condition():
    got = _learned(test_card("Swift Reckoning"), LIMITED)["CastFromZone/flash"]
    # two instants or sorceries in your graveyard, counted by turn (p2-boosts-1): .35
    # where the one condition value read .7 of the cast
    assert 0.18 < got < 0.4


# invariant: a plain kill has no second effect
def test_a_plain_kill_learns_nothing():
    assert not _learned(test_card("Murder"), LIMITED)
    assert not _silent(test_card("Murder"))


def _owner_may_cast(name):
    links = fm.deaths.card_leave_links(test_card(name), None)
    return {link.recast for link in links if link.role == "effect"}


def test_the_leave_link_says_the_owner_may_cast_the_card_again():
    """An airbent card is kept, as a returned one is (CR 701.65a): the fact stands on
    the link, or the exile is Path to Exile's to whoever prices it."""
    assert _owner_may_cast("Airbending Lesson") == {True}
    assert _owner_may_cast("Unsummon") == {False}  # it goes to the hand
    assert _owner_may_cast("Path to Exile") == {False}


@pytest.mark.parametrize("name", ["Longstalk Brawl", "Path to Exile"])
def test_what_an_opponent_gets_stands_on_their_side(name):
    assert {link.side for link in fm.effect_event_links(test_card(name))} == {"theirs"}


# invariant: neither was one of the new kinds on the base
@pytest.mark.parametrize(
    ("card", "kind"),
    [
        (test_card("Emergent Ultimatum"), "CastFromZone/flash"),  # it casts others
        (test_card("Bomat Courier"), "ExileTop/theirs"),  # your own library's top
    ],
)
def test_a_like_effect_is_not_taken_for_a_new_kind(card, kind):
    assert kind not in {n for t in trees_for(card) for u in t.units for n in typed(u)}


# invariant: the base read neither kind at all, so neither was learned there
@pytest.mark.parametrize(
    "card",
    [
        test_card("Arcum Dagsson"),  # "that player" is you: the artifact is the point
        # their cards exiled for you to play by another ability of the card
        test_card("Lobelia, Defender of Bag End"),
    ],
)
def test_a_line_that_is_for_you_learns_no_opponents_part(card):
    assert not {_THEIRS, "ExileTop/theirs"} & set(_learned(card, LIMITED))
