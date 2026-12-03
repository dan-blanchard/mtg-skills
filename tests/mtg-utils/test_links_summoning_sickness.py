"""One summoning-sickness read (ADR-0070's amendment "one summoning-sickness
read"): ``deaths.summoning_sick``, read by the removal and card-draw numbers
and ``bodies`` through ``impact.sick_wait``.

CR 302.6: "A creature's activated ability with the tap symbol or the untap
symbol in its activation cost can't be activated unless the creature has
been under its controller's control continuously since their most recent
turn began. A creature can't attack unless it has been under its
controller's control continuously since their most recent turn began." So a
use that needs the card's own attack waits a turn: "whenever this creature
attacks", "becomes blocked", "deals combat damage to a player", exert, a
boast ("Activate only if this creature attacked this turn", CR 702.142a).
Haste lifts the wait (CR 702.10b); vigilance does not ("Attacking doesn't
cause creatures with vigilance to tap", CR 702.20b). A blocker asks no time
under its controller's control (CR 509.1a), so an event its block sets off
as well as its attack waits only as far as its attack goes. An Equipment's
or Aura's trigger on the attached creature's combat does not wait: that
creature need not have arrived with the card.

Real cards (ADR-0056) through the public entries on the real boards, each
worked by hand from its oracle text within a two-sided range, and each
tight enough to fail on the old reading (no wait). The figures in the
comments are LIMITED's: an attack on 0.42 of a creature's turns, an attacker
blocked 0.25 of the time, a creature blocking on 0.10 of an opponent's
turns, the delivered share 0.95; a creature's turns out from its cast turn
(and from the turn after): mana value 2 2.7708 (1.9390), 3 2.2711 (1.4751),
5 1.6136 (0.9235), 6 1.2828 (0.7201), 7 1.3102 (0.7301).
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import summoning_sick
from mtg_utils._analysis.links.draw_impact import cards_gained, inputs
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_profiles,
    card_per_use,
    counted_links,
    impact,
    once_after,
    per_use,
    repeat_reading,
    sick_wait,
    turn_weights,
    turns_out,
    uses,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005

DELIVERED = inputs()["delivered_share"]["value"]
COND = inputs()["condition"]["value"]
FREE_PLAY = inputs()["stated"]["impulse_until_end_of_next_turn"]["value"]
PLAY_THIS_TURN = inputs()["stated"]["impulse_this_turn"]["value"]


def _sick(name: str) -> list[bool]:
    """The one read, unit by unit, of every face of the card."""
    return [
        summoning_sick(tree, unit)
        for tree in trees_for(test_card(name))
        for unit in tree.units
    ]


@pytest.mark.parametrize(
    ("name", "waits"),
    [
        # "Whenever Yennett attacks": vigilance lifts no wait (CR 702.20b)
        ("Yennett, Cryptic Sovereign", True),
        # "Whenever this creature deals combat damage to a player"
        ("Shadowmage Infiltrator", True),
        # "Whenever this creature becomes blocked"
        ("Saprazzan Heir", True),
        # "blocks or becomes blocked by a creature": its attack's half waits
        ("Engulfing Slagwurm", True),
        # boast (CR 702.142a)
        ("Tuskeri Firewalker", True),
        # "Flying, haste … exert this creature as it attacks" (CR 702.10b)
        ("Glorybringer", False),
        # "Whenever equipped creature becomes blocked": an Equipment's
        ("Trailblazer's Torch", False),
        # "At the beginning of your upkeep": no attack, no {T}
        ("Dark Confidant", False),
    ],
)
def test_the_one_read(name, waits):
    assert any(_sick(name)) is waits


def test_a_round_with_no_attack_keeps_only_its_blocks():
    """``Board.combat_rate`` with ``attacking=False``: a creature that can't
    attack yet still blocks (CR 509.1a), on 0.10 of an opponent's turns."""
    b = LIMITED
    assert b.combat_rate("becomes_blocked", attacking=False) == 0
    assert b.combat_rate("damage_player", attacking=False) == 0
    assert b.combat_rate("exerted", attacking=False) == 0
    for event in ("blocks", "blocksorbecomesblocked", "damage_creature"):
        assert b.combat_rate(event, attacking=False) == pytest.approx(b.blocks)
    assert b.combat_rate("attacksorblocks", attacking=False) == pytest.approx(
        min(1.0, b.blocks)
    )


