"""Who gains the cards an ability gives where its wrapper names the player:
the trigger's own player ("The first player may …") or the defending player
("defending player may draw a card"), phase writing the instruction
``Controller``-relative under that wrapper (``reads.instruction_player``).
Real cards (ADR-0056) through the public entry (``cards_gained``) on the real
boards, each worked by hand from its oracle text within a two-sided range,
and beside them two that must not move. The literal hand values are
limited / Brawl / Commander."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.draw_impact import cards_gained, inputs
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    once_after,
    turn_weights,
)
from mtg_utils._analysis.links.labels import gains_cards
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005

DELIVERED = inputs()["delivered_share"]["value"]


def _out(mana_value: float, board, stays: str, wait: int = 0) -> float:
    """A permanent's turns out from its cast (``wait`` turns later where its
    step has passed on the cast turn), each by the games reaching it and the
    share still in play."""
    return sum(w for _t, w in turn_weights(mana_value, board, stays, wait))


def _first_after(mana_value: float, board, stays: str) -> float:
    """A one-shot use on the first own turn after each copy arrives, in the
    games that reach it and while the copy is still out."""
    return sum(w for _t, w in once_after(mana_value, board, stays, 1))


# ── the trigger's own player at every player's step ────────────────────────────
# Each phase "takes place every turn" (CR 500.1) and "The active player is the
# player whose turn it is" (CR 102.1): at "each player's upkeep", "that player"
# (and "the first player") is whichever player's turn it is, so the gain is
# yours on your own upkeep only.

GHOULS = {"limited": 0.5916, "brawl": 0.6069, "commander": 0.6355}


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_oath_of_ghouls_returns_a_card_to_the_player_whose_upkeep_it_is(board):
    """Oath of Ghouls ({1}{B}): "At the beginning of each player's upkeep,
    that player chooses target player whose graveyard has fewer creature
    cards in it than their graveyard does and is their opponent. The first
    player may return a creature card from their graveyard to their hand."
    The return is the first player's (``each``), yours on your own upkeep
    only, which has passed on the turn it is cast (CR 603.2b). An optional
    trigger counts once (plan E35's R6): one card on your first upkeep after
    each copy arrives, at the delivered share. The board's share of games
    and copies still out on that turn for a 2-mana permanent, 0.6228 on
    limited, 0.6388 on Brawl, 0.6689 on Commander, give 0.95 x those: 0.5916,
    0.6069 and 0.6355. It read 0.7885, 0.8106 and 0.8334 (0.95 x the share
    of copies cast, 0.8300 / 0.8533 / 0.8773: as yours on every player's
    upkeep, an opponent's upkeep of the arrival round among them)."""
    card = test_card("Oath of Ghouls")
    (link,) = draw_links(card)
    assert (link.route, link.whose, link.turns) == ("to_hand", "each", "each")
    hand = DELIVERED * _first_after(2, board, "other")
    assert hand == pytest.approx(GHOULS[board.name], rel=WITHIN)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_oath_of_scholars_draws_for_the_player_who_discards(board):
    """Oath of Scholars ({3}{U}): "… The first player may discard their hand
    and draw three cards." phase writes the draw with no player of its own
    after the discard's "may" (``reads.optional_clause_actor``): both halves
    are the first player's (``each``), so the discarded hand still nets
    against the three cards, as it did read as yours: nothing (0 before and
    after)."""
    card = test_card("Oath of Scholars")
    (link,) = draw_links(card)
    assert (link.whose, link.hand) == ("each", "graveyard")
    assert cards_gained(card, board) == pytest.approx(0.0, abs=1e-9)


# ── the defending player ───────────────────────────────────────────────────────
# "During the combat phase of a two-player game, the nonactive player is the
# defending player" (CR 506.2); in a multiplayer game the attacking player
# "chooses one of their opponents" (CR 506.2a): an opponent, never you.


@pytest.mark.parametrize("name", ["Harbor Guardian", "Sibilant Spirit"])
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_the_defending_players_draw_is_theirs(board, name):
    """Harbor Guardian and Sibilant Spirit: "Whenever this creature attacks,
    defending player may draw a card." The card is the defending player's
    (``theirs``), outside the gaining label, so the creature gains you none:
    0 on every board."""
    card = test_card(name)
    (link,) = card_draw_links(card)
    assert (link.whose, link.optional) == ("theirs", True)
    assert not gains_cards(link)
    assert not draw_links(card)
    assert cards_gained(card, board) == pytest.approx(0.0, abs=1e-9)


# ── what must not move ──────────────────────────────────────────────────────────

KAMI = {"limited": 1.8420, "brawl": 2.2208, "commander": 1.8292}
ARENA = {"limited": 2.0121, "brawl": 2.3270, "commander": 2.7852}


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_each_players_draw_step_still_counts_yours(board):
    """Kami of the Crescent Moon ({U}{U}, a creature): "At the beginning of
    each player's draw step, that player draws an additional card." phase
    writes "that player" on the draw itself (``ScopedPlayer``), already read
    as every player's, yours on your own draw step from the turn after the
    cast: 0.95 x the board's turns out of a 2-mana creature from the turn
    after, 1.9390 on limited, 2.3376 on Brawl, 1.9255 on Commander: 1.8420,
    2.2208 and 1.8292, as before the fix."""
    card = test_card("Kami of the Crescent Moon")
    (link,) = draw_links(card)
    assert (link.whose, link.turns) == ("each", "each")
    assert gains_cards(link)
    hand = DELIVERED * _out(2, board, "creature", 1)
    assert hand == pytest.approx(KAMI[board.name], rel=WITHIN)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_your_own_upkeep_is_still_yours(board):
    """Phyrexian Arena ({1}{B}{B}): "At the beginning of your upkeep, you draw
    a card and lose 1 life." Your own, from your upkeep after the cast:
    0.95 x the board's turns out of a 3-mana permanent from the turn after,
    2.1180 on limited, 2.4494 on Brawl, 2.9318 on Commander: 2.0121, 2.3270
    and 2.7852, as before the fix."""
    card = test_card("Phyrexian Arena")
    (link,) = draw_links(card)
    assert link.whose == "yours"
    hand = DELIVERED * _out(3, board, "other", 1)
    assert hand == pytest.approx(ARENA[board.name], rel=WITHIN)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)
