"""A token maker that cannot repeat does not repeat (ADR-0070's amendment "the
token count, slice 4").

The token count (``impact.bodies``) holds no maker to one use for a reason the
owner ruled out (an unrated event, a card's own limit, a condition). These
tests are of the other kind: a use that CANNOT happen twice, because it ends
the card. Each reads the public entry ``impact.bodies(card, board)`` on the
three boards, inside a two-sided range around a hand value worked from the
card's text and the board's inputs: the one condition value 0.70
(``Board.conditional``) times the share of the games a one-shot of the card
goes off in (a one-shot at the first upkeep after each copy arrives, by
arrival, reach and stay, as ``test_links_one_off_timing`` pins it for Thopter
Assembly: 0.3116 limited, 0.5076 Brawl, 0.5476 (before the hold's level; repinned after slice H) Commander; a two-mana
enchantment's 0.6228, 0.6388, 0.6689 (before the hold's level; repinned after slice H); a land's share of copies played,
0.7955, 0.8726, 0.8905).
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import deaths, impact
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

WITHIN = 2e-3
BOARDS = (impact.LIMITED, impact.BRAWL, impact.COMMANDER)


@pytest.mark.parametrize(
    ("name", "count", "shares"),
    [
        # "At the beginning of your upkeep, if you control no Thopters other
        # than this creature, return this creature to its owner's hand and
        # create five 1/1 colorless Thopter artifact creature tokens with
        # flying." Five at the condition value, once, at its first upkeep
        # after each copy arrives: Commander 5 x 0.70 x 0.5476 (before the hold's level; repinned after slice H) = 1.917 (it
        # read 4.899, every upkeep at the value).
        (
            "Thopter Assembly",
            5,
            (0.3182, 0.2824, 0.345),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # "At the beginning of your upkeep, if you control ten or more snow
        # permanents, sacrifice Marit Lage's Slumber. If you do, create Marit
        # Lage": one Marit Lage, Commander 0.70 x 0.6689 (before the hold's level; repinned after slice H) = 0.468 (it read
        # 2.196, more than the one its text can make).
        (
            "Marit Lage's Slumber",
            1,
            (0.6228, 0.580, 0.623),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # "When Dark Depths has no ice counters on it, sacrifice it. If you
        # do, create Marit Lage": Commander 0.70 x 0.8905 = 0.623 (it read
        # 1.493).
        (
            "Dark Depths",
            1,
            (0.7955, 0.8648, 0.8905),
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_a_use_that_ends_its_card_does_not_repeat(name, count, shares):
    """Every resolution that makes the tokens ends the card (returned to its
    owner's hand, or sacrificed: CR 701.21a, "its controller moves it from the
    battlefield directly to its owner's graveyard"), under the one condition
    the whole ability is under (CR 603.4), so the link is a one-shot, as the
    removal links read the same ability (``deaths.goes_once_with_its_card``)."""
    card = test_card(name)
    (link,) = card_body_links(card)
    assert not link.repeatable
    for board, share in zip(BOARDS, shares, strict=True):
        hand = count * 0.70 * share
        assert impact.bodies(card, board) == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize("name", ["Stensia Uprising", "Tellah, Great Sage"])
def test_a_removal_that_is_a_later_step_does_not_end_the_maker(name):
    """Stensia Uprising: "create a 1/1 red Human creature token. Then if you
    control exactly thirteen permanents, you may sacrifice this enchantment";
    Tellah, Great Sage: "create a 1/1 colorless Hero creature token. (…) If
    eight or more mana was spent to cast that spell, sacrifice Tellah". The
    token comes on every use and the removal only on some, so the maker
    repeats."""
    (link,) = card_body_links(test_card(name))
    assert link.repeatable


def test_the_removal_links_and_the_token_links_read_one_rule():
    """The token link of Thopter Assembly's upkeep trigger and its leave link
    of the card itself (the return to its owner's hand) go off once by the one
    read, ``deaths.goes_once_with_its_card``."""
    card = test_card("Thopter Assembly")
    (tree,) = trees_for(card)
    (unit,) = [u for u in tree.units if u.trigger_event == "phase"]
    nodes = [node for _c, node in deaths.instructions(unit.effects)]
    made = [n for n in nodes if deaths.makes_creature_tokens(tree, unit, n)]
    assert made
    assert all(
        deaths.goes_once_with_its_card(tree, unit, node, tied=True) for node in made
    )
    own = [link for link in deaths.card_leave_links(card) if link.whose == "self"]
    assert own
    assert not any(link.repeatable for link in own)


# ── 2. a trigger the rules let fire once a copy ───────────────────────────────
# A one-shot is counted in the share of seen copies cast (``impact.cast_by`` on
# the Commander board, by arrival class and mana value: a creature of 2 0.91892,
# of 4 0.88311, of 5 0.85985, of 10 0.82480; another permanent of 4 0.83404, of
# 5 0.83370, of 7 or more 0.78460). A Room is read at the mana value its card
# record holds, its two doors' together, the arrival the other numbers read
# for it too.


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # "When you cast this spell, create a 10/10 colorless Eldrazi creature
        # token." (CR 601.2i): 1 x 0.82480 (it read 1.065, at a stated rate)
        ("Desolation Twin", 0.4548),  # repinned: hold's level (slice H)
        # "When you cast this spell, create three 0/1 colorless Eldrazi Spawn
        # creature tokens": 3 x 0.85985 (it read 3.617)
        ("Spawn-Gang Commander", 1.7475),  # repinned: hold's level (slice H)
        # "When this creature is turned face up, create four 1/1 green
        # Saproling creature tokens" (CR 702.37e): 4 x 0.88311 (5.156)
        ("Thelonite Hermit", 2.5075),  # repinned: hold's level (slice H)
        # "When this creature is turned face up, create two tapped 1/1 white
        # Dog creature tokens" (CR 702.168d): 2 x 0.91892 (2.844)
        ("Dog Walker", 1.5456),  # repinned: hold's level (slice H)
        # "When you unlock this door, create three 1/1 red Devil creature
        # tokens" (CR 709.5e, 709.5h), by its doors: on the casts that open the
        # Corridor and the turns its price is paid after the Pit's
        ("Spiked Corridor // Torture Pit", 1.9359),
        # "When a spell or ability an opponent controls causes you to discard
        # this card, create four 1/1 colorless Gnome artifact creature
        # tokens" (CR 701.9a): 4 x 0.83404 (6.815)
        ("Metrognome", 2.5812),  # repinned: hold's level (slice H)
        # "When you cycle this card, create X 1/1 colorless Pilot creature
        # tokens" (CR 702.29a), X taken as one: 1 x 0.78460 (1.336)
        ("Valor's Flagship", 0.6177),  # repinned: hold's level (slice H)
    ],
)
def test_a_trigger_the_rules_let_fire_once_a_copy_is_a_one_shot(name, hand):
    """A trigger on the card's own cast, its turning face up, its own door
    unlocked, its discard or its cycling goes off once a copy
    (``reads.triggers_once_an_object``), counted as its enters trigger is."""
    card = test_card(name)
    made = [link for link in card_body_links(card) if link.delivery.startswith("trig")]
    assert made
    assert not any(link.repeatable for link in made)
    assert impact.bodies(card, impact.COMMANDER) == pytest.approx(hand, abs=WITHIN)


def test_the_creature_it_haunts_dying_fires_once():
    """Seize the Soul: "When the creature this card haunts dies, destroy target
    nonwhite, nonblack creature. Create a 1/1 white Spirit creature token with
    flying." The creature it haunts is the one object its haunt ability
    targeted (CR 702.55b): once. The card reads the better of its links, its
    own Spirit as the instant resolves: 1 x 0.84163 (it read 1.609)."""
    card = test_card("Seize the Soul")
    haunt = [
        link
        for link in card_body_links(card)
        if link.delivery == "triggered:hauntedcreaturedies"
    ]
    assert haunt
    assert not any(link.repeatable for link in haunt)
    got = impact.bodies(card, impact.COMMANDER)
    assert got == pytest.approx(0.6153, abs=WITHIN)  # repinned: hold's level (slice H)


@pytest.mark.parametrize(
    ("name", "event"),
    [
        # "Whenever this creature or another creature you control is turned
        # face up": other creatures too
        ("Printlifter Ooze", "turnfaceup"),
        # "Whenever this creature mutates": each mutating spell merging with
        # it (CR 702.140d)
        ("Cubwarden", "mutates"),
    ],
)
def test_an_event_that_can_come_again_still_repeats(name, event):
    """A trigger that also watches other objects, or whose event the card
    can meet again, keeps repeating."""
    links = [
        link
        for link in card_body_links(test_card(name))
        if link.delivery == f"triggered:{event}"
    ]
    assert links
    assert all(link.repeatable for link in links)