def _swept_from(card: dict, mana_value: int, board, wait: int) -> float:
    """A "deals combat damage to a player" sweep held back by its "you may
    pay … If you do", at its own rate: on each turn out (from the turn after
    the cast with ``wait``), 0.42 x (1 - 0.25) uses, each taking what that
    turn's board holds (``per_use`` by turn; the condition value is in it).
    Under one use a game, so what it takes is no more than the uses times
    each one's take (``impact.link_impact``)."""
    (link,) = counted_links(card)
    again = repeat_reading(link, link.unpriced, event_rated=True)
    assert again is not None
    rate = board.attack_rate * (1 - board.blocked)
    weights = turn_weights(mana_value, board, "creature", wait=wait)
    assert sum(rate * w for _t, w in weights) < 1
    return sum(
        rate * w * per_use(again, board, "theirs", "creature", turn)
        for turn, w in weights
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_bounce_on_combat_damage_to_a_player_waits(board):
    """Dromar, the Banisher ({3}{W}{U}{B}, a 6/6 flyer): "Whenever Dromar
    deals combat damage to a player, you may pay {2}{U}. If you do, choose a
    color, then return all creatures of that color to their owners' hands."
    It can't attack the turn it arrives (CR 302.6): 0.42 x 0.75 x 0.7201 =
    0.2268 uses on limited, not 0.42 x 0.75 x 1.2828 = 0.4041; each takes
    that turn's creatures of the colour: 0.2556 creatures on limited (0.4554
    with no wait), 1.5185 in Commander (2.4150)."""
    card = test_card("Dromar, the Banisher")
    hand = _swept_from(card, 6, board, wait=1)
    assert impact(card, board, "theirs")[0] == pytest.approx(hand, rel=WITHIN)
    assert hand < 0.75 * _swept_from(card, 6, board, wait=0)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_sweep_on_combat_damage_to_a_player_waits(board):
    """Oros, the Avenger ({3}{R}{W}{B}, a 6/6 flyer): "Whenever Oros deals
    combat damage to a player, you may pay {2}{W}. If you do, Oros deals 3
    damage to each nonwhite creature." The same uses as Dromar's, each
    taking that turn's nonwhite creatures of 3 toughness or less: 0.1595 on
    limited (0.2842 with no wait), 0.7343 in Commander (1.1679)."""
    card = test_card("Oros, the Avenger")
    hand = _swept_from(card, 6, board, wait=1)
    assert impact(card, board, "theirs")[0] == pytest.approx(hand, rel=WITHIN)
    assert hand < 0.75 * _swept_from(card, 6, board, wait=0)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_vigilance_creature_still_waits_to_attack(board):
    """Yennett, Cryptic Sovereign ({2}{W}{U}{B}): "Flying, vigilance, menace.
    Whenever Yennett attacks, reveal the top card of your library. You may
    cast it without paying its mana cost if its mana value is odd. If you
    don't cast it, draw a card." Vigilance keeps the attack from tapping it
    (CR 702.20b), not from waiting out summoning sickness (CR 302.6). Each
    attack from the turn after the cast, 0.42 x 0.9235 = 0.3879 uses, draws
    a card (0.95) and offers a free cast (the longer play window's stated
    share, 0.75, at 0.95): 0.95 x 0.3879 x 1.75 = 0.6449 cards on limited,
    not 0.95 x 0.42 x 1.6136 x 1.75 = 1.1267. The free cast is optional, so
    held back: it reads the fewer of its rate's uses and once, the turn after
    the cast (0.5704 on Brawl, under its rate's 0.6941: 1.0658 cards)."""
    attacks = board.attack_rate * turns_out(5, board, "creature", wait=1)
    late = sum(w for _t, w in once_after(5, board, "creature", 1))
    hand = DELIVERED * (attacks + FREE_PLAY * min(attacks, late))
    card = test_card("Yennett, Cryptic Sovereign")
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)
    early = board.attack_rate * turns_out(5, board, "creature")
    assert hand < 0.8 * DELIVERED * early * (1 + FREE_PLAY)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_draw_on_combat_damage_to_a_player_waits(board):
    """Shadowmage Infiltrator ({1}{U}{B}): "Fear. Whenever this creature
    deals combat damage to a player, you may draw a card." An optional
    trigger, held back and read at its rate (fewer uses than once): each
    unblocked attack from the turn after the cast, 0.95 x 0.42 x 0.75 x
    1.4751 = 0.4414 cards on limited, not 0.95 x 0.42 x 0.75 x 2.2711 =
    0.6796; or once, the turn after the cast, where that is fewer (0.95 x
    0.6582 = 0.6253 on Brawl)."""
    rate = board.attack_rate * (1 - board.blocked)
    late = sum(w for _t, w in once_after(3, board, "creature", 1))
    hand = DELIVERED * min(rate * turns_out(3, board, "creature", wait=1), late)
    card = test_card("Shadowmage Infiltrator")
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)
    assert hand < 0.8 * DELIVERED * rate * turns_out(3, board, "creature")


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_block_or_being_blocked_waits_only_for_its_attack(board):
    """Engulfing Slagwurm ({5}{G}{G}): "Whenever this creature blocks or
    becomes blocked by a creature, destroy that creature." On the round it
    arrives it can block (CR 509.1a) but not attack (CR 302.6): 0.10 uses;
    later rounds 0.10 + 0.42 x 0.25 = 0.205. Its arrival turns weigh 1.3102 -
    0.7301 = 0.5801 on limited: 0.10 x 0.5801 + 0.205 x 0.7301 = 0.2077
    creatures, not 0.205 x 1.3102 = 0.2686."""
    whole = board.combat_rate("blocksorbecomesblocked")
    later = turns_out(7, board, "creature", wait=1)
    arriving = turns_out(7, board, "creature") - later
    hand = board.blocks * arriving + whole * later
    card = test_card("Engulfing Slagwurm")
    assert impact(card, board, "theirs")[0] == pytest.approx(hand, rel=WITHIN)
    assert hand < 0.9 * whole * turns_out(7, board, "creature")
    (link,) = counted_links(card)
    assert sick_wait(link, board) == (0, pytest.approx(board.blocks / whole))


