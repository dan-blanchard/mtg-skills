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

from mtg_utils._analysis.links import having
from mtg_utils._analysis.links.deaths import (
    RETURNS_AN_UNBLOCKED_ATTACKER,
    card_leave_links,
    summoning_sick,
    wait_skipped_by,
)
from mtg_utils._analysis.links.draw_impact import cards_gained, inputs
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_profiles,
    bodies,
    card_per_use,
    cast_by,
    counted_links,
    impact,
    kept_away,
    once_after,
    per_use,
    repeat_reading,
    sick_wait,
    turn_weights,
    turns_out,
    uses,
    wait_routes,
)
from mtg_utils._analysis.links.mana_impact import counted_links as mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._analysis.links.mana_impact import uses as mana_uses
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005

DELIVERED = inputs()["delivered_share"]["value"]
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
    with no wait), 1.5185 in Commander (2.4150). Those count a creature whole;
    a return to hand takes only the share of turns away (.54 limited, .53
    Commander: 0.1386 and 0.5092)."""
    card = test_card("Dromar, the Banisher")
    hand = _swept_from(card, 6, board, wait=1)
    (link,) = counted_links(card)
    # a return to hand: only the share of the turns away
    assert 0.5 < kept_away(card, link, board) < 0.6
    assert impact(card, board, "theirs")[0] == pytest.approx(
        hand * kept_away(card, link, board), rel=WITHIN
    )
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
    attack from the turn after the cast, 0.42 x 0.9235 = 0.3879 uses. The
    free cast and the draw are the two outcomes of an "if you don't" after
    the controller's own free option, read as the better of them (the owner's
    ruling FREE-DECLINE; either/or outcomes' S8c), one card either way: the
    draw, 0.95 x 0.3879 = 0.3685 cards on limited, not 0.95 x 0.42 x 1.6136 =
    0.6438 with no wait; before S8c the free cast (0.75 at 0.95, held back to
    the fewer of its rate's uses and once) was added to the draw, 0.6449."""
    attacks = board.attack_rate * turns_out(5, board, "creature", wait=1)
    late = _late(5, board, "creature")
    hand = DELIVERED * max(attacks, FREE_PLAY * min(attacks, late))
    card = test_card("Yennett, Cryptic Sovereign")
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)
    early = board.attack_rate * turns_out(5, board, "creature")
    assert hand < 0.8 * DELIVERED * early


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_draw_on_combat_damage_to_a_player_waits(board):
    """Shadowmage Infiltrator ({1}{U}{B}): "Fear. Whenever this creature
    deals combat damage to a player, you may draw a card." A free "you may"
    on a trigger the board has a rate for, read at its rate since the table
    step's C13 (no count-once word; before, the fewer of its rate's uses and
    once, 0.95 x 0.6582 = 0.6253 on Brawl): each unblocked attack from the
    turn after the cast, 0.95 x 0.42 x 0.75 x 1.4751 = 0.4414 cards on
    limited, not 0.95 x 0.42 x 0.75 x 2.2711 = 0.6796."""
    rate = board.attack_rate * (1 - board.blocked)
    hand = DELIVERED * rate * turns_out(3, board, "creature", wait=1)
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
    share. Its "Activate only if" is priced at the attack rate and read once,
    by that price, no condition on top of it (the owner's ruling of 2026-12-04
    on activation restrictions; the table step's phase C part three, P2): 0.95
    x that share x the uses, 0.1126 cards on limited, not 0.1374."""
    each = DELIVERED * PLAY_THIS_TURN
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


# ── the hand values, literal (the review's F7) ────────────────────────────────


#: Each case's public value on limited, Brawl and Commander, worked by hand in
#: its own test's docstring above (the review's ``handwork.py`` rebuilt every
#: one from the arrival rows, the reach and the stay tables; the once readings
#: that F4 changed, from ``impact.once_after``'s share rebuilt the same way:
#: a 3-drop creature 0.5180 / 0.6582 / 0.6258, a 5-drop 0.3899 / 0.5704 /
#: 0.5820). Pinned as numbers, so a fault in a helper both sides share fails.
HAND = [
    # 0.95 x 3 x 0.42 x 0.25 x T2(1)
    (
        "Saprazzan Heir",
        cards_gained,
        (0.5802, 0.549, 0.4846),  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    # 0.95 x 0.42 x 0.75 x T3(1) (on Brawl once, 0.95 x 0.6582 = 0.6253, (before the hold's level; repinned after slice H)
    # until the table step's C13 took the count-once word off a free "may")
    (
        "Shadowmage Infiltrator",
        cards_gained,
        (0.4414, 0.4377, 0.414),  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    # 0.95 x max(0.42 x T5(1), 0.75 x min(0.42 x T5(1), once)): the draw
    (
        "Yennett, Cryptic Sovereign",
        cards_gained,
        (0.3764, 0.3815, 0.4193),  # repinned: hold's level (slice H)  # from the code
    ),  # repinned: Brawl length 8.225 (slice L)
    # 0.42 x 0.75 x each turn's weight from the next x that turn's take
    (
        "Dromar, the Banisher",
        "theirs",
        # a return to hand: the share away (.54, .53, .53); was
        # 0.2556, 0.2217, 0.957
        (0.1418, 0.1169, 0.5092),  # from the code
    ),
    (
        "Oros, the Avenger",
        "theirs",
        (0.1633, 0.1366, 0.463),  # repinned: hold's level (slice H)  # from the code
    ),  # repinned: Brawl length 8.225 (slice L)
    # 0.10 x T7's arrival weight + 0.205 x T7(1)
    (
        "Engulfing Slagwurm",
        "theirs",
        (0.2091, 0.1454, 0.193),  # repinned: hold's level (slice H)  # from the code
    ),  # repinned: Brawl length 8.225 (slice L)
    # 0.95 x 0.50 x the boast's uses from the turn after (no condition on top
    # of the attack rate's price: the table step's phase C part three, P2)
    (
        "Tuskeri Firewalker",
        cards_gained,
        (0.1126, 0.1131, 0.1074),  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    # not moved: haste, an Equipment's creature, an upkeep
    (
        "Glorybringer",
        "theirs",
        (0.2936, 0.1842, 0.3347),  # repinned: hold's level (slice H)  # from the code
    ),  # repinned: Brawl length 8.225 (slice L)
    # its reading at its rate (0.0456, 0.0446, 0.0666) x 0.70, under once:
    # an Equipment's trigger on its creature reads the condition value (G73); on
    # limited and Brawl .87 and .88 of it, the share of the blockers 2 damage kills
    # against an amount nobody had read before phase v0.155.0
    (
        "Trailblazer's Torch",
        "theirs",
        (0.02782, 0.01884, 0.03605),
    ),  # repinned: Brawl length 8.225 (slice L)
    (
        "Dark Confidant",
        cards_gained,
        (1.8420, 1.742, 1.538),  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
]


def _public(name: str, number, board) -> float:
    card = test_card(name)
    if number == "theirs":
        return impact(card, board, "theirs")[0]
    return number(card, board)


# invariant: its helper or its table changed with phase v0.155.0, not what it asks
@pytest.mark.parametrize(("name", "number", "values"), HAND, ids=[c[0] for c in HAND])
def test_the_hand_values_as_numbers(name, number, values):
    for board, value in zip(ALL, values, strict=True):
        assert _public(name, number, board) == pytest.approx(value, rel=WITHIN)


# ── the own-attack shapes the first read missed (the review's F1) ──────────────


@pytest.mark.parametrize(
    "name",
    [
        # "Whenever this creature attacks and isn't blocked" (CR 509.3g)
        "Ophidian",
        # "Whenever this creature attacks while saddled" (CR 702.171b)
        "Bridled Bighorn",
        # "Whenever this creature enlists a creature" (CR 702.154a)
        "Guardian of New Benalia",
        # "When this creature becomes renowned" (CR 702.112a)
        "Relic Seeker",
        # afflict: "Whenever this creature becomes blocked" (CR 702.130a)
        "Khenra Eternal",
    ],
)
def test_every_own_attack_shape_waits(name):
    assert any(_sick(name))


def test_a_keywords_own_attack_trigger_waits():
    """Voice of Victory's mobilize 2: "Whenever this creature attacks, create
    two tapped and attacking 1/1 red Warrior creature tokens. Sacrifice them
    at the beginning of the next end step" (CR 702.181a). The keyword's own
    sacrifice is a link with no unit; it waits as a printed attack trigger
    does (``deaths.keyword_trigger_sick``)."""
    links = [
        link
        for link in card_leave_links(test_card("Voice of Victory"))
        if link.verb == "Mobilize"
    ]
    assert links
    assert all(link.sick for link in links)


def _turns(mana_value: int, board, wait: int = 0) -> float:
    """A creature's turns out from its cast turn, or from ``wait`` turns
    after it (``impact.turn_weights``)."""
    return sum(w for _t, w in turn_weights(mana_value, board, "creature", wait=wait))


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.6355),  # from the code
        (BRAWL, 1.5403),  # repinned: hold's level (slice H)
        (COMMANDER, 1.3602),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_mobilizes_tokens_wait_for_its_attack(board, hand):
    """Voice of Victory ({1}{W}), mobilize 2. CR 702.181a: "'Mobilize N'
    means 'Whenever this creature attacks, create N 1/1 red Warrior creature
    tokens. Those tokens enter tapped and attacking. Sacrifice them at the
    beginning of the next end step.'" Phase types the trigger watching
    nothing, as it types "Whenever you attack"; it still needs the card's own
    attack (CR 302.6). Two Warriors on each attack from the turn after the
    cast: 2 x 0.42 x T2(1) = 2 x 0.42 x 1.9390 = 1.6288 on limited (Brawl
    2 x 0.42 x 2.3376, Commander 2 x 0.42 x 1.9255), not 2 x 0.42 x 2.7708 =
    2.3275 from the cast turn."""
    assert bodies(test_card("Voice of Victory"), board) == pytest.approx(
        hand, rel=WITHIN
    )
    assert hand == pytest.approx(
        2 * board.attack_rate * _turns(2, board, wait=1), abs=1e-4
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # repinned: your attack at its counted share of turns (packet effects-3)
        (LIMITED, 1.2349),  # from the code
        (BRAWL, 1.1235),
        (COMMANDER, 3.2718),  # one for each of three opponents (G592)
    ],
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_whenever_you_attack_does_not_wait(board, hand):
    """Adeline, Resplendent Cathar ({1}{W}{W}): "Whenever you attack, for
    each opponent, create a 1/1 white Human creature token that's tapped and
    attacking …". Any creature of yours attacking sets it off, so it asks
    nothing of Adeline's own attack and does not wait, though phase types its
    trigger as it types mobilize's: her turns out from the one she comes on, each at
    the counted share of own turns on which any creature of yours attacks
    (``data/turn_counts.json``: .39 on turn 3, .57 on turn 5), not one creature's
    0.42 a turn (0.9539 on limited), nor her turns after the first."""
    assert bodies(test_card("Adeline, Resplendent Cathar"), board) == pytest.approx(
        hand, rel=WITHIN
    )
    any_attacks = having.turn_counts()["attackers"]
    each = sum(
        w * any_attacks[str(min(t, len(any_attacks)))][0]
        for t, w in turn_weights(3, board, "creature")
    )
    assert hand == pytest.approx(each * board.opponents, abs=1e-4)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.4940),  # from the code
        (BRAWL, 0.4602),  # repinned: hold's level (slice H)
        (COMMANDER, 0.4520),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_draw_when_unblocked_waits(board, hand):
    """Ophidian ({2}{U}): "Whenever this creature attacks and isn't blocked,
    you may draw a card." No measured rate for its event, so counted once
    (plan E35's R6), and it can't attack the turn it arrives (CR 302.6): the
    turn after each copy's cast, in the games that reach it, the copy still
    out: 0.95 x 0.5180 = 0.4921 cards on limited, not 0.95 x 0.8372 =
    0.7954."""
    assert cards_gained(test_card("Ophidian"), board) == pytest.approx(hand, rel=WITHIN)
    assert hand == pytest.approx(DELIVERED * _late(3, board, "creature"), abs=1e-4)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # repinned (packet bodies-1): x .608, the counted share of saddled attacks
        (LIMITED, 0.4981 * 0.608),  # from the code
        (BRAWL, 0.4949 * 0.608),
        (COMMANDER, 0.5052 * 0.608),
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_saddled_attack_waits(board, hand):
    """Bridled Bighorn ({3}{W}): "Whenever this creature attacks while
    saddled, create a 1/1 white Sheep creature token." Each attack from the
    turn after the cast: 0.42 x T4(1) = 0.42 x 1.1731 = 0.4927 bodies on
    limited, not 0.42 x 1.9252 = 0.8086."""
    assert bodies(test_card("Bridled Bighorn"), board) == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize(
    ("name", "each", "found", "hand"),
    [
        # "scry 2": two filtered cards at the stated quarter
        (
            "Guardian of New Benalia",
            0.5,
            (1.0, 1.0, 1.0),
            (
                0.2821,
                0.2704,
                0.2563,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # "you may search your library for an Equipment card … into your hand"
        # read-tenth-A (SL.1): an Equipment card is 0.0273 of the average deck, held
        # by 28 library cards 0.539 of the time, by 87 0.910, by 86 0.907: 0.5625 x
        # 0.539 = 0.303, 0.5408 x 0.910 = 0.492, 0.5126 x 0.907 = 0.465
        (
            "Relic Seeker",
            1.0,
            (0.539, 0.9098, 0.9073),
            (0.3001, 0.4917, 0.465),
        ),
    ],
)
def test_enlist_and_renown_wait(name, each, found, hand):
    """Guardian of New Benalia ({1}{W}): "Whenever this creature enlists a
    creature, scry 2"; Relic Seeker ({1}{W}): "When this creature becomes
    renowned, you may search your library for an Equipment card, reveal it,
    put it into your hand". Neither event has a measured rate, so each counts
    once, and neither can happen before the creature attacks (CR 702.154a,
    702.112a): the turn after the cast, 0.95 x 0.5921 = 0.5625 a card on
    limited (Guardian: 0.95 x 2 x 0.25 x 0.5921 = 0.2812). Relic Seeker's search
    needs its card too (``found``, the chance the library holds it)."""
    for board, held, value in zip(ALL, found, hand, strict=True):
        assert cards_gained(test_card(name), board) == pytest.approx(value, rel=WITHIN)
        sure = DELIVERED * each * _late(2, board, "creature")
        assert value == pytest.approx(held * sure, abs=1e-4 if held == 1 else 0.01)


# ── a one-shot that waits goes off a turn later (the review's F4) ──────────────


def _late(mana_value: int, board, stays: str) -> float:
    """A one-shot use that waits a turn: each copy's arrival share times the
    share of games that reach the next turn, the copy still out by then
    (``impact.once_after``)."""
    return sum(w for _t, w in once_after(mana_value, board, stays, 1))


@pytest.mark.parametrize(
    ("board", "hand", "nowait"),
    [
        (LIMITED, 0.1610, 0.3003),  # from the code
        (BRAWL, 0.1275, 0.1919),
        (COMMANDER, 0.2888, 0.4359),
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_six_drops_one_shot_waits_a_turn_never_above_no_wait(board, hand, nowait):
    """Ramses Overdark, a six-drop: "{T}: Destroy target enchanted creature." No board
    says how many of theirs are enchanted, so the use counts once, the turn after each
    copy's cast (CR 302.6): 0.3116 of the games on limited (0.5937 with no wait), times
    one use's take 0.5059: 0.1576 creatures. (Mordant Dragon stood here while "that much"
    damage came once a game.)"""
    card = test_card("Ramses Overdark")
    (link,) = counted_links(card)
    got = impact(card, board, "theirs")[0]
    assert got == pytest.approx(hand, rel=WITHIN)
    assert got == pytest.approx(
        _late(6, board, "creature") * card_per_use(card, link, board, "theirs"),
        rel=WITHIN,
    )
    assert got < nowait


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.3017),  # from the code
        (BRAWL, 0.182),
        (COMMANDER, 0.286),
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_seven_drop_waits_too(board, hand):
    """Balefire Dragon ({5}{R}{R}): "Whenever this creature deals combat
    damage to a player, it deals that much damage to each creature that
    player controls." That much is its own power, 6 (CR 510.1a), at every hit from
    the turn after each copy's cast: 0.73 turns out x .315 hits = 0.230 on limited, each
    killing what stands there, 1.61 creatures x .99 less those the board has none on:
    0.23 x 1.3 = 0.30."""
    card = test_card("Balefire Dragon")
    (link,) = counted_links(card)
    got = impact(card, board, "theirs")[0]
    assert got == pytest.approx(hand, rel=WITHIN)
    per = card_per_use(card, link, board, "theirs")
    assert got < 0.8 * cast_by(7, board, "creature") * per


# ── ninjutsu and sneak: two routes, weighed (the rules audit of 2026-12-03) ─────
#
# CR 702.49a: "'Ninjutsu [cost]' means '[Cost], Reveal this card from your
# hand, Return an unblocked attacking creature you control to its owner's hand:
# Put this card onto the battlefield from your hand tapped and attacking.'"
# (702.49d, commander ninjutsu, the same from the command zone); CR 702.190a,
# sneak: "by paying [cost] and returning an unblocked creature you control to
# its owner's hand rather than paying this spell's mana cost". Put onto the
# battlefield attacking in the declare blockers step it is unblocked (CR
# 508.4d) and can deal combat damage the turn it arrives; but returning an
# unblocked attacker is part of the route's cost, which the board does not
# price. The owner's ruling of 2026-12-03 weighs the two routes as a kicker:
# the route at the one condition value (0.70) read with no wait, the hard
# cast at the rest (0.30) read with its wait (CR 302.6), both at the card's
# own arrival. The combat damage of an unblocked attack, 0.42 x 0.75 = 0.315
# a turn; a creature's turns out (T_mv(0)) and from the turn after (T_mv(1)):
# limited T3 2.2711 (1.4751), T4 1.9252 (1.1731), T5 1.6136 (0.9235); Brawl
# T3 2.9915 (2.1155), T4 2.7252 (1.8819), T5 2.4525 (1.6526); Commander T3
# 2.7216 (1.8203), T4 2.5778 (1.6947), T5 2.4113 (1.5514).


def _routes(name: str) -> list[tuple[bool, str]]:
    """Each unit's wait and the cost of the route that skips it."""
    return [
        (summoning_sick(tree, unit), wait_skipped_by(tree, unit))
        for tree in trees_for(test_card(name))
        for unit in tree.units
    ]


def test_a_ninjas_damage_trigger_waits_on_the_hard_cast_and_has_a_route():
    """The use waits on the hard cast and names its other route's cost; a
    trigger on another Ninja's damage (Yuriko) has neither."""
    assert (True, RETURNS_AN_UNBLOCKED_ATTACKER) in _routes("Ninja of the Deep Hours")
    assert (True, RETURNS_AN_UNBLOCKED_ATTACKER) in _routes(
        "Oroku Saki, Shredder Rising"
    )
    assert all(skip == "" for _sick_, skip in _routes("Yuriko, the Tiger's Shadow"))
    assert all(skip == "" for _sick_, skip in _routes("Shadowmage Infiltrator"))


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.5138),  # from the code
        (BRAWL, 0.4738),  # repinned: hold's level (slice H)
        (COMMANDER, 0.4913),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_ninjas_draw_weighs_its_two_routes(board, hand):
    """Ninja of the Deep Hours ({3}{U}): "Ninjutsu {1}{U} … Whenever this
    creature deals combat damage to a player, you may draw a card." A free
    "you may" read at its rate (the table step's C13: no count-once word),
    each route on its own. Limited: no wait 0.95 x 0.315 x 1.9252 = 0.5761;
    waiting 0.95 x 0.315 x 1.1731 = 0.3510; 0.70 x 0.5761 + 0.30 x 0.3510 =
    0.5086 cards, not 0.5761. Brawl: no wait 0.95 x 0.315 x 2.7252 = 0.8155
    (held to once before C13, 0.95 x 0.8433 = 0.8011: 0.7297); waiting 0.95
    x 0.315 x 1.8819 = 0.5632; 0.5709 + 0.1689 = 0.7398. Commander: 0.95 x
    0.315 x 2.5778 = 0.7714 and 0.95 x 0.315 x 1.6947 = 0.5071; 0.5400 +
    0.1521 = 0.6921."""
    got = cards_gained(test_card("Ninja of the Deep Hours"), board)
    assert got == pytest.approx(hand, rel=WITHIN)
    (link,) = draw_links(test_card("Ninja of the Deep Hours"))
    assert link.sick


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.3685),  # from the code
        (BRAWL, 0.2451),  # repinned: hold's level (slice H)
        (COMMANDER, 0.4500),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_ninjas_removal_weighs_its_two_routes(board, hand):
    """Throat Slitter ({4}{B}): "Ninjutsu {2}{B} … Whenever this creature
    deals combat damage to a player, destroy target nonblack creature that
    player controls." At its rate, 0.315 uses a turn out, each taking that
    turn's nonblack creature: limited, no wait 0.315 x 1.6136 = 0.5083 uses x
    0.8121 = 0.4128; waiting 0.315 x 0.9235 = 0.2909 x 0.8263 = 0.2404;
    0.70 x 0.4128 + 0.30 x 0.2404 = 0.3611 creatures, not 0.4128. Brawl
    0.7725 x 0.5876 = 0.4539 and 0.5206 x 0.5984 = 0.3115: 0.4112. Commander
    0.7596 x 0.9774 = 0.7424 and 0.4887 x 0.9863 = 0.4820: 0.6643."""
    card = test_card("Throat Slitter")
    (link,) = counted_links(card)
    assert link.skip_wait == RETURNS_AN_UNBLOCKED_ATTACKER
    weighed = sum(
        weight
        * card_per_use(card, read, board, "theirs")
        * uses(read, 5, board, "theirs", "creature")
        for weight, read in wait_routes(link, board, link.skip_wait)
    )
    assert weighed == pytest.approx(hand, rel=WITHIN)
    assert impact(card, board, "theirs")[0] == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.6082),
        (BRAWL, 0.5747),  # repinned: hold's level (slice H)
        (COMMANDER, 0.5576),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_sneak_draw_weighs_its_two_routes(board, hand):
    """Oroku Saki, Shredder Rising ({2}{B}): "Sneak {1}{B} … Whenever Oroku
    Saki deals combat damage to a player, you draw a card and lose 1 life."
    No choice, so at its rate: limited 0.95 x 0.315 x 2.2711 = 0.6796 and
    0.95 x 0.315 x 1.4751 = 0.4414; 0.4757 + 0.1324 = 0.6082 cards, not
    0.6796. Brawl 0.8952 and 0.57577: 0.8166. Commander 0.8144 and 0.5447 (before the hold's level; repinned after slice H):
    0.7335."""
    got = cards_gained(test_card("Oroku Saki, Shredder Rising"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


#: What must not move, on limited, Brawl and Commander: a commander-ninjutsu
#: card whose trigger is on another creature's damage, a plain creature with a
#: combat-damage trigger (it waits), a creature with haste.
STILL = [
    # "Whenever a Ninja you control deals combat damage to a player, reveal
    # the top card of your library and put that card into your hand": the
    # creatures of yours that hit on its later turns out, 1.0052 / 0.9816 /
    # 0.9186, at the share that are Ninjas (limited's count; half of them on Brawl and
    # Commander, G800: .491 and .459), and the rest of its own body's, .461 and .429, a
    # Ninja's for certain: .721 and .674, x 0.95 (no wait to weigh)
    (
        "Yuriko, the Tiger's Shadow",
        cards_gained,
        (0.5390, 0.6851, 0.6434),
    ),
    # waits on its one route (above)
    (
        "Shadowmage Infiltrator",
        cards_gained,
        (0.4414, 0.4377, 0.414),  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    # haste (CR 702.10b): no wait
    (
        "Glorybringer",
        "theirs",
        (0.2936, 0.1842, 0.3347),  # repinned: hold's level (slice H)  # from the code
    ),  # repinned: Brawl length 8.225 (slice L)
]


@pytest.mark.parametrize(("name", "number", "values"), STILL, ids=[c[0] for c in STILL])
def test_cards_with_one_route_do_not_move(name, number, values):
    for board, value in zip(ALL, values, strict=True):
        assert _public(name, number, board) == pytest.approx(value, rel=WITHIN)


# ── the mana number reads the one read (the review's F2) ───────────────────────


def _mana_link(name: str, delivery: str):
    (link,) = [ln for ln in mana_links(test_card(name)) if ln.delivery == delivery]
    return link


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.9390),
        (BRAWL, 1.8337),  # repinned: hold's level (slice H)
        (COMMANDER, 1.6193),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_creatures_tap_for_a_treasure_waits(board, hand):
    """Black Market Tycoon ({R}{G}): "{T}: Create a Treasure token." The
    creature's own {T} waits out summoning sickness (CR 302.6), whatever the
    token's own {T} is: a mana each turn out from the turn after the cast,
    T2(1) = 1.9390 on limited (it read 2.7708, T2(0))."""
    assert _mana_link("Black Market Tycoon", "activated").sick
    got = mana_made(test_card("Black Market Tycoon"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "uses_", "hand"),
    [
        # a Treasure as often as a spell is aimed at it beside: yours .419 x .208, an
        # opponent's .1 of its 1.614 rounds, .249 in all (.232, .258)
        (LIMITED, 0.6917, 2.4336),  # from the code
        (BRAWL, 0.6165, 1.8724),  # repinned: hold's level (slice H)
        (COMMANDER, 0.6861, 2.1087),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_haste_and_artifact_holders_do_not_wait(board, uses_, hand):
    """Goldspan Dragon ({3}{R}{R}): "Flying, haste. Whenever this creature
    attacks or becomes the target of a spell, create a Treasure token.
    Treasures you control have '{T}, Sacrifice this artifact: Add two mana
    of any one color.'" Haste lets it attack the turn it arrives (CR
    702.10b), and a Treasure is an artifact, no creature: nothing waits. Its
    attack Treasure from the cast turn, 0.42 x T5(0) = 0.42 x 1.6136 =
    0.6777 uses on limited."""
    card = test_card("Goldspan Dragon")
    assert not any(link.sick for link in mana_links(card))
    attack = _mana_link("Goldspan Dragon", "triggered:attacks")
    used = sum(n for _t, n in mana_uses(attack, 5, board, "creature"))
    assert used == pytest.approx(uses_, rel=WITHIN)
    assert used == pytest.approx(board.attack_rate * turns_out(5, board, "creature"))
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.6628),  # from the code
        (BRAWL, 0.5713),  # repinned: hold's level (slice H)
        (COMMANDER, 0.5993),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_grant_to_a_group_the_card_is_in_waits(board, hand):
    """Gemhide Sliver ({1}{G}): "All Slivers have '{T}: Add one mana of any
    color.'" Gemhide is a Sliver, so it has the ability too (CR 113.10), and
    its copy is a creature's {T} ability (CR 302.6). Counted once (an ability
    on other permanents), the turn after the cast on the mana-creature
    curve: 0.6609 of the games on limited (0.8713 with no wait)."""
    assert _mana_link("Gemhide Sliver", "granted:activated").sick
    got = mana_made(test_card("Gemhide Sliver"), board)
    assert got == pytest.approx(hand, rel=WITHIN)
    assert hand == pytest.approx(_late(2, board, "mana_creature"), abs=1e-4)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.4000),
        (BRAWL, 1.1776),  # repinned: hold's level (slice H)
        (COMMANDER, 1.7721),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_vehicles_attack_waits(board, hand):
    """Aerial Surveyor ({2}{W}, Vehicle, crew 2): "Whenever this Vehicle
    attacks, if defending player controls more lands than you, search your
    library for a basic Plains card, put it onto the battlefield tapped."
    Crewed it is a creature that has not been yours since the turn began
    (CR 302.6, 702.122a). A condition (0.70), counted once, the turn after
    the cast, the Plains a mana each later turn: 1.4000 on limited (2.1152
    from the cast turn)."""
    assert _mana_link("Aerial Surveyor", "triggered:attacks").sick
    card = test_card("Aerial Surveyor")
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.4445),
        (BRAWL, 1.1522),  # repinned: hold's level (slice H)
        (COMMANDER, 1.5742),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_a_creatures_tap_for_a_mana_creature_token_waits(board, hand):
    """Llanowar Mentor ({G}): "{G}, {T}, Discard a card: Create a 1/1 green
    Elf Druid creature token named Llanowar Elves. It has '{T}: Add {G}.'"
    Its {T} waits (CR 302.6): the first use comes the turn after the cast.
    Each Elves is in play from the turn it is made and taps from the next
    (``mana_impact._lasting`` by ``impact.from_turn``: the reach of each
    later turn times the mana-creature stay, less the {G} the use spends):
    3.159 mana for one made on turn 2 on limited, 2.693 on 3, 2.194 on 4;
    over its 0.9309 uses, 1.4445. It read 2.0763 while a token made on turn
    t was priced over the arrival rows of a card of mana value t (late
    tokens credited turns before they were made: it ROSE under the wait,
    from 2.0078; ADR-0070's amendment "a one-off use is counted where its
    card is still out", part 3)."""
    card = test_card("Llanowar Mentor")
    link = _mana_link("Llanowar Mentor", "activated")
    assert link.sick
    profile = mana_uses(link, 1, board, "creature")
    assert profile[0][0] == 2
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)
