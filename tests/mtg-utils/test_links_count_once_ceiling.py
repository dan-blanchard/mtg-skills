"""Counting once is a ceiling (the owner's ruling of 2026-12-02, ADR-0070's
amendment "counting once is a ceiling; an optional creature cost is a cost").

An ability the conservative rule holds back (repeatable by the shared repeat
read, with words in ``unpriced``) reads the smaller of once, as before, and
what it would read repeating at its own rate — the rate its delivery has on
the board when nothing holds it back — times the one condition value where a
condition is among the reasons. Where the delivery has no rate the board can
read (an event with no measured rate), it reads once, as before. An ability
that is one-shot by its own text (it spends its card) is not touched.

Real cards (ADR-0056) through the public entries (``impact``, ``mana_made``,
``cards_gained``, ``bodies``) on the real boards, each worked by hand from its
oracle text within a two-sided range. The figures in the comments are
LIMITED's: the condition value 0.70, the delivered share 0.95, an attack on
0.42 of a creature's turns, an attacker blocked 0.25 of the time, a 2-drop
creature out 2.7708 of your turns from its cast (1.9390 from the turn after).
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import mana_impact
from mtg_utils._analysis.links.draw_impact import cards_gained, inputs
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_profiles,
    bodies,
    cast_by,
    counted_links,
    impact,
    turn_weights,
)
from mtg_utils._analysis.links.mana_impact import counted_links as mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005

DELIVERED = inputs()["delivered_share"]["value"]
COND = inputs()["condition"]["value"]
QUARTER = inputs()["stated"]["filtered_card"]["value"]


def _out(mana_value: float, board, stays: str, wait: int = 0) -> float:
    """Your turns a card is out from the turn it arrives (``wait`` turns
    later: a creature's attack waits out summoning sickness, CR 302.6)."""
    return sum(w for _t, w in turn_weights(mana_value, board, stays, wait=wait))


def _used(mana_value: float, board, cost: int, kind: str) -> float:
    """The uses of an activated ability over a game at the measured use-rate
    table: each turn out, the rate for its kind, its mana cost and the mana
    left after paying it (the card's own mana value taken off on the turn it
    arrives, E28's definition)."""
    total = 0.0
    for cast, weights in arrival_profiles(mana_value, board, "creature"):
        for turn, weight in weights:
            left = board.on_turn(board.your_mana, turn) - cost
            left -= mana_value if turn == cast else 0.0
            total += weight * board.use_rate(kind, cost, left)
    return total


# ── down: the repeat reading is below once ───────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_gated_combat_trigger_reads_its_rate(board):
    """Bill Ferny, Bree Swindler ({1}{U}): "Whenever Bill Ferny becomes
    blocked, choose one — • Create a Treasure token. • Target opponent gains
    control of target Horse you control. If they do, remove Bill Ferny from
    combat and create three Treasure tokens." The three Treasures are gated
    (counted once at the cast: 0.70 x 3 x 0.8372 = 1.7582). At their rate
    they come each time it is blocked, from the turn after its cast: 0.70 x
    3 x 0.42 x 0.25 x 1.9390 = 0.4275, the smaller; the one-Treasure mode
    reads a third of the ungated rate."""
    rep = COND * 3 * board.attack_rate * board.blocked * _out(2, board, "creature", 1)
    card = test_card("Bill Ferny, Bree Swindler")
    assert mana_made(card, board) == pytest.approx(rep, rel=WITHIN)
    assert rep < 0.5 * COND * 3 * cast_by(3, board, "creature")


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_land_bought_on_attack_reads_its_rate(board):
    """Purestrain Genestealer ({2}{G}): "Whenever this creature attacks, you
    may remove a +1/+1 counter from it. If you do, search your library for a
    basic land card, put it onto the battlefield tapped, then shuffle." The
    land is gated by the "if you do" (it read 1.9372 on limited, once). At
    its rate, each attack from the turn after its cast, each land a mana each
    of your later turns from the next while it stays: 0.70 x the sum of 0.42
    x a turn's weight x the land's turns there = 1.2732 (the land reading as
    it did before the condition was read, 1.8189, times 0.70)."""
    rep = COND * sum(
        weight * board.attack_rate * mana_impact._lasting(turn, board, 1, "land")
        for turn, weight in turn_weights(3, board, "creature", wait=1)
    )
    card = test_card("Purestrain Genestealer")
    assert mana_made(card, board) == pytest.approx(rep, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_treasure_bought_with_life_on_attack_reads_the_smaller(board):
    """Zhentarim Bandit ({1}{B}): "Whenever this creature attacks, you may pay
    1 life. If you do, create a Treasure token." Once: 0.70 x 0.8372 =
    0.5861 (the Treasure a mana). At its rate: 0.70 x 0.42 x 1.9390 =
    0.5701, the smaller on limited and Commander; on Brawl, where it stays
    longer, the rate gives 0.6873 against once 0.6132, and once stands."""
    once = COND * cast_by(3, board, "creature")
    rep = COND * board.attack_rate * _out(2, board, "creature", 1)
    card = test_card("Zhentarim Bandit")
    assert mana_made(card, board) == pytest.approx(min(once, rep), rel=WITHIN)
    if board is BRAWL:
        assert rep > once
    else:
        assert rep < once


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_gated_dig_at_the_use_rate(board):
    """Vivien's Grizzly ({2}{G}): "{3}{G}: Look at the top card of your
    library. If it's a creature or planeswalker card, you may reveal it and
    put it into your hand. If you don't put the card into your hand, put it
    on the bottom of your library." The look is a filtered card each use
    (0.95 x 0.25 x U, U the uses at the four-mana use rate, 0.2738 on
    limited); the move to hand is gated and was counted once at the cast
    (0.8372): its ceiling is U, 0.95 x 0.70 x 0.2738 = 0.1821. phase types
    the move in the rest of its own "if you don't", which the number weighs
    by the rest of the value (0.30): 0.0650 + 0.30 x 0.1821 = 0.1197 (it
    read 0.0650 + 0.30 x 0.5244 = 0.2223)."""
    used = _used(3, board, 4, "mana")
    once = cast_by(3, board, "creature")
    assert used < once
    hand = DELIVERED * QUARTER * used + (1 - COND) * DELIVERED * COND * used
    got = cards_gained(test_card("Vivien's Grizzly"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_loyalty_sacrifice_for_mana_reads_the_smaller(board):
    """Thomil, the Destroyer ({3}{B}{B}, loyalty 4): "[0]: You may sacrifice
    a creature. If you do, add {B}{B}{B}." Once: 0.70 x 3 x 0.6687 = 1.4043.
    At its rate, a loyalty ability each turn out (CR 606.3) fed half the
    creatures that arrive (the mana number's reading of a sacrifice for
    mana): 0.70 x 3 x 0.56 x 0.5 x 1.7960 = 1.0560, the smaller on limited
    and Brawl; on Commander, where more creatures arrive, the rate gives
    3.0820 and once, 1.7508, stands."""
    once = COND * 3 * cast_by(5, board, "planeswalker")
    rep = COND * 3 * board.arrivals * 0.5 * _out(5, board, "planeswalker")
    card = test_card("Thomil, the Destroyer")
    (link,) = mana_links(card)
    assert link.sacrifices == 1
    assert mana_made(card, board) == pytest.approx(min(once, rep), rel=WITHIN)
    assert (rep < once) == (board is not COMMANDER)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_kill_with_an_unread_cost_reads_its_use_rate(board):
    """Scarblade Elite ({B}{B}): "{T}, Exile an Assassin card from your
    graveyard: Destroy target creature." The exile of an Assassin card is a
    cost the number does not price, so it was counted once, timed, at the
    measured kill level (0.7661 on limited). At its rate, each turn out from
    the turn after its cast at the measured rate of a {T} ability with
    another cost (0.2957), each use taking an opposing creature when there is
    one that turn: 0.4834."""
    rep = sum(
        weight
        * board.use_rate("other_cost_tap")
        * (1 - board.none_named("theirs", 1.0, board.players("theirs"), turn=turn))
        for _cast, weights in arrival_profiles(2, board, "creature", 1)
        for turn, weight in weights
    )
    card = test_card("Scarblade Elite")
    assert impact(card, board, "theirs")[0] == pytest.approx(rep, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_optional_draw_on_a_combat_event_reads_its_rate(board):
    """Saprazzan Heir ({1}{U}): "Whenever this creature becomes blocked, you
    may draw three cards." An optional trigger counts once by plan E35's R6
    (0.95 x 3 x 0.8713 = 2.4831); an option is no condition, so its rate
    takes none: 0.95 x 3 x 0.42 x 0.25 x 2.7708 = 0.8292."""
    rep = DELIVERED * 3 * board.attack_rate * board.blocked * _out(2, board, "creature")
    once = DELIVERED * 3 * cast_by(2, board, "creature")
    got = cards_gained(test_card("Saprazzan Heir"), board)
    assert got == pytest.approx(rep, rel=WITHIN)
    assert rep < 0.5 * once


# ── not moved ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_gated_step_trigger_whose_rate_is_above_once(board):
    """Herald's Horn ({3}): "At the beginning of your upkeep, look at the top
    card of your library. If it's a creature card of the chosen type, you may
    reveal it and put it into your hand." Gated and held back: once, from
    the turn after its cast (its upkeep has passed), 0.95 x 0.70 x 0.6888 =
    0.4581. Each upkeep would read 0.95 x 0.70 x its turns out, above it:
    once stands."""
    once = DELIVERED * COND * cast_by(4, board, "other")
    rep = DELIVERED * COND * _out(4, board, "other")
    assert rep > once
    card = test_card("Herald's Horn")
    assert cards_gained(card, board) == pytest.approx(once, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_trigger_on_an_event_with_no_measured_rate_reads_once(board):
    """Harvester of Souls ({4}{B}{B}): "Whenever another nontoken creature
    dies, you may draw a card." Any player's creature dying has no measured
    rate on the board (plan E35's R6; the stated ``event_rate`` is no
    measurement), so it has no repeat reading and reads once: 0.95 x 0.5937
    = 0.5640 (at the stated rate it would read 0.4997)."""
    (link,) = draw_links(test_card("Harvester of Souls"))
    assert any("no measured rate" in word for word in link.unpriced)
    once = DELIVERED * cast_by(6, board, "creature")
    got = cards_gained(test_card("Harvester of Souls"), board)
    assert got == pytest.approx(once, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_ability_that_spends_its_card_is_untouched(board):
    """Pinnacle Starcage ({1}{W}{W}): "{6}{W}{W}: Put each card exiled with
    this artifact into its owner's graveyard, then create a 2/2 colorless
    Robot artifact creature token for each card put into a graveyard this
    way. Sacrifice this artifact." One-shot by its own text: not held back
    by the conservative rule, so not this ruling's; its Robots once, in the
    games that reach eight mana, cast_by(8) = 0.5488 (a separate comparison,
    plan E42, settles it)."""
    card = test_card("Pinnacle Starcage")
    assert not any(link.repeatable for link in counted_links(card))
    assert bodies(card, board) == pytest.approx(cast_by(8, board, "other"), rel=WITHIN)
