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
Assembly: 0.3116 limited, 0.5076 Brawl, 0.5476 Commander; a two-mana
enchantment's 0.6228, 0.6388, 0.6689; a land's share of copies played,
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
        # after each copy arrives: Commander 5 x 0.70 x 0.5476 = 1.917 (it
        # read 4.899, every upkeep at the value).
        ("Thopter Assembly", 5, (0.3116, 0.5076, 0.5476)),
        # "At the beginning of your upkeep, if you control ten or more snow
        # permanents, sacrifice Marit Lage's Slumber. If you do, create Marit
        # Lage": one Marit Lage, Commander 0.70 x 0.6689 = 0.468 (it read
        # 2.196, more than the one its text can make).
        ("Marit Lage's Slumber", 1, (0.6228, 0.6388, 0.6689)),
        # "When Dark Depths has no ice counters on it, sacrifice it. If you
        # do, create Marit Lage": Commander 0.70 x 0.8905 = 0.623 (it read
        # 1.493).
        ("Dark Depths", 1, (0.7955, 0.8726, 0.8905)),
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
