"""Who gains the cards an ability gives where its wrapper names the player:
the trigger's own player ("The first player may …"), the defending player
("defending player may draw a card") or every player ("Each player may
discard their hand and draw …"), phase writing the instruction
``Controller``-relative under that wrapper or the optional clause it
continues (``reads.instruction_player``). Real cards (ADR-0056) through the
public entry (``cards_gained``) on the real boards, each worked by hand from
its oracle text within a two-sided range, and beside them those that must
not move. The literal hand values are limited / Brawl / Commander."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.draw_impact import (
    UNCOUNTED,
    cards_gained,
    inputs,
    link_draws,
)
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_class,
    cast_by,
    leave_turns,
    once_after,
    turn_weights,
)
from mtg_utils._analysis.links.labels import gains_cards
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005

DELIVERED = inputs()["delivered_share"]["value"]
HAND = {int(turn): v for turn, v in inputs()["hand_by_turn"]["value"].items()}


def _out(mana_value: float, board, stays: str, wait: int = 0) -> float:
    """A permanent's turns out from its cast (``wait`` turns later where its
    step has passed on the cast turn), each by the games reaching it and the
    share still in play."""
    return sum(w for _t, w in turn_weights(mana_value, board, stays, wait))


def _first_after(mana_value: float, board, stays: str) -> float:
    """A one-shot use on the first own turn after each copy arrives, in the
    games that reach it and while the copy is still out."""
    return sum(w for _t, w in once_after(mana_value, board, stays, 1))


def _uses(
    mana_value: float, board, stays: str, *, dies: bool = False
) -> tuple[tuple[int, float], ...]:
    """The turns a one-shot use comes, with its weight: a card cast or
    entering, the board's arrival of a card of ``mana_value`` times the share
    of games that reach the turn (``impact.cast_by`` by turn, unsummed); a
    "when this creature dies", the share of games it leaves play that turn
    (``leave_turns``), at .9938 of the others' for such a creature of six mana or more
    (counted: .449 of its cast copies gone, .451 of theirs)."""
    if dies:
        more = 0.9938
        return tuple((t, more * w) for t, w in leave_turns(mana_value, board, stays))
    return tuple(
        (turn, share * board.reaches[turn])
        for turn, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class(stays)
        )
        if turn < len(board.reaches)
    )


def _wheel(
    mana_value: float,
    board,
    stays: str,
    drawn: float,
    *,
    cast: bool,
    dies: bool = False,
) -> float:
    """A wheel, "discard your hand and draw ``drawn``", by the board's inputs alone:
    on each turn of use (:func:`_uses`) the cards drawn less the hand given up
    (``hand_by_turn`` at that turn, less the wheel itself where it is cast
    from that hand), times the delivered share."""
    own = 1.0 if cast else 0.0
    return DELIVERED * sum(
        weight * (drawn - max(0.0, HAND[min(max(turn, 1), max(HAND))] - own))
        for turn, weight in _uses(mana_value, board, stays, dies=dies)
    )


# ── the trigger's own player at every player's step ────────────────────────────
# Each phase "takes place every turn" (CR 500.1) and "The active player is the
# player whose turn it is" (CR 102.1): at "each player's upkeep", "that player"
# (and "the first player") is whichever player's turn it is, so the gain is
# yours on your own upkeep only.

GHOULS = {
    "limited": 0.5916,
    "brawl": 0.551,  # repinned: hold's level (slice H)
    "commander": 0.592,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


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


# ── every player's own optional wheel ──────────────────────────────────────────
# "Each player may discard their hand and draw N cards": phase writes the draw
# with no player of its own under the discard's "may" (``player_scope: All``).
# Both halves are the one choice each player makes for themselves (Ruin
# Grinder's ruling: "Players decide and announce in turn order, starting with
# the active player, whether or not they want to discard their hand. Then, all
# players who chose to do so discard their hands and draw seven cards"; CR
# 101.4), so the draw is each player's (``each``: yours on your own share) and
# the hand you give up nets against it, as Oath of Scholars's does.

#: name -> (mana value, what it is while out, cards drawn, cast from the hand,
#: on its death, the hand values limited / Brawl / Commander).
WHEELS = {
    "Snort": (
        4,
        "spell",
        5,
        True,
        False,
        (1.3755, 0.862, 1.174),  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    "Will of the Jeskai": (
        4,
        "spell",
        5,
        True,
        False,
        (1.3755, 0.862, 1.174),  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    "Raphael's Technique": (
        6,
        "spell",
        7,
        True,
        False,
        (2.7374, 1.773, 2.406),  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    "Variable Chaser // Arc of Fortune": (
        3,
        "creature",
        7,
        True,
        False,
        (
            2.4936,
            1.732,
            2.019,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
    ),
    "Ruin Grinder": (
        6,
        "creature",
        7,
        False,
        True,
        # .264 x .994 leaving x .95 x (7 less a hand of 3.2); Brawl .151, Commander .294
        (0.9563, 0.5488, 1.0838),  # from the code
    ),
}


# the names written out, not ``list(WHEELS)``: ``build-card-snapshot`` finds a
# name in a ``parametrize`` column, not among a dict's keys
@pytest.mark.parametrize(
    "name",
    [
        "Snort",
        "Will of the Jeskai",
        "Raphael's Technique",
        "Variable Chaser // Arc of Fortune",
        "Ruin Grinder",
    ],
)
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_each_player_wheel_nets_your_own_hand(board, name):
    """Snort ({3}{R}): "Each player may discard their hand and draw five
    cards. Then Snort deals 5 damage to each opponent who discarded their hand
    this way." Will of the Jeskai ({3}{R}): "• Each player may discard their
    hand and draw five cards." Raphael's Technique ({4}{R}{R}, an instant) and
    Arc of Fortune ({2}{U}, Variable Chaser's prepare spell): "Each player may
    discard their hand and draw seven cards." Ruin Grinder ({5}{R}): "When
    this creature dies, each player may discard their hand and draw seven
    cards." A use is the cards drawn less your hand at that turn
    (``hand_by_turn``, after the natural draw: 7.38 on turn 1, 4.93 on turn
    5, 2.37 by turn 15), less the wheel itself where it is cast from it, at
    the delivered share 0.95, over the board's turns of use (:func:`_wheel`;
    Snort on Commander: 0.8416 casts a game, 1.6052 cards). Limited / Brawl /
    Commander: Snort and Will of the Jeskai 1.3755 / 1.17907 / 1.6052 (read as
    yours, five cards for nothing: 3.5057 / 3.6419 / 3.9976); Raphael's (9.115 turns; repinned after slice L)
    Technique 2.7374 / 2.4909 / 3.3797 (4.3746 / 4.5344 / 5.2935); Variable (9.115 turns; repinned after slice L)
    Chaser 2.4936 / 2.2789 / 2.6553 (5.5676 / 5.8254 / 5.9934); Ruin Grinder (9.115 turns; repinned after slice L)
    0.9372 / 0.5488 / 1.0838 (1.7542 / 1.9327 / 3.1052; its Mountaincycling, (9.115 turns; repinned after slice L)
    0.3125, the alternative to casting it)."""
    mana_value, stays, drawn, cast, dies, values = WHEELS[name]
    card = test_card(name)
    (wheel,) = [link for link in draw_links(card) if link.verb == "Draw"]
    assert (wheel.whose, wheel.hand) == ("each", "graveyard")
    hand = _wheel(mana_value, board, stays, drawn, cast=cast, dies=dies)
    expected = dict(zip(("limited", "brawl", "commander"), values, strict=True))
    assert hand == pytest.approx(expected[board.name], abs=WITHIN)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


GRANDEUR = {
    "limited": -1.1430,
    "brawl": -0.853,  # repinned: hold's level (slice H)
    "commander": -0.927,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_imposing_grandeur_gains_you_nothing_at_the_count_no_board_holds(board):
    """Imposing Grandeur ({4}{R}): "Each player may discard their hand and
    draw cards equal to the greatest mana value of a commander they own on the
    battlefield or in the command zone." No board holds that count, so it is
    read at the stated uncounted amount, one card (``UNCOUNTED``), against a
    hand of 2.37 or more less the spell itself: every use loses cards. The
    link reads -1.1430 / -1.2946 / -1.3686 (one card less the hand, at 0.95,
    over 0.6744 / 0.7278 / 0.8173 casts a game) and the card, its only
    gaining ability, 0 (``draw_impact`` never gives a card less than
    nothing). Read as yours it was one card for nothing: 0.6407 / 0.6914 /
    0.7764."""
    card = test_card("Imposing Grandeur")
    (wheel,) = draw_links(card)
    assert (wheel.whose, wheel.hand) == ("each", "graveyard")
    hand = _wheel(5, board, "spell", UNCOUNTED, cast=True)
    assert hand == pytest.approx(GRANDEUR[board.name], abs=WITHIN)
    assert link_draws(wheel, card, board).worth == pytest.approx(hand, rel=WITHIN)
    assert cards_gained(card, board) == pytest.approx(0.0, abs=WITHIN)


EMBARK = {
    "limited": 2.7778,
    "brawl": 1.856,  # repinned: hold's level (slice H)
    "commander": 2.343,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)
RETURN = {
    "limited": 1.4023,
    "brawl": 0.994,  # repinned: hold's level (slice H)
    "commander": 1.169,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_sail_into_the_wests_embark_is_each_players_and_the_vote_reads_return(
    board,
):
    """Sail into the West ({2}{G}{U}): "Will of the council — … If return gets
    more votes, each player returns up to two cards from their graveyard to
    their hand, then you exile Sail into the West. If embark gets more votes
    or the vote is tied, each player may discard their hand and draw seven
    cards." Embark's draw is each player's, the hand netted: seven less the
    hand at that turn less the spell, 0.95, over the board's casts of a
    4-mana instant: 2.7778 / 2.8248 / 3.2043. Among more than one opponent a
    vote reads its smaller outcome, still return's two cards: 2 x 0.95 x
    0.8416 casts on Commander, 1.5990, as before the fix (and 2 x 0.95 x
    0.7381 / 0.7667 on limited and Brawl, 1.4023 / 1.4567); against one
    opponent the controller's vote forces embark, the tie's choice (the vote
    ruling; either/or outcomes' S6), 2.7778 / 2.8248."""
    card = test_card("Sail into the West")
    (embark,) = [link for link in draw_links(card) if link.verb == "Draw"]
    assert (embark.whose, embark.hand) == ("each", "graveyard")
    hand = _wheel(4, board, "spell", 7, cast=True)
    assert hand == pytest.approx(EMBARK[board.name], abs=WITHIN)
    assert link_draws(embark, card, board).worth == pytest.approx(hand, rel=WITHIN)
    returned = 2 * DELIVERED * cast_by(4, board, "spell")
    assert returned == pytest.approx(RETURN[board.name], abs=WITHIN)
    voted = hand if board.opponents == 1 else returned
    assert cards_gained(card, board) == pytest.approx(voted, rel=WITHIN)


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

KAMI = {
    "limited": 1.8420,
    "brawl": 1.742,  # repinned: hold's level (slice H)
    "commander": 1.538,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)
ARENA = {
    "limited": 2.0121,
    "brawl": 1.693,  # repinned: hold's level (slice H)
    "commander": 2.300,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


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


SKEINS = {
    "limited": 1.4863,
    "brawl": 1.165,  # repinned: hold's level (slice H)
    "commander": 1.300,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_plain_each_player_draw_still_counts_yours(board):
    """Vision Skeins ({1}{U}, an instant): "Each player draws two cards." Your
    two of them, nothing given up: 2 x 0.95 x the board's casts of a 2-mana
    instant (0.7823 / 0.8131 / 0.8672): 1.4863 / 1.5448 / 1.6476, as before
    the fix."""
    card = test_card("Vision Skeins")
    (link,) = draw_links(card)
    assert (link.whose, link.hand) == ("each", "")
    hand = 2 * DELIVERED * cast_by(2, board, "spell")
    assert hand == pytest.approx(SKEINS[board.name], abs=WITHIN)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


KNOLLSPINE = {
    "limited": -1.5221,  # from the code
    "brawl": -0.825,  # repinned: hold's level (slice H)
    "commander": -1.072,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_your_own_may_discard_your_hand_and_draw_is_still_yours(board):
    """Knollspine Dragon ({5}{R}{R}): "When this creature enters, you may
    discard your hand and draw cards equal to the damage dealt to target
    opponent this turn." It names only you: yours, the hand netted, as before
    the fix. The damage is a count no board holds, read at the stated one
    card, so a use loses cards: one card less the hand at the turn it enters,
    0.95, over the board's arrivals of a 7-mana creature: -1.5105 / -1.6427 /
    -1.9441 the link, 0 the card. Its "may" is the discard's, carried to the
    draw, which is no option of its own since the table step's C13 deleted
    DRAW L45 (which wrote the trigger's "may" on every instruction)."""
    card = test_card("Knollspine Dragon")
    (link,) = card_draw_links(card)
    assert (link.whose, link.hand, link.optional) == ("yours", "graveyard", False)
    hand = _wheel(7, board, "creature", UNCOUNTED, cast=False)
    assert hand == pytest.approx(KNOLLSPINE[board.name], abs=WITHIN)
    assert link_draws(link, card, board).worth == pytest.approx(hand, rel=WITHIN)
    assert cards_gained(card, board) == pytest.approx(0.0, abs=WITHIN)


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
