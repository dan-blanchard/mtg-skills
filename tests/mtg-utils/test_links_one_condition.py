"""One value for every condition (the owner's rulings of 2026-12-02, ADR-0070's
amendment "one value for every condition"): every condition in every per-card
number reads one measured value, 0.70 (E39, ``data/general_inputs.json``'s
``condition``), whoever's the condition is, MULTIPLYING the rest of the number;
an option of the controller's ("you may") reads as unconditional.

Real cards (ADR-0056) through the public entries (``impact``, ``mana_made``,
``cards_gained``) on the real boards, each worked by hand from its oracle text
within a two-sided range. The figures in the comments are LIMITED's (a 5-drop
creature cast 0.7298 a seen copy, a 2-mana removal spell 0.7891, and so on:
``impact.cast_by``); the level of a timed single-target kill is 0.915."""

from __future__ import annotations

from dataclasses import replace

import pytest
from test_links_count_once_ceiling import to_give

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import turn_events
from mtg_utils._analysis.links.draw_impact import cards_gained, inputs
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    cast_by,
    cast_turns,
    counted_links,
    impact,
)
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005

COND = inputs()["condition"]["value"]
DELIVERED = inputs()["delivered_share"]["value"]


def _theirs(name: str, board) -> float:
    return impact(test_card(name), board, "theirs")[0]


def test_the_one_value_is_the_files_and_every_board_reads_it():
    """E39's pooled 0.696 by casts, rounded to two decimals, is the one
    ``Board.conditional`` of every board."""
    assert COND == 0.70
    assert inputs()["condition"]["measured"] == pytest.approx(0.696, abs=0.001)
    for board in ALL:
        assert board.conditional == COND


# ── the removal number ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("board", "held"),
    [
        # aimed at a creature of toughness 2 or less, from the spread of an
        # opponent's counts p_n (as Dead Weight's in test_links_kill_level):
        # L sum p_n (1 - 0.46^n) over n >= 1, 0.5203, over 1 - 0.299; C, three
        # opponents, (1 - 0.6225^3) / (1 - 0.4113^3)
        (LIMITED, 0.5203 / 0.701),
        (COMMANDER, (1 - 0.6225**3) / (1 - 0.4113**3)),
    ],
    ids=["limited", "commander"],
)
def test_a_kill_on_its_controllers_own_condition(board, held):
    """Gorehorn Raider: "Raid — When this creature enters, if you attacked this
    turn, this creature deals 2 damage to any target." Raid is the
    controller's own condition, read at raid's counted share of its casts, times
    the level and the share of casts that find a creature 2 damage kills:
    0.70 x 0.915 x 0.7422 x 0.7298 = 0.3469 on limited."""
    raid = {"limited": 0.847, "brawl": 0.8557, "commander": 0.8479}[board.name]
    hand = raid * board.kill_level * held * cast_by(5, board, "creature")
    assert _theirs("Gorehorn Raider", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_kill_on_another_condition(board):
    """Winnow: "Destroy target nonland permanent if another permanent with the
    same name is on the battlefield." A state of the game, not the
    controller's: the same one value, times the level a cast:
    0.70 x 0.915 x 0.7891 = 0.5054 on limited (was 0.67 on limited)."""
    hand = COND * board.kill_level * cast_by(2, board, "removal_spell")
    assert _theirs("Winnow", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_kill_that_gives_up_a_creature(board):
    """Cavalier of Night: "When this creature enters, you may sacrifice another
    creature. When you do, destroy target creature an opponent controls." A
    plain creature of yours given up is a cost priced by the creatures you
    have, on a one-shot as on a repeating trigger (costs part one, item 2):
    no condition, 0.915 x 0.7298 = 0.6678 on limited, on the 0.810 of the turns it is
    cast that another creature is there: 0.5409."""
    hand = board.kill_level * to_give(cast_turns(5, board, "creature"), board)
    assert _theirs("Cavalier of Night", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_loss_an_opponent_may_decline(board):
    """Slow Motion: "At the beginning of the upkeep of enchanted creature's
    controller, that player sacrifices that creature unless they pay {2}."
    Another player's choice is a condition: the one value, the Aura's hold on
    its creature counted once a cast: 0.70 x 0.8056 = 0.5639 on limited."""
    hand = COND * cast_by(3, board, "other")
    assert _theirs("Slow Motion", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_conditional_sweep(board):
    """Breaking Point: "Any player may have Breaking Point deal 6 damage to
    them. If no one does, destroy all creatures." Another player's choice,
    the one value, times the number with the condition at 1 (E39's
    denominator): the timed sweep's own reading, its sweep row's turns and
    each opponent's board on them, untouched by this slice and checked in
    test_links_impact. On limited 0.70 x 1.7594 = 1.2316."""
    card = test_card("Breaking Point")
    (sweep,) = [link for link in counted_links(card) if link.reach == "all"]
    assert sweep.conditional
    assert not sweep.own_condition
    at_one = impact(card, replace(board, conditional=1.0), "theirs")[0]
    assert _theirs("Breaking Point", board) == pytest.approx(COND * at_one, rel=WITHIN)
    assert at_one == pytest.approx(
        {
            "limited": 1.7594,
            "brawl": 1.002,
            "commander": 4.628,
        }[  # repinned: hold's level (slice H)
            board.name
        ],  # repinned: Brawl length 8.225 (slice L)
        rel=WITHIN,
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_kicked_kill(board):
    """Tear Asunder: "Kicker {1}{B} … Exile target artifact or enchantment. If
    this spell was kicked, exile target nonland permanent instead." The
    kicked exile is read on the casts that pay the kicker, at no condition
    value (a card cast for more is two ways; was 0.5054 on limited). On Brawl and
    Commander the kicked way alone reads more than the mix (0.2130, 0.2649) and is
    taken whole, the floor (G538); limited asks an off colour, so keeps the mix."""
    hand = {"limited": 0.2168, "brawl": 0.4739, "commander": 0.5628}[board.name]
    assert _theirs("Tear Asunder", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_bargained_enters_fight(board):
    """Agatha's Champion: "When this creature enters, if it was bargained, it
    fights up to one target creature you don't control." An enters fight
    keeps its own reading (``timed_fight`` 0.867, no level) on the casts that
    can bargain, a counted chance in the condition value's place (G550; was
    0.4429 on limited)."""
    hand = {"limited": 0.4897, "brawl": 0.3272, "commander": 0.3790}[
        board.name
    ]  # from the code
    assert _theirs("Agatha's Champion", board) == pytest.approx(hand, rel=WITHIN)


# ── the mana number ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_conditional_mana_source(board):
    """Mardu Warshrieker: "Raid — When this creature enters, if you attacked
    this turn, add {R}{W}{B}." Three mana once, at the counted share of such casts
    made on a turn with an attack, by turn."""
    weights = im.cast_turns(4, board, "creature")
    hand = 3 * sum(w * turn_events.as_cast("attackers", 1, t) for t, w in weights)
    got = mana_made(test_card("Mardu Warshrieker"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


# ── the card-draw number ───────────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_optional_return_reads_as_unconditional(board):
    """Eternal Witness: "When this creature enters, you may return target card
    from your graveyard to your hand." The controller's "you may" is no
    condition: one card at the delivered share (no longer 0.90):
    0.95 x 0.8372 = 0.7954 on limited, times the share of casts whose graveyard
    held a card of any kind, 0.965 (a return made at the cast): 0.768 there."""
    hand = DELIVERED * cast_by(3, board, "creature") * 0.965
    got = cards_gained(test_card("Eternal Witness"), board)
    assert got == pytest.approx(hand, rel=WITHIN)
