"""A card has already missed its own upkeep on the turn it arrives (ADR-0070's
amendment of that name).

The numbers cast a permanent in its controller's main phase (CR 302.1, 301.1,
303.1: "during a main phase of their turn when the stack is empty"), after
that turn's upkeep and draw step (CR 500.1: "A turn consists of five phases,
in this order: beginning, precombat main, combat, postcombat main, and
ending"; CR 501.1: "The beginning phase consists of three steps, in this
order: untap, upkeep, and draw"; CR 603.2b: "When a phase or step begins, all
abilities that trigger 'at the beginning of' that phase or step trigger"). A
trigger at a step of every player's turn that the cast turn has passed goes
off, in the round its card arrives, on each opponent's turn and not on its
controller's own (``impact.passed_step_share``).

Real cards (ADR-0056) through the public entries on the real boards, each
worked by hand from its oracle text and the board's inputs (the board's
reaches and players, data/arrival.json's rows, the stays, the measured
spreads of creature counts and shares by kind, the delivered share;
``~/mtg/tuner-work/cause-graph/impact/slice-arrival-upkeep/handwork.py``,
which calls no library timing, uses or per-use function) within a two-sided
range narrower than the move each test guards. In the hand values, ``T`` is
the weight of a copy's turns out (its arrival share times the reach of the
turn times its stay) and ``A`` the part of it on the turn the copy arrives.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    bodies,
    counted_links,
    impact,
    passed_step_share,
    stays_as,
    uses,
)
from mtg_utils.testkit import test_card

#: A two-sided range around a value worked by hand: narrower than the
#: smallest move a test here guards (Magmatic Force on Commander, -9.6%).
WITHIN = 0.001


def _ids(x: object) -> str:
    return getattr(x, "name", str(x))


# ── movers: a trigger at every player's upkeep ───────────────────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.4760),  # from the code
        (BRAWL, 0.9821),  # repinned: hold's level (slice H)
        (COMMANDER, 1.8052),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_your_own_upkeep_is_gone_on_the_turn_the_card_arrives(board, hand):
    """The Abyss (World Enchantment, mana value 4): "At the beginning of each
    player's upkeep, destroy target nonartifact creature that player
    controls of their choice." On your side one use a round, your own
    upkeep, taking one of your nonartifact creatures (0.906 of them) when
    you have one, by the spread of your counts on that turn. Every own turn
    out read it at 2.0811 / 1.9968 / 3.0173 (limited / Brawl / Commander);
    the arrival turn's own upkeep has passed, so its weight times that
    turn's take comes off: 2.0811 - 0.6080 = 1.4731, 1.9968 - 0.5210 =
    1.4759, 3.0173 - 0.6841 = 2.3332."""
    assert impact(test_card("The Abyss"), board, "yours")[0] == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # eight mana: .445 of the copies seen are cast, not the .619 of seven, and
        # turns 8.6 on hold .945 of the upkeeps turns 7.9 on do (it read 1.7158)
        (LIMITED, 1.3180),  # 1.1657 x .5033 / .4449: eight mana's casts counted anew
        (BRAWL, 0.8657),  # repinned: hold's level (slice H)
        (COMMANDER, 4.1417),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_every_players_upkeep_counts_the_opponents_in_the_arrival_round(board, hand):
    """Magmatic Force (creature, mana value 8): "At the beginning of each
    upkeep, this creature deals 3 damage to any target." Every player's
    upkeep, players uses a round (2 / 2 / 4), each killing an opposing
    creature of toughness 3 or less (the board's killable(3): 0.80 / 0.79 /
    0.62) when an opponent has one, by the spread on that turn. Read as
    players x T it was 2.1796 / 2.3222 / 8.3121; in the arrival round each
    opponent's upkeep is still to come and yours has passed, players x T - A:
    2.1796 - 0.4756 = 1.7040, 2.3222 - 0.4198 = 1.9024, 8.3121 - 0.8002 =
    7.5120."""
    assert impact(test_card("Magmatic Force"), board, "theirs")[0] == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.9519),  # from the code
        (BRAWL, 1.3554),  # repinned: hold's level (slice H)
        (COMMANDER, 4.0316),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_draw_at_every_players_upkeep_misses_its_own_on_arrival(board, hand):
    """Baleful Force (creature, mana value 8): "At the beginning of each
    upkeep, you draw a card and you lose 1 life." One card a use at the
    delivered share 0.95, players uses a round, the arrival round's own
    upkeep passed: 0.95 x (players x T - A). Read as players x T it was
    2.4894 / 3.6649 / 8.0959; now 0.95 x (2.6205 - 0.5802) = 1.9383,
    0.95 x (3.8578 - 0.6855) = 3.0136, 0.95 x (8.5220 - 0.8248) =
    7.3123. It is the one card-draw card in the pool the cause moves: the
    other card-draw links at a passed step of every player's turn wait a turn
    already (the active player gains: Howling Mine) or count once (a
    condition: Asylum Visitor; an optional trigger: Oath of Ghouls) or read
    nothing either way (Oath of Scholars, 0)."""
    assert cards_gained(test_card("Baleful Force"), board) == pytest.approx(
        hand, rel=WITHIN
    )


# ── must not move ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 2.0121),
        (BRAWL, 1.6929),  # repinned: hold's level (slice H)
        (COMMANDER, 2.2996),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_your_upkeep_already_waits_a_turn(board, hand):
    """Phyrexian Arena (enchantment, mana value 3): "At the beginning of
    your upkeep, you draw a card and lose 1 life." Your own upkeep only,
    from the turn after the cast (``impact.PASSED_STEPS``, unchanged): 0.95
    x T from the next turn = 2.0121 / 2.3270 / 2.7852."""
    assert cards_gained(test_card("Phyrexian Arena"), board) == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.1678),  # from the code
        (BRAWL, 0.5880),  # repinned: hold's level (slice H)
        (COMMANDER, 2.9401),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_each_opponents_upkeep_loses_nothing_on_arrival(board, hand):
    """Sheoldred, Whispering One (creature, mana value 7): "At the beginning
    of each opponent's upkeep, that player sacrifices a creature of their
    choice." Opponents uses a round (1 / 1 / 3), none of them yours, so the
    arrival round keeps each: opponents x T, each use taking a creature of
    that player's when they have one = 1.1600 / 1.2757 / 5.3327."""
    card = test_card("Sheoldred, Whispering One")
    assert impact(card, board, "theirs")[0] == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 2.6212),  # from the code
        (BRAWL, 2.3288),  # repinned: hold's level (slice H)
        (COMMANDER, 5.6121),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_step_after_the_main_phase_counts_the_arrival_turn(board, hand):
    """Bolg, Erebor's Reckoning (creature, mana value 6): "At the beginning
    of each combat, ... Creatures your opponents control get -1/-1 until end
    of turn." The beginning of combat comes after the precombat main phase
    (CR 500.1; CR 506.1: "The combat phase has five steps, which proceed in
    order: beginning of combat, ..."), so the arrival turn's own counts:
    players x T uses = 2.5656 / 4.3103 / 8.9045."""
    card = test_card("Bolg, Erebor's Reckoning")
    (link,) = counted_links(card)
    assert uses(link, 6, board, "theirs", stays_as(card)) == pytest.approx(
        hand, rel=WITHIN
    )


