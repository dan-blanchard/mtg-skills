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

from mtg_utils._analysis.links import card_kinds
from mtg_utils._analysis.links.card_kinds import off_the_top
from mtg_utils._analysis.links.draw_impact import (
    cards_gained,
    input_status,
    inputs,
    uses,
)
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_profiles,
    cast_by,
    cast_turns,
    counted_links,
    impact,
    once_after,
    printed_value,
    stays_as,
    turn_weights,
)
from mtg_utils._analysis.links.mana_impact import counted_links as mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._card_ir.crosswalk.reads import cast_zone_holds, leaves_as_it_enters
from mtg_utils._card_ir.mirror.generated import (
    T_condition__CastVariantPaid,
    T_condition__CastViaEscape,
)
from mtg_utils._card_ir.trees import trees_for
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
    hand is chained after the "if it's a creature card", so it is gated: by the share
    of a deck's cards that are creatures, not the one condition value (row R2D.G2.c1),
    so it counts each turn she is out: 2.307, a card every turn, x .34 = .79."""
    card = test_card("Domri Rade")
    (link,) = draw_links(card)
    assert link.conditional
    turns = sum(count for _turn, count in uses(link, 3, board, "planeswalker"))
    assert turns > cast_by(3, board, "planeswalker")
    hand = DELIVERED * off_the_top(("Creature",)) * turns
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
    (3 + 0.25 x 3 x 0.07) x 0.95 x 0.7380 = 2.14 (it read 1.8410, the draw
    gated too). An empty hand is counted by turn: .03 .07 .11 .14 after own turns
    6 to 9 (``board_counts.json``), .07 over the turns it is cast."""
    hand = (3 + QUARTER * 3 * 0.07) * DELIVERED * cast_by(4, board, "spell")
    got = cards_gained(test_card("Plan the Heist"), board)
    assert got == pytest.approx(hand, rel=0.01)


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
def test_each_player_who_controls_the_card_itself_is_no_condition(board):
    """Bonder's Ornament ({3} artifact): "{4}, {T}: Each player who controls
    a permanent named Bonder's Ornament draws a card." The player who taps it
    controls it, so their share always holds (``reads.scopes_you_meet``): no
    condition, and the draw repeats at the use-rate table's four-mana {T}
    rate by the mana left after paying it (its own three on the turn it
    arrives), as Jayemdae Tome's: 0.95 x those uses, 0.3985 on limited and
    0.7695 on Commander (it read 0.95 x 0.70 x 0.6888 = 0.4580 and 0.5549,
    one use at the value). Depopulate's "each player who controls a
    multicolored creature" stays a condition (above)."""
    card = test_card("Bonder's Ornament")
    assert not any(link.conditional for link in draw_links(card))
    uses = 0.0
    for cast, weights in arrival_profiles(3, board, "other"):
        for turn, weight in weights:
            left = board.on_turn(board.your_mana, turn) - 4 - (3 if turn == cast else 0)
            uses += weight * board.use_rate("mana_tap", 4, left)
    assert cards_gained(card, board) == pytest.approx(DELIVERED * uses, rel=WITHIN)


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
    the reflexive's target, so the "when you do" reaches it, times how often the {2}
    is there beside its own cost: the share of its arrivals on a turn with four mana (a
    turn whose mean mana lies between two amounts counts the part of the way), .58 on
    limited: 0.8784 x .58 = 0.509 (0.70, the one condition value, before slice
    p3-effects: 0.6099). The Dinosaur that deals the damage is chosen, so its power is
    not Itzquinth's own 2: a bite spell's share, .96 x .915 of the uses (the log: .936
    kills on a cast with four mana spent, .002 with two)."""
    both = sum(
        share * min(1.0, max(0.0, board.on_turn(board.your_mana, round(turn)) - 3))
        for turn, share in cast_turns(2, board, "creature")
    )
    hand = board.kill_level * board.spell_fight_share * both
    got = _theirs(test_card("Itzquinth, Firstborn of Gishath"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "theirs", "yours"),
    [
        (LIMITED, 0.8872, 1.1572),
        (BRAWL, 0.6302, 0.8897),  # repinned: hold's level (slice H)
        (COMMANDER, 2.5399, 1.4093),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda v: getattr(v, "name", None),
)
def test_an_active_players_decline_that_ends_the_card_reads_whole(board, theirs, yours):
    """Fraying Line ({4}): "At the beginning of each player's upkeep, that
    player may pay {2}. If they do, they put a rope counter on a creature they
    control. Otherwise, exile this artifact and each creature without a rope
    counter on it, then remove all rope counters from all creatures." The
    decision falls to each turn's active player (CR 102.1), the controller's
    own on their own turn (the owner's ruling G61 of 2026-12-06), and the
    exile takes the artifact with it, so it comes once a copy, by the
    controller's free decline at their first upkeep after it arrives at the
    latest: no condition, the "otherwise" whole. The number reads it as the
    one-shot it is (the use removes its card), in the games the card is cast
    (a 4-mana artifact's arrival: limited 0.6888, Brawl 0.7828, Commander
    0.8340), times one exile of the creatures with no counter on a side (the
    board's stated share without one, 0.8: theirs 1.61, 1.36, 4.92 creatures
    give 1.288, 1.088, 3.936 a use; yours 2.10, 1.92, 2.73 give 1.680,
    1.536, 2.184; the rope counter the card puts on a creature of yours as it
    enters is not read). Main held it at the one condition value (row DEATH
    L5c): 0.70 of each, theirs 2.298 on Commander."""
    card = test_card("Fraying Line")
    assert _theirs(card, board) == pytest.approx(theirs, rel=WITHIN)
    assert impact(card, board, "yours")[0] == pytest.approx(yours, rel=WITHIN)
    assert _theirs(card, board) == pytest.approx(
        _theirs(card, _at_one(board)), rel=1e-9
    )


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
    at_one = {
        "limited": 2.8003,  # from the code
        "brawl": 2.074,
        "commander": 3.051,
    }[  # repinned: hold's level (slice H)
        board.name
    ]  # repinned: Brawl length 8.225 (slice L)
    assert mana_made(card, _at_one(board)) == pytest.approx(at_one, rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(COND * at_one, rel=WITHIN)


# ── 2. a reflexive "when you do" after the controller's own option ────────────
# A reflexive trigger "trigger[s] based on whether the trigger event or events
# occurred earlier during the resolution" (CR 603.12): after the controller's
# own "you may" it is a condition, read as the "if you do" of the same
# structure, in every family (the owner's ruling of 2026-12-02). The mana
# family read both as no condition; a "when you do" after an instruction that
# is no choice still holds whenever the ability resolves.


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_reflexive_choice_gates_both_of_its_modes(board):
    """Gorbag of Minas Morgul ({1}{B}): "Whenever a Goblin or Orc you control
    deals combat damage to a player, you may sacrifice it. When you do,
    choose one — • Draw a card. • Create a Treasure token." Each mode is the
    reflexive's: counted once (a gated trigger), and never more than the hits of
    a Goblin or an Orc: its own body's, an Orc's, and of the others' counted hits
    the kind's share: .688 on limited. Off it half of the others' (G800): on Commander
    .515 of all 1.030 hits and half of its own .513, .772; on Brawl .875, but once a copy
    cast: .753. The card is 0.95 x 0.70 of them, the Treasure's mana 0.70 x 1."""
    card = test_card("Gorbag of Minas Morgul")
    hits = {"limited": 0.6877, "brawl": 0.7530, "commander": 0.7720}[board.name]
    assert cards_gained(card, board) == pytest.approx(
        DELIVERED * COND * hits, rel=WITHIN
    )
    assert mana_made(card, board) == pytest.approx(COND * hits, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_mana_after_if_you_do_reads_the_value(board):
    """Neheb, Dreadhorde Champion ({2}{R}{R}): "Whenever Neheb deals combat
    damage to a player or planeswalker, you may discard any number of cards.
    If you do, draw that many cards and add that much {R}." The mana, chained
    after the "if you do", is gated: counted once (a gated trigger), its
    amount counted off what no board carries (the stated one), at the value:
    0.70 x 1 x 0.7885 = 0.5520 (it read 0.7885)."""
    hand = COND * cast_by(4, board, "creature")
    got = mana_made(test_card("Neheb, Dreadhorde Champion"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("name", "at_one"),
    [
        # "At the beginning of your first main phase, you may blight 1. If you
        # do, create a Treasure token.": one Treasure, counted once, the turn
        # after the cast (its first main phase has passed) while the copy is
        # still out
        (
            "Scuzzback Scrounger",
            {
                "limited": 0.5921,
                "brawl": 0.569,  # repinned: hold's level (slice H)
                "commander": 0.5396,  # repinned: hold's level (slice H)
            },  # repinned: Brawl length 8.225 (slice L)
        ),
    ],
)
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_mana_bought_with_an_option_reads_the_value(board, name, at_one):
    """The mana an "if you do" after the controller's own "you may" buys is
    gated: the one value times the number with the condition at 1 (a payment
    the board does not price: Scuzzback Scrounger's blight; Springbloom
    Druid's land is a cost since ADR-0070's amendment "costs, part two")."""
    card = test_card(name)
    assert all(link.conditional for link in mana_links(card))
    assert mana_made(card, _at_one(board)) == pytest.approx(
        at_one[board.name], rel=WITHIN
    )
    assert mana_made(card, board) == pytest.approx(
        COND * at_one[board.name], rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_plain_you_may_draw_is_no_condition(board):
    """Sage of the Falls: "Whenever this creature or another non-Human
    creature you control enters, you may draw a card. If you do, discard a
    card." The draw is the option itself, not gated, only its discard is the "if you
    do"'s. By hand: its own arrival and the non-Human creatures entering while it is out
    (all less the Humans: .69 + .68 on limited), a filtered card each."""
    card = test_card("Sage of the Falls")
    (link,) = draw_links(card)
    assert link.optional
    assert not link.conditional
    by_hand = {"limited": 0.325, "brawl": 0.286, "commander": 0.32}
    assert cards_gained(card, board) == pytest.approx(by_hand[board.name], rel=0.11)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_the_removal_reflexive_reads_as_before(board):
    """Cornered Crook: "When this creature enters, you may sacrifice an
    artifact. When you do, this creature deals 3 damage to any target." The
    removal number read the reflexive as a condition already: the value
    times the number at 1, as before (0.70 x 0.6077 = 0.4254 on limited)."""
    card = test_card("Cornered Crook")
    at_one = {
        "limited": 0.6196,  # from the code
        "brawl": 0.419,
        "commander": 0.490,
    }[  # repinned: hold's level (slice H)
        board.name
    ]  # repinned: Brawl length 8.225 (slice L)
    assert _theirs(card, _at_one(board)) == pytest.approx(at_one, rel=WITHIN)
    assert _theirs(card, board) == pytest.approx(COND * at_one, rel=WITHIN)


# ── 3. a condition on where the spell was cast from ───────────────────────────
# The numbers count a cast from the hand (CR 601.2: a spell is cast from "where
# it is (usually the hand)"), so "if you cast it from your hand" holds on every
# counted cast and "if this spell was cast from a graveyard" (a flashback cast,
# CR 702.34a) on none: that arm is 0, the other whole. The flashback cast
# itself is not read.


def _cast(card: dict, board) -> float:
    """The share of seen copies of ``card`` cast, by its own class."""
    return cast_by(printed_value(card), board, stays_as(card))


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_if_you_cast_it_from_your_hand_holds(board):
    """Coal Stoker ({3}{R}): "When this creature enters, if you cast it from
    your hand, add {R}{R}{R}." Every counted cast is from the hand: three
    mana once, whole: 3 x 0.7885 = 2.3656 (it read 0.70 of it, 1.6559)."""
    card = test_card("Coal Stoker")
    hand = 3 * cast_by(4, board, "creature")
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_graveyard_cast_arm_is_none_and_the_other_whole(board):
    """Plunder the Trollshaws ({1}{U}): "Draw a card. If this spell was cast
    from a graveyard, draw two cards instead." On the cast from the hand the
    one card, whole: 0.95 x 0.7823 = 0.7431 (it read 0.70 x 2 + 0.30 x 1 of
    the cards, 1.2634)."""
    card = test_card("Plunder the Trollshaws")
    hand = DELIVERED * _cast(card, board)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_tutor_whose_graveyard_arm_puts_onto_the_battlefield(board):
    """From Father to Son ({1}{W}): "Search your library for a Vehicle card,
    reveal it, and put it into your hand. If this spell was cast from a
    graveyard, put that card onto the battlefield instead." The tutor to the
    hand is the arm the cast from the hand takes, whole: 0.95 x 0.7823 =
    0.7431 (it read the rest of the value, 0.30 of it: 0.2230).

    The search needs its card (row SL.1: "kinds:Vehicle"): .0163 of the nonland cards
    its own set (FIN) plays, .575 of a deck, .0094. The figure above times the chance
    the library holds one, on limited (27 cards) 0.743 x 0.225 = 0.167, Brawl (86)
    0.583 x 0.556 = 0.324, Commander (85) 0.650 x 0.552 = 0.359."""
    card = test_card("From Father to Son")
    found = {"limited": 0.225, "brawl": 0.556, "commander": 0.552}[board.name]
    read = {"limited": 0.1663, "brawl": 0.3244, "commander": 0.3598}[board.name]
    assert cards_gained(card, board) == pytest.approx(read, rel=WITHIN)
    assert read == pytest.approx(found * DELIVERED * _cast(card, board), abs=0.01)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_draw_only_on_a_graveyard_cast_is_none(board):
    """Ruthless Negotiation ({B}): "Target opponent exiles a card from their
    hand. If this spell was cast from a graveyard, draw a card." No card on
    the cast from the hand: 0 (it read 0.95 x 0.70 x 0.7808 = 0.5192)."""
    card = test_card("Ruthless Negotiation")
    (link,) = draw_links(card)
    assert link.cast_elsewhere
    assert cards_gained(card, board) == 0.0


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_clue_maker_investigates_once_on_a_cast_from_the_hand(board):
    """Secrets of the Key ({U}): "Investigate. If this spell was cast from a
    graveyard, investigate twice instead." One Clue, whole: cracked 0.6983 of
    the time for a card, 0.95 x 0.6983 x 0.7808 = 0.5180 (it read 0.8805)."""
    card = test_card("Secrets of the Key")
    cracked = inputs()["token_cracked"]["value"]
    clue = inputs()["crack"]["clue"]["value"]
    hand = DELIVERED * cracked * clue * _cast(card, board)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "plain", "foretold_at_one"),
    [
        # the 2-damage sweep whole; the 5-damage sweep with the value at 1
        (LIMITED, 0.9501, 1.7242),
        (
            BRAWL,
            0.6512,
            0.922,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
        (COMMANDER, 1.897, 4.165),  # repinned: hold's level (slice H)
    ],
    ids=lambda v: getattr(v, "name", None),
)
def test_a_foretold_arm_reads_the_value_as_a_kicker(board, plain, foretold_at_one):
    """Delayed Blast Fireball ({1}{R}{R}, foretell {4}{R}{R}): "deals 2
    damage to each opponent and each creature they control. If this spell
    was cast from exile, it deals 5 damage to each opponent and each
    creature they control instead." Foretell exiles the card from the hand
    and casts that same card from exile (CR 702.143a): the caster's choice
    of how to cast the copy counted, read at the one value as a kicker's
    arms are (the owner's ruling of 2026-12-02, "Like kicker: 0.70"). The
    two arms are one ability's links, the better counted: the 5-damage arm
    0.70 x 1.7242 = 1.2069 on limited (it read 0.9501, the arm 0 as a
    graveyard cast's), 0.70 x 5.2356 = 3.6649 on Commander. Since either/or
    outcomes' S8 the two arms of the "instead" are weighed, never the better
    taken (R13): the 2-damage arm at the rest of the value, 0.30, beside the
    foretold arm at 0.70, added: 0.70 x 1.7242 + 0.30 x 0.9501 = 1.4920 on
    limited, 0.70 x 5.2356 + 0.30 x 2.3851 = 4.3804 on Commander."""
    card = test_card("Delayed Blast Fireball")
    two, five = sorted(counted_links(card), key=lambda link: link.amount or 0)
    assert (two.amount, five.amount) == (2, 5)
    assert not two.conditional
    assert five.conditional
    assert five.own_condition
    assert not five.cast_elsewhere
    one = _at_one(board)
    # the plain arm on the real board, at the rest of the value
    assert impact(card, board, "theirs", accepts=lambda link: link.amount == 2)[
        0
    ] == pytest.approx((1 - COND) * plain, rel=WITHIN)
    assert impact(card, one, "theirs", accepts=lambda link: link.amount == 5)[
        0
    ] == pytest.approx(foretold_at_one, rel=WITHIN)
    hand = COND * foretold_at_one + (1 - COND) * plain
    assert _theirs(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_flashback_arm_stays_none_beside_a_foretold_one(board):
    """Plunder the Trollshaws (flashback {2}{U}): its "If this spell was cast
    from a graveyard" arm is a second cast of a card already cast (CR
    702.34a), never the cast counted, so it stays 0 where a foretold arm
    reads the value: the two-card arm reads no cards, and the link says it
    asks for another zone."""
    card = test_card("Plunder the Trollshaws")
    assert any(link.cast_elsewhere for link in draw_links(card))
    assert cards_gained(card, board) == pytest.approx(
        DELIVERED * _cast(card, board), rel=WITHIN
    )


def test_a_mayhem_arm_is_never_met_on_the_counted_cast():
    """Sandman's Quicksand ({1}{B}{B}, mayhem {3}{B}): "All creatures get
    -2/-2 until end of turn. If this spell's mayhem cost was paid, creatures
    your opponents control get -2/-2 until end of turn instead." Mayhem casts
    the card from a graveyard (CR 702.187b: "you may cast it from your
    graveyard by paying [cost] rather than paying its mana cost"), so its
    cost paid (phase's ``CastVariantPaid`` ``Mayhem``) is a condition on the
    cast's zone the cast from the hand never meets (``reads.cast_zone_holds``;
    the owner's ruling of 2026-12-06, "Never, like flashback"): the arm's
    link asks for another zone and its outcome never holds, the plain arm's
    link is in no condition."""
    card = test_card("Sandman's Quicksand")
    links = counted_links(card, share="you")
    mayhem = [link for link in links if link.cast_elsewhere]
    assert mayhem
    assert all(b.held is False for link in mayhem for b in link.branch)
    assert any(not link.cast_elsewhere and not link.conditional for link in links)


@pytest.mark.parametrize(
    ("board", "theirs", "yours"),
    [
        (COMMANDER, 1.8973, 0.6885),  # repinned: hold's level (slice H)
        (BRAWL, 0.6512, 0.6463),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda v: getattr(v, "name", None),
)
def test_a_mayhem_sweep_reads_its_plain_arm_whole(board, theirs, yours):
    """Sandman's Quicksand on the cast from the hand: the plain arm, "All
    creatures get -2/-2 until end of turn", read whole on both sides, the
    mayhem arm never (the owner's ruling of 2026-12-06). Their side: the same
    sweep of every opponent's creature with toughness 2 or less as Delayed
    Blast Fireball's 2-damage arm read whole (2.3851 on Commander, 0.8940 on
    Brawl: ``test_a_foretold_arm_reads_the_value_as_a_kicker``'s ``plain``),
    unchanged by the ruling, since both arms give it. Your side: your own
    creatures under the same sweep, 0.8655 on Commander and 0.8717 on Brawl,
    as before either/or outcomes' S8 (which read the plain arm at the rest
    of the value, 0.30 of it: 0.260 and 0.262)."""
    card = test_card("Sandman's Quicksand")
    assert _theirs(card, board) == pytest.approx(theirs, rel=WITHIN)
    assert impact(card, board, "yours")[0] == pytest.approx(yours, rel=WITHIN)


def test_an_escape_condition_is_never_met_on_the_counted_cast():
    """Escape (CR 702.138a: "You may cast this card from your graveyard by
    paying [cost] rather than paying its mana cost") casts the card from a
    graveyard, so its cost paid (phase's ``CastVariantPaid`` ``Escape``) and
    an "escapes with" (phase's ``CastViaEscape``; CR 702.138c: "If this
    permanent escaped, it enters with …") are conditions on the cast's zone
    the cast from the hand never meets (the owner's ruling of 2026-12-06,
    "Never, like mayhem"); an evoke cost paid casts from the hand and stays
    a condition (``None``)."""
    assert cast_zone_holds(T_condition__CastVariantPaid(variant="Escape")) is False
    assert cast_zone_holds(T_condition__CastViaEscape()) is False
    assert cast_zone_holds(T_condition__CastVariantPaid(variant="Evoke")) is None


@pytest.mark.parametrize(
    ("name", "leaves"),
    [
        # "When Phlage enters, sacrifice it unless it escaped."
        ("Phlage, Titan of Fire's Fury", True),
        # "When Kroxa enters, sacrifice it unless it escaped."
        ("Kroxa, Titan of Death's Hunger", True),
        # "When this creature enters, sacrifice it unless you discard a card
        # at random." (CR 118.12a: the controller's option, no certain exit)
        ("Balduvian Horde", False),
        # "Polukranos enters with six +1/+1 counters on it. It escapes with
        # twelve +1/+1 counters on it instead."
        ("Polukranos, Unchained", False),
        # "When this creature enters from a graveyard, target opponent gains
        # control of it." (the cast from the hand enters from the stack, CR
        # 608.3a: the trigger never goes off on it)
        ("Treacherous Pit-Dweller", False),
        # "When this creature enters, target opponent gains control of it."
        # (its own triggers are then another player's, CR 603.3a)
        ("Sleeper Agent", True),
    ],
)
def test_a_card_that_leaves_as_it_enters(name, leaves):
    """``reads.leaves_as_it_enters``: the titan cast from the hand is
    sacrificed as it enters (its "unless it escaped" never met), so its
    stay ends there; an "unless" a player pays or discards for is that
    player's option, and an "escapes with" is no exit. A trigger on entering
    from another zone than the stack is not set off by the cast; a gain of
    control by another player ends the card's stay under its controller."""
    trees = trees_for(dict(test_card(name)))
    assert any(leaves_as_it_enters(tree) for tree in trees) is leaves


def test_known_wrong_stanggs_delayed_sacrifice_reads_as_it_enters():
    """KNOWN WRONG (the backlog): Stangg's "Sacrifice Stangg when that token
    leaves the battlefield" is a delayed trigger, not a leaving as it
    enters; phase types it (and "Exile that token when Stangg leaves the
    battlefield") as the enters trigger's own instructions, with no delayed
    trigger, so the read is true on it. No number moves by the read: Stangg
    has no "enters or attacks" trigger. Fails once the read leaves the
    sacrifice out (phase types the delayed triggers); then delete this test
    and the backlog entry."""
    trees = trees_for(dict(test_card("Stangg")))
    assert any(leaves_as_it_enters(tree) for tree in trees)


@pytest.mark.parametrize(
    ("board", "theirs"),
    [
        (LIMITED, 0.6972),
        (BRAWL, 0.5356),  # repinned: hold's level (slice H)
        (COMMANDER, 0.5761),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda v: getattr(v, "name", None),
)
def test_a_titan_cast_from_the_hand_triggers_once(board, theirs):
    """Phlage, Titan of Fire's Fury ({1}{R}{W}): "When Phlage enters,
    sacrifice it unless it escaped. Whenever Phlage enters or attacks, it
    deals 3 damage to any target and you gain 3 life." Cast from the hand
    (the cast counted: the escape is a second cast from the graveyard, CR
    702.138a, which no number counts), it is sacrificed as it enters, so the
    "enters or attacks" trigger goes off once, as it enters (the owner's
    ruling G71 of 2026-12-06): the seen copies cast, a 3-drop creature's
    arrival (limited 0.8372, Brawl 0.8760, Commander 0.9013), times one
    timed 3 damage to an opposing creature (0.8327, 0.8191, 0.8409): 0.6972,
    0.7175, 0.7579. Main counted it on each attack too (Commander 1.2018)."""
    card = test_card("Phlage, Titan of Fire's Fury")
    assert _theirs(card, board) == pytest.approx(theirs, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "yours"),
    [
        (LIMITED, 1.6120),
        (BRAWL, 1.2420),  # repinned: hold's level (slice H)
        (COMMANDER, 1.2587),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda v: getattr(v, "name", None),
)
def test_a_titan_cast_from_the_hand_on_your_side(board, yours):
    """Phlage, Titan of Fire's Fury on your side: the card itself leaves once
    (sacrificed as it enters, G71) and its "enters or attacks" trigger's 3
    damage goes off once, as it enters, aimed at a creature of yours: the
    seen copies cast (limited 0.8372, Brawl 0.8760, Commander 0.9013) times
    (1 + one timed 3 damage to your creature: 0.9253, 0.8995, 0.8370): 1.6120,
    1.6640, 1.6557. Main counted the trigger on each attack too (1.906,
    2.237, 2.026); this value orders the Historic Brawl need pages that
    watch any creature dying."""
    card = test_card("Phlage, Titan of Fire's Fury")
    assert impact(card, board, "yours")[0] == pytest.approx(yours, abs=0.005)


@pytest.mark.parametrize(
    ("board", "mana"),
    [
        (LIMITED, 0.6700),  # from the code
        (BRAWL, 0.5972),  # repinned: hold's level (slice H)
        (COMMANDER, 0.5822),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda v: getattr(v, "name", None),
)
def test_a_titans_land_from_the_hand_comes_once(board, mana):
    """Uro, Titan of Nature's Wrath ({1}{G}{U}): "When Uro enters, sacrifice
    it unless it escaped. Whenever Uro enters or attacks, you gain 3 life and
    draw a card, then you may put a land card from your hand onto the
    battlefield." Sacrificed as it enters (G71), its one land from the hand
    comes on the turn it arrives, read as any land put from the hand is (a
    land played early: a spare land in hand that turn, ``spare_land_on``,
    one mana for ``EXTRA_LAND_TURNS`` = 2 of your turns): on Commander, its
    arrival on turns 2 to 7 (0.0866, 0.2084, 0.1213, 0.0989, 0.0854, 0.0761,
    each times the turn's reach) times 1.7993, 1.4226, 1.0150, 0.6821,
    0.4546, 0.3252 and on: 0.7658 (main counted it on each attack too:
    0.8219; limited 0.6495, Brawl 0.8659)."""
    card = test_card("Uro, Titan of Nature's Wrath")
    assert mana_made(card, board) == pytest.approx(mana, rel=WITHIN)


def test_a_cast_of_another_object_stays_a_condition():
    """The Sibsig Ceremony: "Whenever a creature you control enters, if you
    cast it, destroy that creature, then create a 2/2 black Zombie Druid
    creature token." The "if you cast it" asks about the creature that
    entered, not the card's own cast (``reads.casts_its_card``), so the
    counted cast does not settle it: the destroy is conditional, and the
    removal number's condition reads (``deaths._holds_when_cast``) ask the
    same shared read as the condition walk (``reads.cast_held``)."""
    (link,) = counted_links(test_card("The Sibsig Ceremony"))
    assert link.conditional
    assert "a condition" in link.unpriced


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_kicked_draw_is_still_a_condition(board):
    """Into the Roil ({1}{U}, kicker {1}{U}): "Return target nonland
    permanent to its owner's hand. If this spell was kicked, draw a card."
    Kicked or not is the caster's choice on the cast from the hand (CR
    702.33a), no cast zone: the one value as before, 0.95 x 0.70 x 0.7823 =
    0.5202."""
    card = test_card("Into the Roil")
    hand = DELIVERED * COND * _cast(card, board)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


# ── 4. a static play off the top of a library reads its condition ─────────────
# A static play off the top reads the stated cards a turn it is out, and no
# delivered share (its cards are the ones it plays); a condition on it reads
# the one value, through the same helper every draw link uses
# (``draw_impact.delivered_share``). A gated repeatable link counts once.

STATED = inputs()["stated"]["play_off_the_top"]["value"]


@pytest.mark.parametrize(
    ("name", "mana_value", "stays"),
    [
        # "As long as The Reality Chip is attached to a creature, you may play
        # lands and cast spells from the top of your library." ({1}{U})
        ("The Reality Chip", 2, "creature"),
    ],
)
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
# invariant: a condition that is no attack of the card's own keeps the one value
def test_a_gated_play_off_the_top_reads_the_value(board, name, mana_value, stays):
    """Counted once (a gated repeatable link), the stated cards at the cast,
    times the one value."""
    hand = COND * STATED * cast_by(mana_value, board, stays)
    got = cards_gained(test_card(name), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_play_off_the_top_gated_by_its_own_attack_comes_with_each_attack(board):
    """ "As long as The Lunar Whale attacked this turn, you may play the top card of your
    library." ({3}{U} Vehicle): the stated cards on each turn it is out after the one it
    comes, on the board's share of them that it attacks."""
    out = sum(w for _t, w in turn_weights(4, board, "other", 1))
    got = cards_gained(test_card("The Lunar Whale"), board)
    assert got == pytest.approx(STATED * board.attack_rate * out, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_ungated_and_a_gated_play_off_the_top_together(board):
    """Augur of Autumn ({1}{G}{G}): "You may play lands from the top of your
    library. As long as you control three or more creatures with different
    powers, you may cast creature spells from the top of your library." The
    lands each turn it is out, the creatures once at the value, each at what a deck
    holds of the kind over what it holds of spells (.425 / .575 = .739, and .597):
    0.5 x .739 x 2.2711 + 0.70 x 0.5 x .597 x 0.8372 = 1.0145 on limited."""
    out = sum(w for _t, w in turn_weights(3, board, "creature", 0))
    lands = inputs()["stated"]["hand_land_share"]["value"]
    creatures = card_kinds.played(lambda kinds, _mv: "Creature" in kinds)
    hand = STATED * lands / (1 - lands) * out
    hand += COND * STATED * creatures * cast_by(3, board, "creature")
    got = cards_gained(test_card("Augur of Autumn"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_ungated_play_off_the_top_does_not_move(board):
    """Future Sight: "Play with the top card of your library revealed. You may
    play lands and cast spells from the top of your library." No condition:
    the stated cards a turn it is out, as before."""
    out = sum(w for _t, w in turn_weights(5, board, "other", 0))
    got = cards_gained(test_card("Future Sight"), board)
    assert got == pytest.approx(STATED * out, rel=WITHIN)


# ── 5. small corrections: no number moves ─────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "status"),
    [
        # "If this spell was kicked, draw a card": a draw a cast delivers
        ("Into the Roil", "measured"),
        # "Search your library for a card and put that card into your hand"
        ("Increasing Ambition", "measured"),
        # "Choose up to four target cards in your graveyard. If you control a
        # Bolas planeswalker, return those cards to your hand. …": a return,
        # outside E39's population
        ("Deliver Unto Evil", "carried"),
        # "Look at the top four cards … Put one of them into your hand": a dig
        ("Impulse", "carried"),
    ],
)
def test_the_condition_is_measured_only_on_draws_and_searches(name, status):
    """E39 measured the condition value on one-shot draws, loots and
    library searches a cast delivers; returns and digs it left out (their
    bases failed held-out), so the value is carried to them."""
    links = [link for link in draw_links(test_card(name)) if link.route != "select"]
    assert links
    assert {input_status("condition", LIMITED, link) for link in links} == {status}


# ── 6. an "if you don't" after a free option of your own ──────────────────────
# "You may [do something]. If you don't, [effect]" where the something is the
# controller's own and no payment (``reads.free_decline``): the controller
# chooses the outcome, so the "if you don't" is no condition, in any number,
# and holds back no repeating use (the owner's ruling of 2026-12-02, "No
# condition: a free choice"). One another player decides, or after a payment
# ("you may pay {2}", CR 118.3), stays a condition; one each turn's active
# player decides is the controller's own on their turn (G61: Fraying Line,
# above, whose decline ends the card).


@pytest.mark.parametrize(
    ("board", "sweep"),
    [
        (LIMITED, 0.4448),  # from the code
        (BRAWL, 0.3331),  # repinned: hold's level (slice H)
        (COMMANDER, 1.3471),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=lambda v: getattr(v, "name", None),
)
def test_a_sweep_after_your_free_decline_reads_no_value(board, sweep):
    """Magmasaur: "At the beginning of your upkeep, you may remove a +1/+1
    counter from this creature. If you don't, sacrifice this creature and it
    deals damage equal to the number of +1/+1 counters on it to each
    creature without flying and each player." Declining costs nothing, so
    the sweep is the controller's choice: its own reading (checked in
    test_links_impact; the one sweep, once, as it sacrifices the card, at its
    first upkeep after the cast while the copy is still out: ADR-0070's
    amendment "a one-off use is counted where its card is still out"),
    0.4359 on limited (0.6638 as a card one mana dearer; it read 0.70 of
    that, 0.4646, as a condition)."""
    card = test_card("Magmasaur")
    assert not any(link.conditional for link in counted_links(card))
    assert _theirs(card, board) == pytest.approx(sweep, rel=WITHIN)
    assert _theirs(card, _at_one(board)) == pytest.approx(sweep, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_draw_after_your_free_decline_reads_no_value(board):
    """Lim-Dûl's Paladin ({2}{B}{R}): "At the beginning of your upkeep, you
    may discard a card. If you don't, sacrifice this creature and draw a
    card." The draw is the controller's choice, once (the card is
    sacrificed), at its first upkeep, a turn after its cast, while the copy
    is still out (``impact.once_after``): 0.95 x 0.4571 = 0.4342 on limited
    (0.95 x 0.7298 = 0.6933 as a card one mana dearer; it read 0.70 of that,
    0.4853, as a condition)."""
    hand = DELIVERED * sum(w for _t, w in once_after(4, board, "creature", 1))
    assert hand == pytest.approx(
        {
            "limited": 0.4384,  # from the code
            "brawl": 0.3942,
            "commander": 0.4096,
        }[  # repinned: hold's level (slice H)
            board.name
        ],  # repinned: Brawl length 8.225 (slice L)
        rel=WITHIN,
    )
    got = cards_gained(test_card("Lim-Dûl's Paladin"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_repeating_scry_after_your_free_decline_is_not_held_back(board):
    """In Search of Greatness ({G}{G}): "At the beginning of your upkeep, you
    may cast a permanent spell from your hand with mana value equal to 1
    plus the greatest mana value among other permanents you control without
    paying its mana cost. If you don't, scry 1." Declining is always open,
    so the scry is no condition and repeats each upkeep it is out (from the
    turn after its cast), a filtered quarter card a scry:
    0.95 x 0.25 x 2.3344 = 0.5544 on limited (it read 0.70 of one use,
    0.1340)."""
    out = sum(w for _t, w in turn_weights(2, board, "other", 1))
    hand = DELIVERED * QUARTER * out
    got = cards_gained(test_card("In Search of Greatness"), board)
    assert got == pytest.approx(hand, rel=WITHIN)
