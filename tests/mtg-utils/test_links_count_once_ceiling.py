"""Counting once is a ceiling (the owner's ruling of 2026-12-02, ADR-0070's
amendment "counting once is a ceiling; an optional creature cost is a cost").

An ability the conservative rule holds back (repeatable by the shared repeat
read, with words in ``unpriced``) reads the smaller of once, as before, and
what it would read repeating at its own rate — the rate its delivery has on
the board when nothing holds it back — times the one condition value where a
condition is among the reasons. Where the delivery has no rate the board can
read (an event with no measured rate), it reads once, as before. In the
card-draw number "the smaller" is the reading with fewer uses
(``impact.count_once_ceiling``), never the more negative worth; the removal
and mana numbers take the smaller value. An ability that is one-shot by its
own text (it spends its card) is not touched.

Real cards (ADR-0056) through the public entries (``impact``, ``mana_made``,
``cards_gained``, ``bodies``) on the real boards, each worked by hand from its
oracle text within a two-sided range. The figures in the comments are
LIMITED's: the condition value 0.70, the delivered share 0.95, an attack on
0.42 of a creature's turns, an attacker blocked 0.25 of the time, a 2-drop
creature out 2.7708 of your turns from its cast (1.9390 from the turn after).
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import mana_impact
from mtg_utils._analysis.links.card_kinds import off_the_top
from mtg_utils._analysis.links.deaths import delivery_blockers
from mtg_utils._analysis.links.draw_impact import cards_gained, inputs, link_draws
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_profiles,
    bodies,
    cast_by,
    cast_turns,
    counted_links,
    impact,
    once_after,
    repeat_rated,
    repeat_reading,
    turn_weights,
)
from mtg_utils._analysis.links.mana_impact import counted_links as mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._card_ir.crosswalk.reads import (
    creatures_given_up,
    iter_typed_nodes,
    paid_on_resolution,
)
from mtg_utils._card_ir.trees import trees_for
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


def to_give(uses, board, *, beside: bool = True) -> float:
    """By hand, how many of ``uses`` (by own turn) find a creature of yours to give up:
    ``beside`` a creature that asks for another, two or more of yours on the turns you
    have one; else one or more, off the board's own count of your creatures by turn."""
    return sum(
        count
        * board.at_least("yours", 1 + beside, turn)
        / (board.at_least("yours", 1, turn) if beside else 1)
        for turn, count in uses
    )