def _boasted(board, wait: int) -> float:
    """Uses of a {1} boast of a 3-drop creature (E28's measured use rate for
    a mana cost of 1 and the mana left, on the turns it attacked)."""
    total = 0.0
    for cast, weights in arrival_profiles(3, board, "creature"):
        for turn, weight in weights:
            if turn < cast + wait:
                continue
            left = board.on_turn(board.your_mana, turn) - 1
            left -= 3 if turn == cast else 0.0
            total += weight * board.attack_rate * board.use_rate("mana", 1, left)
    return total


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_boast_waits_for_its_attack(board):
    """Tuskeri Firewalker ({2}{R}): "Boast — {1}: Exile the top card of your
    library. You may play that card this turn. (Activate only if this
    creature attacked this turn and only once each turn.)" It can't have
    attacked on the turn it arrives (CR 302.6, 702.142a): the boast's uses
    start the turn after, each a card played at the shorter window's stated
    share, its "Activate only if" also read as a condition by the card-draw
    family (0.70; the review of slice 2c's finding 2, left open): 0.95 x 0.70
    x that share x the uses, 0.0788 cards on limited, not 0.0962."""
    each = DELIVERED * COND * PLAY_THIS_TURN
    hand = each * _boasted(board, wait=1)
    card = test_card("Tuskeri Firewalker")
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)
    assert hand < 0.9 * each * _boasted(board, wait=0)


# ── what must not move ─────────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_haste_lifts_the_wait(board):
    """Glorybringer ({3}{R}{R}): "Flying, haste. You may exert this creature
    as it attacks. When you do, it deals 4 damage to target non-Dragon
    creature an opponent controls." Haste lets it attack the turn it arrives
    (CR 702.10b): exerted on half its attacks from the cast turn, 0.21 x
    1.6136 = 0.3389 uses on limited (0.21 x 0.9235 = 0.1939 if it waited),
    each one kill as the board reads it."""
    card = test_card("Glorybringer")
    (link,) = counted_links(card)
    assert sick_wait(link, board) == (0, None)
    hand = board.attack_rate / 2 * turns_out(5, board, "creature")
    assert uses(link, 5, board, "theirs", "creature") == pytest.approx(hand, rel=WITHIN)
    assert impact(card, board, "theirs")[0] == pytest.approx(
        hand * card_per_use(card, link, board, "theirs"), rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_equipments_trigger_on_its_creature_does_not_wait(board):
    """Trailblazer's Torch ({4}, Equip {1}): "Whenever equipped creature
    becomes blocked, it deals 2 damage to each creature blocking it." The
    creature it is on need not have arrived with it, so no wait: at its
    rate, 0.42 x 0.25 a turn on each turn out from its cast, on the share of
    them you have a creature to carry it (0.2226 uses on limited, 0.1351 if
    it waited a turn)."""
    card = test_card("Trailblazer's Torch")
    (link,) = counted_links(card)
    assert sick_wait(link, board) == (0, None)
    again = repeat_reading(link, link.unpriced, event_rated=True)
    assert again is not None

    def hand(wait: int) -> float:
        return sum(
            board.attack_rate * board.blocked * w * board.carried(turn)
            for turn, w in turn_weights(4, board, "other", wait=wait)
        )

    assert uses(again, 4, board, "theirs", "other") == pytest.approx(
        hand(0), rel=WITHIN
    )
    assert hand(1) < 0.8 * hand(0)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_upkeep_trigger_does_not_wait_out_sickness(board):
    """Dark Confidant ({1}{B}): "At the beginning of your upkeep, reveal the
    top card of your library and put that card into your hand. You lose life
    equal to its mana value." No attack and no {T}: no summoning sickness.
    Its first upkeep is the turn after the cast because the cast turn's
    upkeep has passed: 0.95 x 1.9390 = 1.8420 cards on limited."""
    card = test_card("Dark Confidant")
    assert all(not link.sick for link in draw_links(card))
    hand = DELIVERED * turns_out(2, board, "creature", wait=1)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)
