"""Before the ramp lanes become labels: three small gaps in the mana family's
links (ADR-0070's amendment "before the ramp lanes become labels: three small
link gaps"). Real cards (ADR-0056) through the public entries
(``card_mana_links``, ``mana_made``), each worked by hand from its oracle text
and the board's inputs within a two-sided range, and beside each gap a card
that must not gain a link. The literal hand values are Commander's."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_class,
)
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_impact import counted_links, mana_made
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005


def _cast_once(mana_value: float, board, stays: str) -> float:
    """One use as each seen copy of a card of ``mana_value`` arrives, in the
    games that reach that turn: the arrival table's share of seen copies cast
    on each of your turns (``Board.arrival``, by the card's class) times the
    share of games that reach it (``Board.reaches``)."""
    return sum(
        share * board.reaches[turn]
        for turn, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class(stays)
        )
    )


# ── (ii) a Treasure made by a creature you have taken control of ──────────────
# CR 603.3a: "A triggered ability is controlled by the player who controlled
# its source at the time it triggered"; CR 111.2: "The player who creates a
# token is its owner."


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_treasure_a_stolen_creature_makes_is_yours(board):
    """Furnace Reins ({2}{R}, a sorcery): "Gain control of target creature
    until end of turn. Untap that creature. Until end of turn, it gains haste
    and 'Whenever this creature deals combat damage to a player or battle,
    create a Treasure token.'" The creature is yours for as long as its
    granted trigger lasts, so the Treasure is yours (it read ``either``: the
    target's side). A granted trigger counts once (``unpriced``: "an ability
    on another permanent or a token"), as the spell is cast: one Treasure,
    one mana (CR 111.10a), in the share of games each seen copy is cast:
    0.8568 on Commander. It read 0."""
    card = test_card("Furnace Reins")
    (link,) = card_mana_links(card)
    assert (link.kind, link.whose, link.verb, link.repeatable) == (
        "token",
        "yours",
        "Treasure",
        False,
    )
    assert link.unpriced == ("an ability on another permanent or a token",)
    hand = 1 * _cast_once(3, board, "spell")
    if board is COMMANDER:
        assert hand == pytest.approx(0.8568, rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


def test_a_treasure_an_opponents_creature_makes_while_yours_is_yours():
    """Grilka, Widowed Warrior: "When Grilka enters, gain control of target
    creature an opponent controls until end of turn. Untap it. Until end of
    turn, it gains trample, haste, and 'Whenever this creature deals combat
    damage to a player, create that many tapped Treasure tokens.'" The
    target is an opponent's, the control and the grant both end this turn:
    yours (it read ``theirs``), its count the damage dealt (no amount)."""
    (link,) = card_mana_links(test_card("Grilka, Widowed Warrior"))
    assert (link.kind, link.whose, link.amount, link.tapped) == (
        "token",
        "yours",
        None,
        True,
    )


def test_a_treasure_an_opponents_permanent_keeps_stays_theirs():
    """Kitesail Larcenist: "for each player, choose up to one other target
    artifact or creature that player controls. For as long as this creature
    remains on the battlefield, the chosen permanents become Treasure
    artifacts with '{T}, Sacrifice this artifact: Add one mana of any color'
    and lose all other abilities." No control changes hands: a permanent an
    opponent controls keeps its mana for that opponent (``either``, not
    counted), and the card makes no mana of its own."""
    card = test_card("Kitesail Larcenist")
    assert {link.whose for link in card_mana_links(card)} == {"either"}
    assert counted_links(card) == []
    assert mana_made(card, COMMANDER) == 0.0


# ── (iii) a replacement that makes Treasures ───────────────────────────────────
# CR 614.1a: "Effects that use the word 'instead' are replacement effects."


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_replacement_that_adds_a_treasure_is_a_link(board):
    """Xorn ({2}{R}, a creature): "If you would create one or more Treasure
    tokens, instead create those tokens plus an additional Treasure token."
    One Treasure a replaced creation, yours (``token_owner_scope`` You). A
    replacement's delivery has no rate the board reads, so it counts once
    (``unpriced``: "the delivery replacement"), and the record holds the
    replacement's watched kind as a condition: the one condition value 0.70
    times one mana in the share of games each seen copy is cast: 0.6309 on
    Commander. It had no link."""
    card = test_card("Xorn")
    (link,) = card_mana_links(card)
    assert (link.kind, link.whose, link.verb, link.delivery, link.amount) == (
        "token",
        "yours",
        "Treasure",
        "replacement",
        1,
    )
    assert link.unpriced == ("a condition", "the delivery replacement")
    hand = board.conditional * 1 * _cast_once(3, board, "creature")
    if board is COMMANDER:
        assert hand == pytest.approx(0.6309, rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


def test_a_replacement_that_adds_a_treasure_to_another_kind_is_a_link():
    """Bilbo, Fellow Conspirator: "If you would create a Food token, instead
    create a Food token and a Treasure token." The Treasure is the link; the
    Food is no mana."""
    links = card_mana_links(test_card("Bilbo, Fellow Conspirator"))
    assert [(link.kind, link.verb, link.whose, link.delivery) for link in links] == [
        ("token", "Treasure", "yours", "replacement")
    ]


@pytest.mark.parametrize("name", ["Chatterfang, Squirrel General", "Doubling Season"])
def test_a_replacement_that_makes_no_mana_token_has_no_link(name):
    """Chatterfang, Squirrel General ("If one or more tokens would be created
    under your control, those tokens plus that many 1/1 green Squirrel
    creature tokens are created instead") adds Squirrels, Doubling Season
    ("If an effect would create one or more tokens under your control, it
    creates twice that many of those tokens instead") multiplies: neither
    makes a mana token of its own, so neither has a link."""
    assert card_mana_links(test_card(name)) == ()