def _late(mana_value: float, board, stays: str) -> float:
    """A one-shot use that waits out summoning sickness (CR 302.6): the turn
    after each copy arrives, in the games that reach it, the copy still out
    (``impact.once_after``)."""
    return sum(w for _t, w in once_after(mana_value, board, stays, 1))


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
    combat and create three Treasure tokens." The three Treasures ask a Horse of
    yours, which hardly a turn has (once the one condition value, 0.70: 0.4275), so
    the one Treasure is what a block brings. At its rate it comes each time it is
    blocked, from the turn after its cast: 0.42 x 0.25 x 1.9390 = 0.2036, less than
    once at the cast (0.8372)."""
    rep = board.attack_rate * board.blocked * _out(2, board, "creature", 1)
    card = test_card("Bill Ferny, Bree Swindler")
    assert mana_made(card, board) == pytest.approx(rep, rel=WITHIN)
    assert rep < 0.5 * cast_by(3, board, "creature")


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_land_bought_on_attack_reads_its_rate(board):
    """Purestrain Genestealer ({2}{G}): "This creature enters with two +1/+1
    counters on it. / Whenever this creature attacks, you may remove a +1/+1
    counter from it. If you do, search your library for a basic land card,
    put it onto the battlefield tapped, then shuffle." The counter removed is
    a cost priced by the counters it enters with (ADR-0070's amendment
    "costs, part two"), so no condition holds it to once: each attack from
    the turn after its cast (it can't attack sooner, CR 302.6), the sum of
    0.42 x a turn's weight x the land's turns there = 1.8189 on limited
    (3.0396 on Brawl, 3.0759 in Commander), the two counters not binding
    (no more uses than 2 x the copies cast). Before: 0.70 times the smaller
    of that and once (1.2732, 1.8760, 2.1145)."""

    def worth(weights) -> float:
        return sum(
            weight * mana_impact._lasting(turn, board, 1, "land")
            for turn, weight in weights
        )

    rep = board.attack_rate * worth(turn_weights(3, board, "creature", wait=1))
    card = test_card("Purestrain Genestealer")
    assert mana_made(card, board) == pytest.approx(rep, rel=WITHIN)
    uses = board.attack_rate * sum(
        w for _t, w in turn_weights(3, board, "creature", wait=1)
    )
    assert uses < 2 * cast_by(3, board, "creature")


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_treasure_bought_with_life_on_attack_repeats_at_its_rate(board):
    """Zhentarim Bandit ({1}{B}): "Whenever this creature attacks, you may pay
    1 life. If you do, create a Treasure token." The life is a cost priced by
    the life above the winners' lower quartile (ADR-0070's amendment "costs,
    part two"), so no condition holds the trigger to once: each attack from
    the turn after its cast (it can't attack sooner, CR 302.6), 0.42 x 1.9390
    = 0.8144 on limited (the Treasure a mana; 0.9818 on Brawl, 0.8087 in
    Commander), the life it can pay over its turns out not binding (3.68 /
    6.14 / 9.49 past the quartile, 1 a use). Before, 0.70 times the smaller
    of once (0.5921) and that: 0.4145."""
    rep = board.attack_rate * _out(2, board, "creature", 1)
    card = test_card("Zhentarim Bandit")
    assert mana_made(card, board) == pytest.approx(rep, rel=WITHIN)
    assert _late(2, board, "creature") < rep


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_gated_dig_at_the_use_rate(board):
    """Vivien's Grizzly ({2}{G}): "{3}{G}: Look at the top card of your
    library. If it's a creature or planeswalker card, you may reveal it and
    put it into your hand. If you don't put the card into your hand, put it
    on the bottom of your library." The move to hand is gated and was counted once
    at the cast (0.8372): it reads the share of a deck's cards that are creatures or
    planeswalkers (row R2D.G2.c1: .345), not the condition value, each use (U, the
    uses at the four-mana use rate, 0.2738 on limited). The look is a filtered card
    (0.95 x 0.25 x U) where the card is not taken, .655 of them: one card is taken or
    left, never both. 0.0426 + 0.95 x 0.345 x 0.2738 = 0.133."""
    used = _used(3, board, 4, "mana")
    once = cast_by(3, board, "creature")
    assert used < once
    top = off_the_top(("Creature", "Planeswalker"))
    hand = DELIVERED * QUARTER * (1 - top) * used + DELIVERED * top * used
    got = cards_gained(test_card("Vivien's Grizzly"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_loyalty_sacrifice_for_mana_is_priced_by_the_creatures(board):
    """Thomil, the Destroyer ({3}{B}{B}, loyalty 4): "[0]: You may sacrifice
    a creature. If you do, add {B}{B}{B}." The creature is a cost priced by
    the creatures you have, on a loyalty ability as on a trigger (costs part
    one, item 2; the owner's rulings on costs, "whether the ability is
    one-shot or repeating", and on an optional creature cost; CR 118.12): no
    condition, no ceiling. A loyalty ability each turn out (CR 606.3) fed
    half the creatures that arrive (the mana number's reading of a sacrifice
    for mana): 3 x 0.56 x 0.5 x 1.7960 = 1.5086 on limited (it read the
    smaller of 0.70 x that and once, 1.0560); on Commander 4.4029 (before the hold's level; repinned after slice H) (it read
    once, 1.7508)."""
    rep = 3 * board.arrivals * 0.5 * _out(5, board, "planeswalker")
    card = test_card("Thomil, the Destroyer")
    (link,) = mana_links(card)
    assert link.sacrifices == 1
    assert not link.conditional
    assert mana_made(card, board) == pytest.approx(rep, rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(
        {
            "limited": 1.5086,
            "brawl": 1.219,
            "commander": 3.130,
        }[  # repinned: hold's level (slice H)
            board.name
        ],  # repinned: Brawl length 8.225 (slice L)
        rel=WITHIN,
    )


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
    may draw three cards." An optional trigger counts once by plan E35's R6,
    read the turn after the cast (0.95 x 3 x 0.5921 = 1.6874,
    ``impact.once_after``); an option is no condition, so its rate takes none. It
    becomes blocked only on an attack, and "A creature can't attack unless
    it has been under its controller's control continuously since their most
    recent turn began" (CR 302.6): from the turn after the cast, 0.95 x 3 x
    0.42 x 0.25 x 1.9390 = 0.5802, as the mana number reads the same event
    (0.8292 from the cast turn, the reading before the one sickness read)."""
    blocked = DELIVERED * 3 * board.attack_rate * board.blocked
    rep = blocked * _out(2, board, "creature", wait=1)
    once = DELIVERED * 3 * _late(2, board, "creature")
    got = cards_gained(test_card("Saprazzan Heir"), board)
    assert got == pytest.approx(rep, rel=WITHIN)
    assert rep < 0.5 * once
    assert rep < 0.8 * blocked * _out(2, board, "creature")


# invariant: the ceiling's rule stands; only the made-up link had to change
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_link_that_loses_cards_takes_the_fewer_uses(board):
    """Narset, Jeskai Waymaster ({U}{R}{W}): "At the beginning of your end
    step, you may discard your hand. If you do, draw cards equal to the
    number of spells you've cast this turn." Held back (a condition, an
    optional trigger), and set here to one card a use (what she counts can be none:
    no number of her own, G795 (4)) and to a discard of three (a hand given up by choice
    is a small one), each use gains one card and gives up more, so its worth is below 0. Once: 0.95 x
    0.70 x cast_by(3) = 0.95 x 0.70 x 0.8372 = 0.5568 uses (its end step
    comes the turn it is cast). Repeating each end step: 0.95 x 0.70 x
    2.2711 = 1.5103 uses, the more negative worth (-4.861 on limited against
    -2.152). The ceiling bounds the uses: once, never the reading with more
    uses for a worse worth. The card totals 0 either way (the floor)."""
    card = test_card("Narset, Jeskai Waymaster")
    (link,) = draw_links(card)
    assert link_draws(link, card, board).gained == 0
    link = replace(link, amount=1, amount_kind="fixed", counts="", hand="", discards=3)
    once = DELIVERED * COND * cast_by(3, board, "creature")
    rep = DELIVERED * COND * _out(3, board, "creature")
    assert rep > 2 * once
    got = link_draws(link, card, board)
    assert got.gained == pytest.approx(once, rel=WITHIN)
    assert got.worth < 0
    assert cards_gained(card, board) == 0.0


# ── not moved ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_gated_step_trigger_whose_rate_is_above_once(board):
    """Herald's Horn ({3}): "At the beginning of your upkeep, look at the top
    card of your library. If it's a creature card of the chosen type, you may
    reveal it and put it into your hand." Gated and held back: once, the
    turn after its cast (its upkeep has passed), while the copy is still out
    (``impact.once_after``): 0.95 x 0.70 x 0.6019 = 0.4002 on limited (0.4581
    as a card one mana dearer). Each upkeep would read 0.95 x 0.70 x its
    turns out, above it: once stands."""
    once = DELIVERED * COND * sum(w for _t, w in once_after(3, board, "other", 1))
    assert once == pytest.approx(
        {
            "limited": 0.4002,
            "brawl": 0.325,
            "commander": 0.362,
        }[  # repinned: hold's level (slice H)
            board.name
        ],  # repinned: Brawl length 8.225 (slice L)
        rel=WITHIN,
    )
    rep = DELIVERED * COND * _out(4, board, "other")
    assert rep > once
    card = test_card("Herald's Horn")
    assert cards_gained(card, board) == pytest.approx(once, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_any_creatures_death_is_read_at_both_sides_count(board):
    """Harvester of Souls ({4}{B}{B}): "Whenever another nontoken creature dies, you may
    draw a card." Both sides' creatures leaving are counted since 2026-12-23, so it reads
    no more once: 1.277 of them over its stay, .76 of them dead, x .80 of your creatures
    nontoken x .95 on limited: .738 (worked by hand)."""
    (link,) = draw_links(test_card("Harvester of Souls"))
    assert not any("no measured rate" in word for word in link.unpriced)
    got = cards_gained(test_card("Harvester of Souls"), board)
    if board.name == "limited":
        assert 0.70 < got < 0.78


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_ability_that_spends_its_card_is_untouched(board):
    """Pinnacle Starcage ({1}{W}{W}): "{6}{W}{W}: Put each card exiled with
    this artifact into its owner's graveyard, then create a 2/2 colorless
    Robot artifact creature token for each card put into a graveyard this
    way. Sacrifice this artifact." One-shot by its own text: not held back
    by the conservative rule, so not this ruling's; its Robots once, in the
    games that reach eight mana, cast_by(8) = 0.5488 (a separate comparison,
    plan E42, settles it). The three numbers with the ceiling hold no link
    of that ability: the removal number's one link is the enters exile, a
    one-shot with no repeat reading, and the mana and card-draw numbers
    hold none (its numbers equal main's on every board: the whole-pool
    comparison)."""
    card = test_card("Pinnacle Starcage")
    (link,) = counted_links(card)
    assert link.delivery == "triggered:enters"
    assert repeat_reading(link, ("a condition",)) is None
    assert mana_links(card) == []
    assert draw_links(card) == []
    assert bodies(card, board) == pytest.approx(cast_by(8, board, "other"), rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_ability_that_spends_its_card_reads_once_where_the_ceiling_is(board):
    """Gandalf, Wandering Wizard ({4}{U}): "{6}: Gandalf's owner shuffles him
    into their library and draws three cards." One-shot by its own text (it
    spends its card), so no repeat reading in the two numbers with the
    ceiling that hold its links: once, in the games that reach six mana
    (cast_by(6) = 0.5937 on limited). The removal number, your side: Gandalf
    himself leaves once, 0.5937; the card-draw number: 0.95 x 3 x 0.5937 =
    1.6920. At the use-rate table each turn it would read more."""
    card = test_card("Gandalf, Wandering Wizard")
    reached = cast_by(6, board, "creature")
    for link in (*counted_links(card), *draw_links(card)):
        assert not link.repeatable
        assert repeat_reading(link, ("a condition",)) is None
    assert mana_links(card) == []
    assert impact(card, board, "yours")[0] == pytest.approx(reached, rel=WITHIN)
    assert impact(card, board, "theirs")[0] == 0.0
    assert cards_gained(card, board) == pytest.approx(
        DELIVERED * 3 * reached, rel=WITHIN
    )


# ── an optional creature cost is a cost ──────────────────────────────────────
# "[A player] may [do something]. If [that player] [does …], [effect]." — "The
# action [do something] is a cost, paid when the spell or ability resolves"
# (CR 118.12). The owner's ruling of 2026-12-02: where that cost is a plain
# creature of yours given up as a REPEATING trigger resolves, the trigger
# repeats at its delivery's rate, capped by your supply of creatures as the
# same sacrifice in an activation cost is, with no condition value and no
# count-once word from it. Anything else given up, and a one-shot, as before.


def _supply(mana_value: float, board) -> float:
    """The creatures you can give up over a game (``impact.paced``): those
    you hold and those that arrive over the card's turns out."""
    return board.your_creatures + board.arrivals * _out(mana_value, board, "creature")


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_end_step_creature_cost_repeats_for_treasures(board):
    """Ziatora, the Incinerator ({3}{B}{R}{G}): "At the beginning of your end
    step, you may sacrifice another creature. When you do, Ziatora deals
    damage equal to that creature's power to any target and you create three
    Treasure tokens." Each end step it is out, from its cast turn (the end
    step is still to come): 3 x 1.2828 = 3.8484 mana, one creature a use
    against a supply of 2.1 + 0.56 x 1.2828 = 2.8184, not reached; on the 0.837 of
    those turns another creature is there: 3.22."""
    card = test_card("Ziatora, the Incinerator")
    assert _out(6, board, "creature") < _supply(6, board)
    uses = to_give(turn_weights(6, board, "creature"), board)
    assert all(link.sacrifices == 1 for link in mana_links(card))
    assert not any(link.conditional for link in mana_links(card))
    assert mana_made(card, board) == pytest.approx(3 * uses, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_end_step_creature_cost_takes_no_condition_on_its_damage(board):
    """Ziatora's damage, equal to the sacrificed creature's power, to any
    target: no condition, and that the amount is a count keeps no use back: each of
    your end steps it is out, its first turn's too (.563 casts + .72 turns = 1.28 on
    limited, 1.17 on Brawl, 1.40 on Commander), the board's mean power (2.22) killing a
    creature of that toughness or less, there on .74, .56 and .93 of turns 6 to 9: .95,
    .66, 1.30; on the turns another creature is there to give (counted, turns 6 to 9:
    .82 to .86, .64 to .70, .73 to .82): x .835, .655 and .795."""
    card = test_card("Ziatora, the Incinerator")
    (damage,) = [link for link in counted_links(card) if link.route == "damage"]
    assert damage.sacrifices == 1
    assert not damage.conditional
    assert not damage.unpriced
    hand = {"limited": 0.793, "brawl": 0.432, "commander": 1.034}[board.name]
    assert impact(card, board, "theirs")[0] == pytest.approx(hand, rel=0.03)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_attack_creature_cost_repeats_for_a_powerstone(board):
    """Ashnod, Flesh Mechanist ({B}): "Whenever Ashnod attacks, you may
    sacrifice another creature. If you do, create a tapped Powerstone
    token." Each attack from the turn after its cast, each Powerstone a mana
    each of your later turns from the next while it stays: the sum of 0.42 x
    a turn's weight x the token's turns there, on the turns another creature is there
    (0.688 of a one-mana creature's attacks; fewer early, when a Powerstone lasts)."""
    attacks = turn_weights(1, board, "creature", wait=1)
    hand = to_give(
        (
            (
                turn,
                w * board.attack_rate * mana_impact._lasting(turn, board, 1, "other"),
            )
            for turn, w in attacks
        ),
        board,
    )
    card = test_card("Ashnod, Flesh Mechanist")
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_attack_creature_cost_repeats_a_kill(board):
    """Terror Ballista ({7}): "Whenever this creature attacks, you may
    sacrifice another creature. When you do, destroy target creature an
    opponent controls." Each attack from the turn after
    its cast, taking an opposing creature when there is one that turn (0.2735), where
    another of yours is there to give (0.853 of a seven-mana creature's attacks): 0.2332."""
    kills = (
        (
            turn,
            weight
            * board.attack_rate
            * (1 - board.none_named("theirs", 1.0, board.players("theirs"), turn=turn)),
        )
        for _cast, weights in arrival_profiles(7, board, "creature", 1)
        for turn, weight in weights
    )
    rep = to_give(kills, board)
    card = test_card("Terror Ballista")
    assert impact(card, board, "theirs")[0] == pytest.approx(rep, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_creature_cost_on_attacking_repeats_a_draw(board):
    """Kor, Cause of Vengeance ({1}{R}{W}{B}): "Whenever you attack, you may
    sacrifice another creature. If you do, draw a card, then Klingons and
    Warriors you control get +2/+2 until end of turn." The "you may" is the
    cost's, no option of the draw's own (plan E35's R6 holds it back no
    more): 0.95 x 0.42 x 1.9252 = 0.7682, on the 0.813 of those turns another
    creature is there: 0.6242."""
    card = test_card("Kor, Cause of Vengeance")
    (link,) = draw_links(card)
    assert link.sacrifices == 1
    assert not link.optional
    assert not link.conditional
    assert not link.unpriced
    uses = to_give(turn_weights(4, board, "creature"), board)
    hand = DELIVERED * board.attack_rate * uses
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_untyped_creature_you_sacrifice_is_yours(board):
    """Caesar, Legion's Emperor ({1}{R}{W}{B}): "Whenever you attack, you may
    sacrifice another creature. When you do, choose two — • Create two 1/1
    … Soldier creature tokens … • You draw a card and you lose 1 life. • …"
    phase leaves the sacrificed creature's controller untyped; the option is
    the controller's own, and "To sacrifice a permanent, its controller
    moves it" (CR 701.21a), so it is a creature of yours given up, a cost
    (CR 118.12), and the draw mode reads as Kor's draw does: 0.95 x 0.42 x
    1.9252 x 0.813 = 0.6242."""
    card = test_card("Caesar, Legion's Emperor")
    (link,) = draw_links(card)
    assert link.sacrifices == 1
    assert not link.optional
    assert not link.conditional
    assert not link.unpriced
    uses = to_give(turn_weights(4, board, "creature"), board)
    hand = DELIVERED * board.attack_rate * uses
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("name", ["Brain Gorgers", "Prowling Pangolin"])
def test_a_creature_another_player_sacrifices_is_no_cost_of_yours(name):
    """ "When you cast this spell, any player may sacrifice a creature of their
    choice. If a player does, counter Brain Gorgers." / "When this creature
    enters, any player may sacrifice two creatures of their choice. If a
    player does, sacrifice this creature." (Prowling Pangolin): the
    sacrifice is another player's to make, its controller untyped too; no
    creature of yours is given up."""
    for tree in trees_for(test_card(name)):
        assert not paid_on_resolution(tree)
        for unit in tree.units:
            assert not any(
                creatures_given_up(unit.node, node, up_to=True)
                for node in iter_typed_nodes(unit.node)
            )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_blight_is_not_this_ruling(board):
    """Not covered as worded, so read as before (and listed for the owner):
    Scuzzback Scrounger's "you may blight 1. If you do, create a Treasure
    token" puts a -1/-1 counter on a creature, it gives none up: 0.70 x
    0.5921 = 0.4145 on limited, once, the turn after its cast (its first
    main phase has passed) while the copy is still out (its rate is above
    it)."""
    scuzzback = test_card("Scuzzback Scrounger")
    assert all(link.conditional for link in mana_links(scuzzback))
    once = COND * sum(w for _t, w in once_after(2, board, "creature", 1))
    assert once == pytest.approx(
        COND
        * {"limited": 0.5921, "brawl": 0.5693, "commander": 0.5396}[
            board.name
        ],  # repinned: Brawl length 8.225 (slice L)
        rel=WITHIN,
    )
    assert mana_made(scuzzback, board) == pytest.approx(once, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_one_mana_is_asked_each_time_it_can_be_paid(board):
    """Mind's Eye ({5}): "Whenever an opponent draws a card, you may pay {1}.
    If you do, draw a card." One mana is there again each time: 0.95 x 0.70 at each of
    an opponent's draws over the turns it is out (1.78 on limited), their draw step
    (CR 504.1) and what their cards draw beside it, 1.25 a turn as counted: 1.48 cards,
    three opponents' on Commander (0.45 when it was held to one draw a game). HIGH:
    nobody counts how often the mana is paid."""
    draws = 1.25 * board.opponents * _out(5, board, "other")
    card = test_card("Mind's Eye")
    hand = DELIVERED * COND * draws
    assert cards_gained(card, board) == pytest.approx(hand, rel=0.03)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_creature_or_artifact_given_up_stays_a_condition(board):
    """Beetle-Headed Merchants ({4}{B}): "Whenever this creature attacks, you
    may sacrifice another creature or artifact. If you do, draw a card and
    put a +1/+1 counter on this creature." Not a plain creature: a condition,
    held back, read at the smaller of once (the turn after its cast, CR
    302.6) and its attack rate, each times 0.70: 0.95 x 0.70 x min(0.3899,
    0.42 x the turns it can attack, 0.3879) = 0.2579 on limited."""
    card = test_card("Beetle-Headed Merchants")
    (link,) = draw_links(card)
    assert link.conditional
    assert link.sacrifices == 0
    rep = board.attack_rate * _out(5, board, "creature", 1)
    hand = DELIVERED * COND * min(_late(5, board, "creature"), rep)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_one_shot_creature_cost_is_priced_too(board):
    """Cavalier of Night ({2}{B}{B}{B}): "When this creature enters, you may
    sacrifice another creature. When you do, destroy target creature an
    opponent controls." An enters trigger is a one-shot, and its creature is
    a cost all the same (costs part one, item 2: "whether the ability is
    one-shot or repeating"): no condition, the kill timed at the measured
    level, 0.915 x the timed take (1.0) x 0.7298 = 0.6678 on limited, where another
    creature is there (0.810 / 0.639 / 0.698 of the turns a five-mana card is cast)."""
    card = test_card("Cavalier of Night")
    takes = board.timed_takes((("theirs", board.players("theirs")),), 1.0, 1, out=True)
    hand = board.kill_level * takes * to_give(cast_turns(5, board, "creature"), board)
    assert impact(card, board, "theirs")[0] == pytest.approx(hand, rel=WITHIN)
    assert impact(card, board, "theirs")[0] == pytest.approx(
        {
            "limited": 0.6804 * 0.810,  # from the code
            "brawl": 0.468 * 0.639,
            "commander": 0.533 * 0.698,
        }[board.name],
        rel=WITHIN,
    )


def test_the_no_rate_words_match_what_the_blockers_say():
    """Each word the death family's delivery test emits for a delivery with
    no rate (an ability on another permanent, a delayed trigger, a delivery
    the number has no rate for) is one ``impact.repeat_rated`` reads as no
    rate, so a reworded blocker fails here, not silently."""
    words = [
        *delivery_blockers("granted:triggered:attacks", repeatable=True),
        *delivery_blockers("delayed", repeatable=True),
        *delivery_blockers("on_resolution", repeatable=True),
    ]
    assert len(words) == 3
    for word in words:
        assert not repeat_rated("triggered:phase", (word,))
    assert repeat_rated("triggered:phase", ())