def test_each_end_step_and_each_opponents_upkeep_lose_no_use():
    """The shared read gives no arrival share where nothing is passed or
    nothing is yours: Keldon Twilight's "At the beginning of each player's
    end step" (the end step comes after the main phase: CR 500.1) and
    Sheoldred, Whispering One's "each opponent's upkeep"; and keeps a share a
    link already has. No removal or card-draw link at each end step is
    counted on every turn today, so the end step is guarded here."""
    (twilight,) = counted_links(test_card("Keldon Twilight"))
    assert (twilight.turns, twilight.step) == ("each", "End")
    assert passed_step_share(twilight, 4.0) is None
    (sheoldred,) = counted_links(test_card("Sheoldred, Whispering One"))
    assert (sheoldred.turns, sheoldred.step) == ("opponents", "Upkeep")
    assert passed_step_share(sheoldred, 3.0, share=0.5) == 0.5
    (abyss,) = counted_links(test_card("The Abyss"))
    assert passed_step_share(abyss, 4.0) == pytest.approx(0.75)
    assert passed_step_share(abyss, 4.0, yours=False) is None


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER], ids=_ids)
def test_the_token_count_reads_each_upkeep_on_every_turn(board):
    """``bodies`` reads the shared arrival share and the shared count on every
    player's turn (the owner's G46, built in ADR-0070's amendment "the token
    count, slice 6"): Koma, Cosmos Serpent ("At the beginning of each upkeep,
    create a 3/3 blue Serpent creature token named Koma's Coil") makes one on
    each player's upkeep, less its own upkeep on the turn it arrives (2.0403
    on limited, 3.1722 Brawl, 7.6972 (before the hold's level; repinned after slice H) Commander; once a round it read 1.3102,
    1.9289 and 2.1305), as pinned in ``test_links_worth_leftovers.py``."""
    hand = {
        "limited": 2.0546,  # from the code
        "brawl": 1.4267,
        "commander": 4.244,
    }[  # repinned: hold's level (slice H)
        board.name
    ]  # repinned: Brawl length 8.225 (slice L)
    assert bodies(test_card("Koma, Cosmos Serpent"), board) == pytest.approx(
        hand, rel=WITHIN
    )
