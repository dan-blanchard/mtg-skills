"""A condition is read where the text puts it: the shared condition reads every
per-card number uses (ADR-0070's amendment "a condition is read where the text
puts it"). Real cards (ADR-0056) through the public entries (``impact``,
``mana_made``, ``cards_gained``) on the real boards, each worked by hand from
its oracle text within a two-sided range, and beside each cause a card that
looks alike and must not move. The figures in the comments are LIMITED's: one
condition value 0.70, the delivered share 0.95, a seen copy cast by
``impact.cast_by`` (a 4-drop spell 0.7380, a 3-drop planeswalker 0.8056 …)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links.draw_impact import cards_gained, inputs
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    cast_by,
    counted_links,
    impact,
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


def _theirs(card: dict, board) -> float:
    return impact(card, board, "theirs")[0]


def _at_one(board):
    """The board with every condition at 1: the number the condition value
    multiplies (E39's denominator)."""
    return replace(board, conditional=1.0)


# ── 1. a condition gates what its sentence says it gates ──────────────────────
# (i) a condition on one instruction reaches the instructions chained after it
# in the same sentence and its "otherwise"; (ii) a spell's condition on its
# first instruction stops at a new sentence; (iii) "each player who controls
# …" is a condition on each player's share. The sentence mark is phase's
# ``sub_link: SequentialSibling``, the one ``reads.exclusive_arms`` reads.


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_draw_chained_after_a_condition_reads_it(board):
    """Invoke Despair ({1}{B}{B}{B}{B}): "Target opponent sacrifices a
    creature of their choice. If they can't, they lose 2 life and you draw a
    card." The draw is chained after the "if they can't" in its sentence:
    0.95 x 0.70 x 0.6744 = 0.4485 (it read 0.6407, no condition)."""
    hand = DELIVERED * COND * cast_by(5, board, "spell")
    got = cards_gained(test_card("Invoke Despair"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_look_that_keeps_a_creature_card_reads_its_condition(board):
    """Domri Rade's +1: "Look at the top card of your library. If it's a
    creature card, you may reveal it and put it into your hand." The move to
    hand is chained after the "if it's a creature card", so it is gated, and
    a gated repeatable link counts once (the count-once rule), at the cast:
    0.95 x 0.70 x 0.8056 = 0.5357 (it read 2.307, a card every turn)."""
    card = test_card("Domri Rade")
    (link,) = draw_links(card)
    assert link.conditional
    hand = DELIVERED * COND * cast_by(3, board, "planeswalker")
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_reflexive_draw_chained_after_its_counter(board):
    """Selfcraft Mechan ({3}{U}): "When this creature enters, you may
    sacrifice an artifact. When you do, put a +1/+1 counter on target
    creature and draw a card." The draw is chained after the reflexive "when
    you do" (CR 603.12), as Buzzard-Wasp Colony's "If you do, draw a card":
    0.95 x 0.70 x 0.7885 = 0.5243 (it read 0.7491, an option only)."""
    hand = DELIVERED * COND * cast_by(4, board, "creature")
    got = cards_gained(test_card("Selfcraft Mechan"), board)
    assert got == pytest.approx(hand, rel=WITHIN)
    assert cards_gained(test_card("Buzzard-Wasp Colony"), board) == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_first_instructions_condition_stops_at_a_new_sentence(board):
    """Plan the Heist ({2}{U}{U}): "Surveil 3 if you have no cards in hand.
    Then draw three cards." The surveil is gated, the draw is a new sentence:
    (3 + 0.25 x 3 x 0.70) x 0.95 x 0.7380 = 2.4714 (it read 1.8410, the draw
    gated too)."""
    hand = (3 + QUARTER * 3 * COND) * DELIVERED * cast_by(4, board, "spell")
    got = cards_gained(test_card("Plan the Heist"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_each_player_who_controls_is_a_condition_on_your_share(board):
    """Depopulate ({2}{W}{W}): "Each player who controls a multicolored
    creature draws a card. Then destroy all creatures." You draw only if you
    control one: 0.95 x 0.70 x 0.7380 = 0.4908 (it read 0.7011). The sweep is
    a new sentence and reads no condition."""
    card = test_card("Depopulate")
    hand = DELIVERED * COND * cast_by(4, board, "spell")
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)
    assert not any(link.conditional for link in counted_links(card))


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_draw_on_its_own_condition_does_not_move(board):
    """Veil of Summer ({G}): "Draw a card if an opponent has cast a blue or
    black spell this turn. Spells you control can't be countered this turn.
    …" The condition is on the draw itself: 0.95 x 0.70 x 0.7808 = 0.5192,
    as before."""
    hand = DELIVERED * COND * cast_by(1, board, "spell")
    got = cards_gained(test_card("Veil of Summer"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_reflexive_bite_reads_its_condition(board):
    """Itzquinth, Firstborn of Gishath ({R}{G}): "When Itzquinth enters, you
    may pay {2}. When you do, target Dinosaur you control deals damage equal
    to its power to another target creature." phase chains the damage after
    the reflexive's target, so the "when you do" reaches it: a bite by its
    enters trigger, 1.0 a cast, times the value: 0.70 x 1.0 x 0.8713 =
    0.6099 (it read 0.8713)."""
    hand = COND * board.timed_bite * cast_by(2, board, "creature")
    got = _theirs(test_card("Itzquinth, Firstborn of Gishath"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("name", "at_one"),
    [
        # "If you don't, sacrifice this creature and it deals damage equal to
        # the number of +1/+1 counters on it to each creature without flying
        # and each player": the sweep chained after the sacrifice
        ("Magmasaur", {"limited": 0.6638, "brawl": 0.6949, "commander": 2.8236}),
        # "Otherwise, exile this artifact and each creature without a rope
        # counter on it": the exile is the "otherwise" of the payment
        ("Fraying Line", {"limited": 0.8872, "brawl": 0.8517, "commander": 3.2828}),
    ],
)
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_sweep_chained_after_a_condition_reads_the_value(board, name, at_one):
    """The sweep reads the one value times the number with the condition at
    1, which this slice leaves as it was (the sweep's own reading, checked
    in test_links_impact): Magmasaur 0.70 x 0.6638 = 0.4646 on limited."""
    card = test_card(name)
    assert _theirs(card, _at_one(board)) == pytest.approx(
        at_one[board.name], rel=WITHIN
    )
    assert _theirs(card, board) == pytest.approx(COND * at_one[board.name], rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_new_sentences_bite_after_a_first_instruction_condition(board):
    """Wolf Strike: "Target creature you control gets +2/+0 until end of
    turn if it's night. Then it deals damage equal to its power to target
    creature you don't control." The night condition gates the pump only:
    the bite reads no condition, as before (the removal number read it so
    already)."""
    card = test_card("Wolf Strike")
    assert not any(link.conditional for link in counted_links(card))
    assert _theirs(card, board) == pytest.approx(
        _theirs(card, _at_one(board)), rel=1e-9
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_each_player_who_controls_fewer_lands_is_a_condition(board):
    """Scholarship Sponsor: "When this creature enters, each player who
    controls fewer lands than the player who controls the most lands
    searches their library for … basic land cards …, puts those cards onto
    the battlefield tapped". Your lands only if you are behind: the one value
    times the number with the condition at 1 (the counted lands, untouched
    here): 0.70 x 2.7675 = 1.9372 on limited."""
    card = test_card("Scholarship Sponsor")
    assert all(link.conditional for link in mana_links(card))
    at_one = {"limited": 2.7675, "brawl": 3.4722, "commander": 4.2983}[board.name]
    assert mana_made(card, _at_one(board)) == pytest.approx(at_one, rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(COND * at_one, rel=WITHIN)
